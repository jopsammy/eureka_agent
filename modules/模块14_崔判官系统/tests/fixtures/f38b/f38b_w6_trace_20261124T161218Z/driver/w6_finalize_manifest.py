# -*- coding: utf-8 -*-
import json
import os
import sqlite3
import sys

rd = sys.argv[1]
cleanup = {
    "ts": 1795537600000,
    "scope": "own PID trees only (kernel+shard workers; guard+bridge child). No by-name/by-port fuzzy kill. Human Cherry 23333 untouched.",
    "killed": {"kernel_tree": [15276, 28852, 24444, 480],
               "bridge_tree": [20944, 19252, 15052, 25184, 21816, 28920]},
    "method": "taskkill /PID <pid> /T /F (kernel 15276, guard 20944)",
    "verification": {"pids_alive_after": False,
                     "ports": {"24812": "FREE", "24813": "FREE"},
                     "human_cherry_23333": "LISTEN pid=10524 untouched"},
    "shared_stack": {"restarted": False, "killed": False,
                     "reason": "no shared kernel/bridge present at start; only human Cherry 23333"},
    "cleanup_pending": False,
}
os.makedirs(os.path.join(rd, "cleanup"), exist_ok=True)
json.dump(cleanup, open(os.path.join(rd, "cleanup", "cleanup_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

m = json.load(open(os.path.join(rd, "run_manifest.json"), encoding="utf-8-sig"))
m["cleanup"] = cleanup
m["cleanup_pending"] = False
rows = {}
db = os.path.join(rd, "kernel", "truth_eureka.db")
if os.path.isfile(db):
    c = sqlite3.connect(db)
    tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
    for t in tables:
        try:
            rows[t] = c.execute('select count(*) from "%s"' % t).fetchone()[0]
        except Exception:
            pass
    c.close()
m["three_source_selfcheck"] = {
    "trace_events": m["sample_counts"]["trace_events"],
    "dut_files_verified": m["sample_counts"]["files_verified"],
    "truth_db_rows": rows,
}
json.dump(m, open(os.path.join(rd, "run_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("db_rows", rows)
print("code_sha", json.dumps(m["code_sha"], ensure_ascii=False, indent=1))
print("provider_model", m.get("provider_model"), "provider_model_actual", m.get("provider_model_actual"))
print("runs:")
for r in m["runs"]:
    print("  ", r["run"], r["status"], "tools", r["tools_per_window"], "med", r["tools_median"],
          "win", r["windows"], "succ", r["successful_writes"], "files", r["files_verified"],
          "disk", r["disk_sizes"])
print("excluded", [e["run"] + ":" + str(e["status"]) for e in m.get("excluded_trials", [])])
print("spec_hit_all", m.get("spec_hit_all"), "tools_hist", m["tools_per_window"]["histogram"])
