# Lane A · 渲染层 `TurnConvergenceError`（D_div 文案）精确触发决策表

> 只读分析 lane；未改动任何源码。栈指向打包产物 `cherry-studio-v1.9/out/renderer/assets/useAgentClient-CjG2AWwl.js`，本报告已逐行与 `cherry-studio-v1.9/src/renderer/src/**` 源码对照（分支/语义一致；打包行号与源码行号映射见 §1 与文末注）。

## 结论先行（5 行）

1. **三帧定位确证**：159127 = `buildTurnConvergedError` 里 `new Error(TURN_CONVERGED_TEXT[reason])`（`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:241-244`，`new Error` 在 :242）；161899 = SSE 路径 `onConverge` 内的局部函数 `fallback$1()` 的 `callbacks.onError?.(buildTurnConvergedError(reason))`（`cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1519-1524`，调用在 :1523）；**161908 = 该 `fallback$1()` 在 `connectionRecoveryCoordinator.tryResumeOnSentinel(recoverySessionId).then(outcome => ...)` 之后、outcome 不属于 `{'resumed','settled','busy'}` 且消息仍活动时的那次调用**（源码 `messageThunk.ts:1532-1538`，`fallback()` 在 :1537；产物对应 161905-161908）。**不是** flag-off/无绑定直落分支（产物 161902）、**不是** `.catch` 分支（161911）、**不是** channel 路径（`channelFallbackConverge`：源码 3469-3471 / 产物 163065）。
2. **reason 逐字确证 = `D_div`**：现场文案 `回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。` 与 `TURN_CONVERGED_TEXT.D_div`（`turnConvergenceSentinel.ts:236`；产物 159122）逐字一致；与 `D_self`（:237，措辞「通道重连后 15s 未收到任何事件」）/`D_ack`（:235）/`D_end`（:238）均不同。
3. **D_div 触发 = 5 个合取条件**（`turnConvergenceSentinel.ts:426-433`）：① `hadExecutionEvidence`（已收到非 `raw init` chunk）② 定向探针 `reachable` ③ `kernelSessionId` 非空 ④ `busy === false` ⑤ `now - lastEventAt >= 15_000ms`；外层还需消息仍活动、未超 30min 寿命、`bridgeBaseUrl` 非空、未先命中 D_end（流结束 ≥3s）/D_ack（零证据 ≥90s）。
4. **定向探针（哨兵用）与全表探针（协调器 reconcile 用）是两条不同数据链**：哨兵走 `GET /api/session/{sid}/state`（`probeKernelSessionBusyFromBridge`，`turnConvergenceSentinel.ts:179-231`）；`tryResumeOnSentinel` 内的 `reconcileKernelTruth` 走 `GET /api/session/status` 全表 busy 集 + `GET /api/session/{sid}/message` 消息投影（`kernelTruth.ts:156-194`）。**产生报错的直接充分链 = 定向答「非 busy」且触发 D_div → tryResume 探针 attribution ∈ {`truncated`,`absent`,`unreachable`}（或 done 但采纳门失败/探针异常/30min 超时）→ 返回 `'fallback'` → 栈帧 161908 落 `fallback$1()`**。
5. **重大代码级发现（根因候选，非仅概括）**：Prokaryon 默认核的 `/api/session/{sid}/message` 投影里，`_normalize_prokaryon_message` 只写 `time.created`（`modules/模块0_核适配层/u0_kernel_adapter.py:2465-2467`，全文件无给消息写 `time.completed` 的 /message 投影分支；`u0_kernel_adapter.py` 的 `time.completed` 仅在 SSE 事件映射 `_map_assistant_message` 到 `session.next.step.ended` 处出现，:3471-3476），且 prokaryon 执行面不产 `step-finish` part（`modules/模块i_EurekaProkaryon/session/execution.py` 的 durable 事件仅 `part.text/part.text.started/delta/ended`、`part.reasoning*`、`tool.call/tool.result`、`message.user/message.assistant`，无 `step-start/step-finish`，见 :5610/:5671/:5696/:5754/:6029/:6050/:6079/:6113；`u0_kernel_adapter.py:2602` 的 `step-finish` 分支只在输入 parts 真带该类型时触发）。因此 `reconcileKernelTruth` 的 `assistant-completed`（`kernelTruth.ts:134`）在默认 Prokaryon 投影下几乎不可达 → `attribution` 只能落 `truncated`/`absent`（或 `unreachable`）→ `tryResumeOnSentinel` 在 :510 `if (truth.attribution !== 'done') return 'fallback'` → 必然落入 D_div 报错，**而不是**恢复成功。

---

## 1. 栈三帧逐帧定位（产物 vs 源码）

| 栈帧（打包产物） | 产物原文（行号） | 源码落点（file:line） | 命中的分支 | 判定 |
|---|---|---|---|---|
| `buildTurnConvergedError (...:159127:18)` | `159127: const error$2 = new Error(TURN_CONVERGED_TEXT[reason]);`（函数体 159126-159130；`name` 置 `TurnConvergenceError` 在 159128） | `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:241-244`（`new Error` 在 `:242`） | 以 `reason` 查 `TURN_CONVERGED_TEXT` 构造 Error | 唯一构造点；消息文本由 `reason` 决定 |
| `fallback$1 (...:161899:26)` | `161897: const fallback$1 = () => {` / `161898: sseConvergenceErrorEmitted = true;` / `161899: callbacks.onError?.(buildTurnConvergedError(reason));` / `161900: };` | `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1519-1524`（`:1523` 为 `void callbacks.onError?.(...)`） | SSE 路径 `startTurnSentinel({ onConverge })` 内的 `fallback` 闭包 | 确证为 SSE 路径的收敛失败回调（channel 路径的等价物是 `channelFallbackConverge`/`emitChannelConvergeError`，`messageThunk.ts:3469-3471`、`:3601-3608`，产物 `163065`，不在本栈） |
| `...:161908:6`（无函数名） | `161905: connectionRecoveryCoordinator.tryResumeOnSentinel(recoverySessionId).then((outcome) => {` / `161906: if (outcome === "resumed" \|\| outcome === "settled" \|\| outcome === "busy") return;` / `161907: if (!isActiveAssistantStatus(...)) return;` / `161908: fallback$1();` / `161909: }).catch(() => { ... 161911: fallback$1(); });` | `messageThunk.ts:1532-1538`（whitelist `:1535`；active 复核 `:1536`；`fallback()` `:1537`；catch `:1539-1542`） | **`tryResumeOnSentinel` 已 resolve、outcome 不在 `{'resumed','settled','busy'}`、且消息仍活跃时的 `.then` 分支** | **确证**：该帧不是 161902（flag off / `!hasBinding` 的直落分支），也不是 161911（`.catch`）；因此调用当时 `isConnectionRecoveryEnabled()===true` 且 `connectionRecoveryCoordinator.hasBinding(recoverySessionId)===true`（源码 `messageThunk.ts:1528-1531`）。结合 §4，唯一可达的 outcome = `'fallback'`（`'disabled'` 仅在两次读 flag 之间被切换时可能） |

**产物 vs 源码差异**：产物是 bundler 重命名（源码局部名 `fallback` → 打包 `fallback$1`）并压缩行号；三帧对应的控制流与源码分支逐条一致，**未发现语义差异**。打包栈里的绝对路径 `file:///D:/Eureka/Eureka Agent/resources/app.asar/out/renderer/assets/useAgentClient-CjG2AWwl.js` 是目标机 asar 内路径；本仓 `cherry-studio-v1.9/out/renderer/assets/useAgentClient-CjG2AWwl.js` 为同内容核对源（本报告所有 bundle 行号均为该文件）。

