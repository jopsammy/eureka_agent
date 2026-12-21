# -*- coding: utf-8 -*-
"""C1 叶只读复算：bridge.log 端点/504/合流超时计数。

约束（对齐 AGENTS §4.16 + rules-MDLT 时间墙）：
- 只读；不联网；不开窗。
- 代码级 deadline（DEADLINE_S）；超时即停并打印已收集结果。
- 无界循环禁令：逐行单遍扫描。

用法：
    python test_reports/instances/incident_eureka_death/c1/recount.py
"""

import io
import re
import time
from collections import Counter

LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
DEADLINE_S = 60.0


def main() -> None:
    t0 = time.time()
    total = 0
    ep_counts = Counter()
    coalesce_300 = 0
    sec_504 = Counter()
    ep_504 = Counter()
    state_requests = 0

    with io.open(LOG, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            total += 1
            if total % 100000 == 0 and time.time() - t0 > DEADLINE_S:
                print("[DEADLINE] stop at line", total)
                break

            m = re.search(r"2026-12-04 (23:4[0-7]:\d\d)", line)

            if "GET /api/session/" in line and "/state" in line:
                state_requests += 1

            for ep in ("/api/session/active", "/api/session/status", "/healthz"):
                if ep in line:
                    ep_counts[ep] += 1

            if "只读合流等待超时" in line:
                coalesce_300 += 1

            if m and " 504" in line:
                sec_504[m.group(1)] += 1
                for ep in ("/api/session/active", "/api/session/status", "/healthz"):
                    if ep in line:
                        ep_504[ep] += 1

    print("total_lines", total, "elapsed", round(time.time() - t0, 2))
    print("endpoint_counts(any 23h)", dict(ep_counts))
    print("state_requests_total(whole file)", state_requests)
    print("coalesce_300s_timeouts", coalesce_300)
    print("504_total_23h4x", sum(sec_504.values()))
    print("504_by_endpoint_23h4x", dict(ep_504))
    print("top_504_seconds", sec_504.most_common(8))


if __name__ == "__main__":
    main()
