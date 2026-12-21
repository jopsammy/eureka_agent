# WP-09 · L3 探针与证据运行手册（RUNBOOK）

> 组：GL-A / WP-09（Δ100 端到端 tree/checkpoint 优化）。叶：L3 探针与证据。
> 输入：`GROUP_CONTRACT.md` §1/§3/§4；变更档 `20261113_模块14_WP09_Delta100优化.md`。
> **纪律**：任何正式执行 / 复跑 / 取证**必须**经 `test_reports/_harness/test_entry_adapter.py`
> （AGENTS §4.13 F40）。探针自身 stdout 只是 case 输出；六值状态由适配器判定。
> **本叶只交付探针 + 本手册，不产出 PASS、不宣称闭合。**

---

## 0. 边界与前置

- 写面：仅 `landing/GL_A/WP09/probes/**` 与 `landing/GL_A/WP09/leaves/L3/**`；运行时只写
  `tempfile.mkdtemp(prefix="f37_wp09_l3_*")` 独立临时目录（`finally` 清理）。
- 不碰：产品代码、`cui/api.py`、`public/**`、HTM1、`.trae/**`、`tests/**`、`current-note.md`、
  共享核/桥、人类 Cherry。测试文件**只读**（f38 断言在探针内，不改测试）。
- 每个 case：`case ≤120s`、`whole ≤300s`、`step/stall 30s`、本进程 `RSS<1GB`、`avail≥6144MB`；
  重性能 case **串行**（`--parallel 1`）。
- 所有子进程：`CREATE_NO_WINDOW`（`common.spawn_no_window`），stdout/stderr 一律重定向文件（禁 `PIPE`）。

---

## 1. 文件清单

| 文件 | 作用 | 退出码语义 |
|---|---|---|
| `common.py` | 复制自 WP-02 公共层 + WP-09 tree flag 辅助（`set_tree_env` / `load_tree` / `tree_mode_from_argv`）+ §3.4 vector flag 辅助（`set_vector_env` / `vector_env_view` / `vector_mode_from_argv`；`load_tree` 暴露 `ShardVector` 与两个格式版本常量，缺失用 `getattr` 降级）；事件/计时/墙/心跳/RSS/sqlite 直查 | — |
| `wp09_delta_f.py` | **F**：1e4 基线 + Δ100（100 change，无 before + 单 checkpoint）×6 轮，中位数；`--mode compact` = GREEN 判据，`--mode legacy` = 消融 RED | `0`=GREEN 或 RED 已建立；`1`=红/墙/消融不成立/器械不成立 |
| `wp09_tree_contract.py` | tree 契约：build 排序无关 / apply==build / verify / proof（含 shallow leaf、篡改必红）/ GC 误删与 `CUI-E-226` / legacy→compact 读取+更新 / compact→legacy 只读 | `0`=父聚合全绿；`1`=红/墙 |
| `wp09_f38_regression.py` | f38 回归：子进程 pytest 四文件，断言 `103 passed` + `37 subtests passed` + `exit=0`；≤110s | `0`=GREEN；`1`=红/超时/器械不成立 |
| `wp09_flag_rollback.py` | 回退可用：`CUI_TREE_COMPACT=0` 下 1e4 + Δ100（3 轮）跑通，verify/entries 正确；proof 层数==13 作 flag 生效机械证据；记录 Δ100 F（预期 >50ms） | `0`=回退可用（`GREEN`；时间异常时 `GREEN_TIMING_ANOMALY`）；`1`=红/墙/器械不成立 |
| `wp09_vector_contract.py` | **ShardVector v2 几何契约（§3.4）**：2/64/500 条默认 v2（format=2、vector oid、`shardnode==0`、256 leaves、merkle 复算、entries/verify/proof/GC）；篡改/改 leaf/删 ShardRoot/删 vector 反例；1→2→1→0 转换；子进程 `CUI_TREE_SHARD_VECTOR=0` 电池 + v1 旧树跨版本读/更新。`--self-test` 只跑器械自检 | `0`=目标结论成立（GREEN）；`1`=红/墙/器械不成立/能力未就绪（`UNDECIDABLE`） |
| `RUNBOOK.md` | 本文件 | — |

