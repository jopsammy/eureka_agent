# R14 运行入口指针（W21）

> 本目录根下的 `summary.json` / `per_sample.json` / `report` 等**属于 W20 首跑**（BLOCKED，0 有效样本），不得改写为 W21 数据。

## W21（21 例重跑）落点
- 全部 W21 证据/报告在 **`test_reports/f34/r14/w21/`**：
  - 报告：`w21/R14_REPORT_W21.html`、`w21/REPORT.md`
  - 判定：`w21/verdicts.json`（含 `spec_compliance` / `invalid_cases` / `test_defects`）
  - 汇总：`w21/summary.json`、`w21/per_sample.json`、`w21/baseline.json`
  - 环境/清理：`w21/environment.json`、`w21/cleanup.json`、`w21/preflight.json`、`w21/injection_gate.json`
  - 原始：`w21/raw/**`、`w21/out/**`、`w21/f40/**`
  - 事故：`w21/incidents.md`（含 S-1/S-2/S-3 修正）
- 规格：`R14_RUN_SPEC.md`（运行契约）；设计：`report_design/R14_REPORT_SPEC.md`。

## W21 关键结论（详见 w21/verdicts.json）
- attempted 21；observed samples **20**；case13 invalid（TIMEOUT，D-T2/D-T3）。
- **spec 违规**：`no_retry_violated=true`；`spec_valid_samples=4`（最早 BLOCKED=batch3 run 级；case 级首阻塞=case7，valid_before=6）；`campaign_spec_verdict=UNDECIDABLE(spec_violation_no_retry)`。
- observed 判定：D_total<300ms = FAIL；R14-A=UNDECIDABLE；R14-B=FAIL；R14-C=FAIL；R14-D=UNDECIDABLE。**不得据此宣称 R14 达标**。
