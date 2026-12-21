# f27 R9 调研：预委派（T0→T2→T4）可观测性与插入点

> 角色：f27 R9 调研叶 P1（只读）。工程根 `D:\eureka_agent`。
> 约束遵守：**未改任何代码 / public/ / 配置；未重启 dev/核/桥；未杀进程；未发起新的 live 注入**。仅读 R8 既有证据、核日志、核 sqlite、cherry logs 与源码。
> 证据基准：R8 speed2 三轮（2026-10-26 23:16–23:24 本地）的 `round{1,2,3}_raw.json` / `rounds.json` / `T0_T5_REPORT.md` / `TREE_STATE_TRACE.md`，以及同轮核日志 `~/.local/share/opencode/log/opencode.log`、核 sqlite `opencode-dev.db`、cherry `EurekaAgentDev/logs/app.2026-10-26.79.log`。
> 本文件**不宣称 R9 / W1-β / 任何任务闭合**。

---

## 〇、结论先行

1. **T1（父线程“发出委派”）在当前所有既有可观测面里不存在可用的提前量。** 核日志中 task 工具的第一个专属证据是 `evaluated permission=task`，与 child `created` **同毫秒级**（R1: 15:16:31.093 / .094）；其后 1ms 内 child 已创建。父消息里的 task tool part 反而**晚于 child 4.6–5.5s** 才被核发布（R1: step-start T2+5.205、task pending T2+5.229、running/state.start T2+5.295）。桥 `session.next.tool.called` 同样晚（T2+4.7–6.1s）。
2. **根因不是“桥慢”，而是“工具先执行、part 事件后发布”。** 核 `SessionProcessor` 的代码注释明示 AI SDK 可能在 `start-step` 之前就内部执行工具（`opencode/packages/opencode/src/session/processor.ts:107-110`）；而父 assistant 的 step-start/reasoning/tool part 直到 T2+5.2s 才出现在核事件表（`event` 行 `data.time` 与 SSE 同刻），与 child 在 T2 已创建、child user message 在 T2+6ms 已落库形成明确反差。**task tool part 不是因果前置信号，而是滞后投影。**
3. **“真实发出委派”的可观测点 = T2（child session created）。** 这不是“预委派”，但它是当前架构里唯一诚实、可机判的“委派已发生”锚点。桥侧已经在 T2 通过 `session.created` 识别出 task 子会话并合成 `subagent-start`（`u0_task_subagent_synthesizer.py:222-252`）；真正被延迟的是 cherry 登记后的树投影（T3→T4 2.08–2.47s）。
4. **T3→T4 的 2.2s 不是“child 慢”，而是“数据源已具备、但当前回合过滤器把它挡住 + 投影链重建”。** DB 行在 T3 已写入；当前回合过滤只用 DB 行 `created_at`（`entry.child?.created_at ?? null`），block-only 条目该值为 `null`、被判 `unassigned` 并丢掉（`ClusterTreeTrigger.tsx:790-812`）。
5. **新发现（对 R8 口径的纠正）**：`SUBAGENT block.createdAt` **不是委派发生时刻**。它与父 assistant 的 **UNKNOWN 占位块复用路径一致**（`baseCallbacks.ts:135-139` 创建占位 → `subagentCallbacks.ts:1022-1048` 原地转成 SUBAGENT 块且不更新 createdAt → `create.ts:357`）。R1 实测该块 `createdAt=15:16:21.154`（T0+234ms），而 child 创建在 15:16:31.094（T2）。因此**不得把 block.createdAt 当作 T1 或 run 起点**；它可以作为“当前回合归属”的 live 证据，但必须用 `metadata.eurekaRestored` 排除历史重放块（`subagentCallbacks.ts:988`）。该归因是代码 + 时间戳的强推断，尚无逐路径插桩（见 §九-8）。
6. **T0→T2 的 6–12s 主要不是“模型思考”，而是核内 pre-stream 的真实工作**：本轮核日志显示 R1 的 loop→process 之间夹着 snapshot/git 日志（可见 ~1.7s；其前 3.9s 无日志，不可判定）+ watcher/project copy（~0.7s）+ location services（~1.4s），之后才开始 provider stream（见 §三）。因此根节点文案应说“准备上下文/建立工作区”，而不是“模型正在思考/正在委派”。
7. **推荐方案（详见 §七）**：**A（真实节点提前 + 根态铺底）为主，B（T2 intent 幽灵）为可选增强，C（核内 task 前事件）否决**。A 不需要新的委派语义，直接把“已登记的真实子会话”在 T3 就挂进树（requested 虚线态），并用根节点的“准备中”相位覆盖 T0→T2；B 只在人类坚持“注册前的幽灵立方体”时追加，且必须带超时消失与 restored 排除；C 的提前量只有 ~1ms（或需改核 raw stream，提前量不可判定），不划算且触碰核基线。

---

## 一、口径、证据与限制

### 1.1 时间点口径（沿用 R8，避免再次漂移）

| 点 | 定义 | 取法 | 本轮可用性 |
|---|---|---|---|
| T0 | 用户点击发送 | renderer `Date.now()`（注入前记录） | 可用 |
| T1 | 父线程“发出委派” | 不可观测（见 §四） | **不可用** |
| T2 | child 核会话创建 | 核 `/session` 的 `parentID=父` 且 `time.created≥T0`；`session.created` 交叉验证 | 可用 |
| T3 | cherry DB 登记完成 | `agents.db.sessions.created_at` + 主日志 `Kernel mirror session registered` | 可用（日志秒精度） |
| T4 | 集群树立方体首次可见 | 面板提前打开；MutationObserver 命中 child cherry id 的 `[data-cluster-node]` 首现 | 可用（DOM 观测） |
| T5 | child 首条文本 | child assistant text part `time.start` | 可用 |

> **本调研新增口径建议**：把“真实会话可用”与“DOM 首现”分开。语义上的 T4 应是 **T3 + `subagent-start` 到达渲染层**；R8 的 T4 只是“当前投影链碰巧把它画出来”的时刻。否则会把 2.2s 的投影缺陷误当成委派语义的一部分。

### 1.2 证据限制

