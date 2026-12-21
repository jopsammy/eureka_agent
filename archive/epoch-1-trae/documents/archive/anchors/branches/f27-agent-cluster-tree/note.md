# f27 · agent 集群树 · note（长程分析中间锚点）

> **V10.3 冻结覆盖（2026-10-23）**：样张 `test_reports/f27/redesign/v10.3-frozen/` 冻结；旧图例/旧点击/旧 F4 口径为历史。新 W1-β 波次见 [20261023_模块0_V10.3冻结与W1β波次重排.md](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)；R0~R5 与组级拓扑见 [w1b_topology_reoptimization.md](file:///d:/eureka_agent/test_reports/f27/redesign/w1b_topology_reoptimization.md)。**H1=A / H2=E（原子终止帧 = 单条 `TerminalRecord`）/ H3=D（originInputId）/ H4=A 已裁。** 生产未改、W1-β 未闭合。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **锚位**：S5 支线 f27 的**中间锚点（note）**。外置不占常驻上下文，仅在回溯/续接时按需读取。
> **纪律**（`rules-5 §三`）：含四字段（做到哪了 / 为什么 / 未闭合项 / 接续入口）；按认知层分区（阅读记录 / 诊断草稿 / 审查记录 / 终态处理）；诊断草稿同时为 EC-6 Level 1 静默记录层。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行修正——独立集口径改「分层/关键路径宽度」；图例造型 + 呼吸态阈值标 `[V]`；§五 补 f24 输入行；I9 挂点收敛为 `AgentNavbar`。详见 §〇。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（独立集 §五 / 自检 §十一 / brief §八 / 冲突图 §四 / 点级矩阵 §三 / 重开 §十三 / 回退 §十；文件所有权图 §6.3 / 契约冻结门 §6.1）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。
> **修订记录 v4（2026-10-17，W1 首批与裁决落实）**：§三 未闭合项 2 回填（IPC 裁决 = b 正式契约化，s0601 链上）+ 新增行 7（§六-1 actor 裁定接受）；§四 接续入口翻页（B0/B1 完成 → 契约化链 → IS2）；§五 补 GN-004 记录（W1 裁决批 + 契约化适配包）。仅改本支线目录。
> **修订记录 v5（2026-10-19，F34 联动协同）**：新增 §三 未闭合项 8（F34「疑似卡死/仲裁中/已终止」接入 f27 节点状态与处置入口）+ §四 协同指针；**登记仲裁联动设计面停手**（待协同锚点共识）。四锚主体不改；基线 IS2 不受影响。仅改本支线目录。
> **修订记录 v6（2026-10-19，正式移交 W1-β）**：**人类裁决 = f27 挂起，正式移交隔壁线程；F34+F27 作为 W1-β 并列运行**。本支线所有权、contract 裁决、IS2、B6 与 F34 联动协商**整体移交 W1-β**；S5 主线（原线程）退出 f27。移交载体 = [20261019_模块0_F34F27_集群树仲裁联动协同.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md)。
> **修订记录 v7（2026-10-20，W1-β：契约落定 + IS2 交付 + 集成）**：① contract 1.0.0 **已落定**（人类批准 + Geass execution_succeeded；schema 9152B / md5 `15da14ee1051096696ad2306fc7579b5`，与草案逐字节一致）；② IS2 `{WP-B,WP-C,WP-E}` 三叶交付（task_id 见 tasks v9）；③ 主线程集成：`ClusterTreeTrigger` 注入 `panelComponent={ClusterTreePanel}`，三测试合并 **27/27 绿** + web typecheck **exit 0**；④ 未闭合：WP-F 基准、BV `[V]`、节点动作按钮接线、投影锁定、CHANGELOG 登记。仅改本支线目录。

> **修订记录 v8（2026-10-21，W1-β 技术收尾叶）**：F3/F4 节点动作 UI 接线（复用既有 WP-D hook；根节点不可终止、空留言短路、失败/部分成功可见）、契约投影锁定测试（public schema 1.0.0 + TS `@ts-expect-error` 双拒绝）、WP-F 大 N 基准（`test_reports/f27/wp-f/bench.json`，阈值未裁定）。证据 = `test_reports/f27/final_tech/**`。**未宣称支线闭合/可进坐签**；未改 `public/**`/核/桥/dev。本叶写面 = cherry 渲染层/测试 + 证据域 + 本支线目录（追加）。

---

## 〇、v2 修正记录（GN-004 T1 警示放行 · 就地修正）

> 触发：GN-004 T1 对 f27 四锚组织审查 = **警示放行（无 HARD）**，4 项就地修正；约束「只改本目录、不触 core、保留已达标内容」。**四档均已清（4/4）。**

| 档 | 修正内容 | 落点 |
|---|---|---|
| **SOFT #3**（独立集口径） | §五 标题改「独立集与调度（**分层宽度/关键路径宽度**）」；澄清 **全域 MIS = `{B,C,D,E}` 宽 4**、本支线**分层/调度宽度 = 3**（D 前置 IS1 为 MIS 上界内自愿降载，附 D-IS1 三条调度理由）；B4 自检口径同步校正 | `topology.md §五 / §十一-B4` |
| **SOFT #7**（价值判断 `[V]`） | 图例/几何风造型（裁决⑱）+ 呼吸态阈值 标为 `[V]` 节点，声明 **GN-004 + AskUserQuestion 双闸门** | `tasks.md §一（BV）/ topology.md §八-WP-B&WP-C / checklist.md §四（CP-V）/ spec.md §四` |
| **观察 #8**（输入契约） | §五 补入「f24 全局双通道测试基线」输入行（**非阻塞**，可用既有探针资产自跑；f24 与 f27 同属 W1 波） | `spec.md §五` |
| **观察 #9**（挂点收敛） | 经核 **`AgentChat` 非 S5 §6.3 登记的 f27 交集** → I9/§四 conflict 图/§八 brief 挂点收敛为 **`AgentNavbar`**；新增交集路径登记为重开条件（`topology §十三` / `checklist §六`） | `spec.md §三-I9 / topology.md §四/§三-WP-C/§八/§十三 / checklist.md §六` |

**逐条清账**：SOFT #3 ✅｜SOFT #7 ✅｜观察 #8 ✅｜观察 #9 ✅（**4/4 清**）。

---

## 一、阅读记录（原始材料摘要，不做判断）

- **S5 上游四锚**：`s5-finalization/`——f27 覆盖备忘点 **6**；写面 = cherry `pages/agents/**`、`services/subagent/**`；依赖 F18/F19/F20（闭合）；波次 **W1**；回退 = 委派区现状；闭合判据 = 集群树可视 + 点进 + 终止 + 留言；**跟手**达标；C9 泛化。
- **教训**：`03_S5规划优质实践记录.md`——§六 支线四锚**落地深化标准**（工作包级六列 / 从交付物反推 / 工作包级冲突图 + 独立集 / 逐次委派台账 / 判据↔工作包双向覆盖）；§七 **整体方案支线 + spec 四级层级判定**（f27 = 中层语义级）。
- **方法论**：`02_S5_Spec方法论建设总纲.md`——§4.6 拆点四步 / §4.7 自检 A–E / §4.8 集群树构造 F 组 / §3.5 准入三问。
- **备忘点 6 原文要点**：集群树按钮（呼吸态/灰占位）；点开是从主会话为根的整树；节点=一个 subagent，随时点进；树上可终止任一节点并可选留言给上级；低调显示整体运行状态；性能跟手不卡顿；图例沿用「性冷淡·几何风」（2D 即可）。
- **现役实现勘察**（cherry-studio-v1.9）：`subagentTree.ts`（`SubagentForest`/`buildLayeredDelegation`）；`subagentState.ts`（9 态状态机 + 注册表 + 派生投影）；`subagentTerminal.ts`（终态帧消费）；`delegationAbort.ts`（人类中止收口）；`navPath.ts`（`NAVIGATE_SUBAGENT`/navPath）；`subagentBatch.ts`（batch/aggregate/section/collapse）；`subagentVisual.ts`（role→图标/配色查表）；`Sessions.tsx`（委派区=**列表**，分节/缩进/逐层展开/呼吸点）；`RunningPulse.tsx`（呼吸点组件）；`preload.agentSessionStream`（`interruptGovernanceChild`/`getGovernanceChildStatus`/`getGovernanceChildLifecycle`）；主进程 `EurekaAgentService`（`stopGovernanceChild` 含 subtree 级联 + `/api/session/:sessionID/prompt` 派发）。

## 二、诊断草稿（分析判断，允许修改）

- **现状缺口**：委派区是**列表**（非整树图形）；无入口按钮/呼吸态；树上无「终止 + 上级留言」操作面；无大 N 性能路径/基准。F18/F19/F20 已提供的**数据与能力**（森林/状态机/中止/导航）**可融汇复用**，f27 主要是"把它们组装成一棵可操作的可视化集群树"。
- **整体方案判定**：六能力（树模型 / 可视 / 入口呼吸 / 点进 / 终止+留言 / 性能）共同决定"集群治理视图"这一语义结果 → **一条支线**，内部工作包化（WP-A–F）。
- **拆点依据**：从交付物反推（spec §六 → 6 个工作包）；跑测与代码合体（测试是点的闭合判据）。
- **独立集判断**：A 为 B/C/E 的严格前置（B/C/E 无模型即无法闭合）；D 独立（用既有 stop IPC）；故调度批次 `{A,D}` → `{B,C,E}` → `{F}`，**分层/调度宽度 = 3**。**v2 校正**：全域最大独立集 = `{B,C,D,E}`（**宽 4**，B/C/D/E 两两仅接口边/调度边，无严格依赖）；D 前置 IS1 为 MIS 上界内自愿降载（理由见 `topology §五`）。
- **关键设计取舍（H2=E 已裁）**：终止复用既有停止链（不另造）；人类终止 = **原子终止记录（单条 `TerminalRecord`；`ClusterTerminateResult.record`）**：子终态 `cancelled` 与父级 terminal 投影同帧，`note/tags/无理由` 同帧；**删除独立父留言/`sendParentMessage` 通道**，不得用 `/prompt` 或 fallback 写父 user message；新载荷若属 eureka 独有 schema 则走 s0601（f27 不写 public/）。
- **回合取舍（H3=D 已裁）**：不存 `turnKey`；以根人类输入 `originInputId` 为因果原点，spawn 继承、后代继承；UI“回合”只是分组投影；缺失 `derived`/`unassigned`；root synthetic continuation 继承原点、不新建回合。

## 三、未闭合项（显式列出，非沉默）

| # | 未闭合项 | 性质 | 处理 |
|---|---|---|---|
| 1 | **GN-004 T1 已执行 = 警示放行（无 HARD）** | 流程（**已闭合**） | 记录见 §五「审查记录（T1）」；v2 已就地修正 4 项（见 §〇） |
| 2 | **父留言 IPC 契约（H2=E 重开）**：1.0.0 已落盘（2026-10-20，md5 `15da14ee1051096696ad2306fc7579b5`），但其中 `ClusterParentMessageRequest/Result` 走 `POST /api/session/:sid/prompt`，与 H2=E 的“零父 user message”冲突；**不得再称已闭环** | 接口前置（**待 s0601 处置**） | R0-3 登记：M13 单条 `TerminalRecord` 替代；legacy parent-message **1.1.0 保留、R2 收口后 2.0.0 删除**；R2 前不得新增调用；CHANGELOG 仍待 |
| 3 | 集群树无图例 + 状态语法 + 标签预算 | 价值判断 `[V]`（V10.3 已冻结；图例多套呈选取消） | R4 对照 V10.3 冻结样张 → 过 **GN-004 + AskUserQuestion 双闸门** |
| 4 | 呼吸态触发口径/阈值 | 价值判断 `[V]`（待人类体验裁决） | 暂定 over-threshold（running ≥1）→ 过 **GN-004 + AskUserQuestion 双闸门**；坐签③定 |
| 5 | 性能阈值（帧率/交互延迟）具体数值 | 待基准标定 | WP-F 标定后钉死；标定前记"当前不可判定" |
| 6 | 会话命名（子会话 displayName 增强） | 非阻塞外部依赖（f29） | 先走现有 `displayName/ref/name` 兜底 |
| 7 | WP-D §六-1 终止载荷 actorSessionId 补字段（偏差登记） | 偏差（**已裁定接受**，2026-10-17 主线程：C3 视作含该字段） | f27 tasks v6；随契约 1.0.0 固化（`ledger/contract_migration_s0601.md`） |
| 8 | **F34 联动**：「疑似卡死 / 仲裁中 / 已终止」如何接入 f27 节点状态（C1）与处置入口（WP-D） | 跨支线接口（**协同中**，2026-10-19） | 协同锚点 = [20261019_模块0_F34F27_集群树仲裁联动协同.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md)；按共识/裁定落账后实施（推荐 = 追加批 B6，不改 C1 `state` 语义） |
| 9 | **F3/F4 节点动作 UI 形态** | 视觉 UX（技术接线已交付；最终形态归 f30/BV） | 现状 = 行内确认条（作用域 + 可选留言）；人类可在 BV/f30 收敛段改弹层/菜单形态 |
| 10 | **F6 阈值** | 待人类/产品裁决 | `bench.json.thresholdCandidates` 已列 C1-strict / C2-standard / C3-layout-only；裁定后钉入 checklist。实测值 ≠ 通过判定 |
| 11 | **F6 全路径 = WP-E 未接入 Panel** | 技术未闭合 | 现状 Panel 全量行渲染，`ClusterTreeViewport` 独立存在未挂入；需决定 a) Panel 改用 Viewport（动作经 renderItem 透传）或 b) 保留列表 + 限量展开 |
| 12 | **契约投影锁定** | **已补（2026-10-21）**；CHANGELOG 仍待 | 新增 main 契约测试 12 案（合法双通过 + 非法 `@ts-expect-error`/ajv 双拒绝）；CHANGELOG 受 Geass contract 执行器 JSON 校验限制，保持未闭合 |
| 13 | **通道 B（MDLT）** | 测试未执行（本叶禁止启 dev） | 多委派 → 开树 → 点进 → 终止+留言全链提示词注入；未绿前不得进入人类坐签 |

