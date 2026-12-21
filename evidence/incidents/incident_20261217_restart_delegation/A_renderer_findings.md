# 事故调查 A 线 · Renderer 呈现面发现（只读）

- 调查时间：2026-12-17（事故断面）
- 角色：A 线叶（只读；未改任何生产代码、未写 current-note、未调 Homura、未重启/终止进程）
- 共享基线：`test_reports/incident_20261217_restart_delegation/BASELINE.md`
- 冻结证据：`raw/session_main_state.json`、`raw/session_main.json`、`raw/session_status.json`、`raw/sessions_list.json`、`raw/app_log_filtered.txt`、`raw/bridge_log_filtered.txt`、`raw/ring_snapshot.json`
- 只读补充证据：原始 app 日志 `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-17.1.log`（只读检索）、原始 bridge 日志 `modules/模块0_核适配层/data/logs/bridge.log`（只读检索）
- 三值标注：**已证实**（代码/日志直接支持）｜**推断**（多证据指向但缺直接载荷）｜**当前不可判定**（缺证据）

---

## 一、结论速览（与用户症状对应）

| 用户症状 | 最直接关联 | 三值 |
|---|---|---|
| GUI 不断弹出「正在被委派 / 正在执行子任务」 | restored 帧以权威 running 落成 WRITING 块 / 把已终态块重开为 WRITING；每次订阅/重挂载都重发 restore | 已证实（机制）+ 推断（本断面帧载荷为 running） |
| 「未知子会话」 | `safeResolve` unknown role 的 `displayName='未知子会话'` + `useDelegatedSessions` block-only 兜底；写入块/委派运行条 | 已证实（字符串来源）+ 推断（实际哪些块命中） |
| 右下角停止按钮 | `canAbort = useTopicRunActive().runActive`（`runIntent ∨ authority ∨ kernelProbe`）；重启后 runIntent 可被探针/瞬时 busy 种入，`hasActiveAssistant` 用快照 `processing` 卡住不清 | 已证实（数据源）+ 推断（本断面为何保持 true） |
| 点进所有子会话均为完成态 | 子会话核 `/state` 为 completed 或 interrupted(resumable=true)；main `settleTaskChildFromKernelState` 把 interrupted(resumable=true) 压成 `status:'running'` | 已证实（主进程映射 + renderer 消费口径） |
| 主会话样貌与重启前不同 | GetHistory 只返回 `persistedCount=2/messageCount=2`，快照 REPLACE 重构主会话；subagent 块从 Dexie 回填/重挂 | 已证实（机制）+ 推断（内容层观感） |
| 「第一条原始指令召回异常」 | 主会话历史仅 2 条持久消息、snapshot 合并回合；重启后 turnTrace 出现主会话新 turn #2（22:16:21→22:18:43）且 eventTail 有 task 未收尾 / message.user | **推断 / 当前不可判定**（缺首条消息原文与 GetHistory 原始载荷） |

---

## 二、关键发现（逐条 · 三值 · file:line · 证据）

### F1. `interrupted(resumable=true)` 在 renderer 状态机不是 running，但 main 已把它压成 `status:'running'`，renderer 无从分辨
- **已证实**
- renderer 侧正确映射：`mapInterruptedStatus(true) → blocked`（非终态），`mapMadokaStatus('interrupted', resumable)` 走该表 —— `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:328-333`、`:368-369`。
- 但正常反查链路里 `getGovernanceChildStatus` 的返回没有 canonical `axes`/`terminal_resumable` 字段可读：
  - renderer 消费 `getGovernanceChildStatus`：`useRunningDelegatedSessions.ts:156-205`（`readCanonicalResumable(result)` 在缺字段时返回 `undefined`；随后 `mapMadokaStatus(result.status)`，`'running' → running`，`:186-201`）；
  - `subagentCallbacks.reconcileRestoredTerminal` 同款消费：`subagentCallbacks.ts:1001-1049`（`resultResumable = readCanonicalResumable(result)`，缺字段 → undefined；`settle.to === 'running'` → `writeBackUnknownToRunning`，`:1043-1046`）。
- 上游（main）在核 `/state` 为 `interrupted(resumable=true)` 时直接返回 `status:'running'`：
  - `EurekaAgentService.ts:7662-7674`（`interruptedSettlement`：`resumable === true → { ok:true, status:'running', decision:'...可续中断，等待自动续跑（非终态...' }`）。