- R8 的 kernel SSE collector 有 5 条 `parse Unterminated string`（`round1_raw.json.collector_errors.kernel`），说明**不能以“collector 没抓到”证明某事件不存在**；但同一 task part 的核 `event` 表 `data.time`、桥 `session.next.tool.called`、DB part 行三者一致指向 T2+4.6–6.1s，故“part 事件晚于 child”是可坐实的，不是采集丢失。
- 本文对 module12 的视觉结论以 `modules/模块12_集群树可视化/dist/index.js` 为准：**src 在 R8-P 事故中被误删，`src/domain/*` 目前是 `export * from dist/index.js` shim**（`test_reports/f27/r8/p/INCIDENT.md:23-27`；AGENTS §4.2 T14.5 / P0 记录）。未完成恢复前，任何 module12 实现改动都不得依赖“源树完整”，也不得再跑自指 `vite build`（`INCIDENT.md:35-38`）。
- 本文没有新增 live 注入；P3 占用 live 窗口。所有“实测”均引用 R8 已落盘数据或历史日志。

---

## 二、T0→T2 的真实事件链（渲染 → 主进程 → 桥 8770 → 核 → 模型 → task → child）

### 2.1 链路与代码落点

```
[renderer] AgentSessionInputbar.sendMessage
  AgentSessionInputbar.tsx:466-536
    → dispatchSendMessage(messageThunk)
[renderer] messageThunk.createAgentMessageStream
  messageThunk.ts:832-878（POST /v1/agents/:agentId/sessions/:sessionId/messages）
[main] agents router / handler
  routes/agents/index.ts:959（POST /messages）、:1009（挂载）
  handlers/messages.ts:32-61（createMessage）
[main] SessionMessageService
  SessionMessageService.ts:181-206（createSessionMessage → agentService.invoke）
[main] EurekaAgentService.invoke
  EurekaAgentService.ts:1066；:1171 subscribeTurn；:1177 waitUntilConnected；
  :1189 runBeforeFirstPrompt；:1194 sendKernelPrompt
  EurekaAgentService.ts:1468-1476 → POST 桥 /api/session/:sid/prompt
[bridge 8770]
  u0_http_bridge.py:1324（路由）、:1653-1663（_handle_send_prompt → send_prompt）
[kernel] POST /session/:id/prompt
  prompt.ts:1099（loop 日志）
  prompt.ts:1101-1210（filterCompacted / title fork / reminders / assistant msg 创建）
  prompt.ts:1222-1228（processor.create；processor.ts:111 预捕获 snapshot）
  prompt.ts:1235-1272（tools resolve / skills / env / instructions / MCP）
  prompt.ts:1281-1295（handle.process → LLM.stream）
  llm.ts:276-353（AI SDK streamText）、:357-381（fullStream → LLMEvents）
[kernel] 模型流出 tool call；AI SDK 执行 task 工具
  session/tools.ts:99-133（tool execute wrapper；:102-111）
  tool/task.ts:167-175（ctx.ask permission=task）
  tool/task.ts:178-181（agent.get）
  tool/task.ts:202-218（sessions.create → child）
[kernel] child 创建事件
  session/session.ts:532-540（publish Session.Created）
[bridge] SSE tap → 合成 subagent-start
  u0_http_bridge.py:2397-2412（_task_synthesizer.consume → _sse_bus_publish_sync）
  u0_task_subagent_synthesizer.py:222-252（session.created + title 签名 → subagent-start）
[main] EurekaAgentService.handleSubagentStart
  EurekaAgentService.ts:1755-1843
    :1799-1818 registerChildSession（T3）
    :1826-1829 isRestoredSubagentStart（核 HTTP 反查）
    :1831-1843 emitChunk(raw subagent-start，含 childKernelSessionId + 樱桃 childSessionId)
[renderer] subagentCallbacks.handleSubagentStart
  subagentCallbacks.ts:869-1139（建块 / 占位块原地转换）
  :1131-1139 SUBAGENT_MANIFESTED
[renderer] useChildSessions / useDelegatedSessions
  useChildSessions.ts:50-98（BFS）、:128-148（mount reload）、:155-164（manifest reload）
  useDelegatedSessions.ts:46-94（DB ∪ block 合并）
[renderer] ClusterTreeTrigger
  :556-581（buildHostClusterTree）
  :790-812（当前回合过滤）
  :814-819（stateOfChild）
[DOM] 立方体首现（T4）
```

### 2.2 各环可观测时刻（R8 三轮，均相对 T0）

| 环 | 可观测证据 | R1 / R2 / R3 | 证据位置 |
|---|---|---|---|
| T0 点击发送 | renderer `Date.now()` | 0 / 0 / 0 | `AgentSessionInputbar.tsx:466-536`；`rounds.json` |
| renderer → main → 桥 prompt POST | **未单独插桩**（R8 无该分点） | **不可判定**；上界 = 下一行 668–1,345ms | `EurekaAgentService.ts:1194,1468-1476` |
| 核父 user message 行 | 核 sqlite `message.time_created` | 668 / 1,133 / 1,345ms | `rounds.json` `T0->user_msg_created` |
| 核父 assistant message 行 | 核 sqlite `message.time_created` | 842 / 1,269 / 1,497ms | 同上 |
| 父 loop step0 | 核日志 `message=loop` | 835 / 1,263 / 1,491ms | `opencode.log` 15:16:21.755 等 |
| 父 pre-stream（loop→process） | 核日志 snapshot/location 段 | 见 §三（6.3–7.7s） | `opencode.log` |
| 父 process / stream | 核日志 `message=process` / `message=stream` | 8,517 / 7,577 / 8,420ms | `rounds.json` |
| 模型流 + task 工具执行 | 核日志 `evaluated permission=task` → `created` | 10,173→10,174 / 9,344→9,345 / 9,774→9,774ms | `opencode.log`（15:16:31.093/.094；15:22:13.043/.044；15:23:45.051） |
| **T2 child created** | 核 `/session.time.created`；日志 `created id=...` | 10,174 / 9,345 / 9,774ms | `rounds.json`；`opencode.log` |
| child `session.created`（探针采集面） | 核 SSE `session.created` rx（探针 collector；桥是另一 SSE 客户端，未单独打点 ms） | T2+33ms（R1） | `round1_raw.json.kernel_frames` |
| child user message 行 | 核 sqlite `message.time_created` | T2+6ms（R1） | 核 sqlite（见 §2.3） |
| child loop step0 | 核日志 `message=loop` | T2+93ms（R1） | `opencode.log` 15:16:31.187 |
| T3 cherry DB 登记 | `agents.db.sessions.created_at`；主日志 | T2+38 / +133 / +150ms | `rounds.json`；`app.2026-10-26.79.log` 23:16:31 |
| T4 立方体 DOM 首现 | MutationObserver / DOM poll | T2+2,505 / +2,216 / +2,524ms | `rounds.json` `dom_probe` |
| 父 task part pending（核） | 核 `message.part.updated` tool=task | T2+5,229 / +4,641 / +5,549ms | `round{1,2,3}_raw.json.kernel_frames` |
| 父 task part running（核） | `state.time.start` | T2+5,295 / +4,613 / +5,512ms | `rounds.json` `T1_task_part_state_start_recorded` |
| 桥 `session.next.tool.called` | 桥 SSE 帧 | T2+5,349 / +4,698 / +6,073ms | `round{1,2,3}_raw.json.bridge_frames` |
| 桥 `tool.called`（带 input） | 桥 SSE 帧 | T2+10,449 / +10,432 / +11,684ms | `rounds.json` |
| T5 child 首文本 | child assistant text part | T2+34,785–37,163ms | `rounds.json` |

