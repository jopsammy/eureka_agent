# GN-004 独立审查 · WP-07 R2（单写者锁 + C-AD-15 口径）

- 日期：2026-11-16
- 审查角色：GN-004 独立审查（无知之幕；非实现者、非探针作者、非组 lead）
- 审查对象：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/**`（LOCK_ROUND / WP07_OBSERVATIONS_DISPOSITION / GL_C_WP07_LOCK_ADDENDUM / RESULTS / CLOSEOUT / ledger / impl 全部报告与证据）+ 变更档 `.trae/documents/20261115_模块14_WP07_单写者锁.md`（并以 `20261115_模块14_WP07_多写者.md` 作历史对照）+ 四锚 WP-07/C-AD-15 + 产品两文件代码事实 + WP-08 W-VERIFY-1 交叉证据
- 触发类型：关键检查点 / 重审（对照计划基线 + 13 条件）
- 仪器判定（O1）：审查对象 = WP-07 执行产物与证据链；四锚作**基线**读取，非「审查 eureka spec 规划本身」→ 不加载 `G3-gn004-eurekaspec-review`
- 本文只写 `test_reports/f37/drift/anchor-discovery/gn004/WP07_R2/**`；**未修改产品、测试、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`**

---

## 0. 结论（先行）

**警示放行（CAUTION-PASS）／无硬阻断／无 SOFT_BLOCK。技术面可采信；但四锚面不得据此写「WP-07 已闭合 / C-AD-15 PASS」。**

- **运行时单写者锁成立**：`SqliteStorage` / `ShardedIndex` 均持有排他 OS 文件锁；第二写者显式 `CUI-E-206` / `IDX-E-BUSY`；CUI storage `read_only=True` 不取锁；崩溃后 OS 释放锁可重开。我方独立复算 5/5 PASS。
- **1e4 = 10000 成立**：我方独立复算 accepted=applied=raw live=raw leaf=10000（0.188s），既有 F40 证据 accepted=applied=10000（0.203s）。
- **C-AD-15「非恒真」只修对了一半**：`row_version` 半是真独立真值（我方注入一次静默丢写后 Δrv=9 ≠ applied=10，能红）；`generation` 半是**内存态**（`manifest()[].generation`），在同样丢写下 Δgeneration 仍 = applied=10，**不能**称作「独立真值」。且各处文本在「绝对值 vs 增量」「manifest generation vs raw sqlite」之间不一致。→ O-R2-1
- **O-1..O-7 处置不齐**：O-4 已修；O-2/O-6 已登记边界；O-1 半修；O-3/O-5 只交提案，**checklist 仍「未测」、spec C-AD-15 仍是旧恒真式、topology §10.6 仍无 C-AD-19/W-VERIFY-1**；O-7 快照已存但证据 `argv` 指向已不存在的根 `landing` 路径。→ O-R2-2..O-R2-6
- **W-VERIFY-1 已修成立（单片 MMR 层）**：代码 `_reload_mmr` 在 `_flush_shard` / `delete` 的 `BEGIN IMMEDIATE` 内重载；我方在「锁关闭」反事实下独立复现 RED=21 / GREEN=41（1 seed + 40 叶），与 WP-08 独立核验一致。**不据此承诺多写者全局 root / 跨片 2PC**。→ O-R2-7
- **未发现假闭合、未发现自审替代**：实现叶 / 通道 A 叶 / 独立核验叶工具分离；GL-C 明确声明未自主做 GN-004、不宣称整体闭合；我方另写 harness 复算关键行为。发现的是**状态文档不一致与证据可复现性缺陷**，不是伪造。
- **O-3/O-5 的 C-AD-19 文本：不够明确、不可直接注册执行**。并发前提在当前单写者锁下不可达（须锁/重载反事实），「root 等于行真值导出」未定义，21/41 与空库 40 的口径未钉死。→ 必须先改文本再进四锚。

> 一句话可复述：**锁、busy、只读、崩溃释放、1e4、W-VERIFY-1 单片修复都可采信；但 C-AD-15 的「generation 独立真值」表述不成立，且 O-3/O-5 尚未落到四锚——技术面警示放行，计划面仍未闭合。**

---

## 1. 读取实体（独立读取，未采信摘要）

### 1.1 WP-07 组包（原文）

| 文件 | 读取内容 |
|---|---|
| `landing/GL_C/WP07/LOCK_ROUND.md` | 全 55 行 |
| `landing/GL_C/WP07/WP07_OBSERVATIONS_DISPOSITION.md` | 全 24 行（含 §A C-AD-19 全文） |
| `landing/GL_C/WP07/GL_C_WP07_LOCK_ADDENDUM.md` | 全 42 行 |
| `landing/GL_C/WP07/RESULTS.md` | 全 74 行 |
| `landing/GL_C/WP07/GL_C_WP07_CLOSEOUT.md` | 全 96 行 |
| `landing/GL_C/WP07/ledger.json` | 全 91 行 |
| `landing/GL_C/WP07/GL_C_WP07_GROUP_CONTRACT.md` | 全 133 行（基线） |
| `impl/LEAF1_REPORT.md` / `impl/LEAF2_REPORT.md` / `impl/verify/VERIFY_WP07.md` | 全 164 / 162 / 148 行 |
| `impl/lock/LEAF1_REPORT.md` / `impl/lock/probe/LEAF2_REPORT.md` / `impl/lock/verify/VERIFY_LOCK.md` | 全 139 / 197 / 199 行 |
| `impl/verify/independent_result.json`、`impl/lock/verify/independent_result.json` | 全量读取（8 案/7 案结构化结果） |
| `impl/results/**`、`impl/verify/results/**`、`impl/evidence_f40/**/summary.json`、每案九件套（`result.json`/`cmd.json`/`stdout.log`/`orphans.json`/`time_wall.json`） | 关键样本全读；`fast_run` 6 案 + `full_1e4` + `final` 8 案逐案核对 |
| `impl/lock/probe/heavy_case_last_run.snapshot.json` | 全文 |

### 1.2 变更档

- `.trae/documents/20261115_模块14_WP07_单写者锁.md`（全 61 行；`status: 已完成`）
- `.trae/documents/20261115_模块14_WP07_多写者.md`（全 65 行；历史对照，仍写 W-VERIFY-1 为残余）

### 1.3 四锚（基线原文）

- `.trae/specs/f37-anchor-discovery/tasks.md`：全文（WP-07 L62/L132/L140/L148；WP-08 L63/L143；§2.5–§2.7）
- `.trae/specs/f37-anchor-discovery/checklist.md`：全文（C-AD-15 L46；§9.2 WP-03 gate L240）
- `.trae/specs/f37-anchor-discovery/spec.md`：§13.5 C-AD-15 L483 + 判定纪律 L488
- `.trae/specs/f37-anchor-discovery/topology.md`：§10.5 L479–492（WP-07 证据落点）、§10.6 L494–507（WP-08，**无 W-VERIFY-1/C-AD-19**）

### 1.4 产品代码（只读原文，按相关区段逐段读取）

- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`：L1–L689（`_WriterFileLock` L143–197；open 取锁 L296–332；read_only L336；close 释放 L392–411；`_begin` L438–454；`_commit_pending` L456–483；`append_journal` L602–660）
- `modules/模块0_核适配层/u0_anchor_index.py`：L80–219（常量/ROW_FIELDS/`_WriterFileLock` L125）；L900–1199（构造取锁 L919–988、`_write_txn` L1006–1047、`_open_shard` L1049–1130）；L1200–1399（`_reload_mmr` L1275–1302、`_persist_peaks` L1304–1309、`_existing` L1244–1273）；L1380–1679（`_check_expected_versions` L1489–1515、`_flush_shard` L1517–1569、`delete` L1592–1619、`apply_changes` L1621–1734）；L1680–1959（计数返回 L1725–1734、`get_row_version` L1736–1752、`manifest` L1830–1866）
- **未逐行通读**：`u0_anchor_index.py` L220–899（MemoryIndex/校验器/分词区）与 `storage.py` L690–1180（CAS/节点批写）；本审查涉及的锁/事务/MMR/CAS/计数区段已逐段读取。