- 事故断面数据：主会话与失败子会话 `ses_vuvcq...` 在 `raw/session_status.json` 与 `raw/sessions_list.json` 均为 `lifecycle=interrupted / terminal_resumable=true`（`session_main_state.json` 主会话 `lifecycle=interrupted, terminal_resumable=true`；`sessions_list.json` 中 `ses_vuvcq2khqkvmc4hmoiunxbnb` = `terminal_reason=interrupted, terminal_resumable=1`）；bridge 日志可见 renderer 侧持续轮询 `/api/governance/child/ses_vuvcq.../status` 与 `/session/ses_vuvcq.../state`（`modules/模块0_核适配层/data/logs/bridge.log` 22:33 段；过滤版见 `raw/bridge_log_filtered.txt`）。
- 结论：**renderer 收到的是被 main 压平的 `running`**；renderer 侧再正确的 interrupted→blocked 映射永远走不到。于是：
  - 委派运行条 / 左栏呼吸点按 registry running 显示（`AgentChat.tsx:573-587`、`Sessions.tsx:819-825`）；
  - `writeBackUnknownToRunning` 把第三态 UNKNOWN 块写成 WRITING 并落库「权威对账：子会话仍在运行，已恢复运行态」（`subagentCallbacks.ts:944-958`）。

### F2. restored 帧「权威 running」直接重开已终态块 / 以 WRITING 落块；且无终态 fact 时不设防
- **已证实（代码路径存在 + 本断面 restore 重发被日志证实）**；**推断**：本断面 7 个 restored 帧的 `status` 字段确实为 `running`（原始帧载荷未冻结，见证据缺口 G1）
- restore 发射时机：每次 `AgentSessionStream_Subscribe` 都触发 `restoreDelegationBlocksForView(sessionId)` —— `sessionStreamIpc.ts:527-563`（`:553-561`）。原始 app 日志显示重启后主会话 subscribe 多次（`:17018 @22:16:21`、`:18307 @22:17:00`、`:18409 @22:17:06`、`:18705 @22:17:34`、`:18756+ @22:17:58`、`:… @22:18:49`、`:… @22:28:10`），每次伴随 `F19 R4a: view delegation restore emitted children=7 emitted=7`（`raw/app_log_filtered.txt` 中 `17052/18310/18411/18707/18820/19708/21823` 行；原始日志行号 `17052/18310/18411/18707/…`）。
- restore 帧由 main 批取 `resolveRestoreFrameStatus`（`EurekaAgentService.ts:12713-12737`）：
  - busy mirror 命中 → `'running'`（`:12718-12725`）；
  - 否则 `settleFromParentTaskPart` → 父侧 task part `pending/running` → `'running'`（`:7545-7589`，`:7580-7582`）。
  - 事故断面 eventTail 出现 `tool task（未收尾）`（`raw/ring_snapshot.json` → `eventTail.events[77]` seq 7727，`summary:"▪ task（未收尾）"`），说明父侧 task part 存在未收尾可能，与 `settleFromParentTaskPart` 返回 running 的路径吻合（**推断**）。
- renderer 消费 restored 帧：
  - **已存在块早退路径**：`subagentCallbacks.ts:1284-1310`（重复 in-message）/`:1312-1331`（topic 级重复）→ `consumeRestoredAuthorityStatus`（`:761-811`）。`status==='running'` 分支：
    - 有 fact 且仍有效 → reject（`:775-783`）；
    - **无 fact（或 fact 已被新 run 作废）时不检查证据时刻**，直接 `reopenChildBlocksAsRunning(cid)`（`:797`）→ 终态块被改回 `WRITING`（`:728-745`，`:740`）并 persist；registry `reopenMadokaStatus(cid,'running')` 或 `ingestMadokaStatus`（`:798-803`）。
  - **新建块路径**：`restoredStatus` 由帧 `status` 决定 `'running' → WRITING`（`:1353-1367`）；`restoredOverrides` 写入 `updatedAt`、`metadata:{eurekaRestored:true}`、decision「权威状态戳：历史重放仍在运行，已恢复运行态」（`:1368-1384`）；随后 `ingestBlockStatus(newBlock.status)` → running（`:1496-1520`）。
  - `reconcileRestoredTerminal` 对 UNKNOWN 块：反查 running → `writeBackUnknownToRunning` 改 `WRITING` + decision「权威对账：子会话仍在运行，已恢复运行态」（`:1038-1046`，`:921-967`）。
- 两者叠加：**只要 restored 帧带 running（或 main 反查返回被压平的 running），已终态块/第三态块会被持续恢复为「运行中/委派中」**；restore 在每次订阅/重挂载重发（F5），表现为「不断弹出、长期不收敛」。

