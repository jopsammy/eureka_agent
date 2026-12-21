# -*- coding: utf-8 -*-
"""L-R3 front-end soak driver (offset-343 isolated stack).

Phases (one <=300s segment each):
  monaco   open IDE panel, cycle code files N times; verify monaco model count does
           not grow (should return to <=1) and listeners/DOM/heap don't grow linearly.
  gov      open cluster tree + governance dock (Geass/Homura/GN-004 families); toggle
           open/close N times; verify DOM/listener settle.
  panels   cluster-tree / blackbox / xterm regression after new dist.
  idle     panels open (IDE Monaco file + cluster + gov dock), sample every 5s; verify
           warm slope ~0 for renderer RSS / DOM / listeners / monaco models.

Code-level hard deadline + watchdog. Never kills the stack (cleanup.py) nor touches the
shared/external stack.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import traceback
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui  # noqa: E402

REPO = r"D:\eureka_agent"
OFFSET = 343
TAG = f"dev-{OFFSET}"
APPROVAL_REF = "human-20261205-longrun-soak"
CODE_FILES = ["start_dev.py", "bridge_guardian.py", "run_pnpm.py", "case_result.json"]


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(ctx, msg):
    line = "[%7.1fs] %s" % (time.monotonic() - ctx["start"], msg)
    ctx["log_lines"].append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def sampler(ctx):
    low_streak = 0
    while not ctx["stop"]:
        t0 = time.monotonic()
        try:
            row = ui.sample(ctx["phase"], ctx["run_id"])
            av = row.get("avail_mb")
            if isinstance(av, (int, float)):
                ctx["avail_min"] = av if ctx.get("avail_min") is None else min(ctx["avail_min"], av)
                if av < 6144:
                    low_streak += 1
                    log(ctx, "LOW_AVAIL %sMB streak=%d" % (av, low_streak))
                    if low_streak >= 2:
                        log(ctx, "STOP sustained avail<6144MB (%s) -> hard resource gate" % av)
                        ctx["stop"] = True
                        ctx["stop_event"].set()
                else:
                    low_streak = 0
            with open(ctx["samples_path"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            ctx["n_samples"] += 1
        except Exception as exc:  # noqa: BLE001
            log(ctx, "sampler error %r" % (exc,))
        ctx["stop_event"].wait(max(0.5, 5.0 - (time.monotonic() - t0)))


def open_file_path(path):
    """Click the antd tree title equal to path; returns ok + models after."""
    r = ui.title_click(path)
    time.sleep(0.7)
    return r


def pick_files():
    titles = set(ui.tree_titles())
    return [f for f in CODE_FILES if f in titles]


def phase_monaco(ctx, args):
    ui.ensure_eureka()
    ui.open_ide()
    time.sleep(1.8)
    files = pick_files() or CODE_FILES[:2]
    log(ctx, "monaco files=%s n=%d" % (files, args.switch_count))
    switches = []
    # baseline: no file open
    base_models = ui.monaco_models()
    base_m = ui.metrics()
    log(ctx, "baseline models=%s monacoEls=%s" % (base_models.get("models"), base_m.get("monaco")))
    opened = []
    for i in range(args.switch_count):
        if time.monotonic() >= ctx["deadline"] - 5 or ctx["stop"]:
            break
        path = files[i % len(files)]
        r = open_file_path(path)
        mm = ui.monaco_models()
        m = ui.metrics()
        rec = {"i": i, "file": path, "ok": bool(r and r.get("ok")),
               "models": mm.get("models"), "models_ok": mm.get("ok"),
               "model_uris": mm.get("uris"),
               "monacoEls": m.get("monaco"), "viewLines": m.get("viewLines"),
               "nodes": m.get("nodes"), "ideTree": m.get("ideTree"),
               "heap_used": (m.get("memory") or {}).get("used"),
               "docL": ui.listener_count("document"), "winL": ui.listener_count("window")}
        switches.append(rec)
        opened.append(path)
        with open(ctx["switch_path"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if (i + 1) % 10 == 0:
            log(ctx, "switch %d file=%s models=%s monacoEls=%s nodes=%s docL=%s" % (
                i + 1, path, rec["models"], rec["monacoEls"], rec["nodes"], rec["docL"]))
    # close panel -> model should drop / not grow
    opened_models = [s["models"] for s in switches if isinstance(s.get("models"), int)]
    log(ctx, "close IDE panel (model-down test)")
    ui.close_ide()
    time.sleep(1.8)
    close_models = ui.monaco_models()
    close_m = ui.metrics()
    # reopen + open one file -> back to 1, not accumulated
    ui.open_ide()
    time.sleep(1.5)
    open_file_path(files[0])
    time.sleep(0.8)
    reopen_models = ui.monaco_models()
    result = {
        "files": files, "switch_count": len(switches),
        "baseline_models": base_models.get("models"),
        "models_series": opened_models,
        "models_min": min(opened_models) if opened_models else None,
        "models_max": max(opened_models) if opened_models else None,
        "models_last": opened_models[-1] if opened_models else None,
        "distinct_files": sorted(set(opened)),
        "close_models": close_models.get("models"),
        "close_monacoEls": close_m.get("monaco"),
        "close_docL": close_m.get("docListeners"),
        "reopen_models": reopen_models.get("models"),
        "reopen_monacoEls": (ui.metrics() or {}).get("monaco"),
    }
    return result


def phase_gov(ctx, args):
    ui.ensure_eureka()
    # ClusterTreePanel (which mounts GovernanceDockView) is present when IDE+cluster open.
    ui.open_ide()
    time.sleep(1.4)
    ui.open_cluster()
    time.sleep(1.0)
    if not ui.ev("!!document.querySelector('[data-gov-dock-toggle=\"true\"]')"):
        r = drive_add_turn(ctx)
        log(ctx, "gov bootstrap turn acked=%s" % r.get("acked"))
        time.sleep(1.0)
    toggles = []
    for i in range(args.switch_count):
        if time.monotonic() >= ctx["deadline"] - 5 or ctx["stop"]:
            break
        r_open = ui.open_gov()
        time.sleep(0.5)
        m1 = ui.metrics()
        r_close = ui.toggle_gov()
        time.sleep(0.4)
        m2 = ui.metrics()
        rec = {"i": i, "opened": bool(r_open and r_open.get("ok")),
               "open": {"govDock": m1.get("govDock"), "govOpen": m1.get("govOpen"),
                        "govFams": m1.get("govFams"), "govMembers": m1.get("govMembers"),
                        "govEmpty": m1.get("govEmpty"), "nodes": m1.get("nodes"),
                        "docL": ui.listener_count("document"), "winL": ui.listener_count("window")},
               "closed": {"govDock": m2.get("govDock"), "govOpen": m2.get("govOpen"),
                          "nodes": m2.get("nodes"), "docL": ui.listener_count("document")}}
        toggles.append(rec)
        with open(ctx["switch_path"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"phase": "gov", **rec}, ensure_ascii=False) + "\n")
        if (i + 1) % 5 == 0:
            log(ctx, "gov toggle %d open=%s fams=%s nodes=%s docL=%s" % (
                i + 1, m1.get("govDock"), m1.get("govFams"), m1.get("nodes"), rec["open"]["docL"]))
    # settle at closed
    if (ui.metrics() or {}).get("govOpen") == "true":
        ui.toggle_gov()
        time.sleep(0.3)
    opens = [t["open"] for t in toggles]
    dock_seen = sum(1 for o in opens if o.get("govDock") is True)
    fams_seen = next((o.get("govFams") for o in opens if o.get("govFams")), None)
    closed_after = [t["closed"] for t in toggles]
    dock_closed = sum(1 for c in closed_after if c.get("govDock") is None or c.get("govDock") is False)
    return {"toggles": len(toggles), "dock_open_seen": dock_seen,
            "dock_closed_seen": dock_closed, "families": fams_seen,
            "first_open": opens[0] if opens else None,
            "last_open": opens[-1] if opens else None}


def drive_add_turn(ctx):
    import drive
    nonce = ctx["run_id"]
    base = (ui.stub_stats() or {}).get("requests", 0)
    drive.set_input("eureka soak govprobe uid=%s turn 1 please acknowledge" % nonce)
    time.sleep(0.25)
    drive.click_send()
    acked = False
    for _ in range(20):
        time.sleep(0.5)
        if "SOAK-ACK" in (drive.body_text() or ""):
            acked = True
            break
    return {"acked": acked, "stub_req": (ui.stub_stats() or {}).get("requests"),
            "base": base}


def phase_panels(ctx, args):
    ui.ensure_eureka()
    out = {}
    ui.open_cluster()
    time.sleep(1.2)
    m = ui.metrics()
    out["cluster"] = {"panel": m.get("cluster"), "nodeCount": m.get("clusterNodeCount"),
                      "blackbox": m.get("blackbox"), "nodes": m.get("nodes")}
    ui.open_gov()
    time.sleep(0.4)
    mg = ui.metrics()
    out["gov"] = {"dock": mg.get("govDock"), "fams": mg.get("govFams"),
                  "empty": mg.get("govEmpty"), "members": mg.get("govMembers")}
    ui.open_ide()
    time.sleep(1.8)
    mi = ui.metrics()
    out["ide_xterm"] = {"xterm": mi.get("xterm"), "ideTree": mi.get("ideTree"),
                        "monaco_before_file": mi.get("monaco")}
    files = pick_files()
    if files:
        open_file_path(files[0])
        mm = ui.monaco_models()
        out["ide_file"] = {"file": files[0], "monaco": (ui.metrics() or {}).get("monaco"),
                           "models": mm.get("models")}
    out["blackbox_present"] = (ui.metrics() or {}).get("blackbox")
    return out


def phase_idle(ctx, args):
    ui.ensure_eureka()
    ui.open_ide()
    time.sleep(1.6)
    files = pick_files()
    if files:
        open_file_path(files[0])
    ui.open_cluster()
    time.sleep(1.0)
    ui.open_gov()
    time.sleep(0.5)
    m = ui.metrics()
    log(ctx, "idle setup nodes=%s monaco=%s xterm=%s govDock=%s" % (
        m.get("nodes"), m.get("monaco"), m.get("xterm"), m.get("govDock")))
    t0 = time.monotonic()
    while time.monotonic() - t0 < args.idle and time.monotonic() < ctx["deadline"] - 5 and not ctx["stop"]:
        ctx["stop_event"].wait(1.0)
    mm = ui.monaco_models()
    return {"idle_s": round(time.monotonic() - t0, 1), "end_models": mm.get("models"),
            "end_nodes": (ui.metrics() or {}).get("nodes")}


def run(ctx, args):
    os.makedirs(ctx["run_dir"], exist_ok=True)
    open(ctx["samples_path"], "w").close()
    open(ctx["switch_path"], "w").close()
    log(ctx, "run_id=%s phase=%s approval=%s switch_count=%d idle=%d deadline=%ss" % (
        ctx["run_id"], args.phase, APPROVAL_REF, args.switch_count, args.idle, args.deadline))

    # P0 preflight / self-check
    ctx["phase"] = "P0_preflight"
    ver = ui.cdp.call("Browser.getVersion", port=ui.CDP_PORT, match=ui.MATCH)
    tgt = ui.cdp.page_target(port=ui.CDP_PORT, match=ui.MATCH)
    if not tgt:
        raise RuntimeError("no CDP page target")
    if not ui.ensure_eureka():
        raise RuntimeError("failed to enter eureka mode")
    time.sleep(1.0)
    s0 = ui.state()
    m0 = ui.metrics()
    ctx["preflight"] = {"cdp_product": (ver.get("result", {}) or {}).get("product"),
                        "page_url": tgt.get("url"), "page_title": tgt.get("title"),
                        "madoka": s0.get("madoka"), "phase": s0.get("phase"),
                        "nodes": m0.get("nodes"), "time_origin": m0.get("timeOrigin"),
                        "own_shared": ui.listeners(ui.SHARED_PORTS),
                        "own_external": ui.listeners(ui.EXTERNAL_PORTS)}
    log(ctx, "preflight %s" % json.dumps(ctx["preflight"], ensure_ascii=False))
    checkpoint(ctx, "p0")

    extra = {}
    if args.phase == "monaco":
        extra["monaco"] = phase_monaco(ctx, args)
    elif args.phase == "gov":
        extra["gov"] = phase_gov(ctx, args)
    elif args.phase == "panels":
        extra["panels"] = phase_panels(ctx, args)
    elif args.phase == "idle":
        extra["idle"] = phase_idle(ctx, args)
    return extra


def checkpoint(ctx, name, extra=None):
    payload = {"name": name, "phase": ctx["phase"], "n_samples": ctx["n_samples"],
               "elapsed_s": round(time.monotonic() - ctx["start"], 1), "ts": now_iso()}
    if extra:
        payload.update(extra)
    with open(os.path.join(ctx["run_dir"], "checkpoint_%s.json" % name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    log(ctx, "CHECKPOINT %s" % json.dumps(payload, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="panels", choices=["monaco", "gov", "panels", "idle"])
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--switch-count", type=int, default=30)
    ap.add_argument("--idle", type=int, default=180)
    ap.add_argument("--deadline", type=float, default=280.0)
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    run_dir = os.path.join(HERE, "run_" + args.run_id)
    ctx = {"run_id": args.run_id, "run_dir": run_dir, "start": time.monotonic(),
           "deadline": time.monotonic() + args.deadline, "stop": False,
           "stop_event": threading.Event(), "phase": "init", "n_samples": 0,
           "avail_min": None, "log_lines": [],
           "samples_path": os.path.join(run_dir, "samples.jsonl"),
           "switch_path": os.path.join(run_dir, "switches.jsonl")}
    os.makedirs(run_dir, exist_ok=True)
    result = {"run_id": args.run_id, "phase": args.phase, "approval_ref": APPROVAL_REF,
              "status": "running", "offset": OFFSET,
              "owners_before": {"shared": ui.listeners(ui.SHARED_PORTS),
                                "external": ui.listeners(ui.EXTERNAL_PORTS)},
              "avail_start_mb": ui.avail_mb()}
    lock = threading.Lock()

    def _write(tag):
        if result.get("_written"):
            return False
        result["_written"] = True
        result["status"] = tag
        result["n_samples"] = ctx["n_samples"]
        result["elapsed_s"] = round(time.monotonic() - ctx["start"], 1)
        result["preflight"] = ctx.get("preflight")
        result["avail_min_mb"] = ctx.get("avail_min")
        result["owners_after"] = {"shared": ui.listeners(ui.SHARED_PORTS),
                                  "external": ui.listeners(ui.EXTERNAL_PORTS)}
        result["avail_end_mb"] = ui.avail_mb()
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
            _write("WATCHDOG_TIMEOUT")
        os._exit(124)

    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()
    threading.Thread(target=_watchdog, name="watchdog", daemon=True).start()
    try:
        extra = run(ctx, args)
        with lock:
            result["extra"] = extra
        _write("measured")
    except Exception as exc:  # noqa: BLE001
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        log(ctx, "FATAL %r" % (exc,))
        with lock:
            _write("BLOCKED_exception")
    finally:
        ctx["stop"] = True
        ctx["stop_event"].set()
        time.sleep(0.3)
        with lock:
            _write(result.get("status") if result.get("_written") else "measured")
    log(ctx, "DONE status=%s samples=%d elapsed=%s" % (
        result.get("status"), ctx["n_samples"], result.get("elapsed_s")))
    return 0 if result.get("status") == "measured" else 2


if __name__ == "__main__":
    raise SystemExit(main())
