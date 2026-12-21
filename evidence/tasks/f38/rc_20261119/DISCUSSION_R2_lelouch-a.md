# DISCUSSION_R2_lelouch-a — 从实际接线重开（结构 / 理论 / 认识论）

> **Episode**：M4-RC-20261120-R2（引用旧 `DISCUSSION_M4.md`，不改写旧结论）
> **代表**：lelouch-a（权威支线代表，结构/理论/认识论）｜**本节点**：只读复核 + 立场
> **边界**：只读分析；只写本文件；不改代码 / 测试 / 证据 / PREREG；不跑测试；不重启进程；不碰共享端口。
> **输入（已自行复核）**：`DISCUSSION_M4_R2.md`；`cui/producer.py`；`cui/core/runtime.py`；`cui_contract.py`；`cui/core/policy.py`；`cui_calibration.py`；`u0_cui_producer.py`；`cui_validation.py`；`cui/session_leg.py`；`cui/compat.py`；`track_a/runtime.py`；`cui_host.py`；`test_reports/f38/h0_calibration_20261116/{DESIGN.md,SUMMARY.md}`；`RC_REPORT.md` / `RC_ALIGN.md` / `RC_OFFLINE.md` / `RC_E2E.md`（只读，知其为模型假设）。
> **谈判状态**：本节点**未读到** `DISCUSSION_R2_schneizel-b.md`（当前不存在）。以下只代表 lelouch-a，不代对方表态；W1–W7 待其 R2 回应后逐条协商。

**一句话结论（先行）**：产品主路径的真实接线是 **`session.idle/terminal` 窗口 → `runtime.checkpoint`**；**没有 scheduler、没有 per-step 决策点、没有人类回合映射**。五时点有 API/合约但产品 producer 未接；`q` 只有单步定义、其输入特征在 product 侧没有生产者；`density/explore_budget/risk_gain` 只做校验/持久化/展示，不驱动调度。Rc 的 d/A1/A2 只能作为**模型内策略比较**；下一轮 P0 应是**最小决策点 + 影子观测闭环**，不是选 d。

> **撤回声明（先读）**：我上一轮的 `d=5` / `d=10` / `d=1+A1` / `A2` **产品建议全部撤回**，不再作为产品默认、下一轮 P0、文案或验收依据。原因：这些建议把 Rc 的"回合中点/每回合 1 点/q 触发"当成可实现策略，而实际产品没有 scheduler、没有中点、q 未接线（见 C1–C10）。本文件不再提任何"产品默认 d"。
>
> **旧 episode 的 P0=B（opaque_bash/watcher；与 W6 的 B『真实 trace+G1』不是同一项）也撤回为产品 P0**；保留的只是代码事实：bash 写会让 coverage 降为 `partial`（`producer.py:488-491, 757-764`），这是真实降级，不是模型假设。是否修、何时修，由接线/测量结果决定，不由 Rc 的 `p_turn=0.875` 决定。

---

## 〇、三项纪律召回记录（节点 R1–R3）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R1 | 备锚 / 读议程 | 我是 lelouch-a；执行 §三 七项授权 + §四 节点 1（检测）；单写面 = 本文件 | 角色 = 对方支线（卡 4）；执行 **I-1 锚点先行**、**I-5 逐条**、**I-6 不静默** | 角色 = 中层（权威代表）；读 `references/middle-layer.md`；只读 + 单写面 | 议程基线 / 本文件 §〇 |
| R2 | 代码复核 | 我是 lelouch-a；执行 §四 节点 2（备锚）+ 代码只读复核；不越权改代码 | 卡 4：阅读锚点 → 逐条 确认/修正/否决；**沉默 ≠ 同意** | middle-layer「冻结口径 / 整合」；本节点 = C1–C10 复核 | 本文件 §一 |
| R3 | 形成立场 | 我是 lelouch-a；执行 §四 节点 4（协商）；逐条写 W1–W7，不代对方 | 卡 4：回应节；对未达项单列 | middle-layer「残差 / 三值状态」；本节点 = W1–W7 + 方案 | 本文件 §二–§六 |

> 收口召回在文末 R4 重报；未点名 = 未执行。

---

## 一、代码复核表（C1–C10：我读了什么 / 是否成立 / 证据行号）

> 复核方法：逐文件读原文 + 全 `modules/**/*.py` grep 关键符号；不引用议程结论代替代码。行号以当前工作区为准。

| # | 我读了什么 | 判定 | 证据（行号 / grep） | 备注 / 修正 |
|---|---|---|---|---|
| **C1** | `cui_calibration.py:1–90, 561–635`；全仓 grep `estimate_q` | **成立** | `cui_calibration.py:572` 只有 def；grep 全 `modules/**/*.py` 仅此一处；`producer.py` / `runtime.py` / `u0_cui_producer.py` 无 import | 不只是"没调用"：它的输入特征（`risk_mid`/`r_hat`/`n_samples`）在 product 侧也**没有生产者**（见 W3） |
| **C2** | `cui_contract.py:197–228`；grep `speculative_checkpoints` | **成立（语义补充）** | `cui_contract.py:220–225`：`extra = sorted(mandatory_set - set(baseline))`；`:225` 写入 `speculative_checkpoints`；grep 仅此一处 | 这里的 "speculative" = **额外 mandatory 名字**，不是 q 触发的投机点；无消费者 |
| **C3** | `cui/core/policy.py` 全份；`cui/adapters/eurekaagent/settings.py:260–385`；`cui_host.py:160–215`；grep `density` in `runtime.py` | **成立** | `policy.py:41–52` density↔D；`:103–175` validate/derive；`settings.py:367–375` 持久化 theta；`cui_host.py:192–215` 只是 `coverage_probability`（LogNormal μ=7.20/σ=1.90, n=764）展示；`runtime.py:49` 仅 import `validate_theta` | density 是**设置/展示**参数；realized density 没有测量，也没有调度 |
| **C4** | `cui/core/runtime.py:1110–1198`；grep `should_checkpoint` / `maybe_checkpoint` / `scheduler` | **成立** | `runtime.py:1110–1134` public `checkpoint`；`:1136–1198` `_checkpoint_locked`；唯一 **product producer** 调用 `producer.py:813`；无 `should_checkpoint`/`maybe_checkpoint`；只有 `RetentionScheduler`（`retention.py:144`，与调度无关） | `checkpoint` 是显式调用，closure-gated；没有自动策略循环 |
| **C5** | `producer.py:17–20, 118–219, 415–438, 692–755, 722–723` | **成立（注释有张力）** | `:17–20` 明写"turn 语义 = checkpoint 粒度（降级语义）…不是内核会话回合"；`:434–435` idle → `_finalize`；`:722–723` `trigger="turn:<session>:<n>"` | `normalize_event` 把 `session.terminal`/`session.status idle` 也映射为 `kind=idle`（`:165–183`）；`:170` 注释写"session.terminal = 回合边界"，与顶部文档"不是 human turn"存在**措辞歧义**（"回合"在两个语境里所指不同）——**事实成立，注释需统一** |
| **C6** | `cui_contract.py:36–43`；`cui_host.py:135–157`；`track_a/five_tp.py:1–110` | **成立** | `cui_contract.py:36–42` 五个名字；`normalize_event` 无 Geass/Homura/GN-004 事件；五时点只是合约/host builder | 五时点是**治理边界名字**，不是 producer 事件；没有"人类回合"事件 |
| **C7** | `cui/compat.py:246–263`；`track_a/runtime.py:270–289`；`cui_host.py:135–157`；grep `record_timepoint` | **成立（附定义位置说明）** | `record_timepoint` 的**定义**在 `compat.py:246–263`（deprecated shim）与 `track_a/runtime.py:270–289`（legacy track）；**调用点**只有 `test_wp2_checkpoint_rollback.py:214`、`test_wp2_scope_coexist.py:196`；`producer.py` **无定义、无调用** | 议程 C7 的"只在测试里调用；产品 producer 不走五时点"**成立**。补充：定义在 legacy/compat，不在产品 producer；`cui_host.five_timepoint` 只是 builder，不是 producer。迁移测试把 `cui_host/track_a/track_b` 列为 `legacy_production_modules`（`tests/test_cui_perf_migration.py:1094`） |
| **C8** | `u0_cui_producer.py:1–22, 127–207, 208–283`；`producer.py:415–438` | **成立** | `_consume`/`_feed_frame` → `producer.feed`；idle → finalize；`_drain`/`_poll_terminals` 做 terminal backfill | 产品主路径 = bridge SSE + producer；无 scheduler、无 q |
| **C9** | `RC_ALIGN.md` §1/§二/§四；`RC_E2E.md` §7；代码路径 `u0_cui_producer` → `cui.producer` | **成立** | E = 真实 CUI + 合成 real replay；G1 核心失败（tools D=0.714 / 比 0.429；checkpoint D=0.953 / 15.93；ESS=40.8 / 可达 0.1922）；E n=1/场景，L1 replay | G1 是 offline ↔ E 夹具，不是 offline ↔ 生产 |
| **C10** | `producer.py:118–219`（无 midpoint）；`RC_PREREG.md`/`RC_OFFLINE.md`（A1 midpoint / A2 q trigger） | **成立** | `normalize_event` 只有 `idle` / `tool` / `other`；**没有 turn_start / turn_mid 事件**；唯一 turn 级事件是 idle（回合末） | A1"每回合中点"是模拟构造，**无可实现对应物**；A2 的"q 触发中点"同样；A2 若改到 per-tool-event，是**另一个策略**，不是 Rc 的 A2 |

