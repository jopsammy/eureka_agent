# ursl-undo-semantics · 人类裁决材料（dossier）

> **性质：仅材料整理。本文件不构成裁决、不宣称任何支线闭合。人类裁决前不得执行任何对应动作。**
> 角色：S5-GLOBAL 人类门材料整理叶。日期：2026-11-13。
> 四锚已读（原文，2026-11-13）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（含 S-D2 / S-D2b / W4-URSL）+ `ledger/{s_d2_package,s_d2b_w0_brief,w4_ursl_brief}.md`。
> 材料三值：**材料整理 = 完成；人类裁决 = 未开始；URSL = 未闭合**。

---

## 0. 事实基线（只读，2026-11-13）

| 项 | 现状 | 说明 |
|---|---|---|
| **V-URSL-1**（P0 语义契约冻结） | **已获人类批准（2026-11-04）** | 含 H-1 `OUT_OF_SCOPE` 首版 + H-2 编译器落位；**不重开** |
| **V-URSL-3**（跨模块传输） | **已裁 C 混合（2026-11-05）** | 传输子项；**不重开** |
| **H-1～H-6** | **采用** | H-1 `OUT_OF_SCOPE` 边界 / H-2 落位模块3 / H-3 UI 延迟 / H-4 压缩上下文归类 / H-5 跨面审批 / H-6 不自动写锚点 |
| 状态口径冲突（C-01～C-03） | **已由 S-D2b 静态归一**（2026-11-07） | 规则 = append-only 较新记录优先、历史不重写；**仍需人类/主线程确认该归一规则** |
| 执行态完成（未闭合） | P0、P1、P2a、P2b、P2c、P3.2、P4.1、W4-URSL 静态实现 | 代码/证据在案，**不等于 URSL 闭合** |
| 静态判据 | W4-URSL：GREEN 8/8、RED 6/6、回归 141 passed / 8 skipped（F40） | `test_reports/ursl/w4_20261108/**` |
| P0 审查 | GN-004 R1–R16 = 阻断；**R17 = 警示放行（无 HARD/SOFT_BLOCK）** | V-URSL-1 已批；S1–S8 观察项部分未处置 |
| 未闭合 | U2–U12 语义能力、P1–P5、URSL 整体 | 不越级宣称 |

> **口径校正（重要）**：四锚顶部 / `branch_gap_audit` 仍写「V-URSL-1 待呈递 / H-1~H-6 待裁 / P1–P5 未开工」，属 **P0 时点快照（stale）**；以 append-only 较新记录为准（`spec.md §18`、`note.md` S-D2b）。**本 dossier 不把已裁项重新列为待裁。**

---

## 1. 待裁清单（4 项；已裁项不重开）

| 编号 | 问题（一句话） | 为什么必须人类裁 | 若不定会阻塞什么 |
|---|---|---|---|
| **URSL-D1** | 是否批准 V-URSL-2：`public/schema` 中 `sa` description 的 PATCH（s0601） | `public/**` 契约变更属受保护/不可逆路径；需 Geass + 人类 | public 契约一致性、F38 桥接口文档 |
| **URSL-D2** | 是否确认 S-D2b 的 C-01～C-03 状态归一规则（append-only 较新记录优先） | 归一规则改变「已批/待裁」的判定口径，属结论认定 | 四锚/G2 回写、URSL 全局状态可判定性 |
| **URSL-D3** | P5.3 终验 [V] 是否通过（六场景人类 + 终验包） | 终验裁决（价值/体验），机器不可替代 | CP-5、URSL 闭合 |
| **URSL-D4** | P2c / P5 live MDLT 窗口是否授权 | live 需真实 dev/会话；涉资源与共享面只读 | P2c/P5 live 证据、终验前置 |

---

## 2. 选择题（推荐项=**仅建议，不代裁**）

### URSL-D1 · V-URSL-2（public `sa` description PATCH）

| 选项 | 内容 | 影响 / 风险 | 回退 |
|---|---|---|---|
| **A（推荐，仅建议）** | 批准 PATCH，走 s0601（Geass 落盘 + CHANGELOG + 消费者审计） | 契约与实现一致；风险=public 变更流程成本 | CHANGELOG 版本回退 |
| B | 暂不 PATCH，保持 public 现状，在 f38 `_contract` 内登记差异 | 零 public 变更；风险=双源语义漂移 | 后续再走 A |
| C | 合并到下一次 public 批量（与其他契约一起） | 减少批次；风险=URSL 契约一致性长期挂账 | 拆出单独 A |

### URSL-D2 · C-01～C-03 状态归一确认

| 选项 | 内容 | 影响 / 风险 | 回退 |
|---|---|---|---|
| **A（推荐，仅建议）** | 认可「append-only 较新记录优先、历史不重写」；G2 时 append 同步四锚 + `current-note` | 消除长期 `当前不可判定`；风险=依赖「较新记录」判定，需写清时点 | 退回 C |
| B | 要求重签（V-URSL-1 / H-1~H-6 / V-URSL-3 全部重新呈裁） | 最严谨；成本高、重复已裁 | 回到 A |
| C | 暂维持 `当前不可判定`，不改四锚顶部 | 零风险；后续叶无法据此判定全局状态 | 回到 A/B |

