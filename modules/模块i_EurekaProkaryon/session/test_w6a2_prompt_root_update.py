"""W6-A2 支线K（核逐轮根更新）红先证单测：同会话内切仓后下一轮用新根。

覆盖：
1. prompt 带 `location.directory=B` → `sess.repo_root` / `metadata.workspace_root` 更新为 B，
   下一轮模型请求 system 文本含 B 的 `.eureka/rules` sentinel、不含 A 的。
2. `prompt` 带顶层 `workspace_root=B` 走回退分支，同样更新会话根。
3. 钉死 `CURRENT_REPO_ROOT`：prompt 更新根后，`_run_turn_model` 起点读到的是新根。
4. 不传 location / workspace_root → 不触碰会话根（逐字旧行为）。
5. 非法 location / workspace_root → `EUREKA_BAD_REQUEST` + `details.field` 指向对应字段。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


# ----------------------------------------------------------- fixtures / helpers
class _CaptureRunner:
    """记录每次模型请求的 messages；返回固定文本（无工具调用）。"""

    def __init__(self) -> None:
        self.calls: list[list[dict]] = []
        self._lock = threading.Lock()

    def status(self) -> dict:
        return {"mode": "capture", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        with self._lock:
            self.calls.append([dict(m) for m in messages])
            index = len(self.calls)
        return ModelResponse(text=f"reply-{index}", tool_calls=[], usage={},
                             latency_ms=1, http_status=200, model="capture")


def _make_service(runner=None) -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-w6a2", pool=pool)
    config = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-w6a2"})
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner if runner is not None else object())
    return service, event_port


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _wait(predicate, timeout: float = 10.0, interval: float = 0.02) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


def _create_at(service: ExecutionService, root: Path) -> str:
    status, frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "p", "model_id": "m"},
        "location": {"directory": str(root)},
    })
    assert status == 201, frame
    return frame["session_id"]


@pytest.fixture(autouse=True)
def _clean_prompt_cache(monkeypatch):
    prompt_assembly._CACHE.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    yield
    prompt_assembly._CACHE.clear()


def _repo_pair(tmp_path: Path) -> tuple[Path, Path]:
    a = tmp_path / "repo_a"
    b = tmp_path / "repo_b"
    _write(a / ".eureka" / "rules" / "rules-a.md", "RULE-A-SENTINEL")
    _write(b / ".eureka" / "rules" / "rules-z.md", "RULE-B-SENTINEL")
    return a, b


# ============================================================ 1. location 切根
def test_prompt_location_switches_root_and_next_turn_uses_new_rules(tmp_path):
    a, b = _repo_pair(tmp_path)
    runner = _CaptureRunner()
    service, _port = _make_service(runner)
    sid = _create_at(service, a)
    assert service._sessions[sid].repo_root == str(a)

    status, _result = service.prompt(sid, {
        "text": "hello", "location": {"directory": str(b)},
    })
    assert status == 202
    sess = service._sessions[sid]
    assert sess.repo_root == str(b)
    assert sess.metadata["workspace_root"] == str(b)

    assert _wait(lambda: service.state(sid).get("state") == "terminal")
    assert runner.calls, "模型未被调用"
    system = runner.calls[0][0]["content"]
    assert runner.calls[0][0]["role"] == "system"
    assert "RULE-B-SENTINEL" in system, "下一轮 system 未采用新根 B 的 rules"
    assert "RULE-A-SENTINEL" not in system, "下一轮 system 仍残留旧根 A 的 rules"


# ============================================================ 2. workspace_root 回退
def test_prompt_workspace_root_field_switches_root(tmp_path):
    a, b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)

    status, _result = service.prompt(sid, {"text": "hello", "workspace_root": str(b)})
    assert status == 202
    sess = service._sessions[sid]
    assert sess.repo_root == str(b)
    assert sess.metadata["workspace_root"] == str(b)
    assert _wait(lambda: service.state(sid).get("state") == "terminal")


# ============================================================ 3. CURRENT_REPO_ROOT
def test_run_turn_model_reads_updated_root(monkeypatch, tmp_path):
    a, b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)
    sess = service._sessions[sid]

    seen: list[str | None] = []

    def _stub_inner(_sess, _mid):
        seen.append(builtin_tools.CURRENT_REPO_ROOT.get())

    monkeypatch.setattr(service, "_run_turn_model_inner", _stub_inner)

    assert service.prompt(sid, {
        "text": "hi", "location": {"directory": str(b)},
    })[0] == 202
    assert _wait(lambda: service.state(sid).get("state") == "terminal")

    # 直接调 turn 起点：钉死它读到的是 prompt 更新后的 sess.repo_root
    service._run_turn_model(sess, "msg_" + "a" * 20)
    assert seen, "桩未被调用"
    assert seen[-1] == str(b), f"turn 起点读到的根不是新根: {seen[-1]!r}"


# ============================================================ 4. 不传 → 不改
def test_prompt_without_root_keeps_existing_root(tmp_path):
    a, _b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)
    sess = service._sessions[sid]
    assert sess.repo_root == str(a)

    assert service.prompt(sid, {"text": "plain"})[0] == 202
    assert sess.repo_root == str(a), "未传根却改动了会话根（旧行为被破坏）"
    assert sess.metadata["workspace_root"] == str(a)
    assert _wait(lambda: service.state(sid).get("state") == "terminal")


# ============================================================ 5. 非法根
def test_prompt_rejects_bad_location(tmp_path):
    a, _b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)
    with pytest.raises(ExecutionError) as excinfo:
        service.prompt(sid, {"text": "x", "location": {"directory": "relative/path"}})
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "location.directory"


def test_prompt_rejects_nonexistent_location(tmp_path):
    a, _b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)
    with pytest.raises(ExecutionError) as excinfo:
        service.prompt(sid, {
            "text": "x", "location": {"directory": str(tmp_path / "nope")},
        })
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "location.directory"


def test_prompt_rejects_bad_workspace_root(tmp_path):
    a, _b = _repo_pair(tmp_path)
    service, _port = _make_service(_CaptureRunner())
    sid = _create_at(service, a)
    with pytest.raises(ExecutionError) as excinfo:
        service.prompt(sid, {"text": "x", "workspace_root": "relative/ws"})
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "workspace_root"
