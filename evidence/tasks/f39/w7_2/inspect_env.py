# -*- coding: utf-8 -*-
"""W7-2 read-only env inspection: dev-45 agents.db tables + eureka model binding."""
import os
import sqlite3
import json
import glob

ROOT = r"D:\eureka_agent"
DB = os.path.join(ROOT, "test_reports", "instances", "dev-45", "userData", "Data", "agents.db")


def main() -> int:
    out = {"db": DB, "exists": os.path.isfile(DB)}
    if not os.path.isfile(DB):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    con.execute("PRAGMA query_only=ON")
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    out["tables"] = tables
    # settings-ish tables inspection
    for t in tables:
        cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % t)]
        cnt = con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        out.setdefault("table_meta", {})[t] = {"cols": cols, "rows": cnt}
    # try to find eureka model binding in settings
    for t in tables:
        cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % t)]
        if "key" in cols and "value" in cols:
            try:
                rows = con.execute("SELECT key, value FROM %s" % t).fetchall()
                for k, v in rows:
                    ks = str(k)
                    if any(x in ks.lower() for x in ("eureka", "model", "provider", "api")):
                        out.setdefault("settings_hits", []).append({"table": t, "key": ks, "value": str(v)[:300]})
            except Exception as exc:  # noqa: BLE001
                out.setdefault("err", []).append("%s:%s" % (t, exc))
    con.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
