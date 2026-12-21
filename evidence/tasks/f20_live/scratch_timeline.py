# -*- coding: utf-8 -*-
import json, os, sys, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
CORE = "http://127.0.0.1:4096"

body = json.loads(urllib.request.urlopen(CORE + "/session", timeout=10).read())
now = int(time.time() * 1000)
targets = {"ses_ef4a0130affeuqrG2Xl5Yh6SvE": "wpueu2fxe-map", "ses_ef49fe638ffeLZUBDw3PJjs40b": "4xmlpjg93-map"}
print("== kernel sessions created 17:15-17:35 local (09:15-09:35Z) ==")
for s in body:
    c = (s.get("time") or {}).get("created") or 0
    if now - c < 40 * 60 * 1000:
        tag = targets.get(s.get("id"), "")
        print(f"{s.get('id')} parent={s.get('parentID')} agent={s.get('agent')} "
              f"created={time.strftime('%H:%M:%S', time.localtime(c/1000))} local, title={str(s.get('title'))[:40]} {tag}")

print("== messages in ses_ef4a0130 (wpueu2fxe mapping) ==")
try:
    msgs = json.loads(urllib.request.urlopen(CORE + "/session/ses_ef4a0130affeuqrG2Xl5Yh6SvE/message", timeout=10).read())
    print("count:", len(msgs))
    for m in msgs[:6]:
        txt = json.dumps(m, ensure_ascii=False)
        hit = "F20R1-1791192196" in txt
        first_txt = ""
        for p in m.get("parts", []):
            if p.get("type") == "text":
                first_txt = (p.get("text") or "")[:80]
                break
        print(f"  role={m.get('role')} t={time.strftime('%H:%M:%S', time.localtime(m.get('time',{}).get('created',0)/1000))} needle_hit={hit} text={first_txt!r}")
except Exception as e:
    print("msg err:", e)

print("== status now ==")
st = json.loads(urllib.request.urlopen(CORE + "/session/status", timeout=10).read())
for k, v in list(st.items())[:12]:
    print(" ", k, v.get("type") if isinstance(v, dict) else v)
