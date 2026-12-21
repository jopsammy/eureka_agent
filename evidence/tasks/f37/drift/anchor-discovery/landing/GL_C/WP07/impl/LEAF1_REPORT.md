# GL-C · WP-07 · Leaf-1 实现报告（storage 立即事务 + index 版本列）

- 日期：2026-11-15
- 角色：Leaf-1（实现叶；只做实现与轻量冒烟，**不做独立核验、不写收口结论**）
- 组契约：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/GL_C_WP07_GROUP_CONTRACT.md`（§2 机制裁定 / §4 API delta）
- 变更档：`.trae/documents/20261115_模块14_WP07_多写者.md`（lead 已写，本叶未改）
- 上游：`landing/GL_B/WP03/GL_B_WP03_CLOSEOUT.md`（WP-03 已闭合 Stage 2；不回退 soft delete/peaks/契约）
- 四锚读取：已读 `tasks.md §2 WP-07` / `topology.md §10.5` / `checklist.md C-AD-15` 原文段落 + 组契约 + 变更档 + WP-03 收口；未做整份 `spec.md` 通读（不属本叶 brief 要求）。

> 本报告只陈述实现与轻量冒烟事实；**不宣称闭合 / 不宣称通过验收**。C-AD-15 最终判据归 Leaf-2（通道 A）+ Leaf-3（独立核验）。

---

## 1. 改动文件与函数（file:line）

### A. `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

| 位置 | 改动 |
|---|---|
| `:55` | 新增 `_DEFAULT_BUSY_TIMEOUT_MS = 5000` |
| `:77` | 新增 `_read_busy_timeout_ms()`（env `CUI_SQLITE_BUSY_TIMEOUT_MS`，默认 5000，非法/负值回默认） |
| `:94` | 新增 `_is_busy_error(exc)`（`locked`/`busy` 判定） |
| `:152` / `:194` | `__init__` 与 `open()` 读取 `self._busy_timeout_ms` |
| `:209` / `:222` | durable / legacy `sqlite3.connect(db_path, timeout=ms/1000)` |
| `:220` / `:225` | durable / legacy `PRAGMA busy_timeout=<ms>` |
| `:302` | `_begin()`：`BEGIN` → **`BEGIN IMMEDIATE`**；`OperationalError` 且 locked/busy → `CuiError("CUI-E-206")`，其余保持 `CUI-E-200` |
| `:320` | `_commit_pending()`：COMMIT 的 locked/busy → 显式 `CUI-E-206`（先 ROLLBACK），其余保持 `CUI-E-201` |

未改：WAL / `synchronous=NORMAL` / `wal_autocheckpoint=0` / `cache_size` / batch 参数；`append_journal` 幂等逻辑保持不变。

### B. `modules/模块0_核适配层/u0_anchor_index.py`（只改 `ShardedIndex`；`MemoryIndex` 未动）

| 位置 | 改动 |
|---|---|
| `:96` / `:97` | 新增 `IDX_E_BUSY` / `IDX_E_CONFLICT`，并加入 `__all__` |
| `:101` / `:105` / `:118` | 新增 `BUSY_TIMEOUT_ENV` / `_read_busy_timeout_ms()` / `_is_busy_error()` |
| `:911` | `_connect`：`timeout=ms/1000`、`isolation_level=None`、`PRAGMA busy_timeout=<ms>`（`ANCHOR_INDEX_BUSY_TIMEOUT_MS`，默认 5000） |
| `:927` | 新增 `_write_txn(conn)` 上下文管理器：`BEGIN IMMEDIATE`/COMMIT/ROLLBACK；BEGIN/COMMIT 的 locked/busy → `IDX-E-BUSY` |
| `:899` / `:972` / `:1033` / `:1143` / `:1423` / `:1484` | 全部写块由 `with conn:` / `with self._router:` 改为 `with self._write_txn(...)`（router 建表、`_open_shard` 建表+迁移、legacy MMR 重建、`_flush_router`、`_flush_shard`、`delete`）——因 `isolation_level=None`，漏改任何一处即退化为 autocommit |
| `:979` / `:990-992` | `_open_shard`：CREATE TABLE 含 `row_version`；`PRAGMA table_info` 幂等 `ALTER TABLE ... ADD COLUMN row_version INTEGER NOT NULL DEFAULT 0`（在 `deleted` 迁移之后）；**未进 `ROW_FIELDS`** |
| `:812` | `_UPDATE_LIGHT_SQL` 追加 `row_version = row_version + 1` |
| `:1269` | full UPDATE 追加 `row_version = row_version + 1` |
| `:1361` | soft delete UPDATE 追加 `row_version = row_version + 1`（physical 分支不变） |
| `:1163` | `_existing` SELECT 追加 `row_version`，返回 6 元组；`:1247` 解包同步更新 |
| `:1379` | 新增 `_check_expected_versions(conn, ids, expected_versions)`（写前 fail-closed） |
| `:1407` | `_flush_shard`：写事务内、写前刷新本片 `_seq`（`SELECT seq ... ORDER BY rowid DESC LIMIT 1`）；新增 `expected_versions` 形参并在写前校验 |
| `:1457` | `ShardedIndex.upsert` 新增可选 `expected_versions` |
| `:1478` / `:1484` | `ShardedIndex.delete`：`_write_txn` 内写前刷新 `_seq` |
| `:1504` | `ShardedIndex.apply_changes` 新增可选 `expected_versions` 并下传所有 `_flush_shard` |
| `:1613` | `apply_changes` 返回 dict 追加 `accepted/applied/explicitly_rejected/idempotent_duplicates`（既有 `processed/delta/validated` 不变） |
| `:1619` | 新增 `get_row_version(anchor_id) -> int \| None`（soft-deleted 行返回其版本；不存在/物理删 → None） |

