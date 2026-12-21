# GN-004 独立审查 · WP-07（多写者）

- 日期：2026-11-15
- 审查角色：GN-004 独立审查（无知之幕；非实现者、非探针作者、非组 lead）
- 审查对象：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/**`（组契约 / RESULTS / CLOSEOUT / ledger / impl / impl/verify）+ 变更档 `.trae/documents/20261115_模块14_WP07_多写者.md` + 四锚 WP-07/C-AD-15 + 产品两文件代码事实
- 触发类型：关键检查点 / 收口前审查（对照计划基线 + 13 条件）
- 仪器判定（O1）：审查对象 = WP-07 执行产物与证据链；四锚作**基线**读取，非「审查 eureka spec 规划本身」→ 不加载 `G3-gn004-eurekaspec-review`（按 O1「只按审查对象判定」）

---

## 0. 结论（先行）

**警示放行（CAUTION-PASS）/ 无硬阻断 / 无 SOFT_BLOCK。**

- **C-AD-15 在其被证据支持的作用域内成立**：CAS 调用方在两写者下零丢写（我方独立复算亦成立），争用显式 busy，kill 后 integrity ok。
- **但 C-AD-15 的字面判据 `accepted==applied+explicitly_rejected` 无区分力**（我方实测：等式成立而增量已丢）。执行者已在 D-T1 部分披露，但结论写成「不影响 C-AD-15」——**影响的是判据有效性**，须补非恒真判据或改口径。→ 观察项 O-1
- **「无静默丢写」是无条件措辞，实际仅对传 `expected_versions` 的调用方成立**；默认路径（`expected_versions=None`，即现有全部调用方）仍可静默丢写。→ 观察项 O-2
- **W-VERIFY-1 成立（我方独立复现 21 vs 41）**，登记与禁令到位（未发现越界宣称）；但**缺判据 ID、未进 `topology.md §10.6`** → WP-08 闭合信号未预定义。→ 观察项 O-3
- **「单写者约束」无运行时强制**（无锁文件/互斥门），仅文档前提。→ 观察项 O-4
- 锚点状态传播两处缺口（`checklist.md` C-AD-15 仍「未测」；`topology.md §10.6` 未纳入 W-VERIFY-1）。→ 观察项 O-5
- 未发现假闭合、未发现自审替代（三叶工具独立 + 本次我方独立复算）；写面与纪律未见越界。→ 见 §2.6 / §3

> 一句话可复述：**WP-07 的「CAS 路径零丢写 + 显式 busy + kill 完整」可采信；但「多写者零静默丢写」与「root/MMR 多写者安全」都还不能宣称——前者取决于调用方传 CAS，后者是 W-VERIFY-1（丢 root 叶，行数据正确）。**

---

## 1. 读取实体（独立读取，未采信摘要）

### 1.1 计划基线（原文）

| 文件 | 读取内容 |
|---|---|
| `.trae/specs/f37-anchor-discovery/tasks.md` | §2 WP-07 行（L62）/ WP-08 行（L63）/ §2.5 W4 结果（L127–133）/ §3 台账口径 |
| `.trae/specs/f37-anchor-discovery/checklist.md` | §1 C-AD-15 行（L46，状态仍「未测」）、C-AD-14/16/18 行、§2 通道 A/B 纪律、§9.2 WP-03 收口与 WP-07 gate allowed（L240） |
| `.trae/specs/f37-anchor-discovery/spec.md` | §13.5 C-AD-15 原文（L483：「多写者零静默丢写：`accepted==applied+explicitly_rejected`（幂等重复单列）」）+ 判定纪律（L488） |
| `.trae/specs/f37-anchor-discovery/topology.md` | §10.5 WP-07（L479–492，含**预定义证据落点**）、§10.6 WP-08（L494–507，**未含 W-VERIFY-1**）、依赖/波次/冲突边 |

### 1.2 上游已闭合（GL-B WP-03，全文）

- `landing/GL_B/WP03/GL_B_WP03_CLOSEOUT.md`（全 268 行）
- `landing/GL_B/WP03/RESULTS.md`（全 421 行，含 §5.1「mmr_state 单行、open 只加载 peaks」— W-VERIFY-1 的机理前提）
- `landing/GL_B/WP03/ledger.json`（全 106 行，`status=closed_stage2`、`wp07_gate.allowed_to_start=true`、`R4 owner=WP-07/08`）

### 1.3 WP-07 组包（全文）

`GL_C_WP07_GROUP_CONTRACT.md`（133 行）/ `RESULTS.md`（74）/ `GL_C_WP07_CLOSEOUT.md`（96）/ `ledger.json`（79）/ `impl/LEAF1_REPORT.md`（164）/ `impl/LEAF2_REPORT.md`（162）/ `impl/verify/VERIFY_WP07.md`（148）/ `impl/verify/independent_result.json`（174）/ `impl/probe_wp07.py`（798，全读）/ `impl/worker_wp07.py`（244，全读）/ `impl/verify/independent_wp07.py`（924，全读）/ `impl/results/*.json`（R1/R2/R6 样本 + R2 全套计数）/ `impl/verify/results/*.json`（naive/twowriter/busy/kill/wp03）/ `impl/evidence_f40/**/summary.json`、`03_.../cmd.json`、`orphans.json`

### 1.4 变更档

`.trae/documents/20261115_模块14_WP07_多写者.md`（65 行；frontmatter `status: 已完成`、四章 + §五 结果回填；L57 明示「未做 GN-004，故不置已关闭」）

### 1.5 产品代码（只读原文）

- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`：L45–165、L190–349（`_read_busy_timeout_ms` / open / `_begin` / `_commit_pending`）
- `modules/模块0_核适配层/u0_anchor_index.py`：L88–167（常量/ROW_FIELDS）、L494–523（`_normalize_row`）、L640–699（MemoryIndex.apply_changes 返回面）、L864–905（构造）、L895–1074（`_connect` / `_write_txn` / `_open_shard`）、L1118–1135（`_next_seq`）、L1163–1291（`_existing` / `_persist_peaks` / `_append_versions` / `_upsert_batch`）、L1330–1377（`_delete_batch`）、L1379–1455（`_check_expected_versions` / `_flush_shard`）、L1457–1635（upsert/delete/apply_changes/get_row_version）、L1637–1696（读投影）
- `public/schema/anchor/anchor_record.schema.json`（确认无 `row_version`）
- grep：`row_version|IDX-E-BUSY|IDX-E-CONFLICT|WP-07` 全域 → 仅命中上述两产品文件；`single.?writer|flock|lock_file|O_EXCL` → **无运行时单写者强制**

