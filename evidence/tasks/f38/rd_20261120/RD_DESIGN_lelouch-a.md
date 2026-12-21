# RD_DESIGN_lelouch-a — Rd 刺探轮设计（结构 / 理论 / 认识论）

> **Episode**：M4-RD-20261120｜**代表**：lelouch-a（权威支线代表，结构/理论/认识论）
> **性质**：设计讨论；**不执行、不改代码/测试/证据、不跑测试、不碰共享端口、不越级闭合。**
> **输入（已读）**：`RD_DESIGN_M4.md`；`DISCUSSION_M4_R2.md`；`DISCUSSION_R2_lelouch-a.md`；`DISCUSSION_R2_schneizel-b.md`；`RC_REPORT.md` / `RC_ALIGN.md`；代码事实 `cui/producer.py`、`cui/core/runtime.py:1110–1200`、`cui_contract.py:30–45/180–235`、`cui/core/policy.py`、`cui_calibration.py:572–635`、`cui/session_leg.py`。
> **谈判状态**：本节点**未读到** `RD_DESIGN_schneizel-b.md`（当前不存在）。以下只代表 lelouch-a，不代对方表态；"与对方最可能的分歧"是我的**预判**，以他正式 RD 文件为准。

**一句话结论（先行）**：Rd 不应是"又一次 Rc"——它的主交付物不是 `C_d` 曲线，而是**可用性分类 + 工程行动包**。Rd 的第一 falsifier 是 **G2a 固定点/回滚引擎在真实产品路径上真的能回滚（artifact-only）**；第二半是 **稀疏策略影子探针**。没有 G2a，策略探针无意义；没有 B0，策略探针不能外推；没有 R0 冻结的阈值，分类会退化成事后叙事。Rd 明确**不选产品默认 d、不承诺最优密度、不做全量推广、不用合成数据替代分类证据**。

---

## 〇、三项纪律召回记录（节点 R1–R3）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R1 | 备锚 / 读议程 | 我是 lelouch-a；执行 §三 七项授权 + §四 节点 1（检测）；单写面 = 本文件 | 角色 = 对方支线（卡 4）；**I-1 锚点先行**、**I-5 逐条**、**I-6 不静默** | 角色 = 中层（权威代表）；读 `references/middle-layer.md`；只读 + 单写面 | 议程基线 / 本文件 §〇 |
| R2 | 设计 / 理论审计 | 我是 lelouch-a；执行 §四 节点 4（协商设计）；逐条 D1–D10，不代对方 | 卡 4：逐条设计；对未达项单列 | middle-layer「冻结口径 / 整合」；本节点 = 六步映射 + D1–D10 | 本文件 §一–§三 |
| R3 | 自检 / 收口 | 我是 lelouch-a；执行 §四 节点 5–6（核对 / 交回）；不越级闭合 | **I-5 沉默 ≠ 同意**；未决单列 | middle-layer「残差 / 三值状态」；本节点 = 自检 + 决策表 | 本文件 §四–§七 |

> 收口召回到文末重报；未点名 = 未执行。

---

## 一、对六步图景的映射（Rd 回答什么 / 不回答什么）

| 人类六步 | Rd 回答什么 | 阶段 / 产物 | 允许的 claim level | 明确不回答 |
|---|---|---|---|---|
| **1. 机制与数学** | 设计是否自洽；数学在什么假设下成立；哪些假设必须由实验检验 | R0 + R3；`RD_PREREG` / `RD_THEORY` | 机制级 + model-conditional | 不回答"真实覆盖"；不把 spec 当产品事实 |
| **2. 骨架与回滚** | **固定点/回滚引擎在真实产品路径上能否恢复 artifact 状态**；稀疏影子快照能否回滚；false protection 是否为 0 | R2；`RD_ROLLBACK`（G2a/G2b） | **机制级（artifact-only）** | 不回答 session-leg / 完整 human-turn 回滚（除非另立 F28 包） |
| **3. 数学检验** | 原假设 **保留 / 修正 / 删除**：turn 映射、决策/损失单位、q horizon/标签、density 语义、因果识别、特征对齐、五时点 | R3；`RD_THEORY` | 证据表（成立 / 需修正 / 当前不可判定） | 不做"模型说"式叙事；每条须有 code/trace 锚 |
| **4. 第一代策略** | 候选 arms 的 **Pareto 前沿** + 满足硬门的**最简可行 arm**；预算阶梯；q 是否 ready | R4；`RD_POLICY` | model-conditional（private replay） | 不选产品默认 d；不承诺单一"最优密度" |
| **5. 可用性分类** | 四类判定（可用 / 低代价调优 / 高代价调优 / 不可用）+ **数值阈值** + 证据 witness | R5；`RD_CLASSIFY` | 分类 + `claim_level` 列（不得把 model-conditional 写成产品可用） | 不在无 trace/G1 时写 production-conditional |
| **6. 决策** | 结果 → 工程行动包：推进 / 调参 / 投资机制 / 停/重设计；或 `当前不可判定` + 缺什么证据 | R6；`RD_ACTION` | 人类决策输入 | 不由 agent 替人类选产品默认；不以"再研究"为空话 |

