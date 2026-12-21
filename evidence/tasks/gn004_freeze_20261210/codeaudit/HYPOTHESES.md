# HYPOTHESES · GN-004 返回后 GUI 冻结 · 候选机制（按可能性排序）

> 只读审计叶；每条给「支持证据 / 反证 / 可证伪观测」，全部落 file:line。
> 现场基线（证据 `evidence/raw/`）：`promptSubmit=00:38:34.935`；`rm_session{root}=terminal/interrupted seq2102 @00:36:31`；kernel 00:38:38→00:53:30 持续 `session.status busy` 且新增 49 条 assistant（多数 `clen=0`，偶有 49~286 字文本）；rendererProbe.messageCount 恒 24（00:45:02→00:49:32），`longTaskCount` 持续增长、`pulseAge≈500ms`（渲染进程存活）；eventTail seqCursor 持续增长、`droppedCount=0 suppressedCount=0 channelAlive=True`；`hydratedAt=2026-12-09 22:56:41.570`。

---

## H-A（最高）· 安全网对「活跃回合 SSE 停摆」结构性失明 + 连续 busy 永久 defer

**机制**
GUI 活跃回合的文本走 HTTP SSE（`SessionMessageService.ts:212` `publishToBus:false`；`messageThunk.ts:865-889` fetch SSE），**不经 bus**。因此即便 SSE 消费链停摆，也不会有 `SessionStreamBus` 无订阅者丢帧（`SessionStreamBus.ts:85-111`）⇒ **不置 dirty** ⇒ `FinalReplyReconciler` 第一步 `isSessionDirty` 就失败退出（`finalReplyReconcile.ts:170-182`）。退一步，即便有 dirty，连续 busy 下 `probeKernelBusyNearRealTime` 读事件镜像返回 `running=true`（`EurekaAgentService.ts:5349-5374`，镜像由 `session.status busy` 驱动 `:5239`；现场 busy 事件贯穿 00:38→00:53）⇒ `shouldDeferWhileStreaming` 恒 defer（`finalReplyReconcile.ts:238`）⇒ 永不 reconcile。二者叠加 ⇒ 冻结直到终止走 headless 强重载（`useSessionChanged.ts:27-31`）一次性闪出。

**支持证据**
- 结构事实：`shouldPublishChunkToBus` 在 `publishToBus===false` 只放行 carve-out（`EurekaAgentService.ts:535-540`）；GUI 以 false 构造（`SessionMessageService.ts:212`）。
- defer 代码路径：`finalReplyReconcile.ts:187-192` + `:225-243` + `:238`（running=true ⇒ true）。
- 收敛只发生在 idle：终止后 `getSessionRunningState` 由 busy→idle 才 `onTerminalWhileStreaming` + reconcile（`finalReplyReconcile.ts:239-242`）。
- 现场：messageCount 冻结但 longTask/eventTail 活跃 = 渲染进程未死、核未停，恰好是「投递链停、核继续」的形态。

**反证 / 不确定**
- 若 SSE 实际仍有交付、只是文本累加在同一 assistant（messageCount 本就不变），则「冻结」可能是观感误判——现场 probe **没有块/文本长度指标**，无法直接区分。
- 若 SSE 停摆源于上层 HTTP/桥，而非 Cherry 代码，则本假设只解释「为何安全网不救」，不解释「为何 SSE 停」。

**可证伪观测（证据叶必采集）**
1. 期间采样活跃 assistant 的文本长度/块数（`#messages` 内最后一条 assistant 的 `innerText.length`、store `messageBlocks` 计数）随时间是否停止增长——停止增长=真冻结，持续增长=观感误判。
2. 渲染层是否存在 SSE 读取停顿：`fetchAndProcessAgentResponseImpl` 的 reader 是否 `done`/error；主进程 `SessionMessageService` 是否早发 `complete`（日志 `F17 R5 M7 terminal synthesis` / `Eureka stream finished`）。
3. `getKernelRunningState` 在窗口期的返回（应为 `running:true, source:'mirror'`）——若为 false/unknown 则 H3 分支判断需再校正。

---

## H-B（高）· parent 回合在 GN-004 返回边界提前 settle：SSE close + emitChunk 静默 + 转 bus

