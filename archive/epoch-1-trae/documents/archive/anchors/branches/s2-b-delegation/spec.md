> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S2-b「委派显式展示」——施工 spec

> **定位**：S2 的子阶段。不新增治理能力——只让已经运行的 subagent（Homura / 未来 Geass / GN-004）在 Cherry 表现层**可被人类感知和审查**。
> **触发依据**：S2 验收实测确认"表现层对 subagent 零可见——Homura 后台执行，前端仅显示 eureka 文字"。人类意图：所有 subagent 都应显式展示，参考 opencode desktop 的 subagent 卡片/会话可见做法。
> **v2（2026-08-11 GN-004 T1 审查后修正）**：GN-004 发现 F-1（Cherry 无 parentID 字段）、F-2（parentSessionId 在治理消费者上下文不可得）、F-3（fetchKernelSessionMessages 已实现但被标注为"需探索"/碰 U0 契约边界）。修正：L0 parentSessionId 标注为可选（治理消费者上下文受限）；L2 数据地基**不再依赖 Cherry session 列表的 parentID 过滤**——改为由主线 SUBAGENT block 携带的 childSessionId 直接驱动子会话视图（绕过 Cherry 会话模型）；Impact 登记契约边界。详见 §契约影响。

---

## Why

S2 治理链已运行时接入——Homura 真拉起写锚点、B7 三方对账全部 consistent。但人类在 Cherry 中完全看不到任何"委派了 subagent"的迹象——主线只是 eureka 的文字，委派过程对用户不可知、不可信、不可审查。这不是"功能缺失"，是"治理链只在后台运行，人类对治理没有感知"——这条线断了，整个治理对用户来说就是黑盒。

S2-b 的目标：**让每一个被委派的 subagent 都成为一个可见的、可进入的、可阅读其完整工作的治理实体。** 主线有一眼可见的动作（"委派中"），点进去能审查它干了什么——不是文字描述，是它实际的对话与工具调用。

---

## What Changes

| 层 | 改动 | 特征 |
|----|------|------|
| **L0 数据地基** | `_spawn_homura` / `request_checkpoint_anchor` 路径注入 `subagent-start` / `subagent-finish` 事件到主线 SSE 总线 | 不新增 IPC——复用现有 `TextStreamPart` raw 通道 |
| **L1 主线委派思考链** | 新 `MessageBlockType.SUBAGENT` block + 组件，复刻 ThinkingEffect 内联呈现语言 | 运行时流动"委派中"，完成后收起 + 跳转入口；持久化落库 |
| **L2 委派收纳区** | Sessions 侧栏新增【委派（Delegated）】分组——**由当前主会话的 SUBAGENT block 列表直接驱动的委派条目集合**（childSessionId 来自 block 数据，**不依赖 Cherry 会话模型的 parentID 字段**，因 Cherry 侧无此概念） | subagent 会话只读（无输入框）+ 完整内部对话 + 锚点摘要；用户常规会话与委派会话物理隔离 |
| **L3 通用化接口** | L0 事件 `subagent:{name,kind}` 已通用；委派区按 kind 取图标/颜色 | 本轮不实现多 agent——仅 Homura |

## Impact

- **Affected specs**：S2（本子阶段在原 S2 架构之上，不修改 B1-B8）
- **Affected code**：
  - 桥接/Python：`u0_governance_consumer.py`（注入 subagent 事件）
  - 主进程/TS：`EurekaAgentService.ts`（事件路由到 bus + 复用现有 `fetchKernelSessionMessages`）
  - 渲染层：新增 SUBAGENT block + 委派思考链组件、Sessions 侧栏分组、子会话只读模式、子 session 消息读取链路
  - 类型/映射：`newMessage.ts`、SSE 事件映射