未改：`ROW_FIELDS`、公开读语义、MMR/peaks、软删语义、`MemoryIndex`。

---

## 2. 回归测试（模块14 目录内，轻量；未跑 1e6 / dev / live / pip）

命令（每脚本 `PYTHONDONTWRITEBYTECODE=1`、独立 `python`，驱动外层 90s/脚本墙）：

```
cd D:\eureka_agent\modules\模块14_崔判官系统
python test_wp2_journal_cas.py          -> rc=0  Ran 9   OK
python test_wp2_checkpoint_rollback.py -> rc=0  Ran 9   OK
python test_wp2_evidence.py            -> rc=0  Ran 7   OK
python test_wp2_scope_coexist.py       -> rc=0  Ran 7   OK
python test_wp3_cluster.py             -> rc=0  Ran 7   OK
python test_wp3_djct.py                -> rc=0  Ran 8   OK
python test_wp3_oid_cas.py             -> rc=0  Ran 10  OK
python test_wp3_rd.py                  -> rc=0  Ran 8   OK
python test_wp3_retention.py           -> rc=0  Ran 9   OK
python test_wp3_settings.py            -> rc=0  Ran 9   OK
python test_wp3_tree_journal.py        -> rc=0  Ran 10  OK
```

合计 **93 tests，0 fail**（11/11 脚本 rc=0，verdict=OK）。最慢单脚本 1.4s，全部 <30s。

> 说明：这些是 brief 指定的**轻量回归**（直接 `python` 执行）；属实现叶冒烟/回归，**不是 F40 唯一入口的正式闭合证据**。C-AD-15 正式执行（两写者 20/20、naive RMW 红、busy、kill/integrity、1e4）归 Leaf-2，独立复跑归 Leaf-3。

---

## 3. 冒烟（`impl/LEAF1_SMOKE.py`，代码级墙 120s/案，stall 30s）

命令：`python test_reports\f37\drift\anchor-discovery\landing\GL_C\WP07\impl\LEAF1_SMOKE.py`

```
PASS item1 open_index/ShardedIndex apply_changes (0.08s)
PASS item2 get_row_version insert/update (0.07s)
PASS item3 expected_versions stale -> IDX-E-CONFLICT (0.07s)
PASS item4 storage durable append_journal idempotent (0.02s)
PASS item5 contention -> explicit busy (IDX-E-BUSY/CUI-E-206) (0.56s)
SUMMARY: 5/5 passed
```

| # | 覆盖 | 结果 |
|---|---|---|
| 1 | `open_index(0)`→MemoryIndex 正常；`ShardedIndex` upsert/apply_changes 正常；`processed/delta` 不变；四个新计数键存在且 `accepted==applied==processed` | PASS |
| 2 | `get_row_version` insert=0、update=1；`get_anchor` 不含 `row_version`；不存在 → None | PASS |
| 3 | 陈旧 `expected_versions` → `IDX-E-CONFLICT`（行 body_hash/row_version 未变）；匹配 → 通过且版本 +1；`apply_changes` 陈旧同样拒绝 | PASS |
| 4 | storage durable `append_journal` 正常（seq=1）；同 `idempotency_key` 同 payload 重复 → `idempotent=True` | PASS |
| 5 | busy_timeout=150ms：index 持 `BEGIN IMMEDIATE` 时第二写者 `IDX-E-BUSY`；storage durable owner 持写锁时第二 `open` → `CUI-E-206`；均非静默成功 | PASS |

