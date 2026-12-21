# RD_DECISIONS — Rd R0 决策登记（七项逐项：批准 / 默认 / 仍待）

> **阶段**：R0（定义冻结）｜**owner**：Rd R0 冻结叶（leaf）｜**整合方**：group lead
> **性质**：R0 决策登记。逐项映射 `leaves/L5_classify_action.md §9`（S9 R0 人类决策清单）与 `RD_FULL_PLAN.md §S9`，记录**人类 R0 已批 / 计划保守默认 / 仍待人类**三态。**只登记，不执行、不跑测试、不起进程。**
> **口径**：`批准` = 人类已显式批；`默认` = 未见人类单独批准，按计划保守默认登记（保守、可回退、不放大 claim）；`仍待` = 需人类后续裁决。

---

## 召回记录（本节点三项纪律逐项点名）

- **我是谁**：Rd R0 冻结叶（leaf），负责 R0 决策登记。
- **当前节点**：R0——写 `RD_DECISIONS.md`，逐项登记七项决策三态。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：执行叶；产物 = 本文件；证据落点 = 本文件 + `RD_EVIDENCE_INDEX.md`；不创建代表、不裁定。
- **② 石心十人（TSL = cross-branch-coordination）**：写自身目录叶；I-1 锚点先行（从 `L5 §9`/`RD_FULL_PLAN §S9` 承接）、I-7 各锚其锚；无涉争面、无停手需求。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：叶角色；本叶闭合 = 决策登记；不自我闭合、不把「默认」写成「批准」、不越级宣称执行授权。

---

## 一、决策状态总表（七项）

| # | 决策项（`L5 §9` 原文） | 本 R0 状态 | 取值 / 结论 | 依据（人类 R0 逐字 / 计划默认） |
|---|---|---|---|---|
| 1 | 解除暂停 / 授权 Rd | **批准** | **Full Rd（R0–R6）**（非「半 Rd」）；`cui-panguan` 仅本 Rd 范围解冻；执行态→`AUTHORIZED-R0` | 人类 R0：「范围 = **Full Rd**（R0–R6）」 |
| 2 | trace 授权（B0） | **批准** | **opt-in 真实 trace**（`source=live-optin`，带 `consent_ref`） | 人类 R0：「trace = **opt-in 真实 trace**」 |
| 3 | 阈值冻结（R0） | **批准（占位口径）** | 按计划**占位值**冻结七阈值（`R0-PLACEHOLDER`），非产品默认/非真实九成 | 人类 R0：「阈值/样本 = **用计划占位值**」 |
| 4 | session-leg 范围 | **默认** | **artifact-only**（messages/parts 不纳入第一轮；session-leg 归 C 类高代价） | 「未单独批准的项按计划保守默认：session-leg=artifact-only」 |
| 5 | 是否允许 S3 随机化 | **默认（S3 = off）** | **不允许**随机化 → **causal 留空**（不得声称因果，只能 model-based） | 「S3 随机化=不允许（causal 留空）」 |
| 6 | G2a 与 R1 并行 | **默认（parallel）** | **并行**（G2a 可与 R1 并行；G2a 失败即停策略探针） | 「G2a 与 R1 并行」 |
| 7 | 正式样本量 | **默认（pilot→main）** | `n_pilot=12 sessions/≥24 windows`；`n_main=PENDING-PILOT`（pilot 后按 `L1 §3.f` 预注册） | 「样本先 pilot 再预注册 main n」 |

> **不混淆三态**：第 4/5/6/7 项为**计划保守默认**，**不等于**人类单独批准；默认项在执行到对应门前，仍受 §三「仍待人类」约束。

---

## 二、逐项明细

### 决策 1 · 解除暂停 / 授权 Rd —— **批准（Full Rd）**

