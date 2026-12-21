# DISCUSSION_R2_schneizel-b — Rc / 稀疏投机回滚：实际接线复核

> **Episode**：M4-RC-20261120-R2｜**代表**：schneizel-b（可行性 / 反例 / 工程落地）｜**日期**：2026-11-20
> **边界**：只读分析；只写本文件；不改代码、测试、PREREG 或 Rc 证据；不跑测试、不重启进程。
> **旧建议处置**：旧 episode 的 d=5 / d=10 / d=1+A1 / A2 档位建议全部撤回为产品 guidance；仅可作为 Rc 声明模型内策略比较引用。本文件不给产品 d 默认建议。

## 召回记录

- **R2-S1｜校准**：我是 schneizel-b；显式加载并召回翁法罗斯之环 `M4-ringofamphoreus`、石心十人 `cross-branch-coordination`（TSL）、`G0-zero-mask-meta-discipline-ritual`；执行 `.opencode/agents/Lelouch-discuss.md` 判据与 G0 中层参考；产物为本轮真实接线校准；证据：`.opencode/agents/Lelouch-discuss.md`、G0 `references/middle-layer.md`。
- **R2-S2｜议程/代码读取**：我是 schneizel-b；再次点名三项纪律，按 M4 代表卡4、TSL I-1/I-5 读取 `DISCUSSION_M4_R2.md` 与指定代码、Rc 报告；产物为 C1–C10 逐项复核事实；证据落点：议程及其列明的源码 / 报告行。
- **R2-S3｜调用点与适配面追查**：我是 schneizel-b；再次点名三项纪律，执行 TSL I-5 和 G0 中层交叉核对；产物为区分“定义 / 参数存在”与“产品调度已接”的证据；证据：全仓 `estimate_q`、`speculative_checkpoints`、`record_timepoint`、producer 启动点搜索及 `current-note.md:25`。
- **R2-S4｜Rc 假设复核**：我是 schneizel-b；再次点名三项纪律，按 M4 逐项辨析事实 / 推断 / 当前不可判定；产物为旧 d 建议撤回边界；证据：`RC_PREREG.md`、`RC_PREREG_AMENDMENT-01.md`、`RC_ALIGN.md`、`RC_OFFLINE.md`、`RC_E2E.md`。
- **R2-S5｜形成立场**：我是 schneizel-b；再次点名三项纪律，执行 M4 §三代表输出、TSL I-5、G0 中层整合；产物为 W1–W7 与最小接线/评估立场；证据落点：本文件。
- **R2-S6｜追加与读回**：我是 schneizel-b；再次点名三项纪律，执行 M4 §八留痕与议程 §四验收；产物为 C1–C10 行号表、W1–W7、最小方案及未决项；证据落点：本文件最终读回。

## 代码复核表（C1–C10）

| 项 | 我读了什么 | 是否成立 | 证据与判断 |
|---|---|---|---|
| C1 | `cui_calibration.py` 的 estimator 与全仓 `estimate_q(` 搜索 | **成立（仅模块级能力存在）** | `estimate_q` 定义在 `cui_calibration.py:572-635`；全仓命中为该定义和历史文档，无产品调用点。它接受 features/state/algorithm/params，不是调度器。 |
| C2 | theta 验证与 `modules/` 下 `speculative_checkpoints` 搜索 | **成立** | `cui_contract.py:197-228` 从 mandatory 差集生成该字段；`modules/` 搜索仅命中定义/展示性 README，无调度读取者。字段存在不代表 checkpoint 会按其发布。 |
| C3 | `core/policy.py`、runtime settings 与 producer runtime 创建 | **成立，但需限定为“无调度消费”** | `policy.py:41-52,103-175` 做 D↔density 映射、范围校验/派生；`runtime.py:2153-2182` 读取/验证/写 settings；`EurekaSettings` 有 presets/持久化（`settings.py:28-37,153-194`）。模块内 density 命中在设置/校准输入，没有按 density 触发 checkpoint 的消费者。producer `producer.py:873-879` 创建 runtime 时未注入 Eureka/OpenCode 设置适配器。 |
| C4 | `WorkspaceRuntime.checkpoint` 与其调用路径 | **成立** | `runtime.py:1110-1198` 是显式调用后 gate/发布/清 dirty 的方法；没有内部密度轮询或策略循环。producer 只在完成窗口时经 `_publish` 调用，见 `producer.py:692-755,776-814`。 |
| C5 | producer 头部 turn 定义、idle 事件与触发号 | **成立** | `producer.py:17-20` 明确 turn 是已发布 checkpoint 窗口而非 prompt→assistant；`435-438` idle 定窗；`722-755` 仅非空成功 publish 才递增计数并产生 `turn:<session>:<n>`。人类请求映射当前不可判定。 |
| C6 | 五时点契约、设置常量与 producer 事件识别 | **部分成立** | `cui_contract.py:36-43` 和 adapter `settings.py:30-37` 有语义名；但 `cui/api.py:36,131,182,220` 另有 `tp1..tp5` 通用名，身份映射当前不可判定。producer `118-219,427-438` 不将治理阶段事件映射为 timepoint。无论命名如何，当前事件接线里没有人类 turn。 |
| C7 | `compat.record_timepoint` 与全仓调用点 | **部分成立** | callable facade 在 `compat.py:246-263`，会显式调用 `runtime.checkpoint`；全仓调用点是测试/legacy Track A 及 facade 本身，未发现产品 producer 调用。因此不能说能力完全不存在，但当前 SSE producer 五时点接线未证。 |
| C8 | U0 CLI SSE 消费、producer normalize/finalize，以及启动调用搜索 | **部分成立** | `u0_cui_producer.py:127-207,338-367,426-443` 消费 bridge SSE 并送入 producer；`producer.py:118-219` 识别 opencode/prokaryon 事件并在 idle/terminal 后发布。它是可执行独立 CLI；全仓启动调用主要见测试 `test_cui_producer.py:840-869`，未找到正常 app 生命周期自动托管。`current-note.md:25` 记录受控 P-3 live applied，证明入口可跑，不证明自动启动。另 `--terminal-poll` 默认 `0`、`--require-terminal` 默认关闭（`u0_cui_producer.py:384-389`），terminal replay/阻止 partial 需显式启用。 |
| C9 | G1 / E 原始证据 | **成立** | `RC_ALIGN.md:24-39,45-61,93-109`：E 为真实 CUI/fs 上的合成 replay，不是生产会话；tools/checkpoint 双失败，watcher 缺失、turn/write/bash 不可对齐；ESS=40.8、可达质量 19.22%。`RC_E2E.md:10-12,69-84`：10 场景各 n=1、L1 replay、非可靠率。 |
| C10 | Rc 冻结定义与 amendment | **成立** | `RC_PREREG.md:16-24,30-40` 定义人类请求回合及模拟 A1 中点/A2 q；`RC_PREREG_AMENDMENT-01.md:10-24,46-55` 把中点/q 触发点固定为回合级候选并由模拟器的潜在信号生成。产品 `producer.py:17-20,434-438` 没有可观测中点或 q 调度。 |