### 1.6 我方独立复算（新增证据，非采信执行者）

- 探针（本审查自写，非执行者产物）：`gn004/WP07/gn004_indep_wp07.py`
- 执行：F40 唯一入口 `test_entry_adapter.py`，`run_id=20261115T145803Z_30400`，`counts={PASS:1}`，`exit 0`，`total_wall=0.565s`，`orphans` 九件套齐全，`creationflags` 经适配器（无窗）
- 结果：`gn004/WP07/evidence_f40/gn004_wp07/gn004_indep_wp07/stdout.log`
- 我方运行**未写产品树**：`modules/模块0_核适配层/__pycache__` mtime = 17:03（早于本次 22:58），无新增 pyc

---

## 2. 核心证据

### 2.1 机制落地（代码事实，独立核对，与 Leaf-1/Leaf-3 自述无矛盾）

| 断言 | 事实（file:line） | 判定 |
|---|---|---|
| CUI `_begin()` = `BEGIN IMMEDIATE` | `storage.py:309`；busy→`CUI-E-206` `:312-313`；COMMIT busy 同 `:335-336` | ✅ |
| CUI busy_timeout 可配 | `_read_busy_timeout_ms:77-91`（默认 5000，非法/负回默认）；connect `:209/:222`；PRAGMA `:220/:225` | ✅ |
| WP-02 冻结参数未动 | WAL `:211/223`、`synchronous=NORMAL :212`、`wal_autocheckpoint=0 :217`、batch `:54/:66-74` | ✅ |
| index 写事务统一 | `_write_txn:926-967`（BEGIN IMMEDIATE `:936`，busy→`IDX-E-BUSY` `:938-939/:959-960`）；写点 `:899/:972/:1033/:1143/:1423/:1484`；`with conn:` 仅存注释 | ✅ |
| `row_version` 内部列 | CREATE `:978-979`；幂等 ALTER `:988-993`；`ROW_FIELDS:136-147` **不含**；读投影 `:1647/:1684-1690` 未选该列 | ✅ |
| 每次行写 +1 | light `:812`、full `:1269`、soft-delete `:1361`；insert 默认 0 | ✅ |
| CAS 写前 fail-closed | `_check_expected_versions:1379-1405`（raise `:1401-1405`）；`_flush_shard` 内写前调用 `:1431-1436`；upsert/apply_changes 下传 `:1457-1476/:1504-1512` | ✅ |
| seq 写事务内刷新 | `_flush_shard:1427-1430`、`delete:1486-1489`；`_next_seq:1118-1121` 语义正确（不重号） | ✅ |
| MMR 持久化为**单行覆盖** | `_persist_peaks:1194-1199`（`INSERT OR REPLACE INTO mmr_state ... self._mmr[shard_id]`）；open 只 from_peaks `:1046-1050` | **W-VERIFY-1 机理确认** |
| 四计数 | `apply_changes` 返回追加 `:1608-1617`；**`accepted=applied=processed`、`explicitly_rejected=0` 为构造赋值** | 见 O-1 |
| MemoryIndex 未改 | `apply_changes:650-698` 返回仅 `processed/delta/validated`（**无四计数、无 expected_versions**） | 见 O-6 |
| 无单写者运行时强制 | 全域无锁文件/独占门；「single-writer」仅出现在注释 `:1209`、`storage.py:17/:336` | 见 O-4 |

