# F1_SPEC · 第一代 `ℱ₁(q)` 规格（冻结）

> **性质**：第一代稀疏投机回滚策略 `ℱ₁(q)` 的**可施工规格**，不是再讨论。凡本文件与手记冲突以手记为准；与实验报告冲突以实验报告为准并注出处。
> **权威来源**：`D:\eureka_agent\cui-panguan手写笔记.md`（人类意图：§0–§167）＋ `VISION.md §10`（已按手记更新）。
> **claim 上限**：`model-conditional`（只在声明的 v3/v4 风险族与画布 `n∈{400,1600}` 内成立，**不外推真实世界**）。本文件**不宣称**产品可用 / 九成已达成 / 保证不丢 / causal / 已闭合。
> **不再采用的旧表述**：`d` 不再是产品输入（§10.1）；目标不是"灾"而是代理信号概率（§10.1）；价值判断不进入目标函数（§10.1 / 手记 §159–§162）。

---

## §0 元信息与写面

| 项 | 值 |
|---|---|
| 任务 | W62-A（中层）· 冻结 `ℱ₁(q)` 第一代规格 |
| 写面（硬） | 仅 `execution/E12/**` |
| 不改 | 产品码 / 冻结物 / `public/**` / 其它 E 目录 / 四锚其它文件 |
| 召回 | `G0-zero-mask-meta-discipline-ritual`（已显式调用）＋ `M4-ringofamphoreus` ＋ TSL（`cross-branch-coordination`）逐字携带 |
| 产出 | 本文件 ＋ `F1_OPEN_QUESTIONS.md` |

---

## §1 符号冻结（六名不混称，承 W61 `GROUP_CONTRACT_W61 §1`）

| 符号 / 名 | 含义 | 禁止混称 |
|---|---|---|
| `ℱ₁` | 第一代**可行**策略族（`ℱ₁ ⊂ ℱ ⊂ 𝒳`），由 `q` 驱动、逐核步概率打点 | ≠ `𝒢`（上帝帕累托前沿）/ ≠ `X*`（可行最优参照） |
| `q_t` | 时刻 `t` 对"代理信号落在未来结构窗口"的概率估计 | ≠ `p`（真实灾概率，只作参照真值）/ ≠ "灾概率" |
| `p_t` | `ℱ₁(q_t)` 输出的**每核步打点概率**（概率计数器） | ≠ "已发生" / ≠ "灾概率" |
| 代理信号 | 可机械断言的"灾风险行为"事件（§2 六类），`S1..S6` | ≠ 灾本身 |
| `K` | **结构量**预测窗口（§3），不是核步数、不是数字 | 禁写"K=N 步" |
| 固定点 | 三族五时点 ＋ 人类新回合起点（§6） | 不可减（I-G7） |

> 残留六名（承 `GROUP_CONTRACT_W61 §1`，本代不混用）：`S-stride` / `S-DP(=X₁)` / `oracle` / `q̂-DP` / `S-DP_value` / `oracle_value`；"机会"≠"兑现"。

---

## §2 代理信号集（六类，逐条给操作定义）

> **定义原则**（手记 §115 / `VISION §10.1-2`）：产品**不定义灾、不定义"成功抗灾"**；定义对象只有"灾风险行为信号"。信号**承认含噪**：代理信号与真灾的偏差 = `ℱ₁` 相对 `X*` 的剩余风险，**不在本代保证范围内**。
> **统一记录形态**（与 `track_a/events.py::normalize_signal` 对齐，向后兼容）：一条代理信号 = `{signal_type∈S1..S6, kind="observed", source, source_seq, session_id, ts, payload{...}}`；`signal_id` 由 `dedup_key` 生成；`source ∈ {sse, db_replay, watcher, governance}`。**新增 `signal_type` 字段＝契约演进**（见 §11 交接，本文件不写码）。

每条给出四元组：**判定谓词 / 数据来源（字段·事件名） / 误报来源 / 是否可离线回放**。