**复核结论**：C1–C10 的**主体事实全部成立**。需要两处**语义补充**（不是推翻）：**C7** 补充"定义在 legacy/compat，调用点只有测试，产品 producer 不定义也不调用"；**C2** 补充"speculative"是额外 mandatory 名字，不是 q 触发点。C5 的注释歧义不改变事实，但应在报告里统一措辞。

---

## 二、W1–W7 逐条立场

### W1 — 实际接线图：现在到底有什么？

**立场：同意主体结论（C1–C10），附 C7 定义位置说明与 C2 语义补充。**

**真实链路（产品主路径）**
1. 桥 `GET /api/event` → `u0_cui_producer._consume` / `_feed_frame`（`u0_cui_producer.py:127–207`）→ `producer.feed(raw)`（`:202`）。
2. `normalize_event`（`producer.py:118–219`）：`session.idle` → `kind=idle`；`session.terminal` / `session.status idle/terminal` → `idle`；`tool.call` / `tool.result` / `part.type=tool` → `kind=tool`。
3. `feed`（`:415–438`）：`idle` → `_finalize(reason="session.idle")`；`tool` → `_observe_tool`（只进缓冲，不 publish）。
4. `_finalize`（`:692–755`）→ `_publish`（`:766–870`）→ 新建 runtime → `runtime.ingest(fs.change…)` × N → `runtime.checkpoint(trigger_id="turn:<session>:<n>", coverage)`（`:813`）→ `runtime.close()`。
5. 断连 / 超时 → `mark_disconnected`（`:440–451`）→ 至少 `partial` 发布，绝不 `complete`。

**接线状态表**

| 组件 | 状态 | 证据 |
|---|---|---|
| 桥 SSE → `u0_cui_producer` → `producer.feed` | **已接** | `u0_cui_producer.py:127–207`；`producer.py:415–438` |
| `session.idle` / `session.terminal` / `session.status idle` → checkpoint | **已接；唯一 checkpoint 触发** | `producer.py:165–183, 434–435` |
| tool 事件（write/edit/bash） | **已接为"观测/缓冲"**；不是决策点 | `producer.py:482–535`；不调用 `checkpoint` |
| `runtime.checkpoint` | **已接；显式调用** | `runtime.py:1110–1134`；`producer.py:813` |
| 五时点（Geass/Homura/GN-004） | **有 API/合约，产品 producer 未接** | `cui_contract.py:36–43`；`cui_host.py:135–157`（builder）；`compat.py:246–263`（legacy publish）；`producer.py` 无调用 |
| turn 窗口 | **已接，但语义 = session.idle 窗口，不是人类回合** | `producer.py:17–20, 722–723` |
| q 模块 | **完全未接** | `cui_calibration.py:572` 只有 def；无 import/call；输入特征无产品生产者 |
| `density` / `explore_budget` / `risk_gain` | **仅校验/派生/持久化/展示；未用于调度** | `policy.py:41–52, 103–175`；`settings.py:367–375`；`cui_host.py:192–215`；`runtime.py` 无调度使用 |
| `speculative_checkpoints` | **仅派生；无消费者** | `cui_contract.py:220–225`；grep 仅此一处 |
| scheduler / `should_checkpoint` / `maybe_checkpoint` | **不存在** | grep 无；`runtime.checkpoint` 显式（C4） |

**结论**：当前 checkpoint 的决策单位是 **`session.idle/terminal` 窗口**（有变更即发布一个 `turn:<session>:<n>`）；它**不是** agent step，**不是** tool event，**不是**人类回合。人类回合不在产品路径里。

**可让与**：C7 的结论不需要改，只需补充"定义在 legacy/compat、调用点只有测试、产品 producer 不定义不调用"；C2 的 "speculative" 语义补充为"额外 mandatory 名字"。
**不可让**：把 `session.idle` 说成人类回合；把五时点说成已接；把 q 说成已接；把 density 说成已调度。

---

### W2 — 决策单位与损失单位：不要"回合中点"

**立场：同意"分离原则"；反对把 Rc 的 d 直接套产品。**

**分离原则（成立）**
- 策略应作用在**可观测 filtration** `F_t^obs`：tool 事件、写量、bash 是否出现、错误、距上次 checkpoint 的时间、dirty 路径数等。
- 损失 `L = turn_id(onset) − turn_id(last safe point)` 是**评价侧的粗分割**；策略不必观测 `turn_id`，但评价者必须能算。
- 因此：**决策单位 = step/tool event；损失单位 = 人类回合 d**，二者可以不同；Rc 把二者都压成"回合中点/回合边界"，这是模型构造，不是产品事实。

**产品现实（反对直接套 d）**
1. `session.idle` 是**内核会话终态**，不是人类回合；`producer.py:17–20` 明写"不是内核会话回合（prompt→assistant）语义"。
2. 产品没有 `turn_start` / `turn_mid` 事件（C10）；唯一的 turn 级事件是 idle（回合末）。人类请求 → `session.idle` 的映射**未知**（一个 human request 可能产生多个 session.idle——主会话 + 子代理会话；一个 session.idle 也可能跨多个 human request；**这是推断，待生产数据验证**）。
3. **session-state 也没有接**：`cui/session_leg.py:1–15, 37–72` 的 `UnwiredSessionLegExecutor` 明确返回 `partial`；artifact checkpoint 只覆盖文件，不覆盖 messages/parts。人类回合的损失包含会话状态，产品目前不能完整回滚它。
4. 所以 `d` 在**人类回合**这个单位上**当前不可判定**：没有 turn segmenter，没有 session-leg，没有生产映射数据。把 Rc 的 `d=1/d=10` 直接套产品 = 把模型假设当产品现状。

