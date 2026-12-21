# E0b 分析草稿（E0B-ANALYSIS）

> **角色边界**：本文件只产出**分析草稿**——陈述事实、数值与差距，**不产出 verdict / met / not_met**（判定权在 `E0B-VERDICT`）。本文件不是 A0-REWORK 的实现产物，也不重判 E0。
>
> **数值纪律**：唯一来源 = `run_e0b/**` 与 `run_0/**` 的 JSON。下表每个数值都登记在 [`e0b_table.json`](e0b_table.json)（含 `source` + `pointer`），由 [`consistency_check.py`](consistency_check.py) 回读源 JSON 复算并核对本文件是否印出同一串（`PASS/FAIL` + 退出码）。复算命令见 [`README.md`](README.md)。
>
> **标注约定**：`[doc]` = 引自 E0 文档/诊断文字（非本项目 JSON 字段复算）；`[UNMEASURED]` = 未测；`BLOCKED` ≠ 0，也 ≠ 通过；`T1` 的 `status` 列 = 该 case 探针自身的**负载闸门字段**（`/status`），**不是** E0b 判定。

---

## §0 事实速览

1. **closed-loop M2（5s 稳态窗，completed/s）**：baseline fake N=20 = 0.2（r1/r2 同值），A1 fake N=20 = 47.2；baseline fake N=100 = 0.0 且 **BLOCKED**（completed=0、queue_max=100），A1 fake N=100 = 50.4；baseline real N=20 = 0.4 / 0.2，A1 real N=20 = 16.6 / 17.8（表 T1；real 均值见表 T8）。
2. **归一化（消除 N 与每会话事件粒度）**：cps/slot 在 baseline real 为 0.02 / 0.01、A1 real 为 0.83 / 0.89；每完成会话落在窗内的事件数 baseline real 为 9.50 / 16.00、A1 real 为 3.87 / 3.94（表 T2）。
3. **cps 比（A1/base）**：fake N=20 = 236.0；real 逐 rep 41.5 与 89.0，均值比 57.3（表 T3 / T8）。
4. **其余三指标（fake）**：M1 p50 = 409.0 ms（baseline）/ 31.5 ms（treatment），比值 0.077（门限 `m1_ratio` 0.900728）；M3 三档均低于门限但 N=1/N=10 的 treatment 绝对值**高于** baseline；M4 `affected_ratio` 1.0/1.0、`fail_closed`/`recovery_bounded` 均 true（`fixture_limited`）（表 T4 / T4B）。
5. **与 E0 的关系**：E0 的「12.9× 缺口」在 closed-loop 下**没有对应量且方向反转**（表 T5）；E0 对该缺口的主导项分解（窗口占比）在 E0b 中反向（表 T3 的 `eps_window 比 (base/A1)`）。

---

## §1 口径与执行参数（含 prereg 偏差）

**闭合口径**：M2 = closed-loop 持续压载（每 worker：create→prompt→等完成→立刻新会话），**5s 稳态窗**内 `completed_sessions / window_s` = `completed_sessions_per_s`；辅助量 `events_per_s_window` / `events_per_session` / `queue_depth_max` / `window_share`。

| 项 | 值 | 来源 |
|---|---|---|
| M2 稳态窗 window_s | 5.0 | `run_e0b/baseline/fake_n20_r1/M2LOOP.baseline.json` |
| M2 窗口 window_ms | 5000 | `run_e0b/baseline/fake_n20_r1/M2LOOP.baseline.json` |
| M1 采样窗 W_ms | 200 | `prereg_e0b/E0b_prereg.json` |
| prereg steady_ms | 5000 | `prereg_e0b/E0b_prereg.json` |
| prereg warmup_ms | 1000 | `prereg_e0b/E0b_prereg.json` |
| prereg drain_ms | 3000 | `prereg_e0b/E0b_prereg.json` |
| prereg max_api_calls_per_case | 150 | `prereg_e0b/E0b_prereg.json` |
| 实际 baseline real drain_ms | 8000 | `run_e0b/baseline/real_r1/case/M2LOOP_baseline_real_r1/cmd.json` |
| 实际 baseline real warmup_ms | 3000 | `run_e0b/baseline/real_r1/case/M2LOOP_baseline_real_r1/cmd.json` |
| 实际 A1 real drain_ms | 10000 | `run_e0b/treatment/real2_n20_r1/case/a0_real_n20_r1/cmd.json` |
| 实际 A1 real max_api_calls | 250 | `run_e0b/treatment/real2_n20_r1/case/a0_real_n20_r1/cmd.json` |

