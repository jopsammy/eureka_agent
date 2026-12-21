# -*- coding: utf-8 -*-
"""案53 收口：核直连 abort 清 r3 遗留运行回合 + busy/gate 回归全绿确认。"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import save  # noqa: E402
from test_reports.f13_b6c_case45 import gate_fresh  # noqa: E402

CORE = "http://127.0.0.1:4096"
sid = "ses_f3347e160ffe8lyWqw2bAAZaK6"

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}


def busy_has(sid):
    try:
        return sid in urllib.request.urlopen(
            "http://127.0.0.1:8770/api/session/status", timeout=8).read().decode()
    except Exception:
        return None


def core_abort(sid):
    try:
        req = urllib.request.Request(f"{CORE}/session/{sid}/abort", data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json"})
        r = urllib.request.urlopen(req, timeout=15)
        return r.status, r.read().decode()[:80]
    except Exception as e:
        return None, str(e)[:120]


if busy_has(sid):
    rec["abort"] = core_abort(sid)
    for _ in range(15):
        time.sleep(2)
        if busy_has(sid) is False:
            break
rec["busy_final"] = busy_has(sid)
rec["gate_final"] = gate_fresh()
path = save("case53_timeout_abort/closeout.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1))
print("saved:", path)
