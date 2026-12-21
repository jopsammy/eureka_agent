# CODE_PATH · GN-004 返回后 GUI 冻结端到端链路（只读审计）

> 审计叶（read-only）。所有行号取自 **当前磁盘源码**；运行实例为陈旧构建（见 §0 / H5）。
> 现场锚点：活跃会话 cherry `session_1796817130969_oyqwwnd7m` ↔ kernel `ses_etnv4wmvnarga5hxx5os3lcf`；
> `promptSubmit.atMs=00:38:34.935`；rendererProbe.messageCount 恒 24（00:45:02→00:49:32）；eventTail 持续（seqCursor 1753→1891）。

---

## 0. 先决事实：GUI 活跃回合的文本**不走 bus**（本审计最关键的结构事实）

GUI 发送路径 → 主进程 `SessionMessageService` **以 `publishToBus:false` 构造** `EurekaAgentService`：

- `cherry-studio-v1.9/src/main/services/agents/services/SessionMessageService.ts:212`
  ```ts
  const agentService = new ServiceCtor({ publishToBus: false })
  ```
  其上注释（:209-210）：`本桥接经 ReadableStream 走 HTTP SSE 返回给 renderer，若同时经 SessionStreamBus 发射会造成 GUI 会话双渲染`。

- `EurekaAgentService.emitChunk` 对文本 chunk 的 bus 发布被该开关抑制：
  `EurekaAgentService.ts:1565`
  ```ts
  if (shouldPublishChunkToBus(this.options.publishToBus, chunk)) { sessionStreamBus.publish(...) }
  ```
  `shouldPublishChunkToBus`（`EurekaAgentService.ts:535-540`）在 `publishToBus===false` 时**只放行 carve-out**：`eureka-u6-signal` / `subagent-intent*` / `subagent-start` / `eureka-agent-phase`。普通 `text-delta` / `reasoning-delta` / `tool-call` / `tool-result` **不推 bus**。

- 渲染层活跃回合文本来自**HTTP SSE**（不是 bus）：
  - `messageThunk.ts:865-889` `createAgentMessageStream`：`fetch(url, { Accept:'text/event-stream' })`，url=`/v1/agents/:agentId/sessions/:sessionId/messages`。
  - `messageThunk.ts:725-820` `createSSEReadableStream`：逐 `data:` JSON 解析成 `TextStreamPart`。
  - 由 `fetchAndProcessAgentResponseImpl` 用 `AiSdkToChunkAdapter.processStream` 直驱（`messageThunk.ts` 内，配合 `setupChannelStream`/`BlockManager`）。

> 推论（贯穿全篇）：主进程 `SessionStreamBus` 丢帧 → `onDrop→markDirty` 只在**无订阅者**时发生；而 GUI 活跃回合文本根本不经过 bus，所以**「SSE 通道停摆」不会产生任何 dirty**。`FinalReplyReconciler` 是 **dirty 驱动**的，因此它**对活跃回合的 SSE 停摆是盲的**。

---

## 1. 两条并行投递链（同一 assistant 消息的两个写者）

### 链 A：活跃回合 SSE 直驱（GUI 主路径）
```
kernel 事件(全局 SSE)
 → GlobalEventStream.subscribe(kernelSessionId)
 → EurekaAgentService.subscribeTurn 回调 (EurekaAgentService.ts:2383)
 → processKernelEvent → emitChunk (EurekaAgentService.ts:1502)
 → aiStream.emit('data', {type:'chunk',chunk}) (EurekaAgentService.ts:1544)
 → SessionMessageService 'chunk' 分支 (SessionMessageService.ts:260-274)
 → controller.enqueue(chunk) (SessionMessageService.ts:268)  [HTTP SSE 响应体]
 → renderer fetch reader (messageThunk.createSSEReadableStream:778-809)
 → AiSdkToChunkAdapter.processStream → BlockManager → dispatch(dispatcher) → store
 → AgentSessionMessages useTopicMessages → coalesceTurnFragments → 渲染
```

### 链 B：turn 外/后台 relay → bus（旁路）
```
kernel 事件(全局 SSE)
 → SessionRelay.register 常驻 listener (EurekaAgentService.ts:4039)
 → 若 activeTurns.has(kernelSessionId) 则跳过（防双发）(EurekaAgentService.ts:4041-4044)
 → mapToTextStreamPart(event) → sessionStreamBus.publish(relay.cherryId,{type:'chunk'}) (EurekaAgentService.ts:4078-4080)
   * 注意：此路径**不受 publishToBus=false 抑制**（relay 自己 publish）
 → sessionStreamIpc 订阅者转发 mainWindow.webContents.send (sessionStreamIpc.ts:512-513)
 → preload → renderer onChunk (AgentSessionMessages.tsx:646)
 → exchangeGuard.mayConsumeChunk(...) (AgentSessionMessages.tsx:756)
 → getOrCreateStream()?.pushChunk(event.chunk) (AgentSessionMessages.tsx:761)
```

> 两条链都写同一个 topic；**活跃回合期间链 B 对主会话被 `activeTurns` 跳过**（EurekaAgentService.ts:4041），所以活跃回合内容只可能来自链 A。

