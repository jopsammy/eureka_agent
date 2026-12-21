# RD_DESIGN_M4 — Rd 刺探轮设计（对齐产品价值）

> **Episode**：M4-RD-20261120｜**父中层/协调者**：主线程｜**代表**：`lelouch-a`（结构/理论）、`schneizel-b`（可行性/工程）
> **性质**：设计讨论。**不执行、不改代码、不跑测试、不越级闭合。**
> **目标**：设计 **Rd 刺探轮**，使其回答人类六步价值图景，并产出“cui-panguan 下一步工程如何行动”的可执行结论。
> **当前状态**：`cui-panguan` 暂停；Rd 执行需人类显式授权。

---

## 〇、三项纪律召回（本节点）

| 项 | 角色 | 节点 | 执行 | 产物 | 落点 |
|---|---|---|---|---|---|
| 翁法罗斯之环 M4 | 父中层 | 检测/备锚 | §五 0–2；新 episode | 本文件 | `RD_DESIGN_M4.md` |
| 石心十人 TSL | 协调者 | 检测/备锚 | §五 0–2；I-1/I-3 | 停手登记 | 本文件 §一 |
| lelouch G0 | 主线程 | 检测/备锚 | `references/main-thread.md` | 双代表并行 | 本文件 §五 |

---

## 一、人类六步价值图景（Rd 必须回答的问题）

1. **机制与数学**：cui-panguan 的稀疏投机防灾回滚，数学在 spec 里；设计是否成立？
2. **骨架与回滚**：主骨架/固定点/自建替代 git 是否真的能回滚？是否真的试过？
3. **数学检验**：当初的投机回滚数学，实验后有没有问题？理论要修正什么？
4. **第一代策略**：具体调参/策略上，什么样的稀疏投机回滚是第一代可行解/优解？
5. **可用性分类**：实验后属于——可用 / 不可用需调 / 可用但可低代价极大调优 / 可调优但机制代价大；拿到这个刺探再决定下一步。
6. **决策**：信息齐了后，决定系统继续修还是可以推进。

**Rd 的验收标准**：如果 Rd 不能回答第 2、3、4、5 步，并给出第 6 步的行动包，它就不是 Rd，只是又一次 Rc。

---

## 二、当前事实（Rd 设计的起点）

| # | 事实 | 影响 |
|---|---|---|
| F1 | 产品主路径只在 `session.idle/terminal` 窗口发布 checkpoint | 不是 per-step，不是 human turn |
| F2 | 没有 scheduler；`runtime.checkpoint` 显式调用 | 稀疏投机策略未接线 |
| F3 | `estimate_q` 只有定义、无 import/call；输入特征无产品生产者 | q 是库函数，不是策略组件 |
| F4 | `density` 只校验/持久化/展示；`speculative_checkpoints` 无消费者 | 密度未调度，额外点未实现 |
| F5 | 五时点有合约/API；产品 producer 未接；`record_timepoint` 只在测试 | 固定点路径与产品路径需分开验证 |
| F6 | human turn ↔ session.idle 映射未测；session-leg 未接 | `d`（人类回合损失）当前不可判定 |
| F7 | Rc 是 model-conditional；G1 核心特征不匹配 | Rc 不能作产品覆盖证据 |
| F8 | 固定点/URSL/anti-disaster 有测试；E2E 10 场景为 scenario-level | 回滚引擎有证据；稀疏策略未验证 |
| F9 | `cui-panguan` 当前暂停 | Rd 执行需人类授权 |

---

## 三、Rd 的设计原则

1. **决策级，不是模型级**：Rd 必须产出“可用性分类 + 工程行动包”，不是又一张 `C_d` 曲线。
2. **先接线，再测量**：没有 per-step 决策点，就没有可评估的 sparse 策略；Rd 必须包含最小影子接线。
3. **不改产品默认**：A0 影子决策点只写日志/影子快照；不触发产品 checkpoint；P1 q 只 shadow；P2 只在私有副本。
4. **固定点与稀疏策略分开验证**：固定点/回滚引擎先验证“真的能回滚”；稀疏策略再验证“按风险/预算打点是否值得”。
5. **人类回合与决策单位分离**：决策单位 = 可观测 step/tool event；损失单位 = 人类回合/RPO；映射未知时 `d` 标 `当前不可判定`。
6. **密度是输出**：不预设“每回合 1 点”；报告 coverage vs density/cost 的 Pareto。
7. **因果有门槛**：没有随机化/propensity 只能写 model-based；配对 replay 不等于 causal。
8. **失败可停**：每阶段有 Go/No-Go 与止损；`BLOCKED/UNDECIDABLE` 不写成红/绿。

---

## 四、Rd 必须回答的设计问题（D1–D10）

### D1 — Rd 的目标与 claim
- Rd 的主问题是什么？必须回答六步中的哪几步？
- Rd 允许的 claim 等级：机制级 / model-conditional / production-conditional / causal？
- 明确不做什么：不选产品默认 d、不承诺最优密度、不做全量生产推广。

### D2 — 最小接线（A0/B0）
- A0：在哪个事件边界加 `should_checkpoint` 影子 hook？记录哪些字段？如何保证不发真 checkpoint、不影响产品行为？
- B0：真实/opt-in trace 如何采集？request/window/step 如何关联？watcher/out-of-band 如何归因？schema 如何冻结？
- A0 与 B0 的依赖/并行关系；group lead 如何冻结共享 schema。

