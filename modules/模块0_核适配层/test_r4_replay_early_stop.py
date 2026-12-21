# -*- coding: utf-8 -*-
"""R-4（adapter `/state` 终态回放早停）回归测试。

纯本地：`httpx.MockTransport` fake 核（无真实核 / dev / 桥）。
RED = 不早停时会把 terminal 之后的帧也读入（等价于继续空等 idle 窗口）；
GREEN = `stop_on_type="session.terminal"` 时首个 terminal 帧即停，`drained=True`。
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest

_MODULES = Path(__file__).resolve().parents[1]
if str(_MODULES.parent) not in sys.path:
    sys.path.insert(0, str(_MODULES.parent))
if str(_MODULES) not in sys.path:
    sys.path.insert(0, str(_MODULES))

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_r4_00000000000000000001"


def _terminal(seq=5):
    return {
        "event_id": "evt_r4terminal000000001",
        "aggregate_id": SID,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "data": {
            "session_id": SID,
            "reason": "completed",
            "terminal_seq": seq,
            "terminal_id": "term_r4_0000000001",
            "transaction_id": "txn_r4_0000000001",
            "idempotency_key": "idem_r4_00000001",
            "cause": "run_completed",
            "forced": False,
            "scope_kind": "node",
            "scope_digest": "sha256:" + "a" * 16,
            "cascade_policy": "none",
            "cascade_ordering": "independent",
            "accepted_at": "2026-11-16T10:00:00.000Z",
            "terminal_at": "2026-11-16T10:00:00.010Z",
            "committed_at": "2026-11-16T10:00:00.020Z",
            "confirmed_at": "2026-11-16T10:00:00.030Z",
            "lease_id": "lease_r4_0001",
            "fencing_token": 1,
        },
        "schema_version": 1,
    }


def _status(seq):
    return {
        "event_id": "evt_r4status%09d" % seq,
        "aggregate_id": SID,
        "seq": seq,
        "type": "session.status",
        "durable": True,
        "data": {"session_id": SID, "status": "idle"},
        "schema_version": 1,
    }


def _sse_route(events):
    def _route(request):
        rows = [ev for ev in events if int(ev.get("seq", -1)) > int(
            request.url.params.get("after_seq", "-1"))]
        body = "".join("data: " + json.dumps(r) + "\n\n" for r in rows)
        return httpx.Response(200, text=body,
                              headers={"content-type": "text/event-stream"})
    return _route


class _Fake:
    def __init__(self, routes):
        self.routes = routes

    def handler(self, request):
        route = self.routes.get((request.method, request.url.path))
        if route is None:
            return httpx.Response(404, json={"code": "EUREKA_SESSION_NOT_FOUND"})
        return route(request)


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture
def patched():
    old_transport = kernel.KERNEL_TRANSPORT
    old_cache = dict(kernel._client_cache)
    old_env = __import__("os").environ.get("EUREKA_TX_REPLAY_STOP_ON_TERMINAL")

    def _install(routes):
        kernel._client_cache.clear()
        kernel.KERNEL_TRANSPORT = httpx.MockTransport(_Fake(routes).handler)

    yield _install
    kernel.KERNEL_TRANSPORT = old_transport
    kernel._client_cache.clear()
    kernel._client_cache.update(old_cache)
    import os
    if old_env is None:
        os.environ.pop("EUREKA_TX_REPLAY_STOP_ON_TERMINAL", None)
    else:
        os.environ["EUREKA_TX_REPLAY_STOP_ON_TERMINAL"] = old_env


def test_red_without_stop_reads_trailing_frames(patched):
    """RED：不传 stop_on_type => 继续读 terminal 之后的帧（旧行为）。"""
    patched({("GET", "/api/event"): _sse_route([_terminal(5), _status(6)])})
    events, drained, truncated = _run(kernel._tx_replay_raw_events(SID, 4))
    types = [e.get("type") for e in events]
    assert types == ["session.terminal", "session.status"], types
    assert drained is True and truncated is False


def test_green_stop_on_terminal_short_circuits(patched):
    """GREEN：stop_on_type=session.terminal => 首个 terminal 即停。"""
    patched({("GET", "/api/event"): _sse_route([_terminal(5), _status(6)])})
    events, drained, truncated = _run(
        kernel._tx_replay_raw_events(SID, 4, stop_on_type="session.terminal"))
    assert [e.get("type") for e in events] == ["session.terminal"]
    assert drained is True, "early-stop 后 saw_data_line 仍应使 drained=True"
    assert truncated is False


def test_find_terminal_event_early_stop_returns_target(patched):
    patched({("GET", "/api/event"): _sse_route([_status(4), _terminal(5), _status(6)])})
    raw = _run(kernel._tx_find_terminal_event(SID, 5))
    assert raw.get("type") == "session.terminal"
    assert int(raw.get("seq")) == 5


def test_find_terminal_event_toggle_off_still_returns_target(patched, monkeypatch):
    monkeypatch.setenv("EUREKA_TX_REPLAY_STOP_ON_TERMINAL", "0")
    patched({("GET", "/api/event"): _sse_route([_terminal(5), _status(6)])})
    raw = _run(kernel._tx_find_terminal_event(SID, 5))
    assert raw.get("type") == "session.terminal"


def test_replay_session_events_unaffected(patched):
    """全量 replay 不传 stop_on_type => 语义逐字不变（多帧全部消费）。"""
    patched({("GET", "/api/event"): _sse_route([_terminal(0)])})
    out = _run(kernel.replay_session_events(SID, after_seq=None))
    assert len(out) == 1
    assert out[0].get("type") == "session.terminal"
