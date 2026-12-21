# GL-C · WP-08（对账 / 边界）组级数据 / 证据

- 日期：2026-11-15
- 角色：GL-C 组级 lead
- 基线：`GL_C_WP08_GROUP_CONTRACT.md`
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-08, topology.md §10.6, checklist.md C-AD-14/16/18}`
- 上游：WP-03 闭合；WP-07 已交主线程，W-VERIFY-1 转本组首发
- 依赖：WP-08 全量依赖 WP-06（进行中）；本轮先做 W-VERIFY-1 / G-7 / F-2

> **状态更新（2026-11-16 同步）**：本文 §1 的「未改 `runtime.py/...`」与 §6 的 `C-AD-14 = BLOCKED(pending_WP06)` 均为 **2026-11-15 首轮口径（历史）**。后续接线轮已写 `runtime.py`（C-AD-14/fs/B-HOM/B-REC）、`tree.py`/`nodes.py`（pack retention）、`cui/adapters/fs/**`，并完成 C-AD-14 产品测量（人类裁决 `during = 产品 I/O` → PASS；CPU-spin 残差保留）。现行见 `ledger.json`（`verdict_current` + 各 round）、`C_AD_14_MEASURED_PRODUCT.md`、`GL_C_WP08_CLOSEOUT.md` 顶部状态更新。

---

## 1. 本轮实现（三处产品文件）

| 项 | 文件 | 机制 |
|---|---|---|
| **W-VERIFY-1** | `modules/模块0_核适配层/u0_anchor_index.py` | `_reload_mmr`：`_flush_shard`/`delete` 在 `_write_txn`（BEGIN IMMEDIATE）内、append 前从 `mmr_state` 重载 peaks+leaf_count，使每次写入追加到「已提交尾部」；persist 后 leaf_count=并集。不改 `ROW_FIELDS`/`row_version`/软删/计数。 |
| **G-7** | `cui/adapters/sqlite/storage.py` | 新增内部 `root_binding(seq, checkpoint_root, digest)`；`write_root` 在最新 checkpoint digest 一致时原子绑定；`read_root` **仅在 registry 空且有 binding 时**交叉校验，不匹配 → `CUI-E-213`（`_health_gates_ok` 捕获 ⇒ 非 ready）；registry 非空直接返回（PRE-F1 归 api 层；G-1 不受影响）。不改 WAL/NORMAL/batch/BEGIN IMMEDIATE。 |
| **F-2** | `cui/compat.py` | `TrackARuntime.verify` 消费 `report["missing_content"]`：逐路径 `ok=False`、`reason="missing_content"`（优先级 hash_mismatch>missing>missing_content），additive。 |

**未改** `runtime.py/tree.py/nodes.py/cbor.py/checkpoint.py/api.py`、`public/**`、`ROW_FIELDS`、WAL/NORMAL。

---

## 2. W-VERIFY-1（首发）数据

| 项 | 通道 A（Leaf-3） | 独立核验（Leaf-4） |
|---|---|---|
| RED（reload-off / per-instance 覆盖） | persisted `leaf_count=21`（必红） | persisted `leaf_count=21`、rows=41（必红） |
| GREEN（两写者各 20，并集） | shards=1 → **41**；shards=8 → **41**；rows=41 | shards=1/8 均 **41**；rows=41 |
| root 承诺 | sequential root == 单实例同序 replay（逐字） | 逐 shard 从 **rowid 提交序**独立重算 root → persisted/重开/单实例同序 **逐字一致**（shards1/8、sequential） |
| 单写者无回归 | fixed==old==41，root 一致 | 行为复跑一致 |
| 1e5 | 单写者 100000 行 **2.126s**，persisted leaf_count=100000 | 100000 / 2.14s；root 与 rowid 重算一致 |

**判定**：W-VERIFY-1 修复成立（并集叶数 + root 一致 + 红先证 + 独立核验）；**跨片 2PC / 跨库原子性**仍属 R4（未解，不宣称跨库多写者 root 安全）。

---

## 3. G-7 / C-AD-18

| 步 | 结果 |
|---|---|
| 注入：清空 `checkpoints` + 翻 ROOT 1B → 重开 | **`state=degraded`**（非 ready）+ `read_root` 抛 **`CUI-E-213`**；`reasons=["attach_gates_failed"]` |
| RED 消融（旧 length-only `read_root`） | 同注入 `state=ready`（必红） |
| 写回正确 ROOT | 恢复 ready + verify ok |
| G-1（老代 ROOT fallback） | 仍 ready + `root_pointer.rollback="older_checkpoint"` |
| registry 非空 + ROOT 篡改 | storage 短路；**api `_check_root_pointer` 构造期抛 `CUI-E-213`**（PRE-F1 未削弱） |

**口径注**：C-AD-18 要求「非 ready / 显式 stale」；本轮达成**非 ready**（degraded + CUI-E-213），但 `status().root_pointer.stale` 字段实测 `null`（reason=`attach_gates_failed`）。如需该字段显式 stale，需 runtime 接线（GL-A 令牌）——登记 `WP08-G7-STALE`。

---

## 4. F-2 / 边界项

| 项 | 结果 |
|---|---|
| F-2 | 删 `object_oid` blob → `compat.verify` `ok=false`、`reason="missing_content"`、逐条 true；RED 旧 compat ok=True（必红）；写回恢复 ok |
| rename | D2 `rename(old,new)`：path 变，`anchor_id`/`generation`/`body_hash`/idempotency_key 不变；RED「改 anchor_id」必红 |
| >4KB | 5120B → `oversize_blind` + `DEGRADED`、`is_confirmed_empty=false`（不当无锚点）；RED 必红 |
| crc32c | journal 帧篡改 → `replay_journal` 抛 **`CUI-E-301`**；RED 必红 |
| 回归 | `tests/test_cui_storage_native.py` **32 tests OK**（三后端）；wp1/wp2/wp3 轻量子集全绿 |

---

## 5. 1e5 / 性能

- W-VERIFY-1 单写者 1e5：processed/persisted leaf_count/live rows = **100000**；apply **2.13–2.14s**；F40 wall **3.12–3.62s**；root 与 rowid 重算一致。
- 持 `heavy_case_lock`（owner `GL-C-WP08` / `GL-C-WP08-VERIFY`），已释放。
- 未跑 1e6/1e7、未跑 dev/live。

---

## 6. C-AD-14 / C-AD-16 可达性

| 判据 | 状态 | 依据 |
|---|---|---|
| **C-AD-14**（四指标同时） | **旧表述引文：`BLOCKED(pending_WP06)`（历史）** → 现行 **PASS（产品 I/O）** | 首轮 WP-06 未返回；后续已测：preempt p95 0.62–0.69ms / ratio 0.93–1.07 / slice 24.5–27.6ms / RSS 82–102MB（CPU-spin 2.06–2.64 残差） |
| **C-AD-16** healthz O(1) | **PASS（子项）** | 2000 次均值 **0.0116–0.0123ms**；200→2000 文件（10×）median ratio **1.023** |
| **C-AD-16** 8 态全覆盖 | **PARTIAL / UNDECIDABLE** | schema 枚举 8；仓内仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer，其余 4 态（含 INITIALIZING/DRAINING）无内部来源 → 不硬凑 |

---

## 7. 证据索引

- 实现：`impl/wverify1/LEAF1_REPORT.md`、`impl/g7_f2/LEAF2_REPORT.md`（+ G7_PROBE/F2_PROBE）
- 通道 A：`impl/probe/LEAF3_REPORT.md`、`impl/probe/probe_wp08.py`、`impl/probe/results/**`、`impl/probe/evidence/**`（F40 `PASS=8`）
- 独立核验：`impl/verify/VERIFY_WP08.md`、`impl/verify/independent_result.json`、`impl/verify/evidence_f40/**`（F40 `PASS=14`）
- 全轮 F40：`PASS=8+14`、`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`（有效轮）；`orphans=[]`
