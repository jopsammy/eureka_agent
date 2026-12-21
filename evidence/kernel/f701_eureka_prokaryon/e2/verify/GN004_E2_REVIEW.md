# GN-004 独立复审 · F701 · E2 基准（设计 + 预注册 + 实测 + 报告）

> **复审角色**：GN-004（独立审查，只读）。**未修改任何既有证据**；未重跑任何 DUT 用例；只做原文读取、机判复算与一次只读预注册自检（脚本自带上限 60s，实际 0.1s，内存内反事实，不落盘）。
> **复审立场**：不采信执行者摘要；以下每条结论均给出实体文件与可复算值。
> **边界**：本审查**不批准 V5**。V5 是否采纳 E2、采纳哪一部分，归人类三权。

---

## 1. 审查对象

| 项 | 内容 |
|---|---|
| 阶段 | F701 · E2（W1 fake / W2 real `deepseek-flash`；M1–M4 + AEP + SEM） |
| 对象 | 设计 `e2/E2_BENCHMARK_DESIGN.md`；预注册 `e2/prereg/E2_prereg.{json,md}` + `E2_prereg_selfcheck.py`；设计独立复核 `e2/verify/E2_INDEP_CHECK.md`；clean baseline `e2/clean_baseline/**`；manifest `e2/{threshold_manifest.json,baseline_reference.json}`；证据 `e2/baseline/**`、`e2/treatment/**`、`e2/sem_compare_r{1,2,3}.json`；统计/报告 `e2/stats/**`、`e2/report/**`；N 口径 `e2/N_SCOPE.md` |
| 结论等级 | **阻断 / BLOCKED**（作用域见 §7；`NOT_MET` 主结论与 W2:M1 证伪等仍可用） |

**六字段对照（§6 协议，顺序）**

| # | 字段 | 本文落点 |
|---|---|---|
| 1 | 审查对象 | §1 |
| 2 | 读取实体 | §2 |
| 3 | 核心证据 | §3（逐项）+ §4（HARD）+ §5（SOFT） |
| 4 | 结论等级 | §7（含作用域） |
| 5 | 未独立验证项 | §6 |
| 6 | 后续动作 | §7「V5 建议」+ §8 复算入口 |

---

## 2. 读取实体（独立读取清单）

**原文整读**

1. `e2/E2_BENCHMARK_DESIGN.md`（454 行，全文）
2. `e2/prereg/E2_prereg.json`（775 行，全文）+ `E2_prereg.md` + `E2_prereg_selfcheck.py`（全文，含 `MUTATIONS` 27 条）
3. `e2/verify/E2_INDEP_CHECK.md`（159 行，全文，含 5 轮复核）
4. `e2/clean_baseline/CLEAN_BASELINE.md`（226 行）+ `fingerprint.json`（153 行）+ `coordination_anchor_m4.txt`
5. `e2/threshold_manifest.json` + `baseline_reference.json` + `m4_coordination.md`
6. `e2/report/E2_REPORT.md`（301 行）+ `E2_GATES.md`（59 行）
7. `e2/N_SCOPE.md`
8. `e2/stats/e2_stats.json`（整读，含 `cells`/`gates`/`timing`/`holm`/`deviations`/`self_check`）+ `e2_ablation.json`（结构读）
9. `metrics/LOOP_README.md`（关键段）、`metrics/probe_m2_loop.py`（判据段）、`metrics/redfirst.py`（键清单）

**证据文件（逐个机读，非摘要）**

