# -*- coding: utf-8 -*-
"""R14.5 trace sidecar: independent observation of the kernel busy-set and the bridge SSE.

Purpose (popper: second evidence source):
  * kernel_status.jsonl : poll the KERNEL /session/status directly (bypasses the bridge's
    500 ms read coalescing) -> ground-truth busy/idle transition times.
  * sse.jsonl           : an INDEPENDENT /api/event subscriber (same endpoint cherry's
    GlobalEventStream uses) -> did another SSE client also miss the idle event?

Bounded: hard deadline <= duration_s (<=120s), per-request timeout, stall guard,
RSS/avail assertions, finally closes the socket. Writes only under the given --out dir.
No product writes; no dev/kernel/bridge restart.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import threading
import time
import urllib.request

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
os.environ.setdefault("no_proxy", "127.0.0.1,localhost")

import psutil

ROOT = r"D:\eureka_agent"


def now_ms():
    return int(time.time() * 1000)


def avail_mb():
    return int(psutil.virtual_memory().available / 1048576)


SSE_ALWAYS_TYPES = ("server.connected", "session.created", "session.terminal")
SSE_STATUS_VALUES = ("busy", "idle", "retry")
# terminal metadata lives at frame level in the bridge compat frame
# (`_bp3_compat_idle_frame`) and at `data` level in the kernel-compat envelope.
SSE_TERMINAL_KEYS = ("terminal_reason", "terminal_event_id", "terminal_seq")
SSE_TERMINAL_ECHO_KEYS = ("terminal_event_id", "terminal_id", "reason", "seq",
                          "confirmed_at")


def _sse_field(frame, inner, name):
    """Terminal metadata lookup: frame level first, then `data` (bridge parity)."""
    value = frame.get(name)
    if value is not None:
        return value
    return inner.get(name)


def sse_terminal_payload(frame, inner):
    """Compact terminal evidence when the frame carries termination, else {}.

    Parity with the bridge's `_bp3_is_terminal_bearing` (`u0_http_bridge.py:3651`):
    a compat round terminal is `session.idle` with `source_type="session.terminal"`,
    a non-empty `terminal` object (frame or `data`), or terminal_* keys - and it
    has **no `data.status`**, so the busy/idle branch alone drops it.
    """
    evidence = {}
    sources = []

    def note(source):
        if source not in sources:
            sources.append(source)

    if frame.get("source_type") == "session.terminal":
        note("source_type")
    terminal = frame.get("terminal")
    if isinstance(terminal, dict) and terminal:
        note("terminal")
    else:
        data_terminal = inner.get("terminal")
        if isinstance(data_terminal, dict) and data_terminal:
            terminal = data_terminal
            note("data.terminal")
        else:
            terminal = {}
    if terminal:
        evidence["terminal"] = {key: terminal.get(key) for key in SSE_TERMINAL_ECHO_KEYS
                                if terminal.get(key) is not None}
    for key in SSE_TERMINAL_KEYS:
        value = _sse_field(frame, inner, key)
        if value is not None:
            note(key)
            evidence[key] = value
    if not sources:
        return {}
    evidence["via"] = sources
    if frame.get("source_type") is not None:
        evidence["source_type"] = frame.get("source_type")
    return evidence


def sse_frame_decision(frame):
    """Decide whether a bridge SSE frame is kept; returns (record, kind) or None.

    Kept kinds (bounded whitelist):
      * "status"   : `session.status`, or any frame whose `data.status` is busy/idle/retry
      * "type"     : server.connected / session.created / session.terminal
      * "terminal" : terminal-bearing compat `session.idle` (no `data.status`) —
                     `source_type=="session.terminal"` / non-empty `terminal`
                     object / any terminal_* key; additive evidence only.
    Everything else is dropped on purpose: this collector is an independent second
    evidence source (not a full transcript), so full capture would defeat the
    bounded design it was written for.
    """
    typ = frame.get("type")
    inner = frame.get("data") if isinstance(frame.get("data"), dict) else {}
    sid = inner.get("sessionID") or inner.get("session_id") or inner.get("id")
    status = inner.get("status")
    record = {"t": now_ms(), "kind": "sse", "type": typ, "sid": sid, "status": status}
    if typ == "session.status" or status in SSE_STATUS_VALUES:
        return record, "status"
    if typ in SSE_ALWAYS_TYPES:
        return record, "type"
    terminal = sse_terminal_payload(frame, inner)
    if terminal:
        record.update(terminal)
        return record, "terminal"
    return None


def handle_sse_payload(payload, w, counters):
    """Parse one `data:` payload, apply the whitelist, write the kept record.

    `counters` carries `frames` / `status_frames` so the reader's meta numbers are
    unchanged. Returns the kept kind ("status" / "type" / "terminal") or None.
    """
    try:
        d = json.loads(payload)
    except Exception:
        w.w({"t": now_ms(), "kind": "bad_json", "raw": payload[:200]})
        return None
    counters["frames"] = counters.get("frames", 0) + 1
    decision = sse_frame_decision(d)
    if decision is None:
        return None
    record, kind = decision
    if kind == "status":
        counters["status_frames"] = counters.get("status_frames", 0) + 1
    w.w(record)
    return kind


class Writer:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.fh = open(path, "a", encoding="utf-8", buffering=1)
        self.lock = threading.Lock()

    def w(self, obj):
        with self.lock:
            self.fh.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def close(self):
        try:
            self.fh.close()
        except Exception:
            pass


def poll_kernel(kernel_base, out_dir, interval_ms, stop_at, meta):
    path = os.path.join(out_dir, "kernel_status.jsonl")
    w = Writer(path)
    url = kernel_base.rstrip("/") + "/session/status?directory=" + urllib.parse.quote(ROOT)
    n = 0
    errs = 0
    last_ids = None
    max_rss = 0.0
    try:
        while time.time() < stop_at:
            t0 = time.time()
            rec = {"t": now_ms(), "n": None, "ids": None, "err": None, "d": None}
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "r145-trace"})
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    body = resp.read()
                data = json.loads(body.decode("utf-8", "replace"))
                ids = []
                if isinstance(data, dict):
                    for sid, v in data.items():
                        typ = v.get("type") if isinstance(v, dict) else v
                        if typ == "busy":
                            ids.append(sid)
                elif isinstance(data, list):
                    ids = [x for x in data if isinstance(x, str)]
                ids.sort()
                rec["n"] = len(ids)
                rec["ids"] = ids
                if ids != last_ids:
                    rec["changed"] = True
                    last_ids = ids
            except Exception as exc:  # noqa: BLE001
                errs += 1
                rec["err"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
            rec["d"] = round((time.time() - t0) * 1000, 1)
            w.w(rec)
            n += 1
            if n % 40 == 0:
                try:
                    rss = psutil.Process().memory_info().rss / 1048576
                    max_rss = max(max_rss, rss)
                    if rss > 1024:
                        meta["stop_reason"] = "self_rss_high:%0.1fMB" % rss
                        break
                    if avail_mb() < 6144:
                        meta["stop_reason"] = "avail_low:%dMB" % avail_mb()
                        break
                except Exception:
                    pass
            # stall guard: if 30s with no successful poll
            if n % 40 == 0 and errs == n:
                meta["stop_reason"] = "stall_all_errors"
                break
            time.sleep(max(0.0, interval_ms / 1000.0 - (time.time() - t0)))
    finally:
        w.close()
        meta["kernel_polls"] = n
        meta["kernel_errors"] = errs
        meta["kernel_max_rss_mb"] = round(max_rss, 1)


def sse_reader(bridge, out_dir, stop_at, meta):
    path = os.path.join(out_dir, "sse.jsonl")
    w = Writer(path)
    url = bridge.rstrip("/") + "/api/event"
    connects = 0
    counters = {"frames": 0, "status_frames": 0}
    try:
        while time.time() < stop_at:
            connects += 1
            w.w({"t": now_ms(), "kind": "connect", "attempt": connects})
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "r145-trace",
                                                           "Accept": "text/event-stream"})
                with urllib.request.urlopen(req, timeout=60.0) as resp:
                    try:
                        resp.fp.raw._sock.settimeout(60.0)  # type: ignore[attr-defined]
                    except Exception:
                        pass
                    for raw in resp:
                        if time.time() >= stop_at:
                            return
                        line = raw.decode("utf-8", "replace").strip()
                        if not line.startswith("data:"):
                            continue
                        payload = line[5:].strip()
                        handle_sse_payload(payload, w, counters)
            except Exception as exc:  # noqa: BLE001
                w.w({"t": now_ms(), "kind": "error", "attempt": connects,
                     "err": "%s:%s" % (type(exc).__name__, str(exc)[:160])})
                time.sleep(0.5)
    finally:
        w.close()
        meta["sse_connects"] = connects
        meta["sse_frames"] = counters["frames"]
        meta["sse_status_frames"] = counters["status_frames"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel-base", default="http://127.0.0.1:23336")
    ap.add_argument("--bridge", default="http://127.0.0.1:8770")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--duration-s", type=float, default=120.0)
    ap.add_argument("--interval-ms", type=int, default=50)
    ap.add_argument("--sse", action="store_true")
    a = ap.parse_args()
    a.duration_s = max(1.0, min(float(a.duration_s), 120.0))
    os.makedirs(a.out_dir, exist_ok=True)
    meta = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "duration_s": a.duration_s,
            "interval_ms": a.interval_ms, "sse": bool(a.sse), "stop_reason": "deadline",
            "avail_mb_start": avail_mb()}
    t0 = time.time()
    stop_at = t0 + a.duration_s
    threads = [threading.Thread(target=poll_kernel,
                                args=(a.kernel_base, a.out_dir, a.interval_ms, stop_at, meta),
                                daemon=True)]
    if a.sse:
        threads.append(threading.Thread(target=sse_reader,
                                        args=(a.bridge, a.out_dir, stop_at, meta), daemon=True))
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=max(5.0, a.duration_s + 10))
    meta["ended_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    meta["elapsed_s"] = round(time.time() - t0, 1)
    meta["avail_mb_end"] = avail_mb()
    with open(os.path.join(a.out_dir, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