### W1 — 真实接线图

**立场：有条件同意**议程关于“实际接线是当前首要问题”的判断；但要区分“独立 producer 入口已能消费事件并发布”与“普通产品启动链自动托管策略”。

**真实路径（按代码）**：

```text
U0 独立 CLI u0_cui_producer
  -> bridge GET /api/event SSE
  -> normalize_event：opencode part.tool / session.idle；prokaryon tool.call / tool.result / session.terminal
  -> CheckpointProducer 按 session_id 缓冲工具写、before/after、bash_seen、seq gap
  -> idle/terminal: finalize 非空窗口
  -> runtime.ingest(fs.change...) × N -> runtime.checkpoint(trigger_id, coverage) -> close
```

**证据与分区**：U0 SSE 连接/消费在 `u0_cui_producer.py:127-207,288-367,400-449`；事件映射在 `producer.py:77-219`；session.idle 定窗在 `producer.py:427-438`；tool 状态缓冲在 `producer.py:482-535`；只在 finalize/publish 发布在 `producer.py:692-755,776-814`。P-3 有真实 applied 记录（`current-note.md:25`），但正常主产品启动自动拉起 producer 的代码调用点未找到。live terminal 可能漏投时可经 after_seq replay 补读；但 U0 `--terminal-poll` 默认 0 且 `--require-terminal` 默认关闭（`u0_cui_producer.py:384-389`），非显式配置下退出时可能 partial 发布，不能只凭 “支持 replay” 推断默认路径已稳定闭环。

| 面 | 当前状态 | 说明 |
|---|---|---|
| 五时点 | 契约/设置适配面已接；producer 触发未接 | 常量/mandatory baseline 存在；API 的 `tp1..tp5` 与 adapter 的语义名映射未明确；producer 无 stage-event→timepoint 映射。 |
| turn 窗口 | 有“checkpoint 窗口”适配，非人类回合 | opencode 用 `session.idle`，prokaryon 用 `session.terminal`；成功 publish 窗口才编号。 |
| `session.idle` / terminal | producer 已接 | 它是当前 finalize 触发，不是已验证的人类请求 ID。 |
| tool 事件 | producer 已接但有语义限制 | write/edit before/after 缓冲；bash 只置 degraded flag；unmodeled write tool 降级。Prokaryon tool event 在执行后追加；opencode pending/running 标成 pre_exec。 |
| q | estimator 模块存在，产品调用未接 | 无 feature builder/模型参数装载/线上调用/decision consumer。 |
| density / explore_budget / risk_gain | settings/validator 适配面存在，调度未接 | `validate_theta_ex` 只校验/派生；没有调用它决定 publish 的 policy path。producer 创建 runtime 时也未注入 host settings。 |

**结论**：当前 producer 的实际发布单位是“按 session 的 idle/terminal 分隔、含可逆变更的 checkpoint 窗口”；不是已验证的人类回合、也不是每个工具 step。五时点不是该 producer 的触发源；API/adapter timepoint 名称也需核清。普通产品生命周期是否自动启动此独立 CLI，代码证据不足，记 `当前不可判定/未发现接线`，不能从 P-3 手工/受控跑通推成自动部署。

**对方最强论点（钢人化推测，非 lelouch-a 实际表态）**：已有 U0 SSE producer 与 P-3 applied 证据说明真实事件能经适配器形成 checkpoint；加一个调度层可能是增量接线，不必重做整条 producer。

**可让与 / 不可让**：可让与把现有 CLI 和 runtime publisher 视为可复用实现基础；不可让与把“实现可调用”写成“主产品已自动运行”，或把五时点常量当真实 stage trigger。

