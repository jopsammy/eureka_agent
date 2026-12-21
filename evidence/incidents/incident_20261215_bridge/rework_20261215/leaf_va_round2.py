"""Round-2 independent verification (leaf V-A) for bridge/kernel SSE rework.

Imports reusable harness pieces from leaf_va_verify.py (same temp dir).
Never imports the fixer's test module. Ephemeral ports, in-process servers,
finally cleanup. Writes JSON to argv[1].
"""
from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
from types import SimpleNamespace
from typing import Optional

TMP = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
if TMP not in sys.path:
    sys.path.insert(0, TMP)
REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
KERNEL_SESSION = os.path.join(MODULES, "模块i_EurekaProkaryon", "session")
for p in (REPO, MODULES, KERNEL_SESSION, TMP):
    if p not in sys.path:
        sys.path.insert(0, p)

import leaf_va_verify as base  # noqa: E402
from leaf_va_verify import (Port, RawSse, start_stack, stop_stack, start_bridge,  # noqa: E402
                            add_meta, terminal_row, SA, SB, SC, SD)
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

R = {"cases": {}, "notes": []}


def note(msg):
    R["notes"].append(msg)


def _put(port, sid, seq, etype, data, ms, eid=None):
    eid = eid or f"evt_{sid[-4:]}_{seq:06d}"
    row = {
        "event_id": eid,
        "aggregate_id": sid,
        "seq": int(seq),
        "type": etype,
        "data": dict(data or {}),
        "durable": True,
        "appended_at_ms": int(ms),
    }
    with port.lock:
        port.rows.append(row)
        port.by_id[eid] = row
        port.by_sid.setdefault(sid, []).append(row)
        port.next_seq[sid] = max(int(port.next_seq.get(sid, -1)), int(seq))
    return row


def _collect(c, timeout=1.2, maxn=50):
    out = []
    end = time.monotonic() + timeout
    while len(out) < maxn and time.monotonic() < end:
        e = c.read_event(timeout=max(0.05, end - time.monotonic()))
        if e is None:
            break
        out.append(e)
    return out


def _wait_text(c, text, timeout=1.5):
    t0 = time.monotonic()
    end = t0 + timeout
    while time.monotonic() < end:
        e = c.read_event(timeout=max(0.05, end - time.monotonic()))
        if e is None:
            continue
        if (e.get("data") or {}).get("text") == text:
            return round(time.monotonic() - t0, 3), e
    return None, None


def _wrap_legacy_connect():
    calls = []
    orig = kernel.connect_event_stream

    async def spy(*a, **kw):
        calls.append((a, kw))
        return await orig(*a, **kw)
    kernel.connect_event_stream = spy
    return calls, orig


def case1_kernel_tail_cold():
    out = {}
    port = Port()
    port.seed(SA, 20000)
    st = start_stack(port, [SA])
    c = None
    try:
        c = RawSse(st["port"], "/api/event?tail=1")
        out["status"] = c.status
        out["mode"] = c.header("X-Eureka-Sse-Cursor-Mode")
        t_before = len(port.fetch_log)
        out["history_frame"] = c.read_event(timeout=0.5)
        out["full_scan_calls_SA"] = [x for x in port.fetch_log[t_before:]
                                     if x[0] == SA and int(x[1]) == -1][:3]
        t0 = time.monotonic()
        port.append(SA, "message.user", {"sessionID": SA, "text": "live-1"})
        ev = c.read_event(timeout=1.2)
        out["live_s"] = round(time.monotonic() - t0, 3) if ev else None
        add_meta(st, SC)
        _put(port, SC, 0, "session.created", {"sessionID": SC, "info": {"id": SC}}, 1700000001000)
        _put(port, SC, 1, "message.user", {"sessionID": SC, "text": "new-u"}, 1700000001001)
        tr = terminal_row(SC, 2)
        _put(port, SC, 2, "session.terminal", tr["data"], tr["appended_at_ms"], tr["event_id"])
        got = _collect(c, timeout=1.2, maxn=3)
        out["new_agg_seqs"] = sorted({int(e.get("seq")) for e in got if e.get("aggregate_id") == SC})
    finally:
        if c:
            c.close()
        stop_stack(st)
    R["cases"]["1_kernel_tail_cold"] = out


