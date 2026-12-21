# -*- coding: utf-8 -*-
import json
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open(r"d:\eureka_agent\test_reports\f20_live\wave\f20_o9_analysis_out.json", encoding="utf-8"))
for k in ("t_cf_rel", "t_cl_rel", "t_idle_rel", "t_frame_rel", "a_settle_first",
          "a_settle_last", "b_detect", "confirm_total"):
    v = d["critical_aggregate"].get(k)
    if not v:
        continue
    print("%-16s n=%d mean=%.3f med=%.3f vals=%s" % (k, v["n"], v["mean"],
          statistics.median(v["vals"]), v["vals"]))
print("rounds:", len(d["rounds"]))
for r in d["rounds"]:
    hb = r["hb"] or {}
    print("  %s poll_dt_med=%s rejected=%s qDepthMax=%s workerBusy=%s" %
          (r["file"][6:20], r["poll_dt_med"], hb.get("rejected"), hb.get("queueDepthMax"), hb.get("workerBusy")))