**栈还能排除的路径**：
- 排除 `D_ack/D_self/D_end`：见 §2 文案逐字比较。
- 排除“无绑定/开关关闭直落”：产物 161902 不在栈上；且 161908 在 `.then` 回调内。
- 排除“协调器抛异常走 catch”：产物 161911 不在栈上；161908 位于正常 resolve 回调。
- 排除 channel 路径：产物 channel 侧调用 `emitChannelConvergeError(buildTurnConvergedError(reason))`（产物 163065；源码 3469-3471），不会经过 `fallback$1`（SSE 局部闭包，产物 161897-161900）。

---

## 2. 文案反推 reason：逐字比对

现场错误消息：
`回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。`

`TURN_CONVERGED_TEXT` 四值（源：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:234-239`；产物：`useAgentClient-CjG2AWwl.js:159120-159125`）：

| reason | 文案（原文） | 源码行 | 产物行 | 与现场逐字比对 |
|---|---|---|---|---|
| `D_ack` | `回合受理超时：等待内核受理超过 90s 无任何执行响应（可能因通道中断），已按中断结算。可重试。` | `turnConvergenceSentinel.ts:235` | `159121` | 不一致（前缀/超时值不同） |
| **`D_div`** | `回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。` | **`turnConvergenceSentinel.ts:236`** | **`159122`** | **完全一致（含「持续 15s 以上」与句末「可重试。」）** |
| `D_self` | `回合中断：通道重连后 15s 未收到任何事件，已按中断结算。可重试。` | `turnConvergenceSentinel.ts:237` | `159123` | 不一致（「内核已收口但渲染侧未收到终态（持续 15s 以上）」vs「通道重连后 15s 未收到任何事件」） |
| `D_end` | `回合中断：响应流已结束但未收到终态，已按中断结算。可重试。` | `turnConvergenceSentinel.ts:238` | `159124` | 不一致（无「内核已收口」「持续 15s 以上」） |

**结论：`reason === 'D_div'`，且由 `buildTurnConvergedError('D_div')` 生成的 `Error.name='TurnConvergenceError'`（:243；产物 159128）与栈第一帧类名一致。**

---

## 3. `D_div` 触发的全部必要前置条件（哨兵 tick 顺序）

> 代码主文：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts`；打包：`useAgentClient-CjG2AWwl.js:159028-159321`。
> 触发节拍：`POLL_INTERVAL_MS = 5_000ms`（`:99`；产物 159033），`tick()` 每次由 `setInterval` 驱动（`:342-351`；产物 159196-159203）；所有判定 = 时间戳差（`:369` `const now = this.now()`）。`D_div` 最早可在 `lastEventAt + 15s` 之后的下一个 5s 节拍命中（实际滞后 ∈ [15s, ~20s]）。

### 3.1 tick() 门禁与阈值（按执行顺序）

| # | 条件/步骤 | 源码 `turnConvergenceSentinel.ts` | 产物 `useAgentClient-CjG2AWwl.js` | 通过值（D_div 必需） | 不满足后果 |
|---|---|---|---|---|---|
| 0 | `!disposed && !convergedReason` | `:365` | `159213` | true | 已收敛则不再 tick |
| 0.1 | `!tickInFlight` | `:366` | `159214` | 上一拍已结束 | 否则返回 null 本拍跳过（`finally` `:438` 复位） |
| 0.2 | `isMessageActive()` | `:371-374` | `159218-159221` | true：`status ∈ {PROCESSING, PENDING, SEARCHING, INTERRUPTED}`（`messageThunk.ts:170-174`；产物 161083；SSE 侧 `resolveActiveId()` 经 BlockManager 别名解析，`messageThunk.ts:1399`、`:1514`） | false ⇒ `dispose()` 收兵，不出错 |
| 0.3 | 生存期 `now - startedAt < maxLifetimeMs`（`T_MAX_MS = 30*60_000`） | `:375-378`；常量 `:101`；`startedAt` 构造 `:293` | `159222-159225`；`159028-159035`（T_MAX） | true（<30min） | 超 30min ⇒ `dispose()`，无收敛错误 |
| 1 | **D_end 先判**：若 `streamFinishedAt !== null && now - streamFinishedAt >= T_END_GRACE_MS(3_000)` 即 `fire('D_end')` | `:380-381`；常量 `:98`；`noteStreamFinished` `:331-334` | `159226` | 本拍不得命中 D_end：`streamFinishedAt === null` 或未满 3s | 命中会先产出 D_end 文案，而不是 D_div |
| 2 | **D_ack 先判**：`!hadExecutionEvidence && now - startedAt >= T_ACK_MS(90_000)` 即 `fire('D_ack')` | `:384-385`；常量 `:95` | `159227` | D_div 要求 `hadExecutionEvidence===true`（见 #7），故 D_ack 不满足 | 命中产出 D_ack 文案 |
| 3 | `base = bridgeBaseUrl()` 非空 | `:388-389`；接线 `messageThunk.ts:1516` | `159228-159229`；`161894` | `getState().runtime?.bridgeBaseURL` 为真串 | 为 null/空 ⇒ 整段桥探针跳过，D_div 永不 fire |
| 4 | `kernelSessionId = opts.kernelSessionId?.()` | `:390`；接线 `messageThunk.ts:1515`；解析器 `:177-191` | `159230`；`161893`；`161084-161093` | 非空字符串（D_div 条件含 `kernelSessionId &&`；见 #7/:429） | 为空 ⇒ `resolveBusyEvidence` 走全表回退（见 §3.3），且 D_div/D_self 因 `kernelSessionId` 假而不触发（`:420`/`:429`）⇒ 只能 D_ack/D_end |
| 5 | 逗留 `resolveBusyEvidence(base, sid)` 得 `{reachable, busy}` | `:393`；实现 `:449-475` | `159231`；`159249-159281` | 继续 #6-7 | — |
| 5.1 | 探针期间被 dispose/已收敛则直接返回 | `:394` | `159232` | 未变 | 返回旧 convergedReason，不重复 fire |
| 5.2 | `!reachable` → `bridgeDownSince`/`bridgeDownProbeCount` 记账；`reachable && bridgeDownSince!==null` → 连续 ≥2 拍不可达后置 `reconnectAt=now`（D_self latch） | `:395-407` | `159233-159240` | 本拍 `reachable===true`（D_div 条件 :428） | `reachable=false` ⇒ D_div 条件为假；反复不可达只影响 D_self |
| 6 | **D_self 先判**：`hadExecutionEvidence && reconnectAt!==null && now-reconnectAt >= T_SELF(=15_000) && lastEventAt <= reconnectAt && reachable && kernelSessionId && !busy` 即 `fire('D_self')` | `:414-424`；常量 `:97` | `159241` | 若同时满足 D_self 会先产出 D_self 文案（现场文案是 D_div ⇒ 这些条件中至少一项不成立，例如 `reconnectAt===null` 或 `lastEventAt > reconnectAt`） | 命中产出 D_self 文案（不是本错） |
| 7 | **D_div 本判**（全合取）：`hadExecutionEvidence && reachable && kernelSessionId && !busy && now - lastEventAt >= T_DIV(15_000)` | **`:426-433`**；`T_DIV_MS :96` | **`159242`**；`159030` | **五条件全 true** | 任一假 ⇒ 本拍返回 null，继续下一拍（下一拍重新探测） |
| 8 | `fire('D_div')` 内终检与回调 | `:477-493` | `159282-159299` | ① `convergedReason===null`（`:478`）② 再查 `isMessageActive()`（`:480`）true，否则 dispose 且不回调（`:481-482`）③ 置 `convergedReason='D_div'` + `dispose()`（`:484-485`）④ 调 `onConverge(reason)`（`:487`）；回调异常仅 warn 不反噬（`:488-491`） | 不通过则无错误 |

