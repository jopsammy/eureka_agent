# INVALIDATED — 旧 R17-RERUN（2026-11-22 上午）全部作废

人类裁决（2026-11-22）：旧 R17 有**手法错误**——KPI 动作走了 `b.click()`（DOM click），
不是真实 UI 指针。因此：

- `INVALID_runs/**`：全部 A 样本（A_c01 / A_c02 / A_c02b / A_c03 / A_c03b / _p0）**作废**，
  不得引用、不得进入任何统计、不得作为比较基线。
- `INVALID_COMPARISON_CONTRACT.md`：旧比较契约**作废**。
- `_harness/p0_check.py`、`_harness/run_batch.py`：旧器械，**非有效证据入口**。
- `samples/`：旧汇总，**作废**。

唯一有效口径 = `GROUP_CONTRACT_V3.md`（v3，真实指针）。
用途仅限「失败尝试留档」（可追溯为什么重跑）。

新证据根：`test_reports/r17_rerun_v3_20261122/**`（run-scoped）。