### 2.3 关键原始证据（R1，T0=1793027780920）

核 sqlite：

- 父 user `msg_178c8b3d4001...` `time_created=1793027781588`（T0+668）。
- 父 assistant `msg_178c8b482001...` `time_created=1793027781762`（T0+842）。
- 父 step-start part `prt_178c8ed4b...` `time_created=1793027796299`（T2+5,205）；reasoning `...4e0...` = +5,208；task tool part `...8ed62...` = +5,229；task `state.time.start=1793027796389`（T2+5,295）。
- child session `ses_e8737270affe...` `time_created=1793027791094`（T2）；parent `ses_e8c5437b6ffe...`。
- child user `msg_178c8d8fc...` `time_created=1793027791100`（T2+6）。
- child assistant `msg_178c8d954...` `time_created=1793027791188`（T2+94）。

核日志（`opencode.log`，UTC）：

```
15:16:21.755  loop session.id=ses_e8c5437b... step=0
15:16:25.648  removing gitignored files from snapshot
15:16:27.260  failed to add snapshot files (index.lock)
15:16:27.352  tracking hash
15:16:27.966  watcher backend
15:16:27.977  project copy refresh
15:16:29.381  booting location services
15:16:29.437  process session.id=ses_e8c5437b... messageID=msg_178c8b482...
15:16:29.439  stream providerID=Cherry-deepseek modelID=deepseek-flash session.id=ses_e8c5437b...
15:16:31.093  evaluated permission=task pattern=general action.permission=task action.action=allow
15:16:31.094  created id=ses_e8737270affe... parentID=ses_e8c5437b... title="SPEED2-R1... (@general subagent)"
15:16:31.187  loop session.id=ses_e8737270affe... step=0
```

> 对照：child 在 15:16:31.094 已存在并开始 loop；而父 assistant 的 step-start/reasoning/tool part 在 15:16:36.299–.389 才发布。**父 part 面不是“委派发生”的前置证据，而是滞后 5.2s 的投影。**

---

## 三、T0→T2 的 6–12s 到底是什么（pre-stream 证据）

R8 只给出“pre-stream 6.3–7.7s / 历史 12.0s”，未拆段。本轮核日志（R1）首次给出可复算的分段：

| 段（R1） | 起止（UTC） | 相对 T0 | 证据 |
|---|---|---:|---|
| 父 loop step0 | 15:16:21.755 | +835ms | `message=loop` |
| snapshot 清理 gitignored | 15:16:25.648 | +4,728ms | `removing gitignored files from snapshot` |
| snapshot 失败（index.lock） | 15:16:27.260 | +6,340ms | `failed to add snapshot files` |
| snapshot tracking | 15:16:27.352 | +6,432ms | `tracking hash` |
| watcher backend | 15:16:27.966 | +7,046ms | `watcher backend` |
| project copy refresh | 15:16:27.977 | +7,057ms | `project copy refresh` |
| location services | 15:16:29.381 | +8,461ms | `booting location services` |
| process / stream | 15:16:29.437 / .439 | +8,517 / +8,519ms | `message=process` / `message=stream` |
| T2 | 15:16:31.094 | +10,174ms | `created id=...` |

结论：

- R1 的 7.7s pre-stream 里，snapshot/git 相关日志覆盖 15:16:25.648–27.352（约 1.7s，含 `index.lock` 争用）；**15:16:21.755–25.648 的约 3.9s 无日志，当前不可判定**；watcher + project copy 约 0.7s，location services 约 1.4s；之后才是 provider stream（1.65s 到 T2）。
- 这段是**核内真实工作**（`prompt.ts:1222` 的 `processor.create` 之前/其中；`processor.ts:111` 的预捕获 snapshot），不是“模型在思考”。
- 因此 T0→T2 的“发呆”不能用一个“正在委派”的立方体去解释；它更接近“工作区/上下文准备中”。（pre-stream 内部各子步骤的精确耗时仍受日志秒/毫秒混用与并发快照影响，见 §九。）

---

## 四、T1 专项：是否存在“父模型已决定调 task、但 child 尚未创建”的可观测时点？

### 4.1 候选逐个核

| # | 候选面 | 代码事实 / 实测 | 与 T2 的严格先后 | 判定 |
|---|---|---|---|---|
| 1 | renderer 父消息中的 task 工具块（subagentCallbacks / message parts / block state） | 子块由 `subagent-start` 驱动创建/转换：`subagentCallbacks.ts:869-1139`；`createSubagentBlock` 的 `createdAt` 是**占位块创建时刻**（`create.ts:347-375`；`baseCallbacks.ts:135-139` + `subagentCallbacks.ts:1022-1048`）；R1 实测 block.createdAt=T0+234ms，但这是父 assistant 占位块，不是委派 | 不是：语义上晚于 T2；时间戳上早于 T2 但**不可作委派证据** | ❌ 不可用（时间戳是占位，不是 T1） |
| 2 | 桥侧 `tool.called` / tool part 事件（pending vs 带 input） | `u0_http_bridge.py:2397-2412` 只做透传/合成；`session.next.tool.called` 在 R8 = T2+4.7–6.1s；带 input = T2+10.4–11.7s | 晚 | ❌ 不可用（晚于 T2） |
| 3 | 核 `message.part.updated` 中 tool=task 的 part | `processor.ts:324-329`（tool-input-start → ensureToolCall，pending） / `:340-360`（tool-call → running + input）；R8 实测 pending=T2+4.6–5.5s，running/time.start=T2+4.6–5.5s；input 在 running 时可读 | 晚 | ❌ 不可用（晚于 T2；code 层的“pending”在本轮没有提前出现） |
| 4 | 核日志 LOOP / LLM.run / tool 执行点 | `prompt.ts:1099` loop（T0+835ms）；`prompt.ts:1281` process/stream（T0+8.5s）；`task.ts:167` ctx.ask → `evaluated permission=task`（T2−1ms）；`task.ts:202-218` sessions.create → `created`（T2） | 只有 permission 日志**严格早 1ms**；其余要么早但不是 task（loop/process），要么与 child 同刻 | ⚠️ 仅 1ms 提前量，不可用作 UI 触发 |
| 5 | provider raw stream 的 tool-input-start（理论） | `llm.ts:276-353` 用 AI SDK `streamText`；`processor.ts:107-110` 明示 AI SDK 可能先执行工具再发 start-step；R8 的 stream→T2 = 1.35–1.77s，故模型 tool call 的**理论提前窗口 ≤1.35–1.77s** | 理论上可能早；**当前没有任何采集面证明其实际时点** | ⚠️ 理论存在，实测不可判定 |

