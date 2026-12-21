# 事故勘察报告：2026-12-15 13:2x–14:1x「桥没了 / 输入没反应」

- 勘察角色：事故勘察叶（只读勘察 + 本报告；未改生产代码、未启停任何进程、未写真实 DB、未跑打真实桥/核的测试）
- 勘察时间：2026-12-15 14:45–15:15（本地）
- 现场栈：`start_dev.py --target chatbox --renderer prebuilt --foreground`（PID 1892，12:53:13 起）；Electron 31868（12:53:16）；桥 `u0_http_bridge` PID 28484（12:53:22）；内核 Prokaryon PID 22388 / 端口 23336（12:53:23，shard-1 PID 40748 / 12:53:29）；kernel_guardian PID 3804；f34e guard（事故窗内 PID 24000→12784→37344）
- 主要证据源：`modules/模块0_核适配层/data/logs/bridge.log`、`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-15.log`、`test_reports/f34/f34e/{events.jsonl,heartbeat.json,eureka_guard.log}`、`test_reports/kernel_guardian_events.log`、`modules/模块i_EurekaProkaryon/data/truth_eureka.db`（只读）、`blackbox_ring/ring_*.json`、双方源码静态审阅 + 只读 SQLite EXPLAIN / 查询计时
- 证据边界：产物均为日志/只读库查询；历史逐请求耗时内核未落盘（GAP-08），故「当时每条请求各段耗时」只能由日志时刻、计数器和代码路径推断（已逐条标 已证实/推断/不可判定）

---

## 〇、一页结论

### 0.1 一句话结论

**桥 PID 28484 全程存活、未重启、未崩溃；「桥没了」是读数/链路侧的假象或间接症状——真实故障是内核读面在流式事件期间出现 5–30s 级锁队列卡顿（强证据指向今晨 01:48–02:25 加载的「读面根治批」增量投影 SQL 在 71.5 万事件上全索引扫描，实测 1712ms/次且挂在 `_readmodel_lock` 串行链上，并叠加 cherry 侧用 cherry 行 id 调 `/api/session/{id}/state` 的持续 404 洪水把 kernel 未命中查询也送进同一条 catch_up 锁队列），导致桥的 `GET /api/session/status` 8s 有界读超时、4 槽并发上限打满回 503、客户端 5s 超时断开形成 `ConnectionAbortedError 10053`；同时 13:47:55–13:58:33 内核 SSE 入口预算 48 被下游 `/api/event` 突发/重连风暴打满，桥「每条下游 `/api/event` 开一条内核 SSE」造成上游订阅 503 与事件流断窗。14:01–14:10 的「输入没反应」与桥侧无关：该窗口 bridge.log 无任何 POST prompt / question reply，14:01:33 主会话发 `question.v2.asked` 后挂起，直到 14:10:34 由 cherry IPC 发起 stop（P1 governance child interrupt + f39 W2 global stop root human record）才以 `user_interrupt` 结束；watchdog/f34e guard 均未杀会话。**

### 0.2 三值判定总表

| 命题 | 判定 | 依据（速览） |
|---|---|---|
| 桥 PID 28484 自 12:53:22 存活至勘察时、未重启/无致命崩溃 | **已证实** | 进程 StartTime 12:53:22；app.log 仅 1 条 12:53:23 sidecar 就绪、无桥退出/重启；blackbox ring `detail.pid=28484/uptime≈6765s`；bridge_stderr 仅客户端断连 traceback（ConnectionAborted 8804 / Traceback 6126）无致命崩溃 |
| 13:22–13:33 / 13:44–13:47 桥存在 status/active 8s 超时、503 过载、10053 客户端中断 | **已证实** | bridge.log 13:23/25/26/28/32 等；ring `sessionStatusTimeouts=19`（= 12 条 status 8s + 7 条 active 504 日志线）、`sessionStatusRejected=9`（= 9 条 inbound /api/session/status 503）精确对账 |
| 内核 `/session/status`、`/session` 在事故窗确实慢/超时（非桥自身卡死） | **已证实** | 内核 `/session/status` 完成日志 13:22:55→13:23:08 空窗 13s；f34e events 13:23:22/13:25:12/13:25:17/13:31:26/13:31:40/13:42:08 `session inventory: GET /session: timed out`；kernel_guardian_events 13:26:35/13:28:34/13:33:10/13:42:34 `kernel_slow_unobservable: status_unobservable:TimeoutError`；13:54:45 内核 `/session/status` 503「session busy 扫描不完整」 |
| 根因候选：`readmodel/projector.py::iter_unprojected` 全索引扫描 + `_readmodel_catch_up` 持锁串行挂在读路径 | **已证实（机制与当前实测）／推断（事故当时的逐请求耗时占比）** | 实测 `EXPLAIN`: `SCAN e USING INDEX event_aggregate_seq_uidx`；现在 715,151 events、0 unprojected 仍耗 **1712.1ms**；代码 `router.py:2672-2709` 持 `_readmodel_lock`，被 `status_snapshot`(2559-2583)/`readmodel_state`(2711-2722)/`_readmodel_messages`(2724-2735)/列表(3453-3466) 调用 |
| 内核当前代码 = 今晨读面根治批（01:48–02:25 写盘）且 bridge 加载的是旧构建 | **已证实** | kernel build `loaded_mtime_max=current_mtime_max=2026-12-15 02:25:07`、`stale=false`；bridge build `loaded_mtime_max=2026-12-14 22:09:08`、`current=2026-12-15 15:03:55`、`stale=true` |
| cherry 用 cherry 行 id 调 `/api/session/{id}/state` 产生 404 洪水并触发内核 miss→catch_up | **已证实（日志+代码）／推断（对单个 8s 超时的贡献度）** | `AgentSessionMessages.tsx:597-627`（readOnly 路径 `fn(sessionId)`）；bridge.log 13:15–14:05 每分钟 1–17 条 `GET /api/session/session_*/state 404`（13:23=17、13:25=17、13:26=15）；`router.py:2853-2877` miss 即 `readmodel_state→_readmodel_catch_up` |
| 13:47:55–13:58:33 内核 SSE 入口 48 预算耗尽、桥上游订阅 503 | **已证实** | bridge.log 31 条 `SSE 核订阅建立失败 ... HTTP 503 ... SSE 入口达容量预算（并发上限 48）`（13:47:55–13:58:33）；`_handle_sse→_sse_flow` 每个下游 `/api/event` 各调一次 `connect_event_stream()`（`u0_http_bridge.py:10484-10511,10678-10722`）；kernel `http_api.py:2329-2334` 48 预算 |
| 13:22–13:47 blackbox BRG 的具体显示值 | **不可判定** | ring 仅保留最近 10 帧×30s（勘察时最早 14:41–14:42），无 13:xx 帧；无 BRG 状态迁移持久化 |
| 「bridge 自身 worker/连接池耗尽/进程死了」解释“桥没了” | **已证实不成立（作为唯一解释）／未能解释全部显示** | 桥 24 worker（`workerBusy=0` @14:45，`queueDepthMax=1`，`connectionsBusy=3/128`）；B1 起 `/healthz` 豁免 worker 槽（`u0_http_bridge.py:7647-7660`）；但 blackbox N1 300ms 超时可在主进程事件循环抖动时误判 UNKNOWN（见 GAP-06） |
| 13:47:55–13:58:33 blackbox BRG 若 N1 正常应为 ACTIVE/IDLE 而非 FAILED；事件通道 `channelAlive` 会断 | **推断** | N1 只看桥 `/healthz` 200；FAILED 需 ECONNREFUSED/http_5xx（386 无 5xx 日志，全天仅 14:28:43 一条 /healthz 10053）；SSE 上游 503 期间 cherry `GlobalEventStream` 收不到事件，`channelAlive=false`，BRG 10s 无 kernel 事件转 IDLE |
| 14:01–14:10 用户输入到达过桥 | **已证实未到达** | `14:00:00–14:12:00` bridge.log POST 仅 14:10:34/35 两次 `/interrupt`；无 `/prompt`、无 `/question/.../reply`；GET 704 status + 253 state + 145 active + 36 message 全 200 |
| 14:01:33 question 后为何无回复（UI 回答 vs composer 输入、是否被禁/丢失） | **不可判定** | app.log 无 renderer 提交日志；14:02:15 UI 订到 Homura 子会话 `session_1797314445500_27et1bgx0`；主会话 question 卡是否可见/可提交需 UI 复现 |
| 14:10:34 会话终止来源 | **已证实为 cherry UI/IPC stop 路径，非 watchdog/f34e guard** | app.log 14:10:34 `P1 governance child interrupt IPC requested(actor=session_1797259784986_xsx3hd2l0, session=session_1797314445500_27et1bgx0)`；14:10:34/35 `F20 terminal frame ... human_aborted`、`f39 W2 global stop root human record produced`；bridge 14:10:34/35 两次 POST interrupt；kernel 14:10:34 `session.terminal cause=user_interrupt`；watchdog 日志明示 NOT fail-close kill，f34e guard 明示 terminate suppressed |
| f34e guard 对 `ses_26t64h2wm4fp43qjgdy6mngr` 自 13:44:10 每 5s suppress kill | **已证实（且符合设计）** | events 393 条 `transport_observe: transport_fluctuation_not_death`；silence 自 12:56:15 起累计超 2.7M ms 阈值 |