---

## 4. WP-03 语义不回归检查（`impl/LEAF1_WP03_CHECK.py`）

命令：`python test_reports\f37\drift\anchor-discovery\landing\GL_C\WP07\impl\LEAF1_WP03_CHECK.py`

```
PASS soft/hard root identical sha256:40b62d21...ede49d
PASS soft deleted row hidden
PASS soft deleted row keeps row_version
PASS hard deleted row has no row_version
PASS get_anchor projection == ROW_FIELDS (... 10 字段，无 row_version)
PASS range_query excludes soft-deleted ['a1','a3']
PASS range_query rows carry no row_version
PASS deterministic root (same ops)
PASS peaks reload keeps root
SUMMARY: 9/9 passed
```

结论：**未破坏 WP-03 语义/回归（No）**。证据：软删与硬删全局 root 逐字相同（删 = 每 id 一个 tombstone 叶，未受 `row_version` 影响）；公开投影严格等于 `ROW_FIELDS`；peaks 重载 root 不变；11 个回归脚本 93 tests 全 OK。

---

## 5. 偏离契约之处与理由

1. **CAS fail-closed 的原子粒度 = 单写事务（每片）**：`_check_expected_versions` 在该片 `BEGIN IMMEDIATE` 事务内、任何写入前执行，冲突则该片整体回滚无半写；**跨片原子性不在本叶**（WP-03/组契约已登记为残差 `R4`：`router.db`↔`shard_n.db` 无 2PC → WP-08）。未改变既有跨片非原子口径。
2. **expected_versions 覆盖所有 op 类型**：不仅 generic `_upsert_batch` 路径，`adds`/`light_updates`/`deletions` 也在写前校验（更严格、仍 fail-closed）；不存在的行为 insert，不判冲突（与「命中已存在行且版本不符才拒」一致）。
3. **`row_version` 同时写入 CREATE TABLE**（新库直接带列）+ `ALTER` 幂等迁移（旧库补列）：迁移仍按任务顺序在 `deleted` 之后；未进 `ROW_FIELDS`、不改公开 schema。
4. **非 busy 的 BEGIN/COMMIT 失败映射为 `IDX-E-SHARD`**：任务只规定 busy→`IDX-E-BUSY`；其余沿用既有显式错误码，不静默。
5. **storage 只读连接未设 busy_timeout**：任务限定 durable + legacy 写连接；只读连接不取写锁。

---

## 6. 未跑项与原因

| 项 | 原因 / 去向 |
|---|---|
| 两写者 20/20、naive RMW 红先证、kill 后 `integrity_check`、1e4 | Leaf-2 通道 A（探针 + F40），本叶不跑重活 |
| F40 唯一入口正式执行 / 独立复跑 | Leaf-2 / Leaf-3；本叶冒烟为轻量实现自检，不作闭合证据 |
| 1e5 / 1e6 / dev / live / 重启核桥 / pip | 组契约 §6 禁止或超本叶范围 |
| `spec.md` 整份通读 | 非本叶 brief；已读指定四锚段落 + 组契约 + 变更档 + WP-03 收口 |

---

## 7. 残留风险

- **多写者下 `_open_shard` 建表/迁移改用 `BEGIN IMMEDIATE`**：第二实例在首实例短暂持写锁时打开可能得到 `IDX-E-BUSY`（显式，非静默）；单写者无影响。
- **跨片 CAS 非原子**（沿用 R4，WP-08）：跨多片的 `expected_versions` 陈旧冲突可能已提交前序片；单行/同片 CAS 已 fail-closed。
- **idempotent_duplicates 计数恒 0**：契约要求成功路径为 0（幂等重复单列、不进 accepted）；该键目前恒 0 属预期（幂等重复由 storage 层 `idempotent=True` 单列）。
- busy 超时值可部署调（env，默认 5000ms）；低值在高争用下会更早显式失败。

---

## 8. 实际写过的路径（本叶自证）

1. `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`
2. `modules/模块0_核适配层/u0_anchor_index.py`
3. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/LEAF1_SMOKE.py`
4. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/LEAF1_WP03_CHECK.py`
5. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/LEAF1_REPORT.md`（本文件）

未写：`cui/core/runtime.py`、`cui/root/tree.py`、`cui/cbor.py`、`cui/root/nodes.py`、`public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/**`（含变更档）、根 `AGENTS.md`、`current-note.md`。
