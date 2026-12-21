# E0 预注册（procedure 版；阈值全 `UNMEASURED`）

> **身份**：F701 · `[P-A0-2] E0-PREREG` 工作包产出（人读版）。
> **机器可读正本** = `E0_prereg.json`（本文件逐字段解释，不引入 JSON 之外的新判据）。
> **性质**：预注册 = **程序**（procedure），**不是**阈值。任何数值阈值一律留 `UNMEASURED`，由基线/对照臂完成后的独立 `threshold_manifest` 步骤派生（`spec.md §4.1/§4.2`、`checklist.md §4.1/§4.2`）。
> **时序**：本文件落盘时**未启动任何实例、未跑任何实验、未回填任何阈值**。
> **生成时间**：2026-11-10T15:36:09+08:00。

---

## 一、字段逐条说明（15 字段 + `m4`）

| # | 字段 | 本包取值 | 判据 / 依据 |
|---|---|---|---|
| 1 | `exp_id` / `round` | `"E0"` / `0` | `checklist §4.1` 首条 |
| 2 | `hypothesis` | 单句：AEP 执行面（弹性分片池 + 单一执行契约下的 fencing）+ durable 终态事实（终态恰好一次、无 post-terminal 执行事件）→ `A_main_kernel` p50 与 `throughput_queue` 吞吐**均超越** opencode 原型；`memory_per_session` / `crash_recovery` **不劣化** | 可证伪：两条方向性指标（M1/M2 超越）可被单一反向观测推翻；两条非劣化指标（M3/M4）同理 |
| 3 | `baseline` | opencode 原型 git 指纹（见 §二） | `commit_or_tree_fingerprint` 非空；S-23 现场校验用 |
| 4 | `treatment` | A0 构建指纹（聚合 sha256，见 §三）+ 两变体 `fixed`（对照，先跑）/ `adaptive`（主臂，后跑） | `variants` 集合恰为 `{fixed, adaptive}` |
| 5 | `load` | `N_sweep=[1,10,50,100]`、`N_declared=100`、`W_ms=200`、事件速率（4 eps/session，注入器 steering）、注入脚本、时长、样本量 | `N_declared == max(N_sweep)`；`W_ms` 正整数；两臂同值 |
| 6 | `metrics` | 9 项：`A_main_kernel` / `throughput_queue` / `memory_per_session` / `crash_recovery` + 4 个 AEP 子指标 + `semantic_alignment` | `len == 9` 且 ⊇ 必需集 |
| 6b | `m4` | `baseline_object="unique_opencode_executor"`；`treatment_object="one_of_n_aep_shards"` | `checklist §4.1` 断言（M4 两臂注入对象写死） |
| 7 | `thresholds` | **字面字符串 `"UNMEASURED"`**（无任何数字） | 反例：数字 / `derived_from` → 判「时序回填」→ `BLOCKED` |
| 7b | `threshold_source_plan` | `primary` 从 baseline 派生（4 指标）；`secondary_aep` 从 `treatment_fixed` 派生（4 个 AEP 子指标）；只写**派生公式族**与**时序门**，不写具体值 | `checklist §4.1`；`spec §4.2` |
| 8 | `samples` | `n_min=40`、`n_min_design=40`（`metrics_contract@0 §三`）、p50/p95/噪声底/漂移口径 | `n_min ≥ n_min_design` |
| 9 | `time_wall` | `{"case":120,"whole":300,"step":30,"stall":30}`；`approved_overrun=null`（同级顶层字段，避免污染与 `checklist` 的等值断言） | 超 5min 须该轮授权引用 |
| 10 | `evidence` | `root="test_reports/f701_eureka_prokaryon/run_0"` + 九件证据契约 + 唯一入口适配器 | `spec §4.1` #10；`F40` |
| 11 | `red_first` | **16 键**，逐键 RED（期望 `AssertionError`）+ GREEN + 脚本/函数指针（取自 A0-METER 实际映射） | `checklist §5.1` 13 行 ↔ 16 键 1:1 |
| 12 | `go_no_go` | `G-ROUND-GO = verdict met（仅 M1–M4）∧ 语义门 ∧ AEP 门`；`preset_constants=[]`；引用 `threshold_manifest` 而非常量 | `checklist §4.3` / `tasks §十二` |
| 13 | `stop_conditions` | `stall` / `resource` / `redline` / `no_progress` / `aep_anomaly` 五类 | `spec §3.3/§3.4`；`AGENTS §4.13/§4.16` |
| 14 | `independence` | `implementers=[A0-EXEC,A0-HOT,A0-READ,A0-COMPAT]`、`analysis_owner=E0-ANALYSIS`、`gm_lead=A0-METER`、`verdict_owner=E0-VERDICT`；`verdict_owner ∉ {implementers ∪ {analysis_owner, gm_lead}}`；另附 `task_id_binding` | `checklist §4.1`；N3-2 |
| 15 | `non_goals` | 不证明渲染层/跨层、不证明 8GB/100 concurrent、不证明 >100 会话的 AEP 扩展性、不证明 process-per-agent、不把 `secondary_aep` 当 GN 证据 | 防越界宣称 |