### 0.3 关键数字（可复算）

- 桥计数器（blackbox ring 14:41/14:45 帧）：`accepted=3134`、`workerCapacity=24`、`workerBusy=0`、`queueDepthMax=1`、`connectionsBusy=3/128`、`sseClientBusy=2/48`、`sseRejected=7`、`sseWriteFailures=162`、`sseWriteDrops=80`、`readCoalesceTtlMs=500`、`sessionStatusCapacity=4`、`sessionStatusRejected=9`、`sessionStatusTimeouts=19`、`loopLagP50=7.94ms / p95=14.95ms`。
- 事故窗日志精确对账：inbound `/api/session/status` 503 = 9（13:23×5、13:27×1、13:28×1、13:32×1、13:46×1）= `sessionStatusRejected`；`KernelTimeoutError(8.0s)` status 12 条（13:23×2、13:25×3、13:26×2、13:28×3、13:32×2）+ `/api/session/active` 504 7 条（13:23×2、13:25×1、13:26×1、13:28×1、13:32×2）= 19 = `sessionStatusTimeouts`。
- 13:20–14:00 bridge.log ERROR/WARN 分类：KernelTimeoutError(8s) 12、WinError 10053 共 55 条（13:23 6 / 13:25 5 / 13:26 18 / 13:27 5 / 13:28 6 / 13:30 1 / 13:32 2 / 13:33 3 / 13:42 1 / 13:46 5 / 13:54 0 etc；其中绝大部分是 `/state` 与 `/status` 响应写回时客户端已断开）。
- 13:47:55–13:58:33 `SSE 核订阅建立失败（HTTP 503 上限 48）` = 31 条。
- 内核 truth DB（勘察时）：`event` 715,151 行；12:53 启动以来新增 12,950 行；估算 13:22 时约 **705,359** 行；`rm_session` 335 行（busy 8 / idle 126 / terminal 201）；`rm_part` 72,485、`rm_message` 20,484。
- `iter_unprojected` 只读实测（当前 715,151 events、当前水位已齐、返回 0 行）：**1712.1ms**；`EXPLAIN QUERY PLAN` = `SCAN e USING INDEX event_aggregate_seq_uidx` + `SEARCH w USING INDEX sqlite_autoindex_rm_watermark_1`。
- 事故窗活跃会话（truth DB + blackbox stateTimeline）：`ses_iyd5u5yikvlkyvx27l47jgkf`（主会话，12:56:06 busy，14:01:33 question 后悬置，14:10:34 terminal）、`ses_26t64h2wm4fp43qjgdy6mngr`（12:55:58 busy；12:56:15 question 起一直未回答）、`ses_3nasme3zxb2b7zjt26jyobf3`/`ses_ugz5imq62y7gbbiqe2kg3jzw`（13:22:10 创建，13:29:09/11 spawn）、`ses_txhvbmko33scvcu7qo35eycf`（13:25:29 创建，busy/idle 多次至 14:00:40 terminal）、`ses_e3rh6ipduoue7375bacbahny`/`ses_gkogpg7cogk57lv6oq4d4kye`/`ses_nbyu7ekw24aiho2mju3b3ny6`（13:30–13:45 创建，13:47:58 spawn）；事件速率 13:22=585 条/分（38 条/秒峰值在 13:22:11）、13:23=221、13:24=219、13:25=251、13:26=272、13:28=145、13:32=400。

---

## 一、独立复核主线程初步观察（确认 / 修正 / 矛盾）

1. **桥 PID 28484 存活、12:53:22 起、无重启：确认**。补充：`bridge_stderr.log` 并非“无 traceback”——有 6126 次 handler Traceback（全部是客户端断连引发的 `ConnectionAbortedError` 8804 次 / `ConnectionResetError` 877 次），无致命崩溃/退出重启；`bridge.log` 有 13:22–13:33、13:46、13:54、14:15、14:28、14:47–14:53 多组错误。
2. **构建新鲜度（主线程未提，重要）**：内核运行代码 = 今晨读面根治批（`loaded_mtime_max=current_mtime_max=02:25:07`，`stale=false`）；桥运行代码加载于 **2026-12-14 22:09:08**，当前源码已被其他 agent 改到 14:06 / 14:45 / 15:03（`stale=true`）。因此本报告桥源码行号为**当前磁盘文件**，用于解释运行行为时以日志/计数器交叉印证为准。
3. **f34e guard PID 37344 自 13:29:06：部分确认**。13:29:07 起确为 37344；但事故窗内 guard 有三次实例：`24000`（→13:23:25 前）→ `12784`（13:23:25 起）→ `37344`（13:29:07 起），guardian events 见 `f34_guard_degraded/starting/running`。且勘察时（14:55–15:12）37344 已不在（PID 被 cmd.exe 复用），新 guard 2148/29808/43520 由 supervisor 多次拉起，说明 guard 侧也在受内核读面卡顿影响而重启，不是事故的致因。
4. **“13:22–13:33、13:44–13:47 两段异常”：确认并细化**。13:22–13:33 是 status/active 8s 超时 + 503 过载 + 10053 客户端断开；13:44–13:47 只有 13:46 的少量 10053/503，真正第二段大故障是 **13:47:55–13:58:33 的 SSE 上游 503 饱和**（31 条）+ 13:54:45 内核 status 503 扫描不完整。另外 13:47:54–13:47:58 有 66 条 inbound `/api/event` + 3 个 subagent-start（stateTimeline）。
5. **f34e guard 13:44:10 起 transport_observe：确认**，且其直接原因不是 13:44 新故障，而是 `ses_26t64...` 自 12:56:15 question 挂起后静默累计到 2.7M ms 阈值（45min）；guard 正确维持“suppress kill”。
6. **“14:01:33 question 后挂起、14:03:03 起每 90s watchdog、14:07:33/09:03/10:33 busy-max、14:10:34 interrupts”：确认**。补充：14:10:34 的 interrupt 同时命中了 Homura 子会话 `ses_ll5d...` 与根会话 `ses_iyd5u...`，来源是 cherry IPC stop 路径（含 `f39 W2 global stop root human record`），不是 kernel 自停。
7. **“blackbox 桥没了”：不能按字面归因为桥死了**。精确语义与局限见 §三。

---

## 二、带时刻的证据时间线

> 除非注明，时间均为 2026-12-15 本地时间。

