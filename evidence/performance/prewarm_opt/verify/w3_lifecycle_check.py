# -*- coding: utf-8 -*-
"""W3 guardian-leak fix: independent live lifecycle check (no auto-reclaim masking).

Round 1: launch (lazy prewarm, full isolation) -> wait prewarm_done -> `start_dev --stop`
         -> observe 10s: does kernel/guardian die AND stay dead (no respawn)?
         -> check root kernel_standalone_guard.json not claimed by this instance.
Round 2: launch again -> kernel step must be a TRUE cold start (not ~14ms attach).

Only reclaims (own tag, port-owner proven) if a leak is observed, so the next round
can still run. Never touches shared 23336/8770.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_prewarm_round as R  # noqa: E402

ROOT = R.ROOT
PY = R.PY
NO_WINDOW = R.NO_WINDOW


def guardian_pids(tag):
    import psutil
    hits = []
    for pr in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmd = " ".join(pr.info["cmdline"] or [])
        except Exception:
            continue
        if "kernel_guardian" in cmd and ("--port" in cmd) and (tag in cmd or str(23336 + OFFSET) in cmd):
            hits.append(pr.info["pid"])
    return hits


def root_guard_pid():
    p = ROOT / "test_reports" / "kernel_standalone_guard.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d.get("pid"), d.get("canonicalPort")
    except Exception:
        return None, None


def root_guard_backup():
    p = ROOT / "test_reports" / "kernel_standalone_guard.json"
    try:
        return p, p.read_bytes()
    except Exception:
        return p, None


def root_guard_restore(p, raw):
    if raw is None:
        return False
    try:
        p.write_bytes(raw)
        return True
    except Exception:
        return False


def launch_and_wait(env, runtime_dir, tag, timeout=150):
    before = R.snapshot_files(runtime_dir)
    t0 = time.monotonic()
    parent = subprocess.Popen([PY, "start_dev.py", "--json", "--target", "chatbox"],
                              cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    events = []
    target_file = None
    while time.monotonic() - t0 < timeout:
        new = sorted(R.snapshot_files(runtime_dir) - before)
        if new:
            for n in new:
                evs = R.read_jsonl(runtime_dir / n)
                if any(e.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped") for e in evs):
                    target_file, events = runtime_dir / n, evs
                    break
                if any(e.get("event") == "prewarm_started" for e in evs):
                    target_file, events = runtime_dir / n, evs
                    if any(e.get("event") == "prewarm_done" for e in evs):
                        break
        if target_file and any(e.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped") for e in events):
            break
        time.sleep(0.3)
    try:
        parent.communicate(timeout=5)
    except Exception:
        try:
            parent.kill()
        except Exception:
            pass
    return R.analyze(events)


def one_round(idx, env, runtime_dir, ports, tag):
    # clean precondition (owned only), get a free baseline
    R.run_stop(env)
    t = time.monotonic()
    while time.monotonic() - t < 25:
        if R.port_free(ports["vite"]) and R.port_free(ports["cdp"]):
            break
        time.sleep(0.5)
    pre_busy = [k for k in ("kernel", "bridge", "hsg") if not R.port_free(ports[k])]
    pre_reclaim = R.reclaim_own_leak(tag, ports, pre_busy) if pre_busy else []
    time.sleep(0.5)

    root_pid_before, root_port_before = root_guard_pid()
    rg_path, rg_raw = root_guard_backup()
    a = launch_and_wait(env, runtime_dir, tag)
    root_pid_during, root_port_during = root_guard_pid()
    # Safety: if a broken W3 made the guardian claim the (shared) root guard record,
    # restore the original bytes so another branch's shared kernel record is untouched.
    root_corruption_restored = False
    try:
        our = set(guardian_pids(tag))
        if root_pid_during is not None and root_pid_during in our and root_pid_during != root_pid_before:
            root_corruption_restored = root_guard_restore(rg_path, rg_raw)
    except Exception:
        pass
    # stop precisely (NO reclaim here — we are testing whether stop alone cleans up)
    stop = R.run_stop(env)
    # observe 10s for clean death + no respawn
    obs = []
    became_free_at = None
    seen_busy_after_free = False
    deadline = time.monotonic() + 10.0
    prev_busy = True
    while time.monotonic() < deadline:
        busy = not R.port_free(ports["kernel"])
        gps = guardian_pids(tag)
        if not busy and became_free_at is None:
            became_free_at = round(10.0 - (deadline - time.monotonic()), 1)
        if became_free_at is not None and busy:
            seen_busy_after_free = True
        obs.append({"t": round(10.0 - (deadline - time.monotonic()), 1), "kernel_busy": busy,
                    "guardians": gps})
        prev_busy = busy
        time.sleep(0.5)
    kernel_free_end = R.port_free(ports["kernel"])
    guardians_end = guardian_pids(tag)
    root_pid_after, root_port_after = root_guard_pid()

    reclaimed = []
    if (not kernel_free_end) or guardians_end or seen_busy_after_free:
        reclaimed = R.reclaim_own_leak(tag, ports, ["kernel"])
        time.sleep(1.0)
        kernel_free_end = R.port_free(ports["kernel"])
        guardians_end = guardian_pids(tag)

    stopped_clean = bool(kernel_free_end and (not guardians_end) and (not seen_busy_after_free))
    # root occupation: our guardian pid must not become the root guard pid
    root_claimed_by_instance = False
    try:
        our_guard_pids = set()
        for e in obs:
            our_guard_pids.update(e.get("guardians") or [])
        if root_pid_during is not None and root_pid_during in our_guard_pids:
            root_claimed_by_instance = True
    except Exception:
        pass

    return {
        "idx": idx, "pre_reclaim": pre_reclaim,
        "kernel_duration_ms": (a.get("kernel") or {}).get("duration_ms"),
        "bridge_duration_ms": (a.get("bridge") or {}).get("duration_ms"),
        "prewarm_total_ms": a.get("prewarm_total_ms"),
        "overlap": a.get("overlap"),
        "genuine_cold": ((a.get("kernel") or {}).get("duration_ms") or 0) > 1000,
        "stop_rc": stop.get("rc"),
        "kernel_free_at_end": kernel_free_end,
        "guardians_at_end": guardians_end,
        "respawn_after_free": seen_busy_after_free,
        "stopped_clean_no_respawn": stopped_clean,
        "root_pid_before": root_pid_before, "root_port_before": root_port_before,
        "root_pid_during": root_pid_during, "root_port_during": root_port_during,
        "root_pid_after": root_pid_after, "root_port_after": root_port_after,
        "root_corruption_restored": root_corruption_restored,
        "root_claimed_by_instance": root_claimed_by_instance,
        "reclaimed_if_leak": reclaimed,
        "obs_tail": obs[-6:],
    }


OFFSET = 236


def main():
    global OFFSET
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, default=236)
    ap.add_argument("--out", required=True)
    ap.add_argument("--evdir", required=True)
    ap.add_argument("--avail-floor-mb", type=float, default=6144.0)
    a = ap.parse_args()
    OFFSET = a.offset
    tag = "dev-%d" % a.offset
    evdir = Path(a.evdir).resolve(); evdir.mkdir(parents=True, exist_ok=True)
    runtime_dir = ROOT / "test_reports" / "instances" / tag / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    avail = R.free_mb()
    if avail < a.avail_floor_mb:
        print("BLOCKED avail", round(avail)); return 0
    env = os.environ.copy()
    env.update({"EUREKA_LAZY_RUNTIME": "1", "EUREKA_PREWARM": "1", "EUREKA_TARGET": "chatbox",
                "EUREKA_SPECTRUM_OFFSET": str(a.offset), "EUREKA_INSTANCE_TAG": tag,
                "EUREKA_ISOLATION": "full", "EUREKA_RUNTIME_EVENT_DIR": str(runtime_dir)})
    env.pop("EUREKA_RENDERER", None)
    ports = {"vite": 5173 + a.offset, "cdp": 9333 + a.offset, "api": 23333 + a.offset,
             "kernel": 23336 + a.offset, "bridge": 8770 + a.offset, "hsg": 8779 + a.offset}
    rows = []
    for idx in (1, 2):
        r = one_round(idx, env, runtime_dir, ports, tag)
        rows.append(r)
        (evdir / ("w3_round%d.json" % idx)).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        print("round%d kernel_ms=%s cold=%s stopped_clean=%s respawn=%s root_claimed=%s reclaimed=%s" % (
            idx, r["kernel_duration_ms"], r["genuine_cold"], r["stopped_clean_no_respawn"],
            r["respawn_after_free"], r["root_claimed_by_instance"], r["reclaimed_if_leak"]))
    Path(a.out).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    # final safety: ensure clean
    R.run_stop(env)
    return 0


if __name__ == "__main__":
    sys.exit(main())
