# 2026-08-11 Cherry EurekaAgentService SSE 订阅时序修复

## 变更背景（问题）

S2 验收 Case 1 及基础消息（"你好"）在 Cherry 前端**无反应**（消息发出后无任何流式输出，约 9-18 秒后前端断开、invoke aborted）。

**根因（时序竞态，已实锤）**：opencode 核的 `GET /api/event`（SSE）是**实时事件流**——只推从订阅时刻起的新事件，**不重放历史**。Cherry `EurekaAgentService.runInvocation` 的执行顺序为：

```
createKernelSession → emit init → sendKernelPrompt → subscribeAndProcessEvents(fetch /api/event)
```

**prompt 先提交、SSE 后订阅**。核执行快（deepseek-v4-flash 实测 "你好" 全流程 ~2.8s）时，回合事件（reasoning/text/step）在 Cherry 订阅前已全部产生 → 订阅后无任何事件 → 前端无数据 → "无反应" → 前端超时断开。

**证据链**：
1. 桥接直接模拟「先 prompt 后订阅」→ SSE **0 事件**；「先订阅后 prompt」→ 事件正常（reasoning/text 流）。
2. Cherry 日志：`server.connected` 后无任何本会话事件（`processKernelEvent` L845 会记录每个事件，但只有 server.connected）。
3. 核数据库：会话存在、session_input 有 prompt、assistant 消息存在但 parts 空（前端断开中断）。
4. S1 直连阶段（13:12）未暴露：当时任务复杂（agent 测试 + 多工具），核执行数十秒，Cherry 订阅后仍有大量事件——「快的任务必挂、慢的任务靠运气」。

## 变更内容

**文件**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`

**改动**：将 `subscribeAndProcessEvents` 拆分为「建立连接」与「读流处理」两阶段，并在 `runInvocation` 中**先建立 SSE 订阅连接、再提交 prompt**：

- 新增 `openSseStream(abortSignal): Promise<Response>`——`fetch(桥接 /api/event)` + 连接超时，返回 response（连接建立即算订阅就绪）。
- 新增 `processSseEvents(response, kernelSessionId, abortController, emitChunk)`——原读流/解码/事件处理/idle 超时逻辑原样迁移。
- `runInvocation` 顺序改为：`createKernelSession → emit init → openSseStream → sendKernelPrompt → processSseEvents`。

**效果**：SSE 订阅先于 prompt 建立，核执行产生的所有回合事件都能被 Cherry 消费，前端获得正常流式反馈。时序竞态消除。

## 影响面

- 仅改 `EurekaAgentService.ts`（S1 定向改造文件，Cherry 参考仓定向修改范畴）。
- 不涉及 U0/桥接/核契约；不改变事件处理语义（仅调整订阅时机）。
- 保留 idle 超时、abort、connect timeout 等既有保护逻辑。

## 验证

1. 重启 dev 后，Cherry 发「你好」→ 前端应正常流式回复。
2. Case 1 提示词重测。
3. 回归：复杂任务（工具调用）不受影响（订阅更早只会更好）。
