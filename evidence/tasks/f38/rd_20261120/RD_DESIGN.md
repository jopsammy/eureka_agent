# RD_DESIGN — Rd 刺探轮设计（共识稿）

> **Episode**：M4-RD-20261120｜**父中层**：主线程｜**代表**：lelouch-a（结构/理论）、schneizel-b（可行性/工程）
> **性质**：设计稿。**不执行、不改代码、不跑测试、不越级闭合。**
> **状态**：两代表已逐条设计；共识项与未决项见 §九/§十。
> **当前 `cui-panguan` 暂停**：Rd 执行需人类显式授权；未授权前执行态 = `BLOCKED / 未进入执行`。

---

## 〇、Rd 要回答的六步价值图景

| # | 人类问题 | Rd 回答 | 主产物 | claim 级别 |
|---|---|---|---|---|
| 1 | 机制/数学是否成立 | 设计在什么假设下自洽；哪些假设要实验检验 | `RD_THEORY.md` | mechanism / model-conditional |
| 2 | 骨架/固定点/回滚是否真的能回滚、是否试过 | 固定点与稀疏影子快照的真实回滚 truth table | `RD_ROLLBACK.md` | mechanism（artifact-only） |
| 3 | 数学构思实验后有没有问题、理论要修什么 | 假设逐条“保留/修正/删除/当前不可判定” | `RD_THEORY.md` | 证据表 |
| 4 | 第一代稀疏投机策略是什么 | 候选 arms 的 Pareto + 满足硬门的最简 arm | `RD_POLICY.md` | model-conditional / production-conditional |
| 5 | 可用 / 低代价调优 / 高代价调优 / 不可用 | 四类分类 + `claim_level` + witness | `RD_CLASSIFY.md` | 分类 |
| 6 | 下一步工程怎么行动 | 推进/调参/投资/停/补证据的行动包 | `RD_ACTION.md` | 人类决策输入 |

**Rd 的成功标准**：结束时人类能基于证据做一个**且仅一个**下一步工程决定；不是再给一张 `C_d` 曲线。

---

## 一、Rd 的 claim 阶梯（不得跳级）

1. **mechanism**：固定点/回滚引擎/影子快照能真实恢复 artifact（G2a/G2b）。
2. **model-conditional**：在声明 trace/fault/policy 下的 Pareto（R4/R5）。
3. **production-conditional**：真实/opt-in trace + G1 + 标签成熟。
4. **causal**：只有随机化/propensity/positivity 才允许；否则只写 model-based。
5. **product-accepted**：人类 H/产品裁决；Rd 不代替。

**硬约束**：`model-conditional` 下的“可用”只能叫“候选可用”；不能写成“产品可用”。

---

## 二、阶段与门

| 阶段 | 名称 | 目的 | 产物 | 门 |
|---|---|---|---|---|
| **R0** | 定义冻结 | 六步映射、claim、schema、阈值、样本、stop、隐私/暂停 | `RD_PREREG.md` | G0 |
| **R1** | 接线/影子 | A0 影子决策点 + B0 trace/schema；不改产品行为 | `RD_WIRING.md` | G1 |
| **R2** | 回滚真实性 | G2a 固定点 → G2b 稀疏影子；artifact-only | `RD_ROLLBACK.md` | G2a/G2b |
| **R3** | 理论检验 | turn/q/density/causal/feature 假设逐条判定 | `RD_THEORY.md` | G3 |
| **R4** | 策略刺探 | S0–S4 候选 + 预算阶梯 + 配对 replay | `RD_POLICY.md` | G4 |
| **R5** | 可用性分类 | A/B/C/D/U + claim_level + witness | `RD_CLASSIFY.md` | G5 |
| **R6** | 行动包 | 工程下一步：推进/调参/投资/停/补证据 | `RD_ACTION.md` | G6 |

**依赖**：R0 →（R1 ∥ R2a ∥ R3）→ R2b → R4 → R5 → R6。  
**第一 falsifier**：G2a（固定点回滚）。G2a 失败 → 停策略探针，报“引擎不可用/需修”。  
**G2a 可与 R1 并行**（不依赖 trace）；G2b 必须 G2a 后；R4 必须 G2a/G2b + R1 + R3 后。

---

## 三、工作包

