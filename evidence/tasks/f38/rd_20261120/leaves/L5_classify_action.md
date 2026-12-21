# L5_classify_action — R5 可用性分类 + R6 行动包 + R0 决策 + 风险止损
（对应 `_SHARED_SCHEMA.md`：S7 分类部分 / S8 行动包 / S9 R0 决策 / S10 风险止损）

> **叶角色**：Rd 规划执行叶 L5。**性质**：只读规划，不执行、不改产品代码/测试、不跑测试、不启动进程、不采 trace。
> **冻结约束**：列名逐字采用 `_SHARED_SCHEMA.md §五.6/§5.7/§5.8`；claim 阶梯不得跳级；阈值一律占位 + 「人类 R0 冻结」；不选产品默认 d。

---

## 召回记录

> 本节点 = 备锚 / 分类 / 行动包（对应 TSL 节点 4–6、G0 节点 4–6）。三项均显式点名。

| # | 纪律（点名） | 我是谁 / 节点 | 卡 / 条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|---|
| 1 | 翁法罗斯之环 M4-ringofamphoreus | L5 执行叶（父中层=主线程，代表=lelouch-a/schneizel-b），节点 = 分类/行动包（承接代表设计收束后的叶供料） | §六「共识后独立成立修复拓扑」的反向读取：本叶只产供料与行动包骨架，不替 group lead 定拓扑；§七 失败/升级：越级事项以缺口形式上交 | 本文件 §7–§10 | 本文件 |
| 2 | 石心十人 TSL = cross-branch-coordination | L5 执行叶，节点 = 协商兑现（读代表立场后供料），I-5/I-12 语境 | I-5 显式逐条（分歧进 U/未决，不夹带）；I-4 权威归位（不替代表写结论）；§十二 不替代契约/审查/价值节点 | 分类与行动包的**条件性**措辞（A/B/C/D 均标「条件性」） | 本文件 §7 表头 |
| 3 | lelouch G0-zero-mask-meta-discipline-ritual | L5 执行叶，节点 = 叶闭合 / 独立核对判断 | `references/leaf.md`（完成自身闭合、不越级宣称闭合）；自建产物→请求独立复核（GN-004/group lead 复核） | 「R5/R6 要点」压缩段 + 缺口上交 | 本文件末节 |

> 委派即召回：本叶不向下委派；若 group lead 后续派发父节点/执行叶，须按 M4 §三·补 重嵌召回块，未含 = 委派无效。

---

## 代码复核（C1–C12 相关项）

> 按要求**自行 `read` 复核**，不只引用 `_SHARED_SCHEMA §四` 表。复核结论：C1/C2/C3/C4/C5/C6/C7/C9/C10 均成立；并据此做分类判断。

