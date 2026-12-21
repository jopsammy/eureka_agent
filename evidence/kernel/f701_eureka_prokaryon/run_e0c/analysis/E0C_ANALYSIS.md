# E0c 分析草稿（E0C-ANALYSIS）

> **角色边界**：本文件只产出**分析草稿**——陈述事实、数值、差距与状态字段；**不产出 `met` / `not_met` / `verdict`**（判定权在 `E0C-VERDICT`）。本文件不是 `E0C-HARNESS` / `A1` 实现产物，也不重判 `run_0/verdict.json` 与 `run_e0b/verdict.json`（二者只读、未改）。
>
> **数值纪律**：唯一来源 = `run_e0c/**` 的 JSON（M1/M3 例外：复用 `run_e0b/m1m3/**` 同代码基线，见 §7）。下表每个数值都登记在 [`e0c_table.json`](e0c_table.json)（含 `source` + `pointer`），由 [`consistency_check.py`](consistency_check.py) 回读源 JSON 复算并核对本文件是否印出同一串（`PASS/FAIL` + 退出码）。复算命令见 [`README.md`](README.md)。
>
> **标注约定**：`status` 列 = 该 case 探针自身的**负载闸门字段**（`/status`），**不是**本文件的判定；`BLOCKED` / `UNDECIDABLE` ≠ 0，也 ≠ 通过；`[UNMEASURED]` / `未跑` = 未测；`fixture_limited` = 夹具无区分力的源字段标注；`PASS` 仅指源 JSON 的 `status` 字段值。

---

## §0 事实速览

1. **real（deepseek-flash）N=20 closed-loop cps**：baseline 0.6 / 0.4（mean 0.5）；A1 fixed 23.0 / 22.0（mean 22.5）；A1 adaptive 21.4。**fixed 均值 / baseline 均值 = 45.0**（表 T1 / T2）。
2. **real eps_window（5s 稳态窗事件速率）**：baseline 20.6 / 18.4（mean 19.5）；fixed 97.0 / 96.6（mean 96.8）；adaptive 93.6 → **~4.96×**（表 T2）。
3. **fake N=20 closed-loop cps**：baseline 0.0 / 0.0（`status=FAIL`，reason `load_not_observed`，outcomes 全 `aborted`）；fixed 46.0 / 49.2；adaptive 45.6（表 T2 / T4）。
4. **M1 / M3（fake，A1，复用 E0b 同代码基线）**：M1 p50 409.0 → 31.5 ms（比值 0.0770，门限 `m1_ratio` 0.9）；M3 0.734/0.278/0.100 → 2.695/0.548/0.057 MB（门限 8.811/1.278/1.100）（表 T1）。
5. **M4（fake）**：baseline / fixed 的 `affected_ratio` 均 1.0、`fail_closed` / `recovery_bounded` 均 true；fixed 侧 `affected_sessions=2`、`sessions_total=4` → 源标 `fixture_limited`（表 T1 / §7）。
6. **SEM（real）**：等价项 = `text_equal` / `text_normalized_equal` / `tool_sequence_equal` / `seq_gapless_equal`；差异项 = `terminal_equal` / `event_types_equal`（terminal 方向：A1 fixed 有 durable `completed`，baseline 无）（表 T5）。
7. **SEM（fake）**：仅 `tool_sequence_equal` / `seq_gapless_equal` 等价，`text*` 不等价 → **fake 不代理语义**；`fake fixed ↔ real fixed` 亦 `text*` 不等价（表 T5）。
8. **AEP（secondary_aep，fake）**：fixed / adaptive 二者 `status=UNDECIDABLE`，`undecidable_keys=[AEP-3, aep_scale_events, aep_oom, aep_split_brain]`；源 `status=PASS` 项 = AEP-1 / AEP-2 / AEP-4 / AEP-5 / aep_migration（表 T6）。

---

## §1 口径与执行参数（含偏差）

**闭合口径**：M2 = closed-loop 持续压载（每 worker：create→prompt→等完成→立刻新会话），**5s 稳态窗**内 `completed_sessions / window_s` = `completed_sessions_per_s`；辅助量 `events_per_s_window` / `events_per_session` / `effective_events` / `queue_depth_max` / `window_share`。