| 包 | 内容 | 写面 | 关键约束 |
|---|---|---|---|
| **A0 影子决策点** | 在 `producer.feed` 的 tool 分支后调用 `should_checkpoint(event, buffer)`；只写日志；不发真 checkpoint | 私有 shadow 日志/data-dir | `post_exec` 只能保护后续 step；`pre_exec` 也不自动等于 pre-action（SSE 异步） |
| **B0 trace/schema** | opt-in 真实 trace；request/window/step 映射；watcher/out-of-band；G1 输入 schema | 私有 trace 目录 | 隐私/授权硬门；拿不到 → `BLOCKED`；不用合成替代 |
| **G2a 固定点回滚** | 真实/私有 workspace 的 checkpoint→edit→rollback→verify truth table | 私有 workspace | artifact-only；false protection=0；不碰用户工作区 |
| **G2b 稀疏影子回滚** | A0 `would_checkpoint` 在 shadow store 物化；同故障类/判据 | 私有 shadow store | 影子点未 verify/persist 不计安全点 |
| **R3 理论** | 假设表：turn 映射、决策/损失单位、q horizon、density、causal、G1、五时点、total_loss | 只读文档 | 每条 code/trace 锚 + falsifier |
| **R4 策略** | S0–S4；预算阶梯；配对 replay；Pareto | 私有 replay | 无 propensity 不写 causal；不选产品默认 |
| **R5 分类** | A/B/C/D/U + claim_level + witness | 文档 | 阈值 R0 冻结；BLOCKED/UNDECIDABLE 单列 |
| **R6 行动** | 行动包：task/owner/dependency/write_surface/acceptance/cost/risk/fallback | 文档 | 人类决策输入；不自动执行 |

---

## 四、候选 arms（全部 per-step，不用中点）

| Arm | 策略 | 角色 | 条件 |
|---|---|---|---|
| **S0** | 当前产品 baseline：`session.idle/terminal` 窗口 checkpoint | 基线 | 已接 |
| **S1** | 固定点 arm：只含**产品实际 emit** 的固定点；五时点若 producer 未接，则 S1 是代码级/模拟 arm，标 `wiring=not_wired` | 固定点对照 | 不得把合约常量当已接 |
| **S2** | 固定点 + **确定性 per-step 预算**（每 k 个 tool event / 每 B bytes 一点） | 可实现周期替代 | 不叫“每回合 1 点” |
| **S3** | 固定点 + **随机 per-step 预算**（与 S2 同密度，记录 propensity） | q 的同密度对照；因果 overlap | 产品不允许随机化则不可用 |
| **S4** | 固定点 + **q 阈值** `q>τ`，硬预算 | q 条件 arm | q 未生产校准 → `UNDECIDABLE` |
| **S5** | 固定点 + `π(q,budget,cost)` 混合 | 第二代 | 不在第一代 |

**第一代核心**：S0/S1/S2/S3。S4 条件；S5 后置。  
**“第一代优解”**：在人类冻结的 `false_protection` 风险上限、损失/RPO 目标、成本预算内，Pareto 前沿上不被支配的点；不是单一 d，也不是单一 arm。  
**预算阶梯**：额外点/窗口 0、0.25、0.5、1.0；或每 100 tool event；或 bytes/turn。预算是约束，不是目标。

---

## 五、指标与四类可用性

### 5.1 硬门（产品门）

- `false_protection`：观测为 0，且单侧置信上界 ≤ `ε_fp`（owner 冻结）；任何假 complete = 硬失败。
- `coverage@loss`：选定预算下下置信界 ≥ `C_min`；loss 单位先 step/time，`d` 条件性。
- `density ≤ ρ_max`；`cost ≤ B_max`（logical bytes / CAS unique / journal/reverse/fsync / latency）。
- `recovery_success ≥ R_min`；`event_fidelity ≥ F_min`；scope/neighbor preservation。
- G2a 固定点 truth table 通过（一票否决）。

### 5.2 诊断（不作产品门）

q Brier/ECE/AUC、校准斜率、propensity/overlap、regret、trigger rate、over-protection、feature missingness。

### 5.3 四类 + U

| 类 | 判定 | 行动 |
|---|---|---|
| **A 可用** | G2a + 硬门全过；无需机制改动；只限测试 scope | 受限 canary（不是产品默认） |
| **B 低代价调优** | G2a 过；硬门差一点；仅阈值/配置/feature 可调；≤ `E_low`（提案 2 engineer-days，人类 R0 批准） | 调参清单 + 复跑 |
| **C 高代价调优** | G2a 过；需 session-leg / 同步 pre-action hook / 存储/权限/跨进程契约；或 > `E_low` | 投资决策包 |
| **D 不可用** | G2a 失败；或允许改动后硬门仍不过；或成本超预算 | 停/重设计 |
| **U 当前不可判定/BLOCKED** | 缺 trace/授权/标签/样本/资源 | 补证据；不写成红/绿 |

**claim_level 列**：A/B/C/D 都必须带 `mechanism` / `model-conditional` / `production-conditional`；`causal` 单列。  
**阈值权**：`ε_fp / C_min / ρ_max / B_max / R_min / F_min / E_low` 由人类/产品 owner 在 R0 冻结；agent 只提案，不自定。

---

## 六、trace 与样本

| 来源 | 能回答 | 不能回答 | 用途 |
|---|---|---|---|
| opt-in 真实 trace | 生产分布、request/window 映射、G1、真实成本 | 稀有灾类需注入 | 主证据；拿不到 → `BLOCKED` |
| 私有 replay（真实 CUI + 私有 workspace） | 机制、回滚、策略 screen | 外部效度、真实发生率 | G2a/G2b + policy screen |
| 合成 | 功效/边界/极端灾类 | 产品分类 | 只作辅助；不得替代分类 |

