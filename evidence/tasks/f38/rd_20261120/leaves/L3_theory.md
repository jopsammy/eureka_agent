# L3_theory — S5 理论假设表（R3）

> **分区**：S5（`_SHARED_SCHEMA.md §一` 表）｜**owner**：L3（theory 叶）｜**写面**：仅本文件
> **性质**：**只读规划**。不执行、不改产品代码/测试、不跑测试、不启动进程、不采 trace。
> **本轮 `cui-panguan` 暂停**：R3 为设计/证据表，不是执行授权；执行态仍 = `BLOCKED / 未进入执行`。
> **claim 边界**：本表最可主张到 `model-conditional` 的前提层；`causal` 一律删除（无随机化/propensity）；`product-accepted` 不属 Rd。
> **硬纪律自检**：① 五时点**不**当已接（T7 判 `修正`，`wiring=not_wired`）；② **不**把 d=5/d=10/d=1 当产品默认（本表不出现产品默认 d）；③ 证据不足一律 `当前不可判定` + 给 falsifier；④ 未跑任何测试。

---

## 召回记录（我是谁 + 节点 + 三项纪律点名 + 卡/条款 + 产物 + 证据落点）

| # | 节点 | ① 翁法罗斯之环 M4-ringofamphoreus | ② 石心十人 TSL / cross-branch-coordination | ③ lelouch G0-zero-mask-meta-discipline-ritual | 产物 / 证据落点 |
|---|---|---|---|---|---|
| N1 | 启动 / 装载契约 | 我是 **L3 执行叶**（非父中层）；执行委派契约（角色/边界/交付/验收/回退/拓扑/成本）+ §四 节点 1「检测」；写面 = 本文件单写 | 认领**卡 4（对方/受影响支线义务的叶化）**：只读他线锚点、逐条表态、不改他线、**I-1 锚点先行 / I-5 显式逐条 / I-6 不静默** | 角色 = **叶**（上级链显式指定；按 G0 点名锚定 #1「上级显式指定其他角色」例外，不升主线程）；读 `references/leaf.md`；本节点 = 判闭合/接口/验收 | 本文件头部 + §召回；`leaves/L3_theory.md` |
| N2 | 必读 + 代码复核 | 我是 L3；§四 节点 4「协商/供料」；产物 = 代码复核表，**不代他叶表态** | 卡 4：只读复核，证据带行号；对他叶结论不背书、不修改 | 叶 §一「我的闭合 / 接口」+ §二「可复算证据」；**自建结论不请独立复核前不宣称闭合** | §代码复核表；`cui_contract.py` / `policy.py` / `producer.py` / `runtime.py` / `cui_calibration.py` 行号 |
| N3 | 理论假设表成文 | 我是 L3；§四 节点 5「共识供料」；本节点产物 = S5 主表（8 条） | 卡 4：逐条给判定 + falsifier；未决项单列（不混入总体同意） | 叶 §二「完成闭合 + 留证据」；不越级宣称闭合 | §5 理论假设表（T1–T8） |
| N4 | 收口 / 交回 | 我是 L3；§四 节点 6「交回」；**不宣称全局闭合**（G2 归主线程 closeout） | **I-5 沉默 ≠ 同意**：本表判 `当前不可判定` 的项显式列出，不静默填坑 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | §理论要修什么 / §残差 / §R3 要点 |

> 三项均逐节点点名；未点名 = 未召回。本叶**不向下委派**（无下级），故不涉及「委派即召回块」传递；若后续被要求向下派发，须按 M4 §三·补 重嵌召回块（执行叶 ≥ TSL + lelouch）。

---

## 代码复核（C1–C12 相关项：读了什么 / 是否成立 / 证据行号）

> 纪律：`_SHARED_SCHEMA.md §四` 表只作索引，**以下结论均基于我本人 `read` 原文**；未自读项如实标注。

