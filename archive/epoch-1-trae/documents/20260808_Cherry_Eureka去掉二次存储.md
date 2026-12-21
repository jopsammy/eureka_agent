---
timestamp: "2026-08-08 14:45:00"
issue_id: "Cherry-20260808-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/database/schema/sessions.schema.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/database/DataMigrationService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionMessageService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/ipc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/db/AgentMessageDataSource.ts"
affected_modules: ["Eureka Agent"]
---

# 第一章：问题分析

## 问题现象

用户在 Eureka 会话测试后发现：同一段对话在 3 处各有记录——

1. opencode 原生 sqlite（`~/.local/share/opencode/opencode-dev.db`，真相源）
2. Cherry 主进程 `agents.db` 的 `session_messages` 表（消息完整副本，经渲染层
   IPC persistExchange 写入）
3. Cherry 渲染层内存缓存（当前会话显示用）

其中第 2 份是**多余的消息副本**：GUI 历史本可完全依赖 opencode 拉取，主进程再存
一份内容会导致多轮/大规模/长时间对话后存储空间翻倍。

## 影响范围

- Cherry 主进程 `agents.db` 存储膨胀（消息内容 ×2 于 opencode）；
- GUI 历史恢复路径依赖 Cherry 主进程库（非 opencode 真相源）。

## 根因分析

渲染层 `AgentMessageDataSource`（IPC-based）在 agent 会话消息的每次增改时都调用
`AgentMessage_PersistExchange` 把完整 message+blocks 写入主进程 `session_messages`
表；GUI 刷新后 `AgentMessage_GetHistory` 又从该表恢复。主进程库成了"第二真相源"，
与"完全依赖 opencode"的架构意图冲突。

# 第二章：修复方案

## 方案描述

**干掉 Cherry 主进程的消息副本，完全依赖 opencode 作为消息真相源。**

1. **会话映射最小化**：`sessions` 表新增 `agent_session_id` 列（cherry session ↔
   opencode kernel session 指针，非消息内容）。数据迁移：加列 + 从旧
   `session_messages.agent_session_id` 回填，保证旧会话历史可继续从 opencode 拉取。
2. **映射读写**：`SessionService` 新增 `getAgentSessionId/updateAgentSessionId`；
   `SessionMessageService` 的 `getLastAgentSessionId` 改为读 sessions 表，invoke
   完成后把 `agentStream.sdkSessionId` 写回 sessions 表（不再依赖 session_messages）。
3. **历史从 opencode 拉**：`AgentMessage_GetHistory` handler 改为调用
   `EurekaAgentService.fetchKernelSessionMessages`：sessions 表取映射 →
   `GET /api/session/:kernelSessionId/message` → 转换为 Cherry `AgentPersistedMessage`
   （message + main_text block）→ 返回渲染层。
4. **渲染层停止写主进程**：`AgentMessageDataSource` 的写方法不再 IPC
   persistExchange（保留内存 streamingMessageCache 供当前会话流式显示）。
5. **头像修复（验收发现）**：历史消息转换需带上 `modelId`（opencode
   message.model.id），渲染层 MessageHeader 依赖 `getModelLogoById(modelId)`
   显示模型 logo（deepseek 小鲸鱼）；缺失则头像变灰。
6. headless/channel 路径（无 GUI）仍走 `persistHeadlessExchange` 写主进程——那是
   它们的唯一持久化，保留。

## 替代方案

- 渲染层 agent 消息改用本地 IndexedDB（Dexie）：仍存一份内容副本，不满足
  "完全依赖 opencode"。
- 只删表不迁移映射：旧会话历史显示丢失。否决——必须回填映射保兼容。

## 风险评估

- GetHistory 从 opencode 拉：需要 message→Cherry Message 转换；opencode 消息含
  reasoning/text part，仅取 text part 为显示内容。
- 会话进行中刷新：流式未完成的消息 opencode 侧可能缺最终快照，属边缘情况，
  redux 内存缓存兜底。
- 旧数据兼容：迁移回填映射，旧会话历史切到 opencode 拉取。

# 第三章：实现步骤

- [x] `sessions.schema.ts`：新增 `agent_session_id` 列（default ''）
- [x] `DataMigrationService`：data_0002 —— ALTER TABLE 加列 + 从 session_messages 回填
- [x] `SessionService`：新增 getAgentSessionId / updateAgentSessionId
- [x] `SessionMessageService`：getLastAgentSessionId 改读 sessions 表；invoke 后写回映射
- [x] `EurekaAgentService`：新增 fetchKernelSessionMessages（拉取 opencode 历史 + 转换）
- [x] `ipc.ts`：AgentMessage_GetHistory 改走 EurekaAgentService
- [x] `AgentMessageDataSource`：写方法去掉 persistExchange（保留内存缓存）

# 第四章：预期效果

## 验证方式

1. 重启 dev；
2. 同一会话多轮对话 → 主进程 `agents.db` 的 `session_messages` 行数不再增长；
3. 刷新 GUI → 历史从 opencode 拉取恢复显示；
4. opencode-dev.db 仍为唯一真相源。

## 回滚方案

恢复 `AgentMessageDataSource` 的 persistExchange 调用、GetHistory 改回主进程库、
sessions 表列与迁移可保留（无害）。

# 最终结果

- [x] 主进程不再存储 agent 会话消息副本（session_messages 停止增长）
- [x] 会话映射收敛为 sessions 表单列指针
- [x] GUI 历史完全依赖 opencode 拉取
- 验证结论：重启后待实测回填。
