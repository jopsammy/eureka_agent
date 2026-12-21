# -*- coding: utf-8 -*-
import json

r = json.load(open(r"d:/eureka_agent/test_reports/f13_t9mdlt_e21_samples_v5.json", encoding="utf-8"))
for s in r["samples"]:
    if s["phase"] == "S0_v5":
        tp = s["data"]["treePaths"]
        f7 = [p for p in tp if "f7_stress" in p]
        deep = [p for p in tp if "green_live" in p]
        print("S0 tree total:", len(tp), "| f7 paths:", len(f7), "| green_live paths:", len(deep))
        for p in f7:
            print("  ", p)
    if s["phase"] == "V5_tree_diff":
        print("diff new_count:", s["data"]["new_count"], "deep_in_tree:", s["data"]["deep_in_tree"])
