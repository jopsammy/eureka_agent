# GL-C · WP-07（多写者）组级契约 / 基线（冻结 v1）

- 日期：2026-11-15
- 角色：GL-C 组级 lead（一致性与边界；本轮 WP-07，后续继续持有 WP-08）
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-07, topology.md §1.1/§3/§10.5, checklist.md C-AD-15}`
- 上游已闭合：WP-03（Stage 2：Δ≤8.0ms 让步；`landing/GL_B/WP03/{RESULTS.md,GL_B_WP03_CLOSEOUT.md,ledger.json}`）；WP-02（持久化口径）
- 变更档：`.trae/documents/20261115_模块14_WP07_多写者.md`
- 组包：`landing/GL_C/WP07/**`（本文件 + RESULTS/CLOSEOUT/ledger + impl/ 探针与证据）

---

## 1. 组级目标与判据（不可改）

| 项 | 内容 |
|---|---|
| 目标 | 多写者下**零静默丢写**；争用**显式 busy**；kill 后 `integrity_check=ok` |
| 验收 | **C-AD-15**：`accepted == applied + explicitly_rejected`（幂等重复单列）；**两写者 20/20 + naive RMW 反例红先证** |
| 依赖 | WP-03 sqlite schema + `apply_changes` 事务形状（冻结，不改）；WP-02 WAL/NORMAL 参数（**不得改**） |
| 回退 | 仅单进程（关闭多写者；争用显式 busy，不重试吞掉）；`integrity_check != ok` → 隔离该库并回 W4 检查点 |
| 规模 | **1e4 / 1e5；不跑 1e6；不跑 dev/live；不重启核/桥** |

---

## 2. 机制裁定（本叶报备并留痕；二选一）

> 四锚 §10.5：HTM1 `apply_changes` 写路径保护「版本列**或**立即事务，二选一须在本叶报备并留痕」。
> F8-G3：HTM1 行级「写者/版本」字段缺；若走版本号方案缺字段 ⇒ 退 `BEGIN IMMEDIATE + busy_timeout`（不阻塞 W4）。

**裁定（GL-C）：**

1. **CUI `cui/adapters/sqlite/storage.py`** → **单写者 + `BEGIN IMMEDIATE` + `busy_timeout`**（OQ-O/Q13 推荐 (a)）。
   - `_begin()` 由 `BEGIN` 改为 `BEGIN IMMEDIATE`；连接/PRAGMA 设置 `busy_timeout`（env `CUI_SQLITE_BUSY_TIMEOUT_MS`，默认 5000ms）。
   - 争用/`database is locked|busy` → **显式** `CuiError("CUI-E-206", ...)`（db_busy，503/backoff），**不得**被吞成成功或泛化成 `CUI-E-201`。
   - 幂等重复：沿用 `append_journal` 已有 `idempotency_key`（同键同 payload → `idempotent=True`，**单列**，不并入 accepted）。
   - **不改** WAL / `synchronous=NORMAL` / `wal_autocheckpoint` / batch 参数（WP-02 冻结）。

2. **HTM1 `modules/模块0_核适配层/u0_anchor_index.py`（`ShardedIndex.apply_changes`）** → **版本列**（+ 立即事务作为承重）。
   - 新增**内部**列 `row_version INTEGER NOT NULL DEFAULT 0`（幂等迁移 `PRAGMA table_info` + `ALTER TABLE`），**不进入 `ROW_FIELDS`** ⇒ 读输出/WP-03 语义不变。
   - 每次行写 `row_version = row_version + 1`（insert 默认 0）；新增诊断 `get_row_version(anchor_id)`。
   - 写事务统一 `BEGIN IMMEDIATE` + `busy_timeout`（env `ANCHOR_INDEX_BUSY_TIMEOUT_MS`，默认 5000ms）；`database is locked|busy` → 显式 `AnchorIndexError("IDX-E-BUSY", ...)`。
   - `apply_changes`/`upsert` 新增**可选** `expected_versions: Mapping[str,int] | None`（向后兼容，默认 None）：读到的行版本与期望不符 → **写前** fail-closed 抛 `AnchorIndexError("IDX-E-CONFLICT", ...)`（显式拒绝，不静默覆盖）。
   - `apply_changes` 返回 dict **追加**键（不改既有 `processed/delta/validated`）：`accepted / applied / explicitly_rejected / idempotent_duplicates`。成功路径 `accepted==applied`、`explicitly_rejected==0`；CAS 冲突/忙为显式异常（由调用方计入 rejected）。
   - **多写者 seq 正确性**：写事务（`BEGIN IMMEDIATE`）内以 `SELECT seq FROM anchors ORDER BY rowid DESC LIMIT 1`（O(1)，与 open 同法）在赋值前刷新本片 `_seq`，避免两进程在内存 `_seq` 上分配重叠 seq（WP-03 单写者前提由 WP-07 解除）。
   - **不改** `ROW_FIELDS`、`public/**` 契约、MMR/peaks 语义、软删语义。

> 若执行中发现版本列会触碰 `public` schema 或破坏 WP-03 回归 ⇒ **停手回闸门包**，不自裁改契约。

**留痕**：二选一结论 = 「storage.py 立即事务；index 版本列（+立即事务承重）」；理由：任务显式要求 index `apply_changes` 版本列，且内部列不进 ROW_FIELDS 不改公开 schema。

---

## 3. 写面（本组允许 / 禁止）

**允许写**：
- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`（GL-C 独占）
- `modules/模块0_核适配层/u0_anchor_index.py`（**仅**版本列/事务参数/计数器/诊断；不改 `ROW_FIELDS`）
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/**`
- `.trae/documents/20261115_模块14_WP07_多写者.md`

**禁止写**：
- `cui/core/runtime.py`、`cui/root/tree.py`、`cui/cbor.py`、`cui/root/nodes.py`（GL-A 正在用）
- `public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`
- HTM1 索引 schema 的公开字段（`ROW_FIELDS`）；WAL/NORMAL 参数

---

## 4. API delta（叶子必须严格照此实现；调用方只信这些）

`u0_anchor_index.py`：
```
IDX_E_BUSY = "IDX-E-BUSY"; IDX_E_CONFLICT = "IDX-E-CONFLICT"        # 新增常量并 __all__ 导出
ShardedIndex.get_row_version(anchor_id) -> int | None               # 新增诊断（不存在/已物理删 → None）
ShardedIndex.upsert(row, *, validate=True, expected_versions=None)  # 追加关键字参数
ShardedIndex.apply_changes(rows, deleted_anchor_ids, *, validate=False,
                           adds=None, light_updates=None,
                           expected_versions: Mapping[str,int] | None = None) -> dict
    # 返回：既有 processed/delta/validated 不变；追加
    #   accepted, applied, explicitly_rejected, idempotent_duplicates
apply_changes 中 expected_versions 命中已存在行且版本不符 → 写前 raise IDX-E-CONFLICT（无半写）
```

`storage.py`：
```
CUI_SQLITE_BUSY_TIMEOUT_MS（env，默认 5000）→ 连接/PRAGMA busy_timeout
_begin() => BEGIN IMMEDIATE；locked/busy => CuiError("CUI-E-206", ...)
append_journal 幂等：同 idempotency_key 同 payload => idempotent=True（既有，保持）
```

---

## 5. 红先证 / 并发注入设计（C-AD-15）

| 案 | RED（反事实，期望 AssertionError/显式拒绝） | GREEN（正向） |
|---|---|---|
| R1 naive RMW | 两进程各自「读 base → 睡 → 写回 base+1」，无版本/无立即事务 ⇒ final==1 且两方均报成功（静默丢写） | 版本列 CAS 或立即事务串行 ⇒ final==2，或后写方显式 `IDX-E-CONFLICT`/busy |
| R2 两写者 20/20 | 关闭保护（naive）⇒ 行数/计数缺 | 两写者各 20 轮 apply_changes，最终 `accepted==applied`（或 +显式 busy），无静默丢行 |
| R3 争用显式 busy | 无 busy_timeout 且持锁 ⇒ 异常被吞/静默 | 持锁时第二写者得到 `CUI-E-206` / `IDX-E-BUSY`，不静默 |
| R4 kill 后 integrity | 半写事务未回滚 ⇒ `integrity_check != ok` | kill 持有写事务的进程 ⇒ 重开 `PRAGMA integrity_check=ok` |

所有判据须**两跑制**（RED 期望失败 + GREEN 期望通过），并记录器械自检（观测动作确实发生）。

---

## 6. 时间墙 / 资源 / 纪律

- 单案 ≤120s；whole ≤300s；stall 30s；RSS<1GB；avail≥6144MB。
- **任何 >30s 重活 / 1e5 重构建** 必须持 `test_reports/_harness/heavy_case_lock.py`（acquire/preflight/Popen/finally release）。
- 一切正式执行经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`（`--case-timeout-s`/`--whole-timeout-s`）。
- 代理代码级时间墙；不弹窗（`CREATE_NO_WINDOW`/`windowsHide`）；不 pip；不跑 1e6。

---

## 7. 委派 / 台账（task_id 由拉起方逐字回填）

| 节点 | 角色 | 契约 | task_id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| GL-C | 组级 lead | 契约/整合/验收 | —（主线程已派） | 本文件 | 进行中 |
| Leaf-1 | 实现叶 | storage.py 立即事务 + index 版本列 + 冒烟 + WP-03 回归 | `ses_e207ae246ffemNIBZIYy1lXITw`（GL-C 从 task 结果逐字捕获） | `impl/LEAF1_REPORT.md` | 已完成（叶级；93 tests OK / 冒烟 5/5 / WP-03 9/9） |
| Leaf-2 | 通道 A 探针叶 | 两写者 20/20 + naive RMW 红 + busy + kill/integrity + F40/1e4 | `ses_e2075c7dbffexVghsbmuDLsQnd`（GL-C 从 task 结果逐字捕获） | `impl/LEAF2_REPORT.md` | 已完成（叶级；R2 43=40+3 / R6 10000=10000 / F40 6 PASS） |
| Leaf-3 | 独立核验叶 | 独立 harness 复跑 + 代码事实核对（不采信自述） | `ses_e206f6f58fferr95suUOe6c8KG`（GL-C 从 task 结果逐字捕获） | `impl/verify/VERIFY_WP07.md` | 已完成（独立；C-AD-15 PASS；发现 W-VERIFY-1） |

**依赖**：Leaf-1 → Leaf-2 → Leaf-3（串行；探针/核验依赖已落代码）。Leaf-3 与 Leaf-2 **工具独立**（不同 harness，不复用探针断言）。

---

## 8. 残差（已知，带去向）

| ID | 残差 | 去向 |
|---|---|---|
| **W-VERIFY-1** | 两写者并发持久化 MMR 被按实例覆盖（persisted `leaf_count=21` vs 期望 `41`）：行数据正确、C-AD-15 不受影响，但 root/MMR 承诺**静默缺失对方叶** | **已修（WP-08 `_reload_mmr`）；验收 = C-AD-19**（顺序两实例+锁关闭反事实；`C_AD_19_RESULT.md`）。仍不承诺真实并发多写者；R4 残差。（O-R3-5 注） |
| R4（承接 GL-B） | `router.db` ↔ `shard_n.db` 非原子（跨库无 2PC） | WP-08 |
| WP07-SEQ | 版本列/seq 为单库内保护；跨库原子性不在本叶 | WP-08 |
| WP07-BUSY | busy 超时值可按部署调（env）；默认 5000ms | 运维 |