## 四、接续入口（可操作起点）

- **先读**：`spec.md §二`（层级判定）/`§三`（不变量）/`§四`（判据 F1–F6）→ `topology.md §三`（六列矩阵）/`§五`（独立集）/`§6.1`（契约冻结门）→ `tasks.md §二`（逐次委派台账）。
- **开工起点（已翻页，2026-10-20）**：~~B0~~ → ~~B1 `{WP-A, WP-D}`~~ → ~~契约化链~~（已落定）→ **~~IS2 `{B,C,E}`~~ 三叶已交付 + 主线程集成（27/27 绿）** → **当前 = WP-F 跟手基准 + BV `[V]` 双闸门 + 节点动作按钮接线 + B6（F34 联动，待 M2 接口冻结）**。
- **证据**：`test_reports/f27/wp-{a,b,c,d,e}/**` + `test_reports/f27/is2_integration_{vitest,typecheck_web}.log`。
- **回退**：任一点失败见 `topology §十`；支线级回退 = F18/F19/F20 委派区现状。
- **审查**：四锚齐备后 **主线程** 拉起 GN-004 T1（对照物见 `checklist §五`）。
- **协同（2026-10-19）**：f34 联动事项**唯一落纸介质** = [20261019_模块0_F34F27_集群树仲裁联动协同.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md)。**仲裁联动设计面已停手**（C1 状态模型扩展 / WP-B 仲裁徽标 / WP-D 终止原因扩展）；**基线 IS2（不含仲裁语义）不受影响**，仍以 contract 落定为前置。解冻 = 锚点共识 + 任务安排逐方确认 + 本支线锚点已调整。
- **移交（2026-10-19，人类裁决）**：f27 **挂起并整体移交 W1-β**（隔壁线程）；F34+F27 作为 W1-β 并列运行。**接续入口转 W1-β**：contract 裁决 → IS2 → F34 联动（D1~D3）均由 W1-β 承接；原线程不再推进本支线。
- **技术收尾叶（2026-10-21）**：F3/F4 节点动作 UI（`ClusterTreeNode` 行内确认条）已接；契约投影锁定 12 案已绿；WP-F 基准 `wp-f/bench.json` 已产。**接续入口** = `test_reports/f27/final_tech/REPORT.md` §五 人类候选（BV/F6 阈值/CHANGELOG/WP-E 接入/通道 B）。本叶不宣称闭合、不宣称可进坐签。

## 五、审查记录（只追加不修改）

### 审查记录（T1）
- **GN-004 T1（f27 支线四锚组织审查）= 已执行 = 警示放行（无 HARD）**（主线程拉起，日期 2026-10-15）；对照物 = 本支线四锚 + note。
- **主要发现/处置**：4 项就地修正（SOFT #3 独立集口径改「分层/关键路径宽度」；SOFT #7 图例造型 + 呼吸态阈值标 `[V]` 双闸门；观察 #8 §五 补 f24 测试基线输入行；观察 #9 挂点收敛 `AgentNavbar`）→ **4/4 已清**（见 §〇）。
- 人类坐签③结果待追加。

### 审查记录（W1 裁决批与契约化适配包，2026-10-17）
- **GN-004 裁决批材料审查（含本支线 IPC 选项）= 警示放行**（`ses_eb66d93afffeBzIM4Jz3a64Sxk`；O1~O6）——IPC 选项补强随批落实（F20 先例终局 + 兜底路径 c；见 tasks v6）。
- **GN-004 契约化适配包审查 = 警示放行（CAUTION-PASS，无 HARD/SOFT_BLOCK）**（`ses_eb64cbec0ffek6NYoI5O5I1o66`）——草案↔实现逐项一致（12 项全过）+ 适配记录六项齐备；O-1（NO_FOREST）/O-2（线级传输形态）/O-4（级联 best-effort）/O-5（措辞）/O-6（命名前缀）已就地修正（草案 v2）；O-3（state 可达值集）/O-7（跨锚同步残余）→ 落定批。
### 审查记录（W1-β IS2 交付，2026-10-20）
- 三叶交付均为「未自称闭合」：WP-B（9 browser 案 + 红先证 + web typecheck）、WP-C（10 browser 案 + 红先证两跑 + web/node typecheck）、WP-E（8 browser 案 + 红先证 + 1001 节点实测）。
- 主线程集成复跑：`renderer-browser` **3 files / 27 tests passed**（`test_reports/f27/is2_integration_vitest.log`）；`tsgo -p tsconfig.web.json` **exit 0**（`test_reports/f27/is2_integration_typecheck_web.log`）。集成改动 = `ClusterTreeTrigger` 注入 `panelComponent={ClusterTreePanel}`；WP-C 测试中「WP-B 未落地占位」断言同步改为「真实面板在场、无 pending 占位」。
- 待独立审查 = GN-004 T2（IS2 交付检查点，B4 尚未调度）。

### 审查记录（W1-β 技术收尾叶，2026-10-21）
- 叶范围 = f27 剩余技术项（F3/F4 UI 接线、契约投影锁定、WP-F 基准）；**未改 `public/**`/主进程/preload 通道/核/桥，未启 dev**。
- 证据：browser 合并批 4 files / 36 passed（`final_tech/run3_green_browser_merged.log`）；契约 12/12（`contract_green.log`）；web/node tsgo exit 0；bench exit 0。
- 红先证：实现前 RED 8 failed（`run1_red_actions_browser.log`）+ 实现后 GREEN + 反事实复跑（`run4_red_counterfactual_browser.log`）；契约反事实复跑（`contract_red_counterfactual.log`）；bench 内置反事实断言已抛。
- 待独立审查 = GN-004 T2（技术收尾检查点）；**本叶不宣称支线闭合，不宣称可进人类坐签**。

## 六、终态处理

- 未到（支线未闭合）。


## 技术收尾批（2026-10-21，W1-β）

- 叶 `ses_ea3f5691cffe412nSAoB6uIqpq`：F3/F4 节点动作按钮 + 契约投影 12 案 + WP-F 基准（N=500/2000/5000，combined p95 3.39/11.49/28.18ms）。
- f27 browser 合并 **36/36 passed**；web/node typecheck 0；红先证在案；报告 `test_reports/f27/final_tech/REPORT.md`。
- 剩余：BV `[V]`（图例/呼吸阈值）、F6 阈值、F3/F4 视觉权威、WP-E viewport 接入、CHANGELOG 授权、通道 B MDLT、GN-004 T2、B6 F34 联动。**未宣称闭合。**


---

## 2026-10-21 视觉/性能样张初审包（人类 C-6 裁决后）

- 人类 2026-10-21 裁：**当前无法裁决**，先看截图初审，再启动 dev + 构造范例 + MDLT 动态审查；F6 先做 HTML 样张感受阈值。
- 产出：test_reports/f27/visual_review/
  - index.html：图例 A/B/C、呼吸 inactive/active + 三档、F3/F4 行内确认条；48 个 data-* 锚点。
  - perf.html：N=500/2000/5000 + 自定义；build/layout/combined p50/p95/max；C1/C2/C3 参考线；heap 粗估。
  - screenshots/ 11 张真实 PNG + evidence.json；contact_sheet.png 初审拼图。
  - REPORT.md：打开方式、每图看什么、三套差异、F6 测量口径与抖动事实。
- 实测（headless Chromium，20 轮）：N=2000 combined.p95 6.70ms；N=5000 19.10ms（多次重跑 15–24ms 抖动）；Node 基准 11.49/28.18ms。**算术线内 ≠ F6 通过**；阈值未裁。
- 未闭合：图例/呼吸/F6/F3-F4 视觉待人类初审；WP-E viewport 未接；通道 B MDLT 未跑；B 的 380px 自适应未实测。

---

## 2026-10-21 视觉裁决与等轴测落地记录

- 人类裁：几何画布改为 Eukaryon D1 等轴测；呼吸 active；F6 C1-strict；F3/F4 行内确认条；C-2-B。
- 实现：`clusterIso.ts`（tidy tree + 等轴测投影 + 标签碰撞求解 + root solver apex）；`ClusterTreeIso.tsx`（暗色 iso 面板、SVG rails、立方体状态、动作入口、大 N 行视口 fallback）；`ClusterTreePanel.tsx` 切载体。
- 验证：typecheck:web 0；Panel 9 + Actions 9 + Iso 3 = 21 passed；产品 380px 截图在案；11 个标签两两不重叠。
- 未闭合：呼吸 active 动效优化、WP-E 接入、380px dev 实机/通道 B MDLT、B6、GN-004 T2。

### 2026-10-21 A+C 修复后终态（追加）
- 人类批准 A+C；桥 cancelReason + busy guard、finish status 透传 + 终态优先、主进程动作收据纠正 registry、Panel 订阅重建。
- 真实 UI 终止后 bucket=terminated、统计「被终止 1 / 已完成 1」；父模型自动 retry 新增 running 子（总计 3）；截图 iso_review/screenshots/live_tree_panel_after_terminate.png。
- 测试：37 browser + 14 Python + typecheck 0。
- 剩余：WP-E 接入、呼吸 active 动效优化、B6、GN-004 T2/T3；f27 未整体闭合。

### 2026-10-21 s0601 1.1.0 再修（追加）
- 人类批准 A 方案并授权契约化；subagent_state 1.1.0 增加证据门（action_receipt / cancel_reason）。
- A 晚到 cause correction + no-busy liveness 已实现；C 去 remove，改 apply + lastEvidence/audit。
- 测试：state 41、main 11、synth 17、Python 26、hook/callbacks 17；typecheck 0。
- 仍未闭合：F4 真实留言、F6/WP-E、F34 root/主进程真实链、subtree 后代覆盖、真实 UI 复验、GN-004。