**机制**
若 parent 在 GN-004 返回后收到一个被 `isTurnComplete` 判为终态的事件（`session.terminal` / terminal-bearing `session.idle`，`mirrorTerminalEventOf` `EurekaAgentService.ts:5160-5191`；或 `step.ended finish!=tool-calls` `:3058-3059`），则 `settleResolve()`→`finishOnce({type:'complete'})`（`EurekaAgentService.ts:1697`）：
- `ended=true` ⇒ **后续本次 invoke 的所有 chunk 经 emitChunk 全部丢弃**（`:1502-1503`）⇒ SSE 收 `complete`（`SessionMessageService.ts:286-313`）并 close；
- 渲染收 `complete` ⇒ `exchangeGuard.markComplete`（`AgentSessionMessages.tsx:762-770`）；
- `turn.unsubscribe()`→`markTurnInactive`（`EurekaAgentService.ts:2474-2476`）⇒ 后续 parent 续跑事件转 **relay→bus**（`:4039-4096`，不受 publishToBus 抑制）；
- 渲染 onChunk 收链 B 帧：`tool-call`/`text-start` 可复位守卫（`sessionFlowIdempotency.ts:49-53,77-84`），纯 `text-delta` 被丢弃；若 bus 订阅已被误杀（H-C）则整帧丢弃并置 dirty。
- 与 G3 呼应：现场 `rm_session` 存在 **stale `terminal/interrupted`**（`truth_root_dump.txt:27`），若该投影在错误时机被当作“真终态”，可能促成提前 settle。

**支持证据**
- 提前 settle 的代码后果链完整（emitChunk ended 短路 `:1503` + SSE complete close `SessionMessageService.ts:286-313`）。
- kernel 在 00:39 之后有大量 `message.assistant{text:""}` + `tool.call/result`（`truth_gn004_window.txt:173-247`）——符合多步续跑；一旦某步被判终态即触发本机制。
- 现场 `rm_session = interrupted` 说明本会话历史上确有 interrupted 终态投影漂移。

**反证**
- `truth_gn004_window.txt` 00:37:00–00:42:22 的 179 条事件里**未见 `step.ended`/`session.terminal`**（只有 busy/message/part/tool），倾向「该窗内 turn 未 settle」⇒ 本假设若成立，settle 事件必在 dump 采样窗之外或未被 dump 捕获，需主进程日志定谳。

**可证伪观测**
1. 主进程日志在 00:41 前后是否有 `Eureka stream finished` / `settle` / `finishOnce` / `terminal synthesis`（若实例日志可用；注意 `EurekaAgent/logs/app.2026-12-10.log` 现场为 0 字节）。
2. kernel 事件流是否在 00:41 附近出现 `session.next.step.ended`（finish 值）或 `session.terminal`/`session.idle`（若 dump 窗不含，应扩采样）。
3. 渲染层是否在 00:41 收到 `event.type==='complete'`（`exchangeGuard` 被置位）。

---

## H-C（高·潜在）· IPC 订阅引用计数单句柄：误杀仍挂载视图的 bus 订阅

**机制**
`activeSubscriptions` 是 `Map<string, ()=>void>`（`sessionStreamIpc.ts:47`），Subscribe `if has return`（`:510`，无计数），Unsubscribe 无条件 `unsub()+delete`（`:539-546`）。同 sessionId 两个订阅者并存时，第二个不建 listener；第一个退订即删唯一 listener ⇒ 第二个仍挂载但**永久收不到链 B 帧**。现场 `revealRequests=2`、`editorOpenCount=1` 提示存在面板/视图 churn 的可能触发面。

**支持证据**
- 代码事实清晰（单句柄，无 refcount）。
- 变更档已登记该缺陷为「当前不可判定 / 未红先证、未附带改」：`.trae/documents/20261209_模块8_最终回复漏吐反式对账修复.md:116,118`。
- 渲染侧唯一活跃订阅是 `AgentSessionMessages`（`:788`/`:547`/`:835`）；`useSessionStream.ts` 未被使用（死代码），故**并发订阅**只能来自「同一 session 的两处 `AgentSessionMessages`」或「重挂载/切换竞态」。

**反证**
- 正常单视图下只有一处订阅；React StrictMode 双调用是 mount→cleanup→mount 串行，净结果仍单订阅 ⇒ 需要**真正的并发双订阅**才触发。现场是否有同 session 双挂载未证实。
- 更重要：即便 bus 订阅被杀，**活跃回合 SSE（H-A）仍在**，本假设单独不足以解释活跃回合冻结；它主要放大 H-B（settle 后转 bus）的后果。

**可证伪观测**
1. 主进程日志 `[DBG-U6] ipc subscribe already:true`（`sessionStreamIpc.ts:508`）在窗口期是否出现 ⇒ 存在重复订阅。
2. 窗口期 `SessionBus` 该 session 的 `listenerCount`（`SessionStreamBus.listenerCount`/`hasSubscribers`）是否为 0 而视图仍挂载。
3. 窗口期是否有 `stream chunk dropped: no subscriber`（`SessionStreamBus.ts:102`）。

