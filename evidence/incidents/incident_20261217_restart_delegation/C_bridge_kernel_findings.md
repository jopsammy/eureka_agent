# C 线调查结论：桥 / 内核 / blackbox SSE 与重放面

- 调查时间：2026-12-17（只读调查；未改源码、未写 current-note、未调 Homura、未重启/终止任何进程）
- 共享基线：`test_reports/incident_20261217_restart_delegation/BASELINE.md`
- 冻结证据目录：`test_reports/incident_20261217_restart_delegation/raw/`
- 只读复验：仅使用 HTTP GET / 本地日志与代码阅读（GET 不改变状态）
- 三值标注：**已证实** = 代码/日志/只读接口直接可证；**推断** = 证据链高度一致但缺一步直接观测；**当前不可判定** = 现有证据不足

---

## 0. 结论速览

| # | 结论 | 三值 | 定性 |
|---|---|---|---|
| 1 | 桥日志每 ~6s 的 `GET /api/event?session_id=ses_k2w...&after_seq=2626`（vuvcq 为 `after_seq=318`）**不是 SSE 订阅游标卡死**，而是桥 `/api/session/{sid}/state` 兼容适配路径每次轮询都按 `after_seq = seq-1` 重新回放一次 terminal 事件；每次都 200 成功返回 | 已证实 | 次要/性能放大（非事故主因） |
| 2 | 重启后 22:16:18–22:18:43 ring 中的大量 `session.created`/`message.user`/`session.status`/`session.next.*`/`subagent-start` **是历史事件全量重放被当作 live 消费**，不是真实新运行：内核重启后 `events_appended_since_start=6`、`model_calls_total=0`，主/子会话仍停在旧 `seq`（2627/319）与 `run_id=rs0`；blackbox `aggregatedCount=59682` 来自 20 个会话的历史账本 | 已证实（"是重放被当 live"） / 重放触发路径为**推断** | **主因（解释 ring 爆炸/假 live）** |
| 2a | 重放触发路径：桥以 `/api/event?tail=1` 连接内核；内核 tail 快照来自 shard `/session`（只列 shard 内存驻留会话），冷启动时快照为空/无 head → `tail` 静默退化为 `floor=-1` 全量回放；内核未对空快照 fail-closed | 推断（代码路径已定位，缺 22:16:15 当时快照直接日志） | 主因（触发机制） |
| 3 | `session.terminal(reason=interrupted, resumable=true)` 是"可续中断"终态；`terminal_resumable` 为三态 `true/false/null`。内核**存在自动续跑器**（默认开启）会在启动孤儿对账后 enqueue 并自动追加 `[续跑]` prompt；**本次未发生续跑**，为何未生效当前不可判定 | 存在/语义=已证实；未续跑=已证实；原因=当前不可判定 | 风险项（与本次首指令异常无直接因果证据） |
| 4 | 主会话首条用户指令异常、消息重复/错序：C 线能证明"历史 `message.user`(25 条) 与 `session.created`(20 条) 在无 replay 标记、时间戳被重写为当前时间的情况下进入下游"；但主 UI/DB 消息列表是否被改写不在 C 线可观测面 | 重放输入=已证实；对主消息列表/DB 的因果=当前不可判定 | 与主因同源，但具体用户可见症状归 A/B 线 |
| 5 | ring 里 `lifecycle=spawned`×18 = 桥 task 合成器对重放的 18 条带 parentID 的 `session.created` 重新合成 `subagent-start`（`_started/_finished` 为桥内存态，桥重启清零）；`kernel busy` = 重放的 `session.status=busy`；`coordinator running/succeeded` = blackbox 采样 Cherry `ChildSessionCoordinator` 状态差分（非 SSE 帧，细节归 B 线） | 已证实（机制+计数吻合；coordinator 成因跨线） | 放大因素 |

**主因 vs 放大因素**：
- 主因：内核 `tail=1` 冷启动未正确建立每会话 head floor，历史全量事件经桥全局 SSE 流被当作 live 下发；桥/blackbox 无 replay 标记、时间戳按到达时刻重写，使重放呈现为"真实 activity"。
- 放大因素：①桥 task 子会话合成器对重放的 `session.created` 再合成 18 个 `subagent-start`；②桥内原生 terminal 泵 `subscribe()` 向新订阅者直接重放缓存 terminal 帧；③桥 `/state` 每次轮询都重放一次 terminal 事件（性能噪声）；④Cherry coordinator 恢复态差分制造 coordinator running/succeeded 伪迁移（B 线）。

---

## 1. 现场时间线（只读证据拼合）

