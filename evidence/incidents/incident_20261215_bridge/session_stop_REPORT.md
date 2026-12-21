# 事故勘察报告：`ses_iyd5…`「输入没反应 + 时间到了整个会话停了」真实链路

- **日期**：2026-12-15
- **对象**：主会话 `ses_iyd5u5yikvlkyvx27l47jgkf`（Cherry `session_1797259784986_xsx3hd2l0`）
- **角色/边界**：只读勘察；未改生产代码、未启停任何进程、未访问/写入真实 DB。
- **主要证据源**：
  - `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-15.log`
  - `D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log`
  - `D:\eureka_agent\test_reports\f34\f34e\{events.jsonl,eureka_guard.log,guard_state.json,heartbeat.json}`
  - `C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_*.json`（最新快照，`eventTail`/`stateTimeline`/`turnTrace`）
  - `cherry-studio-v1.9/src/main/**`、`cherry-studio-v1.9/src/renderer/**`、`modules/模块0_核适配层/f34_*.py`、`comm_health.py`
- **规划三问结论**：Q1=否｜Q2=是｜Q3=是｜定档=L2（按上级给定叶范围执行，不另派发）

---

## 一、一页结论

**一句话结论**：
14:01:33 的 `question.v2.asked` 之后，人类没有产生任何到达主进程/桥的有效提交（桥 14:01:33–14:10:33 零 `question/*/reply`、零 `prompt`、零 `abort/interrupt`）；这不是桥/API 拦截，也不是 turn watchdog 挡输入。14:10:34 的“整个会话停了”是渲染层 stop-all（`AgentSessionInputbar.abortAgentSession` 的 Abort IPC + `interruptGovernanceChild`）触发的人类停止，落成 `f39 W2 global stop root human record` 与核 `user_interrupt`；没有任何定时器/守卫自动 kill 主会话。f34e 45min rootStrict 到期后确实本该终止另一个根会话 `ses_26t64…`，但因 `transportHealth:{}` 被永久 `transport suppressed`——它解释的是“该会话时间到了却没停”，不是主会话 14:10:34 的停止。

### 三值标注

| 结论项 | 三值 | 证据摘要 |
|---|---|---|
| 14:01:33 后无任何有效 question reply / prompt 到达桥 | **已证实** | `bridge.log` 14:01:34–14:10:33 零 `POST .../question/.../reply`、零 `/reject`、零 `/prompt`；`app.log` 无 `Eureka kernel question replied/rejected` |
| 主进程没有收到有效 kernelQuestion 提交（无映射 miss/异常日志） | **已证实（无日志）→ 推断为未提交** | `app.log` 14:01–14:11 无 `without registered request` / `Failed to resolve kernel question decision` / `Failed to submit AskUserQuestion`（renderer WARN+ERROR 会转发主日志）；`app.log:16430-16431` 仅登记了 `call_0…` → `que_qc53…` |
| 不是桥/API 超时或不可达 | **已证实** | 14:01–14:11 桥对根会话 `/state` 145 对请求全部 200（0–2ms 日志时差）、`/api/session/status` 344 对全部 200（0–5ms），无超时/非 200 |
| watchdog 没有阻断/取消输入 | **已证实（代码路径）** | watchdog 只读 `/state`、写日志、发 U6 `root_pacing`、重臂定时器；无任何 abort/question reject；`EurekaAgentService.ts:2480-2556, 2613-2717` |
| 14:10:34 停止 = 渲染层 stop-all 人类路径 | **已证实（路径）** | `P1 governance child interrupt IPC requested`（`sessionStreamIpc.ts:651-667`）+ `P2 stopGovernanceChild` + `F20 terminal … human_aborted` + `F20-E1 cascade stop` + `f39 W2 global stop root human record produced`（`EurekaAgentService.ts:10244-10249`）；桥 14:10:34.363 根 `/abort` |
| 14:10:34 是纯人类点击、而非 UI 自动化/脚本 | **不可判定** | 主日志只证明“渲染层 IPC 收到 stop-all 请求”，不区分真人点击与 CDP/脚本驱动 UI；但可排除主进程定时器/守卫自动触发 |
| “时间到了”= 某个墙自动停主会话 | **已证实为否** | turn watchdog 的 `busy-max` 只升级 U6 + 继续等（`EurekaAgentService.ts:2689-2693, 2539-2556`）；f34e 45min 窗口只针对 `ses_26t64…` 且被抑制；主会话无 f34e terminate 决策 |
| f34e 13:44:10 起永久 `transport suppressed` | **已证实** | `events.jsonl:39753` `deadDecisionReason="deepest eligible silent subtree"`, `treeSilenceMs=2873041`（> 2700000），`transportHealth:{}`, `terminateInvoked:false`；`eureka_guard.log:9733` 起每 ~5s 一行 `[OBSERVE]`，至 14:20 计 393 条 |
| f34e 抑制根因 = `transportHealth:{}`（进程内 comm_health 为空） | **已证实（代码+事件）** | `f34_eureka_guard.py:1641-1655` 只读当前进程 `comm_health.transport_health_view()`；`comm_health.py:589-601,718` 空 registry 返回 `{}`；f34e standalone 无 `register_channel`/`wire_samplers` 调用 |
| 人类具体在 GUI 里“输入/点选”落在哪个控件 | **不可判定** | renderer INFO 不落盘（`LoggerService.ts:12-13,166` 仅 WARN+ERROR 转发主日志）；无历史 DOM/截图；仅能确定没有有效提交到主/IPC 桥 |
| 14:01:33 问题卡是否完整显示、题数/内容 | **不可判定** | 现有日志只记录 `callID/requestID`；未读真实 DB，也无当时 DOM 快照 |