- `baseline/fake_M1_v2/{M1.baseline.json,arm_state.json,case_meta.json,case/**}`
- `baseline/real_M1_v2/{M1.baseline.json,arm_state.json,case_meta.json,case/**}`
- `baseline/fake_loop_v2_r{1,2,3}/M2LOOP.baseline.json`、`baseline/real_loop_v2_r{1,2,3}/M2LOOP.baseline.json`
- `baseline/fake_loop_r{1,2,3}/M2LOOP.baseline.json`（v1，用于确认 v2 重跑理由）
- `treatment/fake_loop_r{1,2,3}/M2LOOP.fixed.json`、`treatment/real_loop_r{1,2,3}/M2LOOP.fixed.json`
- `treatment/fake_M1/M1.fixed.json`、`treatment/real_M1/M1.fixed.json`
- `baseline/M3_a|M3_b/M3.baseline.json`、`baseline/M3.baseline.merged.json`、`treatment/fake_M3a|M3b/M3.fixed.json`
- `baseline/fake_M4_v2/{M4.baseline.json,m4_seed_sessions.json,m4_preflight.json,case_meta.json}`、`treatment/fake_M4/{M4.fixed.json,m4_seed_sessions.json}`
- `treatment/aep_fixed/{AEP.fixed.json,aep_scale_events.json}`、`treatment/aep_adaptive/{AEP.adaptive.json,aep_scale_events.json}`
- `sem_compare_r{1,2,3}.json`、`baseline|treatment/sem_r{1,2,3}/sem_dump.json`（经 stats 汇总核对）
- 各 `case/{result.json,time_wall.json,preflight.json,cmd.json,resources.json}`（M1/M3/M4/M2 抽样 4 组）

**独立运行（只读）**

- `E2_prereg_selfcheck.py` → `total=61 pass=61 fail=0`，`RESULT=PASS`
- `E2_prereg_selfcheck.py --negative-test` → `NEGATIVE: 27/27 RED-OK`，`RESULT=PASS`
- `Get-FileHash` npm pristine 二进制 → `bb731f31…f7ab1a`，`180714888` B，`mtime 2026-10-12T15:11:43`（与 `fingerprint.json`/`arm_state.json` 逐字一致）

---

## 3. 核心证据（逐项核查）

### 3.1 可证伪性（H1–H4）

| 项 | 判定 | 证据 / 判据 |
|---|---|---|
| H1–H4 方向 + 门槛规则 + falsifier + 边界 | **PASS** | 设计 §4：H1（ratio ≤ m1_ratio / 端点不可观测 / post_terminal>0）、H2（ratio < m2_ratio / queue 越界 / 面不可得）、H3（∃N 超限）、H4（比例更差 / fail-open / 恢复无界）。falsifier 均为单项可机判不等式或布尔 [HC-1][HC-2] |
| 效应量门槛先于数据 | **PASS（有保留）** | `prereg.thresholds="UNMEASURED"`；`threshold_source_plan` 只写规则；实测 manifest mtime `04:53:23.339` 晚于 baseline end `04:53:09.305`、早于最早 fixed 子臂 start `04:53:31.965`（`e2_stats.json#timing` + 文件 mtime）。派生规则 R1–R5 与 E1 同族 [HC-1] |
| 可证伪性已被行使 | **PASS** | W2:M1 `2032.5/485.0 = 4.1907 > 0.882049` → H1 在 W2 被证伪，报告如实记录（`E2_REPORT.md:26,38`）。这是本包**最强的诚实性正面证据** |
| **保留** | 见 SOFT-1/2 | 单一 primary manifest 混用两 workload；W1:M2 判据用错量（见 HARD-1） |

### 3.2 pre-registration 纪律

| 检查 | 判定 | 证据 |
|---|---|---|
| `spec §4.1` 15 字段 | **PASS** | 独立复跑 selfcheck `61/61`；`E2_INDEP_CHECK.md` C1 逐字段 15/15 [HC-1] |
| `thresholds="UNMEASURED"` 且无数字 | **PASS** | selfcheck `C25`；`*threshold*` 无数值（`numeric_threshold_hits=[]`） |
| `N_sweep=[1,10,20,50,100]` / `N_declared=100` | **PASS** | `E2_prereg.json:141-148`；selfcheck `C13/C14` |
| `mem_threshold.keys == N_sweep` | **PASS** | `threshold_manifest.json#metrics.memory_per_session.mem_threshold` keys = `{1,10,20,50,100}`；baseline 侧 `M3_a|M3_b` 合并齐 5 个 N |
| `red_first` 恰 16 键 | **PASS** | 逐键计数 16（9 指标 + `M1_additional` + `AEP-1..5` + `honesty`）；selfcheck `C42/C43` |
| 时序 `prereg.mtime < baseline.start` | **PASS** | `04:12:33.712 < 04:41:01.388`（`e2_stats.json#timing.W1`；文件 mtime 12:12:33 < 12:41:01） |
| manifest 时序 | **PASS** | `baseline.end 04:53:09.305 < manifest 04:53:23.339 < aep_fixed 04:53:31.965 < fixed 04:53:44.654` |
| **G1 是否在 verdict 中校验** | **未满足** | `g1_required_in_verdict=true`，但**不存在** `verdict.json`；`e2_stats.json`/报告由 `producer=E2-REPORT` 产出，pre-registered `verdict_owner=E2-VERDICT` 缺失（见 SOFT-4）[SC-3][EC-3] |
| 时序 G4/G5 | **当前不可判定** | `manifest_secondary_aep` 文件不存在 → `G4/G5=null`（`e2_stats.json#timing.notes` 如实标注） |