> `wp09_tree_contract.py` 内部会**自拉起 3 个无窗子进程**（legacy 产出 fixture → compact 消费+更新+产出
> → legacy 只读消费）。原因：`CUI_TREE_COMPACT` 必须在 `import cui.root.tree` 之前落定，一个进程只能
> 跑一种模式；父子进程之间用 **probe 自有的 `MemoryCas` 快照 JSON** 交接（不依赖产品存储实现）。

---

## 2. F40 命令（原文；`D:\eureka_agent` 为工作根）

### 2.1 主轮（全 5 case，串行；预计 ≈90–120s）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_delta_f.py" `
  --script-arg --mode --script-arg compact `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_delta_f.py" `
  --script-arg --mode --script-arg legacy `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_tree_contract.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_f38_regression.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_flag_rollback.py" `
  --case-id delta_f_compact --case-id delta_f_legacy_red --case-id tree_contract `
  --case-id f38_regression --case-id flag_rollback `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/evidence/runs/20261114_wp09_l3_A"
```

> `--script-arg` 绑定**最近一次** `--script`（README §4）：上例两个 `--mode` 分别只作用于各自的
> `wp09_delta_f.py` case。**两条 Δ100 必须成对出现**（compact 是被测；legacy 是消融 RED 对照）。

### 2.2 分轮（主机负载高 / 需要隔离时）

若整轮 `whole` 逼近 300s（例如同时段有其他重 case），拆成两轮，各自独立证据目录：

```powershell
# 轮 A：两个 Δ100（消融对必须同轮，便于同机负载对照）
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_delta_f.py" `
  --script-arg --mode --script-arg compact `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_delta_f.py" `
  --script-arg --mode --script-arg legacy `
  --case-id delta_f_compact --case-id delta_f_legacy_red `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/evidence/runs/20261114_wp09_l3_A1"
```

```powershell
# 轮 B：tree 契约 + f38 + 回退
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_tree_contract.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_f38_regression.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_flag_rollback.py" `
  --case-id tree_contract --case-id f38_regression --case-id flag_rollback `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/evidence/runs/20261114_wp09_l3_B"
```

> 超过 `120s` / `300s` 的墙必须 `--approved-overrun` / `--human-approved` + `--approval-ref`；
> 本轮设计不需要（每 case 实测远小于 120s）。

### 2.3 证据目录与九件套

适配器每 case 生成：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` /
`stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`（README §3.1）。

- 探针单行 JSON 摘要在 `stdout.log` 末行；`status` / `checks` / `failed_checks` / `machinery`
  是机判字段。
- 探针**不写**证据目录；需要单独留存数值时由 GL-A 从 `stdout.log` 抽取另存并注明来源 case
  （不得改写数值）。证据目录只追加，**不删除**任何既有 run。

### 2.4 vector 契约 case（§3.4；可单独跑，也可并入主轮）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_vector_contract.py" `
  --case-id vector_contract `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/evidence/runs/20261115_wp09_vector_A"
```

- 探针内部**自拉起 2 个无窗子进程**（`--child v1_battery` / `--child v1_build`，env
  `CUI_TREE_SHARD_VECTOR=0`）。原因同 tree_contract：该 flag 必须在 import `cui.root.tree` 前落定，
  一进程只能一种取值。
- 单独测器械（不触产品树）：`python ...\wp09_vector_contract.py --self-test` → 期望
  `status=GREEN`，`merkle_empty_matches_protocol/node_flag_detected/blob_flag_rejected/oid_roundtrip` 全 true。
- 若 L1 尚未落地 v2（`ShardVector`/`shard_vector_oid`/`SHARD_TREE_FORMAT_VERSION_VECTOR` 缺失），
  探针返回 `status=UNDECIDABLE` + `machinery.capability_present=false`，**不是产品红**。

---

### 2.5 final 轮实例（2026-11-15）

| 轮 | 证据目录 | run_id | 说明 |
|---|---|---|---|
| A2 | `evidence/runs/20261114_wp09_final_A2` | `20261115T022113Z_7308` | 5 case；PASS 4 + **FAIL 1（产品红）**；195.881s |
| B | `evidence/runs/20261114_wp09_final_B` | `20261115T022454Z_12964` | 4 case 全 PASS；26.735s |
| A（被取代） | `evidence/runs/20261114_wp09_final_A` | — | preflight BLOCKED + 外部终止 + f38 D-T2；见其 `ATTEMPT_NOTE.md`，**不作证据** |