---

## 二、时刻级链路图（人类操作 → renderer → main → bridge → kernel）

### 2.1 对比：三次 question（两次成功、一次未到桥）

| 时刻 | 跳 | 证据 | 说明 |
|---|---|---|---|
| 13:02:10 | kernel → main | `app.log:6046` `question.v2.asked`，`que_76o3…` 登记 | 首次问题 |
| 13:21:51.705 | renderer → main → bridge → kernel | `app.log:6821` `Eureka kernel question replied`；`bridge.log:24226-24227` `POST .../question/que_76o3…/reply` 200 | 成功 1（`questionCount=4`） |
| 13:54:33 | kernel → main | `app.log:14280` `question.v2.asked`，`que_r6nz…` | 第二次问题 |
| 13:57:37.916 | renderer → main → bridge → kernel | `app.log:14544` replied（`questionCount=7`）；`bridge.log:33412-33413` POST reply 200 | 成功 2 |
| 14:01:33.574–575 | kernel → main | 黑盒 `eventTail` seq 3353–3356：`tool ▪ question（未收尾）` / `step.ended finish=tool-calls` / `question.v2.asked` / `session.status busy`；`app.log:16430-16431` 登记 `call_00_KJWaD8stx1hu09S5aMML6116` → `que_qc53v5rbwj4rgk2kotgtt6bf` | 第三次问题；主进程映射注册成功 |
| 14:01:33–14:10:33 | renderer → main | **无** `Eureka kernel question replied/rejected`；**无** `without registered request`；**无** `Failed to resolve kernel question decision`；**无** `Failed to submit AskUserQuestion`；renderer WARN/ERROR **0 条**（除无关 `Missing key`） | 没有形成有效提交；同时渲染层 watchdog/状态未挡输入 |
| 14:01:34–14:10:33 | main → bridge | **无**任何 `POST .../question/.../reply`、`/reject`、`/prompt`、`/abort`、`/interrupt`；桥持续正常响应 | 输入没有到桥；不是桥侧拒绝/超时 |
| 14:03:03–14:10:33 | main watchdog | `app.log:17133,17240,17431,17600,17605,17718`；`busyWindows 16→21`；14:07:33/14:09:03/14:10:33 `busy-max` `unknownEscalations 1/2/3` | 根会话持续 `busy`（等待问题），无树级活跃后代 → 累计 busy 窗；**不 kill** |
| 14:10:33 | main → renderer | `app.log:17719` `[DBG-U6] bus publish u6 chunk`（watchdog 第 3 次 `root_pacing` 通知） | 仅 toast/信号，不是停止 |
| 14:10:34.286–.363 | renderer → main → bridge → kernel | `app.log:17721-17726`：`P1 governance child interrupt IPC requested`（actor=根会话，目标 Homura 子会话 `session_1797314445500_27et1bgx0` → `ses_ll5dk…`）→ `P2 stopGovernanceChild` → 子终态 `human_aborted`；`bridge.log:37965-37972`：`status?fresh=1` 200 → 子 `/abort` 200 → 子 `/interrupt` 200 → 根 `/abort` 200 | 渲染层 stop-all 路径：先本地 abort 根在飞流 + Abort IPC，再逐个 `interruptGovernanceChild` 运行中子会话（`AgentSessionInputbar.tsx:471-568`） |
| 14:10:34.410 | kernel | 黑盒 `eventTail` seq 3357–3359 `session.status idle` / `session.idle`；`session.terminal` `cause=user_interrupt`, `forced=true`（主线程已核） | 根回合被核 abort；不是自然失败/超时 |
| 14:10:35.339 | bridge → kernel | `bridge.log:37977-37978` 根 `/interrupt` 200，`total_ms=1036.209` | 根 interrupt 确认闭环（桥轮询核状态至 idle） |
| 14:10:35 | main | `app.log:17738` `F20-E1 cascade stop`；`app.log:17739` `R17P root record send`；`app.log:17740` `f39 W2 global stop root human record produced` | 人类全局停止根记录落账（注释 `EurekaAgentService.ts:9878-9886` 明确为“人类全局停止（输入栏取消）”） |

### 2.2 失败/成功 question 的前端链路（代码）

1. 核 `question.v2.asked` → main 登记 `callID → {requestID, kernelSessionID}`：`EurekaAgentService.ts:3355-3366`、`1383-1404`（14:01:33 `app.log:16430` 证实成功）。
2. 问题卡是核原生 `question` 工具 part：`MessageAgentTools/index.tsx:378-385` → `AskUserQuestionCard`。
3. 卡片提交：`AskUserQuestionCard.tsx:384-427` 组装 `answers: string[][]`，调 `window.api.agentTools.respondToPermission({ requestId: toolCallId, updatedInput: { kernelQuestion: { answers } } })`。
4. main IPC：`ipc.ts:303-345` 解析 `kernelQuestion` → `resolveKernelQuestionDecision(callID, payload)`（`EurekaAgentService.ts:1412-1455`）→ `POST /api/session/{sid}/question/{rid}/reply`（`:1439-1447`）→ 成功日志 `:1449`。
5. 成功证据：13:21:51、13:57:37 均走到第 4 步并 200；14:01:33 没有到第 4 步。

