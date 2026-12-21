# -*- coding: utf-8 -*-
"""diag24: 恢复写后 eureka 无 model 指定回合的 provider 实测"""
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f20_live\wave")
from wlib import http_json, core_msg_count
import asyncio

code, body = http_json("POST", "http://127.0.0.1:4096/session", {}, timeout=10)
sid = (body or {}).get("id")
print("session:", sid)
needle = f"F20RESTORE-{int(time.time())}"
code2, r2 = http_json("POST", f"http://127.0.0.1:4096/session/{sid}/prompt_async",
                      {"parts": [{"type": "text", "text": f"{needle} 只回复一行 OK-{needle}"}],
                       "agent": "eureka"}, timeout=20)
print("prompt:", code2, str(r2)[:120])
time.sleep(20)
print("msgs:", core_msg_count(sid, "OK-" + needle))