| 时间（+08:00） | 事件 | 证据 |
|---|---|---|
| 22:15:53.824 | 桥进程启动（PID 16856） | `modules/模块0_核适配层/data/logs/bridge_instance.json`；`raw/bridge_healthz.json` build.started_at_ms=1797516953824 |
| 22:15:59–22:16:03 | Cherry 主进程启动、attach 桥、spawn 内核 cold-start helper | `raw/app_log_filtered.txt:16939-16986` |
| 22:16:10.4–22:16:11.2 | shard-1（PID 6896，port 6822）启动；内核 23336 就绪（初始 7 shards） | 只读 GET `/api/health`（内核/shards，2026-12-17 22:3x） |
| 22:16:11.925 | 内核 pool `scale_down`：7 → 1（idle_shrink，migrations_total=0） | 只读 GET `/api/health`（pool.last_action） |
| 22:16:14.057 / 14.136 | 主会话(seq=2627)与 ses_vuvcq(seq=319) 写入 `session.terminal(interrupted, resumable=true)` | 只读 GET `/session/{sid}/state` 的 `updated_at_ms=1797516974057/1797516974136`；`raw/session_main_state.json` |
| 22:16:15.679 | 桥主全局 SSE 连接内核：`GET /api/event?tail=1` → 200 | `bridge.log.1:74407-74408` |
| 22:16:15.680 | 桥原生 terminal 泵连接内核：`GET /api/event?tail=1` → 200 | `bridge.log.1:74409` |
| 22:16:15 | Cherry `global event stream connected`（唯一一次；无 disconnect/重连记录） | `raw/app_log_filtered.txt:16994`（全文仅此一条 global event stream 行） |
| 22:16:18.35–22:16:21 | Cherry "first-prompt probe" 创建 `ses_probed2627c68597b47d2af` 并 prompt/abort/delete（真实 live 事件） | `bridge.log.1:74414-74428`；`raw/app_log_filtered.txt:16995-16998` |
| 22:16:18.5–22:18:43.2 | blackbox 收到大量历史重放帧（被记为 live）；`stateTimeline`/`turnTrace` 起止均落在此窗口 | `raw/ring_snapshot.json` stateTimeline/turnTrace |
| 22:24:03.082 | ring 快照落盘 | `raw/ring_snapshot.json.meta.capturedAtMs=1797517443082` |
| 22:28–22:29 | 主会话 `/state` 约每 6s 轮询，每次触发一次 `after_seq=2626` terminal 回放 GET；vuvcq 由 child status/state 轮询触发 `after_seq=318` | `bridge.log:2366-2605`（示例 2481-2507、2511-2522） |

---

## 2. 问题 1：`after_seq=2626` / `after_seq=318` 反复出现、"游标不前进"

### 2.1 已证实：这不是 SSE 订阅游标卡死，而是 `/state` 兼容适配的"每次轮询重放 terminal 事件"

证据链：

1. 桥日志里的这行是 **httpx 出站请求日志**（桥 → 内核 23336），且每次都紧跟一次桥入站 `/api/session/{sid}/state` 调用：
   - `bridge.log:2481-2483`：
     - `22:28:28,951 GET http://127.0.0.1:23336/session/ses_k2.../state 200`
     - `22:28:28,955 GET http://127.0.0.1:23336/api/event?session_id=ses_k2...&after_seq=2626 200`
     - `22:28:28,957 "GET /api/session/ses_k2.../state HTTP/1.1" 200`
   - 同形态在 2481/2493/2505/2531/2543/2555/2567/2578 等，间隔约 6s（主会话 state 轮询）。
   - vuvcq：`bridge.log:2511-2522`（`GET /api/governance/child/ses_vuvcq.../status` + `session/ses_vuvcq/state` → `api/event?...after_seq=318` → state 200）。
2. 代码路径（已证实，逐行对应）：
   - 桥 `/api/session/:sid/state` 调 `_kernel_cfg.fetch_session_state(sid)`：`modules/模块0_核适配层/u0_http_bridge.py:10428-10481`。
   - `fetch_session_state` 以一组 native marker（`terminal` / `terminal_confirmed` / `state_seq` / `active_executor` / `lease_valid` / `unavailable_reason`）判断是否 V2 原生视图：`u0_kernel_adapter.py:6010-6051`（marker 列表 `6028-6036`）。
   - 内核 `/session/{sid}/state` 实际返回的是**兼容会话帧**：顶层只有 `state="terminal"/seq=2627/terminal_reason="interrupted"/lifecycle.../axes{...terminal:null...}`，**不含**上述任一顶层 native marker（`raw/session_main_state.json`；只读 GET 23336 `/session/ses_k2.../state` 同样）。因此桥走 `_tx_state_from_compat`：`u0_kernel_adapter.py:5706-5787`。
   - `_tx_state_from_compat` 在 `kernel_state == "terminal"` 时调用 `_tx_find_terminal_event(session_id, seq)`：`5757-5763`。
   - `_tx_find_terminal_event` 用 `after = seq - 1` 调 `_tx_replay_raw_events`：`5689-5695`；即每次都是 **`after_seq = last_event_seq - 1`**（主会话 2627-1=2626；vuvcq 319-1=318），不是跨调用维护的游标。
   - `_tx_replay_raw_events` 打开单会话 SSE `GET /api/event?session_id=&after_seq=`，遇 `session.terminal` 即短路：`u0_kernel_adapter.py:4664-4766`（stop_on_type 在 `4748-4750`）。
3. 只读复验内核可立即返回该帧（2026-12-17 22:3x 只读 GET，短超时）：
   - `GET :23336/api/event?session_id=ses_k2w...&after_seq=2626` → 头 200，`X-Eureka-Sse-Cursor-Mode: session`，8.1ms 返回首数据帧：`seq=2627, type=session.terminal, event_id=evt_5693566c63ba4e2f902a9c3e, reason=interrupted, resumable=True`。
   - `GET :23336/api/event?session_id=ses_vuvcq...&after_seq=318` → 17.5ms 返回：`seq=319, type=session.terminal, event_id=evt_5b8d952232d1422cb63129a8, reason=interrupted, resumable=True`。
4. 桥侧 `/api/session/{sid}/state` 返回正常（只读 GET `:8770`）：两个会话均 `state=terminal, terminal_confirmed=true, terminal.reason=interrupted`，terminal_event_id 与内核一致。

**结论**：日志显示"游标停在 2626/318 不前进"是因为：
- 会话已终态，`seq` 不再增长（固定 2627 / 319）；
- 桥的兼容适配每次都用 `seq-1` 重新回放该 run 的 terminal 事件（**无缓存**，也不推进任何持久游标）；
- 每轮 state 轮询都成功，**不是**卡死、不是 SSE 断流、不是丢帧。

### 2.2 定性