| # | 冻结事实 | 我读了什么 | 是否成立 | 证据（文件:行） |
|---|---|---|---|---|
| **C1** | `estimate_q` 只有定义，无 import/调用；q 是库函数不是策略组件 | `cui_calibration.py` 尾部全函数体；`grep estimate_q`（`modules/**.py`） | **成立** | `cui_calibration.py:572-635`（`def estimate_q`，返回 `{q, degraded, algorithm, keys_read, prior_applied}`）；全仓 grep 命中 **1** 处（即定义本身） |
| **C2** | `speculative_checkpoints` 只生成、无消费者 | `cui_contract.py` `apply_theta` 尾部 + grep | **成立** | `cui_contract.py:220-228`（`out["speculative_checkpoints"] = tuple(extra)`，L225）；grep 命中 **1** 处 |
| **C3** | `density` 只校验/派生 D/持久化，不调度 | `policy.py` 全文（206 行）+ `cui/**` grep `density` | **成立** | `policy.py:103-151`（`validate_theta_ex`：仅 `requested_D=D_REF_HOURS/density` → clamp → 返回）；`policy.py:171-175`（`derive_D_hours`）；`runtime.py` 无 density 调度（C4 佐证）；density 出现在 api/adapters/settings 仅校验/持久化 |
| **C4** | `runtime.checkpoint` 是显式调用，无自动策略循环 | `runtime.py:1109-1198` | **成立** | `runtime.py:1110-1134`（`checkpoint()` 仅做 closure gate → `_require_ready` → 写会话 → `_checkpoint_locked`），无周期/密度循环 |
| **C5** | producer 的 turn = checkpoint 粒度（降级语义），非人类回合；`trigger_id=turn:<session>:<n>` | `producer.py:1-40`、`:120-190`、`:420-465`、`:700-745` | **成立** | `producer.py:17-20`（明写「turn 语义 = checkpoint 粒度（降级语义）……禁止在收据/日志中声称『用户回合』」）；`:434-435`（`kind=="idle"` → `_finalize(reason="session.idle")`）；`:722-723`（`turn = turn_counter+1`；`trigger = "turn:<session>:<n>"`） |
| **C6** | 五时点 = Geass 始/末、Homura 始/末、GN-004 始；无人类回合 | `cui_contract.py:30-45` | **成立** | `cui_contract.py:36-42`（`FIVE_TIMEPOINTS = ("geass_start","geass_end","homura_start","homura_end","gn004_start")`）；`:43`（`MANDATORY_CHECKPOINTS_BASELINE = frozenset(FIVE_TIMEPOINTS)`） |
| **C7** | `record_timepoint` 只在测试调用；产品 producer 不走五时点 | `compat.py:240-263` + grep `record_timepoint` | **成立（有口径细节）** | 定义：`cui/compat.py:246-263`（转调 `runtime.checkpoint(trigger_id=timepoint)`）；调用面 grep 仅 `test_wp1_host.py / test_wp2_checkpoint_rollback.py / test_wp2_scope_coexist.py / test_wp3_retention.py`（均为测试）；`track_a/runtime.py:270` 为另一实现，非产品 producer |
| **C8** | 产品 producer 消费桥 SSE，按 `session.idle` 发布；断连/超时 → partial | `producer.py:120-190`、`:420-451` | **成立（且更宽）** | `:165-168`（`session.idle` → idle）；`:169-174`（`session.terminal` → idle，注 `terminal_reason ∈ completed/failed/interrupted`）；`:175-183`（`session.status{idle/terminal}` → idle）；`:436-438`（tool 仅 `_observe_tool`，**不定窗、不发布**）；`:440-451`（`mark_disconnected` → 至少 `partial`） |
| **C12** | Rc 的 A1 中点 / A2 q 触发是模拟构造；产品无可观测中点 | grep 关键词 `turn_mid` / `midpoint` / `回合中点`（`modules/模块14_崔判官系统/**.py`）+ `RC_REPORT.md` §2.3 | **成立** | grep **0 命中**（产品代码无任何「中点」概念）；`RC_REPORT.md:66-67`（A2 触发率 0.358 / onset 0.675；「A1 每回合 1 点把 d=1 的『1 回合窗口』变成始终含中点」= 模拟构造口径） |
| C9 | session-leg 未接（`UnwiredSessionLegExecutor.apply` → partial） | **未自读** `cui/session_leg.py` | **未自证**（引用 `RD_DESIGN_schneizel-b.md:24,60` 与 `_SHARED_SCHEMA.md` C9；须 L2 叶背书） | 待读：`cui/session_leg.py:37-72` |
| C10 | rollback 单次/过期/绑定 root+path set，`expected_post_image` 守卫 | **未自读** `cui/core/rollback.py` | **未自证**（归 L2 叶，`L2_rollback.md` 域） | 待读：`cui/core/rollback.py:242-384` |
| C11 | E2E 是真实 CUI + 合成 real replay；G1 核心特征结构性不匹配 | `RC_REPORT.md §2.6 / §四.1` | **成立（报告层）** | `RC_REPORT.md:93-98`（tools_per_turn FAIL p=1.6e-146；checkpoint_bytes FAIL；turn_length/write/bash NOT_ALIGNABLE）；`:123`（「重加权失败」） |

**复核附注（本叶独立观察，非改他叶结论）**