### F3. 重激活（run reactivation）后 replay 保护丢失 → WRITING/运行态反复复活
- **已证实（代码逻辑）**
- `RUN_REACTIVATED_DECISION = 'run 重激活：同一子会话再次委派，运行中'` —— `subagentCallbacks.ts:688`；`reopenChildBlocksAsRunning` 在 `:735-740` 把 `decision` 设为该值，同时**清掉 `metadata.eurekaRestored=false`**（`:737-739`）。
- `isRestoredReplayBlock` 的判据 = `metadata.eurekaRestored === true` **或** `isStaleTerminalDecision(decision)` —— `terminalFacts.ts:506-512`；但 `isStaleTerminalDecision` 的文案正则不含 `'run 重激活'` / `'运行中'`（仅 `/权威状态戳|状态对账|历史重放|已恢复运行态|已重开委派块|仍在运行/`）—— `terminalFacts.ts:492-494`。
- 污染后果：
  - 被重激活过的 restored 块不再被识别为 replay 块；其 `createdAt` 重新被当作「run 起点证据」（`useSubagentRunning.ts:83-86`、`:230`；`useRunningDelegatedSessions.ts:48-53`）；
  - `useSubagentRunning` 写面（`:218-283`，尤其 `:244-251`）与 `useRunningDelegatedSessions` 写面（`:135-153`）在旧/新 run 证据判定之外，只要存在未 superseded 的旧 fact 就会 `noteRunStartEvidence` + `reopenMadokaStatus('running')`，并在每次 version/entries 变化时再次进入；
  - `SubagentBlock` 渲染据 `isActiveState(state)` 进入 WRITING 分支（`SubagentBlock.tsx:72-107`，`:134-152`），`data-subagent-running="true"`，呈现「正在被委派」。
- 同一个 `RUN_REACTIVATED_DECISION` 在 renderer 两处重复定义（`subagentCallbacks.ts:688` 与 `useSubagentRunning.ts:40`）——若后续修正该口径需同时改两处，否则两侧 replay 判定不一致。

### F4. 「未知子会话」字符串来源已定位；命中条件与证据
- **已证实（字符串来源）**；**推断（本断面命中对象）**；**当前不可判定（缺 Dexie/DOM 快照，无法列出具体哪条块）**
- 身份解析失败兜底：`safeResolve` 在 role/origin/authority 不合法或未知时回落 `{origin:'unknown', role:'unknown', authority:'unknown'}`（`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentSpec.ts:338-363`）；`deriveMeta('unknown', ...)` 返回 `displayName: '未知子会话'`（同文件 `:205-209`）。`toDelegatedView` 再兜底 `identity.meta.displayName || '未知子会话'`（`:476-480`）。
- 委派列表 block-only 兜底：`displayName: block.subagent?.name?.trim() || block.ref || '未知子会话'` —— `hooks/agents/useDelegatedSessions.ts:86`；`Sessions.tsx:787-794` 消费该 `displayName`。
- 渲染文案：
  - 消息流委派卡 WRITING 文案：`SubagentBlock.tsx:109`（`name = block.subagent?.name || 'Subagent'`）、`:144-149` → `t('message.subagent.writing', { name, task })` / `writingNoTask`；zh-cn `i18n/locales/zh-cn.json:2824-2825` = `"{{name}} 正在被委派：{{task}}"` / `"{{name}} 正在被委派"`。
  - 委派运行条：`AgentChat.tsx:1522-1528`（`t(delegatedRunningTextKey(roleOfSubagent(...)), { name: runningDelegated[0].subagent?.name ?? 'Subagent', count })`）；`services/subagent/subagentVisual.ts:75-76` 选择 key；zh-cn `:490` = `"{{name}} 正在执行子任务…（点击查看）"`；条目名 `AgentChat.tsx:1495`、`:1597`。
- 事故断面：main 直系 7 个子会话在 `agents.db` 中 `name` 均非空（本次只读 SQL 复核：`session_1797491930006_22ecwt7mt` 直系 8 行均无空 name；见 `raw/agents_db_readonly.json` 只列了 schema——补充只读查询结果：7 个 delegation 子行 name 非空、source=delegation）。main 的 restore 帧也显式注入 `subagent:{name: name || governanceType || 'subagent', kind: isTask?'task':'governance'}`（`EurekaAgentService.ts:12857-12880`），因此 **restore 帧本身通常不会产出「未知子会话」**。
  - 因此「未知子会话」更可能来自 **block-only 的历史 Dexie 块**（`subagent` 载荷缺失/空名且 `ref` 空，`useDelegatedSessions.ts:86` 兜底）或**缺 `subagent` 载荷的旧 start 帧建块**（`subagentCallbacks.ts:1335,1386-1400` 经 `safeResolve` → `未知子会话`）。
  - 注：`AgentMessageDataSource.fetchMessages` 回填本地 Dexie SUBAGENT 块（`:387-404`、`:468-544`）时若块未命中历史 messageId，会按 createdAt 就近挂到 assistant 消息或最后一条 assistant（`:495-503`）——历史残留块因此可重新出现在主会话消息流。
- 证据：原始 app 日志有 6 条 renderer `DbService` warn：`Unable to resolve topicId for block blk_subagent_session_... , defaulting to Dexie`（`raw/app_log_filtered.txt` 末尾附近；原始日志行号 `17846 @22:16:25`、`17853 @22:16:26`、`19180 @22:18:24`、`19355 @22:18:37`、`19359 @22:18:37`、`19619 @22:18:43`），说明这类块曾被写入/更新到 Dexie 且 `messageId` 在 store 中解析不到——与「block-only 旧块」来源一致（**推断**）。

