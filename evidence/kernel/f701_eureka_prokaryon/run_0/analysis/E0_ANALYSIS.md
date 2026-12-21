# F701 E0-ANALYSIS（草稿）

> **角色**：`E0-ANALYSIS`（分析草稿 owner）。**本文只产出事实陈述与数值差距，不含 A/B 结论**；判定权在另一角色（E0 判定角色）。
> **写面**：本文件及其同目录 JSON/脚本仅落 `run_0/analysis/**`。证据目录（`baseline/`、`treatment_fixed/`、`treatment_adaptive/`）、门限 manifest、探针脚本、`metrics/**`、`modules/**`、`public/**`、`.eureka/**` 全部只读，本次未改动。
> **取数纪律**：下表每个数字回链到具体 JSON；与题面预置表冲突时以 JSON 原文为准（已发现 2 处门限/采样差异，见 §8）。

---

## 1. 输入与口径

| 项 | 值 | 来源 |
|---|---|---|
| 门限 manifest | `manifest_id=f701_e0_primary@1`，`scope=primary`，`run=run_0`，`samples_n=40`，`samples_n_min=40`，`window_ms=200` | `run_0/threshold_manifest.json` |
| 基线派生源 | `run_0/baseline/metrics.json#/metrics/{metric}`；`source_fingerprint=4e9b0d2feae9a1edcd34b94aae7c5192695cf034` | 同上 |
| 基线状态 | `dirty=true`，`dirty_diff_sha256=0a6baf4d…04ba`（39 条未提交改动） | 同上 / `prereg/E0_prereg.json`（`baseline.dirty_entries=39`） |
| 派生规则 | R1–R5 在看处理臂结果之前写定并机械应用 | `threshold_manifest.json#/derivation_rule` |
| 指标定义 | M1 = interrupt→外部可观测静止（p50/p95，共同端点）；M2 = 稳态事件吞吐 + 队列有界（双面）；M3 = 每会话进程树 RSS 边际（全扫 N_sweep）；M4 = 受影响比例 / fail-closed / 有界恢复 | `.eureka/.anchors/specs/F701_eureka-prokaryon/spec.md` §5.1 |
| 判定式 | M1 `p50_treat/p50_base ≤ m1_ratio ∧ additional_ok`；M2 `observable(throughput) ∧ observable(queue) ∧ ratio ≥ m2_ratio ∧ queue_bounded`；M3 `∀N: mem_treat[N] ≤ mem_threshold[N]`；M4 三分量同真 | 同上 §5.5 |
| 预注册 load | `W_ms=200`，`N_sweep=[1,10,50,100]`，`N_declared=100`，`declared_eps_per_session=4` | `prereg/E0_prereg.json#/load` |
| provider | deterministic **fake provider**（`arms/fake_openai_server.py`，默认 12 chunk / 40ms / ~480ms） | `arms/fake_openai_server.py` 头部 |

---

## 2. 四指标 A/B 表（原值 + 门限 + 比较字符串，仅陈述）

### M1 `A_main_kernel`（单位 ms；门限 `m1_ratio=0.820174`，baseline p50=461.0 → 处理臂 p50 ≤ 378.1 ms）

| 臂 | p50 | p95 | n | window_ms | 比较字符串 | 来源 |
|---|---|---|---|---|---|---|
| baseline | 461.0 | 552.15 | 40 | 200 | p50 461.0 ms；门限 378.1 ms；差值 **+82.9 ms**；p50/p50_base 1.000000 | `run_0/baseline/M1.baseline.json` |
| fixed | 53.0 | 89.15 | 40 | 200 | p50 53.0 ms；门限 378.1 ms；差值 **−325.1 ms**；p50/p50_base 0.114967 | `run_0/treatment_fixed/M1.fixed.json` |
| adaptive | 63.5 | 88.15 | 40 | 200 | p50 63.5 ms；门限 378.1 ms；差值 **−314.6 ms**；p50/p50_base 0.137744 | `run_0/treatment_adaptive/M1.adaptive.json` |

