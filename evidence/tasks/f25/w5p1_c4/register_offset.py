# -*- coding: utf-8 -*-
"""W5-P1: append offset-45 lease row (append-only registry)."""
import datetime

REG = r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md"
ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
row = (
    f"\n| 45 (W5-P1 C4 live) | dev 隔离实例（f25 C4 真实拉起规划态 live；tag=dev-45） | f25 / W5-P1 | **在用** | {ts} | - | "
    "计划端口 vite 5218 / cdp 9378 / api 23378（领用前实测三口 FREE）；共享核 4096 + 共享桥 8770 + 人类 Cherry 23333 只读 attach，不重启/不停/不替换；"
    "目标 = C4：规划入口→X4 规划态→四锚落 .eureka/specs/<task>/→EV-PLAN-LANDED→GN-004 拉起；证据 test_reports/f25/w5p1_c4/** |\n"
)
with open(REG, "a", encoding="utf-8") as f:
    f.write(row)
print("registry appended:", ts)