def case2_bridge_noheader_reconnect():
    out = {}
    port = Port()
    port.seed(SA, 20000)
    st = start_stack(port, [SA])
    srv, bport, restore = start_bridge(st["port"])
    srv._native_pump = None
    legacy_calls, orig = _wrap_legacy_connect()
    c1 = c2 = None
    try:
        c1 = RawSse(bport, "/api/event")
        out["c1_status"] = c1.status
        out["cold_history"] = c1.read_event(timeout=0.5)
        r1 = port.append(SA, "message.user", {"sessionID": SA, "text": "anchor-1"})
        ev = c1.read_event(timeout=1.2)
        out["anchor_id_top"] = (ev or {}).get("id")
        out["anchor_expected_id"] = r1["event_id"]
        delivered1 = [_id_of(ev)] if ev else []
        c1.close()
        c1 = None
        add_meta(st, SC)
        port.append(SA, "message.user", {"sessionID": SA, "text": "gap-existing"})
        port.append(SC, "session.created", {"sessionID": SC, "info": {"id": SC}}, seq=0)
        c2 = RawSse(bport, "/api/event")  # NO Last-Event-ID header
        out["c2_status"] = c2.status
        got = []
        end = time.monotonic() + 2.0
        while time.monotonic() < end:
            e = c2.read_event(timeout=0.5)
            if e is None:
                if any((x.get("data") or {}).get("text") == "gap-existing" for x in got):
                    break
                continue
            got.append(e)
        texts = [(e.get("data") or {}).get("text") for e in got]
        sids = [(e.get("data") or {}).get("sessionID") or e.get("sessionID") for e in got]
        out["gap_existing_delivered"] = "gap-existing" in texts
        out["new_agg_delivered"] = SC in sids
        out["history_leak"] = any(str(t or "").startswith("hist-") for t in texts)
        out["replayed_anchor_duplicate"] = any(x.get("id") == r1["event_id"] for x in got)
        out["replayed_ids_on_c2"] = [x.get("id") for x in got][:10]
        out["prior_ids_delivered"] = delivered1
        # live after reconnect
        port.append(SA, "message.user", {"sessionID": SA, "text": "after-reconnect-live"})
        delay, _ev = _wait_text(c2, "after-reconnect-live", 1.5)
        out["live_after_reconnect_delivered"] = delay is not None
        out["live_after_reconnect_s"] = delay
        out["legacy_adapter_connect_calls"] = len(legacy_calls)
    finally:
        kernel.connect_event_stream = orig
        if c1:
            c1.close()
        if c2:
            c2.close()
        restore()
        stop_stack(st)
    R["cases"]["2_bridge_noheader_reconnect"] = out


def _id_of(e):
    if not isinstance(e, dict):
        return None
    return e.get("id") or e.get("event_id")


def case3_bridge_explicit_header_gap():
    out = {}
    port = Port()
    port.seed(SA, 20000)
    st = start_stack(port, [SA])
    srv, bport, restore = start_bridge(st["port"])
    srv._native_pump = None
    legacy_calls, orig = _wrap_legacy_connect()
    c1 = c2 = None
    try:
        c1 = RawSse(bport, "/api/event")
        out["cold_history"] = c1.read_event(timeout=0.5)
        r1 = port.append(SA, "message.user", {"sessionID": SA, "text": "anchor-h"})
        ev = c1.read_event(timeout=1.2)
        anchor_id = _id_of(ev) if ev else None
        out["anchor_id"] = anchor_id
        out["anchor_matches"] = anchor_id == r1["event_id"]
        c1.close()
        c1 = None
        add_meta(st, SC)
        port.append(SA, "message.user", {"sessionID": SA, "text": "gap-h"})
        port.append(SC, "session.created", {"sessionID": SC, "info": {"id": SC}}, seq=0)
        c2 = RawSse(bport, "/api/event", headers={"Last-Event-ID": anchor_id or ""}, timeout=8.0)
        out["status"] = c2.status
        got = _collect(c2, timeout=1.5, maxn=5)
        texts = [(e.get("data") or {}).get("text") for e in got]
        sids = [(e.get("data") or {}).get("sessionID") or e.get("sessionID") for e in got]
        out["gap_delivered"] = "gap-h" in texts
        out["new_agg_delivered"] = SC in sids
        out["history_leak"] = any(str(t or "").startswith("hist-") for t in texts)
        out["ids"] = [_id_of(e) for e in got]
        port.append(SA, "message.user", {"sessionID": SA, "text": "live-after-h"})
        delay, _ev = _wait_text(c2, "live-after-h", 1.5)
        out["live_delivered"] = delay is not None
        out["live_s"] = delay
        out["legacy_adapter_connect_calls"] = len(legacy_calls)
    finally:
        kernel.connect_event_stream = orig
        if c1:
            c1.close()
        if c2:
            c2.close()
        restore()
        stop_stack(st)
    R["cases"]["3_bridge_explicit_header_gap"] = out


