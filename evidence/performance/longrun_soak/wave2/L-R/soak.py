# -*- coding: utf-8 -*-
"""L-R full-stack renderer/EurekaAgentService soak driver.

Assumes an isolated full stack is already up (see bringup.py): CDP 9673, eureka UI.
Samples every 5s (renderer DOM/heap/listeners, electron+kernel+bridge procs, avail,
stub request count); drives real UI turns through EurekaAgentService. Does NOT kill
the stack (cleanup.py does precise cleanup). Segments <=300s with checkpoints.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import time
import traceback
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402
import drive  # noqa: E402

REPO = r"D:\eureka_agent"
LR = HERE
API_PORT = 23673
KERNEL_PORT = 23676
BRIDGE_PORT = 9110
HSG_PORT = 9119
CDP_PORT = 9673
STUB_PORT = 26991
SHARED_PORTS = [23336, 8770, 8779]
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


def listeners():
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in SHARED_PORTS + [API_PORT, KERNEL_PORT, BRIDGE_PORT, HSG_PORT, CDP_PORT, STUB_PORT]:
                out[str(c.laddr.port)] = c.pid
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def port_owner(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
                return c.pid
    except Exception:
        pass
    return None


def proc_stat(pid, role):
    import psutil
    d = {"pid": int(pid), "role": role, "name": None, "rss_mb": None,
         "threads": None, "handles": None, "cpu_pct": None}
    try:
        p = psutil.Process(int(pid))
        d["name"] = p.name()
        d["rss_mb"] = round(p.memory_info().rss / 1048576.0, 2)
        d["threads"] = p.num_threads()
        try:
            d["handles"] = p.num_handles()
        except Exception:
            pass
        try:
            d["cpu_pct"] = round(p.cpu_percent(interval=None), 1)
        except Exception:
            pass
    except Exception as exc:  # noqa: BLE001
        d["error"] = type(exc).__name__
    return d


def collect_procs():
    import psutil
    out = [proc_stat(os.getpid(), "soak")]
    main = port_owner(API_PORT)
    if main:
        out.append(proc_stat(main, "electron_main"))
        try:
            for ch in psutil.Process(main).children(recursive=True):
                cl = " ".join(ch.cmdline() or [])
                if "--type=renderer" in cl:
                    role = "renderer"
                elif "--type=gpu" in cl:
                    role = "gpu"
                elif "--type=utility" in cl:
                    role = "utility"
                else:
                    role = "electron_other"
                out.append(proc_stat(ch.pid, role))
        except Exception:
            pass
    for port, role in ((KERNEL_PORT, "kernel"), (BRIDGE_PORT, "bridge"),
                       (HSG_PORT, "hsg"), (STUB_PORT + 1, "unused")):
        if role == "unused":
            continue
        pid = port_owner(port)
        if pid:
            out.append(proc_stat(pid, role))
    return out


def stub_stats():
    try:
        import urllib.request
        with urllib.request.urlopen(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def sample_once(ctx):
    m = drive.page_metrics() if isinstance(drive.page_metrics(), dict) else {}
    doc_l = cdp.listener_count("document", port=CDP_PORT)
    win_l = cdp.listener_count("window", port=CDP_PORT)
    return {
        "ts": now_iso(), "run_id": ctx["run_id"], "phase": ctx["phase"],
        "segment": ctx["segment"], "turn": ctx["turns_done"],
        "avail_mb": avail_mb(),
        "renderer": {
            "nodes": m.get("nodes"), "body_len": m.get("bodyLen"),
            "msg_like": m.get("msgLike"), "cluster": m.get("cluster"),
            "monaco": m.get("monaco"), "xterm": m.get("xterm"),
            "doc_listeners": doc_l, "win_listeners": win_l,
            "heap_used": (m.get("memory") or {}).get("used"),
            "heap_total": (m.get("memory") or {}).get("total"),
            "time_origin": m.get("timeOrigin"), "hash": m.get("hash"),
        },
        "proc": collect_procs(),
        "stub": stub_stats(),
               "turns_done": ctx["turns_done"], "turns_posted": ctx["turns_posted"], "turn_miss": ctx["turn_miss"],
               "turn_ack_miss": ctx["turn_ack_miss"],
        "conv_errors": ctx["conv_errors"],
        "listeners": listeners(),
    }


def sampler(ctx):
    while not ctx["stop"]:
        t0 = time.monotonic()
        try:
            s = sample_once(ctx)
            with open(ctx["samples_path"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(s, ensure_ascii=False) + "\n")
            ctx["n_samples"] += 1
        except Exception as exc:  # noqa: BLE001
            log(ctx, "sampler error %r" % (exc,))
        ctx["stop_event"].wait(max(0.5, 5.0 - (time.monotonic() - t0)))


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
    convErr: body.includes('TurnConvergenceError') || body.includes('回合中断'),
    addBtn: [...document.querySelectorAll('button')].filter(b=>(b.innerText||'').trim()==='添加会话').length,
    bodyLen: body.length,
    tail: body.slice(-260),
  };
}"""