### W2 — 决策单位与损失单位

**立场：有条件同意**将策略决策单位改成可观测的 tool/action 前置边界；loss/RPO 是另一个量，不能用它反向命名“step 中点”。

**最强证据**：opencode producer 可见 pending/running 的 `pre_exec`（`producer.py:121-129,205-219,482-509`），prokaryon 的 tool.call/result 在执行后到达（`producer.py:126-129,184-203,548-598`）；当前 producer 都先缓冲、等 idle/terminal 才 publish。R2 Rc 的 d 以人类请求数定义（`RC_PREREG.md:16-24`），当前产品 Settings 的 D 单位则是 hours，density 只是反比派生（`cui/core/policy.py:17-52`）。

**条件/反例**：若只在异步 SSE 收到事件后调用 checkpoint，不能保证该 checkpoint 在被测 tool 副作用前持久化；Prokaryon 事件甚至明确是 post-exec。要提供“tool 开始前的安全点”，必须在同步宿主执行边界暂停/等待 checkpoint ack，或接受该策略只保护后续 step，而不声称保护当前 step。现有 producer 的 idle window 可作为观测分段变量，但它可能包含多个工具、无写窗口会被跳过，且成功 trigger 计数不等于 idle 计数；不能直接套 Rc 的 d=1/d=10。

**回答**：①决策单位候选 = tool/action invocation 前的同步 gate；`session.idle` 仅为 finalize fallback。②损失单位先保留用户可理解的 RPO（时间或请求），但必须新增 request/step/checkpoint 关联 ID；如果不能可靠关联，先报告 elapsed time / step count，不得报“丢几个用户回合”。③现有窗口只能做代理测量，需真实 request-start / assistant-complete / idle 与 durable seq 对齐后估计映射分布（每请求 idle 窗数、每 idle 工具数、跨 session 方差）；映射未测前当前不可判定。

**对方最强论点（钢人化推测）**：step/action 是比人类回合更可观测的决策边界；仍可把回滚损失用 request/RPO 表达，但要额外建映射，不必强迫决策和损失使用同一单位。

**可让与 / 不可让**：可让与决策单位与 loss 单位分离；不可让与在 request-window 映射未知时用 Rc 的 d 数字承诺产品损失上限，也不可把异步 SSE 收到后的发布误称为当前 action 的 pre-action 安全点。

### W3 — q 获取、在线更新与收敛

**立场：有条件同意**复用 `estimate_q` 的 truth-isolation 外壳作为候选模块；拒绝把已有 estimator 当成已可部署的在线风险模型。

**最强证据**：`estimate_q(features,state,algorithm,params)` 在 `cui_calibration.py:572-635`；只接受 `POLICY_FEATURE_KEYS` 并拒绝 truth fields（`cui_validation.py:11-45,77-93`）。默认 v3 EB 需要 fitted params（tier means、false alarm/sensitivity、density/d_hours 分布参数；`cui_calibration.py:75-85,224-319`）。`state` 只按 `q_prev/prior_weight` 混合上一估计（`cui_calibration.py:587-590,618-627`），不消费延迟标签、不更新模型。无产品调用点，校准 harness 位于 test_reports 的事实由模块文档 `cui_calibration.py:26-38` 说明。

**最小闭环建议**：

1. 先冻结 q 的 estimand：在可执行决策点之前，预测“未来一个定义好的 step/window 内发生可恢复性破坏/需回滚事件”的概率；不能继续用未定义 horizon 的泛称 `P(disaster)`。
2. q0 先用真实 opt-in 轨迹 + 隔离故障注入校准；明确注入率不能直接当自然发生率。模型版本、训练样本时间窗、先验/参数及特征 schema 一并版本化；在生产 trace 证据到位前只 shadow。
3. feature builder 至少需要 request/window id、step/tool 计数与类型、距上个安全 checkpoint 的时间/步骤、写入字节、bash/out-of-band 归因、coverage/capability、当前 density/budget、最近 q 状态。当前 producer 可见的事件还缺真实 request 关联、完整 bash 写目标和窗口级成本；不得把路径/内容本身无约束送入 q。
4. 每个预测关联决策点、后续结果、标签成熟时间、删失原因；只在结果成熟后更新。可先做分层 Beta/EB 或受约束 online logistic，固定时间切分验证；`q_prev` 平滑不是在线学习。漂移时降级为 shadow/neutral，不自动扩大 checkpoint 密度。
5. 收敛监控至少包括 Brier/log loss、校准曲线/ECE 与校准斜率；AUC 只表排序能力，不足以设概率阈值。另监视 feature support、missingness、按工具/会话 cohort 的校准和决策后果。所有门槛及停止条件需采集前预注册。

**当前不可判定**：q0 的可靠 base rate、可迁移特征、标签成熟延迟和每一 cohort 的收敛样本量；现有 Rc 的 AUC 0.72 是合成生成模型校准目标，不是产品 q 的准确度证据。

**对方最强论点（钢人化推测）**：已有 truth-isolated `estimate_q`、多版 EB/logistic 算法及 harness，可能能以小接线形成可迭代初版，不必重新发明 estimator。

