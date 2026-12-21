"""W3-FIX · `GET /session/status` 必须反映**权威执行态**（service.state(sid)）。

已证缺陷（W3 隔离 e2e）：child 会话 `GET /session/{id}/state` = `busy`
（active_message / in-flight bash），但 `GET /session/status` 对全会话返回 idle。
根因：`_opencode_session_status` 读 `list_sessions()` 行的 `state`（列表行/读模型），
未反映权威执行态 `service.state(sid)`。影响：f34 守卫拿不到 busy 候选 → 不仲裁。

RED 语义（改动前）：用例 1/3 中 list 行 state=idle 而 state()=busy，
`/session/status` 现返回 idle → 断言 busy 失败（RED）。
GREEN 语义（改动后）：逐会话调 `service.state(sid)`；异常/缺失回退列表行 `state`。

器械自检：HTTP 级用例读取真实响应；函数级用例直接断言返回映射。
时间墙：session/conftest.py（单例 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import os
import sys
import threading
import urllib.error
import urllib.request
import json

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from http_api import ExecutionApp, _opencode_session_status, make_server  # noqa: E402


class _StatusService:
    """最小 service 面：list 行与权威 state() 故意可分歧。"""

    def __init__(self, rows, authoritative=None, error_ids=None):
        self._rows = list(rows)
        self._authoritative = dict(authoritative or {})
        self._error_ids = set(error_ids or ())

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        return {"sessions": [dict(r) for r in self._rows], "next_cursor": None}

    def state(self, session_id):
        if session_id in self._error_ids:
            raise RuntimeError("boom")
        return {"session_id": session_id,
                "state": self._authoritative.get(session_id, "idle")}

    # ExecutionApp 构造期需要的可选面
    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def _row(session_id, state):
    return {"session_id": session_id, "state": state}


# ---------------------------------------------------------------------------
# 函数级：权威 state 优先、异常/缺失回退、混合
# ---------------------------------------------------------------------------


def test_status_prefers_authoritative_state_busy():
    """list 行 idle 但 state()=busy → 必须 busy（改前 RED）。"""
    svc = _StatusService(
        rows=[_row("ses_child", "idle")],
        authoritative={"ses_child": "busy"},
    )
    assert _opencode_session_status(svc) == {"ses_child": {"type": "busy"}}


def test_status_idle_when_authoritative_idle():
    svc = _StatusService(rows=[_row("ses_a", "idle")], authoritative={"ses_a": "idle"})
    assert _opencode_session_status(svc) == {"ses_a": {"type": "idle"}}


def test_status_mixed_busy_and_idle():
    svc = _StatusService(
        rows=[_row("ses_busy", "idle"), _row("ses_idle", "idle")],
        authoritative={"ses_busy": "busy", "ses_idle": "idle"},
    )
    assert _opencode_session_status(svc) == {
        "ses_busy": {"type": "busy"},
        "ses_idle": {"type": "idle"},
    }


def test_status_exception_falls_back_to_row_without_crashing():
    """一个坏会话不得打挂整表；异常会话回退列表行 state。"""
    svc = _StatusService(
        rows=[_row("ses_bad", "busy"), _row("ses_ok", "idle")],
        authoritative={"ses_ok": "busy"},
        error_ids={"ses_bad"},
    )
    assert _opencode_session_status(svc) == {
        "ses_bad": {"type": "busy"},   # 回退 list 行 busy
        "ses_ok": {"type": "busy"},    # 权威 busy
    }


def test_status_missing_state_key_falls_back_to_row():
    class _NoState(dict):
        pass

    class _Svc(_StatusService):
        def state(self, session_id):
            return {"session_id": session_id}  # 缺 state 键

    svc = _Svc(rows=[_row("ses_x", "busy")])
    assert _opencode_session_status(svc) == {"ses_x": {"type": "busy"}}


# ---------------------------------------------------------------------------
# HTTP 级：真实路由 /session/status
# ---------------------------------------------------------------------------


class _Cfg:
    instance_id = "w3-status-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


class _HttpService(_StatusService):
    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor"}


@pytest.fixture
def http_stack():
    svc = _HttpService(
        rows=[_row("ses_child", "idle"), _row("ses_other", "idle")],
        authoritative={"ses_child": "busy", "ses_other": "idle"},
    )
    app = ExecutionApp(service=svc, config=_Cfg())
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    stack = {"app": app, "server": server, "thread": thread,
             "host": "127.0.0.1", "port": int(server.server_address[1])}
    try:
        yield stack
    finally:
        try:
            app.stop()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


def _get(stack, path):
    req = urllib.request.Request(f"http://{stack['host']}:{stack['port']}{path}",
                                 method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8"))


def test_http_session_status_reflects_authoritative_busy(http_stack):
    status, body = _get(http_stack, "/session/status")
    assert status == 200, body
    assert body.get("ses_child") == {"type": "busy"}, body
    assert body.get("ses_other") == {"type": "idle"}, body