**结论**：分离原则**成立**；但必须补 **turn segmenter**（human prompt → turn_id）与 **session-leg rollback**（或明确把损失单位改成 artifact-only，不再叫 human turn）。在两者缺一时，`d` 不可测量；策略只能先按 **step / time / session.idle window** 评价。

**可让与**：若产品明确把损失单位定义为"artifact 写集 + 时间窗"而非 human turn，则不需要 session-leg；但那就不能叫 `d`（human turns），也不能引用 Rc 的 d 曲线。
**不可让**：用 `session.idle` 冒充 human turn；用"回合中点"作可实现决策点；把 Rc 的 d 直接写进产品验收。

---

### W3 — q 怎么得、怎么收敛

**立场：有条件同意诊断。q 的问题比"未接线"更深：它的输入特征没有产品生产者；它的校准是 mock 设计的解码器，不是生产后验。**

**代码事实**
- `estimate_q` 只有定义（`cui_calibration.py:572–635`），无 import/call（C1）。
- `state` 只做 **固定权重 logit 混合** `q = σ((1−w)·logit(q_raw) + w·logit(q_prev))`（`:618–627`）；**没有参数更新、没有漂移处理、没有延迟标签/删失处理**。
- `DEGRADED_NEUTRAL_Q=0.5` 是缺失特征的回退（`:53, 555–557`），**不是先验 q0**。
- 输入白名单是 `POLICY_FEATURE_KEYS`（`cui_validation.py:30–46`）：`risk_lower/risk_hat/risk_upper/risk_mid/density/d_hours/r_hat/regret_hat/cost_hat/coverage_bits/capability_bits/seq/n_samples`。这是**风险摘要向量**，不是 producer 的原始 tool/write/bash/error/time 特征；product 侧**没有** `risk_mid`/`r_hat`/`n_samples` 的生产者（grep 只在 estimator 里出现）。
- docstring 明写：v3 是 **"a generative decoder of the calibration design's discrete support, not a generic deployable estimator"**（`:26–33`）；校准 harness 在 product 外（`test_reports/f38/h0_calibration_20261116/`，`:35–38`）。
- H0 `DESIGN.md:25` 的诚实边界：mock 的"审计检出携带信号"是**编码的假设**；corr 高只证明"在该假设下恢复 latent 排序"，**不是**真实 q 与真实 p_true 相关。
- 更关键：mock 的 `density` / `d_hours` 是**由 p_true 生成**的（`DESIGN.md:44–46`：`density=exp(0.90·z+N(0,1))`，`d_hours=exp(N(3.2,0.6)+0.20·z)`，`z=(logit(p_true)+2.5)/3`）。它们通过 key 级泄漏检查，但**分布上携带真值信息**；info ceiling 审计-only 0.6197 / 含上下文 0.7082（`DESIGN.md:113`）。在产品里，`density` 是**用户旋钮**，`d_hours` 是由它派生的显示值，**不是**风险信号。→ **construct validity 问题**：mock 的"可观测特征"里混入了产品不存在的真值通道。
- `a6_isolation_report` 明写：**A6 truth-isolation 未接到 live decision path**；静态 bench 不是 closure evidence（`cui_validation.py:129–150`）。所以"truth-isolated"是**函数级**属性，不是 live-path 保证。

**最小闭环缺什么（按依赖顺序）**
1. **Feature builder**：live tool event → 策略特征；要么扩白名单加入原始 `tool_kind/write_bytes/bash_seen/error/time_since_checkpoint/dirty_paths`，要么建一个 risk summarizer 产出 `risk_*`。**当前两者都没有。**
2. **先验 q0**：历史 trace / 独立校准集 / 专家先验；当前没有定义（0.5 只是 degraded fallback）。
3. **在线更新**：Bayesian posterior / EB / online logistic；当前只有固定权重 blend，**没有参数更新**。
4. **收敛判据**：Brier / ECE / AUC / 后验集中度 / regret；当前 product 无在线判据；H0 只有 held-out corr/AUC。
5. **策略消费者**：一个 `should_checkpoint(q, budget, cost)` 调用点；当前没有。
6. **标签协议**：灾变 onset 稀有且延迟；需要定义"何时算灾、何时打标、删失怎么处理"；当前没有。
7. **live 泄漏闸门**：在 feature builder 与 q 入口做 fail-closed 的 `assert_no_truth_leakage`，并记录 feature provenance；当前 A6 未接。

**结论**：q 不是"接一根线"就能用；它需要 **feature pipeline + prior + online update + convergence + consumer + labeling + live gate** 七件套。在此之前，q 是库函数，不是策略组件；H0 的 corr 只能作为"mock 假设下的管线可复现性"，不能作为生产 q 的有效性。

**可让与**：q 的 key-level truth isolation 是好的基础；H0 的 mock 可作为"管线可跑通"的组件证据。
**不可让**：把 q 叫"已校准"；用 mock 的 corr/AUC 作生产证据；把 `density` 当风险特征（它在产品里是用户旋钮）；在 live path 未接 A6 的情况下声称"策略只看可观测特征"。

---

### W4 — 策略与密度：不要预设"每回合 1 点"

**立场：同意"密度应是策略涌现、不是先验"；反对 A1 的可实现性。**

**策略形式**
- 当前产品没有策略：唯一规则是 **session.idle + 有变更 → 发布**。`density` 是设置/展示，不是策略输出（C3）。
- 可实现的策略形式（按优先级）：
  1. **约束优化**：`max_π E[coverage@d] s.t. E[density] ≤ ρ_max, P(false_protection) = 0`；在线实现为阈值 `q>τ` 或随机化 `π(q,budget,cost)`。
  2. **阈值**：`q>τ` 最简；需要校准 q；无预算保证。
  3. **概率/预算序贯**：`π(q,budget,cost)` 可按预算自适应；需要成本模型与随机化（也为 IPS 提供 propensity）。
  4. **bandit**：不是第一代；灾变稀有、方差大、regret 难估。
- 目标函数：**约束形式为主**，`coverage − λ·cost` 是其对偶；报告 Pareto 前沿（coverage vs density/cost）。
- **"最优密度" = 约束问题的 argmax**，是策略的**涌现结果**，不是先验参数。当前 `density` 应重新解释为 **`ρ_max`（用户/预算参数）**，不是 realized density。

**A1 / A2 的可实现性**
- **A1"每回合 1 点（回合中点）"**：产品没有 `turn_mid` 事件（C10）；没有 turn segmenter；所以 **A1 没有可实现对应物**。最接近的可实现物是"在某个 tool event 的确定性 offset 打点"，那是**另一个策略**，不是 A1；它需要自己的预注册与评估。
- **A2"q 触发补点"**：概念上可在 **per-tool-event** 上实现（q 过阈 → 决定是否 checkpoint），但它不是"中点触发"；且 q 未接线、未生产校准（W3）。Rc 的 0.358 触发率是**模型参数**，不是产品策略。

