# -*- coding: utf-8 -*-
"""F34 WP-B prokaryon adapter tests (tail-first: RED before, GREEN after).

Covers:
- inventory `{sessions:[...]}` with `session_id` -> `id`; local parentID tree.
- missing `/children` / `/permission` / `/question` -> empty set (no SourceUnavailable).
- `/session/{id}/message` prokaryon shape; tool part carries hangWindow.
- terminate V2 payload, 202 accepted + poll idle, 409 idempotent.
- classify_event prokaryon activity mapping + `aggregate_id` session extraction.
- optional time_wall_grant hook (no hard dependency).
"""

from __future__ import annotations

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402


# ---------------------------------------------------------------------------
# Fake prokaryon kernel (HTTP only; no dev stack, no network egress)
# ---------------------------------------------------------------------------


class ProkaryonState:
    def __init__(self) -> None:
        self.sessions = [
            {
                "session_id": "ses_root",
                "parentID": None,
                "agent": "eureka",
                "state": "busy",
                "created_at_ms": 1,
            },
            {
                "session_id": "ses_child",
                "parentID": "ses_root",
                "agent": "eureka",
                "state": "busy",
                "created_at_ms": 2,
            },
        ]
        self.statuses = {"ses_root": "busy", "ses_child": "busy"}
        self.terminate_calls = []
        self.terminate_mode = "accept"  # accept | conflict
        self.terminate_terminal_ref = None
        self.confirm_busy_polls = 0
        self.pending_busy = {}
        self.children_hits = 0
        self.permission_hits = 0
        self.question_hits = 0
        self.session_list_calls = 0
        self.paginate = False
        self.base_url = ""

    def add_session(self, session_id: str, parent_id: str | None = None,
                    agent: str = "eureka", state: str = "busy") -> None:
        self.sessions.append(
            {
                "session_id": session_id,
                "parentID": parent_id,
                "agent": agent,
                "state": state,
                "created_at_ms": len(self.sessions) + 1,
            }
        )
        self.statuses[session_id] = state

    def messages_for(self, session_id: str) -> dict:
        if session_id != "ses_parent":
            return {"session_id": session_id, "messages": []}
        return {
            "session_id": session_id,
            "messages": [
                {
                    "message_id": "msg_1",
                    "role": "assistant",
                    "seq": 1,
                    "created_at_ms": 10,
                    "parts": [
                        {
                            "type": "tool",
                            "tool": "task",
                            "state": {
                                "status": "running",
                                "input": {"hangWindow": 1500},
                                "metadata": {"sessionId": "ses_child"},
                            },
                        }
                    ],
                }
            ],
        }


class ProkaryonHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: ProkaryonState

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        pass

    def _json(self, code: int, payload) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return {}

    def do_GET(self):  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        state = self.state
        if path == "/session":
            state.session_list_calls += 1
            if state.paginate:
                query = parse_qs(urlparse(self.path).query)
                cursor = (query.get("cursor") or [None])[0]
                if not cursor:
                    self._json(200, {"sessions": state.sessions[:1], "next_cursor": "c1"})
                else:
                    self._json(200, {"sessions": state.sessions[1:], "next_cursor": None})
                return
            self._json(200, {"sessions": state.sessions, "next_cursor": None})
            return
        if path == "/session/status":
            status = {}
            for sid, t in state.statuses.items():
                if state.pending_busy.get(sid, 0) > 0:
                    state.pending_busy[sid] -= 1
                    status[sid] = {"type": "busy"}
                else:
                    status[sid] = {"type": t}
            self._json(200, status)
            return
        if path.startswith("/session/") and path.endswith("/message"):
            sid = path.split("/")[2]
            self._json(200, state.messages_for(sid))
            return
        if path.startswith("/session/") and path.endswith("/children"):
            state.children_hits += 1
            self._json(404, {"code": "EUREKA_NOT_FOUND"})
            return
        if path == "/permission":
            state.permission_hits += 1
            self._json(404, {"code": "EUREKA_NOT_FOUND"})
            return
        if path == "/question":
            state.question_hits += 1
            self._json(404, {"code": "EUREKA_NOT_FOUND"})
            return
        self._json(404, {"code": "EUREKA_NOT_FOUND"})

    def do_POST(self):  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        state = self.state
        if path.startswith("/session/") and path.endswith("/terminate"):
            sid = path.split("/")[2]
            body = self._read_json()
            state.terminate_calls.append({"sessionId": sid, "payload": body})
            version = body.get("schema_version")
            if not isinstance(version, str) or not version.startswith("1."):
                self._json(415, {"code": "TX_SCHEMA_UNSUPPORTED"})
                return
            body_session = body.get("session_id")
            if body_session is not None and body_session != sid:
                self._json(400, {"code": "TX_INVALID_SCOPE",
                                 "message": "body.session_id 与路径不一致"})
                return
            requester = body.get("requester")
            if (
                not isinstance(requester, dict)
                or requester.get("kind") not in ("user", "system", "governance", "subagent")
                or not isinstance(requester.get("actor_id"), str)
                or not requester.get("actor_id")
            ):
                self._json(400, {"code": "TX_INVALID_SCOPE", "message": "requester 缺失"})
                return
            if state.terminate_mode == "conflict":
                state.statuses[sid] = "idle"
                self._json(409, {"code": "TX_CONFLICT_TERMINAL_CONFIRMED"})
                return
            state.statuses[sid] = "idle"
            state.pending_busy[sid] = int(state.confirm_busy_polls)
            self._json(202, {"accepted": True, "transaction_id": "txn_1",
                             "terminal_ref": state.terminate_terminal_ref})
            return
        self._json(404, {"code": "EUREKA_NOT_FOUND"})