**事实与偏差（只登记，不改）**：

- **drain / warmup / max_api 与 prereg 不一致**：prereg 声明 drain 3000 ms、warmup 1000 ms、每 case 最多 150 次 API；实际 baseline real 用 drain 8000 ms + warmup 3000 ms，A1 real 用 drain 10000 ms + max_api 250。**稳态窗本身（steady=5000 ms）一致**，偏差落在窗口前后的预热/排空与调用上限。
- **N 扫描未按 prereg 全跑**：prereg `N_sweep=[20,100]`、`real_plan.N=[20,50,100]`×2；实际 fake 跑 20/50/100（50 仅 baseline），real 只跑 N=20 ×2 → real N=50 / N=100 `[UNMEASURED]`。
- **provider 标签**：treatment 臂的 `cleanup.json` / `events_dump.json` 记 `provider="none"`，这是 runner 的**标签口径**（`arms/run_case.py` 对非 baseline 臂固定记 `none`，见该文件 `provider_label` 分支），不代表没跑模型面；A1 是否启用模型面由 `--provider real` + `EUREKA_MODEL_RUNNER=active` 决定（同文件 469–480 行）。
- **baseline 是 dirty 树**：`threshold_manifest.json#/baseline_dirty` = `dirty: true`，披露为「当前 dev 核（含他支线核改动），非上游 clean」。

---

## §2 closed-loop M2（两口径）

### 2.1 raw（表 T1）

| case | status | cps (completed/s) | eps_window (events/s) | ev/session | queue_max | window_share | completed | ev_in_window | ev_total |
|---|---|---|---|---|---|---|---|---|---|
| baseline fake N=20 r1 | PASS | 0.2 | 21.8 | 244.0 | 20 | 0.4467 | 1 | 109 | 244 |
| baseline fake N=20 r2 | PASS | 0.2 | 21.2 | 244.0 | 20 | 0.4344 | 1 | 106 | 244 |
| baseline fake N=50 r1 | FAIL | 0.0 | 56.0 | n/a | 50 | 0.6512 | 0 | 280 | 430 |
| baseline fake N=100 r1 | FAIL | 0.0 | 120.4 | n/a | 100 | 0.2632 | 0 | 602 | 2287 |
| baseline fake N=100 r2 | UNDECIDABLE | 0.0 | 119.4 | n/a | 100 | 0.8432 | 0 | 597 | 708 |
| baseline real N=20 r1 | PASS | 0.4 | 3.8 | 110.5 | 20 | 0.0860 | 2 | 19 | 221 |
| baseline real N=20 r2 | FAIL | 0.2 | 3.2 | 232.0 | 20 | 0.0690 | 1 | 16 | 232 |
| A1 fake N=20 r1 | PASS | 47.2 | 232.8 | 6.0 | 16 | 0.8220 | 236 | 1164 | 1416 |
| A1 fake N=100 r1 | PASS | 50.4 | 216.2 | 6.0 | 41 | 0.7149 | 252 | 1081 | 1512 |
| A1 real N=20 r1 | PASS | 16.6 | 64.2 | 5.0 | 20 | 0.7735 | 83 | 321 | 415 |
| A1 real N=20 r2 | PASS | 17.8 | 70.2 | 5.0 | 20 | 0.7888 | 89 | 351 | 445 |

读法（事实级）：

