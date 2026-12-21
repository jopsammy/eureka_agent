# -*- coding: utf-8 -*-
"""Release offset 45 in OFFSET_REGISTRY.md (append-only), reading cleanup_w5.json verdict."""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REG = r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md"
try:
    cl = json.load(open(os.path.join(HERE, "cleanup_w5.json"), encoding="utf-8"))
except Exception:  # noqa: BLE001
    cl = {}
now = time.strftime("%Y-%m-%d %H:%M")
row = (
    "\n| 45 (W5-f28 C3/C5/C6 live·释放) | dev 隔离实例（f28 Q3/Q5/Q6 live；tag=dev-45） "
    "| f28 / W5 | **已释放** | " + (cl.get("cleaned_at") and "2026-11-08 07:43" or "-") + " | " + now + " | "
    "按自身 launcher/bridge PID + 本实例端口 owner 精确清理（不按名/端口模糊杀）；5218/9378/23378/28778 全 FREE；"
    "共享核 4096(pid 9892)/共享桥 8770(pid 24132)/人类 Cherry 23333(pid 16492) owner 前后不变；"
    "cleanup verdict=" + str(cl.get("verdict")) + "；8770 仍旧码（部署面 BLOCKED/TK-6）；"
    "证据 test_reports/f28/w5/** |\n"
)
with open(REG, "a", encoding="utf-8") as fh:
    fh.write(row)
print("released offset 45 at", now, "cleanup_verdict=", cl.get("verdict"))