### 4.2 结论

- **不存在**一个“已决定但 child 未创建”的、可被现有事件/DB/日志稳定观测的窗口。最接近的是 `ctx.ask` 的权限求值日志，但它与 child 创建相差 ~1ms，不能支撑任何可见的“预委派”阶段。
- 本轮 T0→T2 链路中的“模型流 + task 执行”只有 1.35–1.77s（R8 的 `stream→T2`）；这段里唯一的事实是**模型正在生成 tool call**，但它的 part 事件被推迟到 T2+4.6–5.5s 才发布。因此**不能用现有 part 面把 T1 提前**。
- 若一定要在“child 之前”拿到信号，只有两条路：
  1. 在核 `task.ts` 的 `ctx.ask` / `sessions.create` 之前发布一个**核总线事件**（提前量 ~1ms）；
  2. 在核 raw provider stream 层（AI SDK 之前/旁路）拦截 tool-input-start（理论提前量 ≤1.35–1.77s，实际不可判定，且需要改核）。
  两条都触碰 opencode 基线（AGENTS §4.2 仅允许 edit/write 的 feedback 补丁），需人类授权；**不建议**为 UI 目的走这条路。

### 4.3 关键纠正：block.createdAt ≠ 委派时刻

- `createSubagentBlock` 的 `createdAt: new Date().toISOString()` 是**块创建**时刻（`create.ts:357`）。
- 但 live 路径优先复用父 assistant 的 UNKNOWN 占位块：`baseCallbacks.ts:135-139` 在 `onLLMResponseCreated` 时创建占位块（R1 实测 T0+234ms），`subagentCallbacks.ts:1022-1048` 在 `subagent-start` 到达时把该占位块原地转成 SUBAGENT 块，**不更新 createdAt**。
- 结果：R1 的 child 块 `createdAt=2026-10-26T15:16:21.154Z`，而 child 实际创建于 `15:16:31.094Z`。差 9.94s。
- 影响：把 `block.createdAt` 当 T1/委派起点，会得到“委派发生在 T0+234ms”的假结论；把它当 run 起点（`useRunningDelegatedSessions` / `useClusterTerminalFacts` 的兜底）也可能把“父回合起点”误当“本次 run 起点”。**后续设计必须显式区分**：
  - live 块：`createdAt` ≈ 父回合占位块时间，只能作展示/辅助，**不可作稳定的回合归属判据**；
  - 历史重放块：`metadata.eurekaRestored=true`（`subagentCallbacks.ts:988`），其 createdAt 是重放时刻，**不得**作当前回合/新 run 证据。
- 但“占位块时间 ≈ 回合起点”只有毫秒级余量（R1 块 21.154 vs 发送后 21.321；渲染层用户消息 `createdAt` 未直接采集，**可能落在两者之间**），**不适合作为稳定判据**。A/B 的当前回合归属应显式继承 `rootInputId`（H3=D），时间戳只作展示/兜底。

---

## 五、若新增“真实发出委派”可观测事件：最小、最正确的插入点

> 前提：不得用 T2/T4/T5 冒充 T1；也不得在 renderer 发送时伪造委派。下面按“改动面/语义诚实度/提前量”排序。

### 5.1 插入点对比

| 插入点 | file:line | 提前量 | 能拿到的载荷 | 改动面 | 评价 |
|---|---|---:|---|---|---|
| **① 桥合成器 `_consume_birth`（T2 出生帧旁边发 intent）** | `u0_task_subagent_synthesizer.py:222-252`；注入点 `u0_http_bridge.py:2405-2409` | ~0（T2 同刻，SSE +33ms） | `childKernelId`、`parentKernelId`、`title`、`agent`、`ref` | U0（自有模块），不改核 | **最小且语义最诚实**：由 `session.created` + task title 签名触发，真实 task 子会话才发；不伪造 |
| **② cherry `handleSubagentStart` 顶部（登记前发 intent）** | `EurekaAgentService.ts:1799`（`registerChildSession` await 之前） | T2+~40ms（帧已到主进程） | 同上 + 可带 `restored` 标记 | cherry 主进程（自有） | 与①等价但稍晚；**不需要改 U0**，只在主进程加一次 `emitChunk`；失败路径可显式发 cancel |
| **③ 核 `task.ts` 的 `sessions.create` 之前** | `tool/task.ts:178-218`（`ctx.ask` 之后、`sessions.create` 之前） | ~1ms | `callID`、`parentSessionId`、`description`、`subagent_type`；**没有 child id** | opencode 核基线（受限） | 提前量只有 ~1ms；需改核；**不建议** |
| **④ renderer 发送时（T0）** | `AgentSessionInputbar.tsx:466-536` | 9–12s | 只有用户文本 | 渲染层 | **禁止**：无真实委派语义，必然产生假立方体 |

### 5.2 严格 T1 vs “出生即可见”的边界（重要）

