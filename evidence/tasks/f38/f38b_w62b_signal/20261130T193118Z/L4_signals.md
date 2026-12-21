# L4 信号5「用户打断」可观测性审计（只读）

> 叶 W62B-L4 · run `20261130T193118Z` · 只读代码 + 只读 sqlite · 不起实例/不连核桥/Cherry · 三值标注 · 不宣称闭合。
> 范围：GUI / 集群UI / TUI 中使会话终止的打断。

## 0. 打断如何发生（前端发什么 / 核记什么）

- **聊天全局停止**：渲染层 abortController → 主进程 `interruptKernelSession` `POST /api/session/:kernelId/interrupt`（`EurekaAgentService.ts:1371,1641,1644`）→ 桥 `_handle_interrupt_session`（`u0_http_bridge.py:6641,7791`）→ 适配器 `interrupt_session` `POST /session/:id/abort`（`u0_kernel_adapter.py:1801,1829`）→ 核 `promptSvc.cancel`（`handlers/session.ts:280-305`）。
- **集群UI 终止**：`NodeActionPanel.tsx:202` `actions.terminateNode(id,'subtree',…)`（动作面 `types.ts:144`）→ 主进程级联停（`terminateClusterNode`，`EurekaAgentService.ts:6807 clusterTerminateResults`）→ 同桥 interrupt 或治理子停 `/api/governance/child/:sid/interrupt`。
- **治理代理子停**：桥 `_handle_governance_child_interrupt`（`u0_http_bridge.py:8458-8502`）→ interrupt + `settle_submission_human_aborted`（`u0_governance_consumer.py:2265-2285`）。
- **TUI**：核 TUI 命令 `session.interrupt`（`handlers/tui.ts:14`）→ 同一 `promptSvc.cancel` 路径。
- **核记录**：活动 run 被打断时，在途 tool part 写 `state.status="error"`、`state.metadata.interrupted=true`、`state.metadata.cancelReason={reason,sessionId,silenceMs,owner,source,terminal?}`，assistant message 补 `time.completed`（`processor.ts:597-619`；`prompt.ts:382`）；被打断的 assistant 消息 `error.name="MessageAbortedError"`。写经 `session.updatePart/updateMessage` → DB `part`/`message` 行 + `event` 表 `message.part.updated.1`/`message.updated.1` 行。
- **无专用终止事件**：核 `event` 表 type 枚举中无 abort/terminate/interrupt 类（仅 `message.part.updated.1` 等），打断只能从 part/message 载荷推断。
- **空闲会话 abort = no-op 无痕**：`run-state.ts:122` `if (!existing) … return affected`，不落任何行。

## 1. 四维结论

| 维 | 结论 | 三值 |
|---|---|---|
| **① 可得性** | 可得（现在就能读）——需从内核 DB `part`/`message`/`event` 推断，**无单一「会话被打断」一等事件** | 部分可达 |
| **② 读取方式** | DB：`part.data.state.metadata.interrupted==true` 且 `…cancelReason.source`；`message.data.error.name=="MessageAbortedError"`；`event` 表 type ∈ {`message.part.updated.1`,`message.updated.1`}。SSE：桥 `GET /api/event` 的 message.part.updated/message.updated 帧。治理子：U1 `events.jsonl` decision `execution_result:execution_failed` + 模块3 `submission_events.jsonl` | — |
| **③ 延迟** | 实时（SSE）/ DB 即时落盘（批 / 事后可读） | — |
| **④ 可回放** | 是（离线可回放）——`event` 表按 seq 或 `part`/`message` 按 session_id 重放；「谁打断」靠 `cancelReason.source` 语义；**纯文本轮或空闲会话打断无痕 ⇒ 不可回放** | 部分 |

## 2. 证据（真实 file:line / 只读 DB 实测）