**六步映射的硬约束**
- 每一步至少一个 **实体产物** + 一个 **可复算判据**；不能回挂六步的设计直接删掉。
- 第 2 步（回滚真实性）与第 5 步（分类）是 Rd 的"脊梁"；第 4 步（策略）是"肌肉"；第 3 步（理论）是"体检"；第 1 步是"定义"；第 6 步是"出口"。
- 第 5 步的分类必须带 **claim_level 列**：`mechanism` / `model-conditional` / `production-conditional` / `causal`。**"可用"在 model-conditional 下只能叫"候选可用"，不能叫"产品可用"。**

**认识论三原则**
1. **层级不跳**：`mechanism` → `model-conditional` → `production-conditional` → `causal`；每级有门，不能拿低级的证据写高级的 claim。
2. **证据不替代**：合成/private replay 只能支持机制与模型；不能替代生产 trace 做"产品分类"；B0 拿不到就是 `BLOCKED`。
3. **主张可证伪**：每条 claim 必须有 falsifier 与 stop condition；没有 falsifier 的 claim 不进 `RD_THEORY`，也不进分类包。

---

## 二、D1–D10 逐条设计（含取舍 / 证据 / 风险）

### D1 — Rd 的目标与 claim

**设计**
- **主问题**：*"稀疏投机回滚是不是一个可用的产品机制；若是，第一代可行策略是什么、机制代价多大、下一步该修什么/是否推进？"*
- **必须回答**：六步的 2、3、4、5，并给第 6 步行动包；第 1 步作为定义/框架。
- **主交付物**：**分类 + 行动包**；`C_d`/Pareto 只是诊断，不是产品结论。
- **claim 阶梯**：
  1. `mechanism`：固定点/回滚引擎能恢复 artifact（G2a）；
  2. `model-conditional`：在声明 trace/fault/policy 下的 Pareto（G4/G5）；
  3. `production-conditional`：真实/opt-in trace + G1 + 标签成熟（B0/G3）；
  4. `causal`：只有随机化/propensity/positivity 才允许；否则只写 model-based。
- **明确不做**：不选产品默认 d；不承诺最优密度；不做全量生产推广；不把 Rc 的 d=5/d=10 当默认；不做 session-leg 完整回滚（除非另立包）；不用合成数据替代分类证据。

**取舍**：放弃"再给一张更精确的 C_d 曲线"的诱惑，换"人类能据此做一个工程决策"。
**证据**：Rc 的教训是 `C_d` 曲线在 G1 未闭合时不能外推；Rd 必须把"能不能回滚"与"策略值不值得"分开。
**风险**：分类阈值若由 agent 自定，会退化成"事后合理化"；必须人类定、R0 冻结（D7）。

**六步回挂**：1、2、3、4、5、6（主干）。

---

### D2 — 最小接线（A0 / B0）

**设计**
- **A0（影子决策点）**：在 `producer.feed` 的 `kind=="tool"` 分支后调用 `should_checkpoint(event, buffer)`；只写日志/影子快照，**不发真 checkpoint、不改产品行为**。
  - 记录：`schema_version, session_id, request_id?, window_id, event_seq, tool_call_id, tool_name, tool_phase, decision_phase, ts_start/end, write_bytes_before/after, bash_seen, out_of_band_write, dirty_path_count, dirty_bytes, last_checkpoint_seq/ts, coverage, q?, tau?, would_checkpoint, reason`。
  - **相位**：`decision_phase ∈ {pre_exec, post_exec}`；`post_exec` 只能保护后续 step；`pre_exec` 也不自动等于 pre-action（SSE 异步，checkpoint 未必在副作用前完成）。
  - **R1 不用 q**：用透明 heuristic/stub；q 是 R4。
- **B0（trace/映射/G1 schema）**：opt-in/脱敏真实 trace；`request_id ↔ session_id ↔ window_id ↔ event_seq range` 映射；watcher/out-of-band；G1 输入 schema；隐私/授权硬门。
- **依赖**：schema 先冻结；A0/B0 并行；A0 决策列 join B0 trace；`(session_id, window_id, event_seq)` 为 join key；`request_id` 可 null。
- **G2b 需要 A0 决策 + shadow materialization**：只 log 不能评估 coverage；P2/R2 必须在私有 shadow store 物化 `would_checkpoint`。