### 2.3 主会话为什么显示“没反应/卡住”（代码与数据）

- **状态面**：黑盒 `stateTimeline` 显示根会话 `ses_iyd5…` 在 14:03–14:10 期间一直是 `busy`，直到 14:10:34.410 才转 `idle`。`eventTail` seq 3353 明确 `tool ▪ question（未收尾）`，seq 3356 `会话状态 busy`，seq 3357 才是 14:10:34 `idle`。
- **watchdog 读到的是“busy”，不是“不可达”**：`reconcileTurnState` 对 `state==='running'||'stopping'` 返回 `'busy'`（`EurekaAgentService.ts:2951`）；只有 `state==='busy'` 且 `probeTreeAndDecideWait('busy')` 返回 `no-active` 时才 `busyWindows += 1`（`:2680-2686`）。日志正按此分支上涨。
- **`busyWindows` 不因事件/回答清零**：仅声明 `:2409`、递增 `:2686`（全文件无 `busyWindows = 0`）。13:57 的问题回答、14:01 的新 question 都没有重置它；13:02 的长回合累计到 14:07:33 正好第 20 窗（`app.log:17600-17602`），随后 21、22 窗持续 `busy-max`。
- **误报文案**：命中 20 窗后 `waitThroughUnknown('busy-max', …)`（`:2689-2693`）→ `emitUnknownEscalation`（`:2494-2532`）日志 `Eureka turn watchdog: kernel slow/unobservable -> unknown (waiting, NOT fail-close kill)`；实际核 `/state`、`/session/status` 全部 200 且 0–2/0–5ms（见 §3.3）。这条日志是**错误归因**：真实情况是“根会话等人类回答，仍 busy”。
- **UI 输入侧沉默路径**（可能是用户“输入内容没反应”的直接原因，但无历史 DOM 无法定位到唯一控件）：
  - 根回合运行中（`canAbort = topicRunActive.runActive`，`AgentSessionInputbar.tsx:453`；`isLoading={canAbort}`，`:842-845`）→ `InputbarCore` 的 `isSendDisabled = (noContent && !extraSendable) || isLoading || searching`（`InputbarCore.tsx:205`）。此时 Enter 被 `&& !isSendDisabled` 直接拦掉（`:334-339`），右侧按钮变成暂停键（`:632-646`）；`sendMessage` 的 `sendDisabled` 早退也无日志（`AgentSessionInputbar.tsx:574-576`）——在聊天输入框里打字按 Enter 不会进入发送，也不报错。
  - 问题卡提交是显式按钮，且 `disabled={!allAnswered || isSubmitting}`（`AskUserQuestionCard.tsx:526-535`）；自定义输入框没有 Enter 提交处理（`:250-256` 仅 `onChange`）；未全部作答时点击按钮没有任何反馈。
  - `handleSubmit` 在 `requestId` 缺失时 `return` 且无日志（`:388-389`）；`handleReject` 同样（`:463-465`）。
  - 若卡片根本没挂载（tool part 未物化/被折叠），也不会产生任何日志；此面无法从现有落盘日志判定。

> 结论：问题 1 的答案是“**UI/renderer 侧没有形成发送**”，不是桥/API，也不是 watchdog/状态拦截。watchdog 只贡献了误导性的 `unknown/内核不可观测` 信号（并伴随 14:07/14:09/14:10 三次 U6 toast）。

---

## 三、问题 2：14:10:34 的 interrupt 是谁触发的？

### 3.1 已证实：渲染层 stop-all → 人类全局停止路径

- `P1 governance child interrupt IPC requested` 的**唯一生产调用点**是 `AgentSessionInputbar.tsx:526-546` 循环中的 `window.api.agentSessionStream.interruptGovernanceChild(childSessionId, sessionId)`（preload：`src/preload/index.ts:1021`；main IPC：`sessionStreamIpc.ts:651-667`）。
- 同一 `abortAgentSession` 回调先做本地 `abortCompletion` + `window.api.agentSessionStream.abort(sessionId)`（`AgentSessionInputbar.tsx:471-508`）；main 的 `AgentSessionStream_Abort` 调 `requestHumanGlobalStopWithRetry`（`sessionStreamIpc.ts:578-608`），其内部 `finalizeHumanGlobalStop` 的注释与实现正是“人类全局停止（输入栏取消）的级联 + 根记录构建”（`EurekaAgentService.ts:9878-9886, 10038-10249`）。
- `app.log:17721-17726, 17738-17740` 的严格顺序（P1 → P2 stopGovernanceChild → F20 terminal `human_aborted` → F20-E1 cascade stop → R17P root record → `f39 W2 global stop root human record produced`）与上述代码顺序完全吻合。
- `f39 W2 global stop root human record produced` 仅在 `finalizeHumanGlobalStopInner` 的根记录分支打印（`EurekaAgentService.ts:10244-10249`），`session.terminal cause=user_interrupt, forced=true` 与核 `/abort` 对应；14:10:34.363 桥日志确实有根会话 `POST /session/ses_iyd5…/abort`（`bridge.log:37972`），14:10:35.339 `/interrupt` 200（`:37977-37978`）。