- **已证实**：非阻塞性缺陷；每次 `/state` 轮询产生 1 次额外内核 SSE 连接 + 1 次 terminal 回放；单次耗时仅数 ms（日志 2481-2483 为 6ms 内完成）。
- **影响**：属于放大器/噪声（日志放大、SSE 连接 churn、对内核读面造成额外压力；在 shard 冷启动窗口叠加 discovery 会放大问题 2 的时序窗口），**不是**本次"大量重放帧被当 live"的充分原因。
- **当前不可判定**：是否有更早的（22:16–22:17）同类轮询导致内核/discovery 压力，因 bridge.log 在 22:17:30 轮转（`bridge.log.1` 覆盖 22:16 段）且无持久请求计数可精确还原。

### 2.3 最小修复建议（针对本项）

- 桥侧缓存：`fetch_session_state` 在 `state=="terminal"` 且 `terminal_event_id` 已确认过时，直接复用缓存 terminal 视图（按 `session_id + terminal_event_id` 键控），不再每次轮询回放；或内核 `/session/{sid}/state` 直接返回带 native marker 的 V2 `SessionStateView`（契约一致的最小形状补口）。
- 是否需重启：桥侧方案**需重启桥**（不重启内核）；内核 `/state` 形状方案**需重启内核**。

---

## 3. 问题 2：22:16:18–22:18:43 ring 大量帧是 live 还是重放/hydrate

### 3.1 已证实：是历史全量重放，不是真实新运行

关键反证（"不可能是真实新运行"）：

1. 内核/分片健康计数（只读 GET `:23336/api/health`、`:6822/api/health`，2026-12-17 22:3x）：
   - `events_appended_since_start = 6`，`model_calls_total = 0`，`model_tokens_prompt/completion = 0`
   - `sessions_total = 20`、`sessions_resident = 19`
   - 主会话 `seq=2627`、vuvcq `seq=319` 均未增长；`run_id="rs0"`、`run_start_seq=0`（只读 GET `/session/{sid}/state`）
   - 若 22:16:18–22:18:43 是真实运行（512+ step/status、18 个子代理启动），必然产生新追加事件与模型调用；而 `events_appended_since_start=6` 说明内核重启后只追加了 6 条事件（2 条 orphan reconcile terminal + 探针会话的少量事件：见 3.2）。
2. blackbox 自身累计计数（`raw/ring_snapshot.json`）：
   - `eventTail.aggregatedCount = 59682`，`eventTail.droppedCount = 4445`，`suppressedCount = 0`（`eventTail` 仅为窗内末 200 条，首行 seq=7626、cursor=7890；**60k+ 事件量只可能来自历史重放**）。
   - `envelopeMetrics.byteMetric.byType`（样本环每类型上限 512，见 `collector/orchestrator.ts:110,952`；达到 512 表示 ≥512）：`session.created=20`（未封顶，精确）、`message.user=25`（精确）、`subagent-start=18`（精确）、`session.idle=38`（精确）；`session.status / step.ended / tool.called / text.delta ... = 512`（截顶）。
   - 20 个 `session.created` 正好等于 shard-1 当前会话总数 20（只读 GET shard `/session?limit=5` 与 `/api/health.sessions_total=20`）；18 个 `subagent-start` 正好对应其中 18 个带 parentID 的子会话。
3. 时间戳是"重放到达时间"而非"事件发生时间"：
   - Cherry 主进程 blackbox 接线 `globalEventStream.tap((event) => orchestrator.appendKernelEvent(kernelEventFields(event, Date.now())))`：`cherry-studio-v1.9/src/main/services/blackbox/index.ts:341-349`（`atMs = Date.now()` 注入）。
   - `kernelEventFields` 不读取内核 envelope 的 `appended_at_ms`：同文件 `296-339`（只取枚举字段）。
   - blackbox `turnTrace`/`stateTimeline` 均用该 `f.atMs`：`modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:833-907, 924-934, 1100-1104`。
   - 结果：`turnTrace` 20 个 turn（#1 探针真实；#2–#20 为旧会话历史重放）全部戳在 22:16:18.5–22:18:43.4 窗口（`raw/ring_snapshot.json.turnTrace.turns`，例如主会话 `#2 promptModelVisibleAtMs=1797516981732(22:16:21.732) → endedAtMs=1797517123241(22:18:43.241) endReason=tool-calls`；vuvcq `#20 22:18:43.241→22:18:43.360`）。
4. `globalEventStream` 仅一次建连、无断连重连（`raw/app_log_filtered.txt:16994` 唯一一条 `global event stream connected`；全文无 disconnect/connect failed），排除了"重连全量回放"路径；重放发生在 22:16:15 那次首次 `tail=1` 连接上。

### 3.2 已证实：22:16:14 的 orphan reconcile 只写了 2 条 terminal（对应 6 条新事件）

- 启动孤儿对账在 server 启动时异步触发：`modules/模块i_EurekaProkaryon/session/server.py:258-276`（`_kick_startup_orphan_reconcile` → `router.reconcile_startup_orphans()`）；主进程路由扇出到 shard：`session/router.py:1104-1140`；shard 执行对账：`session/execution.py:7412-7466`。
- 对账对"曾 opened 且最新事件非 terminal"的会话补写 `session.terminal(reason=interrupted, resumable=true, run_opener_seq)`：`execution.py:7655-7663`；并置 `interrupted_resumable`（驻留会话）与 enqueue：`7460-7465`。
- 现场结果：仅两个会话的 `updated_at_ms` 落在 22:16:14（`1797516974057` vuvcq / `1797516974136` 主会话，均为 `terminal_reason=interrupted`、`resumable=true`、`terminal_resumable=true`；其余 interrupted 行 updated_at 均为更早，如 `1797513022618` 等）。与 `events_appended_since_start=6` 一致（2 terminal + 探针会话约 4 条）。
- **推断**：22:16:15.68 的 tail 建连发生在对账完成后的 1.5s；此时 shard-1 内存 `_sessions` 尚不包含 20 个历史会话（对账走 port/ledger，不把会话 load 进内存），所以内核 tail 快照拿不到 head。