### S1 回滚执行（人类或 agent 执行均算）

- **判定谓词**：一次**真实应用**的回滚/恢复动作被执行成功：`action ∈ {rollback, restore}` ∧ `applied == true`（dry-run 不算）。等价 receipt：`status ∈ {applied, applied_partial}`。
- **数据来源**：`cui/api.py` 的 `rollback(...)` / `restore(...)` 返回 receipt（`status` / `checkpoint_ref`）；`cui/cli.py rollback --apply`（非 `--dry-run`）；runtime journal 动作记录。事件层：`signal_type=S1`，`source=governance` 或 `runtime`。
- **误报来源**：①`--dry-run` 被误计（须排除）；②bench/red-team 脚本注入的回滚被当真实（须按 `source/consent_ref` 过滤）；③恢复到同一 root 的 no-op 回滚；④多 leaf 会话连带回滚重复计数（按 `(session_id, ts, checkpoint_ref)` 去重）。
- **可离线回放**：**是**（receipt / journal 持久化）。

### S2 校验失败 / hash 不符 / 测试挂

- **判定谓词**：任一验证动作**失败**：(a) checkpoint 回读 `verified == false`（内容 sha256 不符 / size 0）；(b) hash guard 失败（`CUI-E-205` pre-image hash mismatch / `CUI-E-203` oid_mismatch）；(c) 测试命令退出码 `≠ 0`（test fail）。
- **数据来源**：`PublishResult.verified`（producer `_publish` 中 `verifier(paths).ok`）；`cui/api.py` verify report；`CUI-E-205` / `CUI-E-203`（`cui_contract.ERROR_CODES`）；测试运行器 `exit_code≠0`（经 tool result / executor 侧）。
- **误报来源**：①红先证/红队**故意**造的 RED 失败被当灾信号（须按 `source` 排除标定失败）；②编码/大小写/换行差异导致 hash 假不符；③flaky test（偶发）；④fail-closed 正确拒绝被误当"异常"——它本身就是真实信号，但须与注入失败区分。
- **可离线回放**：**是**（verify report / journal；测试退出码在 tool result）。

### S3 工具报错 / 异常栈

- **判定谓词**：工具调用以错误结束：`tool_status == "error"` ∨ tool result `ok == false` ∨ `error_code` 存在 ∨ payload 含异常栈（traceback）字段。
- **数据来源**：producer 降级标记 `tool_error:<tool>`（`_register_after_error`）；`normalize_event` 的 `status=="error"`（prokaryon `tool.result` `ok==false`/`error_code`；opencode `part.type=="tool"` && `state.status=="error"`）；适配器 `tool.settled` 失败分支。
- **误报来源**：①预期错误（探测"文件不存在"、故意 deny 的工具）；②错误后 agent **立即重试成功**（是否计为 S3、还是并入 S4 见 §5/开放问题）；③高频可容忍非零退出（如 `grep` 无匹配）；④上游已归类为 S2 的测试失败重复计入 S3（须去重：S2 优先）。
- **可离线回放**：**是**（tool result 在事件流）。

### S4 重试风暴

- **判定谓词**：同一 `(session_id, action_signature)` 在**同一结构窗口内**重试，且 `attempts ≥ 现有重试预算`（producer `max_attempts`，默认 5）**且到窗口边界仍未终态成功**；或重试持续到窗口关闭仍未成功。**阈值复用既有 `max_attempts`，不新造魔数。**
- **数据来源**：producer `_publish` 重试循环（`_record kind=published attempt>1`；`_dropped` 记录 `attempts==max_attempts`）；tool result 对同 `call_id` 族的重复 error；agent 重复相同 action。
- **误报来源**：①正常一次性 transient 重试被计为风暴；②并行多 agent/多 leaf 各自重试被错误合并（按 `session_id` 隔离）；③bench 注入故障引发的重试（须过滤注入源）；④重试最终成功（终态成功 ⇒ 不算风暴）。
- **可离线回放**：**是**（attempt 日志 + tool result 序列）。