### 2.2 C-AD-15 通道 A（Leaf-2，F40 正式执行）

- `summary.json`：`run_id=20261115T141420Z_27704`（目录标签 `20261115T141500Z_wp07_full`）、`counts={PASS:6,FAIL:0,...}`、`exit_code=0`、`wall_actual_total=6.389s`、`approved_overrun=true` + `approval_ref=GL_C_WP07_GROUP_CONTRACT_sec6_whole_le_300`（whole=300s 未超 §4.13 的 >5min 门）。
- 每案九件套存在；`cmd.json.creationflags=134217728`（`0x08000000` CREATE_NO_WINDOW）✅；`orphans.json.orphans=[]` ✅。
- R1（naive RMW，真实两进程 pid 13536/9708）：两方 `base=1`、均 `success=true`、各返回 `accepted=1 applied=1 rejected=0`、`final=2` → **静默丢写被观测**；RED `assert final==base+2` 抛 AssertionError ✅。
- R2（两写者 20/20，子进程 32372/1696）：`applied_1=20 applied_2=20`、`calls 22+21=43`、`rejected 2+1=3`、`final=40`；RED `assert final==applied-1` 抛错 ✅。
- R3：index 争用→`IDX-E-BUSY`、storage 争用→`CUI-E-206`，`silent_success=false` ✅。
- R4：kill 持未提交写事务的 worker（pid 7088）→ `integrity=ok`、`after=ORIG`、`uncommitted_visible=false`；另建故意损坏库→`integrity_check` 非 ok（判据可红）✅。
- R5：同 `idempotency_key` 二次 `idempotent=true`、`seq` 相等、`journal` 单行 ✅（**storage 层**）。
- R6：1e4 → `accepted=applied=10000`、`rejected=0`、live count 10000、0.191s ✅。

### 2.3 独立核验（Leaf-3）与 **我方独立复算**