### 3.3 推断（高置信）：内核 `tail=1` 冷启动静默退化为全量回放

代码路径（已逐行核对）：

1. 桥主全局 SSE 首连调用 `connect_event_stream()`：`u0_http_bridge.py:6563-6579` → `_kernel_cfg.connect_native_event_stream(last_event_id=None, tail=True)`（`u0_kernel_adapter.py:3124-3189`，`tail` 写为 `params["tail"]="1"`，3166-3169）。
2. 内核 `/api/event` 处理 `tail=1`：`modules/模块i_EurekaProkaryon/session/http_api.py:2448-2597`：
   - 2469-2476：`has_after_seq=False` + `tail_requested=True` 时跳过 per-session 连续性断言；
   - 2546-2556：`elif tail_requested:` → `snapshot = _sse_tail_cursors_snapshot(service)` → `multi_cursors.update(snapshot)`，并设 `cursor_mode="tail"`；`default_after` 保持初值 `-1`（2494）。
3. `_sse_tail_cursors_snapshot`：`http_api.py:695-716` → 调 `service.event_tail_cursors_snapshot()`；若返回 `{}` 则直接返回 `{}`（不会 fail-closed；只有方法不存在/抛错才 fail-closed）。
4. `RouterService.event_tail_cursors_snapshot`：`session/router.py:4010-4036`：
   - 先 `discover_shard_sessions(force=True)`（`router.py:962-1102`）：对各 alive shard 调 `GET /session?limit=...`，把 shard 报告的行加入 `_meta`；
   - 对 `_meta` 中每个 sid 调 `_port_latest_event(port, sid)` 取 head seq（4013-4024、4020-4036；`_port_latest_event` 在 `257-291`，走 gateway `/internal/event/head`）。
   - 冷启动时 shard-1 的 `/session` 只列**内存驻留会话**：`ExecutionService._list_sessions_page` 只用 `self._sessions.values()`（`session/execution.py:8008-8017`，关键行 8016-8017）。shard 冷启动时 `_sessions` 为空 → discovery 得到 0 个会话 → `event_tail_cursors_snapshot()` 返回 `{}`（非报错）。
5. 内核 SSE 循环（`http_api.py:2629-2696`）随后：
   - `fetch_events_multi(multi_cursors={}, limit, default_after=-1)`：`session/router.py:4170-4286`；
   - `_fetch_events_multi_coalesced`：`_note_global_subscribers(session_ids)`（4231）后发现会话列表变为 20（后续轮次/首次回放时），`_seed_global_cursors_from_clients({})` 为空操作（4235、4400-4432），**floor 保持 -1**；
   - 冷启动刷新：`_refresh_global_round_locked` 对每个 sid 用 `self._global_cursor.get(sid, -1)` 从 -1 拉取（4388-4396）；随后按客户端 `cursors.get(sid, floor=-1)` 交付（4255-4262）→ **从 seq 0 全量交付 20 个会话历史**。
   - 若 head 全部为 `-1`（例如 `_port_latest_event` 返回 None 而 router 把 seq 留 -1，4032-4035），结果完全一致（`_seed_global_cursors_from_clients` 对 `cur<0` 跳过，4409-4414）。
6. 因此：**一旦 tail 快照为空或全为 -1，内核会把"连接后由 discovery 新发现的历史会话"按 `floor=-1` 从 seq 0 全量重放，且没有任何 replay 标记**。代码自身注释声明的语义"tail 显式请求且无法推导则 fail-closed（不得静默全量回放）"（`http_api.py:701`、`router.py:4011-4015`）只覆盖"方法缺失/抛错"，**未覆盖"返回空快照/零 head"**。
7. 与证据吻合：
   - 重放的 20 个 `session.created` = shard 当前 20 个会话；
   - 重放的总量 ~59682 聚合事件 / 60k+ 原始帧，与 20 个会话历史账本量级吻合（主 session seq 2627、vuvcx 319、vhxs 12946、aswe 7588、xogi 5406 等，见 `bridge.log.1:74796-75323` 中旧会话的 `after_seq` 数字即可见各会话历史长度）；
   - 重放持续 ~2 分 25 秒（22:16:18.5 → 22:18:43.2）符合分页限流（每次 `limit=200`、`_global_fetch_limit` 默认 200，`router.py:757-759`）逐批送出 20 会话全史。

**证据缺口 / 当前不可判定**：没有 22:16:15.679 时刻的内核/分片内部日志直接打印 tail snapshot（`kernel.log` 只有启动行 22:16:10.922；shard stdout 未捕获；healthz 不暴露 discovery_errors/快照内容），因此"快照为空"vs"快照含 -1 head"的二选一**当前不可判定**；但两者都落入同一代码分支并导致同一结果（floor=-1 全量回放），该机制为**推断（高置信）**。

### 3.4 已证实：桥下游把重放帧当 live 的三个放大机制

1. **桥 task 子会话合成器对重放 `session.created` 再合成 `subagent-start`（18 条）**：
   - `u0_http_bridge.py:12435-12446`：每帧归一化核事件都喂 `_task_synthesizer.consume(event)`，命中则 `_sse_bus_publish_sync(parent, synth_event)` 注入下游。
   - 合成器 `u0_task_subagent_synthesizer.py:201-218` 对 `session.created`/`session.updated` 一律走 `_consume_birth`（297-339），**无历史/重放过滤**；`_started`/`_finished` 是**桥进程内存态**（165-176），桥重启清零 → 重放 20 个 `session.created` 时，18 个带 parentID 的子会话再次合成 `subagent-start`（`session.created=20`、`subagent-start=18` 精确吻合）。
   - ring `stateTimeline`：`lifecycle none→spawned ×18`（evidence=`subagent-start`，`raw/ring_snapshot.json`）。
