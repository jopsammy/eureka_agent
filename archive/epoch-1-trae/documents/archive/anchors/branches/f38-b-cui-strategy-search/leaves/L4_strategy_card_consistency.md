# L4 · 阶段 6 冻结：策略卡 + 实验效果↔端到端产品接线一致性契约（f38-b 规划执行叶）

```yaml
leaf_id: "L4"
role: "执行叶（f38-b 规划执行叶 L4；上级链显式指定为叶；不建代表、不主持协商、不裁定）"
scope: "只读规划；只写本文件 leaves/L4_strategy_card_consistency.md；不写其他叶 / 主 MD / 产品代码 / public/** / .eureka/** / current-note.md / rules / cherry / opencode / 他支线；不跑实验/测试/进程/端口；不采 trace"
recall_record: "§0 三节点召回表（翁法罗斯之环 + 石心十人 TSL + lelouch 逐节点点名）"
input_anchors:
  - ".trae/specs/f38-b-cui-strategy-search/_OUTLINE.md（§3 对象对齐 / §4 策略空间 / §6 阶段 6 / §7 指标契约 / §9 回滚边 e·f）"
  - ".trae/specs/f38-b-cui-strategy-search/leaves/L1_theory_enhancement.md（对象对齐 H / G1-strategy vs G1-product / T1 不可判定）"
  - ".trae/specs/f38-b-cui-strategy-search/leaves/L3_bench_ablation.md（regime 三层 / 真假一致性四维门 / 消融矩阵 / 多保真）"
  - "test_reports/f38/rd_20261120/RD_POLICY.md（§3 arms / §5 候选 Pareto / §6 配对 replay）"
  - "test_reports/f38/rd_20261120/RD_WIRING.md（wiring 事实 / A0 影子 / not_wired / 环境偏差）"
  - "test_reports/f38/rd_20261120/RD_TRACE_SCHEMA.md（rd-trace-1.0.0 顶层键 / consent_ref / post_exec 禁令）"
  - "test_reports/f38/rd_20261120/RD_REPORT.md（G1/G2 现状 / 口径红线）"
deliverable:
  - "A. 第一策略卡模板（8 字段，按 loss 口径 d 分支，不写单一 d）"
  - "B. 一致性契约五件（同构 / 不变量 / 等价性测试 / 漂移控制 / 无漂移验收矩阵）"
  - "C. 冻结证据包结构"
  - "D. 未冻结即不得进阶段 7 的硬门"
  - "E. 未闭合项（三值）"
evidence_refs: ["见 §9"]
claim_level: "mechanism-only（本叶为规划产物，不产生执行证据；引用上游数字一律标 model-conditional 且不升级）"
open_items:
  - "T1 turn↔window 当前不可判定 ⇒ 成本口径与部分等价性判据不可定义"
  - "G1 NOT_ALIGNABLE ⇒ production-conditional 不开，策略卡数值目标封顶 model-conditional"
  - "S1–S5 全 not_wired ⇒ 非 S0 臂的等价性测试当前 BLOCKED"
  - "q 校准 T3 当前不可判定 ⇒ S4 不进第一代策略卡"
  - "H 人类感知 NOT_RUN ⇒ 人类感知映射当前不可判定"
  - "等价性误差带阈值为设计占位，须阶段 2 预注册 / 人类冻结"
```

> **性质声明**：本文件是**规划与只读取证**。**不执行实验、不改产品、不跑测试、不采 trace、不启进程/端口**。凡写「执行 / 跑 / 比对」处一律是**设计步骤 + 判据**，不是已发生动作。
> **本叶不替代 group lead 单写的 `PLAN.md` / `STRATEGY_CARD.md` / `CONSISTENCY_CONTRACT.md`**；本叶只提供其**模板与判据结构**。
> **两类「一致性」必须区分（防混淆）**：
> - **L3 的「真假一致性门」= fake/synthetic ↔ replay/real 的分布对齐**（决定「这批实验是否有效」）；
> - **本叶的「接线一致性契约」= harness/replay 引擎 ↔ 产品路径（cui-panguan）的同 trace/seed 等价**（决定「实验效果能否无漂移地兑现为产品行为」）。
> 二者不同门、不同判据、不同回滚边（L3 回滚阶段 3；本叶回滚阶段 6→4/3，见 `_OUTLINE §9` 回滚边 e/f）。

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 角色 = **叶**（上级链显式指定，覆盖 G0 默认主线程锚定，按 G0 点名锚定 #1「上级指定角色」例外）。本叶**未向下委派**；若后续被要求下派，须按 M4 §三·补重嵌召回块（叶级 ≥ TSL + lelouch），未含块 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 启动 / 装载契约** | 我是 **L4 执行叶**（非父中层；不建权威代表、不主持协商、不裁定）；执行委派契约七项；**只读规划 + 只写本叶文件**；不跑实验/测试/进程/端口 | 卡 4（对方/受影响支线之只读供料叶）：I-1 锚点先行（先读 `_OUTLINE` + L1 + L3 + RD 原文再动笔）；I-4 权威归位（术语引 `_contract §4` / `_OUTLINE §2`，不另立）；I-6 不静默丢弃；**本节点无涉争面、无停手需求** | 角色 = **叶**（`references/leaf.md`）；本节点 = 判闭合 / 接口 / 验收 / 角色边界 | 本文件头部 + §0 |
| **N2 读入取证（原文非摘要）** | 阶段 6 唯一输入已读原文：`_OUTLINE §3/§4/§6/§7/§9`、`L1_theory_enhancement` 全文、`L3_bench_ablation` 全文、`RD_POLICY` / `RD_WIRING` / `RD_TRACE_SCHEMA` / `RD_REPORT`；**不代他叶表态** | 卡 4：只读复核，证据带路径/章节；对他叶结论不背书、不修改；`当前不可判定` 项显式登记（I-5 沉默 ≠ 同意）；不写他线锚点（I-7） | 叶 §二「可复算证据」：自建结构（策略卡模板 / 不变量 / 等价性判据）须可判 + 不自闭合 | §1–§4；证据索引 §9 |
| **N3 策略卡模板成文（A）** | §四 节点 4「供料」：产物 = 策略卡 8 字段模板 + d 分支规则 + 接线前置；回挂「第一策略如何交产品而不漂」 | 卡 4：逐条给结论 + claim；不可判项单列，不混入总体同意 | 叶 §二「完成闭合 + 逐项留证据」；**自建判据须可被 L5 消费** | §2 |
| **N4 一致性契约五件成文（B）** | §四 节点 5「共识供料」：产物 = 同构 / 不变量 / 等价性 / 漂移控制 / 无漂移验收矩阵；**这是 G6 核心，五件缺一不可** | 卡 4：逐条给判据；**等价性不可定义处标 `当前不可判定` 并给人类选择题**（I-5） | 叶 §二：关键判据/阈值 → **请求 group lead / GN-004 独立核对**（自建判据不自我闭合） | §3–§5 |
| **N5 收口 / 交回** | §四 节点 6「交回」：**不宣称全局闭合**（G6 人类签收 H5 + G2 closeout 归主线程）；未闭合项三值列出；标「与 L5 待对账点」 | **I-5**：`当前不可判定` / `NOT_RUN` / `BLOCKED` 显式保留，不静默填坑；I-12 任务安排不属本叶（叶不倡议全局安排，交 group lead） | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | §6–§10 |