| 时刻 | 事件 | 来源（可复算） |
|---|---|---|
| 00:33:57–01:12 | **同型错误在旧栈/旧会话也出现过**：status 8s 超时、10053、503 过载多轮 | bridge.log（说明读面问题不是 13:2x 独有） |
| 12:53:13/16/22/23/29 | start_dev 1892 / Electron 31868 / 桥 28484 / 内核 22388（23336）/ shard-1 40748 启动 | 进程 StartTime、bridge/kernel sidecar |
| 12:55:58 | `ses_26t64h2wm4fp43qjgdy6mngr` 创建并 busy（此后常驻 busy） | truth DB `rm_session`、blackbox stateTimeline |
| 12:56:06 | 主会话 `ses_iyd5u5yikvlkyvx27l47jgkf` busy | stateTimeline |
| 12:56:15 | `ses_26t64...` 发 `question.v2.asked`（`que_qqlwz...`）→ 悬置（从未回复，成为后续 session inventory/状态读取的常驻 busy 项） | truth DB event |
| 12:56:14–15 | 主会话 prompt（bridge 最后一次正常 POST prompt） | bridge.log POST 列表 |
| 13:02:10 | 主会话 `question.v2.asked`（`que_76o3...`），13:21:51 回复 | truth DB / app.log |
| 13:22:10 | 子会话 `ses_3nas...`、`ses_ugz5...` 创建（→13:29 出现 spawn） | truth DB |
| 13:22:11–14 | 事件突发 38/26/20/34 条/秒（`part.reasoning.delta` 为主） | truth DB appended_at_ms 分秒聚合 |
| 13:22:55.926 | 事故前最后一次内核 `/session/status` 200（桥侧 status/active 均 200） | bridge.log |
| 13:22:57–13:23:08 | **内核 `/session/status` 完成日志出现 13s 空窗**（13:22:55→13:23:08） | bridge.log kernel request 行 |
| 13:22:59–13:23:17 | `/api/session/session_1797.../state` 404 洪水（cherry 行 id 当核 id；13:23 共 17 条） | bridge.log；cherry `AgentSessionMessages.tsx:604` |
| 13:23:02 | 404+同毫秒 10053（客户端等 5s 超时后已断，桥写 404 失败） | bridge.log |
| 13:23:03.7–04.9 | 5 条 inbound `/api/session/status` **503**（桥专用 status 并发槽 4 满，快速拒绝；无对应内核请求） | bridge.log + ring counter `sessionStatusRejected=9` |
| 13:23:05.078 | 2 条 `/api/session/status` `KernelTimeoutError: 核 /session/status 读取有界超时（8.0s）`→504；2 条 `/api/session/active` 504；1 条 active 写 10053 | bridge.log |
| 13:23:08.810 | 内核 status 恢复 200，桥 status/active 恢复 200 | bridge.log |
| 13:23:21 | 又 1 条 status 10053（说明仍有 5s 客户端超时） | bridge.log |
| 13:23:22 | f34e `undecidable: session inventory: GET /session: timed out`（pid 24000） | f34e events |
| 13:23:25.036 | f34e guard 新实例 pid 12784 `started`（guardian `retry_reset`+`f34_guard_running`） | f34e events / guardian events |
| 13:25:10.048 | 3 条 status 8s 超时（504）+ active 504 | bridge.log |
| 13:25:12 / 13:25:17 | f34e 两次 `GET /session: timed out` | f34e events |
| 13:25:29 | `ses_txhvbmko33scvcu7qo35eycf` 创建（后续 13:29:11 spawn，busy/idle 至 14:00:40） | truth DB |
| 13:26:23–13:26:56 | 10053 共 18 条（/state 404、/status 等）；13:26:26 两条 status 8s 超时；status 503 ×1 | bridge.log |
| 13:26:35 | kernel_guardian `kernel_slow_unobservable: status_unobservable:TimeoutError`；`f34_guard_degraded`（heartbeat age 28092ms > 3×5000） | guardian events |
| 13:27:45 | guardian `f34_guard_degraded`（pid null / pid not alive；12784 消失） | guardian events |
| 13:28:25 | 3 条 status 8s 超时 + active 504；13:28:34 guardian `kernel_slow_unobservable` | bridge.log / guardian events |
| 13:29:07 | f34e guard 新实例 pid 37344 `started`（guardian 13:29:10 running） | f34e events / guardian events |
| 13:29:09–11 | 子会话 spawn 爆发（`ses_3nas`/`ses_iya5`/`ses_nry3`/`ses_uewh`/`ses_ugz5`/`ses_txhvbmko`）；桥 `/api/event` 突发：13:29 47 条、13:30 73 条；对应内核 `/event` 51/82 条，伴随 `SSE 写泵失败`、`SSE 客户端在核订阅就绪前已断开` | bridge.log + blackbox stateTimeline |
| 13:31:26 / 13:31:40 | f34e `GET /session: timed out` ×2 | f34e events |
| 13:32:16 | 2 条 status 8s 超时 + active 504；13:33:10 guardian slow | bridge.log / guardian events |
| 13:33:40 | guardian `retry_reset`（f34e guard 恢复心跳） | guardian events |
| 13:42:08 | f34e `GET /session: timed out`；13:42:34 guardian `kernel_slow_unobservable` | f34e events / guardian events |
| 13:44:10 | f34e 开始每 5s `transport_observe: transport_fluctuation_not_death` for `ses_26t64...`，`terminateInvoked=false`（抑制杀） | f34e events |
| 13:46:05–23 | 5 条 10053（status/state）+ status 503 ×1；13:46:09 /state 404+10053 | bridge.log |
| 13:46:59 | f34e `undecidable: session status: HTTP 503 on /session/status: session busy 扫描不完整` | f34e events |
| 13:47:54–13:47:58 | `/api/event` SSE 风暴（13:47 66 条 inbound，13:58 50 条）；3 个 subagent-start（`ses_e3rh`/`ses_gkog`/`ses_nbyu`） | bridge.log + stateTimeline |
| 13:47:55–13:58:33 | **31 条**桥 `SSE 核订阅建立失败 KernelConnectionError: 对 /event 返回错误状态 HTTP 503 {"code":"EUREKA_NOT_READY","message":"SSE 入口达容量预算...（并发上限 48）"}` | bridge.log |
| 13:54:33 | 主会话 `question.v2.asked`（`que_r6nz...`） | truth DB/app.log |
| 13:54:44 | 子会话 `ses_zcnoo...` spawn | stateTimeline |
| 13:54:45 | 桥转发 `GET /api/session/status` 收到内核 503「session busy 扫描不完整（存活分片扫描失败/超时/截断）」 | bridge.log |
| 13:57:37 | `que_r6nz...` replied（桥 POST question reply 200） | bridge.log/app.log |
| 14:00:40 | `ses_txhvbmko...` terminal completed | truth DB |
| 14:00:43 | Homura 子会话 `ses_ll5d...` 创建并执行（主会话 task 悬挂 `suspend_kind=task`） | truth DB |
| 14:01:19 | Homura terminal completed | truth DB |
| 14:01:33 | 主会话 `question.v2.asked`（`que_qc53v5rbwj4rgk2kotgtt6bf`，F-1 attention 开关）；`session.status ... status=busy, suspend_kind=question` | truth DB / app.log |
| 14:01:33–14:10:34 | **无任何 question reply / prompt POST 到达桥**；bridge 只有 GET（704 status 200、253 state 200、145 active 200、36 message 200 等） | bridge.log 全量 POST 过滤 |
| 14:02:15 | cherry UI `[DBG-U6] ipc subscribe sessionId=session_1797314445500_27et1bgx0`（Homura 子会话行） | app.log |
| 14:03:03 / 14:04:33 / 14:06:03 / 14:07:33 / 14:09:03 / 14:10:33 | `Eureka turn watchdog fired (no events in idle window)` 每 90s；14:07:33 起 `kernel slow/unobservable -> unknown (waiting, NOT fail-close kill) reason=busy-max`（unknownEscalations 1/2/3） | app.log |
| 14:10:34 | cherry `P1 governance child interrupt IPC requested`（actor=主会话行 `session_1797259784986_xsx3hd2l0`，target=`session_1797314445500_27et1bgx0`）；`P2 stopGovernanceChild`；Homura terminal failed human_aborted | app.log |
| 14:10:34–35 | bridge `POST /api/session/ses_ll5d.../interrupt 200`、`POST /api/session/ses_iyd5u.../interrupt 200`；kernel 主会话 `session.terminal cause=user_interrupt`；`f39 W2 global stop root human record produced`；14:10:37 Homura coordinator failed | bridge.log / truth DB / app.log |
| 14:14:13 | 新子会话 `ses_pjctw...` 创建 + prompt（另一轮活动的起点，非本次故障） | truth DB/bridge.log |
| 14:28:43.604 | 全天唯一一条 `/healthz` 处理异常：`ConnectionAbortedError [WinError 10053]`（黑盒 N1 300ms 探针客户端已断开） | bridge.log |
| 14:41–14:45 | blackbox_ring 最老帧（14:41/14:42）可用于复核当前 counters/processBus；无 13:xx 帧 | ring 文件 |
| 14:45:35 | 勘察首次进程核验：1892/31868/28484/22388/37344 均在 | 本勘察 |
| 14:47–14:53 | 再次出现 status 8s 超时 + 10053 + SSE 500（说明读面与 SSE 饱和问题在勘察时仍在复现；14:48 后还有外部测试/SSE 风暴 140+ 条 500） | bridge.log |
| 14:55–15:12 | f34e guard 37344 已退出，PID 被 cmd.exe 复用；新 guard 2148/29808/43520 被拉起 | 进程查询 |

---

## 三、Q1「blackbox 桥没了」的真实语义（BRG 判定条件 + 现场判断）

### 3.1 BRG 判定链（已核源码）

1. **被探对象与 URL/超时**（`modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts:76`）：
   - 探针 `N1`：`kind=http`，`endpointTemplate='GET {bridgeBase}/healthz'`，**`timeoutMs=300`**，`T_idle_ms=10000`，`verdictRules=[tcp_refused, tcp_timeout, http_5xx, probe_self_failure]`，`cadenceTier=2`。
   - `{bridgeBase}` 来源 `runtime.bridgeActualBase`：读桥 sidecar `bridge_instance.json` 的 `bridgeHost/bridgePort`，经 `portSpectrum.resolveBridgeActualBase()`（`cherry-studio-v1.9/src/main/services/blackbox/bridgeRuntimeParams.ts:26,43-56`；`blackbox/index.ts:160-166`）；sidecar 缺席/未就绪 → `null` → 探针 `not_instrumented` → **UNKNOWN**（不回落静态口）。
2. **执行体判定**（`cherry-studio-v1.9/src/main/services/blackbox/executors.ts:35-78`）：
   - `fetch(url,{signal:AbortSignal.timeout(300)})`。
   - 响应 `status>=500` → `http_5xx`；其他非 2xx → `field_missing`；200 且 JSON 对象 → `ok`。
   - `TimeoutError/AbortError` → `tcp_timeout`；`cause.code==='ECONNREFUSED'` → `tcp_refused`；其余网络码（ECONNRESET 等）→ `tcp_timeout`；其他异常 → `probe_self_failure`。
   - 另有 orchestrator 层 timeout race `entry.timeoutMs+50ms`（`modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:653-684`）。