---

## 2. 逐 gate 目录（file:line + 触发条件 + 失败表现）

### G1 回合终态判定（决定 SSE 是否被 close）
- `EurekaAgentService.isTurnComplete` — `EurekaAgentService.ts:3044-3073`
  - `mirrorTerminalEventOf(event)!==null` 且非合成投影 ⇒ true（:3054）；`step.ended finish!=tool-calls` ⇒ true（:3058-3059）；`step.failed` ⇒ true（:3061）。
  - 触发：parent 每次工具步 `step.ended finish='tool-calls'` **不算终态**（:3059）。
  - **失败表现**：若 parent 在 GN-004 返回边界收到一个**真实 terminal**（`session.terminal` 或 terminal-bearing `session.idle`，`mirrorTerminalEventOf` `:5160-5191`），turn 提前 settle ⇒ 见 G2。

### G2 settle → `ended=true`（此后 emitChunk 静默返回）
- `EurekaAgentService.ts:1495-1499` `finishOnce` 置 `ended=true`；`:1502-1503` `emitChunk` `if (ended) return`。
- `subscribeTurn` settle 后 `invoke` 走 `finishOnce({type:'complete'})`（`EurekaAgentService.ts:1697`）。
- **失败表现（关键候选）**：一旦 `ended=true`，本 invoke 的 **所有后续 kernel 事件经 emitChunk 全部丢弃**（不再进 SSE）。若 kernel 实际仍在跑，内容只可能经链 B（relay→bus），而链 B 对主会话在 `activeTurns` 期间被跳过——但 settle 后 `turn.unsubscribe()`→`markTurnInactive`（:2474-2476），此后 relay **会**接管。于是：**turn 提前 settle = SSE 断开 + 内容转 bus**，能否显示取决于链 B 是否可达（见 H1/H2）。

### G3 主进程终态字段异常（现场实证）
- 现场 dump：`rm_session{ses_etnv4wmvnarga5hxx5os3lcf}: state=terminal, terminal_reason=interrupted, seq=2102, updated_at_ms=00:36:31.069`
  （证据：`evidence/raw/truth_root_dump.txt:27`；`truth_gn004_window.txt:76` 显示 seq 2102 后 seq 2103 `message.user "继续"` 00:38:38 才开新 run）。
- 含义：canonical `/state` 视图（`reconcileTurnState` `EurekaAgentService.ts:2499+` 消费）在该 run 启动后**仍是上一 run 的 stale interrupted 终态**（直到下一次真 terminal 才更新）。
- **风险面**：凡把 `/state` 当「已停」的判据（T-01 watchdog `:2296`、`getKernelSessionState` `:5930+`）**与实时 busy 真相背离**。但注意：实时 busy 探针 `probeKernelBusyNearRealTime` 走**事件镜像**而非 `rm_session`（见 G4），所以它仍返回 busy。

### G4 实时 busy 探针（决定安全网是否 defer）
- `getSessionRunningState` — `EurekaAgentService.ts:5568-5589`：有映射 ⇒ `probeKernelBusyNearRealTime(kernelId)`（:5573），返回 `source:'mirror'`（:5581）。
- `probeKernelBusyNearRealTime` — `EurekaAgentService.ts:5349-5399`：优先读 in-process **busy mirror**（事件驱动，`session.status busy` 增量 `applyKernelBusyMirrorEvent` `:5239`）。
- 现场 kernel 在 00:38:38→00:53 持续 `session.status {"status":"busy"}`（`truth_gn004_window.txt:73,102,107,116,133,...`）。
- ⇒ `getKernelRunningState` 对活跃回合返回 **`running:true, source:'mirror'`**。
- **失败表现**：`FinalReplyReconciler.shouldDeferWhileStreaming` 在 `running===true` 时**无条件 defer**（`finalReplyReconcile.ts:238`）⇒ 连续 busy 期间**永不 reconcile**（H3 代码级实证）。

### G5 renderer onChunk 状态帧分流（链 B 入口）
- `AgentSessionMessages.tsx:646-787`：
  - `connection-state` 早退（:659-666）；会话过滤（:667）；
  - `user-message` reset guard + `addChannelUserMessage` + `getOrCreateStream`（:673-686）；
  - `chunk`：phase 拦截（:690-698）、u6-signal 拦截（:704-715）、terminal raw 拦截（:721-727）、intent 早退（:739-741）、sse-bound 的 subagent-start 早退（:742-744）；
  - `exchangeGuard.mayConsumeChunk(sessionId, chunkType, rawType)`（:756）——**收口态非 start 帧丢弃**；
  - `getOrCreateStream()?.pushChunk`（:761）。
- 守卫：`sessionFlowIdempotency.ts:77-84` `mayConsumeChunk`；start 白名单 `isNewActivityStart` `:49-53`（`text-start`/`reasoning-start`/`tool-call`/`raw.subagent-start`）。
- **失败表现**：若 turn 已 `complete`（`AgentSessionMessages.tsx:762-770` 调 `exchangeGuard.markComplete`），随后到达的**非 start** 帧（例如纯 `text-delta` 续写）被丢弃；`tool-call`/`text-start` 可复位。