def case4_400_and_5xx_fallback():
    out = {}
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    def run(mode):
        reqs = []
        lock = threading.Lock()

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_GET(self):
                leid = self.headers.get("Last-Event-ID", "")
                with lock:
                    reqs.append({"path": self.path, "leid": leid})
                    n = len(reqs)
                if mode == "5xx" and n > 1:
                    body = b'{"error":{"code":"EUREKA_NOT_READY","message":"boom"}}'
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if leid:
                    body = b'{"error":{"code":"EUREKA_BAD_REQUEST","message":"anchor invalid"}}'
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                row = {"event_id": f"evt_{'first' if n == 1 else 'after-fallback'}",
                       "aggregate_id": SA, "seq": 0 if n == 1 else 1,
                       "type": "message.user",
                       "data": {"sessionID": SA, "text": "first" if n == 1 else "after-fallback"},
                       "durable": True, "appended_at_ms": 1700000000000}
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(("data: " + json.dumps(row) + "\n\n").encode())
                self.wfile.flush()

        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        kport = srv.server_address[1]
        bserver, bport, restore = start_bridge(kport)
        bserver._native_pump = None
        warn_msgs = []
        orig_warn = bridge.logger.warning
        bridge.logger.warning = lambda msg, *a, **kw: warn_msgs.append(str(msg) % a if a else str(msg))
        c = None
        try:
            c = RawSse(bport, "/api/event", timeout=8.0)
            status = c.status
            texts = []
            end = time.monotonic() + 3.5
            while time.monotonic() < end:
                e = c.read_event(timeout=0.5)
                if e:
                    texts.append((e.get("data") or {}).get("text"))
                    if len(texts) >= 2:
                        break
                else:
                    break
            with lock:
                req_snap = list(reqs)
            return {"status": status, "texts": texts, "requests": req_snap,
                    "stream_consumed_warn": sum("StreamConsumed" in m for m in warn_msgs),
                    "warnings": [m[:120] for m in warn_msgs]}
        finally:
            bridge.logger.warning = orig_warn
            if c:
                c.close()
            restore()
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass

    out["http_400"] = run("400")
    out["http_503"] = run("5xx")
    R["cases"]["4_400_and_5xx_fallback"] = out


