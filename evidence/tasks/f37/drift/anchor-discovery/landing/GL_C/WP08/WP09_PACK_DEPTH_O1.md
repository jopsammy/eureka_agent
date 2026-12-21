# WP-09 pack 链深度 O(chain)→O(1)（回归修复结果）

- 日期：2026-11-15
- 性质：回归修复 + 重测；**不判产品 PASS/FAIL**（如实报 ≤50/方差）；交主线程/GL-A 记录。
- 变更档：`.trae/documents/20261115_模块14_WP09_pack_chain_depth_O1.md`
- 产品：`cui/root/tree.py`（`_pack_depths` / `_remember_pack_depth` / `_pack_chain_depth` / env `CUI_TREE_PACK_DEPTH_CACHE`）
- 证据：`impl/wp08/pack_depth/{fix,measure,verify}/**`

## 1. 已落盘 partial（本轮续接，不重做）

| 项 | 状态 | 证据 |
|---|---|---|
| 产品修复（O(1) 缓存） | **已完成** | `tree.py`；`fix/LEAF_F_REPORT.md` |
| 通道 A 重测（3 case） | **已完成** | `measure/LEAF_M_REPORT.md` + `evidence_f40/**` |
| 独立核验 | **已完成（补完）** | `verify/VERIFY_WP09.md`、`verify/independent_result.json`、`verify/evidence_f40/**` |

## 2. O(1) 机制

- **per-instance LRU 深度 memo**（`_pack_depths`，容量 8192）：`_write_pack`（`depth(prev)+1`）、`_rebuild_pack`（prev-less → 1）、`_load_pack`（递归后 `depth(prev)+1`）填充。
- `_pack_chain_depth`：命中即返回 O(1)；未命中**冷走一次**并回填整链（只在冷启动/未知 oid）。
- 消融开关 `CUI_TREE_PACK_DEPTH_CACHE`（默认 on；`0/legacy/off/false/no` = 旧 O(chain)）。
- **不改 pack/RootNode 编码** ⇒ root hash 不变（独立复核：pack_oid/root_oid/root_hash/CAS sha256/entries 均逐项相同）。
- 器械计数：缓存 on 每 checkpoint 链内 `_get_node_bytes`/`cbor.loads` **0 次**（200 次微探针 0 次，0.000438s）；缓存 off 同探针 **1000 次 cbor / 1000 次 get**（6.322s）。

## 3. 重测（1e4；Δ100；6 轮 median）

| case | 独立/通道 A 6 轮 median | 是否 ≤50 |
|---|---|---|
| **PACK_DEFAULT**（pack on，cache on） | **38.9494 / 43.6423 / 43.5048 / 41.4107**（独立 4 跑）；通道 A 49.6005 | **5/5 ≤50**（最差 49.60，余量 0.40ms；独立最差 43.64） |
| V3_CONTROL（`CUI_TREE_NODE_PACK=0`） | 56.925（独立）｜71.071（通道 A） | **>50**（v3 布局；是否纳入 50ms 预算 = 主线程 scope 裁决） |
| CACHE_OFF_RED（`CUI_TREE_PACK_DEPTH_CACHE=0`） | **75.2507 / 73.4947**（独立 2 跑）｜87.504（通道 A） | **>50（红先证复现）** |

- **ingest / checkpoint**（PACK_DEFAULT 代表轮）：ingest ≈15–24ms（一次 86ms 离群）、checkpoint ≈19–61ms（一次 compaction 537ms 离群）；`written_nodes≈305/轮`（基线 12585）。
- **RSS**：≈110.1MB（adapter child max 188.9MB）；独立 harness `assert_rss` 通过（<1GB）。
- F40：通道 A `PACK_DEFAULT PASS`（V3/CACHE_OFF 为 probe RED，属测量结果）；独立补完 `PASS×6`，`FAIL/UNDECIDABLE/STALL/TIMEOUT=0`，`orphans=[]`；一次参数门 `BLOCKED(approval_required)` 未 spawn（过程记录）。
- 回归：`test_cui_root.py` / `test_cui_storage_native.py` rc=0；f38 **103 passed / 37 subtests**（引 `LEAF_F_REPORT`；独立未重跑）。

## 4. 红先证 / 独立核验

- **红先证**：CACHE_OFF 复现 >50（73.49–87.50ms，较 cache on +32.5ms；逐轮 `cbor_in_depth` 随链深 1..6 增长）。
- **独立核验**：自写 harness（不复用通道 A 断言）；O(1) 计数、correctness（on/off/oracle 逐值相等、restart、compaction 3→1、v3 fallback）、root/编码一致、多次 median。
- **D-T**：D-T2 旧 correctness 证据 `all_ok=false` 系旧版器械（mtime 晚于文件），保留不删、未计产品红；D-T4 暖机（每 rep 第 0 轮 73–121ms）与跨 run 方差；D-T1 计数活性已证。

## 5. 是否 ≤50

**PACK_DEFAULT：是 —— 5 次独立测量全部 ≤50ms（38.95 / 41.41 / 43.50 / 43.64 / 49.60）。**
但须同时登记稳定性残差：①最差 49.60（余量 0.40ms）；②第 5 轮 compaction 单轮 537ms（未进入 median 中间两值，但触发位置变化可能影响中位数）；③round0 暖机偏高（73–121ms）。

## 6. 残差 / 待裁（不自行放宽）

| ID | 项 | 去向 |
|---|---|---|
| WP09-V3-SCOPE | V3（pack off）57–71ms >50；是否纳入 50ms 预算 | **主线程/GL-A 裁决**（本轮只报事实） |
| WP09-COMPACT-O(N) | `_rebuild_pack`/compaction 仍 O(可达节点)（1e4 时 0.54–0.80s） | WP-08 既有代价；后续 |
| WP09-MARGIN | PACK_DEFAULT 最差 49.60（0.40ms 余量）+ compaction 离群 | 运行包线/后续 |
| WP09-STALE-DT2 | 旧 correctness 证据 stale（`all_ok=false`） | 器械修复留痕 |
| SCALE | 未跑 1e6/production-scale | 后续授权 |