### 3.2 `hadExecutionEvidence` / `lastEventAt` 如何被 chunk 刷新（哪些 chunk 算执行证据）

| 项 | 源码 `turnConvergenceSentinel.ts` | 产物 | 说明 |
|---|---|---|---|
| 初始化 | 构造 `:293-294`：`startedAt = now()`；`lastEventAt = startedAt` | `159293-159294` | 即使零 chunk，D_div 的 `lastEventAt` 也从哨兵创建时刻起算（但 D_div 还要求 `hadExecutionEvidence=true`，故必须至少有一个非 init chunk） |
| `noteChunk(chunk, at?)` | `:323-328` | `159183-159188` | ① 若 `disposed || convergedReason || !chunk` 直接 return；② **唯一排除**：`chunk.type === 'raw' && chunk.rawValue?.type === 'init'`（`:325`）；③ 其余**任何 chunk**：`hadExecutionEvidence = true`（`:326`）且 `lastEventAt = at ?? now()`（`:327`） |
| 哪些 chunk 算执行证据 | 由 `withSentinelObservation` 逐帧喂入：`turnConvergenceSentinel.ts:540` `sentinel.noteChunk(value)`（产物 `159319`） | — | **除 `raw init` 外全部算**：`text-delta`/`reasoning-delta`/`tool-call`/`tool-result`/`tool-error`/`file`/`source`/`error`/`raw`（非 init）/`start`/`step-*` 等一律刷新 `lastEventAt`；`raw init`（建会话即发、先于 prompt）不算。注意：SSE 路径里 `LLM_RESPONSE_CREATED` 直接喂 `streamProcessorCallbacks`（`messageThunk.ts:1552`），不经过 sentinel 包装流，不计入 |
| 终态帧收兵 | `:541-543`：`value.type === 'finish' \| 'error' \| 'abort'` → `noteTerminalFrame()`（`:337-339` → `dispose()`）；随后 `onTerminal` 回调（`messageThunk.ts:1682-1687`：`notifyTerminalFrame` + 迟到 finish 清理错误块） | `159193-159195` | 只要 sentinel 看见过任一 finish/error/abort 帧就 dispose，D_div 不可能再 fire ⇒ **本错产生时 sentinel 从未见到终态帧** |
| 流结束（D_end 计时） | `noteStreamFinished(at?)` `:331-334`；SSE `finally` 里 `sentinel?.noteStreamFinished()`（`messageThunk.ts:1717`） | `159189-159192` | 只记录首次 `streamFinishedAt`；满 3s 后 D_end 先于 D_div 触发 |
| 代际过滤 | `withSupersedeGate` 包在 `withSentinelObservation` 外层（`messageThunk.ts:1678-1690`） | — | 被重投超越的旧代尝试的帧在到达 sentinel 前被丢弃；sentinel 只观测当前代（`isSuperseded()` 过滤） |
| 测试配置 | `__setTurnSentinelTestConfigForTest`（:115）可覆写阈值；生产为 null → 用默认常量（构造 `:287-292`） | — | 生产 `testConfig === null` ⇒ 15s/5s/90s/3s/30min 为生效值 |

### 3.3 定向探针 `probeKernelSessionBusyFromBridge` 的状态映射（哨兵 tick 实际用的分支）

> 生产 options（`messageThunk.ts:1513-1544` / channel `:3588-3596`）**没有注入** `probeSessionBusy` / `probeKernel`，故 `resolveBusyEvidence`（`:449-475`）走：
> - `if (opts.probeSessionBusy)` `:453-458` → 生产不命中；
> - `if (opts.probeKernel)` `:459-464` → 生产不命中；
> - **`if (kernelSessionId)` `:465-469` → 默认定向 `probeKernelSessionBusyFromBridge(base, kernelSessionId)`**；
> - else `:471-474` → 缺 sid 时回退全表 `probeKernelBusyFromBridge(base)`，**强制 `busy:false`**（但 D_div 另有 `kernelSessionId &&` 拦截，故缺 sid 时 D_div 不启用，仅取 reachable 供 D_self 重连 latch 用；注释 `:447`/`:471`）。

`probeKernelSessionBusyFromBridge(base, sid)`（`turnConvergenceSentinel.ts:179-231`；产物 `159067-159119`）发起 `GET {base}/api/session/{encodeURIComponent(sid)}/state`，超时 `AbortSignal.timeout(PROBE_TIMEOUT_MS=5000)`（`:186-188`；产物 159073）。响应→结果映射（**逐条**）：

| 端点回答（HTTP/body） | 源码行 | 返回 `{reachable,busy}` | 对 D_div 的含义 |
|---|---|---|---|
| `res.status === 404`（任意 body，最先判） | `:190`（产物 159074-159077） | `{reachable:true, busy:false}` | **可满足 D_div 的 `reachable && !busy`**（404 被等价当作“核已收口/会话不在核运行态”） |
| 非 404 且 `!res.ok`（400/401/409/500/502/503/504…） | `:191`（产物 159078） | `failClosed = {reachable:false, busy:false}`（:184） | **不触发 D_div**（reachable false）；记账 bridgeDown |
| 2xx 但 body 读取失败/空串/JSON 解析失败 | `:192-206`（:198/:201-202） | failClosed | 不触发 D_div |
| body 非对象 / `body.data`（若存在则解包）非对象 | `:208-210`（产物 159091-159092） | failClosed | 不触发 D_div（形状漂移 fail-closed） |
| `view.state` 非 string / 缺失 | `:212-213`（产物 159094-159095） | failClosed | 不触发 D_div |
| `state === 'running'` 或 `'stopping'` | `:215-217`（产物 159097-159102） | `{reachable:true, busy:true, bytes}` | busy=true ⇒ **不触发 D_div**（合法长静默/等待子任务保护线） |
| `state === 'idle'` 或 `'terminal'` 且 `view.active === true` | `:218-221`（产物 159103-159112） | `{reachable:true, busy:true, bytes}` | 加固分支：**busy=true ⇒ 不触发 D_div** |
| `state === 'idle'` 或 `'terminal'` 且 `view.active !== true`（false/缺失） | `:218-221` | `{reachable:true, busy:false, bytes}` | **可满足 D_div** |
| `state === 'unavailable'` 或未知 state / default | `:222-225`（产物 159113-159114） | failClosed | 不触发 D_div（reachable false，注释明确“不得当 idle”） |
| 网络异常/超时/Abort | `:227-230`（产物 159116-159118） | failClosed | 不触发 D_div |

> 注：`bytes` 仅计入 `lastProbeBytes`（`:456`/`:468`；观测用），不参与判定。