- 如果“发出委派”按**严格语义**定义为“task 工具开始执行、child 尚未创建”，那么唯一正确的插入点是 **③ `tool/task.ts:167-218`**（`ctx.ask` 之后、`sessions.create` 之前）；但它的提前量只有 **~1ms**（R1 的 permission 日志与 child created 同毫秒级），**无法支撑任何可见的预委派阶段**。
- 如果想要更大的提前量，就必须上游到 **模型 raw stream**（tool call 开始处）；这不是“工具执行点”，且当前没有采集面，提前量不可判定（见 §九-2），并且必须改核。
- 因此，**①/② 的 intent 不是 T1**，不得在文档/代码/文案里把它标成“父模型已决定委派”。它的诚实语义是：**“task child 已出生（T2），但 cherry 登记/树投影尚未完成”**；它能把“出生”这一事实在树内提前到 T2，而**不是**把 T1 变可见。
- 若人类只接受严格 T1，则应直接采用 **③**，并接受“UI 上看不到提前量”的事实；若人类接受“出生即显示”，则用 **①/②**。
- ⇒ **本调研的建议**：不要为了 UI 去伪造或强造 T1。UI 目标用 **A（真实节点提前）+ 根相位**；只有人类明确要“注册前 ghost”时，才用 **B 的 ①/②**，并把它命名为 **birth intent**（出生意图），而不是 T1。

### 5.3 推荐插入点

**推荐 ①（桥合成器）；若不想动 U0，则 ②（cherry 登记前）。**

- ① 的位置正好是“核已经创建了 task child”这一事实的桥侧首次可见点；它不依赖模型自觉、不依赖 UI 猜测。
- ② 的语义相同，只是把“发 intent”放在主进程收到 `subagent-start` 之后、DB 登记之前；它的好处是**失败可以显式发 cancel**（`registerChildSession` 返回 null / 抛错时），不必只靠超时。
- 两者都不需要改 `public/`；如果新增 `subagent-intent` 帧类型，则按 §4.12 判断是否属于“eureka 独有事件帧契约”，若属于则需 public schema 与 s0601；若只在 main↔renderer 内部 raw chunk 中扩展，则至少要在模块12 `R0_CONTRACT.md` / cherry frame 类型中登记（不能裸字符串漂移）。

### 5.4 载荷（建议）

```ts
interface SubagentIntentRawValue {
  type: 'subagent-intent'
  // 身份：以核 child id 为唯一键；T2 即可得
  childKernelSessionId: string
  parentKernelSessionId: string
  // 去重/配对
  ref: string                 // task_<childKernelSessionId>（与合成器一致）
  intentKey: string           // `${parentKernelSessionId}:${childKernelSessionId}`
  // 展示（真实来源，不猜测）
  task: string                // 核 title（可去 `(@agent subagent)` 后缀再展示）
  subagent: { name: string; kind: string }
  // 时间/来源
  atMs: number
  source: 'kernel-session-created' | 'main-subagent-start'
  restored?: boolean          // 若为历史重放，渲染层必须丢弃/不建 ghost
}
```

- **临时节点 id**：`intent:<childKernelSessionId>`（或 `pre:<childKernelSessionId>`）。
- **并发/去重**：桥合成器已是模块级单例 + `_started`/`_finished` 幂等集（`u0_task_subagent_synthesizer.py:88-112, 235-252, 328`）；渲染层再按 `intentKey` 做一次 Set/Map 去重，防止多 SSE 客户端/多路径重复。
- **数量**：map 的 size 即“当前 pending 委派数”；每个 child 一个 ghost，互不合并。
- **原子替换**：`subagent-start` 同时携带 `childKernelSessionId` 与 `childSessionId`（`EurekaAgentService.ts:1831-1843`）。渲染层在一次 reducer/事务中：
  1. 按 `childKernelSessionId` 找到 ghost；
  2. 删除 ghost；
  3. 用 `childSessionId`（cherry id）创建/合并真实节点；
  4. 保持 `originInputId`、布局槽位、相机焦点不变（避免“替换时跳一下”）。
  若同一 `childKernelSessionId` 已存在真实节点（例如占位块已转换），只做 ghost→real 标记翻转，不新增节点。
- **失败消失**：
  - 显式失败：`registerChildSession` 返回 null/抛错时，主进程发 `subagent-intent-cancelled`（② 路径可做；① 路径需 U0 观察失败或由主进程补发）。
  - 超时兜底：从 `atMs` 起 3s（建议值，需实测）未收到 `subagent-start` → 删除 ghost；不得无限悬挂。
  - `restored=true` → 直接不建 ghost（历史重放不是“正在发出”）。
- **“无真实委派语义不得装饰”的满足方式**：
  - 触发源是核 `session.created` + task title 签名（`u0_task_subagent_synthesizer.py:233-234`）——**真实 task 子会话才发**；
  - 治理桥 spawn（title 无签名）不发（同文件注释与判据）；
  - 普通文本回合不发；
  - renderer 发送时**不发**；
  - ghost 的 hover 文案只能说“正在接入/等待子会话”，不得说“模型已决定委派/正在委派”（后者是推断）。

---

## 六、T0→T1 的 pre-stream：用“根准备中”而不是伪造委派

### 6.1 事实

- 父 assistant 的第一个 part（step-start）在 R1 是 T2+5.2s 才出现；在此之前，渲染层只有 user message + `generating=true`，**没有任何 assistant 文本/工具块**。
- 根节点恒存在，且 `rootStateOf(generating)` = `running`（`ClusterTreeTrigger.tsx:493`；root 注册见 `TREE_STATE_TRACE.md:23` 引用 `dist/index.js:599-606`）。
- 所以 T0→T2 的树内“没有响应”并不是“根节点没出现”，而是**单个 running 根立方体没有任何相位变化/文案变化**，看起来像发呆。

### 6.2 选项与代价

| 选项 | 做法 | 诚实性 | 代价/风险 | 建议 |
|---|---|---|---|---|
| **R1 根相位（推荐）** | 根立方体增加 `preparing` 相位：T0 后显示“准备上下文/建立工作区”，首个 step-start/reasoning/tool chunk 到达后切到“思考中/执行中”；由现有 chunk 流推导，不需要新事件 | 高（根确实在跑；不声称委派） | module12 根节点视觉 + 文案；需区分“无 chunk”与“chunk 已到”；对非委派回合同样显示，语义仍成立 | ✅ 推荐 |
| R2 静态“已提交”点 | 根保持 running，仅加一个“已提交”小点/文案 | 高 | 成本最低，但“发呆感”改善有限 | 备选 |
| R3 T0 预委派立方体 | 一发送就画一个半透明子立方体 | **低** | 无真实委派；普通问答/治理回合会出假立方体；违反反馈 §4/§7 | ❌ 禁止 |
| R4 核内 pre-stream 相位事件 | 在 `prompt.ts:1099-1281` 分段发 `session.next.step.preparing` 事件 | 高 | 改核基线；事件 schema/桥映射/契约成本高 | 不建议（除非未来要做精确进度条） |