| 项 | 值 | 来源 |
|---|---|---|
| provider / model | deepseek / deepseek-flash | `threshold_manifest.json#/model_policy`；`real_base_r1/case_meta.json#/provider_model` |
| M2 稳态窗 window_s | 5.0 | `real_base_r1/M2LOOP.baseline.json#/value/window_s` |
| M2 窗口 window_ms | 5000 | `real_base_r1/M2LOOP.baseline.json#/window_ms` |
| N（本轮实测） | 20 | `threshold_manifest.json#/samples_n` |
| prereg n_min（M2） | 40 | `prereg_e0c/E0c_prereg.json#/samples/n_min` |
| M2 N=50 | 未跑 | `threshold_manifest.json#/n_scale/N_50` |
| M2 N=100 | 未跑（预计超墙） | `threshold_manifest.json#/n_scale/N_100` |
| baseline 树状态 | dirty=true | `threshold_manifest.json#/baseline_dirty` |

**事实与偏差（只登记，不改）**：

- **实测 N=20 < prereg n_min=40**：本轮 M2 两 rep × 5s 窗、N=20；prereg 声明 `samples.n_min=40`（题面亦标 `samples_n_min=40`）。样本量不足为既定事实，本文件不降级声明、不静默改口径。
- **N=50 / N=100 未跑**：`threshold_manifest.json#/n_scale` 明示 N=50「未跑（baseline 在 N≥50 于 E0b 实测 0 完成……）」，N=100「未跑（预计超墙；按 v47 纪律不静默降 N，需 overrun 授权）」。
- **baseline 是 dirty 树**：`baseline_dirty.dirty=true`（`dirty_diff_sha256=0a6baf4d…c04ba`）→ 基线 = 当前 dev 核（含他支线核改动），非上游 clean opencode；结论外推受此限制。
- **AEP 为 fake provider**：`aep_fixed/case_meta.json#/provider=fake`、`provider_model=legacy-loop`；AEP 结论只在 fake 面成立。
- **M1 / M3 复用 E0b 基线**：E0c 未重跑 M1/M3（同代码 A1），数值取 `run_e0b/m1m3/{base,a0}/M1|M3.*.json`；`threshold_manifest.json#/derivation_rule/note` 明示「E0c 的 M1/M3 与 E0b 同代码，复用其基线值并标注」。
- **M3 baseline 器械自检**：`run_e0b/m1m3/base/M3.baseline.json#/status=UNDECIDABLE`（`instrument_selfcheck_not_established: rss_readable_for_all_tree_pids`）——其数值只作参考，基线侧器械自检未成立。

---

## §2 四指标（表 T1）

| 指标 | baseline | treatment(A1 fixed) | 门限/界 | 比值(treat/base) |
|---|---|---|---|---|
| T1 · M1 p50 ms（fake，E0b 同代码基线复用） | 409.0 | 31.5 | 368.1 | 0.0770 |
| T1 · M2 cps real N=20（均值） | 0.5 | 22.5 | 0.6 | 45.0 |
| T1 · M3 mem N=1 MB | 0.734 | 2.695 | 8.811 | — |
| T1 · M3 mem N=10 MB | 0.278 | 0.548 | 1.278 | — |
| T1 · M3 mem N=100 MB | 0.100 | 0.057 | 1.100 | — |
| T1 · M4 affected_ratio | 1.0 | 1.0 | ≤ base | — |
| T1 · M4 fail_closed | true | true | true | — |
| T1 · M4 recovery_bounded | true | true | true | — |
| T1 · M4 affected_sessions / sessions_total | 2 | 2 | 4 | — |

读法（事实级）：

- **M1**（fake，W=200 ms）：p50 从 409.0 → 31.5 ms，比值 0.0770（门限 `m1_ratio`=0.9，要求 `p50≤368.1` 亦成立）。来源：`run_e0b/m1m3/**`（同代码复用）。
- **M2**（real N=20）：baseline 均值 0.5 cps，fixed 均值 22.5 cps，比值 45.0；门限 `require_treat_cps_ge=0.6`。逐 rep 见 §3。
- **M3**（fake，N=1/10/100）：三档 treatment 均低于绝对门限（8.811 / 1.278 / 1.100）；但方向非全优——N=1、N=10 的 treatment **高于** baseline（比值 2.695/0.734=3.670、0.548/0.278=1.973），N=100 低于 baseline（0.057/0.100=0.565）。
- **M4**（fake）：`affected_ratio` 两臂均 1.0；fixed 侧 `affected_sessions=2`（`sessions_total=4`，即 2/4）→ 源标 `fixture_limited`（夹具无区分力）；`fail_closed` / `recovery_bounded` 两臂均 true。

---

## §3 M2 原始与归一化

### 3.1 原始（表 T2）

