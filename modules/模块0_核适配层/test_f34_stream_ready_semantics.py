# -*- coding: utf-8 -*-
"""F34 W3 fix: SSE ready/ready-blind semantics.

Product blocker: prokaryon `/api/event` sends no `server.connected` ready frame,
so the old guard required an observed frame before `readyAtMs>0` and then
declared "blind" on frame silence -- the exact condition the guard must
arbitrate.  New semantics:

- HTTP 200 SSE connect == ready (`on_connect` sets `readyAtMs`).
- Frame staleness is *not* blindness; session silence is judged by
  `tree_last_activity`.
- Blind only while not connected past connect grace, or when the reader thread
  is dead.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402


# ---------------------------------------------------------------------------
# Fake prokaryon kernel with SSE endpoint
# ---------------------------------------------------------------------------


class SseState:
    def __init__(self) -> None:
        self.mode = "zero"  # zero | hb | disconnect | opencode
        self.stop_event = threading.Event()
        self.sessions = [
            {"session_id": "ses_parent", "parentID": None, "agent": "eureka",
             "state": "busy", "created_at_ms": 1},
            {"session_id": "ses_child", "parentID": "ses_parent", "agent": "eureka",
             "state": "busy", "created_at_ms": 2},
        ]
        self.statuses = {"ses_parent": "busy", "ses_child": "busy"}
        self.terminate_calls = []
        self.sse_connections = 0
        self.hang_window = 1000
        self.base_url = ""


class SseHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: SseState

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        pass

    def _json(self, code: int, payload) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sse(self) -> None:
        state = self.state
        state.sse_connections += 1
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            if state.mode == "disconnect":
                return
            if state.mode == "opencode":
                self.wfile.write(
                    b'data: {"type":"server.connected","properties":{}}\n\n'
                )
                self.wfile.flush()
            while not state.stop_event.wait(0.05):
                if state.mode == "hb":
                    self.wfile.write(b": hb\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def do_GET(self):  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        state = self.state
        if path == "/api/event":
            self._sse()
            return
        if path == "/session":
            self._json(200, {"sessions": state.sessions, "next_cursor": None})
            return
        if path == "/session/status":
            self._json(200, {sid: {"type": t} for sid, t in state.statuses.items()})
            return
        if path.startswith("/session/") and path.endswith("/message"):
            sid = path.split("/")[2]
            if sid == "ses_parent":
                self._json(200, {
                    "session_id": sid,
                    "messages": [{
                        "message_id": "m1", "role": "assistant", "seq": 1,
                        "created_at_ms": 1,
                        "parts": [{
                            "type": "tool", "tool": "task",
                            "state": {"status": "running",
                                      "input": {"hangWindow": state.hang_window},
                                      "metadata": {"sessionId": "ses_child"}},
                        }],
                    }],
                })
            else:
                self._json(200, {"session_id": sid, "messages": []})
            return
        self._json(404, {"code": "EUREKA_NOT_FOUND"})

    def do_POST(self):  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        state = self.state
        if path.startswith("/session/") and path.endswith("/terminate"):
            sid = path.split("/")[2]
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except ValueError:
                payload = {}
            state.terminate_calls.append({"sessionId": sid, "payload": payload})
            state.statuses[sid] = "idle"
            self._json(202, {"accepted": True, "transaction_id": "txn"})
            return
        self._json(404, {"code": "EUREKA_NOT_FOUND"})


@pytest.fixture()
def sse_kernel():
    state = SseState()
    handler = type("SseHandlerInstance", (SseHandler,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.base_url = "http://127.0.0.1:%d" % server.server_address[1]
    try:
        yield state
    finally:
        state.stop_event.set()
        server.shutdown()
        server.server_close()


class FixedClock:
    def __init__(self, now: int) -> None:
        self._now = now

    def now_ms(self) -> int:
        return self._now

    def sleep(self, _seconds: float) -> None:
        pass


def _lease(tmp_path: Path, state: SseState) -> str:
    path = tmp_path / "kernel_instance.json"
    path.write_text(
        json.dumps(
            {
                "state": "ready",
                "actualPort": int(urlparse(state.base_url).port),
                "kernelHost": "127.0.0.1",
                "leaseId": "lease-sse",
            }
        ),
        encoding="utf-8",
    )
    return str(path)


def _guard(tmp_path: Path, state: SseState, *, clock_now: int = 1_000_000,
           sse_grace_ms: int = 5_000, window_ms: int = 400,
           sse_read_timeout_s: float = 45.0):
    cfg = guard_mod.Config(
        lease_path=_lease(tmp_path, state),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=window_ms,
        tick_ms=100,
        grace_ms=0,
        confirm_ms=500,
        stale_factor=3,
        sse_read_timeout_s=sse_read_timeout_s,
        stream_mode=True,
        require_stream=True,
        stream_connect_grace_ms=sse_grace_ms,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_children=False,
        verify_parent_notification=False,
        kernel_protocol="prokaryon",
    )
    return guard_mod.HangGuard(
        cfg,
        clock=FixedClock(clock_now),
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
        death_evidence_provider=lambda: "test_independent_death_evidence",
    )


def _wait(predicate, timeout_s: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


def _stop(guard, state=None) -> None:
    if state is not None:
        state.stop_event.set()  # let the SSE handler close the socket first
    try:
        guard._stop_stream()
    finally:
        guard.stream_state.on_error("test-teardown")


# ---------------------------------------------------------------------------
# 1) 200 connect, zero frames -> ready, silent session terminates
# ---------------------------------------------------------------------------


def test_zero_frame_connect_is_ready_and_terminates(sse_kernel, tmp_path):
    sse_kernel.mode = "zero"
    guard = _guard(tmp_path, sse_kernel)
    try:
        guard.tick(1_000_000)
        assert _wait(lambda: guard.stream_state.snapshot()["connected"])
        snap = guard.stream_state.snapshot()
        assert snap["readyAtMs"] > 0
        assert guard._stream_blind(1_000_000) is None

        decision = guard.tick(1_000_000 + 2_000)
        assert decision.kind == "terminate", decision
        assert decision.target == "ses_child"
        assert sse_kernel.terminate_calls
    finally:
        _stop(guard, sse_kernel)


# ---------------------------------------------------------------------------
# 2) only : hb frames -> ready, heartbeat does not mask session silence
# ---------------------------------------------------------------------------


def test_heartbeat_only_does_not_mask_silence(sse_kernel, tmp_path):
    sse_kernel.mode = "hb"
    guard = _guard(tmp_path, sse_kernel)
    try:
        guard.tick(1_000_000)
        assert _wait(lambda: guard.stream_state.snapshot()["frames"] > 0)
        assert guard.stream_state.snapshot()["readyAtMs"] > 0
        # Heartbeat is not an event; it must not be counted as session activity.
        guard.apply_events(1_000_000)
        assert guard.stats["activity_events"] == 0

        decision = guard.tick(1_000_000 + 2_000)
        assert decision.kind == "terminate", decision
        assert decision.target == "ses_child"
    finally:
        _stop(guard, sse_kernel)


# ---------------------------------------------------------------------------
# 3) transient disconnect within grace is not blind; permanent is blind
# ---------------------------------------------------------------------------


def test_transient_disconnect_within_grace_is_not_blind(sse_kernel, tmp_path):
    guard = _guard(tmp_path, sse_kernel, sse_grace_ms=5_000)
    state = guard.stream_state
    state.on_connect(1_000_000)
    state.on_error("closed", 1_001_000)
    assert guard._stream_blind(1_002_000) is None  # within grace
    state.on_connect(1_002_500)  # recovered
    assert guard._stream_blind(1_002_500) is None
    state.on_error("closed", 1_003_000)
    reason = guard._stream_blind(1_003_000 + 5_001)
    assert reason and "not connected" in reason


def test_disconnect_within_grace_does_not_terminate(sse_kernel, tmp_path):
    guard = _guard(tmp_path, sse_kernel, sse_grace_ms=5_000)
    guard._client = guard_mod.KernelHTTPClient(
        sse_kernel.base_url, protocol="prokaryon"
    )
    guard.refresh_sources(1_000_000)
    guard.resolve_windows(1_000_000)
    state = guard.stream_state
    state.on_connect(1_000_000)
    state.on_error("closed", 1_001_000)
    during = guard.evaluate(1_001_000)
    assert not (during.kind == "terminate" and during.target == "ses_child")
    state.on_connect(1_002_000)  # recovered within grace
    after = guard.evaluate(1_003_500)
    assert after.kind == "terminate"
    assert after.target == "ses_child"


def test_disconnect_no_reconnect_tick_is_undecidable(sse_kernel, tmp_path):
    sse_kernel.mode = "disconnect"
    guard = _guard(tmp_path, sse_kernel, sse_grace_ms=2_000)
    try:
        class DeadReader:
            def is_alive(self):
                return False

        guard.tick(1_000_000)  # endpoint + (would-be) stream
        guard._stop_stream()
        guard._stop_event = threading.Event()  # simulate "not asked to stop"
        guard._stream = DeadReader()  # reader died on its own
        guard._stream_started_at_ms = 1_000_000
        guard.stream_state.on_connect(1_000_000)
        guard.stream_state.on_error("closed", 1_001_000)

        decision = guard.tick(1_000_000 + 10_000)
        assert decision.kind == "undecidable", decision
        assert "blind" in (decision.reason or "")
        assert "not alive" in (decision.reason or "")
        assert sse_kernel.terminate_calls == []
    finally:
        _stop(guard, sse_kernel)


# ---------------------------------------------------------------------------
# 4) opencode server.connected regression
# ---------------------------------------------------------------------------


def test_opencode_server_connected_still_ready(sse_kernel, tmp_path):
    sse_kernel.mode = "opencode"
    guard = _guard(tmp_path, sse_kernel)
    try:
        guard.tick(1_000_000)
        assert _wait(lambda: guard.stream_state.snapshot()["frames"] > 0)
        snap = guard.stream_state.snapshot()
        assert snap["connected"] is True
        assert snap["readyAtMs"] > 0
        assert guard._stream_blind(1_000_000) is None
    finally:
        _stop(guard, sse_kernel)


def test_connect_event_sets_ready_without_frame():
    state = guard_mod.StreamState()
    state.on_connect(123_000)
    snap = state.snapshot()
    assert snap["connected"] is True
    assert snap["readyAtMs"] == 123_000


# ---------------------------------------------------------------------------
# 5) default read timeout > heartbeat; frontier survives reconnect (W6)
# ---------------------------------------------------------------------------


def test_default_sse_read_timeout_is_45s():
    # kernel heartbeat is 15s (config.py:95); 45s = 3x heartbeat margin.
    assert guard_mod.Config().sse_read_timeout_s == 45.0
    args = guard_mod._build_parser().parse_args([])
    assert args.sse_read_timeout == 45.0
    assert guard_mod.config_from_args(args).sse_read_timeout_s == 45.0
    custom = guard_mod._build_parser().parse_args(["--sse-read-timeout", "60"])
    assert guard_mod.config_from_args(custom).sse_read_timeout_s == 60.0


def test_reconnect_does_not_reset_ready_frontier():
    state = guard_mod.StreamState()
    state.on_connect(1_000)
    state.on_frame(1_000)
    state.on_error("heartbeat read gap", 16_000)
    state.on_connect(16_300)  # transient reconnect after ~15s heartbeat gap
    snap = state.snapshot()
    assert snap["connected"] is True
    assert snap["connectedAtMs"] == 16_300
    assert snap["readyAtMs"] == 1_000
    assert snap["readyFrontierMs"] == 1_000


def test_frontier_stable_across_reconnect_reaches_window(sse_kernel, tmp_path):
    sse_kernel.hang_window = 30_000
    guard = _guard(tmp_path, sse_kernel, window_ms=30_000)
    guard._client = guard_mod.KernelHTTPClient(
        sse_kernel.base_url, protocol="prokaryon"
    )
    t0 = 1_000_000
    guard.refresh_sources(t0)
    guard.resolve_windows(t0)
    state = guard.stream_state
    state.on_connect(t0)
    state.on_frame(t0)
    state.on_error("heartbeat read gap", t0 + 15_000)
    state.on_connect(t0 + 15_300)  # old code resets ready frontier here
    guard._stream = object()

    decision = guard.evaluate(t0 + 31_000)
    assert decision.kind == "terminate", decision
    assert decision.target == "ses_child"
    assert guard.stream_state.snapshot()["readyFrontierMs"] == t0


def test_long_disconnect_resets_frontier_but_normal_reconnect_does_not(
    sse_kernel, tmp_path
):
    guard = _guard(tmp_path, sse_kernel, sse_grace_ms=5_000,
                   sse_read_timeout_s=45.0)
    state = guard.stream_state
    state.on_connect(1_000)
    state.on_error("closed", 1_000)  # disconnected, no reconnect
    # Just past grace: blind, but frontier is not reset (normal 15s reconnect).
    short = guard._stream_blind(1_000 + 5_000 + 1_000)
    assert short and "not connected" in short
    assert state.snapshot()["readyFrontierMs"] == 1_000
    # Beyond grace + 2x read timeout: reset frontier for the new stream.
    long_at = 1_000 + 5_000 + 2 * 45_000 + 1_000
    long = guard._stream_blind(long_at)
    assert long and "not connected" in long
    assert state.snapshot()["readyFrontierMs"] == 0
    assert state.snapshot()["readyAtMs"] == 0
