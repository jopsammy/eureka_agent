# -*- coding: utf-8 -*-
"""W7-4 targeted session cleanup (dev-47).

Aborts ONLY our own test sessions that are still busy: the A/B/C kernel ids recorded in
state_t10.json, plus dev-47 DB rows whose name starts with F39. Never touches human sessions.
Does not kill any process/port.
"""
import json
import os
import sqlite3
import urllib.parse
import urllib.request

ROOT = r"D:\eureka_agent"
DB = os.path.join(ROOT, "test_reports", "instances", "dev-47", "userData", "Data", "agents.db")
KERNEL = "http://127.0.0.1:4096"
Q = "?directory=" + urllib.parse.quote(ROOT)
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
STATE = os.path.join(ROOT, "test_reports", "f39", "w7_4", "state_t10.json")


def http(method, url, payload=None, timeout=12):
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as r:
            b = r.read().decode("utf-8", "replace")
            return {"code": getattr(r, "status", 200), "body": b[:200]}
    except Exception as e:  # noqa: BLE001
        return {"code": 0, "body": str(e)[:160]}


def status_of():
    st = http("GET", KERNEL + "/session/status" + Q).get("body", "")
    try:
        return json.loads(st)
    except Exception:
        return {}


def main():
    out = {"aborted": [], "busy_after": [], "checked": 0, "targets": []}
    # 1) our recorded ids
    st = status_of()
    state = {}
    try:
        state = json.load(open(STATE, "r", encoding="utf-8"))
    except Exception:
        pass
    ids = state.get("ids") or {}
    kernel_ids = [v for v in ids.values() if isinstance(v, str) and v.startswith("ses_")]
    out["targets"] = list(kernel_ids)
    for kid in kernel_ids:
        out["checked"] += 1
        cur = st.get(kid)
        if isinstance(cur, dict):
            cur = cur.get("type")
        if cur == "busy":
            r = http("POST", KERNEL + "/session/%s/abort%s" % (kid, Q), payload={})
            out["aborted"].append({"kernel": kid, "resp_code": r.get("code")})
    # 2) F39-named rows (best effort, read-only db)
    if os.path.isfile(DB):
        con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
        con.execute("PRAGMA query_only=ON")
        rows = con.execute(
            "SELECT id, name, agent_session_id FROM sessions WHERE name LIKE 'F39%' AND agent_session_id IS NOT NULL"
        ).fetchall()
        con.close()
        st = status_of()
        for cid, name, kid in rows:
            out["checked"] += 1
            cur = st.get(kid)
            if isinstance(cur, dict):
                cur = cur.get("type")
            if cur == "busy" and kid not in kernel_ids:
                r = http("POST", KERNEL + "/session/%s/abort%s" % (kid, Q), payload={})
                out["aborted"].append({"cherry": cid, "name": name, "kernel": kid, "resp_code": r.get("code")})
    st2 = status_of()
    for kid in kernel_ids:
        cur = st2.get(kid)
        if isinstance(cur, dict):
            cur = cur.get("type")
        if cur == "busy":
            out["busy_after"].append(kid)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