def case5_warm_coalescer_cross_session():
    out = {}
    port = Port()
    port.seed(SA, 20000)
    st = start_stack(port, [SA, SB], env={
        "EUREKA_ROUTER_GLOBAL_BUFFER_MAX": "64",
        "EUREKA_ROUTER_GLOBAL_REFRESH_MS": "50",
        "EUREKA_ROUTER_GLOBAL_IDLE_MS": "500",
    })
    warm = c = c_old = None
    try:
        warm = RawSse(st["port"], "/event")
        ev = warm.read_event(timeout=1.0, skip="server.connected")
        out["warm_first_text"] = (ev.get("properties") or {}).get("text") if ev else None
        time.sleep(0.15)
        warm.close()
        warm = None
        r = st["router"]
        out["rounds_after_warm"] = r._global_refresh_rounds
        out["cursor_A_after_warm"] = r._global_cursor.get(SA)
        c = RawSse(st["port"], "/api/event?tail=1")
        out["tail_mode"] = c.header("X-Eureka-Sse-Cursor-Mode")
        out["tail_history"] = c.read_event(timeout=0.5)
        out["rounds_at_tail"] = r._global_refresh_rounds
        out["floor_A_at_tail"] = r._global_floor.get(SA)
        out["cursor_A_at_tail"] = r._global_cursor.get(SA)
        # new event on existing session A
        t0 = time.monotonic()
        port.append(SA, "message.user", {"sessionID": SA, "text": "warm-live-A"})
        eva = c.read_event(timeout=1.5)
        out["A_delivered"] = bool(eva)
        out["A_delay_s"] = round(time.monotonic() - t0, 3) if eva else None
        # new event on other session B (existing meta, no cursor in tail snapshot? snapshot includes B=-1)
        port.append(SB, "message.user", {"sessionID": SB, "text": "warm-live-B"})
        bdelay, _evb = _wait_text(c, "warm-live-B", 1.5)
        out["B_delivered"] = bdelay is not None
        out["B_delay_s"] = bdelay
        # another low-cursor legacy compat reader must still get history from 0
        c_old = RawSse(st["port"], "/event")
        first_hist = c_old.read_event(timeout=1.2, skip="server.connected")
        out["other_low_cursor_gets_history"] = bool(
            first_hist and str((first_hist.get("properties") or {}).get("text", "")).startswith("hist-"))
        out["other_low_first_text"] = (first_hist.get("properties") or {}).get("text") if first_hist else None
        with r._global_state_lock:
            out["buffer_len_A_after"] = len(r._global_buffer.get(SA, []))
            out["buffer_len_max"] = max([len(v) for v in r._global_buffer.values()] or [0])
            out["global_cursor_keys"] = len(r._global_cursor)
            out["global_floor_keys"] = len(r._global_floor)
    finally:
        for x in (warm, c, c_old):
            if x:
                x.close()
        stop_stack(st)
    R["cases"]["5_warm_coalescer_cross_session"] = out


def case6_shared_live_cursor_and_tiebreak():
    out = {}
    port = Port()
    port.seed(SA, 5)
    port.seed(SB, 5)
    st = start_stack(port, [SA, SB])
    c1 = c2 = c3 = None
    try:
        c1 = RawSse(st["port"], "/api/event?tail=1")
        out["c1_mode"] = c1.header("X-Eureka-Sse-Cursor-Mode")
        out["c1_history"] = c1.read_event(timeout=0.35)
        a1 = port.append(SA, "message.user", {"sessionID": SA, "text": "A1"})
        e = c1.read_event(timeout=1.0)
        out["c1_got_A1"] = bool(e and e.get("event_id") == a1["event_id"])
        c1.close()
        c1 = None
        c2 = RawSse(st["port"], "/api/event?tail=1")
        out["c2_mode"] = c2.header("X-Eureka-Sse-Cursor-Mode")
        _ = c2.read_event(timeout=0.3)
        b1 = port.append(SB, "message.user", {"sessionID": SB, "text": "B1-gap"})
        e2 = c2.read_event(timeout=1.0)
        out["c2_got_B1"] = bool(e2 and e2.get("event_id") == b1["event_id"])
        time.sleep(0.1)
        out["shared_live_cursors"] = st["app"].sse_live_cursors_snapshot()
        c3 = RawSse(st["port"], "/api/event", headers={"Last-Event-ID": a1["event_id"]}, timeout=8.0)
        out["c3_status"] = c3.status
        out["c3_mode"] = c3.header("X-Eureka-Sse-Cursor-Mode")
        port.append(SB, "message.user", {"sessionID": SB, "text": "B2-live"})
        got = []
        end = time.monotonic() + 1.5
        while time.monotonic() < end and not any((x.get("data") or {}).get("text") == "B2-live" for x in got):
            e3 = c3.read_event(timeout=0.4)
            if e3:
                got.append(e3)
        texts = [(x.get("data") or {}).get("text") for x in got]
        out["c3_texts"] = texts
        out["c3_got_B1_gap"] = "B1-gap" in texts
        out["c3_got_B2_live"] = "B2-live" in texts
        out["c3_history_leak"] = any(str(t or "").startswith("hist-") for t in texts)
        # direct router tie-break / same-ms / multi-session cursor check
        port2 = Port()
        st2 = start_stack(port2, [SA, SB, SC, SD])
        try:
            # SA seq0 at 1000, SA seq1 at 1001; SB anchor seq0 at 1000, SB seq1 at 1001;
            # SC seq0 at 999 (before anchor); SD seq0 at 1001 (after anchor)
            _put(port2, SA, 0, "message.user", {"sessionID": SA}, 1000)
            _put(port2, SA, 1, "message.user", {"sessionID": SA}, 1001)
            _put(port2, SB, 0, "message.user", {"sessionID": SB}, 1000)
            _put(port2, SB, 1, "message.user", {"sessionID": SB}, 1001)
            _put(port2, SC, 0, "message.user", {"sessionID": SC}, 999)
            _put(port2, SD, 0, "message.user", {"sessionID": SD}, 1001)
            r = st2["router"]
            anchor_row = port2.get_event(event_id="evt_bbbb_000000")
            cursors = r.event_cursors_at_or_before(anchor_row)
            out["tiebreak_cursors"] = cursors
            out["tiebreak_expected"] = {SA: 0, SB: 0, SC: 0, SD: -1}
            out["tiebreak_ok"] = (isinstance(cursors, dict) and all(
                cursors.get(k) == v for k, v in out["tiebreak_expected"].items()))
            out["missing_ms_returns_none"] = r.event_cursors_at_or_before(
                {"aggregate_id": SB, "seq": 0}) is None
        finally:
            stop_stack(st2)
    finally:
        for x in (c1, c2, c3):
            if x:
                x.close()
        stop_stack(st)
    R["cases"]["6_shared_live_cursor_and_tiebreak"] = out


