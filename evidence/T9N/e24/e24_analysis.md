# E24 / OB-30 根因勘察案卷 ——「第二轮指令 203s 无反应」

> 批：T9-N7（f13-infra-sweep 支线 subagent）｜日期：2026-09-30｜对象：回合交互 / 事件送达链（确定性机制 + 时序）
> 六步工艺：Skill `popper-sword-coding`（第一动作显式调用）
> 证据根：`evidence/T9N/e24/`｜机器可读汇总：`e24_cross_source.json`

---

## 0. 结论速览（三值）

| 判别式 | 结论 | 置信 | 依据（独立源） |
|---|---|---|---|
| **(a) 主进程/渲染层事件循环阻塞 → 批量补账** | **证伪** | 高 | 代码机理（环/阀=snapshot-diff；watcher 原位合并）+ 黑盒 activityHistogram（窗内 watcher 持续流动）+ APP elP99=110.3ms |
| **(b) 第二轮 prompt 未送达内核** | **成立（事故窗内）** | 高 | 三独立源同向：桥 `bridge.log` / 内核 `opencode.log` / 内核 `opencode-dev.db`（+ cherry `agents.db` 同向） |
| **断点：renderer→main IPC vs main→桥 HTTP** | **当前不可判定** | — | 该两环无 durable 日志（主进程 winston 13:30:45 起停写＝OB-17；渲染层无持久真相源） |
| **「很久后突然完成」** | **当前不可判定** | — | 05:32:54→07:17 之间各 durable 源均无对应记录 |

**一句话**：OB-30 的「203s 全源静默 → 批量补账」**首先是观测面 artifact**（不是队列批量补账）；内核在窗内**真静默**；**第二轮指令未到达桥/内核**（断点收窄至桥之前），但最后一环（渲染层/主进程发送侧为何未发出）**不可判定** → 按 `rules-5 §2.4` 升级呈报（不沉默）。

---

## 1. 六步①定标尺 —— 断言句式

对端＝「回合交互/事件送达链」（renderer → main IPC → 桥 8770 → 核 4096 → 事件回流 → 黑盒/渲染层）。
三选一不变量（本边界适用）落在「**对账收口**」分支：

> **注入/发生「第二轮指令」后，N 窗口内该轮次必须在内核侧（durable 存储 / 日志）留下可核对的准入记录；若未留下，必须在 UI 侧显式失败（typed error），不得静默悬挂。**

窗口化转写（标定纪律）：**N = 10s**，依据 = 发送侧硬超时 `SSE_CONNECT_TIMEOUT_MS = 10000`（`EurekaAgentService.ts:112`，发送前置 `await waitUntilConnected`），×1.0（该常量即产品自带的发送闸门上限，非拍脑袋）。→ 断言：**「第二轮指令发出后 10s 内，内核侧应出现该轮 user 消息 / 轮次日志；否则 = 未送达（FAIL）」**。

## 2. 六步②布探针 —— 观测面与参照通道

| 观测面 | 落点 | 采集 |
|---|---|---|
| 内核 durable 存储 | `C:/Users/jopsa/.local/share/opencode/opencode-dev.db`（`message`/`event`/`session_input` 表） | user 消息时序、event 类型普查 |
| 内核自有日志 | `C:/Users/jopsa/.local/share/opencode/log/opencode.log` | `message=loop/stream/exiting loop` 时序 |
| 桥日志 | `modules/模块0_核适配层/data/logs/bridge.log` | 入站 `POST /api/session/*/prompt` 时序 |
| cherry 登记簿 | `%APPDATA%/CherryStudioDev/Data/agents.db`（`sessions` 表） | 会话 created/updated 时序 |
| 黑盒观测面（E29-β 新增） | renderer CDP `window.api.blackbox.getSnapshot()` | `turnTrace` / `rendererProbe`（longTask/elDelay）/ `eventTail` 四字段 |
| 参照通道（基线） | ①改前行为（内核健康世界线的 prompt 送达时延）②期望终态（对账收口）③独立反查源（上表四 durable 源） | — |

**I7 器械自检**（`e24_env.json`）：CDP 通道活性 true / DOM 锚点命中（`.agent-navbar`、`agent-session-inputbar-shell`）true / 内核 4096 `/api/health` 可达 true / 黑盒 `rendererProbe` 全键在位（E29-β 前置就绪）。→ 观测面成立；**无 I7 失效项**。

## 3. 六步③证据勘察 —— file:line 定位 + 独立源交叉

### 3.1 黑盒包「静默」的机理（本案关键）

- **环/阀源是 snapshot-diff，非周期源**：`orchestrator.ts:1121 diffGateIntoFlow` / `:1142 diffSessionsIntoFlow`，唯一调用点 `:727`（`getSnapshot()` 内，`nowMs=snapshot.meta.capturedAtMs`）与 `:898`（会话环快照段）。首观只建基线不出行。
  ⇒ **无 `getSnapshot()`（面板未开/未导出）→ 「环」「阀」零行**，与「事件是否被阻塞」无关。