### 3.3 baseline 清洁性

| 项 | 判定 | 证据 |
|---|---|---|
| pristine 1.19.0（非 dirty dev 树） | **PASS（独立复核）** | 我独立 `Get-FileHash` 得 `bb731f31…f7ab1a` / `180714888` B / `2026-10-12T15:11:43`；`arm_state.json#binary_under_dev_tree=false`、`all_outside_dev_tree=true`、`dev_tree_dirty_lines=39` 仅 provenance [EC-3] |
| 同机 / 同 provider / 同负载 / 同窗口 | **PASS（有披露项）** | W1 fake、W2 real `deepseek-flash`；`W_ms=200` 两臂同值；每 block 独立隔离 XDG root。**但** W1 两臂 fake provider 标识不同（`f701-fake/fake-1` vs `legacy-loop`，报告 §8.8 已披露）= SOFT-10 |
| 顺序 blocked/随机 | **未证实** | 预注册要求 `run_e2/<block>/arm_order.json`（planned+realized）；实测**全树无 `arm_order.json`**，`e2/run_e2/` 不存在。实际顺序 = baseline→manifest→fixed→adaptive（串行，符合 manifest 时序，但"块内臂顺序随机"无法机判）= SOFT-7 |
| baseline 重跑（v1→v2） | **可接受** | `fake_loop_r2/r3` v1 `status=FAIL`、`events_total=0`（端口被泄漏实例占用，`CLEAN_BASELINE.md §9.1` 有根因与修复）；v2 为修复后重跑。**不是**看数选批 |

### 3.4 口径诚实

| 项 | 判定 | 证据 |
|---|---|---|
| 两 workload 分表、未拼接 | **PASS** | 报告 §1 分 W1/W2 两表；无单一合成倍数；`merge_across_workloads_allowed=false` |
| completion 统一是否落实 | **不成立** | 预注册 `per_session_cap=1`、`assert_completed_sessions_le_N=true`、`partition N==completed+aborted+failed+incomplete`；实测 `treatment/fake_loop_r1/M2LOOP.fixed.json` `completed_sessions=240 > n=20`，`treatment/real_loop_r1` `132 > 20`；`LOOP_README.md:72` 明说"closed-loop 下每轮一个新会话，故 = turn 数"。该硬断言**从未被实现或评估**（`probe_m2_loop.py` 无 `assert_*`；`metrics/redfirst.py` 无 m2/m4）→ **HARD-2** |
| M4 分母 / `total_sessions` 规则 | **PASS（结论正确）** | baseline `M4.baseline.json#value.total_sessions=2`（`m4_seed_sessions.by_shard` 仅 1 shard × 2）；treatment `total_sessions=4`（2 shard × 2）→ `2≠4`，报告判 `BLOCKED(seed_mismatch)`，未写成绿 [SC-3]。**但** baseline 未按预注册 `shards_m4=2` 执行（预检未拦）= SOFT-8 |
| AEP `undecidable` 如实 | **PASS** | `AEP.fixed/adaptive.json` 均 `status=UNDECIDABLE`、`reason=thrash_threshold_absent_manifest`；报告 8/9 PASS + 1 UNDECIDABLE，未写成绿 |
| **W1:M2 判据量** | **不成立** | 设计 §3.1/§3.3/H2 规定 W1:M2 = `effective_events_per_s`，`completed_sessions_per_s` "fake 下无产品意义 / 仅 W2 判"；`e2_stats.json` `cells[id=W1:M2].unit=completed_sessions_per_s` → **HARD-1** |
| 两臂 `completion` 观察实现 | 已披露（措辞误导） | `completion_rule` 字符串两臂逐字相同（复合串），但实际分支不同；报告 §3 标题写"统一 completion"、§8.7/D2 又写"规则两臂不同" —— 自相矛盾 |