**结论**：策略应先定义为 **per-step 决策 + 约束优化**；密度是输出，不是输入。A1 不可实现；A2 可重定义为 per-step q 策略，但不是 Rc 的 A2。旧 d/arm 数字不得作产品默认。

**可让与**：如果产品接受"确定性 per-tool-event 打点"，可作为 A1 的替代实验，但必须重新命名、重新预注册，不得叫"每回合中点"。
**不可让**：把 `density` 当策略输出；把 A1 的中点当可实现决策点；把 Rc 的 6/7 点/回合当产品密度。

---

### W5 — 因果、在线、预算受限的评估

**立场：有条件同意"只看可观测特征"；反对在当前日志上声称 IPS/DR 可行。**

**可观测特征**
- `estimate_q` 做了 key-level 泄漏检查（`cui_calibration.py:611–614`；`cui_validation.py:77–92`），这是必要条件。
- 但 `a6_isolation_report` 明写：**A6 未接 live decision path**；静态 bench 不是 closure evidence（`cui_validation.py:129–150`）。所以 "policy only sees observable features" 目前是**函数级**承诺，不是 live-path 保证。
- 另外，mock 的 `density`/`d_hours` 是 p_true 条件生成的（W3），所以"可观测"在 mock 里已经**混入真值通道**；这不是 key-level 泄漏能抓到的。**construct validity 必须先解**。

**因果/反事实**
- 当前产品策略是**确定性的**（idle 窗口**有变更才发**；step 从不发）。投机动作的 propensity = **0**；没有 positivity/overlap ⇒ **IPS/DR 在当前日志上不可识别**。
- 两条合法路径：
  1. **随机化日志**：以低概率（如 5–10%）随机决定"是否在 step 打点"，记录 propensity；这样才有 overlap，IPS/DR 才成立。
  2. **模型评估**：用声明的失效模型做仿真 + 敏感性分析；明确标 `model-conditional`，不叫 causal。
- Rc 的 O-sim 是 (2)，**不是 causal-from-logs**；不能写"因果"。

**真实 trace / G1**
- 需要生产/近生产 trace：turn length、tools、write bytes、bash、checkpoint bytes；`bash` 需要 watcher/out-of-band 归因（E 当前 `bash_ratio=null`，`RC_ALIGN` §1）。
- G1 的最小可行集：这 5 个特征 + 事件类型；KS p≥0.05、中位数比 [0.70,1.43]、ESS≥200；不齐则 `model-conditional`。
- 注意：当前 G1 是 **offline ↔ E 夹具**，不是 **offline ↔ 生产**；E 是 real replay，n=1/场景。

**指标（产品门 vs 诊断）**

| 类别 | 指标 | 角色 |
|---|---|---|
| 产品门（未来） | `coverage@d` + CI；`false_protection=0`；`density≤ρ_max`；`cost≤budget`；`recovery_success` | 必须预注册 CI/阈值；`false_protection` 是硬门（假 complete 比不 checkpoint 更坏） |
| 诊断 | `calibration`（Brier/ECE/AUC）、`regret`、`trigger_rate`、`over_protection`、`q coverage` | 只作解释/调参，不作产品承诺 |

- **false protection** 特别重要：`producer.py:27–31, 757–764` 已有"宁 partial 不伪 complete"的正确原则；投机 checkpoint 必须 verify/persist 后才能计入安全点，否则 policy 会制造假安全。

**样本量**
- `当前不可判定`：没有预注册的 CI 目标与 power analysis，不能给固定 n。
- 可说的下限：O-rig 的 **≥30/类**只支持"定向注入的条件捕获率"（Wilson 低界 ~0.886 at 100%），**不足以**支持 0.90 coverage 门；coverage@d 的 n 必须由目标 CI 宽度反推。
- 真实 trace 的 n 还受**灾变稀有**限制：需要预注册"多少 trace-days + 多少注入/类 + 多少 seed"。

**结论**：可观测特征约束成立，但要**live gate + construct validity**；IPS/DR 当前不可识别，必须随机化或模型评估；Rc 是 model-based，不是 causal。指标要分产品门/诊断；样本量当前不可判定。

**可让与**：模型评估可作为第一轮（标 model-conditional）；随机化日志可作为第二轮（需要产品允许）。
**不可让**：用当前确定性日志做 IPS/DR；把 Rc O-sim 叫 causal；把 E 的 10 场景当可靠率；把 `density` 当风险特征。

---

### W6 — 下一轮 P0：接线/测量，不是选 d

**立场：P0 = A（最小决策点 + 影子观测闭环）；P1 = B（真实 trace + G1）；C 在 A+B 后；D 禁止。**

**候选排序与代价**

| 候选 | 内容 | 代价 / 风险 | 结论 |
|---|---|---|---|
| **A（P0）** | 最小决策点：per-tool-event `should_checkpoint` hook + feature builder + QPort 调用 + 决策日志 + **shadow** would-be checkpoint（私有目录，不动产品 store） | 需要改 shadow 代码；需要扩/改 feature 白名单；有 scope creep 风险；必须 feature-flag / kill switch；不改产品默认 | **P0**：没有决策点，q/density/trace 都不是"策略对象" |
| **B（P1）** | 真实/近生产 trace + watcher + G1 对齐 | 采集成本；watcher 缺失；可能拿不到生产数据 → `当前不可判定` | **P1**：可与 A 并行；若串行，A 先（B 的 trace 应包含 shadow 决策才有用） |
| **C** | 只做离线因果评估 | 没有 A 的决策点就没有 action；没有 B 的 trace 就没有外部效度；IPS 没有 propensity | **A+B 之后**；否则只是 model-based，不是 causal |
| **D** | 产品化 d 档 | 旧 d 建议已撤回；没有 human-turn 映射、没有 scheduler、没有 q；产品化 = 把模型假设变成承诺 | **禁止**（直到 A+B+C+H） |

**A 的最小内容（shadow，不改产品默认）**
1. **Decision point**：在 `producer.feed` 的 `kind=="tool"` 分支后调用 `should_checkpoint(event, buffer)`；返回 `{checkpoint, reason, q, tau}`。
2. **Feature builder**：从 tool event + buffer 生成策略特征；只允许白名单键；live `assert_no_truth_leakage` fail-closed。
3. **QPort**：调 `estimate_q`；`degraded=True` 时默认 `checkpoint=False`（保守），并记录 degraded。
4. **Decision log**：append-only JSONL；记录 features/q/tau/decision/reason/would-be paths；`turn_id=unknown` 直到 segmenter 存在。
5. **Shadow checkpoint**：只写私有 shadow data-dir（`trigger_id="spec:<session>:<n>"`），不清空产品 buffer、不动产品 store；或用 log-only 先跑。
6. **Kill switch**：feature flag/env；关闭即回到当前 idle-only 行为。

**B 的最小内容**
- trace：turn length / tools / write bytes / bash / checkpoint bytes / event type；watcher/out-of-band 归因；多日、多个 session。
- G1：KS/中位数比/ESS；不齐则 `model-conditional`。
- 与 A 的关系：B 的 trace 应同时记录 A 的 shadow 决策（否则只能评估 idle-only 策略）。

**允许再谈"默认 d / 最优密度 / 覆盖率"的条件（四段，缺一不可）**
1. **决策点存在且有日志**：per-step 决策 + 可复算；
2. **真实 trace + G1 对齐**：生产/近生产特征，核心 KS/中位数比/ESS 过；
3. **评估成立**：产品门（coverage@d CI、false_protection=0、density≤ρ_max、cost≤budget）在预注册口径下通过；若是 causal claim，还需 positivity/overlap；
4. **H 决策**：默认 d/接受度由人类 H 决定。
- 在此之前，`d` 只能是"模型内参数"，不是产品默认。