| 字段 | 内容 |
|---|---|
| 结论 | Full Rd（R0–R6）获批；`cui-panguan` **仅在本 Rd 范围内**解冻 |
| 迁移 | `BLOCKED / 未进入执行` → `AUTHORIZED-R0`（仅 R0 定义冻结） |
| 边界 | R0 授权 ≠ R1–R6 可跑；各门（G1–G6）与运行时前置仍需各自判定/授权 |
| 依据 | `RD_PREREG.md §一 R0-DECISION-20261120`；人类 R0 逐字 |
| 影响 | 决定能否进入执行；Full Rd 含第 4/5 步（策略 + 分类） |

### 决策 2 · trace 授权 —— **批准（opt-in 真实 trace）**

| 字段 | 内容 |
|---|---|
| 结论 | `source=live-optin` 真实 trace 获授权；必带 `consent_ref=consent-rd-20261120-01` |
| 前置 | 无 consent/失效/过期/scope 不符 → 不采集；撤回即停采 + 按 ref 删除 |
| 边界 | `replay-private` 不得冒充 live；合成**不得**替代分类证据 |
| 依据 | `RD_PREREG.md §二 consent_record`；`RD_TRACE_SCHEMA.md §三`；`L1 §3.a/§3.h` |
| 影响 | 决定能否得 `production-conditional`；无真实 trace → G1 恒不闭合、分类 `BLOCKED` |

### 决策 3 · 阈值冻结 —— **批准（占位口径）**

| 字段 | 内容 |
|---|---|
| 结论 | 七阈值按计划**占位值**冻结：`ε_fp=0.01 / C_min=0.90 / ρ_max=1.0 / B_max=65536 / R_min=0.95 / F_min=0.95 / E_low=2 engineer-days` |
| 性质 | 全部 `R0-PLACEHOLDER`：**计划占位值，非产品默认、非真实九成承诺**；见结果前锁定，事后不可改（事后改 = 该 PREREG `BLOCKED`） |
| 边界 | `ε_fp+C_min` 仅支持 `false_protection`/`coverage` 两项部分评估；**A/B/C 正式分类需七门齐** |
| 依据 | `RD_PREREG.md §三 阈值冻结表`；`RD_FULL_PLAN §S7.1`；GN-004 SB-3 |
| 影响 | 阈值未冻结 → 无法分类；本项已按占位冻结，使「可算」，但不构成产品结论 |

### 决策 4 · session-leg 范围 —— **默认（artifact-only）**

| 字段 | 内容 |
|---|---|
| 结论 | 第一轮**仅 artifact-only**；messages/parts 不纳入（`UnwiredSessionLegExecutor` 现态 `partial`） |
| 分类含义 | 双腿（artifact+session）回滚在 F38 永不报 `complete`；session-leg 归 **C 类（高代价/机制投资）** |
| 边界 | 若人类后续要求纳入 messages/parts → 推至 C（C-3），**须人类单独批准**（本项为默认非批准） |
| 依据 | `RD_FULL_PLAN §S4.3`；`L5 §9` 决策 4；`L2`（session-leg=not_wired） |

### 决策 5 · 是否允许 S3 随机化 —— **默认（S3 = off，causal 留空）**

| 字段 | 内容 |
|---|---|
| 结论 | **不允许**随机额外点 → **S3 = off**；无 propensity/positivity → **causal 留空** |
| 后果 | 只允许 `model-based` / `model-conditional` 结论；**不得**写任何 `causal` |
| 边界 | 若人类后续允许随机化 → S3 转 C（C-5 随机化+propensity 管道），**须人类单独批准** |
| 依据 | 人类 R0 保守默认「S3 随机化=不允许（causal 留空）」；`RD_FULL_PLAN §S6/§S7.3`；`L5 §9` 决策 5 |

### 决策 6 · G2a 与 R1 并行 —— **默认（parallel）**

| 字段 | 内容 |
|---|---|
| 结论 | **G2a 与 R1 并行**；G2a（固定点回滚）为第一 falsifier，失败即停策略探针 |
| 依赖纪律 | G2b 必须在 G2a 后；R4 必须在 G2a/G2b + R1 + R3 后；并行不改变既有依赖序 |
| 边界 | 并行默认不改「引擎未验不归因算法」原则；若改串行须给归因方案并获人类技术裁决 |
| 依据 | 人类 R0 保守默认「G2a 与 R1 并行」；`RD_FULL_PLAN §S2.1/§S2.3 G2a`；`L5 §9` 决策 6 |