def case7_prelude_duplicate_mapped_events():
    out = {}
    port = Port()
    st = start_stack(port, [SA])
    srv, bport, restore = start_bridge(st["port"])
    srv._native_pump = None
    c1 = c2 = None
    try:
        c1 = RawSse(bport, "/api/event")
        _ = c1.read_event(timeout=0.4)  # history none
        r0 = _put(port, SA, 0, "message.user", {"sessionID": SA, "text": "u0"}, 1700000001000)
        e0 = c1.read_event(timeout=1.0)
        out["delivered_u0"] = bool(e0)
        delivered_ids = [_id_of(e0)]
        # mapped event: session.status (normalization maps and drops top-level seq)
        r1 = _put(port, SA, 1, "session.status",
                  {"sessionID": SA, "status": {"type": "busy"}}, 1700000001001)
        e1 = c1.read_event(timeout=1.0)
        out["status_frame"] = {"id": _id_of(e1), "type": (e1 or {}).get("type"),
                               "seq_top": (e1 or {}).get("seq")}
        if e1:
            delivered_ids.append(_id_of(e1))
        r2 = _put(port, SA, 2, "session.status",
                  {"sessionID": SA, "status": {"type": "idle"}}, 1700000001002)
        e2 = c1.read_event(timeout=1.0)
        if e2:
            delivered_ids.append(_id_of(e2))
        out["cursors_after_mapped"] = dict(getattr(srv, "_global_sse_cursors", {}))
        out["remembered_after_mapped"] = getattr(srv, "_global_sse_last_event_id", None)
        out["head_seq_expected"] = 2
        c1.close()
        c1 = None
        # gap during disconnect: one new pass-through event
        _put(port, SA, 3, "message.user", {"sessionID": SA, "text": "gap-u3"}, 1700000001003)
        anchor = _id_of(e2) or _id_of(e1) or _id_of(e0)
        out["anchor_used"] = anchor
        c2 = RawSse(bport, "/api/event", headers={"Last-Event-ID": anchor or ""}, timeout=8.0)
        out["c2_status"] = c2.status
        got = _collect(c2, timeout=1.2, maxn=6)
        got_ids = [_id_of(x) for x in got]
        out["c2_ids"] = got_ids
        out["c2_texts"] = [(x.get("data") or {}).get("text") for x in got]
        out["c2_types"] = [x.get("type") for x in got]
        out["duplicate_prior_ids"] = [i for i in got_ids if i in delivered_ids]
        out["gap_u3_delivered"] = any((x.get("data") or {}).get("text") == "gap-u3" for x in got)
        out["history_leak"] = any(str((x.get("data") or {}).get("text", "")).startswith("hist-")
                                  for x in got)
    finally:
        if c1:
            c1.close()
        if c2:
            c2.close()
        restore()
        stop_stack(st)
    R["cases"]["7_prelude_duplicate_mapped_events"] = out


