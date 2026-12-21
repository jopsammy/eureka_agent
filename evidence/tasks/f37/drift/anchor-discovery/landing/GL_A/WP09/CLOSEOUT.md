# GL-A · WP-09 收口包（Pack 轮 · 2026-11-15）

> **历史文件（2026-11-15 Pack 轮红 / O(1) 修复前口径）**：本文的「未闭合（产品红 Δ100 F 56.1–73.6ms）」为**旧表述引文**，保留回溯。**现行状态以 `CLOSEOUT_FINAL_20261115.md §9/§10` + `ledger.json.r3` 为准**：1e4 pack **5/5 median ≤50**（38.9494/43.6423/43.5048/41.4107/49.6005，最差 49.6005；rerun 47.5483，负载敏感 1/6 >50）；GN-004 **R3 = CAUTION-PASS**；1e5 Δ 61.28ms 为**非目标残差**；`can_close_wp09=false`（待人类 `[V]`）。

> 状态：**未闭合（产品红：Δ100 F 56.1–73.6ms > 50ms）**；`can_close_wp09=false`。不宣称完成；未自行放宽。
> 最终默认：v3 `ShardVector` descriptors（无 ShardRoot）+ depth0 + compact HAMT；`CUI_TREE_NODE_PACK` **默认 off**（pack 实验未达标且回退不自包含）；`CUI_TREE_SHALLOW_BUCKET` 默认 off。

## 0. 一句话

几何优化把 Δ100 写入从 **650–657 → 304（v3）**；batch node pack 进一步把 CAS 树节点写 **304 → 2/轮**（1 pack + 1 root），checkpoint 降到 **26.5–47.5ms**，但 1e4 端到端仍 **56.12ms（最佳）/71.10ms（最差）**（ingest 21.7–33.6ms）→ **红**。其余 baseline/读回/崩溃/tree/f38/P 全绿。

### depth0 FAIL 诊断

`evidence/runs/20261115_wp09_depth0_delta/delta_f_depth0_compact` 的 `nonzero_exit:1` 是探针在 `f_median_le_50ms=false` 时的设计退出码；`stderr` 仅 PROGRESS、`error_code=null`、`machinery_ok=true`、median 69.06ms、written 385、verify ok——**阈值红，非崩溃/非测试 bug**。

## 1. 最终证据

- L3 v3b：`20261115T101842Z_18272`（PASS5/FAIL1；`delta_f_v3` 红；tree/f38/crash/baseline/P PASS）。
- L4 V3：`verify/runs/20261115T102336Z_FINAL_V3/**`（Δ 73.59；tree 55/55；f38；crash；baseline 4.50；P 32.03）。
- Pack 正式：`20261115T105114Z_24872`（PASS5/FAIL1；tree/f38/crash/baseline/P PASS；Δ 75.95 负载红）。
- L4 Pack：`verify/runs/20261115T185848Z_FINAL_PACK/**`（Δ 56.12–71.10；CAS +2/轮；tree 12/12；f38；crash；baseline 4.5358；P 25.04）。
- 目录：`RESULTS.md`、`evidence/runs/20261115_wp09_final_v3b/**`、`..._pack_final/**`、`verify/VERIFY_REPORT_PACK.md`。

## 2. 机制

| 文件 | 机制 |
|---|---|
| `tree.py`/`nodes.py` | compact HAMT（shard≥2 depth1；单条 Leaf；浅 bucket 默认 off）；ShardVector v1/v2/v3 descriptors（无 ShardRoot）；v4 batch pack（`node_pack_oids` 单 head + pack 内 `prev` 链）；节点 LRU 16384；proof base 0/1；verify/GC/entries 变深度 |
| `checkpoint.py`/`runtime.py` | durable 合并提交（3 commits）；legacy 旧时序；`_coerce_root` 透传 format version |
| `storage.py` | `put_node` 批量 256 + executemany；E-230/dedup/读己之写；`object_oid=key`；`content_oid=sha256(raw)` |
| `cbor.py`/`nodes.py`/`hash.py`/`journal.py` | cbor 快速路径/Bucket 缓存/CRC slicing/幂等懒算 |

## 3. 写入量/时延演进

