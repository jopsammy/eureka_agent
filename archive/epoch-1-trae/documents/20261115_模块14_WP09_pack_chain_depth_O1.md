---
timestamp: "2026-11-15 22:00:00"
issue_id: "模块14-20261115-07"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块14_崔判官系统/cui/root/tree.py"
  - "d:/eureka_agent/test_reports/f37/drift/anchor-discovery/impl/wp08/pack_depth/**"
affected_modules: ["模块14"]
---

# 模块14 · WP-09 pack 链深度 O(chain) → O(1)（回归修复）

> 现象：当前 pack 默认 1e4 Δ100 = **73.94 / 76.19 ms > 50**。根因：WP-08 retention 引入的 `_pack_chain_depth`（`tree.py:468-490`）每次 checkpoint 对链上每个 pack 做 `cbor.loads`（checkpoint +28–29ms）。
> 判据：WP-09 Δ100 字面 median-of-6 ≤50ms（冻结，不放宽）。

## 第一章：问题分析

- `_apply` 在决定是否压缩前调用 `_pack_chain_depth(old_head) + 1 > _pack_max_chain()`（`tree.py:1873-1877`）；`compact_packs` 亦调用（`tree.py:559`）。
- 现实现沿 `prev` 链逐包 `_get_node_bytes` + `cbor.loads`，复杂度 O(chain)；6 轮中链深增长，checkpoint 额外 +28–29ms。
- 约束：**不得改 pack/root 编码**（改则 root hash 变化，破坏 root/verify/f38/旧 reader）；pack 保持 on、retention max3/8；v3 fallback 可用。

## 第二章：修复方案

- **内存深度缓存**（per-`RootTree`）：`self._pack_depths: dict[str,int]`（hex→depth，带容量上限）。
  - `_write_pack(prev_pack)`：`depth = (depth(prev)+1) if prev else 1`，写入新 pack 的缓存。
  - `_rebuild_pack`（compaction，prev-less）：depth=1。
  - `_load_pack`：解码后（含递归 prev）写 `depth = depth(prev)+1`；递归已加载则命中。
  - `_pack_chain_depth(oid)`：先查缓存 → O(1)；未命中则**冷走一次**并回填链上各包深度（只在冷启动/未知 oid 时发生）。
- **消融开关** `CUI_TREE_PACK_DEPTH_CACHE`（默认 on；`0/off/false/legacy` 关闭 = 旧 O(chain) 行为）用于红先证。
- **不改编码**：pack payload / RootNode 字段不变 ⇒ root hash 不变。

## 第三章：实现步骤

- [ ] 1. `tree.py`：加 `_pack_depths` 缓存 + 容量上限 + env 开关；`_write_pack`/`_rebuild_pack`/`_load_pack` 填充；`_pack_chain_depth` 改查缓存（冷走回填）。
- [ ] 2. 正确性：深度与冷走一致（链深 1..N、compaction=1、重启后、旧 v4 根）；缓存 on/off 等价。
- [ ] 3. 回归：root/verify/proof、tree 契约、f38 103/37、v3 fallback（`CUI_TREE_NODE_PACK=0`）。
- [ ] 4. 1e4 冒烟（全 benchmark 归测量叶）。
- [ ] 5. 重测（测量叶）：pack default 6 轮 median + v3 对照 + cache-off 红先证；F40；重活持锁。

## 第四章：预期效果

- **验证**：`_pack_chain_depth` 每 checkpoint O(1)（无整链 `cbor.loads`）；pack default Δ100 median ≤50ms；cache-off 复现 >50（红先证）；v3 对照记录；root/verify/f38/tree 不破；RSS<1GB。
- **回滚**：移除缓存/开关（回到 O(chain)）；保留 partial 证据；不得放宽 50ms 门。

## 第五章：实施结果（已回填）

- 状态：**已完成（本轮范围：O(1) 修复 + 重测 + 独立核验）**。未做 GN-004；不判产品 PASS/FAIL、不宣称整体闭合。
- **机制**：per-instance LRU 深度 memo（`_pack_depths`），`_write_pack`/`_rebuild_pack`/`_load_pack` 填充；`_pack_chain_depth` 命中 O(1)、冷走一次回填；env `CUI_TREE_PACK_DEPTH_CACHE` 消融；**不改 pack/RootNode 编码**（root hash 不变）。
- **O(1) 器械**：cache on 每 checkpoint 链内 cbor/get **0 次**（200 探针 0.000438s）；cache off **1000 次 cbor/get**（6.322s）。
- **重测（1e4，Δ100，6 轮 median）**：PACK_DEFAULT **38.9494 / 43.6423 / 43.5048 / 41.4107**（独立）+ 49.6005（通道 A）⇒ **5/5 ≤50**（最差余量 0.40ms）；V3 pack-off **56.925 / 71.071**（>50，scope 待裁）；CACHE_OFF **75.2507 / 73.4947 / 87.504**（红先证复现 >50）。ingest ≈15–24ms、checkpoint ≈19–61ms（一次 compaction 537ms 离群）、written≈305/轮、RSS≈110MB。
- **独立核验**：自写 harness，correctness on/off/oracle 逐值相等、restart、compaction 3→1、v3 fallback、root/编码一致；F40 独立补完 `PASS×6`。
- **回归**：`test_cui_root.py` / `test_cui_storage_native.py` rc=0；f38 **103/37**（引修复叶；独立未重跑）。
- **残差**：V3 scope（>50 待裁）、compaction O(n)（0.54–0.80s）、PACK_DEFAULT 最差 0.40ms 余量 + compaction 离群、旧 correctness 证据 stale（D-T2）、未跑 1e6。
- **证据/组包**：`landing/GL_C/WP08/WP09_PACK_DEPTH_O1.md`；`impl/wp08/pack_depth/{fix,measure,verify}/**`。
