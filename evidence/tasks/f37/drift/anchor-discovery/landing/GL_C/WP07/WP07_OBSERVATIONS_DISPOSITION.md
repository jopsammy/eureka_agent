# GL-C · WP-07 GN-004 观察项 O-1..O-7 处置（本轮）

> 原文：`test_reports/f37/drift/anchor-discovery/gn004/WP07/GN004_WP07_REVIEW.md`（**存在**；独立核验叶报「缺失」为其工作目录解析问题，不影响本处置）。
> 结论：**警示放行（CAUTION-PASS）** 已被本轮人类裁决「强制单写者」与口径修正处置。

| 观察项 | 内容 | 本轮处置 | 证据 |
|---|---|---|---|
| **O-1** | C-AD-15 字面判据恒真、无区分力 | **已修（口径）**：补非恒真判据 `Δfinal_generation==applied_total ∧ Δfinal_row_version==applied_total`；明示「不得以等式作唯一信号」 | `LOCK_ROUND.md §4`；独立核验 applied=10/Δgen=10/Δrv=10 |
| **O-2** | 「无静默丢写」措辞超出证据；默认路径多写者可丢 | **已缓解 + 残差**：强制单写者锁后默认路径在单写者下安全；登记 `W-WP07-DEFAULT-CAS`，**不承诺多写者** | 本文件 + `LOCK_ROUND.md §1/§4` |
| **O-3** | W-VERIFY-1 无判据 ID / 未进 topology §10.6 | **提案（交主线程）**：`C-AD-19`（两写者/顺序两实例后 persisted `leaf_count/root` == 行真值并集；RED 21 vs 41；GREEN 相等且重载一致）+ §10.6 更新文本 | 下方 §A |
| **O-4** | 单写者无运行时强制 | **已修（人类裁决）**：storage/index 运行时排他文件锁；第二写者 `CUI-E-206`/`IDX-E-BUSY`；读侧不锁；崩溃 OS 释放 | `LOCK_ROUND.md §1/§2/§3` |
| **O-5** | checklist/tasks 状态未传播；C-AD-15 仍「未测」 | **提案（交主线程；`.trae/specs` 非本组写面）**：`checklist` C-AD-15 状态更新 + `tasks.md §2` 陈旧标题同步 | 下方 §B |
| **O-6** | 四计数/CAS 仅 ShardedIndex；MemoryIndex 无；幂等单列仅 storage | **已登记边界**：RESULTS 明示适用面 = `ShardedIndex` + storage journal 幂等单列 | `LOCK_ROUND.md §4` |
| **O-7** | 证据命名/ID 漂移；重活锁指针可变 | **已处置**：重活锁当次快照落组包（`impl/lock/probe/heavy_case_last_run.snapshot.json`）；本轮证据按四锚命名/功能等价注明 | 快照文件 |

## §A · C-AD-19 提案（判据文本，交主线程写入 `.trae/specs`）

> 〔旧草案 / superseded（O-R3-2/4）〕以 **`C_AD_19_REGISTRATION.md`（裁决版）** 为准：GREEN=开锁+reload、A close 后 B open；RED_OLD=lock off+reload off 且 **A/B 均先 open 后写**；CONTROL=仅 reload 开 → 41（GREEN 承重）；证据指 `impl/wp07/cad19/results_*.json` + `evidence_f40/run_all_final/**`（非 `two_instance_40_41.json`）。以下旧文本保留供回溯：
> **C-AD-19（W-VERIFY-1）**：两写者并发（或顺序两实例 A→close→B）后，持久化 `mmr_state.leaf_count` 与 `root` 必须等于两写者叶并集/行真值导出；RED = 复现 `leaf_count=21 vs 41`；GREEN = 相等且重载一致。归属 WP-08 首发；证据 `impl/verify/VERIFY_WP08.md`；判定 PASS/FAIL。

## §B · O-5 传播提案（交主线程）

- `checklist.md` C-AD-15 行：状态 `未测` → `PASS（单写者 + ShardedIndex CAS 作用域；O-1/O-2 已修/缓解；多写者不承诺）`；新增 C-AD-19 行（见 §A）。
- `topology.md §10.6`：输出/判据/证据落点补 W-VERIFY-1（C-AD-19）。
- `tasks.md §2`：WP-07 行状态更新为「已闭合（单写者锁 + C-AD-15 口径修）」，陈旧标题去除；WP-08 行补 WM/C-AD-14 状态。