- 两轮均因 `whole=300s` 使用 `--approved-overrun --approval-ref <GL-A 引用>`（审批门满足，非 human 级）。
- 汇总：`evidence/RESULTS.md` / `RESULTS.json` / `RAW_EXTRACT.json`。

---

## 3. 每判据 RED / GREEN 映射（机判字段）

| 判据（GROUP_CONTRACT §1/§4） | GREEN 证据（字段） | RED / 消融证据（字段） | 器械自检 |
|---|---|---|---|
| Δ100 F（compact）≤50ms | `delta_f_compact` → `checks.f_median_le_50ms=true`（`median_ms`，6 轮中位数） | 同 case `f_median_le_50ms=false` → 产品红 | `machinery.M1_processed_eq_100` / `M1_journal_delta_eq_100` / `M2_written_nodes_positive` / `M3_root_entries_consistent` / `M4_baseline_checkpoint_published` |
| 红先证/消融：legacy Δ100 必 >50ms | `delta_f_legacy_red` → `checks.ablation_red_established=true`（`median_ms`） | `median_ms <= 50` ⇒ `ABLATION_INVALID`（探针失败，**不是产品绿**） | 同 M1–M4（两臂都硬性要求） |
| tree 契约（build/apply/proof/GC） | `tree_contract` → 父 `checks` 全 true：`both_modes_verify_and_apply`、`both_modes_proof_contract`、`both_modes_gc_contract`、`mode_flag_effective`、`cross_*` | 任一 false ⇒ `status=RED`；子进程 `status=RED` + `failed_checks` 指名具体项 | 子进程 `exit=0` 且有 report；`all_sizes_have_nodes`；`proof_header_depth_consistent`；`gc_detector_discriminates`；`proof_detector_discriminates` |
| 旧 full-depth 树可被 compact 读取/更新/verify/proof | `cross_legacy_to_compact_read_verify_proof=true`、`cross_legacy_to_compact_update=true` | 对应 false ⇒ 兼容性红 | compact 子进程 fixture 消费成功（`cross_source_mode=legacy`） |
| compact 树可被 legacy 读取/verify/proof（读兼容） | `cross_compact_to_legacy_read_verify_proof=true` | 对应 false ⇒ 读兼容红 | `cross_source_mode=compact` |
| f38 103 passed / 37 subtests | `f38_regression` → `checks.passed_103=true`、`subtests_37=true`、`exit_zero=true` | 任一 false 或 `timed_out=true` ⇒ 红/不可判定 | `machinery.observing_output_nonempty`、`pytest_summary_present` |
| 回退可用（`CUI_TREE_COMPACT=0`） | `flag_rollback` → `checks.baseline_ok/delta_completed/flag_effective/no_error` 全 true | 任一 false ⇒ 回退红 | `M1_legacy_full_depth_proof`（proof 层数==13）、`M2/M3/M4/M5` |
| Δ100 F（legacy）事实 | `flag_rollback.timing_expectation_met=true`（`median_ms > 50`） | `false` ⇒ `GREEN_TIMING_ANOMALY`（登记消融异常，不改「回退可用」判据） | 同上 |
| ShardVector v2（≥2 条目） | `vector_contract` → `checks.v2_format_{2,64,500}` / `v2_vector_oid_*` / `v2_shardnode_zero_*` / `v2_vector_hash_*` / `v2_vector_256_*` / `v2_leaves_match_shards_*` / `v2_merkle_*` / `entries_*` / `verify_*` / `proof_roundtrip_*` / `proof_format2_*` 全 true | 任一 false ⇒ `status=RED`，`failed_checks` 指名具体项 | `machinery.capability_present` / `sqlite_rows_seen` / `vector_256` / `proof_header_parsed` / `merkle_recomputed` |
| GC（raw-key CAS，vector/leaf/HAMT） | `gc_raw_control_ok`、`gc_raw_vector_marked`、`gc_raw_leaf_marked`、`gc_raw_hamt_marked`、`gc_raw_tamper_abort`、`gc_raw_drop_abort`、`gc_raw_discriminates` 全 true | 任一 false ⇒ GC 红（控制臂不可达/注入未 abort/误删） | 控制臂 `reachable ⊆ marked` 且 `tombstoned/swept=[]`；注入后 `aborted=true`、`tombstoned/swept=[]` |
| sqlite GC 观察（**residual，非判据**） | — | — | `facts.residual.gc_sqlite_{2,64,500}`：`aborted=true` + `CUI-E-226` 为 **pre-existing**（`cas.get` 返回 raw、`object_oid=sha256(stored)`）；**不参与产品绿/红**，登记 WP-08 |
| v2 反例（篡改 1 字节 / 改 leaf / 删 ShardRoot / 删 vector） | 控制臂 `red_control_*` 先 green，且 `red_tamper_verify` / `red_tamper_proof_rejected` / `red_tamper_gc_abort` / `red_leaf_verify` / `red_leaf_proof_rejected` / `red_leaf_gc_abort` / `red_shard_deleted_verify` / `red_shard_deleted_202` / `red_vector_gc_abort` / `red_vector_verify` 全 true | 任一 false ⇒ 反例未建立或产品未拒绝 ⇒ 红 | 控制臂先 green；proof 拒绝码 ∈ {`CUI-E-230`,`CUI-E-203`,`CUI-E-202`}；GC `aborted=true` 且 code ∈ {`CUI-E-226`,`CUI-E-230`,`CUI-E-203`,`CUI-E-202`}、`tombstoned/swept=[]` |
| 转换 1→2→1→0 | `conv_1_is_v1` / `conv_1to2` / `conv_2to1_v1` / `conv_2to1_depth13` / `conv_0_empty` 全 true | 任一 false ⇒ 红 | `conv.depth13` 每条 `internals==13 && terminal=="leaf"`；`conv.formats/sizes` 落 facts |
| flag 回退 + 旧 v1 树跨版本 | `flag0_format_v1` / `flag0_shardnode_present` / `flag0_shardvector_absent` / `flag0_verify_ok` / `flag0_proof_format1` / `flag0_entries_64` / `cross_v1_read` / `cross_v1_verify` / `cross_v1_proof` / `cross_v1_to_v2` 全 true | 任一 false ⇒ 红；子进程 report 缺失 ⇒ `UNDECIDABLE`（器械不成立） | 两个 child `exit=0` 且有 report；`flag0_shardnode>0`；`cross_v1_format==1` |

