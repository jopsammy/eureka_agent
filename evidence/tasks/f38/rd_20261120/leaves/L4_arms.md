# L4_arms — 策略 arms（S6）+ 指标（S7 指标部分）

> 性质：**只读规划**叶文件。不执行、不改产品代码/测试、不跑测试、不启动进程/端口/replay。
> 格式遵循 `_SHARED_SCHEMA.md` §六（召回记录 / 代码复核 / 本分区正文〔按 §五 冻结字段〕/ 回挂六步 / 残差·缺口 / 证据索引）+ §五.4（arm 表列名）+ §五.5（指标表列名）。
> 全部阈值仅为**占位提案**，一律标「人类 R0 冻结」；本叶不自定阈值。

---

## 召回记录（我是谁 + 节点 + 三项纪律点名 + 卡/条款 + 产物 + 证据落点）

- **我是谁 / 节点 / 角色**：Rd 规划执行叶 **L4**（R4 策略 arms S0–S5 / 预算阶梯 / Pareto / 指标硬门与诊断）；节点 = §6 策略 arms + §7 指标（S6/S7 指标部分）。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：本节点按委派契约为**执行叶**（非父中层），执行「§一 触发边界（叶不主持跨线）+ §九 反模式自检（不把器械红当产品红、不把写作完成当达标）+ §三·补 召回传递（本轮不向下委派）」；本节点产物 = 本 `L4_arms.md`；证据落点 = 本文件「代码复核」节（行号）+ 末节「证据索引」。
- **② 石心十人（TSL = cross-branch-coordination）**：角色 = **对方支线（只读供料叶，无涉争面、无停手对象）**，执行卡 4「阅读锚点全文 → 追加回应节（本叶即回应节）→ 对不可让步结论明确表态」，不主张、不越权、不代写他方锚点（I-4 / I-7）；本节点产物 = 本叶供料；证据落点 = 本文件 + group lead 主 MD 引用。**无跨线涉争面 = 本节点不触发停手/协商/任务安排收束**（I-12 不适用）。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：角色按委派契约为**执行叶**；执行 leaf 段「完成自己的闭合 / 不越级宣称闭合 / 自建产物请求独立复核」；本叶为**只读规划**，不产机制代码，自建结论 = 代码复核 + arms/指标提案，**交 group lead 整合 + GN-004 按需独立审查**（自审不算独立验证）；本节点产物 = 本叶供料；证据落点 = 本文件证据索引。
- **召回口令（合并）**：我是 L4 执行叶，节点=§6/§7；召回 翁法罗斯之环（叶按 §一/§九/§三·补，产物=本叶，证据=证据索引）、TSL（卡 4 对方支线只读供料，产物=回应节，证据=本叶）、lelouch（叶角色 §leaf，产物=供料，证据=证据索引）；三项均已点名，未点名=未召回。

---

## 代码复核（C1–C12 相关项：读了什么 / 是否成立 / 证据行号）

> 全部行号为 2026-11-23 读盘复核（`modules/模块14_崔判官系统/`）。冻结锚见 `_SHARED_SCHEMA.md §四`。

| 事实 | 读了什么 | 是否成立 | 证据行号 / 复核方式 |
|---|---|---|---|
| **C1** `estimate_q` 只有定义，无 import/调用；q 是库函数不是策略组件 | `cui_calibration.py` 全文 572–635；全仓 grep `estimate_q`（*.py） | **成立** | 定义 `cui_calibration.py:572`；grep 全仓仅 1 命中（该定义本身），**零调用者/零 import**。降级路径在 `:631-634`（`degraded`→`DEGRADED_NEUTRAL_Q`）。⇒ S4「q 阈值」在当前产品**无策略消费者**。 |
| **C2** `speculative_checkpoints` 只生成，无消费者 | `cui_contract.py:197-228` validate_theta；全仓 grep | **成立** | 生成 `cui_contract.py:225`（`out["speculative_checkpoints"] = tuple(extra)`）；grep 全仓仅此 1 命中，**无读取方**。⇒ 投机点目前只被写入 theta extra，不驱动调度。 |
| **C3** `density` 只校验/派生 D/持久化，不调度 | `cui/core/policy.py` 全文；grep `density` in `cui/**` | **成立** | `policy.py:103-168` `validate_theta_ex` 仅校验/派生/夹取 `density`、`explore_budget`、`risk_gain`（clamp `:114-141`，返回 `:143-151`），**无循环/无调度**；`D_from_density`/`density_from_D` 纯换算（`:41-52`）。`api.py:37` / 各 adapter settings 仅做**持久化默认与夹取**。⇒ density 是配置量，不是触发策略。 |
| **C5** producer 的 turn = checkpoint 粒度（降级语义），非人类回合；`trigger_id=turn:<session>:<n>` | `cui/producer.py:1-50, 434-451, 722-723` | **成立** | 显式声明 `producer.py:17-20`「turn 语义 = checkpoint 粒度（降级语义）…不是内核会话回合…禁止声称用户回合」；`TURN_TRIGGER_PREFIX="turn:"` `:44`；`trigger="%s%s:%d"` `:723`；`session.idle`→`_finalize(reason="session.idle")` `:434-435`。 |