### 3.5 统计

| 项 | 判定 | 证据 |
|---|---|---|
| bootstrap 10,000 / seed 20261111 / 分层 rep 块 | **PASS** | `e2_stats.py:34 RESAMPLES=10000`、`SEED=20261111`；M1 用 unpaired observation bootstrap（reps=1 已说明）；M2 用 `paired_rep_block_bootstrap`（n_blocks=3） |
| 效应量 ratio + Cliff's delta | **PASS** | 每个 cell 有 `ratio` 与 `cliffs_delta`（M1 25 对、M2 9 对） |
| n<6 不报 p | **PASS** | `test.method=not_reported`、`reason=paired reps=1(<6)`；M2 reps=3 亦不报 |
| Holm | **符合声明但空转** | `family_measured=6`、`eligible_p_count=0`、`applied=false`，原因写明；未过度声称显著性 |
| n=3 避免过度声称 | **PASS** | 报告 §5 明说"不声称统计显著性"；CI 用 3 个 rep 块，已披露 |
| N=50/100 未外推 | **PASS** | `N_SCOPE.md` 明写 `NOT_RUN` 且不推算比值；M3 N=50/100 有值但因 AEP 未 pass 不进闭合 |
| 样本下限 | **未满足（披露不足）** | manifest 自记 `samples_n=20 < samples_n_min=40`；real M1 `n=10`；`sample_floor_rule` "只许上调" 未执行、无 `BLOCKED`；报告仅以"小样本"带过 = SOFT-2 |
| **CI 口径** | 需注意 | M1 CI 用"披露子集 5 条"（`n_disclosed=5`, `n_total=20/10`），p50 用全量；报告 §5 已披露，但 CI 不代表全量 n |

### 3.6 红先证 / 器械自检

| 项 | 判定 | 证据 |
|---|---|---|
| 预注册判据可红 | **PASS（独立复跑）** | `--negative-test` 27/27 RED-OK；每个变异命中指定 check id |
| 指标判据 red-first | **部分缺失** | `red_first` 声明 16 键；实际实现仅 `probe_m1/m3/aep/sem`（`redfirst.py` 4 个 KeySpec）。`throughput_queue`、`crash_recovery` 在 prereg 标 `probe_status=to_extend`，**从未实现** → SOFT-6 |
| M3 器械自检 | **有缺陷** | 所有 M3 文件 `evidence.detail.mem_threshold = 1024.0`（plumbing reference scale），probe 自判 `judgement=met` 对 1024 MB 恒真；真实门限在 manifest（8.0864/1.3109/1.2298/1.1404/1.0）。报告重算正确（2.914≤8.0864 等），但**证据包内判据非真门** = SOFT-5 [EC-3] |
| BLOCKED/UNDECIDABLE 未写成绿 | **PASS** | M4=`BLOCKED(seed_mismatch)`、AEP=`UNDECIDABLE`、G4/G5=`UNDECIDABLE`、N=50/100=`NOT_RUN` 均在报告/GATES/stats 三处一致，未被填绿或写空 |
| 器械真实性（实例归属） | **PASS** | 各 case `selfcheck` 有 `instance_offset/instance_http_port/instance_not_shared_kernel`；M4 另有 `coordination_anchor_present`、`killed_pid_not_shared_kernel` |

### 3.7 宣称边界

| 禁止项 | 判定 | 证据 |
|---|---|---|
| 世界级 / 可替代旧核 / FULL 就绪 | **未出现** | §9 逐条列为"不可宣称"；GATES §4 同 |
| W1+W2 合成倍数 | **未出现** | 分表；§2.2 明令禁止 |
| fake 当语义 | **未出现** | `not_semantic_proxy` 口径保留；SEM 仅用 real |
| N=50/100 达标 | **未出现** | `NOT_RUN` + 不推算 |
| M3 改善 / M4 受影响减少 | **未出现** | M3 写明"不劣化"；M4 写明"等分母未成立，不可解释" |
| **W1:M2 175.5× 吞吐** | **数值口径错误** | 见 HARD-1；按设计的 W1 量应为 `effective_per_s`：baseline 24.2/24.2/24.4（mean 24.27）→ treat 144.0/154.2/123.0（mean 140.4）= **5.78×**（仍 ≥1.1，PASS 不变） |