**`kernelSessionId` 解析来源**（`messageThunk.ts:177-191`；产物 `161084-161093`；另见 `:1406`/`:1423`/`:1515`）：
1. 取当前解析出的活动 assistant 消息 `state.messages.entities[messageId]?.agentSessionId`——**非空即返回**（`:183-184`）；
2. 否则倒序扫 `state.messages.messageIdsByTopic[topicId]`，返回**该 topic 最新一条带 `agentSessionId` 的消息**的值（`:185-189`）；
3. 都没有 → 返回 `undefined`（`:190`）。
- 为空时：哨兵 `resolveBusyEvidence` 回退全表（`:471-474`，`busy` 恒 false），D_div/D_self 因 `kernelSessionId` 假而**不启用**（`:420`/`:429`）；D_ack/D_end 仍可触发；但若 D_div 文案已出现，说明 **tick 时刻 sid 一定非空**。若在 `onConverge`→`tryResumeOnSentinel` 重新 `probe(binding)` 时 sid 变 undefined，则 `reconcileKernelTruth` 首行 `if (!base || !sid) return unreachableTruth()`（`kernelTruth.ts:160`）→ attribution `unreachable` → `'fallback'` → 同样落 D_div 报错。

---

## 4. `tryResumeOnSentinel` 返回 `'fallback'` / `'busy'` 的全部分支

> 源码：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/connectionRecoveryCoordinator.ts:481-526`（产物 `159692-159729`）；`SentinelResumeOutcome = 'resumed' | 'settled' | 'fallback' | 'disabled' | 'busy'`（`:86`）。`probe(binding)` 在 `:653-659`，默认 `deps.reconcile` 绑定 `reconcileKernelTruth`（`:222-229`，传 `bridgeBaseUrl`/`kernelSessionId`/`turnStartedAt`）。

### 4.1 `tryResumeOnSentinel` 逐分支表

| 顺序 | 条件 | 源码行 | 返回 outcome | 调用方（SSE `messageThunk.ts:1535` / 产物 161906）是否 fallback 报错 |
|---|---|---|---|---|
| 1 | `!isConnectionRecoveryEnabled()` | `:482` | `'disabled'` | 否（但外层 161901 已先查 flag，正常 race 外不可达；若真返回 disabled 且 `.then` 白名单不含 disabled ⇒ 会 fallback 报错） |
| 2 | `!st \|\| !binding`（无状态或无绑定） | `:483-485` | `'settled'` | 否（白名单含 settled） |
| 3 | `st.inFlightPromise` 存在 → `await` 等它结束（catch 仅留痕） | `:486-492` | 继续 | — |
| 4 | `!binding.isMessageActive()` | `:493` | `'settled'` | 否 |
| 5 | `now() - binding.turnStartedAt > RECOVERY_CONSTANTS.LIFETIME_MS`（30min，`:52`） | `:494` | **`'fallback'`** | **是**（长回合超 30min） |
| 6 | `try { truth = await this.probe(binding) }` | `:495-496`；`probe` `:653-659` | 异常落 :519 catch | **catch 返回 `'fallback'`（:519-524）→ 是** |
| 7 | probe 后 `!binding.isMessageActive()` | `:497` | `'settled'` | 否 |
| 8 | `truth.attribution === 'busy'` | `:498-508` | **`'busy'`**（并记 `st.lastAttribution`，日志 “kernel busy, hold (R14 A: no fallback)”） | **否**（白名单含 busy；继续 processing，不落错误块） |
| 9 | `truth.attribution !== 'done'`（即 `truncated`/`absent`/`unreachable` 任一） | `:510` | **`'fallback'`** | **是** |
| 10 | `attribution === 'done'` → `setPhase('pulling','sentinel-precheck')` → `result = await binding.pullResume(truth)` | `:511-512` | 继续 | — |
| 10a | `result.ok === true` | `:513-515` | `'resumed'`（并 `unregister(sessionId,'resumed-sentinel')`） | **否**（白名单含 resumed；已恢复 success，不落错误块） |
| 10b | `result.ok === false` | `:516-518` | **`'fallback'`**（并 `unregister('resume-gate-…')`） | **是** |
| 11 | 上述 try 块内任意 `throw`（probe/pullResume 等） | `:519-525` | **`'fallback'`**（日志 “sentinel pre-check failed (fallback to R4)”） | **是** |

**结论：本栈帧命中的 outcome 只能是 `'fallback'`。** `'busy'` 不会报错（会 return 继续 processing）；`'resumed'`/`'settled'` 同样不报错；`'disabled'` 在 161901 已检查 flag 为真后不可能（除极窄 flag 翻转 race）。

### 4.2 `reconcileKernelTruth` 的 attribution 五值（决定 #8/#9/#10）

> 源码：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/kernelTruth.ts:156-194`（产物 `159399-159437`）。它**只**用全表 `probeKernelBusyFromBridge`（GET `/api/session/status`）判 busy，**不调用**定向 `/state`；校验顺序 = `/healthz` → `/api/session/status` → `/api/session/{sid}/message`。

| attribution | 生成条件（源码行） | 后续 in `tryResumeOnSentinel` | 是否导致 D_div 报错 |
|---|---|---|---|
| `'unreachable'` | ① `!base \|\| !sid`（`:160`）② `/healthz` 非 ok 或 throw（`:162-167`）③ 全表 `probeKernelBusyFromBridge` `reachable=false`（`:169-170`；含非 2xx / JSON 非 `{data: string[]}` / 网络超时；见 `turnConvergenceSentinel.ts:132-151`）④ `/api/session/{sid}/message` 非 ok/throw（`:177-178`/`:182`）⑤ `parseKernelMessages(raw)` 返回 null（`:184-185`：`data` 不是数组/形状非法） | 非 done → `'fallback'`（:510） | **是** |
| `'busy'` | `/healthz` ok ∧ 全表 `busyIds.includes(sid)`（`:171-173`；busy 集来自 `probeKernelBusyFromBridge` 的 `body.data` 数组） | `'busy'`（:498） | **否**（守住，不出错） |
| `'done'` | 全表不含 sid ∧ message 投影解析成功 ∧ `classifyKernelTraces` 得 `assistant-completed`：存在本回合（`created >= turnStartedAt - CLOCK_SLACK_MS(5000)`，`:128`/`:31`）`type==='assistant'` 记录满足 `time.completed` 为 number 或 `content` 内含 `{type:'step-finish'}`（`:134`；解析 `parseKernelMessages` `:90-116`，completed 取 `time.completed` `:110`、hasStepFinish 取 `part.type==='step-finish'` `:104`） | 进入 B 三门（:512）→ ok=`'resumed'`，否=`'fallback'` | 仅三门/采纳失败时**是** |
| `'truncated'` | 全表不含 sid ∧ 投影成功 ∧ 本回合记录有 assistant 但无一 completed（`assistant-open`，`:135`）或仅 user（`user-only`，`:146-147`） | 非 done → `'fallback'`（:510） | **是** |
| `'absent'` | 全表不含 sid ∧ 投影成功 ∧ 本回合记录 `traces === 'none'`（无本回合 user/assistant 记录；`:131`/`:187-192`） | 非 done → `'fallback'`（:510） | **是** |

**补充 - `attribution === 'done'` 后的采纳门（`checkAdoptionGates`，`kernelTruth.ts:209-222`；`buildPullResume`，`messageThunk.ts:465-524`）**：
- B1 completed 证据门（truth.attribution==='done' 且 lastAssistant 带 completed/step-finish；`:214-216`）；
- B2 映射门：`localMsg.agentSessionId` 为空或等于 `kernelSessionId()`（`messageThunk.ts:480-483`；否则 `b2-not-mapped`）；
- B3 单调门：`normText(kernelText).includes(normText(localText))`（本地空放行；`:218-220`）；
- 采纳后校验：`loadAgentSessionMessagesThunk` 之后，resolved 消息 `status===SUCCESS` 或存在同 topic+同 agentSessionId+role assistant+status success 的 adopted 消息（`messageThunk.ts:491-511`；`hasAdoptedSuccess` `kernelTruth.ts:228-240`），否则 `{ok:false, detail:'post-adopt-status-not-success'}`；
- 任一不 ok → `tryResume` `:516-518` 返回 `'fallback'` → 报错。

