#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""正确性：帧完整性 / 无丢帧（SSE 收到帧数 vs DB 事件数）/ token 一致。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))


def check(name):
    with open(os.path.join(BASE, name), "r", encoding="utf-8") as f:
        d = json.load(f)
    print("==== %s ====" % name)
    for i, r in enumerate(d.get("rows") or []):
        b = r.get("bridge_sse") or {}
        print("  t%d term=%s db_ev=%s bridge_frames=%s db(start/delta/end)=%s/%s/%s "
              "bridge(start/delta/end)=%s/%s/%s ptok=%s ctok=%s" % (
                  i, r.get("terminal_ok"), r.get("db_n_events"), b.get("n_frames_all"),
                  r.get("db_has_started"), r.get("db_has_delta"), r.get("db_has_ended"),
                  b.get("has_started"), b.get("has_delta"), b.get("has_ended"),
                  r.get("db_prompt_tokens"), r.get("db_completion_tokens")))


check("gflush20.json")
check("green.json")