def state():
    return drive.ev("(" + STATE_EXPR + ")()")


def ensure_eureka(ctx):
    s = state()
    if s.get("madoka") == "eureka":
        return True
    log(ctx, "toggling madoka -> eureka")
    drive.ev("(" + r"""() => { const sw=document.querySelector('[data-madoka-switch]'); if(!sw) return false;
      const t=sw.querySelector('[role=switch]')||sw; const r=t.getBoundingClientRect();
      return {x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)}; }""" + ")()")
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
    return state().get("madoka") == "eureka"


def add_session(ctx):
    r = drive.ev("(" + r"""() => { const b=[...document.querySelectorAll('button')].find(x=>(x.innerText||'').trim()==='添加会话');
      if(!b) return {ok:false}; b.click(); return {ok:true}; }""" + ")()")
    time.sleep(2.0)
    log(ctx, "add_session %s" % r)
    return r


def send_turn(ctx, text, timeout=9.0):
    before = state()
    base_acks = before.get("acks", 0)
    drive.set_input(text)
    time.sleep(0.25)
    drive.click_send()
    t0 = time.monotonic()
    posted = False
    acked = False
    conv = False
    post_at = None
    while time.monotonic() - t0 < timeout:
        time.sleep(0.7)
        s = state()
        full = drive.ev("document.body.innerText") or ""
        if text in full:
            posted = True
            if post_at is None:
                post_at = round(time.monotonic() - t0, 1)
        if s.get("acks", 0) > base_acks:
            acked = True
        if s.get("convErr"):
            conv = True
        if posted and acked:
            break
    dt = round(time.monotonic() - t0, 1)
    ctx["turns_done"] += 1
    if posted:
        ctx["turns_posted"] += 1
    else:
        ctx["turn_miss"] += 1
    if not acked:
        ctx["turn_ack_miss"] += 1
    if conv:
        ctx["conv_errors"] += 1
    return {"posted": posted, "acked": acked, "conv_err": conv, "dt": dt, "post_at": post_at}


