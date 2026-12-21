#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lead helper: read live kernel(23336)/bridge(8770) env + guardian record. Read-only."""
import sys, json, psutil

def owning_pid(port):
    conns = [c for c in psutil.net_connections(kind="inet") if c.laddr and c.laddr.port == port and c.status == "LISTEN"]
    return conns[0].pid if conns else None

KEYS = ("EUREKA_DELTA_SINK", "EUREKA_DELTA_FLUSH_MS", "EUREKA_SSE_POLL_MS",
        "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS", "EUREKA_ROUTER_GLOBAL_REFRESH_MS",
        "EUREKA_ROUTER_DISCOVERY_INTERVAL_S", "EUREKA_MODEL_RUNNER", "F701_MODEL_STREAM",
        "DEEPSEEK_API_KEY", "EUREKA_PROVIDER_CONTRACT", "EUREKA_MODEL_REF",
        "EUREKA_BRIDGE_COALESCE_FLUSH_MS", "EUREKA_KERNEL_BASE_URL")

def dump(label, pid):
    if not pid:
        print(label, "NO LISTENER"); return
    try:
        e = psutil.Process(pid).environ()
    except Exception as ex:
        print(label, "pid=%s env-read-err %s" % (pid, type(ex).__name__)); return
    print("%s pid=%s:" % (label, pid))
    for k in KEYS:
        v = e.get(k)
        if k == "DEEPSEEK_API_KEY":
            v = ("<set len=%d>" % len(v)) if v else None
        if v is not None:
            print("   %s = %s" % (k, v))

if __name__ == "__main__":
    dump("KERNEL(23336)", owning_pid(23336))
    dump("BRIDGE(8770)", owning_pid(8770))
    try:
        rec = json.load(open(r"D:\eureka_agent\test_reports\kernel_standalone_guard.json", encoding="utf-8"))
        print("GUARDIAN record pid=%s state=%s canonicalPort=%s" % (rec.get("pid"), rec.get("state"), rec.get("canonicalPort")))
    except Exception as ex:
        print("guardian record err", type(ex).__name__)