| 方案 | Δ 树写/轮 | CAS 树节点写/轮 | checkpoint | Δ100 total |
|---|---|---|---|---|
| WP-02 原 | 650–657 | 650+ | 87ms 级 | 322–532ms |
| vector v2 | 466 | 466 | 39–47 | 59.5（低载） |
| depth0 | 385 | 385 | 43–55 | 69.06（负载） |
| v3 descriptors | 304 | 304 | 42–59 | 68.60/73.59 |
| shallow bucket | 80 | 80 | 54–62（回归） | 85–94 |
| **v4 node pack** | 305 | **2（1 pack+root）** | **26.5–47.5** | **56.12–71.10** |

## 4. 判据（最终默认 v3 / pack 实验）

- Δ100 F：v3 **68.60/73.59**；pack **56.12–71.10**；均 >50 → 红。
- Δ100 P：32.03（v3）/25.04（pack）≤50；baseline 4.50/4.54s；读回 10000×3；crash 0 丢失/seq1/integrity ok；tree 17/17（L3）/55/55（L4 V3）/12/12（L4 pack）；f38 103+37；shallow/pack 默认 off。
- 消融：`CUI_TREE_COMPACT=0` 145–195ms >50（RED 成立）。

## 5. 裁决选项（未自行选择）

1. **契约口径**：接受 checkpoint-only/P（25–32ms）或重基线（如 ≤80ms）；需人类/GN-004 授权并回写变更档。
2. **进一步格式**：继续减节点构造/cbor/hash（node pack 只减 CAS 写，未减 305 节点构造），或把 ingest 21–34ms 移出 F 临界路径；需新设计。
3. **修复非性能红线后再评估**：① v4+NODE_PACK=0 回退不自包含；② sqlite GC blob hash（pre-existing）。
4. **维持红**：WP-09 不闭合；WP-02 持久化闭合不受影响。

## 6. 残差 / 红线

- **pack 回退缺陷**：v4 基座 + `NODE_PACK=0` 的 v3 root 重启读不回（`CUI-E-202`，missing 55）→ pack 默认 off；需 materialize packed→CAS 或禁止 v4 基座回退。
- **sqlite GC blob hash**：`get` 返回 raw、`object_oid=sha256(stored)`，GC 用 raw 比对 → `CUI-E-226 hash_mismatch`（v3/v4 均现，pre-existing，WP-08）。
- v3/v4 root/vector 格式推进（旧 reader 兼容性 → WP-08）；旧 v1/v2 仅触达 shard 迁移。
- 1e5 内存 / >256KB / R1 1MB 帧守卫 / R4/R6 → WP-02 残差；`u0_anchor_d2.py` 属 GL-B WP-04。
- 机器负载：baseline 4.5s、P 25–32ms（前轮 15.66ms）；pack 最佳 56.12ms 仍红。

## 7. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| L1 tree/checkpoint（多轮） | general | `ses_e297c783dffe4cORmnwN9ofk9E` | 已交付（compact/vector/depth0/v3/pack/shallow gated） |
| L2 ingest/序列化/CAS | general | `ses_e297c561fffe4QQOAS15WI2lhZ` | 已交付 |
| L3 探针/正式证据 | general | `ses_e297c23cdffeLgU3c0bPKfpbux` | 已交付 |
| L4 V3 | general | `ses_e21475b0affeft6P2Q0VSasZ2w` | 已交付（`VERIFY_REPORT_V3.md`） |
| L4 Pack | general | `ses_e21298e31ffeP8g9gC9gDU0Hp4` | 已交付（`VERIFY_REPORT_PACK.md`） |
| L4 前轮 | general | `ses_e22f3f736ffeqBVZJAd7wZ3dh4` | 已交付 |
| GL-A lead | general | `ses_e2a4c9f89ffeS4EFuhR8gGecXY` | 本组主持 |

均无嵌套。

## 8. 是否可关闭 / public 闸门

**不可关闭**（红 + 回退/GC 红线）。无 public 契约闸门包（未写 `public/**`；内部 root/vector v1–v4）。

## 9. 实际写过路径

产品：`cui/root/tree.py`、`cui/root/nodes.py`、`cui/core/checkpoint.py`、`cui/core/runtime.py`（checkpoint/ingest）、`cui/cbor.py`、`cui/adapters/sqlite/storage.py`、`cui/hash.py`、`cui/core/journal.py`。
证据/文档：`landing/GL_A/WP09/**`、`.trae/documents/20261113_模块14_WP09_Delta100优化.md`、`leaves/L1/microbench.py`（STALL 30）。
未写：`cui/api.py`、`public/**`、HTM1、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`、`tests/**`；未跑 1e6/dev/live、未重启核桥、无 pip/弹窗。