def checkpoint(ctx, name, extra=None):
    payload = {"name": name, "segment": ctx["segment"], "phase": ctx["phase"],
        "turns_done": ctx["turns_done"], "turns_posted": ctx["turns_posted"], "turn_miss": ctx["turn_miss"],
        "turn_ack_miss": ctx["turn_ack_miss"],
               "conv_errors": ctx["conv_errors"], "n_samples": ctx["n_samples"],
               "elapsed_s": round(time.monotonic() - ctx["start"], 1), "ts": now_iso()}
    if extra:
        payload.update(extra)
    with open(os.path.join(ctx["run_dir"], "checkpoint_%s.json" % name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    log(ctx, "CHECKPOINT %s %s" % (name, json.dumps(payload, ensure_ascii=False)))


def wait_or_deadline(ctx, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not ctx["stop"] and time.monotonic() < ctx["deadline"]:
        ctx["stop_event"].wait(0.5)


def run(ctx, args):
    os.makedirs(ctx["run_dir"], exist_ok=True)
    open(ctx["samples_path"], "w").close()
    log(ctx, "run_id=%s approval=%s deadline=%ss turns=%d idle=%ss" % (
        ctx["run_id"], APPROVAL_REF, args.deadline, args.turns, args.idle))
    ctx["shared_before"] = listeners()
    log(ctx, "shared/procs listeners(before)=%s" % json.dumps(ctx["shared_before"]))

    # P0 preflight
    ctx["phase"] = "P0_preflight"
    ver = cdp.call("Browser.getVersion", port=CDP_PORT)
    log(ctx, "cdp version=%s" % (ver.get("result", {}) or {}).get("product"))
    if not ensure_eureka(ctx):
        raise RuntimeError("failed to enter eureka mode")
    # settle
    wait_or_deadline(ctx, 3)
    s0 = state()
    ctx["baseline"] = {"nodes": s0.get("nodes"), "msgLike": s0.get("msgLike"),
                       "acks": s0.get("acks"), "avail_mb": avail_mb()}
    log(ctx, "preflight ok baseline=%s" % json.dumps(ctx["baseline"]))
    add_session(ctx)
    wait_or_deadline(ctx, 2)
    checkpoint(ctx, "p0")

    # P1 long conversation
    ctx["phase"] = "P1_longconv"
    ctx["segment"] = 1
    seg_end = min(time.monotonic() + 290, ctx["deadline"])
    i = 0
    while i < args.turns and time.monotonic() < seg_end and not ctx["stop"]:
        r = send_turn(ctx, "eureka soak turn %d please acknowledge" % (i + 1), timeout=args.turn_timeout)
        if (i + 1) % 20 == 0:
            checkpoint(ctx, "p1_%d" % (i + 1), {"last": r})
        if args.smoke and i >= args.turns - 1:
            break
        i += 1
    checkpoint(ctx, "p1_done")

    # P2 idle (steady-state leak slope)
    ctx["phase"] = "P2_idle"
    ctx["segment"] = 2
    idle_sec = min(args.idle, max(10, ctx["deadline"] - time.monotonic() - 60))
    log(ctx, "idle start %.0fs" % idle_sec)
    wait_or_deadline(ctx, idle_sec)
    checkpoint(ctx, "p2_idle_done")

    # P3 multi-session
    ctx["phase"] = "P3_multi_session"
    ctx["segment"] = 3
    ms = []
    for k in range(2):
        if time.monotonic() >= ctx["deadline"] - 40:
            break
        add_session(ctx)
        wait_or_deadline(ctx, 1)
        rr = []
        for t in range(3):
            rr.append(send_turn(ctx, "multisess %d turn %d ack" % (k + 2, t + 1), timeout=args.turn_timeout))
        ms.append({"session": k + 2, "turns": rr})
    checkpoint(ctx, "p3_multi", {"multi": ms})

    # P4 reload / backfill (H28)
    ctx["phase"] = "P4_reload"
    ctx["segment"] = 4
    reloads = []
    for ridx in range(args.reloads):
        if time.monotonic() >= ctx["deadline"] - 20:
            break
        acks_before = state().get("acks", 0)
        t0 = time.monotonic()
        cdp.call("Page.reload", {"ignoreCache": False}, port=CDP_PORT, timeout=10)
        recovered = False
        complete_at = None
        ack_at = None
        for _ in range(40):
            time.sleep(1.0)
            s = state()
            if s.get("ready") == "complete" and complete_at is None:
                complete_at = round(time.monotonic() - t0, 1)
            if complete_at is not None and s.get("acks", 0) >= max(1, acks_before) and s.get("madoka") == "eureka":
                ack_at = round(time.monotonic() - t0, 1)
                recovered = True
                break
        reloads.append({"idx": ridx, "recovered": recovered, "complete_at_s": complete_at,
                        "acks_before": acks_before, "acks_after": state().get("acks"),
                        "ready_ack_s": ack_at})
        log(ctx, "reload %s" % json.dumps(reloads[-1]))
        # if mode lost, re-enter
        ensure_eureka(ctx)
    checkpoint(ctx, "p4_reload", {"reloads": reloads})

    ctx["phase"] = "P5_closeout"
    ctx["result_extra"] = {"reloads": reloads, "multi": ms}
    return ctx["result_extra"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--turns", type=int, default=100)
    ap.add_argument("--idle", type=int, default=150)
    ap.add_argument("--turn-timeout", type=float, default=9.0)
    ap.add_argument("--reloads", type=int, default=3)
    ap.add_argument("--deadline", type=int, default=600)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args(argv)
    if args.smoke:
        args.turns = min(args.turns, 6)
        args.idle = min(args.idle, 15)
        args.reloads = min(args.reloads, 1)
        args.deadline = min(args.deadline, 150)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    run_dir = os.path.join(LR, "run_" + args.run_id)
    ctx = {
        "run_id": args.run_id, "run_dir": run_dir, "start": time.monotonic(),
        "deadline": time.monotonic() + args.deadline, "stop": False,
        "stop_event": __import__("threading").Event(), "phase": "init", "segment": 0,
        "turns_done": 0, "turns_posted": 0, "turn_miss": 0, "turn_ack_miss": 0, "conv_errors": 0, "n_samples": 0,
        "log_lines": [], "samples_path": os.path.join(run_dir, "samples.jsonl"),
    }
    os.makedirs(run_dir, exist_ok=True)
    import threading
    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()
    result = {"run_id": args.run_id, "approval_ref": APPROVAL_REF, "status": "running"}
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
        result["turns_done"] = ctx["turns_done"]
        result["turns_posted"] = ctx["turns_posted"]
        result["turn_miss"] = ctx["turn_miss"]
        result["turn_ack_miss"] = ctx["turn_ack_miss"]
        result["conv_errors"] = ctx["conv_errors"]
        result["n_samples"] = ctx["n_samples"]
        result["elapsed_s"] = round(time.monotonic() - ctx["start"], 1)
        result["baseline"] = ctx.get("baseline")
        result["shared_before"] = ctx.get("shared_before")
        result["shared_after"] = listeners()
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(LR, "soak.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(ctx["log_lines"]) + "\n")
    log(ctx, "DONE status=%s turns=%s miss=%s conv=%s elapsed=%s" % (
        result["status"], result["turns_done"], result["turn_miss"],
        result["conv_errors"], result["elapsed_s"]))
    return 0 if result["status"] == "measured" else 2


if __name__ == "__main__":
    raise SystemExit(main())
