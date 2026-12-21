# GL-C · WP-07（多写者）组级数据 / 证据

> **O-R3-5 修正（后加，2026-11-15）**：正文中「无静默丢写 ✅」「W-VERIFY-1 未闭合」需按现状读：
> - **「无静默丢写」作用域 = C-AD-15 / CAS 调用方 + 单写者（开锁）**，**不是无条件**、**不承诺多写者**。
> - **W-VERIFY-1 已于 WP-08 修复**（`_reload_mmr`）；其验收 = **C-AD-19**（顺序两实例 + 锁关闭反事实；`C_AD_19_RESULT.md`）。正文 §4 的「WP-08 首发」为历史状态。
> - 原始正文保留不改。

- 日期：2026-11-15
- 角色：GL-C 组级 lead
- 基线：`GL_C_WP07_GROUP_CONTRACT.md`（机制裁定 §2、API delta §4）
- 变更檔：`.trae/documents/20261115_模块14_WP07_多写者.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-07, topology.md §10.5, checklist.md C-AD-15}`
- 上游：WP-03 已闭合（Stage 2）；WP-02 持久化口径已闭合

---

## 1. 机制（已落地，二选一报备并留痕）

| 层 | 机制 | 关键实现 |
|---|---|---|
| CUI `cui/adapters/sqlite/storage.py` | 单写者 + `BEGIN IMMEDIATE` + `busy_timeout` | `_read_busy_timeout_ms`（env `CUI_SQLITE_BUSY_TIMEOUT_MS`=5000）；connect(timeout)+`PRAGMA busy_timeout`；`_begin()`→`BEGIN IMMEDIATE`；busy→`CuiError("CUI-E-206")`；不改 WAL/NORMAL/autocheckpoint/batch |
| HTM1 `u0_anchor_index.py` `ShardedIndex` | 版本列（内部 `row_version`）+ 立即事务承重 | 幂等迁移 `row_version`（不入 `ROW_FIELDS`）；每次行写 +1；`_existing` 读版本；`expected_versions` 写前 CAS（`IDX-E-CONFLICT`）；写块统一 `_write_txn`（`BEGIN IMMEDIATE`，busy→`IDX-E-BUSY`）；写事务内 `rowid DESC LIMIT 1` 刷新 `_seq`（解除单写者 seq 前提） |
| 计数 | C-AD-15 四计数（追加，不改既有键） | `apply_changes` 返回 `accepted/applied/explicitly_rejected/idempotent_duplicates` |

**留痕结论**：CUI=立即事务；index=版本列（+立即事务承重）。未改 `ROW_FIELDS` / `public/**` / WP-02 WAL/NORMAL / MMR peaks / 软删语义。

---

## 2. 通道 A（Leaf-2，F40 正式执行）

- F40：`run=20261115T141500Z_wp07_full`，`counts={PASS:6,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`，`exit_code=0`，`wall_actual_total=6.389s`；重活锁 PASS（elapsed 7.172s，锁已释放）；六案 `orphans=[]`。
- 证据：`impl/evidence_f40/20261115T141500Z_wp07_full/**`、`impl/results/**`、`impl/LEAF2_REPORT.md`。

| 案 | RED（反事实→AssertionError） | GREEN | 关键数字 |
|---|---|---|---|
| R1 naive RMW | `final==base+2` 失败 | `lost_update is True` | base1=base2=1、双方 success、**final=2（静默丢写被观测）** |
| R2 版本保护 20/20 | `final==applied-1` 失败 | 20/20 ∧ final==applied ∧ 守恒 | applied₁=20/applied₂=20；rejected=3；**accepted 43 == applied 40 + rejected 3**；final=40 |
| R3 争用显式 busy | `code !=` 期望 失败 | `IDX-E-BUSY` / `CUI-E-206` | index=IDX-E-BUSY、storage=CUI-E-206；`silent_success=false` |
| R4 kill/integrity | `after=="UNCOMMITTED"` 失败 | `after=="ORIG" ∧ integrity=="ok"` | `integrity_check=ok`；未提交不可见；损坏库可检出（判据非恒真） |
| R5 幂等重复单列 | `second.idempotent is False` 失败 | `idempotent ∧ seq 相等 ∧ 1 行` | first=false/second=true、seq 1/1、`journal_rows_for_key=1` |
| R6 规模 1e4 | `applied==n-1` 失败 | `accepted==applied==n ∧ rejected==0 ∧ count==n` | **accepted=applied=10000**、rejected=0、live count=10000、0.191s |

