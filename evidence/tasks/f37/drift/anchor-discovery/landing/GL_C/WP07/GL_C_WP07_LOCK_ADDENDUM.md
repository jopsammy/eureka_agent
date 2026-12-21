# GL-C · WP-07 增量契约（强制单写者锁 + C-AD-15 口径）

- 日期：2026-11-15
- 依据：人类裁决「WP-07 强制单写者（运行时锁）」；GN-004 WP-07 审查 O-1..O-7（`gn004/WP07/GN004_WP07_REVIEW.md`）
- 变更档：`.trae/documents/20261115_模块14_WP07_单写者锁.md`
- 作用：addendum 到 `GL_C_WP07_GROUP_CONTRACT.md`；不取代原组契约（原机制 BEGIN IMMEDIATE/row_version 保留为底层保护）

## 1. 锁（本轮新增，强制）

| 组件 | 锁 | 第二写者 | 读侧 |
|---|---|---|---|
| `storage.SqliteStorage` | `<db>.writer.lock` 排他 OS 文件锁（`open` non-read_only 取，`close` 释放） | `CuiError("CUI-E-206")` | `read_only=True` 不取锁 |
| `u0_anchor_index.ShardedIndex` | `<data_dir>/.writer.lock` 排他 OS 文件锁（`__init__` 取，`close` 释放） | `AnchorIndexError("IDX-E-BUSY")` | —（MemoryIndex 不锁） |

- 实现：Windows `msvcrt.locking(LK_NBLCK)` / POSIX `fcntl.flock(LOCK_EX|LOCK_NB)`；崩溃由 OS 释放；非阻塞。
- **效果**：同一数据目录同时只允许 1 个写者；第二写者显式 busy/lock，不静默、不交替写。

## 2. C-AD-15 口径（O-1/O-2 修正）

- **不再以** `accepted==applied+explicitly_rejected` 作唯一闭合信号（构造恒真）。
- **非恒真判据**：独立真值 `final_generation == applied_total ∧ final_row_version == applied_total`（raw sqlite / `get_row_version` 读回）。
- **作用域**：`ShardedIndex`（CAS 调用方）+ `storage` journal 幂等单列；**强制单写者后默认路径在单写者下安全**；**不承诺多写者**。
- 残差 `W-WP07-DEFAULT-CAS`：默认路径（`expected_versions=None`）多写者下可丢；由单写者锁缓解，多写者不承诺。

## 3. O-3/O-5 提案（交主线程；不写 `.trae/specs`）

- **C-AD-19（提案）**：两写者（或顺序两实例）后 persisted `leaf_count`/`root` == 行真值导出的并集；RED = 复现 21 vs 41；GREEN = 相等且重载一致。
- **topology §10.6**：输出/判据/证据落点补 W-VERIFY-1（C-AD-19）。
- **checklist**：C-AD-15 状态由「未测」改为「PASS（单写者 + CAS 作用域；O-1/O-2 已修正）」；`tasks.md §2` 标题陈旧项同步。

## 4. O-6/O-7

- O-6：四计数/CAS 仅 `ShardedIndex`；`MemoryIndex` 无；幂等单列仅 storage journal 层——在 RESULTS 明确适用面。
- O-7：组包内保存 `heavy_case_last_run.json` 当次快照；证据按四锚命名（或注明功能等价映射）。

## 5. 本轮叶台账（task_id 由 GL-C 逐字捕获）

| 叶 | task_id | 状态 | 第二落点 |
|---|---|---|---|
| Leaf-1 锁实现 | `ses_e20086aceffeAnCgrQcjYCKMI1` | 已完成（冒烟 7/7；32 tests + wp2/wp3 绿） | `impl/lock/LEAF1_REPORT.md` |
| Leaf-2 通道 A | `ses_e20019d72ffeqtFagOjCQM9q3y` | 已完成（F40 7/7；A→B 并集 40；1e4 0.203s） | `impl/lock/probe/LEAF2_REPORT.md` |
| Leaf-3 独立核验（全局 Leaf-4） | `ses_e1ff96f24ffen28MmsVRym2s4l` | 已完成（锁 PASS） | `impl/lock/verify/VERIFY_LOCK.md` |