附加断言（不替代共同端点）：fixed/adaptive 全部样本 `terminal_count=1`、`post_terminal_events=0`、`detail.additional_ok=true`、`terminal_ok=true`；baseline `terminal_ok=null`（基线臂不要求 durable 终态）。

### M2 `throughput_queue`（单位 events/s；门限 `m2_ratio=1.691802`，baseline eps=12.0411 → 处理臂 eps ≥ 20.3711；`queue_bound=10`）

| 臂 | eps | n | queue_depth_max_window | DB 行增长 | 比较字符串 | 来源 |
|---|---|---|---|---|---|---|
| baseline | 12.0411 | 37 | 1 | 769→830（+61） | eps 12.0411；门限 20.3711；差值 **−8.3300**；eps/base 1.000000；queue 1 vs 10 | `run_0/baseline/M2.baseline.json` |
| fixed | 1.1917 | 47 | 4 | 494→500（+6） | eps 1.1917；门限 20.3711；差值 **−19.1794**；eps/base 0.098966；queue 4 vs 10 | `run_0/treatment_fixed/M2.fixed.json` |
| adaptive | 1.1957 | 47 | 4 | 494→500（+6） | eps 1.1957；门限 20.3711；差值 **−19.1754**；eps/base 0.099302；queue 4 vs 10 | `run_0/treatment_adaptive/M2.adaptive.json` |

口径声明：基线与处理臂的 `queue_bounded` 字段均为 true（基线 JSON 自带 `queue_bound=1000`，处理臂为 manifest 的 10）；`throughput_observable=true`、`queue_observable=true` 三臂均成立。数值相对关系的原因归入 §6-⑤ 与 §8，本文不作性质结论。

### M3 `memory_per_session`（单位 MB/session；门限 `mem_threshold` = N1 8.0767 / N10 1.0 / N50 1.0 / N100 1.0）

| 臂 | N=1 | N=10 | N=50 | N=100 | n | 来源 |
|---|---|---|---|---|---|---|
| baseline | −40.2148（差 −48.2915） | −3.7840（差 −4.7840） | −0.6506（差 −1.6506） | −1.2421（差 −2.2421） | 160 | `run_0/baseline/M3.baseline.json` |
| fixed | 2.6367（差 **−5.4400**） | 0.5492（差 **−0.4508**） | 0.1089（差 **−0.8911**） | 0.0558（差 **−0.9442**） | 160 | `run_0/treatment_fixed/M3.fixed.json` |
| adaptive | 2.6875（差 **−5.3892**） | 0.5426（差 **−0.4574**） | 0.1078（差 **−0.8922**） | 0.0551（差 **−0.9449**） | 160 | `run_0/treatment_adaptive/M3.adaptive.json` |

差值 = 实测 − 门限。基线为负值（RSS 边际落在噪声带内）；门限按 `max(0, baseline_mem[N]) + max(3σ/N, 1.0MB)`（R4）落成，负基线不产生负门限。

### M4 `crash_recovery`（三分量；基线 `affected_ratio=1.0 / fail_closed=true / recovery_bounded=true`）

| 臂 | affected_ratio | fail_closed | recovery_bounded | affected/carried | n | 比较字符串 | 来源 |
|---|---|---|---|---|---|---|---|
| baseline | 1.0 | true | true | 4 / 4 | 4 | affected 1.0 vs 基线 1.0（差 +0.0）；true/true | `run_0/baseline/M4.baseline.json` |
| fixed | 1.0 | true | true | 2 / 2 | 2 | affected 1.0 vs 基线 1.0（差 +0.0）；true/true | `run_0/treatment_fixed/M4.fixed.json` |
| adaptive | 1.0 | true | true | 4 / 4 | 4 | affected 1.0 vs 基线 1.0（差 +0.0）；true/true | `run_0/treatment_adaptive/M4.adaptive.json` |

注入对象：baseline = 唯一 opencode executor（kill pid 33488，`terminate`）；fixed = 2 分片中 `shard-1`（kill pid 27272，分片内 active 2）；adaptive = `shard-1`（kill pid 2868，分片内 active 4）。三臂 `fail_closed` 观测均为显式失败关闭（baseline `EUREKA_NOT_READY` 503 ×4；fixed/adaptive `EUREKA_SHARD_DOWN` 409 ×2/×4）。affected 集合口径问题见 §8。

