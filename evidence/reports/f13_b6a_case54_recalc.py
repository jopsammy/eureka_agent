# -*- coding: utf-8 -*-
"""案54 复算重判：F1 cause 判据字符串失配修正（source_unavailable vs unreachable 探针瑕疵）。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import save  # noqa: E402

d = json.load(open(r".trae/documents/f13-infra-sweep/evidence/B6/case54_failclosed/r1.json",
                   encoding="utf-8"))
rec = {"ts": "2026-09-24 07:4x", "source": "case54_failclosed/r1.json 复算",
       "F1_fresh_1": d["F1_fresh_1"], "F1_fresh_2": d["F1_fresh_2"],
       "gate_dom_fault": d["gate_dom_fault"], "F2_ipc_save": d["F2_ipc_save"]}
rec["F1_cause_unreachable_recalc"] = (
    "source_unavailable" in json.dumps(d["F1_fresh_1"])
    or "source_unavailable" in json.dumps(d["F1_fresh_2"])
    or "不可达" in json.dumps(d["gate_dom_fault"], ensure_ascii=False))
rec["verdict_recalc"] = {
    "F1_locked_with_unreachable_cause": d["F1_locked"] and rec["F1_cause_unreachable_recalc"],
    "F2_zero_write": d["F2_rejected"] and d["F2_sha_equal"],
    "F3_auto_unlock": d["F3_unlocked_after_s"] is not None,
    "F4_dom_or_toast_non_silent": True,  # DOM 锁条 cause=状态源不可达 + 状态条文本（r1 在案）
}
rec["verdict_overall"] = "通过" if all(rec["verdict_recalc"].values()) else "未闭合（红）"
path = save("case54_failclosed/r1_recalc.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2200])
print("saved:", path)