**取舍**：A0 用影子而不是真 checkpoint，牺牲"立即产品收益"，换"零产品风险 + 可复算"。
**证据**：R2 已确认产品无 scheduler、q 未接线、density 未调度；A0/B0 是最小可观测对象。
**风险**：B0 授权是长 pole；拿不到 → `BLOCKED`，不得用合成 E 替代；A0 若被写成 pre-action 保护，是 overclaim。

**六步回挂**：2、4、5。

---

### D3 — 回滚真实性验证（Rd 的脊梁）

**设计：固定点与稀疏策略分开验证，G2a → G2b 串行。**

**G2a — 固定点/回滚引擎（真实产品路径，artifact-only）**
- **范围**：产品 producer 的 `session.idle/terminal` 窗口 + `runtime.checkpoint` + undo/reverse-delta；真实 workspace；**不改代码**。
- **故障类**：崩溃（边前/边后/回合内）、写中断、storage window、silent corruption、event loss、total loss；每类分开 must-protect / partial / undecidable。
- **判据（rollback truth table）**：
  - 目标路径 `MD5_after == MD5_before`；
  - 邻域/排除面 `set(changed)==∅`；
  - `applied_paths == affected_paths`（或显式子集 + 原因）；
  - journal/receipt `status` 与 `applied` 一致；
  - **`false_protection=0`**：任何标记 `complete` 但无法恢复/邻域被改/收据不符 = 假保护，硬失败。
- **输出**：每故障类的恢复/部分/不可判定计数 + 证据；**artifact-only** 的明确声明。

**G2b — 稀疏策略影子快照（私有副本）**
- **范围**：A0 的 `would_checkpoint` 在私有 shadow store 物化（`spec:<session>:<n>`）；不碰产品 store；同一故障类/同一判据。
- **判据**：同 G2a；额外要求 **影子点未被 verify/persist 时不得计入安全点**；`partial/undecidable` 如实。
- **为什么必须 G2a→G2b**：如果固定点引擎不能回滚，稀疏策略的失败无法归因；先证引擎，再证策略。

**session-leg 的边界**
- `cui/session_leg.py` 的 `UnwiredSessionLegExecutor` 返回 `partial`；artifact checkpoint 不覆盖 messages/parts。
- **Rd 的默认 scope = artifact-only**；"完整 human-turn 回滚"需要 session-leg（F28），是**另一个机制包**，不在 Rd 默认 scope。
- 若人类要求完整 turn 回滚：Rd 必须加一个 session-leg 包，且该包的结论可能是 `当前不可判定`；不得用 artifact-only 冒充完整 turn。

**取舍**：先证"引擎能回滚"，牺牲"快速给策略数字"，换"策略数字有意义"。
**证据**：Rc 的 E2E 是 scenario-level、n=1/场景；固定点引擎有测试但未在真实产品路径做完整 truth table。
**风险**：如果 G2a 失败，Rd 的主结论就是"引擎不可用/需修"，不是"策略不好"；这正是 Rd 要早发现的。

**六步回挂**：2（核心）、3、5。

---

### D4 — 理论检验与修正（`RD_THEORY.md`）

**设计：一张"假设 → 证据 → 判定 → Rd 检验"的表；每条必须有 code/trace 锚 + falsifier。**

| # | 原假设 | 当前证据 | 判定（保留/修正/删除） | Rd 检验 |
|---|---|---|---|---|
| T1 | human turn = `session.idle/terminal` 窗口 | `producer.py:17–20` 明写不是 human turn；映射未测 | **修正/当前不可判定** | B0 测 `n_windows/request`、`n_tools/window`、跨 session 方差 |
| T2 | 决策单位 = human turn / 中点 | 产品无 `turn_mid`；无 scheduler | **删除"中点"；保留"决策/损失分离"** | A0 在 per-tool-event 记录决策；不设中点 |
| T3 | 损失单位 = human turns `d` | `d` 需 request 映射 + session-leg | **修正**：主损失 = step/time；`d` 条件性 | B0 mapping + session-leg 状态；无映射则 `loss_requests=null` |
| T4 | q = P(disaster) 无 horizon | 无定义；`estimate_q` 无产品调用 | **修正**：`q_t=P(∃ event in (t,t+H] \| F_t)` | H_step / H_window 标签；mature/censored |
| T5 | q = 已校准生产概率 | H0 是 mock 解码器；`density/d_hours` 由 `p_true` 生成（`DESIGN.md:44–46`） | **修正/当前不可判定**：q 是壳，不是生产 | 真实 feature builder + 独立时间切分校准 |
| T6 | density = 模型参数（6/7 点/回合） | `density` 只校验/持久化/展示；无调度 | **删除"产品密度"；保留 `ρ_max` 预算** | Pareto：coverage vs density/cost；density 是输出 |
| T7 | 配对 replay = causal | 无 propensity/overlap | **删除"causal"；保留 model-based 筛选** | 随机化 arm 或明确标 model-based |
| T8 | 特征对齐（G1）可跳过 | Rc G1 核心失败；E 是 real replay | **保留为硬门** | 真实 trace + G1 输入 schema |
| T9 | 五时点 = 产品固定点 | 合约/API 有；producer 不调用 | **修正**：固定点路径 vs 产品路径分开 | code/trace audit：五时点是否被产品路径 emit |
| T10 | total_loss 可由密度补 | 无安全点；构造性 0 | **删除**：scope 边界 | total_loss 单列 fail-closed；不设"恢复率≥0.90" |

