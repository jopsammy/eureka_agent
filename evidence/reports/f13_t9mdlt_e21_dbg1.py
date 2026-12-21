# -*- coding: utf-8 -*-
import json

r = json.load(open(r"d:/eureka_agent/test_reports/f13_t9mdlt_e21_samples.json", encoding="utf-8"))
for s in r["samples"]:
    if s["phase"] == "S0_tree_paths":
        print("tree paths count:", s["data"]["count"])
        for p in s["data"]["sample"]:
            print("  ", p)
    if s["phase"] == "S3_null_control":
        a, b = s["data"]["a"], s["data"]["b"]
        for k in a:
            if a[k] != b.get(k):
                print("S3 diff", k, ":", json.dumps(a[k], ensure_ascii=False)[:300], "->", json.dumps(b.get(k), ensure_ascii=False)[:300])
