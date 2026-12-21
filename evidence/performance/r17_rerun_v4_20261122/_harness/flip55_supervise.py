# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55 -- bounded supervisor around the audited n21 runner.

Copy of runs/_YIELD2_CTL/run_supervised.py, run-scoped under runs/_FLIP55_CTL so prior
leaves' evidence is never overwritten. Same responsibilities:
  * the runner (run_r17_root_n21_v4.py) enforces avail>=6144MB / rss<1024MB at every case
    boundary and its own 120s/300s/30s/3600s code-level walls;
  * this supervisor adds the LOAD guardrail: sample system CPU + available memory every ~5s;
    avail < 6144MB (one sample) OR global CPU > 85% sustained >= 30s -> stop hard: write a
    BLOCKED flag, taskkill the RUNNER PID tree (own child tree only), record partial;
  * supervision deadline -> kill runner tree (supervision timeout, not a product value).

It never touches the dev-70 stack (not a child of the runner) nor any shared surface.
Output (run-scoped): runs/_FLIP55_CTL/supervision-<label>.json,
                     runs/_FLIP55_CTL/resource-<label>.jsonl,
                     runs/_FLIP55_CTL/<label>.runner.log
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
CTL = os.path.join(V4, "runs", "_FLIP55_CTL")
RUNNER = os.path.join(V4, "_harness", "run_r17_root_n21_v4.py")
CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")

ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_CONFIG_PATH": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3",
    "MAX_TOOL_ROUNDS": "12",
    "MAX_MODEL_CALLS": "16",
    "R17_OFFSET": "70",
    "R17_INSTANCE_TAG": "dev-70",
    "R17_ROOT_KEEPALIVE_STYLE": "segmented",
    "R17_ROOT_KEEPALIVE_N": "25",
    "PYTHONIOENCODING": "utf-8",
}

CREATE_NO_WINDOW = 0x08000000
AVAIL_FLOOR = 6144
CPU_CEIL = 85.0
CPU_SUSTAIN_S = 30.0
POLL_S = 5.0


def _append(path, obj):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        fh.flush()