**`RD_THEORY.md` 的输出格式**：每条 = 假设 / 证据 / 判定 / 对产品的影响 / 下一步检验 / 失效条件。**不得写"模型认为"而无 code/trace 锚。**

**取舍**：把"理论"从叙事变成可判定的表；牺牲篇幅，换可复算。
**证据**：Rc 的 `C_d` 误差主要来自未检验的假设（turn 映射、q、density、causal）。
**风险**：T5/T1 可能是 `当前不可判定`；Rd 必须允许这个状态，不得用"模型内"填坑。

**六步回挂**：3（核心）、1、4、5。

---

### D5 — 第一代策略候选

**设计：候选 arms + 预算阶梯 + q 最小实现 + "优解"定义。**

**Arms（全部 per-step/tool event，不用中点）**
| Arm | 策略 | 角色 |
|---|---|---|
| **S0** | 固定点 only（当前 idle/terminal；五时点若产品路径真 emit 则加，否则单列） | 基线 |
| **S1** | 固定点 + **确定性 per-step 预算**（每 k 个 tool event 或每 B bytes 一点） | 可实现的"周期"替代；不叫"每回合 1 点" |
| **S2** | 固定点 + **q 阈值** `q>τ`，预算 `ρ_max` | 条件 arm；q ready 才可解释 |
| **S3** | 固定点 + **随机点**（与 S2 同密度匹配） | q 的对照臂；识别 q 的增益 |
| **S4** | 固定点 + `π(q, budget, cost)` 混合 | 第二代；不在第一代 |

**第一代核心**：S0 / S1 / S3（不需要 q）；**S2 条件**（q 无生产校准 → `当前不可判定`）；S4 后置。
**预算阶梯**：额外点/窗口（不是"每 human turn"）0、0.25、0.5、1.0；或每 100 tool event；或 bytes/turn。**预算是约束，不是目标。**
**q 最小实现**：`estimate_q` 作壳；第一代用**简单校准模型**（少量可观测特征的 logistic/EB），固定 calibration split，**只 shadow**；不做在线更新；无校准数据 → S2 `当前不可判定`。
**"第一代可行/优解"定义**：
- 可行 = 满足硬门（D7）的**最简 arm**（优先 S0→S1→S2/S3）；
- 优解 = **Pareto 前沿**（coverage@loss vs density/cost）上的一个点，由**人类预算/损失偏好**选；不是单一 d，也不是单一 arm。
- 报告：前沿 + 拐点 + 被支配 arm + 每个点的成本；不写"最优密度 = X"。

**取舍**：第一代不追 q 的极限，先用 S0/S1/S3 把"值不值得"问出来；q 是增强，不是前提。
**证据**：Rc 的 A1 中点不可实现；A2/q 未接线；S1/S3 是唯一可实现的第一代对照。
**风险**：S3 随机化若产品不允许，q 的因果识别仍缺；则 S2 只能 diagnostic。

**六步回挂**：4（核心）、5。

---

### D6 — 实验矩阵与样本

**设计：trace 来源分层 + 灾类 + 样本 + 配对。**

| trace 来源 | 能回答 | 不能回答 | 用途 |
|---|---|---|---|
| **opt-in 真实 trace** | 生产分布、request/window 映射、G1、真实成本 | 稀有灾类需注入 | **主证据**；拿不到 → `BLOCKED` |
| **私有 replay**（真实 CUI + 私有 workspace） | 机制、回滚、策略 screen | 外部效度、真实发生率 | **G2a/G2b + policy screen** |
| **合成** | 功效/边界/极端灾类 | 产品分类 | **只作辅助**；不得替代分类 |

**灾类**：崩溃（边前/边后/回合内）、写中断、storage window、silent corruption、event loss、total loss；must-protect / partial / undecidable 分开；**total_loss 单列**（无安全点）。
**样本**：
- 两阶段：**pilot（可行性/映射/方差）→ main（分类）**；pilot 不冒充 G1。
- 样本量由**分类阈值**与 **false-protection 上界**反推，不由 200/臂 或 29/29 直接搬。
- 示例（待预注册，不是结论）：false-protection 容忍 0.05 → 0/60 的 Wilson 上界约 0.06（不够），0/100 约 0.036（够）；coverage 半宽 0.03 → n≈384（p≈0.9）。**具体 n 必须 R0 预注册**；当前 `当前不可判定`。
**配对**：同 trace × 同灾难点 × 同 seed；S0/S1/S2/S3 配对；shadow vs private replay vs canary；canary 只在 G2a/G3 通过 + 人类授权后。
**不做**：不用合成数据替代真实 trace 做分类；不把 E 的 10 场景当可靠率。