### 3.2 排除自动触发

| 候选自动源 | 实际行为 | 证据 |
|---|---|---|
| turn watchdog | 只 `emitUnknownEscalation`（U6 chunk）并 `armWatchdog()` 继续等；`waitThroughUnknown` 不调 abort/stop（`EurekaAgentService.ts:2494-2556, 2689-2693`） | 14:10:33 只有 `busy-max` 日志与 `[DBG-U6] bus publish u6 chunk`（`app.log:17718-17720`）；1 秒后才出现 P1 IPC |
| f34e guard | 对主会话只有 `long_active_subtree` 告警（13:39:07、13:54:13、14:09:15，`events.jsonl:39751,39852,40023`），无 terminate 决策；对 `ses_26t64` 只有 `transport_observe`（`terminatedSessions: []`） | `guard_state.json`、`events.jsonl`；main `F34-E main action` 全天日志只有 12:53:19 启动两行（`app.log:4281-4282`），无 `/terminate` 成功/错误日志 |
| F34 时间墙 / 15min 窗 / 45min rootStrict | 15min=`windowMs=900000` 是 f34e 的**普通**窗口；rootStrict = 3×=2700000ms，只作用于根会话 `ses_26t64`；主会话 14:01:37 还有活动，远未到 45min 静默；且 f34e 的 terminate 全被 GAP-05 抑制 | `f34_hang_guard.py:2868-2880`、`f34_eureka_guard.py:172,1744-1749`、`events.jsonl:39753` |
| 其他定时器 | 未发现任何定时器调用 `abort` IPC / `interruptGovernanceChild`；`AgentSessionMessages.tsx:769,891` 的 deck 回调也只由本地 `abortCompletion` 触发（唯一调用点 `AgentSessionInputbar.tsx:497`），`pauseMessages` 的 agent 分支（`useMessageOperations.ts:160-172`）又只来自 Home `Inputbar` 的 `onPause`（不是 agent 输入栏，且不会发 `P1 interruptGovernanceChild`） | 源码调用点检索 |

**问题 2 结论**：14:10:34 是**渲染层 stop-all（根输入栏暂停/停止键对应的人类停止路径）**触发；不是 watchdog、f34e、F34 时间墙或 45min 窗口自动发的。唯一保留的是“操作者是人还是脚本驱动同一 UI IPC”不可区分（主日志层面）。同时，“时间到了”**不等于**任何自动墙：watchdog 没有 kill；f34e 45min 墙作用于另一会话且被抑制。14:10:33 的第三次 watchdog toast 与 14:10:34 的停止仅隔约 1 秒，可能促成了操作者的点击，但不能证实因果。

---

## 四、问题 3：14:03–14:10 的 watchdog 行为与缺陷

### 4.1 为什么 `busyWindows` 涨到 22、`reason=busy-max`

- 根会话在 14:03–14:10 一直是 `busy`（黑盒 `stateTimeline`/`eventTail` seq 3352/3356；14:01:33 问题挂起后直到 14:10:34:410 才 idle）。
- watchdog 每 90s 醒来：`reconcileTurnState` 调 `GET /api/session/{sid}/state`（`EurekaAgentService.ts:2908-2913`）；桥对该请求 14:01–14:11 全部 200、服务端 0–2ms；`reconcileTurnState` 将 `running/stopping` 映射为 `busy`（`:2951`）。无 awaiting-human/question 判定，所以一直返回 `busy`。
- `runWatchdog` 的 `state==='busy'` 分支先探树 `probeTreeAndDecideWait('busy')`（`:2680-2683`）；此时根自身挂 question，Homura 子会话/其余后代不在活跃 busy 集合，探树返回 `no-active` → `busyWindows += 1`（`:2686`）。
- 因为 `busyWindows` 整个 turn 内从不因事件/回答清零（仅 `:2409` 初始化、`:2686` 自增；13:02 起的长回合从 12:58 就开始累计），到 14:07:33 达 20（`app.log:17600`），`busyWindows >= TURN_WATCHDOG_MAX_BUSY_WINDOWS`（默认 20，`:147-150`）成立 → `waitThroughUnknown('busy-max', …)`（`:2689-2693`）；之后 14:09:03=21、14:10:33=22（`app.log:17605,17718`），每次隔 90s 再升级一次。
- 该日志文案 `kernel slow/unobservable -> unknown`（`:2523-2532`）与事实不符：核活着且 `/state` 0–2ms 返回。真实语义只是“核说 busy，但控制面没事件且无活跃后代”，恰好覆盖“等人类回答”的常态。这是**真实缺陷**（误报 + 误导取证/UI）。

### 4.2 它是否造成“输入被挡 / 会话被停”？

- **没有挡输入**：watchdog 无 IPC 拦截、无 question reject、无发送禁用；它只读状态、写 app.log、通过 `emitChunk` 发 U6 signal（`:2505-2515`）。`[DBG-U6] bus publish u6 chunk`（14:07:33/14:09:03/14:10:33，`app.log:17601,17606,17719`）是这 3 次 `root_pacing` 通知（`U6SignalPresenter.tsx:93-107` 转 `window.toast`；payload `kind:'root_pacing'`，content 为“内核暂时不可观测…未终止”）。
- **没有停会话**：命中上限后仍 `waitThroughUnknown` 重臂，P3 设计明确“不杀活簇”（`:2689-2693` 注释）。
- **可能造成“没反应/卡住”的体感**：问题卡 pending 时 `root` 维持 `busy/runActive` → `InputbarCore` 发送禁用/暂停键（见 §2.3），同时 watchdog 误报“内核不可观测”toast；两条叠加会让人以为系统卡死。