1. `producer.py:170` 代码注释把 `session.terminal` 标为「=回合边界」。**这是注释层的过度声称**：`session.terminal` 是 *agent 会话* 终态（`reason ∈ completed/failed/interrupted`），与「人类回合」不是同一对象；一个人类 request 可派生多个（子）session。→ 直接支撑 T1 判 `当前不可判定`，而非"已成立"。
2. `producer.py:123-125` 显示 **opencode 词表**存在 `pre_exec` 帧（tool pending/running 且执行前可读盘取 before image），而 **prokaryon 词表** `tool.call/tool.result` 均在执行后（`:126-129`）。→ 「决策单位 = 可观测 step」在 opencode 词表下更强、在 prokaryon 词表下只剩 post_exec；但按 `_SHARED_SCHEMA.md §三-4`，`pre_exec` **不自动等于 pre-action**（SSE 异步）。这一分层必须写进 T2 的失效条件。
3. `coverage` 的判定完全是**水位关系**而非策略输出：`classify_coverage(q_event,q_write,q_effect,window_end,dirty,changed,...)`（`cui/core/coverage.py:34-57`；`runtime.py:1160-1169`），区间外溢为 `undecidable`、间隙为 `partial`、脏集未覆盖为 `partial`。→ T4「density 是输出」的另一侧证据：**产品现在的"密度"实际体现为窗口内覆盖率，而非打点频率**。

---

## §5 理论假设表（列名逐字采用 `_SHARED_SCHEMA.md §五.3`）

> 列：`id, 假设名, 原命题, 决策单位/损失单位, code_anchor, trace_anchor, 判定 ∈ {保留,修正,删除,当前不可判定}, falsifier, 备注`
> `trace_anchor` 均指向 B0 schema（`_SHARED_SCHEMA.md §五.1`）字段；字段缺失即该行检验只能 `UNDECIDABLE`（不得补造）。