**关键：全表 busy 集 vs 定向 `/state` 的数据路径完全不同**：
- 定向（哨兵 tick）：`GET /api/session/{sid}/state` → bridge `_handle_native_session_state`（`modules/模块0_核适配层/u0_http_bridge.py:10890-10943`）→ `fetch_session_state`（`u0_kernel_adapter.py:6010-6051`，404→`TX_NOT_FOUND` `:6021-6022`，native 走 `_tx_validate_state_view` `:6028-6049`，compat 走 `_tx_state_from_compat` `:5706-5787`，busy→`running/active=true` `:5710-5711`，idle→`idle/active=false` `:5708-5709`，terminal→`terminal/active=false` `:5712-5713`，`state="unavailable"`→`TX_UNAVAILABLE`；桥契约校验 `_bp2_state_view_problem` `u0_http_bridge.py:6385-6431` 失败→502；`TX_NOT_FOUND`→404 `_bp2_map_upstream_error:5827-5831`，其它 TX→503 `:5836-5837`）→ kernel http_api 路由 `GET /session/{id}/state`（`modules/模块i_EurekaProkaryon/session/http_api.py:1787-1790`）→ `RouterService.state`（`modules/模块i_EurekaProkaryon/session/router.py:2548-2590`）→ 活跃 shard `GET /session/{id}/state`（`:2576`）或 durable frame（`:2551-2558`）→ `execution.state()`（`modules/模块i_EurekaProkaryon/session/execution.py:8435-8445`，返回 `sess.frame()` `:1405-1466`）。
- 全表（reconcile 的 busy）：`GET /api/session/status`（`turnConvergenceSentinel.ts:137`）→ bridge `_handle_session_status`（`u0_http_bridge.py:9469-9523`）→ `fetch_busy_session_ids()`（`u0_kernel_adapter.py:2866-2888`：只保留 `info.get("type") != "idle"`，非 dict body 抛 `KernelShapeError`）→ kernel http_api `GET /session/status`（`session/http_api.py:1791-1801`）→ `_opencode_session_status`（`:686-725`）→ 快速路径 `_compute_opencode_session_status_fast`（`:623-678`）→ `_collect_busy_ids`（`:467-502`）→ `service.active_session_ids()`（RouterService 实现 `router.py:2592-2664`；shard 实现 `execution.py:8447-8457`）。**`RouterService.active_session_ids` 先并入 router 内存 `_meta` 中 `state==_busy` 且非 durable 的会话（`router.py:2608-2612`），再逐个 alive shard 发 `GET /session?state=busy&limit=200&reclaim=0`（`:2633`），有界 10 页/3s（`:2655`/`:2623-2625`），不完整返回 `complete=False`**；http_api `_collect_busy_ids` 遇 `complete=False` 或异常抛 `EUREKA_NOT_READY`(503)（`:494-499`）。
- 全表 fast 路径还有一层「候选确认」：对候选 `sid ∈ busy_ids`，调 `service.state(sid)` 求帧，**只有 `frame.state == 'busy'` 才加入 `confirmed_busy`**（`http_api.py:640-651`）；异常或 state 缺失则按候选 busy 并置 uncertain（`:644-655`）；其余行按 `session_id in confirmed_busy` 标 `type:'busy'|'idle'`（`:661`）。这也意味着：**全表 busy 集是「`active_session_ids()` 候选 ∩ `service.state(sid)` 复核仍 busy」**，不是单纯 shard 扫描结果。

---

## 5. 「渲染层要打出这条错误，桥/核必须给出什么样的回答」——可校验判据句

### 5.1 判据句（可直接按行复核）

> **要生成现场这条 `TurnConvergenceError`（D_div 文案），在 D_div 触发拍 `t` 与随后 `onConverge` 时刻必须同时满足下列条件：**
>
> **A. 渲染侧状态机（`turnConvergenceSentinel.ts`）**：消息仍活跃（`isMessageActive()===true`，`:371`/`:480`；SSE 侧状态 ∈ `{PROCESSING,PENDING,SEARCHING,INTERRUPTED}`，`messageThunk.ts:170-174`）；哨兵未超 30min（`:375`）；未命中 D_end（`streamFinishedAt===null` 或 `now-streamFinishedAt < 3000`，`:380`）；`hadExecutionEvidence===true`（`:427`，已见至少一个非 `raw init` chunk，`:325-326`）；`bridgeBaseUrl` 非空（`:388-389`）；`kernelSessionId` 在 `t` 为**非空**（`:429`；解析规则 `messageThunk.ts:177-191`）；sentinel 未见到 `finish/error/abort` 终态帧（否则 `:541-543` → `:337-339` dispose）；且 `now - lastEventAt >= 15_000ms`（`:431`；`lastEventAt` 由 `:327` 刷新）。
>
> **B. 定向探针的回答（`GET {bridgeBaseUrl}/api/session/{encodeURIComponent(sid)}/state`，超时 5s，`turnConvergenceSentinel.ts:186-188`）**：HTTP **404**（任意 body，`:190`）**或** HTTP 200 且（解包 `data` 后）`view.state ∈ {"idle","terminal"}` **且** `view.active !== true`（`:208-221`）。**必须不是** `state ∈ {"running","stopping"}`（→busy true，`:215-217`）、**不是** `state=="idle"/"terminal" && active===true`（→busy true，`:221`）、**不是** `unavailable`/未知 state/非 2xx（非404）/空体/JSON 解析失败/形状漂移/超时（→`reachable:false`，`:191-230`）——后三者一律使 D_div 的 `reachable` 为假而不触发。
>
> **C. `onConverge` 之后的协调器回答（`connectionRecoveryCoordinator.tryResumeOnSentinel`，`connectionRecoveryCoordinator.ts:481-526`）**：flag 与 binding 均在（`messageThunk.ts:1528` / `:1532`）；`tryResumeOnSentinel` 必须最终 **return `'fallback'`**（`.then` 白名单仅豁免 `resumed/settled/busy`，`messageThunk.ts:1535` / 产物 161906）。这等价于以下至少一条：
> 1. 距 `binding.turnStartedAt` > 30min（`:494`）；
> 2. `probe(binding)` 抛异常（`:496` → catch `:519-524`）；
> 3. `reconcileKernelTruth` 的 `attribution ∈ {'truncated','absent','unreachable'}`（`:510`），即：**全表 `/api/session/status` 没有让 attribution 成为 `'busy'`，且 message 投影没有让 attribution 成为 `'done'`**——具体：
>    - 若 `GET {bridge}/api/session/status` 返回 200 且 body `{data: string[]}` 中 **包含 `sid`** → attribution=`busy` → 返回 `'busy'` → **不报错**（:171-173 → :498-508）；因此要报错，全表必须**不包含 sid**（可 reachable 且不含，或不可达/非 2xx/形状非法 → `unreachable` 也落 fallback）；
>    - 且 `GET {bridge}/api/session/{sid}/message` 必须**不满足** `assistant-completed`：即要么该请求非 2xx/抛错/body `data` 非数组（→`unreachable`），要么返回数组但按 `classifyKernelTraces`（`kernelTruth.ts:123-150`；记录筛选 `time.created >= turnStartedAt-5000`，`:128`）**不存在**任一本回合 `type==="assistant"` 记录带 `time.completed`（number）或 `content` 含 `type==="step-finish"` 的 part（`:134`；`parseKernelMessages` `:90-116` 分别读 `time.completed` :110 与 `part.type==='step-finish'` :104）→ attribution=`truncated`/`absent`；
> 4. 或者 attribution=`done` 但 `pullResume(truth)` 返回 `ok:false`（B1/B2/B3 采纳门失败 `kernelTruth.ts:209-222`，或采纳后状态未观测为 success `messageThunk.ts:491-511`，或抛异常）→ `:516-518` 返回 `'fallback'`。
>
> **D. 最后**：`.then` 中消息仍活动（产物 161907 / 源码 `messageThunk.ts:1536`）→ `fallback$1()`（产物 161908 / 源码 `:1537`）→ `sseConvergenceErrorEmitted=true` + `callbacks.onError(buildTurnConvergedError('D_div'))`（源码 `:1522-1523`；产物 161898-161899）→ UI 错误块。