3. **判词映射**（`probesRegistry.ts:31-38` + `collector/verdict.ts:57-79`）：
   - `tcp_refused` / `http_5xx` → **FAILED**；
   - `tcp_timeout` / `probe_self_failure` / `field_missing` / `not_instrumented`（未在 verdictRules 声明者落 UNKNOWN）→ **UNKNOWN**；
   - N1 `ok` 且有 `T_idle_ms=10000`：BRG 活动时间 `activityAt` 由 `appendKernelEvent` 每次内核事件 `noteActivity('BRG', atMs)`（`orchestrator.ts:989-993`）→ 10s 内有事件 = **ACTIVE**，否则 **IDLE**。
4. **processBus/链帧映射**（`orchestrator.ts:1548-1570` `buildProcessBus`；`1270-1288` `buildChainFrame`）：BRG 行 state 直接取 N1 结果；无结果/ABSENT 落 UNKNOWN。链层采样恒 500ms（`runtime.ts:54-66`），面板层仅面板展开时 500ms（`runtime.ts:74-104`）。
5. **界面措辞**（`verdictCopy.ts:55-78,126-186`）：FAILED 显示 `…不在`（点名「桥 BRG」），UNKNOWN 显示 `…不明（问不到）`，ACTIVE/IDLE 为在位读数；无「失效」成因词。故人类口述「桥没了」更接近 **「桥 BRG 不在」或「桥 BRG 不明（问不到）」** 之一。

### 3.2 结合现场：13:22–13:47 黑盒会显示什么

- **可确证**：桥进程/端口/健康处理函数在事故窗内没有死亡证据——PID 28484 持续、sidecar 未变、`/healthz` 无 5xx、无「桥进程退出/重启」日志；因此 **N1 不会因 `ECONNREFUSED` 或 `http_5xx` 判 FAILED**（全天唯一 `/healthz` 异常是 14:28:43 的客户端断连 10053，不是 5xx）。
- **时间线推论**：
  - 13:22–13:47 绝大多数时刻 N1 若在 300ms 内收到 200，且内核有事件（13:22–13:47 持续 streaming）→ **ACTIVE**；无事件窗口超过 10s → **IDLE**。
  - 若 N1 的 300ms 超时被 **Electron 主进程事件循环忙**（rendererProbe 当前实测 `elDelayP50=97ms / elP99=503ms / longTaskMax=503ms`）或桥侧 `/healthz` 组装耗时抖一下耗尽，客户端先断开 → 桥写回触发 `ConnectionAbortedError 10053`（14:28:43 实测形态）→ N1 `tcp_timeout` → **UNKNOWN（问不到）**。13:23/25/26/28/32 读面锁队列期间主进程同时处理大量 history/child-list/restore 任务，出现这种偶发 300ms 超时是合理的；**这会把“桥活着”显示成“桥不明/问不到”**。
  - 13:47:55–13:58:33 内核 SSE 返回 503 时：桥 `/healthz` 仍 200，但 cherry `GlobalEventStream` 订阅失败/重连（`bridge.log` 31 条 SSE 上游失败）→ 黑盒事件通道 `eventTail.channelAlive=false`（源自 `globalEventStream.isConnected`，`blackbox/index.ts:168`）、事件流静止；BRG 因 10s 无 kernel 事件转 **IDLE**，但黑盒 **BRG 不消费 `kernelChannel` 字段**，无法区分“桥活着但核通道/事件流坏”和“桥死了”。
- **不可判定**：13:22–13:47 每一帧的 BRG 具体值已不可恢复——`blackbox_ring` 只保留最近 10 帧（30s/帧），勘察时最早帧为 14:41–14:42；`stateTimeline` 只记 kernel/coordinator/lifecycle，不记 BRG；也无 BRG 迁移历史落盘。
- **结论**：**“桥没了”不能解释为桥真死（无进程/端口/17 健康 5xx 证据）；可能是 (a) N1 300ms 超时造成的 UNKNOWN（问不到），(b) 事件流断窗/通道断被读成桥没了，或 (c) 面板/链面观测假象。** 这是黑盒可观测性与 N1 超时预算的缺口（GAP-06），不是桥进程故障。

---

## 四、Q2 13:22–13:33 / 13:44–13:47 到底发生什么：桥为什么答不上/答得慢

### 4.1 不是桥进程/桥 worker 池耗尽

- 进程与启动：PID 28484 自 12:53:22 存活；`bridge_instance.json.ready=true,pid=28484,port=8770`；app.log 仅 1 条 12:53:23「桥 sidecar 就绪（pid 匹配 owned 且存活）」；无退出/重启。
- 运行期计数器（14:41/14:45 ring）：`workerCapacity=24, workerBusy=0, queueDepthMax=1, connectionsBusy=3/128, executorWaitP95=0.01ms`；`/healthz` 自 B1（2026-12-04）起豁免 worker 槽（当前源码 `u0_http_bridge.py:7647-7660`，但运行桥为 12-14 22:09 构建，运行期日志/计数器证明 healthz 未出现 5xx/阻塞风暴）。
- 结论：**没有证据表明桥 24 worker 或 128 连接池被耗尽**；桥的主进程、连接接纳、SSE 客户端槽在事故窗内不是全局死锁点。
- **桥侧真实可证瓶颈 = status/active 专用并发槽（4）+ 8s 超时**（`u0_capacity_params.py:178-186`；`u0_http_bridge.py:7896-7929`）：
  - 4 个槽被内核慢读占满后，后续请求不走内核，快速 `503 BRIDGE_SESSION_STATUS_OVERLOADED`（13:23:03.708/.712、13:23:03.980、13:23:04.032/.896 共 5 条；全天同类 9 条 = ring `sessionStatusRejected=9`）。
  - 等待 8s 的 leader 超时 → `KernelTimeoutError: 核 /session/status 读取有界超时（8.0s）`→504（status 12 条 + active 7 条 = ring `sessionStatusTimeouts=19` 精确吻合）。
  - 缓存合流 TTL=500ms（`u0_capacity_params.py:158`），对慢核 queue 只能放大 leader 等待/跟随者排队，无法掩盖。
- **`ConnectionAbortedError [WinError 10053]` 的归属**：日志写法是 `_dispatch` 捕获 handler 异常（当前源码 `u0_http_bridge.py:7829-7836`）；若内核请求超时/断开，适配器会包装为 `KernelTimeoutError`/`KernelConnectionError("核不可达...")`（`u0_kernel_adapter.py:1609-1625`）。10053 大量出现在 `/api/session/session_*/state`（内核同毫秒已返回 404，桥写响应时客户端已断开）与 `/api/session/status`（客户端 5s 超时早于桥 8s 超时）——**是下游客户端（Electron 主进程/渲染哨兵/f34e guard 等，超时 5s/5s/3-6s）先放弃连接，桥写回失败**，不是桥向内核发起的 socket abort，也不是桥崩溃信号。全天 bridge_stderr 中 ConnectionAborted/Reset 均为 socket handler 客户端断连 traceback。
- **但桥侧确有 SSE/事件流容量故障**（见 4.2），且桥是「下游每条约 SSE 开一条内核 SSE」的放大器。

### 4.2 内核慢是主因：日志/跨源时间线（可复算）

1. **13:22–13:33 段（status/active 超时群）**
   - 桥日志 13:22:55.925 kernel `/session/status` 200 后，下一次 kernel `/session/status` 完成日志在 **13:23:08.810**，**中间 13 秒无成功 status 返回**；而 inbound status 请求在此期间不断到达：13:23:03.708/03.712/03.980/04.032/04.896 五个 503（槽满），13:23:05.078 两个 504（8s 超时，反推启动 ≈13:22:57.078）。
   - 同类重演：13:25:10（3×8s status 超时 + active 504）、13:26:26（2×8s）、13:28:25（3×8s，13:28:34 guardian slow）、13:32:16（2×8s，13:33:10 guardian slow）。
   - 同时 kernel_guardian 记到 `kernel_slow_unobservable: status_unobservable:TimeoutError`（13:26:35 / 13:28:34 / 13:33:10 / 13:42:34），f34e guard 记到 `GET /session: timed out`（13:23:22 / 13:25:12 / 13:25:17 / 13:31:26 / 13:31:40 / 13:42:08），13:46:59 / 13:54:45 出现内核 `/session/status` 503「session busy 扫描不完整」——**多源独立证据（桥、guardian、f34e guard、内核自身 503）一致指向内核 HTTP 读面间歇不可用/超时**。
   - 13:22–13:33 事件速率高（13:22 585/min、13:23 221、13:24 219、13:25 251、13:26 272、13:28 145、13:32 400），且窗口内有 4+ 活跃会话（`ses_iyd5u`、`ses_26t64` 常驻 busy + 子会话）。
   - **13:23:03 五个 503 是桥槽满快速失败**，不是内核返回；**13:23:05 的 504/KernelTimeoutError 是桥 8s 界到期**；**10053 是客户端 5s 提前断开**——三层时间尺度（桥 8s、客户端 5s、内核实耗）错位导致错误形态叠加。