### F5. 每次订阅/重挂载重发 restore + child 列表风暴，放大「不断弹出」
- **已证实**
- `AgentSessionStream_Subscribe` 生命周期见 `sessionStreamIpc.ts:527-563`；`restoreDelegationBlocksForView` 发射 7 帧并 log（`:12855-12923`，log `:12919-12923`）。
- 本断面 app 日志：
  - `[DBG-U6] ipc subscribe`（session `session_1797491930006_22ecwt7mt`）`already:false` 共 7 次（原始日志 `17018 @22:16:21`、`18307 @22:17:00`、`18409 @22:17:06`、`18705 @22:17:34`、`18756+ @22:17:58`、`… @22:18:49`、`… @22:28:10`；共 13 次 subscribe 含子会话）；
  - 每次 subscribe 后紧跟 `F19 R4a ... children:7 emitted:7`；
  - `Child sessions listed` / `GET /session/.../children` 在 22:16:21-22:16:24 成百次刷屏（原始 app 日志 22:16 段；`raw/app_log_filtered.txt` 未保留全部但关键 F19/backfill 行在 `17052/17090`），与 `useChildSessions` 的 `SUBAGENT_MANIFESTED` 订阅 reload（`hooks/agents/useChildSessions.ts:798-816`）及 `DELEGATION_SUBTREE_REFRESH`（`:855-869`）一致；`subagentCallbacks` 建块后每次 emit `SUBAGENT_MANIFESTED`（`subagentCallbacks.ts:1538-1542`）。
  - 22:16:45-22:16:58 出现大量子会话 `GetHistory: persisted converted`（原始日志 `18167-18302` 行，约 40 条），对应多个 child 的 `GetHistory called` 风暴（`raw/app_log_filtered.txt` 22:16-22:18 段）。
- 结论：restore 重发 + 新块 manifest + child list reload 构成重挂载/重渲染放大环；用户每次切子会话再切回主会话都会再次触发 `subscribe → restore(7 frames)`；若帧带 running 就再次把块拉回 WRITING（F2/F3）。

### F6. 右下角停止按钮的数据源与重启后「按了无效 / 一直可见」的候选根因
- **已证实（数据源）**；**推断（本断面具体哪一路把 runActive 置真并卡住）**；**当前不可判定（缺 renderer Redux/sessionStorage 快照）**
- 停止按钮：`AgentSessionInputbar.tsx:844` `isLoading={canAbort}`；`canAbort = topicRunActive.runActive`（`:447-453`）；`runActive := runIntent ∨ authoritativeRunning ∨ kernelProbeRunning`（`pages/agents/hooks/useTopicRunActive.ts:287`）；`stopActionEnabled = runActive ∧ ¬stopOverlay`（`:289`）。
- `runIntent` 种入源：mount 探针 `getKernelRunningState` 返回 running → `markRunIntent(topicId, 'recover')`（`AgentSessionMessages.tsx:368-394`，`:383-386`；`useTopicRunActive.ts:148-158`）；authority 轮询 `clusterSubtreeActivity` 的 `runningSessionIds` 含 root → 同样种入（`useTopicRunActive.ts:193-214`）。
- 难清除机制：`computeHasActiveAssistant` 只把 assistant 的 `pending/processing/streaming` 视为活动（`useTopicRunActive.ts:54-67`，`:193`）；当 intent 在场且 authority not-running 时：
  - `if (hasActiveAssistant) { notRunningPollsRef.current = 0; return }`（`:222-225`）——**永不进入连续 not-running 计数，`clearRunIntent` 不会被调用（`:234-240`）**；
  - `activityUnknown === true` 时直接 return（`:181-182`），同样不清。
- 快照会把 assistant 置成 sticky `processing`：`getAgentSessionHistoryEnvelope` 用 `probeKernelBusyNearRealTime` 得 `lastTurnInFlight`（`EurekaAgentService.ts:4321-4324`）并注入信封 `running: lastTurnInFlight`（`:4328-4337`）；`kernelMessagesToPersisted` 在 `lastTurnInFlight` 时把最后一条 assistant 的 `message.status` 置 `'processing'`（`:4648-4669`）；renderer `loadAgentSessionMessagesThunk` 读 `fetchResult.running === true` → `setTopicLoading(true)` + `busyReplayArmed`（`store/thunk/messageThunk.ts:2100-2107`）；`AgentSessionMessages` mount 探针见 running 亦置 loading + `markRunIntent`（`:383-386`）。
  - 若之后核已 idle 而 store 里该 assistant 仍是 `processing`（无新流/无新快照把它洗回），`hasActiveAssistant` 恒真 ⇒ `runIntent` 永远清不掉 ⇒ `runActive` 恒真 ⇒ 停止按钮常驻。
