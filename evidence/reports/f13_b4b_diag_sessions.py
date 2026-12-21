# -*- coding: utf-8 -*-
"""临时诊断：核会话最近更新/末条消息画像（注入定位失败归因）。"""
import json
import time
import urllib.request

sess = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=15).read())
now = int(time.time() * 1000)
for s in sorted(sess, key=lambda x: -(x.get("time") or {}).get("updated", 0))[:5]:
    upd = (s.get("time") or {}).get("updated", 0)
    msgs = json.loads(urllib.request.urlopen(
        "http://127.0.0.1:4096/session/" + s["id"] + "/message", timeout=15).read())
    last = msgs[-1] if msgs else {}
    lt = (last.get("info") or {}).get("time", {}).get("created", 0)
    txt = ""
    for p in (last.get("parts") or []):
        if p.get("type") == "text":
            txt = (p.get("text") or "")[:100]
    print(s["id"][:26], "agent=", s.get("agent"), "upd_s_ago=", round((now - upd) / 1000),
          "last_role=", (last.get("info") or {}).get("role"), "last_s_ago=", round((now - lt) / 1000),
          "n=", len(msgs), "|", txt.replace("\n", " ")[:100])