**关于「15 字段」与 `m4`**：`spec §4.1` #6 要求把 M4 两臂注入对象写进 `metrics` 段；`checklist §4.1` 的机判断言取 `prereg.m4.*`。故本文件把 15 字段原样落在顶层，另设顶层 `m4` 对象承载机判字段——**不改 15 字段语义，只满足机判路径**。

**关于 `approved_overrun`**：`checklist §4.1` 的断言是 `prereg.time_wall == {case,whole,step,stall} or approved_overrun`。若把 `approved_overrun` 塞进 `time_wall`，等值断言即失败，故置于顶层（`null` = 本轮无超墙授权）。

---

## 二、baseline 指纹：实际采集（只读）

### 2.1 实际命令原文

```powershell
git -C "D:\eureka_agent\opencode" rev-parse HEAD
git -C "D:\eureka_agent\opencode" rev-parse "HEAD^{tree}"
git -C "D:\eureka_agent\opencode" rev-parse --abbrev-ref HEAD
git -C "D:\eureka_agent\opencode" status --porcelain
git -C "D:\eureka_agent\opencode" log -1 --format="%H %cI %s"
git -C "D:\eureka_agent\opencode" diff HEAD --binary   # → sha256（见下表）
```

采集均为**只读**：未执行 `git add` / `git commit` / `git checkout` / `git stash`，未改动 `opencode/` 任何文件。

### 2.2 实际输出

```text
HEAD            = 1882c33827cf0ce5c948b69ab5a87ed8f6790cf8
HEAD^{tree}     = 4e9b0d2feae9a1edcd34b94aae7c5192695cf034
branch          = dev
HEAD 提交       = 1882c33827cf0ce5c948b69ab5a87ed8f6790cf8 2026-08-02T02:31:20-04:00 fix gemini reasoning tokens not counted
status --porcelain = 39 行（34 modified + 5 untracked）→ dirty = true
diff HEAD --binary = 2038427 字节
sha256(diff HEAD --binary) = 0a6baf4d7f8845715e96fa19215eccd6ea2ef19a916afb2fc47b3c37360c04ba
```

`status --porcelain` 原始行（39）：

```text
 M bun.lock
 M packages/core/src/background-job.ts
 M packages/core/src/ripgrep.ts
 M packages/core/src/tool/edit.ts
 M packages/core/src/tool/grep.ts
 M packages/core/src/tool/write.ts
 M packages/core/test/background-job.test.ts
 M packages/core/test/ripgrep.test.ts
 M packages/opencode/package.json
 M packages/opencode/src/agent/agent.ts
 M packages/opencode/src/agent/subagent-permissions.ts
 M packages/opencode/src/background/job.ts
 M packages/opencode/src/config/config.ts
 M packages/opencode/src/provider/provider.ts
 M packages/opencode/src/server/routes/instance/httpapi/groups/config.ts
 M packages/opencode/src/server/routes/instance/httpapi/groups/session.ts
 M packages/opencode/src/server/routes/instance/httpapi/handlers/config.ts
 M packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts
 M packages/opencode/src/session/processor.ts
 M packages/opencode/src/session/prompt.ts
 M packages/opencode/src/session/run-state.ts
 M packages/opencode/src/session/session.ts
 M packages/opencode/src/tool/edit.ts
 M packages/opencode/src/tool/task.ts
 M packages/opencode/test/fake/provider.ts
 M packages/opencode/test/fixture/config.ts
 M packages/opencode/test/server/httpapi-config.test.ts
 M packages/opencode/test/server/httpapi-exercise/index.ts
 M packages/opencode/test/server/httpapi-session.test.ts
 M packages/opencode/test/server/session-actions.test.ts
 M packages/opencode/test/session/processor-effect.test.ts
 M packages/opencode/test/session/prompt.test.ts
 M packages/opencode/test/tool/task.test.ts
?? dist_backup_20260925/
?? packages/core/test/tool-grep.test.ts
?? packages/opencode/dist_prev_20261105_w1k2/
?? packages/opencode/test/schema/
?? packages/opencode/test/session/cancel-background-jobs.test.ts
?? packages/schema/src/cancel-reason.ts
```