> **修订记录 v9（2026-10-22，W1-β B6/真机收口；V10.3 口径标注）**：B6 仲裁叠加态实现并接通 F34-E 真机事件；F4 旧真机留言命中父会话 user 消息 = **[V10.3 失效] 违规证据，非通过**；F3 真机 node 终止；F6 C1-strict 应用；WP-E 大 N fallback 全路径证据。旧 V4 机器闸门 F1–F6 曾满足；**V10.3 覆盖后不适用**；CP5 人类坐签与 CP-V GN-004 仍未闭合。证据 = test_reports/f27/b6/**、test_reports/f34/f34e/b6_live/REPORT.md、test_reports/f27/wp-f/F6_DECISION.md。仅改本支线目录。

---

## 2026-10-22 W1-β 真机收口记录

- **B6 真机**：root ses_ea11... / child ses_ea089...；guard window 8000ms；UI data-cluster-arbitration=terminated、state failed / bucket terminated；main_action_ok + terminatedBy=cherry_main_action；guard arbitration_publish_ok=2。
- **F4 旧真机（[V10.3 失效] 历史）**：target session_1792603089240_2j2f5lm77；父会话 user 消息命中与 V10.3 零 user message 冲突，只能作违规证据。
- **F6**：C1-strict 应用；N=2000 11.489ms、N=5000 28.184ms；WP-E N=1001 Panel dom=24/omitted=977/mount=96.30ms/scroll median=16.10/16.40ms。
- **未闭合**：CP5 人类坐签、CP-V GN-004；F34 root repacing 真实/T2/T3 真实多级为跨支线残余。

> **2026-10-22 审查修正**：F2 已补真机 CDP（树节点点击 → data-nav-current/path/mode）；F6 已补 **Panel 全路径** N=1001（dom=24 / omitted=977 / mount=96.30ms / scroll median=16.10/16.40ms）；B6 为独立追加批，不并入 CP2/B2。CP3 的 F6 口径以 test_reports/f27/wp-f/F6_DECISION.md + Panel 测试为准。

## 2026-10-27 W1-β 人类反馈锚点（预委派 / 同 session / 治理终止崩溃）

> 本轮只记录，未改代码；完整语义与调查协议见 [20261027_模块0_W1beta_预委派与集群树反馈.md](file:///d:/eureka_agent/.trae/documents/20261027_模块0_W1beta_预委派与集群树反馈.md)。

- **核心意图**：不能让人类看到系统在发呆，要让人类感受到处处在行动中。T0→T4 之间要在集群树有“预委派”显示；该显示对系统运行可能无实质意义，但对集群树语义有意义。
- **预委派立方体**：半透明、虚线棱边且虚线在动、轻微高斯模糊式信号干扰；不可点击；hover 5~6 条“正在链接集群拟态神经…”轮播；每个“发出委派”一个；注册失败直接消失（无失败态）；T4 成功后立刻替换为运行中立方体。
- **关键歧义**：T1“发出委派”当前无可靠事件；T0→T1 的 pre-stream（历史 12s/本轮 6–8s）是否也要有预委派显示，需下一 agent 调研并与人类确认。
- **同 session 跨回合**：人类实测另一回合拉起上一回合同一 session，集群树不显示；同 session 应可跨回合显示——现有 `currentWindowKnown` / DB `created_at` 回合过滤是首要嫌疑，可能与 H3=D 冲突。
- **治理族终止崩溃**：人类实测终止治理族 subagent 仍整体崩 UI，需重载；上一轮修复未完全生效，列为 P0 调查项。
- **接手协议**：下一 W1-β agent 先读本锚点、四锚、current-note、R8 speed2；**先委派 subagent 充分调研刺探**，再重评拓扑/串并行，再动手修复；不得先改 UI/不得用 T4/T5 冒充“发出委派”。
- **现场阻断**：P0 源事故（module12 src 只剩 47 文件、domain shim、6 tests/48 丢失、git 0 commit）见 `test_reports/f27/r8/p/INCIDENT.md`；禁止在未备份前再跑 module12 build。

## 2026-10-27 R9 人类裁决与拓扑优化（诊断草稿）

- **人类裁决**：预委派 = B（根准备中 + T3 真节点提前 + T2 birth intent ghost；两态两语义、过渡丝滑；P95<300ms 允许按数据降级）；跨回合 = A + usage 第一版 renderer 直接子；module12 = A（备份+恢复，R9-2/4 view 并行）；R8 E2/E4 live 与 GN-004 并入 R9（R9 不代 R8 闭合）；要求全局 W1-β 拓扑/串并行最大化进度。
- **R9-0 调研**：T1 不可观测（~1ms）；T0→T2 pre-stream 6–12s；T3→T4 投影 2.1–2.5s；跨回合复用真实存在且 DB/block 无新痕迹；治理终止崩溃两次复现（cancelled 双路径 → block failed vs registry cancelled → AgentChat 无保护 ingest）；module12 9/5/4 分级可恢复。
- **拓扑优化**：R9 lead + P0 叶 + REC/PROD/VERIFY 三组；去掉 f34/f36 空壳 Infra train（f36 只进 DOC 叶，f34 只进 X-1 + 借终止链 live 槽）；module12 走 16/18 子集，`clusterIsoLayout` 与 build 解冻后置；ghost 改揭示延迟 150ms + 最小驻留 220ms；根相位是 VM 呈现字段，不是第十态。
- **GN-004 G-T1** = BLOCK（轻，单点 P0-1：usage 纯函数落 domain 与 REC 独占冲突）；已修正为新建 `view/usageInstances.ts`，P1-1~P1-10 已处置。待人类批准拓扑后执行。
- **未闭合**：R9-1~R9-5 全部未执行；W1-β 未闭合。

## 2026-10-28 R9 现状对齐（B7 门）

- **R9 代码 = r9**（当前 dev 代码身份以 `test_reports/f27/r9/live/code_identity_*.json` 为准）。
- **V3 / f34_t3 修复**：证据 `test_reports/f27/r9/t3t5/G2_FIX.md`、`test_reports/f27/r9/live/v3_cross_turn_*.json`。
- **G-T2b（r9）= CAUTION-PASS**：证据 `test_reports/f27/r9/t3t5/G_T2B.md`。
- **L2-LIVE 暂停于 B7**：`test_reports/f27/r9/live/L2_LIVE.md` 未完成；暂停原因 = 桥 B7 对账自旋（86 锚点×整本 U1 回放 / 12 重复注记），非 R9 产品缺陷。
- **R9 未闭合**：R9-1~R9-5 仍未闭合；恢复 L2-LIVE 的条件 = B7 稳定门（单趟<2s、第二趟 append=0、一次受控 eureka 回合 CPU 峰值<30% 且 5 分钟内回落、0 客户端 CPU<1%、healthz 200）。
- **边界**：R9 不并行跑 SI 替代；R9 不代 B7 闭合；B7 不代 R9 闭合。下一步 = 等待人类指示（先 B7 后 R9 L2-LIVE）。
- **裁决 1–7 全文**：见 f37 四锚 `.trae/specs/f37-b7-reconcile-overhaul/` 与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md`；本 note 只记录与 R9 直接相关的**裁决 6**（B7 稳定门 / 不并行 SI / 双向不代闭合），其余裁决不在此重复，避免双源漂移。

## 2026-11-01 CP-V 拆分（诊断草稿 · W1-INFRA）

### 做到哪了

- 人类批#2 裁决 #3 已落：CP-V → **CP-V-Design**（设计合规，离线可判）+ **CP-V-Value**（价值/体验，待 B7 + 真实 live + 人类 [V]）。
- 变更档 = `.trae/documents/20261101_模块13_CPV拆分.md`；送审材料 = `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md`（F1/F5 各 4 候选 + 代码现值对账 + P0-1/P1-1~P1-5 逐项动作）。
- 四锚已 append-only 落锚：`checklist.md`（两行 + 拆分登记小节，原 CP-V 行以引文保留）/ `tasks.md`（BV-D·BV-V 口径 + WP 归属 + 台账口径）/ `topology.md`（门位图 + 依赖 + 回退）/ `spec.md`（§四 line 72 追加 + §十三）。
- GN-004（材料层）已在自身委派范围内拉起 **1 次**：`actual agent id`（task 工具返回，逐字）= **`ses_e68d29ee2ffeYjgQ09LCcxAcMD`**；source = task 工具返回结果 `task id` 字段；**结论 = 阻断（BLOCKED）**，阻断对象 = 「以本版材料作为 CP-V-Design 的送审/接续母本」（B-1 路径指错 / B-2 行号指错 / B-3 本档预写审查结论 / B-4 无 `task_id` 声称已拉起）。**4 项阻断已就地修正，未做第二次复审（本叶只允许拉起 1 次）⇒ 阻断结论仍在案，状态 = 待复审**；逐条处置见材料 §11.1/§11.2、变更档 §4.4。

### 为什么

- **根因**：单门 CP-V 把三件前提不同的事捆在一起——(a) 设计材料可机判（离线可成）、(b) F1/F5 数值裁决（离线可成，需候选）、(c) 实机体验裁决（需 B7 + live）。W0 的阻断（P0-1）正是 (b) 输入缺失；而 (c) 的等待成本被摊到 (a)(b) 上，导致「设计面已可判却整体不可判」。
- **划线原则**：「看材料就能判」归 Design；「必须真机跑 + 人类体感」归 Value。F1/F5 的**数值选择**留在 Value 的人类 [V]（不提前），Design 只负责把候选与现值对账做齐，避免让人类在无证据下裁数值。
- **不改产品代码**：现值核对只读（`clusterTree.ts:474-478,490-496`、`labelSolver.ts:22-33,49-53,63-75`、`ClusterTreeTrigger.tsx:148-150,739,754`）；B/C/D 候选一律标注「需改代码、本批不改」。

### 未闭合项（显式）

| # | 项 | 归属门 | 现状 |
|---|---|---|---|
| 14 | F1 标签预算未选（A 现值 / B 收紧 6 / C 放宽 12 / D 等比 5–10） | CP-V-Value | 未选（人类 [V]） |
| 15 | F5 呼吸阈值未选（A 现值 1 / B 2 / C 去抖 2s-3s / D 含根回合） | CP-V-Value | 未选（人类 [V]） |
| 16 | `data-r9-node-kind` / `turn-visibility` / `error-boundary` 产品未实现（生产 0；node-kind 唯一命中为负向测试断言） | CP-V-Design | 未闭合（实现锚点 或 改判别式 二选一） |
| 17 | 同帧 ≤16.7ms 与 75ms 采样不相容 | CP-V-Design | 当前不可判定（须页内 rAF/MutationObserver 帧级采样 + 红先证） |
| 18 | SUP-R9-01~07 均「候选未生效」 | CP-V-Design | 未闭合（随 P-1/P-4 批正式生效或作废） |
| 19 | B7 桥稳定门共享面 **0/5** | CP-V-Value | 前置未满足（`f37 spec.md:169`；SI 不替代） |
| 20 | r9 轮 V2a/V2b/V3/V4 **未执行** | CP-V-Value | 前置未满足（`L2_LIVE.md:106-114`） |
| 21 | 共享桥自旋归因时窗（证据早于 W7 修复） | CP-V-Value | **未验证**（不得写「已消除」或「仍在」） |
| 22 | GN-004（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`）结论 = **阻断**；B-1~B-4 与 S-1~S-4 已就地修正 | CP-V-Design | **待复审**（本叶只允许拉起 1 次，不得自签复审通过） |
| 23 | F1 `[V]` 待裁范围（三项 vs 仅标签预算）与「Design 是否吸收实现缺口」 | 人类裁决 | 待裁（材料 §10.2 R-1 / R-2） |

> 上表编号接续 §三 未闭合项 1~13；不改动原表（append-only）。

### 接续入口

- **先读**：`test_reports/f27/w1/CPV_SPLIT_MATERIALS.md` §三（缺口逐项动作）/ §四·§五（F1/F5 候选与现值）/ §十一（GN-004 结论）。
- **CP-V-Design 接续**：按材料 §六 决定「实现锚点」或「改判别式」（须另批、须红先证）→ 改 §八 帧级采样口径 → 清 SUP-R9-01~07「候选未生效」状态。
- **CP-V-Value 接续**：**前置不可绕**——等 B7 稳定门五项同时通过（共享 8770 单窗口）→ 才恢复 r9 轮 L2-LIVE（V2a/V2b/V3/V4）→ 再走 GN-004（按需）+ 人类 [V]。
- **回退**：见 `topology.md` 2026-11-01 小节 §三（含「回退到 CP-V 单门口径」与「回退到候选 A = 现值」两条）。

### 三段交接（本节）

- **(1) 工程过程**：读四锚 CP-V 相关处（`spec.md:72` / `checklist.md:84` / `tasks.md:46,51` / `topology.md:216` / 本 note §三 3·4）→ 读批#2 裁决 #3 → 读 W0 GN-004 阻断发现 → 只读核对产品代码现值与锚点计数 → 写变更档 + 材料 → 四锚追加 → 拉起 GN-004 → 回填。
- **(2) 交接状态**：CP-V-Design = **未闭合**（材料已达可判阈值；GN-004 结论 = 阻断，阻断项已就地修正、**待复审**）；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**。
- **(3) 最终结果**：本节为诊断草稿追加，原 §三 未闭合项 1~13 与既有已闭合结论**未改**；未宣称任何门通过、未代签 [V]；GN-004 阻断结论**如实保留**，不以修正动作冒充复审通过。

## 2026-11-02 D3 落裁（诊断草稿 · W1-INFRA）

> **授权原文**：人类 2026-11-02「全部批准，按推荐走」→ **D3 = R1-① + R2-①**（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16`；§4 `:149-188`）。材料原始登记 = `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §10.2`。

### 做到哪了

- 两项待裁**已落裁**：R-1=①（F1 `[V]` 待裁范围收窄为标签预算）/ R-2=①（CP-V-Design 吸收 P-1/P-4 实现缺口三项）。
- 四锚 append-only 落锚：`spec.md`（F1 行追加 + §四 D3 段）/ `checklist.md`（CP-V-Design 行 + 缺口表行尾标记 + 2026-11-01 小节 §六）/ `tasks.md`（2026-11-02 小节）/ `topology.md`（§三 回退点 + §五 门位修订）。
- 变更档追加：`.trae/documents/20261101_模块12_CPV拆分.md` **附录 B**（既有章节未改）。
- 本 note §三 原第 23 项（F1 `[V]` 待裁范围 / Design 是否吸收）**已由 D3 裁定**——见本节；原表不改。

### 为什么这样裁

- **R-1=①**：V10.3 已冻结「无图例 + 立方体状态语法」（`v10.3-frozen/FROZEN.md:3-5`、`NOTES.md:21,186`），再裁一次无增量，只会拖慢 Value 门。**收窄的是 `[V]` 待裁范围，不是 F1 判据**——F1 可视判据（无图例 / 状态语法 / 标签预算）全部不变，只是前两项已冻结、不需人类复裁。若误读为「F1 判据缩水」即偏离 D3 原文（`:166` 明确「F1 `[V]` 范围收窄为标签预算」而非「删除两项判据」）。
- **R-2=①**：CP-V 11 个样例中 8 个依赖未实现锚点（`CP_V_DESIGN.md §8.1`），若 Design 不吸收实现缺口，会出现「门关了但判据跑不起来」——纸面闭合。吸收后 Design 语义 = 「判据真能跑」，代价是必须另批实现（锚点实现或判别式改写 + 帧级判据 + SUP 定态）。
- **两轴合取的效果**：Design 侧从「材料可判」升级为「材料可判 **且** 判据可执行」；Value 侧完全不动（B7 + live + 人类 [V]），坐签③门位不变。

### 未闭合项（显式）

| # | 项 | 归属门 | 现状 |
|---|---|---|---|
| 24 | 三项实现缺口：① 锚点实现/判别式改写（node-kind / turn-visibility / error-boundary + `REAL_FADE_IN`）② 帧级判据改写 ③ SUP-R9-01~08 生效或作废 | CP-V-Design | **未闭合**（D3 后升为闭合条件；本轮只落裁、不实现） |
| 25 | GN-004 阻断（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`）待复审 | CP-V-Design | **待复审**（本轮不拉起、不自签） |
| 26 | F1 标签预算候选 A/B/C/D 未选 | CP-V-Value | 未选（人类 [V]；D3 不改变归属） |
| 27 | F5 呼吸阈值候选 A/B/C/D 未选 | CP-V-Value | 未选（人类 [V]；D3 不改变归属） |
| 28 | B7 桥稳定门共享面 0/5 | CP-V-Value | 前置未满足（不变） |
| 29 | r9 轮 V2a/V2b/V3/V4 未执行 | CP-V-Value | 前置未满足（不变） |

> 编号接续 2026-11-01 节 14~23；D3 已裁的第 23 项不再单列，其结论展开为 24（Design 吸收）+ 26（F1 只剩标签预算）。

### 接续入口

- **下一批 = CP-V-Design 实现补齐批**（另叶；离线）：**P0** ① 锚点实现或判别式改写（建议优先评估「改用现存锚点」以缩小写面，须红先证）→ **P1** ② 帧级判据改写（页内 rAF/MutationObserver；≤16.7ms 标「非恒真」+ 两跑）→ **P2** ③ SUP-R9-01~08 逐条定态。
- 三项清后 → 送 **GN-004 复审**（`checklist.md` 2026-11-01 小节 §六 为口径源）→ 仍以证据判三值，**不得**以本轮落裁作闭合依据。
- **CP-V-Value 不改**：仍等 B7 五项同时通过（共享 8770 单窗口）→ r9 轮 live 重取 → GN-004（按需）+ 人类 [V]。

### 三段交接（本节）

- **(1) 工程过程**：读材料 §10.2 + 人类 D3 原文 → 核 V10.3 冻结件行号与 F1 判据行（`spec.md:65`）→ 四锚追加 → 变更档附录 B → 本 note 追加。
- **(2) 交接状态**：D3 **已落裁**；CP-V-Design = **未闭合**（三项实现缺口 = 闭合条件）；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**；CP5/CP6 未闭合。
- **(3) 最终结果**：本节为诊断草稿追加；原 §一~§三 与 2026-11-01 节**未改**；**未宣称 CP-V-Design 闭合**、未代签 [V]、未改 GN-004 结论。

## 2026-11-02 Design 补齐批（诊断草稿 · W1-INFRA）

> **授权**：D3 = R-1=① + R-2=①（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`）。证据包 = `test_reports/f27/w1/design_gap_close/**`。

### 做到哪了

- **① 锚点/判别式改写 = 清**：11/11 样例改写为现存锚点 / DOM 结构 / CSS 计算值 / 帧序；未实现依赖 **30 → 0**（node-kind 26 + turn-visibility 1 + error-boundary 2 + REAL_FADE_IN 1）；**零产品代码改动**。
- **② 帧级判据 = 部分清（离线）**：页内 rAF + MutationObserver 设计（`frame_probe_design.md`）；判据改为「相邻帧 + 禁 overlap/hole + gapFrames=1 + gapMs ≤ max(16.7, 1.5×P95)」；**P0-1 五项判据已实装**（gapMs 上限 / 样本下限 / P95 高抖动 / S2-C15 opacity / S5 no_removing）；红先证 **40 case / 19 RED / 21 GREEN / 0 failed**（`RED_FIRST.md`）；**运行态未执行**，故不写「清」。
- **③ SUP 定态 = 未清（≥2 子项）**：`SUP_R9_DISPOSITION.md` 8 行——正式生效（含收敛版）5 条（03/04/06/07/08）、作废 1 条（02）、**部分生效 2 条（01 呼吸未验证/未实现、05 淡入未实现）**。
- 四锚 append-only；**未起实例**（free 前 6,196,112 KB / 后 9,109,128 KB；未写 `OFFSET_REGISTRY.md`）；未连 4096/8770/baseline 9333；未跑 live、未拉 GN-004。

### 为什么

- **选「改判别式」而非「实现锚点」**：现存锚点（`data-r9-ghost` / `data-r9-pending-intents` / `data-r9-ghost-visibility` / `data-cluster-node`+`session-id` / `scene`/`replay` / `entry-phase`）已能覆盖 11/11 样例；新增锚点会把写面推到产品代码，收益低、风险高。
- **根相位不能在节点上判**：实际落点在 `ClusterTreePanel.tsx:289`（PanelRoot）与 `ClusterTreeTrigger.tsx:144,152-153`（TriggerShell / chip），旧样例的「节点 attr」是纸面假设。
- **`data-r9-ghost-removal` 只对 cancelled/timeout 可观测**：replaced/restored 走 `removeGhost` 立即卸载（`intentGhosts.ts:289-296`），故 S2/S5 必须用帧序而非 removal 原因。
- **淡入不能用常量判**：`REAL_FADE_IN` 生产 0；改用 `getComputedStyle(svg).opacity` 逐帧读。按现产品（`clusterGrowIn` 700ms、svg 0% opacity=0）静态预期红——这是实现缺口，不是判据缺口。
- **SUP-R9-05 不擅自作废**：作废淡入等于接受现 700ms grow 的首帧空洞，属设计/价值取舍；按 D3「无代码支撑 → 作废或待实现」选后者，留给 GN-004/人类裁。

### 未闭合项（显式）

| # | 项 | 归属门 | 现状 |
|---|---|---|---|
| 30 | SUP-R9-05「真实节点淡入 120ms / 首帧 opacity ≥0.6」无代码支撑 | CP-V-Design（③） | **待实现**（子项之一；路径 A 另批实现 / 路径 B 人类裁定作废） |
| 30b | SUP-R9-01「preparing 呼吸」未验证/未实现（chip `active=false` → `IdleDot`） | CP-V-Design（③） | **待核实/待裁**（子项之二；见 `SUP_R9_DISPOSITION.md §一` 第 1 行） |
| 30c | ② 判据补齐（5 项）已实装并红先证（离线），运行态未执行 | CP-V-Design（②/证据面） | **部分清（离线）**；DOM/FRAME 运行态 = 当前不可判定 |
| 31 | GN-004 阻断 `ses_e68d29ee2ffeYjgQ09LCcxAcMD` 待复审 | CP-V-Design | **待复审**（本叶不拉起、不自签） |
| 32 | 11/11 运行态证据未执行（无 live） | CP-V-Design（证据面） | **当前不可判定**（`frame_probe_design.md §五` 给出一次性取证步骤） |
| 33 | F1 标签预算 / F5 呼吸阈值候选未选 | CP-V-Value | 未选（人类 [V]；D3 不变） |
| 34 | B7 共享面 0/5；r9 轮 V2a/V2b/V3/V4 未执行 | CP-V-Value | 前置未满足（不变） |

> 编号接续 2026-11-02 D3 节 24~29；原表不改。

### 接续入口

- **先读**：`test_reports/f27/w1/design_gap_close/DISCRIMINATOR_MAP.md`（锚点盘点 + 11 行改写）→ `frame_probe_design.md`（帧级采样）→ `SUP_R9_DISPOSITION.md`（8 行定态）→ `BEFORE_AFTER.md`（30→0 对账）→ `RED_FIRST.md` / `SELFCHECK.md`（红先证 + 器械自检）。
- **清 ③**：路径 A = 另批在 `modules/模块12_集群树可视化/src/view/**` 实现最小淡入 **及/或** preparing 呼吸（变更档 + 红先证 + hash）；路径 B = GN-004/人类裁定正式作废 SUP-R9-05 淡入 / 接受 SUP-R9-01 不呼吸。**≥2 子项，不得只清单项。**
- **再送 GN-004 复审**（阻断结论仍在案）→ 复审通过后才可谈 CP-V-Design 三值；仍不得由本叶代签。
- **CP-V-Value 不变**：B7 五项 → r9 live 重取 → GN-004（按需）+ 人类 [V]。

### 三段交接（本节）

- **(1) 工程过程**：读 D3 落裁 + 2026-11-01 材料 + cp_v 四件 + W0 §八 → 只读锚点盘点 → V2 判别式改写 → 帧级判据设计 + 判据级红先证 → SUP 逐条定态 → 四锚 append-only。
- **(2) 交接状态**：① 清、② **部分清（离线）**、③ **未清（≥2 子项：SUP-R9-01 呼吸 + SUP-R9-05 淡入）**；CP-V-Design = **未闭合**；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**。
- **(3) 最终结果**：本节为诊断草稿追加；**2026-11-02 复审修正批仅更正上一轮的计数/表述行（P0-2/P0-3）**，其余原节未改；**未宣称 CP-V-Design 闭合**、未代签 [V]、未改 GN-004 结论。

## 2026-11-02 复审修正批（诊断草稿 · append-only）

> **触发**：GN-004 `ses_e639e2c2effeZIEbD6VxoJSoju` = 警示放行 + SOFT_BLOCK SB-B（P0 4 / P1 8）。逐条证据 → `test_reports/f27/w1/design_gap_close/FIX_LOG.md`。

### 做到哪了

- **P0-1 已修**：`run_probe.py` 实装 5 项判据（gapMs 上限 / 样本下限 → `Undecidable` / P95 高抖动 / S2-C15 首两帧 opacity / S5 restored no_removing），逐项 RED+GREEN；唯一权威计数 **40/19/21**，已同步 README / MACHINE_JUDGEABLE / DISCRIMINATOR_MAP / frame_probe_design / SELFCHECK / RED_FIRST / 四锚。
- **P0-2 已修**：「唯一剩余缺口 = 淡入」→ **≥3 项剩余**（③ 淡入 + ③ 呼吸 + ② 运行态证据）。
- **P0-3 已修**：SUP-R9-01 → **部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**；证据 = `ClusterTreeTrigger.tsx:736,150,160` + `CP_V_DESIGN.md:138` 原文引文；③ 子项 **≥2**。
- **P0-4 已修**：`SELFCHECK.md §二` 按 `probe_output.json.anchors` 重写（27 行），`verify_selfcheck.py` → **MATCH 27/27**；`data-cluster-replay` 精确 token = 1；资源门单位显式（KiB/MiB/GiB/GB），并注明「未用于起实例，仅记录」。
- **P1**：1/2/3/4/5/6/7 已修；8 = 编码损坏登记（原文不可恢复，未猜测重写）。
- **UNIT 实跑（离线）**：S6 `usageInstances`(10) + `archiveGrouping`(5) + S11 `EurekaAgentService.R9Intent`(13) = 28 tests 全过。

### 未闭合项（更新）

| # | 项 | 归属门 | 现状 |
|---|---|---|---|
| 35 | ② 运行态证据未执行（DOM/FRAME 11/11） | CP-V-Design（②/证据面） | **当前不可判定**（离线判据已就绪） |
| 36 | ③-a SUP-R9-01 呼吸 | CP-V-Design（③） | **待核实/待裁** |
| 37 | ③-b SUP-R9-05 淡入 | CP-V-Design（③） | **待实现** |
| 38 | GN-004 复审（新提交） | CP-V-Design | **待复审**（本叶不自签） |

- **(1) 工程过程**：读上轮 14 件 + 四锚 → 修 P0/P1 → 重跑 probe（40/19/21）+ verify（27/27）+ UNIT（28 tests）→ 同步计数 → 四锚追加。
- **(2) 交接状态**：① 清；② 部分清（离线）；③ 未清（≥2 子项）；CP-V-Design 未闭合。
- **(3) 最终结果**：见 `FIX_LOG.md`；未宣称闭合、未代签 [V]、未改 GN-004 结论。

- **2026-11-02 第二轮 GN-004 复审（`ses_e6373a71fffenL9y0Iq8HMfOc6`）= 警示放行、无 SOFT_BLOCK**：上一轮 SB-B（假闭合证据 + 自检表不可复算）已解除；P0 四项核销（② 降为部分清并实装 5 判据 + 重生 40/19/21、剩余缺口 ≥3 项、SUP-R9-01 改部分生效、SELFCHECK 27/27 可复算）。P1-1/P1-7/P1-9 已就地收口。
- **残余（阻断边界）**：③-01 呼吸 / ③-05 淡入 = **阻断 Design 闭合、不阻断材料可判**；② 运行态 = 证据缺口，移交 CP-V-Value 的 live 重取。**CP-V-Design 仍为未闭合**，不得以「材料已达可判」推断闭合、不得据此进入人类 [V]。
- **下一步（需人类 / 上级裁定）**：③ 两子项二选一（作废 or 实现）——属设计取舍，本组不代裁；裁定后按其路径清零 → 再送 GN-004 → 才谈 Design 闭合。CP-V-Value 路径不变（B7 → live 重取 → 人类 [V]）。

### 2026-11-02 r3 实现批 · 诊断草稿（append-only）

- **上下文**：人类已裁 S1 = 两项残余都实现（不作废）⇒ 上一段「二选一」已由人类收口为「实现」路径，本叶按路径 (B) 执行。
- **归属核实（先做）**：改动仅 `modules/模块12_集群树可视化/**`（自有）+ `cherry .../ClusterTreeTrigger.tsx`（§4.2.1 B 组 f27 列名）+ 证据/锚点面；**未命中未列名 cherry 文件，无闸门**。
- **③-05 实现判断**：把「节点动画时长」与「轨道标记窗口」解耦——节点 `120ms` fade（首帧 0.6），`growthIds` 清理仍 `CLUSTER_GROWTH_MS=700` 服务既有连接轨 700ms 生长（避免顺手改其它动画）。`data-cluster-fade-ms` 为 add-only 机判锚。
- **③-01 实现判断**：`deriveEntryBreathing = active || phase==='preparing'`，`clusterActivity` 零改动。**未复用 `RunningPulse`**：其内部硬编码 `data-subagent-running="true"`，在无 running 子会话时输出会污染 WP-C「非活跃 ⇒ 无 running 指示器」判据，且该文件不在 §4.2.1 列名面内；改用既有全局 `animation-pulse`（同一呼吸视觉、零新增动画/组件）。
- **RED 侧留痕**：首跑 RED-3 因 jsdom `import.meta.url` 非 file scheme 抛 TypeError（器械缺陷），改用 `path.resolve(process.cwd(), ...)` 后重跑得 3 条 AssertionError；口径与原始异常已写入 `r3/RED_FIRST_R3.md`。
- **诚实边界**：jsdom 无逐帧合成 ⇒ S2-C15 的「前 2 帧 opacity」与 chip 真实 DOM 呼吸仍需 live；本叶只交离线实现层证据。
- **预存在观察（未修，非本叶授权）**：`design_gap_close/run_probe.py` 的模块12 源路径是乱码字面量（`isdir=false`），静态扫描对模块12 实际为空；不据此判产品红/绿。
- **三值**：③-01 / ③-05 = 实现达成（待 live 验证）；CP-V-Design = 未闭合（GN-004 + live 未取）。
- **(1) 工程过程**：读设计与判据 → 归属核实 → 变更档 + 改前 hash → RED → 实现 → GREEN → 全量 vitest + tsc → r3 证据 → 四锚追加。
- **(2) 交接状态**：本次实现批完成；live 验证未做。
- **(3) 最终结果**：见 `r3/SELFCHECK_R3.md`；未宣称 Design 闭合、未代签 [V]。

### 2026-11-02 r3b 复审修正批 · 诊断草稿（append-only）

- **输入**：GN-004 r3 复审 `ses_e6324fa5cffe5A63rQt3Oo0jzk` = 警示放行 / 无 SOFT_BLOCK / 无 P0；P1 四项 + P2 八项。本叶只处置可离线完成的 P1。
- **P1-2 判断**：既有锚 `data-cluster-tree-breathing` 的取值语义是**冻结面**（`CP_V_DESIGN.md:438 §8.1` add-only），不能为 preparing 改写。做法 = **锚点语义与视觉解耦**：既有锚恢复 `= active`；preparing 呼吸只由新锚 `data-r9-entry-breathing`（r3 已 add-only 新增）承载；视觉分支保持不变。
- **P1-3 判断**：旧守卫 `toContain('deriveEntryBreathing')` 命中的是 **import 行**，`toContain('data-r9-entry-breathing')` 命中的是**注释** ⇒ 删真实接线仍绿。新守卫断言三处**真实绑定表达式**，并用「仅剩 import+注释 token」反事实证明旧守卫恒真（`r3b/guard_counterfactual.log`：`old_guard_still_true_on_tokens_only = true`）。
- **P1-1 判断（不代裁）**：冲突是真实的设计语义分歧，不是措辞问题——`SUP-R9-01` 作用域逐字是「根节点呈现」、取值是「振幅 ×1.30」，而 S1 被裁的残余在定态表里写的是「chip 不呼吸」。两种解释对应两种完全不同的实现面与工作量，**必须人类裁**。本叶只做「既有锚不被改写」的止血，并交 `r3b/DESIGN_CONFLICT_GATE.md`。
- **P1-4 判断**：cherry 侧引用 `ClusterTreeTrigger` 的 12 个文件里 10 个已登记 `renderer-browser` include（全绿），2 个只登记在 jsdom `renderer`（§4.8 环境级不可用）且 `vitest.config.ts` 属 A 组 token 不在写面 ⇒ 不擅自改配置，如实记「当前不可判定」。S2-C15 的窗口是 `first_2_frames_after_swap`，离线无帧合成 ⇒ 不可重跑，不拿离线 computed-style 冒充运行态绿。
- **A-3 复核**：`rootPhase.ts` / `view/index.ts` 的 SHA256 与 r3 交付态**逐字节一致** ⇒ r3b 未改 `deriveEntryBreathing` / 导出 / `deriveRootPhase`；`clusterActivity` 仍 `running >= threshold`。
- **三值**：P1-2 / P1-3 = **已闭合（离线）**；P1-4 = **部分闭合**；③-01 = **实现达成（离线）/ 设计语义待裁**；③-05 = **实现达成（离线）/ 运行态当前不可判定**；CP-V-Design = **未闭合**。
- **(1) 工程过程**：读 GN-004 P1 → 复原既有锚语义 → 守卫改真实绑定 + 反事实 → 复核 module12 未变 → 补跑 cherry → 冲突闸门包 → 四锚追加。
- **(2) 交接状态**：P1-2/P1-3 已闭合（离线）；P1-1 待人类裁；P1-4 部分闭合；live 未做。
- **(3) 最终结果**：`r3b/IMPL_NOTES_R3B.md` / `r3b/DESIGN_CONFLICT_GATE.md` / `r3b/cherry_tests.log` / `r3b/module12_vitest.log` / `r3b/guard_counterfactual.log`；未改设计正本、未宣称闭合、未代签 [V]。

### 2026-11-02 r4 根立方体呼吸修正 · 诊断草稿（append-only）

- **输入**：人类 2026-11-02 裁定 r3b 冲突 = **解释 A**：③-01 原义 = **根立方体 preparing 呼吸**，不是入口 chip。r3/r3b 的 chip 实现须回滚。
- **实现判断**：根立方体按 SUP-R9-01 变体 A 落地——`root && rootPhase==='preparing'` 时在根 `Cube` 上 add-only 产出 `data-r9-root-breathing="1"`；复用既有 `.iso-right` 与 3.2s ease-in-out infinite；振幅按人类给定算式 `0.02 × 1.30 = 0.026 ⇒ scale(1.026)`；无新几何 / 外环弧 / 第二指示器；`prefers-reduced-motion` 沿用既有全停规则。
- **振幅口径偏差（诚实登记）**：人类引用「`CubeNode.tsx:471` = running 呼吸 scale(1.02)」，但只读核对显示 471 行是 `g4SettleIn`（一次性 settle），running 循环呼吸是 `g4BreatheRight` 的 `fill-opacity .92→1`（`CubeNode.tsx:451-454`）。本叶按人类给定算式在 `.iso-right` 上实现 `scale(1.026)`；preparing 期覆盖 running 的 fill-opacity 呼吸，preparing 结束自动回落。若 GN-004 认为须同时保留 fill-opacity，可另行组合双动画。
- **chip 回滚**：删除 `deriveEntryBreathing` import/调用、`data-r9-entry-breathing`、`animation-pulse` 视觉分支；`data-cluster-tree-breathing` 维持 `= active`；`data-r9-entry-chip` / `entry-phase` / `entry-pending` 保留。`deriveEntryBreathing` 标 `@deprecated`（无消费者），未删除导出。
- **传递链路**：`Panel(rootPhase)` → `Iso(:174/:450)` → `Canvas(:360/:1158)` → `IsoNode(:165/:271)` → `Cube(:204/:216/:283/:649)`；全在模块12 内部，cherry 仅回滚列名文件。
- **RED/GREEN**：RED 3 条 AssertionError（根锚缺失 / 无 `scale(1.026)` / chip 仍含入口呼吸）；GREEN 3/3；反事实与器械自检见 `r4/SELFCHECK_R4.md`。
- **回归**：module12 15 files / 212 tests passed；tsc rc=0；cherry 4 files / 45 tests passed。
- **三值**：③-01 = 实现达成（离线）/ 待 live；③-05 = 实现达成（离线）/ 运行态当前不可判定；**CP-V-Design = 未闭合**（须 GN-004 r4 复审 + live）。
- **(1) 工程过程**：读设计正本 + 人类裁定 → 变更档 + hash → RED → 回滚 + 实现 → GREEN → 回归 → 证据 → 四锚/SUP/闸门 append。
- **(2) 交接状态**：实现批完成；GN-004 r4 与 live 未做。
- **(3) 最终结果**：`r4/IMPL_NOTES.md` / `r4/RED_FIRST_R4.md` / `r4/SELFCHECK_R4.md` / `r4/BEFORE_AFTER_R4.md`；未改设计正本、未宣称闭合、未代签 [V]。

### 2026-11-03 r4b 根呼吸口径修正 · 诊断草稿（append-only）

- **输入**：GN-004 r4 复审 `ses_e62f4246dffe3644p2Mt4Gkh7c` = **警示放行**；P1-1 = r4 新增第二种 `scale` 呼吸并覆盖既有 running `fill-opacity` 呼吸，且振幅基准 0.02 取自**一次性** `g4SettleIn`（r4 时点行号 `CubeNode.tsx:496-499` / `:631-633`；r4b 后为 `:500-503` / `:635-637`），不是 running 循环呼吸；P1-2 = 测试 oracle 同错（`:168-171` 以 1.02/0.026 为基准）。
- **设计正本依据（只读）**：`CP_V_ERRATA.md:102`「**只复用既有 running 呼吸参数** + 既有 label，**无几何新增、无新弧**」；`:101`「呼吸振幅 ×1.30」。既有 running 呼吸的唯一实体 = `g4BreatheRight`（`fill-opacity .92 → 1`，振幅 0.08，3.2s ease-in-out infinite）。
- **机制修正**：`g4RootBreathe` 由 `transform: scale(1) ↔ scale(1.026)` 改为 `fill-opacity: 0.896 ↔ 1`（0.08 × 1.30 = 0.104；1 − 0.104 = 0.896）；preparing 规则删除 `transform-box` / `transform-origin`；既有 `g4BreatheRight` 规则与 keyframes **原样保留**（preparing 通过 `data-r9-root-breathing='1'` 互斥生效）。
- **oracle 修正**：基准改为从源码 `g4BreatheRight` 解析（`1 − 0.92 = 0.08`），新增「preparing 必须走 fill-opacity 通道、keyframes 不含 transform/scale」与「preparing 规则只挂 animation」约束；反事实升级为**产品级两跑**（真实源码变异 → 跑 → 字节级复原校验）。
- **RED/GREEN**：RED（改前、oracle 已改）2 failed（RED-2 `to contain 'fill-opacity'` / RED-3 振幅断言 false），00:25:33 → 00:25:36；GREEN 4/4，00:26:22 → 00:26:25；反事实 A（低位 0.92）/ B（删规则）均 exit=1，复原 SHA `7D67E25C…` 一致。
- **测试自身勘误（诚实登记）**：① CSS 注释含反引号致 esbuild 解析失败；② 判据正则 `[^{}]*` 无法跨 `${g4RootBreathe}`；③ 反事实只替首个 `0.896`（注释）导致假绿。三处均在判据/实现侧修正，未放宽产品期望。
- **回归（补齐上一轮漏跑）**：module12 **15 files / 213 tests passed**；tsc rc=0；cherry **10 files / 80 tests passed**（上轮 4 + 本轮 6 可跑文件）；`R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d` = **当前不可判定**（未登记 `renderer-browser` include；未改 `vitest.config.ts`）。
- **P2-3**：`view/index.ts` 给 `deriveEntryBreathing` 导出加「已废弃、无消费者」注释；`r3/IMPL_NOTES.md`、`r3/BEFORE_AFTER_R3.md` 文首加「已被 r4/r4b 回滚/替代」指针。
- **三值**：③-01 = **实现达成（离线，fill-opacity ×1.30）/ 待 live**；③-05 = **实现达成（离线）/ 运行态当前不可判定**；**CP-V-Design = 未闭合**（须 GN-004 r4b 复审 + live）。
- **(1) 工程过程**：读 GN-004 r4 P1 → 变更档 + 改前 hash → oracle 改绑 → RED（改前）→ 删 scale 版 + 实现 fill-opacity → GREEN + 产品级反事实 → module12/tsc/cherry 回归 → r4b 证据 → 四锚/SUP/P2-3 append。
- **(2) 交接状态**：机制与 oracle 均已修正（离线）；GN-004 r4b 复审与 live 未做。
- **(3) 最终结果**：`r4b/IMPL_NOTES.md` / `RED_FIRST_R4B.md` / `SELFCHECK_R4B.md` / `BEFORE_AFTER_R4B.md` + 全部日志；未改设计正本、未宣称闭合、未代签 [V]。

### 2026-11-03 CP-V-Design 运行态取证 · 诊断草稿（append-only）

- **输入**：r4b 离线闭环（`SELFCHECK_R4B.md §五` 明写「live 待取」；`frame_probe_design.md §四` 产品运行态=当前不可判定）。本叶补**通道 B / MDLT**。
- **做法**：offset 24 起 dev（api 落 **23357**；首跑因 api 候选 23358 属 dev-25 被 start_dev `--no-kill` 拒绝 → 以 `EUREKA_API_PORT` 过门，未清场/未碰他路）；页内 rAF 帧采样（1494 + 861 帧），真实回合驱动（plain + 委派）。
- **结果**：①根呼吸 / ②chip 不呼吸 / ③reduced-motion / ④S2-C15 = **四案全绿**；红先证 11/11（算法层）+ 10/10（live 反事实）；seam = 无。
- **关键原文**：`@keyframes kFjMaA { 0%, 100% { fill-opacity: 0.896; } 50% { fill-opacity: 1; } }`；`animation: 3.2s ease-in-out infinite`；reduce 下 `animationName=none`；C15 前两帧 `0.6 / 0.6`（ramp 收敛到 1.0）。
- **诚实边界**：①′「仅根节点」非根共存未行使（弱口径绿）；帧采样首帧前 ~234ms 卡顿（前两帧=下界）；根相位整回合停留 preparing、ghost 早于真实节点 ~1.24s 均为观察项（不改判）。
- **共享面事故（另报）**：共享核 4096 于 00:49:56 后失效（lease degraded / pid 34132 不存在 / 桥 kernelChannel=down），本轮**未重启/未停止**；00:57:06 由 **kernel guardian 自愈**（generation 2→3 / pid 32628 / state=ready / health 200）——**非本批动作**。失效在取证完成之后，唯一受影响为辅助重跑（verdict 不采用）；桥 8770 owner 39560 不变。
- **状态**：四案已闭合（绿）；**CP-V-Design 仍待 GN-004 复审 + 人类裁决**（本叶不自签）。
- **接续入口**：`test_reports/f27/w1/live/SUMMARY.md` §二（三值表）/ §三（证据清单）；重跑命令 `python test_reports/f27/w1/live/probe_cpv_live.py --case plain|delegate`（需先起 offset 实例且共享核健康）。

- **2026-11-03 GN-004 复审（`ses_e62cc5e00ffetm5pbO0chWBm1M`）= 警示放行、无 SOFT_BLOCK，但 CP-V-Design 仍不可判**：四案主体成立（①根呼吸、②chip 不呼吸、③reduced-motion、④S2-C15 前两帧），但 **D3 ② 的「同帧替换 ≤16.7ms」无 live 判定，且原始数据显 1242ms 空洞（ghost 末帧→real 首帧，97 帧空窗）**；另**根相位全程未进 `working`**（与 `CP_V_DESIGN.md:120` 矛盾）。**不得据此判 Design 闭合、不得进入 [V]。**
- 现行：① 已清；② 部分（淡入绿 / 同帧未证）；③ 部分（呼吸+淡入绿 / ghost 同帧移除未达成）。下一步 = 裁定 1242ms 空洞（产品修 or 设计改口径）+ 裁定根相位退出条件 + 补 ①′ 源码强证据 + 补 cherry 两个「当前不可判定」测试。
- 共享核 4096 本轮**两次失效自愈**（00:49:56→00:57 / 01:25→01:25:44，现行 owner 40016），均非本批动作，按 N12 另报。

---

## 2026-11-03 r5 产品修（CP-V 同帧替换 + 根相位 working · append-only）

> 人类裁决：**两项都产品修**。写面仅模块12 + f27 锚点/证据；**cherry 未改**。
> 变更档：`.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md`；
> 证据：`test_reports/f27/w1/design_gap_close/r5/`。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | `r5/RED_run.log` 3 failed → `r5/GREEN_run.log` 5/5；真实节点 `data-r9-swap-mode=same-frame` / `gapFrames=1` / `gapMs=16.67`；hold 上限 3s；资源门 6902MB<8500 未起 dev |
| 根相位 preparing→working | **部分达成** | `rootPhase.ts` 新增 `ProgressEvidence` / `deriveRootPhaseFromEvidence` / `refineRootPhase`；Panel 用模块12 可见证据（当前回合进行中真实节点 / pending intent / `turn.tools`）+ 宿主可选 `assistantText`；**宿主 assistantText 供源未接线（cherry 红线）** |
| CP-V-Design | **未闭合** | live 未执行 + 宿主 `assistantText` 供源残余 |

### 证据与回归

- 证据：`r5/RED_FIRST_R5.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R5.md` / `BEFORE_AFTER_R5.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log`。
- 回归：module12 **18 files / 232 tests passed**；`tsc --noEmit` **exit=0**。
- **live 未执行**：起 dev 前 `FreePhysicalMemory=6902MB < 8500MB`（按任务指令只做代码 + 单测）；未占端口、未起进程、未触碰共享核 4096 / 桥 8770；`OFFSET_REGISTRY.md` 追加「未启用（资源门）」。

### 未闭合 / 下一步

1. 宿主侧 `assistantText` 供源（`useClusterIntentBridge` raw progress 计数 或 `ClusterTreeTrigger` 传 `progressEvidence`）——超出本叶写面（禁改 cherry）。
2. live 运行态：offset 24 起 dev → 页内 rAF 采样 `[data-r9-swap-ghost]` / 真实节点 `data-r9-swap-*` / 相位序列 `idle→preparing→working→idle`。
3. 设计正本未改；未宣称 CP-V-Design 闭合、未代签 [V]。

> 更正（同日追加）：module12 全量回归最终为 **18 files / 233 tests passed**
> （新增 1 条 `swapHold`「同 intentKey pending 让位」用例）；`tsc --noEmit` 仍 exit=0。

- **2026-11-03 r5 GN-004 复审（`ses_e627d3c0bffe0Z69aNHhrEFBG4`）= 警示放行 + SOFT_BLOCK SB-A（同帧→hold 未预授权）**：**同帧替换不成立**——`data-r9-swap-gap-*` 测的是 hold→real（自指恒 1/0），设计定义（`CP_V_DESIGN.md:267`）要求 ghost→real ≤16.7ms，现有探针读 `[data-r9-ghost]` 仍判 97 帧 hole；**根相位修改为生产 no-op**（宿主已有等价判定，`assistantText` 未接线）。两项三值均更正为「未达成 / live 当前不可判定」；CP-V-Design 未闭合。
- **待人类裁（A/B/C）**：A 接受 hold 为设计变更；B 改回真正同帧（需最小 cherry/host 授权）；C 暂缓不作闭合。本组不代裁。
- 另登记 P1/P2（hold 未过滤 removal → restored 可见幻影 ≤3s、null-child overlap、3s 过期回归、位置跳位未判、cherry 9 文件未跑、GREEN 早于最终源码、spec 未追加 r5 段）。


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

## 2026-11-03 r7：真无 overlap + 相位单源（append-only）

> 人类裁决 A；`r9intent:505` 保留不改（`CP_V_DESIGN.md:267-268`）。
> 变更档 `20261103_模块12_CPV无overlap与相位单源.md`（`模块12-20261103-04`）；
> 证据 `test_reports/f27/w1/design_gap_close/r7/`。

- **真无 overlap**：real 出现（同一 commit）即撤 ghost（含 ghost 仍在 `intentGhosts`）；
  `swapHold.ts` 输出 `suppressed` + 实测 `marks`（`gapFrames=frame差` / `gapMs=performance.now差`）；
  无 carry/hold/第三态。
- **相位单源**：Panel 删除二次 `refineRootPhase`；assistantText = 当前回合非空 `main_text` +
  `endedAt >= turnStartAtMs`；`deriveGeneratingForPhase` 消除 `turnStartAtMs=null` 伪 working 脉冲。
- **结果**：RED 3/4；GREEN 25；module12 19/245；tsc 0；cherry 9/10（**505 绿**；
  r9phase reload 断言 = 闸门）；回放 hole 97→0 / overlap 0。
- **三值**：真无 overlap / 相位单源 = 已闭合（离线）；live = 当前不可判定（未执行）；CP-V-Design = 未闭合。

---

## 2026-11-03 r8：同帧收口 + 相位接线（append-only）

### 做到哪了

- A 同帧收口：`planReplacement` 增加 `suppressed` + **有界 carry**（`SWAP_CARRY_MAX_MS=1000`，
  超界 `expired` fail-closed）；`composeRenderedPlacements` 合成状态机 ghost + 快照；
  `ClusterTreeIso` 统一过滤 suppressed 并回写 `GhostRecord.frame/nowMs`。
- B 相位：`assistantTextEvidence` 接入 `deriveRootPhase.hasProgress`；
  `deriveGeneratingForPhase` 改 `rootTurnActive ⇒ true`（reload ⇒ working）；Panel 不二次 refine。
- 证据：`test_reports/f27/w1/design_gap_close/r8/`（RED / GREEN / module12 / tsc / cherry /
  replay；回放执行真实 planner）。

### 为什么

- r7 live 显示 start 即删 ghost、real 晚 4 帧到 ⇒ 空窗 4 帧 / 75.0ms；r7「hole 97→0」为
  无效回放（GN-004 SB-B）。同帧必须由「real 实际渲染」驱动，故 ghost 需保持到 real 同 commit。
- carry 有界 + fail-closed：避免 real 永不到时长留幻影（回退 r7 行为）。

### 未闭合项

- **live 未执行**：本叶只做代码+单测；需 GL 合窗测 `idle→preparing→working→idle`、
  空窗=0 / 同现=0、reload=working。
- **carry 超界路径**（real >1s 未到）：设计内 fail-closed，live 未观测 ⇒ 三值「当前不可判定」。
- CP-V-Design：未闭合（依赖 live）。

### 接续入口

- 合窗 live 探针 → 复算 hole/coexist/gapMs（rAF 时间戳）+ phase 序列；
- 若 live 仍出现空窗：先核 `childKernelsRef` optimistic 注入与 start 消费时序，
  再核 carry 是否因 ≥1s 超界 fail-closed。

### 三值

| 项 | 三值 |
|---|---|
| 同帧收口（离线） | **已闭合（实现达成）** |
| 相位接线（离线） | **已闭合（实现达成）** |
| live | **当前不可判定**（GL 合窗） |
| CP-V-Design | **未闭合** |

---

## 2026-11-03 收口准备与 GN-004 复审（诊断草稿 · append-only）

### 做到哪了

- 组 `test_reports/f27/closeout_package.md`：证据清单 E1~E18 + 三值总表（CP0~CP6 / CP-V-Design 材料层+①②③+①′ / 行为面 / 未闭合项）+ 闸门包 A~H + GN-004 结论。
- 拉 GN-004 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` = **警示放行（CAUTION-PASS）**，无 `[SOFT_BLOCK]`；按最小修正清单 1–12 修正包，并追加 `SUP_R9_DISPOSITION.md §十`（SUP-R9-01/05 → 正式生效，7 生效 / 1 作废）。
- 四锚 + `current-note.md` append；s5 `tasks.md` f27 行补收口段。

### 为什么

- CP-V-Design 的 ①②③ 与 live 均已出证，但 GN-004 要求「材料层出证 + ③ 正式定态 + GN-004 落账 + Gate D + ①′」齐备才可条件性闭合；不得以「证据齐」直接自宣。
- CP-V-Value 的三项前置（B7 / V2a-V4 / 人类 `[V]`）均由外部持有；f27 无法独立判定。
- G1/G2/G3 是 reload 假 working 的根因层，f27 写面外；f27 层修复只使行为判据转绿，不足以把根因层算作闭合。

### 未闭合项（显式）

| # | 项 | 三值 | 去向 |
|---|---|---|---|
| 1 | G1 `messageThunk.ts:1979` / G2 `useClusterRootTurnActive.ts:37-38` / G3 同 topic 二次快照 | **未闭合** | 闸门 A |
| 2 | CP-V-Value（B7 0/5 + V2a/V2b/V3/V4 + 人类 `[V]`） | **未闭合（前置未满足）** | 闸门 B |
| 3 | CP1~CP4 检查点重签 | **当前不可判定** | 闸门 C |
| 4 | 同帧口径（`hole_ms` 50.1/16.8；`gapMs` 45.7/60.9；phase `working→idle`） | **待裁** | 闸门 D |
| 5 | CP5 / CP6 | **未闭合** | 闸门 E |
| 6 | cherry 列名外写 `ClusterTreeTrigger.r9phase.test.tsx` | **待追认** | 闸门 F |
| 7 | 共享核 4096 两次失效（非本批动作） | **待人类定性** | 闸门 G |
| 8 | R9-1~R9-5（含 R9-4 P0） | **未闭合** | 闸门 H |
| 9 | F6 V10.3 / 2 cherry tests / carry 超界 / ①′ 弱口径 | **未闭合 / 当前不可判定 / 弱绿** | 见 closeout_package §2.4 |

### 接续入口

- 先读 `test_reports/f27/closeout_package.md`（§二 三值 / §四 闸门 / §五 GN-004）。
- 人类/上级裁决闸门 A~H 后，按对应路径推进；CP-V-Design 条件性闭合须先确认 Gate D 并把 GN-004 结论落账（本节 + checklist 审查记录区）。
- CP-V-Value 须等 f37 B7 恢复后再取 V2a/V2b/V3/V4；不得提前判 Value。

### 三段交接（本节）

- **(1) 工程过程**：读 live_r8 / reload_fix / design_gap_close → 组 closeout_package → GN-004 → 修包 + SUP §十 → 四锚/current-note append。
- **(2) 交接状态**：CP-V-Design **条件性可闭合**；CP-V-Value **前置未满足**；CP1~CP4 **当前不可判定**；CP5/CP6 **未闭合**；f27 **未闭合、不可终签**。
- **(3) 最终结果**：未改产品 / public / cherry / git；未起 dev；未碰共享核 / 桥；未自宣闭合、未代签 `[V]`。

---

## 2026-11-04 B7 五项推进（append-only）

- **B7 技术面 = 5/5 真实绿样本**（私面隔离窗口；真实核 4096 + 真实模型回合、0 客户端）；证据 = `test_reports/f37/b7/run_20261104/`。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **CP-V-Value 前置 = 未满足（严格共享单窗口）**；技术面 5/5 已证；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- 接续：若人类选 A → 前置判满足并恢复 r9 live V2a/V2b/V3/V4；若选 B → 协同取得 0 客户端共享窗口后复跑 shared；若选 C → 保守维持未满足，f27 继续只读窗口。

---

## 2026-11-05 f34 契约 1.2.0 record 投影适配（诊断草稿 · append-only）

> **来源**：f34 收口叶适配请求。契约 1.2.0 = `root_terminal_record.schema.json` 1.0.0 + `ClusterTerminateResult.record` `oneOf [TerminalRecord, RootTerminalRecord]`。本叶只做渲染层类型投影，不改行为。
> **变更档**：`.trae/documents/20261105_模块12_f27rootRecord类型适配.md`（`模块12-20261105-01`）；证据：`test_reports/f27/root_record_typecheck/`。

### 做到哪了

- `useClusterTreeActions.ts`（f27 §4.2.1 B 组列名）已新增 `TerminalRecordScope` / `RootTerminalRecord` / `TerminalRecordLike`，并把 `ClusterTerminateResult.record` 与 `terminalDecisionOf` / `applyTerminalToParentBlocks`（scope 用 `TerminalRecordScope`）/ `terminalEventDetail` 放宽。
- 请求侧 `ClusterTerminateScope` 不动；`record.scope === 'subtree'` 分支不动（root 落 `[id]`）。
- RED（改前）：root record 赋旧 `ClusterTerminateResult.record` ⇒ `TS2322`（`red_run.log` RC=2）。
- GREEN（改后）：同 probe + `probe_green.ts`（`@ts-expect-error` 钉住窄 `TerminalRecord` 仍拒绝 root）⇒ RC=0（`green_run.log`）。
- `typecheck:web` RC=2；`typecheck:node` RC=2 —— 失败均为下游窄投影 / 本轮前无关项，**hook 自身无错**。

### 为什么

- f34 契约 1.2.0 已把根记录定义为一等诚实记录（`parentSessionId=null` / `scope='root'` / `actor='guard'` / `state='failed'`）。渲染层仍用窄 `TerminalRecord` ⇒ 根记录无法通过类型投影，违反 §4.12 单一真相源。
- 选择联合投影（`TerminalRecordLike`）而非放宽 `TerminalRecord` 本身：M13 1.1.0 的 15 字段/`parentSessionId` 非空/`scope∈{node,subtree}` 必须逐字不变；根记录是**同构兄弟**，不是 M13 修改。
- `record.scope==='subtree'` 不改：`root` 落 `[id]` 已正确（根无后代级联语义）。

### 未闭合项（显式）

| # | 项 | 归属 | 现状 |
|---|---|---|---|
| 39 | `modules/模块12_集群树可视化/src/view/types.ts:64-75` 结构副本仍窄（`ClusterTerminateResult.record` / `ClusterTreeActions`） | f27 自有，但超出本叶「只写该文件」写面 | **未闭合（闸门 1）** |
| 40 | `clusterActionsContract.test.ts:516-518` `projectM4` 返回类型仍窄 | 主进程测试，不在 §4.2.1 列名面 | **未闭合（闸门 2）** |
| 41 | `R2C1DetailSafe.r2c1.test.tsx:17` 缺 ISO 导出 | 本轮前无关 | **未闭合（前置）** |
| 42 | `R9BusContract.test.ts:140` `service.invoke: unknown` | 本轮前无关 | **未闭合（前置）** |

> 编号接续 2026-11-02 节 35~38。

### 接续入口

- 授权改 `modules/模块12_集群树可视化/src/view/types.ts` 后：同步 union（`TerminalRecordScope` / `RootTerminalRecord` / `TerminalRecordLike`）并复跑 `typecheck:web`。
- 授权改主进程契约测试后：`projectM4` 返回 `{ record: TerminalRecordLike | null }`（该测试只覆盖 subagent 记录，也可在断言处收窄）并复跑 `typecheck:node`。
- 复算命令见 `test_reports/f27/root_record_typecheck/README.md`。

### 三段交接（本节）

- **(1) 工程过程**：读 hook + public schema 1.2.0 → 语义定位（行号漂移）→ RED → 类型适配 → GREEN → typecheck:web/node 取证 → 四锚/note/变更档 append。
- **(2) 交接状态**：hook 投影已适配、红先证通过；全量 typecheck 未绿（闸门 1/2）；无行为改动；未改 `public/`、未起 dev、未碰共享面、未 git。
- **(3) 最终结果**：见变更档第四章 + 证据 README；未宣称支线闭合、未代签 `[V]`。

### 2026-11-05 叶 2 追加：module12 结构副本补齐（诊断草稿）

#### 做到哪了

- 关闭上节**闸门 1**：`modules/模块12_集群树可视化/src/view/types.ts` 已追加 `TerminalRecordScope` / `RootTerminalRecord` / `TerminalRecordLike`，`ClusterTerminateResult.record` 放宽为 `TerminalRecordLike | null`，`ClusterTreeActions.terminateNode` 结果类型随之。
- 消费侧同步：`NodeActionPanel` 的 record state、`ReceiptDrawer` 的 record 入参 / `fieldsOf` / `evidenceOf` 放宽；`view/index.ts` 补导出。只读投影，无行为变化。
- 红先证（module12 旧类型）：`probe_module12_red.ts` ⇒ `TS2322`（`module12_red_run.log` RC=2）；改后 GREEN RC=0，`@ts-expect-error` 钉住窄 `TerminalRecord` 仍拒绝 root（`module12_green_run.log`）。
- module12 定向：tsc RC=0 / vitest 20 files 259 tests / build RC=0（`module12_tsc.log`、`module12_vitest.log`、`module12_build.log`）。
- cherry 全量：`typecheck:web` 的 19 条 record 不兼容**清零**，余 2 条本轮前无关（ISO 导出）；`typecheck:node` 余 **1 条闸门 2**（`clusterActionsContract.test.ts:517`）+ 1 条本轮前无关（`service.invoke: unknown`）。

#### 为什么

- 根记录是 M13 `TerminalRecord` 的**同构兄弟**，不能把 `parentSessionId=null` / `scope='root'` 塞进 `TerminalRecord`（会篡改 M13 1.1.0 不变量并让红先证失效）。
- 联合投影（`TerminalRecordLike`）与 cherry hook 逐字同构，保证 §4.12 单源投影；消费侧一律只读，不新增判定源。

#### 未闭合项（接续上节编号）

| # | 项 | 归属 | 现状 |
|---|---|---|---|
| 39 | module12 `types.ts` 结构副本 | f27 自有 | **已闭合（本叶）** |
| 40 | `clusterActionsContract.test.ts:516-517` `projectM4` 窄返回 | 主进程测试，非 §4.2.1 列名面 | **未闭合（闸门 2，补丁包已给）** |
| 41 | `R2C1DetailSafe.r2c1.test.tsx:17` 缺 ISO 导出 | 本轮前无关 | **未闭合（前置）** |
| 42 | `R9BusContract.test.ts:140` `service.invoke: unknown` | 本轮前无关 | **未闭合（前置）** |

#### 接续入口

- 闸门 2：授权后把 `projectM4` 返回类型改 `{ record: TerminalRecordLike | null }`（补 import），复跑 `typecheck:node`。
- 证据与复算命令：`test_reports/f27/root_record_typecheck/README.md`。

#### 三段交接（叶 2）

- **(1) 工程过程**：读 module12 types/消费侧 → RED → union + 放宽 → GREEN → tsc/vitest/build → cherry typecheck:web/node → 四锚/note/变更档 append。
- **(2) 交接状态**：module12 类型适配**红先证通过**；web record 面清零；node 仅闸门 2 + 前置无关项；无行为改动、未起 dev、未碰共享面、未 git。
- **(3) 最终结果**：见变更档第五章 + 证据 README；未宣称支线闭合、不代签 `[V]`。

### 2026-11-05 叶 3 追加：cherry 主进程契约测试 `projectM4`（诊断草稿）

#### 做到哪了

- 关闭上节**闸门 2**：`clusterActionsContract.test.ts` 顶部 import 追加 `TerminalRecordLike`，`projectM4` 返回类型改 `{ record: TerminalRecordLike | null }`。
- 红先证：改前全量 `typecheck:node` ⇒ `clusterActionsContract.test.ts(517,12) TS2322`（`typecheck_node_before.log` RC=2）；改后 ⇒ record 错误 **0**（`typecheck_node_leaf3_after.log`）。
- `typecheck:node` 整体 RC=2，仅剩预存在无关项 `R9BusContract.test.ts(140,26) TS18046`。
- 断言 / `projectM9` / `projectM10` / 其他行为未改；`import type` 编译期擦除，运行时零影响。

#### 为什么

- `ClusterTerminateResult.record` 已为 `TerminalRecordLike | null`；测试侧 `projectM4` 若仍返回窄 `TerminalRecord | null`，则根记录无法通过投影（违反 §4.12 单源投影）。
- 选择放宽返回类型而非 `as TerminalRecord` 收窄：后者会弱化「根记录同走同一投影」的类型保证。

#### 未闭合项（接续上节编号）

| # | 项 | 归属 | 现状 |
|---|---|---|---|
| 39 | module12 `types.ts` 结构副本 | f27 自有 | **已闭合（叶 2）** |
| 40 | `clusterActionsContract.test.ts` `projectM4` 窄返回 | 主进程测试（J 组授权写面） | **已闭合（本叶）** |
| 41 | `R2C1DetailSafe.r2c1.test.tsx:17` 缺 ISO 导出 | 本轮前无关 | **未闭合（前置，与 record 无关）** |
| 42 | `R9BusContract.test.ts:140` `service.invoke: unknown` | 本轮前无关 | **未闭合（前置，typecheck:node 唯一残余）** |

#### 接续入口

- record 面已无残余；`typecheck:node` 剩下的 1 条属预存在无关项，需另行授权修（不属本叶）。
- 证据与复算命令：`test_reports/f27/root_record_typecheck/README.md`。

#### 三段交接（叶 3）

- **(1) 工程过程**：读 projectM4 + hook 类型 → RED（全量 typecheck:node 复现）→ 最小类型放宽 → GREEN（record 清零）→ 证据/四锚/note append。
- **(2) 交接状态**：闸门 2 **红先证通过**；node record 面清零；整体 RC=2 仅预存在无关项；无行为改动、未起 dev、未碰共享面、未 git。
- **(3) 最终结果**：见变更档第六章 + 证据 README；未宣称支线闭合、不代签 `[V]`。

---

## 2026-11-07 S-B5 收口准备包（静态 · append-only）

> 产出 = `ledger/s_b5_package.md`（三段交接）。**性质 = 静态证据/方案，不是闭合声明**；未跑 live、未启 dev、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS；未碰共享核 4096 / 桥 8770。

### 做到哪了

- 逐份读四锚全文（spec/topology/tasks/checklist）+ note 全文；另读 `branch_gap_audit` f27 段 + §3.2、f27 `ledger/**`、`test_reports/f27/**` 关键证据、f34 `ledger/s_b2_package.md`、`AGENTS §4.15`、public 契约 2.0.0 / CHANGELOG、f37 B7 证据包、f39 可核证据。
- 整理 R1–R5、CP1–CP4、CP5/CP6、契约投影/CHANGELOG/节点动作、B7 最短路径与 TK-6 边界。

### 为什么

- `branch_gap_audit` 写「R1~R5 未启动」与 `tasks.md` 执行台账不一致；本包按四锚执行面与 `test_reports/f27/**` 实存证据采信，登记该调度摘要滞后。
- public 契约已由 f39 V1 升 **2.0.0**（2026-11-06），f27 四锚最后仅登记到 **1.2.0**；产品投影代码已出现 2.0.0 字段/单按钮/activity-scoped 形态，但 f27 锚点尚无 2.0.0 / run-turn ERRATA —— 这是主要锚点漂移风险。
- B7 严格共享 8770 单窗口仍 3/5 + B7-3/B7-4 当前不可判定（2 被动客户端）；私面 5/5 已证，SI 不可替代共享验收。

### 未闭合项（显式）

| 项 | 三值 | 去向 |
|---|---|---|
| R1–R5 | 执行交付 / 未成功收口 | 见本包 §一 |
| CP1–CP4 | 当前不可判定（证据重签） | 本包 §二 / GN-004 |
| CP-V-Design / CP-V-Value / CP5 / CP6 | 未闭合 | checklist 现行口径 / 本包 §三 |
| B7 共享严格 5/5 | 未满足 | 本包 §五 A/B/C |
| 2.0.0 契约投影 / ERRATA | 未登记 | 本包 §四 K1–K6 |
| C9 / f27 | 未闭合、不可终签 | — |

### 接续入口

- 先读 `ledger/s_b5_package.md` §〇（静态对账）/ §一（R1–R5）/ §二（CP1–CP4）/ §五（B7）。
- 人类先裁 B7 A/B/C、f34 N6/N7/N13/T3-5/root-auto、f24 v4 T1-R4；f27 owner 回填 F3/V10.3 + run/turn ERRATA；GN-004 重签 CP1–CP4；B7 通过后跑 V2a/V2b/V3/V4。
- 不得以本包宣称 f27 / C9 / CP5 / CP6 闭合，不得把私面 B7 5/5 写成共享 5/5。

---

## 2026-11-07 S-B7 锚点与 CP 重签（静态 · append-only）

> 产出 = `ledger/s_b7_package.md`（三段交接）。**性质 = 静态证据映射，不是闭合声明**；未跑 live、未启 dev、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS；未碰共享核 4096 / 桥 8770。

### 做到哪了

- 按 contract **2.0.0**（`subagent_cluster_actions` 2.0.0 / `root_terminal_record` 2.0.0 / `subagent_state` 1.2.0 / `subagent_tree` 1.0.0）复核 f27 四锚：**16 条行级漂移**（去重语义 6 类：版本跨代 / scope→subtree / 单按钮 / affected 含 target / run-turn / legacy 留言）。
- 产出 **9 条最小 append ERRATA（E-01~E-09）**：只追加更正指路，不重写被更正原文。
- 按 2.0.0 重写 **CP1–CP4 判据→证据映射（4 个）**：纯静态可重签闭合 = 0；CP1/CP2 仅通道 A 可静态重跑；CP1/CP2/CP3 需 live；CP1–CP4 全需 GN-004。
- 产出 **B7 A/B/C 人类决策包**（A 接受组合 / B 严格共享窗 / C 维持未闭），含影响、风险、回退。

### 为什么

- f27 四锚最后仅登记到 1.2.0（2026-11-05），public 已由 f39 V1 升 2.0.0（2026-11-06）；不登记 2.0.0 会导致 spec F3 / CP 重签直接引用过时字段。
- CP1–CP4 是「证据重签」问题而非重实现；但 2.0.0 下旧 1.x 证据不能冒充新证据（wp-a/wp-d 2026-10-17、旧 V4 CP2/CP3、旧 C1-strict 数值、旧 V4 T1 均仅历史）。

### 未闭合项（显式）

| 项 | 三值 | 去向 |
|---|---|---|
| CP1–CP4 重签 | 未执行（映射已完成） | 本包 §二 / GN-004 |
| B7 A/B/C | 待人类 | 本包 §三 |
| CP4 等效性 | 待人类（仅当不走新 GN-004） | 本包 §四 |
| f27 / C9 / CP5 / CP6 | 未闭合、不可终签 | — |

### 接续入口

- 先读 `ledger/s_b7_package.md` §一（漂移）/ §二（CP 映射）/ §三（B7）。
- 人类裁 B7 A/B/C → f27 owner 按 E-01~E-09 追加 ERRATA（不重写原文）→ CP1/CP2 通道 A（F40）→ CP1/CP2 live → CP3 V10.3 → GN-004 CP1–CP4。
- 不得以本包宣称 f27 / C9 / CP1–CP4 / CP5 / CP6 闭合，不得把私面 B7 5/5 写成共享 5/5。

---

## 2026-11-07 S-B7b CP1/CP2 通道 A 静态重跑（append-only）

> 产出 = `ledger/s_b7b_cp12_brief.md`（三段交接）。**性质 = 2.0.0 通道 A 子集候选证据，不是闭合声明**；未跑 live、未启 dev、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS；未碰共享核 4096 / 桥 8770。
> 唯一入口 = F40 `test_reports/_harness/test_entry_adapter.py`；case≤120s / whole≤300s / step·stall=30s；初跑 1024 `BLOCKED(resource)` → §4.13 重载运行器例外以 1536 复跑（未再高）；全案 `orphans=[]`。

### 做到哪了

| CP | 通道 A case | 六值 | 计数 | wall |
|---|---|---|---|---|
| CP1 | WP-A `clusterTree.test.ts` | **PASS** | 35/35 | 5.358s |
| CP1 | WP-D main（3 文件） | **PASS** | 65/65 | 8.525s |
| CP1 | WP-D hook（browser） | **PASS** | 11/11 | 4.726s |
| CP1 | typecheck web / node | **PASS** | rc=0 / 零输出 | 4.742s / 2.653s |
| CP2 | WP-B panel | **PASS** | 10/10 | 6.310s |
| CP2 | WP-C trigger | **PASS** | 22/22 | 14.724s |
| CP2 | WP-E viewport | **PASS** | 8/8 | 4.739s |
| CP2 | WP-B/C/E 合并单调用 | **BLOCKED(resource)**（1539.5>1536，D-T4） | 已执行 8+10 后终止 | 12.696s |

证据根 = `test_reports/f27/s_b7b/**`。

### 为什么

- 2.0.0 下 CP1/CP2 属「证据重签」；旧 1.x（`wp-a/wp-d` 2026-10-17、旧 V4 CP2、旧 F4 留言）不能冒充新证据，故按现行产品投影重跑通道 A。
- 现行测试已随 2.0.0 更新（hook coerce `node→subtree`、record fixture 含 `affectedRuns/targetRunId/targetTurn*/kernelOnlySessionIds/cascade`），重跑可直接作为 2.0.0 候选。
- 三浏览器文件单调用峰值 1539.5MB 越 1536 → 按「不得再高」改按文件分跑（union 40/40）；属资源门/D-T4，**不判产品红**。

### 未闭合项（显式）

| 项 | 三值 | 去向 |
|---|---|---|
| CP1 整体 | 未闭合（缺 WP-D 真实终止 live + GN-004 T2） | 本 brief §一.3 |
| CP2 整体 | 未闭合（缺开树/点进/呼吸 live + GN-004 T2；R4/V10.3 视觉基线另批） | 本 brief §二.3 |
| CP2 的 R4/R5 V10.3 视觉基线 | 未纳入本批（独立批） | 不得把本批 40/40 当 R4 基线 |
| C9 / f27 | 未闭合、不可终签 | — |

### 接续入口

- 先读 `ledger/s_b7b_cp12_brief.md` §三（可重签/live/GN-004 依赖）。
- GN-004 T2 复核本轮通道 A 证据 → CP1 WP-D 真实终止 MDLT + CP2 开树/点进/呼吸 MDLT（B7 稳定后，offset 实例，F40）→ CP2 R4/R5 V10.3 视觉基线通道 A 重跑。
- 不得以本轮宣称 CP1/CP2/C9/f27 闭合；不得把本批 40/40 当 R4 V10.3 基线；不得把 1.x 旧证据冒充 2.0.0。