| case | status | completed | events_total | events_in_window | effective_events | cps | eps_window | window_share | queue_max |
|---|---|---|---|---|---|---|---|---|---|
| T2 · real baseline r1 | PASS | 3 | 234 | 103 | 124 | 0.6 | 20.6 | 0.440 | 20 |
| T2 · real baseline r2 | PASS | 2 | 234 | 92 | 125 | 0.4 | 18.4 | 0.393 | 20 |
| T2 · real fixed r1 | PASS | 115 | 590 | 485 | 585 | 23.0 | 97.0 | 0.822 | 20 |
| T2 · real fixed r2 | PASS | 110 | 580 | 483 | 570 | 22.0 | 96.6 | 0.833 | 20 |
| T2 · real adaptive r1 | PASS | 107 | 559 | 468 | 551 | 21.4 | 93.6 | 0.837 | 20 |
| T2 · fake baseline r1 | FAIL | 0 | 235 | 95 | 118 | 0.0 | 19.0 | 0.404 | 20 |
| T2 · fake baseline r2 | FAIL | 0 | 232 | 104 | 116 | 0.0 | 20.8 | 0.448 | 20 |
| T2 · fake fixed r1 | PASS | 230 | 1380 | 1188 | 690 | 46.0 | 237.6 | 0.861 | 16 |
| T2 · fake fixed r2 | PASS | 246 | 1476 | 1247 | 738 | 49.2 | 249.4 | 0.845 | 15 |
| T2 · fake adaptive r1 | PASS | 228 | 1368 | 1142 | 684 | 45.6 | 228.4 | 0.835 | 15 |

事实级读法：

- **real baseline**：两 rep 窗内完成仅 3 / 2（N=20），`window_share` 0.440 / 0.393（窗内事件占比）。
- **real fixed / adaptive**：窗内完成 115 / 110 / 107，`queue_max` 20（= N），`window_share` 0.822 / 0.833 / 0.837。
- **fake baseline**：`completed_sessions=0`，`status=FAIL`、reason `load_not_observed: completed_sessions=0`，`outcomes` 全为 `aborted` → 记为「窗内无完成会话（BLOCKED）」，**不得写成吞吐 0 分 = 通过或失败**。
- **fake fixed / adaptive**：窗内完成 230 / 246 / 228，`queue_max` 16 / 15 / 15。

### 3.2 归一化（表 T3）

归一化定义（消除 N 与事件粒度影响）：

| 列 | 定义 | 对应提问 |
|---|---|---|
| 每会话 | `events_per_session`（源字段，= events_total / completed） | 每会话多少事件 |
| 每 turn | `events_per_turn`（源字段） | 每 turn 多少事件 |
| 每有效事件完成数 | `completed_sessions / effective_events`（本表复算） | 每有效事件的完成率 |
| 有效事件/完成会话 | `effective_events / completed_sessions`（本表复算） | 每完成会话消耗多少有效事件 |
| 完成会话每秒 | `completed_sessions_per_s`（源字段） | 窗内吞吐 |
| 整轮 eps_total | `events_per_s_total`（源字段，= events_total / total_elapsed_s） | 整轮平均事件速率 |
| cps/slot | `completed_sessions_per_s / N`（本表复算） | 每槽位吞吐 |
| 窗内事件/完成会话 | `events_in_window / completed_sessions`（本表复算） | 窗内每完成会话的事件数 |
| N | `n`（源字段） | 负载 |

| case | 每会话 events/session | 每 turn events/turn | 每有效事件完成数 | 有效事件/完成会话 | 完成会话每秒 | 整轮 eps_total | cps/slot | 窗内事件/完成会话 | N |
|---|---|---|---|---|---|---|---|---|---|
| T3 · real baseline r1 | 78.0 | 78.0 | 0.0242 | 41.33 | 0.6 | 14.590 | 0.03 | 34.33 | 20 |
| T3 · real baseline r2 | 117.0 | 117.0 | 0.0160 | 62.50 | 0.4 | 14.580 | 0.02 | 46.00 | 20 |
| T3 · real fixed r1 | 5.1 | 5.1 | 0.1966 | 5.09 | 23.0 | 82.830 | 1.15 | 4.22 | 20 |
| T3 · real fixed r2 | 5.3 | 5.3 | 0.1930 | 5.18 | 22.0 | 77.988 | 1.10 | 4.39 | 20 |
| T3 · real adaptive r1 | 5.2 | 5.2 | 0.1942 | 5.15 | 21.4 | 72.194 | 1.07 | 4.37 | 20 |
| T3 · fake fixed r1 | 6.0 | 6.0 | 0.3333 | 3.00 | 46.0 | 218.631 | 2.30 | 5.17 | 20 |
| T3 · fake fixed r2 | 6.0 | 6.0 | 0.3333 | 3.00 | 49.2 | 228.695 | 2.46 | 5.07 | 20 |
| T3 · fake adaptive r1 | 6.0 | 6.0 | 0.3333 | 3.00 | 45.6 | 201.919 | 2.28 | 5.01 | 20 |