2. **桥原生 terminal 泵向每个新 SSE 订阅者重放缓存 terminal 帧**：
   - `u0_http_bridge.py:7634-7650` `subscribe()`：`snapshot = list(self._cache.values())` 然后逐帧 `enqueue` 给新订阅者；
   - 每个订阅者流的 `_stream_events` 会 `native_pump.subscribe(_enqueue)`：`12338-12341`；
   - 泵上游首连同样 `tail=1`：`7823-7825`；`terminalCanonicalEmitted=20`、`terminalLegacyEdgeEmitted=20`（`raw/bridge_healthz.json`）。
   - ring `session.idle=38` 与桥终端投影/缓存重放量级一致（注：`session.idle` 亦含来自主流的 terminal 投影，二者叠加）。此路径也是"历史 terminal 在无标记情况下到达新订阅者"的已证实形态，但规模有界（每会话 1 次终态投影）。
3. **Cherry/blackbox 重写时间戳**：见 3.1 第 3 点（`blackbox/index.ts:346-349`、`orchestrator.ts:833-934,1100-1104`）。任何重放行都被记成"此刻"的状态迁移/回合，因而生成假 `busy/idle`、假 `turnTrace`、假 `spawned`。

### 3.5 ring 中各类字段的定性（已证实/跨线说明）

- `eventTail`（`raw/ring_snapshot.json`）：窗内 200 条（seq 7626-7890），`droppedCount=4445`、`aggregatedCount=59682`、`suppressedCount=0`、`channelAlive=true`。`aggregatedCount` 是重放量的硬证据（真实运行期间内核 `events_appended_since_start=6`）。
- `stateTimeline`：101 条迁移：`kernel` 56（全部 `session.status`，含 `None→busy`、`busy→idle` 等；重放旧历史状态）、`lifecycle` 18（全部 `subagent-start`，`None→spawned`；桥合成器重放产物）、`coordinator` 27（全部 `coordinator.diff`，22:16:22.504 起 7 个旧子会话 `idle→running`，22:16:22.813 起 6 个 `running→succeeded`）。`coordinator` 迁移**不是来自 SSE 帧**：blackbox 通过宿主 `sessions.childStatus` 采样 `childSessionCoordinator.getStatus(id).state` 并差分（`blackbox/index.ts:226`；`orchestrator.ts:1823-1836, 1952`）→ 属 Cherry 主进程 coordinator 恢复路径（B 线），在 C 线仅能确认为"非 SSE 的真实采样差分，但采样到的是恢复态而非真实执行"。
- `turnTrace`：20 个 turn；#1 为真实探针；#2–#20 为历史 `message.user`/`session.status busy`/`step.ended` 重放派生（`trackTurn` 在 `orchestrator.ts:833-907`，对 `message.user` 无直接分支，但 `session.status=busy` 会 `openTurn({promptModelVisibleAtMs: f.atMs})`（879-886），`session.next.step.ended` 补 `endedAtMs/endReason`（898-901））。因此 `turnTrace` 显示"20 个回合在 2.5 分钟内跑完"，实际是历史回放被按到达时刻重排。
- `chainLine`：`{pulseAgeMs:499, state:"continuous", T_path_ok_ms:1500}` —— 仅说明链路时钟连续，不代表业务活动真实；不能用来否定重放。
- `delegation` / `tree`：`sampledFrom="recent_main_fallback"`（无 active 时回退采样最近活跃主会话）；children 状态取自 Cherry 协调器/DB（成功/失败/idle 混合）；节点数 64 含大量历史会话（DB 视角），与重放无直接冲突，供 B/A 线参考。
- `envelopeMetrics` 的 512 类计数是样本环截顶（`orchestrator.ts:110` `ENVELOPE_SAMPLES_PER_TYPE=512`，952 行 splice），**不能**当作总数；`session.created=20`、`message.user=25`、`subagent-start=18`、`session.idle=38` 因未达上限可视为窗内精确值。

---

## 4. 问题 3：`session.terminal(reason=interrupted, resumable=true, terminal_resumable=true)` 语义与自动续跑器

### 4.1 已证实：语义定义

- 终态事件 `session.terminal` 的 `reason ∈ {completed, interrupted, failed}`；`resumable` 仅允许出现在 `reason=interrupted`，类型 bool/null；null 为 legacy 兼容（缺键不落、读模型投影 NULL=不可判定）：`modules/模块i_EurekaProkaryon/event/store.py:231-247`（`_assert_terminal_resumable_contract`），`store.py:861-905`（`terminal()` 写入，`interrupted` 才可带 `resumable`）。
- 读面 `terminal_resumable` 三态（`true/false/null`）：
  - `true`：`lifecycle=interrupted` 且显式 `resumable=true`（可续）；
  - `false`：`interrupted` 且显式 `resumable=false`（如用户 stop，不可续）；
  - `null`：非 `interrupted` 生命周期，或 legacy `interrupted` 缺 `resumable` 字段（不可判定，不臆测）：`session/http_api.py:301-346`（`_axis_fields`，重点 335-345），`session/execution.py:912-934`（`_derive_interrupted_resumable`，关闭态 interrupted 缺字段返回 None）。