---

## 3. 红绿并排（判据仪器 ←→ 本轮实测）

| 指标 | RED 反事实（期望 `AssertionError`） | GREEN 正向（期望通过） | 仪器来源 | 本轮 live 情况 |
|---|---|---|---|---|
| M1 `A_main_kernel` | 断言「处理 ≥ 基线」→ 反事实在合成夹具上成立并抛 `AssertionError` | 断言「处理 < 基线 显著」（`p50_treat/p50_base ≤ m1_ratio`） | `probe_m1.assert_a_main_kernel_red/green` | **有 live 实测**（461.0 / 53.0 / 63.5），redfirst 断言本身未在 live 重跑 |
| M1 附加 | 断言「允许 0 或 2 次 durable 终态 / 允许 post-terminal 事件」 | 断言「恰好 1 次 + 无 post-terminal」 | `probe_m1.assert_m1_additional_red/green` | **有 live 求值**（fixed/adaptive 全样本 1/0） |
| M2 `throughput_queue`（双面） | 断言「处理 ≤ 基线」或「队列随 N 线性增长」 | 断言「处理 > 基线 且队列有界 且两面可观测」 | `probe_m2.assert_throughput_queue_red/green` | **有 live 实测**（12.0411 / 1.1917 / 1.1957；queue 1/4/4） |
| M3 `memory_per_session` | 断言「处理 > 基线阈值」 | 断言「∀N 处理 ≤ 基线阈值」 | `probe_m3.assert_memory_per_session_red/green` | **有 live 实测**（N=1..100 全扫） |
| M4 `crash_recovery` | 断言「崩溃后仍报告就绪」或「受影响比例更大」 | 断言「fail-closed + 有界恢复 + 受影响比例不更大」 | `probe_m4.assert_crash_recovery_red/green` | **有 live 实测**（三分量 + kill/recovery 证据） |

> **重要限定**：`redfirst.py` 的 RED/GREEN **两跑制运行在合成夹具上，不跑 live**（脚本 docstring 明确声明）。本节「有 live 实测」只表示该指标的**测量值来自本轮真实运行**；判据「能红 / 不恒真」由 `redfirst.py` 的合成两跑承担。本轮**未**把 16 键全部在 live 上复跑——未覆盖的键明确列于 §4。

---

## 4. 红先证状态（16/16 键，来源可回链）

**静态映射 dry-run（本人复跑）**：`python metrics/redfirst.py --dry-run` → `mapping_complete=true`、`problems=[]`、`keys_expected=16`、`keys_found=16`，退出码 `0`（0.222 s）。

**两跑制（本人复跑，合成夹具，非 live）**：`python metrics/redfirst.py` → 16 行全部 `RED-OK` / `GREEN-OK`，退出码 `0`（0.214 s）。逐键输出与 `metrics/README.md` §5.2/§5.3 记录一致：

```text
A_main_kernel          RED-OK     GREEN-OK    (probe_m1.py)
M1_additional          RED-OK     GREEN-OK    (probe_m1.py)
throughput_queue       RED-OK     GREEN-OK    (probe_m2.py)
memory_per_session     RED-OK     GREEN-OK    (probe_m3.py)
crash_recovery         RED-OK     GREEN-OK    (probe_m4.py)
aep_scale_events       RED-OK     GREEN-OK    (probe_aep.py)
aep_migration          RED-OK     GREEN-OK    (probe_aep.py)
aep_oom                RED-OK     GREEN-OK    (probe_aep.py)
aep_split_brain        RED-OK     GREEN-OK    (probe_aep.py)
AEP-1                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-2                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-3                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-4                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-5                  RED-OK     GREEN-OK    (probe_aep.py)
semantic_alignment     RED-OK     GREEN-OK    (probe_sem.py)
honesty                RED-OK     GREEN-OK    (probe_sem.py)
```

