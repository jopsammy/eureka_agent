# -*- coding: utf-8 -*-
import json, sys, urllib.request
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SID = "ses_4vqws52bmd7ukgpynv3xbjlh"

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read()
        return r.status, r.headers.get("content-type"), raw

for name, url in [
    ("BRIDGE", f"http://127.0.0.1:8770/api/session/{SID}/message"),
    ("KERNEL", f"http://127.0.0.1:23336/session/{SID}/message?after_seq=-1&limit=200"),
]:
    try:
        st, ct, raw = get(url)
        print(name, "status", st, "ct", ct, "bytes", len(raw))
        obj = json.loads(raw.decode("utf-8", "replace"))
        print("  top type:", type(obj).__name__)
        if isinstance(obj, dict):
            print("  keys:", list(obj.keys()))
            msgs = obj.get("messages")
            print("  next_cursor:", repr(obj.get("next_cursor")), "messages?", type(msgs).__name__, len(msgs) if isinstance(msgs, list) else None)
            if isinstance(msgs, list) and msgs:
                print("  msg0 keys:", list(msgs[0].keys()) if isinstance(msgs[0], dict) else type(msgs[0]))
                print("  msg0 head:", json.dumps(msgs[0], ensure_ascii=False)[:500])
        elif isinstance(obj, list):
            print("  len:", len(obj))
            if obj:
                print("  item0 type:", type(obj[0]).__name__)
                print("  item0 head:", json.dumps(obj[0], ensure_ascii=False)[:500])
    except Exception as e:
        print(name, "ERR", type(e).__name__, e)
