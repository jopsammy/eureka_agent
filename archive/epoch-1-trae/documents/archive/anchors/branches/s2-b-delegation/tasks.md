# S2-b 任务清单

> **对应 spec**：[spec.md](spec.md)
> **总调度策略**：5 个 Task 分 4 个批次。Batch 1（Task 1 + Task 4）L0 Python 注入 + 内核子 session API 可并行；Batch 2（Task 2）TS 事件映射串行；Batch 3（Task 3）L1 前端；Batch 4（Task 5）L2 前端收尾。
>
> **并行原则**：Task 1 与 Task 4 互不依赖——前者是 Python 桥接注入事件，后者是 TS 侧读内核子 session API。

---

## Subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| Task-1 (L0 Python) | [P]-1 | general_purpose_task | u0_governance_consumer.py 注入 subagent-start/subagent-finish 到主线会话总线 | — | `.trae/documents/` | S2 现有 Homura 拉起路径 | ✅ 已完成 |
| Task-2 (L0-L1 TS) | — | general_purpose_task | EurekaAgentService.ts 映射 subagent 事件 + newMessage.ts SUBAGENT block 类型定义 + 持久化 | — | `.trae/documents/` | Task 1 | ✅ 已完成 |
| Task-3 (L1 前端) | — | general_purpose_task | 委派思考链组件（复刻 ThinkingEffect 内联呈现） | — | `.trae/documents/` | Task 2 | ✅ 已完成 |
| Task-4 (L2 内核) | [P]-1 | general_purpose_task | 子 session 消息读取链路（TS 侧调内核 API 拉 Homura 完整对话） | — | `.trae/documents/` | 无硬依赖 | ✅ 已完成 |
| Task-5 (L2 前端) | — | general_purpose_task | Sessions 侧栏【委派】分组 + 子会话只读视图（无输入框） | — | `.trae/documents/` | Task 3 + Task 4 | ✅ 已完成 |
| 补丁（持久化还原） | — | general_purpose_task | SUBAGENT block 落库 Dexie + AgentMessageDataSource.fetchMessages 还原合并（修复重开 gap） | — | `.trae/documents/` | Task 2 | ✅ 已完成 |

---

## 任务

### Task 1: L0 数据地基——Python 桥接注入 subagent 事件 [P]

> **subagent_type**：`general_purpose_task`（Python 实现，修改现有治理模块。注：标 [P] 但与 Task 4 无资源竞争——Python 与 TS 在不同进程，用 general_purpose_task 而非 parallel-sub-agent 因其需完整工具栈做跨语言集成）
> **[P] 并行组**：[P]-1，与 Task 4（L2 内核子 session API）并行。两者无硬依赖——不同语言、不同文件。
> **依赖**：无（修改 S2 已有代码，不新增模块）

**目标**：在 `_spawn_homura` / `request_checkpoint_anchor` 路径上，向当前主会话的 SSE 总线注入 `subagent-start` 和 `subagent-finish` 事件，使前端可感知委派动作。

**关键约束**：治理消费者经**全局 SSE 事件流**消费事件（`_stream_events` 一条 `/api/event` 对所有会话共享），不持有"当前主会话 id"上下文。因此 `parentSessionId` 字段在 S2-b 阶段**可以为空**——主会话关联由 SUBAGENT block 与当前 topic 的绑定关系自然确定（block 属于哪个 topic 即属于哪个主会话），不需治理消费者传入。

**精确文件路径**：
- 治理消费者：`d:\eureka_agent\modules\模块0_核适配层\u0_governance_consumer.py`
- 桥接主控：`d:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py`（如需新路由）

**实现指引**：

- [x] 1.1 在 `_STATE` 中新增 `bus_publish_fn` 回调槽位——治理消费者通过此回调向外发布 subagent 事件。回调签名：`async def publish(session_id: str, event: dict) -> None`。`session_id` 参数留作将来全链路子 agent 调度时传主会话 id（S3b），S2-b 阶段可传空字符串
- [x] 1.2 在 `_spawn_homura` 拉起 Homura 成功后、返回前，调用 `bus_publish_fn` 注入 `subagent-start` 事件：
  - 结构：`{ type: 'subagent-start', subagent: {name:'homura',kind:'governance'}, ref, childSessionId, parentSessionId: null, task }`
  - `childSessionId` = `handle.session_id`（`_spawn_homura` 内可得）
  - `parentSessionId` 当前为 `null`——治理消费者不持有主会话上下文，见关键约束