- **baseline fake N=20**：两 rep 各只有 1 个会话在窗内完成，`ev/session` 均为 244.0，`queue_max` = 20（= N，即全量排队）。
- **baseline fake N=50 / N=100**：窗内完成数为 0。N=100 r1 全部 aborted（`outcomes.aborted` = N）、`queue_max`=100；r2 出现 9 条 `ObservationUnavailable:http_unavailable` → 探针判 `UNDECIDABLE`（不是「通过」，也不是「0 以外」）。
- **A1 fake N=20 / N=100**：窗内完成 236 / 252，`queue_max` = 16 / 41。
- **real N=20**：baseline 0.4 / 0.2（窗内完成 2 / 1，`window_share` 0.0860 / 0.0690），A1 16.6 / 17.8（窗内完成 83 / 89，`window_share` 0.7735 / 0.7888）。

### 2.2 归一化（表 T2）

定义：`cps/slot = cps / N`；`ev_in_window/completed = events_in_window / completed_sessions`；`queue/slot = queue_max / N`；`window_share` 本身已在 [0,1] 归一。

| case | N | cps/slot | ev_in_window/completed | queue/slot | window_share |
|---|---|---|---|---|---|
| baseline fake N=20 r1 · 归一 | 20 | 0.01 | 109.00 | 1.00 | 0.4467 |
| baseline fake N=20 r2 · 归一 | 20 | 0.01 | 106.00 | 1.00 | 0.4344 |
| baseline real N=20 r1 · 归一 | 20 | 0.02 | 9.50 | 1.00 | 0.0860 |
| baseline real N=20 r2 · 归一 | 20 | 0.01 | 16.00 | 1.00 | 0.0690 |
| A1 fake N=20 r1 · 归一 | 20 | 2.36 | 4.93 | 0.80 | 0.8220 |
| A1 real N=20 r1 · 归一 | 20 | 0.83 | 3.87 | 1.00 | 0.7735 |
| A1 real N=20 r2 · 归一 | 20 | 0.89 | 3.94 | 1.00 | 0.7888 |

### 2.3 cps 比的分解（表 T3）

恒等关系（本探针字段间严格成立）：`cps = events_per_s_window ÷ (events_in_window / completed_sessions)`，故
`cps 比 = eps_window 比 × (base 的 ev/completed ÷ A1 的 ev/completed)`。

| 配对 | eps_window 比 (A1/base) | eps_window 比 (base/A1) | ev/completed 比 (base/A1) | cps 比 (A1/base) |
|---|---|---|---|---|
| fake N=20 (base r1 / A1 r1) | 10.7 | 0.094 | 22.1 | 236.0 |
| real N=20 (base r1 / A1 r1) | 16.9 | 0.059 | 2.5 | 41.5 |
| real N=20 (base r2 / A1 r2) | 21.9 | 0.046 | 4.1 | 89.0 |
| real N=20 均值比 | — | — | — | 57.3 |

事实级读法：cps 差距的**两个乘子同向为 A1 有利**——A1 在窗内的事件速率更高（10.7 / 16.9 / 21.9），且**每完成会话消耗的事件数更少**（baseline/A1 = 22.1 / 2.5 / 4.1）。后者主要反映 baseline 每会话写 244.0 / 110.5 / 232.0 条事件、A1 每会话写 6.0 / 5.0 条事件（表 T1 `ev/session`）——即两臂的事件模型不同，不只是「同一件事的快慢」。

### 2.4 real 均值（表 T8）

| 量 | baseline | A1 | 比 (A1/base) |
|---|---|---|---|
| cps 均值 (real N=20) | 0.300 | 17.200 | 57.3 |
| eps_window 均值 (real N=20) | 3.500 | 67.200 | 19.2 |
| window_share 均值 (real N=20) | 0.0775 | 0.7811 | 10.1 |
| queue_max 均值 (real N=20) | 20 | 20 | — |

### 2.5 fake / real 一致性（只陈述）

- **方向一致**：fake 与 real 都是 A1 > baseline（cps 比 236.0 / 57.3，表 T3 T8）。
- **量级不可迁移**：fake 的比（236.0）与 real 的比（57.3）方向同、倍数不同（两者之比见表 T10）；A1 与 baseline 各自的 fake/real 倍数也见表 T10。→ fake 只能当方向代理，不能当倍率代理。
- **real 侧更不稳定**：baseline real 两 rep 的窗内完成数为个位数（表 T1 `completed` 列），导致逐 rep cps 比在 41.5 与 89.0 之间摆（表 T3），均值比 57.3 是「比值之比的均值」而非等权估计的替代品。
- **N=100 无可比的 fake 基线**：baseline fake N=100 为 0 / BLOCKED，real N=100 `[UNMEASURED]` → N=100 的「fake 与 real 一致」**不可判**。