- 本断面日志证据（反向）：主进程侧多次停止均判「无运行」：
  - `22:17:02 P2 stopGovernanceChild invoked`（原始 app 日志 `18399-18400`；`raw/app_log_filtered.txt` 亦见 22:17:02 段）——用户确实点了子会话停止（或停止全停路径）；
  - `22:17:15 / 22:17:53 f39 W2 global stop no-op: runningRuns(subtree)=? (R-ALL-SILENT-NOOP)`（原始日志 `18439`、`18733`；`raw/app_log_filtered.txt` 末尾 22:17-22:18 段）；
  - `22:17:32 / 22:18:04 f39 W2 global stop root human record produced affectedRuns:0`（原始日志 `18701`、`…`；`raw/app_log_filtered.txt` 22:17-22:18 段）；
  - `F20-E1 cascade stop ... children:[] ... conservativeSubtreeStop:true`（`18701` 等）。
- 也存在 renderer 直连桥失败：`22:16:29 F20 RT D3: bridge probe unreachable; degraded clear (fail-open)`（原始日志 `18020`；`raw/app_log_filtered.txt` 22:16 段）——loading guard 降级清除，但不清 `runIntent`；用户下次点击仍按 `runActive=true`。此外 `AgentSessionMessages` 的 `consumeKernelRunningState` 可能由 `getKernelRunningState` 返回 running 播下 intent（若当时 main 的 busy mirror / sessionRelay active-turn 判为 running），证据缺口 G3。
- 注意：**停止按钮本身并不由子会话 `interrupted→running` 直接驱动**（旧 `canAbort || delegatedRunning` 已被 R17 J1 废除，见 `AgentSessionInputbar.tsx:462-469` 注释）；它由根会话 `runActive` 驱动。renderer 侧「停止→无效」与「子会话显示运行中」是两条耦合但不相同的链。

### F7. 主会话 hydration/replay 机制：每次 GetHistory 仅 2 条持久消息、快照 REPLACE + 合并回合 + 本地 SUBAGENT 块回填
- **已证实（数据面/代码路径）**；**推断（「第一条原始指令召回异常」的具体语义）**；**当前不可判定（缺首条消息原文）**
- GetHistory 调用与返回：main `ipc.ts:348-371` → `getAgentSessionHistoryEnvelope`（`EurekaAgentService.ts:4227-4338`）；renderer `AgentMessageDataSource.fetchMessages`（`:282-372`）→ `loadAgentSessionMessagesThunk`（`messageThunk.ts:2064-2172`）→ `messagesReceived({source:'history-snapshot'})`。
- 本断面：主会话 `GetHistory: persisted converted persistedCount=2` / `envelope built messageCount=2` 共 13 次（原始 app 日志 `17671/17675/17677 @22:16:24`、`18018 @22:16:29`、以及 22:16:53-22:17:01、22:17:34、22:17:58、22:18:50、22:28:11 等；`raw/app_log_filtered.txt` 17052/17090 附近）；ring `rendererProbe.messageCount=5`（`raw/ring_snapshot.json`）。
- 回合合并与 messageId 归一：`kernelMessagesToPersisted` 把两 user 之间连续 assistant 合成一条，并把所有块的 `messageId` 重写为 `currentAssistantId`（`EurekaAgentService.ts:4637-4642`）；`lastTurnInFlight` 置尾 assistant `processing`（`:4648-4669`）。因此重启后主会话是「历史快照重构形态」（user+assistant 两条主消息 + 回填 SUBAGENT 块 + 当前回合状态），与重启前 live 流 DOM 必然不同（**已证实机制**）。
- 本地 SUBAGENT 块回填：`AgentMessageDataSource.ts:387-404`（messageId 精确匹配 + `metadata.topicId` 全表匹配）与 `:468-544`（同 child 取最新终态胜者；无匹配 messageId 时按 `block.createdAt` 就近挂到 assistant 或最后一条 assistant；并按块 `createdAt` 插入消息 blocks 顺序）。
- 主会话首条原始指令异常：
  - 机制上，首条 user 消息来自核历史重建（`messages` 里 `persistedMsg.message`），若核历史只含 2 条消息，**中间所有 step/tool 记录被并入一条 assistant**（预期行为），首条 user 文本本身由核记录决定；
  - `coalesceTurnFragments` 只合并 assistant 片段、非 assistant 原引用透传（`pages/agents/components/turnCoalesce.ts:90-158`），不会改写 user 文本；
  - 但本断面出现：`eventTail` 有 1 个 `message.user`（seq 7731 @1797517123241 / 22:18:43）且同时有 `session.created`（ses_xbnb = `ses_vuvcq2khqkvmc4hmoiunxbnb`）与 `subagent-start`；`turnTrace` 记录主会话 `ses_k2...#2` `promptModelVisibleAtMs=1797516981732 (22:16:21)`、`endedAtMs=1797517123241 (22:18:43)`、`firstToolAtMs=1797516981744`（`raw/ring_snapshot.json`）——**重启后主会话发生过一次从 22:16:21 到 22:18:43 的 turn（或重放帧被记为 live turn）**，随后 22:18:43 又 spawn 新子会话 `ses_vuvcq...`。
  - 这可能就是「第一条原始指令召回异常」的现场：重启后原始指令被再次送/重放为一次运行，或事件重放被当成新回合（主 vs 重放判定属 B/C 线；A 线无法从渲染层区分）。**当前不可判定**：缺 `GetHistory` 首条 user 消息原文、核 `/session/{sid}/message` 原始记录、以及 22:16:21 谁发起了 prompt（renderer send 日志 / main send 日志在过滤面均未出现）。