### 4.3 缺陷点（file:line）

- 缺 awaiting-human/question 豁免与语义：`EurekaAgentService.ts:2901-2973`（`reconcileTurnState` 仅按 state 映射）、`:2680-2698`（busy 分支只看 `probeTreeAndDecideWait`）、`:2569-2611`（探树只探后代 busy）。
- `busyWindows` 跨间隔累计不清零：`:2409, :2686`（全文件无清零点）。
- 阈值 `TURN_WATCHDOG_MAX_BUSY_WINDOWS=20`（`:147-150`）与 90s 窗（`:127-131`）组合，导致 30 分钟累计即永久落入 `busy-max` 每 90s 升级。
- 错误归因文案/信号：`emitUnknownEscalation` `:2494-2532` 把 `busy-max` 写成“kernel slow/unobservable -> unknown”，并向 UI 发“内核不可观测”toast（`:2503-2504`）。

---

## 五、问题 4：f34e 13:44:10 起为何一直 `transport suppressed` / `transportHealth:{}`

### 5.1 事件事实（已证实）

- `events.jsonl:39753`（首条 `transport_observe`，13:44:10.540，pid 37344，针对 `ses_26t64h2wm4fp43qjgdy6mngr`，`isRoot:true`）：
  - `deadDecisionReason:"deepest eligible silent subtree"`
  - `silenceMs=2873041`, `treeSilenceMs=2873041`（=47m53.041s；最后活动约 12:56:17.499）
  - `transportChannel:"f34_to_kernel"`, `transportHealth:{}`, `deadEvidence:null`, `terminateInvoked:false`, `terminalWritten:false`
  - `state:"abnormal"`, `action:"observe_escalate"`
- rootStrict = `root_strict_windows(3) * window_ms(900000) = 2,700,000ms`（45min，`f34_hang_guard.py:2868-2880`）。13:44:10 时 `treeSilenceMs 2873041 > 2700000`，**root strict 已满足**，`evaluate` 返回 `terminate`（`f34_hang_guard.py:2905-2914`）；随后 `f34_eureka_guard.terminate_session` 被退役逻辑拦截（`f34_eureka_guard.py:1744-1749`）→ `_observe_transport_fluctuation`（`:1680-1736`）。
- `eureka_guard.log:9733` 起每约 5s 重复 `[OBSERVE] transport fluctuation on ses_26t64…; terminate suppressed (waiting/reconnecting, no kill)`；13:44–14:20 共 393 条 transport_observe（全部 sessionId=ses_26t64…）；到 14:47:25 仍在重复。
- 该会话全程未被终止：桥日志 13:40–14:48 无任何 `ses_26t64…/abort|interrupt|prompt`；`guard_state.json` 中该会话仍 `busy:true, terminatedAtMs:0`；`terminatedSessions: []`。

**时间口径说明**：root strict 45min 到点约为 `12:56:17.5 + 45:00 = 13:41:17.5`；实际首个 terminate 级决策出现在 13:44:10。原因不是静默不够，而是 f34e guard 在 13:23:25 / 13:29:07 发生过重启（`events.jsonl:39744,39748`），重启后 `_candidate` 需要 `seeded_at_ms + window_ms` 的 warm-up（15min，`f34_hang_guard.py:2745-2766`），13:29:07 + 15min ≈ 13:44:07 才首次重新评估；且 13:31:26/13:31:40/13:42:08 还有 inventory GET `/session` 超时（`events.jsonl:39749,39750,39752`）。一旦评估，root strict 已满足，但随即被 G-1 A transport 退役逻辑抑制。

### 5.2 `transportHealth:{}` 从哪来（根因）

- `f34e` 的 `_transport_health_snapshot` 只调用当前进程内 `comm_health.transport_health_view()`（`f34_eureka_guard.py:1641-1655`）。
- `comm_health.py` 的 `transport_health_map` 遍历 `_DEFAULT_REGISTRY._channels`（`comm_health.py:589-601`；全局 registry 定义在 `:718`）。**进程内注册表为空**时返回 `{}`。
- f34e 独立进程（`f34_eureka_guard_standalone.py:46-47` 只 import `f34_eureka_guard`/`f34_hang_guard`）从未调用 `register_channel` / `wire_samplers` / `report_*`；全产品代码检索显示 `f34_to_kernel` 只有 `f34_eureka_guard.py` 读取，没有任何生产者；`comm_health.wire_samplers`/`register_channel` 只在 `comm_health.py` 自身与测试中出现；`kernel_guardian.py:2084,2094` 只上报 `guardian_to_kernel`，不是 `f34_to_kernel`；`comm_health.py:643-664` 的真实采样器仍是 TODO 桩。
- `_independent_death_evidence()` 只认 `transportHealth['f34_to_kernel'] == 'disconnected_confirmed'`（`f34_eureka_guard.py:1657-1678`），空 dict 永远取不到该值 → 永远返回 `None`。
- `transport_terminate_retired` 生产默认 `True`（`f34_eureka_guard.py:168-174`），且 `terminate_session` 只要没有独立死亡证据就转 `_observe_transport_fluctuation` 直接返回（`:1744-1749`）。**即生产态 f34e 在任何 terminate 决策上都会永久抑制**（除非外部注入 `death_evidence_provider`，standalone 未注入）。