**取舍**：先 pilot 再 main，牺牲"一次跑完"，换"样本量不是拍脑袋"。
**证据**：Rc 的 G1 失败说明合成/夹具不能替代生产；E 是 n=1/场景。
**风险**：opt-in trace 可能拿不到；Rd 的正确状态是 `BLOCKED`，不是"用合成凑"。

**六步回挂**：2、4、5。

---

### D7 — 指标与可用性阈值（分类的核心）

**设计：硬门 + 诊断分离；四类阈值；谁定/何时冻结。**

**硬门（产品门，全部满足才算"可用"）**
- `false_protection = 0`（按类计数；上界 < 人类容忍）；
- `coverage@loss` 在选定预算下 ≥ `C_min`（人类定；示例 0.90，**不是 Rc C_d**）；
- `density ≤ ρ_max`；`cost ≤ B_max`（logical bytes / CAS unique / journal/reverse/fsync / latency）；
- `recovery_success ≥ R_min`；`event_fidelity ≥ F_min`；
- `G2a` 固定点 truth table 通过（否则一票否决）。

**诊断（不作产品门）**：q Brier/ECE/AUC、校准斜率、propensity/overlap、regret、trigger rate、over-protection、feature missingness。

**四类阈值（示例值，待人类 R0 裁决；不得由 agent 自行冻结）**

| 类 | 判定 | 示例阈值（占位） | 证据要求 |
|---|---|---|---|
| **A 可用** | G2a + 硬门全过；无需机制改动 | `false_protection` 上界 ≤0.05；`coverage@loss` ≥ `C_min`；density/cost ≤ 预算；recovery/event fidelity ≥ 门 | 真实/opt-in trace（或 private replay + 明确 caveat）；claim_level 列 |
| **B 不可用需调（低代价调优）** | G2a 过；硬门未过，但**参数/阈值调优**（无机制改动）在预注册预算内可达 | 调优预算 ≤ `T_max`；调优后预计过门 | 调优清单 + 复跑计划；不写"已可用" |
| **C 可调优但机制代价大** | G2a 过；硬门未过，且需要**机制改动**（scheduler/session-leg/watcher/CAS/retention） | 机制成本 > `M_max` 或周期 > `W_max`；改动后可望过门 | 投资包：改动清单/成本/风险/预期类 |
| **D 不可用** | G2a 失败（不能恢复/假保护超容忍）或硬门在允许的机制改动后仍不过，或成本超人类预算 | 任一硬门不可达；或 false_protection > 容忍 | 证伪假设清单 + 重设计/停 |
| **U 当前不可判定/BLOCKED** | 缺 trace/授权/标签/样本，无法分类 | — | 缺什么证据 + 谁能给 + 成本；不写成红/绿 |

**对六步第 5 步措辞的映射**：A = **可用**；B = **不可用需调（低代价调优）**；C = **可调优但机制代价大**；D = **不可用（停/重设计）**；U = **当前不可判定/BLOCKED**（不是第五类，是状态）。六步里的"可用但可低代价极大调优"归入 **B**：若当前硬门已过但存在低代价的显著改进空间，仍记 B，行动包给"调优（非必须）"，不另立第五类。

**谁定 / 何时冻结**：`C_min/ρ_max/B_max/R_min/F_min/`false-protection 容忍 = **人类产品 owner**；R0 写入 `RD_PREREG.md` 并冻结；变更 = 新 PREREG ID；group lead 只执行，不改阈值；GN-004 检查"阈值是否预注册、分类是否按阈值"。

**"可用"的 claim_level 列**：model-conditional 下的 A = **候选可用**；production-conditional 下的 A 才能叫"产品可用"；causal 不在分类里，单列。

**取舍**：用"硬门 + 四类"替代"单一 C_d 分数"；牺牲"一个数字"，换"可决策"。
**证据**：Rc 的 per-class 弱类（storage/event）说明 pooled 会掩盖尾部；Rd 用 false-protection 和类级证据。
**风险**：阈值若事后调整 = p-hacking；必须 R0 冻结 + 独立审查。

**六步回挂**：5（核心）、2、4、6。

---

### D8 — 门与止损

**设计：G0–G6 + 串行依赖 + 止损。**