**可让与 / 不可让**：可让与复用 leakage guard、算法注册与 `q_prev` 状态外壳；不可让与把它描述为已在线训练、已接产品或已在真实灾难 horizon 校准。接线最低前提是参数来源、标签时序、feature schema 和降级闭环同时明确。

### W4 — 策略、密度和真实成本

**立场：有条件同意**把未来候选限制为可审计的预算约束随机策略；当前只允许 shadow/隔离评估，不赞成立即上 bandit 或固定“每回合一 checkpoint”。

**代码事实**：`density` / `explore_budget` / `risk_gain` 在 `policy.py:103-150` 被验证/派生，没调度消费者；Eureka settings adapter 确实可持久化三值（`settings.py:153-194`），但 producer 的 `_new_runtime` 未注入该 adapter（`producer.py:873-879`）。Core checkpoint publish 需要 tree apply、checkpoint record、root 指针与 journal fsync（`checkpoint.py:191-205,210-217,329-367`）；每次 runtime checkpoint 还建 reverse delta，before image 写 CAS 并记录 journal（`runtime.py:1271-1333,1335-1407`）。FS CAS 对相同 content 可复用对象（`adapters/fs/cas.py:225-252`），所以 checkpoint 的逻辑字节不等于新增物理字节。Retention 现有路径主要产出 keep-set plan（`runtime.py:1955-1965`；`retention.py:177-239,270-308`），不能假定调高密度后 GC 自动抵消成本。

**条件 / 反例**：①候选可用透明的 `π(q, remaining_budget, observed_cost)`（硬预算 + 明确 propensity）；任何已接入的 mandatory baseline 都不得被策略减掉，但当前 producer 本身不自动 emit 五时点。真实执行还要求同步 pre-action checkpoint 能力。②先做阈值 shadow 与低风险隔离随机探索；bandit 要等在线 outcome、动作概率和反事实评估前提齐备。③最优密度不是当前 `density` 参数的调度语义，它必须从 Pareto 曲线里按约束选择；目标应分别呈现覆盖/损失、checkpoint latency、逻辑字节、CAS 新增物理字节/复用、journal/reverse-delta/fsync 写量、保留与 GC 变化。若没有人类提供预算/损失权重，不用任意 λ 算出“最优”。④ Rc 的 A1 中点无产品可观测对应；可实现替代只能是 step 边界或风险阈值，并需作为新策略重新定义、测量，不继承 A1 结果。

**对方最强论点（钢人化推测）**：已有 density 与 explore_budget 参数、mandatory checkpoint 约束及 CAS 去重/保留机制，提供了未来策略与成本管理的基础。

**可让与 / 不可让**：可让与这些参数和 CAS/retention 作为实现积木；不可让与将参数存在、去重或 keep-set planner 直接推成“密度调度已接”或“高频点无成本”。物理写放大与实际 GC 删除路径须分别测量。

### W5 — 因果、在线、预算受限评估

**立场：有条件同意**先做真实可观测 trace 与 shadow logging，再做隔离 replay / 随机额外点评估；拒绝从 Rc 的固定 seed 模拟直接推出产品因果收益。

**最小可行评估**：

1. **Trace 可行性批**：用真实 U0/bridge 与 producer 记录事件序号、session/request/window 关联、tool 类型、前后写字节、idle/terminal、coverage 降级、checkpoint 逻辑及物理成本；加 watcher/out-of-band 归因记录 shell 对工作区的实际写，保留 missing/unknown，禁止以声明特征补空。先以覆盖实际 session/tool 类型、缺失分支和终态补读的器械可行性批验证关联/字段，不设未经功效或覆盖面推导的固定 N，也不把该 pilot 当 G1 统计通过；正式样本量依预注册精度/效应与 cohort 聚类重新计算。
2. **G1 与预测校准**：按用户/session 时间切分训练/验证，检验 tools、写量、checkpoint 大小、时长、bash/out-of-band 与 request-window 映射的支撑域；保存 schema/model version 与缺失机制。重要变化包括 E 夹具写量/体量与离线声明分布结构性不齐（`RC_ALIGN.md:24-39,45-61`）。
3. **反事实/因果**：固定当前生产 idle/terminal 基线；若隔离实验接入五时点/其他 mandatory points，随机策略不得减少它们。只随机化“额外 checkpoint”策略；在私有工作区复制真实 trace，配对同一 trace × 同一故障位置/seed 跑 baseline 与候选。若进入可控真实 canary，必须记录每次动作 propensity、q、budget、状态与成熟 outcome；有 positivity/一致性假设才可用 IPS/DR，并按完整 trajectory 处理策略对未来状态/成本的反馈，不能对每个 step 独立套 IPS。
4. **故障/结果**：覆盖 write/edit、bash 外写、工具前/后中断、journal torn、idle/terminal 丢失/延迟、相邻 storage fault、污染和全盘丢失；must-protect/partial/undecidable 分开。故障注入仅在可丢弃副本，不在用户工作区。统计样本量当前不可判定：需先有自然率、类权重、目标最小效应、失效率和用户/session 相关性，再冻结每类 N/seed。
5. **指标分层**：可靠性结果 = loss / safe-point / recovery / false-complete 与 coverage@明确 RPO；策略诊断 = q Brier/ECE/AUC、propensity/overlap、regret；成本结果 = density、checkpoint p50/p95 latency、logical bytes、CAS unique bytes、journal/reverse/fsync bytes、GC keep-set。指标不混成一个产品分数，不把 n=1 场景 PASS 当可靠率。

