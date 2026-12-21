# WP-02 · L3 正式证据结果（F40 唯一入口）

> 执行者：L3 探针叶（GL-A 委派）。执行日：2026-11-14（本机）。
> 入口：`test_reports/_harness/test_entry_adapter.py`（F40）。**未直跑探针产生证据**。
> 前置：L1（批提交只计 journal append / 关 WAL auto-checkpoint / `put_node` INSERT-first）、
> L2（reverse 256KB 分段 + 清单 `paths` ≤256 + `paths_count/paths_digest`）已落地（GL-A 复核）。
> **本文件不宣称 WP-02 闭合**：闭合归 GL-A 整合 + L4 独立核验 + GN-004 + 人类 `[V]`。

---

## 1. 轮次汇总（run_id / counts / wall / exit_code）

| 轮 | run_id | counts | wall_actual_total | 适配器 exit_code | 备注 |
|---|---|---|---|---|---|
| A | `20261113T171121Z_12700` | PASS 4 / **FAIL 1** / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0 | **83.762s** | **1** | 5 case 串行；`--approved-overrun --approval-ref GL_A_WP02_L3_roundA_20261114_whole300` |
| A2 | `20261113T172244Z_28244` | PASS 1 / FAIL 0 | 35.797s | 0 | **补测：Δ100 双口径**（`probe_delta_persistence.py`，测量完整、器械自检成立；P/F 数值非本口径改判） |
| B1 | `20261113T171309Z_14868` | PASS 1 / FAIL 0 | 4.25s | 0 | `probe_legacy_red.py --part 204` |
| B2 | `20261113T171319Z_35448` | PASS 1 / FAIL 0 | 97.577s | 0 | `probe_legacy_red.py --part time` |

证据目录：

- `evidence/runs/20261114_wp02_A/`（A，5 case 子目录 + `summary.json` + `adapter.log`）
- `evidence/runs/20261114_wp02_A2/`（A2，Δ100 双口径）
- `evidence/runs/20261114_wp02_B1/`、`evidence/runs/20261114_wp02_B2/`
- `evidence/RAW_EXTRACT.json`（逐 case 适配器字段 + 探针 stdout 摘要原文）
- `evidence/RESULTS.json`（机读汇总：轮次/case/关键数值/判据）

### 1.1 preflight 拒绝记录（原样保留，不改写）

首次 A 轮**未带** `--approved-overrun`：`whole_timeout_s=300s > 120s ⇒ approval_required`，
`exit_code=2`、`counts={BLOCKED:5}`、`wall_actual_total=0.044s`、**未 spawn 任何子进程**。
该次证据原样复制保存在 `evidence/runs/20261114_wp02_A_preflight_blocked/`（不删除、不改写），
随后按审批参数重跑（上表 A）。审批引用只覆盖 whole 墙 300s；单 case 仍 ≤120s。

### 1.2 每 case 适配器六值 + 实测墙

| case | 状态 | wall_actual | exit | 说明 |
|---|---|---|---|---|
| `baseline_1e4` | PASS | 32.545s | 0 | `completed_exit_0` |
| `delta_100` | **FAIL** | 16.721s | 1 | `nonzero_exit:1`（探针判据未过，见 §3） |
| `reverse_segment_1e4` | PASS | 27.101s | 0 | `completed_exit_0` |
| `crash_green` | PASS | 3.639s | 0 | `completed_exit_0` |
| `crash_red` | PASS | 3.671s | 0 | `completed_exit_0`（= RED_ESTABLISHED，**非产品绿**） |
| `delta_persistence_and_full` | PASS | 35.782s | 0 | 测量完整 + 器械自检成立（P/F 数值原样落 JSON，**不在探针内改判维度**） |
| `legacy_red_204` | PASS | 4.236s | 0 | = `RED_ESTABLISHED`（**非产品绿**） |
| `legacy_red_time` | PASS | 97.562s | 0 | = `RED_ESTABLISHED`（**非产品绿**） |