事实级读法：

- **每会话事件粒度差异大**：real baseline 每会话写 78.0 / 117.0 条事件，real fixed 只写 5.1 / 5.3 条——两臂事件模型不同，不只是「同一件事的快慢」。
- **每有效事件完成率**：real baseline 0.0242 / 0.0160，real fixed 0.1966 / 0.1930（约 8~12 倍）；fake 三臂均 0.3333（= 3 事件/会话口径）。
- **整轮 eps_total**：real baseline ~14.6，real fixed 82.8 / 78.0，real adaptive 72.2（整轮平均，含窗口前后）。
- **cps/slot**：real baseline 0.03 / 0.02，real fixed 1.15 / 1.10。

---

## §4 fake vs real（表 T4）

> 配对口径：均取 r1（fake baseline r1 / fake fixed r1 / real baseline r1 / real fixed r1），N=20。

| 指标 | fake baseline | fake fixed | real baseline | real fixed |
|---|---|---|---|---|
| T4 · cps（N=20） | 0.0 | 46.0 | 0.6 | 23.0 |
| T4 · eps_window | 19.0 | 237.6 | 20.6 | 97.0 |
| T4 · events/session | n/a | 6.0 | 78.0 | 5.1 |
| T4 · effective_per_s | 23.6 | 138.0 | 24.8 | 117.0 |
| T4 · window_share | 0.404 | 0.861 | 0.440 | 0.822 |
| T4 · queue_depth_max | 20 | 16 | 20 | 20 |

事实级读法（只陈述）：

- **方向一致**：fake 与 real 的 fixed 均高于各自 baseline（real cps 0.6 → 23.0；fake cps 0.0 → 46.0）。
- **fake baseline cps=0 使比值不可定义**：fake baseline 两 rep 窗内完成均 0（`FAIL`），故 fake 的 cps 比（fixed/base）**不成立**，只可报 fixed 绝对值。
- **量级不可迁移**：fake fixed eps_window 237.6 vs real fixed 97.0（同口径 5s 窗）；fake fixed cps 46.0 vs real fixed 23.0——方向同、倍数不同。→ fake 只可作方向代理，不可作倍率代理。
- **`events/session` 在 fake baseline 为 `n/a`**（分母 completed=0），**不是 0**。
- **real baseline 每会话事件数远高于 fixed**（78.0 vs 5.1），与 §3.2 一致。

---

## §5 SEM 对比（表 T5）

| 对比 | text_equal | text_normalized_equal | tool_sequence_equal | seq_gapless_equal | terminal_equal | event_types_equal |
|---|---|---|---|---|---|---|
| T5 · real baseline↔fixed | true | true | true | true | false | false |
| T5 · fake baseline↔fixed | false | false | true | true | false | false |
| T5 · fake fixed↔real fixed | false | false | true | true | true | false |

只陈述的结论：

- **real（baseline↔fixed）**：等价项 = `text_equal` / `text_normalized_equal` / `tool_sequence_equal` / `seq_gapless_equal`；差异项 = `terminal_equal` / `event_types_equal`。差异方向（源字段 `terminal_semantics.direction`）：**A1 fixed 有 durable `completed`（count=1）、baseline 无（count=0，`baseline_lacks_durable_terminal=true`）**；`event_types_equal=false` 因两臂事件类型集合不同（baseline 为 `message.part.updated.1 / message.updated.1 / session.created.1 / session.updated.1`，fixed 为 `message.assistant / message.user / part.text / session.created / session.terminal`）。real 三 prompt 的 `text` 逐条逐字相同（`OK`/`OK`、`4`/`4`、`ECHO`/`ECHO`）。
- **fake（baseline↔fixed）**：只有 `tool_sequence_equal` / `seq_gapless_equal` 等价；`text_equal` / `text_normalized_equal` **不等价**（fake baseline 文本 `f701-fake-ok-0;f701-fake-ok-1;`，fake fixed 文本 `step-0step-1step-2`）→ **fake 不代理语义**（fake provider 为确定性桩，非模型语义）。
- **fake fixed ↔ real fixed**：`text_equal` / `text_normalized_equal` 不等价（fake `step-0step-1step-2` vs real `OK`/`4`/`ECHO`）→ **fake 输出非真实模型输出**；`terminal_equal=true`（两者均有 durable `completed`）。

