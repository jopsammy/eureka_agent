# WP-09 · 最终结果（V3 几何轮 · F40 + L4 独立核验）

> **历史文件（2026-11-15 V3 几何轮 / O(1) 修复前口径）**：本文「Δ100 F 68.60/73.59ms >50、产品红、`can_close_wp09=false`」为**旧表述引文**，保留回溯。**现行状态**：1e4 pack **5/5 median ≤50**（最差 49.6005；rerun 47.5483，负载敏感 1/6 >50）、GN-004 **R3 = CAUTION-PASS**、1e5 61.28ms 非目标残差、`can_close_wp09=false`（待人类 `[V]`）。见 `CLOSEOUT_FINAL_20261115.md §10` / `GROUP_CONTRACT.md §11` / `ledger.json.r3`。

- 日期：2026-11-15（本机，高负载窗口）
- 代码：`cui/root/tree.py`（18:09）、`nodes.py`（18:01）、`checkpoint.py`（18:09）、cbor/storage 11-14、runtime 11-14。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）；重活经 `heavy_case_lock.py`；只跑 1e4。
- 详细：`evidence/RESULTS.md`（历史）、`verify/VERIFY_REPORT_V3.md`（L4 独立）、`evidence/runs/20261115_wp09_final_v3b/**`。

## 1. 最终 F40 / L4

| 轮 | run_id | counts | exit | wall |
|---|---|---|---|---|
| L3 final v3b | `20261115T101842Z_18272` | PASS 5 / **FAIL 1** | 1 | 64.606s |
| L4 V3 | `20261115T102336Z_FINAL_V3` | 独立 | — | 见 verify |

- L3 cases：`delta_f_v3` **FAIL（产品红）**；`tree_contract` PASS；`f38_regression` PASS；`crash_green` PASS；`baseline_1e4` PASS；`delta_p` PASS。
- 历史 `final_v3`（含 legacy）中 legacy 120s 超时属高负载/单案墙，不计产品失败；legacy 消融由 L1 锁内 microbench + L4 独立复跑（145.28ms）作证。

## 2. 判据（L3 / L4 独立）

| 判据 | 门槛 | L3 v3b | L4 V3 | 判定 |
|---|---|---|---|---|
| 1e4 Δ100 F（6 轮中位） | **≤50ms** | **68.5952ms** | **73.5896ms**（62.61–90.12） | ❌ 红 |
| Δ100 构成 | — | ckpt 41.70–59.29；ingest 19.25–31.92；written 304 | ckpt 42.35–56.96；ingest 20.26–33.15；written 313 | — |
| `CUI_TREE_COMPACT=0` 消融 | >50ms | （历史 145–225） | **145.2791ms**（written 1368） | ✅ RED |
| Δ100 P（ingest+fsync） | ≤50ms | ✅ | **32.0345ms** | ✅ |
| 1e4 baseline | ≤30s | ✅（case 15.53s 含读回） | **4.5023s** | ✅ |
| 读回 N/N | 10000×3 | ✅ | ✅ | ✅ |
| 崩溃恢复（真 kill） | 0 丢失/非静默 | ✅ | ✅（1000/1000, seq=1, integrity ok） | ✅ |
| tree 契约（proof base 0/1） | 全绿 | **17/17 PASS** | **55/55** | ✅ |
| f38 | 103+37 | ✅（13.41s） | ✅（12.98s） | ✅ |
| `CUI_TREE_SHALLOW_BUCKET` 默认 | off | ✅ | ✅（默认 v3 HAMT） | ✅ |

- **depth0 FAIL 诊断**：`evidence/runs/20261115_wp09_depth0_delta/delta_f_depth0_compact` 的 `nonzero_exit:1` = 探针设计的**阈值红**；`stderr` 仅 PROGRESS、`error_code=null`、`machinery_ok=true`、medium 69.06ms、written 385、verify ok——**非崩溃/非测试 bug**。
- 高负载证据：L4 baseline 4.50s、P 32.03ms（前轮 15.66ms）；同机低载历史 vector-only F 59.5ms、baseline 3.97s。最终仍红。

## 3. 几何改进（写入量）

