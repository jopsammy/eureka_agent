# -*- coding: utf-8 -*-
"""W7-4: abort ONLY our own leftover test sessions (messages contain F39W74* nonce) that are busy.
Never touches human sessions. Does not kill processes/ports."""
import json, os, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = r"D:\eureka_agent"
K = "http://127.0.0.1:4096"
Q = "?directory=" + urllib.parse.quote(ROOT)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get(path):
    with op.open(K + path + Q, timeout=12) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def post(path, payload=None):
    data = json.dumps(payload or {}).encode()
    req = urllib.request.Request(K + path + Q, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with op.open(req, timeout=15) as r:
            return r.status
    except Exception as e:
        return str(e)[:80]


def main():
    st = get("/session/status")
    st = {k: (v.get("type") if isinstance(v, dict) else v) for k, v in (st or {}).items()} if isinstance(st, dict) else {}
    sessions = get("/session") or []
    aborted = []
    scanned = 0
    for s in sessions:
        sid = s.get("id")
        if not sid:
            continue
        scanned += 1
        blob = json.dumps(get("/session/%s/message" % sid), ensure_ascii=False)
        if "F39W74" not in blob:
            continue
        if st.get(sid) == "busy":
            code = post("/session/%s/abort" % sid)
            aborted.append({"session": sid, "title": str(s.get("title"))[:40], "abort": code})
    st2 = get("/session/status")
    busy_after = []
    for a in aborted:
        v = st2.get(a["session"]) if isinstance(st2, dict) else None
        v = v.get("type") if isinstance(v, dict) else v
        if v == "busy":
            busy_after.append(a["session"])
    print(json.dumps({"scanned": scanned, "aborted": aborted, "busy_after": busy_after}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