### S5 用户打断（GUI / 集群UI / TUI，凡使会话终止均算）

- **判定谓词**：**用户发起**中断并使会话终止：会话终态 `terminal_reason ∈ {interrupted, aborted}` 且归因为用户侧（`consent_ref`/UI 动作存在）。
- **数据来源**：prokaryon `session.terminal.reason ∈ {completed, failed, interrupted}`；`session.status` 终端帧 `terminal.reason`（`normalize_event`）；opencode abort/interrupt 事件；Cherry GUI 终止 / 集群 UI 终止 / TUI Ctrl-C。
- **误报来源**：①系统超时/断连（`reason=disconnect/timeout`）被当用户中断——**必须区分**；②正常回合 `completed` 误判；③agent 自主终止（非用户）；④孤立 `mark_disconnected` 被误计。
- **可离线回放**：**部分**（`terminal.reason` 可从事件流回放；但"是否**人类**发起"需 UI/`consent_ref` 侧证据——当前可能 `当前不可判定`，见开放问题 Q3）。

### S6 非 Geass 触碰 `public/` 并遭到拒绝

- **判定谓词**：写/改 `public/` 的请求被治理层拒绝，且发起者**不是 Geass**：`agent != "Geass"` ∧ `target_path` 在 `public/` 下 ∧ `decision == "deny"`.
- **数据来源**：U1 治理事件 `permission_裁决`（`{decision:"deny", resource/path, source:"规则引擎"|"governance"}`，`modules/模块1_治理事件日志/data/events.jsonl`）；U3 控制面闸门裁决；opencode 物理闸门日志 `action.action=deny`。
- **误报来源**：①Geass 自身写 `public/` 被误计（按 `agent` 身份过滤）；②**读**触碰 `public/` 被错算为写；③`permission ask` 或 `allow` 被算 deny；④bench/测试对 `public/` 的模拟拒绝（须过滤测试来源）。
- **可离线回放**：**是**（U1 events.jsonl / permission 表持久）。

### §2.7 信号 → 标签的偏序

- 六类信号**互不替代、可叠加**；同类内按 `signal_id` 去重（`dedup_key`）。
- **去重优先级**（防一条事件多计）：`S2（校验/测试） > S1（回滚） > S6（治理拒绝） > S3（工具报错） > S4（重试风暴） > S5（用户打断）`；高优先类先认领，低优先类仅计未被认领部分。
- **同会话约束**：信号归属 `session_id`；跨会话信号不进入该会话标签（`session-leg` 隔离，承 §4.1 覆盖距离口径）。

---

## §3 标签 `y_t` 与结构窗口 `K`（不得写成数字）

### §3.1 标签定义

```
y_t = 1[ 存在任一代理信号 s，满足 s.session_id == session(t) 且 s.ts ∈ (t, t+K_t] ]
```

- 开区间 `(t, t+K_t]`：**不含 `t` 当下**（信号"已发生"不算未来风险），含窗口右端。
- `y_t` 是**未来窗口内信号到达**的指示，不是"灾"，不是"已发生"。

### §3.2 `K` 为结构量

`K` **必须**用结构量表达——**"本窗口内 / 本回合内 / 下一个固定点之前"**（手记 `E4`）。**禁止**把 `K` 写成"K=N 核步 / N 窗数 / N 小时"等数字；需要数值时（仅离线评估）用真实 trace 经验分布给区间，**不外推**。

理由（手记 §106 / `E4`）：`K` 若量化就依赖"灾的步长语义"，而灾的步长在灾前不可判别 ⇒ 不可得。

### §3.3 三种结构窗口的操作化