| # | 声称事实 | 我读了什么（文件:行） | 是否成立 | 对分类的直接含义 |
|---|---|---|---|---|
| C1 | `estimate_q` 只有定义、无 import/调用 | `cui_calibration.py:572`（`def estimate_q`）；全模块 `grep estimate_q` **仅 1 处命中**（定义本身） | ✅ 成立 | q 是库函数非策略组件 → **S4 需机制投资（C）或不可用（D），当前 U** |
| C2 | `speculative_checkpoints` 只生成、无消费者 | `cui_contract.py:225`（`out["speculative_checkpoints"]=tuple(extra)`）；`grep` **仅此 1 处** | ✅ 成立 | 投机点无调度消费者 → 稀疏策略**未接**，任意 arm 现态属 U |
| C3 | `density` 只校验/派生/持久化，不调度 | `cui/core/policy.py:103-168`（`validate_theta_ex` 只派生 density/D/explore/risk） | ✅ 成立 | 密度不是调度参数 → 「调 density」不是 B 类可调项，改调度=机制（C） |
| C4 | `runtime.checkpoint` 显式调用、无自动策略循环 | `cui/core/runtime.py:1110-1134`（`def checkpoint(...)` 为显式方法） | ✅ 成立 | 无 per-step 预算循环 → S2/S3 需新增调度机制（C），非纯配置 |
| C5 | producer turn=checkpoint 粒度（降级语义） | `cui/producer.py:17-20`（明文声明）、`:435`（`session.idle` 定窗）、`:722-723`（`turn:<session>:<n>`） | ✅ 成立 | 「人类回合 / 回合中点」不是产品决策/损失单位 → **中点构造= D（不可实现）** |
| C6 | 五时点=Geass始/末、Homura始/末、GN004始，无人类回合 | `cui_contract.py:36-42`（`FIVE_TIMEPOINTS`） | ✅ 成立 | S1 若指「固定点」= 产品未 emit 的合约常量 → S1 not_wired |
| C7 | `record_timepoint` 只在测试调用，产品 producer 不走五时点 | `cui/compat.py:246-259`（定义）；`grep record_timepoint` 命中 `test_wp2_*` 测试 + `track_a/runtime.py`（另一实现），**产品 producer 无调用** | ✅ 成立 | 五时点接线 = 生产者 hook 改动 → **C（机制）/ 现态 U** |
| C9 | session-leg 未接：`UnwiredSessionLegExecutor.apply` 返回 `partial` | `cui/session_leg.py:37-72`（`status=partial`，诚实默认） | ✅ 成立 | messages/parts 纳入 = 高代价机制（C）；artifact-only 是唯一现态可用面 |
| C10 | rollback 单次/过期/绑定 root+path set，`expected_post_image` 守卫，`public/` 恒保护 | `cui/core/rollback.py:1-6,21-23,74-90`（`ALWAYS_PROTECTED_PREFIXES=("public/",)`） | ✅ 成立 | 回滚引擎存在（机制候选），但其**真实性 = G2a 一票否决，未验 → U** |
| C11/C12 | E2E=真实 CUI+合成 real replay，G1 结构性不匹配；A1 中点/A2 q 触发为模拟构造 | `RC_REPORT.md §2.6 / §四`、`producer.py:17-19`（转引，不重复复核代码） | ✅ 成立（文档级） | Rc 的 d=5/10/1 只能 model-conditional，**不得作产品默认** |

> **据以分类的核心事实**：C1（q 未接线）、C2/C3/C4（无调度消费者/无密度调度/无策略循环）、C5/C6/C7（无人类回合、五时点未接）、C9（session-leg 未接）、C10（回滚引擎存在但真实性未验）。结论：**除 S0 基线外，一切稀疏投机 arm 现态缺「产品可执行对应物」或「回滚真实性证据」→ 现态只能是 U（BLOCKED 或 当前不可判定），不能是 A/B/C/D 的既成产品结论。**

---

## §7 分类表（S7 分类部分）

> 列名逐字采用 §5.6：`类 | 判定条件 | claim_level | witness(证据引用) | threshold_ref | action_package_ref`。
> **关键前提**：Rd 未执行、G2a 未验。故下表 A/B/C/D 均为**「条件性分类」**（在该类门槛满足后才成立），**当前既成状态 = U**（见末两行）。`model-conditional` 下 A 只能叫「候选可用」，**不得写「产品可用/真实九成」**。

### 7.1 分类总表

