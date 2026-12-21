# GL-C · WP-07 单写者锁轮（运行时锁 + C-AD-15 口径）

- 日期：2026-11-15
- 依据：人类裁决「WP-07 强制单写者（运行时锁）」；GN-004 WP-07 审查 O-1..O-7（`test_reports/f37/drift/anchor-discovery/gn004/WP07/GN004_WP07_REVIEW.md`，**原文存在**；独立核验叶的「缺失」为其工作目录解析问题）
- 变更档：`.trae/documents/20261115_模块14_WP07_单写者锁.md`
- 契约增量：`GL_C_WP07_LOCK_ADDENDUM.md`

## 1. 机制（已落地）

| 组件 | 锁 | 第二写者 | 读侧 |
|---|---|---|---|
| `storage.SqliteStorage` | `<db>.writer.lock` 排他 OS 文件锁（`open` non-read_only 取，`close` 释放） | `CuiError("CUI-E-206")` | `read_only=True` 不取锁 |
| `u0_anchor_index.ShardedIndex` | `<data_dir>/.writer.lock` 排他 OS 文件锁（`__init__` 取，`close` 释放） | `AnchorIndexError("IDX-E-BUSY")` | `MemoryIndex` 不锁 |

- 实现：Win `msvcrt.locking(LK_NBLCK)` / POSIX `fcntl.flock(LOCK_EX|LOCK_NB)`，非阻塞，句柄保留至 close；进程崩溃由 OS 释放。
- 底层 `BEGIN IMMEDIATE`/`busy_timeout`/`row_version`/`expected_versions` 保留为二级保护。
- **不承诺**：多写者 root/MMR + 跨片 2PC（R4 残差）。

## 2. 通道 A（Leaf-2，F40）

| 案 | RED（必红） | GREEN |
|---|---|---|
| 第二写者 storage | 裸 sqlite 第二写/禁锁第二 open 成功 | `CUI-E-206` |
| 第二写者 index | 禁锁两 `ShardedIndex` 并存 | `IDX-E-BUSY` |
| 只读不锁 | — | 持锁时 `read_only=True` 成功，`_writer_lock is None` |
| 崩溃释放 | — | 子进程持锁被 kill（不释放）→ 父重开成功（storage 0.008s / index 0.171s） |
| 顺序 A→B 并集 | `leaf==39` 必红 | 空库 A20→close→B20→close → `leaf_count=40`、live=40、root 与单实例同序 replay 一致 |
| C-AD-15 非恒真 | `Δ==applied-1` 必红 | applied=10；`Δgeneration=10`、`Δrow_version=10`；journal 同 idem 二次 `idempotent=True`/1 行 |
| 1e4 | — | 10000 行 accepted=applied=10000、apply **0.203s** |

- F40：fast_run 6 PASS + full_1e4 1 PASS；独立核验 WP-07 final **8 PASS**；`orphans=[]`。
- 重活锁快照：`impl/lock/probe/heavy_case_last_run.snapshot.json`（O-7）。

## 3. 独立核验（Leaf-4，自写 harness）

- storage 第二写者 `CUI-E-206`、index `IDX-E-BUSY`、只读不锁、崩溃释放：**PASS**。
- A→B：空库 leaf 0 → 并集 **40**、live 40、root `sha256:bf223b87…d1c8` 与单实例同序逐字一致；`==39`/`==41` 均红。
- C-AD-15：applied=10、`Δgeneration=10`、`Δrow_version=10`（绝对值 generation 2→12）；作用域 = `ShardedIndex` + storage journal 幂等；**不承诺多写者**。
- 回归：`tests/test_cui_storage_native.py` 32 OK；`test_wp2_journal_cas` 9 OK；`test_wp3_oid_cas` 10 OK。
- 代码事实与实现叶自述一致，无矛盾。

## 4. C-AD-15 口径修正（O-1/O-2）

- 不再以 `accepted==applied+explicitly_rejected` 作唯一信号（构造恒真）。
- **非恒真判据**：独立真值 `Δfinal_generation == applied_total ∧ Δfinal_row_version == applied_total`。
- **作用域**：`ShardedIndex`（CAS 调用方）+ `storage` journal 幂等单列；强制单写者后默认路径在**单写者**下安全；**不承诺多写者**。
- 残差 `W-WP07-DEFAULT-CAS`：默认路径多写者可丢；单写者锁缓解，多写者不承诺。

## 5. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id（逐字） | 状态 |
|---|---|---|---|
| Leaf-1 锁实现 | general | `ses_e20086aceffeAnCgrQcjYCKMI1` | 已完成（冒烟 7/7；回归绿） |
| Leaf-2 通道 A | general | `ses_e20019d72ffeqtFagOjCQM9q3y` | 已完成（F40 7/7） |
| Leaf-4 独立核验（全局） | general | `ses_e1ff96f24ffen28MmsVRym2s4l` | 已完成（锁 PASS） |