---

## §6 AEP 状态（表 T6）

> secondary_aep 门限由 `run_e0c/make_secondary_aep.py` 从 treatment_fixed 的 AEP 结果派生（`threshold_manifest.secondary_aep.json`）；AEP 运行 provider = fake。

| key | fixed | adaptive | reason(fixed) |
|---|---|---|---|
| T6 · AEP-1 | PASS | PASS |  |
| T6 · AEP-2 | PASS | PASS |  |
| T6 · AEP-3 | UNDECIDABLE | UNDECIDABLE | concurrent_preemption_not_injected: 需 --allow-mutations + EUREKA_PROKARYON_WRITE_TOKEN |
| T6 · AEP-4 | PASS | PASS |  |
| T6 · AEP-5 | PASS | PASS |  |
| T6 · aep_migration | PASS | PASS |  |
| T6 · aep_oom | UNDECIDABLE | UNDECIDABLE | memory_pressure_not_injected: 需显式 --memory-pressure-injected |
| T6 · aep_scale_events | UNDECIDABLE | UNDECIDABLE | scale_events_counter_unobservable |
| T6 · aep_split_brain | UNDECIDABLE | UNDECIDABLE | concurrent_preemption_not_injected: 需显式 --split-brain-injected |
| T6 · bundle judgement | undecidable | undecidable | undecidable_keys=['AEP-3', 'aep_scale_events', 'aep_oom', 'aep_split_brain'] selfcheck_failed=[] |

只陈述的结论：

- **源 `status=PASS` 项（通过项）**：AEP-1（lease 唯一，`max_active_per_session=1`）、AEP-2（drain 后 3/3 迁移存活）、AEP-4（越界请求被 400 拒，`over_max` / `under_min` 均 `within_bounds=true`）、AEP-5（重复 drain 幂等，`seq_gapless=true`）、`aep_migration`（3 会话 seq 无缺口）。
- **不可判项（4 项）及原因**：
  - `AEP-3`：`concurrent_preemption_not_injected`（需 `--allow-mutations` + `EUREKA_PROKARYON_WRITE_TOKEN`；`dual_active=0` 但未注入并发抢占）。
  - `aep_scale_events`：`scale_events_counter_unobservable`（`events=0`；`threshold_manifest.secondary_aep.json#/aep_scale_events/observed_fixed` 亦 `UNDECIDABLE`）。
  - `aep_oom`：`memory_pressure_not_injected`（需显式 `--memory-pressure-injected`）。
  - `aep_split_brain`：`concurrent_preemption_not_injected`（需显式 `--split-brain-injected`）。
- **bundle**：`AEP.fixed.json#/judgement=undecidable`、`AEP.adaptive.json#/judgement=undecidable`，`selfcheck_failed=[]`。**UNDECIDABLE 不得写成 0 或 pass**。
- **`aep_migration` 观察（登记，不改字段）**：该检查 `status=PASS`，但 `evidence.migrations_total=null`；同名义 manifest 侧 `observed_fixed.migrations_total=3`（来源为 `_harness_selftest/aep_fake/fixed2/AEP.fixed.json`，非本 run 的 `aep_fixed`）。→ `aep_migration` PASS 的机读依据为三会话 `seq_gapless=true`，`migrations_total` 字段本 run 为空。

---

## §7 诚实标注（表 T7 + 逐条）

| 项 | 值 | 来源 |
|---|---|---|
| T7 · prereg M2 n_min | 40 | prereg_e0c/E0c_prereg.json#/samples/n_min |
| T7 · manifest samples_n | 20 | threshold_manifest.json#/samples_n |
| T7 · M2 N=50 | 未跑 | threshold_manifest.json#/n_scale/N_50 |
| T7 · M2 N=100 | 未跑 | threshold_manifest.json#/n_scale/N_100（预计超墙） |
| T7 · M4 samples_n | 2 | M4.fixed.json#/samples_n（prereg M4 ≥4） |
| T7 · M4 fixture_limited | 是 | threshold_manifest.json#/metrics/crash_recovery/note |
| T7 · M1/M3 来源 | E0b 同代码基线复用（非 E0c 实测） | run_e0b/m1m3/{base,a0}/M1+M3.*.json |
| T7 · baseline_dirty | true | threshold_manifest.json#/baseline_dirty |
| T7 · AEP provider | fake | run_e0c/aep_fixed/case_meta.json#/provider |
| T7 · AEP exit_code | 4 | run_e0c/aep_fixed/case_meta.json#/exit_code |
| T7 · SEM prompts（real） | 3 | sem_compare_real.json#/a/prompts |