| 类 | 判定条件 | claim_level | witness(证据引用) | threshold_ref | action_package_ref |
|---|---|---|---|---|---|
| **A 可用（条件性）** | G2a 过 + 硬门全过 + 无需机制改动 + 只限测试 scope。候选仅：S0 基线 ∪（A0 影子物化后的 S2 artifact-only，测试 scope）。**当前不成立**（G2a 未验、无产品可执行 arm） | `mechanism`（artifact-only 回滚，须 G2a 后）+ 策略效益 `model-conditional` → **只能「候选可用」** | C10（回滚引擎存在）；Rc G3 model-conditional d=10 A0/A1/A2 = 0.9558/0.9613/0.9601（**非真实覆盖**，G1 未闭合）；C8/E `session.idle` 定窗 | **人类 R0 冻结**：`ε_fp / C_min / ρ_max / B_max / R_min / F_min`（`RD_PREREG.md`，当前占位未冻结） | `PKG-A` |
| **B 低代价调优（条件性）** | G2a 过 + 硬门「差一点」+ **仅阈值/配置/feature 可调** + ≤ `E_low`。**唯一候选 = S2 的预算阈值/feature 调优（前提：A0 影子接线已存在）**；改 density 调度不算 B（C3 证 density 不调度） | `model-conditional`（Pareto 在声明 trace/policy 下） | C3/C4（density 不调度、无策略循环）→ 故 B 只能调「已有影子预算」参数，不能调调度；Rc O-sim 模型值仅对照 | **人类 R0 冻结**：`E_low`（提案 ≤2 engineer-days，待批）+ `ρ_max / B_max / C_min` | `PKG-B` |
| **C 高代价调优（条件性）** | G2a 过 + 需 **session-leg / 同步 pre-action hook / 存储·权限·跨进程契约 / 生产 agent hook**，或 > `E_low`。命中项：S1（五时点接线）、S3（随机化+propensity 管道）、S4/q（q builder+在线校准闭环）、session-leg 纳入、同步 pre-action hook（保护当前步而非仅后续步） | `mechanism`（可行性）→ 效益 `model-conditional`；**不确定性高，属投资决策包** | C1（q 未接线）、C7（五时点未接）、C9（session-leg partial）、C4（无同步 pre-action 钩子，SSE 异步） | **人类 R0 冻结**：`E_low`（C 的判别下界）+ 机制投资预算（`E_max` 另定） | `PKG-C`（含 C-1..C-5 子项） |
| **D 不可用（有界决定项）** | G2a 失败；或允许改动后硬门仍不过；或成本超预算；**或结构性证伪（无需更多证据即可判）**。当前**已决定的有界 D**：① `total_loss`（同时全损→本地点无救）；② 「人类回合中点 / 每回合 1 点」作为产品决策点（无可观测中点）；③ 若 G2a 失败→引擎不可用（Rd 结果，条件性） | D① = `mechanism`（结构性：本地 checkpoint 对同时全损不可能有效）；D② = `mechanism`（不可观测）；D③ = `mechanism`（待 G2a 确认） | D①：Rc `total_loss` n=6，d=2/d=10 均 `A_d=0 / C_d=0`；D②：C5/C6（无人类回合、无中点）；D③：C10（未验） | 结构性，不需阈值；D③ 依赖 G2a 判据（`false_protection=0 + verify 全过`） | `PKG-D`（含 D-1..D-3） |
| **U-BLOCKED**（前置未满足，**未进入被测路径**） | 前置门不满足：**`cui-panguan` 暂停**；B0 opt-in 真实 trace 授权未得；无真实 provider/H 通道；样本量未预注册 | **n/a（无 claim；不得写红/绿）** | `_SHARED_SCHEMA` 头部「当前暂停」；`RC_REPORT §四`（无真实 provider、H NOT_RUN）；`RD_DESIGN §十` | 不适用（BLOCKED 不是产品结论） | `PKG-U`（解除前置）+ `PKG-0` |
| **U-UNDECIDABLE**（观测未发生/证据不足，**当前不可判定**） | 已进入但判据不全：G2a/G2b truth 未跑；R4 Pareto 未测；q 校准/在线收敛未测；G1 对齐未闭合；正式样本 n 未定；S5 后置 | **n/a（无 claim；不得写红/绿）** | 代码：C9（G2b 影点未 verify 不计安全点）、C1（q）；文档：`RC_REPORT §2.6`（G1 未闭合）、`RD_DESIGN §十.7`（n 当前不可判定） | 待 R0 冻结后由 R4 产出 | `PKG-U` |

### 7.2 causal 列（单列，不与其他类混）

| 类 | 判定条件 | claim_level | witness | threshold_ref | action_package_ref |
|---|---|---|---|---|---|
| **causal（当前不可得）** | 只有随机化（S3）+ propensity + positivity/overlap 才允许写因果。**当前无 S3 随机化授权** → 不得写任何 causal 结论，只能 `model-based` | `causal`（**不得声称**） | `RD_DESIGN §四`（S3「产品不允许随机化则不可用」）；Rc 无 propensity 证据 | **人类 R0 冻结**：是否允许 S3 随机化 | `PKG-C`（C-5）/`PKG-U` |

