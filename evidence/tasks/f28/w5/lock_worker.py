# -*- coding: utf-8 -*-
"""Worker for the cross-process capability-lock live probe.

Usage: python lock_worker.py <ledger_path> <key> <hold_s> <out_json>
Sets EUREKA_CAPABILITY_LEDGER_PATH, acquires the real directory lock, writes acquire/release
timestamps, holds briefly, releases. Exit 0 if acquired, 1 if not.
"""
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ledger_path, key, hold_s, out_json = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
os.environ["EUREKA_CAPABILITY_LEDGER_PATH"] = ledger_path
sys.path.insert(0, r"D:\eureka_agent\modules")
import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402

events = []
with ledger.interprocess_key_lock(key, timeout_s=10.0, stale_s=120.0) as acquired:
    events.append({"acquired": bool(acquired), "t": time.time()})
    if acquired:
        time.sleep(hold_s)
    events.append({"released": time.time()})
with open(out_json, "w", encoding="utf-8") as fh:
    json.dump(events, fh)
sys.exit(0 if events and events[0].get("acquired") else 1)
