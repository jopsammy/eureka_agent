"""f46 系统环境提示 · P5b 集成/持久化测试（FC7 + 支撑 FC10）。

用与 ``test_kernel_rules_skills.py`` 相同的 in-process ``ExecutionService`` +
``_CaptureRunner`` 真实路径（真实 ``build_system_text`` 装配 + execution turn），
不依赖纯 ``build_system_text`` 单测，验证：

1. ``EUREKA_SYSTEM_HINT=on``：eureka 会话捕获的**首条 system** 含环境提示
   （windows 本机 ``本系统属于 windows 系统…``）；对外 ``/message`` 投影无 system、
   不含提示文本；FakeEventPort 落账事件帧不含提示文本（system 不落 durable）。
2. ``EUREKA_SYSTEM_HINT=off``：同一路径捕获 system 不含提示，投影同样无 system。
3. 默认 scope：治理三族 ``Geass`` 不注入；``general`` 注入。

环境经 ``os.environ`` 设置（``get_system_hint`` 运行期读 ``os.environ``）；
每用例前清 ``prompt_assembly._CACHE``，用例结束恢复 env、再清缓存。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

# 环境提示标志串（windows 本机 os 必为 windows；语言未知/非中文也只是省略“是中文系统”）。
_HINT_MARKERS = ("本系统属于", "本系统是")
_HINT_WINDOWS = "本系统属于 windows 系统"

_EVIDENCE: dict = {
    "module": "f46-system-env-hint",
    "leaf": "P5b",
    "generated_by": os.path.abspath(__file__),
    "cases": [
        "test_eureka_system_hint_on_injected_not_projected",
        "test_eureka_system_hint_off_not_injected",
        "test_default_scope_governance_excluded_general_included",
    ],
    "results": {},
}


def _evidence_path() -> Path:
    root = Path(__file__).resolve().parents[3]
    out_dir = root / "evidence" / "tasks" / "f46" / "channel_a"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / "integration_execution.json"


@pytest.fixture(scope="module", autouse=True)
def _flush_evidence():
    yield
    # 只在本模块三用例齐全且全绿时写标准证据文件，避免红先证（只跑单用例）覆盖绿色证据。
    required = {"on", "off", "scope"}
    if not required.issubset(_EVIDENCE["results"]):
        return
    if any(_EVIDENCE["results"].get(key) != "passed" for key in required):
        return
    try:
        _evidence_path().write_text(
            json.dumps(_EVIDENCE, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


class _CaptureRunner:
    """记录每次模型请求的 messages；返回递增文本（与 kernel 测试同形）。"""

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


def _wait(predicate, timeout: float = 10.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


def _make_service(runner) -> ExecutionService:
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec-syshint", pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-syshint"})
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=cfg, runner=runner)


def _run_one_prompt(agent: str, text: str = "hello"):
    runner = _CaptureRunner()
    service = _make_service(runner)
    status, frame = service.create_session({
        "agent": agent, "model": {"provider": "p", "model_id": "m"},
    })
    assert status == 201, frame
    sid = frame["session_id"]
    assert service.prompt(sid, {"text": text})[0] == 202
    assert _wait(lambda: service.state(sid).get("state") == "terminal"), service.state(sid)
    return runner, service, sid


def _first_system(messages: list[dict]) -> dict | None:
    return next((m for m in messages if m.get("role") == "system"), None)


def _contains_hint(text: str) -> bool:
    return any(marker in text for marker in _HINT_MARKERS)


def _hint_snippet(content: str) -> str:
    for line in content.splitlines():
        if _contains_hint(line):
            return line.strip()
    # 提示被并入更长块时，退化为截取首个标志串起点的一段。
    for marker in _HINT_MARKERS:
        index = content.find(marker)
        if index >= 0:
            return content[index:index + 48].strip()
    return ""


def _projection_text(service: ExecutionService, sid: str) -> str:
    return json.dumps(service.messages(sid, -1, 200), ensure_ascii=False)


def _events_text(service: ExecutionService, sid: str) -> str:
    return json.dumps(service.port.events_for(sid), ensure_ascii=False, default=str)


@pytest.fixture(autouse=True)
def _clear_cache_between_cases():
    prompt_assembly._CACHE.clear()
    try:
        yield
    finally:
        prompt_assembly._CACHE.clear()


def test_eureka_system_hint_on_injected_not_projected():
    """FC7 核心：on → system 首条含提示；投影/事件无 system、无提示文本（FC10）。"""
    prev = os.environ.get("EUREKA_SYSTEM_HINT")
    os.environ["EUREKA_SYSTEM_HINT"] = "on"
    prompt_assembly._CACHE.clear()
    try:
        runner, service, sid = _run_one_prompt("eureka")
    finally:
        if prev is None:
            os.environ.pop("EUREKA_SYSTEM_HINT", None)
        else:
            os.environ["EUREKA_SYSTEM_HINT"] = prev
        prompt_assembly._CACHE.clear()

    assert runner.calls, "captured no model request"
    first = runner.calls[0]
    system = _first_system(first)
    assert system is not None, f"首条应为 system: {[m.get('role') for m in first]}"
    assert first[0]["role"] == "system", [m.get("role") for m in first]
    content = str(system.get("content") or "")
    assert _contains_hint(content), f"on 模式 system 未含环境提示: {content[:200]!r}"
    # windows 本机 os family 确定为 windows（语言部分可能省略）。
    assert _HINT_WINDOWS in content, content[:400]
    assert content.count("本系统属于") == 1, "环境提示应恰好注入一次"

    # 对外投影：无 system role，且整段不含提示文本。
    view = service.messages(sid, -1, 200)
    roles = [row["role"] for row in view["messages"]]
    assert roles and roles[0] == "user", roles
    assert "system" not in roles, roles
    projection = _projection_text(service, sid)
    assert not _contains_hint(projection), "投影不应泄露环境提示文本"

    # FakeEventPort 落账：system 不落 durable，事件帧不含提示文本。
    events = _events_text(service, sid)
    assert not _contains_hint(events), "事件帧不应包含环境提示文本"

    _EVIDENCE["on"] = {
        "agent": "eureka",
        "system_first_role": first[0]["role"],
        "system_contains_hint": True,
        "hint_snippet": _hint_snippet(content),
        "projection_roles": roles,
        "projection_has_system": "system" in roles,
        "projection_contains_hint": _contains_hint(projection),
        "events_contains_hint": _contains_hint(events),
        "passed": True,
    }
    _EVIDENCE["results"]["on"] = "passed"


def test_eureka_system_hint_off_not_injected():
    """off → 同一路径 system 不含提示；投影同样无 system。"""
    prev = os.environ.get("EUREKA_SYSTEM_HINT")
    os.environ["EUREKA_SYSTEM_HINT"] = "off"
    prompt_assembly._CACHE.clear()
    try:
        runner, service, sid = _run_one_prompt("eureka")
    finally:
        if prev is None:
            os.environ.pop("EUREKA_SYSTEM_HINT", None)
        else:
            os.environ["EUREKA_SYSTEM_HINT"] = prev
        prompt_assembly._CACHE.clear()

    assert runner.calls, "captured no model request"
    first = runner.calls[0]
    system = _first_system(first)
    system_content = "" if system is None else str(system.get("content") or "")
    assert not _contains_hint(system_content), system_content[:400]

    view = service.messages(sid, -1, 200)
    roles = [row["role"] for row in view["messages"]]
    assert roles and roles[0] == "user", roles
    assert "system" not in roles, roles
    projection = _projection_text(service, sid)
    assert not _contains_hint(projection)

    events = _events_text(service, sid)
    assert not _contains_hint(events)

    _EVIDENCE["off"] = {
        "agent": "eureka",
        "system_present": system is not None,
        "system_contains_hint": False,
        "projection_roles": roles,
        "projection_has_system": "system" in roles,
        "projection_contains_hint": _contains_hint(projection),
        "events_contains_hint": _contains_hint(events),
        "passed": True,
    }
    _EVIDENCE["results"]["off"] = "passed"


def test_default_scope_governance_excluded_general_included():
    """默认 scope（eureka+subagents）：治理三族 Geass 不注入；general 注入。"""
    prev = os.environ.get("EUREKA_SYSTEM_HINT")
    prev_scope = os.environ.get("EUREKA_SYSTEM_HINT_SCOPE")
    os.environ["EUREKA_SYSTEM_HINT"] = "on"
    os.environ.pop("EUREKA_SYSTEM_HINT_SCOPE", None)  # 走默认 eureka+subagents
    prompt_assembly._CACHE.clear()
    try:
        geass_runner, _geass_service, _geass_sid = _run_one_prompt("Geass")
        general_runner, _general_service, _general_sid = _run_one_prompt("general")
    finally:
        if prev is None:
            os.environ.pop("EUREKA_SYSTEM_HINT", None)
        else:
            os.environ["EUREKA_SYSTEM_HINT"] = prev
        if prev_scope is None:
            os.environ.pop("EUREKA_SYSTEM_HINT_SCOPE", None)
        else:
            os.environ["EUREKA_SYSTEM_HINT_SCOPE"] = prev_scope
        prompt_assembly._CACHE.clear()

    # Geass：捕获请求（若有 system 段）不得因提示出现该文本；无 system 也合法。
    assert geass_runner.calls, "Geass captured no model request"
    geass_system = _first_system(geass_runner.calls[0])
    geass_content = "" if geass_system is None else str(geass_system.get("content") or "")
    assert not _contains_hint(geass_content), geass_content[:400]

    # general：非治理、默认 scope 内 → 必须注入。
    assert general_runner.calls, "general captured no model request"
    general_system = _first_system(general_runner.calls[0])
    assert general_system is not None, "general 应有 system 段（rules/skills）"
    general_content = str(general_system.get("content") or "")
    assert _contains_hint(general_content), general_content[:400]
    assert _HINT_WINDOWS in general_content, general_content[:400]

    _EVIDENCE["scope"] = {
        "default_scope": "eureka+subagents",
        "governance_agent": "Geass",
        "governance_system_present": geass_system is not None,
        "governance_system_contains_hint": _contains_hint(geass_content),
        "general_system_present": general_system is not None,
        "general_system_contains_hint": _contains_hint(general_content),
        "general_hint_snippet": _hint_snippet(general_content),
        "passed": True,
    }
    _EVIDENCE["results"]["scope"] = "passed"
