# RD_POLICY — R4 策略刺探：候选 arms / 预算阶梯 / 配对 replay / 候选 Pareto 前沿

> **Episode**：M4-RD-20261120｜**阶段**：R4（策略刺探）｜**owner**：Rd R4 策略叶（leaf）｜**整合方**：group lead
> **执行授权**：`R0-DECISION-20261120`（Full Rd）。**R4 门 = G4**（`RD_FULL_PLAN §S2.3`：Go = 候选前沿可算；No-Go = G1 未闭合 → 只 `model-conditional`）。
> **前置既成**：R1 trace 已采（两轮）、G1 总 **`NOT_ALIGNABLE`**；G2a/G2b **PASS**（false_protection 0/300，CP 单侧上界 0.009936 ≤ ε_fp=0.01）；R3 理论 8 条已判（保留 1 / 修正 4 / 删除 2 / 不可判定 1；T1、T6 悬空）。
> **性质**：只写策略文档 + 策略计算中间件。**未改产品代码、未跑产品默认、未起 trace/replay、未碰共享核/桥/端口、未写 `public/` / `.eureka/**` / `current-note.md` / rules / cherry / 他支线。**
> **claim 上限**：`model-conditional`。**不写** production-conditional / 产品可用 / 真实九成 / causal / 产品默认 d。
> **G4 判定**：**`PASS（model-conditional）`**——候选前沿可算；但 **coverage 轴只有 model-conditional 对照、per-step arms 全未接线** ⇒ 这是**候选**前沿，不是实测前沿。

---

## 0. 召回记录（每个节点三项纪律逐项点名）

> 角色 = **叶**（上级链显式指定，覆盖 G0 默认主线程锚定）。本叶**未向下委派**；后续若有下级，按 M4 §三·补重嵌召回块，未含 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| N1 启动 / 读入 | 我是 **R4 执行叶**（非父中层；不建代表、不主持协商、不裁定）；读冻结锚点后只写自身写面 | 卡 4（只读供料叶）：I-1 锚点先行（`RD_PREREG` / `RD_DECISIONS` / `RD_FULL_PLAN §S6` / `RD_DESIGN §四` / `leaves/L4_arms.md` / `_SHARED_SCHEMA §五.4/§五.5`）；I-7 各锚其锚；**无涉争面、无停手需求** | 叶角色（`references/leaf.md`）：本节点 = 判闭合 / 接口 / 验收 | 本文件头部 |
| N2 输入与计算 | §四 节点 4「供料」：只读既有证据（R1 / G2a-G2b / Rc），不代他叶表态 | 卡 4：只读、证据带路径；不改他线、不背书他叶结论 | 叶 §二「可复算证据」：策略输入为**自建计算** → 留公式 + 可复算脚本；**不自我闭合** | §2–§5；`run/replay/**` |
| N3 成文 | §四 节点 5：产物 = arms 表 / 预算阶梯 / 候选点 / 配对 replay 设计 | 卡 4：逐条给出并标 claim；不可计算项显式单列（I-5 沉默 ≠ 同意） | 叶 §二：完成闭合 + 逐项留证据 | 本文件 §3–§7 |
| N4 收口 | §四 节点 6「交回」：不宣称全局闭合（G2 归主线程 closeout） | **I-5**：`不可计算` / `N/A` 显式保留，不静默填坑 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」；自算结论**请求独立复核** | §11–§13 |

> 三项均已逐节点点名；未点名 = 未召回。

---

## 1. 一句话结论

**第一代 = S0/S1/S2/S3（S4 条件、S5 后置）；「第一代优解」不是单一 d、不是单一 arm，而是一组按 loss 口径分支的候选点集——且当前只有 S0 可执行，S2/S3 全部卡在接线/授权缺口上。** G1 总 `NOT_ALIGNABLE` ⇒ 全部候选点只到 `model-conditional`；配对 replay ≠ causal；Rc 的 d=1/2/5/10 数字只作对照，**不作产品默认 d**。

---

## 2. 输入与口径（只读承接，不新增阈值）

### 2.1 R0 占位阈值（人类 R0 冻结，`RD_PREREG §三`）

