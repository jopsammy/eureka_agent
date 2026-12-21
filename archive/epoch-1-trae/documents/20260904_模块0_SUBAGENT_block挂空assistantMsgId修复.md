timestamp: "2026-09-05 00:00:00"
issue_id: "模块0-20260905-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/Sessions.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/database/schema/sessions.schema.ts"
affected_modules: ["模块0"]

# F5 委派区不显示——数据源选错（委派区应从 sessions 表读子会话，而非消息流 SUBAGENT block）

## 一、与 S4.5 的关系（对齐现状）

本缺陷是 **T16（S4.5 最后执行段：S3b 残余 ④-c/④-d 探针）活测连带暴露的呈现层缺陷**，编号 F5。F 系列（F1-F6）的共同性质：它们都是 **T6/T7/T8「UI 可见可交互」闭合声明在真实 dev 链路下的反证**——在探针活测前，这些声明建立在「机械化测试 + 模拟链路」之上，未经过真实 dev 链路的活体验证。

F 系列全貌与状态：

| 编号 | 缺陷 | 状态 |
|------|------|------|
| F1 | U6 请示卡跨会话驻留（U6QuestionCardList 无会话过滤） | 已修复（待活体） |
| F2 | kernel 侧回合 GUI 不可见（exchangeDoneRef 守卫丢弃无 user-message 先行的回合） | 已修复（待活体） |
| F3 | 治理子会话 GUI 零具现（relay handleSubagentStart 缺 emitChunk raw） | 已修复（待活体） |
| F4 | U6 决策回传 markDecided 断链（大框不消失） | 待修复 |
| **F5** | **委派区不显示（数据源选错，见下）** | **待修复（本文档）** |
| F6 | IDE 面板零入口（缺临时切换按钮） | 待修复 |

F5 与 F3 的关系：F3 解决的是「子会话在消息流里可见」的**上半段**（relay 补发 raw subagent-start 帧 + 渲染层复位白名单）。F5 解决的是「委派区（左下角 DelegatedSection）里能看到并点进子会话」的**下半段**——即使 F3 的 raw 帧到达渲染层，委派区当前仍不读 sessions 表，而是读消息流里的 SUBAGENT block，数据源选错导致委派区空白。

## 二、问题现象

治理 subagent（Homura/Geass/GN-004）被拉起后，左下角"委派区"（Sessions.tsx DelegatedSection）不显示任何条目。用户批准请示卡后，subagent 实际已在后台执行，但 GUI 上既无委派块、也无可点击进入子会话只读视图的入口——用户感知为"批准后全停"。

## 三、根因分析

**根因**：委派区数据源选错。委派区从「消息流里的 SUBAGENT block」提取条目，而 subagent 是**独立会话**，已在 sessions 表通过 `registerChildSession` 登记（`parent_session_id` 指向父会话）。正确数据源应是 sessions 表的 `parent_session_id` 子会话。

**证据链（file:line）**：

1. **sessions 表已具备子会话锚点**：
   - [sessions.schema.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/database/schema/sessions.schema.ts) L33：`parent_session_id: text('parent_session_id')`——子会话指向父主会话的 Cherry session id
   - [SessionService.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts) L412-477：`registerChildSession` 把治理子会话写入 sessions 表，`parent_session_id = parentSessionId`，`configuration = { kind: 'governance-child', governanceType }`