> 结论：T0→T2 **应该**用“根准备中”状态，而不是伪造委派。它既满足“不要发呆”，又不破坏“无真实委派语义不得装饰”。

---

## 七、设计选项 A / B / C

> 三者的共同前提：T0→T2 用根相位（§六 R1）；不在 T0 画子立方体。

### 选项 A：真实节点提前（推荐）

**思路**：不造 ghost。让 T3 已登记的真实子会话块**立即**进入当前树，以 `requested`/`unknown` 的虚线低透明态显示；状态机随后把它推进到 `running`。视觉上等价于“预委派→真实”的连续过渡，但**没有临时 id、没有替换、没有孤儿**。

| 项 | 内容 |
|---|---|
| 触发点 | 现有 `subagent-start`（`EurekaAgentService.ts:1831-1843`）→ renderer 建块/占位块转换（`subagentCallbacks.ts:1022-1048`） |
| 与 T2/T3/T4 的关系 | T2：无节点；T3：真实节点以 `requested`/`unknown` 首现（A 把它当作“预委派视觉”）；T4'（当前 R8 的 DOM 首现）应被拉到 T3 附近；running 后原地过渡，不换 id |
| 临时节点 id / 替换 | **无临时 id**；节点从出生起就是 cherry child id；只做 `state` 过渡（requested → running），不换 id |
| 失败消失 | 登记失败 → 无块 → 树中无节点（天然消失）；真实 child 后续失败 → 保留为 failed/unknown（真实终态，不是 ghost） |
| 并发/去重 | 按 childSessionId 天然唯一；`useDelegatedSessions` 已有 child id 去重 |
| 对现有状态机侵入 | `ClusterTreeTrigger.tsx:790-812` 当前回合过滤：允许 **live start 产生的块**进入，**显式继承当前 `rootInputId` 作为 `originInputId`（H3=D）**，不依赖易漂的 block.createdAt；`metadata.eurekaRestored` 排除；`stateOfChild` 保持 fail-closed（无 registry → `unknown` 或显式 `requested`）；`terminalFacts` 不动；`subagentState` 不加状态 |
| 视觉 | 复用 `requested`：hollow + dashed + 0.2 opacity（`dist/index.js:1672, 1720, 1729, 1815`）；新增虚线流动/轻噪声/不可点击/hover 轮播（当前只有静态虚线；“正在链接…”文案在详情卡模型 `dist/index.js:421556`，不是 cube hover） |
| 测试判据 | ① T3→DOM ≤150ms（目标值，需标定；面板已开，p95）；② 块-only 在当前回合可见、历史回放不可见（restored 注入用例）；③ 替换后无重复节点（同一 child 1 个）；④ 不可点击（click 不产生 selection / NodeActionPanel）；⑤ hover 轮播 ≥5 条；⑥ 登记失败注入 → 0 节点 |
| 优点 | 改动最小、无新事件/新契约、无幽灵/孤儿、语义最诚实；直接消掉 T3→T4 的 2.2s |
| 缺点 | 不覆盖 T2→T3 的 ~40–150ms + `isRestoredSubagentStart` HTTP 时间；不是严格意义的“预委派”（是“已登记、未运行”） |

### 选项 B：桥/主进程 T2 intent ghost（人类原设计的最接近实现）

**思路**：在 T2（`session.created`）由桥合成器或 cherry 登记前发 `subagent-intent`；renderer 画 ghost（semi-transparent/dashed/noise/non-clickable/轮播），在 `subagent-start` 到达时原子替换为真实节点；失败/超时消失。

| 项 | 内容 |
|---|---|
| 触发点 | ① `u0_task_subagent_synthesizer.py:222-252`（T2）；或 ② `EurekaAgentService.ts:1799`（T2+~40ms，登记前） |
| 与 T2/T3/T4 的关系 | T2：ghost（`requested` 视觉）；T3/start 帧：ghost → 真实 cherry 节点（**语义替换点不是 R8 的 T4，而是 T3/start**）；T4'：真实节点 running；R8 的 T4 只是当前投影链的首现，B 把它提前到 T3 |
| 临时节点 id / 替换 | `intent:<childKernelSessionId>` → 在 `subagent-start`（含 kernel id + cherry id）时按 kernel id 原子替换为 cherry id 节点 |
| 失败消失 | 无 `subagent-start` 3s 超时 → 删除；`registerChildSession` 失败 → 显式 cancel（② 可做）；`restored=true` → 不建 ghost |
| 并发/去重 | 桥单例幂等 + renderer `intentKey` 去重；每个 child 一个 ghost；map size = pending 数 |
| 对现有状态机侵入 | 新 raw chunk 类型；`useDelegatedSessions` 增加 intent 源；`ClusterTreeTrigger` 的 turn filter 需要放行 intent（它无 DB createdAt，必须显式标记为当前回合）；`stateOfChild(intentId)` 返回 `requested`（但不写入 `subagentStateRegistry`，避免假 id 污染）；`terminalFacts` 不动 |
| 视觉 | 与 A 相同的 requested 视觉；hover 文案必须说“正在接入/等待子会话”，不得说“模型已决定委派” |
| 测试判据 | ① T2→ghost DOM ≤300ms（p95）；② 替换后 ghost 数=0、真实节点数=1；③ 登记失败注入 → ghost ≤3s 消失、0 真实节点；④ 治理 spawn 不产生 intent；⑤ restored 不产生 ghost；⑥ 多委派并发 → N 个 ghost；⑦ 不可点击；⑧ 轮播 ≥5 条 |
| 优点 | 覆盖 T2→T4 全段；最接近人类“预委派→原子替换”的描述 |
| 缺点 | 新帧类型/契约；ghost→real 的 id 替换/布局/相机复杂度；失败路径需要显式信号；若 `EUREKA_SUBAGENT_DELEGATION` 关闭，必须退回当前行为（不能假装有 intent） |

### 选项 C：核内 task 前事件（否决）

**思路**：在 `tool/task.ts` 的 `ctx.ask` 之后、`sessions.create` 之前发布 `subagent.intent` 核事件；载荷含 `callID`/`parentSessionId`/`description`/`subagent_type`，child id 在 `sessions.create` 返回后再补一条事件。