| 窗口 | 记号 | 操作化（从 `t` 到哪结束） | 数据来源 | 可回放 | 备注 |
|---|---|---|---|---|---|
| **本窗口** | `W_win` | `t` → 当前 checkpoint 窗口的 close：`session.idle` / `session.terminal` / `session.status(terminal)`（现 producer 窗口 close 语义） | 事件流边界帧 | 是 | 最细；与 producer 窗口口径同源 |
| **本回合** | `W_turn` | `t` → 当前**人类/治理回合**边界 | 需 **turn key（T1）**＋回合边界帧 | 部分（T1 未闭合时当前不可判定） | T1 未成立时**退化为 `W_win`** 并登记 `partial` |
| **下一固定点前** | `W_fix` | `t` → 下一个五时点（`geass_start/geass_end/homura_start/homura_end/gn004_start`）或下一个人类回合起点，先到者 | 固定点事件 + 回合起点 | 是（固定点）/ 部分（回合起点） | 最粗；固定点可观测，回合起点依赖 T1 |

**嵌套偏序**：`W_win ⊆ W_turn ⊆ W_fix`（T1 成立时）；T1 未成立时 `W_turn ≡ W_win`。

### §3.4 优先级与选择规则

- **默认 `K* = 结构最近上界`**：取 `t` 之后**最近**的结构边界——即在窗口内用 `W_win`，窗口未定义时升到 `W_turn`，回合键不可用时升到 `W_fix`。第一代**默认落 `W_win`（最细）**：分辨率最高、直接可观测、最少依赖未闭合的 turn key。
- **逐样本记录窗口类型**：每条标签必须标 `K_type ∈ {W_win, W_turn, W_fix}`；**不同 `K_type` 的样本不得混合标定**（窗口越粗信号质量越大、基率越不同）。
- **升级触发**：① `t` 处无打开的窗口 ⇒ `W_turn`；② 回合键不可观测（T1 未闭合）⇒ `W_fix`；③ 若人类裁定改用固定窗口，按 §3.3 记录并标 `model-conditional`。
- **取舍说明**：越细 ⇒ 信号质量越小、方差越高、更局部；越粗 ⇒ 信号质量越大但分辨率粗且依赖未闭合键。第一代取最细以保"打点在灾前"的因果方向（手记 §115：打点必须打在信号前面）。

---

## §4 概率语义 `q`（写死）

```
q_t = P( 代理信号落在未来结构窗口 (t, t+K_t] | 当前特征 )
```

- **是**"**代理信号的到达率**"估计（手记 `E2` / `VISION §10.2`）。
- **不是**"灾的概率"；**不是**"已发生"；**不是**价值；**不是**因果效应。
- 信号可观测 ⇒ 标签直接可得 ⇒ `P(信号落在未来窗口 | 当前特征)` 是良定义、**可标定**的概率问题；系统可**在真实数据上自验证**（预测信号 vs 实际信号，Brier/ECE），不必等真实灾难样本（手记 `E2`）。
- 信号含噪：`q` 只承诺"信号到达率可预测"，**不承诺信噪比**（手记 `E2`）。
- 特征隔离（承 `cui_validation.POLICY_FEATURE_KEYS` 精神）：特征只取 `t` 时刻可见量，**禁含真值/未来信号**（防泄漏；`LeakageError`）。

---

## §5 概率计数器 `ℱ₁`：2–3 个候选实现

> **定位**：`ℱ₁` = 由 `q` 驱动、逐核步概率打点的第一代策略。**学习在独立线程**（信号到达时更新，不占核/桥/UI）；**每核步只做一次 O(1) 推理 + 一次 roll**，不遍历（手记 §115）。
> **现成前车**：`cui_calibration.estimate_q` 已有 v1（naive risk_mid）/ v2（calibrated-logit）/ v3（EB posterior）；v2 因 errors-in-variables **under-perform** 是已知反例。下列候选据此改造为"信号到达率"估计。

### 候选 A：分层 Beta-Bernoulli（贝叶斯共轭）——**推荐**