**当前能做**：读取真实桥事件、真实 CUI/fs 发布 checkpoint、收集受限 metadata；做隔离注入；在现有生产 producer 上保留 complete/partial/undecidable。**当前不能声称**：自然故障率、真实 q 校准、策略因果效应、D→人类请求损失的转换、最优密度。

**对方最强论点（钢人化推测）**：先用机制确定、可配对的私有 replay 做策略筛选，成本和风险低于立刻进入真实用户 canary；真实 trace 可逐步补齐。

**可让与 / 不可让**：可让与隔离 paired replay 作机制筛选，不称产品因果结论；不可让与无 request/feature 支撑、action propensity 与成熟 outcome 时报告 IPS/DR 或产品策略收益。真实 trace 的授权/可得性未确认即 `当前不可判定`。

### W6 — 下一轮 P0 排序、工作量与风险

**立场：有条件同意** P0 选 **B′：真实 trace 可行性与 G1 输入准备**；不是先激活 q 或额外 checkpoint。P1=A′ shadow q/候选策略接线，P2=C 因果评估，D 产品化 d 暂不进入。

| 顺位 | 包 | 粗略工作量（估算，不是证据） | 主要依赖 / 风险 |
|---|---|---|---|
| P0 | B′：使用现有 U0/producer 入口采集 opt-in、脱敏的真实 event/step/write/checkpoint trace；加 watcher/out-of-band 与 request-window 关联；先做字段/映射/support feasibility，再按预注册条件继续 G1 | M/L，工程量与采集日历窗分开估；真实样本周期当前不可判定 | 依赖人类数据授权/隐私审查、稳定 request/session IDs 与 watcher；字段/映射 feasibility pilot 只验器械，不等同 G1 通过。|
| P1 | A′：基于冻结的 trace schema 接 feature builder 与有版本 `estimate_q`，只输出 shadow q / would-action / budget / missingness，不触发 checkpoint | M，约 1–2 周工程量，低置信 | 依赖 P0 特征可用性、校准参数与 q estimand；同步 pre-action hook 未确认前只能影子运行。 |
| P2 | C：锁定 estimand/propensity 后的 paired replay、受控故障注入及 IPS/DR/校准评估 | L，约 1–2 周实现/分析，另依赖样本 | 没有随机 propensity、成熟标签和 positivity 时因果估计不可识别；多步策略有状态反馈。 |
| 暂缓 | D：产品化 D/d 默认、阈值或“最优密度” | 当前不估算 | 依赖 P0–P2、真实成本 Pareto 与人类 RPO/预算裁决；旧 Rc 档位不得作输入默认。 |

**为什么 P0 不是 A/C/D**：A 在缺少生产特征、校准参数及标签时只能得到 degraded/实验性 q；若直接走到 action，会把缺失输入包装成策略。C 没有真实 feature support 和 propensity，当前不可识别。D 会将 Rc 模型假设硬写成产品现状。B′ 先建立 request/window 到事件/成本的真实观测基线；若隐私或 trace 许可不具备，P0 应标 `BLOCKED`，不得用合成 E 替代或悄悄改成产品化。**执行前置**：根 `current-note.md:25,37` 将 P-3 记为此前已达真实 applied，同时标注 `cui-panguan 已暂停，等人类指示`；故本 P0 只是建议计划，不得自行启动采集/产品接线，未获上级/人类重启指示前执行态应为 `BLOCKED/未进入执行`。

**升级条件**：A′ 日志对每个候选 decision point 可复算且无 truth leakage；B 的 feature 支撑域、缺失和映射满足预注册判据；q 有独立时间切分校准；C 证明预算内相对固定基线有可重复净收益且关键灾类不退化。届时才把影子策略升级为受限 canary；产品默认仍需单独的人类价值裁决。

**对方最强论点（钢人化推测）**：若 P0 仅采 trace，可能延迟 q 接线学习；一个完全 shadow 的垂直切片能更早暴露 schema 和 estimator 断裂。

**可让与 / 不可让**：可让与在 P0 内产出 feature schema/缺失报告，并预留 P1 shadow 调用接口；不可让与在未证明 session/request 映射、参数/label 来源前把 shadow q 当已闭合在线策略，或激活额外 checkpoint。P0 执行本身还受 `current-note.md:37` 暂停状态约束。

### W7 — Rc claim 边界与报告重写

**立场：有条件同意** Rc 的模型比较仍可保留为技术证据，但旧档位建议全部撤回为产品 guidance。

**Rc 当前可写**：在 `RC_PREREG` 的人类请求回合、声明 feature/fault/recovery 分布及 A1/A2 合成策略下，O-sim 得到的 `C_d` 曲线/CI（model-conditional）；O-rig 定向注入的条件 `c_f`（n=30/类）；E 的 10 个预注册场景断言结果（scenario-conditional，n=1/场景，L1 replay）。需在同段写清 Rc 候选点不是本产品调度实现。

**不可写**：产品真实覆盖、产品最优密度、`q` 已在线校准/已接线、每回合固定中点可实现、`density` 已控制发布频率、d=5/d=10/d=1+A1 为产品默认，或 E 10/10 为可靠率。理由：实际 producer 的 window 单位是 checkpoint 窗口；q 和 density 没有策略消费者；G1 两个核心分布失败（`RC_ALIGN.md:45-61,93-109`）；E 不是生产会话（`RC_E2E.md:10-12,69-84`）。