> 三项均逐节点点名；未点名 = 未召回。**三项召回合并口令**（每节点可复述）：`我是 L4 叶；节点 Nk；翁法罗斯之环 §… / TSL 卡4 / lelouch 叶 ref → 产物=… 证据=…`。
> **本叶全程无跨支线协同事项**（纯只读规划供料，不约束他方资产），故 TSL 走卡 4 只读路径，不触发停手/协商/裁定。

---

## §1 范围、边界、claim 上限、依赖与消费者

| 项 | 内容 |
|---|---|
| **覆盖阶段** | **仅阶段 6（冻结）**：策略卡模板 + 一致性契约 + 冻结证据包结构 + 进阶段 7 的硬门 |
| **不覆盖** | 阶段 1（理论/对象对齐，L1）、阶段 2（双预注册，L2）、阶段 3–5（台/消融/校准/搜索/复现，L3）、阶段 7（产品化+一致性测试+双通道，L5）——本叶**只消费**其产物并给冻结结构 |
| **claim 上限（硬）** | 本叶自身 = `mechanism-only`（纯规划）；一切引用 = 至多 `model-conditional`（G1 `NOT_ALIGNABLE`）；`production-conditional` 不开；`causal` 留空（S3 off）。阶梯：`mechanism-only < model-conditional < production-conditional < causal` |
| **依赖（只读）** | `_OUTLINE §3/§4/§6/§7/§9`；L1 对象对齐（规范对象 H、G1-strategy 可测 / G1-product 未闭合、T1 不可判定）；L3 regime/四维门/失败分类/多保真；`RD_POLICY` arms·Pareto·配对；`RD_WIRING` wiring 事实（S0 wired、S1–S5 not_wired、A0 影子不调 feed、density 是写权限下游函数）；`RD_TRACE_SCHEMA`（rd-trace-1.0.0）；`RD_REPORT` 口径红线 |
| **消费者** | ① group lead：整合进 `PLAN.md` 阶段 6 章 + `STRATEGY_CARD.md` + `CONSISTENCY_CONTRACT.md`；② **L5**：消费不变量清单 / 等价性测试设计 / 无漂移验收矩阵（见 §8 待对账点） |
| **回滚出口（承 `_OUTLINE §9` 边 e/f）** | e. 阶段 6 一致性契约**无法冻结** → 回滚阶段 4（需更多搜索）或阶段 3（台不一致）；f. 阶段 7 一致性测试失败 → 回滚阶段 6（契约漂移） |

---

## §2 A. 第一策略卡模板（STRATEGY_CARD 模板）

> **目的**：把阶段 3–5 的可行策略固化为**可交产品、可被等价性测试锁定**的卡片。**卡片必须按 loss 口径 d 分支**：`d ∈ {1,2,5,10}` 各有独立目标行，**禁止只写一个 d**。
> **今日冻结能力诚实边界**：只有 **S0 wired**（可冻结其产品事实）；S1–S5 全 `not_wired`。**因此策略卡分「结构层冻结」与「数值层封顶」两部分**：结构可冻结，数值层只能到 `model-conditional`，非 S0 臂标 `BLOCKED(not_wired)`。

### 2.1 策略卡 8 字段（必填，缺一即卡片不完整）

