# MB-4 · SLO 基线表（slo_table.md）

> 由 `test_reports/f701a/mb/slo/compute_slo.py --table` 从 `slo_baseline.json` / `slo_fixture_selftest.json` 渲染；**本表不含手抄数字**，数值一律回 JSON / 上游证据复算。
> 阈值未由 V4 冻结：`threshold_ref="V4-pending"` ⇒ `judgement="pending"`；本表所有阈值相关表述均为**非裁决**。

## 一、live 基线（measurement_scope=live）

artifact: `test_reports/f701a/mb/slo/slo_baseline.json` · status=`UNDECIDABLE` · reason=`UNDECIDABLE(insufficient_samples)`

| metric | n | p50 | p95 | max | unit | threshold_ref | judgement | 状态 / 原因 |
|---|---|---|---|---|---|---|---|---|
| `terminal_feedback_ms` | 0 | — | — | — | — | `V4-pending`* | `pending`* | UNDECIDABLE(insufficient_samples): no terminal trace anchor - source artifact status='BLOCKED' (reason='BLOCKED(no_dev_instance)'); no usable trace; source=test_reports/f701a/mb/profiler/profiler_result.json (status=BLOCKED) |
| `full_tree_settled_ms` | 0 | — | — | — | — | `V4-pending`* | `pending`* | UNDECIDABLE(insufficient_samples): no terminal trace anchor - source artifact status='BLOCKED' (reason='BLOCKED(no_dev_instance)'); no usable trace; source=test_reports/f701a/mb/profiler/profiler_result.json (status=BLOCKED) |
| `state_only_commit_ms` | 0 | — | — | — | — | `V4-pending`* | `pending`* | UNDECIDABLE(insufficient_samples): no state_only trace anchor - no live state_only profiler artifact (live arm BLOCKED); source=none (live state_only arm did not run) (status=None) |
| `fps` | 0 | — | — | — | — | `V4-pending`* | `pending`* | UNDECIDABLE(insufficient_samples): test_reports/f701a/mb/n_scan/n_scan_result.json (run_id=20261115T073821Z_28808, status=BLOCKED) yields 0 numeric samples[].fps values |
| `long_task_ms` | 0 | — | — | — | — | `V4-pending`* | `pending`* | UNDECIDABLE(insufficient_samples): test_reports/f701a/mb/n_scan/n_scan_result.json (run_id=20261115T073821Z_28808) yields 0 numeric samples[].long_tasks_ms[] entries (empty lists contribute nothing; they are NOT recorded as 0ms) |

`*` `metrics=[]`：文件级 `threshold_ref`/`judgement`（无指标实体，`judgement` 不作为任何指标的达标判读）。

## 二、fixture 自检值（measurement_scope=fixture；**不得当 live 基线消费**）

artifact: `test_reports/f701a/mb/slo/slo_fixture_selftest.json` · status=`PASS` · baseline_role=`fixture_self_test_not_live_baseline`

| metric | n | p50 | p95 | max | unit | source_run_ids | 派生 / 限制 |
|---|---|---|---|---|---|---|---|
| `terminal_feedback_ms` | 1 | 51.385986328125 | 51.385986328125 | 51.385986328125 | ms | `20261115T073058Z_27212_mb2_terminal` | anchor_used=commit (no MutationObserver probe_flip mark in this trace) |
| `full_tree_settled_ms` | 1 | 351.385986328125 | 351.385986328125 | 351.385986328125 | ms | `20261115T073058Z_27212_mb2_terminal` | stability window NOT observed by the trace: tail after last commit = 7.022ms < 300ms; the +300ms term is the definitional constant, not evidence of quiescence |
| `state_only_commit_ms` | 1 | 10.3291015625 | 10.3291015625 | 10.3291015625 | ms | `20261115T073059Z_4860_mb2_state_only` | n=1 trace; distribution not established (logic demonstration only) |
| `fps` | 42 | 48.91 | 56.9 | 57.17 | fps | `20261115T073339Z_25712` | per-sample window statistic, not an rAF-interval p95; fixture scope: synthetic seed, must not be read as live baseline |
| `long_task_ms` | 35 | 64.04 | 77.58 | 77.86 | ms | `20261115T073339Z_25712` | empty long_tasks_ms[] is absence of evidence, not a 0ms task |

## 三、候选阈值建议（**非裁决**；阈值归 V4）

- 本叶**不**从 fixture 观测值倒推门槛（spec §六 禁止：用观测值反向定义阈值）。
- 现存候选阈值仅引自 IS 子 spec §7.3「候选 SLO（V4 冻结；冻结前只作设计输入）」：FPS p50/p95 分档、状态-only `D_commit` p95、terminal `D_total` p50 等。它们仍是**候选**，不是本基线给出的裁决。
- V4 裁决后：`threshold_ref` 改 `V4:<decision_id>` 并重算 `judgement`，旧 `V4-pending` 记录保留（spec §3.1b）。