| 项 | 内容 |
|---|---|
| 触发点 | `tool/task.ts:178-218`（或 `session/tools.ts:102-111` 的 execute wrapper 起点） |
| 与 T2/T3/T4 的关系 | T2−ε（`callID` intent）→ T2（补 `childKernelSessionId`）→ T3/start（再合并 cherry id）→ T4'；三次 id 迁移 |
| 临时节点 id / 替换 | `intent:<callID>` → 需要第二事件补 `childKernelSessionId` → 再与 `subagent-start` 的 cherry id 合并；三层 id 映射 |
| 失败消失 | 权限拒绝/深度超限/未知 agent → 无 child；需显式 cancel 事件 |
| 并发/去重 | `callID` 唯一；并行 task 天然区分 |
| 对现有状态机侵入 | opencode 核基线改动（AGENTS §4.2 受限，需人类授权 + 变更档）；核事件 schema、桥映射、cherry 消费、renderer 消费全链新增 |
| 测试判据 | 核事件在 child 前 ≤N ms；callID↔child id 映射；失败 cancel；但**提前量实测 ~1ms**，测试只能证明“同刻”，不能证明“有意义的预委派” |
| 优点 | 语义上最接近“发出委派”的代码点 |
| 缺点 | 提前量 ~1ms，UI 上不可见；改核；三层 id 映射；收益/风险比最差 |

### 7.4 推荐

**推荐 A（真实节点提前）+ §六 R1（根准备中）**，理由：

1. 人类真正要解决的是“T0→T4 不要发呆”。T0→T2 用根相位解决；T3→T4 的 2.2s 用 A 解决。A 不需要伪造任何委派。
2. A 的改动面最小（主要是当前回合过滤 + requested 视觉 + 不可点击），不引入新事件/新契约/ghost 生命周期。
3. A 天然满足“失败直接消失”（登记失败无块）和“无孤儿/无重复”（id 从出生起就是 cherry id）。
4. B 只在人类坚持“注册前的幽灵”时追加；它能把 T2→T3 的 ~40–150ms（以及 `isRestoredSubagentStart` HTTP 的未知延迟）也盖住，但代价是新帧类型 + ghost 生命周期 + 失败信号。
5. C 否决：提前量 ~1ms，且触碰核基线，不符合“最小、最正确”。

> 如果人类认为 A 的 `requested` 态“不够预委派”，可以把 A 的视觉直接定义为“预委派视觉”，但**语义标签必须是“已登记、等待运行”**，不是“模型已决定委派”。这是唯一不违反“无真实委派语义不得装饰”的做法。

---

## 八、测试判据建议（双通道，供后续实现叶使用）

### 8.1 通道 A（过饱和机械化）

- **L1 归并/状态机单测**：
  - `mergeDelegatedSessions`：live block-only 在当前回合被保留；restored block 被排除；DB 行与 block 同 id 去重为 1。
  - `buildHostClusterTree`：无 child id 的条目不入树；intent（若采用 B）以 `requested` 入树；替换后 ghost 数=0。
  - `stateOfChild`：intent / block-only 不写入 `subagentStateRegistry`；无 registry 时 fail-closed。
- **L1 契约**：若新增 `subagent-intent` 帧，钉 payload schema（必填/可选/枚举/restored）；生产者（桥/主进程）与消费者（renderer）双向样例；非法载荷双拒绝。
- **L2 检查点**：树过滤器在“当前窗口已知/未知/restored”三种输入下的金样（A 的 `T3→DOM ≤150ms` 是**目标值**，需先做一轮标定，不能当既有事实）。
- **红先证**：每个新判据先跑一个"错误期望"必须 AssertionError（例如把 restored 块当 live → 期望被排除，但实际保留 → 红）。
- **不重跑 module12 自指 build**（P0 纪律，`INCIDENT.md:35-38`）。

### 8.2 通道 B（MDLT）

- 触发：真实 dev + 提示词注入一个 `general` 子代理（复用 `test_reports/` 探针；不新增 live 注入于本轮）。
- 判据（A）：
  - `T3 → [data-cluster-node] 首现` ≤150ms（**目标值，需标定**；p95，面板已开；负载敏感，标注非恒真）；
  - 节点首现时 state ∈ {requested, unknown, running}，不得是 `succeeded`（不得把终态当出生）；
  - 同一 child 的 `[data-cluster-node]` 数 = 1（无重复/无孤儿）；
  - 点击该节点不产生 selection / NodeActionPanel；
  - hover 轮播 ≥5 条（若实现），且 `prefers-reduced-motion` 下静止；
  - 登记失败故障注入（父会话缺失/重复 id）→ 0 节点。
- 判据（B）：
  - `T2 → ghost 首现` ≤300ms（p95）；
  - `subagent-start` 到达后 ghost 数=0、real 数=1（原子替换）；
  - 超时 3s 无 start → ghost 消失；
  - 治理 spawn（title 无签名）→ 0 ghost；restored → 0 ghost；
  - 2 个并发 task → 2 ghost，各自独立替换。
- 器械自检（AGENTS §4.13）：锚点命中数 >0、reload 类 `timeOrigin` 变化、注入内容核侧可检索、进程/端口 owner 正确；任一不成立 → 判“当前不可判定”，不得报产品红/绿。

---

## 九、当前不可判定项（显式）