**结论**：`transportHealth:{}` 不是 kernel 不可达/状态异常的证据，而是 **f34e 进程从未接线 comm_health 的静态空缓存**。它把“本应终止”的 rootStrict 到期永久变成“每 5s observe 一次”的死循环。

### 5.3 当时 kernel 是否真的失败？

- 13:44:10 前后（13:44:08–13:44:13）桥日志：多个 `/api/health` 200、`/session/status` 200、`ses_26t64…/state` 200；首条 suppressed 发生时核是活的（`bridge.log:29575-29605`）。
- 13:44–13:47 统计：`/api/session/status` 200=137 次，另有 2 次 500（13:46:05.803、13:46:20.479）与 1 次 503（13:46:05.781），2 次 `Request timed out`（13:46:23.529、13:47:37.849）；但这些都是首条 suppress 之后，且属于短暂/局部。
- 13:46:59 的 f34e 事件确有 `503 on /session/status: scan_incomplete`（`events.jsonl:39780`），13:47:55 起桥 `/event` 出现 SSE 容量 503（上限 48），说明当时存在真实容量/扫描压力；但**不能解释 13:44:10 开始的永久抑制**，因为其时 status 200 且根因是空 registry。

### 5.4 能否解释“时间到了整个会话停了/或没停”？

- **对 `ses_26t64…`：能解释“时间到了却没停”**——13:44:10 起本应终止，但永久 suppressed，实际未停（仍 busy，`terminatedSessions: []`）。
- **对主会话 `ses_iyd5…`：不能解释“停了”**——f34e 对主会话只有 `long_active_subtree` 告警（13:39:07、13:54:13、14:09:15），从未产生 terminate 决策，也未调用 main action `/terminate`（app.log 仅 12:53:19 server listening/ready 两行）。主会话 14:10:34 停止是渲染层 stop-all 人类路径（§三）。
- 因而：人类报告的“整个会话停了”与 f34e 45min 守卫是**两条独立链**：主会话被人类 stop-all 停；`ses_26t64` 因 transport 死锁没停。

---

## 六、GAP 清单（建议，不改代码）

### GAP-01（高）运行中主输入栏把用户输入静默吞掉（无提示/无日志）
- **位置**：`cherry-studio-v1.9/src/renderer/src/pages/home/Inputbar/components/InputbarCore.tsx:205`（`isSendDisabled` 含 `isLoading`）、`:334-339`（Enter 被 `!isSendDisabled` 拦住）、`:632-646`（`isLoading` 时按钮变暂停）；`AgentSessionInputbar.tsx:453`（`canAbort = topicRunActive.runActive`）、`:574-576`（`sendDisabled` 直接 `return` 无日志）、`:842-845`（`isLoading={canAbort}`）。
- **证据**：14:01:33 问题挂起后根回合保持 `runActive/busy`；14:01–14:10 主输入/桥零 prompt；`SendMessage` 无任何日志。
- **最小修法**：存在 pending question 时，把主输入栏 Enter/发送路由到当前问题卡（或禁用并显示明确占位文案“请先回答上方问题”），`sendDisabled` 早退打 WARN（含 sessionId、inputEmpty、reason）；避免静默。
- **风险**：误把普通聊天输入发给问题卡；需按 `pendingQuestion` 精确门控，并保留会话切换/多问题卡的 session 归属校验。

### GAP-02（高）问题卡提交/拒绝的静默路径与不可发现状态
- **位置**：`AskUserQuestionCard.tsx:388-389`（`if (!requestId) return` 无日志）、`:463-465`（reject 同）、`:526-535`（`disabled={!allAnswered || isSubmitting}` 无原因提示）、`:250-256`（自定义输入仅 onChange，无 Enter 提交）、`ipc.ts:329-344`（payload 无效时静默返回 `{success:false}`）。
- **证据**：14:01:33 后无 `question replied/rejected`，无主进程 warn/error，无 renderer error；问题卡卡在待答态的可能入口均无落盘。
- **最小修法**：`!requestId` / `submitDisabled` 时给 error 级别日志与 toast 原因；自定义输入支持 Enter（仅最后一题或单题）触发显式提交；`ipc.ts:344` 无效载荷加 warn（含 callID、payload keys，绝不记录答案内容）；`AskUserQuestionCard` 对 `streaming/invoking` 状态给出“解析中/待提交”而非误判完成态（若实际存在该形态）。
- **风险**：多题卡 Enter 提前提交；必须保留 `allAnswered` 校验；日志不得泄露用户答案。

### GAP-03（中）主进程对无效 kernelQuestion IPC 无告警，观测面断裂
- **位置**：`cherry-studio-v1.9/src/main/ipc.ts:329-344`。
- **证据**：全窗口无 `Eureka kernel question decision without registered request`、无 `Failed to resolve kernel question decision`；若调用方传了无 `kernelQuestion` 的 `updatedInput`，该分支只返回 false 不落日志。
- **最小修法**：在 `:344` 增加 `logger.warn('Eureka kernel question submission without kernelQuestion payload', { callID, hasUpdatedInput })`；`resolveKernelQuestionDecision` 失败已有 warn，保持。
- **风险**：日志量/敏感字段；只记录 ID 与存在性。