| 项 | 值 |
|---|---|
| A1 cps fake / real 均值 | 2.744 |
| baseline cps fake / real 均值 | 0.667 |
| cps 比 fake / cps 比 real | 4.116 |

### 2.6 两组 treatment 家族（必须区分，表 T6）

证据里有**两个 treatment 家族**，事件模型不同，不能混用同一标签：

- **A1 家族**（`treatment/fake2_*`、`treatment/real2_*`）：每会话 5–6 个事件（含 `message.assistant` / `part.text*`），即启用了模型执行面；本文件主表（T1–T3、T8）用的是这一族。
- **A0-only 家族**（`treatment/fake_n*`、`treatment/real_n*`）：每会话 3 个事件（`message.user` / `session.created` / `session.terminal`），无模型输出事件；数值见下表，**不进入主表**。

| A0-only 家族 case | cps | eps_window | ev/session | queue_max |
|---|---|---|---|---|
| A0-only fake N=20 r1 | 58.4 | 142.4 | 3.000 | 12 |
| A0-only fake N=20 r2 | 66.2 | 168.8 | 3.000 | 11 |
| A0-only fake N=100 r1 | 63.6 | 148.0 | 3.028 | 48 |
| A0-only real N=20 r1 | 38.2 | 92.4 | 3.188 | 12 |
| A0-only real N=20 r2 | 37.6 | 91.4 | 3.207 | 12 |

**事实**：A0-only 家族的 cps 高于 A1（fake N=20 58.4 / 66.2 对 47.2；real 38.2 / 37.6 对 16.6 / 17.8），但其 `ev/session` 约为 A1 的一半（3 对 6 / 5）——两者不可直接当作「同一处理的两个 rep」。任务书给定的主表数值与 A1 家族一致（fake N=20 47.2、fake N=100 50.4、real 16.6 / 17.8），故主表按 A1 建表；A0-only 家族作为**证据链保留**。

---

## §3 四指标（M1 / M2 / M3 / M4）

### 3.1 数值表（表 T4）

| 指标 | baseline | treatment | 门限/界 | 余量 |
|---|---|---|---|---|
| M1 p50 | 409.0 | 31.5 | 368.398 | 336.898 |
| M3 N=1 | 0.734 | 2.695 | 8.811 | 6.116 |
| M3 N=10 | 0.278 | 0.548 | 1.278 | 0.730 |
| M3 N=100 | 0.100 | 0.057 | 1.100 | 1.044 |
| M4 affected_ratio | 1.0 | 1.0 | — | — |
| M2 queue_max (fake N=100) | 100 | 41 | 40 | -1 |

### 3.2 比值（表 T4B）

| 比值 / 门限 | 值 | 门限 |
|---|---|---|
| M1 p50 比值 (treat/base) | 0.077 | 0.900728 |
| M3 N=1 比值 (treat/base) | 3.670 | — |
| M3 N=10 比值 (treat/base) | 1.973 | — |
| M3 N=100 比值 (treat/base) | 0.565 | — |
| M2 require_treat_cps_ge (real 口径) | 0.4 | — |
| M2 实测/门限 (real 均值) | 43.0 | — |

事实级读法：

- **M1**（fake，W=200 ms，n=20）：p50 从 409.0 ms 降到 31.5 ms，比值 0.077 < 门限 0.900728；p95 见源 JSON（本表不列）。
- **M2（closed-loop）**：E0b manifest 的门限是 `require_treat_cps_ge=0.4`（表 T4B）与 `queue_bound=40`（表 T4），A1 real 均值 17.2 cps 为门限的 43.0 倍。**但** A1 fake N=100 的 `queue_max`=41 **高于** `queue_bound`=40（余量 -1；A0-only 家族同 case 为 48，见表 T6）。
- **M3**（fake，N_sweep 1/10/100）：三档 treatment 均低于门限；**方向并非全优**——N=1、N=10 的 treatment 绝对值高于 baseline（比值 3.670 / 1.973），N=100 低于 baseline（0.565）。
- **M4**：沿用 E0，`affected_ratio` baseline 1.0 / treatment 1.0、`fail_closed` 与 `recovery_bounded` 均 true；**`fixture_limited`**——三臂都受影响 100%，该指标在当前夹具下不具备区分力。