---

## 4. HARD（阻断项）

### HARD-1 · W1:M2 判据量错配，headline 数值夸大 ~30×
- **判据**：`[HC-1][HC-2][EC-3]`
- **事实**：设计 §3.1 定义 W1:M2 为 `M2a/M2b`（`total_events_per_s` / `effective_events_per_s`）+ 队列；§3.3 明确 `completed_sessions_per_s` 在 W1 "fake 下无产品意义 / 仅 W2 判"；H2 写 "W1 = `effective_events_per_s`"。但 `e2/stats/e2_stats.json#cells[id=W1:M2].unit = "completed_sessions_per_s"`，报告 §1/§2/§5 与 `E2_GATES.md` 均以 `46.8/0.2667 = 175.5×` 判 PASS 并列入"允许结论"。
- **可复算**：`baseline/fake_loop_v2_r{1,2,3}` `effective_per_s = 24.2/24.2/24.4`；`treatment/fake_loop_r{1,2,3}` `effective_per_s = 144.0/154.2/123.0` → `140.4/24.27 = 5.78×`；`queue_depth_max` treat=17 ≤ 40。
- **影响**：M2(W1) 的**方向/PASS 不变**，但 headline 与"允许结论"里的 175.5× 是错误量；若进入技术报告将被直接引用为"175 倍吞吐"。
- **判定**：**阻断**（报告级事实错误，非风格差异）。

### HARD-2 · 预注册硬断言未实现/未评估，且被证据直接违反；"统一 completion"未落实
- **判据**：`[HC-1][SC-3][EC-3]`
- **事实**：`E2_prereg.json` `load.completion.per_session_cap=1`、`assert_completed_sessions_le_N=true`、`partition_rule = "N == completed + aborted + failed + incomplete"`；设计 §2.3 写"`completed_sessions ≤ N` 是硬断言"。
- **证据**：`treatment/fake_loop_r1/M2LOOP.fixed.json#value.completed_sessions=240`（`n=20`）；r2=257、r3=205；`treatment/real_loop_r{1,2,3}=132/122/128`（`n=20`）。`metrics/LOOP_README.md:72` 注明"closed-loop 下每轮一个新会话，故 = turn 数"——即预注册的 `N == completed+…` 与 `closed_loop=true` 自相矛盾。
- **未实现**：`probe_m2_loop.py` 无 `completed<=N` 断言（仅 `completed_sessions_gt_0`）；`red_first_e2_additions[completion_cap]` 无可执行 red/green；`e2_stats.py` 的 `self_check` 15 项也无此断言。报告 §3 仍以"统一 completion"表述，未披露该矛盾。
- **影响**：E2 三大必修项之一（O3 统一 completion）**未获证据支持**；M2 两数值建立在一个未被评估的计数口径上。该口径在 closed-loop 下可解释为"轮次吞吐"，但必须重述并重新挂预注册断言。
- **判定**：**阻断**（缺失强制结构 + 预定义闭合信号未执行）。

---

## 5. SOFT（观察项 / SOFT_BLOCK）