### G6 流构造（链 B 落块）
- `setupChannelStream` — `messageThunk.ts:3206+`；`reuseActiveAssistant`（:3226-3243）复用活动 assistant；`materializeAssistant`（:3336-3348）首个**内容帧**才物化。
- **失败表现**：过滤后无任何内容帧到达 ⇒ 不物化（无消息）；若复用了活动 assistant 则续写其 blocks。

### G7 bus 丢帧与 dirty
- `SessionStreamBus.publish` — `SessionStreamBus.ts:77-113`：`listenerCount(sessionId)===0` ⇒ 记 dropRecord + `emit(STREAM_DROP_ALERT_CHANNEL)` 并 return（:85-111）。
- `onDrop → sessionRelay.markDirty(alert.sessionId)` — `EurekaAgentService.ts:4690-4692`。
- relay 内「无订阅者置脏」：`EurekaAgentService.ts:4082-4084`（文本 part）、`:4094-4096`（turn 外 complete **无条件**置脏）。
- 消费：`isSessionDirty`（`sessionStreamIpc.ts:649-652`）/ `clearSessionDirty`（:653-656）。
- **关键限制**：链 A（GUI 活跃文本）不经 bus ⇒ 不会触发 dropRecord ⇒ **不会置 dirty**。

### G8 IPC 订阅引用计数（单句柄）
- 模块单例 `const activeSubscriptions = new Map<string, () => void>()` — `sessionStreamIpc.ts:47`。
- Subscribe：`if (activeSubscriptions.has(sessionId)) return { success:true }` — `sessionStreamIpc.ts:510`（**幂等，无计数**）。
- Unsubscribe：`unsub()` + `activeSubscriptions.delete(sessionId)` — `sessionStreamIpc.ts:539-546`。
- 渲染侧唯一活跃订阅点：`AgentSessionMessages.tsx:788`（init）/ `:547`（reattach 重订阅，幂等）；退订 `:835`。`useSessionStream.ts:18-41` 未被任何组件使用（死代码）。
- **失败表现（H2）**：同 sessionId 两个组件订阅时第二个被 `:510` 忽略；第一个退订即删除唯一 bus listener ⇒ 仍挂载的第二组件**永久收不到链 B 帧**。

### G9 安全网（FinalReplyReconciler）
- 构造/启动：`AgentSessionMessages.tsx:1028-1049`；轮询 `finalReplyReconcile.ts:157-164`。
- `runAttempt` 判定顺序 — `finalReplyReconcile.ts:166-216`：
  1. `isSessionDirty` 非 dirty ⇒ return（:170-182）；
  2. `isStreaming()` 真 ⇒ `shouldDeferWhileStreaming()`，running=true/unknown ⇒ defer（:187-192, 225-243）；
  3. 否则 `isTurnInProgress?()` 真 ⇒ defer（:193-199）；
  4. 否则 `reconcile()`（= `runInitialSnapshotSyncOnce(clearDirty + loadAgentSessionMessagesThunk)`，`AgentSessionMessages.tsx:1001-1008`）。
- **失败表现**：① dirty 缺失（链 A）⇒ 永不进入；② running=true（连续 busy）⇒ 永久 defer。两者叠加 = 现场冻结无法自愈。

### G10 终止 / 历史重载（解释「终止后闪出」）
- 终止 IPC 返回 ok ⇒ `broadcastSessionChanged(agentId, sessionId, true)`（`sessionStreamIpc.ts:786-797`）——**headless=true**。
- 渲染 `useSessionChanged`：`data.headless` 且当前 topic ⇒ `loadTopicMessagesThunk(topicId, true)` 强制重载（`useSessionChanged.ts:27-31`）→ 核快照 REPLACE → 内容一次性出现。
- 终止还派发 `eureka:session-terminal`（`useClusterTreeActions.ts:503-504`）→ `AgentSessionMessages.onSessionTerminal`（:448-471）**只**清 loading/收口流，**不**重载。
- ⇒ 「终止后闪出」= headless 强重载（或 reconcile 收敛）一次性补齐历史（H3 收敛路径）。

---

## 3. 与现场证据的对应
| 现场事实 | 代码对应 | 说明 |
|---|---|---|
| messageCount 恒 24 | 链 A 单一 assistant 累积（`setupChannelStream` 复用 / SSE 单 assistant）| **24 不代表冻结**——单回合本就一条 assistant；需看块/文本长度而非消息数 |
| eventTail 持续（seq 1554→1891） | kernel 全局 SSE 仍在（`GlobalEventStream`）| 只证明**核在产事件**，不证明 app 消费 |
| kernel 00:38→00:53 持续 busy + 49 条 assistant | `truth_gn004_window.txt` | 回合活跃、parent 在连跑多步 |
| rm_session terminal/interrupted @00:36 seq2102 | G3 | 上面 run 的 stale 终态；不随新 run 复位 |
| hydratedAt 22:56:41 | H5 陈旧构建 | 渲染进程自 22:56 未重载 |
| revealRequests=2 / editorOpenCount=1 | H2 | 可能存在视图/面板订阅 churn |