逐条：

1. **N=50 / N=100 未跑**：见 §1；按 v47 纪律不静默降 N，需 overrun 授权方可跑；`[UNMEASURED]` ≠ 0 ≠ 通过。
2. **实测 N=20 < prereg n_min=40**：M2 两 rep 合计观测点 = 20（`samples_n`），低于 prereg `samples.n_min=40`；M4 实测 `samples_n=2` 低于 prereg `M4 ≥4`。
3. **M4 `fixture_limited`**：baseline / fixed `affected_ratio` 均 1.0；fixed `affected_sessions=2 / sessions_total=4`（baseline `2 / 2`）→ 夹具不能区分处理与基线；`fail_closed` / `recovery_bounded` 两臂均 true。事实陈述，不作判定。
4. **M1 / M3 复用 E0b 同代码基线**：非 E0c 实测；`threshold_manifest.json#/derivation_rule/note` 明示复用并标注。M3 baseline 器械自检 `UNDECIDABLE`（§1 末条）。
5. **fake baseline = BLOCKED，不是 0 分**：`completed_sessions=0` 且 `queue_depth_max=20`，探针 reason `load_not_observed: completed_sessions=0`，`outcomes` 全 `aborted`。任何「fake baseline 吞吐 0」的表述应写成「窗内无完成会话（BLOCKED）」。
6. **`status` 不是判定**：T1–T6 的 `status` / `judgement` / PASS / UNDECIDABLE 均为源 JSON 字段转述，**未被改写成 0 或 pass**。
7. **SEM 样本量小**：每对比 3 个 prompt（`sem_compare_*.json#/a/prompts=3`），只报等价/差异项，不给比例隔离度。
8. **AEP 未注入故障**：`AEP-3` / `aep_oom` / `aep_split_brain` / `aep_scale_events` 四项因未注入（或计数器不可观测）而 `UNDECIDABLE`；`AEP` case `exit_code=4`（NONZERO）与 `UNDECIDABLE` 一致。
9. **`aep_migration` 字段口径**：见 §6 末条（`migrations_total` 本 run 为 `null`）。
10. **既有 verdict 文件只读**：`run_0/verdict.json`、`run_e0b/verdict.json` 本文件读取后未改（仅作历史状态对照，不并入本文件任何数值）。
11. **`derivation_notes`（secondary_aep）**：`threshold_manifest.secondary_aep.json#/derivation_notes` 明示 `aep_scale_events fixed check=UNDECIDABLE`。

---

## §8 未决 / 证据不足（交给 E0C-VERDICT 与人类）

| # | 未决项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | M2 N=50 / N=100 | 未跑（`n_scale`） | overrun 授权 + 补跑 |
| U2 | 实测 N=20 < prereg n_min=40 | 已登记（§7） | 补样或明确降级声明 |
| U3 | M4 区分力 | `fixture_limited`（affected 1.0/1.0） | 可区分的故障夹具 |
| U4 | M3 baseline 器械自检 | `UNDECIDABLE`（RSS 不可读） | 修复 RSS 可读性或换器械 |
| U5 | AEP-3 / aep_oom / aep_split_brain / aep_scale_events | `UNDECIDABLE`（未注入 / 计数器不可观测） | 注入开关（`--allow-mutations` 等）或可观测计数器 |
| U6 | `aep_migration` 的 `migrations_total=null` | 字段为空但 PASS | 本 run 内补 `migrations_total` |
| U7 | fake 是否可代理 real 语义 | SEM 显示 `text*` 不等价 | 需真模型面证据（本文件只陈述不等价） |
| U8 | baseline dirty 树 | `dirty=true` | 上游 clean 核复跑 |

---

## §9 复算

见 [`README.md`](README.md)：

```
python consistency_check.py              # 正式核对（PASS/FAIL + 退出码）
python consistency_check.py --self-test  # 先红后绿：4 类反事实变异是否都能被检出
```

本文件**不构成判定**；任何 `met` / `not_met` / `verdict` 由 `E0C-VERDICT` 独立产出。
