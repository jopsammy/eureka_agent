# -*- coding: utf-8 -*-
"""L-DLR loss/deadlock-vs-lag injection (isolated full stack, short watchdog).

Proves the watchdog/gating distinguishes:
  T1 = slow-but-progressing turn (lag): events flow, watchdog must NOT misjudge -> live echo.
  T2 = provider hang (deadlock/loss): no events; watchdog fires (log) and turn does NOT
       silently succeed (no live echo within window).
  T3 = normal turn after hang: live echo -> system recovered (no deadlock).
Grep main-process log for 'Eureka turn watchdog fired' during T2 to prove engagement.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repro  # reuse preflight/state/send_turn helpers

LOG = r"D:\eureka_agent\test_reports\instances\dev-341\userData\logs\app.2026-12-05.log"


def log_watchdog_count(after_epoch):
    n = 0
    try:
        for line in open(LOG, encoding="utf-8", errors="replace"):
            if "Eureka turn watchdog fired" in line or "turn watchdog reconciled" in line:
                n += 1
    except Exception:
        pass
    return n


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    import threading
    run_dir = os.path.join(HERE, "run_INJECT")
    os.makedirs(run_dir, exist_ok=True)
    ctx = {"start": time.monotonic(), "deadline": time.monotonic() + 150, "stop": False,
           "stop_event": threading.Event(), "phase": "inject", "run_dir": run_dir,
           "turns_done": 0, "turns_posted": 0, "turn_miss": 0, "turn_ack_miss": 0,
           "conv_errors": 0, "n_samples": 0, "log_lines": [],
           "nonce": "inj" + str(int(time.time())),
           "samples_path": os.path.join(run_dir, "samples.jsonl"),
           "turns_path": os.path.join(run_dir, "turns.jsonl")}
    open(ctx["samples_path"], "w").close()
    open(ctx["turns_path"], "w").close()
    out = {"status": "running"}
    try:
        repro.ensure_eureka(ctx)
        time.sleep(2)
        repro.add_session(ctx)
        time.sleep(2)
        wd_before = log_watchdog_count(time.time())

        # T1: slow-ish normal turn (lag) — must echo live, watchdog not misjudge.
        r1 = repro.send_turn(ctx, 1, "eureka soak turn 1 uid=%s please acknowledge" % ctx["nonce"], timeout=12)
        # T2: HANG (stub marked) — no events; expect NOT acked within window.
        t2_start = time.time()
        r2 = repro.send_turn(ctx, 2, "eureka soak HANG turn 2 uid=%s please acknowledge" % ctx["nonce"], timeout=18)
        wd_after2 = log_watchdog_count(time.time())
        # T3: normal after hang — recovery.
        r3 = repro.send_turn(ctx, 3, "eureka soak turn 3 uid=%s please acknowledge" % ctx["nonce"], timeout=15)

        out.update({
            "t1_lag": r1,
            "t2_hang": r2,
            "t3_recovery": r3,
            "watchdog_fired_during_hang": wd_after2 > wd_before,
            "watchdog_count_before": wd_before,
            "watchdog_count_after_hang": wd_after2,
            "status": "measured",
        })
    except Exception as exc:  # noqa: BLE001
        import traceback
        out.update({"status": "BLOCKED_exception", "error": repr(exc),
                    "traceback": traceback.format_exc()})
    finally:
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
