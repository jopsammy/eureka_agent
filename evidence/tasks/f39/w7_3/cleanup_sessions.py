# -*- coding: utf-8 -*-
"""W7-3 targeted cleanup: abort only OUR test-feature sessions (dev-45 DB rows whose
name starts with F39B-/F39C-/F39W72* or recent nonce trees). Never touch human sessions.
Then report kernel status of those ids. Does not kill any process/port.
"""
import json
import os
import sqlite3
import sys
import urllib.parse
import urllib.request

ROOT = r"D:\eureka_agent"
DB = os.path.join(ROOT, "test_reports", "instances", "dev-45", "userData", "Data", "agents.db")
KERNEL = "http://127.0.0.1:4096"
Q = "?directory=" + urllib.parse.quote(ROOT)
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http(method, url, payload=None, timeout=12):
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        import json as _j
        data = _j.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as r:
            b = r.read().decode("utf-8", "replace")
            return {"code": getattr(r, "status", 200), "body": b[:200]}
    except Exception as e:  # noqa: BLE001
        return {"code": 0, "body": str(e)[:160]}


def main():
    out = {"aborted": [], "busy_after": [], "checked": 0}
    if not os.path.isfile(DB):
        out["error"] = "db_missing"
        print(json.dumps(out, ensure_ascii=False))
        return 0
    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    con.execute("PRAGMA query_only=ON")
    rows = con.execute(
        "SELECT id, name, agent_session_id FROM sessions WHERE name LIKE 'F39%' AND agent_session_id IS NOT NULL"
    ).fetchall()
    con.close()
    st = http("GET", KERNEL + "/session/status" + Q).get("body", "")
    try:
        status = json.loads(st)
    except Exception:
        status = {}
    for cid, name, kid in rows:
        out["checked"] += 1
        cur = status.get(kid)
        if isinstance(cur, dict):
            cur = cur.get("type")
        if cur == "busy":
            r = http("POST", KERNEL + "/session/%s/abort%s" % (kid, Q), payload={})
            out["aborted"].append({"cherry": cid, "name": name, "kernel": kid, "resp_code": r.get("code")})
    # re-check
    st2 = http("GET", KERNEL + "/session/status" + Q).get("body", "")
    try:
        status2 = json.loads(st2)
    except Exception:
        status2 = {}
    for cid, name, kid in rows:
        cur = status2.get(kid)
        if isinstance(cur, dict):
            cur = cur.get("type")
        if cur == "busy":
            out["busy_after"].append({"cherry": cid, "name": name, "kernel": kid})
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