**可让与**：若人类限定"纯证据轮、不得改代码"，A 的**feature log**（从现有 tool event 提取特征）可先做；**decision log / would-be checkpoint** 需要 hook 与 shadow 发布，不能只靠现有 idle 日志。
**不可让**：P0 = 产品 d；P0 = 只做 G1 而不建决策点（它测量的是 idle-only 策略，不是 sparse 策略）；P0 = 产品化。

---

### W7 — Rc 的 claim 边界

**立场：同意撤回旧 d 建议；Rc 应重定位为"模型内压力测试 + 负接线结论"，不是产品覆盖证据。**

**Rc 可以合法写**
- **模型内**：在声明负载 × 声明失效模型下的 `C_d`、arm 对比、敏感性（S1/S2）、密度/成本；明确标 `model-conditional`。
- **机制证据**：O-rig baseline 180/180 captured+verify；4 类定向注入 `c_f=1.0`（n=30，Wilson 低界 0.886）；E 10/10 场景通过（场景级，不写可靠率）。
- **负接线结论（本轮最重要）**：产品没有 scheduler；`q` 未接线且输入特征无产品生产者；`density/explore_budget/risk_gain` 未调度；五时点有 API 但产品 producer 未接；A1 中点不可实现；G1 是 offline↔E 夹具，不是生产。
- **方法学结论**：模型内"长损失窗口下密度边际很小"是**定性观察**，不是产品默认；"A1/A2 中点不可实现"是**负结论**，可以保留。

**Rc 不能写**
- 任何"产品覆盖 / 真实九成 / 可靠率"；
- 任何"产品默认 d / 最优密度 / 用户接受度"；
- "稀疏投机已工作 / A1 是产品策略 / A2 是产品策略"；
- "五时点已接 / q 已校准 / density 已调度 / turn = human turn"；
- "Rc 是 causal"（它是 model-based）。

**旧建议处置（逐项）**

| 旧建议 | 处置 | 理由 |
|---|---|---|
| d=5 / d=10 产品默认 | **撤回** | 模型参数，不是产品默认；无 human-turn 映射；无 H |
| d=1 + A1 紧档 | **撤回** | A1 中点不可实现（C10）；"每回合 1 点"无产品对应物 |
| A2/q 候选 | **撤回为产品建议**；仅保留"per-step q 策略"作为**未来实验假设** | q 未接线、未生产校准；Rc A2 是中点构造 |
| d=5 支配 d=10 的边际论证 | **保留为模型内定性观察**（长窗口下密度边际小） | 不作为产品默认；只在模型内比较 |
| 旧 P0=B（opaque_bash/watcher） | **撤回为产品 P0**；保留代码事实（bash 写 → partial） | 旧 P0 基于 `p_turn=0.875` 的声明模型，不是产品现状 |
| 五时点/固定边界 | **保留为合约/治理要求**；不作为"已接线" | API 有，产品 producer 未接（C7） |

**技术报告重写定位（建议）**
- 标题/定位：**"Rc 回合轴：模型内压力测试 + 产品接线缺口"**，不是"产品覆盖证据"。
- 结构：① **代码现实**（实际链路；已接/未接表；C1–C10）；② **模型假设**（turn 中点、q、失效模型、类混合）；③ **模型内结果**（`C_d`、敏感性、成本）；④ **负接线结论**（no scheduler / q unwired / density unscheduled / five points not wired / A1 midpoint unrepresentable）；⑤ **下一步最小闭环**（W6 的 A/B）。
- 报告开头就写："**本报告不提供产品默认 d、产品覆盖或可靠率；这些需要 W6 的四段条件。**"

**可让与**：Rc 的模型内数值可作为"如果产品有 per-turn scheduler 和 q"的**反事实**参考；但必须标 counterfactual，不得当 product guidance。
**不可让**：把 Rc 的 d/arm 写成产品建议；把"五时点"写成已接；把"q"写成已校准；把"session.idle"写成 human turn。

---

## 三、我认为的最小接线方案（shadow，不改产品默认）

> 性质：**下一轮建议**，不是本轮执行；不改产品代码/默认；只建立"可观测 + 可评估"的最小对象。

| # | 组件 | 最小内容 | 证据 / 约束 |
|---|---|---|---|
| 1 | **Decision point** | 在 `producer.feed` 的 `kind=="tool"` 分支后调用 `should_checkpoint(event, buffer)`；返回 `{checkpoint, reason, q, tau}` | 当前 `feed` 只在 idle 发布（`producer.py:415–438`）；这是新增 hook，不改 idle 语义 |
| 2 | **Feature builder** | live tool event → 策略特征；只允许白名单键；扩白名单需单独评审（当前白名单是风险摘要，不是原始事件特征） | `cui_validation.py:30–46`；扩白名单 = 契约变更，须留痕 |
| 3 | **QPort** | 调 `estimate_q`；`degraded=True` → `checkpoint=False`；记录 q/degraded/keys_read | `cui_calibration.py:572–635`；保守回退避免假保护 |
| 4 | **Decision log** | append-only JSONL：ts/session/event_seq/features/q/tau/decision/reason/would-be paths；`turn_id=unknown` | 不写产品 store；私有证据目录 |
| 5 | **Shadow checkpoint** | 只写私有 shadow data-dir（`trigger_id="spec:<session>:<n>"`）；不清产品 buffer；不动产品 store | 若只 log 不 publish，则只能评估决策分布，不能评估 coverage；二选一需人类定 |
| 6 | **Live leakage gate** | feature builder + q 入口 fail-closed `assert_no_truth_leakage`；记录 feature provenance | 补 `a6_isolation_report` 的"未接 live path"缺口（`cui_validation.py:129–150`） |
| 7 | **Kill switch** | feature flag / env；关闭即回 idle-only | 影子路径不得成为隐式产品默认 |
| 8 | **Turn segmenter（可选，W2 前置）** | 若 bridge 有 human prompt 事件，映射 `turn_id`；否则 `turn_id=unknown`，不伪造 | 没有它，`d` 不可测量；只能按 step/time/session.idle 评价 |

**明确不做**：不改 idle 触发语义；不改 `runtime.checkpoint` 公式；不改 PREREG；不把 shadow 结果写进产品账本；不设产品默认 d。

---

## 四、最小评估方案

| # | 步骤 | 产物 | 判据 / 备注 |
|---|---|---|---|
| 1 | **Shadow trace**（多日、真实 dev） | 决策日志：trigger rate、q 分布、density 分布、degraded 率 | 只评估"策略会做什么"；不改产品行为 |
| 2 | **Shadow disaster injection** | 在 shadow store 上注入 Rc 的灾类（crash / storage window / silent corruption / event loss） | 测 `coverage@d`（d 的单位见 W2）、`false_protection`、`recovery_success`；n 由预注册 CI 决定 |
| 3 | **G1 对齐** | 生产/近生产特征 + watcher（bash） | KS p≥0.05、中位数比 [0.70,1.43]、ESS≥200；不齐 → `model-conditional` |
| 4 | **因果** | 若随机化：propensity + IPS/DR；若确定性：model-based + 敏感性 | 没有 positivity/overlap 不得写 causal；Rc O-sim 是 model-based |
| 5 | **指标** | 产品门：coverage@d CI、false_protection=0、density≤ρ_max、cost≤budget；诊断：Brier/ECE/AUC、regret、trigger_rate、over_protection | `false_protection` 是硬门；假 complete 比不 checkpoint 更坏 |
| 6 | **样本量** | 预注册 CI 目标 + power analysis | `当前不可判定`；≥30/类只支持条件捕获，不支持 0.90 coverage 门 |

