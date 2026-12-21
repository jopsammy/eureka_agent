# GL-A · WP-09 最终收口（Pack 默认 on · 2026-11-15）

> 状态（**本文件头部为旧表述引文，已被 §9 收敛**）：**1e4 字面目标达成（临界 PASS）；不是已闭合**。闭合仍须 GN-004 + 人类 `[V]`。
> 最终：`CUI_TREE_NODE_PACK` 默认 **on**；v4 pack（1 CAS + 1 root）+ 节点单遍直构；`CUI_TREE_SHALLOW_BUCKET` off。
> **修订提示（2026-11-15 · OB 收口）**：结论口径以 `OB_CLOSEOUT_20261115.md` 为准——**用户裁决 1e4 median ≤50 PASS；仍负载敏感（记录样本）；不据此宣称闭合**。pack 默认 on/off **待用户裁，未翻转**；`can_close_wp09=false`，剩余门见 §9。
> **修订提示（2026-11-15 · Pack on 用户裁决，追加）**：人类已裁 **`CUI_TREE_NODE_PACK` 默认 on**（产品本轮**无改动**，代码本已 on）；**pack prev 链 retention 归 WP-08**；1e4 median PASS（≤50）；1e5 Δ **61.28ms 为非目标残差**（不改数字）；`can_close_wp09` **仍 false**（GN-004 + 人类 `[V]` 未闭）。旧"待裁"引文保留为历史，见 §9。

## 1. 结果

- 1e4 Δ100 F：L4 **45.22 / 34.45 / 39.77ms**（≤50，临界）；GL-A 单跑 **36.87ms**；P **18.33ms**；baseline **3.01s**；读回 10000/10000/10000。
- `NODE_PACK=0` v3 **46.59ms**；`COMPACT=0` **112.40ms**（RED 成立）。
- f38 **103+37**；redteam **14+45**（A-OSS-05 PASS）；tree/vector/canonical parity/pack rollback PASS；crash 1000/1000、integrity ok。
- 1e5 轻量：baseline 38.3s、Δ **61.28ms**（非 1e4 目标，记录）。

## 2. 机制 / 写量

- 304 节点 → **1 pack（~137KB）+ 1 root**；`RootNode` v4 `node_pack_oids`（单 head + pack 内 `prev` 链）；`_load_pack`/`_load_node`/GC `nodepack`/restart。
- 节点 canonical/hash 单遍直构 + entry 字节复用：组件构造 **−42.9%**；checkpoint ~30.3ms（A/B）。
- v4→v3 回退自包含（`_materialize_packed_nodes`）；`NODE_PACK=0` 回退可用。

## 3. 红先证 / 消融 / 器械

- RED：`COMPACT=0` 112.4ms；tree/pack 篡改/缺 pack/删节点必红；crash green vs red。
- 消融：pack on vs v3（36.87–45.22 vs 46.59）；pack 写 304→2。
- 器械：written 305、pack=1、entries/verify、f38/redteam 原文、PID/退出、orphans=[]。

## 4. 残差

- pack `prev` 链历史增长（冷启整链加载；retention/compaction 后续）。
- sqlite GC blob hash（pre-existing，WP-08）。
- v1–v4 旧 reader 兼容（WP-08）。
- 1e5 Δ 61.28ms 非 1e4 目标；负载敏感（临界 45–50）。
- 无 public 契约写入。

## 5. 叶 task_id（逐字）

| 叶 | actual_agent_id | 状态 |
|---|---|---|
| L1 tree/checkpoint（多轮） | `ses_e297c783dffe4cORmnwN9ofk9E` | 已交付 |
| L2 续优化（nodes/tree） | `ses_e2080c289ffekfVKMJkSleYlDM` | 已交付 |
| L3 探针/正式证据 | `ses_e297c23cdffeLgU3c0bPKfpbux` | 已交付 |
| L4 V3 | `ses_e21475b0affeft6P2Q0VSasZ2w` | 已交付 |
| L4 Pack | `ses_e21298e31ffeP8g9gC9gDU0Hp4` | 已交付 |
| L4 Pack final | `ses_e2061a777ffeKjXEjpEQ7hy4E8` | 已交付（`VERIFY_REPORT_FINAL_PACK.md`） |
| L4 前轮 | `ses_e22f3f736ffeqBVZJAd7wZ3dh4` | 已交付 |
| GL-A lead | `ses_e2a4c9f89ffeS4EFuhR8gGecXY` | 本组主持 |

## 6. 是否可交主线程 / public 闸门

**可交主线程**（1e4 目标临界 PASS；残差显式）进入 GN-004/人类；**不宣称 WP-09 已闭合**。**无 public 契约闸门包**（未写 `public/**`；内部 root/vector v1–v4）。

## 7. 实际写过路径

