# -*- coding: utf-8 -*-
"""Read-only truth-DB probe for the P0 smoke cases (was the abort terminal appended?)."""
import json
import os
import sqlite3

ROOT = r"D:\eureka_agent"
TRUTH = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "truth_eureka.db")
CASES = {
    "S1-01": "ses_",  # fill from records below
}
# read the actual kernel sids from the stop_pilot records
RUN = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "P0_SMOKE_V8")
sids = {}
for d in os.listdir(RUN):
    p = os.path.join(RUN, d, "run", "stop_pilot.json")
    if os.path.isfile(p):
        rec = json.load(open(p, encoding="utf-8"))
        root = rec.get("root") or {}
        sids[d] = {"cherry": root.get("cherry"), "kernel": root.get("kernel"),
                   "root_k": rec.get("root_k"), "terminal_count_recorded":
                   (rec.get("terminal") or {}).get("count")}

con = sqlite3.connect("file:%s?mode=ro" % TRUTH.replace("\\", "/"), uri=True)
out = {"truth_db": TRUTH, "truth_db_exists": os.path.isfile(TRUTH), "cases": {}}
# overall terminal count
try:
    tot = list(con.execute("SELECT count(*) FROM event WHERE type='session.terminal'"))[0][0]
    out["total_session_terminal_events"] = tot
except Exception as exc:  # noqa: BLE001
    out["total_err"] = str(exc)[:120]
for name, info in sids.items():
    sid = info.get("kernel")
    rec = dict(info)
    if sid:
        try:
            rows = list(con.execute(
                "SELECT seq, type, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)))
            rec["event_n"] = len(rows)
            terms = [(r[0], (json.loads(r[2] or "{}").get("reason")
                             if r[1] == "session.terminal" else None))
                     for r in rows if r[1] == "session.terminal"]
            rec["session_terminal_rows"] = terms
            rec["terminal_now_count"] = len(terms)
        except Exception as exc:  # noqa: BLE001
            rec["query_err"] = str(exc)[:160]
    out["cases"][name] = rec
con.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