- [x] 1.3 在 `request_checkpoint_anchor`（或 Homura 完成回调路径）中，Homura 写锚点完成后，调用 `bus_publish_fn` 注入 `subagent-finish` 事件：
  - 结构：`{ type: 'subagent-finish', ref, anchorPath, status, decision }`
- [x] 1.4 在 `u0_http_bridge.py` 中，初始化治理消费者时将 `bus_publish_fn` 绑定为：将事件序列化为 JSON → 经 SSE raw chunk 方式注入到 chunky 流（桥接已有 SSE 通道 `_stream_events` 对 `emitChunk` 的桥接，事件作为 `TextStreamPart` raw 类型附加到流中）
- [x] 1.5 写单元测试：模拟 `_spawn_homura` → 验证 `subagent-start` 事件被发布且 `childSessionId` 非空；模拟 `request_checkpoint_anchor` → 验证 `subagent-finish` 事件被发布

**验证**：触发 Homura 拉起后，桥接日志可见 `subagent-start` 事件被发布（`childSessionId` 有效）；Homura 完成后，`subagent-finish` 事件被发布

---

### Task 2: L0-L1 桥接——TS 侧映射 subagent 事件 + SUBAGENT block 类型

> **subagent_type**：`general_purpose_task`（TS 实现，需同时了解 Cherry 主进程和渲染层类型系统）
> **依赖**：Task 1（L0 Python 注入事件——TS 侧需要知道事件格式）

**目标**：在 Cherry 主进程接收 Python 桥接发射的 subagent 事件 → 映射为 `TextStreamPart` raw chunk → 渲染层创建 `SUBAGENT` block → 持久化落库。

**精确文件路径**：
- 主进程事件处理：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts`
- 渲染层类型：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\types\newMessage.ts`
- 渲染层 stream callback：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\`

**实现指引**：

- [x] 2.1 在 `newMessage.ts` 中新增 `MessageBlockType.SUBAGENT = 'subagent'` 枚举值
- [x] 2.2 定义 `SubagentMessageBlock` 接口——继承 `BaseMessageBlock`，包含 `subagent: {name, kind}`、`ref`、`childSessionId`、`parentSessionId`、`task`、`anchorPath?`、`status?`、`decision?`
- [x] 2.3 在 `EurekaAgentService.ts`（或流适配层）中，识别 Python 桥接发射的 `subagent-start` / `subagent-finish` raw 事件，转换为 `TextStreamPart` raw chunk 经 bus 发射到渲染层
- [x] 2.4 在渲染层 stream callback 中，新增 `subagent-start` → 创建 `SUBAGENT` block（状态=writing）；`subagent-finish` → 更新对应 block 的 anchorPath/status/decision（状态=done）
- [x] 2.5 block 持久化——确保 SUBAGENT block 在 topic message 保存时随其他 block 一起落库，重开会话时可恢复（含补丁：subagentCallbacks bulkPut Dexie + AgentMessageDataSource.fetchMessages 还原合并）

**验证**：主线 SSE 收到 subagent 事件后，Redux store 中对应 message 的 blocks 数组包含 `SUBAGENT` 类型 block；重开会话后 block 仍存在

---

### Task 3: L1 前端——委派思考链组件

> **subagent_type**：`general_purpose_task`（React/TSX 前端实现）
> **依赖**：Task 2（SUBAGENT block 类型 + Redux 落库就位——组件需要消费 block 数据）

**目标**：实现委派思考链组件——复刻 [ThinkingEffect.tsx](file:///d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/ThinkingEffect.tsx) 的内联呈现语言，运行时显示流动动画"委派中"，完成后收起并带跳转入口。

**精确文件路径**：
- 组件：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\home\Messages\Blocks\SubagentBlock.tsx`（新建）
- 集成点：ToolBlockGroup.tsx 或 Message.tsx 中 SUBAGENT block 的渲染分支
- 参考：`ThinkingEffect.tsx`（呈现语言参考）

**实现指引**：

- [x] 3.1 创建 `SubagentBlock` 组件——接收 `SubagentMessageBlock` props
- [x] 3.2 运行时状态（status===writing 或 block 未闭合）：
  - 渲染内联思考链，含流动动画（参考 ThinkingEffect 的 `TextShimmer`）
  - 文本："{name} 正在被委派：{task}"（如"Homura 正在被委派：写入治理锚点 S2:步3"）
  - 可折叠展开查看 task 详情和 childSessionId