| 阈值 | 占位值 | 本文件用法 |
|---|---|---|
| `ε_fp` | 0.01 | 硬门 `false_protection`（G2a/G2b 已 PASS，非本叶重判） |
| `C_min` | 0.90 | `coverage@loss` 下置信界下限（Pareto 可行域） |
| `ρ_max` | 1.0 | **额外点/窗口**上限（预算门；**不是**总点数/窗口） |
| `B_max` | 65536 | logical bytes / **window** 成本上限（口径冲突见 §5.4） |
| `R_min` / `F_min` | 0.95 / 0.95 | 恢复成功 / 事件保真 |
| `E_low` | 2 engineer-days | B 类/ C 类分界（本叶不分类，交 R5） |

### 2.2 R1 实测（live-optin，两轮；密度/成本实测，覆盖未测）

| run | sessions / windows / tool events | write | A0 `would_checkpoint` | 额外密度 | 预算档 | checkpoint_bytes 中位 | G1 总 |
|---|---|---|---:|---:|---|---:|---|
| `run-20261123T060839Z-rdb0-bd4cf2` | 12 / 29 / 195 | 72 次全被治理拒绝（成功 0） | **0 / 195** | **0.00/窗口** | 0.00 | 0 B（0 emitted） | `NOT_ALIGNABLE`（`tools_per_turn` 唯一 ALIGNED） |
| `run-20261123T065654Z-rdb0-targeted-89b34a` | 6 / 12 / 47 | 18 次成功（3/session） | **18 / 47** | **0.50/窗口**（extra 6 / 12w） | 0.50 | 28 B（11–78 B，probe-scale） | `NOT_ALIGNABLE`（core 2 项均未对齐：tools D=0.7144、checkpoint D=1.0；turn_length/write/bash 按 RC_ALIGN 显式排除） |

> **实测口径要点（关键，直接决定 Pareto 可算性）**：
> 1. **`would_checkpoint=18/47` 是"影子决策"，不是产品 emit**：A0 从不调用 `feed`/`runtime.checkpoint`（`RD_WIRING §七`）；`real_checkpoint_emitted=false`。S2 的**接线**仍是 `not_wired`。
> 2. **密度被"成功写"混杂**：run1 写 72 次全被拒（成功 0）→ 额外密度 0；run2 写 18 次全成功（18/18）→ `would_checkpoint` 18/47 tool events、1.5 点/窗口（额外 0.5）。⇒ **当前密度不是策略旋钮可控的独立量，而是治理写权限的下游函数**。这条对"选密度"的可行性是硬约束。
> 3. **窗口发布 ≠ checkpoint emitted**：run1 发布 29 窗但 emitted 0（collector 语义：窗内无成功可逆写即 `emitted=false`）⇒ S0 在 run1 实际打点 0。

### 2.3 机制前置（G2a/G2b，mechanism / artifact-only）

| 门 | n | false_protection | CP 单侧上界 | 硬门 | 判定 |
|---|---:|---:|---:|---|---|
| G2a（固定点，6 类×50） | 300 | **0/300** | **0.009936** ≤ ε_fp | crash recovery 1.00 ≥ R_min；verify 全过 | **PASS** |
| G2b（稀疏影子，5 类×60） | 300 | **0/300** | 0.009936 | `counted ⟺ persisted ∧ verified` 全表成立（仅 crash 计点 60） | **PASS** |

> 含义：**「每个额外点是不是安全点」在机制层成立（artifact-only）**——这是把额外点放上 Pareto 横轴的前置。它**不**提供生产发生率、不提供逐类 `ε_fp`（见 §5.4）。

---

## 3. 六个 arms（列名逐字采用 `_SHARED_SCHEMA §五.4`）

> **决策单位纪律**：一律可观测 **step / tool event / window 关闭事件**；**禁「回合中点」**（T2 修正；产品 0 命中 midpoint）。密度一律 per-step，无一处用中点。