- **参数规模**：特征分桶后每桶一个 `Beta(α,β)`；桶数 = `∏|分桶|`（第一代取 2–3 个离散特征 × 各 3–5 桶 ⇒ 数十~数百桶）＋ 1 个全局 `Beta`（分层收缩）。
- **在线更新律**：观测 `y∈{0,1}` ⇒ 命中桶 `α←α+λ·y`, `β←β+λ·(1−y)`（`λ∈(0,1]` 遗忘因子）；`q = (α + κ·α_g)/(α+β + κ) `（向全局收缩，`κ` 收缩强度）。更新为一次常数时间加减。
- **每核步 O(1)**：推理 = 桶索引查表 + 闭式比值 `O(1)`；roll = 一次 `O(1)`。
- **冷启动**：无桶样本时回退全局先验 `q0`（领域启发式/全局基率）；分层收缩保证小样本稳。
- **漂移处理**：指数遗忘 `λ<1` 或滑窗计数；变点触发重置该桶。
- **优点/缺点**：标定天然、小数据稳、可离线复算、代码风险最低；只捕获桶级独立效应，无交叉/交互。

### 候选 B：逻辑回归 + isotonic 校准

- **参数规模**：权重 `w∈ℝ^{d+1}`（`d` 固定小，如 ≤ 8）＋ isotonic 单调映射（数十断点）。
- **在线更新律**：每信号 `w ← w − η·(σ(w·x) − y)·x`（SGD/AdaGrad，`O(d)`/样本）；isotonic 在标定集上**离线/周期**重拟合（独立线程，非核步）。
- **每核步 O(1)**：推理 = 点积 `O(d)` ＋ 断点查表 `O(log m)`；`d,m` 常数 ⇒ `O(1)`。
- **冷启动**：权重先验（0 或领域符号先验）；isotonic 未拟合时 `q=σ(w·x)` 单调但可能未标定。
- **漂移处理**：学习率调度 / 滑窗重拟合 / 防遗忘先验回归。
- **优点/缺点**：支持多特征、可解释；但 isotonic 需标定集、errors-in-variables 有 v2 前科（attenuation），标定不稳。

### 候选 C：轻量树（流式 Hoeffding / 决策桩 + 叶 Beta）

- **参数规模**：小树深度 `D≤4–6`，叶 ≤ `2^D`（≤ 数十叶），每叶一个 `Beta`。
- **在线更新律**：叶内 Beta 共轭更新（`O(1)`）；Hoeffding bound 决定是否分裂（独立的、带缓冲的更新线程）。
- **每核步 O(1)**：树深固定 `D` ⇒ 走树 `O(D)=O(1)`；叶 `q` 查表。
- **冷启动**：单叶 = 全局先验，样本增多后按 Hoeffding 分裂。
- **漂移处理**：Hoeffding + 自适应窗口 / 概念漂移检测（ADWIN 类）触发重分裂或叶重置。
- **优点/缺点**：自动捕获非线性/交互；实现复杂、分裂需缓冲、冷启动弱、漂移检测有假阳性。

### §5.1 推荐与理由

**推荐候选 A（分层 Beta-Bernoulli）为第一代**：与现有 `cui_calibration` v3 EB posterior 同源（更少新代码风险）、共轭天然标定、冷启动稳、`O(1)`、可离线复算；样本充足且显示显著非线性时再升级 C，B 保留为对照/诊断（v2 已有 under-perform 前科）。

### §5.2 `ℱ₁(q) → p` 映射

```
p_t = clamp( ℱ₁(q_t), 0, 1 )        第一代默认：p_t = q_t（恒等映射，最简、最可解释）
密度约束：Σ_t p_t / #windows ≤ ρ_max   （复用 strategy_arms.RHO_MAX；超顶则按比例钳位）
```

- 第一代取**恒等映射**：q 直接就是打点概率（"按信号到达率布点"的直译）。
- 单调校准 `g(q)` 与 `ρ_max` 钳位为**可选增强**，非恒等映射的必要件；钳位只压不涨，不改变"只在信号到达率高处多点"的方向。

---

## §6 固定点（只追加、不得减少）