- [x] 3.3 完成状态（status===done 或收到 subagent-finish）：
  - 收起为一行静态文本
  - 文本："治理锚点已写入 S2:步3"
  - 末尾渲染跳转入口按钮/链接——点击触发侧栏委派区定位事件
- [x] 3.4 异常状态（status===failed 或超时）：显示"委派异常" + 错误摘要
- [x] 3.5 在 `ToolBlockGroup.tsx` 或 block 渲染分发处集成 `SubagentBlock`——当 `block.type === MessageBlockType.SUBAGENT` 时渲染此组件
- [x] 3.6 视觉约束：委派思考链与普通工具块有视觉区分（治理色 / 不同

**验证**：Case 1 运行时，主线消息流中出现"委派中"流动动画 → Homura 完成后收起为"治理锚点已写入" + 跳转按钮可见

---

### Task 4: L2 内核——子 session 消息读取链路 [P]

> **subagent_type**：`general_purpose_task`（TS 实现，复用现有内核 API + 评估契约边界。注：标 [P] 但与 Task 1 无资源竞争——与 Python 桥接无关，独立 TS 侧任务）
> **[P] 并行组**：[P]-1，与 Task 1（L0 Python 注入）并行。两者无硬依赖。
> **依赖**：无硬依赖——`EurekaAgentService.fetchKernelSessionMessages` 已实现（[L1122-1196](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts#L1122-L1196)），`GET /api/session/:id/message` 端点可用。本 Task 的核心工作是**契约边界评估 + IPC 封装 + 数据适配**。

**目标**：打通"从前端子会话视图读 Homura 子 session 完整消息与工具调用"的链路——使委派区子会话视图渲染的是真实核内对话。

**关键约束**：`fetchKernelSessionMessages` 使用 `RAW_KERNEL_BASE_URL`（直连核，非经桥接），因 message 端点**不在 U0 六接口契约内**（见 [current-note.md](file:///d:/eureka_agent/current-note.md) §未闭合 #1）。S2-b 复用已有实现，不引入新直连核路径；待 S3a U0 契约扩展后迁移至桥接通路。**本 Task 必须在 spec Impact 登记的契约依赖范围内实施，不得自行扩展。**

**精确文件路径**：
- 主进程现有实现：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts`（`fetchKernelSessionMessages` L1122-1196 + `kernelMessagesToPersisted` L1205）
- 渲染层 API 声明：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\api\`

**实现指引**：

- [x] 4.1 在现有 `fetchKernelSessionMessages` 基础上封装 IPC handler——主进程注册 `agentSessionStream:getSubagentSession(sessionId)` handler，内部复用 `fetchKernelSessionMessages(sessionId)` + `kernelMessagesToPersisted` 转换。**不修改底层直连核路径**（该路径的迁移归 S3a U0 契约扩展）
- [x] 4.2 渲染层暴露 `window.api.agentSessionStream.getSubagentSession(sessionId)` → 返回 Cherry Message 模型数组。适配层薄封装（~30 行），按需拉取、不预缓存
- [x] 4.3 边界处理：
  - 子 session 尚在运行中（pending）→ 返回已有消息（可空数组），前端展示"委派中" loading 状态
  - 无对应 session → 返回空数组（不抛异常）
  - 内核不可达 → 错误 message 渲染到子会话视图，不阻塞主线

**验证**：给定一个已知的 Homura 子 session_id（如 `.anchors/S2_步1.json` 对应那次调用），IPC 调用返回该 session 的消息数组（含 Homura 的 Write 工具调用记录）；无对应 session 时返回空数组（不抛异常）

---

### Task 5: L2 前端——委派收纳区 + 子会话只读视图

> **subagent_type**：`general_purpose_task`（React/TSX 前端实现，需改动 Sessions 侧栏和 AgentSessionMessages）
> **依赖**：Task 3（L1 委派思考链——跳转入口需要定位到侧栏）+ Task 4（L2 内核 API——子会话视图需要数据）

**目标**：在 Sessions 侧栏新增【委派（Delegated）】分组 + 实现子会话只读视图（复用 AgentSessionMessages 时间线，隐藏输入框）。

**数据地基（GN-004 F-1 修正）**：委派分组**不依赖 Cherry session 列表的 parentID**（该字段在 Cherry 侧不存在）。改为由**当前 topic 的 message blocks 直接驱动**——遍历 topic messages → filter blocks where `type === MessageBlockType.SUBAGENT` → 按 `ref` 去重 → 渲染委派条目列表。每条目承载一个 `childSessionId`，点击时调 Task 4 的 IPC 拉取子 session 消息。委派条目与主会话的关联由"block 属于哪个 topic"自然确定——不需额外 parentID。

**精确文件路径**：
- Sessions 侧栏：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\Sessions.tsx`
- AgentChat 面板：`d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentChat.tsx`
- 子会话消息渲染：复用 `AgentSessionMessages.tsx`（新增只读模式 prop）
- 输入框隐藏：`AgentSessionInputbar.tsx`（按只读模式隐藏）

**实现指引**：

- [x] 5.1 在 `Sessions.tsx` 中新增【委派（Delegated）】分组——位于"我的对话"分组之下，用视觉分隔线/标题区分。分组数据源：`useTopicMessages(sessionTopicId)` → filter blocks → `block.type === MessageBlockType.SUBAGENT` → map 为条目列表（按 `ref` 去重，保留最新的 block 数据）
- [x] 5.2 委派分组条目渲染：每行显示 subagent 图标（按 `block.subagent.kind` 取色）+ 名称 + ref（如"Homura · S2:步3"）+ 状态圆点（绿=done、蓝=writing、红=failed，来自 `block.status`）。点击条目 → 以 block 的 `childSessionId` 进入子会话只读视图
- [x] 5.3 在 `AgentSessionMessages` 中新增 `readOnly?: boolean` prop——当 `readOnly=true` 时，隐藏 `AgentSessionInputbar`（不渲染输入框）
- [x] 5.4 子会话消息拉取——进入子会话视图时，通过 IPC `getSubagentSession(childSessionId)` 拉取消息，渲染到 `AgentSessionMessages` 时间线（`readOnly=true`）。拉取中显示 loading，拉取失败显示错误信息
- [x] 5.5 跳转联动——实现 L1 委派思考链"跳转入口"的点击行为：通过 `ref` 定位委派分组对应条目 → 触发侧栏展开（若未展开）→ 自动进入子会话视图
- [x] 5.6 空状态：当前 topic 无 SUBAGENT blocks 时，委派分组不渲染（隐藏整个分组，而不是显示空壳）

**验证**：Case 1 完成后，侧栏委派分组显示 3 个 Homura 条目（S2:步1/2/3，来自 3 条 SUBAGENT blocks）；点击任一进入只读视图，通过 IPC 拉取到内核子 session 消息（含 Write `.anchors/S2_步N.json` 工具调用）、输入框不可见；主线委派思考链的跳转入口可定位到侧栏对应条目

---

## 任务依赖链

```
                  ┌─ Task 1 (L0 Python 注入) [P]-1 ─┐
                  │                                    ├─ Task 2 (L0-L1 TS 映射)
                  └─ Task 4 (L2 内核 API) [P]-1 ──────┘       │
                                                               ├─ Task 3 (L1 委派思考链)
                                                               │       │
                                                               │  Task 5 (L2 委派收纳区)
                                                               │       │
                                                               └───────┘
```

- Task 1 与 Task 4 可**并行**（[P]-1 组）——互不依赖
- Task 2 依赖 Task 1（需要事件格式）
- Task 3 依赖 Task 2（需要 block 类型 + Redux 数据）
- Task 5 依赖 Task 3（跳转联动）+ Task 4（子 session 数据）

---

## 总估计与回退策略

- **如果 L2 侧栏改动过大**：先只做 L1 委派思考链（主线可见 + 可点展开到独立面板），委派收纳区推迟为 L2 增强——不阻塞 S2-b 闭合的最核心价值"主线显式感知"
- **全部回退点**：S2 现有 Homura 拉起路径——S2-b 失败不影响治理链运行时
- **契约风险**：Task 4 复用已有 `fetchKernelSessionMessages`（直连核 RAW_KERNEL），S3a U0 契约扩展后需迁移该路径至桥接——S2-b 不阻塞迁移

---

## 下游任务衔接

| 下游任务 | 本 tasks 提供的对接点 |
|---------|-------------------|
| S3a Geass 委派展示 | Task 1 L0 注入事件中 `subagent.kind` 已通用——Geass 走同一通道 |
| S3b GN-004 委派展示 | 同上——GN-004 走同一通道，审查过程在委派区完整可见 |
| S4 治理面板升级 | Task 5 委派分组可提取为独立面板——结构兼容 |