- **watcher 帧 3s 窗原位合并**：`orchestrator.ts:298-327 appendWatcherFrame`——`atMs - burst.lastAtMs ≤ WATCHER_COALESCE_WINDOW_MS(3s)` 时**更新同一行**并推进 `atMs` 到末帧。
  ⇒ 连续帧（无 3s 间隔）→ **整窗合并为一行**，其 `atMs`＝末帧时刻。本案 `seq577 ×457 @05:36:40` 正是 05:33:18→05:36:40 整窗 watcher 帧的一行：`457 / 201.75s = 2.26/s`，与 `activityHistogram` 各 10s 桶 watcher 19–32（1.9–3.2/s）**逐率吻合**。
- **turnTrace 只由核事件驱动**：`:437` `trackTurn(f)` 位于 `appendKernelEvent` 内 ⇒ 核静默则 turnTrace 不更新。

⇒ 「203.7s 全源静默 → 同一毫秒批量补账」＝**（i 核真静默）+（ii 环/阀无 snapshot 不发）+（iii watcher 合一行）** 的观测面合成像；窗末「批量」＝一次 `getSnapshot()`（面板开启/导出）触发 diff 首现 + watcher 行合窗关闭。**不是队列积压后 flush。**

### 3.2 (a) 证伪的三重独立证据

1. **强度真相**：`activityHistogram` 窗内各桶 watcher 持续（≈2/s）——watcher 帧经**主进程** IPC（watcher host 子进程 → 主进程 `idePanelService.onFrameEmitted` → `appendWatcherFrame`）流动 ⇒ 主进程事件循环**未被阻塞**。
2. **主进程事件循环延迟**：`processBus.APP.detail.elP99Ms = 110.3ms`（uptime 1374s）——无 200s 级延迟样本支配分位。
3. **无事件可 flush**：内核窗内真静默（见 3.3），故「批量补账」不含核事件。

### 3.3 (b) 成立的四源同向（断点收窄至「桥之前」）

**UI prompt 路径**（`EurekaAgentService.ts`）：`renderer→main(IPC invoke) → :905 await waitUntilConnected(10s) → :913 sendKernelPrompt → :1129 requestJson → BRIDGE_BASE_URL(127.0.0.1:8770)/api/session/:id/prompt → 桥 → 核 :4096 prompt_async`。
（**要点**：prompt 走**桥**；`SessionRelay` 只消费 SSE 事件，**不在发送路径上**——故越界候选「断在 relay」在机理上不成立。）

| 源 | 观测 | 结论 |
|---|---|---|
| 桥 `bridge.log` | 末次入站 `POST /api/session/*/prompt` = **13:29:46.936**；次行 = 13:38:24.646（`GET /api/event` 重连，非 prompt）。且 13:34–13:35 桥**活跃**（412 行 healthz/checkpoint） | 窗内**零入站 prompt POST** → 指令未到桥（桥未死，非桥侧丢包） |
| 内核 `opencode.log` | `:37501` 05:32:54.396 `exiting loop` → `:37502` 05:38:24.622 `event connected`，**中间 0 行**；此后仅 5:07min 心跳至 07:17 重启 | 窗内内核**零轮次** → 核未处理任何请求 |
| 内核 `opencode-dev.db` | `message` 表末 user 消息 **05:32:50.713Z**；下一次 **07:17:24.663Z**；窗内 0 条 | 内核 durable 层**未准入**任何 prompt |
| cherry `agents.db` | `sessions` 末次触碰 05:32:36.328Z；下一次 07:16:19.807Z；`session_messages` 恒 0 行 | 登记簿同窗零触碰（同向） |

⇒ **第二轮指令在事故窗内未送达内核**，且**断点在「桥之前」**（renderer→main IPC 或 main 发送前置段）。两候选环均无 durable 日志（主进程 winston 13:30:45 起停写＝OB-17 缺口）⇒ 具体环**当前不可判定**。

### 3.4 旁证与语义澄清

- 内核 event 表 `session.next.prompt.admitted/prompted` **共 36 对且全在 2026-08 期**（与 `session_input` 36 行同代）⇒ 现行路径不发该事件，**印证 T9-N6c**「turnTrace 由 V1 等价信号派生」；也说明**无法用 admitted 事件直接判送达**，故本案改用上述四源交叉。
- 内核 `session_input`（prompt 准入账，含 `admitted_seq/promoted_seq`）**自 2026-08-15 起停更** ⇒ 现行 prompt 准入无独立账 ⇒ 该观测面在本案**不可用**（能力边界，登记）。

## 4. 六步④⑤复现设计 + 红先证

### 4.1 复现脚本（已落盘 `e24_repro.py`）

场景：真实并行拉起两个后台子代理（D9 旗标已开）→ 主会话 turn 结束 → **立即**发第二轮指令 → 高采样观测 `turnTrace`（admitted/prompted/firstTool/ended）+ `rendererProbe`（longTask/elDelay）+ `eventTail`。采样 1.5s（标定：发送闸门 10s 的 1/6，足以分辨「阻塞尖峰」与「未送达」）。

### 4.2 判据（可证伪，RED/GREEN/复算）