**佐证复核（supporting，非必填但引用到）**：

| 事实 | 读了什么 | 是否成立 | 证据 |
|---|---|---|---|
| **C6** 五时点 = Geass始/末、Homura始/末、GN-004始；无人类回合 | `cui_contract.py:36-43` | 成立 | `FIVE_TIMEPOINTS` `:36-42`；`MANDATORY_CHECKPOINTS_BASELINE=frozenset(FIVE_TIMEPOINTS)` `:43`。 |
| **C7** `record_timepoint` 只在测试调用；产品 producer 不走五时点 | grep `record_timepoint`（声明节已知）+ producer 无调用 | 成立（依赖 schema §四 C7，本叶未逐处重跑 grep，标注为「沿用 C7、待 L1/B0 复核」） | `cui/compat.py` 相关；producer 五时点不在 feed 路径（C5 路径只 `session.idle`/`tool`）。 |
| **C8** producer 按 `session.idle` 发布；断连→partial | `cui/producer.py:434-451, 757-764` | 成立 | `:434-435` idle 发布；`:440-451` `mark_disconnected` 强制「至少 partial」；`_coverage` `:757-764`（bash/degraded→partial，scope_breach→undecidable）。 |

> **复核结论**：C1/C2/C3/C5 全部成立；**S1 五时点未接线**（C6/C7）、**S4 q 无消费者**（C1）、**density 非调度器**（C3）三条直接决定下方 arms 的 `wiring`/`状态` 取值。

---

## 本分区正文（按 §五 冻结字段）

### §6 策略 arms（分区 S6；列名逐字采用 `_SHARED_SCHEMA.md §五.4`）

> **决策单位纪律**：全表「决策单位」一律为**可观测 step / tool event / window 关闭事件**；**禁「回合中点」**（C5：turn = checkpoint 粒度，非人类回合；产品无可观测中点）。所有 arm 密度控制一律 per-step，不用中点。

| id | 名称 | 角色 | 决策单位 | 密度控制 | wiring | 预算档 | propensity | 条件 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **S0** | idle baseline（当前产品） | 基线 | window 关闭事件（`close_reason ∈ {session.idle, session.terminal}`，可观测窗口边界；**非人类回合中点**） | 被动：窗口关闭即发布，无 per-step 预算 | **wired** | 额外点/窗口 = 0 | 无（确定性） | 已接（C5/C8） | **baseline 可运行**；model-conditional 参照 |
| **S1** | 固定点 arm（产品实际 emit 的固定点） | 固定点对照 | 固定点事件（若接=五时点）；当前产品实际 emit 的固定点集合 | 固定：每窗口固定点，无随机额外点 | **not_wired**（五时点合约常量 `cui_contract.py:36-43`，producer 未接 C6/C7） | 额外点/窗口 = 0（固定点不计额外投机） | 无（确定性） | 不得把合约常量当已接 | **not_wired / 代码级对照**（不得当真实 emit） |
| **S2** | 固定点 + 确定性 per-step 预算 | 可实现周期替代（**不叫「每回合 1 点」**） | tool event 计数（每 k 个 tool event）/ bytes 累计（每 B bytes） | 确定性阈值（每 k tool event 或每 B bytes 触发 1 点） | **not_wired**（设计候选，需 A0 影子决策点接线；producer 无密度循环 C3） | k / B 参数档（占位，人类 R0 冻结） | 无（确定性，无随机化） | 需 A0 影子接线；不叫「每回合 1 点」 | **设计候选 / 未接**（可实现周期替代） |
| **S3** | 固定点 + 随机 per-step 预算（同密度） | q 的同密度对照；**因果 overlap 来源** | tool event（含随机额外点） | 与 S2 **同密度**的随机采样，**记录 propensity** | **not_wired** | 同 S2 档（k / B） | **有**（需人类 R0 允许随机化，见 RD_DESIGN §十-5） | 产品不允许随机化 ⇒ **不可用**（R0 决策） | **条件候选 / 未接**；无 R0 授权仅可 model-based、**不写 causal** |
| **S4** | 固定点 + q 阈值 `q>τ`，硬预算 | q 条件 arm | tool event + q 触发判定 | `q>τ` 触发 + 硬预算上限 | **not_wired**（`estimate_q` 无调用者 C1） | 硬预算上限档（占位） | 无（阈值确定性） | **q 未生产校准 ⇒ UNDECIDABLE**（C1：q 是库函数不是策略组件） | **UNDECIDABLE**（q 未生产校准；需 B0 trace + 标签成熟） |
| **S5** | 固定点 + `π(q,budget,cost)` 混合 | 第二代（**不在第一代**） | tool event + 混合策略 | 混合（q × 预算 × 成本联合） | **not_wired** | 混合参数档（占位） | 取决于是否含随机化组分 | **后置**（不在第一代） | **后置 / 不在第一代** |