### 2.3 本包采用的取值

| 字段 | 值 |
|---|---|
| `baseline.commit_or_tree_fingerprint` | `4e9b0d2feae9a1edcd34b94aae7c5192695cf034`（= `HEAD^{tree}`；`fingerprint_kind = git_tree_sha`） |
| `baseline.head_commit` | `1882c33827cf0ce5c948b69ab5a87ed8f6790cf8` |
| `baseline.dirty` / `dirty_entries` | `true` / `39` |
| `baseline.dirty_diff_sha256` | `0a6baf4d7f8845715e96fa19215eccd6ea2ef19a916afb2fc47b3c37360c04ba` |

**诚实边界**：git tree sha **只覆盖 HEAD 提交内容**；被测量工作树另有 39 项未提交改动，tree sha **不唯一标识被测量源码**。故另记 tracked 改动的 `dirty_diff_sha256`。该缺陷的处置方式不由本包裁决（见 §六 U-1）。

---

## 三、treatment 构建指纹：实际计算

### 3.1 配方（冻结，`f701_treatment_agg_sha256@1`）

- 范围：`modules/模块i_EurekaProkaryon/**`（递归）。
- 包含：全部常规文件。
- 排除：任意路径段为 `__pycache__` 的目录、`*.pyc`、`*.pyo`（机器生成字节码，非源码；本次排除 0 个）。
- 行格式：`<posix_relpath>\t<size_bytes>\t<sha256>\n`（UTF-8，LF）。
- 排序：按 `posix_relpath` 的 unicode 码位序升序。
- 聚合：`sha256(rows 拼接字节流)`。
- 复算命令：`python test_reports/f701_eureka_prokaryon/prereg/E0_prereg_selfcheck.py --emit-fingerprints`

**实际输出（2026-11-10T15:36:09+08:00）**：

```text
build_fingerprint = fa5f2155f0b2167aa52b04510e1b0ad3358d6dd3569b46b2704a5cee28a1896b
file_count        = 49
total_bytes       = 492247
excluded_pyc      = 0
```

### 3.2 快照漂移（实测，非推断）

本包执行期间模块树被兄弟包并发写入，两次采集不一致：

| 次 | 时间 | `build_fingerprint` | files | bytes |
|---|---|---|---|---|
| 首次 | 15:34:21 | `1772ba1a3887e0c5ed08378cbc99328609e4083cdb7bec60b3402ee1031417e3` | 47 | 471784 |
| 二次 | 15:36:09 | `fa5f2155f0b2167aa52b04510e1b0ad3358d6dd3569b46b2704a5cee28a1896b` | 49 | 492247 |

差异来源：`reconcile/` 目录（A0-COLD）于 15:34:59–15:35:33 写入 `README.md` / `COLD_NA_DECLARATION.md` / `cold_na_check.py`。

**处置口径**：`treatment.build_fingerprint` 记录的是**预注册时点快照**；权威值 = `TREAT` 启动时的现场校验值（S-23）。漂移**不构成**本预注册的格式缺陷，但 A0 冻结后必须重采集；未决处置见 §六 U-2。

### 3.3 两变体

| 变体 | 角色 | AEP 轴 | 顺序 |
|---|---|---|---|
| `fixed` | 对照臂 | 固定分片数、不扩缩 | 先跑（→ `secondary_aep` 阈值源，N3-3） |
| `adaptive` | 主臂 | 按水位扩缩 | 后跑 |

两变体**同一构建指纹**、同一夹具、同一探针、同一 `load`；唯一差异 = AEP 扩缩策略。

---

## 四、red_first：16 键 ↔ 13 行 ↔ A0-METER 实际映射

> 判据键命名空间 = `metrics` 9 项 ∪ {`M1_additional`, `AEP-1`…`AEP-5`, `honesty`} = 16 键。
> `AEP-1..5` 是**不变量键**，**不并入 `metrics`**（`checklist §5.1` 口径 S5-5）。
> 指针（`script` / `red_func` / `green_func`）**逐字取自** `test_reports/f701_eureka_prokaryon/metrics/probe_manifest.json`，已由 selfcheck 做 16/16 逐字比对。