- Leaf-3（F40 `run_id=20261115T141957Z_31368`，`PASS:7`，5.383s）：raw sqlite 真值 `final_generation=40` 且 `final_row_version=40`；`conflict_total=15`；persisted `mmr_leaf_count=21` vs 期望 41；并主动披露 D-T1（等式结构性）与 D-T4（`go` 握手不强制重叠）。判据 `_decide` 在 selfcheck 失败→`UNDECIDABLE`、RED 未红→`UNDECIDABLE`，纪律正确。
- **我方复算（`20261115T145803Z_30400`，32 行 stdout，见附录 A）**：
  - A（CAS 两写者 20/20）：`applied_1=20 applied_2=20 applied_total=40`，`conflict_total=1`，raw 真值 `generation=40`、`row_version=40`、`integrity_check=ok` → **零丢写（CAS 路径）独立成立**。
  - A 同时读到 `mmr_state.leaf_count=21`，期望 `1+40=41` → **W-VERIFY-1 由我方独立复现**（非采信执行者）。
  - B（**不传** `expected_versions`，两写者各读 `base=0` → 写 `base+1`）：两方各返回 `accepted=1 applied=1 rejected=0`，`accepted_total=2 == applied_total 2 + rejected 0`（**C-AD-15 字面等式成立**），而 `final_generation=1`（`base+applied=2`）→ **一次静默丢写与 C-AD-15 等式同时成立**；`final_row_version=2` 证明版本列本身工作正常。

### 2.4 W-VERIFY-1（成立，且机理比「登记文字」更明确）

- 现象：两写者后持久化 `mmr_state.leaf_count=21`，行真值导出应 `1 insert + 40 版本叶 = 41`。
- 机理（代码事实）：`_persist_peaks` 以**本实例内存 MMR** 整体 `INSERT OR REPLACE` 单行；内存 MMR 只在 open 装载、只追加本实例叶；`_flush_shard` 只刷新 `_seq`，**不重载/合并** MMR → 后提交者覆盖前者叶。
- 性质：**行数据正确、root/MMR 承诺静默不完整**；且因「peaks-only、历史叶不保留」，一旦被覆盖，后续 append 会继续构建在同实例基线上 → **承诺与行历史永久分叉，且无法从行恢复版本叶历史**（GL-B 已登记 `R-WP03-COMPACT/MRR 历史处理`）。
- 登记与禁令：`RESULTS.md §5` / `CLOSEOUT.md §3` / `ledger.json residuals` / 变更档 §五 均写「未解前不得宣称 root/MMR 多写者安全」→ **未发现越界宣称** ✅。
- 缺口：`topology.md §10.6`（WP-08 结构/判据/证据落点）**未纳入** W-VERIFY-1；`checklist.md` **无对应 C-AD 判据** → **闭合信号未预定义**（P4/HC-1/HC-2）。

### 2.5 写面 / 纪律

- 组包声明写面：两产品文件 + 变更档 + `landing/GL_C/WP07/**`；仅产品两文件与变更档含 WP-07 痕迹（grep 证据）；`runtime.py/tree.py/nodes.py` 无 WP-07 标记。
- `public/schema/anchor/*` 无 `row_version`（契约未动）；`ROW_FIELDS` 未改。
- 未跑 1e6/1e7/dev/live、未重启核桥、未 pip：与组包自述一致；F40 两轮 `approved_overrun` 均 ≤300s（未触 >5min 人类授权门）。
- **证据指针缺陷**：Leaf-2 引用的 `test_reports/_harness/heavy_case_last_run.json` 是可变单例，**现已被他路 `GL-A-WP09-L4`（22:50）覆盖**（status=PASS / owner=GL-A-WP09-L4 / elapsed 52.481s）→ 该指针已不能支持 WP-07 的 7.172s 锁声明（D-T5 stale evidence）；事实未必有误，但证据链断开。

### 2.6 假闭合 / 自审替代检查

