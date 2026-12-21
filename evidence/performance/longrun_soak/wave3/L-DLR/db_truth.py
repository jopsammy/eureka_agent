# -*- coding: utf-8 -*-
"""Query kernel truth DB (rm_message) for exact assistant counts per session (ground truth)."""
import sqlite3, os, json, sys

DB = r"D:\eureka_agent\test_reports\instances\dev-341\kernel-data\truth_eureka.db"


def main():
    if not os.path.isfile(DB):
        print(json.dumps({"error": "db_missing", "path": DB}))
        return
    c = sqlite3.connect(DB)
    tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
    if "rm_message" not in tables:
        print(json.dumps({"error": "no_rm_message", "tables": tables}))
        return
    cols = [r[1] for r in c.execute("PRAGMA table_info(rm_message)")]
    rows = list(c.execute("select session_id, role, count(1) from rm_message group by session_id, role order by session_id"))
    by_sid = {}
    for sid, role, n in rows:
        by_sid.setdefault(sid, {})[role] = n
    # recent 6 sessions
    out = {}
    ordered = list(c.execute("select session_id, state, seq, updated_at_ms from rm_session order by updated_at_ms desc limit 8"))
    for sid, state, seq, upd in ordered:
        out[sid] = {"state": state, "seq": seq, "updated_at_ms": upd, "roles": by_sid.get(sid, {})}
    print(json.dumps({"db": DB, "cols": cols, "sessions": out}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