- **J1（证伪 (a)）**：断言「若 (a) 成立，则静默窗内不存在经主进程流动的 watcher 帧强度，且 APP 事件循环延迟分位应呈 200s 量级」。
  - **RED（反事实期望 AssertionError）**：把事故包 `activityHistogram` 的 watcher 桶 + `APP.elP99` 代入上述期望 → 期望值（watcher≈0、elP99≫1e5ms）与实测（watcher≈2/s、elP99=110.3ms）**矛盾** → (a) 断言被证伪。
  - **GREEN**：代码机理（环/阀 snapshot-diff、watcher 原位合并）+ 内核真静默三者自洽。
  - **复算命令**：`python evidence/T9N/e24/e24_cross_source_recalc.py`（见 §6）。
- **J2（检验 (b)）**：断言「第二轮指令发出后 10s 内内核侧应出现该轮记录」。
  - **RED**：以事故窗为输入，四 durable 源在 `[05:33:18, 05:36:40]` 与 `[05:32:54, 07:17]` 内均无该轮记录 → 断言失败 ⇒ 判定「未送达」。
  - **GREEN 条件**：现场活测中第二轮 admitted 延迟 ≤10s → 断言通过（= 送达）。
  - **复算命令**：`python evidence/T9N/e24/e24_cross_source_recalc.py`。

### 4.3 实测（GREEN 侧）：现场活测**未复现**

`e24_repro.json`：内核经 `window.api.kernel.ensureReady()` 拉起（4096 healthy）；UI 发 P1（并行委派）→ 主会话 idle → 发 P2。
- P2 发出 `1790702390703` → 该轮 `promptAdmittedAtMs = 1790702391796` ⇒ **admitted 延迟 ≈ 1.09s（脚本测得 ≤1.53s）**，J2 通过。
- `seqCursor` 20→281 连续推进；`channelAlive=true`；`droppedCount=0`。
- `longTaskCount` 25→437 平稳增长；`longTaskMaxMs` 557（页面加载遗留）逐步衰减；`elDelayP50` 72–118ms / `elDelayP99` 96–557ms —— **无 200s 级停滞、无全源静默**。
⇒ **现象为世界线条件性（内核静默 / transient），非稳态缺陷**；本轮活测**未取得产品侧 RED**（诚实登记）。

## 5. 六步⑥收口 —— 三值结论与断点定位

- **(a) 证伪**（高置信）。
- **(b) 成立（事故窗内）**：**第二轮指令未送达内核**；断点已收窄为**桥之前**（renderer→main IPC 或 main 发送前置段 `waitUntilConnected`/`sendKernelPrompt`）。
- **不可判定**：① 桥之前的具体环节；② 「很久后突然完成」。原因 = 该两环无 durable 日志（主进程 winston 13:30:45 停写＝OB-17；渲染层无持久真相源）。**不得偷换为「默认完成」**。
- 若后续要定死最后一环，需新增观测面：**渲染层发送意图/发送结果埋点**（rendererProbe 增「最近一次 prompt 提交时刻/结果」）+ **主进程 prompt 发送锚日志持久化**（修 OB-17）。

## 6. 复算与自证

- 汇总：`evidence/T9N/e24/e24_cross_source.json`
- 复算脚本：`evidence/T9N/e24/e24_cross_source_recalc.py`（纯只读；对 §4.2 J1/J2 做机器判定）
- 现场器械：`e24_env.json`；活测：`e24_repro.py` / `e24_repro.json`
- 内核源勘察：`e24_kernel_db_probe.{py,json}` / `e24_kernel_input_probe.{py,json}` / `e24_kernel_message_probe.{py,json}` / `e24_kernel_user_timeline.{py,json}` / `e24_kernel_event_probe.{py,json}`
- cherry 源：`e24_cherry_sessions_probe.{py,json}` / `e24_admit_and_cherry_probe.{py,json}`

## 7. 未闭合项与接续入口（rules-5 §2.4 升级材料）

| 未闭合项 | 原因 | 是否阻塞依赖链 | 已试路径 |
|---|---|---|---|
| 断点（renderer→main vs main→桥） | 无 durable 日志（OB-17 + 渲染层无真相源） | 否（E24 结论已可交付；仅最后一环未钉） | 内核 log/db ×2、桥 log、cherry db 四源交叉均已穷尽 |
| 「很久后突然完成」 | 同上；且「第二轮指令」发出时刻/目标会话未被独立源唯一钉定（note/00 §7.1 的窗绑定属二次归纳） | 否 | 全库 user 消息时序（2026-09-29 全天）已穷举 |
| 内核 prompt 准入独立账不可用 | `session_input` 自 2026-08-15 停更 | 否（已用四源替代） | 已改用 message/event/日志交叉 |

**接续入口**：① 本批结论并入台账 `ledger/20` OB-30 行；② 建议新立项 = 渲染层「prompt 提交意图/结果」埋点 + OB-17（winston 持久化）修复——二者齐备后本 case 的断点可被 durable 源钉死；③ 需 GN-004 独立审查（**请主线程拉起**，本 subagent 不自行拉起）。