**C-AD-15 等式**：R2 `43==40+3`；R6 `10000==10000+0`；幂等重复单列（R5）。

---

## 3. 独立核验（Leaf-3，独立 harness，不复用 probe 断言）

- F40：`run=20261115T141957Z_31368`，`counts={PASS:7,...}`，`exit_code=0`，`wall_actual_total=5.383s`；`orphans=[]`；证据 `impl/verify/evidence_f40/20261115T141953Z_verify/**`、`impl/verify/independent_result.json`。
- 独立 DB 真值（raw sqlite，不经 index API）：两写者 20/20 → `applied_total=40`、`final_generation=40`、`final_row_version=40` ⇒ **零静默丢写**。
- naive 红先证独立复现：plain sqlite 两写者均报成功但 `final=1`（丢写）；product 不带 CAS 时 `applied=2/final_generation=2`（丢写）⇒ 判据有区分力；版本保护下 conflict=15/busy=0/attempts=55、final=40。
- busy：index 争用→`IDX-E-BUSY`、storage 争用→`CUI-E-206`，`silent_success=false`。
- kill：`integrity_check=ok`、before/after=ORIG、未提交不可见；故意损坏库可被检出。
- 1e4：accepted=applied=10000、rejected=0、独立 raw live count=10000、0.171s。
- WP-03 未破：公开投影键集严格==`ROW_FIELDS`（无 row_version）；insert/软删/硬删后 peaks 重载 root 不变；soft root==hard root。
- 代码事实与 Leaf-1/Leaf-2 自述**无矛盾**（`file:line` 见 `VERIFY_WP07.md §2`）。

---

## 4. 验收映射（C-AD-15）

| 判据 | 结果 |
|---|---|
| 无静默丢写 | ✅ 两写者 20/20；独立 `final_row_version=40==applied`；naive 反例证明判据有区分力 |
| 争用显式 busy | ✅ `IDX-E-BUSY` / `CUI-E-206`，无静默成功 |
| kill 后 `integrity_check=ok` | ✅ 未提交不可见；完整性判据可红 |
| `accepted==applied+explicitly_rejected`（幂等重复单列） | ✅ 43=40+3 / 10000=10000+0；幂等单列 |
| 两写者 20/20 | ✅ 通道 A + 独立核验双证 |
| naive RMW 反例红先证 | ✅ 通道 A + 独立核验双证 |

---

## 5. 新残余（独立核验发现，必须显式登记）

| ID | 残差 | 说明 | 去向 |
|---|---|---|---|
| **W-VERIFY-1** | 两写者并发时持久化 MMR 被**按实例覆盖**：persisted `leaf_count=21` vs 期望 `41`（1 insert + 40 applied 版本叶） | 行数据 `generation`/`row_version` 正确，**C-AD-15 不受影响**；但持久化 MMR/root 承诺在并发写者下**静默缺失另一写者 Leaf**（`_flush_shard` 只刷新 `_seq`，未重算/合并 MMR peaks） | **WP-08**（多写者 root 对账）；在此之前**不得**宣称「多写者下 root/MMR 承诺安全」 |
| R4（承接 GL-B） | `router.db` ↔ `shard_n.db` 跨库非原子（无 2PC） | 本叶未改 | WP-08 |
| WP07-BUSY | busy 超时默认 5000ms（env 可调） | 部署参数 | 运维 |
