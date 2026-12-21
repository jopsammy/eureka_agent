# 预注册 v2 时间线对账（S2）

> 目的：说明 `pairing_preregistration_v2.json` 的**声明时间**与磁盘/运行物理证据的关系。
> 纪律：**不改 v2 原文**；本文件为旁证。

## 时间线（物理证据优先）

| # | 事件 | 证据 | 时间 |
|---|---|---|---|
| 1 | 文件最后一次写入（mtime） | `pairing_preregistration_v2.json` `os.path.getmtime` | **2026-11-21T12:39:24** |
| 2 | canonical 运行启动 | `run-20261121T050819Z/parallel_run.json.started_at` | **2026-11-21T13:08:19+0800** |
| 3 | canonical 运行结束 | 同上 `finished_at` | **2026-11-21T13:12:03+0800** |
| 4 | 首个 case 的 `run_id`/生成时刻 | `P1/A/summary.json` → `run_id=20261121T050935Z_5460`, `generated_at=2026-11-21T05:09:56+00:00` | **13:09:56+0800** |
| 5 | `noninf_report.json` 生成 | `evidence/parallel_full/run-20261121T050819Z/noninf_report.json.generated_at` | 13:24 前后 |
| 6 | 文件内声明 `registered_at` | v2 `registered_at` 字段 | **2026-11-21T15:42:00+08:00** |

## 结论

- **声明值（15:42）晚于文件 mtime（12:39）与运行时刻（13:08–13:12）约 3 小时** → 疑为手工填写时钟/时区偏差（或笔误）。
- **物理证据链以 mtime + run_id 为准**：预注册内容在 canonical 运行开始**之前**已落盘（mtime 12:39:24 < run started 13:08:19），因此 `registered_before_runs: true` 在**物理意义上成立**。
- 后续 v2 的 `registered_at` **保持原文不改**（append-only / 不改冻结文件）；如需修正，只能追加 amendment（本文件即旁证，不改正文）。
- 关联：`RESIDUALS.md R-04 / R-06`、`blocked_evidence.json.alignment`。