> **A 轮不是全绿**：4 PASS + 1 FAIL。不得写「A 绿」。

---

## 2. A 轮五判据实测值

| # | 判据 | 门槛 | 实测 | 结论 |
|---|---|---|---|---|
| 1 | 1e4 baseline（durable sqlite，**单** checkpoint） | ≤30s | **13.1499s**（ingest 2.9016s + checkpoint 10.2484s） | ✅ 达标（余量 2.28×） |
| 2 | Δ100（100 change + **checkpoint**） | ≤50ms | **387.0162ms**（6 轮中位数；min 335.1692 / max 435.8543）；A2 同维度复核 **322.5397ms**（5 轮中位数） | ❌ **未达标**（见 §3；P 口径另测见 §3A） |
| 3 | 无 `CUI-E-204` | 0 次 | baseline / reverse 均 `no_204=true`；无异常 | ✅ |
| 4 | 读回 N/N（重开新 runtime） | 10000/10000 | journal 事件 **10000**、tree entries **10000**、reverse（sqlite 段清单）**10000**、reverse（公开 API）**10000**；`state=ready`、`last_seq=1`、`last_root` 与 ref 逐字一致、非静默重置 | ✅ |
| 5 | 崩溃恢复（真 kill → 新进程重开） | 已提交 0 丢失 / 非静默 FRESH | confirmed **1000**、journal 事件 **1000**、reverse **1000**、tree **1000**、`last_seq=1`、`integrity_check=ok` | ✅ |

### 2.1 baseline_1e4（case `baseline_1e4`）

- `elapsed_s=13.1499` / `ingest_s=2.9016` / `checkpoint_s=10.2484`
- journal：`rows=10012`、`by_kind={fs.written:10000, op.started:1, op.finished:1, reverse_delta:1, reverse_delta_segment:9}`、`max_stored_frame_bytes=360738`、`sum=10,907,495B`
- reverse：`segmented=true`、`segment_count=9`、`records_total=10000`、`max_segment_payload_bytes=261,945`、`digests_ok=true`、manifest `segment_count=9` / `total_records=10000`
- 重开：`state=ready`、`last_seq=1`、`last_root=67995bb4…26b7c1`（与 checkpoint ref 一致）、`tree_entries=10000`、`reverse_api=10000`
- 13 项 checks 全 true（`elapsed_le_30s`/`no_204`/`journal_events_eq_n`/`tree_entries_eq_n`/`reverse_records_eq_n`/`reverse_api_eq_n`/`frame_le_1mb`/`reopen_ready`/`reopen_seq_matches`/`reopen_root_matches`/`not_silently_reset`/`accepted_all`/`no_error`）
- 观察（非缺陷）：`manifest_status=partial`、`not_ready=true`、`ready_for_readers=false` —— `coverage="partial"` 的既有语义（PRE-F4）。

### 2.2 reverse_segment_1e4（case `reverse_segment_1e4`）

- 段数 **9**、各段 canonical payload 字节 `[261945, 261945, 261945, 261945, 261945, 261945, 261945, 261945, 145241]`（全部 ≤262144）
- `max_stored_frame_bytes`（落盘帧，含 `seq/prev_hash/paths/idempotency_key`）≤ 1MB
- 清单 ↔ 段帧逐项对账 `manifest_ok=true`；`manifest_total_records_matches=true`（10000）
- `iter_reverse_segments(root, seq)` → `iter_status=ok`、`iter_yields=9`（== 段数）
- 段 digest 篡改**红先证** `digest_red_probe=true`（改一字节 → digest 必不同，校验非恒真）
- 12 项 checks 全 true。

### 2.3 crash_green（case `crash_green`，n=1000）

