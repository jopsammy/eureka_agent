# -*- coding: utf-8 -*-
"""L-R2 renderer / EurekaAgentService long-run soak driver (offset-342 isolated stack).

Assumes the isolated full stack is already up (bringup.py). Attaches over CDP 9675 to the
eureka UI at vite 5515 and drives real UI turns through EurekaAgentService while sampling
every 5s: renderer DOM/heap/listeners, electron main/renderer/utility/gpu + kernel/bridge/
hsg/stub RSS/CPU/handles, message-list / cluster-tree / blackbox / monaco / xterm counts,
SSE stub request count, system avail.

Phases (one <=280s segment per invocation; cumulative across segments >100 turns):
  --phase turns     drive N live turns (unique nonce token) + optional bridge SSE capture
                    + independent DB truth (rm_message) comparison for H15
  --phase idle      steady-state sampling only (SSE/heartbeat/timers) for --idle seconds
  --phase reload    Page.reload xN, measure reconnect + history backfill + timeOrigin change
  --phase multisess add sessions and drive a few turns each; attempt switch-back
  --phase panels    expand candidate panels (cluster/blackbox/monaco/xterm), capture DOM/mem

Code-level hard deadline + watchdog. Does NOT kill the stack (cleanup.py) and never touches
the shared stack / external dev stack.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import sqlite3
import sys
import threading
import time
import traceback
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402
import drive  # noqa: E402
from sse_capture import SSECapture, fetch_json  # noqa: E402

REPO = r"D:\eureka_agent"
OFFSET = 342
TAG = f"dev-{OFFSET}"
API_PORT = 23675
KERNEL_PORT = 23678
BRIDGE_PORT = 9112
HSG_PORT = 9121
CDP_PORT = 9675
STUB_PORT = 26993
SHARED_PORTS = [23336, 8770, 8779, 23333]
EXTERNAL_PORTS = [3004, 23732]
APPROVAL_REF = "human-20261205-longrun-soak"
DB_PATH = os.path.join(REPO, "test_reports", "instances", TAG, "kernel-data", "truth_eureka.db")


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


def listeners(ports):
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in ports:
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
    for port, role in ((KERNEL_PORT, "kernel"), (BRIDGE_PORT, "bridge"), (HSG_PORT, "hsg"),
                       (STUB_PORT, "stub")):
        pid = port_owner(port)
        if pid:
            out.append(proc_stat(pid, role))
    return out


def stub_stats():
    return fetch_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=2.0)


def health():
    return {
        "api": fetch_json(f"http://127.0.0.1:{API_PORT}/api/health", timeout=3.0),
        "bridge": fetch_json(f"http://127.0.0.1:{BRIDGE_PORT}/healthz", timeout=3.0),
        "kernel": fetch_json(f"http://127.0.0.1:{KERNEL_PORT}/healthz", timeout=3.0),
    }


def now_owners():
    return {"api": port_owner(API_PORT), "kernel": port_owner(KERNEL_PORT),
            "bridge": port_owner(BRIDGE_PORT), "hsg": port_owner(HSG_PORT),
            "stub": port_owner(STUB_PORT), "cdp": port_owner(CDP_PORT),
            "shared": listeners(SHARED_PORTS), "external": listeners(EXTERNAL_PORTS)}


def log(ctx, msg):
    line = "[%7.1fs] %s" % (time.monotonic() - ctx["start"], msg)
    ctx["log_lines"].append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def sample_once(ctx):
    m = drive.page_metrics()
    if not isinstance(m, dict):
        m = {}
    doc_l = cdp.listener_count("document", port=CDP_PORT, match="5515")
    win_l = cdp.listener_count("window", port=CDP_PORT, match="5515")
    return {
        "ts": now_iso(), "run_id": ctx["run_id"], "phase": ctx["phase"],
        "segment": ctx.get("segment"), "turn": ctx["turns_done"],
        "avail_mb": avail_mb(),
        "renderer": {
            "nodes": m.get("nodes"), "body_len": m.get("bodyLen"),
            "msg_like": m.get("msgLike"), "msg_data": m.get("msgData"),
            "cluster": m.get("cluster"), "blackbox": m.get("blackbox"),
            "monaco": m.get("monaco"), "xterm": m.get("xterm"),
            "textareas": m.get("textareas"), "buttons": m.get("buttons"),
            "doc_listeners": doc_l, "win_listeners": win_l,
            "heap_used": (m.get("memory") or {}).get("used"),
            "heap_total": (m.get("memory") or {}).get("total"),
            "time_origin": m.get("timeOrigin"), "hash": m.get("hash"),
        },
        "proc": collect_procs(),
        "stub": stub_stats(),
        "turns_done": ctx["turns_done"], "turns_posted": ctx["turns_posted"],
        "turn_ack_miss": ctx["turn_ack_miss"],
        "conv_errors": ctx["conv_errors"],
        "listeners": listeners(SHARED_PORTS + [API_PORT, KERNEL_PORT, BRIDGE_PORT, HSG_PORT, CDP_PORT, STUB_PORT]),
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
    timeOrigin: performance.timeOrigin,
    tail: body.slice(-240),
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
    if not pos or "x" not in pos:
        return False
    cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT, match="5515")
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, port=CDP_PORT, match="5515")
    for _ in range(20):
        time.sleep(1.0)
        s = state() or {}
        if s.get("madoka") == "eureka" and s.get("phase") in (None, "idle"):
            return True
    return (state() or {}).get("madoka") == "eureka"


def add_session(ctx):
    r = drive.ev("(" + r"""() => { const b=[...document.querySelectorAll('button')].find(x=>(x.innerText||'').trim()==='添加会话');
      if(!b){const b2=[...document.querySelectorAll('button,a,[role=button]')].find(x=>/添加会话|New Chat|新建/.test(x.innerText||'')); if(b2){b2.click();return {ok:true,via:'text'};} return {ok:false};}
      b.click(); return {ok:true,via:'exact'}; }""" + ")()")
    time.sleep(2.2)
    log(ctx, "add_session %s" % r)
    return r


def probe_markers(user_marker, token):
    expr = r"""(function(m1,m2){
      const t=document.body?document.body.innerText:'';
      return {posted:t.includes(m1), acked:t.includes(m2),
              convErr:t.includes('TurnConvergenceError')||t.includes('回合中断'),
              nodes:document.getElementsByTagName('*').length,
              acks:(t.match(/SOAK-ACK/g)||[]).length};
    })(%s,%s)""" % (json.dumps(user_marker), json.dumps(token))
    return drive.ev(expr)


def send_turn(ctx, idx, timeout):
    nonce = ctx["nonce"]
    user_marker = "turn %d uid=%s" % (idx, nonce)
    text = "eureka soak %s please acknowledge" % user_marker
    token = "SOAK-ACK:%s-T%d" % (nonce, idx)
    base_req = (stub_stats() or {}).get("requests", 0)
    drive.set_input(text)
    time.sleep(0.18)
    drive.click_send()
    t0 = time.monotonic()
    posted = acked = conv = False
    post_at = ack_at = None
    req = base_req
    while time.monotonic() - t0 < timeout and time.monotonic() < ctx["deadline"]:
        time.sleep(0.35)
        pr = probe_markers(user_marker, token)
        if not isinstance(pr, dict):
            pr = {}
        st = stub_stats() or {}
        if isinstance(st.get("requests"), int):
            req = st["requests"]
        if pr.get("posted") or (isinstance(req, int) and isinstance(base_req, int) and req > base_req):
            posted = True
            if post_at is None:
                post_at = round(time.monotonic() - t0, 2)
        if pr.get("acked"):
            acked = True
            if ack_at is None:
                ack_at = round(time.monotonic() - t0, 2)
            break
        if pr.get("convErr"):
            conv = True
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
    rec = {"idx": idx, "posted": posted, "acked": acked, "conv_err": conv, "dt": dt,
           "post_at": post_at, "ack_at": ack_at, "stub_req": req,
           "acks_after": (state() or {}).get("acks")}
    with open(ctx["turns_path"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def db_truth(nonce):
    """Independent ground truth: read kernel truth DB rm_message for this run's nonce."""
    out = {"db": DB_PATH, "exists": os.path.isfile(DB_PATH)}
    if not out["exists"]:
        out["error"] = "db_missing"
        return out
    try:
        c = sqlite3.connect(DB_PATH, timeout=5.0)
        c.execute("PRAGMA busy_timeout=3000")
        like = "%" + nonce + "%"
        rows = list(c.execute(
            "select session_id, role, count(1) from rm_message where content like ? "
            "group by session_id, role", (like,)))
        by_sid = {}
        for sid, role, n in rows:
            by_sid.setdefault(sid, {})[role] = n
        out["by_sid"] = by_sid
        out["assistant_nonce"] = sum(v.get("assistant", 0) for v in by_sid.values())
        out["user_nonce"] = sum(v.get("user", 0) for v in by_sid.values())
        # sessions ordered by update for context
        try:
            out["recent_sessions"] = [
                {"sid": r[0], "state": r[1], "updated_at_ms": r[2]}
                for r in c.execute("select session_id, state, updated_at_ms from rm_session order by updated_at_ms desc limit 6")
            ]
        except Exception as exc:  # noqa: BLE001
            out["recent_error"] = repr(exc)
        c.close()
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def reload_phase(ctx, n):
    reloads = []
    for ridx in range(n):
        if time.monotonic() >= ctx["deadline"] - 15:
            break
        before = state() or {}
        acks_before = before.get("acks", 0)
        to_before = before.get("timeOrigin")
        t0 = time.monotonic()
        drive.reload()
        complete_at = recovered = None
        ack_at = None
        after = {}
        for _ in range(45):
            time.sleep(1.0)
            s = state() or {}
            after = s
            if s.get("ready") == "complete" and complete_at is None:
                complete_at = round(time.monotonic() - t0, 1)
            if complete_at is not None and s.get("timeOrigin") != to_before:
                if s.get("madoka") is None:
                    ensure_eureka(ctx)
                    s = state() or {}
                    after = s
                if s.get("acks", 0) >= max(1, acks_before) or s.get("bodyLen", 0) > 200:
                    ack_at = round(time.monotonic() - t0, 1)
                    recovered = True
                    break
        rec = {"idx": ridx, "acks_before": acks_before,
               "acks_after": after.get("acks"), "ready": after.get("ready"),
               "madoka": after.get("madoka"), "time_origin_changed": after.get("timeOrigin") != to_before,
               "time_origin_after": after.get("timeOrigin"),
               "complete_at_s": complete_at, "recovered_at_s": ack_at, "recovered": bool(recovered)}
        reloads.append(rec)
        log(ctx, "reload %s" % json.dumps(rec, ensure_ascii=False))
        ensure_eureka(ctx)
    return reloads