| id | 名称 | 角色 | 决策单位 | 密度控制 | wiring | 预算档 | propensity | 条件 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **S0** | idle baseline（当前产品） | 基线 / floor | `window` 关闭事件（`session.idle / session.terminal`，可观测窗口边界） | 被动：窗口发布即打点，无 per-step 预算 | **wired** | 额外点/窗口 = 0 | 无（确定性） | 已接（C5/C8） | **可运行**；实测 run1 0 点/29w、run2 12 点/12w；d=1 时 model-conditional 覆盖 0.8376 < C_min |
| **S1** | 实际 emit 的固定点 | 固定点对照 | 固定点事件（若接 = 五时点） | 固定：每窗固定点，无随机额外点 | **not_wired**（五时点常量在、producer 未接 C6/C7） | 额外 = 0（固定点不计额外投机） | 无（确定性） | 不得把合约常量当已接 | **not_wired / 代码级对照**（无产品 emit） |
| **S2** | 确定性 per-step 预算 | 可实现周期替代（**不叫「每回合 1 点」**） | tool event 计数（每 k 个）/ bytes 累计（每 B） | 确定性阈值（每 k tool event 或每 B bytes 1 点） | **not_wired**（需 A0 → 真 checkpoint 接线；C3 density 非调度器） | 0 / 0.25 / 0.5 / 1.0 额外/窗口；或每 k tool event；或每 B bytes | 无（确定性） | 需 A0 真接线 | **设计候选 / 未接**；run2 A0 影子实测额外 0.50/窗口 |
| **S3** | 同密度随机 per-step 预算 | q 的同密度对照 / 因果 overlap 来源 | tool event（随机额外点） | 与 S2 **同密度**随机采样，记录 propensity | **not_wired** | 同 S2 档 | **有**（须人类 R0 允许；**现 R0 默认 = off**） | 未授权 ⇒ 不可用 | **条件候选 / 不可用**（无 propensity，**不写 causal**） |
| **S4** | 固定点 + `q>τ`，硬预算 | q 条件 arm | tool event + q 触发判定 | `q>τ` + 硬预算上限 | **not_wired**（`estimate_q` 无消费者 C1） | 硬预算上限档（占位） | 无（阈值确定性） | **q 未生产校准 ⇒ UNDECIDABLE** | **UNDECIDABLE**（不作第一代 arm） |
| **S5** | 固定点 + `π(q,budget,cost)` 混合 | 第二代 | tool event + 混合 | 混合（q × 预算 × 成本） | **not_wired** | 混合档（占位） | 依随机组分 | 后置 | **后置 / 不在第一代** |

**第一代核心 = S0 / S1 / S2 / S3**（S4 条件 / S5 后置，承 `RD_DESIGN §四`、`RD_FULL_PLAN §S6` 共识）。
**wiring 事实**：S0 wired；S1/S2/S3/S4/S5 **全 `not_wired`**（五时点未接、q 无消费者、density 非调度）⇒ **今日唯一可执行 arm = S0**。

---

## 4. 预算阶梯（0 / 0.25 / 0.5 / 1.0 额外点/窗口；每 100 tool event；bytes）与 R0 占位

> **预算 = 约束，不是目标**。下列三轴**不等价**；本叶用两轮实测 trace 把三轴做**同 trace 折算**（机器可读：`run/replay/r4_budget_ladder.csv`）。

### 4.1 轴 A：额外点 / 窗口（R0 `ρ_max = 1.0` 为上限）

| 档 | 定义 | run2（12w/47te）折算 | run1（29w/195te）折算 | run2 等效 k（tool event/点） | 可算性 |
|---|---|---|---|---|---|
| **0** | 无额外点（S0/S1） | 0 / 12w | 0 / 29w | — | 密度可算；覆盖否 |
| **0.25** | 每 4 窗 1 点 | 3 / 12w | 7 / 29w | k≈15.67 | 密度可算；覆盖否 |
| **0.5** | 每 2 窗 1 点 | **6 / 12w（A0 影子实测）** | 14 / 29w | k≈7.83 | 密度可算；覆盖否 |
| **1.0** | 每窗 1 点 | 12 / 12w | 29 / 29w | k≈3.92 | 密度可算；覆盖否 |

### 4.2 轴 B：每 k tool event 1 点（k 未冻结；人类 R0）

| k | run2 折算（额外/窗口） | run1 折算（额外/窗口） | 与档位 A 的关系（实测折算） |
|---|---|---|---|
| 每 **100** tool event | **0.0392** | **0.0672** | **远低于 0.25 档**（不是 0.25 档的等价物） |
| 每 25 tool event | 0.1567 | 0.2690 | 介于 0 与 0.25 档 |
| 每 10 tool event | 0.3917 | 0.6724 | 介于 0.25 与 1.0 档 |