- writer 真实 pid **35768**；`confirmed.json={confirmed:1000, seq:1, root:c80db6f8…69fa02, pid:35768, checkpointed:true}`
- kill：`exited=true`、`alive_after=false`、`returncode=1`（TerminateProcess）、`kill_wait_s=0.051`
- 新进程 verifier 读回：`state=ready`、`last_seq=1`、`last_root` 与 confirmed.root 逐字一致、`tree_entries=1000`、`reverse_api=1000`
- journal：`rows=1004`、`event_rows=1000`、`by_kind={fs.written:1000, op.started:1, op.finished:1, reverse_delta:1, reverse_delta_segment:1}`
- reverse：`records_total=1000`、`segmented=true`、`segment_count=1`、`digests_ok=true`、`max_stored_frame_bytes=302,685`
- `PRAGMA integrity_check = ok`
- K1–K10 全通过（`journal_events>=1000 且 <=1100`、`reverse==1000`、`last_seq>0`、root 匹配、非静默、tree==1000）

### 2.4 crash_red（case `crash_red`，消融臂）

- 模式 `CUI_DURABLE_MODE=legacy` + `--no-checkpoint`；`judgements={red_assertion_observed:true}`
- 读回快照：`state=ready`、`last_seq=0`、`last_root=null`、`tree_entries=null`、`reverse_api=0`、`integrity_check=ok`
- 意义：**无持久边界却声明 confirmed=1000** 时，K3/K5/K7 判据确实抛 `AssertionError` ⇒ 判据非恒真。

---

## 3. `delta_100` FAIL：原样记录 + 归因（未改写、未放宽）

**实测**：`measured_ms=387.0162`（中位数，basis=`median_of_repeats`），6 轮样本
`[383.5963, 335.1692, 342.8524, 387.0162, 403.0444, 435.8543]`；`min=335.1692`、`max=435.8543`。
分解：`ingest_only` 中位数 **33.3871ms**；`checkpoint_ms` 逐轮 `332.333 / 306.9996 / 314.8372 / 353.6291 / 363.9953 / 401.971`。
其它 checks 均 true：`processed==100`、`journal_event_delta==100`、`no_204`、`no_error`。
基线段 `baseline_s=12.8739`，`baseline_ref.seq=1`，Δ 轮 `checkpoint_seq=2..7`。

**判据口径冲突（须裁决，不得由本叶改写）**：

- 按冻结原文「Δ100（100 次 change **+ checkpoint**）≤50ms」⇒ **产品红**（387ms，6 轮稳定，非 flake）。
- 若原意为「Δ 受理/摄入 ≤50ms」⇒ **达标**（`ingest_only` 33.39ms）。
- 两个读数结论相反，且 50ms 门槛源自 `gap/wp2_persist/findings.md §4` 的 **StoragePort 级原型 3.06ms**
  （不含 tree/CAS/publish），与 full-runtime 的 checkpoint 路径不同口径。
- ⇒ 作为**口径裁决点**提交 GL-A / GN-004 / 人类；本叶只记录事实，**不**改成 ingest-only 判据、
  **不**放宽阈值、**不**把该 case 写成 PASS。

### 3.1 归因标定（非 F40 证据，仅用于归因；不作判据）

同一产品路径、同一语料、durable sqlite，baseline 1e4 后按 dirty 数 k 标定单次 checkpoint：

| k | ingest_ms | checkpoint_ms（3 轮） |
|---|---|---|
| 1 | 0.47 / 0.45 / 0.30 | **8.60 / 6.39 / 5.75** |
| 100 | 24.34 / 21.62 / 22.32 | **294.00 / 266.38 / 264.67** |
| 10000 | —（baseline） | **8,330**（0.83ms/路径） |

⇒ 固定成本仅 ≈6–9ms；成本随「**触达的不同 shard 数**」增长（k=1 ≈1 shard、k=100 ≈100 shard、
k=1e4 全 256 shard 但每 shard 只重建一次）。这与 §5 归因锚的产品代码机制一致。

---

## 3A. `delta_100` 双口径补测（A2，case `delta_persistence_and_full`）

**目的**：核对上游 `gap-plan.md §3` 的 Δ100 原始口径与冻结验收条文是否同一维度（本叶只补测，不改判）。

