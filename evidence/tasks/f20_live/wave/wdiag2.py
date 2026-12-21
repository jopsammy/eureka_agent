# -*- coding: utf-8 -*-
"""diag2: 会话消息 + 核日志错误"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import http_json, OPENCODE_LOG, read_delta, file_size

sid = "ses_eeff91aeeffeHEBkQmNWVHfvC1"
code, msgs = http_json("GET", f"http://127.0.0.1:4096/session/{sid}/message", timeout=10)
print("messages http:", code, "n:", len(msgs) if isinstance(msgs, list) else msgs)
if isinstance(msgs, list):
    for m in msgs[:4]:
        info = m.get("info", {})
        print("-", info.get("role"), str(json.dumps(m, ensure_ascii=False))[:160])

# opencode log errors in last 400KB
lines = read_delta(OPENCODE_LOG, max(0, file_size(OPENCODE_LOG) - 400000))
errs = [l for l in lines if "ERROR" in l or "error" in l.lower()][-30:]
for e in errs:
    print("KLOG:", e[:220])