**再谈默认 d / 最优密度的四段条件**（同 W6）：决策点有日志 + 真实 trace/G1 + 评估成立（含 false_protection=0）+ H 决策。缺一不可。

---

## 五、共识候选 / 未决 / 当前不可判定

**共识候选（仅 lelouch-a 建议，待 schneizel-b 逐条确认；沉默 ≠ 同意）**
1. C1–C10 主体成立；C7 结论成立（补充"定义在 legacy/compat、调用点只有测试、产品 producer 不定义不调用"）；C2 语义补充"额外 mandatory 名字，不是 q 触发"。
2. 产品主路径的 checkpoint 决策单位 = `session.idle/terminal` 窗口；不是 human turn；不是 step。
3. 没有 scheduler；q 未接线；density 未调度；五时点未接产品 producer；A1 中点不可实现。
4. 旧 d/arm 产品建议全部撤回；只保留模型内比较与负结论。
5. 下一轮 P0 = A（最小决策点 + 影子观测闭环）；P1 = B（真实 trace + G1）；C 在 A+B 后；D 禁止。
6. 任何 causal 结论必须满足 positivity/overlap；当前确定性日志不支持 IPS/DR；Rc O-sim 是 model-based。
7. `d` 在 human-turn 映射与 session-leg 未接前不可测量；不得用 `session.idle` 冒充 human turn。

**未决 / 当前不可判定**
- **U1**：human turn ↔ `session.idle` 的映射无数据；`d` 的人类回合单位不可测量。
- **U2**：q 的生产有效性不可判定；H0 mock 的 `density/d_hours` 是 p_true 条件生成，product 侧无 feature builder。
- **U3**：A6 live truth isolation 未接；静态 bench 不是 closure evidence。
- **U4**：IPS/DR 在确定性日志上不可识别（无 propensity/overlap）。
- **U5**：coverage@d 的样本量无 power analysis；`当前不可判定`。
- **U6**：产品 "turn" 是 per-prompt 还是 per-session 未定；生产映射未知。

---

## 六、需要 schneizel-b 回答（2–3 个）

1. **W2/W6 — 决策点是否 P0**：你是否同意"没有 per-step 决策点，就没有可评估的 sparse 策略"；若你坚持 P0=G1/trace，请说明在没有决策点的情况下，B 测量的是哪个策略对象（当前 idle-only，还是某个你假设的 scheduler）？
2. **W3 — q 的 construct validity**：你是否同意 H0 mock 的 `density`/`d_hours` 是由 `p_true` 生成（`DESIGN.md:44–46`），因此"可观测特征"里混入了产品不存在的真值通道；在没有 product feature builder 的情况下，mock 的 q 性能不能迁移为生产 q 的有效性？
3. **W5 — 因果可识别性**：你是否同意当前产品是确定性策略（投机动作 propensity=0），因此 IPS/DR 在当前日志上不可识别；要做 causal 必须先有随机化日志或明确标 model-based？

---

## 七、三项纪律召回记录（收口；R4）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R4 | 收口 / 交回 | 我是 lelouch-a；执行 §四 节点 5–6（表态 / 交回）；**不代对方表态、不越级闭合** | 卡 4：回应节已落纸；未决项单列（§五）；**I-6 不静默** | middle-layer「整合 / 残差 / 三值状态」；本节点 = 收口，**不宣称闭合** | 本文件 §一–§六 |

> 本文件只代表 lelouch-a 的结构/理论/认识论立场；schneizel-b 的 R2 立场以其自己的 `DISCUSSION_R2_schneizel-b.md` 为准（第一轮写作时该文件不存在；本轮已读到）。旧 `DISCUSSION_lelouch-a.md` 的 d/arm 产品建议已按人类指正撤回；本文件不重复旧结论，只保留"模型内比较"与"负接线结论"。

---

## 第二轮回应（R2 续接；节点 R5–R7）

> **命名说明（防混淆）**：本节 `A0-R2` / `B0-R2` 指**父中层 R2 合并提案的包名**，不是 Rc 的 A0 零投机臂，也不是旧 episode 的 B。Rc 的 A0/A1/A2 仍只作模型内引用。

### 〇、本节点三项纪律召回（R5–R6）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R5 | 读对方 / 协商 | 我是 lelouch-a；执行 §四 节点 4（协商）；读 `DISCUSSION_R2_schneizel-b.md` 全文并逐条回应，**不代对方表态** | 卡 4：回应节；**I-5 逐条**；**I-6 不静默** | middle-layer「冻结口径 / 整合」；本节点 = 合并 P0 核对 | 本文件 §A–§D |
| R6 | 合并 / 共识核对 | 我是 lelouch-a；执行 §四 节点 5（共识核对）；只确认双方**明写**的交集，不把沉默当同意 | **I-5 沉默 ≠ 同意**；逐条标注「接受 / 附条件 / 反对」 | middle-layer「残差登记 / 三值状态」；本节点 = 确认表 | 本文件 §C/§D |

> 收口召回在文末 R7 重报；未点名 = 未执行。

### A. 对父中层合并 P0 的答复

**立场：接受（有条件）。** 接受 **P0 = A0-R2 ∥ B0-R2**、**P1 = shadow q**、**P2 = paired replay / 因果评估**、**D = 产品化 d 禁止**。

**为什么接受（不是"顺序不同"）**
- A0-R2 与 B0-R2 的真实依赖是**双向 schema 依赖**，不是单向数据依赖：A0 需要 B0 的 `request/window/step` 映射来把决策对上损失单位；B0 需要 A0 的 `would_checkpoint` 决策列来让 trace 含"稀疏策略会做什么"。缺少任一侧，另一侧只能测旧 idle-only 策略。
- 共享 schema **先冻结**后，A0 可以先跑**本地字段**（`session_id/window_id/event_seq/tool_call_id` + 特征 + 决策），B0 后补 mapping/label 列；两者在 `(session_id, window_id, event_seq)` 上 join。因此**并行是合理的**，不必串行等完整 trace。
- P1 的 q 参数**必须等 B0 的标签成熟**；P2 需要 A0 的决策 + B0 的 trace + P1 的 q + shadow materialization。这个 DAG 是 `schema → (A0 ∥ B0) → P1 → P2`，与父中层提案一致。