| `red_first` 键 | 红表行 | 脚本 | `red_func` | `green_func` | RED 期望 |
|---|---|---|---|---|---|
| `A_main_kernel` | M1 共同端点 | `probe_m1.py` | `assert_a_main_kernel_red` | `assert_a_main_kernel_green` | `AssertionError`（断言「处理 ≥ 基线」） |
| `M1_additional` | M1 附加（处理臂） | `probe_m1.py` | `assert_m1_additional_red` | `assert_m1_additional_green` | `AssertionError`（断言「允许 0/2 次终态或允许 post-terminal」） |
| `throughput_queue` | M2 吞吐/队列（双面） | `probe_m2.py` | `assert_throughput_queue_red` | `assert_throughput_queue_green` | `AssertionError`（断言「处理 ≤ 基线」或「队列线性无界」） |
| `memory_per_session` | M3 内存（多 N 归约） | `probe_m3.py` | `assert_memory_per_session_red` | `assert_memory_per_session_green` | `AssertionError`（断言「∃N 处理 > 阈值」） |
| `crash_recovery` | M4（三分量） | `probe_m4.py` | `assert_crash_recovery_red` | `assert_crash_recovery_green` | `AssertionError`（断言「崩溃后仍报就绪」或「受影响比例更大」） |
| `aep_scale_events` | AEP 扩缩 | `probe_aep.py` | `assert_aep_scale_events_red` | `assert_aep_scale_events_green` | `AssertionError`（断言「扩缩无界 / 冷却窗 thrash」） |
| `aep_migration` | AEP-5 迁移幂等 | `probe_aep.py` | `assert_aep_migration_red` | `assert_aep_migration_green` | `AssertionError`（断言「重放两次结果不同」） |
| `aep_oom` | AEP-4 OOM | `probe_aep.py` | `assert_aep_oom_red` | `assert_aep_oom_green` | `AssertionError`（断言「允许 OOM / 超 max」） |
| `aep_split_brain` | AEP-3 split-brain | `probe_aep.py` | `assert_aep_split_brain_red` | `assert_aep_split_brain_green` | `AssertionError`（断言「旧 lease 仍可写」） |
| `semantic_alignment` | 语义等价 | `probe_sem.py` | `assert_semantic_alignment_red` | `assert_semantic_alignment_green` | `AssertionError`（断言「两臂语义不一致」） |
| `AEP-1` | AEP-1 一 session 一 executor | `probe_aep.py` | `assert_aep1_red` | `assert_aep1_green` | `AssertionError`（断言「允许两个 active executor」） |
| `AEP-2` | AEP-2 缩容不丢 | `probe_aep.py` | `assert_aep2_red` | `assert_aep2_green` | `AssertionError`（断言「缩容可丢 session」） |
| `AEP-3` | AEP-3 split-brain（与 `aep_split_brain` 同行） | `probe_aep.py` | `assert_aep3_red` | `assert_aep3_green` | `AssertionError`（断言「旧 lease 仍可写」） |
| `AEP-4` | AEP-4 OOM（与 `aep_oom` 同行） | `probe_aep.py` | `assert_aep4_red` | `assert_aep4_green` | `AssertionError`（断言「允许 OOM / 超 max」） |
| `AEP-5` | AEP-5 迁移幂等（与 `aep_migration` 同行） | `probe_aep.py` | `assert_aep5_red` | `assert_aep5_green` | `AssertionError`（断言「重放两次结果不同」） |
| `honesty` | 诚实性 | `probe_sem.py` | `assert_honesty_red` | `assert_honesty_green` | `AssertionError`（对「已知相反」的一对断「一致」） |

**两跑制**：RED（反事实断言，期望 `AssertionError`）+ GREEN（正向断言，期望通过）同时成立，方判「判据非恒真」（`checklist §5.1`）。本表只登记**期望与指针**；实际两跑由 A0-METER 的 `redfirst.py` 在对应阶段执行并落证据——**本包不跑**。

---

## 五、自检（真跑）

```text
python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\prereg\E0_prereg_selfcheck.py"
```

实际结果：`total=41 pass=41 fail=0`，`RESULT=PASS`，退出码 `0`（逐项输出见交付回执）。

脚本实现 `checklist §4.1` 的全部机判断言（15 字段齐 + 命名空间 + `thresholds` 字面值 + 无数字 + 时间墙等值 + 独立性集合断言 + 禁止字段扫描），另加：