| id | 假设名 | 原命题 | 决策单位/损失单位 | code_anchor | trace_anchor | 判定 | falsifier | 备注 |
|---|---|---|---|---|---|---|---|---|
| **T1** | turn 映射 | 一个 `session.idle/terminal` 窗口 ≈ 一个人类回合，故 `d`（人类回合）可由窗口计数 | 决策 = 窗口边界（`session.idle/terminal`）；损失 = 人类回合 `d`（映射未知） | `cui/producer.py:17-20, 165-183, 434-435, 722-723` | `window.close_reason`、`request.window_index`、`session.parent_session_id` | **当前不可判定** | **推翻原命题**：B0 trace 显示 `windows/request ≠ 1`（子会话多窗、一个 request 跨窗、中途 idle 定窗）或无 `request_id` 可对齐 → 窗口计数不能代表人类回合；**相反证据**（支撑原命题）：`windows/request ≡ 1` 且方差≈0、无 `parent_session_id` 分叉 | 代码自身明写「turn = checkpoint 粒度（降级语义）」，并禁止称「用户回合」；`session.terminal` 注释「=回合边界」属注释级过度声称 |
| **T2** | 决策/损失单位 | 决策单位 = 人类回合**中点**；损失单位 = 人类回合 `d` | 决策 = **可观测 step/tool event**；损失 = 人类回合/RPO（映射未知 → `d` 不可判定） | `cui/producer.py:120-129, 184-189`（`pre_exec` 仅 opencode 词表）；全仓无 midpoint（grep 0）；`cui/core/runtime.py:1110-1134`（显式 checkpoint） | `step.phase ∈ {pre_exec,post_exec}`、`step.tool_call_id`、`step.seq` | **修正** | **推翻修正版**：B0/SSE 证明**连 per-step event 都不可观测**（只有窗口级事件）→ 决策单位退回 `当前不可判定`；**推翻原命题（中点）**：若能找到任何产品可观测的 turn 中点事件 → 中点命题反而恢复（当前证据为 0 命中） | 删除「中点」，保留「决策/损失分离」；`pre_exec` 不自动等于 pre-action（SSE 异步）——opencode 词表可得 pre_exec，prokaryon 词表只有 post_exec |
| **T3** | q horizon / 标签 | `q = P(disaster)` 无 horizon，可直接作触发概率 | 决策 = step 时点；损失 = `(t, t+H]` 内 disaster 事件（标签事件） | `cui_calibration.py:572-635`（单步估计、无 `H` 参数、无在线闭环、无 label 面） | `step.ts` + eval 面 label（`H` 内 disaster；成熟/删失）；**禁入 `features.*`**（`LeakageError`） | **修正** | **推翻修正版**：若 `estimate_q` 在**无显式 H** 下、跨独立时间切分仍稳定校准（Brier/ECE 达标）且跨 horizon 不变 → 「必须显式 H」不成立；**推翻在线闭环子命题**：若标签延迟/删失/漂移导致校准崩溃 → 进一步删除「可在线闭环」 | 现 q 为库函数壳（C1：无 import/调用）；q 的**生产可用性** = `当前不可判定`；`estimate_q` 接受 `state={"q_prev","prior_weight"}` 仅是**调用方可选**的 logit 混合，不是闭环 |
| **T4** | density 语义 | `density` 是模型输入参数（如每回合 6/7 点），`theta` 直接决定打点频率 | 决策 = 预算约束下的 checkpoint 决策；损失 = `coverage@loss` vs `cost` | `cui/core/policy.py:103-151`（只校验/派生 `D = D_REF/density`）；`cui/core/runtime.py:1136-1198`（无密度循环）；`cui/core/coverage.py:34-57`（coverage 由水位分类，非频率） | `checkpoint.coverage`、`cost.checkpoint_bytes/cas_unique_bytes/journal_bytes`、`write.bytes_logical` | **修正** | **推翻修正版**：若发现任一代码路径以 `density` 直接触发 checkpoint（调度循环 / 频率门）→ 「density 不调度」被推翻、原命题恢复；**支撑修正的证据**：全仓 `density` 仅出现在 validate/derive/persist（grep 58 命中，无 scheduler 消费者） | 删除「产品密度 = 每回合 N 点」；保留 `ρ_max` 预算约束；**密度是输出（Pareto 上的涌现量），不是输入参数** |
| **T5** | 因果识别 | 配对 replay（同 trace × 同灾点 × 同 seed）可作因果结论 | 决策 = per-step 动作（确定性/随机，含 propensity）；损失 = 反事实 coverage/RPO | 无 propensity 代码面（无随机 scheduler；`scheduler` 不存在）；S3 随机化未实现 | B0 当前 schema **无 action propensity 字段**；需 `propensity/overlap/positivity` 专列 | **删除** | **推翻删除**：S3 随机化落地且真实 `propensity`、positivity/overlap 达标（且 pre-registered）→ `causal` 可在新 PREREG 下成立；**支撑删除的证据**：确定性 idle-only 无额外动作 exposure，配对 replay 只消除噪声不消除混杂 | 删除的是「replay = causal」；保留 `model-based` 筛选；`causal` 在 S7 分类表单列 |
| **T6** | G1（特征对齐硬门） | G1（生产/仿真特征对齐）是离线外推的硬门，不可跳过 | 决策 = step；损失 = `coverage@loss`（受 G1 约束） | 无代码面（G1 是数据/统计判据，不是代码路径） | `features.*` 的 `tools_per_turn`/`checkpoint_bytes` 分布 + 重加权 ESS | **保留** | **推翻保留**：真实 opt-in trace 上 `tools_per_turn`/`checkpoint_bytes` 的 KS 通过、`turn_length/write/bash_ratio` 可对齐且重加权 ESS 充分（即 G1 实际闭合）→ 「不可跳过」被推翻、离线 `C_d` 可外推 | 其反面命题「G1 可跳过 / 离线 `C_d` 可外推」= **删除**；`RC_REPORT.md:93-98`（两项 FAIL）+`:123`（重加权失败） |
| **T7** | 五时点 | 五时点（Geass 始/末、Homura 始/末、GN-004 始）是**产品已接**固定点 | 决策 = 治理 agent 边界（Geass/Homura/GN-004）；损失 = 覆盖损失（未接线 → 不构成可用损失单位） | `cui_contract.py:36-43`（常量）；`cui/compat.py:246-263`（`record_timepoint`）；产品 producer 不调用（C7） | `timepoint.name`、`timepoint.record_timepoint_called` | **修正** | **推翻「未接」**：live trace 出现任一 `timepoint.record_timepoint_called=true` 且 `trigger_id ∈ FIVE_TIMEPOINTS` → 该点可计为已接（原命题在该点上恢复）；**推翻「已接」**：现状即反证（producer 无调用） | 合约在、producer 未接 → `wiring=not_wired`；**硬纪律：不得当已接**；S1 若含五时点则该 arm 属代码级/模拟对照 |
| **T8** | total_loss | `total_loss` 可由提高密度补（恢复率随密度上升可达标） | 决策单位不适用（无安全点可选）；损失 = `total_loss`（不可救类） | 无代码面（不可救类由灾类定义决定，非策略参数） | RC E2E `RCE-10` 结果 + `fault_class=total_loss` 行 | **删除** | **推翻删除**：在 `RCE-10` 类真实故障注入下观测到**可 verify 的安全点**（`p_rb > 0` 且 `verify=content_match+scope_match+neighbor_unchanged`）→ 「不可救」被推翻 | 与稀疏策略**正交**（加密度不改变该类可恢复性）；fail-closed 单列；**不设「恢复率 ≥ 0.90」** |

### T1–T8 明细（判定依据 / 对产品影响 / 下一步检验 / 失效条件）

#### T1 turn 映射 — `当前不可判定`