**附条件（六条，缺一不算接受）**
1. **A0-R2 的决策相位必须按事件记录，不得统一写成 post-tool。** `producer.feed` 的 tool 分支同时处理：opencode `pending/running`（事件语义 `pre_exec`，但 SSE 送达仍是异步，不能保证 checkpoint 在副作用前完成）与 prokaryon `tool.call/result`（`post_exec`）。日志必须写 `decision_phase ∈ {pre_exec, post_exec}`；只有真正的 pre_exec **且** checkpoint 在副作用前物化，才能声称 pre-action；post_exec 只能保护**后续 step**。若未来要 pre-action 保护，必须另加同步宿主 hook，不在 A0-R2。
2. **A0-R2 不发真 checkpoint；P2 必须补 shadow materialization。** 只 log 决策，只能评估 trigger rate / 决策分布，不能评估 coverage / false_protection。P2 需在私有 shadow store 物化 `would_checkpoint`（或由 A0-R2 以 `spec:<session>:<n>` 发到私有目录），否则 P2 的"覆盖"是空的。
3. **B0-R2 的数据授权/隐私是 P0 硬门。** 拿不到 opt-in/脱敏 trace → `BLOCKED`，**不得用合成 E 替代**（schneizel-b 的 W6 已写这一点，我同意）。`current-note.md` 的 2026-11-19 S5 段记 `cui-panguan 已暂停，等人类指示`；2026-11-20 顶部条目未写恢复——本 P0 只是计划，**执行态 = `BLOCKED / 未进入执行`**，需人类重启指示。
4. **共享 schema 由 group lead 先冻结**：带 `schema_version` + hash；任何字段变更 = 新版本 + A0/B0 重跑。`request_id` 可为 null；`window_id` 与 `request_id` **必须是两个字段**，不得合并。
5. **P0 的 `should_checkpoint` 不使用 q。** P0 用透明 heuristic/stub（或 no-op logger），q 是 P1；否则 A0 变成 shadow q，P1 的名分和依赖都乱了。
6. **D 禁止**：产品 d / 默认档 / 最优密度，直到 P0–P2 + H；旧 d 建议已撤回，不得回填。

**最小依赖矩阵（A0-R2 ↔ B0-R2）**

| 方向 | 必须由对方提供的字段 | 用途 | 缺失后果 |
|---|---|---|---|
| **B0 → A0** | `request_id`（可 null）+ `request_id ↔ session_id ↔ window_id ↔ [event_seq_start, event_seq_end]` 映射 | 把决策对上 loss unit；避免 idle window 冒充 human turn | 只能报 step/time，不能报 `loss_requests` / `d` |
| **B0 → A0** | `tool_phase`（pre/post）、`tool_start/end ts`、`out_of_band_write` / `bash_write_targets` | 标 `decision_phase ∈ {pre_exec, post_exec}`；判断 bash 是否真写工作区 | bash 只能按 `bash_seen` 降级，无法区分"跑了 bash"与"bash 写了工作区" |
| **B0 → A0** | `last_checkpoint_seq/ts`、`coverage`、`capability` | 计算 `time_since_checkpoint` / `dirty` / 上一点健康度 | 特征只能用本地缓冲，无法对齐已发布 checkpoint |
| **B0 → A0** | `label_horizon`、`label_status`、`outcome`（成熟/删失） | P1 的 q 标签；P2 的结果 | q 只能 shadow，不能校准 |
| **A0 → B0** | `would_checkpoint`、`reason`、`decision_phase`、`features_hash`、`dirty_paths/bytes` | 让 trace 含"稀疏策略会做什么"；P2 的 action | B0 只测旧 idle-only 策略，不能评估 sparse 策略 |
| **A0 → B0** | `window_id`、`event_seq`、`tool_call_id` | join key | 两侧无法对齐 |
| **共享** | `schema_version` + hash；join key `(session_id, window_id, event_seq)` | 冻结协议 | A0/B0 漂移，P2 不可复算 |

**我不同意的点（若父中层坚持）**：若把 A0-R2 写成"pre-action 保护"或"发真 checkpoint"，我反对；若把 B0-R2 的 trace 授权失败当成"用合成 E 替代"，我反对。除这两条外，合并 P0 可接受。

### B. 回答 schneizel-b 的三个问题

#### B1 — 是否接受 C7/C8 的限定结论（timepoint facade / producer CLI 存在，但五时点策略调用与正常产品生命周期自动托管未证）？

**接受。** 他的限定比我第一轮的"C7/C8 成立"更精确：
- **C7**：`compat.record_timepoint` facade 确实存在（`compat.py:246–263`），**能力不是完全不存在**；但全仓 `record_timepoint` 的**调用点**是测试，`compat` / `track_a` 是**定义**（facade 内部再调 `runtime.checkpoint`），产品 producer 不定义也不调用。所以"五时点策略调用未证"正确。我第一轮的"成立"是指"call sites only tests / producer doesn't call"；两者兼容。
- **C8**：独立 producer CLI 确实能消费 SSE 并发布；但**正常产品生命周期自动托管未找到**，P-3 applied 是受控跑通，不是自动启动。我接受这个区分。补充接受他的两个代码事实：`--terminal-poll` 默认 0、`--require-terminal` 默认关闭（`u0_cui_producer.py:384–389`）——所以默认路径在断连/漏 terminal 时**可能 partial 发布**，"complete"不是默认保证。
- **C6 补充**：`cui/api.py:36` 另有 `tp1..tp5` 通用名；五时点语义名与 `tp1..tp5` 的**身份映射当前不可判定**。所以 C6 应写"存在 + 身份映射未证"，不是"五时点已接"。

#### B2 — 是否接受"P0 合并 + P1 shadow q + P2 因果"的排序？若不接受，真实数据与 q 特征/参数的先后依赖如何闭合？

**接受合并 P0；不要求串行 B′→A′。** 依赖图是：
```
schema 冻结
  ├─ A0-R2（本地特征 + shadow 决策日志）──┐
  └─ B0-R2（trace + request/window/step 映射 + watcher + G1 schema）──┤
                                                                      ├─ P1 shadow q（需要 B0 标签成熟 + A0 决策列）
                                                                      └─ P2 paired replay/causal（需要 A0 决策 + B0 trace + P1 q + shadow materialization）
```
- **真实数据 → q 特征/参数的依赖**：q 的 **feature schema** 可以与 B0 同时冻结（A0 先产特征）；q 的 **参数/校准**必须等 B0 的标签成熟（灾变 onset + 删失 + 时间切分）。所以 P1 不能先于 B0 的标签，但可以先于 B0 的"全量 trace"——只要 schema 和少量 pilot 标签够。
- **A0 的日志可以先于 B0 的全量 trace**：A0 用本地字段 + `request_id=null` 先跑；B0 后补映射。这样 A0 不会空等，B0 也不会被 A0 的 q 依赖拖住。
- **B0 的授权是硬门**：如果 opt-in/隐私拿不到，A0 可以本地跑，但 **P0 不能宣称成功**；正确状态是 `BLOCKED`，且不得用合成 E 替代。这与 schneizel-b 的 W6 一致。
- **feature schema 是契约**：若为容纳 raw tool/write/bash/error/time 字段而扩 `POLICY_FEATURE_KEYS`，这是契约变更（需评审/留痕），不能由 A0 自行扩；若走 risk summarizer，则另立 schema。**冻结 schema 的最小字段集**：`schema_version, session_id, request_id?, window_id, event_seq, tool_call_id, tool_name, tool_phase, decision_phase, ts_start/ts_end, write_bytes_before/after, bash_seen, out_of_band_write, dirty_path_count, dirty_bytes, last_checkpoint_seq/ts, coverage, q?, tau?, would_checkpoint, reason, label_horizon, label_status, loss_steps, loss_seconds, loss_requests?`。`request_id` 与 `loss_requests` 可为 null；`window_id` 必有。

#### B3 — 你建议的 q 目标 horizon、损失单位、request-id 关联方案是什么？如何避免把 idle window 再当人类回合？

