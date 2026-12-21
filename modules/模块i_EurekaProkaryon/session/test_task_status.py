"""只读工具 ``task_status``（P3 工具层）：红先证 → 绿。

契约（2026-12-12 委派续接与子会话可观测全面修复 · P3）：
- 新增只读生产工具 ``task_status``（参数 ``{task_id}``）：查询某 child 的
  state / 终态 / 消息数 / 是否有 assistant 产出 / 是否可续接；**不改变会话**。
- 归属校验：``task_id`` 不属于当前父会话 → typed ``task_status_forbidden``
  （不泄漏内容）；``task_id`` 不可用 → ``task_status_not_found``；缺参 →
  ``task_bad_arguments``。

红先证（改前）：``task_status`` 不在 ``ALLOWED_TOOL_NAMES`` → ``dispatch_tool``
返回 ``tool_not_allowed``，下述用例必失败（红）；实现后转绿。

时间墙：``conftest.py``（单例 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
纯进程内：真实 ``ExecutionService`` + 内存 truth 面 ``FakeEventPort`` + 脚本 runner，
不跑真实 provider、不重启核。
"""

from __future__ import annotations

import json
import os
import sys
import time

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
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def _response(text: str = "") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


class TextRunner:
    """任何一轮直接返回固定文本（child 秒级到终态）。"""

    def __init__(self, text: str = "child-ok") -> None:
        self.text = text

    def status(self) -> dict:
        return {"mode": "text", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        return _response(text=self.text)


def _make_service(runner=None) -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-status", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-status",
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


def _status(service, parent, task_id: str) -> dict:
    return dispatch_tool("task_status", json.dumps({"task_id": task_id}),
                         context={"service": service, "session": parent})


# --------------------------------------------------------------- 正常查询
def test_task_status_reports_child_progress(monkeypatch):
    """父同步拉起 child 至 completed → task_status 返回 state/消息数/可续接。"""
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_sid = _create(service)
    parent = service._sessions[parent_sid]

    first = dispatch_tool("task", json.dumps({"prompt": "do", "subagent_type": "general"}),
                          context={"service": service, "session": parent})
    assert first["ok"] is True, first
    child_sid = first["content"]["child_session_id"]
    assert _terminal(service, child_sid)["state"] == "terminal"

    res = _status(service, parent, child_sid)
    assert res["ok"] is True, res
    assert res["name"] == "task_status"
    content = res["content"]
    assert content["task_id"] == child_sid, content
    assert content["state"] == "terminal", content
    assert content["message_count"] >= 1, content
    assert content["has_final_text"] is True, content
    assert content["resumable"] is True, content
    assert "task_id" in content["hint"], content


# --------------------------------------------------------- 跨父 → forbidden
def test_task_status_cross_parent_forbidden(monkeypatch):
    """父 A 查询父 B 名下 child → typed task_status_forbidden（不泄漏内容）。"""
    _force_sync_task(monkeypatch)
    service, _ = _make_service(TextRunner())
    parent_a = service._sessions[_create(service)]
    parent_b_sid = _create(service)
    child_b_sid = _create(service, parent_id=parent_b_sid)

    res = _status(service, parent_a, child_b_sid)
    assert res["ok"] is False, res
    assert res["error_code"] == "task_status_forbidden", res
    # 不泄漏目标内容
    assert "content" not in res or not res.get("content"), res


# ------------------------------------------------------------ 未知 → not_found
def test_task_status_unknown_id_not_found(monkeypatch):
    service, _ = _make_service(TextRunner())
    parent = service._sessions[_create(service)]

    res = _status(service, parent, "ses_does_not_exist_xyz")
    assert res["ok"] is False, res
    assert res["error_code"] == "task_status_not_found", res


# ------------------------------------------------------------ 缺参 → bad_arguments
def test_task_status_missing_arg_bad_arguments(monkeypatch):
    service, _ = _make_service(TextRunner())
    parent = service._sessions[_create(service)]

    res = dispatch_tool("task_status", json.dumps({}),
                        context={"service": service, "session": parent})
    assert res["ok"] is False, res
    assert res["error_code"] == "task_bad_arguments", res


# ------------------------------------------------------------ 工具已登记
def test_task_status_registered_in_production_names():
    assert "task_status" in builtin_tools.ALLOWED_TOOL_NAMES
    assert "task_status" in builtin_tools._PRODUCTION_TOOL_NAMES