- **证据（代码）**：`producer.py:17-20` 明写 turn=「checkpoint 粒度（降级语义）」；`:434-435` 在 `session.idle` 定窗；`:169-174` 在 `session.terminal` 定窗（agent 会话终态）；`:722-723` 生成 `turn:<session>:<n>`。**没有任何代码把窗口与人类 request 关联**（`request_id` 未出现在 producer 的窗口对象里）。
- **对产品影响**：`d`（人类回合损失单位）在当前产品口径下**无法直接测量**；Rc 的 d 轴（`RC_REPORT.md:45-51`）只能作声明模型内的对照，不得映射为产品 RPO。→ 与 `_SHARED_SCHEMA.md §三-1/§三-6` 一致：d=5/d=10/d=1 不当产品默认；`session.idle` 窗口不当人类回合。
- **下一步检验（B0/§3.d）**：`n_windows/request`、`n_tools/window`、跨 session 方差、`parent_session_id` 分叉率；三口径（opencode `session.idle` / prokaryon `session.terminal` / `session.status{idle,terminal}`）分别统计，不得合并后再宣称一致。
- **失效条件**：B0 schema 的 `request.window_index` 若最终无法落库（`request_id = null` 常态），T1 永远停在 `当前不可判定`，`loss_requests=null`。

#### T2 决策/损失单位 — `修正`

- **证据**：grep `turn_mid|midpoint|回合中点` 在产品代码 **0 命中** → 中点不可观测（C12）。`producer.py:184-189` 的 step 级观测在 prokaryon 词表下都在执行后；`producer.py:123-125` 的 `pre_exec` 只在 opencode 词表、且是"可读盘取 before"的语义，而非"副作用前的同步钩子"。
- **对产品影响**：**删除 Rc 的 A1/A2 中点构造**（`RC_REPORT.md:66-67` 的 A1 机制解释正是"始终包含中点"，不可产品化）；策略只能在**可观测 step** 上决策，且保护语义分两层：post_exec 只能护后续 step；pre_exec 也不等于 pre-action。
- **下一步检验**：B0 的 `step.phase` 分布（pre_exec/post_exec/idle_boundary）与 `decision_phase` 可判性；若 `pre_exec` 仅在 opencode 词表可得，则 prokaryon 路径的策略必须声明"只保护后续"。
- **失效条件**：若 A0 的 shadow decision hook 无法获得 `tool_call_id` 稳定 join（`_SHARED_SCHEMA.md §3-4` 的 `post_exec` 约束），T2 的"可观测 step"降为 `当前不可判定`。

#### T3 q horizon/标签 — `修正`

- **证据**：`cui_calibration.py:572-635`：签名 `estimate_q(features, state, algorithm, params)`，**无 H/horizon**，docstring 只写 `q = P(disaster | observable features)`；返回 `{q, degraded, algorithm, keys_read, prior_applied}`，**无 label、无成熟度、无删失标记**。且 C1：全仓无 import/调用 → q 是库函数壳，不是策略组件。
- **对产品影响**：S4/q 条件 arm（`_SHARED_SCHEMA.md §五.4`「S4/S5 的 q 未生产校准 → `UNDECIDABLE`/后置」）**不得**作为第一代分类依据；q 的 Brier/ECE/AUC 只能进诊断表（§五.5），不得进硬门。
- **下一步检验**：定义 `H_step`/`H_window` 两种 horizon 并分别产标签；评估 **label maturity / censoring / drift**（延迟标签、删失、分布漂移）；独立时间切分的校准（禁用同窗 leak）。`state={"q_prev","prior_weight"}` 的 logit 混合需判明是调用方启发式还是闭环（当前证据：前者）。
- **失效条件**：若唯一可得的标签 horizon 与实际 RPO 量纲不一致（例：H 以窗口计但 RPO 以 request 计），q 的"触发概率"语义失效 → T3 从 `修正` 退为 `当前不可判定`。

#### T4 density 语义 — `修正`

- **证据**：`policy.py:103-151` 只做 `requested_D = D_REF_HOURS/density → clamp → applied_density`；`derive_D_hours`（`:171-175`）亦然；`runtime.checkpoint`（`:1110-1134`）显式调用、无频率门；`coverage` 由水位关系分类（`coverage.py:34-57`）。grep `density` 的 58 处命中全部落在 validate/derive/api/adapters/settings，**无一处进入调度**。
- **对产品影响**：**"密度"不能作先验把玩的旋钮**（如"每回合 6/7 点"是 Rc 模拟设定，`RC_REPORT.md:60-64`），只能作为**Pareto 输出**（`coverage@loss` vs `density/cost`）；产品门只保留 `density ≤ ρ_max`、`cost ≤ B_max`（阈值人类 R0 冻结）。
- **下一步检验**：以**实测**路径数 / CAS unique bytes / journal/reverse/fsync / retention 计 realized density，与"theta 派生 D"对照；验证"加密度不改变 total_loss 可恢复性"（与 T8 交叉）。
- **失效条件**：若未来引入 scheduler 且直接按 density 触发 → 本行须重判（原命题恢复），但届时应作为**新 PREREG/新 EPISODE**，不得回头改写本轮判据。

#### T5 因果识别 — `删除`

