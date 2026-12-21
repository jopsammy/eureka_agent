# GL-C · WP-08（对账 / 边界）组级收口 / 闸门包

- 日期：2026-11-15
- 角色：GL-C 组级 lead（WP-07 已交主线程；本轮 WP-08，首发 W-VERIFY-1）
- 组级基线：`GL_C_WP08_GROUP_CONTRACT.md`；数据：`RESULTS.md`；台账：`ledger.json`
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-08, topology.md §10.6, checklist.md C-AD-14/16/18}`

> **状态更新（2026-11-16 同步）**：后续轮已补：
> - **C-AD-14 = PASS（产品 I/O）**——人类 2026-11-15 裁决 `during = 产品 I/O`；preempt p95 0.62–0.69ms / slice 24.5–27.6ms / RSS 82–102MB / ratio 0.93–1.07；**CPU-spin 2.06–2.64 残差保留**（最终 `[V]` 须显式接受 I/O 口径）。
> - **WM 双投影** = 已落地 + 独立核验（`consistent=True`）；**fs 退役** = 已做（`CUI-E-506` + `FS_RETIRED`）；**P0 三红修复 + B-HOM runtime 接线 + BLK-9 全绿批次** 已交付。
> - **WP-08 整体仍未闭合**：C-AD-16 8 态 **4/8 producer（PARTIAL）**；G-7 `root_pointer.stale` 字段仍 `null`；GC keep-roots 语义待人类接受；R4 跨片 2PC；O-2/O-4/O-8/O-10/O-11/O-12 等残差。闭合归 GN-004 / 人类 `[V]`。
> - 本文 §0/§2 的 `BLOCKED(pending_WP06)`、`fs 未做`、`未写 runtime.py` 均为**首轮历史表述**，现行口径见 `ledger.json`（`verdict_current` + 各 round）与 `C_AD_14_MEASURED_PRODUCT.md`。

---

## 0. 组级判定（逐项三值；**不宣称 WP-08 整体闭合**）

| 项 | 判定 | 依据 |
|---|---|---|
| **W-VERIFY-1** | **已闭合（叶级 + 通道 A + 独立核验）** | 并集 41；1e5 100000；root 逐字一致；红先证 21；独立核验 PASS。跨片 2PC 仍 R4 |
| **G-7 / C-AD-18** | **已达成非 ready（叶级 + 独立核验）**；显式 `root_pointer.stale` 字段 = 待接线 | 注入 → `state=degraded` + `CUI-E-213`；消融 ready（必红）；写回恢复；G-1 保持；PRE-F1 未削弱 |
| **F-2** | **已闭合（叶级 + 独立核验）** | 删 blob → `ok=false/reason=missing_content`；消融必红；写回恢复 |
| rename | 验证 PASS（D2 path-only，id/generation/body_hash 不变） | 独立复跑；tree 层缺口按 spec §13.8 保留（不越权改 tree.py） |
| >4KB | 验证 PASS（`oversize_blind`+DEGRADED） | 独立复跑 |
| crc32c | 验证 PASS（损坏 → `CUI-E-301`） | 独立复跑 |
| fs 退役 | **旧表述引文：未做 / 待裁决（历史）** → 现行 **已做（`CUI-E-506` + `FS_RETIRED`）** | 见顶部状态更新 / `WP08_GC_RETENTION_FS.md §3` |
| 对账 / `last_cui_seq/root` 双投影 | **旧表述引文：pending WP-06（历史）** → 现行 **已落地 + 独立核验（`consistent=True`）** | 见 `WM_CAD14_ROUND.md §1/§2` |
| C-AD-14 | **旧表述引文：`BLOCKED(pending_WP06)`（历史）** → 现行：**PASS（产品 I/O）** | 四指标后续已测；see 顶部状态更新 |
| C-AD-16 | healthz **PASS（子项）**；8 态 **PARTIAL/UNDECIDABLE** | ratio 1.023；仓内仅 4 态有 producer |

**GL-C 不自行宣称 WP-08 整体闭合；最终验收归主线程 / GN-004 / 人类。**

---

## 1. 关键数字（可复算）

- W-VERIFY-1：RED `leaf_count=21`；GREEN shards=1/8 均 **41**（rows 41）；1e5 **100000 / 2.13s**；root 与 rowid 重算逐字一致。
- G-7：清空 registry + 翻 ROOT → `degraded` + `CUI-E-213`；消融 ready；写回 ready；G-1 old-gen ready。
- F-2：`ok=false`/`missing_content`；消融 `ok=true`。
- >4KB：5120B → `oversize_blind`+`DEGRADED`；crc32c 篡改 → `CUI-E-301`。
- C-AD-16 healthz：2000 次均值 0.0116–0.0123ms；10× 文件 ratio 1.023。
- F40（有效轮）：通道 A `PASS=8`；独立 `PASS=14`；`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`orphans=[]`。

---

## 2. 闸门包 / 未闭合项

