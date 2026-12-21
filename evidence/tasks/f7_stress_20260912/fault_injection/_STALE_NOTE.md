# 证据卫生标注（SB-B，2026-09-12）

`engineBlackout_run_final.txt` 为**失败残留日志**（归档态 1 failed / 1 passed：红臂「复验停止→零帧」断言实际得到 2 帧，并发负载下时序抖动），**不代表当前真实态**。

- 当前真实态 = 绿：GN-004 G-6a 出口审查亲跑全量中 `faultInjectionEngineBlackout.test.ts` 2/2 通过；本族红绿证据以 `engineBlackout_run1.txt`（红绿双臂）+ 全量跑为准。
- 该残留日志未随批次1登记（漏登），GN-004 以 SOFT_BLOCK SB-B 送达人类；**人类裁决（2026-09-12）：已知悉，修正后继续**——修正 = 本标注 + 变更文档偏差登记补录，不重跑（GN-004 亲跑已证实当前态）。
- 同型观察项 OV-A：`pathological.6a2` R1 真实树 waitQuiet 20s 窗口在并发全量跑下可 fail（GN-004 亲跑复现），隔离复跑 7 passed|1 skipped 绿；与 H1（hostRuntime.pipeline 并发抖动）同档处理——时序敏感用例在负载下的已知噪声，判绿以隔离复跑 + 全量跑多数轮为准。
