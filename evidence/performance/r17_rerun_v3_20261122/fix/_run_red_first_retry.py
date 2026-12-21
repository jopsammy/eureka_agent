# -*- coding: utf-8 -*-
"""Bounded retry driver for rp_v3 red_first_proof on the dev-70 CDP (9403).

Per WP-1 instruction: if CDP 9403 is transiently unavailable (WP-2 may be restarting
the stack), retry up to 6 times at 20s intervals, total < 120s. Never start/stop any
instance here; purely connect + harmless DOM probe.
"""
import json
import os
import socket
import sys
import time

HARNESS = r"D:\eureka_agent\test_reports\r17\_harness"
OUT = r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\fix\red_first.json"
CDP_PORT = 9403
VITE_PORT = 5243
MAX_ATTEMPTS = 6
INTERVAL_S = 20.0
TOTAL_BUDGET_S = 115.0

if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import rp_v3  # noqa: E402


def port_up(port, timeout=2.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def read_out():
    try:
        with open(OUT, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def main():
    t0 = time.monotonic()
    attempts = []
    for i in range(1, MAX_ATTEMPTS + 1):
        cdp_ok = port_up(CDP_PORT)
        vite_ok = port_up(VITE_PORT)
        rec = {"attempt": i, "cdp_up": cdp_ok, "vite_up": vite_ok,
               "elapsed_s": round(time.monotonic() - t0, 1)}
        if cdp_ok and vite_ok:
            rp_v3._main(["--out", OUT, "--cdp-port", str(CDP_PORT)])
            out = read_out() or {}
            rec["pair_ok"] = bool(out.get("pair_ok"))
            rec["blocked"] = out.get("blocked")
            rec["red_raised"] = out.get("red_raised")
            rec["green_passed"] = out.get("green_passed")
            attempts.append(rec)
            if out.get("pair_ok"):
                out["retry_attempts"] = attempts
                out["recompute_cmd"] = (
                    r'python test_reports\\r17\\_harness\\rp_v3.py '
                    r'--out test_reports\\r17_rerun_v3_20261122\\fix\\red_first.json '
                    r'--cdp-port 9403')
                with open(OUT, "w", encoding="utf-8") as fh:
                    json.dump(out, fh, ensure_ascii=False, indent=1)
                print(json.dumps({"pair_ok": True, "attempt": i,
                                  "elapsed_s": rec["elapsed_s"]}, ensure_ascii=False))
                return 0
        else:
            attempts.append(rec)
            print(json.dumps(rec, ensure_ascii=False))
        # bounded wait, no attempt past the budget (leave room for the next probe)
        remaining = TOTAL_BUDGET_S - (time.monotonic() - t0)
        if i < MAX_ATTEMPTS and remaining > 3.0:
            time.sleep(min(INTERVAL_S, max(0.5, remaining - 3.0)))

    # never connected / never passed -> honest BLOCKED (no fabrication)
    blocked = {
        "blocked": "BLOCKED(cdp_unavailable)",
        "cdp_port": CDP_PORT,
        "vite_port": VITE_PORT,
        "red_raised": False,
        "green_passed": False,
        "pair_ok": False,
        "retry_attempts": attempts,
        "elapsed_s": round(time.monotonic() - t0, 1),
        "note": "CDP 9403 / vite 5243 not reachable within retry budget; no probe run",
        "recompute_cmd": (
            r'python test_reports\\r17\\_harness\\rp_v3.py '
            r'--out test_reports\\r17_rerun_v3_20261122\\fix\\red_first.json '
            r'--cdp-port 9403'),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(blocked, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"pair_ok": False, "blocked": blocked["blocked"],
                      "elapsed_s": blocked["elapsed_s"]}, ensure_ascii=False))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