- 相关 renderer 提示：主会话 `historyStateByTopic` 未置 unavailable（`rendererProbe.historyUnavailableBannerPresent=false`）；`SessionStatusStrip` 消费 `useSessionStatusView`（`AgentSessionMessages.tsx:307`、`:1491-1513`），主会话 lifecycle=interrupted/resumable=true 会按四轴呈现（`pages/agents/hooks/useSessionStatusView.ts:117-133, 168-218`），与「重启前样貌不同」同向但非异常。

### F8. 其它 renderer 侧可疑细节（已证实，作辅助）
- `useRunningDelegatedSessions` 对 unknown 记录放行反查并用 `reopenMadokaStatus`（`:166-195`），所以只要 `getGovernanceChildStatus` 返回 running（见 F1），unknown 行也会立刻进 running 集合并反复保持；15s 冷却按 child 记账（`:33`、`:171-173`），entries 变化/重载风暴触发多轮查（bridge 日志可见 22:33 前持续轮询 `ses_vuvcq`）。
- `AgentSessionMessages` mount 的 `getKernelRunningState` 与 `F20 RT D3` 守卫：桥探测失败时 fail-open 清 loading（`messageThunk.ts:392-414`；日志 `18020`），但不清 `runIntent`/`hasActiveAssistant` 的卡死条件（见 F6）。
- `Database` 层级 `DbService.updateBlocks` 对无法解析 topicId 的块记 warn 并归 Dexie（`services/db/DbService.ts:132-159`，`:140-150`），本断面 6 次 warn（见 F4），显示存在 messageId 悬空块在 store/Dexie 间漂移（F19 R4a 注释已记录同族形态，`subagentCallbacks.ts:852-871`）。
- i18n 缺失告警（`Missing key: agent.idePanel.terminalSectionSelf/terminalKindChild`）在 21:48-21:49 有出现（`raw/app_log_filtered.txt` 末尾段），但属重启前旧断面且与本次委派症状无直接关联（**推断无关**）。

---

## 三、根因候选与最小修复建议（仅建议，未改代码）

### 候选 R1（高优先级）：canonical `interrupted(resumable=true)` 在 main 被压成 `status:'running'`，renderer 全链按 running 呈现
- 证据链：F1（`EurekaAgentService.ts:7662-7674` → `useRunningDelegatedSessions.ts:186-201` / `subagentCallbacks.ts:1038-1046, 921-967`）；断面 `session_status.json` 中 `ses_vuvcq...` 与主会话 `interrupted/resumable=true`，但 `F19 R4a`、运行条/停止相关日志与用户症状显示「运行中」。
- 最小修复建议（renderer 侧不能单独根治，需主侧配合；记录供 B 线/合并修复）：
  1. 主侧 `settleTaskChildFromKernelState` 保留 canonical 语义：对 `interrupted(resumable=true)` 返回 `status:'interrupted'`（并携带 `axes/terminal_resumable` 或 `resumable:true`），**不要返回 `running`**；由 renderer 走 `mapInterruptedStatus(true) → blocked`（即既有设计，`subagentState.ts:328-333`）。renderer 分支已预备好：`reconcileRestoredTerminal` `:1014-1028`、`settleFinishOnBlock` `:546-566`、`useRunningDelegatedSessions` `:186-195`。
  2. 若主侧暂不能改：renderer 无法从 `{ok:true,status:'running'}` 区分真 running 与可续 interrupted，**必须把 `GovernanceChildStatusResult` 扩为携带 `axes`/`terminal_resumable`**（跨进程契约，需走 s0601），或至少在 renderer 对 `getGovernanceChildStatus` 的 `running` 结果叠加 `/state` 四轴二次确认（已有 `getKernelSessionState` 通道，`useSessionStatusView.ts:453-505`）再决定是否重开 WRITING。
- 最小回归：单测 `settleTaskChildFromKernelState`（interrupted resumable true → 非 running）+ renderer 消费面（interrupted true → 不出现 running bar/停止点）。