### 7.3 逐 arm 分类映射（供 group lead 与 L4 对齐）

| arm | 现态分类 | 条件性目标类 | 决定要件 |
|---|---|---|---|
| **S0**（当前产品：`session.idle/terminal` 窗口点） | 已接在产品（惟「其保护力」= U 待 G2a） | 若 G2a 过 → 基线对照成立（A 仅测试 scope） | G2a 回滚真实性 |
| **S1**（只含产品实际 emit 的固定点=五时点） | **U（not_wired）** | 接线后 → **C**（生产者 hook） | C7 五时点未接 |
| **S2**（固定点 + 确定性 per-step 预算） | **U（无调度循环）** | A0 影子存在后 → **B**（调参）；需同步钩子 → **C** | C4 无策略循环；C3 density 不调度 |
| **S3**（固定点 + 随机 per-step 预算 + propensity） | **U（无随机化授权）** | → **C**（随机化+propensity 管道）；不许随机化则只能 model-based | R0「是否允许 S3 随机化」 |
| **S4**（固定点 + q 阈值） | **U（q 未接线）** | 机制投资后 → **C**；若证明不如 S2 → q 专项 **D** | C1 q 仅定义无调用 |
| **S5**（π(q,budget,cost) 混合，第二代） | **U（后置）** | Rd 外，不在第一代 | `RD_DESIGN §四` |

> **不选产品默认 d / 不承诺最优密度**：本表只给「现态 U / 条件性目标类」，D 类「每回合 1 点/中点」为**已否决的不可用构造**，不是产品默认。

---

## §8 行动包（S8）

> 字段逐字：`task | owner | dependency | write_surface | acceptance | cost | risk | fallback | evidence_refs | rd_in | rd_after`。
> owner 用**角色名**（主线程 / 执行叶 / 策略叶 / 机制叶 / 回滚叶 / 重设计叶 / GN-004），不虚构人名。`rd_in`=Rd 内是否完成；`rd_after`=是否留待 Rd 后工程。

### PKG-0（当前暂停显式化——先决，非产品结论）
| 字段 | 内容 |
|---|---|
| task | 维持 `cui-panguan` 暂停；把执行态钉为 `BLOCKED / 未进入执行`，直到人类 R0 解冻 |
| owner | 主线程 |
| dependency | 人类 R0「解除暂停」批准 |
| write_surface | 仅锚点/note（不碰产品、不碰共享口） |
| acceptance | 未获授权期间无任何执行、无 trace 采集、无测试运行 |
| cost | 0（仅登记） |
| risk | 未经授权偷偷执行 → 第一等违规 |
| fallback | 保持暂停 |
| evidence_refs | `_SHARED_SCHEMA` 头部；`RD_DESIGN §〇` |
| rd_in | 是（维持） |
| rd_after | 否 |

### PKG-A（受限 canary——条件性，G2a+硬门后才可触发）
| 字段 | 内容 |
|---|---|
| task | 准备 artifact-only、**测试 scope**的受限 canary（S0 基线 / A0 影子物化后的 S2），含范围/监控/回滚演练/停止判据；**不是产品默认、不外推** |
| owner | 执行叶（canary 叶）+ 回滚叶 |
| dependency | G2a PASS + G2b PASS + 硬门全过 + 阈值冻结 + 人类 canary 授权 |
| write_surface | `test_reports/f38/**` canary 目录 + 私有 workspace（不碰产品、不碰 `public/`） |
| acceptance | `false_protection` 观测 0 且单侧上界 ≤ `ε_fp`；scope/neighbor preservation；停止判据可触发 |
| cost | M（占位，Rd 后估） |
| risk | 被误读为产品可用/真实九成（G1 未闭合时必犯） |
| fallback | 回 R2 / 保持 U |
| evidence_refs | Rc G2（180/180 + c_f=1.0 定向）；Rc G3 model-conditional |
| rd_in | 否（需 R4/G5 后） |
| rd_after | 是 |