**一句话可校验版**：
> 报这条错 ⇔ 定向 `/api/session/{sid}/state` 在哨兵拍回答「404 或 200 且 state∈{idle,terminal} 且 active!==true」、15s 无任何非-init chunk、且随后 `tryResumeOnSentinel` 返回 `'fallback'`（即全表 `/api/session/status` 未把 sid 判为 busy ∪ 消息投影未判为 `assistant-completed`，或判了 completed 但采纳三门/落库任一失败，或探针/调用抛异常，或 `turnStartedAt` 超 30min）。

### 5.2 反向「不出错」的判据（排除误判）

- 定向 `/state` 回 `state="running"`（adapter 把 compat `busy` 映射为 `running`，`u0_kernel_adapter.py:5710-5711）或 `state="stopping"` 或 `idle/terminal + active:true` ⇒ 哨兵 `busy=true`（`:215-221`）⇒ **D_div 条件不成立，绝无本错**。
- 定向 `/state` 回 `unavailable`/未知/503/504/超时/形状漂移 ⇒ `reachable=false` ⇒ **D_div 条件不成立**（只走 bridgeDown 记账；可能由后续 D_ack/D_end/D_self 产出其他文案）。
- `tryResumeOnSentinel` 返回 `'busy'`（全表 status 含 sid，`:498-508`）或 `'settled'`（无绑定/消息不活跃，`:485`/`:493`/`:497`）或 `'resumed'`（done+三门通过，`:513-515`）⇒ 不落 `fallback$1`，**本错不会出现**。
- sentinel 看见任一 `finish/error/abort` 帧（`:541-543`）或消息状态变 `SUCCESS/ERROR/PAUSED`（`isMessageActive` false，`:371`/`:480`）⇒ sentinel dispose / 终检退出，**本错不会出现**。

---

## 6. 「自相矛盾窗口」的代码级可能成因（同一时刻定向说不 busy / 全表也说非 busy，而核实际 busy）

| # | 窗口/机制 | 代码位置（file:line） | 如何导致「定向答非 busy + 全表也不 bus…」→ D_div 报错 | 备注 |
|---|---|---|---|---|
| **C1** | **定向与全表复核共用 `RouterService.state`，而 `RouterService.state` 在 `meta.recovered_from === "durable"` 时直接读 readmodel/durable 投影、不查活跃 shard** | `router.py:2548-2590`：`if self._readmodel_enabled:` → `meta = self._meta_for_read(session_id)`；`:2557-2558` `if meta.recovered_from == "durable": return self._durable_state_frame(session_id, meta=meta)`；`_meta_for_read` 的 durable 合成 `:3235-3266`（`shard_id=""`、`recovered_from="durable"`），合成缓存 `:3265-3272`、TTL `EUREKA_DURABLE_META_TTL_MS=2000ms`（`:730-731`）；`_durable_state_frame` 优先 readmodel `rm_session.state`（`:3300`/`:3358`），读模型 `readmodel_state`（`:2881-2892`）受 catchup 节流 `EUREKA_ROUTER_READMODEL_CATCHUP_MS=50ms`（`:700`）与账本 rowid 门控（`:2853-2859`） | 若某活会话在 router 内存 `_meta` 缺失或被替换为 durable 合成 meta（触发条件：`_meta` 丢失/被 LRU 剪掉 durable 项 `/` `discover_shard_sessions` 被 0.5s 节流（`router.py:983`）或单页 200 行（`:1000`/`:1006`）未发现该 shard 内会话；或 router 重启后内存 `_meta` 为空、旧会话由账本合成），则：**定向 `/api/session/{sid}/state` → `RouterService.state` 直接返回 durable readmodel 的 `idle/terminal`（而非活跃 shard 的 `busy`）** → 哨兵探针 `reachable:true, busy:false`；随后 `tryResumeOnSentinel` 的 `reconcileKernelTruth` 走全表：`active_session_ids` 的 shard 扫描确实会看到该 shard 内存 `sess.state==busy` 并把 sid 加入候选（`router.py:2637-2651`；`execution.py:8447-8457`/`:8509`），**但** http_api 的候选确认对每个候选调 `service.state(sid)`（`http_api.py:642`），同一个 durable 路径又返回 `idle/terminal`（`candidate_state !== "busy"`，`:650-651`），**该候选被丢弃** → 全表最终 `type:"idle"`，`fetch_busy_session_ids` 排除 sid → attribution 非 busy ✓；同时 message 投影无 completed（见 §5/结论 5）→ attribution `truncated`/`absent` → `'fallback'` → **D_div 报错**。 | 这是「shard 实际 busy、定向与全表却都说非 busy」的最完整代码级同源窗口（两个端点最终都走 `service.state` 的 durable 分支）。需现场核实该会话的 router meta 当时是否 durable（未证实，见 §7） |
| **C2** | **全表候选确认的可信性依赖 `RouterService.state`；`active_session_ids` 的 shard 忙碌证据会被确认步骤抹掉** | `http_api.py:632`（候选=`_collect_busy_ids`）→ `:640-655`（逐候选 `service.state(sid)` 只认 `candidate_state == "busy"`）；`router.py:2607-2664`（候选来源：router `_meta.state==busy` 非 durable `:2609-2612` + 各 alive shard `GET /session?state=busy` `:2619-2651`） | 只要 `service.state(sid)` 返回 `idle/terminal`（C1 的 durable 路径；或活动帧 state 非 `busy` 的任意状态漂移），`active_session_ids` 刚扫到的 shard busy 就被丢掉 → 全表报非 busy。 | 与 C1 同根；也说明“定向探针说不 busy 而全表也不 busy”并非不可能，因为全表不是独立第二证据源（复核复用同一 state 源） |
| **C3** | **全表桥侧有 TTL 微合流缓存（默认 500ms）+ 内核状态行缓存 200ms；定向 `/state` 无该缓存** | 桥 `u0_http_bridge.py:9501-9507`（`_coalesced_read("session-status", …, cacheable=isinstance(r,list))`）；`_ReadCoalescer.run` TTL 复用 `:13679-13683`；`BRIDGE_READ_COALESCE_TTL_MS=500` 默认（`modules/模块0_核适配层/u0_capacity_params.py:158`；server 初始化 `u0_http_bridge.py:13866-13868`）；linux 内核 `_session_status_ttl_s` 默认 200ms（`session/http_api.py:567-573`）、`_all_status_rows_cached`（`:581-620`） | 两个端点不是同时刻快照：哨兵拍 `t` 的定向探针若见 `idle/terminal`，`onConverge` 立即调 `tryResumeOnSentinel` 读 `/api/session/status`，可能命中 ≤500ms 前缓存的**不含 sid/旧状态**的 busy 列表（若期间状态变化）；或反向：状态刚变 busy 而缓存仍旧 idle 列表 → 误判非 busy。方向：状态在 ~0.5–0.7s 内切换（如新 run 受理/收口）时可出现「定向说非 busy、全表说非 busy 或反之」。内核 200ms 缓存只缓存列表行不缓存 busy 候选（`http_api.py:629-632` 注释），但整表桥缓存连结果列表一起缓存。 | 时间窗窄（≤~0.5s）但代码存在；`/message` 桥缓存 TTL 5s 是更大窗口（见 C5）。 |
| **C4** | **全表 busy 集可能因扫描不完整/端点过载/超时而整体不可用（503/504），定向 `/state` 仍可正常答 idle/terminal** | `router.py:2623-2625`（deadline 3s 未扫完 `complete=False`）、`:2655-2656`（页数上限）、`:2638-2643`（单 shard 读失败 `shard_ok=False`）；`http_api.py:494-499`（`_collect_busy_ids` 遇不完整/异常抛 `EUREKA_NOT_READY` 503）；桥 `_handle_session_status` 专用并发上限满 → 503（`u0_http_bridge.py:9496-9498` → `_send_status_overloaded` `:9287-9293`）；桥读核超时默认 `BRIDGE_SESSION_STATUS_TIMEOUT_S=8.0s`（`u0_capacity_params.py:185-186`；`_handle_session_status` `:9488-9489`）；而渲染层探针超时仅 5s（`turnConvergenceSentinel.ts:100`/`:138`） | 全表 `/api/session/status` 返回 503/504 或渲染层 5s 超时 ⇒ `probeKernelBusyFromBridge` 返回 `reachable:false`（`:140`/`:144`/`:147-149`）⇒ `reconcileKernelTruth` 在 `:170` 直接 `unreachableTruth()` ⇒ attribution `unreachable`（≠done ≠busy）⇒ `'fallback'` ⇒ **D_div 报错**。即使核实际 busy、定向探针因 durable 路径返回 idle（C1），全表失效也会把本可由 busy 守住的轮次推向 fallback。 | 这是「两数据源可用性分裂」窗口，不是数值矛盾；代码路径明确 |
| **C5** | **`reconcileKernelTruth` 读 `/api/session/{sid}/message` 受 5s TTL 缓存 + 投影本身无 completed/step-finish 的双重影响** | 桥消息缓存 `_MESSAGE_CACHE_TTL = 5.0`（`u0_http_bridge.py:5607`）、`_bp8_message_cache_get`（`:5670`）、`_bp8_message_cache_put`（`:5701`）；`_handle_fetch_session_messages` 先查缓存 `:10838-10841`；投影 `_normalize_prokaryon_message` `u0_kernel_adapter.py:2443-2641` 仅 `info["time"]={"created": created}`（`:2465-2467`），无 `completed`；`step-finish` 分支 `:2602-2606` 仅当输入 parts 有该类型；执行面 durable 事件无 `step-finish` 产生（见结论 5 行） | 即使全表非 busy、即使核已收口（`idle/terminal`），`assistant-completed` 在 Prokaryon 投影下不可达 ⇒ attribution `truncated`/`absent` ⇒ `'fallback'` ⇒ **D_div 报错**。5s 缓存还让「刚完成」的 assistant 记录在窗口内不可见（若此前缓存过期前结果为空/旧），进一步落入 `truncated`/`absent`/`unreachable`。 | 这是**结构性**失败，不需要“核 busy 却说 idle”的自相矛盾也必然发生（只要 D_div 被触发且全表未 busy） |
| **C6** | **定向端点 404 语义被当作「核已收口」= 非 busy；若 sid 陈旧/与核会话不一致，404 即满足 D_div 的方向** | `turnConvergenceSentinel.ts:189-190`（404→busy:false）；桥 `_handle_native_session_state` → adapter `fetch_session_state` 404→`TX_NOT_FOUND`（`u0_kernel_adapter.py:6021-6022`）→ 桥 404（`:5830-5831`）；kernel `RouterService.state` 未知/不存在时抛 `EUREKA_SESSION_NOT_FOUND`（`router.py:2554-2555`/`_meta_for_read:3148-3149`、`_durable_state_frame:3304-3305`） | sid 解析错/旧（`resolveTurnKernelSessionId` 回扫到该 topic 旧消息携带的 `agentSessionId`，`messageThunk.ts:185-189`；例如新回合尚未持久化/当前消息无 id 时回退到旧值）→ 定向 `/state` 404（busy:false）→ 15s 静默够长即 D_div；随后 reconcile 的 `/api/session/{sid}/message` 同样 404（`u0_http_bridge.py:10868-10873` 或 adapter 404→桥 404）→ `!res.ok` → attribution unreachable → fallback → 报错。 | 是 sid 正确性依赖导致的「假收口」窗口；需现场核实该会话 id 是否与核实际会话一致（未证实） |
| **C7** | **router 内存 `_meta` 状态同步滞后 / 与 shard 状态不同步** | `router.py:1405-1409`（`_sync` 只在有人读 `/state` 或 prompt/refresh 时更新 `meta.state`）；`prompt` 之后 `_refresh_state`（`:1614-1617`）；`active_session_ids` 会把 router `_meta.state==busy` 直接并入（`:2608-2612`） | 正常收口后 shard 变 terminal/idle，而 router `_meta` 可能仍为 busy（未被读到）；此时全表 `active_session_ids` 会把 stale-meta sid 判 busy → `tryResume` 返 `'busy'`（不出错）。这是反方向（把已收口说 busy，**保护**不报错），但会在下一次 prompt 前让 `busy` 判定与定向 `/state`（走 shard 返回 idle）矛盾；若同时无 `_meta` 可用则落 C1。 | 记录为跨源不一致的已知方向（不是当前报错的直接原因方向） |
| **C8** | **执行面「state 非 busy 但仍有活跃工作」窗口（state 字段与 worker 生命周期非原子）** | `execution.py:3739`（`_reopen_run_locked` 置 `sess.state = _IDLE`）→ `:3902-3916`（`_admit_locked` 才置 `_BUSY` 并起 worker）；`:8319` resume 路径异常后补 `_BUSY`；eviction 活跃判据 `_session_is_active_locked` `:2344-2371`（busy/worker alive/pending/expected_next_seq/lease 均保护） | 极端窗口内 worker/lease 已存在而 `sess.state` 仍 idle（或反之）；此时 `execution.state()` 返 idle→定向探针 busy:false，shard 扫描 `state=busy` 也可能看不到（若先用 state 过滤），全表非 busy；若随后 message 投影又无 completed → fallback 报错。 | 窗口极窄；仅列为代码级可能，未经现场证实 |

### 6.1 对「两条链不同源」的精确总结（可直接写进 issue）

- 定向端点 `GET /api/session/{sid}/state` 的真实数据源（`router.py:2548-2590`）：
  1. 内存 `_meta` 为 live（`recovered_from != "durable"`）且 `_readmodel_enabled` 且不在 `meta.recovered_from=="durable"` → **活跃 shard HTTP `GET /session/{sid}/state`**（`router.py:2576`）→ `execution.state()` 内存 `sess.frame()`（`execution.py:8435-8445`/`:1405-1466`）。这是唯一“实时真相”。
  2. 否则（`_meta_for_read` 返回 None 或返回 durable 合成 meta）→ **durable 只读 frame**（`router.py:2551-2558` → `_durable_state_frame:3289-3485`）：优先 readmodel `rm_session`（`:3300`），无 readmodel 时按账本 `session.created` + 最新 `session.state_changed/status/terminal` 事件重组（`:3395-3460`），默认 `state=_IDLE`（`:3404`）——**不向 shard 求证**。
- 全表 busy 集 `GET /api/session/status` 的真实数据源（`session/http_api.py:686-725`/`:623-678`/`:467-502`）：
  1. 候选 = `RouterService.active_session_ids()` = router 内存 `_meta` 的 busy（非 durable，`router.py:2609-2612`）∪ 各 alive shard 的 `GET /session?state=busy` 扫描（`:2619-2651`；shard 侧 `execution.py:8447-8457` 只看 `self._sessions[sid].state == _BUSY`）。
  2. **确认** = 对每个候选逐调 `service.state(sid)`，仅 `state == "busy"` 保留（`http_api.py:640-651`）——而 `RouterService` 的 `state()` 可能就是上面的 durable 分支（C1）⇒ 候选被抹掉。
  3. 输出 `{sessionID: {"type": "busy"|"idle"}}` 经 `fetch_busy_session_ids` 只取 `type != "idle"`（`u0_kernel_adapter.py:2883-2888`）；桥 `_handle_session_status` 仍包 `{"data":[...]}` 并把结果整体缓存 ≤500ms（`u0_http_bridge.py:9501-9507`/`:13679-13683`）。
- `/api/session/{sid}/message` 投影（reconcile 第三查）：
  - 桥 `_handle_fetch_session_messages`（无 `after_seq/limit` 查询时）：先 5s 缓存（`u0_http_bridge.py:10838-10841`）→ `_bp2_compat_messages_with_seq`（`:6472-6533`）取核 `GET /session/{sid}/message?after_seq=-1&limit=200`，逐条 `_normalize_prokaryon_message`（`u0_kernel_adapter.py:2443-2641`）+ `_project_message`（`:2282-2399`），结果 `{data: 数组}`；若多页/旧形则回落 `fetch_session_messages`（`u0_kernel_adapter.py:2726-2786`，strict 分页 `_fetch_prokaryon_messages_paged:2690-2723`）。两种投影都只给 `time.created`，assistant 消息的 `content` 来自 parts `type:"text"|"reasoning"|"tool"|"step-start"|"step-finish"`（`:2577-2606`）——Prokaryon 执行面只产 text/reasoning 与 tool 事件，**无 `step-finish`**，**无 `time.completed`**。⇒ `parseKernelMessages` 的 `completed` 恒 null、`hasStepFinish` 恒 false（`kernelTruth.ts:104`/`:110`）⇒ `assistant-completed` 不成立。
  - 结论：**默认 Prokaryon 下，`reconcileKernelTruth` 对「已有 assistant 消息、核已收口」的会话只会给 `truncated`（若本回合有 assistant）或 `absent`（若投影失败/为空时段）；`done` 只能来自 legacy opencode 投影或测试桩**。这使 `tryResumeOnSentinel` 在 `:510` 恒进 `'fallback'`——即**所有 D_div 触发都会变成这条错误**，而不是恢复为 success。

---

## 7. 未证实项（列出，供主线程 issue 中显式说明）

1. **目标机实际现场日志/状态**：未取得该次任务的目标机 `useAgentClient` 渲染日志（含 `F17 R5 recovery tick` / `sentinel pre-check` 行）、桥日志、核 router 日志与 `runtime_ports*.json`，无法证实本次究竟走 §6 的 C1（router meta durable）/C3（缓存窗口）/C4（status 503/超时）/C5（无 completed 投影）/C6（sid 陈旧 404）中的哪一条或哪几条组合；以上为**代码级可复现路径**，不是现场取证结论。
2. **打包 asar 与仓库源码同一性**：栈路径在目标机 `D:/Eureka/Eureka Agent/resources/app.asar/...`；本报告核对的是本仓 `cherry-studio-v1.9/out/renderer/assets/useAgentClient-CjG2AWwl.js` 与 `src/...` 源码。**未解包 asar 逐字节比对**（行号 hash 同名 `useAgentClient-CjG2AWwl.js`，且三帧源码语义吻合，但未做二进制级比对）。
3. **该次会话 `/api/session/{sid}/message` 的实际返回**：未取得本次 mission 的 message 投影样本，无法确认 `time.completed`/`step-finish` 是否以仓库源码之外的方式出现（例如打包版启用了非默认 `--kernel-backend opencode` legacy 路径或旧数据形状）；源码中 `u0_kernel_adapter.py` 的 `_map_assistant_message`（:3441-3484）确实在 SSE 事件侧写 `time.completed`（:3475），但那是事件映射，不是 `/message` 投影；两者是否在打包版由另一条路径合流，未证实。
4. **该次 `kernelSessionId` 的实际值来源与正确性**：未取得 store 中消息的 `agentSessionId` 快照与核实际 ses_* id 对账结果（`resolveTurnKernelSessionId` 可能回扫旧消息，`messageThunk.ts:185-189`）；不确定是否命中 C6 的 404 路径，或 D_div tick 时 sid 正确而 `onConverge` 重解析时变化。
5. **router `_meta` 当时是 live 还是 durable 合成**：未取得目标机 router 内存 meta 快照/核日志；C1 需要该条件成立。
6. **两条探针当时是否发生 503/超时/缓存命中**：未取得 `/api/session/status` 的桥 access log、`readCoalesce`/status 指标（`healthz` 的 `bridgeCounters`、status metrics）与 5s 探针超时记录，无法确认 C3/C4 是否参与。
7. **feature flags 的实际状态**：源码默认 `turnSentinel`/`connectionRecovery` 均 ON（`cherry-studio-v1.9/src/renderer/src/utils/featureFlags.ts:38-46`、`:101-109`；产物 `132226-132253`）。但从栈 161908 可推 `connectionRecovery` 在调用前为 true 且存在 binding；`turnSentinel` 必为 true（否则无 D_div）。**目标机 localStorage 是否有手动 `'off'` 覆盖未取证**（若有覆盖则不会有此错误，故逻辑上应未关闭；仅确认其实际值缺失）。
8. **是否命中 `pullResume` 采纳失败分支（attribution=done 的 10b）**：因源码层面 Prokaryon `/message` 投影无 completed/step-finish，`done` 在默认核下几乎不可达（见结论 5），该分支是否在目标机被触发无法从源码断言，需运行期证据（若确认不可达，则本次一定是 §5.1 C-3 的 `truncated/absent/unreachable` 分支）。
9. **D_self 与 D_div 的先后竞态**：现场文案已锁定 D_div；但同一拍若满足 D_self（`:414-424`）会先 fire D_self——现场没出现 D_self 文案说明本拍 `reconnectAt` 未满足（例如桥探针未出现连续 ≥2 拍不可达，或 `lastEventAt > reconnectAt`）；**目标机桥探针历史不可得**，无法回放该拍是否曾短暂 unreachable。
10. **`turnStartedAt` 超 30min（`:494`）是否参与**：本次任务「下载 flclash」若运行不足 30min，则非此分支；未取得时间戳证据，保留在未证实项。