| 键分组 | 键数 | live 证据 | 说明 |
|---|---|---|---|
| 四直接指标 | 4 | 有（本轮 12 份结果） | `A_main_kernel` / `throughput_queue` / `memory_per_session` / `crash_recovery` |
| M1 附加 | 1 | 有（fixed/adaptive 样本级求值） | `M1_additional` |
| AEP 轴 | 4 | **无** | `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain` 本次未跑 |
| AEP 不变量 | 5 | **无** | `AEP-1`…`AEP-5` 本次未跑 |
| 语义 / 诚实性 | 2 | **无** | `semantic_alignment` / `honesty` 无导出证据（fake provider，见 §6-①） |

> 结论口径：16/16 的**仪器非恒真性**成立（合成夹具两跑）；但其中 **11 键本轮无 live 证据**，不得据此把未跑的轴当已验证。

---

## 5. AEP 子项（FC-27）与 `secondary_aep`

| 子项 | 状态 | 依据 |
|---|---|---|
| `scale_events` | `[UNMEASURED]` | `run_0` 下匹配 `aep`/`scale_events` 的文件数 = 0 |
| `migration`（迁移正确性） | `[UNMEASURED]` | 同上 |
| `oom`（OOM 护栏） | `[UNMEASURED]` | 同上 |
| `split_brain`（同 session 双 active） | `[UNMEASURED]` | 同上 |

**AEP 轴证据缺失，`secondary_aep` manifest 无法派生**（其阈值的输入观测本次全部缺席）。因此 AEP 轴本次不进入任何数值比较；`fixed`/`adaptive` 两子跑只在 M1–M4 上产生差异证据。

---

## 6. 诚实标注（必须随表传播）

1. **fake provider ⇒ 语义不可比**：本轮 provider 为 deterministic fake（`arms/fake_openai_server.py`），非真实模型语义。语义对齐 / 诚实性两键在 `run_0` 下**无任何导出证据**，故 `E0-SEM` 应为 `BLOCKED`（语义不可比），不得当作通过或失败。
2. **基线 = 当前 dev 核（dirty=39），非上游 clean**：`threshold_manifest.json#/baseline_dirty`（`dirty_diff_sha256=0a6baf4d…04ba`）与 `prereg` 一致；结论的外推边界受此限制。
3. **M3 基线为负**：N1 −40.2148 / N10 −3.7840 / N50 −0.6506 / N100 −1.2421 MB/session。opencode 会话主要落 SQLite，RSS 边际为噪声主导；门限按 `max(0, base[N]) + max(3σ/N, 1MB)` 落成（负基线不产生负门限）。
4. **M4 处理臂 `affected_ratio=1.0` 疑夹具区分力不足 → `[fixture_limited]`**：三臂均为 1.0；fixed 的 4 条种子在 `shard-1`/`shard-2` 各 2（`target.candidate_shards`），但 `affected_session_ids` 仅 2 条且 `final_states.executor_shard_id=shard-2`、`fencing_token=2`；adaptive 的 4 条种子全在 `shard-1` 被 kill，`final_states.executor_shard_id` 亦为 `shard-2`。现有证据**无法分辨**「受影响集合」是按目标分片计还是按重放置结果计，故标注 `[fixture_limited]`，不据此推断任何性质。
5. **M2 口径 = 稳态事件吞吐（"事件更多 = 更高"）**：处理臂单次 run 后静默（DB 494→500，+6 行 / 5.035 s），基线持续产出（769→830，+61 行 / 5.066 s）。故处理臂低值属**口径语义**（稳态窗口内还有没有事件在写），不是被测量缺陷；此处只登记口径，不判定。

---

## 7. 偏差登记