def case8_single_session_r2_and_kernel_session_tail():
    out = {}
    port = Port()
    port.seed(SA, 2000)
    for i in range(5):
        _put(port, SD, i, "message.user", {"sessionID": SD, "text": f"d-{i}"}, 1700000000000 + i)
    st = start_stack(port, [SA, SD])
    srv, bport, restore = start_bridge(st["port"])
    srv._native_pump = None
    legacy_calls, orig = _wrap_legacy_connect()
    rep = c_head = c_live = c_k = c_k2 = None
    try:
        # bridge single-session after_seq=-1
        rep = RawSse(bport, f"/api/event?session_id={SD}&after_seq=-1", timeout=8.0)
        out["replay_status"] = rep.status
        frames = _collect(rep, timeout=1.2, maxn=5)
        out["replay_seqs"] = [e.get("seq") for e in frames]
        out["replay_texts"] = [(e.get("data") or {}).get("text") for e in frames]
        rep.close()
        rep = None
        # bridge single-session Last-Event-ID anchor
        anchor_id = "evt_dddd_000002"
        c_head = RawSse(bport, f"/api/event?session_id={SD}",
                        headers={"Last-Event-ID": anchor_id}, timeout=8.0)
        out["session_header_status"] = c_head.status
        frames2 = _collect(c_head, timeout=1.0, maxn=5)
        out["session_header_seqs"] = [e.get("seq") for e in frames2]
        out["session_header_texts"] = [(e.get("data") or {}).get("text") for e in frames2]
        c_head.close()
        c_head = None
        out["legacy_adapter_connect_calls"] = len(legacy_calls)
        # kernel session tail
        c_k = RawSse(st["port"], f"/api/event?session_id={SA}&tail=1")
        out["kernel_session_tail_status"] = c_k.status
        out["kernel_session_tail_mode"] = c_k.header("X-Eureka-Sse-Cursor-Mode")
        out["kernel_session_tail_history"] = c_k.read_event(timeout=0.4)
        t0 = time.monotonic()
        port.append(SA, "message.user", {"sessionID": SA, "text": "session-tail-live"})
        ev = c_k.read_event(timeout=1.2)
        out["kernel_session_tail_live_delivered"] = bool(ev and (ev.get("data") or {}).get("text") == "session-tail-live")
        out["kernel_session_tail_live_s"] = round(time.monotonic() - t0, 3) if ev else None
        c_k.close()
        c_k = None
        # kernel session without tail still full replay (legacy per-session)
        c_k2 = RawSse(st["port"], f"/api/event?session_id={SA}")
        out["kernel_session_plain_mode"] = c_k2.header("X-Eureka-Sse-Cursor-Mode")
        ev2 = c_k2.read_event(timeout=0.8)
        out["kernel_session_plain_first_seq"] = ev2.get("seq") if ev2 else None
        c_k2.close()
        c_k2 = None
        # bridge session_id + tail=1 (no after_seq/header) -- must not 500, no history, live works
        c_live = RawSse(bport, f"/api/event?session_id={SA}&tail=1", timeout=4.0)
        out["bridge_session_tail_status"] = c_live.status
        out["bridge_session_tail_history"] = c_live.read_event(timeout=0.5)
        port.append(SA, "message.user", {"sessionID": SA, "text": "bridge-session-tail-live"})
        got = _collect(c_live, timeout=1.2, maxn=3)
        out["bridge_session_tail_live"] = any(
            (e.get("data") or {}).get("text") == "bridge-session-tail-live" for e in got)
        out["legacy_adapter_connect_calls_end"] = len(legacy_calls)
    finally:
        kernel.connect_event_stream = orig
        for x in (rep, c_head, c_live, c_k, c_k2):
            if x:
                x.close()
        restore()
        stop_stack(st)
    R["cases"]["8_single_session_r2"] = out