| # | 字段 | 内容要求 | d 依赖 | 现状 / 冻结来源 |
|---|---|---|---|---|
| **F1** | **固定点集合 F** | 一组强制 checkpoint 的治理事件；**语义锚 = O1 五时点**（Geass 始/末、Homura 始/末、GN-004 始）；**不可被预算削减**（I-G7）；须显式写「已接 / 未接」 | 否 | S0：`F=∅`（实际由窗口发布替代）——**因为 producer 未接五时点（T7 not_wired）**；S1 起 F = 待接线目标（`RD_WIRING` timepoint 全 `none/false`） |
| **F2** | **概率 / 确定性打点规则 P** | 决策函数 `P: h_t × e_t → {checkpoint, skip}`，定义在**可观测决策事件** `e_t ∈ {tool event, window close}`；**禁「回合中点」**（T2）；`post_exec ≠ pre-action`（只保护后续 step，禁作当前步保护） | 否 | S0：窗口发布即打点（无 per-step）；S2：每 k tool event 或每 B bytes（确定性）；S3：同密度随机（记 propensity，**现 off**）；S4：`q>τ`（**UNDECIDABLE，不进第一代**）；S5 后置 |
| **F3** | **q 模型 / 校准范围** | 若卡含 q 触发（S4/S5）：必须写 `q = P(disaster in (t,t+H] | features)` 的**显式 H** + 成熟/删失/漂移 + 校准指标（Brier/ECE/AUC）+ `q ≠ p_true` + `features` 禁 truth key | 否 | **q 是否纳入第一代由阶段 4 证据决定（默认条件性）**：若 q 校准/增量不通过 → S4 出局，第一代保持固定点+S1/S2/S3；若通过 → 可进入策略卡。现状 `estimate_q` 无 H/无消费者/无标签（T3 `当前不可判定`），故**默认不纳入**；Rc A2 q AUC=0.720 仅 model-conditional 对照，不作卡内证据。 |
| **F4** | **预算 B（三轴）** | 主轴 = **额外点/窗口 ≤ ρ_max=1.0**（**额外点口径，非总点数**）；副轴 per-k tool event、per-B bytes 须**显式冻结 k / B** 并**同 trace 折算**；三轴**不等价、禁混用** | 否 | R0 占位：`ρ_max=1.0`、`B_max=65536` bytes/**window**；实测「每 100 tool event」仅值 0.04–0.07 额外/窗口（≠0.25 档） |
| **F5** | **预期 `C_d` / 人类感知指标** | `C_d = A_d × B_d`；按 d 逐档给目标 + Wilson 下界口径；**必须同时给成本腿**（bytes/window）；人类感知映射单列并标「需 H 人因验证」 | **是（核心）** | 各 d 独立；`d=1`：仅 S2@1.0 型 model-conditional 过 `C_min`（A1 类比 0.9507 / Wilson 0.9336）；`d≥2`：S0 点估计过（0.9395 / Wilson 0.9202）；**H = NOT_RUN ⇒ 人类感知当前不可判定** |
| **F6** | **失败模式** | 至少列：`F-WIRING / F-MEASURE / F-CALIBER / F-STAT / F-INSTRUMENT / F-SPACE / F-THEORY`（承 L3 §4.3）+ `total_loss` fail-closed + `event_loss` checkpoint 盲区 + `session-leg` 恒 `partial` + `storage_window` 逐类 | 部分（逐类按灾类） | `total_loss` 全臂全 d = 0（如实报告失败，非恢复成功）；`storage_window` d=2 `C_d 0.8547 < 聚合` |
| **F7** | **接线前置（wiring prerequisites）** | 卡片生效前必须满足的前置清单，逐项写「已满足 / 未满足 / 不可判定」 | 否 | 见 §2.4 |
| **F8** | **版本与 claim** | `card_version` + `claim_level`（本卡至多 `model-conditional`）+ 5 元版本元组（见 §3.4） | 否 | 今日 claim 上限 `model-conditional` |

### 2.2 d 分支呈现规则（强制，防「单一 d」口径漂移）

策略卡**必须**以 **`d × 可行臂` 的矩阵**呈现，每格给「目标 / 现状 / claim / 缺口」，**禁止**给出「最优 d」或「产品默认 d」：

| loss 口径 d | 可行候选（model-conditional） | 预期 `C_d` 目标 | 现状（三值） | 依据 |
|---|---|---|---|---|
| **d = 1** | S2@1.0 型（A1 类比）**唯一**过 `C_min` 的 model-conditional 点；S0 不达标（0.8376） | `C_1 ≥ 0.90`（Wilson 下界） | **未证**（S2 `not_wired`） | `RD_POLICY §5.4` |
| **d = 2** | S0（0.9395 点估计 / 0.9202 Wilson）、S2@0.25–1.0、A1 0.9594 | `C_2 ≥ 0.90` | **model-conditional 对照**；逐类 `storage_window` 0.8547 拉低 | `RD_POLICY §5.2/§5.4` |
| **d = 5** | S0 0.9539 / A1 0.9613 / A2 0.9601（A1≈A2 差 0.0012，A2 便宜 1335 B/回合） | `C_5 ≥ 0.90` | 同上（对照，未实测） | 同上 |
| **d = 10** | S0 0.9558 / A1 0.9613；**过度保护** A1 0.4995、A2 0.6697 | `C_10 ≥ 0.90` | 同上；**不得把 d=10 当解**（过度保护高） | 同上 |

> **呈现纪律**：① 每档 d 单独一行，**不得合并成单一排序**；② 逐灾类另评（聚合点估计隐藏逐类排序）；③ 卡片**不宣布「产品默认 d」**（T1 不可判定 + `n_main` 未预注册）。

### 2.3 第一代策略卡候选摘要（结构可冻结 / 数值封顶）

- **可纳入卡（结构层）**：`S0`（floor，wired）、`S2 @ {0.25,0.5,1.0}`（设计候选，`not_wired`）、`S3`（条件候选，**授权 off ⇒ 不纳入生效范围，仅登记**）。
- **不纳入卡**：`S4`（q 未校准 → `UNDECIDABLE`）、`S5`（第二代/后置）。
- **数值层**：全部 `model-conditional`；`d=1` 只有 S2@1.0 型过 `C_min`；`d≥2` S0 点估计过；**均非 live 实测**（live 无 `coverage@loss`）。
- **不可写**：`真实九成` / `产品可用` / `最优密度` / `产品默认 d` / `causal`（`RD_REPORT §二/§四`）。

### 2.4 接线前置清单（F7 展开，逐项三值）

| # | 前置 | 三值 | 证据 / 原因 |
|---|---|---|---|
| W1 | S0 产品 wired（`session.idle/terminal` 窗口发布即打点） | **已满足** | `RD_WIRING §五`、`RD_POLICY §3` |
| W2 | A0 → 真 checkpoint 接线（S2 生效前提） | **BLOCKED（not_wired）** | A0 影子只读、**从不调用** `feed`/`runtime.checkpoint`；`real_checkpoint_emitted=false` |
| W3 | 五时点 producer 接线（S1 生效前提，T7） | **BLOCKED（not_wired）** | `timepoint={name:"none",record_timepoint_called:false}` 全量 |
| W4 | 预算三轴调度器（确保 `ρ` 是**输入约束**而非写权限派生） | **当前不可判定** | 实测密度随「成功写是否被治理允许」变化（run1 0.00、run2 0.50）⇒ 密度是治理写权限的**下游函数**（T4） |
| W5 | q 消费者 + 显式 H + 校准闭环（S4 生效前提，T3） | **当前不可判定** | `estimate_q` 无消费者 / 无 horizon / 无标签 |
| W6 | S3 随机化授权 + propensity（S3/causal 前提） | **BLOCKED（授权缺口）** | R0 决策 5：S3 = off；无 propensity |
| W7 | 成本门口径裁定（`B_max` bytes/window vs bytes/turn，T1） | **当前不可判定** | T1 不可判定 ⇒ 成本门当前不可裁定 |
| W8 | `n_main` 预注册 | **当前不可判定** | `PENDING-PILOT` |
| W9 | 逐类 `false_protection ≤ ε_fp` 扩样 | **当前不可判定** | 单类 n=50 上界 0.0582 > 0.01 |
| W10 | H 人类感知映射 | **NOT_RUN** | 无人因通道；不得伪造 |

> **卡片生效规则**：某臂仅在**其全部前置三值 = 已满足**时才可进入「生效范围」；否则该臂在卡内保留为**设计候选 + 明确 BLOCKED 原因**，**不得**以「设计已写」冒充「产品可用」。

---

## §3 B. 一致性契约（核心，五件缺一不可）

> **契约目的**：冻结「**实验台（harness/replay 引擎）的效果 ↔ 产品路径（cui-panguan）的接线效果**」之间的**同构关系与等价判据**，使阶段 7 的接线可被**无漂移验收**，而不是「实验好、产品另说」。
> **冻结前提**：五件齐备（同构 / 不变量 / 等价性测试 / 漂移控制 / 无漂移验收矩阵）；缺任一 → **契约未冻结，阶段 7 不得开工**（§5）。

### 3.1 ① 同构要求（策略语义 / 触发点 / 数据字段 / 失败模式 / 指标）

> **定义**：harness 与产品路径在以下五维必须**结构同构**——同一输入产生同一决策语义、同一记录字段、同一失败归类、同一指标口径。**同构是等价性测试可定义的前提**。

| 维 | 同构对象 | harness 侧（实验台） | 产品侧（cui-panguan） | 同构断言（可判） | 现状 / 已知偏离 |
|---|---|---|---|---|---|
| **I1 策略语义** | `π = (F, P, B)` 三元定义 | replay harness 引擎按 (F,P,B) 判定 | producer/策略实现按同一 (F,P,B) 判定 | 同一 `card_version` 的 (F,P,B) 文本与判定函数**逐条一致** | S0 两侧概念一致；**S2+ 产品侧实现不存在 ⇒ 不可判** |
| **I2 触发点** | 决策事件域 `e_t` | 在 trace 的 `tool event` / `window close` 上判定 | 在 live `tool event` / `session.idle·terminal` 上判定 | 决策点键 `(session, window_index, step.seq)` 集合一致；无「回合中点」 | **一致前提**：harness 与产品用同一 trace 回放；`post_exec ≠ pre-action` 两侧同禁令 |
| **I3 数据字段** | trace schema 消费面 | 消费 `rd-trace-1.0.0` 字段 | 产品写入同一 schema 字段 | 消费字段名 + 语义 + 枚举**逐字一致**；`window_index ≠ 人类回合` | **当前存在语义差**：harness 离线单位 = turn、产品 = window（T1 不可判定）；`consent_ref`/`source` 分离两侧须同 |
| **I4 失败模式** | 失败分类学 | L3 §4.3 taxonomy（F-WIRING…F-THEORY） | 产品异常须映射到同一 taxonomy | 同类灾 → 同类失败码；`total_loss` 两侧同 fail-closed；`session-leg` 两侧不得报 `complete` | harness A0 为影子建模、产品为真 emit ⇒ **失败来源不同**，须按 taxonomy 归一后再比 |
| **I5 指标** | 指标定义与口径 | `C_d=A_d×B_d`、Wilson、per-d、cost bytes/window | **同一公式 + 同一单位 + 同一 d 声明** | 公式、分母、单位、d 集合**逐项一致**；无单点估计冒充 Wilson | **成本口径冲突**：`B_max` bytes/window vs Rc bytes/turn（T1）⇒ **I5 部分不可判** |

**同构的硬要求（三条）**：

1. **同构必须声明在规范对象 H 上**（L1 §5.3：O1 固定点语义 + O3 决策事件 + B 预算）——harness 与产品**都**以窗口口径为决策/计量单位；任何一维退回到「回合」即同构破裂。
2. **同构 ≠ 等价**：同构是「定义一致」，等价是「同输入同输出」。**同构不成立 ⇒ 等价性测试不可定义**（须先修契约或标 `当前不可判定`）。
3. **同构偏离必须登记**：I3（turn vs window）、I5（cost 口径）为**已登记偏离**；未闭合前**不得**声称「harness 效果 = 产品效果」。

### 3.2 ② 不变量清单（INV registry；变更即契约版本推进）

> 六类核心（**固定点 / 概率规则 / 预算 / q 特征 / 回滚 scope / 事件 schema**）+ 指标/claim 两类。**任一条被违反 ⇒ 等价性判 FAIL 或 UNDECIDABLE，不得放行。**

| ID | 类 | 不变量 | 判据（可判） | 依据 | 现状 |
|---|---|---|---|---|---|
| **INV-F1** | 固定点 | 固定点集合 F 语义 = O1 五时点；**不可被预算削减** | 卡片 F 与实现 F 逐条一致；预算变动不改变 F | `_OUTLINE §4`、I-G7 | S0 `F=∅`（producer 未接） |
| **INV-F2** | 固定点 | 若声明某固定点已接，则每窗口该固定点**不得静默缺失** | 声明的固定点计数 ≥ 实现计数，缺失即 FAIL | `RD_TRACE_SCHEMA timepoint` | 未接（T7）⇒ 不适用 |
| **INV-P1** | 概率规则 | 决策事件域 = `tool event` / `window close`，**禁「回合中点」** | 决策点键中无 midpoint；代码 0 命中 | T2 | 已满足（0 命中） |
| **INV-P2** | 概率规则 | `post_exec ≠ pre-action`：事件 t 的决策只保护**后续** step | 不得出现「已具备当前步保护」的声明 | `RD_TRACE_SCHEMA §5.1` | 已满足（禁令） |
| **INV-P3** | 概率规则 | 确定性臂（S0/S1/S2）对**同一输入**输出**同一决策序列** | 同 trace/seed 两次判定，序列逐点相同 | 确定性定义 | S0 概念成立；S2 未接 |
| **INV-P4** | 概率规则 | 随机臂（S3）必须**记录 propensity**；无 propensity 不得进覆盖轴、不得称 causal | 决策行带 propensity 字段且非空 | T5 | S3 off ⇒ 不适用（且因果留空） |
| **INV-B1** | 预算 | 预算主轴 = **额外点/窗口**；`ρ ≤ ρ_max=1.0` 是**额外点**口径（非总点数） | 卡内 ρ 定义 = 额外点；总点数不得用于判超限 | `RD_POLICY §5.4-5` | 已明确（占位 1.0） |
| **INV-B2** | 预算 | 三轴（额外点/窗口、per-k、per-B）**不等价**；任一副轴须带**冻结的 k / B** 并同 trace 折算 | 出现 k/B 必带值；未冻结 k/B 的使用即 FAIL | `RD_POLICY §4` | k/B 未冻结 ⇒ 使用须显式 |
| **INV-B3** | 预算/安全 | **`counted ⟺ persisted ∧ verified`**：未持久化/未验证的点**不计安全点** | 每点三元组成立；违规数 = 0 | G2b | **PASS（artifact-only）** |
| **INV-Q1** | q 特征 | `q ≠ p_true`；q 必须带显式 horizon H；`features` 禁 truth key（否则 `LeakageError`） | 签名含 H；features ⊆ POLICY_FEATURE_KEYS | T3、`RD_TRACE_SCHEMA §5.2` | H 缺 ⇒ 不满足 |
| **INV-Q2** | q 特征 | 未校准 q（无 H/成熟/删失/漂移）⇒ S4 `UNDECIDABLE`，**不进第一代卡片** | 卡内无未校准 q 触发 | T3/P11 | 已排除 |
| **INV-R1** | 回滚 scope | 回滚恢复到**最近已验证安全点**；`total_loss` fail-closed；`session-leg` 恒 `partial` 不得报 `complete` | 失败类不得被写成恢复成功；`partial ≠ complete` | `RD_REPORT §四-3/4` | 已满足（诚实 partial） |
| **INV-R2** | 回滚 scope | `false_protection ≤ ε_fp=0.01`；逐类需扩样（单类 n=50 上界 0.0582 > ε_fp ⇒ 逐类不可判） | 整表 + 逐类分别判；逐类不得用整表冒充 | G2a/G2b、`RD_POLICY §5.3` | 整表 PASS；**逐类 UNDECIDABLE** |
| **INV-S1** | 事件 schema | `schema_version = rd-trace-1.0.0` 固定；顶层键集齐（缺一 FAIL） | 顶层键 `schema_version, ts, source, consent_ref, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features` 全在 | `RD_TRACE_SCHEMA §二/§四` | 已冻结 |
| **INV-S2** | 事件 schema | `source`/`consent_ref` 分离：`live-optin` 必带 `consent_ref`；`replay-private` 为 `null`；**禁伪装** | 逐事件校验；混用即 FAIL | `RD_TRACE_SCHEMA §三` | 已冻结 |
| **INV-S3** | 事件 schema | run-scoped 唯一目录；禁固定文件名 / 禁跨 run 覆盖 | 每 run 一个唯一目录；证据无覆盖 | `RD_TRACE_SCHEMA §六` | 已冻结（run2 文件复用教训） |
| **INV-M1** | 指标 | 指标定义冻结：`C_d=A_d×B_d`、Wilson 下界、cost=bytes/window、`d` 必声明 | 卡片每指标带公式 + 单位 + d | `_OUTLINE §7` | 定义冻结；成本口径不可裁 |
| **INV-M2** | claim | claim 阶梯不得越级：无 G1 不得 `production-conditional`；无随机化不得 `causal` | 卡/报告 claim ≤ 证据等级 | `_OUTLINE §8-8`、T5/T6 | 上限 `model-conditional` |

> **不变更纪律**：任一 INV 的**语义变更 = 契约 MAJOR 版本推进 + 重跑等价性测试 + 重开阶段 6 对应项**；不得「就地放宽」使结果变绿。

### 3.3 ③ 等价性测试（harness ↔ 产品路径，同 trace / seed）

> **定义**：同一输入（trace × 灾点 × seed）分别经 **harness 引擎** 与 **产品路径** 判定与执行，比较四量：**checkpoint 点集 / coverage@loss / cost / recovery**。四量均在误差带内 + 不变量全成立 + 器械自检成立 ⇒ `PASS`。

**3.3.1 测试设置（配对单元）**

| 项 | 设计 |
|---|---|
| **配对单元** | 同 `trace`（`run_id`）× 同灾点（`fault_class` + 注入 `seq`）× 同 `seed`；两侧用**同一 trace 落盘文件**（禁两侧各采一份） |
| **两侧引擎** | harness 侧 = replay harness（L3 §2.2）；产品侧 = cui-panguan 策略实现（producer / 策略模块） |
| **两侧入口** | 正式执行均经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；直跑探针 / 直跑 replay **不构成证据** |
| **各侧模式** | harness 侧可 shadow（`would_checkpoint`）；产品侧须**真 emit + 真 verify** —— 两侧**先归一为「决策点集」再比**，避免 shadow vs real 的语义错位（见 3.3.5） |

**3.3.2 四量比较与误差带（设计占位，须阶段 2 预注册 / 人类冻结）**

| # | 比较量 | 比较方式 | 允许误差带（**设计占位**） | 判定 |
|---|---|---|---|---|
| **E1** | **checkpoint 点集** | 以 `(session, window_index, step.seq)` 为键，比较决策点集合（成员 + 基数） | 确定性臂（S0/S1/S2）：**对称差 = 0 且基数差 = 0**（零容忍，顺序无关）；随机臂（S3）：同 seed 采样集须一致，否则比密度 + propensity 分布（δ_density 占位 0.02） | 超带 ⇒ FAIL |
| **E2** | **coverage@loss** | **逐 d**（`d∈{1,2,5,10}`）比较 `C_d`；两侧同 d 同公式 | `|ΔC_d| ≤ δ_C`（占位 0.02）**且** Wilson 95% CI 重叠 | 超带 / CI 不重叠 ⇒ FAIL |
| **E3** | **cost** | 同单位 bytes/**window** 比较 | 相对误差 `≤ δ_cost`（占位 10%）或绝对 `≤ 512 B/window` | 超带 ⇒ FAIL；单位不可换算（T1）⇒ UNDECIDABLE |
| **E4** | **recovery** | 恢复成功率 + `false_protection` | `|ΔR| ≤ δ_R`（占位 0.02）**且** 两侧 `false_protection` 均 `≤ ε_fp=0.01`（逐类需扩样） | 超带 / 任一超 `ε_fp` ⇒ FAIL |

**3.3.3 判定值（四值，不压扁）**

| 条件 | 判定 |
|---|---|
| 四量均在带内 + 全部 INV 成立 + 器械自检成立 + 样本充分 | **PASS** |
| 器械自检成立，任一量超带 / 任一 INV 违反 | **FAIL** |
| 器械自检不成立 / 样本不足 / 阈值未冻结 / 成本单位不可换算（T1） | **UNDECIDABLE** |
| 非 S0 臂 `not_wired` / 资源门不过 / 入口不可用 | **BLOCKED** |

> `BLOCKED` / `UNDECIDABLE` **不得**写成产品红/绿；`rc ≠ 产品结论`；超时不得写空/PASS。

**3.3.4 红先证（两跑制，强制）**

- 任何等价性判据在用于判绿前，必须证明**能红**：**RED** = 用「故意偏离引擎」（如改动 P 层判定 1 处）跑出期望 `AssertionError`；**GREEN** = 用「同构引擎」跑出通过。两跑同时成立才判判据非恒真。
- 红先证记录为冻结证据包必填项（含复算命令）。

**3.3.5 已知不可定义点（诚实登记，防假装等价）**

| # | 不可定义点 | 原因 | 处置 |
|---|---|---|---|
| X1 | **S1–S5 的全部等价性** | 产品侧实现不存在（`not_wired`） | **BLOCKED**；待接线后补测；不得以 harness 单侧结果充当 |
| X2 | **harness shadow vs 产品 real emit 的语义桥** | harness A0 从不调用 `feed`（`real_checkpoint_emitted=false`），产品真 emit + verify | 须定义「决策点归一 + 物化对照」桥（决策点集可立即比；物化/verify 需产品侧真 checkpoint）→ **当前对 S0 可作决策点比；物化比 BLOCKED** |
| X3 | **coverage 的 live 实测** | live 无故障注入、无真回滚 verify；harness 覆盖来自 replay/建模 | E2 在 **replay↔replay** 可比；**live↔harness 覆盖比当前 UNDECIDABLE** |
| X4 | **cost 换算** | `B_max` bytes/window vs Rc bytes/turn；T1 不可判定 | E3 **UNDECIDABLE**，不得裁「通过/不通过」 |
| X5 | **density 作为输入约束** | 实测密度是治理写权限的下游函数（run1 0.00 / run2 0.50） | 密度参数化等价性 **UNDECIDABLE**；先固定写权限再比，并把写权限策略纳入版本元组 |

### 3.4 ④ 漂移控制（版本化 / 变更控制 / 重开条件 / 红线）

**3.4.1 版本化：5 元版本元组（任一变化 = 新契约版本）**

| # | 版本项 | 说明 |
|---|---|---|
| V1 | `strategy_card_version` | 策略卡 (F,P,B,q,d-目标,失败模式) 版本（语义版本） |
| V2 | `consistency_contract_version` | 本契约五件 + INV registry 版本 |
| V3 | `trace_schema_version` | 固定 `rd-trace-1.0.0` 起；字段语义变更走 MAJOR |
| V4 | `harness_engine_version` | replay harness 判定/执行实现版本（含 A0 影子版本） |
| V5 | `product_impl_version` | 产品路径策略实现版本（producer / 策略模块 / **治理写权限策略**） |

> **5 元组须整体钉死并哈希存证**；任一项变化 → **契约新版本 + 重跑全部等价性测试**。仅刻 V1 不刻 V5（或反之）= 漂移未受控。

**3.4.2 变更控制**

- **谁能改**：策略卡/契约属**核心冻结资产**，变更须 group lead 提议 + 人类签收（H5/G6）；涉及 `public/**` 契约须走 **s0601**（本叶不触碰 public）。
- **改什么算变更**：F / P / B / q / d 集合 / 指标定义 / INV / trace schema / 5 元组任一发生变化。
- **变更留痕**：每次变更保留旧版 + 差异 + 重预注册受影响部分（承 `_OUTLINE §9` 回滚纪律）。

**3.4.3 重开条件（drift triggers，命中即回阶段 6/4/3）**

| # | 触发 | 回滚目标 |
|---|---|---|
| R1 | trace schema 版本变化 | 阶段 6（重订契约） |
| R2 | harness 引擎 / 产品实现代码变化 | 阶段 6（重跑等价性） |
| R3 | 预算三轴语义变化（尤其 ρ 由额外点改成总点数） | 阶段 6→2（预注册） |
| R4 | q horizon / 校准范围变化 | 阶段 6→1/2 |
| R5 | 指标定义变化（公式/单位/d 集合） | 阶段 6→2 |
| R6 | G1 状态变化（NOT_ALIGNABLE ↔ ALIGNABLE） | 阶段 6（claim 与数值层重判） |
| R7 | 治理写权限策略变化（影响 density） | 阶段 6（重比密度/成本） |
| R8 | 等价性测试 FAIL（超带 / INV 违反） | 阶段 6→4（更多搜索）或 3（台不一致）（`_OUTLINE §9` 边 e/f） |

**3.4.4 红线（不可逾越）**

1. **禁**事后改阈值/误差带/判据使结果变绿（改即新版本 + 重预注册）。
2. **禁**用 harness/fake/回放结果冒充产品实测（尤其「实验效果 = 产品效果」）。
3. **禁**写单一 d / 宣布产品默认 d / 宣布最优密度。
4. **禁**把 `model-conditional` 抬成 `production-conditional` 或「真实九成」（G1 未闭合）。
5. **禁**把 `post_exec` 当「当前步已保护」。
6. **禁**绕过 s0601 直接改 `public/**` 契约；本叶与 L5 均不得直改 public。
7. **禁**在 `BLOCKED`/`UNDECIDABLE` 上写 PASS；超时不得写空。
8. **禁**以「设计已写」冒充「已冻结/已接线」。

### 3.5 ⑤ 阶段 7 无漂移验收矩阵（维度 × 判据 × 证据）

> **用途**：L5 在阶段 7 执行一致性测试后，逐维给出**无漂移证据**；**任一适用维非 PASS ⇒ 阶段 7 不得宣称「无漂移 / 产品可用 / 九成」**（G7）。

| 维度 | 判据（可判） | 证据（落点 / 格式） | 今日可判性 |
|---|---|---|---|
| **M1 策略语义同构** | 卡片 (F,P,B) 与产品实现逐条一致（I1） | 卡片版本 + 实现版本 diff 记录（§3.4.1 V1/V5） | S0 可判；S2+ **BLOCKED** |
| **M2 触发点同构** | 决策点键集合差异 = 0；无 midpoint（I2、INV-P1） | 两侧决策点集（run-scoped CSV）+ 集合差报告 | S0 可判（决策点）；midpoint 0 命中 |
| **M3 数据字段同构** | 消费字段名/语义/枚举逐字一致；schema 版本一致（I3、INV-S1/S2/S3） | schema 版本钉死记录 + 字段清单 diff | 可判（定义层）；turn↔window 语义差单列 UNDECIDABLE |
| **M4 失败模式同构** | 同类灾 → 同 taxonomy；`total_loss` 同 fail-closed；`session-leg` 两侧不报 `complete`（I4、INV-R1） | 逐灾类失败码对照表 + fail-closed 记录 | 可判（taxonomy 层）；live 覆盖 UNDECIDABLE |
| **M5 指标同构** | `C_d=A_d×B_d` / Wilson / per-d / cost 单位逐项一致（I5、INV-M1） | 指标定义对照 + 逐 d 目标表 | 定义可判；**cost 单位 UNDECIDABLE（T1）** |
| **M6 不变量全成立** | INV registry 全部条目不违反（§3.2） | INV 逐条检查表（PASS/FAIL/N/A） | 部分可判；逐类 ε_fp / q / 成本 INV **UNDECIDABLE** |
| **M7 等价性四量** | E1–E4 均在误差带内（§3.3.2） | 等价性 run-scoped 目录（四量原值 + CI + 差值） | S0 决策点/恢复部分可判；**覆盖/cost/非 S0 BLOCKED·UNDECIDABLE** |
| **M8 版本与变更受控** | 5 元组钉死 + 哈希；无未登记变更（§3.4.1/§3.4.2） | 版本 manifest（含哈希）+ 变更留痕 | 可判（流程层） |
| **M9 claim 诚实** | claim ≤ 证据等级；无越级（INV-M2） | claim 声明 + 证据等级对照 | 可判 |
| **M10 人类感知映射** | 「九成」↔ `coverage@loss` 经 H 人因验证 | H 人因报告 | **NOT_RUN ⇒ UNDECIDABLE** |

> **矩阵判读**：① 每维给四值（PASS/FAIL/BLOCKED/UNDECIDABLE），**不压扁**；② 适用维全 PASS = 该阶段可宣称「无漂移」；③ `UNDECIDABLE` 维须显式列出并交人类（不得默认放过）；④ 非 S0 臂在接线前，M1/M2/M7 对该臂 = `BLOCKED`，**不得**用 S0 的无漂移结论覆盖全卡。

---

## §4 C. 冻结证据包结构

> **原则**：一次冻结 = **一个 run-scoped 唯一目录 + 不可变 manifest + 五件齐备**；`写在文档里 ≠ 冻结`。

```text
freeze_pkg/
  freeze_manifest.json          # 冻结清单（字段见下；含 5 元组 + 各文件 sha256）
  strategy_card/
    STRATEGY_CARD.md            # 冻结策略卡（8 字段 + d×臂矩阵；card_version）
  consistency_contract/
    CONSISTENCY_CONTRACT.md     # 冻结契约（五件）
    INV_REGISTRY.md             # 不变量登记表（ID/类/判据/版本）
    EQUIVALENCE_PLAN.md         # 等价性测试设计（配对单元/四量/误差带/判定）
    DRIFT_CONTROL.md            # 版本化/变更控制/重开条件/红线
    NO_DRIFT_MATRIX.md          # 阶段 7 无漂移验收矩阵（M1–M10）
  schema_pin/
    trace_schema_pin.json       # rd-trace-1.0.0 顶层键 + 子结构哈希
  equivalence/
    run-<UTC>-<runid>/          # run-scoped（禁固定文件名/禁覆盖）
      e1_checkpoint_set.csv     # 决策点集（两侧）
      e2_coverage_by_d.csv      # 逐 d coverage + Wilson
      e3_cost.csv               # bytes/window
      e4_recovery.csv           # recovery + false_protection
      red_first/                # 红先证（RED + GREEN 两跑）
      selftest.json             # 器械自检（观测动作确实发生）
  version_manifest.json         # V1–V5 5 元组 + 各自 sha
  human_signoff/
    G6_SIGNOFF.md               # 人类签收记录（H5；本叶不代签）
  gn004_observation.md          # GN-004 独立观察引用（**不发放通过、非闭合前提**）
```

**`freeze_manifest.json` 必填字段**：`freeze_id`、`freeze_ts`、`card_version`、`contract_version`、`trace_schema_version`、`harness_engine_version`、`product_impl_version`、`inv_registry_version`、`evidence_files[]`（path + sha256）、`claim_level`、`open_items[]`（三值）、`human_signoff_ref`、`gn004_observation_ref`。

**完整性纪律**：① 目录名含 UTC 时间 + runid，**禁跨 run 覆盖**；② 全部文件带 sha256；③ 任何冻结后修改 = 新 freeze_id（不原地改）；④ `human_signoff` 缺失 ⇒ 视为**未冻结**（不是「待补签的已冻结」）。

---

## §5 D. 未冻结即不得进阶段 7 的门（G6 硬门）

> **门语义**：G6 = 策略卡 + 一致性契约**冻结**。**未冻结 → 阶段 7 不得开工**（`_OUTLINE §6 阶段 6`「未冻结不得进阶段 7」）。

### 5.1 冻结判据（全部满足才算「已冻结」）

| # | 条件 | 判据 |
|---|---|---|
| C1 | 策略卡 8 字段齐备 | §2.1 无缺项；d×臂矩阵存在；无单一 d |
| C2 | 一致性契约五件齐备 | §3.1–§3.5 全部存在且可判 |
| C3 | 不变量登记表完整 | §3.2 六类核心 + 指标/claim 齐备 |
| C4 | 等价性测试可定义 | §3.3 配对单元/四量/误差带/判定齐备；不可定义点显式登记 |
| C5 | 漂移控制受控 | §3.4 5 元组 + 变更控制 + 重开条件 + 红线齐备 |
| C6 | 无漂移验收矩阵存在 | §3.5 M1–M10 齐备 |
| C7 | 冻结证据包完整 | §4 manifest + 文件 + sha |
| C8 | 人类签收 | H5（G6）签收记录存在 |

### 5.2 冻结模式（诚实二分，防「假冻结」）

| 模式 | 何时可用 | 冻结范围 | 是否授权产品 claim |
|---|---|---|---|
| **Mode-A 完整冻结** | G5 = Go **且** 目标前置满足（或人类已裁决接受 model-conditional 封顶）**且** 相关臂已接线 | 结构 + 数值层（在证据等级内） | 仅授权到其证据等级（今日至多 `model-conditional`） |
| **Mode-B 条件冻结** | G5 = Go 但部分臂 `not_wired` / G1 不可对齐 / 成本门不可裁 | **仅结构层冻结**；数值目标标 `model-conditional`；非 S0 臂标 `BLOCKED(not_wired)`；不可判项单列 | **不授权任何产品 claim**；阶段 7 仅可对「等价性可定义」的臂（今日仅 S0）开工 |

> **Mode-B 不是「降级通过」**：它是「把结构锁死、把数值与产品声明诚实挂起」。**不得**借 Mode-B 宣称「策略卡已达标」或「产品可用」。

### 5.3 无法冻结的处置（失败回退 + 人类选择题）

若出现**一致性契约无法冻结**（典型：T1 turn↔window 不可判定使「等价性测试的 cost/覆盖比较」不可定义），**不得假装冻结**，按以下处置：

- **动作**：本项标 `当前不可判定`；阶段 7 对受影响维 **BLOCKED/UNDECIDABLE**；回退按 `_OUTLINE §9` 边 e（阶段 6→阶段 4 更多搜索 或 阶段 3 台不一致）。
- **呈人类选择题（本叶只列选项，不代裁）**：

| 选项 | 内容 | 后果 |
|---|---|---|
| **H-A** | 接受以 **window 口径为规范计量单位**（H 对象），把 turn 口径降为 model-conditional 对照，等价性只在 window 口径定义 | 可冻结；「人类回合/真实九成」仍挂起（G1-product 未闭合） |
| **H-B** | 坚持需 turn 口径闭合后再冻结 | 阶段 6 阻塞，回阶段 1/5（先关 T1 + PR-1 独立回合键） |
| **H-C** | 接受 **claim 封顶 `model-conditional`** 并停止追求 production-conditional（`_OUTLINE §12-7`） | 可 Mode-B 冻结；不再投入对齐 |
| **H-D** | 保持现状挂起（不冻结、不进阶段 7） | 阶段 7 不开工；登记残差 |

> 上述选项与 `_OUTLINE §12` 的 H2/H7 对齐；**本叶不代人类裁决**（`[V]` 归主线程/人类）。

---

## §6 E. 未闭合项（三值，不得空值冒充）

> 三值：`已闭合 / 未闭合 / 当前不可判定`（并允许 `BLOCKED` / `NOT_RUN` 细分）。**不得把「模板已写」写成「已闭合」。**

| # | 未闭合项 | 三值 | 性质 / 原因 | 关闭所需（归属） | 回退点 |
|---|---|---|---|---|---|
| O-L4-1 | **T1 turn↔window 映射** | **当前不可判定** | `request_id` 为 `(session,window_index)` 派生 token，非人类回合键；无独立人类回合键 | PR-1（产品侧独立 request 键，C 类机制） | 阶段 1 §5 / 本叶 §3.1 I3、§3.3 X4 |
| O-L4-2 | **G1 特征对齐** | **未闭合（NOT_ALIGNABLE）** | core `checkpoint_bytes` 未对齐（28B probe-scale vs 1321B）、`tools_per_turn` 两轮不一致 | PR-2（生产规模 trace） | 阶段 1 §5；本叶 §2.1 F8 claim |
| O-L4-3 | **成本门 `cost≤B_max` 口径** | **当前不可判定** | bytes/window vs bytes/turn + T1 未定 | 人类裁决（`H2`）+ PR-1 | 本叶 §3.3 E3 / X4 |
| O-L4-4 | **逐类 `false_protection ≤ ε_fp`** | **当前不可判定** | 单类 n=50 上界 0.0582 > 0.01 | 扩样（L3/阶段 3） | 本叶 §3.2 INV-R2 |
| O-L4-5 | **S1–S5 接线（等价性可定义前提）** | **BLOCKED（not_wired）** | A0 不调 feed；五时点 producer 未接；预算无调度器；q 无消费者 | W2–W5 接线（C 类机制，属阶段 7 前置） | 本叶 §2.4 / §3.3 X1 |
| O-L4-6 | **q 校准（T3）** | **当前不可判定** | `estimate_q` 无 H / 无标签 / 无消费者 | PR-4（H + 成熟 + 删失） | 阶段 4（G4）；本叶 §2.1 F3 |
| O-L4-7 | **S3 随机化 / causal** | **BLOCKED（授权缺口）** | R0 决策 5：S3 = off；无 propensity | 人类授权（`_OUTLINE §12-3`） | 本叶 §3.2 INV-P4 |
| O-L4-8 | **人类感知映射（H）** | **NOT_RUN / 当前不可判定** | 人因未跑；无触达通道 | PR-10（L6 人因） | 本叶 §3.5 M10 / §2.1 F5 |
| O-L4-9 | **等价性误差带阈值** | **未冻结（待预注册）** | δ_C/δ_cost/δ_R/δ_density 为设计占位 | 阶段 2 预注册 + 人类冻结（G2） | 本叶 §3.3.2 |
| O-L4-10 | **harness shadow ↔ 产品 real emit 物化桥** | **未闭合** | A0 `real_checkpoint_emitted=false`；产品真 emit + verify | 定义「决策点归一 + 物化对照」桥（阶段 7 前置） | 本叶 §3.3.5 X2 |
| O-L4-11 | **density 作为输入约束** | **当前不可判定** | 实测密度是治理写权限下游函数（run1 0.00 / run2 0.50） | 固定写权限策略 + 纳入版本元组 V5 | 本叶 §3.3.5 X5 / §3.4.3 R7 |
| O-L4-12 | **`n_main` 预注册** | **当前不可判定** | `PENDING-PILOT` | 阶段 2 预注册 | 本叶 §2.4 W8 |
| O-L4-13 | **G6 人类签收（H5）** | **未闭合（待人类）** | 冻结签收属人类裁决点 | 人类 H5（`_OUTLINE §12-5`） | 本叶 §5.1 C8 |
| O-L4-14 | **等价性测试可定义性（T1 依赖）** | **当前不可判定** | cost/覆盖比较受 turn↔window 阻 | 人类 H-A/H-B/H-C/H-D 选择（§5.3） | 本叶 §5.3 |

### 6.1 回退点汇总

- **一致性契约无法冻结**（如 T1 阻等价性）⇒ 标 `当前不可判定` + §5.3 人类选择题；回 `_OUTLINE §9` 边 e（阶段 4 / 阶段 3）。
- **阶段 7 一致性测试失败** ⇒ 回阶段 6（契约漂移，边 f）；先查 5 元组哪一项变了（§3.4.3 R1–R8）。
- **策略卡数值层被证不可达**（如 G1 永久不可对齐）⇒ 人类裁决是否封顶 `model-conditional` 并停（H7 / H-C）。

### 6.2 claim 边界（本叶）

- 本叶整体 = `mechanism-only`（规划）；引用数字一律 ≤ `model-conditional`；`production-conditional` **不开**；`causal` **留空**。
- **不宣称** G6 通过、不宣称「策略卡已达标」、不宣称「产品可用 / 真实九成 / 无漂移已验」；**冻结签收归人类（H5）**，GN-004 为独立观察（不发放通过）。

---

## §7 claim 阶梯与红线（本叶视角，供 group lead 复述）

| 层 | 今日可达 | 前提 | 允许措辞 |
|---|---|---|---|
| `mechanism-only` | ✅（本叶） | 规划产物 | 「模板/判据已定义」 |
| `model-conditional` | ✅（引用上游） | Rc/RD 对照、G2 artifact-only | 「模型条件下候选」「对照」 |
| `production-conditional` | ❌ | G1 闭合（当前 `NOT_ALIGNABLE`） | 禁 |
| `causal` | ❌ | S3 随机化（off） | 禁 |

**红线**：见 §3.4.4（8 条）；另加：不把本叶模板当作「已冻结」，不把 L3 真假一致性当本叶接线一致性。

---

## §8 与 L5 待对账点（L4、L5 并行，L5 消费本叶契约结构）

> L5 负责阶段 7（产品化 + 一致性测试 + 通道 A + 红队）。以下为**本叶交付 L5 消费**的结构与**必须回对账**的点；L5 若发现本叶契约有缺口/不可实现，须回 L4 版本推进（禁静默改）。

| # | L4 提供（L5 消费） | L5 回对账要求 | 若冲突处置 |
|---|---|---|---|
| L4→L5-1 | §3.2 **INV registry**（INV-F1…INV-M2） | L5 的契约测试/单元/集成矩阵须**逐条覆盖**；每条给测试 ID | L5 缺覆盖 ⇒ 补测；INV 不可测 ⇒ 回 L4 标 UNDECIDABLE |
| L4→L5-2 | §3.3 **等价性测试设计**（E1–E4 + 误差带 + 判定 + 红先证） | L5 的「一致性测试」须**实现同一设计**，不得另立判据 | 判据不一致 ⇒ 回 L4 对齐后版本推进（禁双源） |
| L4→L5-3 | §3.5 **无漂移验收矩阵 M1–M10** | L5 阶段 7 的验收证据须**按 M1–M10 逐维落盘**（四值不压扁） | 缺维证据 ⇒ 该维 UNDECIDABLE，不得报无漂移 |
| L4→L5-4 | §2.1 F6 + 承 L3 §4.3 **失败分类** | L5 红队剧本须覆盖 `total_loss` fail-closed / `event_loss` 盲区 / `session-leg partial` / 预算逃逸 / q 污染 | 红队发现新失败类 ⇒ 回 L4 扩 taxonomy |
| L4→L5-5 | §3.2 INV-S1/S2/S3 **schema pin** | L5 一致性测试消费的 trace 必须 `rd-trace-1.0.0` 且 source/consent 分离 | schema 变更 ⇒ 回 L4 版本推进 |
| L4→L5-6 | §3.4 **5 元版本组 + 重开条件** | L5 每次一致性 run 须记录 5 元组并哈希 | 未钉版本 ⇒ 该 run 证据无效 |
| L4→L5-7 | §3.3.5 **不可定义点 X1–X5** | L5 **不得**把 X1–X5 的 BLOCKED/UNDECIDABLE 报成 PASS；真实路径须叠加 MDLT/通道 B | 违规 ⇒ 红线（假绿） |

**分工边界**：**通道 A（过饱和机械化）+ 红队 + MDLT（通道 B）不能替代本叶等价性测试**——等价性测的是「同一策略在两路径同输出」，通道 A 测的是「代码在受控条件对」，二者互补不可互替（`AGENTS §4.10/§4.13`）。

---

## §9 证据索引（只读引用）

| 内容 | 路径 / 章节 |
|---|---|
| 共享大纲（对象对齐/策略空间/阶段 6/指标/回滚边） | `.trae/specs/f38-b-cui-strategy-search/_OUTLINE.md §3/§4/§6/§7/§9/§12` |
| 对象对齐 H、G1 拆分、T1 不可判定 | `leaves/L1_theory_enhancement.md §3/§5/§10` |
| regime / 真假一致性四维门 / 失败分类 / 多保真 | `leaves/L3_bench_ablation.md §2/§3/§4/§6/§11` |
| arms / 预算三轴折算 / 候选 Pareto / 配对 replay | `test_reports/f38/rd_20261120/RD_POLICY.md §3/§4/§5/§6/§7` |
| wiring 事实 / A0 影子不调 feed / density 下游 / 环境偏差 | `test_reports/f38/rd_20261120/RD_WIRING.md §五/§六/§七/§十/§十三` |
| trace schema 冻结 / consent 分离 / post_exec / truth key | `test_reports/f38/rd_20261120/RD_TRACE_SCHEMA.md §二–§六` |
| G1/G2 现状 / 口径红线 / 三值 | `test_reports/f38/rd_20261120/RD_REPORT.md §〇/§二/§三/§四` |
| 术语单点 | `f38-cui-panguan-system/_contract.md §4`（经 `_OUTLINE §2` 引用） |
| 通道 A / MDLT / 资源时间墙 | `AGENTS.md §4.10/§4.13/§4.16`；`.opencode/rules/rules-MDLT.md` |
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py` |

---

## §10 写面合规与三段交接

**写面（仅）**：`D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\leaves\L4_strategy_card_consistency.md`。
**未写**：其他叶 / 主 MD / 产品代码（`modules/**`）/ `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线。
**未执行**：未跑实验/测试、未采 trace、未启进程/端口、未改产品、未改治理模式、未起实例。

**独立核对请求**：§2 策略卡 d 分支与 §3 不变量/等价性判据属**自建结构** → 请 group lead / GN-004 独立核对（自审不算独立验证）。

**三段交接**：

- **(1) 工程过程**：N1 装载契约 → N2 读入取证（L1/L3/RD 原文）→ N3 策略卡模板（A）→ N4 一致性契约五件（B）→ N5 收口/交回。
- **(2) 交接状态**：**已闭合（本叶规划交付）**；未闭合项见 §6（均为上游/阶段 2/接线/人类裁决依赖，非本叶可闭合）。
- **(3) 最终结果**：产出 §2 策略卡模板（8 字段 + d 分支）/ §3 契约五件（同构·不变量·等价性·漂移控制·无漂移矩阵）/ §4 证据包结构 / §5 冻结硬门与人类选择题 / §8 与 L5 待对账点；claim 上限 `model-conditional`（本叶 `mechanism-only`），**不宣称 G6 已过、不宣称产品可用/真实九成/无漂移已验**；交 group lead 整合、人类 H5 签收。

---

> **三值声明**：本叶 = **未闭合**（G6 未签收、T1/G1/成本门/q/H/接线悬空、等价性误差带未冻结）；不宣称阶段 6 门 G6 通过。
