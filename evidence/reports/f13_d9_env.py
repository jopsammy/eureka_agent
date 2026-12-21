# -*- coding: utf-8 -*-
"""D9 环境与 UI 现场勘察（旗标轮前置）：
核 capabilities/health、端口、UI activeSession/badge/awaiting 基线、桥接可达性。
落盘 evidence/T75/d9_flag/env_check/site_recon.json
"""
import json
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import CORE, http_json  # noqa: E402
from test_reports.f13_b4_lib import brg_get  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import awaiting_dom, u6store, dexie_sub_count  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_flag"


def save(rel, obj):
    p = fr"{EV}\{rel}"
    import os
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return p


def main():
    out = {"t": time.strftime("%H:%M:%S")}
    # 1) 核
    try:
        out["core_health"] = json.loads(urllib.request.urlopen(f"{CORE}/api/health", timeout=5).read())
    except Exception as e:
        out["core_health"] = f"ERR {e}"
    try:
        out["core_capabilities"] = json.loads(urllib.request.urlopen(f"{CORE}/experimental/capabilities", timeout=5).read())
    except Exception as e:
        out["core_capabilities"] = f"ERR {e}"
    # 2) 桥接
    try:
        code, body = brg_get("/api/governance/checkpoint?ref=d9_recon", timeout=10)
        out["bridge"] = {"http": code, "ok": isinstance(body, dict) and body.get("ok")}
    except Exception as e:
        out["bridge"] = f"ERR {e}"
    # 3) busy 端点（D-B6-F 资产：桥接 GET /api/session/status）
    try:
        code, body = brg_get("/api/session/status", timeout=10)
        out["bridge_session_status"] = {"http": code, "body": body if not isinstance(body, dict) else {k: body.get(k) for k in list(body)[:6]}}
    except Exception as e:
        out["bridge_session_status"] = f"ERR {e}"
    # 4) UI 现场（CDP）
    try:
        out["ui_active"] = u6store()
    except Exception as e:
        out["ui_active"] = f"ERR {e}"
    try:
        out["ui_awaiting"] = awaiting_dom()
    except Exception as e:
        out["ui_awaiting"] = f"ERR {e}"
    try:
        out["dexie_subs"] = dexie_sub_count()
    except Exception as e:
        out["dexie_subs"] = f"ERR {e}"
    print(json.dumps(save("env_check/site_recon.json", out), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
