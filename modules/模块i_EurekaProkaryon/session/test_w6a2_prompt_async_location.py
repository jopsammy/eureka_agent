"""W6-A2 支线K（核逐轮根更新）· prompt_async 别名链路透传 location/workspace_root。

缺口：U0 `send_prompt` POST `/session/:id/prompt_async`，核 `_opencode_prompt_payload`
只映射 parts→text / agent / attachments，丢弃 `location`（与 `workspace_root`），
导致 `execution.prompt` 的逐轮切根逻辑在真实生产路径上收不到根。

覆盖：
1. 直接单测 `_opencode_prompt_payload`：带 location / workspace_root → 原样透传；
   不带 → 不添加键（既有 parts/agent/attachments 行为不变）。
2. 端到端 http_api 路由：POST `/session/:id/prompt_async`（parts 形状）带 location，
   断言 `service.prompt` 收到含 location 的 body（fake service 捕获）。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from errors import ExecutionError  # noqa: E402
from http_api import ExecutionApp, _opencode_prompt_payload, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402


# ------------------------------------------------------------------ fake service
class _FakeService:
    """只承载 prompt_async 映射要用的既有 service 面（不复制业务逻辑）。"""

    def __init__(self) -> None:
        self.sessions: dict[str, dict] = {}
        self.prompts: list[tuple[str, dict]] = []

    def create_session(self, body):
        sid = body.get("session_id") or new_session_id()
        if sid not in self.sessions:
            self.sessions[sid] = {"session_id": sid, "state": "idle", "version": 0}
        return 201, dict(self.sessions[sid])

    def prompt(self, session_id, body):
        if session_id not in self.sessions:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        self.prompts.append((session_id, dict(body)))
        meta = self.sessions[session_id]
        meta["state"] = "busy"
        meta["version"] += 1
        return 202, {"session_id": session_id, "message_id": "msg_" + "0" * 26,
                     "admitted_seq": 0, "delivery": "steer",
                     "admitted_at_ms": int(time.time() * 1000),
                     "state": "busy", "version": meta["version"]}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


class _Cfg:
    instance_id = "w6a2-prompt-async"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


def _start(app) -> dict:
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"app": app, "server": server, "thread": thread,
            "host": "127.0.0.1", "port": int(server.server_address[1])}


def _stop(stack) -> None:
    try:
        stack["app"].stop()
    finally:
        stack["server"].shutdown()
        stack["server"].server_close()
        stack["thread"].join(timeout=5)


@pytest.fixture
def stack():
    service = _FakeService()
    started = _start(ExecutionApp(service=service, config=_Cfg()))
    started["service"] = service
    try:
        yield started
    finally:
        _stop(started)


def _request(stack, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://{stack['host']}:{stack['port']}{path}",
        data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read()


def _create(stack) -> str:
    sid = new_session_id()
    status, raw = _request(stack, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
    })
    assert status == 201, raw
    return sid


# ------------------------------------------------------ 1. 纯映射：location 透传
def test_opencode_prompt_payload_passes_location_through():
    location = {"directory": "/abs/repo_b"}
    mapped = _opencode_prompt_payload({
        "parts": [{"type": "text", "text": "hi"}],
        "agent": "eureka",
        "location": location,
    })
    assert mapped["text"] == "hi"
    assert mapped["agent"] == "eureka"
    assert mapped["location"] == location


def test_opencode_prompt_payload_passes_workspace_root_through():
    mapped = _opencode_prompt_payload({
        "parts": [{"type": "text", "text": "hi"}],
        "workspace_root": "/abs/repo_b",
    })
    assert mapped["workspace_root"] == "/abs/repo_b"


def test_opencode_prompt_payload_omits_root_when_absent():
    mapped = _opencode_prompt_payload({"parts": [{"type": "text", "text": "hi"}]})
    assert "location" not in mapped
    assert "workspace_root" not in mapped
    assert mapped == {"text": "hi"}


# ------------------------------------------------ 2. 端到端路由：service 收到 location
def test_prompt_async_passes_location_to_service(stack):
    sid = _create(stack)
    location = {"directory": "C:/repo/target"}
    status, raw = _request(stack, "POST", f"/session/{sid}/prompt_async", {
        "parts": [{"type": "text", "text": "hello"}],
        "location": location,
    })
    assert status == 204, (status, raw)
    assert raw == b"", raw
    captured_sid, captured_body = stack["service"].prompts[-1]
    assert captured_sid == sid
    assert captured_body.get("location") == location
    assert captured_body.get("text") == "hello"


def test_prompt_async_passes_workspace_root_to_service(stack):
    sid = _create(stack)
    status, raw = _request(stack, "POST", f"/session/{sid}/prompt_async", {
        "parts": [{"type": "text", "text": "hello"}],
        "workspace_root": "C:/repo/target",
    })
    assert status == 204, (status, raw)
    _sid, captured_body = stack["service"].prompts[-1]
    assert captured_body.get("workspace_root") == "C:/repo/target"


def test_prompt_async_without_root_keeps_payload_minimal(stack):
    sid = _create(stack)
    status, raw = _request(stack, "POST", f"/session/{sid}/prompt_async", {
        "parts": [{"type": "text", "text": "hello"}],
    })
    assert status == 204, (status, raw)
    _sid, captured_body = stack["service"].prompts[-1]
    assert "location" not in captured_body
    assert "workspace_root" not in captured_body
    assert captured_body == {"text": "hello"}
