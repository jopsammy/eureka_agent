"""task 可选续接（``task_id``）：红先证 → 绿。

契约（task 可选续接）：
- ``task`` 工具新增可选 ``task_id``（= 上次 task 返回的 ``child_session_id``）：
  传它则**续接同一 child**（保留前序 messages / tool outputs），不传则新建 child；
  ``task_id`` 优先，``subagent_type`` 仅新建时生效。
- 所有返回 ``child_session_id`` 的 content 同时带 ``task_id`` 别名（向后兼容）。
- 非法 / 不存在 ``task_id`` → typed error（``task_resume_not_found`` /
  ``task_bad_arguments``），**不得静默新建**。
- 终态续接：旧 terminal 只读不动，新 prompt 开新 run（与 ``test_run_revival`` 同口径）。
- 异步臂：默认下续接立即返回 running（content 带 ``task_id``）并登记在途。

红先证（改前）：``task`` schema / ``_run_task`` 不认识 ``task_id`` —— 传了也会
**每次新建 child**，下述 A / C 必失败（见报告的红输出片段）。

时间墙：``conftest.py``（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
纯进程内：真实 ``ExecutionService`` + 内存 truth 面 ``FakeEventPort`` + 脚本 runner，
不跑真实 provider、不重启核。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
from builtin_tools import dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def _response(text: str = "") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


class TextRunner:
    """任何一轮直接返回固定文本（child 秒级到终态，便于同步臂断言）。"""

    def __init__(self, text: str = "child-ok") -> None:
        self.text = text

    def status(self) -> dict:
        return {"mode": "text", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        return _response(text=self.text)


class SlowRunner:
    """首轮 user 以 ``SLOW`` 开头时阻塞到 cancel / deadline（供异步臂观察 running）。"""

    def __init__(self, slow_deadline_s: float = 8.0) -> None:
        self.slow_deadline_s = float(slow_deadline_s)
        self._lock = threading.Lock()

    def status(self) -> dict:
        return {"mode": "slow", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        first_user = next((str(m.get("content") or "") for m in messages
                           if m.get("role") == "user"), "")
        if first_user.startswith("SLOW"):
            deadline = time.monotonic() + self.slow_deadline_s
            while time.monotonic() < deadline:
                if cancel is not None and cancel.is_set():
                    raise ModelCancelled(0, None)
                time.sleep(0.02)
            raise ModelCallError("model_timeout", "slow child never cancelled")
        return _response(text="slow-done")


def _make_service(runner=None) -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-resume", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-resume",
        "EUREKA_MAX_TOOL_ROUNDS": "3",
        "EUREKA_MAX_MODEL_CALLS": "4",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner or TextRunner())
    return service, event_port


def _create(service: ExecutionService, parent_id: str | None = None) -> str:
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}}
    if parent_id is not None:
        body["parentID"] = parent_id
    status, frame = service.create_session(body)
    assert status == 201, frame
    return frame["session_id"]


def _wait(predicate, timeout: float = 10.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _terminal(service: ExecutionService, session_id: str) -> dict:
    def _check():
        frame = service.state(session_id)
        return frame if frame.get("state") == "terminal" else None

    frame = _wait(_check)
    assert frame is not None, f"session {session_id} 未在墙内终态"
    return frame


def _force_sync_task(monkeypatch) -> None:
    monkeypatch.setenv("EUREKA_TASK_ASYNC_DEFAULT", "0")
    monkeypatch.delenv("EUREKA_TASK_MAX_DEPTH", raising=False)


def _force_async_task(monkeypatch) -> None:
    monkeypatch.delenv("EUREKA_TASK_ASYNC_DEFAULT", raising=False)
    monkeypatch.delenv("EUREKA_TASK_MAX_DEPTH", raising=False)


def _dispatch(service, parent, prompt: str, *, task_id: str | None = None,
              subagent_type: str = "general") -> dict:
    payload = {"prompt": prompt, "subagent_type": subagent_type}
    if task_id is not None:
        payload["task_id"] = task_id
    return dispatch_tool("task", json.dumps(payload),
                         context={"service": service, "session": parent})


def _children_of(service: ExecutionService, parent_sid: str) -> list[str]:
    return [sid for sid, sess in list(service._sessions.items())
            if sess.metadata.get("parent_session_id") == parent_sid]


def _user_texts(service: ExecutionService, session_id: str) -> list[str]:
    msgs = service.messages(session_id, after_seq=-1, limit=200)["messages"]
    texts: list[str] = []
    for node in msgs:
        if node.get("role") != "user":
            continue
        for part in node.get("parts") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                value = (part.get("data") or {}).get("text")
                if isinstance(value, str):
                    texts.append(value)
    return texts


def _drain_inflight(parent) -> None:
    parent.halt.set()
    _wait(lambda: builtin_tools._inflight_children_for(parent.session_id) == [],
          timeout=6.0)


# ------------------------------------------------------------------ A：续接同一 child
def test_task_resume_reuses_same_child(monkeypatch):
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    first = _dispatch(service, parent, "first-round")
    assert first["ok"] is True, first
    child_sid = first["content"]["child_session_id"]
    # 输出别名：task_id == child_session_id（向后兼容保留原字段）
    assert first["content"]["task_id"] == child_sid, first["content"]
    assert _terminal(service, child_sid)["state"] == "terminal"

    second = _dispatch(service, parent, "second-round", task_id=child_sid)
    assert second["ok"] is True, second
    assert second["content"]["child_session_id"] == child_sid, second["content"]
    assert second["content"]["task_id"] == child_sid, second["content"]

    # 没有新建 child；同一 child 收到第二次 user message
    assert _children_of(service, parent_sid) == [child_sid]
    texts = _user_texts(service, child_sid)
    assert "first-round" in texts and "second-round" in texts, texts


# ------------------------------------------------------------ B：不传 task_id 仍新建
def test_task_without_task_id_still_creates_new_child(monkeypatch):
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    first = _dispatch(service, parent, "one")
    second = _dispatch(service, parent, "two")
    assert first["ok"] is True and second["ok"] is True, (first, second)
    child1 = first["content"]["child_session_id"]
    child2 = second["content"]["child_session_id"]
    assert child1 != child2, (child1, child2)
    assert first["content"]["task_id"] == child1
    assert second["content"]["task_id"] == child2


# -------------------------------------------------- C：不存在 / 非法 task_id → typed
def test_task_resume_unknown_id_is_typed_error_and_no_new_child(monkeypatch):
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]
    before = _children_of(service, parent_sid)

    result = _dispatch(service, parent, "x", task_id="ses_does_not_exist_xyz")
    assert result["ok"] is False, result
    assert result["error_code"] == "task_resume_not_found", result
    assert _children_of(service, parent_sid) == before, "续接失败不得静默新建 child"


def test_task_resume_empty_id_is_bad_arguments(monkeypatch):
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]
    before = _children_of(service, parent_sid)

    result = _dispatch(service, parent, "x", task_id="")
    assert result["ok"] is False, result
    assert result["error_code"] == "task_bad_arguments", result
    assert _children_of(service, parent_sid) == before, "非法 task_id 不得静默新建 child"


# ------------------------------------------------ D：终态续接 → 旧 terminal 保留 + 新 run
def test_task_resume_after_terminal_opens_new_run(monkeypatch):
    _force_sync_task(monkeypatch)
    service, port = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    first = _dispatch(service, parent, "run-one")
    child_sid = first["content"]["child_session_id"]
    assert _terminal(service, child_sid)["state"] == "terminal"
    assert port.terminal_count(child_sid) == 1
    old_terminal = dict(next(r for r in port.events_for(child_sid)
                             if r["type"] == "session.terminal"))

    second = _dispatch(service, parent, "run-two", task_id=child_sid)
    assert second["ok"] is True, second
    assert second["content"]["child_session_id"] == child_sid

    terminals = [r for r in port.events_for(child_sid)
                 if r["type"] == "session.terminal"]
    assert port.terminal_count(child_sid) == 2, terminals
    # 旧 run 的 terminal 行逐字段不变（只读）
    assert terminals[0] == old_terminal, (terminals[0], old_terminal)
    # 新 run terminal seq 严格前进
    assert int(terminals[1]["seq"]) > int(old_terminal["seq"]), terminals
    # 同一 child 收到两次 user message
    texts = _user_texts(service, child_sid)
    assert "run-one" in texts and "run-two" in texts, texts


# ----------------------------------------------------- E：异步臂续接返回 running + task_id
def test_task_resume_async_returns_running_with_task_id(monkeypatch):
    _force_async_task(monkeypatch)
    service, _ = _make_service(SlowRunner(slow_deadline_s=8.0))
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    # 直建一 idle child（归属父会话），作为续接目标
    child_sid = _create(service, parent_id=parent_sid)

    result = _dispatch(service, parent, "SLOW CHILD nonce=resumeE", task_id=child_sid)
    assert result["ok"] is True, result
    content = result["content"]
    assert content["child_session_id"] == child_sid, content
    assert content["task_id"] == child_sid, content
    assert content["arm"] == "async", content
    assert content["status"] == "running", content
    # 登记进父会话在途注册表
    assert child_sid in builtin_tools._inflight_children_for(parent_sid)
    assert service.state(child_sid)["state"] != "terminal"

    _drain_inflight(parent)
    assert _terminal(service, child_sid)["terminal_reason"] == "interrupted"


# ---------------------------------------------- F：动态 tool spec 暴露续接语义
def test_task_tool_spec_exposes_resume_semantics():
    """模型真正看到的动态 task spec 必须保留 task_id 续接线索（不被 _task_tool_spec 覆盖丢失）。"""
    specs = builtin_tools.build_tool_specs(
        context=None,
        task_subagents=["general", "GN-004", "Geass", "Homura"],
    )
    task = next(spec["function"] for spec in specs
                if spec["function"]["name"] == "task")
    params = task["parameters"]

    # task_id 参数本身在 properties
    assert "task_id" in params["properties"], params["properties"]
    # task description 必须让模型看到续接语义（task_id + RESUME）
    description = task["description"]
    assert "task_id" in description, description
    assert "RESUME" in description.upper(), description
    # subagent_type 描述注明仅新建生效
    sub_desc = params["properties"]["subagent_type"]["description"]
    assert "Only used when creating a new child" in sub_desc, sub_desc


# ---------------------------------------------- G：跨父续接 → forbidden，不静默新建
def test_task_resume_cross_parent_forbidden(monkeypatch):
    """父 A 不得续接父 B 名下的 child：typed ``task_resume_forbidden``，A 不新建、childB 未被 prompt。"""
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_a_sid = _create(service)
    parent_b_sid = _create(service)
    parent_a = service._sessions[parent_a_sid]

    # childB 直接以 parentB 为父出生（create_session 会补 metadata.parent_session_id）
    child_b_sid = _create(service, parent_id=parent_b_sid)
    before_a_children = _children_of(service, parent_a_sid)
    assert before_a_children == [], before_a_children

    result = _dispatch(service, parent_a, "hijack", task_id=child_b_sid)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_resume_forbidden", result
    # A 下不得静默新建 child
    assert _children_of(service, parent_a_sid) == before_a_children
    # childB 未被 prompt（直接创建时尚无 user message，拒绝在 prompt 之前）
    assert _user_texts(service, child_b_sid) == []


# --------------------------------- G：非驻留 child 续接 → 从账本接手（LRU 淘汰后）
def test_task_resume_nonresident_child_is_adopted(monkeypatch):
    """child 被移出内存（模拟 LRU 淘汰）后，用 task_id 续接仍复用同一 child（不新建）。

    说明：``adopt_session`` 按既有契约把内存 ``metadata`` 置空（unify：
    ``test_child_birth_restored_from_ledger_on_adopt`` 断言 ``metadata == {}``），
    因此 **adopt 后不再用 metadata 型 ``_children_of`` 计父下属**（会产生假阴性）；
    改用 durable ``state()["parentID"]`` 校验父锚与「未新建」。
    """
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    first = _dispatch(service, parent, "first-round")
    assert first["ok"] is True, first
    child_sid = first["content"]["child_session_id"]
    assert _terminal(service, child_sid)["state"] == "terminal"
    # 驻留期 metadata 代理可见（adopt 前）
    assert _children_of(service, parent_sid) == [child_sid]

    # 模拟 LRU 淘汰 / 非驻留
    service._sessions.pop(child_sid)
    assert child_sid not in service._sessions

    second = _dispatch(service, parent, "second-round", task_id=child_sid)
    assert second["ok"] is True, second
    assert second["content"]["child_session_id"] == child_sid, second["content"]
    assert second["content"]["task_id"] == child_sid, second["content"]

    # child 从账本接手后重新驻留
    assert child_sid in service._sessions
    # durable 父锚保留（重放可还原）
    assert service.state(child_sid).get("parentID") == parent_sid
    # 同一 child 收到两次 user text
    texts = _user_texts(service, child_sid)
    assert "first-round" in texts and "second-round" in texts, texts
    # 没有新建 child（用 durable parentID 计数，规避 adopt 后 metadata 为空的假阴性）
    linked = [sid for sid in list(service._sessions)
              if sid != parent_sid and service.state(sid).get("parentID") == parent_sid]
    assert linked == [child_sid], linked


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q"]))
