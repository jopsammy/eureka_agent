---
timestamp: "2026-08-08 10:30:00"
issue_id: "Cherry-20260808-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/baseCallbacks.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts"
affected_modules: ["Eureka Agent"]
---

# 第一章：问题分析

## 问题现象

用户在 Eureka Agent 会话中提问"你是谁"（及之前的"测试"），出现以下异常：

1. 报错弹窗/错误块：`AbortError: Request was aborted`，堆栈指向
   `AiSdkToChunkAdapter.convertAndEmitChunk (…:404:28)`，即流消费端收到 `abort`
   stream part 后发射 `ChunkType.ERROR`。
2. 之前会话出现过"两条回复"（双渲染）与"疯狂调用工具"。

## 影响范围

- Eureka Agent 会话（agents 页面）消息流；
- 普通聊天路径共用同一 chunk 适配器与 baseCallbacks，属于共享影响面。

## 根因分析

1. **「半天没回复」根因（共两层，本轮补齐第二层）**：
   - 层①（上一轮已修）：SSE 完成判定失效——`subscribeAndProcessEvents` 等待
     `session.status(idle)`，但本仓库 opencode 核（V2 事件模型）不再发送，已改为
     `isTurnComplete()`（step.ended finish≠'tool-calls' / step.failed）。
   - 层②（本轮新定位）：渲染层 chunk 管线崩溃——桥接 TYPE_MAPPERS 未映射
     `session.next.text.started` / `session.next.reasoning.started`，导致 renderer
     收到 text-delta/reasoning-delta 时**没有先创建文本/思考块**：
     `textCallbacks.onTextChunk → smartBlockUpdate(null) → updateSingleBlock(null)
     → Dexie updateBlock(null)` 抛 `Cannot convert undefined or null to object`，
     消息无任何内容渲染（"收不到回复"）。
   - 层③：桥接只在 step.ended 时发 `finish-step`，从不发整体 `finish` part，
     渲染层 `'finish'` case 的 BLOCK_COMPLETE/LLM_RESPONSE_COMPLETE 永不触发，
     消息无法完成。已在回合终态补发 `{type:'finish', finishReason}`。
   - 层④（本轮）：文本增量覆盖——agent 路径构造 adapter 时硬编码
     `accumulate=false`，每个 text-delta 单独覆盖块内容，最终只剩最后一个字符
     （暗号 "EUREKA-4096" 只显示 "6"）。正常聊天路径为
     `accumulate = model.supported_text_delta !== false`（默认 true）。
     已改为 `accumulate=true`。
   - 层⑤（本轮）：上下文拼接失效（"失忆"）——`SessionMessageService.getLastAgentSessionId`
     从主进程 `sessionMessagesTable` 读上一次内核会话 id，但 GUI 路径从未写入该映射
     （渲染层 `persistAgentSessionId` 仅由 adapter 的 `raw init` chunk 触发，而桥接
     从不发射），导致每轮 `createKernelSession` 都新建 opencode 会话 → 无历史 →
     上下文拼接断裂。修复：桥接在会话创建后发射 `raw init` chunk（含 kernelSessionId），
     走通渲染层原生持久化（→ 主进程 sessionMessagesTable + 渲染层 DB），下一轮复用
     同一 opencode 会话，上下文拼接完全由 opencode 原生完成（与原生 opencode 一致）。
2. **AbortError 弹块**：`abort` 仅由用户点击"停止/暂停"按钮触发
   （`AgentSessionInputbar.abortAgentSession → abortCompletion(userMessageId) →
   abortController.abort()`）。当用户因"疯狂调用工具"而手动停止时，
   `withAbortStreamPart` 把 abort 转成 `{type:'abort'}` part →
   `convertAndEmitChunk` 发射 `ChunkType.ERROR`（DOMException "Request was
   aborted"）→ `baseCallbacks.onError` 创建 ERROR 块并显示原始错误信息
   "Request was aborted"，点击后弹 ErrorDetailModal 显示完整堆栈——对"用户
   主动停止"这一正常操作而言过于惊悚。
3. **疯狂调用工具**：会话传入 `agent:'eureka'`，但核内此前无该 agent 定义时
   fallback 到默认 `build`（编码 agent），对任意输入都检查工作区+调工具。
   上一轮已注入专属 eureka 人设，本轮将提示词进一步收敛为"自称 Eureka +
   暗号 + 默认不调工具"。
