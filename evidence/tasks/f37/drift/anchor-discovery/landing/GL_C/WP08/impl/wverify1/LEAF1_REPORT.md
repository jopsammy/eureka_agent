# GL-C · WP-08 · Leaf-1 · W-VERIFY-1 实现报告（MMR 多写者持久化）

- 日期：2026-11-15
- 角色：**Leaf-1**（W-VERIFY-1 实现叶）；只做实现 + 冒烟，**不做独立核验、不写收口结论、不改其它文件**
- 组契约：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/GL_C_WP08_GROUP_CONTRACT.md`（§2 W-VERIFY-1、§3 写面）
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 原始发现：`landing/GL_C/WP07/impl/verify/VERIFY_WP07.md §6`（persisted `leaf_count=21` vs 期望 `41`）
- 召回：执行前已加载 `G0-zero-mask-meta-discipline-ritual`（叶角色，读 `references/leaf.md`）；结论待 Leaf-4 独立核验，本报告不宣称闭合

---

## 0. 结论先行（仅本叶范围）

- **W-VERIFY-1 修复已落地并通过本叶冒烟**（20/20 checks PASS）：两写者持久化 `leaf_count` = 并集 **41**，重开 root 与「单写者同序追加」**逐字一致**；RED 控制复现旧缺陷（**21**）。
- **单写者无回归**：fixed == old == **41**，root 一致。
- **软删未破**：软删写者亦在 `delete()` 事务内重载，删除后 persisted `leaf_count=22`（1 初始 + 20 + 1 tombstone），行物理保留 `deleted=1`，`get_anchor` 过滤。
- **不建议据此宣称「多写者下 root/MMR 承诺安全」**——按组契约 §1，仍需 Leaf-4 独立核验（独立 harness，不复用本叶断言）。

---

## 1. 改动（file:line）

文件：`modules/模块0_核适配层/u0_anchor_index.py`（**仅** MMR 重载/持久化；未动 `ROW_FIELDS` / 软删 / `apply_changes` 语义 / `row_version` / `expected_versions`）

| # | 位置 | 改动 |
|---|---|---|
| 1 | `_reload_mmr` **L1194-L1221**（新增方法） | 从 `mmr_state WHERE id=1` 读 `(leaf_count, peaks)`，用 `IncrementalMMR.from_peaks(_unpack_peaks(peaks), leaf_count=...)` 重建 `self._mmr[shard_id]`；无行 → `IncrementalMMR()`（空，leaf_count=0）。复用现有 `_unpack_peaks` / `IncrementalMMR`。 |
| 2 | `_flush_shard` **L1463**（`_seq` 刷新之后、任何写入之前） | `self._reload_mmr(conn, shard_id)`，使本事务追加到「已提交尾部」。 |
| 3 | `delete()` **L1525**（`_seq` 刷新之后、`_delete_batch` 之前） | `self._reload_mmr(conn, shard_id)`，tombstone 叶子同基准。 |

- **未改**：`_open_shard` 首次加载逻辑（保留）、`root_hash()` / `manifest()` 语义、`ROW_FIELDS`、`row_version` / `expected_versions`（CAS）、软删开关语义、peaks-only 表示。
- **机制**：重载发生在 `BEGIN IMMEDIATE` 写事务内（WP-07 立即事务），串行化保证重载读到「已提交尾部」→ 本实例 `INSERT OR REPLACE INTO mmr_state` 不再覆盖他人叶。单写者重载值 == 内存值（无行为变化）。

---

## 2. 验证（`impl/wverify1/LEAF1_SMOKE.py`，python 直跑，代码级时间墙 ≤120s/案）

运行：`python test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/wverify1/LEAF1_SMOKE.py` → **checks=20 passed=20 failed=0 / ALL CHECKS PASS**（每案 0.07–0.12s，远低于 120s）。

### 2.1 RED 先证（判据有区分力）

控制：`ShardedIndex._reload_mmr` 置为 no-op（忠实复刻修复前「无重载」行为），两实例各自 open（均加载 `leaf_count=1`），各写 20 个不同 anchor：

| 断言 | 实测 | 期望（旧缺陷） |
|---|---|---|
| `red.initial_leaf_count` | 1 | 1 |
| **`red.persisted_leaf_count`（raw sqlite 独立真值）** | **21** | **21** |
| `red.bug_is_real` | `persisted==21 and !=41` | 缺陷真实复现 |

⇒ persisted `leaf_count=21`（单实例陈旧链），union 应为 41 —— 证明判据非恒真，旧行为必红。

### 2.2 GREEN（修复后，先 A 后 B）

两实例同一 `data_dir`、`shards=1`，A 写 20、B 写 20（共 40 叶 + 1 初始叶），重开后：

| 断言 | 实测 | 期望 |
|---|---|---|
| `green.persisted_leaf_count_union`（raw sqlite） | **41** | 1+40 |
| `green.persisted_peaks_present`（raw sqlite peaks 非空） | True | True |
| `green.all_40_rows_present` | True | 40 anchor 重开可读 |
| **`green.root_matches_single_writer`** | `sha256:cbd7ec90…17ff5f0` == `sha256:cbd7ec90…17ff5f0` | 与单实例同序追加一致 |
| `green.control_leaf_count` | 41 | 41 |

### 2.3 GREEN 交替写（A/B 交替 4 轮 × 5）

`inter.persisted_leaf_count_union` = **41**，`inter.all_40_rows_present` = True。

### 2.4 单写者无回归

单实例写 40 叶，fixed（重载生效）vs old（no-op）对比：

| 断言 | fixed | old |
|---|---|---|
| `single.fixed_leaf_count` / `single.old_leaf_count` | 41 | 41 |
| `single.no_regression_count` | 41 == 41 | — |
| `single.no_regression_root` | `sha256:d43e1b60…00562888` == `sha256:d43e1b60…00562888` | — |

### 2.5 软删 / delete() 重载

A 写 20 后，B（open 时陈旧 `leaf_count=1`）软删 a-0000：

| 断言 | 实测 |
|---|---|
| `soft.delete_returned_true` | True |
| `soft.persisted_leaf_count_after_delete`（raw sqlite） | **22**（1+20+1 tombstone） |
| `soft.deleted_row_hidden` | `get_anchor` 返回 None |
| `soft.other_rows_present` | 19 |
| `soft.row_kept_physically`（raw sqlite `deleted`） | 1（软删，行物理保留） |

---

## 3. WP-03 / WP-02 回归（模块14 目录内直跑）

命令（`workdir=modules/模块14_崔判官系统`）：`python <file>`，逐文件退出码 + `evidence/wp*.json` 的 `pass`/`verdict` 交叉核对。

| 测试 | tests_run | 结果 | 退出码 |
|---|---|---|---|
| `test_wp3_cluster.py` | 7 | OK / `pass:true, verdict:PASS` | 0 |
| `test_wp3_djct.py` | 8 | OK / PASS | 0 |
| `test_wp3_oid_cas.py` | 10 | OK / PASS | 0 |
| `test_wp3_rd.py` | 8 | OK / PASS | 0 |
| `test_wp3_retention.py` | 9 | OK / PASS | 0 |
| `test_wp3_settings.py` | 9 | OK / PASS | 0 |
| `test_wp3_tree_journal.py` | 10 | OK / PASS | 0 |
| `test_wp2_journal_cas.py` | 9 | OK | 0 |

全绿（8/8，退出码均 0；`storage.py` 未改，`test_wp2_journal_cas.py` 亦绿）。未跑 1e6 / dev / live。

---

## 4. 时间墙 / 资源 / 纪律

- `LEAF1_SMOKE.py`：`Deadline(120s)` 逐案 monotonic 检查（非外部 timeout）；每案 <0.13s；临时目录 `finally` `shutil.rmtree`；无子进程 spawn（故无弹窗问题）；`sys.dont_write_bytecode=True`。
- 未跑重活，无需 `heavy_case_lock`；未触碰 dev / live / 核 / 桥。
- 说明：本叶冒烟为**实现自检**（非产生闭合/委派/审查证据）；按组契约 §5，**正式通道 A 探针（含 F40 六值与 1e5）归 Leaf-3**，独立复核归 Leaf-4。

---

## 5. 实际写过的路径（本叶自证）

1. `modules/模块0_核适配层/u0_anchor_index.py`（**仅** §1 三处：新增 `_reload_mmr`、`_flush_shard`/`delete` 各一行重载）
2. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/wverify1/LEAF1_SMOKE.py`（新建）
3. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/wverify1/LEAF1_REPORT.md`（本文件）
4. 回归测试自身证据副作用（非产品代码）：`modules/模块14_崔判官系统/evidence/wp3_{cluster,djct,oid_cas,rd,retention,settings,tree_journal}.json` / `*_run.log`、`wp2_journal_cas.json`（由 `test_wp3_*.py` / `test_wp2_journal_cas.py` 的 `wp3_evidence` 写入，`pass:true`）

未写：`storage.py` / `compat.py`（Leaf-2 面）、`runtime/tree/nodes/cbor`、`cui/core/*`、`cui/api.py`、`public/**`、`.trae/**`（变更档未改）、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。（校验生成的 `__pycache__/u0_anchor_index*.pyc` 已删除。）

---

## 6. 残留 / 限制（交 GL-C 与 Leaf-4）

| ID | 内容 | 去向 |
|---|---|---|
| W-VERIFY-1 独立核验 | 本叶为自实现 + 自冒烟（自审不算独立）；root/MMR 多写者安全须 Leaf-4 独立 harness 复跑 | Leaf-4 |
| 跨片 2PC / 跨库原子性 | 本修复只解决**单片 MMR 持久化**；`router.db ↔ shard_n.db` 非原子（R4）不在本叶范围 | WP-08 / 后续 |
| 多进程真并发 | 冒烟用同进程两个实例（`BEGIN IMMEDIATE` 串行化保证语义一致）；真跨进程并发由 Leaf-3 Probe / Leaf-4 覆盖 | Leaf-3 / Leaf-4 |
| 性能 | 每 shard flush 增加一次 `SELECT mmr_state`（O(log n) 读 + `from_peaks` O(log n)）；未做 1e5 压测 | Leaf-3 |
| 不宣称闭合 | 本叶不宣称 W-VERIFY-1 / WP-08 整体闭合 | GL-C |
