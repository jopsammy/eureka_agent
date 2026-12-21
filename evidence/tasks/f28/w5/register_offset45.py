# -*- coding: utf-8 -*-
"""f28 W5 live leaf: claim offset 45 in OFFSET_REGISTRY.md (append-only)."""
import os
import time

REG = r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md"
now = time.strftime("%Y-%m-%d %H:%M")

row = (
    "\n| 45 (W5-f28 C3/C5/C6 live) | dev 隔离实例（f28 Q3/Q5/Q6 live；tag=dev-45） "
    "| f28 / W5 | **领用** | " + now + " | - | "
    "计划端口 vite 5218 / cdp 9378 / api 23378（领用前实测三口 FREE）；"
    "共享核 4096(pid 9892)+共享桥 8770(pid 24132)+人类 Cherry 23333(pid 16492) 只读 attach "
    "**不重启/不停/不替换**；C3/C6 经私有桥（新 W4-M2 码）打共享核 4096（8770 旧码不部署）；"
    "证据 test_reports/f28/w5/** |\n"
)

with open(REG, "a", encoding="utf-8") as fh:
    fh.write(row)

print("appended claim row at", now)
print(row)