### 候选 R2（高优先级）：restored 帧 running 的无证据重开 + replay 标记丢失导致已停会话反复「委派中」
- 证据链：F2/F3（`subagentCallbacks.ts:761-811, 1038-1046, 1353-1384, 688/735-740`；`useSubagentRunning.ts:230-251`；`terminalFacts.ts:492-512`）。
- 最小修复建议：
  1. `consumeRestoredAuthorityStatus`（`:761-811`）：`status==='running'` 无 fact 分支不得直接 `reopenChildBlocksAsRunning` + `reopenMadokaStatus('running')`；**restored 帧的 running 不是新 run 证据**（注释自己也说 restored createdAt 不可作证据，`:1403-1408`），应只更新 registry 到非终态等待/保持第三态，或要求显式 `resumed:true` / 新 run 证据才重开；同时对 replay 块/终态块保持 fail-closed。
  2. `reopenChildBlocksAsRunning`（`:728-745`）不得清除 `metadata.eurekaRestored`（除非来源是 live start / resumed 真新 run）；把 `'run 重激活：同一子会话再次委派，运行中'` 并入 `isStaleTerminalDecision` 正则（`terminalFacts.ts:492-494`）或将 replay 身份只依赖 metadata 而非 decision 文案（两处重复定义 `RUN_REACTIVATED_DECISION`：`subagentCallbacks.ts:688` / `useSubagentRunning.ts:40` 需同口径）。
  3. `useSubagentRunning.ts:244-251` 仅对**非 replay 块**且正向新 run 证据时才 `noteRunStartEvidence`/`reopenMadokaStatus`；`useRunningDelegatedSessions.ts:135-153` 同理对 `isRestoredReplayBlock(entry.block)` 跳过。
  4. `reconcileRestoredTerminal` 的 `writeBackUnknownToRunning`（`:921-967`、`:1043-1046`）仅对真 running 生效（依赖 R1 的主侧修正），并对 restored replay 块不写回 WRITING。
- 最小回归：restored running 帧于已完成子会话 + 无 terminal fact → 不产生 WRITING/运行条；带 active terminal fact → 不重开；同一 restored 帧重复发射幂等。

### 候选 R3（中-高）：停止按钮常驻 / stop no-op 的 renderer 状态卡死
- 证据链：F6（`useTopicRunActive.ts:181-239, 287`；`AgentSessionMessages.tsx:368-394`；`EurekaAgentService.ts:4321-4337, 4648-4669`；日志 22:17:15/22:17:53 global stop no-op、affectedRuns=0）。
- 最小修复建议：
  1. `useTopicRunActive` 清 intent 判定中，`hasActiveAssistant`（来自持久快照的 `processing`）应带**新鲜度/上限**（例如仅本 runIntent 之后新到的 assistant 消息、或 grace 窗内），不得让 `GetHistory` 置的静态 `processing` 永久阻止 `clearRunIntent`；authority 连续 not-running ≥2 轮且无 runIntent/新流时强制清 `kernelProbeRunning`/`runIntent`。
  2. `getAgentSessionHistoryEnvelope`/`kernelMessagesToPersisted` 的 `lastTurnInFlight` 置 `processing` 应只在确实有在飞 run 时成立；renderer 落库/显示后应被后续 idle 快照/终态事件回收（当前只 `setTopicLoading`，不清 message.status）。可考虑在 `loadAgentSessionMessagesThunk` 快照 `running !== true` 时把历史 assistant 的 `processing` 降级为终态（或让 `computeHasActiveAssistant` 忽略 `turnId` 已结束/快照源的消息）。
  3. `consumeKernelRunningState`（`AgentSessionMessages.tsx:383-386`）在 `probe.running=true` 时同时置 intent；应把探针结果限时/要求 authority 确认，避免一次性误报长期保持停止键。
- 最小回归：authority idle + 历史 snapshot assistant=processing（无 live 流）→ 停止键应收回；`F20 RT D3` 降级清 loading 后 runActive 不应继续锁死。

### 候选 R4（中）：restore 重发环 + SUBAGENT_MANIFESTED 重载风暴导致 UI 持续弹出/未知旧块回灌
- 证据链：F2/F4/F5（`sessionStreamIpc.ts:527-563`；`subagentCallbacks.ts:1538-1542`；`useChildSessions.ts:798-816, 855-869`；`AgentMessageDataSource.ts:387-404, 468-544`；`useDelegatedSessions.ts:86`；原始日志 subscribe 7 次 + restore 7 次 + child list 暴刷 + 6 次「Unable to resolve topicId」）。
- 最小修复建议：
  1. subscribe-time restore 对**已存在块/已打开视图**只做幂等状态消费，不重发会改变呈现的 WRITING/running 帧；或 renderer 对 restored 重复帧只允许“升终态/去重”，永不降级回 WRITING（与 `rePutGuardSkips` 的 I-3 终态禁降级一致，`subagentCallbacks.ts:296-327`）。
  2. `useChildSessions` 对 `SUBAGENT_MANIFESTED` 增加短窗合并（当前每次建块/restore 新块即 reload），并让 restored 块不要触发与 live spawn 同级的 manifest 风暴；`childSessions` 拉取可合并同一 microtask/批处理。
  3. 「未知子会话」：`useDelegatedSessions`/`SubagentBlock`/运行条在 `subagent.name` 缺失时优先用 DB 行 name / `ref` / childSessionId 尾段，而不是直接显示“未知子会话”；restore 帧继续保证注入 `subagent`（main 已做）；同时排查旧 Dexie block 是否缺 `subagent` 并补写（属数据修复）。