| ID | 项 | 状态 | 去向 |
|---|---|---|---|
| **WP08-G7-STALE** | G-7 已达成「非 ready」（degraded + CUI-E-213），但 `status().root_pointer.stale` 字段实测 `null`（reason=`attach_gates_failed`）。C-AD-18 字面「非 ready / 显式 stale」已满足「非 ready」；如需该字段显式 stale | 可选增强 | 需 **runtime 接线（GL-A 令牌）**；本轮不越权 |
| **WP08-WM** | `last_cui_seq/root` 双投影对账 | **旧表述引文：`pending WP-06`（历史）** → 现行 **已落地 + 独立核验** | 见 `WM_CAD14_ROUND.md §1/§2` |
| **WP08-FS** | fs 退役开关 | **旧表述引文：`未做`（历史）** → 现行 **已做（`CUI-E-506` + `FS_RETIRED`）** | 见 `WP08_GC_RETENTION_FS.md §3` |
| **WP08-CAD14** | 对账让路四指标（preempt p95/ratio/slice/RSS） | **旧表述引文：`BLOCKED(pending_WP06)`（历史）** → 现行 **PASS（产品 I/O，CPU-spin 残差）** | 见 `C_AD_14_MEASURED_PRODUCT.md` |
| **WP08-CAD16** | 8 态仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer；INITIALIZING/DRAINING 等无内部来源 | **PARTIAL/UNDECIDABLE** | 待 WP-05/06 状态来源；不硬凑 |
| R4（承接） | `router.db` ↔ `shard_n.db` 跨库非原子 | 未解 | WP-08 / 后续 |
| G-1 | ROOT 老代 fallback 仍 ready（`root_pointer.rollback` 可观测） | 保持（PRE 已登记） | 后续契约批 |
| D-T（探针轮） | Leaf-3 首轮 G7/CRC 断言接反 / durable 未提交即读，已由全绿轮取代 | 已处置 | 证据保留 |

---

## 3. 是否可交主线程

**建议：可交主线程**（W-VERIFY-1 / G-7 / F-2 三项已实现 + 通道 A + 独立核验；rename/>4KB/crc32c 已验证），**但 WP-08 整体不闭合**：

- **旧表述引文（历史）**：「必须随附：`WP08-WM`（双投影对账）与 `WP08-CAD14` 依赖 WP-06；WP-06 返回后本组需整合并复跑」→ **现行已解除**（WM 一致、C-AD-14 产品 I/O PASS）。
- **仍需裁决 / 保留**：`WP08-G7-STALE`（是否要求 `root_pointer.stale` 字段显式）、`WP08-CAD16` 8 态来源（4/8 producer）、GC keep-roots 接受、R4 跨片 2PC。
- 不得据此宣称「多写者下跨库 root/MMR 承诺安全」（R4 未解）或「WP-08 全部闭合」。

---

## 4. 叶 task_id 台账（逐字；GL-C 从 `task` 工具结果捕获）

| 节点 | subagent_type | actual_agent_id（逐字） | 状态 | 第二落点 |
|---|---|---|---|---|
| Leaf-1（W-VERIFY-1 实现） | general | `ses_e20493941ffe8cefY5i493fXBT` | 已完成（叶级） | `impl/wverify1/LEAF1_REPORT.md` |
| Leaf-2（G-7 + F-2 实现） | general | `ses_e204912c7ffedr0b4aCOf3xQ4C` | 已完成（叶级；本轮续接同 ID） | `impl/g7_f2/LEAF2_REPORT.md` |
| Leaf-3（通道 A + F40 + 1e5） | general | `ses_e20424d45ffeSUaiqfdBA0C7QK` | 已完成（探针层） | `impl/probe/LEAF3_REPORT.md` |
| Leaf-4（独立核验） | general | `ses_e203ba6a6ffePSLPSCgWOH41ta` | 已完成（独立） | `impl/verify/VERIFY_WP08.md` |

- 无再嵌套子代理；无 ID 丢失；Leaf-2 续接用同一 task_id。

---

## 5. 实际写过路径

**产品代码（首轮三文件）**：
1. `modules/模块0_核适配层/u0_anchor_index.py`（W-VERIFY-1：`_reload_mmr` + `_flush_shard`/`delete` 调用）
2. `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`（G-7：`root_binding` + `read_root` 交叉校验）
3. `modules/模块14_崔判官系统/cui/compat.py`（F-2：verify 消费 `missing_content`）

**后续轮追加写面（2026-11-15/16，见 `GL_C_WP08_WIRING_ADDENDUM.md` / `B_HOM_01_WIRING.md` / `P0_THREE_RED.md`）**：
4. `cui/core/runtime.py`（C-AD-14 `reconcile_walk` + fs 单分支 + B-HOM `set_closure_policy`/`closure_gate` + checkpoint 首行 gate + B-REC-01 round budget/cursor/resume）
5. `cui/root/tree.py`、`cui/root/nodes.py`（pack 链 retention / compaction）
6. `cui/adapters/fs/**`（`CUI_FS_RETIRED` 退役开关）

**变更档**：`.trae/documents/20261115_模块14_WP08_对账边界.md`

**组包**：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/**`
- `GL_C_WP08_GROUP_CONTRACT.md`、`RESULTS.md`、`GL_C_WP08_CLOSEOUT.md`、`ledger.json`
- `impl/wverify1/**`、`impl/g7_f2/**`、`impl/probe/**`、`impl/verify/**`

**未写**：`cui/cbor.py`、`cui/core/checkpoint.py`、`cui/api.py`、`public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/rules/**`、`.trae/specs/**`、根 `AGENTS.md`、`current-note.md`。

> **口径更正（2026-11-16）**：旧表述曾把 `cui/core/runtime.py`、`cui/root/tree.py`、`cui/root/nodes.py` 列入未写；这些文件已在后续接线/pack 轮写入（见上「后续轮追加写面」）。`checkpoint.py` / `cbor.py` / `api.py` 仍未写。

**未执行**：未跑 1e6/1e7、未跑 dev/live、未重启核/桥、未 pip、未弹窗；1e5/重活持 `heavy_case_lock`（已释放）。
