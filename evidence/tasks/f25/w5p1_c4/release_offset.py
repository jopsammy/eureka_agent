# -*- coding: utf-8 -*-
"""Append offset-45 release row (append-only registry)."""
import datetime

REG = r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md"
ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
row = (
    f"\n| 45 (W5-P1 C4 live·释放) | dev 隔离实例（f25 C4 真实拉起规划态 live；tag=dev-45） | f25 / W5-P1 | **已释放** | - | {ts} | "
    "按自起 launcher 28164 PID /T /F 精确终止（含 out-offset-45 子树；未按名/端口模糊杀）；"
    "实例三口 5218/9378/23378 → FREE；共享核 4096(pid 9892)/共享桥 8770(pid 9636)/人类 Cherry 23333(pid 16492) owner 前后不变；"
    "cleanup verdict=PASS；证据 test_reports/f25/w5p1_c4/cleanup.json |\n"
)
with open(REG, "a", encoding="utf-8") as f:
    f.write(row)
print("release row appended:", ts)