1. **父 task part 为什么晚于 child 4.6–5.5s**：代码注释（`processor.ts:107-110`）支持“AI SDK 先执行工具再发 start-step”，但 5.2s 的具体构成（provider 流顺序 / AI SDK fullStream 缓冲 / 核事件持久化 / snapshot 竞争）**不可判定**；缺 raw provider delta 采集与核内分段插桩。
2. **raw provider stream 能否把“已决定 task”提前到 T2 之前、提前多少**：理论窗口 = R8 的 `stream→T2` 1.35–1.77s；实际提前量不可判定（没有采集面；AI SDK 可能在 tool-input-start 前就已执行）。
3. **T3→T4 2.08–2.47s 的精确分段**：`SUBAGENT_MANIFESTED → reload → BFS → 当前回合过滤 → VM 重建 → React render` 各段耗时未插桩；只知道 DB 行在 T3 已存在、块在 T4 已在 store（`store_blocks` 快照在 T4 之后，不能证明更早）。
4. **`isRestoredSubagentStart` 的核 HTTP 反查耗时**：`EurekaAgentService.ts:1826-1829` 在 `emitChunk` 之前；R8 未逐轮测量，无法判断它是否贡献了 T3→T4 的一部分。
5. **live block 在 T3 之后是否已经进入 renderer store**：`store_blocks` 只在 T4 后采样；`createdAt` 是占位块时间，不能反推 store 进入时刻。
6. **根立方体在 T0 时的实际视觉**：代码上 `rootStateOf(generating)`=running（`ClusterTreeTrigger.tsx:493`），但 R8 没有 T0 时的 DOM/state 快照；人类感知到的“发呆”是否只是“根 running 但没有动效”**不可判定**。
7. **pre-stream 内部子步骤的精确耗时**：本轮日志给出 snapshot/watcher/location 段（§三），但日志秒/毫秒混用、快照并发与 `index.lock` 竞争，精确占比不可判定；历史 12s 样本的分解仍不可判定。
8. **块 createdAt 在其他路径是否恒为占位块时间**：本轮 R1 是占位块复用路径；若某路径没有 `hasInitialPlaceholder`，`createSubagentBlock` 会以 `new Date()` 新建块（`subagentCallbacks.ts:991-1006`；无占位分支在 `:1089` 附近落库），此时 createdAt 接近 start 时刻。**两种路径不可从现有证据统一**。
9. **登记失败时是否会留下 intent/块**：当前 `handleSubagentStart` 在 `registerChildSession` 返回 null 时抛错（`EurekaAgentService.ts:1813-1817`），**不会发 start 帧**；但若采用 B 的 ② 路径，需要在同一处补发 cancel，现有代码没有该信号。
10. **`EUREKA_SUBAGENT_DELEGATION` 关闭时的树行为**：桥零合成（`u0_task_subagent_synthesizer.py:72-78`），树退回 DB/BFS；A 的“早挂”是否仍然成立取决于块是否还有 live start 帧——在开关关闭时可能只有 B2 回填路径，需单独验证。
11. **module12 源树恢复状态对实现的影响**：`src/domain/*` 是 dist shim（`INCIDENT.md:23-27`），任何改动是改 dist 还是先反拆源树，需 group lead/人类裁决；本轮不判定。
12. **多委派并发时的人类期望顺序**：是按“发出顺序”还是“child 创建顺序”，尚无证据/裁决；影响 ghost 排列与“第 N 个”文案。

---

## 十、证据索引（file:line）

### 10.1 发送 / 主进程 / 桥 / 核

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx:466-536`（sendMessage / dispatchSendMessage / SEND_MESSAGE）
- `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:832-878`（createAgentMessageStream / POST）
- `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1520`（调用点）
- `cherry-studio-v1.9/src/main/apiServer/routes/agents/index.ts:959,1009`
- `cherry-studio-v1.9/src/main/apiServer/routes/agents/handlers/messages.ts:32-61`
- `cherry-studio-v1.9/src/main/services/agents/services/SessionMessageService.ts:181-206`
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1066,1171,1177,1189,1194,1468-1476`
- `modules/模块0_核适配层/u0_http_bridge.py:1324,1653-1663,2397-2412`
- `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:72-78,88-112,126-143,222-252,328`
- `opencode/packages/opencode/src/session/prompt.ts:1099,1101-1210,1222-1228,1235-1272,1281-1295`
- `opencode/packages/opencode/src/session/llm.ts:276-353,357-381`
- `opencode/packages/opencode/src/session/tools.ts:59-90,99-133`
- `opencode/packages/opencode/src/tool/task.ts:151-218,220-249,254-268`
- `opencode/packages/opencode/src/session/processor.ts:107-124,225-262,324-360,433-439`
- `opencode/packages/opencode/src/session/session.ts:532-540,638-646,670`

### 10.2 登记 / 帧 / 树投影

- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1755-1843`（尤其 `1799-1818` 登记、`1826-1829` restored 反查、`1831-1843` emit）
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:869-1139`（尤其 `991-1006` 建块、`1022-1048` 占位块转换、`988` restored 标记、`1131-1139` MANIFESTED）
- `cherry-studio-v1.9/src/renderer/src/utils/messageUtils/create.ts:347-375`（createdAt / 确定性 id）
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/baseCallbacks.ts:135-139`（UNKNOWN 占位块）
- `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts:50-98,128-148,155-164`
- `cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSessions.ts:46-94`
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:493,556-581,723-729,790-812,814-819,872-895`
- `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts:101-123`（requested/spawning 映射）
- `modules/模块12_集群树可视化/dist/index.js:1287-1335`（planTurnTimeline）、`:1659,1672,1720,1729,1815,2879-2880`（requested 视觉/标签）、`:421556`（“正在链接拟态神经网络集群…”在详情卡模型）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:18-46`（VM v2 字段）
- `test_reports/f27/r8/p/INCIDENT.md:23-27,35-38`（module12 源树/自指构建禁令）

### 10.3 R8 数据/日志

- `test_reports/f27/r8/speed2/T0_T5_REPORT.md`（T0–T5 口径与时序）
- `test_reports/f27/r8/speed2/TREE_STATE_TRACE.md`（立方体数据源/过滤/刷新）
- `test_reports/f27/r8/speed2/LIVE_TIMELINE.md:93-103,196,204`（DB→可见延迟、subagent-start 未插桩）
- `test_reports/f27/r8/speed2/round{1,2,3}_raw.json`（kernel_frames / bridge_frames / store_blocks / dom_probe）
- `test_reports/f27/r8/speed2/rounds.json`（deltas_ms）
- `C:\Users\jopsa\.local\share\opencode\log\opencode.log`（15:16:21.755–15:16:31.187；15:22/15:23 两轮同型）
- `C:\Users\jopsa\.local\share\opencode\opencode-dev.db`（parent/child session+message+part 行）
- `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\logs\app.2026-10-26.79.log`（23:16:31 `Kernel mirror session registered` / BFS listing / backfill）

---

## 十一、本轮动作声明与 task 标识

- 只读调研：**未改代码、未改 public/、未改配置、未重启 dev/核/桥、未杀进程、未发起新的 live 注入**。
- 交付物：本文件 `test_reports/f27/r9/survey_predelegation.md`。
- `task_id`：**当前子会话不可自述**（按 rules-7，由拉起方从 task 工具返回结果捕获并回填；本会话结果中无可用自报值）。
- 未宣称任何任务/R9/W1-β 闭合。