**RED 先证纪律**：

- `delta_f_legacy_red` / `flag_rollback` 的 `exit 0` **只表示 RED 已建立 / 回退可用**，不是产品绿；
  产品绿只由 `delta_f_compact`（及 tree/f38 GREEN）给出。
- proof 篡改/错 path/错 entry 的「必红」在 `wp09_tree_contract` 内以**正向对照 + 反向拒绝成对**断言
  （`proof_detector_discriminates`），防止「判据恒真」。
- GC 以**控制臂不 abort + 注入臂 `CUI-E-226` abort** 成对断言（`gc_detector_discriminates`）。

**vector 契约的 RED 先证**：每个反例都在**同一条 fresh 64 条树**上先跑控制臂
（`red_control_*`：verify/proof green），再做注入（篡改 1 字节 / 改 1 个 leaf / 删 ShardRoot / 删 vector），
注入后必须 `verify.ok=false` 或显式 `CUI-E-202/226`。控制臂失败 ⇒ 器械不成立，**不得**把注入后的拒绝
写成产品红；`UNDECIDABLE` 仅用于能力缺失（L1 未落地）/ 子进程报告缺失 / 墙，不写产品红绿。

**诚实边界（必须写进收口包）**：

1. `cross_mode_root_hash_equal` 在 64/500 条时 **false 属预期**（冻结设计 §6：compact 改变同一 entry 集
   的 root hash）。它是**事实字段**，不是判据；跨模式只要求 **entries 语义相等**与读/verify/proof 可用。
2. `flag_rollback` 的 `median_ms` 是 3 轮中位数（回退可用性 case，非 6 轮判据）；6 轮 Δ100 判据只由
   `wp09_delta_f.py` 承担。
3. `wp09_tree_contract` 的 compact→legacy 方向**只断言读取/verify/proof**：冻结契约只承诺「读/verify/proof
   恒支持两种」，legacy 的 build/update 仍是旧 full-depth（不承诺更新 compact 树）。
4. 子进程数量（3 个）与父子 JSON 交接是**探针结构**，不是产品行为；不得把子进程内部耗时当产品 Δ100。

---

## 4. 窗口常量与标定依据

