# -*- coding: utf-8 -*-
import json, os
p = r"D:\eureka_agent\test_reports\promo_research\q3_decisions\verify\sample_checks.json"
d = json.load(open(p, encoding="utf-8"))
vd = d["verdict_counts"]
print("json OK; n=", d["n_sampled"], "verdicts=", vd)
print("dups_total=", d["duplicate_pairs_total"], "strong=", d["duplicate_pairs_strong"])
print("effective(VALID+LINE_OFF)=", vd.get("VALID", 0) + vd.get("LINE_OFF", 0), "/", d["n_sampled"])
print("NOT ids:", [c["id"] for c in d["checks"] if c["final_verdict"] == "NOT_A_DECISION"])
print("LINE_OFF ids:", [(c["id"], c["relocated_line"]) for c in d["checks"] if c["final_verdict"] == "LINE_OFF"])
print("dup-in-sample:", [(c["id"], c["duplicate_with"]) for c in d["checks"] if c["duplicate_with"]])