### URSL-D3 · P5.3 终验 [V]

| 选项 | 内容 | 影响 / 风险 | 回退 |
|---|---|---|---|
| A | 批准（六场景 + 终验包通过） | URSL 可进收口；风险=残余 U2–U12 未闭合不可混同 | 撤回批准 |
| **B（推荐，仅建议）** | 有条件批准：条件 = U2–U12 全绿 + 双通道 + GN-004 终审 + G2 | 诚实收口 | 条件未满足维持未闭合 |
| C | 不批准 | 零风险；URSL 长期未闭合 | 后续再呈 |

### URSL-D4 · P2c / P5 live 窗口授权

| 选项 | 内容 | 影响 / 风险 | 回退 |
|---|---|---|---|
| **A（推荐，仅建议）** | 批准单窗 live（offset 实例，attach 共享核/桥只读；F40；单案 ≤120s/整轮 ≤300s） | 取得 live 证据；风险=资源/时窗 | 停止实例，回到静态 |
| B | 只批只读静态复核，不跑 live | 零风险；P2c/P5 live 证据缺失 | 后续再呈 A |
| C | 不批 | 零风险；终验前置缺 | 回到 A/B |

---

## 3. 证据包（可复核）

### 3.1 已证

| 事实 | 证据路径 |
|---|---|
| V-URSL-1 已批准（2026-11-04）；V-URSL-3 已裁 C 混合（2026-11-05）；H-1~H-6 已采用 | `note.md` §「人类裁决回灌（2026-11-04）」；`spec.md §18` 前置确认；`ledger/s_d2b_w0_brief.md §1.2` |
| 状态归一规则（append-only 较新记录优先）已落纸 | `note.md` S-D2b 段；`ledger/s_d2b_w0_brief.md §1.2/§1.3` |
| W4-URSL 静态实现：`state.py`（状态机 + `ReceiptIndex`）/ `bridge.py`（桥路由内核 + 失败隔离） | 模块3 `undo_semantics/{state,bridge,__init__}.py`；`ledger/w4_ursl_brief.md` |
| F40 证据：GREEN 8/8、RED 6/6、回归 141 passed / 8 skipped | `test_reports/ursl/w4_20261108/**` |
| P0/P1/P2a/P2b/P2c/P3.2/P4.1 执行态记录 | `note.md` 各 append 段；`tasks.md` 各执行台账；`checklist.md` §十一～§二十四 |
| DR-F1/F2 写权追认（F38 owner 授权；代码保留） | `spec.md §17.5`；`.trae/documents/20261105_模块0_S5收尾待裁事项.md §一` |
| 契约 schema 已落（10 件）+ 非法/合法 fixtures | `contract/*.schema.json`；`contract/fixtures/**`；`contract/validate_contracts.py` |

### 3.2 未证

| 事实 | 缺口 |
|---|---|
| U2–U12 语义能力全绿 | 未闭合；只有静态实现与部分证据 |
| P2c / P5 live（真实 dev/会话） | 未跑 |
| 跨模块传输真实执行（in-process facade → 真实 F38） | 依赖 F38 `_contract` 1.1.0 登记 + 桥端点 |
| 索引/锚点自动回写（H-6 = 不自动） | 设计已定，未实现验证 |

### 3.3 当前不可判定

| 事实 | 原因 |
|---|---|
| URSL 全局红/绿 | U2–U12 未闭合 + live 未跑 + GN-004 终审/人类 [V] 未取得 |
| `cui.control/1.1.0` 契约一致性 | F38 `_contract.md` 0 次登记（代码在盘）⇒ G-U-01 |
| 桥 `/undo` `/recovery` 可达性 | 桥端点缺失 ⇒ G-U-02 `BLOCKED(no_bridge_route)` |
| session 腿真实执行 | 默认未接 F28 执行器 ⇒ 只能诚实 `partial`（G-U-03） |

---

## 4. 前置条件（明确哪些现在不能开）

| 前置 | 状态 | 说明 |
|---|---|---|
| **F38 `_contract.md` 登记 `cui.control/1.1.0` / `cui.undo/1.0.0`** | **未做（F38 owner）** | W4-O1；代码在盘、文档缺登记 |
| module0 桥注册 `/undo` `/recovery` | **未做（f28 WP2）** | W4-O3；模块0 不 import 模块3 |
| session 腿真实 F28 执行器 | **未做（f28 C3/C4）** | W4-O4；双腿只能 `partial` |
| `public/**` PATCH（V-URSL-2） | **未做** | 需 Geass + 人类 + s0601 |
| live 窗口 | **未开** | 当前不开；需 leave offset + F40 + 共享面只读 |
| 共享核 4096 / 桥 8770 / 23333 | 只读、不触 | 不得重启/替换 |
| 四锚 / `current-note` G2 回写 | 主线程 | 本叶不写 |

---

## 5. 声明

- 本文件**仅材料**：**不代人类裁决**。
- **V-URSL-1 / V-URSL-3 / H-1~H-6 已裁，不重开**；本文件只列剩余待裁项。
- 本文件**不宣称** URSL / U2–U12 / P1–P5 / CP-5 任何闭合；「执行态完成」≠ 闭合。
- **人类裁决前，任何对应执行动作不得开始**（尤其 public PATCH、live、桥端点变更）。