def multisess_phase(ctx, sessions, turns_each):
    res = []
    for k in range(sessions):
        if time.monotonic() >= ctx["deadline"] - 20:
            break
        add_session(ctx)
        base = ctx["turns_done"]
        rr = []
        for t in range(turns_each):
            if time.monotonic() >= ctx["deadline"] - 10:
                break
            rr.append(send_turn(ctx, base + t + 1, ctx["turn_timeout"]))
        res.append({"session": k + 2, "turns": rr})
    # attempt switch-back to first session row
    switch = {"ok": False}
    try:
        rows = drive.session_rows() or []
        if rows:
            r = drive.ev("(" + r"""() => { const rows=[...document.querySelectorAll('[class*=session],[class*=Session],[data-testid*=session]')]
              .filter(e=>{const r=e.getBoundingClientRect();return r.width>30&&r.height>10;});
              if(!rows.length) return {ok:false}; rows[0].click(); return {ok:true, text:(rows[0].innerText||'').slice(0,60)}; }""" + ")()")
            time.sleep(2.0)
            s = state() or {}
            switch = {"ok": bool(r and r.get("ok")), "row": r, "acks": s.get("acks"),
                      "nodes": s.get("nodes"), "bodyLen": s.get("bodyLen")}
        else:
            switch = {"ok": False, "reason": "no rows"}
    except Exception as exc:  # noqa: BLE001
        switch = {"ok": False, "error": repr(exc)}
    return {"sessions": res, "switch_back": switch}