**样本**：pilot（字段/映射/方差）→ main（分类）。  
**n 由 R0 预注册**：分类阈值、false-protection 上界、coverage CI 半宽、灾类分层、session/user 聚类反推；不直接搬 29/29 或 200/臂。示例仅作算术示范，不是承诺。  
**配对**：同 trace × 同灾难点 × 同 seed；S0/S1/S2/S3 配对；canary 只在 G2a/G3 通过 + 人类授权后。

---

## 七、结果 → 工程行动

| 类 | 行动包 |
|---|---|
| A 可用 | 受限 canary：范围/监控/回滚演练/签收/停止判据 |
| B 低代价调优 | 参数/阈值/feature 清单 + 预算 + 复跑计划 + 回退 |
| C 高代价调优 | 机制改动清单（session-leg/sync hook/storage）+ 成本/风险/预期类 + go/no-go |
| D 不可用 | 证伪假设 + 最小重设计 + salvage + 止损 |
| U | 缺什么证据 + 谁能给 + 成本/周期 + 临时 hold |

**行动包字段**：`task, owner, dependency, write_surface, acceptance, cost, risk, fallback_point, evidence_refs, rd_in/rd_after`。

---

## 八、拓扑与交付物

**角色**：
- Rd group lead：冻结 schema/阈值/顺序，整合残差。
- A0 叶；B0 叶；G2a/G2b 回滚叶；R3 理论叶；R4 策略叶；R5/R6 分类行动 lead。
- GN-004 独立审查在 G0/G2a/G5/G6（按需，不作闭合前提）。

**串并行**：A0 ∥ B0；G2a 可与 R1 并行；G2a→G2b；R3 只读并行；R4 在 G2a/G2b + R1 + R3 后；R5→R6 串行。

**交付物**：`RD_PREREG.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`、`RD_POLICY.md`、`RD_CLASSIFY.md`、`RD_ACTION.md`、`RD_TRACE_SCHEMA.md`、`RD_EVIDENCE_INDEX.md`。

---

## 九、共识（两代表一致）

1. Rd 主交付 = 分类 + 行动包，不是 `C_d` 曲线。
2. A0/B0 共用 schema，先冻结后并行；A0 只影子，不发真 checkpoint；B0 负责真实 trace/映射/watcher。
3. G2a 固定点回滚是第一 falsifier；G2b 稀疏影子在后；artifact-only；session-leg 单列高代价/未接。
4. 第一代核心 S0/S1/S2/S3；S4/q 条件；S5 后置；不用“回合中点”。
5. 硬门与诊断分离；false protection 观测 0 + 上界 ≤ `ε_fp`；阈值人类 R0 冻结。
6. 四类 + U；BLOCKED/UNDECIDABLE 单列；claim_level 不跳级。
7. 当前 `cui-panguan` 暂停；Rd 执行需人类授权；未授权 = `BLOCKED/未进入执行`。
8. Rc 只保留为 model-conditional stress/reference；旧 d 建议不再作产品默认。

---

## 十、未决 / 需要人类 R0 裁定

1. **是否解除暂停、启动 Rd**（R0 设计可先做；R1/R2/R4 执行需授权）。
2. **trace 来源**：opt-in 真实 / 私有 replay feasibility / 合成（合成不能作分类证据）。
3. **R0 阈值**：`ε_fp / C_min / ρ_max / B_max / R_min / F_min / E_low`；由人类产品 owner 冻结。
4. **session-leg scope**：Rd 默认 artifact-only；是否要求 messages/parts 纳入第一轮（高代价）。
5. **随机化 S3**：是否允许随机额外点以支持因果/overlap；不允许则只能 model-based。
6. **G2a 顺序**：推荐 G2a 与 R1 并行、G2a 失败即停策略；若不接受，需说明引擎未验时如何归因策略失败。
7. **正式样本量**：由阈值/功效/灾类/聚类反推；当前 `当前不可判定`，R0 预注册后定。

---

## 十一、最小可执行 Rd（如果只能做一半）

**半 Rd = R0 + G2a + R3 理论表 + R6 行动包。**

- 能回答：固定点/回滚引擎是否真的能回滚（第 2 步）；理论哪些必须修正（第 3 步）；下一步是修引擎/采 trace/停（第 6 步）。
- 不能回答：稀疏策略的 Pareto 与完整四类（第 4/5 步）；只能给 `U` 或“引擎可用，策略未证”。
- 价值：用最小成本排除“引擎根本不能回滚”的致命情况；不把“引擎可用”写成“产品可用”。
- 代价：第 4/5 步延后；需要后续 R1/R4 才能给第一代策略结论。

---

## 十二、Rd 结束时人类能做的决定

| 结果 | 人类决定 |
|---|---|
| A 可用 | 批准受限 canary（不是产品默认） |
| B 低代价调优 | 批准调参包 + 复跑 |
| C 高代价调优 | 批准/拒绝机制投资 |
| D 不可用 | 停/重设计 |
| U | 补证据（授权/trace/样本/资源）或暂缓 |

**一句话**：Rd 不是“再研究一轮”，而是**用最小证据把系统放进 A/B/C/D/U 五类之一，并给出可执行行动包**。