> **实测结论**：「每 100 tool event 1 点」在两轮 trace 上都只值 **0.04–0.07 额外/窗口**，**不能**被当成 0.25 档的同义写法；k 必须显式冻结，否则"密度"叙述会漂移。

### 4.3 轴 C：每 B bytes 1 点（R0 `B_max = 65536` logical bytes/window 为**成本上限**）

| 轴 | run2 实测折算 | 判定 |
|---|---|---|
| 每 65536 bytes 1 点 | live 每窗写量 ≈ 42 B → **0.000641 点/窗口**（退化） | **不可计算**（probe-scale 写量） |
| 每 8192 bytes 1 点 | → 0.005127 点/窗口（退化） | 不可计算 |
| Rc 模型侧 | `mean_write_bytes ≈ 6078 B/turn` → 1 点/turn 需 B ≈ 6078 B | model-conditional 对照 |

> **实测结论**：**bytes 轴在 probe-scale 数据上退化**（写量 11–78 B，远小于 65536）；要用 bytes 轴必须以**生产规模写量**（G1）为前提。这同时暴露一个门的问题（§5.4）：`B_max` 是 **bytes/window**，Rc 成本是 **bytes/turn**，而 T1（turn ↔ window）**当前不可判定** ⇒ 成本门当前**不可裁定**。

---

## 5. 候选 Pareto 点（**实测 / model-conditional 对照 / 不可计算** 三层分列）

> 前沿定义（承 `RD_DESIGN §四` / `RD_FULL_PLAN §S6`）：在 ① `false_protection` 上限、② `coverage@loss ≥ C_min`、③ `density ≤ ρ_max` 且 `cost ≤ B_max` 的可行域内，**(coverage, cost) 平面上不被支配的点**——**不是单一 d、不是单一 arm**。
> **本叶只构造候选点，不宣布产品前沿**。机器可读：`run/replay/r4_candidate_points.csv`、`run/replay/r4_policy_inputs.json`。

### 5.1 第一层：**实测**（live-optin；只有密度/成本，**覆盖不可测**）

| 点 | arm | 额外密度 | 总点/窗口 | 成本 | coverage@loss | 标签 |
|---|---|---:|---:|---|---|---|
| `LP-run1-S0` | S0 | 0.00 | 0（0/29 emitted） | 0 B | **未测** | 实测密度；治理拒绝写 ⇒ 无可逆写 ⇒ 无 checkpoint |
| `LP-run2-S0` | S0 | 0.00 | 1.0（12/12w） | 28 B/点（中位） | **未测** | 实测密度 + probe-scale 成本 |
| `LP-run2-S2@0.50` | S2（A0 影子） | **0.50** | 1.5（18/12w） | ≈42 B/窗（壳） | **未测** | 实测密度；**shadow-only，未发真 checkpoint** |

> **为什么覆盖不可测**：R1 只采 trace、不做故障注入，run2 的 18 个影子点未物化到 shadow store 做回滚 verify（G2b 是 harness 建模，不是 live）。⇒ live 侧**没有** `coverage@loss`；不得把密度实测写成"覆盖实测"。

### 5.2 第二层：**model-conditional 对照**（Rc O-sim；单位 = **每回合**，非产品默认）

| 点 | arm 类比 | 额外/回合 | 总点/回合 | 成本 B/回合 | `C_d` d=1 / 2 / 5 / 10 | 过度保护（d=10） | 标签 |
|---|---|---:|---:|---:|---|---:|---|
| `MP-A0` | S0/S1 floor | 0.0 | 6.0 | 12476 | 0.8376 / 0.9395 / 0.9539 / 0.9558 | n/a | 对照 |
| `MP-A1` | S2@1.0 类比 | 1.0 | 7.0 | 14555 | 0.9507 / 0.9594 / 0.9613 / 0.9613 | 0.4995 | 对照；**A1「每回合 1 点」≠ S2「每 tool event 1 点」** |
| `MP-A2` | S4 类比（**模拟 q**） | 0.3578 | 6.358 | 13220 | 0.9041 / 0.9535 / 0.9601 / 0.9601 | 0.6697 | 对照；**q 模拟，S4 产品态 UNDECIDABLE，不作第一代 arm** |

**model-conditional 派生（本叶计算，可复算）**：

