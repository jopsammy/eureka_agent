# -*- coding: utf-8 -*-
"""Read-only post-hoc truth probe for any V4 run dir: per-case kernel terminal reason NOW."""
import json
import os
import sqlite3
import sys

ROOT = r"D:\eureka_agent"
TRUTH = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "truth_eureka.db")


def main():
    run = sys.argv[1]
    if not os.path.isabs(run):
        run = os.path.join(ROOT, run)
    sids = {}
    for d in sorted(os.listdir(run)):
        p = os.path.join(run, d, "run", "stop_pilot.json")
        if os.path.isfile(p):
            rec = json.load(open(p, encoding="utf-8"))
            root = rec.get("root") or {}
            sids[d] = {"cherry": root.get("cherry"), "kernel": root.get("kernel"),
                       "recorded_terminal_count": (rec.get("terminal") or {}).get("count"),
                       "recorded_terminal_reason":
                       ((rec.get("terminal") or {}).get("events") or [{}])[0].get("reason")
                       if (rec.get("terminal") or {}).get("events") else None,
                       "verdict": rec.get("verdict"), "reason": rec.get("reason")}
    con = sqlite3.connect("file:%s?mode=ro" % TRUTH.replace("\\", "/"), uri=True)
    out = {"run": run, "truth_db": TRUTH, "cases": {}}
    for name, info in sids.items():
        sid = info.get("kernel")
        rec = dict(info)
        if sid:
            try:
                rows = list(con.execute(
                    "SELECT seq,data FROM event WHERE aggregate_id=? AND type='session.terminal' "
                    "ORDER BY seq", (sid,)))
                rec["terminal_now"] = [{"seq": r[0],
                                        "reason": (json.loads(r[1] or "{}").get("reason"))}
                                       for r in rows]
                rec["terminal_now_count"] = len(rows)
            except Exception as exc:  # noqa: BLE001
                rec["query_err"] = str(exc)[:160]
        out["cases"][name] = rec
    con.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