| 常量 | 值 | 依据 |
|---|---|---|
| 整案 `DEADLINE_S` | 110s | F40 case 墙 120s − 10s 清理/落证余量（GROUP_CONTRACT §4） |
| 单步 `STEP_S` / 停滞 `STALL_S` | 30s / 30s | AGENTS §4.13 v46 默认上限 |
| Δ100 门槛 | **50ms** | 变更档 `20261113_模块14_WP09_Delta100优化.md` §四冻结值；上游原型底噪 = WP-02 变更档 §4.1 / `gap/wp2_persist/findings.md` §4「prototype Δ100 = 3.06ms」⇒ 冻结门槛 ≈16× 安全系数（留足机器与冷启动抖动） |
| Δ100 判定统计量 | **6 轮中位数** | GROUP_CONTRACT §4「6 轮」+ WP-02 噪声纪律：中位数抗单次 GC/杀毒扫描拖尾；不用 min（掩盖稳定劣化）、不用均值（被拖尾拉高）。全样本落 JSON 可复算 |
| legacy 消融期望 | **>50ms** | 冻结设计 §1.7「同一判据在 `CUI_TREE_COMPACT=0` 下必 >50ms」；若 ≤50 则判据/消融不成立（`ABLATION_INVALID`） |
| 1e4 baseline（事实） | 记录，≤30s 不回归 | 变更档 §四；本 case 只消费其后的 Δ（基线耗时仅记录） |
| f38 墙 | ≤110s | 实测 f38 四文件 ≈25–30s；110s ≈ **3–4×** 余量（吸收冷启动/杀毒扫描/同机负载） |
| 子进程等待（tree 合同） | ≤90s | 3 个 child 实测合计 ≈5–7s；90s 为单 child 上界（≈13×），父整案 110s 兜底 |
| vector case 整案 / 单 child | 110s / 90s | 与 tree 合同同口径（F40 case 120s − 10s 清理）；本机实测整案 3.4s（3 尺寸 + raw GC + 4 反例 + 3 转换 + 2 child），墙为 30× 余量 |
| vector 样本规模 | 2 / 64 / 500 条；反例 64 条 | 覆盖「恰好 ≥2」边界、常规、跨多 shard；反例固定 64 条保证有 ShardRoot 可删 |
| vector 刷盘扫描 | 每 case 一次 `SELECT oid, stored FROM cas` | 行数 ≤ ~2000（BLOB 小），耗时 <50ms；不计入产品 Δ100（探针器械） |
| `RSS_LIMIT_MB` | 1024 | AGENTS §4.16 规则 3 |
| 临时目录清理 | 5 次重试 | Windows sqlite `-wal/-shm` 句柄可能短暂占用（`common.TempCase`） |

**噪声控制补充**：`delta_f` 固定 6 轮（不提前 break）——若首轮达标仍继续采满 6 轮，保证中位数有 6 个
样本且与「6 轮」字面一致；`median_of_repeats_ms`（后 5 轮中位数）同时落 JSON 供与 WP-02 口径对照。

**本机标定（2026-11-14 初测；2026-11-15 final F40 后更新，仅供判断窗合理性，不作证据）**：

- WP-02 同口径（L1 前）Δ100 F = 387–532ms；L1 compact 落地后最终实测 **55.40ms**（55.4–66.6 区间，
  见下），仍未达 50ms。
- f38 实测 8.59s（本机 final：`103 passed, 37 subtests passed in 8.59s`，case 墙 9.765s）；本探针墙 110s。
- tree 合同整案（父+3 child）F40 实测 3.077s；legacy Δ100 case 墙 101–110s（主体是探针每轮全树
  verify 110,603 节点 ×6，非产品 Δ100）。

**final F40 实测（2026-11-15，**证据** = `evidence/RESULTS.md`；本表只用于判断窗）**：