- 三叶分离（Leaf-1 实现 / Leaf-2 通道 A / Leaf-3 独立 harness，未复用 probe 断言）；GL-C **未自扮 GN-004**，在 CLOSEOUT §3 显式登记「本组未自主发起 GN-004 → 主线程/LAND-GN004」✅。
- 本次 GN-004 = 组织级独立面，且**做了执行者未做的独立复算**（新 harness、新证据、新 run_id）。
- 结论：**未发现假闭合、未发现自审替代**。但见 O-1/O-2（判据与措辞）与 O-5（锚点未传播）。

---

## 3. 结论等级与观察项

**等级 = 警示放行（CAUTION-PASS）。SOFT_BLOCK：无。**

判据核对（三触发）：SB-A 方向偏离——未见（仍在「单写者 + 立即事务/版本列」轨道）；SB-B 假闭合证据——声称闭合的实体文件不缺失/不空，且执行者主动披露 D-T1 与 W-VERIFY-1，未见「测试输出与声明矛盾而被掩盖」；SB-C 模板化确认——本组无 `[V]` 模板化确认记录。故不触发 SOFT_BLOCK。

| ID | 观察项 | 条件 | 证据 | 处置建议 |
|---|---|---|---|---|
| **O-1** | **C-AD-15 字面判据恒真**：`accepted==applied(+rejected)` 在「已丢一次增量」的用例里同样成立（我方 B 案：2==2+0，`final_gen=1`）；产品侧 `accepted=applied=processed`、`rejected=0` 是构造赋值 | HC-1 / P4 / EC-3 / SC-3 | 我方 stdout §B；`u0_anchor_index.py:1608-1617`；Leaf-3 `VERIFY_WP07.md §4.1`（D-T1） | C-AD-15 增补非恒真判据（`final_generation==applied_total` ∧ `final_row_version==applied_total`，并声明「仅对 CAS 调用方」）；或把「多写者零丢写」改写为「CAS 调用方零丢写」。**不得以等式作为唯一闭合信号** |
| **O-2** | **「无静默丢写」措辞超出证据**：默认路径（`expected_versions=None`，即现有全部调用方）仍可静默丢写 | HC-1 / EC-5 / SC-3 / P3 | 我方 B 案；R1 两进程返回 `accepted=1 applied=1` 而 `final=2`；`apply_changes:1512` 默认 None；`_flush_shard:1431` 仅在非空时校验 | RESULTS §4 / tasks.md WP-07 行 / 变更档加条件限定；或单列残差（如 `W-WP07-DEFAULT-CAS`）判定「多写者部署必须全调用方传 CAS」 |
| **O-3** | **W-VERIFY-1 无判据 ID、未进拓扑**：已登记为 WP-08 首发，但 `topology.md §10.6` 输出/判据/证据落点未含该项；checklist 无对应 C-AD | HC-1 / HC-2 / P4 / SC-3 | `topology.md:494-507`；`tasks.md:63`（已写「W-VERIFY-1 首发」）；`checklist.md` 无该判据 | WP-08 启动前**预注册判据**（建议 C-AD-19：两写者后 persisted `leaf_count/root` == 行真值导出；RED=复现 21 vs 41；GREEN=相等且重载一致），并更新 §10.6 输出/证据落点 |
| **O-4** | **「单写者约束」无运行时强制**：无锁文件/互斥门，仅文档前提；两进程可同时写同一索引（我方 A/B 均如此） | EC-2 / HC-2 | grep 无 flock/lock_file/O_EXCL；`u0_anchor_index.py:1209` 仅注释 | WP-08 或运维裁定：强制单写者（进程级互斥/端口式所有权）**或**修复多写者承诺；在此之前不得把「单写者」当已成立事实 |
| **O-5** | **锚点状态未传播**：`checklist.md` C-AD-15 仍「未测」，与 tasks/CLOSEOUT 的 PASS 冲突；`tasks.md §2` 标题仍「全部未开始」 | SC-3 / HC-3 / EC-6 | `checklist.md:46`；`tasks.md:50` vs `:62` | 主线程在 LAND-VERIFY 前更新（写面禁写属组/叶，非其越界） |
| **O-6** | **API/判据可观测性不完整**：四计数与 `expected_versions` 仅在 `ShardedIndex`；`open_index(0)`→`MemoryIndex` 无四计数、无 CAS；幂等单列仅在 storage journal 层（索引层重复 apply 会再计 accepted 并追加版本叶） | HC-1 / EC-3 | `MemoryIndex.apply_changes:698`；`storage.py:480-495` | 记录为已知边界；若 C-AD-15 被下游当通用契约，须注明「ShardedIndex + storage 层」适用面 |
| **O-7** | **证据命名/ID 漂移**：`topology §10.5` 预定义 `impl/wp07/` 九件套 + `two_writer_20.json`/`naive_rmw_red.json`/`integrity_check.json`/`busy_events.json`；实际为 `impl/results/<stamp>_R*.json` + `evidence_f40/**`（语义等价）；RESULTS 引「run=目录标签」而 summary 真 `run_id` 不同；重活锁指针被覆盖（§2.5） | HC-3 / EC-3（可复核性） | `topology.md:491`；`summary.json.run_id=20261115T141420Z_27704` | 按「命名差异（功能等价）不触发 SOFT_BLOCK」记观察；建议 WP-08 起按四锚命名，并在组包内留存当次重活锁快照 |