### PKG-B（低代价调参清单——条件性）
| 字段 | 内容 |
|---|---|
| task | A0 影子存在的前提下，调 S2 预算阈值 / feature 选择 / 成本权重；产出「参数-阈值-feature 清单 + 复跑计划 + 回退」。**禁止**把「调 density」当调参（C3） |
| owner | 执行叶（策略叶） |
| dependency | A0 影子接线 + G2a PASS + `E_low`/`ρ_max`/`B_max`/`C_min` 冻结 |
| write_surface | producer A0 影子日志（私有）；policy 配置（off-by-default） |
| acceptance | 得到 Pareto 点且 `density ≤ ρ_max`、`cost ≤ B_max`、`coverage` 下界 ≥ `C_min`；**无机制改动** |
| cost | ≤ `E_low`（占位 2 engineer-days，人类 R0 批准） |
| risk | 阈值事后调 / 把 model-conditional 当产品 |
| fallback | 还原配置、保留影子 |
| evidence_refs | C3/C4（density 不调度、无循环）；Rc O-sim 仅对照 |
| rd_in | 条件（R1+R4 内可试） |
| rd_after | 是 |

### PKG-C（机制投资包——高代价，需 go/no-go；子项独立决策）
| 字段 | 内容 |
|---|---|
| task | 机制投资清单（每条独立 go/no-go）：**C-1** 五时点接生产者 hook；**C-2** 同步 pre-action hook（保护当前步，非仅后续步；SSE 异步下需证明时序）；**C-3** session-leg 接入（messages/parts，经 F28 能力面）；**C-4** q builder + 在线校准闭环 + 标签成熟；**C-5** S3 随机化 + propensity 管道（因果/overlap） |
| owner | 机制叶（C-1/C-2/C-3）、策略叶（C-4/C-5）+ GN-004 复核 |
| dependency | G2a PASS；C-1/C-3 依赖人类 session-leg 范围决策；C-4 依赖 B0 标签；C-5 依赖随机化授权 |
| write_surface | producer / `cui/core` / `cui/session_leg` 适配面（**Rd 内只读设计，不落实现**） |
| acceptance | 每子项给出「改动面 + 成本 + 预计目标类 + 回退」；C-2 须证明「protect current step」时序成立，否则不批 |
| cost | > `E_low`（L 级；`E_max` 人类 R0 另定） |
| risk | 架构变更不可逆 / 把 post_exec 当 pre-action（C4/SSE 异步） |
| fallback | 逐子项独立回退；未批不执行 |
| evidence_refs | C1/C4/C7/C9；`RD_DESIGN §十.4/§十.5` |
| rd_in | 否（投资决策，Rd 后） |
| rd_after | 是 |

### PKG-D（停 / 重设计——有界决定项）
| 字段 | 内容 |
|---|---|
| task | **D-1** `total_loss`：停止「加密/加密度能扛同时全损」的期待，重设计=异地/外部持久化（超出稀疏 checkpoint 范围）；**D-2** 退役「人类回合中点 / 每回合 1 点」作为产品决策点，改用 per-step 预算；**D-3** 若 G2a 失败 → 停策略探针，报「回滚引擎不可用/需修」 |
| owner | 主线程 / 重设计叶 |
| dependency | D-1/D-2 设计裁决（Rd 内可定）；D-3 待 G2a 结果 |
| write_surface | 文档/锚点（重设计提案） |
| acceptance | D-1：明确「密度不是 total_loss 的解」并给出边界；D-2：产品决策点改 per-step；D-3：G2a 失败即触发 |
| cost | S（设计）/ 视重设计规模 |
| risk | 把 D 的有界性误读为整体系统全红 |
| fallback | 保留 S0 基线，不引入稀疏投机 |
| evidence_refs | Rc `total_loss` n=6 A_d/C_d=0；C5/C6；C10 |
| rd_in | 是（D-1/D-2 设计；D-3 条件） |
| rd_after | 视 D-3 |