> **第一代核心** = S0 / S1 / S2 / S3；S4 条件；S5 后置（RD_DESIGN §四·九-4 共识）。
> **wiring 事实依据**：S0 wired（C5/C8 真实 `session.idle` 发布）；S1 `not_wired`（五时点未接 C6/C7）；S2/S3/S4/S5 `not_wired`（C1 q 无消费者、C3 density 非调度器、无 A0→真 checkpoint 接线）。

**S3 propensity 纪律（硬）**：S3 是唯一可能支撑 `causal` 的 arm；**无 propensity / positivity / overlap 记录就不写 causal**，只能写 `model-conditional`。是否允许随机化由人类 R0 裁定（RD_DESIGN §十-5）；未裁定=S3 状态保持「条件候选/不可用」。

### §6b 预算阶梯（占位；人类 R0 冻结）

> 预算 = **约束，不是目标**（RD_DESIGN §四末）。下列为提案档，**不是承诺的 n**。

| 预算轴 | 档位（占位） | 口径 | 冻结方 |
|---|---|---|---|
| 额外点 / 窗口 | `0`、`0.25`、`0.5`、`1.0` | 每发布窗口追加的投机点数（S1 固定点不计入） | 人类 R0 |
| 每 tool event | `每 100 tool event 1 点`（示例，占位） | 确定性（S2）/ 随机（S3）per-step 预算 | 人类 R0 |
| bytes / turn（窗口） | `每 B bytes 1 点`（B 占位） | 按逻辑写入量触发；bytes 口径见 trace `write.bytes_logical` | 人类 R0 |

- `0` 档 = S0/S1（无额外投机点）；`0.25 / 0.5 / 1.0` 档用于 S2/S3 的密度阶梯对照，与 `每 100 tool event` / `bytes` 轴并列考察（不同 trace 分布下选合适轴）。
- 阶梯目的是给 Pareto 提供**多密度点**，避免单点 d 早熟；**不是**选择产品默认 d 的依据（Rc 的 d=5/10/1 **只作 model-conditional 对照，不当产品默认**）。

### §6c Pareto：coverage vs density / cost 前沿

- **前沿定义**：横轴 = `density`（额外点/窗口或每 step 点）+ `cost`（logical bytes / CAS unique / journal/reverse/fsync / latency）；纵轴 = `coverage@loss`（选定损失单位下 coverage 的下置信界）。在此平面上取**Pareto 非支配集**。
- **「第一代优解」**（RD_DESIGN §四）= 在**人类冻结**的：① `false_protection` 风险上限、② 损失/RPO 目标（`coverage@loss ≥ C_min`）、③ 成本预算（`density ≤ ρ_max`、`cost ≤ B_max`）**三者同时满足的可行域内**，Pareto 前沿上**不被支配的点**。
  - **不是单一 d**（否掉 Rc 的「d=10 即解」口径）；
  - **不是单一 arm**（S0/S1/S2/S3 各自可能贡献前沿段，优解是前沿点集合代表）。
