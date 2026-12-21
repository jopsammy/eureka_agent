# -*- coding: utf-8 -*-
"""f13 B6A 案53 r3 · 产品 IPC abort 链路补测（r2 的 JS 探针瑕疵修正——模板内插）。
判据：window.api.agentSessionStream.abort(sid) → success=true + 回合终态（产品四值
口径 stop/error/abort/cancel）+ busy 释放。证据 → case53_timeout_abort/r3.json"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

SLEEP_PROMPT = ("用 bash 工具运行命令：bash -c 'sleep 50 && echo SLEEP50B-DONE' ，"
                "等待它运行结束后，回复 DONE-B6A53-S3")

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case53_r3_ipc_abort"}
sid = active_eureka_session()
rec["sid"] = sid
t0 = now_ms()
rec["fire"] = fire_prompt_async(sid, SLEEP_PROMPT)
time.sleep(8)

def busy_has(sid):
    try:
        return sid in urllib.request.urlopen(
            "http://127.0.0.1:8770/api/session/status", timeout=8).read().decode()
    except Exception:
        return None

rec["busy_before"] = busy_has(sid)
# 产品 IPC abort（模板内插修正）
try:
    rec["ipc_abort"] = cdp_eval_sync(
        f"(async () => {{ try {{ const r = await window.api.agentSessionStream.abort({json.dumps(sid)});"
        f" return JSON.stringify(r); }} catch(e) {{ return 'ERR:' + String(e).slice(0,150); }} }})()")
except Exception as e:
    rec["ipc_abort"] = f"probe_err {str(e)[:120]}"
time.sleep(6)

rec["busy_after"] = busy_has(sid)
try:
    reason = None
    for m in reversed(messages(sid)):
        for p in reversed(m.get("parts", [])):
            if p.get("type") == "step-finish":
                reason = p.get("reason")
                break
        if reason:
            break
    rec["reason_after"] = reason
except Exception as e:
    rec["reason_after"] = f"ERR {e}"

rec["verdict"] = {
    "ipc_abort_success": '"success":true' in str(rec["ipc_abort"]),
    "busy_released": rec["busy_after"] is False,
    "reason_in_product_quat": str(rec["reason_after"]).lower() in ("stop", "error", "abort", "cancel"),
}
rec["verdict_overall"] = "通过" if all(rec["verdict"].values()) else "未闭合（红）"
path = save("case53_timeout_abort/r3.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1))
print("saved:", path)