- `lifecycle=interrupted` 是四轴读面（模块17）对终态 `reason=interrupted` 的归一；`terminal_resumable` 仅在 `lifecycle=interrupted` 有意义，非 interrupted 为 `null`（`http_api.py:308-346`）。重建路径（账本读回）同样按上述规则还原：`execution.py:2419-2422`（`_rebuild_readonly`）、`8344-8347`（`adopt_session`）。
- 现场两会话：`raw/session_main_state.json` / `raw/session_main.json`：`state=terminal, terminal_reason=interrupted, lifecycle=interrupted, liveness=active, resumable=true, terminal_resumable=true, axes.lifecycle=interrupted, axes.terminal_resumable=true, run_id=rs0`。vuvcq 只读 GET `/session/ses_vuvcq.../state` 同形态（seq=319, lifecycle=interrupted, resumable=true, terminal_resumable=true）。内核事件本体：只读 GET `after_seq=2626/318` 返回 `data.resumable=true`。
- 桥 `/state` 消费：compat 分支把 `state=terminal` 经 terminal 事件回放补全为 confirmed 视图（`u0_kernel_adapter.py:5706-5787`，5757-5763；`_tx_terminal_view_from_event` 5018-5059），并透传 `lifecycle/terminal_resumable/run_id`（5768-5779）；只读 GET `:8770/api/session/{sid}/state` 确认 `terminal_confirmed=true, terminal.confirmed=true, reason=interrupted`。

### 4.2 已证实：自动续跑器存在且默认开启，但本次未发生续跑

- 存在性（代码）：
  - 配置：`ENV_AUTO_RESUME_INTERRUPTED` 默认 `DEFAULT_AUTO_RESUME_INTERRUPTED = True`（`execution.py:384-393`）；`ExecutionService.__init__` 读取：`2060-2062`。
  - 启动孤儿对账 → 写 `terminated(interrupted, resumable=true)` → 对 `interrupted && resumable` 的结果 `enqueue_resume`：`execution.py:7412-7466`（7460-7465）。
  - `enqueue_resume` 在 `_auto_resume` 为真时 lazy 起 `resume-consumer` 线程：`7742-7783`（`7756-7758`）。
  - 消费者按 `ENV_RESUME_DRAIN_INTERVAL_MS`（默认 5000ms）、`DEFAULT_RESUME_DRAIN_BATCH=1`、`DEFAULT_RESUME_MAX_CONCURRENT=2` 消费：`7774-7783, 7866-7940`。
  - `resume_interrupted_session`：同一会话 `_reopen_run_locked` 开新 run、`_admit_locked` 写入续跑指令 `TASK_RESUME_PROMPT`（`[续跑] ...`，395-398；7812-7821），明确"不重投已完成副作用"。
  - 独立于对账的另一入口：`adopt_session(auto_resume_interrupted=true)` 时对 closed+interrupted+resumable 入队：`8380-8383`；router 在恢复/迁移 adopt 时按条件置该标志：`session/router.py:4926-4931, 5136-5161`。
- 本次现场（未续跑，已证实）：
  - 22:16:14 orphan reconcile 写的 2 条 terminal 之后，内核无任何新 `message.user`/run：`events_appended_since_start=6`（含 2 terminal + 探针约 4 事件）、`model_calls_total=0`；
  - 主会话与 vuvcq 仍 `seq=2627/319`、`run_id=rs0`、`run_start_seq=0`、`state=terminal`（只读 GET `/state`）；
  - 桥日志 22:16:18 的 `POST .../prompt_async` 只针对 `ses_probed2627...` 探针会话（`bridge.log.1:74416`），无对主/vuvcq 的续跑 prompt。
- **当前不可判定**：为何 `enqueue_resume` 后的自动续跑未发生（可能：shard 侧 `_auto_resume` 被运行期 env 关闭；对账命中的两会话未进入 enqueue（resumable 判定/入队失败）；或 resume 被 `_resumable_state_locked` 跳过/异常）。证据缺口：未捕获 shard 进程 stdout/stderr 日志；`/api/health` 不暴露 `resume_started_total/skipped/failed`（代码有 `execution.py:7914-7927` 计数，但只读 GET `/api/health` 的 counters 无这些键）；无法读取 shard 进程（PID 6896）环境（当前 shell/用户/机器环境变量均未设 `EUREKA_AUTO_RESUME_INTERRUPTED`，但这是 22:3x 的当前值，不能反推 22:16 启动时）。
- **风险提示**：若下轮修复后该自动续跑器被触发，它会对 main/vuvcq 追加 `[续跑]` `message.user` 并开新 run（`rs26xx...`）；若产品不希望"重启自动续跑"，应显式设 `EUREKA_AUTO_RESUME_INTERRUPTED=0`（需重启内核）或门控到用户显式操作。

---

## 5. 问题 4：主会话首条用户指令异常、消息重复/错序/丢失 与重放/游标的关系

### 5.1 已证实（C 线可证部分）

1. 重放流包含历史用户消息与创建事件：
   - ring `envelopeMetrics`：`message.user=25`（精确，`p50=9029 bytes`、`max=16046 bytes`）、`session.created=20`（精确）。
   - `message.user` 的最小尺寸 458B（续跑/短提示），最大 16KB（与主会话初始长指令量级一致）；主会话历史 `seq=0` 起就在重放范围内（全量 floor=-1）。
2. 重放帧**无 replay 标记**、且与 live 帧同形：
   - 内核原生 durable 行有 `appended_at_ms/seq/event_id`（`http_api.py:2672-2676`），但桥 `_NativeMappedEventStream` 映射后透传给下游的帧未携带明确的 `replayed`/原始 `appended_at_ms` 语义字段（`u0_http_bridge.py:6318-6383` 仅保留内部 raw cursor 元数据；`map_native_event_row` 产 event 形状；R1 只补 `id`，12471-12479）。
   - Cherry `kernelEventFields` 不读 `appended_at_ms`，仅用 `Date.now()`（`blackbox/index.ts:296-349`）。