- **配对差（vs A0）**：A1 = +0.1131 / +0.0199 / +0.0074 / +0.0055（d=1/2/5/10）；A2 = +0.0665 / +0.0140 / +0.0062 / +0.0043。
- **每额外点成本**：A1 = **2079.35 B/点**、A2 = **2079.35 B/点**（同一 `mean_checkpoint_bytes`，故成本只随点数线性变化）。
- **每额外点边际覆盖**（诊断量，**不作门**）：A1 = 0.1131 / 0.0199 / 0.0074 / 0.0055；A2 = 0.1859 / 0.0391 / 0.0173 / 0.0120。⇒ A2 的**单位点数效率更高**，但绝对覆盖更低、过度保护更高（0.6697 vs 0.4995）——这是"密度 vs 命中"的张力，**不是** A2 可上第一代的理由（q 未生产校准）。
- **逐类（d=2）**：`storage_window` A0 0.8547 / A1 0.9060 / A2 0.8718；`event_loss` 0.9032 / 0.9226 / 0.9161 ⇒ **聚合点估计隐藏逐类排序**，故候选集必须按灾类分别评。
- **`total_loss` 全臂全 d = 0**：`A_d=C_d=0`（n=6 小样本，新注入复判）——单列 fail-closed，**不并入覆盖分子**（T8 删除）。

### 5.3 第三层：**不可计算**（显式保留，不得用空值冒充 0/PASS）