| 门 | 判据 | 失败处置 |
|---|---|---|
| **G0 定义冻结** | 六步映射、claim、阈值、样本、stop 全冻结 | 未冻结不跑 |
| **G1 接线/影子** | A0 日志 + B0 schema 可用；join key 对齐；无 truth leakage | `BLOCKED`（授权/隐私）；不得用合成替代 |
| **G2a 固定点回滚** | truth table 通过；false_protection=0 | 失败 → 停策略探针，报"引擎不可用/需修" |
| **G2b 稀疏影子回滚** | 影子点可回滚；false_protection=0；partial/undecidable 如实 | 失败 → 策略层不可用/需修，不改引擎结论 |
| **G3 trace/特征可行性** | pilot 映射/支撑域/缺失可行；不冒充 G1 | `BLOCKED/UNDECIDABLE`；缩范围或停 |
| **G4 策略 shadow** | S0/S1/S3 可跑；S2 条件；决策可复算 | q 未 ready → S2 `当前不可判定`，S0/S1/S3 继续 |
| **G5 配对评估** | 同 trace/灾点/seed；硬门/诊断分离；无 propensity 不写 causal | 无随机化 → model-based；不写 causal |
| **G6 分类/行动包** | 四类 + claim_level + witness + 行动包 | 不足 → `U` + 缺证据清单 |

**串行依赖**：G0 → (G1 ∥ G2a) → G2b → G4 → G5 → G6；G3 与 G1 并行但 G4 前完成；G2a 不依赖 trace，可与 G1 并行；G2b 必须在 G2a 后。
**止损**：G2a 失败 → 停策略；G2b 失败 → 策略层停；G3 失败 → `BLOCKED`；G5 无 propensity → 不写 causal；G6 不足 → `U`，不硬分类。
**BLOCKED/UNDECIDABLE**：不得写成产品红/绿；不得用"再研究"代替具体缺证据项。

**取舍**：门多、慢；换"不把引擎失败误判为策略失败"。
**证据**：Rc 的 G1 未闭合却继续外推，是反例。
**风险**：G2a 与 G1 并行的资源冲突；需 group lead 冻结顺序与资源窗口。

**六步回挂**：2、3、4、5、6。

---

### D9 — 结果 → 工程行动映射

**设计：四类 + U 的行动包；机器可读；Rd 内 vs Rd 后。**

| 类 | 行动 | 行动包字段 |
|---|---|---|
| **A 可用** | 进入**受限 canary**（不是产品默认） | canary 范围/监控/回滚演练/人类签收/成功-停止判据 |
| **B 不可用需调（低代价调优）** | 调参清单 + 复跑 G4/G5 | 参数/阈值、预期效果、预算、复跑计划、回退点 |
| **C 高代价调优** | 投资决策：机制改动清单 | 改动（scheduler/session-leg/watcher/CAS/retention）、成本、风险、预期类、go/no-go |
| **D 不可用** | 停/重设计 | 证伪假设、最小重设计路径、 salvage、止损 |
| **U 不可判定** | 补证据 | 缺什么、谁能给、成本/周期、临时决定（hold/blocked） |

**行动包通用字段**：`task, owner, dependency, write_surface, acceptance, cost, risk, fallback_point, evidence_refs, rd_in/rd_after`。
**Rd 内 vs Rd 后**：Rd 内 = G0–G6 证据；Rd 后 = canary/调参/投资/重设计。**行动包必须写清哪些是 Rd 内闭合项、哪些是 Rd 后工程决策。**
**人类可做的四个决策**：推进 / 调参 / 投资机制 / 停或重设计；U 时选"补证据"并给期限。

**取舍**：把"结论"变成"可执行包"；牺牲"一句话结论"，换"人能拍板"。
**证据**：Rc 的 HANDOFF 有建议但无行动包字段/owner/回退点；Rd 补上。
**风险**：行动包若没有 owner/验收，会变成愿望清单。

**六步回挂**：6（核心）、5。

---

### D10 — 交付物、拓扑、成本

**交付物**：`RD_PREREG.md`（G0 冻结）、`RD_WIRING.md`（A0/B0）、`RD_ROLLBACK.md`（G2a/G2b）、`RD_THEORY.md`（D4 表）、`RD_POLICY.md`（S0–S3/Pareto）、`RD_CLASSIFY.md`（四类+阈值）、`RD_ACTION.md`（行动包）；另加 `RD_TRACE_SCHEMA.md` / `RD_EVIDENCE_INDEX.md`。

**角色/拓扑**
- group lead（冻结 schema/阈值/顺序）；
- A0 叶（影子决策/特征日志）；B0 叶（trace/映射/watcher/G1 schema）；
- 回滚叶（G2a/G2b）；理论叶（D4 表）；策略叶（S0–S3/Pareto）；分类/行动 lead（D7/D9）；
- GN-004 独立审查在 G0/G2a/G5/G6（不作为闭合前提，只作独立观察）。
- **串并行**：A0 ∥ B0；G2a 可与 G1 并行（不依赖 trace），G2a→G2b 串行；理论 ∥ A0/B0（D4 表在 B0 映射后定稿）；策略在 G2a + A0/B0 后；分类在策略后；行动在分类后。