3. 重放的历史 `session.created` 已被桥合成器转为 18 个 `subagent-start`（见 3.4-1），并注回父会话 SSE 通道（`_sse_bus_publish_sync`），下游无法区分"旧子会话恢复"与"新委派"。
4. 重放的历史 `session.status=busy/idle` 会被 blackbox 记为状态迁移；同时 Cherry 侧存在"终态后 busy → 发 resumed subagent-start"逻辑（`EurekaAgentService.ts:5529-5544`，及测试 `EurekaAgentService.delegationRunResume.test.ts`），重放 `session.status busy` 可能触发 `resumed:true` 的 `subagent-start` 帧（该跨线因果需 B 线用 Cherry 日志/帧抓包确认）。
5. 主会话状态轮询触发 `after_seq=2626` 回放（问题 1）与全局历史重放是两条独立路径；前者只返回 seq 2627 单帧（只读 GET 已验证），**不会**把历史 `message.user` 注入主消息列表。

### 5.2 推断 / 当前不可判定

- **推断**：主会话"首条用户指令异常/消息重复/错序"的最可能同源链路是：重放的历史 `message.user`/`session.created`/`session.status` 被下游按 live 消费（尤其 bridge 合成的 `subagent-start` 与 Cherry 的 subagent 恢复/委派帧），叠加 22:16:15–22:18:43 重放期间界面/协调器状态反复迁移；而非 SSE 游标卡死（问题 1 已证明每次回放都即时成功）。
- **当前不可判定**：主消息列表/DB (`session_messages`) 是否被写入重复或错序的 `message.user`。C 线无 DB 写证据，且 `raw/agents_db_readonly.json` 首轮查询因 `sessions.title` 列不存在失败（`raw/agents_db_readonly.json` 的 `sessions_err`），未取得 sessions/session_messages 行；A/B 线应直接用真实列（`id, agent_session_id, parent_session_id, name, source, ...` + `session_messages`）复核主会话消息行/顺序/时间。
- 关于 ring 中 `turnTrace` #2 主会话 `endedAtMs=22:18:43.241 endReason=tool-calls`：这是**重放的历史 `step.ended`** 被按到达时刻配对到 `#2` 回合的结果，不是主会话在 22:16–22:18 真的执行了一个 2 分钟回合（与 `events_appended_since_start=6`、`model_calls_total=0` 矛盾即证）。

---

## 6. 主因与放大因素（清晰归因）

### 主因（P0，解释"重放当 live"与 ring 爆炸）

1. **内核 tail 语义缺口**：`tail=1` 依赖 `event_tail_cursors_snapshot`，而该快照取自 shard 内存驻留会话（冷启动为空）；返回空/无 head 时未 fail-closed，`default_after=-1` 使后续 discovery 到的所有历史会话被从 seq 0 全量重放（`http_api.py:2546-2556`、`router.py:4010-4036`、`router.py:4235-4262/4388-4396`、`execution.py:8008-8017`）。`X-Eureka-Sse-Cursor-Mode` 仍标 `tail`，下游无从察觉。
2. **无 replay 标记 + 到达时刻覆盖原时间**：桥/blackbox 消费链路把重放帧按当前时间入流（`blackbox/index.ts:346-349`；`orchestrator.ts:833-934`），制造"真活动"错觉。

### 放大因素

1. 桥 task 合成器对重放 `session.created` 重合成 `subagent-start`×18（`u0_http_bridge.py:12435-12446`、`u0_task_subagent_synthesizer.py:201-218,297-339`）。
2. 桥 terminal 泵 `subscribe()` 向每个新 SSE 订阅者重放缓存 terminal 帧（`u0_http_bridge.py:7634-7650`），叠加 BP3 canonical/legacy 双帧（`terminalCanonicalEmitted=20`、`terminalLegacyEdgeEmitted=20`，`raw/bridge_healthz.json`）。
3. 桥 `/state` 兼容适配每次轮询回放 terminal 事件（问题 1；`u0_kernel_adapter.py:6010-6051,5689-5703`）。
4. Cherry coordinator 恢复期状态差分产生 coordinator running/succeeded 假迁移（`blackbox/index.ts:226`、`orchestrator.ts:1952`；B 线范围）。
5. 内核启动孤儿对账写 2 条 `terminal(interrupted,resumable=true)`（正常设计），但与重放叠加放大了"中断/可续/终止"状态噪声；自动续跑器若未来触发还会追加 `[续跑]` prompt。

---

## 7. 最小修复建议（含生效是否需重启）