def case9_input_validation():
    out = {}
    port = Port()
    port.seed(SA, 10)
    st = start_stack(port, [SA])
    srv, bport, restore = start_bridge(st["port"])
    srv._native_pump = None
    clients = []
    try:
        for label, path in (
            ("tail_banana", "/api/event?tail=banana"),
            ("after_seq_-2", "/api/event?after_seq=-2"),
            ("after_seq_abc", "/api/event?after_seq=abc"),
            ("session_tail_banana", f"/api/event?session_id={SA}&tail=banana"),
            ("session_after_seq_-2", f"/api/event?session_id={SA}&after_seq=-2"),
        ):
            c = RawSse(st["port"], path)
            clients.append(c)
            out["kernel_" + label] = c.status
        # tail=1 + after_seq=0 -> after-seq, first seq 1
        c = RawSse(st["port"], "/api/event?tail=1&after_seq=0")
        clients.append(c)
        out["kernel_tail_after_seq_mode"] = c.header("X-Eureka-Sse-Cursor-Mode")
        e = c.read_event(timeout=0.8)
        out["kernel_tail_after_seq_first"] = e.get("seq") if e else None
        # Last-Event-ID + tail=1 -> last-event-id priority
        c = RawSse(st["port"], "/api/event?tail=1", headers={"Last-Event-ID": "evt_aaaaaa_000002"})
        clients.append(c)
        out["kernel_leid_tail_mode"] = c.header("X-Eureka-Sse-Cursor-Mode")
        e = c.read_event(timeout=0.8)
        out["kernel_leid_tail_first_seq"] = e.get("seq") if e else None
        # bridge invalid input 400
        for label, path in (
            ("b_tail_banana", "/api/event?tail=banana"),
            ("b_after_seq_-2", "/api/event?after_seq=-2"),
            ("b_after_seq_abc", "/api/event?after_seq=abc"),
            ("b_session_tail_banana", f"/api/event?session_id={SA}&tail=banana"),
            ("b_global_after_seq_0", "/api/event?after_seq=0"),
        ):
            c = RawSse(bport, path)
            clients.append(c)
            out[label] = c.status
        # bridge tail=0 global: valid, no 500
        c = RawSse(bport, "/api/event?tail=0")
        clients.append(c)
        out["b_global_tail0_status"] = c.status
        out["b_global_tail0_history"] = c.read_event(timeout=0.5)
        # bridge unknown anchor -> 400 fallback tail 200, no history, live works
        c = RawSse(bport, "/api/event", headers={"Last-Event-ID": "evt_unknown_xyz"}, timeout=8.0)
        out["b_unknown_anchor_status"] = c.status
        out["b_unknown_anchor_history"] = c.read_event(timeout=0.5)
        port.append(SA, "message.user", {"sessionID": SA, "text": "live-after-unknown-anchor"})
        got = _collect(c, timeout=1.2, maxn=3)
        out["b_unknown_anchor_live"] = any(
            (e.get("data") or {}).get("text") == "live-after-unknown-anchor" for e in got)
        c.close()
    finally:
        for c in clients:
            c.close()
        restore()
        stop_stack(st)
    # fresh kernel tail=0 -> full
    port2 = Port()
    port2.seed(SA, 5)
    st2 = start_stack(port2, [SA])
    try:
        c = RawSse(st2["port"], "/api/event?tail=0")
        out["fresh_tail0_mode"] = c.header("X-Eureka-Sse-Cursor-Mode")
        e = c.read_event(timeout=0.8)
        out["fresh_tail0_first_text"] = (e.get("data") or {}).get("text") if e else None
        c.close()
    finally:
        stop_stack(st2)
    R["cases"]["9_input_validation"] = out


if __name__ == "__main__":
    all_cases = (case1_kernel_tail_cold, case2_bridge_noheader_reconnect,
                 case3_bridge_explicit_header_gap, case4_400_and_5xx_fallback,
                 case5_warm_coalescer_cross_session, case6_shared_live_cursor_and_tiebreak,
                 case7_prelude_duplicate_mapped_events,
                 case8_single_session_r2_and_kernel_session_tail, case9_input_validation)
    selector = sys.argv[2] if len(sys.argv) > 2 else ""
    chosen = [fn for i, fn in enumerate(all_cases, 1)
              if not selector or str(i) in selector.split(",")]
    for fn in chosen:
        t0 = time.monotonic()
        try:
            fn()
            print(f"[DONE] {fn.__name__} {time.monotonic()-t0:.2f}s", flush=True)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            R["cases"][fn.__name__ + "_ERROR"] = f"{type(exc).__name__}: {exc}"
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            json.dump(R, fh, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(R, ensure_ascii=False, indent=2, default=str))