### GAP-04（高）watchdog 把“等待人类回答”误判为 slow/unobservable，`busyWindows` 永久累计
- **位置**：`EurekaAgentService.ts:2409`（`busyWindows=0` 只初始化）、`:2680-2698`（busy 分支无 awaiting-human 豁免、`busyWindows += 1` 后无清零）、`:2943-2973`（`reconcileTurnState` 无 question/awaiting-human 状态）、`:2569-2611`（探树只探后代 busy）、`:147-150`（max=20）、`:2494-2532`（`emitUnknownEscalation` 错误文案/root_pacing）、`:2539-2556`（无限 wait 循环）。
- **证据**：`app.log:17133-17720` `busyWindows 16→22`、14:07/14:09/14:10 `reason=busy-max` + `unknown`；同期桥 `/state` 145 次全 200（0–2ms），黑盒 `stateTimeline` 根会话持续 busy、`eventTail` seq 3353/3356 `question（未收尾）+ busy`。
- **最小修法**：在 `reconcileTurnState` 读取/保留 `questionPending/awaitingHuman`（或基于核 `/state`/最近事件 `question.v2.asked` 未收尾判定），命中则按“等待人类”语义跳过 busyWindows/unknown；任何非 watchdog 的核事件/问题回答/成功终态到达时清零 `busyWindows` 与 `unknownStartedAt`；`busy-max` 日志/信号改为「等待人类/Pending question」，不写“内核不可观测”；保持不 kill。
- **风险**：`/state` 是否暴露 pending question 需核对契约；若无，可用 `question.v2.asked` 与答复/终态配对作为进程内正交证据，避免假阴性。不得因此回退 P3“slow 不 kill”。

### GAP-05（严重）f34e `transportHealth` 空缓存导致生产态所有 terminate 永久抑制
- **位置**：`f34_eureka_guard.py:1641-1655`（进程内读 `comm_health`）、`:1657-1678`（只认 `disconnected_confirmed`）、`:1680-1736`（永久 observe）、`:168-174`（默认 `transport_terminate_retired=True`）、`:1744-1749`（无死亡证据即 suppress）；`comm_health.py:589-601,718`（空 registry→`{}`）、`:643-664`（stub TODO）、`:672-692`（`wire_samplers` 无产品调用）；`f34_eureka_guard_standalone.py:46-47`（仅 import 两 guard，无 comm_health 接线）；`kernel_guardian.py:2084,2094`（只有 `guardian_to_kernel` 上报）。
- **证据**：`events.jsonl:39753` `treeSilence=2873041 > 2700000`、`transportHealth:{}`、`deadEvidence:null`、`terminateInvoked:false`；`eureka_guard.log:9733` 起 393+ 次重复；`guard_state.json` `terminatedSessions:[]`、`ses_26t64…` 仍 `busy:true, terminatedAtMs:0`；13:44:08–13:44:13 核/health/status 全 200。
- **最小修法**：在 f34e 进程内实际接线 `f34_to_kernel` 采样/证据（注册 channel + 旁路采样 + 真实死亡证据上报；或由独立 guardian 将 `f34_to_kernel` 的 confirmed death 通过可审计 sidecar 传入注入 `death_evidence_provider`）；若当前阶段无可靠独立死亡证据，应显式降级并周期性升级人类信号/退出 observe 循环（而非每 5s 永久抑制）；对 `transportHealth` 为空打一次 warn + 状态字段 `transportWired:false`；同时补 `f34e` 集成测试：空 registry 下 rootStrict 到期不得静默 endless suppress。
- **风险**：错误死亡证据可能误杀活会话（模块17 INV-3/G-1 A 红线）；须严格只信 `disconnected_confirmed`，并保留 trace/回滚开关；无证据时只升级不杀是正确方向，但不能把“永不终止且无升级”当作完成态。

### GAP-06（中）f34e 重启后对已静默 root 重新 warm-up，延迟 rootStrict 生效
- **位置**：`f34_hang_guard.py:2745-2766`（`seeded_at_ms + window_ms` warm-up 门）、`:2868-2880`（root strict）。
- **证据**：`events.jsonl:39634` 13:13:39 `root_strict_pending treeSilence=1041551 < 2700000`；guard 于 13:23:25、13:29:07 重启（`:39744,39748`）；13:44:10 才首次 assess（距 13:29:07 约 15min）。rootStrict 45min 实际到点约 13:41:17。
- **最小修法**：重启后对已有 `last_activity_ms` 且 `treeSilence` 已超过 rootStrict 的根，不强制再等 15min warm-up（或缩减 warm-up 到首次 inventory 成功后仅等待 stream ready）；需保留防“重启即误杀”的 stream frontier 校验。
- **风险**：刚重启/stream 未 ready 时误判；必须以 stream ready + inventory 完整为硬前置。