- **SOFT-1 `[SC-2][EC-3]` `workload_scoped_thresholds` 未实现**：`threshold_source_plan.assertions.workload_scoped_thresholds` 要求"W1 与 W2 各自一份 primary manifest"，实测只有**一份合并 manifest**：`A_main_kernel.baseline_p50_ms=551.5`（W1 fake）与 `throughput_queue.baseline_cps=[1.2,1.2,1.2]`（W2 real）并置；`m1_ratio=0.882049` 由 fake 派生却用于 W2:M1。不改变 W2:M1 的 FAIL 方向，但违反"两 workload 门不可互换"。
- **SOFT-2 `[HC-1]` 样本下限未执行**：`threshold_manifest.json` 自记 `samples_n=20 < samples_n_min=40`；real M1 `n=10`；预注册 `sample_floor_rule` 只许上调。无 `BLOCKED`、无 deviation 登记；报告仅"小样本"。
- **SOFT-3 `[SC-3]` G4/G5 未过门仍跑 adaptive 臂**：`manifest_secondary_aep` 缺失 → G4/G5 `null`；设计 §7.1 规定"违反 → `BLOCKED(manifest_timing)`，不得开跑对应处理臂"，但 `treatment/aep_adaptive/**` 已产出并被报告为 8/9 PASS（整体 AEP 仍 UNDECIDABLE）。已披露，未写成绿。
- **SOFT-4 `[SC-3]` 独立 verdict owner 缺失**：`e2_stats.json#producer=E2-REPORT`，报告即声明 `overall=NOT_MET`、`G-ROUND-GO=false`；预注册 `independence.verdict_owner=E2-VERDICT` + 排除断言未实现。E2-INDEP 只核了设计与预注册，未核结果。**本轮 GN-004 是首个结果级独立核对**，但不能替代预注册的 E2-VERDICT provenance。
- **SOFT-5 `[EC-3]` M3 证据内判据为占位值**：所有 M3 文件 `mem_threshold=1024.0`、`baseline_mem_mb_per_session=1024.0`（`plumbing-only reference scale`），probe 自判 `met` 对 1024MB 近恒真（D-T1）。报告对 manifest 门限重算正确（2.914≤8.0864 … 0.058≤1.0），结论成立，但证据包自身判据不能作为闭合信号。
- **SOFT-6 `[EC-3]` M2/M4 red-first 未实现**：prereg `red_first` 声明 `assert_throughput_queue_{red,green}_v2`、`assert_crash_recovery_{red,green}_v2`（`probe_status=to_extend`），`metrics/redfirst.py` 只有 m1/m3/aep/sem，脚本内无对应函数。预注册判据的 27/27 RED-OK 只覆盖**预注册文本**，不覆盖这两个指标判据。
- **SOFT-7 `[SC-2]` 随机化记录缺失**：`randomization.planned_vs_realized_recorded=true`，但全树无 `arm_order.json`；`evidence.root` 声明 `e2/run_e2`（不存在）。实际串行顺序可从 `case_meta.started_ms` 复算，但"块内臂顺序随机"不可机判。
- **SOFT-8 `[EC-2]` M4 预检未拦 baseline 分母**：预注册 `N_m4=4 / shards_m4=2 / seed_per_shard=2`，baseline 实际 1 shard × 2 = 2；treatment 2×2=4。报告已正确判 `BLOCKED(seed_mismatch)`，但该不等在**开跑 treatment 前**即应被 preflight 拦下（`BLOCKED` 前置）。
- **SOFT-9 `[HC-3]` treatment build fingerprint 未测**：`treatment.build_fingerprint=null`（`TO_BE_MEASURED_AT_PREFLIGHT`）；报告 D7 已披露；AEP 文件里的 `source_fingerprint` 不是预注册字段。
- **SOFT-10 `[EC-2]` W1 装置差异（已披露）**：baseline fake `f701-fake/fake-1` vs treatment `legacy-loop`（`case_meta.json`）；W1 比值含装置差异。
- **SOFT-11 `[EC-6/EC-7]` clean baseline 文档/证据数字不一致**：设计写"1 次 fake 验证，wall 6.714 s"；`fingerprint.json#verify` 为 `wall_s=5.585 / harness=6.277`，`stability` 另列 3 次 `m2loop` + M3 + M4；`CLEAN_BASELINE.md §6` 写 6.714。侧支线 provenance 口径不一致，不影响 A/B 结论。
- **SOFT-12 `[EC-3]` SEM 3/3 的强度**：六维中仅 `seq_gapless_equal=true`；`text/tool/terminal/event/text_normalized` 五维均 false，按 `registered_deviation` 消解。预注册允许此口径，但 headline "语义等价 3/3 pass" 应读作"无未登记偏离"，不是"语义等价"（报告 §4.3 已逐维披露）。
- **SOFT-13 `[EC-2]` 1536MB RSS 例外未落入运行证据**：`baseline/real_loop_v2_r1/case/resources.json#rss_limit_mb=1536`，而 `time_wall.json#approval.human_approved=false`、`approval_ref="e2-clean"`；`CLEAN_BASELINE.md §9.3` 另记 `--approval-ref E2-CLEAN-BASELINE-continuation:rss1536`。实测 `child_rss_mb_max=992.984 < 1024`，无实际越阈；但"抬门"未在运行证据中机读留痕。