> **结论（原文照录，供主线程/GN-004 裁决）**：
> **Δ100 字面（F 口径）= 红（中位数 322.54ms > 50ms）；Δ100 storage 口径（P 口径）= 30.07ms（≤50ms）；
> 两者维度不同，裁决归主线程/GN-004，不由本叶改判。**

两口径在**同一临时库、同一 1e4 基线、同一 100 条 change 集合**上测量（各 5 轮取中位数）：

| 口径 | 组成 | 中位数 | min–max | 5 轮样本（ms） |
|---|---|---|---|---|
| **P（storage/persistence）** | 100 条 change `ingest`（buffered，`sync=False`）+ `rt.journal.fsync()` | **30.0732ms** | 29.416–43.034 | `[29.503, 29.416, 43.034, 30.8414, 30.0732]` |
| P 分解 | `p_ingest_ms` 中位数 **29.4151**（28.0599–42.3473）／`p_fsync_ms` 中位数 **0.6986**（0.6581–1.4132） | | | |
| **F（full runtime 字面）** | 100 条 change `ingest` + `rt.checkpoint()`（publish + tree/CAS + reverse + fsync） | **322.5397ms** | 304.7147–353.2597 | `[348.4232, 353.2597, 322.5397, 317.2819, 304.7147]` |
| F 分解 | `f_ingest_ms` 中位数 **24.4363**／`f_checkpoint_ms` 中位数 **297.5971**（280.8281–328.8234） | | | |

- 门槛事实（非 gate）：`threshold_facts={p_total_le_50ms:true, f_total_le_50ms:false}`；
  探针字段 `judgement_policy="record_only__do_not_rejudge_dimension"`。
- 维度说明（探针原文）：P = storage/persistence（不含 tree/CAS/checkpoint publish/reverse），
  对齐 `gap-plan §3` 的 DurableStore `apply_delta` 口径；F = full runtime 字面（含 publish/tree/CAS/reverse）。
  上游对照值：原型 DurableStore `apply_delta` ≈ **3.06ms**、CUI 实测 **1630.2ms**（同为 storage 级 100 次写）。
  ⇒ **本批 P 口径 30.07ms 与上游 3.06ms 差约 10×**（P 含真实 journal 帧化 + SHA-256 链 + WAL commit；
  原型 `apply_delta` 为裸 append 循环）——该差异的**可接受性/口径归属**同样不由本叶裁定。
- A2 器械自检（M1–M5 全 true）：
  M1 5+5 个子轮各 `accepted=100`、`dedup=0`；M2 每子轮 `journal_event_delta=100`；
  **M3 fsync 后 close → 重开新 runtime：`events_after_reopen=10500 == 期望 10500`、`state=ready`、
  `last_seq=1`（P 不产生 checkpoint）、`reverse_api=10000`、`tree_entries=10000`**；
  M4 F 相 checkpoint seq 严格 +1（1→2→3→4→5→6）；M5 `journal_rows=11027`、reverse>0、root 非空。
- 与 A 轮 `delta_100`（387.0162ms）的关系：同一 F 维度、同量级（差异来自 A 轮 6 轮连测 + 无中途重开），
  **不构成新判据、不改变 A 轮 FAIL 结论**。
- 噪声纪律：5 轮取中位数（不取 min/均值），门槛 50ms 为变更档 §4.1 冻结值；样本全量落盘可复算。

---

## 4. B1 / B2：RED 事实（`exit 0` = RED 集已建立，**不是产品绿**）

### 4.1 B1 `legacy_red_204`（memory 后端，N=4000）

- `status=RED_ESTABLISHED`；`checks={r204_established:true, reverse_not_persisted_on_204:true}`
- `r204_attempts[0]`：`n=4000`、`backend=memory`、`elapsed_s=3.494`、
  **`code=CUI-E-204`**、`error_repr="CuiError('journal frame exceeds max_frame_bytes')"`、
  `journal_reverse_frames_after_failure=0`