| 优先级 | 修复 | 位置 | 生效条件 |
|---|---|---|---|
| P0 | 内核 `tail=1` 改为 fail-closed + 用 durable head 建游标：`event_tail_cursors_snapshot` 不能只依赖 shard 内存 `/session`；应直接从事件账本/读模型枚举已知会话 head（或 discovery 为空但账本非空时返回 `EUREKA_NOT_READY`，禁止 `floor=-1` 静默全量）；`_serve_sse` tail 分支对空快照不得回落全量 | `session/execution.py:8008-8017`、`session/router.py:4010-4036`、`session/http_api.py:695-716,2546-2556`、`session/router.py:4235-4262` | **需重启内核**（shard+router 进程） |
| P0（防御层/最快） | 桥建立内核全局 SSE 时校验响应头 `X-Eureka-Sse-Cursor-Mode`；若请求 `tail=1` 但收到非 `tail` 或首个历史批次明显早于建连时刻，则拒绝并把流标为 replay 降级；对 `_NativeMappedEventStream` 读 raw `appended_at_ms`，给派生帧加 `replayed`/原始时间字段 | `u0_http_bridge.py:6563-6579,6318-6383,12447-12484` | **需重启桥**（不重启内核；对 22:16 现场只能防复发，不能修正已产生 ring） |
| P0/P1 | 桥 task 合成器忽略历史/重放 birth：仅对"建连后新增且 appended_at_ms 接近现在"的 `session.created/updated` 合成 `subagent-start`；重启后的旧子会话不重发 `subagent-start` | `u0_task_subagent_synthesizer.py:201-218,297-339` + `u0_http_bridge.py:12435-12446` | **需重启桥** |
| P1 | blackbox/orchestrator 改用内核事件原始 `appended_at_ms`（或桥 replay 标记）作为 `atMs`；重放帧只入历史/导出，不参与 `stateTimeline`/`turnTrace`/`lifecycle` live 迁移；或对 `atMs` 明显早于进程启动的帧标 replay | `cherry-studio-v1.9/src/main/services/blackbox/index.ts:296-349`、`orchestrator.ts:833-934,1100-1104,960-966`；`@eureka/blackbox` 需重建 dist | **需 Cherry 主进程重建/重启应用**（不重启内核） |
| P1 | bridge terminal 泵 `subscribe()` 重放缓存帧时打 `replayed:true`（或仅在订阅者显式请求历史时重放），避免新订阅者把旧 terminal 当 live | `u0_http_bridge.py:7634-7650` | **需重启桥** |
| P2 | `/state` 轮询兼容路径缓存 terminal 事件（按 `session_id+terminal_event_id`），或内核 `/session/{sid}/state` 输出带 native markers 的 `SessionStateView`（消除每 6s 一次 `after_seq=seq-1` 回放） | `u0_kernel_adapter.py:6010-6051,5689-5703` 或 `session/http_api.py` `/state` 出口 | 桥方案需重启桥；内核方案需重启内核 |
| P2 | 若产品不希望重启自动续跑：显式 `EUREKA_AUTO_RESUME_INTERRUPTED=0` 或续跑门控到用户操作；并在 shard `/api/health` add-only 暴露 resume 计数（便于下次归因） | `session/execution.py:384-393,7412-7466`；healthz 计数 | 环境开关需重启内核；healthz 计数需内核重启 |

> 注：以上均为建议，未改任何源码/配置；按 BASELINE 只读约束，仅写入本报告。

---

## 8. 证据缺口（未闭合项）

1. **22:16:15.679 内核 tail 快照内容无直接日志**：无法区分"discovery 返回 0 会话（shard `_sessions` 为空）"与"head 全为 -1"；两者同一代码分支同一后果。建议复现/下一次 restart 前在 shard/router 记录 `event_tail_cursors_snapshot()` 的 `len/heads`（或暴露 counter）。
2. **无 22:16:15–22:18:43 原始 SSE 帧抓包**：仅能由 blackbox `envelopeMetrics`/`aggregatedCount` 与内核 `events_appended_since_start=6` 推断全量重放；无逐帧 event_id/seq/appended_at_ms 与账本比对文件。
3. **shard 侧自动续跑内部状态不可见**：`resume_started_total/resume_skipped_total/resume_failed_total` 未出现在只读 `/api/health` counters；shard stdout/stderr 未捕获；shard 进程（PID 6896）启动时环境无法直接核验 → "为何未自动续跑"当前不可判定。
4. **`agents_db_readonly.json` 只读查询首轮失败**（`no such column: title`），未取到 sessions/session_messages 行；主会话首条指令异常/消息重复需 A/B 线用真实列复核 DB 行与顺序。
5. **Cherry 主进程对 `subagent-start`/`session.status` 重放的消费副作用**（ghost delegation、resumed subagent-start、renderer 委派块恢复）在本 C 线只有代码路径与时间线一致性，无 Cherry 侧逐帧日志/DB 快照闭环，属跨线（B/A）待验证。

---

## 9. 原始证据引用清单

- `test_reports/incident_20261217_restart_delegation/raw/session_main_state.json`、`raw/session_main.json`：主会话 terminal/interrupted/resumable/seq=2627。
- `raw/session_status.json`：401 条状态快照；vuvcq `lifecycle=interrupted, terminal_resumable=true`。
- `raw/bridge_log_filtered.txt` 与原始 `modules/模块0_核适配层/data/logs/bridge.log:2366-2605`、`bridge.log.1:74407-74409,74414-74428,74796-75323`。
- `raw/ring_snapshot.json`：`meta.capturedAtMs=1797517443082`；`envelopeMetrics.byteMetric.byType`；`eventTail.{aggregatedCount,droppedCount,suppressedCount}`；`stateTimeline.transitions(101)`；`turnTrace.turns(20)`；`chainLine`；`delegation.sampledFrom/session statuses`；`tree.nodes(64)`。
- `raw/bridge_healthz.json`：`terminalNativeFrames=50`、`terminalCanonicalEmitted=20`、`terminalLegacyEdgeEmitted=20`、`terminalPumpCursorModes={"tail":1}`、`terminalPumpConnects=1`、`terminalPumpReconnects=4`。
- 只读 HTTP GET 复验（2026-12-17 22:3x）：`:23336/session/{sid}/state`、`:23336/session/{sid}`、`:23336/api/event?session_id=...&after_seq=2626|318`（带超时读到首帧即断）、`:23336/api/health`、`:6822/api/health`、`:8770/api/session/{sid}/state`、`:23336/session?limit=...`。
- 代码行号已随各条结论标注（`u0_kernel_adapter.py`、`u0_http_bridge.py`、`u0_task_subagent_synthesizer.py`、`session/http_api.py`、`session/router.py`、`session/execution.py`、`session/server.py`、`event/store.py`、`cherry-studio-v1.9/src/main/services/blackbox/index.ts`、`modules/模块10_黑盒真相感知/src/collector/orchestrator.ts`）。