### PKG-U（补证据包——**当前主包**）
| 字段 | 内容 |
|---|---|
| task | 跑通 R1（A0/B0 spec+trace）、R2（G2a/G2b truth table）、R3（理论表）、R4（S0–S3 配对 replay Pareto）；取 opt-in 真实 trace 与 G1；预注册正式样本 n；产出每条证据按四值如实（`PASS/FAIL/UNDECIDABLE/BLOCKED`） |
| owner | A0/B0 叶、回滚叶、理论叶、策略叶（group lead 整合） |
| dependency | 人类 R0 解除暂停 + trace 授权 + 阈值冻结 + 样本量预注册 |
| write_surface | 私有 trace / replay / shadow 目录（不碰产品、不碰 `public/`、不碰共享口） |
| acceptance | 每 gate 产出可判定的四值 + 证据；缺证据写 `UNDECIDABLE`，不伪造 |
| cost | 规划估算（非承诺）：R1 M/L、R2 M、R3 S/M、R4 L、R5/R6 S/M（`RD_DESIGN §六`/schneizel 估算） |
| risk | 用合成替代分类证据；把 BLOCKED/UNDECIDABLE 写成红/绿 |
| fallback | 半 Rd（R0+G2a+R3+R6），第 4/5 步延后 |
| evidence_refs | `RD_DESIGN §二/§三/§十一`；Rc 四腿 |
| rd_in | 是（这就是 Rd 本体） |
| rd_after | 否 |

---

## §9 R0 人类决策清单（S9）

> 列名逐字：`决策项 | 选项(2-4) | 影响 | 需要的批准方 | 缺省(=BLOCKED/暂停)`。**每项未批即缺省 BLOCKED。**

| 决策项 | 选项(2-4) | 影响 | 需要的批准方 | 缺省(=BLOCKED/暂停) |
|---|---|---|---|---|
| **1. 解除暂停 / 授权 Rd** | (a) 全解冻（R1/R2/R4 全开）(b) 仅半 Rd（R0+G2a+R3+R6）(c) 维持暂停 | 决定能否进入任何执行；半 Rd 可先排除「引擎不能回滚」致命项 | 人类（产品 owner） | **BLOCKED（维持 `cui-panguan` 暂停）** |
| **2. trace 授权（B0）** | (a) opt-in 真实 trace（主证据）(b) 仅私有 replay（feasibility，不外推）(c) 暂不采（合成**不得**作分类证据） | 决定能否得 `production-conditional`；无真实 trace 则 G1 恒不闭合、只能 model-conditional | 人类 + 隐私/合规 owner | **BLOCKED（无 trace 授权即不出 G1）** |
| **3. 阈值冻结（R0）** | (a) 按提案冻结 `ε_fp/C_min/ρ_max/B_max/R_min/F_min/E_low` (b) 部分冻结（先 ε_fp+C_min）(c) 暂不冻结 | 阈值未冻结 → **无法分类**（agent 只提案不自定）；此为分类前置 | 人类（产品 owner） | **BLOCKED（阈值未冻结不得分类）** |
| **4. session-leg 范围** | (a) 第一轮仅 artifact-only（推荐）(b) 第一轮纳入 messages/parts（高代价 C-3）(c) 暂不定 | 纳入 session-leg = 高代价机制、将目标类推向 C；artifact-only 是现态唯一可验面（C9 partial） | 人类 + F28 能力面 owner | **BLOCKED（default = artifact-only 待批）** |
| **5. 是否允许 S3 随机化** | (a) 允许随机额外点 + 记录 propensity（可得因果/overlap）(b) 不允许（只能 model-based） | 只影响能否写 `causal`；不允许则 S3 关闭、不得声称因果 | 人类（产品 owner） | **BLOCKED（未批 → S3 关闭，causal 不可得）** |
| **6. G2a 与 R1 并行** | (a) 并行（推荐，G2a 失败即停策略）(b) 串行（G2a 后 R1） | 并行省时；串行便于归因但慢。若串行须说明「引擎未验时如何归因策略失败」 | 人类（技术裁决） | **BLOCKED（默认推荐并行待批；不批须给归因方案）** |
| **7. 正式样本量** | (a) 由阈值/功效/灾类/聚类反推后 R0 预注册 (b) 先 pilot 再定 n (c) 采用提案示例（仅算术示范，非承诺） | n 直接决定分类置信；不得搬 29/29 或 200/臂 | 人类（产品 owner + 统计） | **BLOCKED（n 未预注册 = UNDECIDABLE，不得分类）** |