- 意义：legacy 单帧 reverse >1MB 时 204 **必然**出现（结构性，非概率）；且 204 后 reverse 从未落盘
  ⇒ 「读回 N/N」在同一失败源下必为 0/N。

### 4.2 B2 `legacy_red_time`（sqlite 后端，N=4000）

- `status=RED_ESTABLISHED`；`part_b.status=ok`
- `elapsed_s=96.843`（**>30s**，`r_time_established=true`）、`per_event_ms=24.211`
- `max_stored_frame_bytes=1,164,705`（**>1MB**，`r_frame_established=true`）
- `code=null`（**sqlite 路径未抛 204** —— 见 §6 诚实边界）、`event_rows=4000`
- reverse：`records_total=4000`、`segment_count=0`、`reverse_single_frame=true`（legacy 单帧）
- `delta100_ablation_est_ms=2421.07`（同路径 100 条 change 的耗时下界 ⇒ `r_delta_established=true`）

---

## 5. 红先证映射表 + 归因锚三件套

### 5.1 判据 → RED → GREEN

| 判据 | RED 证据（case / 字段） | GREEN 证据（case / 字段） |
|---|---|---|
| 1e4 baseline ≤30s | B2 `legacy_red_time` → `part_b.elapsed_s=96.843`、`checks.r_time_established=true` | A `baseline_1e4` → `elapsed_s=13.1499`、`checks.elapsed_le_30s=true` |
| Δ100 ≤50ms | B2 → `part_b.delta100_ablation_est_ms=2421.07`、`checks.r_delta_established=true`（下界外推） | A `delta_100` → `measured_ms=387.0162` ⇒ **该 GREEN 未成立（FAIL）**；A2 同维度复核 `f_total_ms` 中位数 322.5397ms（同向 FAIL）；**P 口径 30.0732ms 属另一维度，不构成本判据的 GREEN** |
| 无 `CUI-E-204` | B1 `legacy_red_204` → `r204_attempts[0].code=CUI-E-204`、`checks.r204_established=true` | A `baseline_1e4`/`reverse_segment_1e4` → `checks.no_204=true` |
| 读回 N/N | B1 → `journal_reverse_frames_after_failure=0`（204 后必 0/N） | A `baseline_1e4` → `journal_events_eq_n`/`tree_entries_eq_n`/`reverse_records_eq_n`/`reverse_api_eq_n` 全 true |
| 每帧 ≤1MB（契约 §3.3） | B2 → `part_b.max_stored_frame_bytes=1,164,705`、`checks.r_frame_established=true` | A `baseline_1e4` → `journal.max_stored_frame_bytes=360,738`、`checks.frame_le_1mb=true` |
| reverse 分段 + 清单 | B2 → `reverse_single_frame=true`（legacy 单帧）；`digest_red_probe=true`（篡改必红） | A `reverse_segment_1e4` → `segment_count=9`、`each_segment_le_segment_bytes`、`segment_digests_ok`、`manifest_entries_match_frames`、`iter_yields=9` |
| 崩溃恢复（真 kill） | A `crash_red` → `status=RED_ESTABLISHED`（`last_seq=0`、`reverse_api=0`、`tree_entries=null`） | A `crash_green` → K1–K10 + `machinery` M1–M5 |

### 5.2 归因锚三件套

**锚 1 — `delta_100` FAIL（Δ100 判据未过）**

- 缺陷栈（产品代码位置）：
  `cui/core/runtime.py:909 def checkpoint` → `:928 _checkpoint_locked` → `:965 self._publisher.publish(...)`
  → `cui/root/tree.py:776 def apply`：`:843-846` 按 shard 分组、`:859 _load_shard`、`:863 _update_hamt`、
  `:880 _write_shard`（每个被触达 shard 一次「载入 + 重建 + 写回」）。