def _json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _kill_tree(pid):
    try:
        p = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, text=True, encoding="mbcs",
                           errors="replace", timeout=60, creationflags=CREATE_NO_WINDOW)
        return {"rc": p.returncode, "out": (p.stdout or "")[:600]}
    except Exception as exc:  # noqa: BLE001
        return {"rc": None, "error": "%s:%s" % (type(exc).__name__, str(exc)[:180])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-name", required=True)
    ap.add_argument("--max-attempts", type=int, required=True)
    ap.add_argument("--max-segments", type=int, required=True)
    ap.add_argument("--deadline-s", type=int, default=1500)
    ap.add_argument("--label", required=True)
    args = ap.parse_args()

    import psutil  # noqa: PLC0415
    os.makedirs(CTL, exist_ok=True)
    out_root = os.path.join(V4, "runs", args.batch_name)
    sup_path = os.path.join(CTL, "supervision-%s.json" % args.label)
    res_path = os.path.join(CTL, "resource-%s.jsonl" % args.label)
    run_log = os.path.join(CTL, "%s.runner.log" % args.label)
    block_flag = os.path.join(CTL, "BLOCKED-%s.flag" % args.label)

    sup = {"label": args.label, "batch": args.batch_name, "runner": RUNNER,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "args": {"max_attempts": args.max_attempts,
                    "max_segments": args.max_segments,
                    "deadline_s": args.deadline_s},
           "env_keys_set": {k: (os.path.isfile(v) if k.endswith("CONFIG") else True)
                            for k, v in ENV.items() if not k.startswith("PYTHON")},
           "guard": {"avail_floor_mb": AVAIL_FLOOR, "cpu_ceil_pct": CPU_CEIL,
                     "cpu_sustain_s": CPU_SUSTAIN_S, "poll_s": POLL_S},
           "flip_window_expectation": "FLIP_WATCH_S default 55 (env R17_FLIP_WATCH_S NOT set)"}

    if os.path.exists(out_root):
        try:
            nonempty = bool(os.listdir(out_root))
        except OSError:
            nonempty = True
        if nonempty:
            sup.update({"ok": False, "verdict": "REFUSED_OUT_DIR_EXISTS", "out_root": out_root})
            with open(sup_path, "w", encoding="utf-8") as fh:
                json.dump(sup, fh, ensure_ascii=False, indent=1)
            print(json.dumps({"ok": False, "verdict": "REFUSED_OUT_DIR_EXISTS",
                              "out_root": out_root}))
            return 2
    for f in (res_path, block_flag):
        try:
            os.remove(f)
        except OSError:
            pass

    env = dict(os.environ)
    env.update(ENV)
    env.pop("R17_FLIP_WATCH_S", None)  # exercise the coded 55s default, not an env override
    cmd = [sys.executable, RUNNER,
           "--batch-name", args.batch_name,
           "--max-attempts", str(args.max_attempts),
           "--max-segments", str(args.max_segments)]
    sup["cmd"] = cmd
    logf = open(run_log, "ab", buffering=0)
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                            stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=CREATE_NO_WINDOW)
    logf.close()
    sup["runner_pid"] = proc.pid

    breach = None
    cpu_sustain = 0.0
    min_avail = None
    max_cpu = 0.0
    polls = 0
    try:
        while True:
            rc = proc.poll()
            avail = round(psutil.virtual_memory().available / 1048576.0, 1)
            cpu = round(psutil.cpu_percent(interval=0.8), 1)
            t = round(time.monotonic() - t0, 1)
            polls += 1
            min_avail = avail if min_avail is None else min(min_avail, avail)
            max_cpu = max(max_cpu, cpu)
            cpu_sustain = (cpu_sustain + POLL_S) if cpu > CPU_CEIL else 0.0
            _append(res_path, {"t": t, "rc": rc, "avail_mb": avail, "cpu_pct": cpu,
                              "cpu_sustain_s": cpu_sustain})
            if rc is not None:
                sup["exit"] = "runner_exit"
                break
            if avail < AVAIL_FLOOR:
                breach = {"kind": "avail_below_floor", "avail_mb": avail, "t": t}
            elif cpu_sustain >= CPU_SUSTAIN_S:
                breach = {"kind": "cpu_sustained", "cpu_pct": cpu,
                          "sustain_s": cpu_sustain, "t": t}
            elif (time.monotonic() - t0) >= args.deadline_s:
                breach = {"kind": "supervision_deadline", "deadline_s": args.deadline_s,
                          "t": t}
            if breach:
                with open(block_flag, "w", encoding="utf-8") as fh:
                    json.dump(breach, fh, ensure_ascii=False, indent=1)
                sup["kill"] = _kill_tree(proc.pid)
                try:
                    proc.wait(timeout=30)
                except Exception:  # noqa: BLE001
                    pass
                sup["exit"] = "killed_by_supervisor"
                break
            time.sleep(max(0.0, POLL_S - 0.8))
    finally:
        try:
            if proc.poll() is None:
                sup.setdefault("kill_final", _kill_tree(proc.pid))
        except Exception:  # noqa: BLE001
            pass

    summary = _json(os.path.join(out_root, "SUMMARY.json"))
    sup.update({
        "runner_rc": proc.poll(), "breach": breach, "polls": polls,
        "wall_s": round(time.monotonic() - t0, 1),
        "resources": {"min_avail_mb": min_avail, "max_cpu_pct": max_cpu},
        "summary_present": summary is not None,
        "summary": ({k: summary.get(k) for k in
                     ("verdict", "verdict_reason", "valid_n", "count_attempted",
                      "invalid_by_class", "natural_completion_n", "segments_n",
                      "D_total_ms", "identity_ms", "resources", "budget",
                      "flip_window_s", "flip_wait_ms", "flip_late_rescued_n",
                      "dom_succeeded_vs_interrupted_n", "tree_short_n",
                      "tree_short_rate", "case_seconds")}
                    if summary else None),
    })
    if breach and breach.get("kind") == "supervision_deadline":
        sup["supervision_verdict"] = "TIMEOUT(runner killed at supervision deadline)"
    elif breach:
        sup["supervision_verdict"] = "BLOCKED(resource_pressure:%s)" % breach.get("kind")
    else:
        sup["supervision_verdict"] = "NOT_TRIGGERED"
    with open(sup_path, "w", encoding="utf-8") as fh:
        json.dump(sup, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"label": args.label, "supervision_verdict": sup["supervision_verdict"],
                      "runner_rc": sup["runner_rc"], "wall_s": sup["wall_s"],
                      "min_avail_mb": min_avail, "max_cpu_pct": max_cpu,
                      "summary": sup["summary"], "out": sup_path}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