---

## 4. 未独立验证项（不得伪装为已证伪）

1. **kill 后 integrity**：我**未复跑**；依据 = 两套 harness 独立结果一致（`kill.json` / R4）+ 代码事实（WAL + 立即事务 + 回滚）+ 我方 A 案 `integrity_check=ok`。→ 结论为「采信执行者 + 我方部分佐证」，非我方独立复算。
2. **93 tests / 11 脚本回归、冒烟 5/5、WP-03 9/9**：Leaf-1 自述，我未复跑（属实现叶轻量回归）。我方以代码事实（`ROW_FIELDS`、读投影、MemoryIndex 签名）独立佐证「公开投影未变」，但**未复算回归通过数**。
3. **1e4 性能 0.17–0.19s**：未复算；仅核对两套 harness 数字一致。
4. **两写者 20/20 的跨进程维度**：我方与 Leaf-3 均为「同进程两线程 × 各自实例/连接」；**跨进程仅由 Leaf-2 子进程覆盖**。我方 A 案证明「独立连接 + 独立内存 MMR」下的行为，不替代跨进程采样。
5. **W-VERIFY-1 的修复成本/可行性**：我只指出「`_flush_shard` 内刷新 mmr_state」与既有 `_seq` 刷新同构，**未测量**_from_peaks 重建/合并的时延与 1e4 Δ 影响，不得据此宣称修复廉价。
6. **`heavy_case_lock` 当次持有**：引用文件已被他路覆盖，无法回溯确认 WP-07 轮次的锁持有（见 §2.5）。
7. **`independent_result.json` 的 `soft_delete_root_equals_hard_delete_root` 字段**：代码内**无该断言**，是 JSON 层后置比较；其值（`6ce65673…`）与测量一致，但属「数据巧合性一致由人工转录」，非代码判据。

---

## 5. 后续动作

**对执行者 / GL-C（须修正，不阻断继续）**

1. C-AD-15 口径修正（O-1）：落一条非恒真判据 + 明确「CAS 调用方」作用域；`RESULTS §4`「无静默丢写 ✅」加条件。
2. O-2 残差登记：默认路径（无 `expected_versions`）静默丢写为已知边界，交 WP-08/运维裁定「多写者部署是否强制 CAS」。
3. O-7：按四锚命名补齐或回写四锚；组包内保存重活锁当次快照（不引用可变单例）。
4. 变更档保持 `已完成`、不置 `已关闭`（本审查为警示放行；关闭需人类/主线程确认与 GN-004 链路留痕）。

**对主线程**

5. O-5：更新 `checklist.md` C-AD-15 状态与 `tasks.md §2` 陈旧标题。
6. O-3：**WP-08 首发 W-VERIFY-1 可以，但必须先预注册判据并更新 `topology.md §10.6`**；否则「已登记」会在 WP-08 内退化为「已提及即已处理」。若 WP-08 关键路径吃紧，可由主线程/人类裁定单列 WP（范围取舍归人）。
7. O-4：决定「强制单写者」还是「修复多写者承诺」——这是架构/运行前提取舍，**属人类与主线程裁决**，不由审查代裁。