**（1）q 的目标 horizon：短、决策相关、可预注册。**
- 定义：`q_t = P(∃ rollback-requiring event in (t, t+H] | F_t^obs)`，不是泛称 `P(disaster)`。
- 因为 A0-R2 的决策相位按事件记录（多数为 `post_exec`；opencode `pre_exec` 也不能保证 checkpoint 在副作用前完成），`H` 的主 horizon 应是 **下一个 tool event**（`H_step=1`）；次 horizon 是 **到下一个 idle/terminal（fallback checkpoint）**（`H_window`）；两者都写进 schema，P1 报告两个 q（或一个主 + 一个敏感性）。
- **不用"下一个 human turn"作 horizon**，直到 request mapping 被验证；`H` 的单位是 **step / 秒**，不是回合。
- 标签：`label = 1` if a rollback-requiring event occurs within `(t, t+H]`; `label_status ∈ {mature, censored, unknown}`；删失原因记录；只在 mature 后更新参数。

**（2）损失单位：先 step/time，后 request。**
- 主指标：`loss_steps`（安全点到 onset 之间的 tool event 数）与 `loss_seconds`（wall time）。
- 次指标：`loss_requests`（人类请求数）——**nullable**；只有 `request_id` 映射验证后才报告。
- 产品 RPO 可用 `loss_seconds`（用户可理解）或 `loss_requests`（映射验证后）；**不得**用 `session.idle` 窗口数冒充人类回合。
- 报告必须区分：`coverage@step` / `coverage@minute`（当前可测）vs `coverage@request`（待映射）。

**（3）request-id 关联方案。**
- 当前 `normalize_event` 抽取 `session_id`（sessionID/session_id/sessionId/aggregate_id），**没有 `request_id`**；所以不能凭空造。
- 方案：
  1. **优先**：从 bridge 的 human prompt / message 事件取 `request_id`（若 envelope 有），写入事件或 producer 的旁路映射；没有则 `request_id=null`。
  2. **窗口 id**：`window_id = (session_id, window_index)`，由 producer 的 idle/terminal 窗口产生；**窗口不是回合**，只是 checkpoint 窗口。
  3. **映射表**：`request_id ↔ session_id ↔ window_id ↔ [event_seq_start, event_seq_end]`；从真实 trace 估计 `n_windows/request`、`n_tools/window`、跨 session 方差；映射未验证前，`loss_requests=null`。
  4. **join key**：`(session_id, window_id, event_seq)`；`request_id` 只作可选列。
- **避免 idle window 当人类回合**：
  - 新 schema 用 `window_id`，不再用 `turn:<session>:<n>` 作为回合；`trigger_id` 可保留 legacy 别名，但报告必须写"window"。
  - `d`（human turns）只在 `request_id` 映射验证后计算；否则报告 `loss_steps` / `loss_seconds`，并明写 `loss_requests=null`。
  - 任何 `coverage@d` 的数字都必须带 `request_id` 映射版本；没有映射 = `当前不可判定`。

### C. 合并 P0 的逐项确认表（A0-R2 / B0-R2 / P1 / P2 / D）

| 包 | 立场 | 一句话 |
|---|---|---|
| **A0-R2**（shadow `should_checkpoint` + 特征日志，不发真 checkpoint） | **附条件接受** | 条件：决策相位按事件记录（`pre_exec`/`post_exec`），不把 `post_exec` 当 pre-action；不发真 checkpoint；不用 q（P0 用 heuristic/stub）；日志含 join key；P2 需补 shadow materialization；不碰产品 store/默认。 |
| **B0-R2**（真实/opt-in trace + request/window/step 映射 + watcher/out-of-band + G1 输入 schema） | **接受（硬门）** | 条件：隐私/授权；拿不到 → `BLOCKED`，不用合成 E 替代；`--terminal-poll`/`--require-terminal` 显式；自动 lifecycle 未证；当前暂停状态 → 未进入执行。 |
| **P1 shadow q** | **附条件接受** | 只 shadow、不 actuation；q estimand/horizon 先冻结；参数/校准等 B0 标签成熟；feature builder + live leakage gate 先于 q。 |
| **P2 paired replay / 因果** | **附条件接受** | 需要 A0 决策 + B0 trace + P1 q + shadow checkpoint；无 propensity/positivity 只能 model-based / `model-conditional`，不写 causal；故障注入只在私有副本。 |
| **D 产品化 d** | **反对 / 禁止** | 直到 P0–P2 + H；旧 d 已撤回；不得用 Rc 数值回填产品默认/最优密度。 |

### D. 仍与 schneizel-b 对立的点（最多 3 条）

1. **P0 并行 vs 串行（A0-R2 ∥ B0-R2 vs B′→A′）**：我接受父中层的并行合并；他主张先 B′（真实 trace/映射/G1 输入）再 A′（shadow q）。**收敛条件**：schema 先冻结；A0 用本地字段 + `request_id=null` 先跑，B0 后补映射；若他坚持串行，我接受"B0 schema 先、A0/B0 数据并行"，但不接受"A0 必须等 B0 全量 trace"——那会把 schema 验证拖到数据采集之后。**分歧本质**：schema-first 还是 data-first；我主张 schema-first。
2. **q 的 construct validity**：他倾向把 `estimate_q` 当作可复用的 truth-isolation 外壳，重点在标定/标签；我指出 H0 mock 的 `density/d_hours` 是 **p_true 条件生成**（`DESIGN.md:44–46`），所以 mock 的"可观测特征"混入了产品不存在的真值通道，mock 的 q 性能不能迁移为生产有效性。**收敛条件**：复用 leakage guard / 算法注册 / `q_prev` 状态外壳；**不复用** mock 的 context channel 或 fitted params 作生产证据；feature builder 必须重建。
3. **A0-R2 的决策相位（已收敛，但必须写入验收）**：他明确要求"同步 pre-action hook 才能保护当前 tool"；我接受 `post_exec` 事件只能保护后续 step，`pre_exec` 事件也不自动等于 pre-action（SSE 异步，checkpoint 未必在副作用前完成）。**这不是对立，而是双方已收敛的硬条件**；若报告把 A0-R2 写成"pre-action 安全点"，我们都会反对。把它列在此处，是为了防止后续计划把它悄悄写成 pre-action。

> 其余点（C7/C8 限定、P0 merge、P1 shadow、P2 paired replay、D 禁止、loss 单位先 step/time）已在本轮收敛或仅剩表述差异；不列为对立。

### E. 收口召回（R7）

| # | 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物 / 证据落点 |
|---|---|---|---|---|---|
| R7 | 收口 / 交回 | 我是 lelouch-a；执行 §四 节点 5–6（表态 / 交回）；**不代对方表态、不越级闭合** | 卡 4：回应节已追加；未决/对立项单列（§D）；**I-6 不静默** | middle-layer「整合 / 残差 / 三值状态」；本节点 = 第二轮收口，**不宣称闭合** | 本文件 §A–§D |

> 第二轮结论：**接受父中层合并 P0（A0-R2 ∥ B0-R2）**，附六条条件；接受 C7/C8 限定；P1/P2/D 按 §C 表。剩余实质分歧只有两条（schema-first vs data-first；mock q 的 construct validity），第三条（决策相位）已收敛但必须写进 A0-R2 验收。`current-note.md` 最后显式状态 = `cui-panguan` 暂停（2026-11-19 S5 段；2026-11-20 顶部未写恢复）→ P0 执行态 `BLOCKED / 未进入执行`，需人类重启指示。