### 3.3 器械口径警告（M1 / M3）

`run_e0b/m1m3/{base,a0}/*.harness.json` 是 **plumbing-only 占位**（`manifest_id=f701_arm_harness_plumbing@0`、`m1_ratio=1.0`、`p50_ms=5000`、`mem_threshold` 全为占位大值）。因此：

- `M1.fixed.json` / `M3.fixed.json` 内 `judgement` 是对**占位门限**求值的结果，**不得**当作 E0b 判定；
- 本文件的门限取 `run_e0b/threshold_manifest.json`（M1 `require_treat_p50_ms_le`、M3 `mem_threshold`，数值见表 T4 门限列）；
- `M3.baseline.json` 的 `status` 为 `UNDECIDABLE`（器械自检 `rss_readable_for_all_tree_pids` 在 N=100 有 1 个 PID 读不到 RSS，表 T7），其数值虽在，但**基线侧的器械自检未成立**。

---

## §4 与 E0 的对照（表 T5）

| 量 | E0 (run_0) | E0b (run_e0b) |
|---|---|---|
| M2 fake 5s 窗 eps · baseline | 12.041 | 21.800 |
| M2 fake 5s 窗 eps · treatment | 1.576 | 232.800 |
| M1 p50 treatment (ms) | 63.5 | 31.5 |
| M1 p50 baseline (ms) | 461.0 | 409.0 |
| M3 N=1 treatment (MB) | 2.684 | 2.695 |
| M3 N=10 treatment (MB) | 0.547 | 0.548 |
| M3 N=100 treatment (MB) | 0.056 | 0.057 |
| 12.9× 缺口 (required/actual) | 12.928 | n/a （无对应量：分母方向已反转） |
| required eps (E0 manifest) | 20.371 | n/a （E0b 门限为 cps 口径） |

### 4.1 E0 的 12.9× 是什么（[doc]）

E0 的 12.9× = 判定所需 eps `20.3711` ÷ 实测 fixed eps `1.5757` = `12.928`（`run_0/diag/normalization.json#/decomposition`）。E0 的分解（[doc]，`run_0/diag/E0_M2_DIAG.md` §5）：

- raw 比 `12.041 / 1.5757 = 7.64`（run1 为 `10.10`），整轮比 `1.28`；
- 同一 run 内恒等：**粒度 1.71 × 窗口占比 4.46 × 窗长 0.9978 = 7.61**（run1 窗口占比 5.95）；
- 主导项被判定为「事件落在 5s 窗内的比例」（基线 7.13% vs A0 1.60%）与「事件粒度」（8.55 vs 5.0 events/session），而非单位时间容量。

### 4.2 closed-loop 下的对照结论（事实级）

1. **12.9× 这个数本身没有 closed-loop 对应量**：E0b 的 M2 主标量是 cps，门限是 `require_treat_cps_ge=0.4`（表 T4B），不存在「required eps ÷ actual eps」形式的 12.9×；且方向已反转（A1 高于 baseline，而不是 E0 那种低于基线 7.64 倍 [doc] 的关系）。
2. **窗口占比项反转**：E0 中该项为 baseline/A0 = 4.46（baseline 覆盖更高）；E0b 中同一方向（base/A1）为 0.094 / 0.059 / 0.046（表 T3），即**baseline 反而更低**。E0 的「窗口位置 / 覆盖」解释在 closed-loop 下不但幅度变了，**符号也变了**。
3. **粒度项放大**：E0 的 1.71（baseline/A0 events/session）[doc] 在 E0b 中为 22.1（fake）/ 2.5 / 4.1（real）（表 T3 的 `ev/completed 比`），因为 closed-loop 下 baseline 持续产出 churn（244.0 条/会话），而 A1 每会话只写 6.0 / 5.0 条。
4. **「A0 单位时间容量不足」的判读不成立**：E0 自己给出的反证条件（[doc] `E0_M2_DIAG.md` §8 第 1 条：「若 closed-loop 持续压载下 A0 的稳态 eps 仍显著低于基线，则『非容量缺陷』不成立」）在 E0b 中未被触发——closed-loop 下 A1 不低于 baseline（表 T3 / T8）。
5. **M1 / M3 跨轮稳定**：M1 p50 treatment 63.5 → 31.5 ms，baseline 461.0 → 409.0 ms（同量级）；M3 N=1/10/100 treatment 2.684→2.695 / 0.547→0.548 / 0.056→0.057 MB（差异在小数第三位）。这两项在 E0 与 E0b 之间**可复现**，M2 的大幅变动不是器械整体漂移造成的。

