#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总 leafC 各 run 的交付量化与正确性。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
RUNS = ["red.json", "green.json", "gflush20.json", "gflush40.json", "dflush.json", "dbase.json"]


def main():
    print("%-14s %-38s %-38s %s" % ("run", "kernel_delivery_vis", "bridge_delivery_vis", "misc"))
    for name in RUNS:
        p = os.path.join(BASE, name)
        if not os.path.isfile(p):
            continue
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
        s = d.get("summary") or {}
        k = s.get("kernel_delivery") or {}
        b = s.get("bridge_delivery") or {}
        misc = "coalesce=%s env=%s n_turns=%s term=%s stream=%s rssK=%s rssB=%s ptok=%s" % (
            d.get("coalesce_flush_ms"), json.dumps(d.get("kernel_sse_env"), ensure_ascii=False),
            s.get("n_turns"), s.get("terminal_ok_turns"), s.get("streaming_turns"),
            d.get("rss_kernel_max_mb"), d.get("rss_bridge_max_mb"),
            (s.get("prompt_tokens") or {}).get("p50"))
        print("%-14s %-38s %-38s %s" % (
            name,
            "n=%s p50=%s p95=%s" % (k.get("n"), k.get("p50"), k.get("p95")),
            "n=%s p50=%s p95=%s" % (b.get("n"), b.get("p50"), b.get("p95")),
            misc))


if __name__ == "__main__":
    main()
