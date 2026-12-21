# -*- coding: utf-8 -*-
"""Precisely abort our own live-test DUT sessions on the shared kernel (by id only)."""
import json
import os
import pathlib
import sqlite3
import urllib.request

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\w5p1_c4")
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
KERNEL = "http://127.0.0.1:4096"


def last_finish(sid):
    c = sqlite3.connect(str(KDB))
    try:
        rows = c.execute("SELECT data FROM message WHERE session_id=? ORDER BY time_created DESC LIMIT 8", (sid,)).fetchall()
        for (d,) in rows:
            try:
                inf = json.loads(d)
            except Exception:
                continue
            if inf.get("role") == "assistant" and inf.get("finish"):
                return inf.get("finish")
        return None
    finally:
        c.close()


def abort(sid):
    try:
        req = urllib.request.Request(f"{KERNEL}/session/{sid}/abort", method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return {"sid": sid, "status": r.status, "body": r.read().decode("utf-8", "replace")[:120]}
    except Exception as e:
        return {"sid": sid, "error": f"{type(e).__name__}: {str(e)[:160]}"}


def main():
    d = json.loads((OUT / "c_observe.json").read_text(encoding="utf-8"))
    eureka = (d.get("eureka_session") or {}).get("id")
    targets = []
    if eureka and last_finish(eureka) not in ("stop", None):
        targets.append(eureka)
    for g in d.get("gn004_verdict") or []:
        if not g.get("terminal"):
            targets.append(g["id"])
    res = {"eureka": eureka, "eureka_finish_before": last_finish(eureka) if eureka else None,
           "aborted": [abort(s) for s in targets],
           "targets": targets}
    res["finish_after"] = {s: last_finish(s) for s in targets}
    (OUT / "abort_sessions.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