- 日志行：`delta_100/stdout.log` → `rounds[].checkpoint_ms = 332.333/306.9996/314.8372/353.6291/363.9953/401.971`，
  `rounds[].ingest_ms = 51.2633/28.1696/28.0152/33.3871/39.0491/33.8833`。
- 状态快照：`baseline_ref.seq=1` → Δ 轮 `checkpoint_seq=2..7`；每轮 `journal_event_delta=100`、
  `processed=100`（证明 Δ 只处理 100、未重扫）；`measured_ingest_only_ms=33.3871`。
- 归因论证：Δ 的 ingest 仅 33ms，其余 ~354ms 全在**单次 checkpoint**；归因标定 k=1（1 shard）仅 5.75–8.60ms、
  k=100（≈100 shard）264.67–294.00ms ⇒ 成本由「被触达 shard 数 × shard 重建」主导，
  与 `tree.py:843-882` 的按 shard 重建机制一致；6 轮数值稳定，排除 D-T4（flake）与 D-T2（器械）。

**锚 2 — `CUI-E-204` RED（B1）**

- 缺陷栈：`cui/adapters/memory/storage.py:26 MAX_FRAME_BYTES=1_048_576`、`:30-33 encode_frame` 抛
  `CUI-E-204`；触发点 `cui/core/runtime.py:1120 _persist_reverse_delta`（legacy 单帧整批写）。
- 日志行：B1 `r204_attempts[0].error_repr = "CuiError('journal frame exceeds max_frame_bytes')"`、`elapsed_s=3.494`。
- 状态快照：失败后 `journal_reverse_frames_after_failure=0`，而 4000 条 ingest 已全部受理。

**锚 3 — legacy 单帧超限 + 时长（B2）**

- 缺陷栈：`cui/core/runtime.py:1120 _persist_reverse_delta`（legacy 分支单帧）；
  `cui/adapters/sqlite/storage.py:346 append_journal` 只做 `INSERT`（**无** 1MB 帧校验，见 §6）。
- 日志行：B2 `part_b.elapsed_s=96.843`、`per_event_ms=24.211`、`max_stored_frame_bytes=1_164_705`。
- 状态快照：`event_rows=4000`、`reverse_records=4000`、`segment_count=0`、`reverse_single_frame=true`。

---

## 6. 器械自检（观测动作确实发生）

| 自检项 | 证据 | 结论 |
|---|---|---|
| 真 kill：PID 一致 | `crash_green.kill.spawned_pid=35768` == `confirmed_json.pid=35768` | ✅ |
| 真 kill：进程已退出 | `kill.exited=true`、`kill.alive_after=false`（`pid_alive()` 返回 False）、`kill_wait_s=0.051` | ✅ |
| writer 观测动作 | `writer_log_has_confirmed_written=true`、`writer_log_has_tail_written=true`、`tail_observed=true`（M3/M4） | ✅ |
| 独立 verifier 观测 | `verifier.returncode=0`、`verifier_observed=true`、journal rows>0（M5） | ✅ |
| journal rows > 0 | baseline `rows=10012`；crash `rows=1004`；B2 `rows=4003` | ✅ |
| 段数 > 0 | baseline `segment_count=9`；crash `segment_count=1` | ✅ |
| checkpoint seq/root 非空 | `seq=1`、`root=67995bb4…26b7c1`（64 hex）；crash `c80db6f8…69fa02` 与 confirmed/reopen 逐字一致 | ✅ |
| digest 校验非恒真 | `digest_red_probe=true`（篡改一字节 ⇒ digest 不同） | ✅ |
| 红先证非恒真 | B1 结构化 204；B2 >30s / >1MB；crash_red 判据抛 `AssertionError` | ✅ |

`crash_green` / `crash_red` 的 `machinery` M1–M5 全 true（两臂均硬性要求，任一不成立即 `UNDECIDABLE`）。

---

## 7. 诚实边界（必须随证据一起流转）