> 另有隐含决策（并入 PKG-C）：机制投资预算 `E_max`、同步 pre-action hook 是否立项——属 C 类投资，人类按 go/no-go 批。

---

## §10 风险 / 止损（S10）

> 每条：`触发条件 → 止损动作`。**不得把 BLOCKED/UNDECIDABLE 写成红/绿。**

| 风险 | 触发条件 | 止损动作 |
|---|---|---|
| **授权 / 隐私** | 无 opt-in trace 授权却启动采集；触及用户工作区/parts | 立即停手 → `BLOCKED`；只在私有目录，`public/` 恒保护（C10） |
| **资源 / 时间墙** | 单轮 >5min；avail < 6144MB；RSS >1GB（重载例外另批）；无代码级 deadline | 停手、不叠加负载、上报；一切正式执行经 `test_entry_adapter.py`（含代码级墙） |
| **假保护（false protection）** | 声称 complete/verify 通过但 verify 失败；影点未 persist/verify 却计安全点（C9/G2b） | 硬失败 `false_protection=true`；全表须 0；不得据此判 A/B |
| **合成替代分类证据** | 用合成 E / 模拟 C_d 充当「产品可用/真实九成」 | 合成只作功效/边界/灾类辅助；分类证据须真实/opt-in trace，否则 `U` |
| **post_exec 当 pre-action** | 把 `post_exec`（SSE 异步）说成能保护当前步；`pre_exec` 也未必=pre-action | 明确「post_exec 只保护后续 step」；需保护当前步 → 必须同步 pre-action hook（C-2，须证明时序） |
| **阈值事后调** | 先看结果再改 `ε_fp/C_min/...` 或密度以「凑绿」 | 阈值 R0 预注册；事后改动 = 该 PREREG `BLOCKED`；改动须新 episode |
| **当前暂停被绕过** | 暂停期偷跑测试/trace/进程 | 立即停；`PKG-0`；按第一等违规登记并上报 |
| **claim 跳级** | 把 `model-conditional` 候选可用写成「产品可用/真实九成」 | 强制降回 `model-conditional`；GN-004 复核 claim_level |
| **越界闭合** | 本叶/子叶宣称产品默认/最优密度/total_loss 已解 | 不选产品默认 d；total_loss 为有界 D；越级事项以缺口交 group lead |

---

## 回挂六步（本分区回应第 5、6 步）

- **回应第 5 步（可用 / 低代价 / 高代价 / 不可用）**：§7 给出 A/B/C/D/U 分类表 + `claim_level` + `witness` + `threshold_ref` + `action_package_ref`；明确**当前既成 = U**（G2a 未验、无产品可执行 arm），A/B/C 为条件性，D 给有界决定项（total_loss / 中点 / 条件性 G2a 失败）。**不含**对产品默认或最优密度的裁决。
- **回应第 6 步（下一步工程怎么行动）**：§8 给出 A/B/C/D/U + PKG-0 六类行动包（含 owner/依赖/写面/验收/成本/风险/回退/Rd内后），主包 = `PKG-U`（补证据），并回挂 §9 R0 七个决策项与 §10 止损。

---

## 残差 / 缺口（不越界，交 group lead 整合）

1. **阈值全为占位**：`ε_fp/C_min/ρ_max/B_max/R_min/F_min/E_low/E_max` 未经人类 R0 冻结 → §7 一切「条件性分类」都无法转正式结论。
2. **样本 n 当前不可判定**：依赖阈值/功效/灾类/聚类反推（`RD_DESIGN §十.7`），本叶不擅定。
3. **S4/q 的 C vs D 未决**：q 未接线（C1），其「投资后是否优于 S2」需 R4 实测 → 现态 U，目标类为「C（或专项 D）」二选一，**不得本叶裁定**。
4. **C-2 同步 pre-action hook 时序**：SSE 异步下能否真正保护当前步，需专门时序证明（C4/`producer` 语义），本叶只登记为高风险机制项。
5. **L4 指标叶未出**：`action_package_ref`/`threshold_ref` 名称已按 `RD_DESIGN §五` 冻结，若 L4 采用不同指标 ID，由 group lead 去重对齐（不越界改本叶立场）。
6. **与 L2/L3 的接口**：G2a/G2b 的 `false_protection`/`coverage@loss` 真值以 L2 truth table 为准；本叶只引用判据名，不预判结果。
7. **五类判定一句话**（供 group lead 直接用）见末节。

