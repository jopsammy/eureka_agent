# WP-09 · 最终结果（Pack 默认 on · 2026-11-15）

- 状态（**旧表述引文**）：**1e4 字面目标达成（临界 PASS）；不是已闭合**（GN-004/人类待做）。
- 状态（**2026-11-15 OB 收口口径**）：**用户裁决 1e4 median ≤50 PASS；仍负载敏感（记录样本）；不据此宣称闭合**；`can_close_wp09=false`，剩余门见 `OB_CLOSEOUT_20261115.md`。数字未改。
- 状态（**2026-11-15 Pack on 裁决，追加**）：**`CUI_TREE_NODE_PACK` 默认 on 已由人类裁决**（产品本轮无改动）；**pack prev 链 retention 归 WP-08**；1e5 Δ **61.28ms 为非目标残差**；`can_close_wp09` **仍 false**（GN-004 + 人类 `[V]` 未闭）。
- 代码：`cui/root/tree.py`（pack 默认 on）、`cui/root/nodes.py`（单遍 canonical/hash）、`cui/cbor.py` 未改；`cui/core/freshness.py` 由 WP-05 叶修复 host 名（A-OSS-05 转绿）。
- 入口：F40 + `heavy_case_lock.py`；只跑 1e4（1e5 轻量记录），不跑 1e6。

## 1. 最终数据（L4 独立 / GL-A 单跑）

| 判据 | 门槛 | 结果 |
|---|---|---|
| 1e4 Δ100 F（pack on，6 轮） | ≤50ms | L4 **45.22 / 34.45 / 39.77ms**（三次独立，临界）；GL-A **36.87ms**（ckpt 18.1–25.5 + ingest 15.0–31.9；written 305） |
| `CUI_TREE_NODE_PACK=0` v3 | — | **46.59ms**（1e4 功能/读回 PASS） |
| `CUI_TREE_COMPACT=0` 消融 | >50ms | **112.40ms**（RED 成立） |
| Δ100 P | ≤50ms | **18.33ms** |
| 1e4 baseline | ≤30s | **3.01s**；读回 10000/10000/10000 |
| 崩溃恢复（真 kill） | 0 丢失/非静默 | 1000/1000、seq=1、integrity ok |
| tree/vector/canonical parity/pack rollback | 全绿 | PASS（canonical 2025/0；v4→v3 回退 60/60 + verify） |
| f38 | 103+37 | **103 passed, 37 subtests** |
| redteam | 14+45 | **14 passed, 45 subtests**（A-OSS-05 PASS） |
| 1e5 轻量 | 记录 | baseline 38.3s、Δ 61.28ms、1 pack（非 1e4 目标） |

## 2. 机制

- v4 `RootNode` `node_pack_oids`（单 head + pack 内 `prev` 链）+ `shard_vector_oid`；304 节点 → **1 CAS pack + 1 root**；`_load_pack`/`_load_node`/GC `nodepack`/restart。
- 节点 canonical/hash 单遍直构 + entry 字节复用：组件构造 **13.58→7.76ms（−42.9%）**；pack checkpoint ~30.3ms（A/B）。
- v4→v3 回退自包含（`_materialize_packed_nodes`）；`CUI_TREE_SHALLOW_BUCKET` 默认 off。

## 3. 红先证 / 消融 / 器械

- RED：`CUI_TREE_COMPACT=0` 112.40ms >50；tree/pack 篡改/缺 pack/删节点必显式失败；crash green vs red。
- 消融：pack on 36.87–45.22 vs v3 46.59；`COMPACT=0` 112.4；canonical parity 2025 全红→绿。
- 器械：written 305、pack=1、entries/verify、f38/redteam 原文、PID/退出、orphans=[]。

## 4. 残差

- pack `prev` 链随 checkpoint 增长（冷启整链加载；retention/compaction 后续——**retention_owner=WP-08**，非 WP-09 门）。
- sqlite GC blob hash（`object_oid=sha256(stored)` vs `get` raw；pre-existing，WP-08）。
- v1–v4 root/vector 旧 reader 兼容（WP-08）。
- 1e5 Δ 61.28ms 非 1e4 目标；load 敏感（临界 45–50）。
- 无 public 契约写入。

## 5. 结论

**WP-09 1e4 用户裁决 median ≤50 PASS（pack 默认 on 已裁；retention 归 WP-08）；可交主线程进入 GN-004/人类；不是已闭合。** 证据：`verify/VERIFY_REPORT_FINAL_PACK.md`、`verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`、`evidence/runs/20261115_wp09_pack_default/**`。旧“字面目标达成（临界 PASS）”表述保留为历史引文（见下行注）。

> OB 收口注（2026-11-15，只改措辞不改数字）：上述"字面目标达成（临界 PASS）"为旧表述引文；现行口径 = **用户裁决 median ≤50 PASS；仍负载敏感；不据此宣称闭合**。pack 默认 on/off 待用户裁（本轮未翻转）；GC blob hash pre-existing 归 WP-08；模块14 无 git baseline。详见 `OB_CLOSEOUT_20261115.md` 与 `ledger.json`。
>
> Pack on 注（2026-11-15 追加，只改状态不改数字）：**pack 默认 on 已裁（人类裁决）**，本轮产品零改动；**retention（pack prev 链增长）归 WP-08**；1e5 Δ 61.28ms 非 WP-09 目标；**WP-09 仍未闭合**（GN-004 + 人类 `[V]`）。旧"待用户裁"表述为历史引文。


## 6. R3 机械收口（2026-11-16 追加）

- **R3 5/5**：GN-004 复算 medians **38.9494 / 43.6423 / 43.5048 / 41.4107 / 49.6005ms**（最差 49.6005，余量 0.40ms；不写成稳定/有余量）。
- **本轮 F40 重跑**：run_id `20261116T024855Z_31324`；pack median **47.5483ms**（1/6 >50）；v3 median **57.4467ms**（5/6 >50，**非产品门**）；f38 **103+37**；crash **1000/1000, seq=1, integrity=ok, tree_entries=1000**。
- **A 轮披露修正**：`samples_over_50_run_A=3/6 (59.9064, 52.8073, 50.3669)`（旧 2/6 已作废）。
- **V3 scope**：pack off 56.9–71.1 >50 为 **scope 残差，不纳入产品 50ms 门**；pack on 才是产品路径；旧 46.59 仅供历史回退功能参考。
- **残差**：retention/compaction 与 sqlite GC blob hash **已由 WP-08 交付**；V3/1e5/compaction 轮记录；`can_close_wp09=false`（GN-004/人类门未闭）。
- 证据：`rerun_20261116/run2/**`、`gn004/WP09_R3/**`、`ledger.json`。
