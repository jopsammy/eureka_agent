"""W6-A 支线A（核 python 穿透）红先证单测：会话级工作目录（repo_root）。

覆盖：
1. create_session 接受 location.directory / metadata.workspace_root 并存 repo_root；
   不传时 repo_root 为空且旧行为不变；非法目录 → EUREKA_BAD_REQUEST + details.field。
2. prompt_assembly 双根：workspace root 承载 rules/skills，app root 承载 segment/governance
   （workspace 缺失时回退 app）；切 workspace 后缓存失效。
3. builtin_tools 根上下文：CURRENT_REPO_ROOT 生效（read 命中 workspace 文件）；
   task 子会话继承父 repo_root（location.directory / metadata.workspace_root）。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
import prompt_assembly  # noqa: E402
from builtin_tools import dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402


# ----------------------------------------------------------- fixtures / helpers
def _make_service() -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-w6a", pool=pool)
    config = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-w6a"})
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=object())
    return service, event_port


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(autouse=True)
def _clean_prompt_cache(monkeypatch):
    prompt_assembly._CACHE.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    yield
    prompt_assembly._CACHE.clear()


# ============================================================ 1. create_session
def test_create_session_accepts_location_directory(tmp_path):
    service, port = _make_service()
    status, frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "p", "model_id": "m"},
        "location": {"directory": str(tmp_path)},
    })
    assert status == 201, frame
    sid = frame["session_id"]
    assert service._sessions[sid].repo_root == str(tmp_path)

    created = port.events_for(sid)[0]
    assert created["type"] == "session.created"
    assert created["data"]["workspace_root"] == str(tmp_path)
    assert created["data"]["info"]["metadata"]["workspace_root"] == str(tmp_path)


def test_create_session_accepts_metadata_workspace_root(tmp_path):
    service, _port = _make_service()
    status, frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "p", "model_id": "m"},
        "metadata": {"workspace_root": str(tmp_path)},
    })
    assert status == 201, frame
    assert service._sessions[frame["session_id"]].repo_root == str(tmp_path)


def test_create_session_location_beats_metadata(tmp_path):
    service, _port = _make_service()
    loc = tmp_path / "loc"
    meta = tmp_path / "meta"
    loc.mkdir()
    meta.mkdir()
    status, frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "p", "model_id": "m"},
        "location": {"directory": str(loc)},
        "metadata": {"workspace_root": str(meta)},
    })
    assert status == 201, frame
    assert service._sessions[frame["session_id"]].repo_root == str(loc)


def test_create_session_without_root_keeps_legacy_behavior():
    service, port = _make_service()
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"},
    })
    assert status == 201, frame
    sid = frame["session_id"]
    assert service._sessions[sid].repo_root == ""
    created = port.events_for(sid)[0]
    assert created["data"].get("workspace_root") is None
    info_metadata = ((created["data"].get("info") or {}).get("metadata")) or {}
    assert "workspace_root" not in info_metadata


@pytest.mark.parametrize("bad", ["relative/path"])
def test_create_session_rejects_bad_location(bad):
    service, _port = _make_service()
    with pytest.raises(ExecutionError) as excinfo:
        service.create_session({
            "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"},
            "location": {"directory": bad},
        })
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "location.directory"


def test_create_session_rejects_nonexistent_location(tmp_path):
    service, _port = _make_service()
    with pytest.raises(ExecutionError) as excinfo:
        service.create_session({
            "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"},
            "location": {"directory": str(tmp_path / "nope")},
        })
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "location.directory"


def test_create_session_rejects_bad_metadata_workspace_root():
    service, _port = _make_service()
    with pytest.raises(ExecutionError) as excinfo:
        service.create_session({
            "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"},
            "metadata": {"workspace_root": "relative/meta"},
        })
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert excinfo.value.details["field"] == "metadata.workspace_root"


# ============================================================ 2. prompt_assembly
def _make_dual_root(tmp_path: Path):
    app = tmp_path / "app"
    workspace = tmp_path / "workspace"
    # app root：agent 人设（治理）+ 档位段
    _write(app / "modules" / "模块3_控制面闸门" / "agent_config" / "Geass" / "Geass_prompt.md",
           "APP-GOVERNANCE-SENTINEL")
    _write(app / "active.md", "APP-SEGMENT-SENTINEL")
    # workspace root：rules / skills
    _write(workspace / ".eureka" / "rules" / "rules-x.md", "WORKSPACE-RULE-AAA")
    _write(workspace / ".eureka" / "skills" / "demo" / "SKILL.md",
           "---\nname: demo-skill\ndescription: Workspace demo skill\n---\nbody\n")
    cfg = ExecConfig(
        repo_root=str(app),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        prompt_segment_path="active.md",
    )
    return app, workspace, cfg


def test_dual_root_uses_workspace_rules_and_app_fallbacks(tmp_path):
    app, workspace, cfg = _make_dual_root(tmp_path)
    sess = SimpleNamespace(agent="Geass", repo_root=str(workspace))
    text = build_system_text(sess, cfg)
    assert text, "system 文本为空"
    assert "WORKSPACE-RULE-AAA" in text
    assert "APP-GOVERNANCE-SENTINEL" in text  # workspace 缺失 → 回退 app
    assert "APP-SEGMENT-SENTINEL" in text     # workspace 缺失 → 回退 app
    assert "Workspace demo skill" in text


def test_dual_root_cache_invalidates_when_workspace_changes(tmp_path):
    app, workspace_a, cfg = _make_dual_root(tmp_path)
    workspace_b = tmp_path / "workspace_b"
    _write(workspace_b / ".eureka" / "rules" / "rules-y.md", "WORKSPACE-RULE-BBB")

    sess = SimpleNamespace(agent="Geass", repo_root=str(workspace_a))
    first = build_system_text(sess, cfg)
    assert "WORKSPACE-RULE-AAA" in first

    # 同一 sess 改 repo_root → 指纹必须纳入 workspace root 从而失效缓存
    sess.repo_root = str(workspace_b)
    second = build_system_text(sess, cfg)
    assert "WORKSPACE-RULE-BBB" in second, "切仓库后缓存未失效（仍返回旧 workspace）"
    assert "WORKSPACE-RULE-AAA" not in second
    assert "APP-GOVERNANCE-SENTINEL" in second
    assert app  # 保持 app 引用，明确回退来源


# ============================================================ 3. builtin_tools
def test_read_uses_current_repo_root(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "hello.txt").write_text("HELLO-WORKSPACE", encoding="utf-8")

    token = builtin_tools.CURRENT_REPO_ROOT.set(str(workspace))
    try:
        result = dispatch_tool(
            "read", json.dumps({"path": "hello.txt"}),
            context={"session": SimpleNamespace(agent="eureka")},
        )
    finally:
        builtin_tools.CURRENT_REPO_ROOT.reset(token)

    assert result["ok"] is True, result
    assert result["content"]["text"] == "HELLO-WORKSPACE"


class _FakeTaskService:
    def __init__(self) -> None:
        self.created: list[dict] = []

    def create_session(self, body):
        self.created.append(body)
        return 201, {"session_id": "ses_fake_child_000000000000"}

    def prompt(self, child_sid, body):
        return 202, {}


def test_task_child_inherits_parent_repo_root(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    service = _FakeTaskService()
    parent = SimpleNamespace(
        repo_root=str(workspace),
        session_id="ses_parent_0000000000000",
        model={"provider": "p", "model_id": "m"},
        metadata={},
        halt=threading.Event(),
    )
    try:
        result = dispatch_tool(
            "task",
            json.dumps({"prompt": "child task", "subagent_type": "general"}),
            context={"service": service, "session": parent},
        )
    finally:
        parent.halt.set()

    assert result["ok"] is True, result
    assert service.created, "create_session 未被调用"
    body = service.created[0]
    assert body["metadata"]["workspace_root"] == str(workspace)
    assert body["location"]["directory"] == str(workspace).replace("\\", "/")
    assert result["content"]["arm"] == "async"

    # 清理在途登记（守护线程随 halt 置位退出）
    deadline = __import__("time").monotonic() + 6.0
    while (__import__("time").monotonic() < deadline
           and builtin_tools._inflight_children_for(parent.session_id)):
        __import__("time").sleep(0.02)