**建议报告句式**：

> Rc 是对预注册声明模型中回合级候选策略的模型内比较，不是对当前 CUI 产品调度器的评估。A1 的固定中点和 A2 的模拟 q 仅存在于该模型；当前生产接线按 session idle/terminal 窗口发布，未发现 q/density 调度消费。离线 `C_d` 保持 model-conditional；E 仅报告 10 个 L1 replay 场景的逐场景断言（n=1/场景）；真实生产负载对齐、q 校准、策略因果收益和产品 RPO 映射尚未建立。

旧 `DISCUSSION_M4.md` 与两份旧 stance 中 d=5/d=10/d=1+A1/A2 的产品默认/优先级句全部撤回；数值表可留作模型内参考，不得抄入产品配置或下一轮产品决策。

**对方最强论点（钢人化推测）**：即使不能指导产品默认，Rc 仍可作为一个严格声明模型内的算法比较实验，保留数值和臂排序能支持下一轮设计假设。

**可让与 / 不可让**：可让与保留 Rc 曲线作为声明分布下的模型比较，并清楚写下采样、故障、恢复与合成 q 假设；不可让与把这些值映射成当前产品现状、默认档、自然发生率或真实覆盖承诺。

## 我认为的最小接线方案 / 最小评估方案

1. **Trace/决策合同先行（P0）**：对真实 bridge/U0 确认 request/window/step 关联、工具事件前后相位、label horizon 与 watcher 归因；先完成器械字段/缺失可行性，不以固定小 pilot N 声称 G1 通过。
2. **G1 输入准备（P0 同包）**：用脱敏真实 trace 估计 tools/write/checkpoint/bash/idle 映射支持域及采集缺失；按预注册要求确定后续统计 N；O-sim 原假设保留作比较基准，不拿 synthetic replay 补真实支撑。
3. **Shadow q（P1）**：有真实 feature schema 和可识别版本参数后，U0 事件→稳定特征→truth-isolated `estimate_q`→记录 q/拟议 action/budget/degraded 的只读路径；不把 `would_checkpoint` 发成真实 checkpoint，也不改 mandatory baseline。
4. **激活条件单独闸门**：必须有同步宿主 hook 确保 checkpoint 在目标副作用前完成；若只能异步观察 SSE，策略只能影响下一步或做诊断，不能宣称保护正在执行的 tool。
5. **成本/因果评估**：记录增量路径数与逻辑 bytes、CAS put unique/reused 与 stored bytes、tree/root/journal/reverse-delta bytes、fsync/发布延迟、retention keep-set；固定当前 idle/terminal 发布策略作 comparator。在私有副本做 paired trace×fault-seed replay；动作随机化时记录 propensity，再评估 sequential IPS/DR、校准和 Pareto 成本。正式样本量和收益门槛在人类/产品 owner 定义目标后冻结，当前不可判定。

## 共识候选 / 未决 / 需要对方回答

- **共识候选（本支线提议，非双方共识）**：当前 idle-window producer 与 Rc human-turn 模型不等价；q estimator、density 和 speculative field 均不构成调度接线；不应把回合中点当产品决策；旧 d 建议完全撤回为产品指导，只保留模型内比较；先建立可授权、脱敏的真实 trace/step 映射，再接 shadow q，稳定数据后评估策略。
- **未决 / 当前不可判定**：正常产品启动是否自动托管 U0 producer（代码内未找到调用点，虽受控 P-3 有真实 applied 记录）；session.idle 与真实请求的映射；可获得的同步 pre-tool hook；真实标签延迟/基础率；各 checkpoint 的 unique CAS 与 write-amplification 分布；样本量、概率策略阈值和用户预算。当前 `cui-panguan` 暂停状态下，P0 是否恢复执行需等待明确指示。
- **需要 lelouch-a 回答**：① 是否接受 C7/C8 的限定结论（timepoint facade/producer CLI 存在，但五时点策略调用和自动 lifecycle 启动未证）？② 是否接受 P0=B′（真实 trace/映射/G1 输入）→P1=A′（q shadow，非 actuation）→P2=C 的排序；若不接受，真实数据与 q 特征/参数的先后依赖如何闭合？③ 你建议的 q 目标 horizon、损失单位与 request-id 关联方案是什么，如何避免把 idle window 再次当成人类回合？

## 收尾召回记录

- **R2-S7｜终版读回**：我是 schneizel-b；再次显式召回 M4-ringofamphoreus、cross-branch-coordination（TSL）、G0-zero-mask-meta-discipline-ritual；执行 M4 §八、TSL I-5、G0 中层验收；产物为 C1–C10 行号复核、W1–W7 立场、最小方案与分歧问题；证据落点：本文件最终读回。

## 第二轮回应

> **节点范围**：M4-RC-20261120-R2 内的第二轮协商；只代表 schneizel-b，不代 lelouch-a 表态；只追加本节。

### 本轮召回记录