---

## 6. 未独立验证项（不得伪装已证伪）

1. **W2:M1 2032.5 ms 的机制**：只证实"现象"（10 样本、1 rep、CI [3.99,4.35]），**未**独立证实"流式取消缺陷"等机制。报告 §8.1 亦声明机制未独立证。
2. **AEP-2 的"活跃会话存活率"**：`AEP.fixed/adaptive.json` 的 `drains.before/after` 中三会话均为 `state=idle`、`active_message_id=null`；无法确认有**活跃**会话被 drain，检查可能为空转。AEP 整体已 UNDECIDABLE，不影响 G-ROUND-GO。
3. **M3 的样本独立性**：`samples_n=120/80` 为 40 次采样 × N，但 RSS 采样是否自相关未检验；只核了对 manifest 门限的逐 N 比较。
4. **bootstrap CI 的逐值复算**：我核了脚本方法/seed/resamples 与 stats 输出的自洽，未重新执行 `e2_stats.py`（会覆写 stats 产物）；CI 边界未逐位复算。
5. **clean baseline 的"1 次 vs 6 次 fake 运行"**：`fingerprint.json` 的 `verify` 与 `stability` 段给出不同计数，无法从证据判定权威口径。
6. **`e2/run_e2/**` 的证据布局**：预注册声明该根目录，实测不存在；实际证据在 `e2/baseline|treatment`。文件级存在性已核，但"布局偏离"未在预注册登记。

---

## 7. 结论

**阻断（BLOCKED）**，作用域如下：

- **必须修正后才可作为技术报告 / 发布关键证据**：HARD-1（W1:M2 改用 `effective_events_per_s`，或明确改称"完成轮次/s"并给出 5.78× 的正确 headline）、HARD-2（要么实现并评估 `completed<=N`/四分类，要么把预注册改写为"attempts 口径"并补 `completion_cap` red-first；报告去掉"统一 completion"表述）。
- **可原样使用（附本审查 caveat）**：`overall=NOT_MET` / `G-ROUND-GO=false`；W2:M1 4.19× 劣化（H1 被证伪）；M4 `BLOCKED(seed_mismatch)`；AEP `UNDECIDABLE`；G4/G5 `UNDECIDABLE`；N=50/100 `NOT_RUN`；M3"不劣化"（按 manifest 重算）；SEM"无未登记偏离"（五维登记偏离）。
- **不得据此宣称**：任何「超越基线 / 世界级 / 可替代旧核 / FULL 就绪」；W1 与 W2 的合成倍数；M2 的 175.5×（W1）与 21.22×（W2）作为"完成会话/s"（前者是错量，后者是"完成轮次/s"或"新会话/s"，须重述）。

**V5 建议（供人类裁决，非本审查批准）**：E2 的**负面/边界结论**已具备可用性；**正向 M2 结论**在修正前不宜作为发布关键证据。若人力有限，最小修正路径 = 重算 W1:M2（用已有 `effective_per_s`，无需重跑）+ 重述 completion 口径与预注册断言 + 补 `verdict.json`（独立 owner）——这三项均不需要重跑 DUT。

---

## 8. 复算入口

```powershell
# 预注册结构（只读）
& D:\miniconda3\python.exe test_reports\f701_eureka_prokaryon\e2\prereg\E2_prereg_selfcheck.py
& D:\miniconda3\python.exe test_reports\f701_eureka_prokaryon\e2\prereg\E2_prereg_selfcheck.py --negative-test

# pristine 指纹（只读）
(Get-FileHash 'C:\Users\jopsa\AppData\Roaming\npm\node_global\node_modules\opencode-ai\bin\opencode.exe' -Algorithm SHA256).Hash

# W1:M2 正确量（effective events/s）
# baseline/fake_loop_v2_r{1,2,3}/M2LOOP.baseline.json#value.effective_per_s = 24.2/24.2/24.4
# treatment/fake_loop_r{1,2,3}/M2LOOP.fixed.json#value.effective_per_s = 144.0/154.2/123.0  -> 140.4/24.27 = 5.78x
```

> 本审查自身可被复核：上述文件 + 相同实体，应得到相同结论；不确定项已在 §6 显式标注，不得读作已证伪或已通过。