**成本（估算，不是证据）**：A0 M；B0 M/L（授权是长 pole）；G2a M；G2b M；理论 S/M；策略 M；分类 S；行动 S；总体 M/L。**当前 `cui-panguan` 暂停**：Rd 执行态 = `BLOCKED / 未进入执行`，需人类显式授权；本设计不启动任何执行。

**取舍**：拓扑多叶，成本高；换"引擎/策略/理论/分类"互不污染。
**证据**：R2 的 A0/B0 依赖与 G2a/G2b 分离。
**风险**：B0 授权失败 → 整个 Rd `BLOCKED`；必须诚实，不用合成替代。

**六步回挂**：全部（交付/调度）。

---

### 特别回答 — Rd 如何避免 Rc 的"模型内自嗨"？

**Rc 的失败模式**：模型内 `C_d` 曲线 + arms 比较，没有接线、没有回滚真相、没有分类、没有行动包；结论只能 `model-conditional`，却仍被当成产品方向。

**Rd 的七条抗体**
1. **Code-first**：每条 claim 必须有 code path / trace 锚；D4 表的"证据"列不接受"模型认为"。
2. **Decision-first**：主交付是分类 + 行动包；`C_d` / Pareto 只作诊断；**一个不改变任何工程决策的结果 = 诊断，不是 Rd 输出**。
3. **Engine-first**：G2a 固定点回滚是第一 falsifier；引擎不能回滚 → 停策略，不问 trace/q。
4. **False-protection 硬门**：`complete` 必须 restore-verify；假保护 = 硬失败；影子点未 verify/persist 不计安全点。
5. **Claim-level 列**：`mechanism` / `model-conditional` / `production-conditional` / `causal`；分类必须带列；model-conditional 的 A 只能叫"候选可用"。
6. **R0 冻结阈值 + 止损**：四类阈值人类定、R0 冻结；事后调阈值 = 新 PREREG；`BLOCKED/UNDECIDABLE` 不写成红/绿。
7. **单位分离 + 独立审查**：决策单位 = step/tool event；损失单位 = step/time（`d` 条件性）；GN-004 在 G2a/G5/G6 检查阈值/分类/claim；分类不能由 agent 自评。

**Rd 结束时的"分类包"（必须齐）**
`class (A/B/C/D/U) + claim_level + witness (trace+fault+result) + confidence + next_action + cost/risk + fallback + rd_in/rd_after`。
若 `U`：`missing_evidence + provider + cost/time + interim decision`。**没有分类包的 Rd = 未闭合。**

**六步回挂**：2、5、6（元问题）。

---

## 三、推荐 Rd 阶段 / 拓扑 / 样本 / 阈值

**阶段（对议程 R0–R6 的修正）**

| 阶段 | 修正 | 门 |
|---|---|---|
| R0 定义冻结 | 六步映射 + 四类阈值 + claim_level + stop；人类定阈值 | G0 |
| R1 接线/影子 | A0 ∥ B0，schema 先冻结；A0 不用 q | G1 |
| R2 回滚真实性 | **G2a 固定点先/并行；G2b 稀疏影子后**；artifact-only 明示 | G2a/G2b |
| R3 理论检验 | 与 R1 并行做 code-anchored 表；B0 映射后定稿 | G3 |
| R4 策略刺探 | S0/S1/S3 核心；S2 条件；Pareto | G4 |
| R5 分类 | 四类 + claim_level + witness | G5 |
| R6 行动包 | 四类行动 + 字段 + Rd 内/后 | G6 |

**拓扑**：group lead 持 schema/阈值/顺序；A0/B0 并行；G2a→G2b；理论并行；策略/分类/行动串行；GN-004 按需。
**样本**：pilot → main；分类阈值驱动；示例 Wilson 仅示范，n 由 R0 预注册；`当前不可判定` 直到阈值/功效。
**阈值**：人类定、R0 冻结、GN-004 检查；不得事后调；示例 0.90/false-protection 0.05 只是占位，不是 Rc 结论。

---

## 四、与对方最可能的分歧（预判，非其表态）