2. **13:44–13:47 / 13:47–13:58 段（SSE 饱和 + 读面 503）**
   - 13:44:10 起 f34e 仅对 `ses_26t64` 做 `transport_observe`（每 5s，抑制杀），这条日志本身是“安全兜底生效”，不是故障源头。
   - 13:46:05/09/20/23 又一轮 10053（status/state）+ status 503 ×1；13:46:09 `/state` 404 伴随 10053（cherry 行 id 洪水）。
   - **13:47:54–58** 出现 `/api/event` 下游连接突发（13:47 66 条 inbound；13:58 50 条；13:29/30 为 47/73 条；14:20/21/23 为 74/71/35 条；14:47 90 条）；每条下游 SSE 触发桥 `_sse_flow → connect_event_stream()`（每下游一条内核 `/event`）。内核 SSE 入口预算 48 被占满（`http_api.py:804-821,2329-2334`）→ 桥上游订阅 **31 次 503（13:47:55–13:58:33）**，`GlobalEventStream` 断连重连、事件流窗中断、blackbox `channelAlive=false`/事件静止。
   - **13:54:45** 桥把内核 `GET /session/status` 的 503「session busy 扫描不完整（存活分片扫描失败/超时/截断）」透传；同时 13:54:44 新子会话 `ses_zcnoo` 事件 / 13:54:33 question；说明 status 快速路径的分片扫描在并发活动下已会超时（`active_session_ids` 总 deadline 3s、单分片 HTTP 2s，`router.py:2428-2498`）。
   - 后续 14:47–14:53 同一桥/内核再次出现 status 超时与 SSE 500（说明问题在勘察时仍可复现；期间另有其他 agent 的 e35-errsem-invalid 红队流量与 SSE 连接风暴属背景噪声）。

### 4.3 数字对照摘要（可复算）

| 量 | 值 | 来源 |
|---|---|---|
| inbound `/api/session/status` 503（13:20–14:00） | 9 = 5+1+1+1+1 | bridge.log 访问行 |
| ring `sessionStatusRejected` | 9 | ring `detail.bridgeCounters` |
| status `KernelTimeoutError(8.0s)`（13:20–14:00） | 12 = 2+3+2+3+2 | bridge.log ERROR |
| `/api/session/active` 504（13:20–14:00） | 7 = 2+1+1+1+2 | bridge.log 访问行 |
| ring `sessionStatusTimeouts` | 19 = 12+7 | ring counters |
| 10053（13:20–14:00） | 55 条，集中在 13:26（18）、13:23/25/28（各 5–6）、13:46（5） | bridge.log ERROR |
| SSE 上游 503（13:47:55–13:58:33） | 31 条 | bridge.log ERROR |
| `/api/event` inbound 突发（13:47/13:58/14:20） | 66 / 50 / 74 条/分（对应 kernel `/event` 69/57/78 条） | bridge.log |
| status 内核完成空窗（13:22:55→13:23:08） | 约 13s 无成功完成 | bridge.log kernel request 行 |
| 404 `/api/session/session_*/state`（13:15–14:05） | 1–17/min 常态；13:23=17、13:25=17、13:26=15、13:46=13 | bridge.log |

---

## 五、Q3 内核为什么慢：根因链与今天凌晨读面改动的关系

### 5.1 主根因（强证据）：增量投影 `iter_unprojected` 全索引扫描 + catch_up 锁串行占满读路径

1. **SQL 退化为全表索引扫描（已证实，当前可复算）**
   - `modules/模块i_EurekaProkaryon/readmodel/projector.py:391-419` `iter_unprojected`：
     `SELECT e.* FROM event e LEFT JOIN rm_watermark w ON e.aggregate_id = w.aggregate_id WHERE e.seq > COALESCE(w.projected_seq, -1) ORDER BY e.aggregate_id ASC, e.seq ASC LIMIT ?`
   - `EXPLAIN QUERY PLAN`（只读）：`SCAN e USING INDEX event_aggregate_seq_uidx` + `SEARCH w USING INDEX sqlite_autoindex_rm_watermark_1`。`e.seq > COALESCE(w.projected_seq,-1)` 依赖 per-aggregate 水位，索引 `(aggregate_id, seq)` 无法跳过任何 aggregate 前缀；即使 **0 条未投影** 也要扫完整索引。
   - 只读实测：当前 `event` **715,151 行**、水位已齐、查询返回 0 行，耗时 **1712.1ms**（按 13:22 估算约 705,359 行，量级相同）。
2. **catch_up 挂在所有读路径且持锁串行（已证实源码；历史耗时占比=推断）**
   - `router.py:2672-2709` `_readmodel_catch_up` 在 `with self._readmodel_lock:` 内调 `projector.catch_up()`；调用者：
     - `router.py:2559-2583` `status_snapshot()`：在 `_status_snapshot_lock` 内按 0.5s 节流或 `sig`（`MAX(rowid)`）变化触发 catch_up；流式事件每秒都在追加 → `sig` 持续前进 → **每次 `GET /session/status` 都重新跑 1.7s 全扫描**，且 `_status_snapshot_lock` 把并发 status 请求串行化。
     - `router.py:2711-2722` `readmodel_state()`（`_meta_for_read` miss 路径，见 2853-2877）；
     - `router.py:2724-2735` `_readmodel_messages()`（`/api/session/{id}/message` 历史读）；
     - `router.py:3453-3466` `_readmodel_list_sessions()`（`/session` 列表读）；
   - 所有调用者排队等 `_readmodel_lock`（无超时）；每 50ms 节流（`router.py:559-560`）在流式期间形同虚设（每次等锁 >50ms）。**13:34–13:45 期间内核进出 `/session/status` 约 31/min≈1.9s 一次，与 1.7s 全扫描 + 排队高度吻合**；并发 4 条时 4×1.7s ≈6.8s + 其他读请求即可越过桥 8s 墙 → 13:23/25/26/28/32 的超时群。
   - `status_snapshot` 内层 `_all_status_rows_cached`（`http_api.py:485-524`）single-flight 跟随者最多等 Event 5s，超时后回落 `_all_status_rows` 再等 `_status_snapshot_lock`，进一步放大尾延迟。
3. **与今晨「读面根治批」的关系（已证实加载关系，因果归属=强推断）**
   - 内核加载构建指纹：`loaded_mtime_max_ms=current_mtime_max_ms=1797272707573 = 2026-12-15 02:25:07`，`stale=false`；相关文件写盘时间：`http_api.py 01:58:44`、`execution.py 02:18:25`、`projector.py 02:18:28`、`event/store.py 02:18:18`、`event/gateway.py 02:18:19`、`aep/pool.py 02:20:20`、`router.py 02:25:07`、`f34_hang_guard.py 02:25:17`。即当前运行内核就是该批改动（D1 增量投影 / W7 行快照 TTL + single-flight / mark_dead 去抖 / 分片探活等），而 `projector.py` 的 D1 `iter_unprojected` 正是全扫描缺陷所在。
   - 同时今晨 00:33–01:12（旧栈）也出现过同型 status 超时群，说明缺陷类型在改动前后都存在/可复现；但当前运行版本中 `iter_unprojected` 形态与 715k 事件规模叠加使代价固定在 ~1.7s/次，且 stream 活跃时每请求必触发。

### 5.2 放大器（已证实源码/日志，贡献度推断）