### GAP-07（中）renderer 关键操作 INFO 不落盘 + abort IPC 无入口日志，事故不可还原
- **位置**：`cherry-studio-v1.9/src/renderer/src/services/LoggerService.ts:12-13,166`（默认 `MAIN_LOG_LEVEL=WARN`，INFO/DEBUG 不转 main）；`AgentSessionInputbar.tsx:495` 等 `logger.info` 不落盘；`sessionStreamIpc.ts:578-608` Abort IPC handler 无可检索日志（P1 才有）。
- **证据**：全窗口 renderer WARN/ERROR 除 `Missing key` 外为 0；但 `g1_plus_local_abort` / `Interrupting delegated subagent session (stop-all)` / `Aborting agent session message generation` 等 INFO 均未落到 app.log；事故只能从 main 的 P1 + f34 root record 反推。
- **最小修法**：对 agent 控制类事件（question submit/reject、stop click、abort IPC、send blocked by isLoading）用 `{logToMain:true}` 或 WARN 级带上下文字段落盘；`sessionStreamIpc.ts:578` 入口加 INFO `AgentSessionStream_Abort received`（sessionId、requestedAt）。
- **风险**：日志 PII（答案/输入文本）；只记录事件类型与 ID，不记录文本内容。

### GAP-08（低）U6 `root_pacing` 文案在 busy/waiting-human 场景误导
- **位置**：`EurekaAgentService.ts:2502-2504`（“Eureka 内核仍不可观测/暂时不可观测”）；`App` 侧 `U6SignalPresenter.tsx:93-107`（toast）。
- **证据**：14:07:33/14:09:03/14:10:33 3 次 `root_pacing`，实际核 `/state`、`/session/status` 全 200；主会话是 pending question。
- **最小修法**：`reason==='busy-max'` 且检测到 pending question 时，文案改为“等待人类回答（未卡死、未终止）”；不要提“内核不可观测”。
- **风险**：若无法准确判定 question pending，需以“内核仍在运行但无新事件”中性文案兜底，避免误称正常为不可观测。

---

## 七、未证实项与下一步取证

1. **人类在 14:01–14:10 的具体 GUI 操作（点了什么/在哪输入/问题卡是否可见）不可判定**：
   - 现有 renderer INFO 不落盘、无历史截图、无当时 CDP 快照；`eventTail` 只能证明核发了 `question` 未收尾。
   - 下一步（只读）：若现场仍保留同一会话历史，经**只读** SQLite `mode=ro` 查询 `truth_eureka.db` 中 `ses_iyd5…` 的 part/question 行（仅看结构/状态，不写、不改），验证 question tool part 的 `status` 与 `toolCallId` 是否与 `call_00_KJWa…` 一致；或在复现环境中只读 CDP 抓取 `AskUserQuestionCard` DOM 状态（本次按约束未执行）。
2. **14:01:33 问题内容/题数、以及卡片状态（pending/running 还是误判完成/streaming）不可判定**：
   - 日志只有 `callID/requestID`；`KernelQuestionCard` 的测试锁定的是 `pending/running`，但 live part 状态需 DB/渲染态证据。下一步：对同一会话做一次受控复现并记录 `onChunk`/tool part `status` 与卡片 DOM。
3. **14:10:34 stop-all 是真人点击还是 CDP/脚本驱动 UI IPC 不可区分**：
   - 主日志只看到渲染层 IPC（`P1`）与 Abort 路径；步骤 7 的日志缺口补齐前，不能进一步区分操作者形态。下一步：看是否有人类/Cdp 操作记录或补 Abort IPC 入口日志后复现对照。
4. **f34e 是否曾通过 main action `/terminate` 被调用（主 action 服务成功请求无日志）**：
   - 从 `events.jsonl` 看 14:10 前后无主会话 terminate 决策/观察，main action server 成功路径不打日志（`F34EMainActionServer.ts:530-536` 无 logger）；本次以 guard 决策事件和 app.log 仅启动行作“无调用”推断。下一步：在 main action `/terminate` 成功分支补请求日志（或查 sidecar/代理计数）后即可变“已证实”。
5. **f34e 13:23/13:29 重启原因**：
   - 事件只记录 `started` 新 PID；未追 supervisor/资源日志。可能与 13:23:22、13:25:12/17 inventory GET `/session` 超时或资源退避相关，未坐实。下一步：读 supervisor/guard 标准输出日志与 13:20–13:30 资源记录。
6. **f34e 13:46:59 `/session/status` 503（scan_incomplete）与 13:47:55 SSE 503 容量上限是否有关联**：
   - 已证实两者在时间上相邻且 13:44–13:47 有 2×500、1×503、2 次 timeout；但 13:44:10 首条 suppress 发生在这些之前、status 200，故不是 suppress 根因。下一步：若需根治，可查分片扫描/SSE 并发（48 上限）与 f34e/其他监控客户端连接数。

---

## 八、一句话给主线程的处置建议

- **优先修**：GAP-05（f34e 永抑制，直接导致 rootStrict 到期不生效）与 GAP-01/02（输入/问题卡静默无响应 + 无观测）；GAP-04（watchdog 误报/`busyWindows` 不清零）应同步修，否则每次长问题等待都会在 30min 后刷“内核不可观测”并误导操作者点击停止。
- **不要误判**：14:10:34 主会话停止不是 f34e/时间墙触发，而是渲染层 stop-all 人类记录；`ses_26t64` 的“时间到了没停”才是 f34e 45min 窗口被 transport 空缓存永久抑制。