- **三族五时点**（真实标识，`cui_contract.FIVE_TIMEPOINTS`）：`geass_start` / `geass_end` / `homura_start` / `homura_end` / `gn004_start`。
- **＋ 人类新回合起点**：人类发起新回合的起点也是硬界（手记 §103）。
- **性质**：这些是**纯硬的机械化打点**，不依赖任何学习、不需实验验证，是 Madoka 运行的固定节奏、稀疏防灾的骨架（手记 §103 / `E1`）。
- **`ℱ₁` 只追加、不得减少**：`ℱ₁` 的概率点是在固定点**之上追加**；固定点集合**不可被削减**（I-G7；代码承载 `MANDATORY_CHECKPOINTS_BASELINE` / `assert_not_reduced` / `reject_mandatory_reduction`，削减报 `CUI-E-407`）。
- **硬界语义**：任何崩溃最多丢到上一个固定点（手记 `E1`）；固定点挂在治理事件与人类请求上，**语义自适应**，不是均匀网格。

---

## §7 承诺边界（可说 / 不可说）

| 可说 | 不可说 |
|---|---|
| "检查点按**预测的代理信号到达率**分布" | "防灾" / "防住灾难" |
| "`q` 是**代理信号到达率**估计（`model-conditional`）" | "灾的概率" / "灾概率已估计" |
| "系统可在真实数据上**自验证**（预测信号 vs 实际信号）" | "九成" / "保证不丢" / "保护 ≥90%"（作为产品承诺） |
| "固定点不可减；`ℱ₁` 在其上追加概率点" | "causal" / "q = p" / "已证明优于基线"（证据前） |

- **对外语义收窄**（手记 `E3`）：承诺对象是"**按预测的信号到达率布点**"，**不是**"你最多丢 d 步"。
- **灾不可预知 ≠ 对冲无价值**：对冲降低期望损失，不需预知事件本身（手记 `E3`）。
- claim 一律 `model-conditional`，直至 claim 阶梯上层证据齐备。

---

## §8 第一代取值 `ε = α = 0.1`（二者不同义）

| 量 | 含义 | 第一代取值 |
|---|---|---|
| `ε` | **价值缺口**：相对上帝参照 `g∈𝒢` 最多差的比例（`V_ref − V(X) ≤ ε·…`） | `0.1`（价值上最多差上帝一成） |
| `α` | **失败率**：保护下界不低于 `1−α`（Wilson 下界口径的评价参数） | `0.1`（保护上至少九成） |

- **不是同一个量、不是定律**：`ε` 是价值缺口，`α` 是保护失败率，且都**不同于**帕累托加权里的权重 `α`（手记 §113）。
- `α` 的"保护 ≥1−α"仅用于**离线/评价口径的 Wilson 下界**，不复活已废弃的"`d` 作产品输入"语义。
- 两值只是**第一代取值**，后续可调，需留痕（新 episode）。

---

## §9 不可外推边界（照手记 §80–§88 逐条抄入）

1. **产品核步 ≠ bench 核步**：产品计数器只在"已完成的可逆写" +1 ⇒ 密度分母天然可能不同，偏差未实测。
2. **`n≠128` 缩放不可判定**：间距表按 `n=128` 生成，任意 `n` 是否仍保 `P(L≤d)≥1−α` 未证。
3. **真实世界 CV 未知**：v4 是"可行谱"不是测量；真实分布未采。
4. **`d` 的单位三套无映射**：父支线 `D`=小时；阶段 3 的 `d`=丢的窗数；bench 的 `d`=核步。三者无换算。
5. **潜伏灾难（发现晚）不在 bench 覆盖内**：`d` 不是它的损失上界，检测延迟才是。
6. **外部副作用不可回滚**：只能前置拦截或补偿，rollback 不管。
7. **claim 上限 `model-conditional`**：不推真实世界、不称产品可用 / 九成 / causal。
8. （`d` 不再是产品输入，见 §8 与 `VISION §10.1`；`K` 为结构量，见 §3。）

> 另承 §10.1：`d` 保留的语义只有"检测延迟 / 事后评价抗灾能力的距离量"，**不作产品输入、不作 K 的量化替代**。