- **cherry 行 id 当内核 id 调 `/state`**：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:596-627` 在 `readOnly` 子会话视图 `fn(sessionId)` 直接传 cherry 行 id；桥转发内核 `GET /session/session_<epoch>_<rand>/state` → 404（bridge.log 13:15–14:05 持续 1–17/min；13:23/25/26/46 峰值）。内核 `router.state()` → `_meta_for_read()` miss（`router.py:2853-2877`）→ `discover_shard_sessions()` + `readmodel_state()` → **`_readmodel_catch_up()`（再跑 1.7s 全扫描）**；一次 17 个 404 请求的突发可把 catch_up 锁队列拉到 >8s（13:23:01–02 的 404 与 13:23:05 超时紧邻；13:25:01–07 与 13:25:10 同型；13:26:23–29 与 13:26:26 同型）。
  - 注：`AgentChat.tsx:419-465`（W2，2026-12-15）已经给 `probeCanonicalTerminalIngest` 加了 kernelSessionId 解析守卫，但 `AgentSessionMessages` 的只读状态拉取漏改。
- **`/session/status` 的 per-busy 状态确认与分片扫描**（`http_api.py:527-582`）：快路径先 `active_session_ids()` 逐分片 HTTP `GET /session?state=busy&limit=...`（`router.py:2458-2498`，单分片 timeout=2s、总 deadline=3s；不完整直接 503，见 13:54:45），再对每个 busy 候选 `service.state(sid)`（`http_api.py:544-551`）；`router.state()` 再对每个 busy 会话发分片 HTTP `GET /session/{id}/state`（`router.py:2412-2413`，timeout=5s）。事故窗中 `ses_iyd5u`（question 悬置）与 `ses_26t64`（12:56 起 question 悬置）**常驻 busy**，外加 `ses_txhvbmko` 等活跃会话，使每次 status 至少做 N 次分片往返。
- **分片 `list_sessions` 顺带 reclaim**：`execution.py:7391-7394` `list_sessions(cursor=None)` 每次触发 `reclaim_expired_leases(max_sessions=256)`（6654-6700）；对 busy 会话 `_reclaim_eligible` 调 `controller.lease(sid)`（`controller.py:168-173`）→ `GatewayEventPort.get_lease` 走 HTTP `GET /internal/lease/get`（`event_port.py:486-489`）。`active_session_ids` 的每分片 `/session?state=busy` 因此把「读状态」变成「状态扫描 + 逐 busy 网关 lease HTTP」嵌套，进一步逼近 2s 超时/3s deadline（13:54:45 503 的直接候选）。
- **会话扇出的角色**：事故窗确有扇出（13:29:09–11 6 个 subagent-start；13:47:58 3 个；`ses_txhvbmko` 13:25–14:00 持续活动；13:22 事件峰值 38/s）。扇出本身不是缺陷，它通过三点放大：事件追加更密 → `sig` 恒变 → catch_up 永不短路；活跃 busy 会话数增加 → status 逐会话分片 HTTP 增加；恢复/多子会话视图挂载 → cherry 404 `/state` 突发。**结论：扇出是触发/放大条件，主缺陷在读面实现与缓存锁设计。**

---

## 六、Q4 14:01–14:10「输入没反应」是否有桥侧原因

**结论：该时段没有桥侧卡住/超时证据；用户输入请求根本没有到桥。**

1. **bridge.log 全量 POST 过滤（12:53–14:20）**：14:00:00–14:12:00 之间唯一 POST 是 14:10:34 `POST /api/session/ses_ll5d.../interrupt 200` 与 14:10:35 `POST /api/session/ses_iyd5u.../interrupt 200`。**没有任何 `POST .../prompt` 或 `POST .../question/.../reply`**；最近一次 question reply 是 13:57:37（`que_r6nz...`）。窗口内 GET 全 200（704 条 status、253 条 `ses_iyd5u.../state`、145 active、36 message、16 compaction、若干 governance child status），无 5xx/超时/10053 记录。
2. **内核事件**：14:01:33 `ses_iyd5u...` `question.v2.asked`（`que_qc53v5rbwj4rgk2kotgtt6bf`）后无 `question.v2.replied`、无 `session.status` 变化，直到 14:10:34 `session.terminal cause=user_interrupt`；即内核处于 `suspend_kind=question` 等待回答。blackbox eventTail 同样显示 14:01:33 后事件静止，14:10:34 才 idle。
3. **UI 侧线索**：14:02:15 app.log `[DBG-U6] ipc subscribe sessionId=session_1797314445500_27et1bgx0`（该行是 14:00:43 创建的 Homura 子会话行，映射 `ses_ll5d...`），说明主窗口当时订阅/停留在子会话视图，而非主会话 `session_1797259784986_xsx3hd2l0`（映射 `ses_iyd5u...`，question 所在）。14:04:54 出现 IDE panel 缺 key 日志，14:06:52/14:09:40 agent sessions 列表刷新，14:10:34 对 Homura 子会话与主会话发 interrupt。**人类输入可能是：在与 question 不匹配的会话输入/发送，或 question 卡未在主视图及时可见/可提交，或 composer 因 suspended 被禁而未发请求；renderer 无提交日志，无法判定。**
4. **watchdog 不是终止源**：14:03:03 起每 90s 只打 warn；14:07:33+ `busy-max` 也转入 `waitThroughUnknown (NOT fail-close kill)`；f34e guard 同样 `terminate suppressed`。终端 `cause=user_interrupt` 与 cherry IPC stop 路径同时刻（`P1 governance child interrupt IPC requested`、`f39 W2 global stop root human record produced`、`F20 terminal frame ... human_aborted`），属 UI/IPC 主动停止；是否人类点击或 UI 自动行为需人确认。
5. **对“一直等待也没复活”**：question 是**有意挂起**等人类回答；f34e guard 由于 `ses_26t64...` 的 47min 静默触发 root strict 告警与 transport_observe suppress，不是不复活；主会话自身 14:01–14:10 也没有收到任何外部唤醒/回答请求。

---

## 七、修复缺口清单（GAP）

> 文件行号：内核文件 = 当前运行构建（02:25 指纹一致）；桥文件 = 当前磁盘源码（运行桥为 12-14 22:09 构建，行号可能漂移，行为已由日志/计数器交叉验证）。

### GAP-01（P0，内核读面根因）增量投影 `iter_unprojected` 全索引扫描 + catch_up 阻塞所有读请求
- **证据**：
  - `modules/模块i_EurekaProkaryon/readmodel/projector.py:391-419`（LEFT JOIN 无可用范围条件，`EXPLAIN` = `SCAN e USING INDEX event_aggregate_seq_uidx`）；实测 715,151 events / 0 行仍 **1712.1ms**（`EXPLAIN QUERY PLAN` + time）。
  - `modules/模块i_EurekaProkaryon/session/router.py:2672-2709`（`_readmodel_lock` 内 catch_up）、`2559-2583`（`status_snapshot` 持 `_status_snapshot_lock` 调 catch_up）、`2711-2722`、`2724-2735`、`3453-3466`；`http_api.py:527-582`（status fast path 调 status_snapshot）、`485-524`（跟随者 5s wait + 回落）。
  - 日志：13:22:55→13:23:08 内核 status 空窗 13s；多轮 8s 超时/503；13:54:45 内核 status 503。
- **最小修法建议**：
  1. 给投影加**全局追加游标**（truth `event` append-only 且 rowid 单调）：`rm_projection_cursor(last_rowid)` + `SELECT ... FROM event WHERE rowid > ? ORDER BY rowid LIMIT ?`，保持 per-aggregate out-of-order 检查；或至少把 `iter_unprojected` 改为基于全局 rowid 范围的增量扫描（可在只读副本先验证 715k 事件 <10ms）。
  2. 读请求路径不跑投影：`status_snapshot`/`readmodel_state`/`messages` 只读现有 rm 表（可为空/旧则返回陈旧标记），把 `catch_up` 移到后台线程单飞周期执行（并在失败时降级旧路径），或把 catch_up 放到事件追加成功后增量触发。
  3. `status_snapshot` 不与投影锁嵌套：先快照读、后台补投影，避免 `_status_snapshot_lock` 被 1.7s 投影占住。
- **风险**：投影新鲜度语义变化（状态可能滞后 ≤ 投影周期，需要响应中保留既有 `uncertain`/三值语义）；SQLite 写锁与事件追加竞争需压测（L1/L2 验证）；若采用 rowid 游标需回归乱序投递/重放测试（`test_ld1_incremental.py` 等）。

### GAP-02（P1，内核状态读放大）`/session/status` 逐 busy 分片 HTTP + 分片 list 顺带 reclaim + active 扫描不完整 503
- **证据**：
  - `modules/模块i_EurekaProkaryon/session/http_api.py:527-582`（per-busy `service.state` 串行；候选含常驻 question-busy 的 `ses_iyd5u`/`ses_26t64`）；`router.py:2386-2426`（state 每次 `_http(shard, GET /session/{id}/state, timeout=5.0)`）、`2428-2498`（active_session_ids 每分片 HTTP timeout=2.0、总 deadline=3.0，不完整发 503）、`1209-1248`（`_http` 失败又 `_probe_pool_health` 2s）。
  - `execution.py:7391-7394`（shard `list_sessions(cursor=None)` 触发 `reclaim_expired_leases(256)`）、`6654-6700`、`_reclaim_eligible` 调 `controller.lease` → `aep/controller.py:168-173` → `session/event_port.py:486-489`（HTTP `/internal/lease/get`）。
  - 日志：13:54:45 内核 503「session busy 扫描不完整」；13:23/25/26/28/32 8s 超时；f34e/guardian `GET /session`/status 超时。
- **最小修法建议**：
  1. `GET /session?state=busy`（active_session_ids 专用）**跳过 reclaim sweep**（加 query 参数 `reclaim=0` 或仅 cursor 非 null 时扫描），把 reclaim 移到后台周期/专门端点。
  2. status 的 busy 确认优先读 router 内存/`rm_session` 状态，或对 busy 会话做**批量/并发有界查询**（当前串行 N×5s）；对 question/task 挂起态也参与 status 时缓存/降频。
  3. `active_session_ids` 结果加短 TTL 缓存（例如 200–500ms，失败不缓存）并对分片探活/超时给出显式 degraded 状态而不是让上层等满 8s。
- **风险**：reclaim 延迟需由后台节拍兜底（防止 lease 过期会话滞留）；状态缓存需保持“busy 不漏报”契约，建议只缓存完整成功结果并保留 fail-closed 503。

### GAP-03（P1，cherry UI 404 洪水放大内核锁）readOnly 子会话视图用 cherry 行 id 调 `/api/session/{id}/state`
- **证据**：
  - `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:596-627`：`useEffect` 在 `readOnly` 时 `fn(sessionId)`（`sessionId` 是 cherry 行 id `session_<epoch>_<rand>`）；对比 `AgentChat.tsx:419-465` 已加解析守卫。
  - `bridge.log`：13:15–14:05 持续出现 `GET /api/session/session_*/state 404`，13:23=17、13:25=17、13:26=15、13:46=13 次/分；内核 `router.py:2853-2877` `_meta_for_read` miss → `discover_shard_sessions()` + `readmodel_state()` → `_readmodel_catch_up()`（GAP-01 的 1.7s 扫描）。
  - 时间相关性：13:22:59–13:23:02 404 突发紧邻 13:23:05 status 8s 超时；13:25:01–07、13:26:23–29、13:28:20–40、13:46:01–23 同型。
- **最小修法建议**：`AgentSessionMessages` 只读视图先经 `getKernelRunningState(sessionId)` 解析核 id（非 `ses_*` 则直接跳过 `/state`），或在 IPC `AgentSessionStream_GetKernelSessionState` 入口统一做 cherry→kernel 映射失败即 fail-closed 拒绝（同时 `AgentChat.tsx` 已有同型逻辑可复用）；对未知 id 的前端请求不要轮询重试。
- **风险**：低；需回归子会话只读视图的 model/运行态归因（失败保持原行为）。

### GAP-04（P1，桥超时/并发与客户端超时错位）status/active 8s 界 + 4 槽 vs 客户端 5s + 桥日志对 503 无响应体/原因
- **证据**：
  - `modules/模块0_核适配层/u0_capacity_params.py:178-186`（`BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=4`、`BRIDGE_SESSION_STATUS_TIMEOUT_S=8.0`）；`u0_http_bridge.py:7883-7929`（槽满 `_send_status_overloaded` 503；`_await_status_read` 8s → KernelTimeoutError 504）；`u0_http_bridge.py:388-401`。
  - 客户端：`cherry .../EurekaAgentService.ts:6774-6776` `KERNEL_SESSION_VIEW_TIMEOUT_MS=5000`；`turnConvergenceSentinel.ts:94-102` `PROBE_TIMEOUT_MS=5000`；f34e guard HTTP 3s/6s；导致 10053 写入失败日志（13:23–13:33 共 55 条）。
  - 13:23:03/04 五条 503（桥槽满）与 13:23:05 两条 504（8s 界）在 2 秒内叠加；ring `sessionStatusRejected=9`、`sessionStatusTimeouts=19` 精确对应。
- **最小修法建议**：统一时间预算——桥 status/active 有界等待应小于客户端超时（例如桥 ≤4s，或客户端 ≥10s 且桥先返回 504 结构化错误；由 contract 单点管理）；槽满 503 与 8s 超时 504 记录**原因/计数日志**（当前访问日志无 body 与 overload 计数变动日志，排障只能靠 healthz counters 事后对账）；对 `/session/status` 与 `/session/active` 共享的统一读取路径暴露可观测延迟直方图。
- **风险**：缩短桥超时可能让更少请求成功（需要配合 GAP-01/02 降耗时）；改客户端超时会影响 turn sentinel/stop 行为，需按契约/测试回归。

### GAP-05（P1，SSE 容量与扇出）桥每个下游 `/api/event` 各开一条内核 SSE；内核 48 预算被突发打满
- **证据**：
  - `u0_http_bridge.py:10484-10511`（`_handle_sse` → `_sse_flow`）；`10678-10795`（`connect_event_stream()` 在 `_sse_flow` 内每次下游调用，line 10722；`_handoff_worker_quota` 只归还 worker 不减少上游数）；`bridge.log` 13:47:55–13:58:33 31 条 `SSE 核订阅建立失败 ... HTTP 503 ... SSE 入口达容量预算（并发上限 48）`；`kernel http_api.py:804-821,2329-2334`（`_sse_entry_budget`=48，`try_sse_active_enter` 占槽）。
  - inbound `/api/event` 突发：13:29 47、13:30 73、13:47 66、13:55 75、13:58 50、14:20 74、14:21 71、14:47 90 条/分；`SSE 写泵失败`/`SSE 客户端在核订阅就绪前已断开` 大量出现。
  - bridge counters：`sseRejected=7`、`sseWriteFailures=162`、`sseWriteDrops=80`；`sseClientCapacity=48`。
- **最小修法建议**：
  1. 桥内对全局 `/api/event` 做单上游复用（已有 `_NativeTerminalPump` 单例泵先例；当前 `_sse_flow` 直接每下游建连，与源码注释“一条上游 N 下游共享”不一致，需确认是否只有 native 通道解耦）；同时保留 per-session replay 分支独立计数。
  2. 桥记录 SSE 客户端来源（remote port/UA/入口标识）与 503/限流原因；对重连风暴加指数退避/令牌桶而不是让内核预算被瞬时打满。
  3. 内核 SSE 入口预算与桥上游订阅共享/独立配额需契约化；当前外部或重连风暴可以挤占主会话事件通道。
- **风险**：多路复用需维持事件 cursor/重放/连接态语义（现有 `GlobalEventStream` 单连接、`_NativeTerminalPump` exactly-once 逻辑）；改动涉桥 SSE 核心路径，风险高，需单测+真实内核回归。

### GAP-06（P1/P2，黑盒真相语义与取证）N1 300ms 超时过紧、BRG 不反映 kernelChannel、无历史帧
- **证据**：
  - `modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts:76`（N1 timeout 300ms、T_idle 10000ms）、`31-38`（FAILED/UNKNOWN 映射）；`cherry .../blackbox/executors.ts:35-78`（AbortSignal.timeout→tcp_timeout→UNKNOWN）；`runtime.ts:54-66`（500ms 采样）；`blackbox/index.ts:160-168`（bridgeActualBase；channelAlive=globalEventStream.isConnected）。
  - 黑盒 ring `rendererProbe`：`elDelayP50Ms=97, elDelayP99Ms=503, longTaskMaxMs=503`——主进程事件循环抖动可超过 N1 300ms；bridge.log 14:28:43 唯一 `/healthz` 10053 实证了一条 300ms 客户端超时路径。
  - ring 仅保留最近 10 帧（当前最早 14:41/14:42），无 BRG 迁移持久化；N1 只探 `/healthz`，BRG 行不消费 healthz 的 `kernelChannel`（ring BRG detail 里有 `kernelChannel: up`，但 state 判定未用它）。
- **最小修法建议**：
  1. N1 与主进程重活解耦：探针在独立 worker/network utility 执行或用更宽 timeout（如 1000ms，且与主循环调度延迟解耦）；或把 `/healthz` 轻量版（只 PID/uptime）用于 N1，诊断块另走慢探针。
  2. processBus BRG/链面区分“桥自身”与“桥→核通道”：当 bridge healthz 200 但 `kernelChannel` down/SSE 断时，呈现为通道异常而非让 UI 只能看到 UNKNOWN/IDLE；文案避免把“问不到”读成“桥不在”。
  3. 持久化 BRG/通道状态迁移（类似 `stateTimeline`）或增大 ring 历史窗口，至少保留事故时间尺度（小时级）供复盘。
- **风险**：改探针/阈值影响黑盒判词与既有契约测试（`probes.registry.json` 版本与 registry.contract.test）；需按 s0601/契约测试更新。

### GAP-07（P2，桥健康端点自身成本/可观测性）`/healthz` 每请求组装大量诊断块，存在客户端 300ms 超时路径
- **证据**：`u0_http_bridge.py:9995-10160` `_handle_healthz` 构造 kernel_backend/kernel_timing/comm/f34_guard/b7/governance/anchorD2 等块（`4321-4368` 读 pidfile/heartbeat；`b7_healthz_block` 读 status.json；`f34_guard_healthz_block` 读文件）；14:28:43 单条 `/healthz` `ConnectionAbortedError 10053`。B1 仅豁免 worker 槽（`7647-7660`），不豁免 handler 内 CPU/文件 I/O。
- **最小修法建议**：把诊断块按需/缓存（如 f34 heartbeat/b7 status 缓存 1s），N1 使用轻量 `/healthz?lite=1`；把 handler 内耗时纳入 counters 并在超 300ms 时记录。
- **风险**：低-中；healthz 字段有既有消费者（guardian、start_dev、blackbox），必须保持向后兼容（add-only/缓存不得改变字段语义）。

### GAP-08（P2，取证缺口）内核缺少 HTTP 请求/锁等待/投影耗时观测
- **证据**：`kernel_stdout.log` 主要是 `[cold]` 行无请求时间戳；`kernel.log` 仅启动/system_hint；`kernel_stderr.log` 无 per-request timing；`eureka-timing` 仅 prompt/interrupt 接收处；因此无法从日志证明“这次 `/session/status` 的 8s 中有多少在 catch_up、多少在 shard state HTTP”。本报告的 1.7s 为当前数据库只读实测 + 代码路径推断。
- **最小修法建议**：为 `/session/status`、`/session`、`/api/session/{id}/state`、`/api/session/{id}/message` 加分段耗时日志/计数（active_scan_ms、catch_up_wait_ms、catch_up_ms、status_rows_ms、state_confirm_ms、shard_http_ms），并暴露在 `/healthz` counters（add-only）；日志带 ISO 时间戳。
- **风险**：低；注意日志体量与隐私（不带内容/路径）。

### GAP-09（P1，14:01–14:10 输入无反应）question 回复未到达桥 + 主窗口订阅了子会话视图
- **证据**：bridge.log 14:00–14:12 无 POST prompt/question reply；truth DB 14:01:33 `question.v2.asked que_qc53...` 后无 replied，直到 14:10:34 user_interrupt；app.log 14:02:15 `[DBG-U6] ipc subscribe sessionId=session_1797314445500_27et1bgx0`（Homura 子会话行，非 question 所属主会话行 `session_1797259784986_xsx3hd2l0`）；renderer 无用户的提交尝试日志；14:04:54/14:06:52 显示用户在 IDE/agents 页面切换。
- **最小修法建议**：
  1. 为 renderer 的 composer submit 与 question-card answer 提交加轻量主进程日志（成功/拒绝/被禁用原因、目标 sessionId/callID），否则“输入无反应”无法二分“UI 没发/桥没到/核没回”。
  2. 核对 `AgentSessionMessages` 只读/主会话路由：question 所属主会话的卡片是否在用户当时查看的会话视图可见；composer 在 `suspend_kind=question` 时是否静默吞掉输入而不提示（应有明确“请先回答问题”提示或把回答路由到 question 卡）。
  3. 确认 14:10:34 的 stop 是人工点击还是 UI 自动（当前证据=cherry IPC 请求；若是自动需另查触发源，watchdog/f34e 已排除）。
- **风险**：低（前端提示/日志）；若需改 question 卡布局/路由走 s0402 前端三重闸门。

### GAP-10（P2，残余）挂起会话常驻 busy 放大状态读 + 历史陈旧 busy 行
- **证据**：`rm_session` 有 8 条 busy：其中 `ses_26t64...` 自 12:55:58 busy（12:56:15 question 从未回答）、`ses_iyd5u...` 14:01–14:10 question 悬置、另 6 条 updated_at 为 12-13/12-14 的旧 busy 行（`1797161008695` 等）；ring kernel counters `stale_busy_healed_total=3`、`stale_busy_heal_rounds_total=654`。`_compute_opencode_session_status_fast` 每个 busy 候选都会 `service.state`（`http_api.py:544-551`），`active_session_ids` 还会逐分片扫 busy。
- **最小修法建议**：区分 `busy-active` / `busy-suspended-question` / `busy-stale` 投影：question 悬置会话不应按普通执行 busy 高频轮询分片状态；陈旧 busy 行由 healer 尽快收敛或状态表中暴露 stale 标记，避免放大 GAP-02。
- **风险**：中；需保持 U0/consumers 的 busy 语义（`type != idle` 即 busy）兼容，最好在 status 响应附加元数据而非改变 busy 集合。

---

## 八、未能证实的缺口与下一步取证（按优先级）

1. **事故当时内核逐请求耗时分解（P0 取证）**：无法从现有日志证明 8s 中 catch_up/shard state/active 扫描占比。下一步：在只读副本上复现（拷贝 `truth_eureka.db` 到临时目录 + 同版本代码），在 700k+ events 下跑 `/session/status` + 并发 4，记录各段耗时；或给运行内核加 GAP-08 分段日志（需人类授权/重启）。复算命令示例：`python -c` 只读 `EXPLAIN QUERY PLAN`/计时（本报告已做）；注意只对拷贝库写测试，勿对真库跑写路径。
2. **blackbox 13:22–13:47 的 BRG 实际显示值**：ring 仅保留最近 10 帧×30s，最早 14:41；`stateTimeline` 无 BRG 维度。下一步：将 blackbox ring 改为按分钟/小时保留关键过渡或导出包落盘（建议 GAP-06）；如果可以访问当时 Electron 窗口的渲染层截图/人工回忆，只能作为辅助。
3. **`/api/event` 突发连接的下游身份**：bridge 的 access log 只记录路径/状态，不记录远端端口/客户端标识；无法判断 15–90 条/分是 cherry GlobalEventStream 重连、f34e guard、CUI producer、其他 agent 的活测脚本还是多实例。下一步：给桥 SSE 接入日志加 remote port/UA/入口标记与 503/限流计数，并审计本机所有进程（当前 CUI producer 进程未在进程表出现，需确认是否已停/内嵌）。注意背景：其他 agent 正用此活栈做红队（e35-errsem-invalid 12:55–56、14:14–15、14:29+ 等流量已确认），不能把其流量当业务会话行为，但其对 SSE 预算的干扰需隔离（GAP-05）。
4. **14:01–14:10 用户输入的界面归属**：需人类确认当时输入位置（主会话 composer？子会话 Homura 视图？question 卡选项？）以及是否看到 question 卡；必要时用 CDP/Playwright 在隔离副本复现 `question.v2.asked → 卡渲染 → 回答提交 → POST /question/:rid/reply` 链路。补充核查 `app.log` 14:01:33 的 `Eureka control request observed (left for U3 channel)` 与 native card reply 双路径在 chatbox 目标下是否都可达（当前 13:57 前两次 question 可正常 reply，说明链路可用，但需确认特定会话/视图切换场景）。
5. **f34e guard 13:23/13:29 重启的发起者**：guardian events 有 supervisorPid 22420 / 16620 与 `f34_guard_degraded`，但未直接记录“kill/restart 发起命令”；`events.jsonl` 仅 `started`。可查 `kernel_guardian_events.log`/supervisor 日志与 `kernel_guardian` 源码确认是否由 guardian 的 f34e supervisor 在 heartbeat stale 后重启；若确认，说明 guard 自身也需避免被慢核同步请求阻塞心跳。
6. **桥运行构建 vs 当前源码漂移**：ring `build.stale=true`（loaded 12-14 22:09 vs current 15:03）；如果修复落到当前 `u0_http_bridge.py`，需重启桥（共享面，须按 §4.15 协调/人类批准）才能生效；本报告桥侧行为以运行日志和 counter 为准，源码行号仅作现行对照。下一步：在协调窗口重启前先核对所有改动并 DOC 留痕。
7. **14:28:43 /healthz 10053 的归类**：只出现一次且无 5xx/超时堆栈；可能是主进程事件循环抖动或 bridge 诊断块文件 I/O。下一步按 GAP-07 加 healthz handler 耗时/轻量探针后再判；不要据此认定桥死。
8. **外部红队/活测流量隔离**：13:47/13:55/14:20/14:47 的 SSE 风暴与 14:14/14:29 的 e35-errsem 流量时间上部分重叠，无法完全分离；后续正式取证需在隔离实例/端口或带来源标识的准入下进行，避免背景噪声再次污染证据。

---

## 九、复算命令与文件清单（勘察用，只读）

- 只读 SQL/实测（关键）：对 `truth_eureka.db` 以 `file:...?mode=ro` 打开，`EXPLAIN QUERY PLAN` + 计时 `iter_unprojected` SQL（返回 0 行 1712.1ms）；`SELECT COUNT(*) FROM event`=715151；`SELECT MAX(rowid) FROM event` 等（0.1ms）。
- 日志复算要点：
  - `bridge.log` 过滤 `13:20–14:00`，按 `KernelTimeoutError`/`WinError 10053`/`"GET /api/session/status HTTP/1.1" 503|504`/`SSE 核订阅建立失败`/`session busy 扫描不完整` 聚合计数，与 blackbox ring `bridgeCounters`（`sessionStatusRejected=9`/`sessionStatusTimeouts=19`）对账。
  - `bridge.log` 全量 `POST` 行过滤 12:53–14:20（确认 14:00–14:12 仅两条 interrupt）。
  - `f34e/events.jsonl` 过滤 `13:00–14:15` 的 `kind=undecidable|started|transport_observe|root_strict_pending|long_active_subtree`；`test_reports/kernel_guardian_events.log` 过滤 `2026-12-15 13:1x–14:1x`。
  - `truth_eureka.db`：`event` 按 `appended_at_ms` 分分钟/秒聚合；`rm_session` 状态表；`question.v2.asked/replied`、`session.terminal`、`session.status` 时间线。
- 临时脚本（本勘察生成，未入库）：`C:\Users\jopsa\AppData\Local\Temp\opencode\{analyze_bridge.py,analyze_app.py,analyze_kernel.py,db_schema.py,db_query.py,db_perf.py,bridge_routes.py,evpermin.py,corr.py,healthz_analysis.py,inspect_1401.py,posts.py,f34e_query.py,f34e_times.py,guardian_events.py,show_src.py,find_src.py,find2.py}`。
- 本报告写面：`D:\eureka_agent\test_reports\incident_20261215_bridge\bridge_failure_REPORT.md`（唯一写入）。