1. `prereg_json_utf8_no_bom`（UTF-8、无 BOM）；
2. `red_first_pointer_consistency_with_probe_manifest`（16/16 与 A0-METER 映射逐字一致）；
3. `treatment_fingerprint_recipe_recomputable` / `treatment_fingerprint_snapshot_matches_tree`（配方可复算；漂移以 `STALE` 显式暴露，**不计 PASS**、也**不计 §4.1 缺陷**）；
4. `forbidden_fields_absent`（全树扫描 `derived_from` / `manifest` 键，命中即 FAIL）。

**关于 `STALE` 语义**：脚本只有两种计数——`PASS`/`FAIL` 对应 `checklist §4.1` 断言；`STALE` 是**非门禁观测**，打印可见、计入摘要 `STALE_ITEMS=`，绝不静默。本次运行无 `STALE`。

**时间墙**：脚本 ≤60s（`Watchdog` 线程 + 硬中止）；实际耗时约 3–6s；子进程（git）带 `creationflags=0x08000000` 无窗旗标。

---

## 六、未决问题（本包不自行裁决）

**U-1｜opencode 工作树 dirty，commit/tree 指纹不足以唯一标识被测量源码**
`opencode/` 处于 `dev` 分支，HEAD = `1882c33…`，但工作树有 39 项未提交改动（34 modified + 5 untracked）。`spec §4.1` #3 允许「commit/tree 指纹」，但 tree sha 不覆盖这些改动，而 S-23 现场校验只比对该指纹 → **可能校验通过却测量了不同源码**。已另记 `dirty_diff_sha256`。请裁决：①先冻结工作树（只读副本 / commit 到专用分支）再采集，②改用「tree sha + dirty_diff_sha256」双值作主指纹，③其他。

**U-2｜treatment 构建指纹是移动靶（A0 仍在落码）**
实测同一预注册窗口内 `build_fingerprint` 从 `1772ba1a…`(47 files) 变到 `fa5f2155…`(49 files)，因 A0-COLD 并发写入 `reconcile/`。若在 A0 冻结前采集，S-23 在 `TREAT` 启动时必然 `BLOCKED(fingerprint_mismatch)`；而 `spec §4.4` 又规定预注册缺陷须「停该轮 → 新 `exp_id` 重注册」。请裁决：①本预注册保留为 procedure 快照，A0 冻结后**只更新 `treatment.build_fingerprint`**（不涉阈值、不破坏「先注册后跑」），②照 §4.4 走新 `exp_id`，③其他。

**U-3｜`threshold_source_plan` 的粒度**
本包只写派生公式族（`f(实测分布, noise_floor_sigma, samples_n, 置信口径)`）与时序门，未写函数形（如是否取 p95 上界 / 是否用相对比 / 是否加固定 margin）。请确认「公式族」粒度是否足够，还是需要在 A0-METER 给出 `noise_floor_sigma` 实测口径后补一层函数形（仍不含具体值）。

**U-4｜`n_min` 与「每 N 40 样本」的口径**
`n_min_design = 40` 表示「每指标每臂观测数」。M3 的观测单位是「每 `N` 40 次 RSS 采样」，`N_sweep` 有 4 个 N → 4×40 = 160 次采样；`samples.n_min = 40` 是否应理解为「每 N ≥ 40」而非「总共 40」，请确认（本包按「每指标每臂 ≥ 40」写，未展开为 160 的硬断言）。

**U-5｜`approved_overrun` 的落位**
按 `checklist §4.1` 的等值断言，`approved_overrun` 置于 `time_wall` 同级顶层。若下游工具要求它嵌在 `time_wall` 内，需改机判断言——本包不擅改判据。

---

## 七、诚实边界（本包**不**声称的）

- **未启动实例、未跑实验、未产生任何 M1–M4 / AEP / 语义实测值**；全部指标与阈值状态 = `UNMEASURED`。
- 本文件**不**构成 `threshold_manifest`，不派生任何阈值；`derived_from` 与 manifest 字段**不在本文件出现**（机判扫描通过）。
- 本包**不**证明渲染层 / 跨层端到端目标，**不**证明 8GB 承载 100 concurrent，**不**证明 AEP 在 >100 会话的扩展性，**不**证明 process-per-agent 隔离层收益。
- `secondary_aep`（AEP 轴）**不 gate GN**；GN 指标裁决只用 M1–M4。
- `task_id_binding` 中 `A0-READ` / `A0-COLD` / `E0-ANALYSIS` / `E0-VERDICT` 标 `PENDING_BACKFILL`，由**拉起方**回填；本包不猜测、不自证。