**因此**：E0 的「12.9× 主要由实验口径 / 器械语义造成、不是容量缺陷」这一**诊断方向**在 closed-loop 下被进一步支持；但 **12.9× 的具体分解（粒度 × 窗口占比 × 窗长）已被 closed-loop 推翻**——不是被修正为另一个倍数，而是其两个乘子的方向/量级都不再成立（窗口占比反号、粒度由 1.71 变为 22.1 / 2.5 / 4.1）。E0 的 M2 结论（`not_met`）由 `run_0/verdict.json` 原样保留，本文件不重判。

---

## §5 诚实标注（BLOCKED / UNMEASURED / 器械与口径缺陷）

### 5.1 阻断与未测（表 T7）

| 项 | 值 | 来源 |
|---|---|---|
| N=100 baseline completed | 0 | `run_e0b/baseline/fake_r1/M2LOOP.baseline.json` |
| N=100 baseline queue_max | 100 | `run_e0b/baseline/fake_r1/M2LOOP.baseline.json` |
| N=100 baseline r2 status | UNDECIDABLE | `run_e0b/baseline/fake_r2/M2LOOP.baseline.json` |
| N=100 baseline r2 errors 条数 | 9 | `run_e0b/baseline/fake_r2/M2LOOP.baseline.json` |
| M3 baseline 状态 | UNDECIDABLE | `run_e0b/m1m3/base/M3.baseline.json` |
| M3 baseline 失败自检项 | rss_readable_for_all_tree_pids | `run_e0b/m1m3/base/M3.baseline.json` |
| N=100 real | [UNMEASURED] | — |
| N=50 real | [UNMEASURED] | — |
| M1/M3 real | [UNMEASURED] | — |

### 5.2 费用 / 限流字段（表 T9）

| case | api_calls | billable_calls |
|---|---|---|
| baseline real r1 | 3379 | 20 |
| baseline real r2 | 3201 | 20 |
| A1 real r1 | 1289 | 83 |
| A1 real r2 | 1352 | 89 |
| 429 计数 | [无结构化计数] | — |

`api_calls` 含轮询（远大于完成会话数），`billable_calls` 等于提交的 prompt 数（与窗内完成数一致）。429 / 限流在 JSON 中无结构化计数，仅在日志中检索（见 5.3 第 9 条）。

### 5.3 逐条