| 场景 | 实测 | 说明 |
|---|---|---|
| Δ100 compact（6 轮中位） | **55.40ms**（51.63–57.74；`median_of_repeats` 56.26） | checkpoint 38.11–43.04 + ingest 13.52–16.32；`written_nodes=650` |
| Δ100 legacy（消融） | **191.24ms**（178.70–225.96） | `written_nodes=1624`；`ABLATION_ESTABLISHED` |
| Δ100 P（storage） | **15.65ms**（fsync 0.74） | ≤50 达标；不得覆盖 F 红 |
| Δ100 F（persistence 探针） | **56.76ms**（checkpoint 43.45） | 与 compact 红一致 |
| 1e4 baseline | 3.13s | ≤30s；读回 10000/10000/10000 |
| f38 | 9.765s 墙 / 8.59s 内 | 103 passed + 37 subtests |
| flag rollback（legacy） | 72.65s 墙；Δ100 中位 191.94ms；proof 层数 13 | 回退可用 |
| crash green / red | 2.07s / 2.58s | 真 kill；green `integrity=ok`；red `last_seq=0` |
| tree 合同 | 3.08s | 父 17 项 checks 全 true |

> **口径提醒**：`delta_f_compact` 的 F40 `FAIL` 是**产品红**（median >50ms），不是墙/器械；
> `delta_f_legacy_red` / `flag_rollback` 的 `PASS` 是「RED 已建立 / 回退可用」，不是优化达标。

---

## 5. 已知陷阱（踩过 / 必避）

1. **flag 必须在 import 之前**：`CUI_TREE_COMPACT` / `CUI_TREE_NODE_CACHE` 由 `cui/root/tree.py`
   在模块加载期读取（`_compact_enabled()` / `_node_cache_capacity()` 的模块常量）。**先** `common.set_tree_env(mode)`，
   **再** `C.load_cui()` / `C.load_tree()`。同一进程内改 env 不会生效；要两跑必须**两个 case/进程**
   （`wp09_tree_contract` 用父子进程 + JSON fixture 交接即为此）。
2. **`rt.tree` 是薄包装，不是 `RootTree`**：`cui/api.py::_NormalizedTree` 包了真实树，`._tree` 才是
   `RootTree`。读 `_written_nodes` 等内部计数必须走 `rt.tree._tree`（`_written_nodes()` helper 已处理）。
3. **`tree.entries(root_hash)` 会 `CUI-E-202`**：`CheckpointRef.root` 是 global_root_hash（不是 CAS oid）。
   必须先给 **`CheckpointRef.manifest_oid`**（或 `publisher.root_ref`）；`_root_oid()` 已按三级回退并只
   在 `entries()` 真实成功时采用。
4. **proof 头部层数**：compact 下 leaf 可在 depth < `MAX_DEPTH`；proof 头部写 `(d, d)`。解析必须按
   完整头部偏移（`proof_depths()` 已实现），不能假设固定 13 层；bucket 仍必须 13。
5. **pytest 的目录副作用**：`-p no:cacheprovider` 关 `.pytest_cache`；额外置
   `PYTHONDONTWRITEBYTECODE=1` 防止在 `tests/` 落新 `__pycache__`。**不得**为「让输出干净」去改测试/
   conftest。f38 的 stdout/stderr 落在探针自己的临时目录，**不写 F40 证据目录**。
6. **无窗**：所有 `subprocess` 必须 `creationflags=0x08000000`（`common.spawn_no_window`）；
   周期性子进程若不隐藏会在桌面持续弹窗（AGENTS §4.15 人类观感红线）。
7. **禁 `PIPE`**：子进程输出一律重定向文件（F40 纪律）；tree 合同的 child 日志在探针临时目录，
   失败时只把 tail（≤4KB）放进 facts 供归因。
8. **编码**：探针 stdout 用 `ensure_ascii=True` 单行 JSON（Windows cp936 控制台安全）；
   读子进程日志用 `errors="replace"`；不要往 env 塞非 ASCII。
9. **临时目录清理**：`common.TempCase.cleanup()` 带 5 次重试；失败也**不**回退删他人目录。
10. **器械自检先于结论**：`machinery` 不成立 ⇒ `UNDECIDABLE`，不得把「读回空 / 锚点 0 命中 / 证明深度
    解析失败」写成产品红（AGENTS §4.13 自检纪律）。
11. **消融不是产品绿**：`delta_f_legacy_red` / `flag_rollback` 的 PASS 只证明「RED 可建立 / 回退可用」；
    不得在收口包里写成「优化达标」。
12. **并发重 case**：Δ100 两臂与 f38 都是重 case；`--parallel 1` 串行。若 GL-B WP-03 同时在跑重 case，
    以 `avail≥6144MB` / `RSS<1GB` 门为准，必要时按 §2.2 分轮，**不得**删墙或合并证据。