| # | 偏差 | 证据 |
|---|---|---|
| D-1 | **mirror `appended_at_ms` 偏置 ≤5 ms**：`appended_at_ms` = 轮询**观测到**的写入时点，不是核侧原始写入时间 | `arms/mirror.py` 文档（`DEFAULT_POLL_MS=5.0`，L19–21） |
| D-2 | **M1 `W_ms=200` 为两臂共同下限/共同口径** | `prereg/E0_prereg.json#/load/W_ms=200`；三份 M1 结果 `window_ms=200` |
| D-3 | **opencode 启动 RSS 峰值 ~1030 MB**，触发 F40 资源门；以 `rss_limit_mb=1536` + `approval_ref=f701-e0-baseline-opencode-boot-peak-1030MB` 例外获批 | `baseline/M1_baseline_rss_blocked/result.json`（`child_rss_mb_max=1030.484`，`rss_limit_mb=1024`，BLOCKED）；`M1_baseline/result.json`（`rss_limit_mb=1536`）；`M1_baseline/time_wall.json`、`M2_baseline_v2probe/summary.json`（approval_ref） |
| D-4 | M4 三臂 `affected_ratio` 同为 1.0，夹具区分力不足 | §6-④；`M4.{baseline,fixed,adaptive}.json` |
| D-5 | M2 处理臂低值属稳态口径语义 | §6-⑤；DB 行增长 61 vs 6 |

---

## 8. 证据不足 / 器械问题（只登记，不判定）

| # | 问题（事实） | 证据 | 影响面 |
|---|---|---|---|
| P-1 | **基线 p95 两处不一致**：`baseline/metrics.json` 记 `p95=626.8`、`samples_n=5`；`M1.baseline.json` 记 `p95=552.15`、`samples_n=40`、`samples_total=40`（仅 5 条明细落盘） | 两文件对照 | manifest 的 `noise_frac=0.179826` 由 626.8 派生；若改用 552.15，`noise_frac=max(CV 0.138547, 0.098862)=0.138547` → 替代 `m1_ratio≈0.861453`（**仅陈述替代算式，不重算门限、不改阈值**） |
| P-2 | 基线 M2 首跑 `FAIL nonzero_exit:4`：v1 边界缺陷，探针落 `UNDECIDABLE`（`instrument_selfcheck_not_established: db_growth_vs_counter_within_1pct`）；后由 `M2_baseline_v2probe` 复跑取代（`PASS`，`rss_limit 1536`，同 approval_ref） | `baseline/M2.baseline.v1_boundary_bug.json`、`baseline/M2_baseline/result.json`、`baseline/M2_baseline_v2probe/…/result.json` | 被消费的基线 M2 = v2probe（`samples_n=37`）；证据索引已按此映射 |
| P-3 | fixed M4 首跑 `FAIL nonzero_exit:2`：探针 `coordination_anchor_present` 自检 FAIL → 探针 `BLOCKED`（`samples_n=0`、`value=null`）；同臂 `M4_fixed_r2` 复跑 `PASS` | `treatment_fixed/M4_fixed/M4_fixed/result.json`、`…/stdout.log`、`M4_fixed_r2/…/result.json` | 被消费的 fixed M4 = r2；`M4.fixed.json` 与 r2 一致（kill pid 27272 / affected ids） |
| P-4 | `M4.fixed.json` 与 `M4.adaptive.json` 的 `source_fingerprint` 相同（`726f0799…`），但 kill pid（27272 vs 2868）与 affected 集合不同 | 两文件 | 指纹不足以区分两臂 M4 的 DB 内容；对账时不能只靠 fingerprint |
| P-5 | M4 `affected_session_ids` 的 `final_states.executor_shard_id=shard-2`，而 kill 对象为 `shard-1`（fixed/adaptive 均如此） | `M4.fixed.json`、`M4.adaptive.json#/evidence/target` | 「受影响集合」口径不明（目标分片会话 vs 重放置后集合）→ §6-④ `[fixture_limited]` |
| P-6 | M2 基线臂 metric JSON 内 `queue_bound=1000`，与 manifest `queue_bound=10` 不同；基线的 `m2_ratio=0.001`、`throughput_base_eps=1.0` 亦为基线臂自带口径 | `baseline/M2.baseline.json#/evidence/detail` | 基线臂与处理臂的门限字段口径不同；比较必须在 manifest 口径下进行 |
| P-7 | M2 采样数少于窗口理论值（5 s / 100 ms ≈ 50）：基线 37、处理臂 47 | 三份 M2 JSON `samples_n` | 采样密度不足时吞吐估计方差上升；未做修正 |
| P-8 | R4 明文为 `max(0,base)+max(3*sqrt(σ_N²+σ_0²)/N,1)`，但 N=1 应用值 `8.0767` ≈ `3σ/N`（`8.0767`），而 κ=√2 变体为 `11.4221` | `threshold_manifest.json#/derivation_rule/R4` 与 `#/metrics/memory_per_session/mem_threshold/1` | 派生式与实现值存在 √2 因子差异；**本次不动门限**，仅登记 |
| P-9 | M4 自检 `instance_not_shared_kernel` 的 `detail` 列出 `shared_pids=[3084,19804]` 却 `ok=true`（目标 pid 不在其中） | `M4.baseline.json`/`M4.fixed.json`/`M4.adaptive.json#/selfcheck` | 该自检的语义须按 detail 解读，不能只看项名 |
| P-10 | prereg 快照漂移：登记窗口内模组目录 `+2 files / +20463 bytes`（reconcile 相关文件） | `prereg/E0_prereg.json#/treatment/snapshot_drift` | 指纹以 TREAT 启动时现场校验值为准（S-23） |
| P-11 | `run_0` 下 AEP 与语义证据均为 0 个文件 | 本次扫描（`consistency_check.py` 第 11 组，`hits=0`） | AEP 四子项与语义两键 `[UNMEASURED]` |
| P-12 | `treatment_fixed/M4_fixed_r2` 与 `baseline/M1_baseline_rss_blocked`、`baseline/M2_baseline` 等目录并存，消费映射需人工指定（非自动取最新） | `evidence_index.json#/superseded_or_extra_runs` | 复算/取证时必须按 evidence_index 的映射，不可按目录名盲取 |