- **证据**：产品无随机调度器（`runtime.checkpoint` 显式调用，C4）；无 propensity 记录面；`RC_REPORT.md §四` 未给任何因果证据；B0 schema（§五.1）当前**没有** action propensity 字段。
- **对产品影响**：配对 replay 只能做 `model-based` screen；S7 分类的 `causal` 列**必须单列且留空**（`_SHARED_SCHEMA.md §五.6` U 单列 + L5 叶「causal 列」），不得把 S3 的"同密度随机"当已实现的因果识别。
- **下一步检验**：S3 需真实随机化 + `propensity` 落库 + positivity/overlap 诊断；在此之前，"q 的增益"只能写成模型内对照。
- **失效条件**：若人类 R0 不允许产品随机化（`RD_DESIGN.md §十-5`），则 causal 列永久留空，T5 的删除结论不可被推翻——这是**授权边界**而非数据问题。

#### T6 G1 — `保留`

- **证据**：`RC_REPORT.md:93-98`：`tools_per_turn` KS p=1.6e-146（比 0.429）、`checkpoint_bytes` p≈0（比 15.93）→ **FAIL**；`turn_length_s/write_bytes/bash_ratio` → **NOT_ALIGNABLE**；`:123`「核心 tools/checkpoint 分布亦不齐；重加权失败」。`RD_DESIGN_lelouch-a.md:135`（T8）与 `RD_DESIGN_schneizel-b.md:83`（D4 末行）均主张保留为硬门。
- **对产品影响**：离线 `C_d` 至多 `model-conditional`；**不得**写"真实九成/可靠率"（`RC_REPORT.md:155-158`）。G1 未闭合时，R4 的 Pareto 只能"候选可用"。
- **下一步检验**：L1/B0 的 opt-in trace 是唯一出路；重加权 ESS 需报告（不是"跑过就算"）；`turn_length/write/bash` 三项须在真实 trace 上可采，否则永远 NOT_ALIGNABLE。
- **失效条件**：若 opt-in trace 拿不到 → G1 永久 `BLOCKED`，T6 的保留更强（不是更弱）。

#### T7 五时点 — `修正`

- **证据**：`cui_contract.py:36-43` 常量齐备；`cui/compat.py:246-263` `record_timepoint` 把 `timepoint` 直接当 `trigger_id` 调 `runtime.checkpoint`；grep 调用面仅测试文件（`test_wp1_host.py`、`test_wp2_checkpoint_rollback.py`、`test_wp2_scope_coexist.py`、`test_wp3_retention.py`）；产品 `producer.py` 无 timepoint 分支。
- **对产品影响**：S1（固定点 arm）**不得**把五时点计入"产品实际 emit 的固定点"；`_SHARED_SCHEMA.md §五.4` 要求 S1 若五时点未接 → `wiring=not_wired`。五时点只能作"合约存在性"证据，不能作"回滚保护已生效"证据。
- **下一步检验**：live trace 的 `timepoint.name` 与 `record_timepoint_called` 双字段；若产品路径从不 emit，则该结论在 Rd 内不可翻案（需 C 类机制投资包）。
- **失效条件**：`C7` 若被未来版本推翻（producer 接入 timepoint）→ 本行须重判；届时应更新 `_SHARED_SCHEMA.md §五.4` 的 wiring 列。

#### T8 total_loss — `删除`

- **证据**：`RC_REPORT.md:73-77`（`total_loss` n=6，`A_d=C_d=0/0`）；`:87`（「RCE-10（存储总失效）无安全点、p_rb=0；**RCE-10 的 PASS = 如实报告失败，不是恢复成功**」）。`RD_DESIGN_lelouch-a.md:137`（T10）、`RD_DESIGN_schneizel-b.md:176`（D9 不可用行）同向。
- **对产品影响**：`total_loss` 是**不可救类**，与"加密度/加 q"正交；必须 fail-closed 单列，**不得**并入 `coverage@loss` 的分子或宣称"密度足够即可恢复"；分类上该类永远不进 A 类。
- **下一步检验**：真实 `total_loss` 故障注入（需权限 + 私有 workspace）；`p_rb` 的可 verify 安全点为唯一翻案依据（当前为 0）。
- **失效条件**：若 `total_loss` 的定义被收窄（如"仅存储层总失效"），则跨类结论不可外推——本行只对当前定义成立。

---

## 「理论要修什么」小结（回挂六步第 3 步）

**分布：保留 1 ｜ 修正 4 ｜ 删除 2 ｜ 当前不可判定 1（合计 8）。**