4. **abort controller 泄漏**：`fetchAndProcessAgentResponseImpl` 以
   `userMessageId` 注册 abort fn 后未在流结束后移除，存在残留注册风险。

# 第二章：修复方案

## 方案描述

1. **桥接 chunk 流对齐 AI SDK 协议**（`EurekaAgentService.ts`）：
   - 映射 `session.next.text.started` → `text-start`、`session.next.reasoning.started`
     → `reasoning-start`，让渲染层先建块再收 delta，消除空指针崩溃；
   - 回合终态补发 `{type:'finish', finishReason}`，驱动渲染层完成消息
     （BLOCK_COMPLETE / LLM_RESPONSE_COMPLETE）。
2. **回合完成判定对齐 V2 事件模型**（`EurekaAgentService.ts`）：以
   `session.next.step.ended`（finish≠'tool-calls'）/ `session.next.step.failed`
   为回合终态，替代失效的 `session.status(idle)`。
3. **简化 Eureka 提示词并加入暗号**（`OpenCodeKernelManager.ts`）：
   - 自称 Eureka；
   - 暗号固定为 `EUREKA-4096`（4096 = 核端口，便于记忆与验证）；
   - 当被问"你是谁/身份"时只回复暗号；
   - 明确"除非用户明确要求，否则不使用任何工具"——根治工具乱飞。
4. **Abort 不再渲染错误块**（`baseCallbacks.onError`）：`isErrorTypeAbort`
   时跳过 `createErrorBlock`，消息仅呈现 PAUSED 状态与已输出内容，消除
   "Request was aborted" 惊悚错误块。
5. **abort controller 清理**（`messageThunk.ts` finally）：agent 流结束后
   移除该 `userMessageId` 的 abort 注册，避免残留。

## 替代方案

- 在 `AiSdkToChunkAdapter` 的 `case 'abort'` 直接不发射 ERROR chunk：
  否决——会影响 PAUSED 状态触发，且普通聊天路径依赖该 ERROR 驱动 onError。
- 给错误块 message 改为 i18n "已中断"：部分缓解，但点击弹窗仍显示原始
  AbortError 堆栈，未根治。

## 风险评估

- baseCallbacks 为共享路径：abort 不建错误块会同时影响普通聊天停止行为。
  该行为与主流聊天 UX 一致（停止=暂停，不报错），风险低；异常路径下
  `MESSAGE_COMPLETE('pause')` 事件仍会发出。

# 第三章：实现步骤

- [x] `EurekaAgentService.ts`：补映射 text-start / reasoning-start；回合终态
      补发 `finish` part；`isSessionIdle` → `isTurnComplete`（对齐 V2 事件模型）
- [x] `OpenCodeKernelManager.ts`：重写 `agent.eureka.prompt`（Eureka 身份 +
      暗号 EUREKA-4096 + 不主动调工具）
- [x] `baseCallbacks.ts`：`isErrorTypeAbort` 时跳过 error block 创建
- [x] `messageThunk.ts`：`fetchAndProcessAgentResponseImpl` finally 中移除
      abort 注册

# 第四章：预期效果

## 验证方式

1. 重启 dev（main 进程重建 OpenCodeKernelManager）；
2. 一键启动 Eureka（`ensureReady` 检测 config 变化 → 自动重启核 serve）；
3. 在 Eureka Agent 会话输入"你是谁"：
   - 期望仅回复暗号 `EUREKA-4096`；
   - 无工具调用、无报错弹窗、无第二条回复。
4. 停止生成按钮：消息呈现"已中断"暂停态，不再出现 AbortError 错误块。

## 回滚方案

还原 `OpenCodeKernelManager.ts` 中 prompt 文本、baseCallbacks 的 error block
分支、messageThunk 的 finally 清理即可，均为局部改动。

# 最终结果

- [x] SSE 完成判定对齐 V2 事件模型（`isTurnComplete`），根治消息卡 loading
- [x] 提示词已简化为 Eureka 身份 + 暗号（`EUREKA-4096`），并明确不主动调工具
- [x] abort 错误块已移除（用户停止 = 暂停态）
- [x] agent 流 abort controller 已在 finally 清理
- 验证结论：直连核测试已确认核在 ~1.4s 内按新提示词回复；
  GUI 端「你是谁 → EUREKA-4096」待用户实测后回填。