13. **`cross_mode_root_hash_equal` 不是判据**：64/500 条时为 false 是预期（见 §3 诚实边界 1）；
    不要把它加进 `checks` 当红/绿。
14. **f38 的 Popen 必须带 `cwd=CUI_ROOT`**（2026-11-15 final 轮实证 D-T2）：适配器 `--cwd` 是仓库根，
    pytest 的相对 `tests/...` 只在 `modules/模块14_崔判官系统` 下成立；缺 `cwd` 会 0.8s 报
    `ERROR: file or directory not found`（`UNDECIDABLE`，不是产品红）。已修 instrumentation
    （`common.spawn_no_window(..., cwd=...)`），阈值/断言零改动。
15. **legacy case 墙被探针器械抬高**：每轮 `_entries_snapshot()` 会 `verify()` 全树（legacy 110,603
    节点 ≈17s/轮），6 轮 ≈100s；这是**器械成本**（verify 在 Δ 计时窗口之外），不是产品 Δ100。
    若需压缩墙，可减少取样轮次或只在末轮 verify——属器械变更，须留痕并重做红先证，不得静默改。
16. **证据目录只追加**：一次跑失败/被终止时，用**新目录**重跑（如 `final_A` → `final_A2`），
    不得覆盖旧目录；混合目录须写 `ATTEMPT_NOTE.md` 说明，且不作为最终证据。
17. **两个 tree flag 都必须在 import 前落定**：`CUI_TREE_COMPACT` 与 `CUI_TREE_SHARD_VECTOR` 均由
    `cui/root/tree.py` 模块常量读取。父进程显式 `set_vector_env("1")`；`CUI_TREE_SHARD_VECTOR=0` 的电池
    必须走**子进程**（`--child`），不得在同进程内改 env 后复用已导入模块。
18. **`CheckpointRef` 没有 `root_oid`**：`rt.checkpoint()` 返回的 `CheckpointRef` 只有 `root`（global root hash）
    与 `manifest_oid`。root 节点 oid 用 `rt.runtime.publisher.root_ref.root_oid`；仅在拿不到时回退
    `ref.manifest_oid`（`_root_oid_of` 已实现）。`entries/verify` 传 RootRef 或 oid 均可，**不要**传 global root hash
    （会 `CUI-E-202`）。
19. **`RootNode.shard_vector_oid` 是原始 32 字节**（不是 `"sha256:"` 字符串）：进 `cas.get()` /
    sqlite `oid` 列前必须 `_hex` + `"sha256:"`；sqlite 行 oid 一律带前缀。
20. **sqlite 直查/注入前先关 runtime**：durable 模式有长事务 + WAL；外部连接改 `cas` 前必须 `rt.close()`，
    `UPDATE/DELETE` 后 `commit()`，再开新 runtime 读（避免 LRU 缓存命中旧节点，也避免写锁冲突）。
21. **CAS 行头固定 8 字节**：`stored[:3]==b"CUI"`、`stored[5]` 为 flags（bit0 = node）、payload 从 `stored[8:]`。
    只对 flags 位为 1 的行做节点解码；blob 行（flags=0）不含 CBOR。
22. **转换/跨版本后 CAS 有旧节点**：`shardnode`/`shardvector` 计数**只对 fresh ≥2 条 v2 电池**断言为 0；
    2→1、v1→v2 等转换目录里历史节点仍在 CAS，不能据此判红。`internal==13` 要在 `entry_count==1` 的
    ShardRoot 上单路径下钻（stale 1-entry 旧 shard 也满足 full-depth）。
23. **能力未就绪 = UNDECIDABLE**：探针要求 `ShardVector` + `RootNode.shard_vector_oid` +
    `SHARD_TREE_FORMAT_VERSION_VECTOR` 三者齐备；缺失时返回 `UNDECIDABLE`（L1 未完成），
    **不得**写成产品红；产品内部 `NameError`/`ImportError` 同样按 `UNDECIDABLE` 收口。
24. **子进程 env 必须整份复制**：`common.spawn_no_window(env=...)` 不会自动合并 `os.environ`；
    `_child_env()` 先 `dict(os.environ)` 再覆盖三个 CUI 变量，否则子进程丢失 PATH/PYTHONPATH。