| 处置 | 条目 | 一句话 |
|---|---|---|
| **保留** | T6 G1 | 特征对齐是不可跳过的硬门；未闭合则离线 `C_d` 只能 `model-conditional` |
| **修正** | T2 决策/损失单位 | 删「回合中点」；决策 = 可观测 step/tool event；损失 = 人类回合/RPO，`d` 随映射不可判定 |
| **修正** | T3 q horizon/标签 | `q_t = P(∃ disaster in (t,t+H] given F_t)`；必须显式 H + 标签成熟/删失/漂移；现 q 是壳 |
| **修正** | T4 density 语义 | 删「density 是输入参数」；保留 `ρ_max` 预算；**密度是输出** |
| **修正** | T7 五时点 | 合约在、producer 未接 → `wiring=not_wired`；不得当已接 |
| **删除** | T5 因果识别 | 配对 replay ≠ causal；无 propensity 只能 `model-based`；`causal` 列单列留空 |
| **删除** | T8 total_loss | 不可救类，与稀疏策略正交；fail-closed 单列，不设「恢复率 ≥ 0.90」 |
| **当前不可判定** | T1 turn 映射 | `session.idle/terminal` 窗口 ↔ 人类回合的映射**未测**；`d` 不可直接测量 |

**给主 MD 的三句结论**

1. **本轮理论层面可确定的是"边界"，不是"数值"**：决策点降到 step、density 降为输出、q 必须带 horizon、五时点未接线、因果不成立、total_loss 不可救——六条都是**可代码/报告锚定的边界命题**，不是模型叙事。
2. **唯一悬空的关键假设是 T1（turn 映射）**：它决定 `d` 是否存在；在 B0 落库前，任何"人类回合损失"的说法都只能是声明模型内对照。
3. **没有一条能支撑"产品可用"**：T6 保留恰恰意味着 claim 卡在 `model-conditional`；因此本表的输出不是结论，而是**R4/R5 的检验清单 + 禁止清单**。

---

## 回挂六步（本分区回应第 1、3 步）

| 六步 | 本分区回应什么 | 如何回应 | 不回应什么 |
|---|---|---|---|
| **第 1 步：机制/数学是否成立——设计在什么假设下自洽；哪些假设要实验检验** | 给出**假设集与自洽边界**：哪些式子/口径在代码上成立（T4/T7/T8 的边界）、哪些必须实验（T1/T3/T6）、哪些不成立（T5） | 每条带 `code_anchor`（现行代码事实）与 `trace_anchor`（B0 待采字段），把"自洽"与"可检验"分开 | 不回答"真实覆盖率"；不把合约常量当产品事实 |
| **第 3 步：数学构思实验后有没有问题、理论要修什么** | 给出**逐条处置表**（保留/修正/删除/当前不可判定）+ **falsifier**，直接供主 MD 的 `RD_THEORY.md` 采用 | 8 条齐全；每条 falsifier 均为**可观测**证据（trace 字段 / 报告行 / 代码路径），不是立场 | 不做实验（未授权）；不替 L4/L5 选 arm 或分类 |

> 与 `RD_DESIGN.md §〇` 的映射一致性：本表即其第 1/3 行主产物 `RD_THEORY.md` 的**证据表内核**；claim 级别受 `RD_DESIGN.md §一` 约束，最高 `model-conditional`。

---

## 残差 / 缺口（不越界，交 group lead 整合）

1. **T1 无法在 Rd 内闭合**：`request ↔ window` 映射依赖 B0 采集（L1 域）；本表只能给 falsifier，不能给判定。→ 主 MD 需在 S2 依赖图中把「T1 判定」挂在 B0 之后。
2. **C9/C10 未自证**：`cui/session_leg.py`、`cui/core/rollback.py` 未自读（L2 域）；本表引用 C9/C10 的地方仅作**边界声明**，不作证据。→ 请 L2 叶在 `L2_rollback.md` 举证，主 MD 去重时以 L2 为准。
3. **`producer.py:170` 的注释「=回合边界」是潜在误导源**：它不是代码事实（无 request 关联），但有被下游（报告/规格）误引的风险。→ 建议主 MD 在 S2/S12 显式点名，或交 L1 在 B0 字段说明中澄清（不改代码，只改文档口径）。
4. **Q 的算法层细节未审**：`_ALGORITHMS` 五算法（`v1-naive-risk-mid` … `v5-eb-kde`）的标定口径、`DEGRADED_NEUTRAL_Q` 的取值语义、`make_policy_inputs` 的特征白名单未被本叶逐条审计（属 L4 的 q 条件 arm 与 L1 的 feature provenance 交界）。→ 本表只判"horizon 缺失 + 未接线"，不判算法优劣。
5. **RCE-10 的 n=6**：`total_loss` 的样本量极小（`RC_REPORT.md:75`），本行"删除"的强度依赖 E2E 构造；若未来有真实 total_loss 注入，应作为**新 episode** 复判（不得静默改写本表）。
6. **H 人因未跑**：`RC_REPORT.md:125`（`NOT_RUN/未验证`）；对理论表的直接影响 = "人类回合"这一构念本身缺外部效度证据。→ 不并入 T1，但要求主 MD 在风险节提示。
7. **阈值与样本量**：本表不设任何数值阈值（T4/T6 的 `ρ_max`/`ε_fp` 等归 R0 人类冻结）；`RD_DESIGN.md §十-3/-7` 的未决项沿用，不在本叶裁。

