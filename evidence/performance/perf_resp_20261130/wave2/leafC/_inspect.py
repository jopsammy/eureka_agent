#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：对比 red/green.json 与 DB，定位交付量化主导分量。"""
import json
import sqlite3
import os

BASE = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafC"


def load(name):
    with open(os.path.join(BASE, name), "r", encoding="utf-8") as f:
        return json.load(f)


def inspect_run(name, dbname):
    out = load(name)
    print("==== %s ==== summary=%s" % (name, json.dumps(out.get("summary"), ensure_ascii=False)))
    print("rss_k=%s rss_b=%s cpu_k=%s cpu_b=%s avail_before=%s avail_after=%s" % (
        out.get("rss_kernel_max_mb"), out.get("rss_bridge_max_mb"),
        out.get("cpu_kernel_max_pct"), out.get("cpu_bridge_max_pct"),
        out.get("avail_before_mb"), out.get("avail_after_mb")))
    db = os.path.join(BASE, dbname)
    conn = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    for i, r in enumerate(out.get("rows") or []):
        sid = r.get("session_id")
        t_send = r.get("t_send_ms")
        kd = (r.get("kernel_sse") or {}).get("deliveries") or []
        bd = (r.get("bridge_sse") or {}).get("deliveries") or []
        print("-- turn %d sid=%s t_send=%s kdeliv=%s" % (i, str(sid)[:24], t_send, kd[:8]))
        print("   bdeliv=%s" % (bd[:8],))
        if not sid:
            continue
        evs = list(conn.execute(
            "select seq,type,appended_at_ms,data from event where aggregate_id=? order by seq",
            (sid,)))
        t0 = evs[0][2] if evs else None
        for seq, typ, ap, data in evs:
            d = {}
            try:
                d = json.loads(data or "{}")
            except Exception:
                pass
            inner = d.get("data", d)
            extra = ""
            if typ == "message.assistant":
                extra = " usage=%s ptok=%s ctok=%s ttft=%s" % (
                    inner.get("usage"), inner.get("prompt_tokens"),
                    inner.get("completion_tokens"), inner.get("ttft_ms"))
            print("     seq=%s type=%s ap_rel=%s%s" % (
                seq, typ, (ap - t0 if ap and t0 else None), extra))
        if i >= 1:
            break
    conn.close()


inspect_run("red.json", "red.db")
inspect_run("green.json", "green.db")
