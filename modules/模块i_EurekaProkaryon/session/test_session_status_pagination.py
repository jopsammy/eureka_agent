# -*- coding: utf-8 -*-
"""R18 累积超载 · `/session/status` 分页/限量（busy_only / limit / after）规模测试。

先红后绿（RED/GREEN）：
- RED（现状）：1422 会话全量响应 ≈ 74KB，小通道上触发 IncompleteRead（深探不可观测）。
- GREEN（修复）：`busy_only=1` 只返 busy 子集（KB 级）；`limit/after` 支持游标翻页。

断言口径：形状 `{sid: {"type": "busy"|"idle"}}` 与 U0 busy 谓词（type != idle）不变；
默认（无参数）逐字返回全量（向后兼容）。时间墙由 session/conftest.py 兜底。
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from http_api import _opencode_session_status, _trim_session_status  # noqa: E402


def _row(session_id: str, state: str = "idle") -> dict:
    return {"session_id": session_id, "state": state}


class _ScaleService:
    """1422 全量行 + 少量 busy；`list_sessions` 单页返回、`active_session_ids` 权威。"""

    def __init__(self, total: int = 1422, busy: tuple[str, ...] = ("ses_busy_0", "ses_busy_1")):
        self._rows = [_row("ses_%026d" % i) for i in range(total)]
        for sid in busy:
            self._rows.append(_row(sid))
        self._busy = set(busy)
        self.state_calls: list[str] = []

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        return {"sessions": [dict(r) for r in self._rows], "next_cursor": None}

    def active_session_ids(self):
        return set(self._busy), True

    def state(self, session_id):
        self.state_calls.append(session_id)
        return {"session_id": session_id,
                "state": "busy" if session_id in self._busy else "idle"}

    # HTTP app 可选面
    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None

    def healthz(self):
        return {"ok": True, "ready": True, "role": "executor"}


def _size_bytes(obj) -> int:
    return len(json.dumps(obj, ensure_ascii=False).encode("utf-8"))


def test_red_full_response_is_dozens_of_kb():
    """RED：全量 1422 会话响应为数十 KB（>60KB），即 IncompleteRead 的体积来源。"""
    svc = _ScaleService()
    full = _opencode_session_status(svc)
    size = _size_bytes(full)
    print("RED  /session/status FULL bytes=%d entries=%d" % (size, len(full)))
    assert len(full) >= 1422
    assert size > 60_000, "RED 前提不成立：全量响应未达数十 KB（实测=%d）" % size


def test_green_busy_only_is_kb_level():
    """GREEN：busy_only 只返 busy 子集，体积回 KB 级；缺席即 idle（U0 谓词兼容）。"""
    svc = _ScaleService()
    full = _opencode_session_status(svc)
    busy = _opencode_session_status(svc, busy_only=True)
    full_size, busy_size = _size_bytes(full), _size_bytes(busy)
    print("GREEN busy_only bytes=%d entries=%d (vs full=%d/%d)"
          % (busy_size, len(busy), full_size, len(full)))
    assert set(busy) == {"ses_busy_0", "ses_busy_1"}
    assert all(info["type"] == "busy" for info in busy.values())
    assert busy_size < 4096, "busy_only 未回 KB 级：%d" % busy_size
    assert busy_size * 10 < full_size


def test_limit_after_cursor_reconstructs_full_set():
    """limit/after 游标翻页：可无损遍历全集（确定性 sort-by-id）。"""
    svc = _ScaleService(total=57, busy=("ses_busy_0",))
    full_ids = set(_opencode_session_status(svc))
    page_size = 20
    got: list[str] = []
    after = None
    pages = 0
    while True:
        page = _opencode_session_status(svc, limit=page_size, after=after)
        pages += 1
        if not page:
            break
        got.extend(page)
        after = max(page)
        if pages > 100:
            raise AssertionError("分页未收敛")
    assert len(got) == len(full_ids)
    assert set(got) == full_ids
    assert got == sorted(full_ids), "游标翻页应保持 session_id 升序"


def test_trim_default_is_identity():
    """无参数时必须逐字返回原字典（向后兼容形状/顺序）。"""
    original = {"ses_a": {"type": "idle"}, "ses_b": {"type": "busy"}}
    assert _trim_session_status(original) == original
    assert list(_trim_session_status(original)) == list(original)


# ---------------------------------------------------------------------------
# HTTP 级：真实路由参数
# ---------------------------------------------------------------------------

class _Cfg:
    instance_id = "r18-status-pagination-test"
    instance_offset = 0
    port = 0
    aep_control = False
    sse_heartbeat_ms = 120
    sse_max_backlog = 64


@pytest.fixture
def http_stack():
    import threading

    svc = _ScaleService(total=300, busy=("ses_busy_0",))
    app = http_api.ExecutionApp(service=svc, config=_Cfg())
    server = http_api.make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    stack = {"host": "127.0.0.1", "port": int(server.server_address[1])}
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
    import urllib.error
    import urllib.request

    req = urllib.request.Request("http://%s:%d%s" % (stack["host"], stack["port"], path),
                                 method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8"))


def test_http_busy_only_small_and_default_full(http_stack):
    s_full, full = _get(http_stack, "/session/status")
    s_busy, busy = _get(http_stack, "/session/status?busy_only=1")
    s_lim, lim = _get(http_stack, "/session/status?limit=50")
    print("HTTP full=%d busy=%d limit50=%d" % (len(full), len(busy), len(lim)))
    assert s_full == 200 and s_busy == 200 and s_lim == 200
    assert len(full) >= 300
    assert set(busy) == {"ses_busy_0"}
    assert len(lim) == 50
    assert _size_bytes(busy) < _size_bytes(full)


def test_http_invalid_limit_is_400(http_stack):
    status, body = _get(http_stack, "/session/status?limit=0")
    assert status == 400, (status, body)
    assert body.get("code") == "EUREKA_BAD_REQUEST", body