| 方案 | Δ 写/轮 | 结果 |
|---|---|---|
| WP-02 原路径 | 650–657 | 322–532ms（WP-09 起点） |
| compact HAMT + LRU | 650→466 | vector F 59.5ms（低载） |
| depth0（shard≥2 base1） | 466→385 | depth0 F 69.06ms（负载）；写降时延未降 |
| ShardVector v2（无 shardnode） | 385→304 | v3 基础 |
| ShardVector v3（descriptors，无 ShardRoot） | 304（当前） | L3 68.60 / L4 73.59ms |
| 浅层 bucket（≤64@depth） | 80 | **回归**（bucket cbor/h_bucket 线性成本）；`CUI_TREE_SHALLOW_BUCKET` 默认 off |

- 相对 WP-02 红基线（322–532ms）：**约 4.4–7.7×** 改善（写入 650→304），但**字面 50ms 未达**；checkpoint 本身 42–59ms。
- 写量已到当前架构 practical floor：304 writes = HAMT internal/leaf + 1 vector + 1 root；再减只能 batch node pack / 减 shard / 契约口径。

## 4. 红先证 / 归因 / 器械

- 红先证：`CUI_TREE_COMPACT=0` 145.28ms >50（RED）；compact 68.6/73.6 >50（GREEN 未成立）；tree 篡改/缺节点/删 vector/leaf 必显式失败；crash green vs red。
- 归因：`runtime.py:checkpoint` → `tree.py:apply/_update_hamt/_write_internal`；304 节点写 + `_update_hamt` 递归 + cbor/h_* + 3 commits；ingest 19–33ms。非测试缺陷（cbor/CRC 对拍 0 mismatch、test files unchanged）。
- 器械：written>0、processed=100、root/entries/verify、f38 原文、真 kill PID/退出、orphans=[]；L4 自写 55/55 tree。

## 5. 结论

**WP-09 不可关闭（`can_close_wp09=false`）**：Δ100 F 68.60/73.59ms >50ms；字面门槛未达。机制/几何改进与回归均无损；裁决选项见 `CLOSEOUT.md §5`。无 public 契约写入（内部 root/vector 格式 v1/v2/v3/v4，旧 reader 兼容性归 WP-08）。

## 6. Batch node pack 轮（2026-11-15，人类指定）

- 实现：`CUI_TREE_NODE_PACK`（**默认 off**；`1` 实验）；304 节点缓冲为 1 个 CAS pack（sha256 pack_oid）+ 1 root；`RootNode` v4 `node_pack_oids`（单 head + pack 内 `prev` 链）；`_load_pack`/`_load_node`/GC `nodepack`/restart 适配。
- 效果：CAS 树节点写 **304 → 2/轮**（1 pack 137KB + 1 root）；checkpoint **26.5–47.5ms**（L4，较 v3 下降 ~11–14ms）；但 **Δ100 total 仍 56.12–71.10ms**（L4 5 次；best 56.12；ingest 21.7–33.6ms），**>50ms 红**。
- 非性能红线（L4 独立）：① v4 基座 + `NODE_PACK=0` 的 v3 root **重启读不回**（`CUI-E-202`，missing 55）——回退不自包含；② sqlite GC 在 2048B blob 上 `CUI-E-226 hash_mismatch`（v3 同样复现，pre-existing `object_oid=sha256(stored)` vs GC raw 比对）→ WP-08。
- 决策：pack **默认关闭**（保留代码/flag 实验），避免把不自包含的回退作为默认；最终默认 v3（Δ 68.60/73.59 红）。f38 在默认关闭后仍 `103 passed + 37 subtests`。
- L4 pack：`verify/VERIFY_REPORT_PACK.md`、`verify/runs/20261115T185848Z_FINAL_PACK/**`；run `20261115T105114Z_24872`（PASS5/FAIL1；tree/f38/crash/baseline/P PASS）。

## 7. 续优化叶（2026-11-15 晚，node/cbor/hash/update 构造）

- 详见 [RESULTS_FOLLOWUP_20261115.md](RESULTS_FOLLOWUP_20261115.md)；快照/证据 = `evidence/followup_20261115/**`；F40 5/5 PASS（run `20261115T141728Z_29788`）。
- 节点层 canonical/hash 单遍直构 + entry 字节复用：checkpoint −16.7%（pack）/ −7.9%（v3），组件 −42.9%。**v4→v3 回退已自包含**（pre-fix `CUI-E-202`，post-fix 60/60 + verify ok）。
- 默认 flag 未改（pack 仍 off）；Δ100 仍 >50（当前负载 pack 65–67ms，quiet 折算 ≈50 临界）→ **WP-09 仍不可关闭**。f38 103+37；tree 10/10、vector 9/9；redteam 1 pre-existing subtest 红（`cui/core/freshness.py`，非本写面）。