- **下游消费者**：S3a Geass 委派展示、S3b GN-004 委派展示——均复用同一套 L1+L2 机制，仅 `subagent.kind` 不同
- **不涉及**：S2 现有 B1-B8 治理逻辑，不修改 `.anchors/` 权限，不修改 Homura 启动路径
- **契约影响（GN-004 F-3 修正）**：
  - S2-b 依赖 `EurekaAgentService.fetchKernelSessionMessages`（`GET /api/session/:id/message`）读取 Homura 子 session 完整对话
  - 该端点**不在 U0 六接口契约内**（message 历史读取属契约外端点，见 [current-note.md](file:///d:/eureka_agent/current-note.md) §未闭合 #1）——`EurekaAgentService` 中 L1119-1120 已标注"桥接不承载，直连核 RAW_KERNEL_BASE_URL，已知受限项"
  - S2-b **不引入新的直连核依赖**——复用已有 `fetchKernelSessionMessages` 实现，不改动其路径
  - 待 S3a U0 契约扩展（经人类/契约流程 s0601）将 message 端点纳入桥接后，子会话读取链路迁移至桥接通路——S2-b 仅消费现有能力，不阻断后续迁移
  - `public/` 冻结契约无变更——subagent 事件为 `TextStreamPart` raw 类型复用，不新增 schema

---

## ADDED Requirements

### Requirement: Subagent 事件注入主线 SSE（L0）

当治理消费者（`_spawn_homura` / `request_checkpoint_anchor`）拉起或完成一个 subagent 时，系统 SHALL 向当前主会话的 SSE 总线注入两个轻量事件，使前端可感知委派动作。

#### Scenario: Homura 被拉起时注入 subagent-start

- **GIVEN** eureka 主会话正在进行中
- **WHEN** `_spawn_homura` 成功创建 Homura 子 session 并发送 prompt
- **THEN** 系统向主线会话总线注入 `subagent-start` 事件，包含：
  - `subagent: { name: 'homura', kind: 'governance' }`
  - `ref: 'S2:步N'`（checkpoint 引用）
  - `childSessionId`（Homura 的 opencode session id——`_spawn_homura` 内 `handle.session_id` 可得）
  - `parentSessionId?`（可选，当前主流会话 id。治理消费者经全局 SSE 流消费事件，**不持有当前主会话 id 上下文**——S2-b 阶段此字段可能为空，未来 S3b 全链路子 agent 调度时补齐）
  - `task`（委派任务描述，如"写入治理锚点 S2:步3"）

#### Scenario: Homura 完成后注入 subagent-finish

- **GIVEN** Homura 子 session 已执行完成
- **WHEN** Homura 写入锚点并返回结果
- **THEN** 系统向主线会话总线注入 `subagent-finish` 事件，包含：
  - `ref: 'S2:步N'`
  - `anchorPath`（写入的锚点文件路径，如 `.anchors/S2_步3.json`）
  - `status`（Homura 的 final status）
  - `decision`（Homura 的 decision）

#### Scenario: 事件通道复用现有总线

- **GIVEN** 桥接已有 `emitChunk` / `sessionStreamBus.publish` 通道
- **WHEN** subagent 事件需要从桥接传递到主线前端
- **THEN** 事件以 `TextStreamPart` raw 类型经现有通道传递，不新增 IPC 通道

---

### Requirement: 主线委派思考链（L1）

系统 SHALL 在前端主线消息流中以内联思考链形式展示每次 subagent 委派——运行时流动"委派中"，完成后收起并可跳转至子会话。

#### Scenario: 委派进行中显示流动思考链

- **GIVEN** 主线 SSE 收到 `subagent-start` 事件
- **WHEN** 对应的 `subagent-finish` 尚未收到
- **THEN** 主线消息流中渲染一条 `SUBAGENT` block，呈现为**内联思考链**（复刻 ThinkingEffect 呈现语言）：
  - 流动动画 + 文本"Homura 正在被委派：写入治理锚点 S2:步3"
  - 可折叠展开查看 task 详情和 childSessionId

#### Scenario: 委派完成后收起并显示入口

- **GIVEN** 主线 SSE 收到 `subagent-finish` 事件
- **WHEN** block 匹配到对应的 `ref`
- **THEN** 委派思考链收起为一行：
  - 静态文本"治理锚点已写入 S2:步3"
  - 末尾带**跳转入口**（点击 → 定位到侧栏委派区对应子会话）

#### Scenario: 委派失败时标注失败状态

- **GIVEN** Homura 执行异常或超时
- **WHEN** `subagent-finish` 携带错误信息或超时未到达
- **THEN** 委派思考链显示"委派异常"状态，并展示错误摘要

#### Scenario: 历史消息重开后委派思考链仍可见

- **GIVEN** 用户关闭 Cherry 后重新打开同一次对话
- **WHEN** 历史消息被加载
- **THEN** 所有 SUBAGENT block 仍然渲染且可点击跳转（持久化落库）

---

### Requirement: 委派收纳区（L2）

系统 SHALL 在 Sessions 侧栏中提供**【委派（Delegated）】**收纳区——与用户常规会话物理隔离。委派条目**由当前主会话消息流中的 SUBAGENT block 直接驱动**（每条 block 携带一个 childSessionId），不依赖 Cherry 会话模型的 parentID 字段（该字段在 Cherry 侧不存在）。子会话只读、纯供审查。

#### Scenario: 侧栏显示委派分组

- **GIVEN** 用户当前处于某个 eureka 主会话，该会话的消息流中包含至少一条 `SUBAGENT` block
- **WHEN** 该 block 含有效的 `childSessionId`
- **THEN** Sessions 侧栏出现**【委派（Delegated）】**分组：
  - 位于"我的对话"分组之下或并列
  - 每个条目对应一条 SUBAGENT block：subagent 图标 + 名称 + ref（如"Homura · S2:步3"）+ 状态（运行中/已完成/异常，来自 block.status）
  - 数据来源为当前 topic 的 messages → blocks（filter type===SUBAGENT），**不经过 Cherry session 列表**
  - **子会话无输入框**——纯阅读审查

#### Scenario: 委派分组跟随当前主会话

- **GIVEN** 用户切换到另一个主会话
- **WHEN** 新主会话的消息流中有自己的 SUBAGENT blocks
- **THEN** 委派分组内容切换为新主会话的 block 列表（自动跟随——因为数据源是 topic messages）
- **WHEN** 新主会话无 SUBAGENT blocks
- **THEN** 委派分组隐藏（不显示空壳）

#### Scenario: 点击进入子会话完整视图

- **GIVEN** 委派分组显示 Homura 子会话条目
- **WHEN** 用户点击该条目
- **THEN** 进入子会话只读视图：
  - 通过 block 的 `childSessionId` 拉取 Homura 内核子 session 的完整消息与工具调用
  - 渲染组件复用现有 [AgentSessionMessages](file:///d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx) 时间线，但**隐藏输入框**
  - 可独立滚动、阅读、审查

#### Scenario: 子会话内容来源为内核真实数据

- **GIVEN** Homura 子 session 在 opencode 核中有独立 session_id（即 block 的 `childSessionId`）
- **WHEN** 用户进入子会话视图
- **THEN** 系统通过 `EurekaAgentService.fetchKernelSessionMessages(childSessionId)` 拉取该子 session 的完整消息与工具调用
- **注意**：`fetchKernelSessionMessages` 使用的 `GET /api/session/:id/message` 端点**不在 U0 六接口契约内**、直连核 RAW_KERNEL——见 §契约影响。S3a U0 契约扩展后应迁移至桥接通路，S2-b 阶段显式登记此依赖，不引入新直连核路径

---

### Requirement: 通用化接口（L3，留接口不实现）

L0 事件中的 `subagent:{name,kind}` 字段 SHALL 支持未来 Geass/GN-004 等任意 subagent 复用同一套 L1+L2 机制。L1 展示时按 `kind` 取图标和配色；L2 委派分组的隔离逻辑对全部 subagent 统一。

#### Scenario: 未来 Geass 委派展示复用

- **GIVEN** S3a 实现 Geass subagent 委派
- **WHEN** Geass 被拉起时注入 `{name:'geass', kind:'authority'}`
- **THEN** L1 渲染 Geass 委派思考链（自带 Geass 图标与配色），L2 委派分组出现 Geass 条目——不新增代码

---

## MODIFIED Requirements

无。S2-b 不修改 S2 现有 B1-B8 治理逻辑——Homura 拉起路径、锚点写入权限、U1 落账、B7 对账均保持不变。S2-b 仅消费 S2 已有产出（子 session 存在、SSE 事件流就绪），在表现层新增展示能力。

---

## REMOVED Requirements

无。

---

## 设计原则（长期持有）

> **侧栏按"是否用户参与"二分（恒定 2 栏：我的对话 / 委派），不按 agent 身份分（会膨胀）。身份差异（Homura/Geass/GN-004）一律降级为栏内图标+后缀。**
>
> 一栏只有一个——【委派（Delegated）】，无论未来出现多少种 subagent，都归入这一栏。不会因为角色类别而线性膨胀。

---

## 下游影响分析

| 下游阶段 | 影响 | 应对 |
|---------|------|------|
| **S3a (Geass)** | Geass 被委派写 `public/` 时，委派思考链 + 委派区自然承载其展示 | S2-b L3 已预留 `subagent.kind='authority'`——Geass 委派时注入对应 kind 即自动渲染 |
| **S3b (GN-004)** | GN-004 被自动拉起做独立审查时，委派区承载其审查过程与结论 | `subagent.kind='review'` 即可——审查过程完整可见，不是"一句话结论" |
| **S4 (协同)** | IDE 展开形态下委派区可进一步升级为独立面板（如 diff 同时可见委派过程） | 当前委派区是侧栏内嵌，S4 可提取为独立面板——不破坏现有结构 |
| **S2 现有** | B1-B8 行为不受影响，Homura 锚点写入逻辑不改变 | S2-b 仅消费 SSE + 子 session 存在性 |

---

## 验收

### A. 人类闭合审查指引（操作序列）

> S2-b 闭合意味着：你在 Cherry 中聊多步任务时，**能亲眼看到主线里出现了委派思考链**（有动画、有文字"委派中"→"已完成"），**点进去能进入委派区看 Homura 完整干了什么**——读了什么上下文、用了什么工具、写了哪个锚点、做了什么判断。整个过程中 Homura 子会话是只读的（没有输入框）、和你的常规会话是隔离收纳的。

| 步骤 | 操作 | 观察点 |
|------|------|--------|
| ① | 在 Cherry 中给 eureka agent 下发 Case 1（3 步任务），观察主线消息流 | 每步完成时，主线消息流中**出现一条委派思考链**：运行时流动"Homura 正在被委派：写入治理锚点 S2:步N"，完成后收起为一行"治理锚点已写入 S2:步N"
| ② | 点击委派思考链末尾的跳转入口 | 侧栏【委派（Delegated）】区域高亮对应的 Homura 子会话条目
| ③ | 点击该子会话条目 | 进入只读视图：展示 Homura 的内部对话——收到的 context、write 工具调用、锚点路径、三段交接判断。**输入框不存在**。可独立滚动阅读
| ④ | 关闭 Cherry → 重新打开 → 回到同一次对话 | 历史消息中的委派思考链仍在；点击仍可跳转进入子会话——**持久化正常**
| ⑤ | （红线）确认委派区子会话无输入框 | 在子会话视图中，底部无任何输入控件——确认为只读

### B. 红线清单

| 红线 | 为什么是红线 | 操作化判据（如何验证） |
|------|------------|---------------------|
| 主线消息流中看不到任何委派标记 | S2-b 核心价值"表现层显式感知"不存在 | 目视：Case 1 运行时主线出现 SUBAGENT block（流动"委派中"） |
| 子会话视图有输入框 | subagent 是 agent-agent 交互，不应有人类输入——输入框意味着设计走偏 | 目视：进入子会话视图后底部无 AgentSessionInputbar |
| 委派区条目与常规会话混在一起 | 隔离收纳是心智引导的核心——混在一起失去"这是系统治理"的认知区分 | 目视：侧栏有独立"委派（Delegated）"分组标题，与"我的对话"视觉分离 |
| 子会话内容不由核真实数据驱动 | "完整可审查"要求内容来自真实内核 session——**不可用前端假数据或纯 L0 摘要替代** | **两步验证**：(1) 打开浏览器 DevTools Network 面板 → 进入子会话视图 → 确认有 `GET /api/session/<childSessionId>/message` 请求发出；(2) 请求返回的响应中包含 Homura 的工具调用记录（如 Write `.anchors/S2_步N.json`）——不是仅含 L0 注入的结构化摘要字段。**若 DevTools 中无此请求，或返回纯摘要，== 红线触发**

---

## 交接状态（2026-08-13 人类闭合审查后填充）

- (1) 工程过程：5 个 Task + 1 个补丁（持久化还原）全部完成并逐项勾选。人类闭合审查执行 spec §验收 A 的 5 步操作序列：主线委派思考链（流动"委派中"→收起"已写入"）、跳转入口→侧栏委派区高亮、子会话只读视图（Homura 内部对话 + Write `.anchors/` 工具调用 + 无输入框）、重启后委派思考链仍在且跳转正常、子会话视图无输入控件。全部通过。
- (2) 交接状态：已闭合
- (3) 最终结果：S2-b「委派显式展示」达成——每次 Homura 委派在主线程以 SUBAGENT block 显式呈现（含折叠收纳一致性、重放与输出流一致），侧栏【委派（Delegated）】收纳区由 topic message blocks 驱动、子会话只读审查由内核真实数据驱动（DevTools 确认 `GET /api/session/<childSessionId>/message` + Write 工具调用）。红线 1-4 均未触发。S2 本体（s2-continuity）人类闭合审查 ①-⑥ 亦全部通过，S2 与 S2-b 同步闭合。

---

## GN-004 审查记录

- **T1（v1 计划审查——2026-08-11）**：**SOFT_BLOCK**（1×HARD F-1 L2 parentID 数据地基悬空 / 2×SOFT F-2 parentSessionId 不可得 + F-3 契约边界漂移 / 4×OBSERVATION）。人类裁决：采纳审查修正。修正项：(1) L2 改为 SUBAGENT block childSessionId 直驱（绕过 Cherry 无 parentID 问题）；(2) parentSessionId 标注为可选（治理消费者不持主会话上下文）；(3) Task 4 确认 fetchKernelSessionMessages 已存在 → 改为复用 + 登记契约依赖；(4) 红线 4 补 DevTools 操作化判据。v2 修正完成，待重审。
- **T2（关键检查点审查）**：运行时验证中无新的 HARD/SOFT 阻断。修复项集中于运行时行为——(1) 重放顺序与实时流不一致（SUBAGENT 分层堆底）→ `AgentMessageDataSource.fetchMessages` 按 createdAt 排序插入 + `kernelMessagesToPersisted` orderedParts 保序重建，重放与输出流一致；(2) 折叠判定通过但视觉未折叠 → `groupCompletedExecutionBlocks` 整段折叠（含中间文本与 SUBAGENT），且折叠结束点向后延伸收纳最后一个执行块后紧邻的 SUBAGENT，折叠外仅剩最终汇总文本；(3) 折叠组内 SUBAGENT 被吞 → `ToolBlockGroup` 新增 SUBAGENT 渲染分支。三处修复经重启验证全部生效。
- **T3（交付前审查）**：人类闭合审查 5 步 + 红线 4 项全部通过，S2-b 闭合。遗留登记：question 工具（EC-7）渲染层无 U3 通道实现——属 S3a C2 范畴，非 S2-b 阻塞项，转 S3a 承接。

---

## f8 支线修订（2026-09-14）

> 来源：支线任务 [f8-delegation-presentation](file:///d:/eureka_agent/.trae/specs/f8-delegation-presentation/spec.md)（未来前提 = **多委派 / 并行 / 深度嵌套并行**）。
> 触发：T17 场① 活测暴露「委派可见性」问题（详见 `20260914_模块0_治理子会话不显现排查.md`）。
> **本节的目的是消除原文两义、并显式登记"哪些既有实现被取代"，不是静默改写已闭合的实现。**

1. **A-①「完成后收起为一行」的歧义明确化**
   - 原句：验收 A-① step ① ：「每步完成时，主线消息流中**出现**一条委派思考链…**完成后收起为一行**」。
   - **取义（f8 裁定）**：「收起为一行」= **委派链/委派组自身收成一行摘要（保留可展开、可下钻）**；**不是**"被并进执行折叠组"。
   - 依据：人类裁定「务实对齐现状，不咬文」+ f8 spec §五规则 1 注。

2. **既有实现被规则 1 取代（显式登记，非丢失）**
   - GN-004 T2 记录的「`groupCompletedExecutionBlocks` **整段折叠（含中间文本与 SUBAGENT），折叠结束点向后延伸收纳紧邻 SUBAGENT**」——**被取代**。取代理由：该实现是**块顺序启发式**，在未来**并行 / 深度嵌套**下不可靠（已实测漏"中间位置"顺序）。
   - GN-004 T2 记录的「`ToolBlockGroup` 新增 SUBAGENT 渲染分支」——**被取代**（委派不再进入执行折叠组，该分支现为**生产不可达**）。**人类裁定（2026-09-14）= 删除 + 退休用例**，**已执行**：分支与其 `import` 已删，依赖它的既有"机制锚"用例已退休（按 Guardrail ⑥ 论证为必然连带，GN-004 独立双向核验通过）。
   - 取代后的规则：**折叠只按块类型收纳执行细节；委派永不进执行折叠组，委派由"委派组"按归属承载**（f8 spec §五规则 1-3）。
   - 交接状态（三值）：**已闭合**（修订留痕完成）；原实现的两项**功能意图**（委派在主线程可感知 + 可下钻）由 f8 的"委派组"承接。