**对人类（价值判断 / 验收）**

8. 可接受：WP-07 在其声明作用域（CAS 调用方 / 单写者前提）内的结论可采信；`W-VERIFY-1` 与 O-2 未闭合前，**不得对外宣称「多写者下 root/MMR 安全」或「多写者默认零丢写」**。

---

## 附录 A · 我方独立复算输出（原文）

```json
{
  "probe": "gn004-independent-wp07",
  "checks": {
    "A_cas_twowriter": {
      "applied_1": 20, "applied_2": 20, "conflict_total": 1, "busy_total": 0,
      "applied_total": 40, "per_call_ok": true, "threads_alive": [false, false],
      "errors": [],
      "truth": {"generation": 40, "row_version": 40,
                "mmr_leaf_count": 21, "integrity_check": "ok"},
      "mmr_expected_leaf_count": 41
    },
    "B_no_cas_rmw": {
      "base_1": 0, "base_2": 0, "accepted_total": 2, "applied_total": 2,
      "rejected_total": 0, "counters_identity_holds": true,
      "final_generation": 1, "final_row_version": 2, "errors": []
    }
  },
  "observations": {
    "criterion_identity_holds_while_increment_lost": true,
    "mmr_leaf_count_persisted": 21, "mmr_leaf_count_expected": 41,
    "mmr_complete": false
  },
  "status": "PASS"
}
```

- 证据根：`gn004/WP07/evidence_f40/gn004_wp07/**`（`summary.json` / `cmd.json` / `orphans.json` / `preflight.json` / `resources.json` / `time_wall.json` / `stdout.log` / `stderr.log` / `progress.txt`）
- 探针源码：`gn004/WP07/gn004_indep_wp07.py`（80s 代码级 deadline / 30s step / finally 清理 / `sys.dont_write_bytecode`）

## 附录 B · 条件映射

| 条件 | 本次审查对应 |
|---|---|
| HC-1 目的闭合 | C-AD-15 字面判据恒真（O-1）；「多写者零丢写」目的未在默认路径闭合（O-2）；W-VERIFY-1 无判据（O-3） |
| HC-2 检查点分解 | WP-07 机制三项（立即事务/版本列/seq 刷新）分解正确；W-VERIFY-1 未被分解进 WP-08 结构面 |
| HC-3 状态传递 | ledger/tasks 已传播；checklist/topology 未传播（O-5/O-3） |
| SC-1 价值闭合 | 方向未漂移（仍守「单写者 + 显式 busy」，未偷偷改 WAL/NORMAL/public schema） |
| SC-2 顺序约束 | WP-03→WP-07 前置成立（GL-B `wp07_gate.allowed`）；WP-07→WP-08 顺序正确 |
| SC-3 未闭合标记 | W-VERIFY-1 显式未闭合 ✅；O-2 的默认路径静默丢写**未标**为未闭合 ❌ |
| EC-1 恢复回滚 | 回滚方案（仅单进程 / 隔离坏库）在组契约 §1 写明 |
| EC-2 隔离边界 | 「单写者」无运行时边界（O-4）；跨库非原子 R4 已登记 |
| EC-3 独立评测 | 两套独立 harness + 我方独立复算；D-T1/D-T4 自检纪律正确 |
| EC-4 指令遵循补偿 | 二选一机制报备并留痕（组契约 §2） |
| EC-5 能力缺失升级 | 未声称做过未做的事（1e6/dev/live 均明示未跑）；O-2 属「能力边界未升级为条件声明」 |
| EC-6 机向人解释 | CLOSEOUT/RESULTS 可读、三值标注基本到位 |
| EC-7 机向人请示 | GL-C 未自裁扩范围（root/MMR 未解 → 闸门包），正确 |
