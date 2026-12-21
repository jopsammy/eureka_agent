# -*- coding: utf-8 -*-
import json
import os
import sqlite3
import urllib.request

SID = os.environ.get("SID") or "ses_ea3cb0d31ffel6UzfDuTZy1UJB"

for base, label in (("http://127.0.0.1:4096", "K"), ("http://127.0.0.1:8770", "B")):
    for path in ("/session/%s" % SID, "/session/%s/message" % SID,
                 "/api/session/%s" % SID, "/api/session/%s/message" % SID,
                 "/api/session/%s/history" % SID):
        try:
            d = json.load(urllib.request.urlopen(base + path, timeout=10))
            print(label, path, json.dumps(d, ensure_ascii=False)[:700])
        except Exception as exc:
            print(label, "ERR", path, type(exc).__name__, str(exc)[:120])

p = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:%s?mode=ro" % p.replace(chr(92), "/"), uri=True, timeout=8)
try:
    print("session row", c.execute("select id,data from session where id=?", (SID,)).fetchall())
    print("tables", [r[0] for r in c.execute("select name from sqlite_master where type='table'")])
    try:
        print("session_message cols", [r[1] for r in c.execute("pragma table_info(session_message)")])
        print("session_message", c.execute("select * from session_message where session_id=?", (SID,)).fetchall())
    except Exception as exc:
        print("sm err", exc)
    print("parts", c.execute("select id,data from part where session_id=?", (SID,)).fetchall())
finally:
    c.close()