- **前沿可写边界**：当前 `model-conditional`（G1 未闭合、S2/S3 未接）⇒ 前沿只叫「**候选前沿**」，不得写成「产品可用前沿」；`causal` 结构（哪条臂因何更优）**只有 S3 有 propensity 时才允许**，否则只描述 model-based 支配关系。

### §6d 配对 replay 设计（同 trace × 同灾难点 × 同 seed）

| 项 | 设计 |
|---|---|
| 配对单元 | 同一 `trace` × 同一 `fault`（灾难点：`fault_class` + 注入位置）× 同一 `seed`；四臂 S0/S1/S2/S3 在同一配对上跑 |
| 配对对象 | **S0 / S1 / S2 / S3** 配对（S1 为代码级对照时按「仅差异 = 固定点集合」固定其余）；S4/S5 后置不纳入第一代配对 |
| 比较量 | 同配对内 `coverage@loss`、`density`、`cost`、`recovery_success` 的**配对差**（非跨分布合并均值） |
| 证据面 | 私有 replay（真实 CUI + 私有 workspace）；非 opt-in 真实分布 |
| **claim 边界（硬）** | **配对 replay ≠ causal**：配对消除的是 trace/灾难/seed 方差，**不产生随机化**；只有 S3 带 propensity/positivity 时才可能升级为 causal，否则一律 `model-conditional` |
| 灾类覆盖 | `fault_class ∈ {crash, write_interrupt, storage_window, silent_corruption, event_loss, total_loss}`（须覆盖 must-protect） |

> **Rc 数字用法**：Rc 的 `C_d`（A0 0.9558 / A1 0.9613 / A2 0.9601 @ d=10；`RC_REPORT.md §2.2`）只作 **model-conditional 对照基线**，不作产品默认、不作本臂的预期承诺；Rc 的 A1「每回合 1 点」不得直接映射为 S2「每 tool event 1 点」，口径不同。

### §6e 为何不用「回合中点」（决策点纪律）

- 产品**无可观测的「回合中点」**（C5：turn = checkpoint 窗口粒度，降级语义；`trigger_id="turn:<session>:<n>"` 仅自证「第 n 个已发布窗口」）。
- 因此 S0 用 **window 关闭事件**（`session.idle/terminal`，可观测边界）；S1 用**固定点事件**；S2/S3/S4/S5 用 **tool event / bytes / q 触发**——全部是可观测 step/event，**无一处用中点**。
- Rc 的 A1「中点」触发（`_SHARED_SCHEMA.md §四 C12`）是**模拟构造**，**不得移植为产品决策点**。

### §7 指标（分区 S7 指标部分；列名逐字采用 `_SHARED_SCHEMA.md §五.5`）

#### §7a 硬门表（产品门）

> 列名：`指标 | 定义/口径 | 阈值占位 | 阈值冻结方 | 证据源 | 一票否决?`。**全部阈值为占位提案，人类 R0 冻结**；agent 只提案不自定。

