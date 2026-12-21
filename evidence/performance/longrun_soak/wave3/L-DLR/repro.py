# -*- coding: utf-8 -*-
"""L-DLR independent reproduction + triangulation driver (offset-341 isolated full stack).

Drives N real UI Eureka turns through EurekaAgentService while capturing:
  - renderer DOM: SOAK-ACK count (live assistant echo), msgLike nodes, convErr
  - bridge `/api/event`   (what renderer GlobalEventStream receives, post-mapping)
  - kernel `/api/event`   (native durable rows, pre-mapping)
  - kernel `/event`       (compat V1 rows)
  - kernel DB assistant count (GET /api/session/:sid/message via bridge, fallback direct)
  - bridge/kernel healthz counters (B7 block, terminal pump, sse drops)

Writes run_<id>/{samples.jsonl,result.json,checkpoints,captures}. Does NOT kill the
stack (cleanup.py). Segments <=300s; hard deadline.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import threading
import time
import traceback
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402
import drive  # noqa: E402
from sse_capture import SSECapture, fetch_json  # noqa: E402

REPO = r"D:\eureka_agent"
API_PORT = 23674
KERNEL_PORT = 23677
BRIDGE_PORT = 9111
CDP_PORT = 9674
STUB_PORT = 26992
APPROVAL_REF = "human-20261205-longrun-soak"


class _MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    try:
        ms = _MEMSTAT(); ms.dwLength = ctypes.sizeof(ms)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return round(ms.ullAvailPhys / 1048576.0, 1)
    except Exception:
        pass
    try:
        import psutil
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:
        return None


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(ctx, msg):
    line = "[%7.1fs] %s" % (time.monotonic() - ctx["start"], msg)
    ctx["log_lines"].append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


STATE_EXPR = r"""() => {
  const sw = document.querySelector('[data-madoka-switch]');
  const body = document.body ? document.body.innerText : '';
  return {
    madoka: sw?sw.getAttribute('data-madoka-state'):null,
    phase: sw?sw.getAttribute('data-madoka-phase'):null,
    hash: location.hash, ready: document.readyState,
    nodes: document.getElementsByTagName('*').length,
    msgLike: document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]').length,
    acks: (body.match(/SOAK-ACK/g)||[]).length,
    userMarks: (body.match(/eureka soak turn/g)||[]).length,
    convErr: body.includes('TurnConvergenceError') || body.includes('回合中断'),
    tail: body.slice(-300),
  };
}"""


def state():
    return drive.ev("(" + STATE_EXPR + ")()")


def ensure_eureka(ctx):
    s = state() or {}
    if s.get("madoka") == "eureka":
        return True
    log(ctx, "toggling madoka -> eureka")
    pos = drive.ev("(" + r"""() => { const sw=document.querySelector('[data-madoka-switch]'); if(!sw) return null;
      const t=sw.querySelector('[role=switch]')||sw; const r=t.getBoundingClientRect();
      return {x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)}; }""" + ")()")
    if not pos:
        return False
    cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT)
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT)
    for _ in range(20):
        time.sleep(1.0)
        s = state()
        if s.get("madoka") == "eureka" and s.get("phase") in (None, "idle"):
            return True
    return (state() or {}).get("madoka") == "eureka"


def add_session(ctx):
    r = drive.ev("(" + r"""() => { const b=[...document.querySelectorAll('button')].find(x=>(x.innerText||'').trim()==='添加会话');
      if(!b) return {ok:false}; b.click(); return {ok:true}; }""" + ")()")
    time.sleep(2.0)
    log(ctx, "add_session %s" % r)
    return r


def send_turn(ctx, idx, text, timeout):
    before = state() or {}
    base_acks = before.get("acks", 0)
    base_req = (fetch_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2.0) or {}).get("requests", 0)
    token = "SOAK-ACK:%s-T%d" % (ctx.get("nonce") or ctx["run_id"], idx)
    drive.set_input(text)
    time.sleep(0.2)
    drive.click_send()
    t0 = time.monotonic()
    posted = acked = conv = False
    post_at = ack_at = None
    while time.monotonic() - t0 < timeout:
        time.sleep(0.35)
        s = state() or {}
        full = drive.ev("document.body.innerText") or ""
        req = (fetch_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2.0) or {}).get("requests", 0)
        if text in full or (isinstance(req, int) and isinstance(base_req, int) and req > base_req):
            posted = True
            if post_at is None:
                post_at = round(time.monotonic() - t0, 2)
        if token in full or s.get("acks", 0) > base_acks:
            acked = True
            if ack_at is None:
                ack_at = round(time.monotonic() - t0, 2)
        if s.get("convErr"):
            conv = True
        if acked:
            break
    dt = round(time.monotonic() - t0, 2)
    ctx["turns_done"] += 1
    if posted:
        ctx["turns_posted"] += 1
    else:
        ctx["turn_miss"] += 1
    if not acked:
        ctx["turn_ack_miss"] += 1
    if conv:
        ctx["conv_errors"] += 1
    rec = {"idx": idx, "posted": posted, "acked": acked, "conv_err": conv,
           "dt": dt, "post_at": post_at, "ack_at": ack_at,
           "acks_after": (state() or {}).get("acks")}
    with open(ctx["turns_path"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def health():
    return {
        "api": fetch_json(f"http://127.0.0.1:{API_PORT}/api/health", timeout=3.0),
        "bridge": fetch_json(f"http://127.0.0.1:{BRIDGE_PORT}/healthz", timeout=3.0),
        "kernel": fetch_json(f"http://127.0.0.1:{KERNEL_PORT}/healthz", timeout=3.0),
    }


def list_kernel_sessions():
    r = fetch_json(f"http://127.0.0.1:{KERNEL_PORT}/session", timeout=3.0)
    return r


def message_counts(sid):
    """Return dict of role->count from bridge (fallback direct kernel) message endpoint."""
    urls = [f"http://127.0.0.1:{API_PORT}/api/session/{sid}/message",
            f"http://127.0.0.1:{KERNEL_PORT}/session/{sid}/message"]
    last = None
    for u in urls:
        r = fetch_json(u, timeout=6.0)
        if "_error" in r:
            last = {"_error": r.get("_error"), "url": u}
            continue
        msgs = r.get("data") if isinstance(r, dict) and isinstance(r.get("data"), list) else None
        if msgs is None and isinstance(r, dict) and isinstance(r.get("messages"), list):
            msgs = r.get("messages")
        if msgs is None and isinstance(r, list):
            msgs = r
        if not isinstance(msgs, list):
            last = {"_error": "bad_shape", "url": u, "keys": list(r)[:8] if isinstance(r, dict) else None}
            continue
        roles = {}
        assistants = []
        ack_seen = False
        for m in msgs:
            info = m.get("info") if isinstance(m, dict) and isinstance(m.get("info"), dict) else m
            role = info.get("role") if isinstance(info, dict) else None
            roles[role] = roles.get(role, 0) + 1
            if role == "assistant":
                txt = json.dumps(m, ensure_ascii=False)
                assistants.append(txt[:100])
                if "SOAK-ACK" in txt:
                    ack_seen = True
        return {"url": u, "total": len(msgs), "roles": roles,
                "assistant": roles.get("assistant", 0),
                "has_soak_ack": ack_seen}
    return last or {"_error": "unreachable"}


def sampler(ctx):
    while not ctx["stop"]:
        t0 = time.monotonic()
        try:
            s = state() or {}
            rec = {"ts": now_iso(), "phase": ctx["phase"], "turn": ctx["turns_done"],
                   "acks": s.get("acks"), "msgLike": s.get("msgLike"), "nodes": s.get("nodes"),
                   "convErr": s.get("convErr"), "avail_mb": avail_mb(),
                   "stub": fetch_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2.0)}
            with open(ctx["samples_path"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            ctx["n_samples"] += 1
        except Exception as exc:  # noqa: BLE001
            log(ctx, "sampler error %r" % (exc,))
        ctx["stop_event"].wait(max(0.5, 5.0 - (time.monotonic() - t0)))


def wait_or_deadline(ctx, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not ctx["stop"] and time.monotonic() < ctx["deadline"]:
        ctx["stop_event"].wait(0.5)


def checkpoint(ctx, name, extra=None):
    payload = {"name": name, "phase": ctx["phase"], "turns_done": ctx["turns_done"],
               "turns_posted": ctx["turns_posted"], "turn_miss": ctx["turn_miss"],
               "turn_ack_miss": ctx["turn_ack_miss"], "conv_errors": ctx["conv_errors"],
               "n_samples": ctx["n_samples"],
               "elapsed_s": round(time.monotonic() - ctx["start"], 1), "ts": now_iso()}
    if extra:
        payload.update(extra)
    with open(os.path.join(ctx["run_dir"], "checkpoint_%s.json" % name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    log(ctx, "CHECKPOINT %s %s" % (name, json.dumps(payload, ensure_ascii=False)))


def run(ctx, args):
    os.makedirs(ctx["run_dir"], exist_ok=True)
    open(ctx["samples_path"], "w").close()
    open(ctx["turns_path"], "w").close()
    log(ctx, "run_id=%s approval=%s turns=%d deadline=%ss turn_timeout=%.1f" % (
        ctx["run_id"], APPROVAL_REF, args.turns, args.deadline, args.turn_timeout))
    ctx["shared_before"] = health()

    # ---- P0 preflight ----
    ctx["phase"] = "P0_preflight"
    ver = cdp.call("Browser.getVersion", port=CDP_PORT)
    log(ctx, "cdp version=%s" % (ver.get("result", {}) or {}).get("product"))
    if not ensure_eureka(ctx):
        raise RuntimeError("failed to enter eureka mode")
    wait_or_deadline(ctx, 2)
    s0 = state() or {}
    ctx["baseline"] = {"nodes": s0.get("nodes"), "msgLike": s0.get("msgLike"),
                       "acks": s0.get("acks"), "avail_mb": avail_mb()}
    log(ctx, "preflight ok baseline=%s" % json.dumps(ctx["baseline"]))
    add_session(ctx)
    wait_or_deadline(ctx, 2)
    checkpoint(ctx, "p0")

    # ---- captures (triangulation) ----
    caps = {}
    if args.capture:
        cdir = os.path.join(ctx["run_dir"], "captures")
        os.makedirs(cdir, exist_ok=True)
        caps["bridge"] = SSECapture(f"http://127.0.0.1:{BRIDGE_PORT}/api/event", tag="bridge",
                                    raw_path=os.path.join(cdir, "bridge_api_event.jsonl")).start()
        caps["kernel_native"] = SSECapture(f"http://127.0.0.1:{KERNEL_PORT}/api/event", tag="kernel_native",
                                           raw_path=os.path.join(cdir, "kernel_native_event.jsonl")).start()
        caps["kernel_compat"] = SSECapture(f"http://127.0.0.1:{KERNEL_PORT}/event", tag="kernel_compat",
                                           raw_path=os.path.join(cdir, "kernel_compat_event.jsonl")).start()
        log(ctx, "captures started: bridge+kernel_native+kernel_compat")
        wait_or_deadline(ctx, 2)

    # ---- P1 long conversation ----
    ctx["phase"] = "P1_turns"
    i = 0
    while i < args.turns and time.monotonic() < ctx["deadline"] and not ctx["stop"]:
        text = "eureka soak turn %d uid=%s please acknowledge" % (i + 1, ctx.get("nonce") or ctx["run_id"])
        r = send_turn(ctx, i + 1, text, args.turn_timeout)
        log(ctx, "turn %d %s" % (i + 1, json.dumps(r, ensure_ascii=False)))
        if (i + 1) % 10 == 0:
            checkpoint(ctx, "p1_%d" % (i + 1), {"last": r,
                       "kekrnel_sessions": list_kernel_sessions()})
        i += 1
    ctx["phase"] = "P1_done"
    wait_or_deadline(ctx, args.settle)
    checkpoint(ctx, "p1_done")

    # ---- DB ground-truth: kernel sessions + assistant counts ----
    ctx["phase"] = "P2_db"
    sessions = list_kernel_sessions()
    sid_candidates = []
    for cap in caps.values():
        sid_candidates.extend(sorted(cap.session_ids))
    ctx["kernel_sessions_raw"] = sessions
    ctx["sid_candidates"] = sorted(set(sid_candidates))
    db = {}
    for sid in ctx["sid_candidates"]:
        db[sid] = message_counts(sid)
    ctx["db_counts"] = db
    log(ctx, "DB sessions=%s cands=%s db=%s" % (
        json.dumps(sessions, ensure_ascii=False)[:300], ctx["sid_candidates"],
        json.dumps(db, ensure_ascii=False)[:400]))
    checkpoint(ctx, "p2_db", {"db": db, "sessions": sessions})

    # ---- capture summaries ----
    ctx["phase"] = "P3_closeout"
    ctx["capture_summaries"] = {k: c.summary() for k, c in caps.items()}
    ctx["shared_after"] = health()
    ctx["result_extra"] = {
        "db_counts": db, "sid_candidates": ctx["sid_candidates"],
        "kernel_sessions": sessions,
        "captures": ctx["capture_summaries"],
    }
    return ctx["result_extra"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--turns", type=int, default=20)
    ap.add_argument("--turn-timeout", type=float, default=25.0)
    ap.add_argument("--settle", type=float, default=8.0)
    ap.add_argument("--deadline", type=float, default=580.0)
    ap.add_argument("--capture", action="store_true", default=True)
    ap.add_argument("--no-capture", dest="capture", action="store_false")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    run_dir = os.path.join(HERE, "run_" + args.run_id)
    ctx = {
        "run_id": args.run_id, "run_dir": run_dir, "start": time.monotonic(),
        "deadline": time.monotonic() + args.deadline, "stop": False,
        "stop_event": threading.Event(), "phase": "init",
        "turns_done": 0, "turns_posted": 0, "turn_miss": 0, "turn_ack_miss": 0,
        "conv_errors": 0, "n_samples": 0, "log_lines": [],
        "nonce": args.run_id.replace("_", ""),
        "samples_path": os.path.join(run_dir, "samples.jsonl"),
        "turns_path": os.path.join(run_dir, "turns.jsonl"),
    }
    os.makedirs(run_dir, exist_ok=True)
    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()
    result = {"run_id": args.run_id, "approval_ref": APPROVAL_REF, "status": "running",
              "ports": {"api": API_PORT, "kernel": KERNEL_PORT, "bridge": BRIDGE_PORT,
                        "cdp": CDP_PORT, "stub": STUB_PORT}}
    try:
        extra = run(ctx, args)
        result["extra"] = extra
        result["status"] = "measured"
    except Exception as exc:  # noqa: BLE001
        result["status"] = "BLOCKED_exception"
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        log(ctx, "FATAL %r" % (exc,))
    finally:
        ctx["stop"] = True
        ctx["stop_event"].set()
        for k in ("turns_done", "turns_posted", "turn_miss", "turn_ack_miss",
                  "conv_errors", "n_samples"):
            result[k] = ctx[k]
        result["elapsed_s"] = round(time.monotonic() - ctx["start"], 1)
        result["baseline"] = ctx.get("baseline")
        result["shared_before"] = ctx.get("shared_before")
        result["shared_after"] = ctx.get("shared_after")
        result["acked_live_ratio"] = (
            round((ctx["turns_posted"] - ctx["turn_ack_miss"]) / ctx["turns_posted"], 4)
            if ctx["turns_posted"] else None)
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(HERE, "repro.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(ctx["log_lines"]) + "\n")
    log(ctx, "DONE status=%s posted=%s ack_miss=%s conv=%s elapsed=%s ack_ratio=%s" % (
        result["status"], result["turns_posted"], result["turn_ack_miss"],
        result["conv_errors"], result["elapsed_s"], result.get("acked_live_ratio")))
    return 0 if result["status"] == "measured" else 2


if __name__ == "__main__":
    raise SystemExit(main())