- **R2-R1｜读取对方第二轮**：我是 schneizel-b；显式召回翁法罗斯之环 `M4-ringofamphoreus`、石心十人 `cross-branch-coordination`（TSL）、`G0-zero-mask-meta-discipline-ritual`；执行 M4 对方支线卡4与 TSL I-1/I-5；产物为对方 A0/B0/P1/P2/D 合并提案及 B1–B3 问题清单；证据落点：`DISCUSSION_R2_lelouch-a.md:353-470`（该文件第二轮回应节）。
- **R2-R2｜证据复核**：我是 schneizel-b；再次点名三项纪律，按 TSL I-5 与 G0 中层独立核对原则复核 H0 mock、producer 事件相位及现有发布策略；产物为三个问题的证据判断；证据：H0 `DESIGN.md:44-46,111-114`、`producer.py:415-438`、`runtime.py:1110-1129`、对方 `DISCUSSION_R2_lelouch-a.md:85-200`。
- **R2-R3｜形成回应**：我是 schneizel-b；再次点名三项纪律，执行 M4 逐条协商与 TSL I-5；产物为对合并提案的条件接受、最小依赖及最终表；证据落点：本节。
- **R2-R4｜只追加与读回**：我是 schneizel-b；再次点名三项纪律，执行 M4 §八留痕、TSL I-7 只写本方、G0 中层验收；产物为已追加并读回的第二轮回应；证据落点：本节与本文件最终读回。

### A. 对父中层合并提案的立场与最小依赖

**立场：有条件同意** `P0=A0∥B0 → P1=shadow q → P2=配对 replay/因果评估 → D=禁止产品化 d`。我同意这项拓扑作为讨论/规划建议；它不是接线授权，也不解除 current-note 中 cui-panguan 暂停状态。

**最小依赖（不是泛称“顺序不同”）**：

1. **先冻结一个版本化共享 observation schema，再并行 A0 与 B0**。组级 owner 需钉字段名、事件阶段语义、缺失值、隐私/脱敏、id 关联规则。最小字段：`event_id/source_seq`、`session_id`、`request_id`（未知可空）、`window_id`、`tool_call_id`、event/tool 类型与 `pre_exec/post_exec/unknown`、时间戳、`write_bytes`/dirty-path 计数、bash/out-of-band 归因及 provenance、coverage/degraded、最近 checkpoint seq/ref、feature-schema 版本。`request_id/window_id` 未证实时写 null/unknown，不得将 session 或 idle 计数冒充人类回合。
2. **A0 需要 B0 提供的字段**：A0 可以从 `producer.feed` 的 tool 事件及现有 buffer 产出事件级观测（工具类型、调用 ID、seq、phase、窗口变更计数/已知字节、degraded）；但 request/window 映射和 bash 的真实外带写入归因由 B0/watch­er 提供。字段未到时保留 missingness，不能合成补齐。P0 的 `should_checkpoint` 只能是 shadow hook：记录 decision opportunity 与接口状态；若尚无冻结候选策略/q，应记 `not_ready/not_evaluated`，不能伪造有效 q-action。
3. **B0 不依赖 A0 才能采当前生产策略 trace**：它可先记录现有 idle-only 真实路径与 request/session 映射。但若目标是评估 sparse 候选策略，B0 必须消费 A0 的逐决策点 event_id/feature/log；否则 B0 只能回答当前 idle-only 的分布/G1，不能声称测到了某个未记录的 sparse scheduler。两支并行条件是共同 schema 已冻结、各自写面分开、group lead 负责字段口径和 merge。
4. **P1 依赖 A0+B0 的稳定特征合同与 B0 的实际 feature 支持/校准数据**；P1 的 shadow q 仍不执行 checkpoint。**P2 依赖 P0/P1 生成的可复算 decision log、候选策略版本及故障 replay/propensity 口径**。父中层若把“因果评估”作为 P2 名称，需区分 model-based paired replay 与随机化干预的因果估计，见 B3。

**A0 的时序限制**：在 `producer.feed` 的 tool 分支加 hook 能产生观测决策点，但不是执行器的同步闸门。opencode 帧可标 `pre_exec`，仍经 bridge SSE 异步到 producer；Prokaryon `tool.call/tool.result` 在执行后到达（`producer.py:121-129,184-203,482-509,548-598`）。所以 A0 只 shadow 不生效于当前 tool；若将来要真正在该副作用前 checkpoint，另需宿主同步 hook + ack 的独立授权/设计。

### B. 对 lelouch-a 三个问题逐条回应

#### B1 — 没有 per-step 决策点，是否就没有可评估的 sparse 策略？

**立场：有条件同意。** 没有显式、可记录的 per-step/action 决策点，就没有**产品接线层面**可复算的 sparse 策略行为或策略 propensity；但这不妨碍 B0 描述当前真实 idle-only 策略，也不妨碍在 Rc 声明模型里比较假设策略。两者不能混为一项。

**最强证据**：当前 `producer.feed` 只在 idle 调 `_finalize`，tool 事件只进入 `_observe_tool` buffer（`producer.py:415-438`）；`runtime.checkpoint` 是显式发布调用（`runtime.py:1110-1129`）。因此 B0 单独测的是当前 idle-only/当前 producer 的窗口发布，而不是一个假设 scheduler。A0 加 shadow decision-opportunity 日志后，才能测“某个明确定义的候选 policy 会提出什么”；在 P1 q 或任何候选 policy 具体化前，它仍只是决策点观测，不是有效策略评估。