| 指标 | 定义/口径 | 阈值占位 | 阈值冻结方 | 证据源 | 一票否决? |
|---|---|---|---|---|---|
| `false_protection` | 声称 complete/verify 通过但 verify 失败即计 1；须 **观测为 0** 且**单侧置信上界 ≤ ε_fp** | 观测 0 且上界 ≤ `ε_fp`（占位，例 0.01） | 人类/产品 owner（R0） | G2a/G2b truth table `false_protection` 列 | **是**（任一假 complete=硬失败；全表必须为 0） |
| `coverage@loss` | 选定预算下 coverage 的**下置信界**；loss 单位先 step/time，`d` 条件性 | 下界 ≥ `C_min`（占位） | 人类/产品 owner（R0） | 配对 replay / O-sim（model-conditional） | **是** |
| `density ≤ ρ_max` | checkpoint 密度（额外点/窗口 或 每 step 点）不超过上限 | ≤ `ρ_max`（占位） | 人类/产品 owner（R0） | A0 影子日志 / replay | **是**（预算门） |
| `cost ≤ B_max` | logical bytes / CAS unique / journal/reverse/fsync / latency 综合成本 ≤ 上限 | ≤ `B_max`（占位） | 人类/产品 owner（R0） | trace `cost` 字段 / replay | **是**（预算门） |
| `recovery_success ≥ R_min` | 有安全点时回滚恢复成功比例 | ≥ `R_min`（占位） | 人类/产品 owner（R0） | G2a/G2b rollback `verify` | **是** |
| `event_fidelity ≥ F_min` | 事件保真（post_exec/pre_exec 归因正确、seq 完整、无假 complete）比例 | ≥ `F_min`（占位） | 人类/产品 owner（R0） | B0 trace / producer degrade 记录（C8） | **是** |
| scope/neighbor preservation | 回滚 scope 命中目标路径集（scope_match）**且**回滚面外文件不变（neighbor_unchanged） | 结构断言（目标 = 100% 命中/不变；统计口径由 R0 确认） | 人类/产品 owner（R0）确认口径 | G2a/G2b `scope`/`neighbor` 列 | **是** |
| G2a 一票否决 | G2a 固定点 truth table 通过（`false_protection=0` + `verify` 全过） | 全表通过 | 人类/产品 owner（R0） | G2a truth table（`_SHARED_SCHEMA.md §五.2`） | **是**（前置一票否决；失败即停策略探针→「引擎不可用/需修」） |

#### §7b 诊断表（**不作产品门**）

> 列名：`指标 | 定义 | 用途(不作门) | 证据源`。

| 指标 | 定义 | 用途(不作门) | 证据源 |
|---|---|---|---|
| q Brier | q 预测的二分类 Brier 分数 | 校准质量诊断（S4 前提评估） | 校准集（需 B0 标签） |
| q ECE | 期望校准误差 | 校准质量诊断 | 校准集 |
| q AUC | q 区分度 | 区分度诊断 | 校准集（Rc A2 AUC=0.720 **仅 model-conditional 对照**） |
| propensity / overlap | 随机额外点的倾向得分与重叠区间（positivity） | 因果可识别性诊断；决定 S3 能否支撑 causal | S3 replay |
| regret | 相对 oracle（事后最优 checkpoint 序列）的损失差 | 策略质量诊断 | replay |
| trigger rate | 额外点触发率 / 每 step 触发比 | 密度行为诊断 | replay（Rc A2 onset 触发率 0.675 仅对照） |
| over-protection | 不必要 checkpoint 占比（过度保护） | 成本效率诊断 | replay（Rc A1 0.499 / A2 0.670 仅 model-conditional 对照） |
| feature missingness | 策略特征缺失率 | 数据质量诊断 | trace `features` + `bash` 归因缺失（RC_REPORT §2.5 `bash_ratio=null`） |

> 诊断指标**不得**作为产品红/绿判据；`BLOCKED`/`UNDECIDABLE` 不得写成红/绿（`_SHARED_SCHEMA.md §三-7`）。

---

## 回挂六步（本分区回应六步中的哪一步/几步）

| 六步（RD_DESIGN §〇） | 本分区回应 | 本叶产出对应 |
|---|---|---|
| 第 4 步「第一代稀疏投机策略是什么」 | **主回应** | §6 arms S0–S5 表 + 预算阶梯 + Pareto「第一代优解」+ 配对 replay 设计；结论 = 候选前沿（model-conditional），**不选产品默认 d** |
| 第 5 步「可用/低代价调优/高代价调优/不可用」（指标部分） | **部分回应**（指标门，分类由 L5） | §7 硬门表 + 诊断表；硬门 → 供 L5 做 A/B/C/D/U 分类依据 |
| 第 1 步「机制/数学是否成立」 | 间接供料 | 代码复核 C1/C2/C3/C5 佐证「q/density 当前非策略组件」 |
| 第 2 步「回滚是否真能回滚」 | 引用（不主张） | 硬门 `false_protection`/`recovery_success`/G2a 一票否决 依赖 L2 回滚 truth table |
| 第 6 步「下一步怎么行动」 | 交 R6 | 本叶不产行动包，只供阈值/指标口径 |

---

## 残差/缺口（不越界，交 group lead 整合）