---

## H-D（中）· 陈旧构建：运行实例未加载 23:53 / 00:19 修复，且可能回退为旧渲染逻辑

**机制**
实例为 `electron-vite ... preview`（进程创建 2026-12-09 22:56:25；渲染 `hydratedAt=22:56:41`），加载启动时 `out/`；`out/renderer` / `out/main` 在 **23:53** 才重建（`stat_build.txt:2-9`；进度档 `20261209_模块8_旧内容闪入新对话修复.md:174`：index.html mtime 22:56:24→23:53:27）。`EurekaAgentService.ts` 源 mtime **00:19:01**、`finalReplyReconcile.ts` **23:52:36**、`AgentSessionMessages.tsx` **23:23:59** 均晚于/跨越该构建。⇒ 运行进程**不含** 23:40 的 `isTurnInProgress` 守卫、23:48 回合模型跟随、00:19 主进程改动；且 `out` 在 23:53 的刷新对已运行进程无效（preview 不热更）。

**支持证据**
- 进程启动 22:56:25 / 渲染 hydrate 22:56:41；`out` 最新 23:53:27（build 晚于 start）。
- 变更档自证「preview --skipBuild 场景需人类重启才生效」：`20261209_模块8_旧内容闪入新对话修复.md:179-188`。
- `out/renderer/assets/AgentChat-BleBchSd.js` 含 `finalReplyReconcile/deferredWhileTurnInProgress`（当前磁盘构建产物），但运行进程在 22:56 加载的是**旧 ** 该 chunk（23:53 才生成）。

**反证 / 限定**
- 22:56:24 亦有一次构建（进度档 mtime 记录），故运行实例**很可能仍含 20:38 版 `FinalReplyReconciler`**（只是无 turn-in-progress 守卫）。所以 H-D 不是「完全没有安全网」，而是「安全网是较旧版本 + 主进程缺最新修复」。
- 陈旧≠根因；它解释「为何现场缺某些修复」，不单独解释冻结。

**可证伪观测**
1. 运行进程所加载的 `AgentChat-*.js` 文件名/哈希与 `out/renderer/assets/` 现产物的对照（可从 DevTools/渲染内存或缓存取）。
2. `out/main/index.js` 是否含 00:19 改动特征（需先获知 00:19 改动内容——当前文件 git 未跟踪，需从其变更档/差异定位）。
3. 现场 `app.2026-12-10.log` 为 0 字节（`EurekaAgent/logs`）⇒ 主进程日志链在该时段缺失，需确认是否有其他日志落点或缓冲未刷。

---

## H-E（中·观察）· stale `rm_session terminal/interrupted` 影响「已停」判据

**机制**
`rm_session{root}` 停在 `terminal/interrupted seq2102 @00:36:31`（`truth_root_dump.txt:27`），而新 run 00:38:38 起持续 busy。凡以 canonical `/state`（`reconcileTurnState` `EurekaAgentService.ts:2499+`、`getKernelSessionState` `:5930+`）判「已停」的路径都可能误判。注意 `getSessionRunningState` 走的是 **事件镜像**（`:5573,5349`）而非 `rm_session`，故实时 busy 探针不受影响——这进一步支持「安全网因 running=true 而 defer」（H-A），而**不是**因误判 idle 而错误 REPLACE。

**支持证据**：dump 双处一致（`truth_root_dump.txt:27`、`truth_gn004_window.txt:76`）。

**反证**：`/state` 可能由事件总线合成 running，dump 只抓了 `rm_session` 静态行；`rm_session` 的更新语义（是否只在 terminal 更新）未证实。

**可证伪观测**：窗口期直接调 `GET /api/session/ses_etnv4wmvnarga5hxx5os3lcf/state` 与 `/api/session/status`，比对 `state` 与 busy 集；并核对 `getKernelSessionState` 解析。

---

## 排序结论（供主线程）
1. **H-A**：安全网对活跃 SSE 失明 + 连续 busy 恒 defer（结构性、可静态证实，最可能解释「为何不自愈」）。
2. **H-B**：提前 settle 导致 SSE 间歇断路（可解释「为何停在某一刻」的触发；需主进程日志/kernel step.ended 定谳）。
3. **H-C**：单句柄订阅误杀（放大 H-B 的 bus 旁路后果；需 `already:true`/listenerCount=0 定谳）。
4. **H-D**：陈旧构建（强证据，解释修复缺席，非根因本身）。
5. **H-E**：stale terminal 投影（观察项；不直接影响实时 busy 探针）。