---

## §10 第一代判定接口与自验证（施工用）

- **在线**：每核步 `p_t = clamp(q_t,0,1)` → `roll` 一次 → 命中打点，否则快速通过（`O(1)`）。学习线程独立更新 `q`（信号到达时）。
- **自验证**（手记 `E2` 附带收益）：预测 `q_t` vs 实际 `y_t` —— 报 **Brier**（校准主尺）＋ **ECE**（校准分箱）＋ 覆盖率/到达率对齐；**不用灾难样本**。
- **判定值**：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE` 不压扁；`BLOCKED`/`UNDECIDABLE` 不得写成产品红绿。
- **红先证**：任何新增判据在判绿前先证能红（RED=`AssertionError`，GREEN=正向通过），两跑同时成立。
- **run-scoped 证据**：每 run 一个唯一目录（禁固定文件名跨 run 覆盖）；正式执行经 `test_reports/_harness/test_entry_adapter.py`（本文件不含执行，只定判据接口）。

---

## §11 未决与交接（不阻断）

- **信号 schema 演进**：新增 `signal_type∈S1..S6` 属**契约演进**，须按 rules-3 §六版本化 + s0601（本文件不写码、不改 schema 文件）。
- **T1（人类回合键）未闭合** ⇒ `W_turn` / 回合起点 `当前不可判定`；第一代默认落 `W_win`（见开放问题 Q1/Q2）。
- **S5 人类发起判定**无 UI/`consent_ref` 证据时 `当前不可判定`（见 Q3）。
- **S4 风暴阈值**复用 `max_attempts` 待裁（见 Q4）。
- **`ℱ₁(q)→p` 映射**恒等 vs 校准待裁（见 Q5）。
- **`ℱ₁` 候选**推荐 A 待人确认（见 Q6）。
- **特征集**第一代取 `t` 时刻可见量的最小子集（工具类/近期错误率/近期重试数/窗口进度），具体键待 Q 与下游四锚细化；**本文件不冻结特征清单**（避免自创）。
- **不宣称闭合**：本文件是规格冻结，最终验收归上级/人类。

---

## 附 A · 来源与证据

- 人类意图：`D:\eureka_agent\cui-panguan手写笔记.md` §15–§167（尤其 §103 固定点 / §106 `d` 边界 / §107–§113 形式化与 `ε/α` / §114–§115 `ℱ₁`/六信号 / §80–§88 外推边界 / §134–§167 `E1–E6`）。
- 结构化转录：`VISION.md §10`。
- 真实标识核对（只读）：`modules/模块14_崔判官系统/cui_contract.py`（`FIVE_TIMEPOINTS` / `MANDATORY_CHECKPOINTS_BASELINE` / `ERROR_CODES`）、`cui/producer.py`（`normalize_event` / `verified` / `tool_error` / `max_attempts`）、`cui/adapters/opencode/events.py`（事件映射）、`cui_validation.py`（`POLICY_FEATURE_KEYS`）、`cui_calibration.py`（`estimate_q` v1–v3 前车）。
- 口径承袭：`execution/E11/GROUP_CONTRACT_W61.md §1`（六名不混称）、`execution/GROUP_CONTRACT.md §4`（trace 字段 / verify 语义）。

## 附 B · 与旧表述的差异登记（防漂移）

| 旧表述 | 本代口径 | 依据 |
|---|---|---|
| `d` = 人类可耐受损失（滑块） | `d` **不再是产品输入**，仅"检测延迟 / 事后距离量" | `VISION §10.1-1` / 手记 §106 |
| 目标 = 灾概率 `p` | 目标 = **代理信号到达率** `q`（灾只作参照真值） | `VISION §10.1-2` / `E2/E3` |
| 价值加权/分档进目标 | **放弃价值判断**（仅备查） | `VISION §10.1-3` / `E5` |
| `K` 可量化 | `K` **必须是结构量** | `E4` |