1. **wiring 缺口**：S1 `not_wired`（五时点 C6/C7 未接）、S2/S3/S4/S5 `not_wired`（无 A0→真 checkpoint 接线；C1 q 无消费者、C3 density 非调度器）。**本叶只读，不接线**；接线属 R1（A0 影子决策点）。
2. **S3 随机化未决**：需人类 R0 裁定是否允许随机额外点（RD_DESIGN §十-5）；未裁定 ⇒ S3 状态「条件候选/不可用」，**不得写 causal**。
3. **S4 q 未生产校准** ⇒ `UNDECIDABLE`：q 校准需 B0 opt-in 真实 trace + 标签成熟（C1：`estimate_q` 无调用者）；本叶不能给 q 阈值结论。
4. **S5 后置**：`π(q,budget,cost)` 混合不在第一代，留第二代。
5. **阈值全部占位**：`ε_fp / C_min / ρ_max / B_max / R_min / F_min`（以及预算阶梯 k/B）均待**人类 R0 冻结**；本叶无自定权。
6. **Rc 数字仅对照**：`RC_REPORT.md §2.2-§2.4` 的 `C_d`、密度/成本/过度保护均是 **model-conditional**（G1 未闭合），**已作对照引用，不作产品默认**。
7. **配对 replay ≠ causal**：已写入 §6d；无 propensity 一律只写 model-based。
8. **n 未定**：样本量由 R0 预注册反推（RD_DESIGN §六），本叶不承诺具体 n。
9. **C7 佐证标注**：`record_timepoint` 仅测试调用一项沿用 schema §四 C7，本叶未逐处重跑 grep，交 L1/B0 最终复核。

---

## 末节：给 group lead 的「R4 要点」压缩段

> **R4 一句话**：第一代 = **S0/S1/S2/S3**，全部 per-step（无回合中点）；S1 及 S2/S3/S4/S5 均 `wiring=not_wired`（五时点未接、q 无消费者 C1、density 非调度器 C3），S0 wired（C5/C8）。**「第一代优解」= 人类冻结 false_protection 上限+损失目标+成本预算内、Pareto 前沿上不被支配的点**——不是单一 d、不是单一 arm；**不选产品默认 d**。预算阶梯（0/0.25/0.5/1.0 额外点/窗口 或 每 100 tool event 或 bytes）只作多密度对照，**预算是约束不是目标**。配对 replay = 同 trace×同灾难点×同 seed 的 S0/S1/S2/S3 配对，**≠ causal**；**仅 S3 带 propensity 才可能 causal，否则 model-based**。硬门 8 项（false_protection 观测 0+上界≤ε_fp / coverage@loss≥C_min / density≤ρ_max / cost≤B_max / recovery_success≥R_min / event_fidelity≥F_min / scope-neighbor / G2a 一票否决）阈值**全占位、人类 R0 冻结**；q/propensity/regret/trigger-rate/over-protection/missingness 仅诊断不作门。**Rc 数字（d=10 C_d≈0.96、A1 每回合 1 点等）仅 model-conditional 对照，非产品默认**。

---

## 证据索引（本域）

| 内容 | 路径 / 行号 |
|---|---|
| 组级冻结 schema（列名/claim/硬禁令） | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md` §二、§三、§五.4、§五.5 |
| Rd 设计（arms/指标/样本/配对/未决） | `test_reports/f38/rd_20261120/RD_DESIGN.md` §四、§五、§六、§九-4、§十-5 |
| Rc model-conditional 对照（C_d/密度/成本/共同失效） | `test_reports/f38/rc_20261119/RC_REPORT.md` §2.2、§2.3、§2.4、§2.6、§三 |
| C1 `estimate_q` 定义/降级 | `modules/模块14_崔判官系统/cui_calibration.py:572-635`（grep 全仓仅 1 命中） |
| C2 `speculative_checkpoints` 生成无消费者 | `modules/模块14_崔判官系统/cui_contract.py:225` |
| C3 density 只校验/派生/持久化 | `modules/模块14_崔判官系统/cui/core/policy.py:103-168`；`api.py:37`；adapters settings |
| C5 turn=checkpoint 粒度 + trigger 前缀 | `modules/模块14_崔判官系统/cui/producer.py:17-20,44,434-435,722-723` |
| C6 五时点常量 | `modules/模块14_崔判官系统/cui_contract.py:36-43` |
| C8 session.idle 发布 + 断连 partial + coverage 降级 | `modules/模块14_崔判官系统/cui/producer.py:434-451,757-764` |