- `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:280-305`（abort→cancel）、`:321-347`（durable V2 /terminate，source=arbiter/reason=hung）
- `opencode/packages/opencode/src/session/processor.ts:597-619`（cancelReason + interrupted + message.completed）
- `opencode/packages/opencode/src/session/prompt.ts:367-388`（onInterrupt 写 cancelReason）
- `opencode/packages/opencode/src/session/run-state.ts:98,110,122,127`（cancel；空闲 no-op）
- `opencode/packages/schema/src/cancel-reason.ts:7`（Source = arbiter|engine|interrupted|human）
- `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/tui.ts:14`（session.interrupt）
- `modules/模块0_核适配层/u0_kernel_adapter.py:1801-1829`（/abort）、`:4833-4875`（/terminate durable）、`:3095-3252`（_terminal_compat 内存登记）
- `modules/模块0_核适配层/u0_http_bridge.py:6641`（/interrupt 路由）、`:7791-7828`（_handle_interrupt_session）、`:8458-8502`（_handle_governance_child_interrupt）、`:5509-5534`（_terminated 内存）
- `modules/模块0_核适配层/u0_governance_consumer.py:2265-2285`（settle_submission_human_aborted）、`:2299-2316`（U1 镜像落 events.jsonl）
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1371,1641,1644`（interruptKernelSession）、`:1382,1396`（finalizeHumanGlobalStop + emit cancelled）、`:5499`（治理子 interrupt）、`:7722-7808`（terminalRecordStore 内存 Map，HISTORY 256）、`:8159-8164`（getGovernanceChildLifecycle→coordinator.getStatus）
- `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts:107-114`（states/reasons 内存 Map）
- `cherry-studio-v1.9/src/renderer/src/services/delegationAbort.ts:97-121`（cancelled / failed(human_aborted) 写 Dexie）
- `modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:202`、`src/view/types.ts:144`（terminateNode 动作面）
- **只读 sqlite（opencode-dev.db, mode=ro）实测**：`part` interrupted=6153 / cancelReason=5432；cancelReason.source 计数 human=2617, engine=217, interrupted=75, arbiter=46；`message` 观测到 `MessageAbortedError`；`event` 表 type 枚举无 abort/terminate/interrupt。表结构：session/message/part/event/session_message/event_sequence。

## 3. 缺失埋点（文件级 + 字段级 + 估算工作量）

1. **核无终止一等事件**：`opencode/packages/opencode/src/session/processor.ts`（或 handler abort）应 publish `session.aborted`。字段：`{sessionID, runId, source, cancelReason, eventId, seq}`。 ~1 小改 + schema。
2. **plain 会话打断不落 U1/模块3**：`modules/模块0_核适配层/u0_http_bridge.py:_handle_interrupt_session` 目前只透传核 abort，无本地账。建议增补轻量落盘（不走 submission 语义）：`{session_id, source=human, requestedAt, affectedSessionIds}` → events.jsonl。 ~0.5 天。现状仅治理子经 `settle_submission_human_aborted` 落账。
3. **空闲会话 abort 无痕**：`opencode/packages/opencode/src/session/run-state.ts:122` no-op 分支补轻量事件。 ~0.5 天。
4. **内存态不可回放**：`EurekaAgentService.ts:7722-7808` terminalRecordStore、`u0_http_bridge.py:5509` `_terminated`、`u0_kernel_adapter.py:3095` `_terminal_compat_terminated` 皆内存，重启即丢；若需跨重启取证须落地（可复用内核 DB，避免二次源）。 ~1 天（可选）。
- 合计（1+2+3）≈ 2 人日（保守）。

## 4. 风险备注

后台能「看到打断」仅靠 part 元数据推断：无在途工具调用（纯文本轮 / 空闲）时打断不留痕；且 U1 / 模块3 治理账本对 plain 会话不覆盖，主进程与桥/适配器的 terminated 表均内存态——**不得把内存层当可回放证据源**；durable 证据只有内核 DB（part/message/event）。