25. **entry.size 是 CAS `size_stored` 而非 raw 长度**：sqlite `put` 存 `8B header + raw`，树 entry
    `size = len(raw)+8`；raw-key CAS 语义下才是 `len(raw)`。判据必须接受两者（`_entry_checks` 已修），
    否则会把正确树误判为红（本叶已踩）。
26. **sqlite GC 的 226 是 pre-existing 假红**：`SqliteStorage.get` 对 blob 返回**解压后 raw**，而
    `object_oid = sha256(stored)`，GC 的 blob hash 校验必然 mismatch → abort。**不得**把该 abort 写成
    vector 红；GC 判据只在 **RawCas**（`put`/`get` 均 raw-key）上执行，sqlite 观察落 `facts.residual`
    （WP-08 残差，未来由存储层修复）。
27. **RawCas 不是产品镜像**：只实现 `put/get/put_node/all_oids/tombstone/sweep/lease/has` 与
    `drop/corrupt` 观测钩子；节点解码用产品 `cbor` 仅为读取 `t` 类型名，不作为树算法 oracle。

---

## 6. 六值状态与退出码对照

| 适配器判定 | 触发 | 本仓解读 |
|---|---|---|
| `PASS` | case 墙内自然结束且 `exit_code==0` | GREEN case = 产品绿证据；`delta_f_legacy_red`/`flag_rollback` = **RED 已建立 / 回退可用**（非产品绿） |
| `FAIL` | `exit_code!=0` | GREEN 判据不成立（产品红）或 RED 集不完整 / 消融不成立（看 `failed_checks`） |
| `TIMEOUT` / `STALL` | 墙 / 无 heartbeat | 当前不可判定：检查并发重 case、`TEST_WALL_PROGRESS_FILE` 可写性 |
| `BLOCKED` | preflight 审批/资源、运行中资源断言 | 资源门（avail/RSS）触发；不得改写成产品红绿 |
| `UNDECIDABLE` | 适配器内部异常 / 证据写失败 / 本探针器械不成立 | 当前不可判定 |

探针自身退出码：`0` = 目标结论成立（GREEN 或 RED 已建立 / 回退可用）；`1` = 红 / 墙 / 器械不成立 /
未捕获异常。探针 stdout `status`：`GREEN` / `GREEN_TIMING_ANOMALY` / `RED` / `RED_ESTABLISHED` /
`ABLATION_INVALID` / `UNDECIDABLE` / `ERROR`。

---

## 7. 收口衔接（L3 不宣称闭合）

- 本叶产出 = 探针 + `leaves/L3/WP09_L3_PROBES.md` + 本手册 + 2026-11-15 final F40 证据汇总
  （`evidence/{RESULTS.md,RESULTS.json,RAW_EXTRACT.json}`）。
- **final 结论：WP-09 字面目标未达（Δ100 compact 中位 55.40ms > 50ms）= 产品红，不得写成 PASS；
  `can_close_wp09=false`。** 见 `evidence/RESULTS.md`。
- 收口包逐 case 记录：`case_id` / 适配器六值 / `status` / `checks` / `failed_checks` /
  `machinery` / 关键数值（`median_ms`、`samples_ms`、`proof_depths`、`canonical_roots`、
  `median_of_repeats_ms`、`duration_s`、`exit_code`），并附 `RESULTS.md` §11 诚实边界。
- 独立核验（L4）应**复跑** F40 并按 `cmd.json` 原文核对；对本手册标定表**不采信**。
- **§3.4 ShardVector 探针状态（2026-11-15）**：`wp09_vector_contract.py` 已交付并完成
  `--self-test`（器械：merkle 空树复算 == `EMPTY_SHARD_MERKLE_ROOT`、CAS 头 node/blob 判别、oid 归一）。
  L1 v2 落地后本机自跑（非 F40）：`status=GREEN`、`failed_checks=[]`、`elapsed≈3.4s`；
  2/64/500 三尺寸 + 4 反例 + 转换 + 2 child 全过；raw-key GC `marked=reachable=847`、
  vector/leaf/HAMT 均 marked、tamper abort `CUI-E-910`、drop abort `CUI-E-226`。
  `facts.residual.gc_sqlite_*` 仍为 pre-existing `CUI-E-226`（**不计入产品绿/红**，WP-08）。
  该自跑**不是** F40 正式证据，**不得**写成 WP-09 PASS/闭合。