1. **sqlite 适配器没有 1MB 帧校验**（`cui/adapters/sqlite/storage.py:346 append_journal` 仅 INSERT）。
   证据：B2 在 sqlite 写入 **1,164,705B** 单帧且**不抛** 204。⇒ 「无 204」判据在 sqlite 路径上的
   非恒真证据是 **R-FRAME**（落盘帧 >1MB），不是 204；204 的直接反事实只在 memory 后端成立。
2. **Δ100 的 RED 是下界外推**（legacy `per_event_ms × 100 = 2,421.07ms`），不是同 case 实测 Δ100；
   若需同口径实测，应另立 legacy Δ100 case（本批未新增，登记为残余）。
3. **崩溃恢复 K1 用 `journal_events ≥ n`（0 丢失）+ `≤ n+100`（无失控尾部）**，非字面 `== n`：
   契约 §3.2「未提交缓冲**可**丢」；持久边界的强判据是 `last_seq == confirmed.seq`（本批成立）。
4. 归因标定（§3.1）为本机一次性标定，**非 F40 证据**，不得作为判据或闭合依据。
5. `baseline_1e4` 的 `manifest_status=partial / not_ready=true` 属 `coverage="partial"` 既有语义
   （PRE-F4），本批不作缺陷。

---

## 8. 复算命令（原文）

```powershell
# 轮 A（5 case 串行；whole 300s 需 overrun 审批）
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_baseline_readback.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_delta.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_reverse_segment.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_crash_recovery.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_crash_recovery.py" `
  --script-arg --mode --script-arg red `
  --case-id baseline_1e4 --case-id delta_100 --case-id reverse_segment_1e4 `
  --case-id crash_green --case-id crash_red `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --approved-overrun --approval-ref "<本轮审批引用>" `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/<新目录>"

# 轮 A2（Δ100 双口径；单 case）
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_delta_persistence.py" `
  --case-id delta_persistence_and_full `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --approved-overrun --approval-ref "<本轮审批引用>" `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/<新目录_A2>"

# 轮 B1 / B2（各自独立 case 与独立证据目录）
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_legacy_red.py" `
  --script-arg --part --script-arg 204 --case-id legacy_red_204 `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --approved-overrun --approval-ref "<本轮审批引用>" --cwd "D:\eureka_agent" `
  --evidence-dir "<...>/evidence/runs/<新目录_B1>"

python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_legacy_red.py" `
  --script-arg --part --script-arg time --case-id legacy_red_time `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --approved-overrun --approval-ref "<本轮审批引用>" --cwd "D:\eureka_agent" `
  --evidence-dir "<...>/evidence/runs/<新目录_B2>"
```

机读汇总：`evidence/RESULTS.json`；逐 case 原文：`evidence/RAW_EXTRACT.json`。

---

## 9. 未闭合项与去向

| # | 项 | 状态 | 去向 |
|---|---|---|---|
| R-1 | `delta_100`（Δ100 ≤50ms）FAIL | **未闭合（产品红，字面口径）** | GL-A 整合时按 §3 口径裁决点提交 GN-004/人类；不得本叶改写 |
| R-2 | Δ100 口径歧义（含 checkpoint vs 仅 ingest） | 未决；**已补双口径实测**：F=322.5397ms（红）／P=30.0732ms（≤50ms），见 §3A | 主线程/GN-004 裁决维度；若改口径须回变更档 §4.1 走文档 |
| R-3 | sqlite 无 1MB 帧守卫 | 事实登记 | L1/GL-A 决定是否补守卫（本批探针不改产品） |
| R-4 | Δ100 的 legacy 同口径实测 | 残余 | 后续批（本批只有下界外推） |
| R-5 | 独立核验 / GN-004 / 人类 `[V]` | 未开始 | GL-A → L4 → GN-004 → 人类 |

> **本文件不构成 WP-02 闭合声明**。真值以各 case 的 `result.json` / `stdout.log` 原文为准；
> 本文件只做汇总与归因，任何数值不得据本文改写原文证据。