1. **N=100 baseline = BLOCKED，不是 0 分**：`completed_sessions=0` 且 `queue_max=100`，探针 reason = `load_not_observed: completed_sessions=0`；同批 r2 又有 9 条观测不可用 → `UNDECIDABLE`。任何「baseline N=100 吞吐=0」的表述都应写成「窗口内无完成会话（BLOCKED）」。
2. **fake N=50 仅 baseline 一测**：`completed_sessions=0` → `FAIL`（reason `load_not_observed`），treatment 侧无对应 case。
3. **M4 `fixture_limited`**：`affected_ratio` baseline 1.0 / treatment 1.0，三臂均 100% 受影响 → 该指标在现夹具下**不能区分**处理与基线；`fail_closed` / `recovery_bounded` 两臂均 true。
4. **real M1 / M3 未测**：E0b 只跑 fake M1/M3；「real M1 沿用 fake」是口径沿用，不是实测。且 E0 已登记 real M1 口径缺陷（[doc] `E0_M2_DIAG.md` §7 D-T3-2：real M1 实际中断 `agent=title` 短流，不是长任务主 turn）。
5. **M3 baseline 器械自检未成立**（`UNDECIDABLE`）：N=100 有 1 个 PID 读不到 RSS；其数值只作参考，不能当作干净基线。
6. **M1/M3 的 in-run 门限是占位值**（plumbing-only）→ 门限一律取 `threshold_manifest.json`（§3.3）。
7. **A1 fake N=20 只有 1 个 rep**（baseline fake N=20 有 2 个 rep；real 两臂各 2 个 rep）→ fake N=20 的 A1 无重复方差。
8. **queue_bound 越界 1**：A1 fake N=100 `queue_max`=41 > 40（A0-only 家族 48）。事实陈述，不作判定。
9. **429 / 限流不可机证**：任务书提到 `429=0`，但 JSON 中**没有** 429 或 rate-limit 计数字段；`run_e0b/treatment/real2_n20_r{1,2}/**/*.log` 中检索 `429` 与 `rate.?limit|too many requests` 均为 0 次命中。→ 「429=0」只可表述为「日志无命中，且无结构化计数」，记 `[证据不足]`。
10. **`billable_calls` 语义未在 JSON 中定义**：字段值等于提交的 prompt 数（baseline real = 20 / 20，A1 real = 83 / 89，与窗内完成数一致，表 T9），但字段是否为「真实计费调用数」没有 schema/注释支持 → 只报字段值，不外推费用。
11. **`provider="none"` 标签**：见 §1，非「无模型」的证明；A1 real 是否真打到 provider 由 `--provider real` + `EUREKA_MODEL_RUNNER=active` 的 runner 代码路径决定，JSON 未提供「实际 provider 调用计数」。
12. **样本量**：real baseline 每窗完成会话数为个位数（表 T1）；不给伪置信区间，只报点值与逐 rep 比值。
13. **既有 verdict 文件**：`run_e0b/verdict.json` / `verdict.md` 已存在（mtime 2026-11-10T23:01 前后），**不在本角色的输入清单内，本文件未读取、未使用**；本文件的数值独立取自上述 JSON。

---

## §6 未决 / 证据不足（交给 E0B-VERDICT 与人类）

| # | 未决项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | A1 家族与 A0-only 家族的**正式命名与归属** | 目录名 `fake_n20` / `fake2_n20` 未在 prereg / manifest 中定义；两者事件模型不同（3 vs 5–6 事件/会话） | METER 侧给出家族 → 构建版本的映射 |
| U2 | treatment 臂是否真实调用 provider | `provider` 记录为 `"none"`（标签口径），无 provider 调用计数 | 真实 provider 调用计数 / 429 计数字段 |
| U3 | real N=50 / N=100 | `[UNMEASURED]`（prereg 计划有，实际未跑） | 补跑或明确降级声明 |
| U4 | fake N=20 A1 单 rep | 无重复 | 第 2 个 rep |
| U5 | M4 区分力 | `fixture_limited`（三臂 affected 1.0） | 可区分的故障夹具 |
| U6 | M3 baseline 器械自检 | `UNDECIDABLE`（1 PID RSS 不可读） | 修复 RSS 可读性或换器械 |
| U7 | 12.9× 的「整轮比」跨轮可比性 | E0 用 `[doc]` 13.732 / 7.863；E0b 的整轮分母口径（probe `total_elapsed_s` vs case `wall_actual`）不同 | 统一分母后重算，或明确该行只作方向参考 |
| U8 | queue_bound 越界 1（A1 fake N=100） | 事实登记 | 判定侧决定是否构成缺陷 |
| U9 | prereg drain/warmup/max_api 偏差的影响 | 已在 §1 登记；未评估对 cps 的影响 | 敏感性分析或按 prereg 复跑 |

---

## §7 复算

见 [`README.md`](README.md)：

```
python consistency_check.py            # 正式核对（PASS/FAIL + 退出码）
python consistency_check.py --self-test  # 先红后绿：4 类反事实变异是否都能被检出
```

本文件**不构成判定**；任何 `met` / `not_met` / `verdict` 由 `E0B-VERDICT` 独立产出。