### 1.5 交叉证据

- `landing/GL_C/WP08/{RESULTS.md, GL_C_WP08_CLOSEOUT.md, GL_C_WP08_GROUP_CONTRACT.md, impl/wverify1/LEAF1_REPORT.md, impl/verify/VERIFY_WP08.md}`：W-VERIFY-1 修复与独立核验（RED 21 / GREEN 41）
- `landing/GL_C/WP08/impl/verify/{independent_wp08.py, wp08_writer.py}`：确认其独立 harness 使用 `ShardedIndex` + `upsert`；W-VERIFY-1 验证发生在锁落地前（2026-11-15 23:21），当前锁会使两实例并发不可达。

### 1.6 我方独立复算（新增证据，非采信执行者）

- harness：`test_reports/f37/drift/anchor-discovery/gn004/WP07_R2/gn004_indep_wp07_r2.py`（5 案：lock / crash / scale / crit / wverify1）
- 子进程：`.../WP07_R2/gn004_lock_holder_r2.py`（真实产品锁持有者，父进程 terminate 验证 OS 释放）
- 正式执行：F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`
- `run_id=20261116T013831Z_31712`，`counts={PASS:5,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`，`exit_code=0`，`wall_actual_total=3.788s`，`orphans=[]`，`avail_mb=9514.2`
- 证据：`.../WP07_R2/evidence_r2/**`（每案九件套）

---

## 2. 核心证据

### 2.1 运行时 OS 文件锁（HC-2 / EC-2 / EC-3）

| 断言 | 代码事实（file:line） | 我方独立复算 |
|---|---|---|
| storage 可写 open 取 `<db>.writer.lock` 排他锁 | `storage.py:143-197`（`msvcrt.locking(LK_NBLCK,1)` L166 / `fcntl.flock(LOCK_EX\|LOCK_NB)` L170）；`_acquire_writer_lock` L296-307；`open` L331-332 | `lock`：`storage_writer_lock_handle=true`；第二写者 `CUI-E-206` |
| index 构造取 `<data_dir>/.writer.lock` 排他锁 | `u0_anchor_index.py:125-177`；`__init__` L940；`_acquire_writer_lock` L975-982；`close` L1152 | `lock`：`index_writer_lock_handle=true`；第二写者 `IDX-E-BUSY` |
| 第二写者显式 busy，不静默 | `storage.py:302-307`；`u0_anchor_index.py:979-982` | `lock`：两码均命中；`orphans=[]` |
| CUI storage `read_only=True` 不取锁 | `storage.py:331-332`（仅 `not read_only`）；`close` L411 幂等释放 | `lock`：`read_only=true`、`writer_lock=null`、`second_writer_still_busy=CUI-E-206` |
| 关闭后可重开 | `storage.py:392-411`；`u0_anchor_index.py:1136-1152` | `lock`：`storage_reopen_after_close=true`、`index_reopen_after_close=true` |
| 崩溃由 OS 释放 | 代码事实：锁随进程句柄存活；无 stale-PID 接管 | `crash`：子 pid=8324；父观测 `CUI-E-206`/`IDX-E-BUSY`；`child_dead=true`；重开两库成功 |

**判定：PASS（运行时锁、busy、只读、崩溃释放均成立）。**

> 边界（观察项 O-R2-4）：`ShardedIndex` **没有** read-only/无锁模式；任何 `ShardedIndex` 构造都取写锁，第二个读实例会得到 `IDX-E-BUSY`。`LOCK_ADDENDUM §1` 的「读侧」仅列 `MemoryIndex 不锁`，未明示「ShardedIndex 读者也被排除」。这是可用性边界，不是正确性缺陷；若生产存在并发读者，须补 read-only 模式或显式声明不支持。

### 2.2 1e4 = 10000（HC-1 / EC-3）

| 证据 | 数字 |
|---|---|
| 我方 `scale`（shards=8，单写者） | accepted=applied=raw live=raw leaf=**10000**；elapsed **0.188s** |
| 执行者 `full_1e4`（F40 `20261115T162021Z_28792`） | accepted=applied=10000；raw live=10000；leaf_sum=10000；elapsed **0.203s** |
| 执行者 `fast_run`（F40 `20261115T162011Z_22104`） | 6 案 PASS，4.875s；`orphans=[]` |
| 执行者 `final`（F40 `20261115T163410Z_30640`） | 8 案 PASS，10.114s；`orphans=[]` |

**判定：PASS（1e4 量级和 10000 计数均复现）。**

### 2.3 C-AD-15 非恒真（O-1 核心）

**执行者文本互相不一致：**

| 文件 | 原文 | 形式 |
|---|---|---|
| `GL_C_WP07_LOCK_ADDENDUM.md:21` | `final_generation == applied_total ∧ final_row_version == applied_total`（raw sqlite / `get_row_version` 读回） | **绝对值** |
| `20261115_模块14_WP07_单写者锁.md:34` | `final_generation==applied_total ∧ final_row_version==applied_total` | **绝对值** |
| `LOCK_ROUND.md:45` | `Δfinal_generation == applied_total ∧ Δfinal_row_version == applied_total` | **增量** |
| `WP07_OBSERVATIONS_DISPOSITION.md:8` | `Δfinal_generation==applied_total ∧ Δfinal_row_version==applied_total` | **增量** |
| `ledger.json:latest_round.c_ad15_criterion` | `delta(final_generation)==applied_total AND delta(final_row_version)==applied_total` | **增量** |

**实现事实：**

- `apply_changes` 返回 `accepted=applied=processed`、`explicitly_rejected=0` 是构造赋值（`u0_anchor_index.py:1725-1734`）；因此「accepted==applied」本身无区分力（与 R1 O-1 一致）。
- `manifest()["generation"]` 取 `self._generation[shard_id]`（`u0_anchor_index.py:1854`）；`_generation` 在 `_open_shard` 初始化为 1（L1095），**不持久化、打开不重载**；每次 `_flush_shard` 只 +1（L1560）。
- `row_version` 是持久列，每次行写 +1（L1379/L1471/L1269 等）；`get_row_version` L1736-1752 读 DB。

**我方 `crit` 反事实（一次静默丢写注入）：**

| 量 | 值 |
|---|---|
| applied_total | 10 |
| 故意跳过一次 `c:05` 的 batch 写入（`_upsert_batch` 包装过滤） | 实际只写 9 行 |
| `Δmanifest generation` | **10**（= applied；**仍通过**） |
| `Δanchors.row_version` | **9**（≠ applied；**能红**） |
| 重开后 `manifest generation` | **1**（内存态重置） |
| 重开后 `row_version` 总和 | **9**（持久化保留） |

**判定：C-AD-15 作为「合取式」仍有区分力（`row_version` 半能红），但 `generation` 半不是「独立真值」，而是内存诊断量；把它写成「独立真值」不成立。**

- 影响：若下游按 `LOCK_ADDENDUM §2` 的**绝对值**实现，`gen=12 vs applied=10` 会红；若按 `LOCK_ROUND §4` 的**增量**实现，`gen` 半在丢写下仍绿。两种口径给出不同结论。
- 结论：O-1 **只完成了「不再用 accepted==applied 作唯一信号」这一步；「独立真值」的表述与来源仍未钉死**。→ 观察项 O-R2-1（须改文本，不是产品缺陷）。

### 2.4 W-VERIFY-1（已修，单片 MMR 层）

| 断言 | 证据 |
|---|---|
| 修复代码 | `_reload_mmr` L1275-1302；`_flush_shard` 内 `BEGIN IMMEDIATE` 后、写前调用 L1544；`delete` L1606；`_persist_peaks` L1304-1309 |
| WP-08 独立核验 | `VERIFY_WP08.md`：RED（reload 关）persisted `leaf_count=21`；GREEN（reload 开）shards=1/8 均 **41**，rows=41；root 与 rowid 提交序重算一致 |
| 我方独立复现 | `wverify1`：锁关闭反事实下 RED **21**、GREEN **41**、rows 41（1 seed + 40） |
| 未承诺 | 跨片/跨库 `router.db ↔ shard_n.db` 无 2PC（R4）仍为残差；WP-08 明确「不宣称跨库多写者 root 安全」 |

**判定：W-VERIFY-1 修复成立（单片 MMR 持久化 + 重载合并）；但不能据此写「多写者全局 root/MMR 安全」。**

> 时序说明（重要）：WP-08 的 W-VERIFY-1 验证（2026-11-15 23:21）发生在单写者锁落地（2026-11-16 00:33）**之前**；当前产品锁会直接拒绝第二写者，所以 WP-08 的两写者场景现在只能以「关闭锁/关闭 reload」的反事实复现。我方 `wverify1` 正是这样复现的。C-AD-19 文本必须写明这一前提（见 §2.5）。

### 2.5 O-3/O-5：C-AD-19 文本与四锚传播

**C-AD-19 提案原文（`WP07_OBSERVATIONS_DISPOSITION.md:18`）：**

> 两写者并发（或顺序两实例 A→close→B）后，持久化 `mmr_state.leaf_count` 与 `root` 必须等于两写者叶并集/行真值导出；RED = 复现 `leaf_count=21 vs 41`；GREEN = 相等且重载一致。归属 WP-08 首发；证据 `impl/verify/VERIFY_WP08.md`；判定 PASS/FAIL。

**明确性问题：**

1. **并发前提与单写者锁冲突**：当前 `ShardedIndex` 第二实例直接 `IDX-E-BUSY`；「两写者并发」只能通过关闭锁（或关闭 `_reload_mmr`）的反事实构造。文本未写「锁关闭/重载关闭」前提，照字面执行会得到 `IDX-E-BUSY` 而非 21/41。
2. **21/41 的基线未钉死**：WP-08 的 41 = 1 seed + 40 叶；WP-07 `order_union` 空库并集是 **40**（`LEAF2_REPORT U-2` 明确 41 不可复现）。文本没有写「含 1 个 seed」或「空库为 40」，下游可能照 41 断言空库，必红。
3. **「root == 行真值导出」未定义**：是 per-shard root 还是 global root？「行真值导出」是按 rowid 提交序 replay、还是按 `(path, body_hash)` 集合？WP-08 已证明 insert-only 并发下可按 rowid 重算（`VERIFY_WP08.md` L272），但一般并发更新/删除的提交序未证；文本直接要求「root 相等」会超出证据。
4. **证据路径**：应写 `landing/GL_C/WP08/impl/verify/VERIFY_WP08.md`（当前相对路径可解析），并注明 RED 是消融反事实。
5. **未注册**：`checklist.md` 无 C-AD-19 行；`topology.md §10.6` 无 W-VERIFY-1/C-AD-19；`spec.md §13.5` 只有 C-AD-15 旧式。→ O-5 **未落地**。

**O-5 提案文本（§B）本身是清楚的**：checklist C-AD-15 状态改为「PASS（单写者 + ShardedIndex CAS 作用域；O-1/O-2 已修/缓解；多写者不承诺）」；新增 C-AD-19 行；topology §10.6 补输出/判据/证据落点；tasks §2 WP-07 行更新。**但主线程只更新了 `tasks.md`，checklist/spec/topology 未同步。**

**判定：O-3 文本不够明确、不可直接注册；O-5 提案清楚但未执行。→ 观察项 O-R2-2 / O-R2-3。**

### 2.6 O-1..O-7 逐项处置核对

| O | 执行者声明 | 独立核对 | 结论 |
|---|---|---|---|
| O-1 | 已修（口径） | `row_version` 半成立；`generation` 半是内存态、文本绝对值/增量不一致 | **半修** → O-R2-1 |
| O-2 | 已缓解 + 残差 `W-WP07-DEFAULT-CAS` | `LOCK_ADDENDUM:23` 明示「默认路径多写者下可丢；单写者缓解；多写者不承诺」；`lock` 第二写者忙 | **处置成立**；但旧 RESULTS/CLOSEOUT 未加条件（O-R2-5） |
| O-3 | 提案交主线程（C-AD-19） | 文本有，但并发前提/21-41/root 定义不清；未注册 | **未闭合** → O-R2-2 |
| O-4 | 已修（人类裁决锁） | 代码 + 我方 lock/crash PASS | **成立** |
| O-5 | 提案交主线程 | tasks 已更新；checklist C-AD-15 仍「未测」、spec 仍旧式、topology 无 C-AD-19 | **未闭合** → O-R2-3 |
| O-6 | 已登记边界 | `LOCK_ROUND:38`/`LOCK_ADDENDUM:22-23` 明示作用域=`ShardedIndex` + storage journal；MemoryIndex 无 | **成立**；补 ShardedIndex 读侧也锁（O-R2-4） |
| O-7 | 快照 + 命名 | 快照存在；但证据 `argv`/`cmd.json` 指向 `D:\eureka_agent\landing\...`（`Test-Path=False`），实际脚本在 `test_reports/.../landing/...` | **部分成立** → O-R2-6 |

### 2.7 状态文档一致性（O-2/O-5 邻接）

- `RESULTS.md §5`、`CLOSEOUT.md §3`、`ledger.json.residuals` 仍把 **W-VERIFY-1 写成未闭合 → WP-08**；`tasks.md:62/143` 和 `20261115_..._单写者锁.md:14` 却写 **W-VERIFY-1 已修**。
- `RESULTS.md §4` 仍写「无静默丢写 ✅」，未附「单写者/CAS 作用域」条件；`CLOSEOUT.md §0` 仍写「WP-07 = 已闭合（限 C-AD-15 范围）」。
- 旧变更档 `20261115_模块14_WP07_多写者.md:62` 仍写 W-VERIFY-1 为残余，未标注被新变更档取代。

**判定：同一组包内存在**对同一状态的两套说法**（已修 vs 未闭合；无条件「无静默丢写」vs 单写者限定）。这是 HC-3/SC-3 的状态传递缺陷，不是假闭合（执行者没有用旧文档宣称整体闭合），但会误导下游。→ O-R2-5。

### 2.8 假闭合 / 自审替代检查

- 三叶分离：Leaf-1 实现 / Leaf-2 通道 A / Leaf-4 独立 harness；GL-C **未自扮 GN-004**，`CLOSEOUT §3` 明确「本组未自主发起 GN-004 → 主线程 / LAND-GN004」。
- 我方另写 harness（不复用 `LEAF1_LOCK_SMOKE.py` / `probe_wp07_lock.py` / `independent_lock_wm.py` 的断言），独立复算锁、崩溃、1e4、C-AD-15 半、W-VERIFY-1；结果与执行者**主结论一致**，并在 C-AD-15 generation 半发现新的证据缺口。
- **未发现假闭合、未发现自审替代**。但发现**证据链可复现性缺陷**（`argv` 指向不存在路径）和**状态文档不一致**；这两项不构成 SOFT_BLOCK，但必须修。

---

## 3. 结论等级与观察项

**等级 = 警示放行（CAUTION-PASS）。硬阻断：无。SOFT_BLOCK：无。**

判据核对（三触发）：
- **SB-A 方向偏离**：未见。仍在人类裁决的「强制单写者 + 显式 busy」轨道上。
- **SB-B 假闭合证据**：未触发。声称闭合的实体文件存在且非空；执行者主动披露 U-1/U-2/U-3、W-VERIFY-1、R4；我方复算主结论一致。C-AD-15 的 `generation` 半是**判据表述缺陷**，不是「测试输出与闭合声明矛盾且被掩盖」。
- **SB-C 批量模板化**：本组无 `[V]` 模板化确认记录。

| ID | 观察项 | 条件 | 证据 | 处置建议 |
|---|---|---|---|---|
| **O-R2-1** | C-AD-15「非恒真」的 `generation` 半不是独立真值；绝对值/增量文本不一致 | HC-1 / P4 / EC-3 / SC-3 | 我方 `crit`：applied=10、Δgen=10（丢 1 行仍过）、Δrv=9（能红）、重开 gen=1；`u0_anchor_index.py:1854/1095`；`LOCK_ADDENDUM:21` vs `LOCK_ROUND:45` | 统一文本：以 **持久化 `row_version` 增量**为承重非恒真判据；`generation` 只作诊断，删「独立真值」措辞；明确绝对值/增量与数据源（raw sqlite / `get_row_version`） |
| **O-R2-2** | C-AD-19 提案不可直接执行：并发前提与锁冲突、21/41 基线未钉、root 定义未定、未注册 | HC-1 / HC-2 / P4 / SC-3 | `WP07_OBSERVATIONS_DISPOSITION.md:18`；`checklist.md` 无 C-AD-19；`topology.md §10.6` 无；我方 `wverify1` 需关锁才复现 21/41 | 重写 C-AD-19：①明示「锁关闭/重载关闭反事实」为 RED 前提；②钉死 seed 数与空库=40；③root 定义为 per-shard/global 及 rowid replay 口径；④注册进 checklist + topology §10.6 + spec §13.5 |
| **O-R2-3** | O-5 未落地：checklist C-AD-15 仍「未测」；spec C-AD-15 仍旧恒真式；topology 无 C-AD-19/W-VERIFY-1 | SC-3 / HC-3 / EC-6 | `checklist.md:46`；`spec.md:483`；`topology.md:494-507`；`tasks.md:62/143` 已更新 | 主线程在 LAND-VERIFY 前同步三处；未同步前不得写 WP-07「已闭合/PASS」 |
| **O-R2-4** | `ShardedIndex` 无 read-only/无锁模式，第二个读者被 `IDX-E-BUSY` 排除 | EC-2 / HC-3 | `u0_anchor_index.py:940` 构造即取锁；lock 证据第二实例 busy；addendum 读侧只写「MemoryIndex 不锁」 | 要么补 read-only 模式，要么在契约/README 明示「index 读者不得与写者并发」；不要把它写成「只读不锁」的普遍结论 |
| **O-R2-5** | 组包状态文档互相矛盾：W-VERIFY-1「已修」vs「未闭合」；「无静默丢写 ✅」无作用域限定 | HC-3 / SC-3 / EC-6 | `RESULTS.md:59-64/72`；`CLOSEOUT.md:13/49`；`ledger.json:63`；`tasks.md:62/143`；两份变更档 | 以 LOCK_ROUND / 新变更档为准，给 RESULTS/CLOSEOUT/ledger/旧变更档加「已被锁轮取代」标注；「无静默丢写」统一改「单写者/CAS 作用域内」 |
| **O-R2-6** | 证据 `argv`/`cmd.json` 指向已不存在的根 `landing` 路径；复算命令不可直接重放 | EC-3 / D-T5 | `final/*/cmd.json`、`fast_run/*/cmd.json`、`full_1e4/adapter.log`、`heavy_case_last_run.snapshot.json` 均含 `D:\eureka_agent\landing\...`；`Test-Path=False`；实体脚本在 `test_reports/.../landing/...` | 在组包记录「证据生成时路径 → 当前路径」映射，或按当前路径重跑一轮；`approval_ref=LEAF4_VERIFY_INDEPENDENT` 改为可追溯的组契约/人类授权引用 |
| **O-R2-7** | W-VERIFY-1 已修但只在单片 MMR；WP-08 验证早于锁；多写者全局 root/2PC 仍未承诺 | HC-2 / SC-2 / EC-5 | `_reload_mmr` L1275/L1544/L1606；我方 RED 21/GREEN 41；`VERIFY_WP08.md §11/§12`；`RESULTS.md:35`；`LOCK_ROUND:17` | 保留「W-VERIFY-1 已修（单片 MMR）」限定；C-AD-19 文本补反事实前提；R4 继续挂 WP-08，不得写「多写者全局 root 安全」 |

---

## 4. 未独立验证项（不得伪装为已证伪）

1. **SMB/NFS 文件锁语义**：我方仅在 NTFS + `msvcrt` 上复算；网络共享盘的 `flock`/字节锁语义未测（承接 Leaf-1 R-3 / Leaf-2 U-4）。
2. **原始 SQLite 客户端绕过 advisory lock**：我方未测试「产品持锁时裸 sqlite 第二写者」；advisory lock 只约束协作写者，不约束任意 sqlite 客户端；这是设计边界，不是产品 bug，但「同一目录只允许 1 个写者」的措辞应加「协作写者」限定。
3. **WP-08 两写者场景的原始跨进程证据**：WP-08 的 RED/GREEN 证据在锁落地前取得；我方以「锁关闭」反事实独立复现 21/41，但未重跑 WP-08 原 harness 的跨进程组合（其 harness 现在需要改锁关闭）。
4. **1e5 / 1e6 / 1e7**：未跑；WP-08 声称 1e5 100000 / 2.13–2.14s，我未独立复算。
5. **`wm` 案（WP-08 水位对账）**：非 WP-07 核心，只核对证据存在与 PASS，未独立复算其 4 组 RED 的业务语义。
6. **`u0_anchor_index.py` L220–899 与 `storage.py` L690–1180**：未逐行通读；本审查结论仅覆盖锁/事务/MMR/CAS/计数相关区段。
7. **`heavy_case_lock` 当次持有**：快照 owner/elapsed 与证据一致，但我未复跑该锁；快照中的路径与 §2.8 同一漂移。
8. **「C-AD-15 合取式在其它丢写形态下是否恒红」**：我方只注入「跳过一次 row 更新」一种静默丢写；未穷举多片、删除、幂等重复等形态，故不宣称「C-AD-15 已全形态非恒真」，只宣称「`row_version` 半对本次丢写有区分力」。

---

## 5. 后续动作

**对 GL-C（须修正，不阻断继续）**

1. **O-R2-1**：把 C-AD-15 非恒真判据统一为「持久化 `row_version` 增量 == `applied_total`」为承重；`generation` 改称诊断量，删除「独立真值」；在 addendum/change doc/LOCK_ROUND/ledger 四处统一绝对值/增量与来源。
2. **O-R2-2**：重写 C-AD-19 文本（反事实前提、seed/空库口径、root 定义、证据路径），再交主线程注册；不要把当前文本直接写入 `.trae/specs`。
3. **O-R2-5**：给 `RESULTS.md` / `CLOSEOUT.md` / `ledger.json` / 旧变更档加「锁轮取代」标注；把「无静默丢写 ✅」改为「单写者/CAS 作用域内」。
4. **O-R2-6**：补证据路径映射或按当前路径重跑；`approval_ref` 改为组契约/人类授权可追溯引用。
5. **O-R2-4**：在 addendum/README 明示 `ShardedIndex` 读者也会被写锁排除；若需要并发读，另立 read-only 模式（不在本轮范围）。

**对主线程**

6. **O-R2-3（必须）**：在 LAND-VERIFY 前更新 `checklist.md` C-AD-15 状态；新增 C-AD-19 行；更新 `topology.md §10.6` 输出/判据/证据落点；更新 `spec.md §13.5` C-AD-15 口径。**未同步前不得在四锚写 WP-07「已闭合/PASS」。**
7. **O-R2-7**：接受「W-VERIFY-1 已修（单片 MMR）」但保留「多写者全局 root / 跨片 2PC 不承诺」；R4 继续挂 WP-08。

**对人类（价值判断 / 验收）**

8. 可接受：WP-07 的**运行时锁、显式 busy、只读 storage、崩溃释放、1e4=10000、W-VERIFY-1 单片修复**可采信；但「C-AD-15 已完全非恒真」「多写者 root/MMR 安全」不能据此宣称。
9. 需裁决：C-AD-19 的验收范围是「顺序两实例 + 锁关闭反事实」还是「真实多写者」；后者与当前单写者裁决冲突，须明确取舍。

---

## 6. 条件映射

| 条件 | 本次审查对应 |
|---|---|
| HC-1 目的闭合 | C-AD-15 的 `generation` 半不具独立真值（O-R2-1）；C-AD-19 未注册（O-R2-2） |
| HC-2 检查点分解 | 锁/崩溃/1e4/W-VERIFY-1 分解正确；O-3 未进 topology §10.6（O-R2-2） |
| HC-3 状态传递 | tasks 已更新，checklist/spec/topology 未同步；组包状态自相矛盾（O-R2-3/O-R2-5） |
| SC-1 价值闭合 | 方向未漂移：单写者 + 显式 busy + 不承诺多写者 root/2PC |
| SC-2 顺序约束 | WP-07→WP-08 顺序正确；但 WP-08 W-VERIFY-1 证据早于锁落地（O-R2-7 时序说明） |
| SC-3 未闭合标记 | W-VERIFY-1/ R4 显式未闭合；但 C-AD-15 的 `generation` 半未标「非独立」；O-5 未传播 |
| EC-1 恢复回滚 | 回滚方案在组契约 §1 / 变更档 §四写明 |
| EC-2 隔离边界 | 锁只约束协作写者；ShardedIndex 读者被排除（O-R2-4）；跨库 2PC R4 已登记 |
| EC-3 独立评测 | 三叶分离 + 我方独立复算；但证据 argv 路径漂移（O-R2-6） |
| EC-4 指令遵循补偿 | 组契约二选一机制报备；未改 WAL/NORMAL/public schema |
| EC-5 能力缺失升级 | 未跑 1e5/1e6/dev/live 均明示；未把 R4 写成已解 |
| EC-6 机向人解释 | CLOSEOUT/LOCK_ROUND 可读；但 RESULTS/CLOSEOUT/ledger 状态矛盾（O-R2-5） |
| EC-7 机向人请示 | GL-C 把 O-3/O-5 交主线程、未自裁写 `.trae/specs`，正确 |

---

## 7. 我方独立证据索引

- harness：`test_reports/f37/drift/anchor-discovery/gn004/WP07_R2/gn004_indep_wp07_r2.py`
- 子进程：`.../WP07_R2/gn004_lock_holder_r2.py`
- 运行：`run_id=20261116T013831Z_31712`，5 PASS / 0 其它，3.788s，`orphans=[]`
- 证据：`.../WP07_R2/evidence_r2/{lock,crit,wverify1,crash,scale}/**` + `summary.json`
- 关键 stdout：
  - `lock`：CUI-E-206 / IDX-E-BUSY；`read_only=true`，`writer_lock=null`
  - `crash`：child pid=8324；两码命中；child dead；reopen OK
  - `scale`：accepted=applied=raw live=raw leaf=10000，0.188s
  - `crit`：applied=10、Δgen=10、Δrv=9、reopen gen=1、reopen rv=9
  - `wverify1`：RED 21 / GREEN 41 / rows 41

---

## 8. task_id

- 本审查会话自身的 `task_id`：**由拉起方从 `task` 工具返回结果逐字捕获**（GN-004 会话内不可自报；不伪造）。
- WP-07 锁轮被审查叶（由 GL-C 逐字登记）：Leaf-1 `ses_e20086aceffeAnCgrQcjYCKMI1`；Leaf-2 `ses_e20019d72ffeqtFagOjCQM9q3y`；Leaf-4 `ses_e1ff96f24ffen28MmsVRym2s4l`。
- WP-08 W-VERIFY-1 交叉证据：Leaf-1 `ses_e20493941ffe8cefY5i493fXBT`；Leaf-4 `ses_e203ba6a6ffePSLPSCgWOH41ta`。