def panels_phase(ctx):
    before = drive.page_metrics() or {}
    labels = drive.onclick_texts() or []
    attempts = []
    for needle in ["集群", "Cluster", "森林", "Forest", "黑盒", "BlackBox", "blackbox",
                   "治理", "Govern", "Monaco", "Code", "终端", "Terminal", "xterm"]:
        if time.monotonic() >= ctx["deadline"] - 10:
            break
        r = drive.click_text_contains(needle)
        time.sleep(0.7)
        m = drive.page_metrics() or {}
        attempts.append({"needle": needle, "clicked": bool(r and r.get("ok")),
                         "result": r, "nodes": m.get("nodes"), "msgLike": m.get("msgLike"),
                         "cluster": m.get("cluster"), "blackbox": m.get("blackbox"),
                         "monaco": m.get("monaco"), "xterm": m.get("xterm")})
        log(ctx, "panel %s -> %s" % (needle, json.dumps({k: m.get(k) for k in ("nodes", "cluster", "blackbox", "monaco", "xterm")}, ensure_ascii=False)))
    after = drive.page_metrics() or {}
    return {"labels": labels, "attempts": attempts,
            "before": {k: before.get(k) for k in ("nodes", "cluster", "blackbox", "monaco", "xterm", "msgLike")},
            "after": {k: after.get(k) for k in ("nodes", "cluster", "blackbox", "monaco", "xterm", "msgLike")}}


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
    log(ctx, "run_id=%s phase=%s approval=%s turns=%d idle=%d deadline=%ss" % (
        ctx["run_id"], args.phase, APPROVAL_REF, args.turns, args.idle, args.deadline))

    # ----- P0 preflight -----
    ctx["phase"] = "P0_preflight"
    ver = cdp.call("Browser.getVersion", port=CDP_PORT, match="5515")
    product = (ver.get("result", {}) or {}).get("product")
    tgt = cdp.page_target(port=CDP_PORT, match="5515")
    s0 = state() or {}
    ctx["preflight"] = {"cdp_product": product,
                        "page_url": (tgt or {}).get("url"),
                        "page_title": (tgt or {}).get("title"),
                        "madoka": s0.get("madoka"), "ready": s0.get("ready"),
                        "title": s0.get("title") if isinstance(s0, dict) else None,
                        "time_origin": s0.get("timeOrigin"), "nodes": s0.get("nodes"),
                        "hash": s0.get("hash")}
    log(ctx, "preflight %s" % json.dumps(ctx["preflight"], ensure_ascii=False))
    if not tgt:
        raise RuntimeError("no CDP page target")
    if not ensure_eureka(ctx):
        raise RuntimeError("failed to enter eureka mode")
    wait_or_deadline(ctx, 2)
    ctx["baseline"] = state() or {}
    checkpoint(ctx, "p0")

    extra = {}
    if args.phase in ("turns", "multisess") and args.add_session:
        add_session(ctx)
        wait_or_deadline(ctx, 1.5)

    caps = {}
    if args.capture and args.phase == "turns":
        cdir = os.path.join(ctx["run_dir"], "captures")
        os.makedirs(cdir, exist_ok=True)
        caps["bridge"] = SSECapture(f"http://127.0.0.1:{BRIDGE_PORT}/api/event", tag="bridge",
                                    raw_path=os.path.join(cdir, "bridge_api_event.jsonl")).start()
        caps["kernel_native"] = SSECapture(f"http://127.0.0.1:{KERNEL_PORT}/api/event", tag="kernel_native",
                                           raw_path=os.path.join(cdir, "kernel_native_event.jsonl")).start()
        log(ctx, "captures started: bridge+kernel_native")
        wait_or_deadline(ctx, 1.5)

    if args.phase == "turns":
        ctx["phase"] = "P1_turns"
        for i in range(args.turns):
            if time.monotonic() >= ctx["deadline"] - 5 or ctx["stop"]:
                break
            idx = args.turn_start + i
            r = send_turn(ctx, idx, args.turn_timeout)
            log(ctx, "turn %d %s" % (idx, json.dumps(r, ensure_ascii=False)))
            if (i + 1) % 10 == 0:
                checkpoint(ctx, "p1_%d" % (i + 1), {"last": r})
        ctx["phase"] = "P1_done"
        wait_or_deadline(ctx, args.settle)
        checkpoint(ctx, "p1_done")
        ctx["phase"] = "P2_db"
        db = db_truth(ctx["nonce"])
        extra["db_truth"] = db
        log(ctx, "DB truth %s" % json.dumps(db, ensure_ascii=False)[:700])
        checkpoint(ctx, "p2_db", {"db": db})
        ctx["phase"] = "P3_closeout"
        extra["captures"] = {k: c.summary() for k, c in caps.items()}

    elif args.phase == "idle":
        ctx["phase"] = "P2_idle"
        extra["health_before"] = health()
        log(ctx, "idle start %ss" % args.idle)
        wait_or_deadline(ctx, args.idle)
        extra["health_after"] = health()
        checkpoint(ctx, "p2_idle_done")

    elif args.phase == "reload":
        ctx["phase"] = "P4_reload"
        extra["reloads"] = reload_phase(ctx, args.reloads)
        checkpoint(ctx, "p4_reload", {"reloads": extra["reloads"]})

    elif args.phase == "multisess":
        ctx["phase"] = "P3_multi"
        extra["multi"] = multisess_phase(ctx, args.sessions, args.turns_each)
        checkpoint(ctx, "p3_multi", {"multi": extra["multi"]})
        ctx["phase"] = "P2_db"
        extra["db_truth"] = db_truth(ctx["nonce"])
        checkpoint(ctx, "p2_db", {"db": extra["db_truth"]})

    elif args.phase == "panels":
        ctx["phase"] = "P5_panels"
        extra["panels"] = panels_phase(ctx)
        checkpoint(ctx, "p5_panels", {"panels": extra["panels"]})
        ctx["phase"] = "P2_db"
        extra["db_truth"] = db_truth(ctx["nonce"])

    for c in caps.values():
        c.stop()
    return extra


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="turns",
                    choices=["turns", "idle", "reload", "multisess", "panels"])
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--turns", type=int, default=25)
    ap.add_argument("--turn-start", type=int, default=1)
    ap.add_argument("--idle", type=int, default=240)
    ap.add_argument("--turn-timeout", type=float, default=10.0)
    ap.add_argument("--settle", type=float, default=5.0)
    ap.add_argument("--reloads", type=int, default=2)
    ap.add_argument("--sessions", type=int, default=2)
    ap.add_argument("--turns-each", type=int, default=3)
    ap.add_argument("--deadline", type=float, default=270.0)
    ap.add_argument("--add-session", action="store_true")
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
        "stop_event": threading.Event(), "phase": "init", "segment": OFFSET,
        "turns_done": 0, "turns_posted": 0, "turn_miss": 0, "turn_ack_miss": 0,
        "conv_errors": 0, "n_samples": 0, "log_lines": [],
        "nonce": args.run_id.replace("_", ""),
        "turn_timeout": args.turn_timeout,
        "samples_path": os.path.join(run_dir, "samples.jsonl"),
        "turns_path": os.path.join(run_dir, "turns.jsonl"),
    }
    os.makedirs(run_dir, exist_ok=True)
    result = {"run_id": args.run_id, "phase": args.phase, "approval_ref": APPROVAL_REF,
              "status": "running", "ports": {"api": API_PORT, "kernel": KERNEL_PORT,
              "bridge": BRIDGE_PORT, "hsg": HSG_PORT, "cdp": CDP_PORT, "stub": STUB_PORT},
              "owners_before": now_owners(), "avail_start_mb": avail_mb()}
    lock = threading.Lock()

    def _write_result(tag_status):
        if result.get("_written"):
            return False
        result["_written"] = True
        result["status"] = tag_status
        for k in ("turns_done", "turns_posted", "turn_miss", "turn_ack_miss",
                  "conv_errors", "n_samples"):
            result[k] = ctx[k]
        result["elapsed_s"] = round(time.monotonic() - ctx["start"], 1)
        result["baseline"] = ctx.get("baseline")
        result["preflight"] = ctx.get("preflight")
        result["owners_after"] = now_owners()
        result["avail_end_mb"] = avail_mb()
        result["acked_live_ratio"] = (
            round((ctx["turns_posted"] - ctx["turn_ack_miss"]) / ctx["turns_posted"], 4)
            if ctx["turns_posted"] else None)
        payload = {k: v for k, v in result.items() if not k.startswith("_")}
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(HERE, "soak_%s.log" % args.run_id), "w", encoding="utf-8") as fh:
            fh.write("\n".join(ctx["log_lines"]) + "\n")
        return True

    def _watchdog():
        hard = args.deadline + 30.0
        while time.monotonic() - ctx["start"] < hard:
            time.sleep(1.0)
        with lock:
            _write_result("WATCHDOG_TIMEOUT")
        os._exit(124)

    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()
    threading.Thread(target=_watchdog, name="watchdog", daemon=True).start()
    try:
        extra = run(ctx, args)
        with lock:
            result["extra"] = extra
        _write_result("measured")
    except Exception as exc:  # noqa: BLE001
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        log(ctx, "FATAL %r" % (exc,))
        with lock:
            _write_result("BLOCKED_exception")
    finally:
        ctx["stop"] = True
        ctx["stop_event"].set()
        time.sleep(0.2)
        with lock:
            _write_result(result.get("status") if result.get("_written") else "measured")
    log(ctx, "DONE status=%s posted=%s ack_miss=%s conv=%s elapsed=%s ratio=%s" % (
        result.get("status"), ctx["turns_posted"], ctx["turn_ack_miss"],
        ctx["conv_errors"], result.get("elapsed_s"), result.get("acked_live_ratio")))
    return 0 if result.get("status") == "measured" else 2


if __name__ == "__main__":
    raise SystemExit(main())