---

## 证据索引（本域）

| 内容 | 路径:行 |
|---|---|
| 五时点常量 | `modules/模块14_崔判官系统/cui_contract.py:36-43` |
| `speculative_checkpoints` 无消费者 | `cui_contract.py:220-228` |
| `record_timepoint`（产品不调用） | `cui/compat.py:246-263` |
| `density` 只校验/派生 | `cui/core/policy.py:103-151`, `:171-175` |
| `checkpoint` 显式调用、无密度循环 | `cui/core/runtime.py:1110-1134`, `:1136-1198` |
| `coverage` 由 `q_event/q_write/q_effect` 水位分类 | `cui/core/coverage.py:34-57`, `cui/core/runtime.py:1160-1169` |
| `estimate_q` 单步、无 horizon、无调用 | `cui_calibration.py:572-635`；grep 全仓 1 命中 |
| producer turn = checkpoint 粒度 | `cui/producer.py:17-20` |
| 窗口定界（idle/terminal/status） | `cui/producer.py:165-183`, `:434-435` |
| `trigger_id=turn:<session>:<n>` | `cui/producer.py:722-723` |
| 断连 → 至少 partial | `cui/producer.py:440-451` |
| opencode `pre_exec` / prokaryon 仅 post | `cui/producer.py:120-129`, `:184-189` |
| 无「中点」概念（grep 0） | `grep` 关键词 `turn_mid` / `midpoint` / `回合中点` @ `modules/模块14_崔判官系统/**.py` |
| G1 两项 FAIL + 三项 NOT_ALIGNABLE | `test_reports/f38/rc_20261119/RC_REPORT.md:93-98` |
| 重加权失败 / G1 未闭合的限制 | `test_reports/f38/rc_20261119/RC_REPORT.md:121-133` |
| A1 中点 / A2 触发的模拟构造 | `test_reports/f38/rc_20261119/RC_REPORT.md:58-67` |
| total_loss 0/0 与 RCE-10 | `test_reports/f38/rc_20261119/RC_REPORT.md:69-79`, `:81-89` |
| 冻结列名 / 8 条覆盖要求 | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md:113-117` |
| 理论假设的两位代表立场 | `RD_DESIGN_lelouch-a.md:122-145`；`RD_DESIGN_schneizel-b.md:72-87` |
| 共识/未决（不选产品 d、五时点不当已接） | `RD_DESIGN.md:70-83`, `:157-178` |

---

## 给 group lead 的「R3 要点」压缩段（供主 MD S5 使用）

- **表已齐 8 行**，列名逐字符合 `_SHARED_SCHEMA.md §五.3`；**分布 = 保留 1（T6 G1）/ 修正 4（T2 决策单位、T3 q horizon、T4 density、T7 五时点）/ 删除 2（T5 causal、T8 total_loss）/ 当前不可判定 1（T1 turn 映射）**。
- **可写进主 MD 的确定性边界**（有代码/报告锚，可直接引用）：① 五时点未接（`cui_contract.py:36-43` + `producer.py` 无 timepoint）；② density 不调度（`policy.py:103-151` + `runtime.py:1110-1198`）；③ 无回合中点（grep 0 + `RC_REPORT:66-67`）；④ q 无 horizon 且未接线（`cui_calibration.py:572-635` + grep 1）；⑤ 配对 replay 非因果（无 propensity）；⑥ total_loss 不可救（`RC_REPORT:73-89`）。
- **唯一悬空关键假设 = T1**：`request ↔ window` 映射未测，`d` 不可测；`d=5/d=10/d=1` 一律不进产品默认（对齐 §三-1）。B0 落库前，T1 在 S2 依赖图中必须挂在 L1 之后。
- **三条对 S2/S7 的硬约束**：S1 若含五时点 → `wiring=not_wired`；S4/q → `UNDECIDABLE`（除非 T3 的 horizon 与校准先解）；S7 的 `causal` 列**单列留空**（不得由 S3 的"同密度随机"充填）。
- **两处需主 MD 去重/澄清**：① `producer.py:170` 注释「=回合边界」是注释级过度声称（请 L1 在 B0 字段说明中澄清，不改代码）；② C9/C10 本叶未自证，主 MD 以 L2 叶为准，勿把本表引用当独立证据。
- **未闭合项（不写成红/绿）**：T1（`当前不可判定`）、q 生产可用性（`当前不可判定`）、H 人因（`NOT_RUN`）、正式样本量（`当前不可判定`，R0 预注册）。