### 决策 7 · 正式样本量 —— **默认（pilot → main，`n_main=PENDING-PILOT`）**

| 字段 | 内容 |
|---|---|
| 结论 | 先 pilot 再预注册 main n：`n_pilot=12 sessions / ≥24 windows`（只作字段/映射/方差，**不作分类证据**）；`n_main=PENDING-PILOT` |
| 分类门 | **`n_main` 未预注册前，R5 不得正式分类**；只能 `U（BLOCKED/UNDECIDABLE）`，不得红/绿 |
| 口径 | 两抽样空间分列：trace/策略样本（事件面，`DEFF` 可能>1）与回滚试验样本（truth-table 面，`DEFF=1`），不混 `max()`；不搬 29/29 或 200/臂 |
| 依据 | 人类 R0 保守默认「先 pilot 再预注册 main n」；`RD_PREREG.md §四`；`L1 §3.f`；GN-004 SB-1 |

---

## 三、仍待人类（三态之「仍待」——不阻断 R0，但执行到该点前须补裁）

| # | 仍待项 | 关联决策 | 何时必须裁 | 缺省（未裁时） |
|---|---|---|---|---|
| P1 | `retention_days`（trace 保留期） | 2 / 隐私 | 首次真实 trace 采集前 | 不采集（无保留期即无授权落盘） |
| P2 | `n_main` 数值 + 方差参数（`DEFF/ICC/p̂/h_cov/min_c/ε_c`） | 7 | pilot 完成后、R5 正式分类前 | `PENDING-PILOT`；R5 只准 `U` |
| P3 | 七阈值「真实产品值」（若产品 owner 要求不同） | 3 | 见任何结果**前**（不得事后回调） | 沿用本 PREREG 占位值 |
| P4 | `B_max` 更保守档（32768） | 3 | 见结果前（本 PREREG 已锁 65536） | 锁 65536 |
| P5 | 决策 4/5/6/7 的独立批准（目前为默认） | 4/5/6/7 | 到达对应门前（尤其 S3 随机化、session-leg 扩面） | 按计划保守默认 |
| P6 | `E_max`（机制投资预算上限，PKG-C 隐含项） | 附录 | 进入 C 类投资决策前 | 不立项 |
| P7 | `consent` 续期（expiry=2026-11-27 后仍需采集） | 2 | 过期前 | 到期即停采 |

---

## 四、状态提升与回退纪律

- **默认 → 批准**：须人类显式裁决，并在本文件对应项追加「提升时间 + 裁决原文引用」；不得由 agent 自行改「默认」为「批准」。
- **阈值事后调**：阈值/样本在任何结果出现后调整 = 该 PREREG `BLOCKED`（须新 episode）；坚持「见结果前锁定」。
- **claim 不跳级**：本文件任何结论不得写成「产品可用/真实九成」；`model-conditional` 只叫「候选可用」；`causal` 因子项 5 当前留空。

---

## 五、证据索引（本域）

| 内容 | 路径 / 行 |
|---|---|
| S9 R0 决策清单（七项原文） | `test_reports/f38/rd_20261120/leaves/L5_classify_action.md:178-192` |
| RD_FULL_PLAN R0 决策清单 | `test_reports/f38/rd_20261120/RD_FULL_PLAN.md:259-271`（§S9） |
| R0-DECISION / consent / 阈值 / 样本 / 止损 | `test_reports/f38/rd_20261120/RD_PREREG.md` §一/§二/§三/§四/§六 |
| trace schema 与 source 分离 | `test_reports/f38/rd_20261120/RD_TRACE_SCHEMA.md` §三 |
| 共享冻结 schema（分区/必含项） | `leaves/_SHARED_SCHEMA.md §五.8`（R0 决策清单 schema） |