### D3 — 回滚真实性验证
- 固定点/回滚引擎：在真实产品路径上如何验证“真的能回滚”？场景、故障注入、真实 workspace、文件/会话范围？
- 稀疏策略：影子快照/私有副本如何验证“按策略打点后能回滚”？如何测 false protection、partial/undecidable？
- 通过/失败判据；哪些是 artifact-only，哪些需要 session-leg。

### D4 — 理论检验与修正
- 原数学的哪些假设需要实验检验：turn 映射、决策/损失单位、q horizon/标签、density 语义、因果识别、特征对齐？
- 每个假设用什么证据判定“成立/需修正/当前不可判定”？
- 产出 `RD_THEORY.md`：保留什么、修正什么、删掉什么。

### D5 — 第一代策略候选
- 候选 arms：固定点 only；固定点 + q 阈值补点；固定点 + 随机补点（同预算对照）；固定点 + q/随机混合。
- 预算阶梯：每回合/每天额外点上限；密度/cost 如何计。
- q 的最小实现：特征、先验、在线更新、降级；第一代是否只用 shadow q / 简单校准模型？
- “第一代可行解/优解”如何定义：Pareto 前沿 + 人类预算/损失约束。

### D6 — 实验矩阵与样本
- trace 来源：真实/opt-in / 私有 replay / 合成；各能回答什么、不能回答什么。
- 灾类：崩溃、写中断、storage window、silent corruption、event loss、total loss；是否覆盖 must-protect。
- 样本量：按预注册 CI/功效；29/29、200/臂等如何用于 Rd；哪些当前不可判定。
- 配对设计：同 trace、同灾难点、同 seed；shadow vs private replay vs canary。

### D7 — 指标与可用性阈值
- 产品门：coverage@loss、false protection=0、density≤budget、cost≤budget、recovery success、event fidelity。
- 诊断：q 校准（Brier/ECE/AUC）、propensity/overlap、regret、trigger rate、over-protection。
- 四类可用性分类的**数值阈值**：可用 / 低代价调优 / 高代价调优 / 不可用；阈值由谁定、何时冻结。

### D8 — 门与止损
- G0 定义冻结；G1 接线/影子可用；G2 固定点回滚验证；G3 trace/特征可行性；G4 策略 shadow；G5 配对评估；G6 分类/行动包。
- 每门 Go/No-Go；`BLOCKED/UNDECIDABLE` 处理；何时停、何时回退。

### D9 — 工程行动映射
- 结果 → 行动：可用→推进；低代价→调参清单；高代价→投资决策；不可用→重设计/停。
- 行动包字段：任务、owner、依赖、写面、验收、成本、风险、回退点。
- 哪些行动属于 Rd 内、哪些属于 Rd 后。

### D10 — 交付物、拓扑、成本
- 交付物清单：`RD_PREREG.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`、`RD_POLICY.md`、`RD_CLASSIFY.md`、`RD_ACTION.md`。
- 角色/拓扑：group lead、A0 叶、B0 叶、回滚叶、理论叶、策略叶、分类/行动 lead；串并行/写面/资源窗口。
- 成本/时间：各包工作量、依赖、风险；当前暂停的处理。

---

## 五、Rd 推荐阶段结构（代表可修正）

| 阶段 | 名称 | 目的 | 产物 | 门 |
|---|---|---|---|---|
| **R0** | 定义冻结 | 六步映射、claim、指标、阈值、样本、stop | `RD_PREREG.md` | G0 |
| **R1** | 接线/影子 | A0 影子决策点 + B0 trace/schema；不改产品行为 | `RD_WIRING.md` | G1 |
| **R2** | 回滚真实性 | 固定点/回滚引擎 + 稀疏影子快照/私有副本 | `RD_ROLLBACK.md` | G2 |
| **R3** | 理论检验 | 检验/修正 turn/q/density/causal/feature 假设 | `RD_THEORY.md` | G3 |
| **R4** | 策略刺探 | 候选 arms + 预算阶梯 + shadow q + 配对 replay | `RD_POLICY.md` | G4 |
| **R5** | 可用性分类 | 四类判定 + 证据 | `RD_CLASSIFY.md` | G5 |
| **R6** | 行动包 | 工程下一步：修/调/推进/停 | `RD_ACTION.md` | G6 |

**并行**：R1 的 A0/B0 可并行；R2 固定点验证可在 R1 后；R3 理论检验与 R1 并行（读代码/假设）；R4 依赖 R1/R2/R3；R5 依赖 R4；R6 汇总。

---

## 六、代表输出格式

每个代表写自己的 `RD_DESIGN_<name>.md`：

```text
# RD_DESIGN_<name>
## 召回记录
## 对六步图景的映射（哪一步答什么）
## D1–D10 逐条设计（含取舍/证据/风险）
## 推荐 Rd 阶段/拓扑/样本/阈值
## 与对方最可能的分歧
## 最小可执行 Rd（如果只能做一半）
```

**硬要求**：
- 每条设计必须回挂六步中的至少一步；不能回挂的，删掉。
- 不得把 Rc 的 d=5/d=10 当产品默认。
- 不得用“回合中点”作决策点。
- 必须写清“Rd 结束后，人类能拿它做什么工程决策”。
- 不改代码/测试/证据；不跑测试；证据不足写 `当前不可判定`。

---

## 七、父中层汇总规则

- 只汇总，不替代表写立场；沉默 ≠ 同意。
- 共识判据：D1–D10 每条双方显式表态；反对项收敛为条件或进未决。
- 若两轮仍对立：出 2–4 个选择题 + 双方最强证据 + 代价，呈人类。
- 汇报骨架：一句话结论 / 双方立场 / 分歧与收敛 / Rd 设计共识 / 影响与风险 / 未决 / 需要人类决定 / 台账。