产品：`cui/root/tree.py`、`cui/root/nodes.py`（本轮）；`cui/cbor.py` 未改。
证据/文档：`landing/GL_A/WP09/**`、`.trae/documents/20261113_模块14_WP09_Delta100优化.md`、`leaves/L1/microbench.py`（STALL 30）。
未写：`cui/core/runtime.py`、`cui/adapters/sqlite/storage.py`、`cui/api.py`、`public/**`、tests、HTM1、`.eureka/**`、`.anchors/**`、cherry、`.trae/**`、`current-note.md`；未跑 1e6/dev/live、未重启核桥、无 pip/弹窗。

---

## 9. OB 修订段（2026-11-15 · 追加，保留旧文）

> 本节为 OB-2..OB-6 收口口径，**追加不删旧文**；明细见 `OB_CLOSEOUT_20261115.md`。

- **OB-4 ledger**：`ledger.json` 新增 `user_verdict`（1e4 median ≤50 PASS；不跑 1e6）、`verdict=PASS_USER_MEDIAN_LE_50`、`closeout_status=docs_complete_pending_pack_default_and_review`、`can_close_wp09=false`；L1/L2/L3/L4/GL-A `task_id` **逐字保留**，未伪造新 ID。
- **OB-5 表述**：旧文引文——"1e4 **字面目标达成（临界 PASS）**"、`status="1e4_target_met_critical_not_closed"`、`verdict="PASS_CRITICAL"`；旧披露引文为 run A `2/6`（59.91/52.81）；**R3 机械修正为 `3/6`（59.9064/52.8073/50.3669）**。现行口径 = "**用户裁决 median ≤50 PASS；仍负载敏感；不据此宣称闭合**"。数字未改。
- **OB-6 git baseline**：模块14 **未被 git 跟踪**（`git status` 显示 `??`、`git ls-files` 0 行），**无机械 diff baseline**；本轮以只读证据 + 文件快照/哈希为准，**不声称 git diff 证明**。
- **OB-2 pack default**：当前实现默认 **on**（`tree.py:118`）；**最终 on/off 待用户裁，本轮未翻转/不改产品**；v3 fallback（`CUI_TREE_NODE_PACK=0`）仍可用。
- **OB-3 GC**：sqlite GC blob hash（`object_oid=sha256(stored)` vs `get` raw）为 **pre-existing，归 WP-08**，**非 WP-09 红**；未修 storage。
- **剩余门**：OB-2 用户裁 + GN-004 + 人类 `[V]`；全过方可宣称闭合。**本文件不是闭合声明**。

### 9.1 Pack on 用户裁决段（2026-11-15 · 追加，保留 §9 旧文）

> 本节记录人类对 OB-2 的最终裁决；**数字未改**，不为任何门伪造通过。

- **OB-2 裁决结果**：`CUI_TREE_NODE_PACK` 默认 **on** —— **人类裁决（2026-11-15）**；**本轮产品零改动**（`cui/root/tree.py` 代码早已默认 on：`raw is None → return True`）。
- **旧表述引文（保留）**："`pack` 默认 on/off **待用户裁**，未裁前**不翻转**"（§5 修订提示 / §9 OB-2 原文）；该 pending 口径已由本节裁决取代，原文不删以便回溯。
- **1e4 结果**：median **≤50 PASS**（L4 45.22/34.45/39.77ms；GL-A 单跑 36.87ms）；判据为 6 轮中位，仍**负载敏感**（run A **3/6** 样本 >50：59.9064/52.8073/50.3669；旧 2/6 引文已修正）。
- **1e5 残差**：Δ **61.28ms**（baseline 38.3s）——**非 WP-09 目标**，仅记录，不作为 WP-09 判据。
- **retention 归属**：pack `prev` 链历史增长 / retention / compaction → **归 WP-08**（`retention_owner=WP-08`），**不是 WP-09 的门**；OB-3（sqlite GC blob hash）与 v1–v4 旧 reader 仍归 WP-08。
- **剩余门（收敛后）**：**GN-004 独立审查** + **人类 `[V]` 闭合裁决**；`can_close_wp09=false`，**本文件不是闭合声明**。
- **产品翻转**：**无**（pack on 是既有代码默认；本轮仅文档/台账同步）。


## 10. R3 机械收口 / 重跑（2026-11-16 追加）

- GN-004 R3 = **CAUTION-PASS**；SB-B 已消解；1e4 pack **5/5 median ≤50**（38.9494/43.6423/43.5048/41.4107/49.6005，最差 49.6005）。
- 本轮 F40 重跑 `20261116T024855Z_31324`：pack **47.5483ms**；v3 **57.4467ms**（非产品门/scope 残差）；f38 **103+37**；crash **1000/1000、seq=1、integrity ok、tree_entries=1000**。
- `samples_over_50_run_A` 修正为 **3/6 (59.9064, 52.8073, 50.3669)**；`numbers_provenance` 指向 O(1) 后代码/R3/runs；retention/GC 由 **WP-08 已交付**；V3 旧 46.59 仅历史。
- 旧变更档 `20261113_模块14_WP09_Delta100优化.md` 已 status 同步（旧红文保留为历史）；`can_close_wp09=false` 不变（GN-004 汇总 + 人类 [V]）。