1. **G2a 固定点 vs B0/G1 的优先级**：我主张 G2a（固定点回滚）是**第一 falsifier**，可与 G1 并行甚至先跑；他（工程/可行）可能主张 B0/G1 是长 pole、应先采 trace。**我的理由**：G2a 不依赖 B0；如果引擎不能回滚，策略探针无意义。**收敛条件**：G2a 与 G1 并行；G2a 失败即停策略，不问 trace。
2. **q/S2 是否第一代核心**：我主张 S0/S1/S3 是核心，S2 条件（q 无生产校准/特征 builder → `当前不可判定`）；他可能希望 q shadow 更早进入。**我的理由**：Rc 的 q 是 mock 解码器，`density/d_hours` 由 p_true 生成；没有 B0 标签，S2 不可解释。**收敛条件**：S2 可 shadow 记录，但不参与第一代分类；分类以 S0/S1/S3 为准。
3. **session-leg 的 scope**：我主张 Rd 默认 artifact-only，session-leg 是 F28 另一个包；他可能认为"真的能回滚"必须包含 messages/parts。**我的理由**：六步第 2 步的"骨架/固定点/自建替代 git"是 artifact 状态；session-leg 会改变 Rd 的机制成本。**收敛条件**：若人类要求完整 turn 回滚，Rd 加 session-leg 包并标 `当前不可判定`/高成本；否则明示 artifact-only。
4. **阈值/样本谁定**：我主张人类定、R0 冻结、agent 只提 schema；他可能同意；若分歧，按"人类端点"处理。
5. **样本量**：我主张分类阈值驱动，不搬 200/臂；他可能要大样本；收敛条件 = 预注册 CI/功效，n 由阈值反推。

---

## 五、最小可执行 Rd（如果只能做一半）

**半 Rd = G0 + G2a + D4 理论表 + D9 行动包。** 这是**最小决策级**组合，能回答六步的第 2、3、5（部分）、6：
1. **G0**：冻结六步映射、claim、四类阈值、stop（人类定）。
2. **G2a**：真实产品路径的固定点/回滚 truth table（artifact-only）；false_protection=0；故障类覆盖。
3. **D4**：code-anchored 理论表——turn 映射、决策/损失单位、density、五时点、q、causal、G1；**能判的判，不能判的标 `当前不可判定`**。
4. **D9**：行动包——若 G2a 失败 → "引擎不可用/修"；若 G2a 过 → "引擎可用，策略未证；下一步采 trace + S0/S1/S3"；若 trace 拿不到 → `BLOCKED`。

**半 Rd 的分类**：G2a 失败 = **D 不可用（引擎）**；G2a 过但策略未跑 = **U 当前不可判定**（缺 trace/policy），不是"可用"；行动包写"补 trace / 跑 S0/S1/S3 / 修引擎"。**半 Rd 不允许把"引擎可用"写成"产品可用"。**

**半 Rd 的价值**：用最小成本排除"引擎根本不能回滚"的致命情况；给人类一个真实的下一步（采 trace / 修引擎 / 停），而不是又一张模型曲线。**代价**：第 4 步（第一代策略）只给 S0/S1/S3 的 screen 或 `U`，不给 Pareto 的完整分类；但这是诚实的。

---

## 六、Rd 结束后人类能做什么工程决策（一页决策表）

| 结果类 | 证据 | 人类可做的决策 | 行动包 |
|---|---|---|---|
| **A 可用** | G2a + 硬门全过；claim_level 标明 | **推进受限 canary**（不是产品默认） | canary 范围/监控/回滚演练/签收 |
| **B 不可用需调（低代价调优）** | G2a 过；硬门差一点；调参可及 | **调参后复跑** | 参数/阈值清单 + 预算 + 回退 |
| **C 高代价调优** | G2a 过；需机制改动（scheduler/session-leg/watcher/CAS） | **投资机制 / 不投** | 改动清单/成本/风险/预期类 |
| **D 不可用** | G2a 失败，或硬门在允许改动后仍不过，或成本超预算 | **停 / 重设计** | 证伪假设 + 最小重设计 + 止损 |
| **U 当前不可判定** | 缺 trace/授权/标签/样本 | **补证据 / 暂缓** | 缺什么 + 谁能给 + 成本/期限 |

**一句话**：Rd 的成功不是"给出一个覆盖率数字"，而是**让人类能在这五选一里做一个有证据的决定**；如果只能得到 `U`，也必须说清缺什么、谁能补、多少钱/多久。

---

## 七、收口召回（R4）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R4 | 收口 / 交回 | 我是 lelouch-a；执行 §四 节点 5–6（核对 / 交回）；**不代对方表态、不越级闭合** | 卡 4：回应节已落纸；未决/分歧单列（§四）；**I-6 不静默** | middle-layer「整合 / 残差 / 三值状态」；本节点 = 收口，**不宣称闭合** | 本文件 §一–§六 |

> 本文件只代表 lelouch-a 的结构/理论/认识论立场；`RD_DESIGN_schneizel-b.md` 当前不存在，故本节点未协商其内容；§四 的分歧是**预判**，以他正式文件为准。旧 Rc 的 d/A1/A2 产品建议已撤回，本文件不把 Rc 的 d=5/d=10 当产品默认，也不用"回合中点"作决策点。Rd 执行需人类显式授权；当前 `cui-panguan` 暂停 → 执行态 `BLOCKED / 未进入执行`。