2. **委派区数据源错在 useDelegatedSubagentBlocks**：
   - [useDelegatedSubagentBlocks.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts) L26-37：从 `selectMessagesForTopic(state, topicId)` 遍历 messages 的 `blocks` 数组，filter `type === SUBAGENT`——**不读 sessions 表，不读 registerChildSession 登记的子会话**
   - [Sessions.tsx](file:///d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/Sessions.tsx) L161、L260-270：`delegatedBlocks = useDelegatedSubagentBlocks(agentId)`，`delegatedBlocks.length > 0` 才渲染委派区

3. **消息流 SUBAGENT block 依赖完整流式链路，且携带信息不足**：
   - SUBAGENT block 由 subagentCallbacks 在 raw subagent-start 到达时创建，依赖 `assistantMsgId`（当前 turn 的 assistant 消息 id）
   - 委派区需要的「子会话真实存在」信息，sessions 表已权威登记；而消息流 block 只是「委派动作」的可视化快照，二者职责不同

4. **架构结论（人类反复纠正后的对齐）**：subagent 本质是**独立会话**，geass/gn004/homura 本质是**特殊的 subagent**。委派区应当列「当前主会话委派出去的所有子会话」，权威数据源 = sessions 表 `parent_session_id`，而非消息流里的 SUBAGENT block。

## 四、修复方案

**方案 A（采纳）**：委派区数据源改为 sessions 表子会话。

- SessionService 新增 `listChildSessions(parentSessionId)`：按 `parent_session_id = parentSessionId` 查询子会话
- 委派区渲染改走「sessions 表子会话」数据源，点击进入子会话只读视图仍复用现有 NAVIGATE_SUBAGENT 事件 + childSessionId 定位

**理由**：
- 与「subagent 是独立会话」架构对齐，权威数据源是 sessions 表而非消息流合成块
- 不依赖 SUBAGENT block 是否成功挂到 assistant 消息（规避 F3 只修上半段的脆弱性）
- 委派区本质是「子会话列表」，sessions 表正是子会话的登记处

**替代方案 B（否决）**：继续修消息流 SUBAGENT block 的 assistantMsgId 挂空（在原 F3 基础上补强制开流）。否决理由：仍是"在错误数据源上打补丁"，与 subagent 独立会话的架构认知冲突，且无法解释"为何委派区要依赖消息流块而非会话表"。

## 五、风险评估

- **风险**：委派区展示信息从 SUBAGENT block（含 name/ref/status）切换到 sessions 表子会话（name/governanceType），可能丢 ref/status 等运行时状态
- **缓解**：sessions 表子会话提供「存在性 + 名称 + 治理类型」，足以支撑"可点进子会话只读视图"的核心诉求；ref/status 属增强信息，可后续由 SUBAGENT block 补齐，不阻断本轮修复

# 实现步骤

1. SessionService 新增 `listChildSessions(parentSessionId)`（查询 parent_session_id，返回子会话列表）
2. 委派区数据源切换到 sessions 表子会话（新增/改造 hook，或复用 listGateSessions 的含子会话查询）
3. Sessions.tsx 委派区渲染子会话条目，点击复用 NAVIGATE_SUBAGENT
4. 红绿测试 + 回归

# 预期效果

## 验证方式

- 先红：委派区在子会话登记进 sessions 表后仍不显示（数据源未接 sessions 表）
- 转绿：sessions 表有 parent_session_id 子会话时，委派区显示可点击条目
- 活体验证：④-d 探针重跑，批准后委派区显示 Homura 条目，可点进子会话只读视图

## 回滚方案

- 委派区数据源改动独立可回退；回退后回到"从消息流 SUBAGENT block 提取"原状

# 结果

- **修复完成时间**：2026-09-05
- **实际修改**（F5 委派区数据源改 sessions 表，方案 A 落地）：
  1. `SessionService.listChildSessions(parentSessionId)`：按 `parent_session_id = parentSessionId` 查询子会话，映射 `{ id, name, agent_session_id, parent_session_id, governance_type }`，`governance_type` 取值 `configuration.governanceType` 回退 `name`。
  2. HTTP 层：`handlers/sessions.ts` 新增 `listChildSessions` handler；`routes/agents/index.ts` 挂 `GET /agents/:agentId/sessions/:sessionId/children`（置于 `/:sessionId` 之前，防路由遮蔽）。
  3. 渲染端类型：`types/agent.ts` 新增 `ChildSessionEntitySchema`（zod）+ `ListChildSessionsResponseSchema`。
  4. `api/agent.ts`：`listChildSessions(agentId, parentSessionId)` 客户端方法（safeParse 消费方契约）。
  5. 新增 `hooks/agents/useChildSessions.ts`：按 `parentSessionId` 拉子会话，agentId/parentSessionId 变化自动 reload。
  6. `Sessions.tsx` 委派区数据源从 `useDelegatedSubagentBlocks`（消息流 SUBAGENT block）切换为 `useChildSessions`（sessions 表 parent_session_id）；`DelegatedSessionItem` 改为子会话条目（盾牌图标 + 名称），点击发 `NAVIGATE_SUBAGENT` 事件（`childSessionId=child.id`，`ref=child.name`）。
  7. 测试工厂 `tests/factories/agentEntities.ts` 新增 `buildChildSessionEntity`（zod parse 锁消费方契约）。
- **测试结果**：
  - `SessionService.test.ts`：13 passed（新增 `listChildSessions` 2 例——parent_session_id 过滤 + configuration 缺失回退 name）。
  - `Sessions.test.tsx`（renderer-browser Browser Mode）：全过，新增 F5 用例（sessions 表有子会话时委派区显示条目 + 点击发出 NAVIGATE_SUBAGENT）。
  - 全量 main 88 文件 1136 passed + 8 skipped，1 error 为 T-13 既有挂账（ReadableStream locked unhandled rejection，与本修复无关）。
- **经验教训**：
  - 委派区本质是「子会话列表」，权威数据源是 sessions 表 `parent_session_id`，而非消息流合成块——坚持在正确数据源上实现，避免继续在错误数据源（SUBAGENT block 的 assistantMsgId）上打补丁。
  - 消息流 SUBAGENT block（F3 修复后的 raw 帧产生）与委派区子会话列表是**互补的两条数据源**，AgentChat 的 runningDelegated 状态条 / 委派块自愈收口仍依赖前者，二者不互斥。
  - 待活体验证（④-d 探针重跑时观察委派区显示 Homura 条目）+ T6-T8 声明 GN-004 补审。
