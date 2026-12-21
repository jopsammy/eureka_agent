# f27 · agent 集群树 · 定形面（spec.md）

> **V10.3 冻结覆盖（2026-10-23，人类批准）**：样张 `test_reports/f27/redesign/v10.3-frozen/` 已冻结为关键感觉/交互参考。**旧 F1 图例造型、F2 点击即跳转、F4 上级留言命中父 user 消息、旧 CP2/CP3 口径均降级为历史**；V10.3 事实 = 无图例/无 glyph、点击聚焦+开卡、跳转走真实 eureka 子会话、父会话零 user message、状态语法/体高不随 LOD/状态变化。W1-β 波次/拓扑为**已裁计划**；**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。拟按 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md) 的 R0→R1→R2∥R3→R4→R5 推进。**H1~H4 已裁：H1=A（cancelled + cause=human_terminated）/ H2=E（原子终止帧 = 单条 `TerminalRecord`）/ H3=D（originInputId 因果原点）/ H4=A（仅 root 自身 continuation 例外）。** 生产实现未改、W1-β 未闭合。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：S5 支线 f27 的**四锚点之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md）。
> **定位**：承载 f27 的**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、GN-004。技术设计与组织方案分别落 topology.md / tasks.md，不混入本文件。
> **生命周期**：**基线（少变）**。
> **层级（教训三 §7.2）**：**中层语义级支线 spec**——f27「agent 集群树」是**一个整体方案**（整树可视 / 点进 / 终止+上级留言 / 性能 / 呼吸态，六组件需**融汇贯通**成一个体验）。**内部按工作包（工作包 A–F）拆并行委派 + 允许嵌套**（教训三 §7.1：整体方案不得再拆成多条支线）。
> **依据**：S5 总规划四锚 [.trae/specs/s5-finalization/](file:///d:/eureka_agent/.trae/specs/s5-finalization/spec.md)（尤其 topology §一 f27 行 / §三 / §四 / §九 / §十）；`eureka规划前置思考与资料/03_S5规划优质实践记录.md`（§六 落地深化 / §七 整体方案与层级）；`02_S5_Spec方法论建设总纲.md`（§4.6/§4.7/§4.8/§5.5）；`人类S5前备忘笔记.md` 点 6；`AGENTS.md`。
> **上游人类裁决（相关）**：⑱ 集群树图例出多套呈选（**V10.3 已取消，改为无图例 + 状态语法**）；㉑ 终止留言/说明=可选（**V10.3 改为零父 user message；H2=E 原子终止帧：留言作为终止帧字段随终态投影，不另发父 prompt**）；㉒ **F15 关闭、集群树新立（f27 ≡ 原 F15）**；㉔ 委派深度不在 S5 层固定（本支线自定）；⑨ 簇=仅逻辑聚类。
> **修订记录 v1（2026-10-15）**：初版——四锚 + note；工作包级 topology（六列矩阵 / 冲突图 / 最大独立集 / 调度 / 逐工作包 brief / 回退 / 证据落点）；逐次委派台账；判据↔工作包双向覆盖。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行修正——I9 挂点收敛为 `AgentNavbar`（`AgentChat` 非 §6.3 登记交集）；§四 增 `[V]` 价值判断节点声明（图例造型 + 呼吸态阈值，双闸门）；§五 补入 f24 测试基线输入行（非阻塞）。
> **修订记录 v3（2026-10-27，R9 人类批准）**：I1 承认 `modules/模块12_集群树可视化/**` 为 f27 自身实现归属（R9 恢复/视觉可写；其他 `modules/**` 仍不写）；I9 增 **`AgentChat.tsx` 临时交集**（仅 P0 卫生 effect 的 ingest 保护 + 消息区局部边界，P0 完成后回归 AgentNavbar-only），已同步 S5 topology §6.3。依据：`20261027_模块0_W1beta_R9拓扑与串并行规划.md` HD1–HD11。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（上游 s5 topology f27 行 §一/§三/§四/§九/§十；文件所有权图 §6.3；失败回退 §十）；**本节号同步含他锚引用**（同批改 tasks/checklist/note 三锚）。

---

## 〇、Why

S4.5 已闭合，F18/F19/F20 三支线（委派区呈现 / 委派状态生命周期 / 中止与 subagent 工具）**已闭合**，渲染侧已具备：子会话森林数据源（`services/subagent/subagentTree.ts`）、唯一状态机（`subagentState.ts`，9 态 + 投影）、终态帧消费（`subagentTerminal.ts`）、人类中止收口（`delegationAbort.ts`）、导航路径（`navPath.ts`）。但**现状仅为「委派列表」**（`Sessions.tsx` 左栏分节 / 缩进 / 逐层展开），**没有一棵从主会话展开的整树视图**，没有入口按钮/呼吸态，没有树上「终止 + 上级留言」的操作面。

f27 的使命（原 F15「调度器 / 集群编排 / 可视化治理面板」的收窄重立）：把已闭合的委派区数据与能力，**融汇贯通**为一个**可视化集群树**——整树可视、点击聚焦/开卡、跳转真实子会话、树上终止并结构化回执（父会话零 user message；H2=E 原子终止帧，留言/说明随终态投影）、运行状态低调可视、入口按钮呼吸态、性能必须跟手。

## 一、目的与价值

- **总目的**：在规模化集群 agent 假设下，给人类一个**一屏可判、可操作**的集群治理视图。
- **价值判据（对齐 S5 C9，V10.3）**：人类可打开集群树**看见整棵 agent 集群**（根=主会话）、点击聚焦/开卡、通过“跳转会话”进入真实 subagent 会话、在树上终止任一 subagent 并收到结构化回执（默认零父 user message；H2=E 原子终止帧），且运行状态低调可视、交互跟手不卡顿。

## 二、spec 层级与拆分合法性（教训三）

| 项 | 判定 |
|---|---|
| 层级 | **中层语义级支线 spec**（一个整体方案） |
| 整体性 | 六能力（树模型 / 可视 / 入口呼吸 / 点进 / 终止+留言 / 性能）**共同决定一个语义结果**（"集群治理视图"），需相互融汇贯通 → **必须作为一条支线** |
| 内部拆法 | 支线内部按**工作包**（A–F）拆**并行委派**，允许**嵌套**（如工作包 B 内部可再拆 节点/统计/点进 子叶）；**不得**把整体方案拆成多条支线 |
| 落地深化 | 遵循 `03_S5规划优质实践记录.md §6.3`：topology 为**工作包级**（点=最小可独立闭合交付单元；六列；从交付物反推；工作包级冲突图 + 最大独立集 + 调度 + 逐工作包 brief） |

## 三、不变量（基线，少变）

| # | 不变量 | 依据 |
|---|---|---|
| I1 | **f27 自身不写 `public/` / `.trae/rules/` / 根级 `AGENTS.md`**；**`modules/模块12_集群树可视化/**` 为 f27 自身实现归属**（2026-10-27 R9 裁决：恢复/视觉/测试可写，REC 独占 `src/domain/**`）；其他 `modules/**` 不写——**W1-β 联合波次**中 f34/f36 的 `modules/模块0_核适配层/**` 写入归其自身 owner（R0-2/R2-4 可经 owner 写测试），不得由 f27 视觉叶直接改；若新载荷属 eureka 独有 schema，权威定义**走 s0601**（intent 帧按 HD4 显式临时豁免，见 §4.12 登记），f27 内不直接写 `public/`。 | S5 上游 §三；`AGENTS.md §4.5/§4.12`；W1-β 联合写面；R9 HD1/HD4 |
| I2 | **状态唯一口径**：任何「运行中 / 已收口 / 已终止」判定**必须**经 `services/subagent/subagentState.ts` 的派生投影（`deriveProjections`），禁止就地 `status===WRITING` 之类新判定源。 | f14 SB2 / F19 已固化 |
| I3 | **归属与层级唯一口径**：树的父子/depth/root/ancestors **必须**由 `services/subagent/subagentTree.ts`（`SubagentForest` / `buildLayeredDelegation`）派生，禁止另建身份判定。 | f14 SB3 / F18 A3 |
| I4 | **点进复用既有导航（V10.3）**：点击节点 = 聚焦居中 + 打开节点卡；“跳转会话”按钮**必须**走既有 `EVENT_NAMES.NAVIGATE_SUBAGENT` + `navPath`（含 `navChain` 完整祖先链）打开真实 `session_id`，禁止映射会话/另造会话切换通路。 | f14 SB5 / F21 W6 |
| I5 | **终止复用既有权责链（H1=A）**：终止**必须**走既有停止链（`interruptGovernanceChild` / `stopGovernanceChild`），终态不可逆；人类终止写 `state=cancelled` + 回执 `actor=human`/`cause=human_terminated`；`failed(human_aborted)` 仅历史兼容，不得作为新写入的唯一口径。 | f8 / F20；H1=A |
| I6 | **终止回执（H2=E 原子终止帧）**：人类终止 = 一个原子事务；子会话 `cancelled` 与父级 terminal 投影**同帧**；`note/tags/无理由` 都是同一帧字段；**不得向父会话写 user message**（`user_messages_added=0`），不得用 `/prompt` 或 fallback 把留言另发父会话；父级可见信号 = 子终态结果/终止帧投影。 | V10.3 FROZEN；H2=E |
| I7 | **双通道闸门**：任何测试计划必须含通道 A（过饱和机械化）+ 通道 B（MDLT 提示词注入 → 端到端逐环机判），全绿才进人类活测。 | `AGENTS.md §4.10/§4.13`；S5 I6 |
| I8 | **性能跟手**：集群树在规模化（大 N）下的渲染与交互必须达标（帧率 / 交互延迟），不得有可感卡顿。 | S5 C9 |
| I9 | **跨支线写面占位避让**：cherry 渲染层挂点 **`AgentNavbar`**（S5 topology §6.3 登记的 f27 交集）与 f25/f26/f29 相交，采用**文件级隔离 + 占位避让**；**R9 P0 临时交集 = `AgentChat.tsx`**（仅 `:634` 卫生 effect 的 ingest 保护 + 消息区局部边界；2026-10-27 人类批准；P0 完成后回归 AgentNavbar-only），已在 S5 topology §6.3 登记；视觉权威归 f30 收敛段。 | S5 topology §6.3 / §六；R9 HD1/HD11 |
| I10 | **回合 = 因果投影（H3=D）**：不存 `turnKey`；以根人类输入 `originInputId` 为原语，子会话在 spawn 时继承、后代继续继承；UI 的“回合”只是按 `originInputId` 分组投影；缺失时 `derived`/`unassigned` 显式，不伪造；root synthetic continuation 继承原点、不新建回合。 | H3=D；V10.3 冻结 |

## 四、闭合判据（f27 支线级 · 对齐 S5 C9）

> 每条须挂独立证据（见 checklist.md）。**判据 ↔ 工作包双向覆盖**（无漏无余）见 checklist §一。

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| F1 | **整树可视（V10.3）**：从主会话（根）展开整棵集群树；9 态/6 桶由立方体本体材质/几何/光照/动效表达，**无图例/托盘/状态镜/glyph**；底部保留纯文字状态计数 + 筛选。<br>**[V] 待裁范围（2026-11-02 D3 · R-1=①）**：`[V]` 范围收窄为**标签预算**；「无图例 / 立方体状态语法」**已由 V10.3 冻结覆盖**、不再作为 `[V]` 待裁项。冻结依据可核行号：本行判据（`spec.md:65`）+ `spec.md:3`（V10.3 冻结覆盖声明）+ `checklist.md:3`（旧图例口径降级为历史）+ `checklist.md:144-154`（2026-10-22 前的人类视觉裁决回执；其中 `:148` 图例行已被 V10.3 覆盖，只作时序证据）+ 冻结件 `test_reports/f27/redesign/v10.3-frozen/FROZEN.md:3-5`（2026-10-23 人类批准、只读参考）、`NOTES.md:21`（独立图例删除 → 纯文字状态计数）、`NOTES.md:34`（`data-state-grammar="material"`）、`NOTES.md:186`（状态语法没有第二套图例）、`design/v10.3-addendum.md:33-36`（去棱边、虚线属状态几何）+ `.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md:74`（图例/托盘/状态镜/glyph 全删）。**收窄的只是 `[V]` 待裁范围**；F1 可视判据（无图例 / 状态语法 / 标签预算）**全部不变**。 | R4-1/R4-6 | browser 组件测试 + 活测 DOM 锚 + V10.3 冻结对照 |
| F2 | **点进（V10.3）**：点击节点 = **聚焦居中 + 打开节点卡**；“跳转会话”按钮才打开**真实 eureka 子会话**（真实 `session_id`，禁止映射会话）。 | R4-2/R4-4 | browser 点击测试 + 真实 session 跳转证据 |
| F3 | **终止（V10.3，H1=A）**：树上任一节点可终止（node / subtree 域）；3 预设 + 自定义 + 无理由；人类终止 = `cancelled` + `cause=human_terminated`；终态不可逆；回执含 `actor/cause/confirmedAt/evidence`。 | R2-1/R2-3 | 主进程/hook 单测 + 活测终态证据 |
| F4 | **终止回执（V10.3，H2=E）**：人类终止 = 一个原子终止帧；子终态与父级 terminal 投影同帧；`note/tags/无理由` 同帧；**父会话零 user message**、`user_messages_added=0`、`parent_interrupted=false`、prompt 调用=0；父级可见信号不得走 `/prompt`/fallback。 | R2-1/R2-2 | 契约/主进程/hook 单测 + 父 user diff=0 证据 |
| F5 | **呼吸态入口**：入口按钮未激活时**灰占位不呼吸**；集群活跃（over-threshold）时**呼吸态**；点击开关树面板。 | R4-2/R4-6 | browser 状态测试（data-attr）+ 活测观察 |
| F6 | **跟手达标（V10.3）**：大 N（≥200）下渲染/交互达标；含标签求解、跟手 ≤2px、全屏预算、动效/380。 | R4-3 + R5-1/R5-2 | 性能基准 + 器械自检 + 红先证 |

> **[V] 价值判断节点（V10.3）**：F1 的**无图例 + 立方体状态语法 + 标签预算**与 F5 的**呼吸态触发阈值**为价值判断，进入人类活测前须过 **[V] 双闸门**——① GN-004 独立审查 + ② AskUserQuestion 人类裁决。图例多套呈选已取消。落点见 `tasks.md §一`（BV 节点）/ `checklist.md §四`（CP-V）。

> **2026-11-01 追加（CP-V 拆分；人类批#2 裁决 #3）**：上述 CP-V **已拆分为两个并列检查点**——**`CP-V-Design`**（设计合规门：设计材料可机判 **且** F1 标签预算 / F5 呼吸阈值各给出 2–4 个带具体数值的候选并与代码现值对账；**不依赖 live**；闸门 = GN-004，**不含**人类 [V]）与 **`CP-V-Value`**（价值/体验门：**B7 桥稳定门五项同时通过** + **r9 轮真实 live 重取 V2a/V2b/V3/V4** + **人类 AskUserQuestion [V]**；**前置当前未满足**——B7 共享面 0/5）。**CP-V 整体 = 两门任一未闭合即未闭合**；**坐签③（CP5）仍以 `CP-V-Value` 为门**。原 `[V]` 双闸门纪律**整体迁移到 CP-V-Value**，不降级。新检查点引用 = `checklist.md` 2026-11-01 CP-V 拆分登记小节（证据面，唯一口径源）/ `tasks.md` 2026-11-01 W1-INFRA 小节（执行面，BV-D / BV-V 口径）/ `topology.md` 2026-11-01 门位与依赖（结构面）；送审材料 = `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md`；变更档 = `.trae/documents/20261101_模块12_CPV拆分.md`。**本段只追加，不删上文。**

> **2026-11-02 追加（D3 落裁：R-1=① / R-2=①；权威原文 = `.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`）**：
> ① **R-1=①（F1 `[V]` 范围收窄）**：`[V]` 范围收窄为**标签预算**；「无图例 / 立方体状态语法」**已由 V10.3 冻结覆盖**、**不再作为 `[V]` 待裁项**（依据行号见 §四 F1 行追加段）。**收窄的是 `[V]` 待裁范围，不是 F1 判据**——F1 的可视判据（无图例 / 状态语法 / 标签预算）**全部不变**，只是前两项已冻结、不需要人类再裁一次。
> ② **R-2=①（CP-V-Design 吸收 P-1/P-4 实现缺口）**：「**锚点实现**（或判别式改写）/ **帧级判据改写** / **SUP-R9-01~08 正式生效或作废**」三项列为 **CP-V-Design 的闭合条件**，**不是** CP-V-Value 的待办。CP-V-Design 因此**仍为未闭合**（须另批实现补齐）；CP-V-Value 的判据与前置**不变**（B7 五项 + live 重取 + 人类 [V]）。
> ③ **影响**：CP-V 两门三值**均不变**（Design 未闭合 / Value 未闭合〔前置未满足〕/ 整体未闭合）；坐签③（CP5）仍以 **CP-V-Value** 为门；本轮**不宣称 CP-V-Design 闭合**。口径细节以 `checklist.md` 2026-11-01 小节 §六「2026-11-02 D3 落裁登记」为唯一口径源（本节只登记定形面影响）。
> ④ **文件名口径更正（D3 同批登记）**：变更档已由主线程改名 → 实际路径 = `.trae/documents/20261101_模块12_CPV拆分.md`；上文 line 74 的 `20261101_模块12_CPV拆分.md` 与 `checklist.md:220` 同名字样**保留为历史引文、不改写**，引用时以 `模块12` 实路径为准。

## 五、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 委派区现状（F18 呈现 / F19 状态生命周期 / F20 中止工具） | 已闭合支线（代码在 `cherry-studio-v1.9/`） | 稳定 | **阻断 f27**（回退锚点即此现状） |
| 2 | 子会话森林数据源 `services/subagent/subagentTree.ts` | 现役代码（只读消费） | 稳定 | 阻断（须先修 f14 面） |
| 3 | 唯一状态机 + 注册表 `services/subagent/subagentState.ts` | 现役代码（只读消费） | 稳定 | 阻断 |
| 4 | 停止链 IPC `interruptGovernanceChild` / `getGovernanceChildStatus` | 现役 preload/主进程 | 稳定 | 终止降级为"不可用"（不伪造） |
| 5 | 导航 `NAVIGATE_SUBAGENT` + `navPath` | 现役代码（只读消费） | 稳定 | 点进降级为"不可用" |
| 6 | 会话命名（子会话 displayName 增强） | **f29 支线**（后续） | 未就绪 | **非阻塞**：先走现有 `displayName / ref / name` 兜底链 |
| 7 | 终止回执/真实 session 跳转字段 | V10.3 冻结 + H1=A/H2=E/H3=D/H4=A 已裁 | 部分未就绪 | 先内部类型；若需 public schema → s0601；零父 user message；H3 用 `originInputId` |
| 8 | f24 全局双通道测试基线（`test_reports/` 探针资产） | **f24 支线**（W1 同波） | 非阻塞（可用既有探针资产自跑） | 无——仅借用探针资产，不阻塞 f27 开工；f24 与 f27 同属 W1 波，时序上可并行 |

## 六、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 集群树视图模型 + 布局纯函数 | WP-B/C/E | F1/F5 | `services/subagent/clusterTree.ts`（新） |
| 2 | 集群树可视化组件（含点进 + 状态条） | 人类 | F1/F2 | `pages/agents/components/ClusterTree*.tsx`（新） |
| 3 | 入口按钮 + 呼吸态 + 面板外壳 | 人类 | F5/F2 | `pages/agents/components/ClusterTreeTrigger.tsx`（新）+ 挂点 |
| 4 | 终止回执（动作 hook + 薄 IPC + 结构化 tool_result） | 渲染层 | F3/F4 | `useClusterTreeActions.ts` + 主进程渠道 + preload |
| 5 | 性能路径（虚拟化/窗口容器） | WP-B | F6 | `pages/agents/components/ClusterTreeViewport.tsx`（新） |
| 6 | 双通道证据 + 基准 + 活测清单 | 人类/GN-004 | F6/C7 | `test_reports/f27/**` + 本支线 checklist |
| 7 | 支线四锚 + note | 主线/GN-004 | 本目录齐备 | `.trae/specs/f27-agent-cluster-tree/` |

## 七、工作包总览

> 历史 **WP-A~F** 的点级矩阵/冲突图/调度见 [topology.md](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/topology.md)（仅回溯）；V10.3 正式工程执行面 = R0-1~R5-4（见 W1-β 波次重排）。

- 历史 WP-A~F 保留为回溯，不再作为 V10.3 执行单元；V10.3 用 R0 契约/红基线 → R1 状态真相 → R2∥R3 终止与回合/治理 → R4 视觉集成 → R5 双通道/人类门。
- **依赖骨架**：R0 → R1 → R2∥R3 → R4 → R5。

## 八、验收

- **支线门槛**：F1–F6 按 V10.3 口径全满足（§四）；对照物清单齐备（checklist §五）。旧 V4 的 F1–F6 证据不适用。
- **执行模型**：主线程（受人类指挥）按拓扑独立集**并行委派**工作包，回填台账（tasks.md §二）。
- **人类活测**：坐签③ 集群+能力体验（f27+f28，S5 checklist §二.1）；机械化仅为前置闸门，**人类活测为终审**。V10.3 已定 **无图例 + 立方体状态语法**；不再出多套图例。
- **测试计划**：**逐工作包**双通道（topology §八 / checklist §三）；含**性能跟手基准**。
- **失败回退**：见 topology §十（逐工作包回退 + 支线级回退 = F18/F19/F20 委派区现状）。

## 九、风险与降级

| 风险 | 缓解 |
|---|---|
| 大 N 下树渲染卡顿（跟手红线） | WP-E 虚拟化/窗口 + WP-F 基准；阈值不达标即回退为"限量展开" |
| 新 IPC 载荷触及 `public/schema`（§4.12） | 走 s0601 作为**接口前置**；f27 不写 public/；不可用时终止回执先内部类型（I6 终止不依赖） |
| cherry 渲染层挂点与 f25/f26/f29 相交 | 文件级隔离 + 占位避让（S5 §6.3）；f30 收敛段兜底 |
| 主进程改动不热加载（须重启 dev） | 调度：主进程改动后受控重启（`AGENTS.md §4.13` 陷阱⑤） |
| 命名未就绪（f29）导致树节点难辨识 | 非阻塞：现有 `displayName/ref/name` 兜底；f29 落地后自动增强 |
| 「合规外形」假闭合（四锚齐备但不可开工） | 逐工作包 brief「边界/接口/判据/禁区」+ 逐次委派台账（教训 §6.2/§6.4） |

## 十、写前闸门（s0401 判定记录）

- **触发场景**：写入**工程交接锚点**（spec 四锚 + note）。
- **场景归类**：工程交接锚点（**非**核心资产、**非**跨模块破坏性动作）。
- **命名/格式校验**：目录 `f27-agent-cluster-tree`（遵 `fN-<slug>`）；文件 `spec.md / topology.md / tasks.md / checklist.md / note.md`（遵四锚）；含三段交接 / 修订记录 / 依据 —— **合规**。
- **判定结果**：**ALLOWED**（放行，回常规写盘）。
- **回滚锚点**：新目录，删除即回滚；无既有资产被覆盖。

## 十一、GN-004 审查记录

- **T1（f27 支线四锚组织审查）**：**T1 已执行 = 警示放行（无 HARD）**（主线程拉起，2026-10-15；记录见 `note.md §五「审查记录（T1）」`）。
  - 4 项就地修正（SOFT #3 独立集口径 / SOFT #7 `[V]` / 观察 #8 f24 基线输入 / 观察 #9 挂点收敛）**已 4/4 清**（见 note §〇）。
  - 对照物清单（GN-004 必备输入）：四锚 + 点级矩阵 + 冲突图 + 调度设计 + 台账 + 双通道测试计划 + 假设清单 + 回退点清单 → 见 checklist §五（**全在案**）。
  - T1 输出为**行为约束**；`[SOFT_BLOCK]` 须由主线程转 AskUserQuestion，不得自行绕过。
- T2（关键检查点）：[执行中逐次填充]
- T3（交付前）：[待填充]

## 十二、交接状态（三段交接）

- **(1) 工程过程**：读 S5 上游四锚 + 教训 §六/§七 + 方法论 §4.6/§4.7/§4.8 + `AGENTS.md` → 读备忘点 6 → 勘察 F18/F19/F20 已闭合残留锚点与现役实现（`subagentTree/subagentState/subagentTerminal/delegationAbort/navPath/subagentBatch/Sessions.tsx/preload`）→ s0401 写前闸门（ALLOWED）→ s0203 拆分编排 → 产出四锚 + note。
- **(2) 交接状态**：**f27 四锚 + note 已落盘**（工作包级 topology + 逐次委派台账 + 双向覆盖 checklist）；**状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**；R0-M13 修订包已交付（G0-r2），GN-004 P0/P1 修复批已落，R0-M13 已闭合（警示放行级），R1~R5 未启动）；旧 V4 工作包 B0~B7 台账见 `tasks.md`，**均不得据此称 V10.3 完成**。
- **(3) 最终结果**：产出 = 本目录 5 档；未闭合项与接续入口见 [note.md](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/note.md)。

---

## 十三、2026-11-01 CP-V 拆分登记（W1-INFRA · append-only）

> 授权：人类 2026-11-01 批#2 裁决 #3。本节为该裁决在**定形面**的落地登记；判据细节以 `checklist.md` 2026-11-01 小节为准（唯一口径源），本节不复制其表格。

### 一、定形面变更（追加，不删原文）

| 项 | 变更 |
|---|---|
| §四 `[V]` 段（line 72） | 追加「CP-V-Design / CP-V-Value」两门定义与前置，原 `[V]` 双闸门纪律原样保留并**整体迁移到 CP-V-Value** |
| 检查点引用 | §四 原引 `checklist.md §四（CP-V）` → 现为 `checklist.md §四` 两行 + `checklist.md` 2026-11-01 小节 |
| 不变量（§三） | **未改**（I1~I10 逐条不变；本次拆分不触及状态/身份/终止/回合任何不变量） |
| 闭合判据（§四 F1~F6） | **未改**（F1/F5 判据原文不变；变的只是其 `[V]` 落点归属） |
| 验收（§八） | **未改**（坐签③ 仍为终审；拆分只改门位，不改终审点） |
| checklist.md §四 检查点表 | **行级替换**（原 CP-V 单行 → CP-V-Design / CP-V-Value 两行），**非纯追加**；原行以引文保真保留在 checklist.md 2026-11-01 小节 §一，可一键还原（GN-004 O-3 显式披露） |

### 二、三值

| 门 | 三值 |
|---|---|
| CP-V-Design | **未闭合**（材料已达可判阈值；GN-004 结论见 `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §十一`） |
| CP-V-Value | **未闭合（前置未满足）**（B7 共享面 0/5；r9 轮 V2a/V2b/V3/V4 未执行；人类 [V] 未取得） |
| CP-V 整体 | **未闭合** |

### 三、三段交接（本节）

- **(1) 工程过程**：读 §四 `[V]` 段 + §三 不变量 + §八 验收 → 读批#2 裁决 #3 → 在 §四 line 72 处**追加**拆分段（原句保留）→ 追加本节（变更清单 / 三值 / 确认不变量与判据未改）。
- **(2) 交接状态**：定形面**已登记**；两门**均未闭合**；不变量 I1~I10 与判据 F1~F6 **逐条未变**（可独立复核：本节 §一 第 3/4/5 行）。
- **(3) 最终结果**：仅追加两处（§四 追加段 + 本节）；无删除、无静默改写、无闭合声明。

### 四、2026-11-02 Design 补齐批 + 复审修正批结果（append-only）

> 本节由 2026-11-02 复审修正批（GN-004 `ses_e639e2c2effeZIEbD6VxoJSoju` = 警示放行 + SOFT_BLOCK SB-B）追加；逐条证据 → `test_reports/f27/w1/design_gap_close/FIX_LOG.md`。

**定形面一行结论**：**2026-11-02 Design 补齐批：① 清 / ② 部分清（离线；5 项判据已实装、运行态未执行）/ ③ 未清（≥2 子项：SUP-R9-01 呼吸 + SUP-R9-05 淡入）**。

- **CP-V-Design**：**未闭合**（②③ 未全清 + GN-004 待复审）。
- **CP-V-Value / CP-V 整体**：**未闭合**（前置未满足，不变）。
- **无新增/删除不变量**；F1~F6 判据原文未改；无闭合声明。

### 五、2026-11-02 r3 实现批 + r3b 复审修正批（append-only · 定形面未变）

> 授权：人类 2026-11-02 裁 **S1 = 两项残余都实现（不作废）**（r3）。r3b = GN-004 r3 复审 `ses_e6324fa5cffe5A63rQt3Oo0jzk`（警示放行）P1 修正。
> 证据：`test_reports/f27/w1/design_gap_close/r3/`（r3）+ `r3b/`（r3b）。

- **结构面未变**：不变量 I1~I10、闭合判据 F1~F6、CP-V-Design / CP-V-Value 门位与依赖、工作包 / 装置 / 调度边 —— **逐条未改**；本轮只有产品实现 + 证据 + 锚点登记。
- **③-01 设计语义冲突（新，待人类裁）**：实现面 = **入口 chip 呼吸**（按 S1 记录实现），与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 的冻结表述（入口呼吸仍唯一由 `clusterActivity` 决定）冲突；而 `SUP-R9-01` 自身作用域逐字为「**根节点呈现**」/「呼吸振幅 ×1.30」。冲突全文 + 选择题 → `r3b/DESIGN_CONFLICT_GATE.md`；**本叶不代裁、未改设计正本**。
- **P1-2 已修（add-only）**：既有锚 `data-cluster-tree-breathing` 恢复 `= active`；preparing 语义只由新锚 `data-r9-entry-breathing` 承载。
- **P1-3 已修**：静态守卫改为真实绑定表达式 + 反事实（`r3b/guard_counterfactual.log`）。
- **三值**（2026-11-03 r4b 更正）：③-01 = **已裁 = 解释 A（根立方体）；r4 → r4b 修正为 fill-opacity ×1.30；实现达成（离线）/ 待 live**；③-05 = **实现达成（离线）/ 运行态当前不可判定**；CP-V-Design = **未闭合**。
  - **原文保真（更正前 r3b 口径，2026-11-02）**：「③-01 = **实现达成（离线）/ 设计语义待裁**」——该「待裁」已由人类 2026-11-02 裁定（解释 A）消除，本节不静默删除原表述。
- **三段交接**（r3b 历史口径；**最新状态见 §六**）：(1) 过程 = 读设计/判据 → r3 实现 → GN-004 r3 复审 → r3b 修 P1-2/P1-3 + 补跑 cherry → 登记冲突；(2) 状态 = ③-01 语义待裁、③-05 运行态待 live、CP-V-Design 未闭合；(3) 结果 = 既有锚语义复原 + 80 cherry tests 绿 + 211 模块12 tests 绿；无闭合声明。

### 六、2026-11-02 r4 + 2026-11-03 r4b 修正批（append-only · 定形面未变）

> 授权：人类 2026-11-02 裁定 ③-01 原义 = **根（root cube）preparing 呼吸**（解释 A）；r3/r3b 的入口 chip 实现回滚。
> r4b = GN-004 r4 复审 `ses_e62f4246dffe3644p2Mt4Gkh7c`（警示放行）P1-1 / P1-2 / P2-3 修正。
> 证据：`test_reports/f27/w1/design_gap_close/r4/`（r4）+ `r4b/`（r4b）；变更档：`.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md`（r4）、`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md`（r4b）。

- **结构面未变**：不变量 I1~I10、闭合判据 F1~F6、CP-V-Design / CP-V-Value 门位与依赖、工作包 / 装置 / 调度边 —— **逐条未改**；两批只有产品实现 + 证据 + 锚点登记。
- **③-01 实现面（r4 已落）**：根立方体 `data-r9-root-breathing="1"`（仅 root && preparing）；传递链路 `ClusterTreePanel.rootPhase → ClusterTreeIso → ClusterTreeCanvas → IsoNode → Cube`；chip 呼吸回滚为唯一 `clusterActivity`。
- **③-01 呼吸机制（r4b 已修）**：r4 的 `transform: scale(1.026)`（基准错取自一次性 `g4SettleIn` 的 0.02）**作废**；改为**只复用既有 running 呼吸参数**——通道 `fill-opacity`、基准 `1 − 0.92 = 0.08`、振幅 `×1.30 = 0.104`、低位 `0.896`、周期 `3.2s ease-in-out infinite`；`transform-box` / `transform-origin` / `scale` 全部删除；既有 `g4BreatheRight` 规则**未删未改**。
- **设计正本未改**：`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动；**本叶不代签 [V]、不宣称 CP-V-Design 闭合**。
- **三值**：③-01 = **实现达成（离线，fill-opacity ×1.30）/ 待 live**；③-05 = **实现达成（离线）/ 运行态当前不可判定**（两批未动，用例仍绿）；CP-V-Design = **未闭合**（须 GN-004 r4b 复审 + live）。
- **三段交接**：(1) 过程 = 设计正本 + 人类裁定 → r4 落实解释 A（含 chip 回滚）→ GN-004 r4 复审（警示放行）→ r4b 修 P1-1/P1-2/P2-3 → RED/GREEN/反事实/回归 → 四锚 append；(2) 状态 = ③-01 机制已合规（离线）、live 与 GN-004 r4b 未取、CP-V-Design 未闭合；(3) 结果 = `r4b/GREEN_run.log` 4/4 + module12 15 files / 213 tests + tsc rc=0 + cherry 10 files / 80 tests（2 files 当前不可判定）。


---

## 2026-11-03 r6 产品修：真同帧 + assistantText 供源（append-only）

> 人类裁决 **B：真正同帧**（SB-A 前提不成立；两项都产品修）。写面 = 模块12 + f27 列名 cherry
> `ClusterTreeTrigger.tsx`；**未改设计正本 / public / .eureka / AGENTS / opencode / f34/f36**。
> 变更档：`.trae/documents/20261103_模块12_CPV真同帧与相位接线.md`（`模块12-20261103-03`）。
> 证据：`test_reports/f27/w1/design_gap_close/r6/`。

### 机制

- **start 同 commit 注入真实节点**（`ClusterTreeTrigger.tsx`）：ghost 的 intentKey 记录 childKernel；
  start 帧把 `childKernel→childCherry` 写入 `kernelToCherryId`（与 ghost 删除同一状态更新）；
  入口在同一 render 追加 optimistic delegated child ⇒ `buildHostClusterTree` 立刻产出真实节点。
- **视图层一帧 overlap**（`swapHold.ts` / `ClusterTreeIso.tsx`）：ghost 从 `intentGhosts` 消失且
  真实节点已在 VM ⇒ 本 commit 仍以 `data-r9-ghost="1"` 渲染 ghost（overlap），真实节点输出
  `data-r9-swap-mode="same-frame"` / `gap-frames=0` / `gap-ms=0`；下一 rAF 撤下 ghost。
- **第三态撤回**：`data-r9-swap-ghost` 已移除；hold 仅作隐藏实现（真实节点未上屏时 ghost 继续
  `data-r9-ghost` 驻留，3s 上限）。
- **cancel / timeout**：沿用 removing 语义，不延长、不标记。**restored**：同 start 注入路径 ⇒
  同帧 overlap + 标记后撤下，不留可见幻影。
- **根相位**：`rootTurn.endedAt !== null` ⇒ `progressEvidence.assistantText` → Panel
  `refineRootPhase`（`preparing + assistantText → working`；无证据保持 preparing；idle 不提升）。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | 替换 commit `ghost=1/real=1` + `same-frame` + `gap=0`；下一帧 `ghost=0`；旧 live 帧回放新规则 `hole_frames=0` |
| 根相位 assistantText | **实现达成（供源已接线）/ live 当前不可判定** | `progressEvidence.assistantText` 生产透传；Panel 判据 23/23 |
| CP-V-Design | **未闭合** | live 未执行 + cherry r9intent 旧契约闸门 |

### 证据与回归

- 证据：`r6/RED_FIRST_R6.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R6.md` /
  `BEFORE_AFTER_R6.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log` /
  `cherry_tests.log` / `replay_before_fix.log` / `replay_after_fix.log`。
- module12 **18 files / 236 tests passed**；`tsc --noEmit` **exit=0**。
- 红先证：`RED_run.log` 3 failed（改前语义）；`replay_before_fix.log` `hole_frames=97 / gap_ms=1242.2`。
- 改后回放：`replay_after_fix.log` `hole_frames=0 / overlap_frame=816 / gap_frames=0 / gap_ms=0`。
- cherry（10 文件逐个）：8 pass；1 fail = `ClusterTreeTrigger.r9intent.test.tsx:505`「无 seam ⇒ 同帧归零」
  （r5 旧契约，与人类裁决 B 冲突；**未改未列名 cherry** ⇒ 闸门）；1 文件不存在
  （`ClusterStateIntegration.r1.test.tsx` 不在仓库/include）。

### 闸门（有）

- 精确路径：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx:505`。
- 最小改法：该行断言改为「start 后 ghost 仍可见（`data-r9-ghost="1"`）或 optimistic 真实节点已在场」，
  追加一帧后 `ghost=0`；`data-r9-entry-pending` 仍为 0。
- 备选：撤销 overlap（ghost start 即删）——与任务「替换帧 ghost=1/real=1」冲突，不采用。

### live

- **未执行**：`avail=9571MB` 达标，但存在其它活跃 dev `dev-22`（`electron-vite dev` node pid 35244 /
  user-data-dir `test_reports/instances/dev-22`）；任务硬门「无其它活跃 dev」不成立。
- 未占端口、未起进程、未触碰共享核 4096（owner 36228）/ 桥 8770（owner 39560）。

### 口径注记

- 替换帧采用**一帧 overlap**（ghost=1 且 real=1）以满足任务「替换帧 ghost=1/real=1、下一帧 ghost=0」；
  与 `CP_V_DESIGN.md:268`「无 overlap」字面存在口径差，已登记；**设计正本未改**。
- `gap=0` 的权威证据 = 同一 DOM 快照 ghost 与 real 同现（真实渲染路径），非 hold 计数器自指。

---

## 2026-11-03 r7 产品修：真无 overlap + 相位单源（append-only）

> 人类裁决 **A = 真无 overlap**；`ClusterTreeTrigger.r9intent.test.tsx:505` **保留不改**
> （设计契约 `CP_V_DESIGN.md:267-268`）。写面 = 模块12 + f27 列名 cherry
> `ClusterTreeTrigger.tsx`；未改设计正本 / public / .eureka / AGENTS / opencode / f34/f36。
> 变更档：`.trae/documents/20261103_模块12_CPV无overlap与相位单源.md`（`模块12-20261103-04`）。
> 证据：`test_reports/f27/w1/design_gap_close/r7/`。

### 机制

- **real 出现即撤 ghost**（`swapHold.ts` / `ClusterTreeIso.tsx`）：只要
  `resolveChild(intentKey) ∈ realNodeIds`，本 commit 加入 `suppressed`，**无论 ghost 是否仍在
  `intentGhosts`**；`renderedGhosts` 过滤 suppressed ⇒ 同一 commit ghost=0 + real=1。
- **无 carry / 无 hold / 无第三态**：ghost 离开状态机且 real 未到 ⇒ 不驻留；
  cancel/timeout 不延长、不标记；restored 不留幻影。
- **gap 复算**：`gapFrames = frame − ghostFrame`；`gapMs = performance.now() − ghostLastNow`；
  按 commit 缓存（`frameNowRef`），不是常量。
- **start 同 commit**：trigger render 期同步记录 child kernel ⇒ optimistic 真实节点同 commit 注入；
  real 先于 start 到达时由视图层抑制覆盖。
- **相位单源**：Panel 删除二次 `refineRootPhase`，`data-r9-root-phase` 只消费 trigger 的 `rootPhase`；
  `assistantText` 证据 = 当前回合非空 `main_text` + `endedAt >= turnStartAtMs`；
  `deriveGeneratingForPhase` 使 `turnStartAtMs=null` 且无 child/pending ⇒ idle（消除伪 working 脉冲）。

### 三值（离线）

| 项 | 三值 | 依据 |
|---|---|---|
| 真无 overlap（SUP-R9-05） | **已闭合（实现达成）** | 替换 commit ghost=0/real=1；同现=0；gapFrames=1 / gapMs 实测；505 绿 |
| 相位单源 | **已闭合（实现达成）** | Panel 相位 === trigger 输入；preparing+assistantText 不提升；null 脉冲门控 |
| CP-V-Design | **未闭合** | live 未执行（本叶禁起 dev）+ r9phase reload 断言闸门 |

### 证据与回归

- `r7/RED_run.log` 3 failed（`AssertionError`）；`r7/GREEN_run.log` 3 files / 25 tests passed。
- module12 **19 files / 245 tests passed**；`tsc --noEmit` **exit=0**。
- cherry（10 文件逐个）：**9 pass**，含 `r9intent` **exit=0（505 绿）**、`r9e2e`（start 后 ghost=0）；
  **1 fail** = `r9phase` reload 断言（`expected 'idle' to be 'working'`，r7 设计变更闸门）。
- 回放：`replay_before_fix.log` `hole=97 / gap_ms=1242.2`；
  `replay_r7.log` `hole=0 / overlap=0 / gap_frames=1 / gap_ms=233.7`。

### 闸门（有）

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx:187-193`
  「reload（turnStartAtMs=null）⇒ working」与 r7 B3 冲突；未改未列名 cherry，需人类裁 reload 语义或授权改断言。
- `r9intent:505` **已绿**，不再是闸门。

---

## 2026-11-03 r8：同帧收口（空窗=0 / 同现=0）+ 相位接线（append-only）

> 人类裁决 **A = 真无 overlap**；reload 按设计 `:129`（reload ⇒ working）；assistantText 接入 `hasProgress`。
> 变更档 `.trae/documents/20261103_模块12_CPV同帧收口与相位接线.md`（`模块12-20261103-05`）；
> 证据 `test_reports/f27/w1/design_gap_close/r8/`。

> **口径更正（r8）**：r7 的「回放 hole 97→0」为**无效判据**（GN-004 SB-B：
> `replay_r7.py` 对 `[first_ghost, first_real)` 无条件返回 ghost=true，自相矛盾）。
> r7 live 事实 = ghost 420–422、real 首现 427 ⇒ **空窗 4 帧 / 75.0ms**（同现 0）。
> r8 结论仅在离线回放/单测成立；**live 仍待 GL 合窗验证**。

### 机制

- `swapHold.ts`：`suppressed`（real 已在 VM ⇒ 同 commit 撤下）+ **有界 carry**
  （`SWAP_CARRY_MAX_MS=1000`；ghost 已离开状态机、real 未到 ⇒ 快照继续渲染；超界 `expired` fail-closed）；
  `composeRenderedPlacements` 统一合成并按 suppressed 过滤。
- `ClusterTreeIso.tsx`：`renderedGhosts = composeRenderedPlacements(ghostPlacements, plan)`；
  提交后按实际渲染帧回写 `GhostRecord.frame/nowMs`（gap 复算源）。
- `ClusterTreeTrigger.tsx`：`hasProgress` 追加 `assistantTextEvidence`（门控 = 当前回合非空 `main_text`
  + `endedAt >= turnStartAtMs`）。
- `rootPhase.ts`：`deriveGeneratingForPhase` 改为 `rootTurnActive === true ⇒ true`
  ⇒ reload（`turnStartAtMs=null`）落 **working**，不落 idle。

### 三值（离线）

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧收口（空窗=0 / 同现=0） | **已闭合（实现达成）** | live 帧回放 hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4 |
| 相位接线（assistantText + reload） | **已闭合（实现达成）** | 纯函数序列 `idle→preparing→working→idle`；reload=working；cherry r9phase 绿 |
| live（真实运行） | **当前不可判定** | 本叶只做代码+单测，live 由 GL 合窗排程 |
| CP-V-Design | **未闭合** | live 未执行 |

### 证据与回归

- RED（改前）：空窗 4 帧 / 75.0ms、reload idle、assistantText 仍 preparing → `AssertionError`。
- GREEN：6 files / 55 tests；module12 **20 files / 259 tests**；`tsc --noEmit` **exit=0**。
- cherry（10 文件逐个）：**10 pass**（`r9intent` / `r9phase` / `r9e2e` 全绿）。
- 回放（生产 planner）：`firstGhost=420 / firstReal=427 / hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4`。

---

## 2026-11-03 收口准备与 GN-004 复审（append-only）

> **性质**：收口准备，不是闭合声明。证据包 = `test_reports/f27/closeout_package.md`；live = `test_reports/f27/w1/{live_r8_20261103,reload_fix_20261103}`。
> **GN-004 复审** = `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`：**警示放行（CAUTION-PASS）**，无 `[SOFT_BLOCK]`。

### 定形面结论（不变量 / 判据原文未改）

| 项 | 三值 |
|---|---|
| CP-V-Design ①②③（材料层已出证） | **已闭合**（③ 经 `SUP_R9_DISPOSITION.md §十` = 7 生效 / 1 作废） |
| CP-V-Design 整门 | **条件性可闭合（未闭合）**：待 Gate D 口径确认 + GN-004 结论落账 + ①′ 处置 |
| CP-V-Value | **未闭合（前置未满足）**：B7 0/5 + V2a/V2b/V3/V4 未执行 + 人类 `[V]` 未取得 |
| CP1~CP4 | **当前不可判定**（待检查点重签；CP1 的 s0601 已由 cluster IPC 1.1.0 实落） |
| CP5 / CP6 | **未闭合** |
| f27 支线 | **未闭合、不可终签** |

- **G1/G2/G3 不在 CP-V-Design 闭合面内**（f27 写面外）；只阻断支线整体 / 交付终签。
- **不变量 I1~I10、判据 F1~F6 原文未改**；无闭合声明、未代签 `[V]`。

---

## 2026-11-04 B7 五项推进（append-only 状态）

- **B7 技术面 = 5/5 真实绿样本**（私面隔离窗口：真实核 4096 + 真实模型回合 + 0 SSE 客户端）；证据 = `test_reports/f37/b7/run_20261104/`。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **CP-V-Value 前置 = 未满足（严格共享单窗口口径）**；技术面 5/5 已证；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- 上文「B7 0/5」为本轮前历史；不重写，按本节为准。f27 仍 **未闭合、不可终签**。

---

## 2026-11-05 f34 契约 1.2.0 渲染层 record 投影适配（append-only）

> **授权/来源**：f34 收口叶适配请求；契约 1.2.0 已落 `public/schema/subagent/root_terminal_record.schema.json`（1.0.0）并放宽 `ClusterTerminateResult.record` 为 `oneOf [TerminalRecord, RootTerminalRecord]`。本叶只做渲染层类型投影适配，不改行为、不改 `public/`、不碰 f34 代码。
> **变更档**：`.trae/documents/20261105_模块12_f27rootRecord类型适配.md`（`模块12-20261105-01`）；证据：`test_reports/f27/root_record_typecheck/`。

### 定形面结论（判据 / 不变量未改）

- **I1~I10、F1~F6 原文逐条未改**；无新增/删除判据，无新 `[V]`，无闭合声明。
- 投影口径对齐契约 1.2.0：`TerminalRecordScope = ClusterTerminateScope | 'root'`；`RootTerminalRecord` 与 public schema 1.0.0 同构；`TerminalRecordLike = TerminalRecord | RootTerminalRecord`；`ClusterTerminateResult.record` 放宽为 `TerminalRecordLike | null`。
- **请求侧 `ClusterTerminateScope` 不变**；`record.scope === 'subtree'` 分支不变（`root` 自然落 `[id]`）。

### 三值

| 项 | 三值 |
|---|---|
| hook 类型投影（本叶写面内） | **已闭合（红先证通过）** |
| `typecheck:web` 全绿 | **未闭合（下游窄投影闸门）** |
| `typecheck:node` 全绿 | **未闭合（主进程契约测试 + 本轮前无关项）** |
| f27 支线 | **未闭合、不可终签**（不变） |

### 闸门（本叶不越界）

1. `modules/模块12_集群树可视化/src/view/types.ts:64-75`（f27 自有，但不在本叶「只写该文件」写面）：结构副本仍窄，需同步 union。
2. `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts:516-518`：`projectM4` 返回类型仍窄（不在 §4.2.1 列名面）。
3. 前置无关项：`R2C1DetailSafe.r2c1.test.tsx:17` 缺 ISO 导出；`EurekaAgentService.R9BusContract.test.ts:140` `service.invoke: unknown`。

### 三段交接（本节）

- **(1) 工程过程**：读 hook + public schema 1.2.0 → 语义定位（行号漂移）→ RED（root record 赋旧类型 TS2322）→ 最小类型适配 → GREEN（同 probe 翻转 + 窄类型仍拒绝 root）→ 全量 typecheck 取证。
- **(2) 交接状态**：hook 投影已适配；`typecheck:web/node` 因下游窄投影**未绿**，闸门包在案；未改行为、未改 `public/`、未起 dev、未碰共享面、未 git。
- **(3) 最终结果**：见变更档第四章 + `test_reports/f27/root_record_typecheck/README.md`；无闭合/无代签。

### 2026-11-05 叶 2 追加：module12 结构副本补齐（关闭闸门 1）

- **写面**：`modules/模块12_集群树可视化/src/view/{types.ts,NodeActionPanel.tsx,ReceiptDrawer.tsx,index.ts}` + f27 四锚/note + 变更档 + 证据目录；**未改 `public/`、f34、cherry 任何文件、其他 modules**；未起 dev；未碰共享核/桥；未 git。
- **定形面判据未改**：I1~I10 / F1~F6 原文逐条不变；根记录仍为 M13 的**同构兄弟**（`TerminalRecord` 15 字段逐字不变）。
- **结果**：module12 `TerminalRecordScope` / `RootTerminalRecord` / `TerminalRecordLike` 已落，`ClusterTerminateResult.record` 与 `ClusterTreeActions.terminateNode` 结果类型同步放宽；消费侧两处 `TerminalRecord` → `TerminalRecordLike`（只读投影，无行为变化）。
- **三值**：module12 类型适配 = **已闭合（红先证通过）**；`typecheck:web` record 不兼容 = **清零**（余 2 条本轮前无关）；`typecheck:node` = **1 条闸门 2（cherry 测试，写面外）+ 1 条本轮前无关**；f27 支线仍**未闭合、不可终签**。
- **闸门 2 包**：`clusterActionsContract.test.ts:516-517`（`projectM4` 窄返回）+ 补丁建议，见 `test_reports/f27/root_record_typecheck/README.md`「闸门包」。

---

## 2026-11-05 叶 3：cherry 主进程契约测试 `projectM4` 类型适配（append-only · 关闭闸门 2）

> **授权/来源**：人类 2026-11-05 J 组写面（仅 `clusterActionsContract.test.ts` 的 `projectM4` 返回类型 `TerminalRecordLike` 适配）。
> **变更档**：`.trae/documents/20261105_模块12_f27rootRecord类型适配.md` 第六章；证据：`test_reports/f27/root_record_typecheck/typecheck_node_{before,leaf3_after}.log`。

### 定形面结论（判据 / 不变量未改）

- I1~I10、F1~F6 原文逐条未改；无新增/删除判据，无新 `[V]`，无支线闭合声明。
- 仅测试侧类型投影放宽：`projectM4` 返回 `{ record: TerminalRecordLike | null }`；断言 / `projectM9` / `projectM10` / 其他行为不变。

### 三值

| 项 | 三值 |
|---|---|
| cherry 主进程契约测试 record 类型（闸门 2） | **已闭合（红先证通过）** |
| `typecheck:node` record 面 | **清零** |
| `typecheck:node` 整体 | **RC=2，仅剩本轮前无关项 `R9BusContract.test.ts:140`** |
| f27 支线 | **未闭合、不可终签**（不变） |

### 三段交接（本节）

- **(1) 工程过程**：读 `projectM4` + hook 类型 → RED（全量 typecheck:node 复现 517 TS2322）→ 加 `TerminalRecordLike` import + 放宽返回类型 → GREEN（record 错误 0）→ 证据/四锚/note append。
- **(2) 交接状态**：闸门 2 关闭；record 面清零；残余仅预存在无关项；未改行为、未改 `public/`、未起 dev、未碰共享面、未 git。
- **(3) 最终结果**：证据 + 复算命令见 `test_reports/f27/root_record_typecheck/README.md`；无闭合/无代签。