---

## 证据索引（本域）

| 内容 | 路径 / 行 |
|---|---|
| 共享 schema（分类/行动/R0 字段冻结） | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md` §五.6/§5.7/§5.8 |
| Rd 设计（四类/结果→行动/未决/人类决定） | `test_reports/f38/rd_20261120/RD_DESIGN.md` §五/§七/§十/§十二 |
| 代表设计（结构/工程立场） | `RD_DESIGN_lelouch-a.md`、`RD_DESIGN_schneizel-b.md`、`RD_DESIGN_M4.md` |
| Rc 证据（能力/限制/数字） | `test_reports/f38/rc_20261119/RC_REPORT.md` §三/§四/§2.4/§2.6 |
| 实际接线重开（W6 下一轮 P0） | `test_reports/f38/rc_20261119/DISCUSSION_M4_R2.md` §三 W6/§二 |
| C1 q 未接线 | `modules/模块14_崔判官系统/cui_calibration.py:572`（grep 唯一命中） |
| C2 投机点无消费者 | `modules/模块14_崔判官系统/cui_contract.py:225`（grep 唯一命中） |
| C3 density 不调度 | `modules/模块14_崔判官系统/cui/core/policy.py:103-168` |
| C4 无策略循环 | `modules/模块14_崔判官系统/cui/core/runtime.py:1110-1134` |
| C5 turn=checkpoint 粒度 | `modules/模块14_崔判官系统/cui/producer.py:17-20,435,722-723` |
| C6 五时点无人类回合 | `modules/模块14_崔判官系统/cui_contract.py:36-42` |
| C7 record_timepoint 仅测试 | `modules/模块14_崔判官系统/cui/compat.py:246-259`；grep 命中 `test_wp2_*` |
| C9 session-leg partial | `modules/模块14_崔判官系统/cui/session_leg.py:37-72` |
| C10 回滚引擎 + public/ 恒保护 | `modules/模块14_崔判官系统/cui/core/rollback.py:1-6,21-23,74-90` |

---

## R5/R6 要点（给 group lead 的压缩段）

- **R5 一句话**：**当前既成分类 = U**（`cui-panguan` 暂停 → U-BLOCKED；G2a 未验 + 无产品可执行 sparse arm → U-UNDECIDABLE）；A/B/C 仅「条件性」存在（A=测试 scope 候选可用、B=S2 调参、C=五时点/q/session-leg/随机化机制投资）；**D 有界决定项 = total_loss（密度无解）+ 回合中点构造（不可观测）+ 条件性 G2a 失败（引擎不可用）**。claim 一律 `mechanism`/`model-conditional`，**causal 当前不可得**（无随机化授权），**不选产品默认 d、不承诺最优密度、不把 model-conditional 写产品可用**。
- **R6 一句话**：主行动 = `PKG-U`（补证据：R1 trace + R2 G2a/G2b + R3 理论 + R4 Pareto），辅以 `PKG-C` 机制投资清单（C-1..C-5 独立 go/no-go）、`PKG-D` 有界止损、`PKG-B` 低代价调参（A0 存在后）、`PKG-A` 受限 canary（G2a+硬门后）；`PKG-0` 维持暂停。
- **一句话建议**：**Rd 最可能落 `U`（当前不可判定 / BLOCKED），最小成本的真结论要先把 G2a 回滚真实性证掉；人类 R0 最小必须批 = ①解除暂停（建议半 Rd）②阈值冻结（至少 ε_fp + C_min）③trace 授权（opt-in 或明确只做私有 replay）**；其余（session-leg 范围 / S3 随机化 / G2a 与 R1 并行 / 样本 n）可随后逐项批，未批即 BLOCKED。