@pytest.fixture()
def fake_kernel():
    state = ProkaryonState()
    handler = type("HandlerInstance", (ProkaryonHandler,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.base_url = "http://127.0.0.1:%d" % server.server_address[1]
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()


def _client(state: ProkaryonState, **kwargs):
    return guard_mod.KernelHTTPClient(state.base_url, **kwargs)


# ---------------------------------------------------------------------------
# B1 inventory + local parentID tree
# ---------------------------------------------------------------------------


def test_inventory_autodetect_and_local_tree(fake_kernel):
    client = _client(fake_kernel)
    rows = client.list_sessions()
    ids = sorted(row["id"] for row in rows)
    assert ids == ["ses_child", "ses_root"]
    by_id = {row["id"]: row for row in rows}
    assert by_id["ses_child"]["parentID"] == "ses_root"
    assert by_id["ses_root"]["parentID"] is None

    # children endpoint is absent on prokaryon -> empty set, never a 404 raise.
    assert client.children("ses_root") == []
    assert fake_kernel.children_hits == 0


def test_inventory_pagination_follows_cursor(fake_kernel):
    fake_kernel.paginate = True
    client = _client(fake_kernel, protocol="prokaryon")
    rows = client.list_sessions()
    assert sorted(row["id"] for row in rows) == ["ses_child", "ses_root"]


# ---------------------------------------------------------------------------
# B2 missing capability surfaces -> empty set
# ---------------------------------------------------------------------------


def test_missing_permission_question_return_empty(fake_kernel):
    client = _client(fake_kernel, protocol="prokaryon")
    assert client.pending_permissions() == []
    assert client.pending_questions() == []


# ---------------------------------------------------------------------------
# B3 messages shape + hangWindow
# ---------------------------------------------------------------------------


class FakeClock:
    def now_ms(self) -> int:
        return 1_000

    def sleep(self, _seconds: float) -> None:
        pass


def _make_guard(tmp_path, client):
    cfg = guard_mod.Config(
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=900_000,
    )
    gd = guard_mod.HangGuard(cfg, clock=FakeClock())
    gd._client = client
    return gd


def test_messages_prokaryon_shape_and_hang_window(fake_kernel, tmp_path):
    client = _client(fake_kernel, protocol="prokaryon")
    messages = client.messages("ses_parent")
    assert isinstance(messages, list) and messages
    parts = messages[0]["parts"]
    assert parts and parts[0]["type"] == "tool"

    gd = _make_guard(tmp_path, client)
    entry = guard_mod.SessionEntry(session_id="ses_child", parent_id="ses_parent")
    gd.registry["ses_child"] = entry
    assert gd._resolve_window(entry, 1_000) is True
    assert entry.window_ms == 1500
    assert entry.window_source == "task-part"


# ---------------------------------------------------------------------------
# B4 terminate V2 + 202 poll idle + 409 idempotent
# ---------------------------------------------------------------------------


def test_terminate_v2_payload_accepted_and_idle(fake_kernel):
    client = _client(fake_kernel, protocol="prokaryon")
    receipt = client.terminate("ses_child", 1500)
    assert receipt["accepted"] is True
    assert receipt["confirmed"] is True
    assert receipt["state"] == "idle"
    assert receipt["status_code"] == 202

    payload = fake_kernel.terminate_calls[-1]["payload"]
    assert payload["schema_version"].startswith("1.")
    assert isinstance(payload["request_id"], str) and payload["request_id"]
    assert payload["scope"] == {"kind": "subtree", "root_id": "ses_child"}
    assert payload["cascade"]["on_missing"] == "fail_closed"
    assert payload["reason"] in ("user_cancel", "system")
    assert payload["requester"] == {"kind": "system", "actor_id": "f34e"}
    assert payload["session_id"] == "ses_child"
    assert client.status()["ses_child"]["type"] == "idle"


def test_terminate_without_requester_is_rejected_400(fake_kernel):
    """RED-first contract probe: prokaryon router rejects a missing requester."""
    client = _client(fake_kernel, protocol="prokaryon")
    with pytest.raises(guard_mod.KernelHTTPError) as excinfo:
        client.request(
            "POST",
            "/session/ses_child/terminate",
            payload={
                "schema_version": "1.0.0",
                "request_id": "req-no-requester",
                "scope": {"kind": "subtree", "root_id": "ses_child"},
                "cascade": {
                    "policy": "all_in_scope",
                    "ordering": "children_first",
                    "on_missing": "fail_closed",
                    "on_late_child": "inherit_and_block_parent_confirm",
                },
                "reason": "system",
            },
        )
    assert excinfo.value.status == 400
    assert "requester" in (excinfo.value.detail or "")


def test_terminate_409_is_idempotent(fake_kernel):
    fake_kernel.terminate_mode = "conflict"
    client = _client(fake_kernel, protocol="prokaryon")
    receipt = client.terminate("ses_child", 1500)
    assert receipt["accepted"] is True
    assert receipt["idempotent"] is True
    assert receipt["status_code"] == 409


def test_legacy_terminate_payload_rejected_with_415(fake_kernel):
    client = _client(fake_kernel, protocol="prokaryon")
    with pytest.raises(guard_mod.KernelHTTPError) as excinfo:
        client.request(
            "POST",
            "/session/ses_child/terminate",
            payload={"mode": "subtree", "reason": "hung", "silenceMs": 1500},
        )
    assert excinfo.value.status == 415


# ---------------------------------------------------------------------------
# B5 classify_event: prokaryon activity + aggregate_id
# ---------------------------------------------------------------------------


def test_classify_event_prokaryon_activity():
    cases = [
        ({"type": "part.text.delta", "properties": {"sessionID": "ses_a"}}, True),
        ({"type": "part.reasoning.delta", "properties": {"sessionID": "ses_a"}}, True),
        ({"type": "tool.call", "properties": {"sessionID": "ses_a"}}, True),
        ({"type": "tool.result", "properties": {"sessionID": "ses_a"}}, True),
        ({"type": "session.status", "properties": {"sessionID": "ses_a"}}, False),
    ]
    for event, expected in cases:
        obs = guard_mod.classify_event(event)
        assert obs.activity is expected, (event, obs)


def test_classify_event_prefers_aggregate_id():
    obs = guard_mod.classify_event(
        {"type": "part.text.delta", "aggregate_id": "ses_agg", "data": {}}
    )
    assert obs.activity is True
    assert obs.session_id == "ses_agg"


# ---------------------------------------------------------------------------
# D5 grant hook (real integration with time_wall_grant; optional dependency)
# ---------------------------------------------------------------------------


def test_grant_hook_missing_module_is_noop(monkeypatch):
    monkeypatch.setattr(guard_mod, "_TIME_WALL_GRANT", None, raising=False)
    monkeypatch.setattr(guard_mod, "_TIME_WALL_GRANT_TRIED", True, raising=False)
    assert guard_mod._hang_grant_deadline_ms("ses_no_grant") is None


def test_grant_hook_active_grant_extends(tmp_path, monkeypatch):
    import time_wall_grant as twg

    monkeypatch.setenv(twg.GRANT_PATH_ENV, str(tmp_path / "grants.json"))
    grant = twg.issue_grant(
        session_id="ses_granted",
        wall=twg.WALL_HANG,
        command_digest=twg.command_digest("sleep 600"),
        timeout_s=120.0,
        request_id="req-1",
        ttl_ms=60_000,
        actor="test",
        reason="unit",
    )
    expires = int(grant["expires_at_ms"])
    assert guard_mod._hang_grant_deadline_ms("ses_granted") == expires
    assert guard_mod._hang_grant_deadline_ms("ses_granted", now_ms=expires - 1) == expires


def test_grant_hook_no_grant_returns_none(tmp_path, monkeypatch):
    import time_wall_grant as twg

    monkeypatch.setenv(twg.GRANT_PATH_ENV, str(tmp_path / "grants.json"))
    assert guard_mod._hang_grant_deadline_ms("ses_unrelated") is None


def test_grant_hook_expired_falls_back_to_default(tmp_path, monkeypatch):
    import time_wall_grant as twg

    monkeypatch.setenv(twg.GRANT_PATH_ENV, str(tmp_path / "grants.json"))
    grant = twg.issue_grant(
        session_id="ses_expired",
        wall=twg.WALL_HANG,
        command_digest=twg.command_digest("sleep 600"),
        timeout_s=120.0,
        request_id="req-exp",
        ttl_ms=1,
        actor="test",
        reason="unit",
    )
    expires = int(grant["expires_at_ms"])
    assert guard_mod._hang_grant_deadline_ms("ses_expired", now_ms=expires + 1) is None


# ---------------------------------------------------------------------------
# Protocol switch + prokaryon evaluate path
# ---------------------------------------------------------------------------


class FixedClock:
    def __init__(self, now: int = 0) -> None:
        self._now = now

    def now_ms(self) -> int:
        return self._now

    def sleep(self, _seconds: float) -> None:
        pass


class StepClock:
    """Advances on sleep so confirm loops terminate deterministically."""

    def __init__(self, now: int = 0) -> None:
        self._now = now

    def now_ms(self) -> int:
        return self._now

    def sleep(self, seconds: float) -> None:
        self._now += int(seconds * 1000)


def _eval_guard(tmp_path, state, *, protocol="prokaryon", window_ms=200):
    client = guard_mod.KernelHTTPClient(state.base_url, protocol=protocol)
    cfg = guard_mod.Config(
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=window_ms,
        tick_ms=100,
        grace_ms=0,
        confirm_ms=500,
        stream_mode=False,
        require_stream=False,
        verify_children=False,
        verify_parent_notification=False,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        kernel_protocol=protocol,
    )
    gd = guard_mod.HangGuard(cfg, clock=FixedClock())
    gd._client = client
    return gd, client


def _seed_parent_child(state):
    state.sessions = [
        {
            "session_id": "ses_parent",
            "parentID": None,
            "agent": "eureka",
            "state": "busy",
            "created_at_ms": 1,
        },
        {
            "session_id": "ses_child",
            "parentID": "ses_parent",
            "agent": "eureka",
            "state": "busy",
            "created_at_ms": 2,
        },
    ]
    state.statuses = {"ses_parent": "busy", "ses_child": "busy"}


def test_cli_kernel_protocol_prokaryon():
    args = guard_mod._build_parser().parse_args(["--kernel-protocol", "prokaryon"])
    cfg = guard_mod.config_from_args(args)
    assert cfg.kernel_protocol == "prokaryon"


def test_config_kernel_protocol_wired_into_client(fake_kernel, tmp_path):
    port = int(urlparse(fake_kernel.base_url).port)
    (tmp_path / "kernel_instance.json").write_text(
        json.dumps(
            {
                "state": "ready",
                "actualPort": port,
                "kernelHost": "127.0.0.1",
                "leaseId": "lease-test",
            }
        ),
        encoding="utf-8",
    )
    cfg = guard_mod.Config(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        kernel_protocol="prokaryon",
        stream_mode=False,
        require_stream=False,
    )
    gd = guard_mod.HangGuard(
        cfg, clock=FixedClock(), rss_probe=lambda: 100, avail_probe=lambda: 20_000
    )
    endpoint = gd._resolve_endpoint()
    assert endpoint is not None
    assert gd._client is not None
    assert gd._client.protocol == "prokaryon"


def test_auto_protocol_fixes_after_list_sessions(fake_kernel):
    client = _client(fake_kernel)
    assert client.protocol == "opencode"  # not yet detected
    rows = client.list_sessions()
    assert rows
    assert client.protocol == "prokaryon"


def test_prokaryon_evaluate_never_falls_back_to_opencode(fake_kernel, tmp_path, monkeypatch):
    import time_wall_grant as twg

    monkeypatch.setenv(twg.GRANT_PATH_ENV, str(tmp_path / "grants.json"))
    _seed_parent_child(fake_kernel)
    gd, client = _eval_guard(tmp_path, fake_kernel)
    gd.refresh_sources(1_000)
    assert client.protocol == "prokaryon"
    gd.resolve_windows(1_000)
    decision = gd.evaluate(1_000 + 2_500)  # child window=1500 -> stale
    assert decision.kind == "terminate"
    assert decision.target == "ses_child"
    # onboarding used only the prokaryon surfaces: no 404 capability probes.
    assert fake_kernel.children_hits == 0
    assert fake_kernel.permission_hits == 0
    assert fake_kernel.question_hits == 0


def test_grant_hook_suppresses_then_expires_in_evaluate(fake_kernel, tmp_path, monkeypatch):
    import time_wall_grant as twg

    monkeypatch.setenv(twg.GRANT_PATH_ENV, str(tmp_path / "grants.json"))
    _seed_parent_child(fake_kernel)
    gd, _client_ = _eval_guard(tmp_path, fake_kernel, window_ms=200)

    grant = twg.issue_grant(
        session_id="ses_child",
        wall=twg.WALL_HANG,
        command_digest=twg.command_digest("sleep 600"),
        timeout_s=120.0,
        request_id="req-eval",
        ttl_ms=60_000,
        actor="test",
        reason="unit",
    )
    expires = int(grant["expires_at_ms"])
    seeded = expires - 3_000
    gd.refresh_sources(seeded)
    gd.resolve_windows(seeded)

    before = gd.evaluate(expires - 1_000)  # past 1500ms window, grant still active
    assert not (before.kind == "terminate" and before.target == "ses_child")

    after = gd.evaluate(expires + 1_000)  # grant expired -> default window
    assert after.kind == "terminate"
    assert after.target == "ses_child"


# ---------------------------------------------------------------------------
# W5: kernel terminate cancelReason synthesis + confirm heartbeat freshness
# ---------------------------------------------------------------------------


def _read_events(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _terminate_guard(tmp_path, state, clock, *, confirm_ms=8_000):
    client = guard_mod.KernelHTTPClient(
        state.base_url, protocol="prokaryon", terminate_poll_timeout_s=0.0
    )
    cfg = guard_mod.Config(
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=400,
        tick_ms=1_000,
        grace_ms=0,
        confirm_ms=confirm_ms,
        stale_factor=3,
        stream_mode=False,
        require_stream=False,
        verify_children=False,
        verify_parent_notification=False,
        scope_directory=None,
        kernel_protocol="prokaryon",
    )
    gd = guard_mod.HangGuard(
        cfg, clock=clock, rss_probe=lambda: 100, avail_probe=lambda: 20_000,
        death_evidence_provider=lambda: "test_independent_death_evidence",
    )
    gd._client = client
    gd.refresh_sources(clock.now_ms())
    gd.resolve_windows(clock.now_ms())
    return gd


def test_kernel_terminate_synthesizes_cancel_reason_and_fresh_heartbeat(
    fake_kernel, tmp_path
):
    _seed_parent_child(fake_kernel)
    fake_kernel.confirm_busy_polls = 10  # ~5s of confirming (StepClock 0.5s/sleep)
    clock = StepClock(1_000_000)
    gd = _terminate_guard(tmp_path, fake_kernel, clock)
    entry = gd.registry["ses_child"]
    decision = guard_mod.Decision(
        kind="terminate", target="ses_child", silence_ms=8518
    )

    result = gd.terminate_session(entry, decision, clock.now_ms())
    assert result["confirmed"] is True

    events = _read_events(gd.config.events_path)
    terminated = [
        e for e in events
        if e.get("kind") == "arbitration" and e.get("status") == "terminated"
    ]
    assert terminated, events
    cancel = terminated[-1].get("cancelReason") or {}
    assert cancel["reason"] == "hung"
    assert cancel["sessionId"] == "ses_child"
    assert cancel["silenceMs"] == 8518
    assert cancel["source"] == "arbiter"
    terminal = cancel["terminal"]
    assert terminal["frameId"].startswith("f34d_")
    assert terminal["targetSessionId"] == "ses_child"
    assert terminal["parentSessionId"] == "ses_parent"
    assert terminal["actor"] == "guard"
    assert terminal["state"] == "failed"
    assert terminal["cause"] == "arbitrated"

    parent_notes = [e for e in events if e.get("kind") == "parent_notification"]
    assert parent_notes
    assert parent_notes[-1]["cancelReason"]["source"] == "arbiter"
    assert parent_notes[-1]["cancelReason"]["terminal"]["cause"] == "arbitrated"

    # Long confirm must keep heartbeat fresh (real writes, no fabrication).
    fresh = guard_mod.check_freshness(
        gd.config.heartbeat_path,
        tick_ms=1_000,
        stale_factor=3,
        at_ms=clock.now_ms(),
        pid=os.getpid(),
    )
    assert fresh["state"] == "fresh", fresh
    with open(gd.config.heartbeat_path, "r", encoding="utf-8") as handle:
        heartbeat = json.load(handle)
    assert heartbeat["asOfMs"] == clock.now_ms()
    assert heartbeat.get("confirmSessionId") == "ses_child"


def test_cancel_reason_frame_id_prefers_kernel_terminal_ref(fake_kernel, tmp_path):
    _seed_parent_child(fake_kernel)
    fake_kernel.terminate_terminal_ref = {"terminal_id": "trm_123"}
    clock = StepClock(1_000_000)
    gd = _terminate_guard(tmp_path, fake_kernel, clock, confirm_ms=500)
    entry = gd.registry["ses_child"]
    decision = guard_mod.Decision(
        kind="terminate", target="ses_child", silence_ms=2000
    )

    gd.terminate_session(entry, decision, clock.now_ms())
    events = _read_events(gd.config.events_path)
    terminated = [
        e for e in events
        if e.get("kind") == "arbitration" and e.get("status") == "terminated"
    ]
    assert terminated
    cancel = terminated[-1]["cancelReason"]
    assert cancel["terminal"]["frameId"] == "trm_123"