---

## 9. 复算入口（逐条命令）

```powershell
# 0) 目录
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon

# 1) 红先证：静态映射（16 键）+ 两跑制（合成夹具，非 live）
python metrics\redfirst.py --dry-run
python metrics\redfirst.py

# 2) 本目录一致性自检（读 12 份 JSON + 表 + 索引，逐项 PASS/FAIL，退出码 0/1）
python run_0\analysis\consistency_check.py

# 3) 单指标复算（探针侧 recompute，确定性、无网络）
python metrics\recompute.py --run run_0 --metric A_main_kernel --arm baseline
python metrics\recompute.py --run run_0 --metric throughput_queue --arm fixed
python metrics\recompute.py --run run_0 --metric memory_per_session --arm adaptive
python metrics\recompute.py --run run_0 --metric crash_recovery --arm adaptive
```

> 说明：`recompute.py` 只复算已落盘证据，不发起 live。本目录的两个机器表由只读输入生成：`four_metric_table.json`（四指标 × 三臂 × 原值/门限/比较串）、`evidence_index.json`（12 份 `result.json` + status + samples_n + `time_wall.json` 齐备性）。

---

## 10. 本次工作 wall

| 项 | 实测 |
|---|---|
| `consistency_check.py` | 0.900 s，204 项 PASS / 0 FAIL，退出码 0 |
| `redfirst.py`（两跑制） | 0.214 s，退出码 0 |
| `redfirst.py --dry-run` | 0.222 s，退出码 0 |
| 单次测试时限（§4.13/§4.16） | 均远低于 5 min；无超墙 |
| 证据写入 | 仅 `run_0/analysis/**`（5 个文件）；未改任何证据/门限/探针 |

---

## 11. 交接状态（三段交接）

- **工程过程**：读 manifest / baseline_reference / 12 份指标 JSON / 12 份适配器证据 → 建两张机器表 → 落一致性脚本并真跑 → 复跑 redfirst 两跑制与 dry-run → 写本稿。
- **交接状态**：分析草稿 `未闭合（待判定）`；四指标数值已对齐证据，AEP 四子项与语义两键 `[UNMEASURED]`；§8 的 P-1/P-3/P-4/P-5/P-8 需更高层判断是否影响可比性。
- **最终结果**：见 §2–§8；机读表与证据索引见同目录 `four_metric_table.json`、`evidence_index.json`；自检输出见 §10。