| 项 | 为何不可计算 |
|---|---|
| **S3 的任何覆盖/密度点** | R0 决策 5：S3 随机化 = **off**；无随机化 ⇒ 无 propensity / positivity / overlap ⇒ 连把 S3 放上覆盖轴都不成立。**不写 causal**。 |
| **S1（产品态）的密度/覆盖** | 五时点 producer 未接（`not_wired`）⇒ 无产品 emit；只能作**代码级对照**（固定其余、只差异固定点集合）。 |
| **任何 arm 的 live `coverage@loss`** | live 无故障注入、无真 checkpoint 可回滚 verify。 |
| **成本门 `cost ≤ B_max` 的裁定** | `B_max` = bytes/**window**；Rc 成本 = bytes/**turn**；T1（turn↔window）**当前不可判定** ⇒ 不可换算、不可裁定（不是"通过"，也不是"不通过"）。 |
| **逐类 `false_protection ≤ ε_fp`** | 整表 300 行上界 0.009936 成立，但**单类 n=50** 时 0 事件上界 = `1−0.05^(1/50) = 0.0582 > 0.01` ⇒ **逐类不可判定**（需扩样）。 |
| **真实 production coverage** | G1 总 `NOT_ALIGNABLE`（核心 `checkpoint_bytes` 不齐；`turn_length/write/bash` 结构性不可对齐）。 |

### 5.4 前沿判定（**model-conditional；候选，非实测**）

1. **每个固定 loss `d` 上，(cost, coverage) 三点单调**：A0（低成本低覆盖）→ A2（中）→ A1（高成本高覆盖）⇒ **三点形式上互不严格支配** ⇒ "前沿"是一条**递增曲线（≥3 点）**，**不是单点、不是单 arm**——直接否掉"d=10 即解"。
2. **`d ≥ 5` 时 A1/A2 覆盖差仅 0.0012，而 A2 便宜 1335 B/回合** ⇒ 实用上 A2 更优；但逐类 `storage_window` / `event_loss` 上 A1 更高 ⇒ **不能合并成单一排序**。
3. **`d = 1` 时**：**A1（0.9507，Wilson 下界 0.9336 ≥ 0.90）是唯一过 `C_min` 的点**；A0（0.8376）不过；A2（0.9041）**点估计过、Wilson 下界 0.8809 < 0.90（区间未确证）**。⇒ 若 loss 口径 = 1 回合，S2@1.0 型是唯一 model-conditional 合格点（且 A2 不稳健）。
4. **`d = 2` 起**：A0 点估计 0.9395（Wilson 下界 0.9202）已过 `C_min` ⇒ S0 单独不必被判死，但 d=1 不达标。
5. **`ρ_max` 口径纪律**：R0 `ρ_max=1.0` 是**额外点/窗口**上限 ⇒ A0（额外 0）/A1（额外 1.0）/A2（额外 0.358）**都过**；若误读为"总点数/窗口"，A0 的 6 点/回合会假性超限。**本叶按额外点口径**。

---

## 6. 配对 replay 设计（同 trace × 灾难点 × seed；S0/S1/S2/S3；**不产生 causal**）

> 机器可读设计：`run/replay/r4_paired_replay_plan.json`。**本文件只是设计，未执行**（`run/replay/` 无 replay run-scoped 目录）。

| 项 | 设计 |
|---|---|
| **配对单元** | 同一 `trace`（`run_id`）× 同一灾难点（`fault_class` + 注入 `seq`）× 同一 `seed` |
| **配对对象** | **S0 / S1 / S2 / S3**；S1 作代码级对照（固定其余，只差异"固定点集合"）；**S4/S5 不纳入第一代** |
| **配对量** | 同配对内的 **配对差**：`coverage@loss`、`density`、`cost`、`recovery_success`；**不做跨分布合并均值** |
| **灾类** | 6 类 must-protect：`crash / write_interrupt / storage_window / silent_corruption / event_loss / total_loss`；`total_loss` 单列 fail-closed（不并入覆盖分子） |
| **预算档** | 0 / 0.25 / 0.5 / 1.0 额外/窗口（按 §4 折算成 trace 内 k / B；三轴不混用） |
| **证据面** | 私有 replay（真实 CUI + 私有 workspace）；**不是** opt-in 生产分布 |
| **claim 边界（硬）** | **配对 replay ≠ causal**：配对只消除 trace/灾难/seed 方差，不产生随机化；**只有 S3 带 propensity/positivity 才可能升级 causal**，否则一律 `model-based` / `model-conditional` |
| **入口 / 墙** | `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；单案 ≤120s、整轮 ≤300s、step/stall ≤30s、RSS ≤1GB、`avail` ≥6144MB；run-scoped 唯一目录；判据须红先证 |
| **前置** | G2a/G2b PASS（**已满足**）；**A0 → 真 checkpoint 接线（未满足）**；**人类 R0 随机化授权（未满足，S3）**；`n_main` 预注册（`PENDING-PILOT`） |
| **可产出 / 禁止产出** | 可：model-conditional 配对差、候选点排序、逐类覆盖。禁：causal effect / production coverage / 产品默认 d / 最优密度 |

---

## 7. 第一代「候选前沿」结论（不是单一 d、不是单一 arm）

### 7.1 可执行候选集

| 层 | 候选 | 可执行性 | 依据 |
|---|---|---|---|
| **A. 今日可执行** | **S0**（额外 0） | 可（wired） | `RD_WIRING`（live 两轮）；但 **d=1 不过 `C_min`**，只能作 floor |
| **B. 接线后可执行** | **S2 @ 0.25 / 0.5 / 1.0**（额外/窗口） | 受阻：需 A0 → 真 checkpoint（`not_wired`） | 密度已在 live 被影子实测（0.5/窗口）；覆盖需配对 replay |
| **C. 条件可执行** | **S3**（同 S2 密度随机） | 受阻：需人类 R0 授权随机化（现 off） | 未授权 ⇒ 不可用、**causal 留空** |

### 7.2 不可执行缺口（必须显式保留，不得以空值冒充通过）

1. **接线缺口**：S1/S2/S3/S4/S5 **全 `not_wired`** ⇒ **整个 per-step 前沿当前不可执行**，仅 S0 可跑；S2 的"设计候选"此刻等于"不能跑"。
2. **覆盖测量缺口**：live 无故障注入 ⇒ 候选点的 coverage 只能来自 Rc 对照，不能称"实测 Pareto"；要实测必须跑 §6 的配对 replay。
3. **成本门缺口**：`B_max`（bytes/window）vs Rc（bytes/turn），T1 未定 ⇒ 成本门不可裁定；live 侧成本仅 probe-scale。
4. **逐类风险缺口**：单类 n=50 ⇒ `false_protection` 逐类上界 0.0582 > ε_fp，逐类不可判定（扩样才可）。
5. **因果缺口**：S3 off ⇒ 无 propensity ⇒ **causal 永久留空**（授权边界，非数据问题）。
6. **生产缺口**：G1 `NOT_ALIGNABLE` ⇒ production-conditional 不开、真实覆盖不可得。

### 7.3 第一代结论（一句话可执行）

> **候选集 = {S0（floor）} ∪ {S2@0.25/0.5/1.0（待接线）} ∪ {S3（待授权）}；按 loss 口径分支：`d=1` → 仅 S2@1.0 型 model-conditional 过 `C_min`；`d≥2` → S0 已过点估计，S2@0.25–0.5 可能以更低成本达到同覆盖（**待配对 replay 验证，当前不可计算**）。不给单一推荐 d、不给单一 arm。**

---

## 8. G1（`NOT_ALIGNABLE`）对 claim 的影响

| 影响面 | 结论 |
|---|---|
| claim 上限 | **`model-conditional`**（`production-conditional` 不开；`causal` 留空） |
| 前沿性质 | 「候选前沿」而非「实测前沿」；Rc 的 `C_d` 只作对照 |
| 数字可用性 | 可用：密度（live 实测）、成本量级（live probe-scale / Rc 模型）、`model-conditional` 覆盖对照 |
| 数字禁用 | 禁用：「真实九成」「d=10 真实覆盖 95.58%」「每回合 1 点 = S2 每 tool event 1 点」「离线 = 生产」 |
| 对第一代 | 不改变 S0/S1/S2/S3 的结构结论；只把**数值层**锁在 model-conditional；S4 仍 UNDECIDABLE、S5 后置 |

> 注：R1 run1 的 `tools_per_turn` 曾 `ALIGNED`（7.0 vs 7.0，KS D=0.0937 / p=0.9412，`g1_metrics_corrected.json`；且以 T1 成立为前提），但**单指标对齐 ≠ G1 闭合**（核心 `checkpoint_bytes` 不齐）；run2 因 targeted prompt（3–4 tools/窗）连该项也 `NOT_ALIGNABLE`（D=0.7144 / p=1.0788e-6）。**不得把任一单项 ALIGNED 写成 G1 过**。

---

## 9. R4 明确不能回答的

| # | 不能回答 | 原因 |
|---|---|---|
| 1 | **真实 production coverage** | G1 `NOT_ALIGNABLE`；无生产 turn/write/bash 轨迹；Rc 为声明分布模型 |
| 2 | **产品默认 d** | T1（turn↔window）不可判定；`n_main=PENDING-PILOT`；G1 未闭合 |
| 3 | **最优密度** | coverage 不可测；候选前沿仅 model-conditional；无随机化 ⇒ 无因果排序 |
| 4 | **causal**（哪条臂因何更优） | R0 决策 5：S3 随机化 = off；无 propensity/positivity |
| 5 | `cost ≤ B_max` 是否通过 | bytes/window vs bytes/turn 口径冲突 + T1 未定 |
| 6 | 逐类 `false_protection ≤ ε_fp` | 单类 n=50 上界 0.0582 > 0.01 |
| 7 | S4/q 是否优于 S2 | `estimate_q` 无消费者、无 horizon、未校准；Rc A2 的 q 为模拟 |
| 8 | 五时点固定点是否更优（S1） | producer 未接，无产品 emit |

---

## 10. 回挂六步（本分区回应）

| 六步（`RD_DESIGN §〇`） | 本分区回应 | 产出 |
|---|---|---|
| **第 4 步「第一代稀疏投机策略是什么」** | **主回应** | §3 arms 表 + §4 预算阶梯 + §5 候选 Pareto 点 + §6 配对 replay + §7 候选前沿 |
| 第 5 步「可用/低代价/高代价/不可用」（指标部分） | 供料（分类归 R5/L5） | §2.1 阈值、§5.4 可行域判定；**不越界分类** |
| 第 1 步「机制/数学是否成立」 | 间接供料 | §2.3 G2a/G2b mechanism PASS；§5.4 total_loss 单列 |
| 第 2 步「回滚是否真能回滚」 | 引用（不主张） | `RD_ROLLBACK` / `AUDIT_REPORT`（本次未复跑） |
| 第 3 步「理论要修什么」 | 引用（不主张） | `RD_THEORY`（T1/T6 悬空 → 影响 §5.4/§9） |
| 第 6 步「下一步怎么行动」 | 交 R6 | §7.2 缺口清单 + §9 不可答项 |

---

## 11. 残差 / 缺口（交 group lead，不越界）

1. **自算结论未经独立复算**：候选点、派生量（配对差 / 每额外点成本 / 边际覆盖 / 逐类表）由本叶计算 → **请求 group lead / GN-004 独立复跑 `run/replay/build_policy_inputs.py` 并核对**（自审不算独立验证）。
2. **候选前沿未实测**：`run/replay/` 无 replay run-scoped 目录；本文件的前沿为**候选**，不是实测。
3. **接线缺口归属**：S2/S3 的 A0→真 checkpoint 接线属 R1 未闭合部分（机制接线，非策略投资），本叶只读不改。
4. **S3 授权缺口**：随机化 off 属人类 R0 决策 5；本叶不请求、不改默认，只登记。
5. **成本门口径**：建议 group lead 明确 `B_max` 是 bytes/window 还是 bytes/turn（或等 T1 落库后换算）；本叶不擅改。
6. **逐类 ε_fp**：整表口径成立、逐类需扩样；是否要求逐类由人类 R0 定。
7. **Rc 对照的类比强度**：A0/A1/A2 与 S0/S2/S4 只是**类比**（单位 per-turn、q 模拟、A1≠每 tool event），不得写成等价。
8. **行号 / 数字口径**：R1、G2a/G2b、Rc 数字均只读引用；若上游修订，本表须随之重算（脚本可复跑）。

---

## 12. 证据索引（本域）

| 内容 | 路径 |
|---|---|
| 策略输入（结构化） | `test_reports/f38/rd_20261120/run/replay/r4_policy_inputs.json` |
| 预算阶梯（三轴折算 + R0 占位） | `test_reports/f38/rd_20261120/run/replay/r4_budget_ladder.csv` |
| 候选点（实测 / 对照 / 不可计算） | `test_reports/f38/rd_20261120/run/replay/r4_candidate_points.csv` |
| 配对 replay 设计（机器可读） | `test_reports/f38/rd_20261120/run/replay/r4_paired_replay_plan.json` |
| 策略输入计算脚本（可复算） | `test_reports/f38/rd_20261120/run/replay/build_policy_inputs.py` |
| R1 接线 / G1 / A0 影子 | `RD_WIRING.md`；`run/trace/run-20261123T060839Z-rdb0-bd4cf2/{trace.jsonl,a0_summary.json,g1_metrics_corrected.json}`；`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/{trace.jsonl,a0_summary.json,g1_metrics_corrected.json}`（`g1_metrics.json` 为历史，不以其 D/p 判读） |
| G2a/G2b | `RD_ROLLBACK.md`；`run/g2a/g2a_overall.json`；`run/g2b/g2b_overall.json`；`run/g2a/audit/AUDIT_REPORT.md` |
| R3 理论 | `RD_THEORY.md`（T1/T6 悬空） |
| Rc model-conditional 对照 | `test_reports/f38/rc_20261119/RC_OFFLINE.json`；`RC_REPORT.md §2.2–§2.6`；`RC_ALIGN.md` |
| R0 阈值 / 决策 / 口径 | `RD_PREREG.md §三`；`RD_DECISIONS.md`（决策 5：S3 off；决策 3：占位阈值） |
| 冻结列名 / claim 阶梯 | `leaves/_SHARED_SCHEMA.md §二 / §五.4 / §五.5`；`leaves/L4_arms.md §6` |
| 规划口径 | `RD_FULL_PLAN.md §S6 / §S2.3 G4`；`RD_DESIGN.md §四 / §六` |

---

## 13. 写面合规

- **写**：`RD_POLICY.md`；`run/replay/{build_policy_inputs.py, r4_policy_inputs.json, r4_budget_ladder.csv, r4_candidate_points.csv, r4_paired_replay_plan.json}`；`RD_EVIDENCE_INDEX.md`（append-only 新增 R4 行）。
- **未写**：产品代码（`modules/**`）、`public/**`、`.eureka/**`、`current-note.md`、rules、cherry、他支线、共享栈配置。
- **未执行**：未跑产品默认、未起 trace/replay、未启进程/端口、未改治理模式、未触碰共享核/桥/人类 Cherry。
- **计算脚本性质**：`build_policy_inputs.py` 是**确定性数据变换**（只读既有证据 → 结构化策略输入），**不是**通道 A/B/RT 测试执行，不产生任何产品红/绿；带代码级 deadline（30s）+ 有界循环。若 group lead 要将该计算结果作为**正式证据**归档，须经 `test_reports/_harness/test_entry_adapter.py` 复跑一次（本叶不自行声明其为通道 A 证据）。
