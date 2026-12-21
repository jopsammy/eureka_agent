#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 run_* 原始 json 聚合派生分段统计，供 SUMMARY 引用（只读聚合）。"""
import json, os, statistics

BASE = os.path.dirname(os.path.abspath(__file__))


def pctl(v, p):
    s = sorted(x for x in v if isinstance(x, (int, float)))
    if not s:
        return None
    if len(s) == 1:
        return round(float(s[0]), 1)
    k = (len(s) - 1) * p / 100.0
    f = int(k); c = min(f + 1, len(s) - 1)
    return round(float(s[f] if f == c else s[f] + (s[c] - s[f]) * (k - f)), 1)


def line(name, vals):
    s = [x for x in vals if isinstance(x, (int, float))]
    if not s:
        print("  %-26s n=0" % name); return
    print("  %-26s n=%d mean=%s p50=%s p95=%s min=%s max=%s"
          % (name, len(s), round(statistics.fmean(s), 1), pctl(s, 50), pctl(s, 95), round(min(s), 1), round(max(s), 1)))


def load(p):
    with open(os.path.join(BASE, p), encoding="utf-8") as f:
        return json.load(f)


print("=== TOOLS (delivery1) ===")
d = load("run_tools_n5/tools.json")
rows = [r for r in d["rows"] if "error" not in r]
# 端到端 = turn2 assistant appended rel = tr_appended + turn2_model_end
e2e = []
for r in rows:
    if r.get("tool_result_appended") is not None and r.get("turn2_model_end") is not None:
        e2e.append(r["tool_result_appended"] + r["turn2_model_end"])
line("turn1 model (t_send->a1)", [r.get("turn1_assistant") for r in rows])
line("turn1 TTFT (first part)", [r.get("turn1_ttft_stream") for r in rows])
line("turn1 TTFT (field)", [r.get("turn1_ttft_field") for r in rows])
line("tool.call appended rel", [r.get("tool_call_appended") for r in rows])
line("exec_span (result-call)", [r.get("exec_span") for r in rows])
line("turn2 model (tr->a2)", [r.get("turn2_model_end") for r in rows])
line("turn2 TTFT (first part)", [r.get("turn2_ttft_stream") for r in rows])
line("E2E t_send->turn2 end", e2e)
line("tool.call delivery(recv-app)", [r.get("tool_call_delivery") for r in rows])
line("tool.result delivery(recv-app)", [r.get("tool_result_delivery") for r in rows])
line("turn1 assistant delivery", [r.get("turn1_assistant_delivery") for r in rows])
print("  frame-order assistant<toolcall all:", all(r.get("assistant_before_toolcall") for r in rows))
print("  frame-order toolcall<toolresult all:", all(r.get("tool_call_before_result") for r in rows))

print("\n=== SUBAGENT (delivery2) ===")
d = load("run_subagent_n3/subagent.json")
rows = [r for r in d["rows"] if "error" not in r]
line("child_created (from send)", [r.get("child_created_rel") for r in rows])
line("child first token (from create)", [r.get("child_first_token_rel") for r in rows])
line("child run (create->terminal)", [r.get("child_run_rel") for r in rows])
line("child terminal (from send)", [r.get("child_terminal_rel") for r in rows])
line("parent recover (child->a2)", [r.get("parent_recover_from_child_term") for r in rows])
line("parent recover (tr->a2)", [r.get("parent_recover_from_toolresult") for r in rows])
line("child visible lag (/session)", [r.get("child_visible_lag_ms") for r in rows])
line("tool.call(task) delivery", [r.get("parent_tool_call_delivery") for r in rows])
line("tool.result(task) delivery", [r.get("parent_tool_result_delivery") for r in rows])
line("turn2 delivery", [r.get("parent_turn2_delivery") for r in rows])
print("  task called:", sum(1 for r in rows if r.get("parent_tool_call_name") == "task"), "/", len(rows))
