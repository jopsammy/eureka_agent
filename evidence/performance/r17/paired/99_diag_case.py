# -*- coding: utf-8 -*-
"""Read-only diagnostic for a W3 case (evidence-domain helper; not a live probe)."""
import json
import sqlite3
import sys

DB = r"D:\eureka_agent\test_reports\r17\arms\clean\kernel-data\truth_eureka.db"


def main():
    sid = sys.argv[1]
    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    print("tables", [r[0] for r in con.execute("select name from sqlite_master where type='table'")])
    print("event_cols", [r[1] for r in con.execute("PRAGMA table_info(event)")])
    rows = list(con.execute(
        "SELECT seq, type, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)))
    print("n_events", len(rows))
    for seq, t, d in rows:
        try:
            d = json.loads(d)
        except Exception:  # noqa: BLE001
            pass
        s = json.dumps(d, ensure_ascii=False) if not isinstance(d, str) else d
        print(seq, t, "|", s[:260])
    kids = list(con.execute(
        "SELECT aggregate_id, seq, data FROM event WHERE type='session.created' ORDER BY seq"))
    print("session_created_events", len(kids))
    for agg, seq, d in kids:
        try:
            d = json.loads(d)
        except Exception:  # noqa: BLE001
            d = {}
        par = d.get("parentID") or d.get("parent_id") or d.get("parent") or ""
        if par == sid:
            print("CHILD", agg, json.dumps(d, ensure_ascii=False)[:240])


if __name__ == "__main__":
    main()