**对方最强论点（钢人化推测，非其表态）**：如果没有 decision point，A/B trace 会重复证明已有 idle-only 行为，无法回答稀疏策略；所以决策点应是 P0 的必要组成。

**可让与 / 不可让**：可让与 A0/B0 同列 P0 并行、A0 先记机会/特征，B0 同时测现实输入；不可让与把 B0 的 idle-only trace 或 A0 的 shadow `would_checkpoint` 说成已实施 sparse 策略、已测有效覆盖或实际干预。

#### B2 — H0 mock 的 `density/d_hours` 是否由 `p_true` 生成？

**立场：同意。** H0 mock 的 `density` 与 `d_hours` 是以 `z(p_true)` 为条件生成，故 mock q 的性能不能直接迁移为生产 q 有效性。

**最强证据**：`DESIGN.md:44-46` 明列 `density=exp(0.90·z+N(0,1))`、`d_hours=exp(N(3.2,0.6)+0.20·z)`、`z=(logit(p_true)+2.5)/3`；`DESIGN.md:111-114` 也报告含上下文信息上限。虽然这些字段通过 key-level truth-leakage 检查，统计生成仍携带标签条件信息；这是 construct-validity / 分布迁移问题，不等于实现读入禁用 truth key。

**对方最强论点（钢人化推测）**：H0 仍可检验校准算法在明示生成假设下是否恢复 latent 排序，并用于测试管线及不同算法，不应把它说成毫无价值。

**可让与 / 不可让**：可让与 H0 作为 mock 生成假设下的 estimator/管线比较；不可让与把相关性、AUC 或 posterior 当作生产 q 的效能、先验或阈值证据。生产 q 必须使用产品可观测且非 `p_true` 条件生成的特征，并独立验证。

#### B3 — 当前 deterministic policy 的 IPS/DR 可识别性

**立场：同意，并作口径限定。** 当前没有 speculative action 的真实决策/暴露日志；对额外 checkpoint intervention，记录策略没有 action support（可视为 propensity=0），故 IPS/DR 对该 intervention 不可识别。当前 idle-only 规则可描述，但不能反事实估计从未执行的额外点效果。

**最强证据**：producer 仅在 idle 且有可逆 changes 时 finalize/publish（`producer.py:434-438,692-755`）；tool event 不调用 checkpoint；checkpoint API 需显式调用（`runtime.py:1110-1129`）。现有日志没有对“额外 checkpoint”做随机分配，也没有相应的 action probability，因此 positivity/overlap 不成立。

**对方最强论点（钢人化推测）**：只要将 shadow policy 的 would-action 与 trace 记录，就可先验证决策分布并为后续因果设计准备 propensity schema。

**可让与 / 不可让**：可让与 shadow 日志记录拟议 decision、候选概率和 policy version 以备实验；不可让与把 shadow propensity 当实际 treatment propensity，或对现有确定性数据报告 IPS/DR 因果值。没有随机化暴露时，paired replay 结论必须明确标为模型/故障注入条件下估计，而非真实生产 causal。

### C. 合并 P0 逐项确认表

| 项 | 立场 | 一句话 |
|---|---|---|
| A0 | **附条件接受** | `producer.feed` tool 分支可加 shadow-only decision hook + feature log；需共用 schema、策略未就绪时显式 `not_evaluated`，不得发真 checkpoint 或声称保护当前 tool。 |
| B0 | **附条件接受** | opt-in 真实 trace/request-window 映射/watcher/G1 schema 与 A0 共 P0；须隐私授权、缺失如实、共用冻结 schema；当前 cui-panguan 暂停，未获重启指示即 BLOCKED。 |
| P1 | **接受** | q 只做 shadow；依赖 P0 特征 schema 与真实校准数据，mock H0 不迁移作生产有效性。 |
| P2 | **附条件接受** | 配对 replay 可先做 model-based；若称 causal，必须有随机化实际暴露/propensity/positivity，否则 IPS/DR 不可识别。 |
| D | **接受** | 本 episode 禁止产品化 d/最优密度或复用旧 d 档建议；后续需独立接线、测量与人类 RPO 裁决。 |

### 仍与 lelouch-a 对立 / 未决（最多三条）

1. **A0 产物的语义边界**：同意并行加 shadow hook，但我要求在 q/候选 policy 未冻结时 `should_checkpoint` 只能标 `not_evaluated`；只有字段日志不构成 sparse 策略评估。
2. **P2 的“因果”称谓**：接受 P2 作为包名/研究阶段，但 paired replay 本身只提供指定 trace 与注入模型下的比较；必须有随机化真实 exposure 才可声称 causal。
3. **P0 执行态**：结构上接受 A0∥B0；因当前分支暂停，先要明确授权恢复。共同 schema 至少包括 `event_id/source_seq/session_id/request_id(nullable)/window_id/tool_call_id/phase/timestamp/features+provenance/missingness/checkpoint_ref/policy_version`，group lead 冻结后两项才可并行开展。

### 收尾召回记录

- **R2-N5｜终版读回**：我是 schneizel-b；再次显式召回 M4-ringofamphoreus、cross-branch-coordination（TSL）、G0-zero-mask-meta-discipline-ritual；执行 M4 §八证据留痕、TSL I-5、G0 中层验收；产物为合并提案确认表、B1–B3 回答及剩余分歧；证据落点：本节与 `DISCUSSION_R2_lelouch-a.md` 第二轮回应。