- 最小回归：同一 restore 重复 N 次 → UI 不出新卡、不出现新增“正在委派”；block-only 无名条目不再显示“未知子会话”。

### 候选 R5（中，偏 B/C 线）：重启后主会话被重放/重新执行一次 turn，导致历史召回与首条指令观感变化
- 证据链：F7（`raw/ring_snapshot.json` turnTrace `ses_k2...#2` 22:16:21→22:18:43；eventTail seq 7727 `tool task（未收尾）`、seq 7729 `subagent-start`、seq 7730 `session.created ses_xbnb`、seq 7731 `message.user`；主会话 13 次 GetHistory persistedCount=2；`session_main_state.json` updated_at 22:16:14 terminal interrupted）。
- 最小修复建议（跨线）：核查冷启动后是谁在 22:16:21 触发主 turn（核自动续跑 / 桥重放 / renderer 探针/恢复发送）；若属重放帧被当 live，应在 C 线区分 replay 与 live（游标/游标序列/turnId），B 线避免把重放帧登记为新 turn；renderer 侧避免 `consumeKernelRunningState`/`markRunIntent` 把重放当新 run 驱动 loading/停止键。首条消息显示层应锁定核历史重建结果并在恢复后做一次幂等对账，而不是多次 `messagesReceived` REPLACE/合并（当前 13 次 GetHistory）。
- 当前不可判定：缺 22:16:21 触发源日志与首条消息原文。

---

## 四、证据缺口（影响三值判定的关键缺项）

- **G1（高）**：未冻结 restored 帧原始载荷（`sessionStreamBus.publish` 的 `rawValue`：`restored/status/subagent.name/kind/ref/childSessionId/...`），也未冻结 renderer `subagent-start(restored) authority status consumed` / `SUBAGENT block created` / `F20 B6` 日志。无法直接证明 22:16:21 起的 7 个 restored 帧的 `status` 真值（`running` vs 缺省→UNKNOWN）。
- **G2（高）**：未冻结 renderer 运行时状态——Redux `messages`/`messageBlocks.entities`、`subagentStateRegistry` 记录、`terminalFacts`（localStorage/sessionStorage）、`runIntent`、`subagentStopIntent`、`delegatedRunning` 派生、以及 Dexie `message_blocks` 全表（尤其 `blk_subagent_*` 的 `subagent.name/ref/status/metadata.topicId/messageId/decision/createdAt`）。因此：
  - 「未知子会话」具体命中的 block 列表不可判定；
  - 停止按钮常驻的那一路（runIntent vs kernelProbe vs authority）不可判定；
  - 哪些块处于 WRITING 且无 terminal fact 不可判定。
- **G3（高）**：未冻结 `getGovernanceChildStatus` 在 22:16-22:18 的实际返回体（main 未 log status/decision），也未冻结主会话 22:16:21 的 `getKernelRunningState` 返回（running/source）与 `clusterSubtreeActivity` 返回（runningRuns/activityUnknown）。因此 F1 的 renderer 收到 `running` 是以「main 代码映射 + 断面 `/state` interrupted/resumable=true + bridge 轮询」为依据的强推断，不是逐帧实证。
- **G4（高）**：未冻结 `GetHistory` 原始信封（`raw` 未被保存）：主会话 `persistedCount=2` 的两条消息原文、`blocks` 构成、首条 user 消息内容、`running` 字段、`projectionSeq`、`lastCompacted*`。因此「第一条原始指令召回异常」的具体内容异常**当前不可判定**。
- **G5（中）**：未冻结 `settleFromParentTaskPart` 的父会话 task part 状态（pending/running/completed）；eventTail 仅见 `tool task（未收尾）`（seq 7727），不足以确认 7 个 restored 帧各自是否被该分支标成 `running`。
- **G6（中）**：无原始 renderer DOM/CDP 快照（`rendererProbe` 仅含 messageCount=5、clusterTree.nodeCount=0、blankSuspected=false 等有限字段），无法复核主会话「样貌」差异与消息顺序。
- **G7（中）**：`raw/agents_db_readonly.json` 只含表/schema（首轮 SQL 失败）；本次只读补充查询得到 main 直系 7 子行 name 非空（未写入 raw，仅本报告记录）；未包含 `session_messages`、Dexie 数据。

---

## 五、与只读/边界声明

- 本次仅读取文件、只读 SQLite、只读日志检索；未修改任何源码、未写 `current-note.md`、未调用 Homura、未重启/终止任何进程。
- 输出文件：`D:\eureka_agent\test_reports\incident_20261217_restart_delegation\A_renderer_findings.md`
