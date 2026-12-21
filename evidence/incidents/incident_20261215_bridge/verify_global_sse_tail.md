---
title: "独立复核：桥全局 SSE 尾随修复（verify_global_sse_tail）"
timestamp: "2026-12-15 23:40:00"
reviewer: "leaf V-A (独立复核叶；未采信实现者自述)"
scope:
  - "modules/模块0_核适配层/u0_http_bridge.py"
  - "modules/模块0_核适配层/u0_kernel_adapter.py"
  - "modules/模块i_EurekaProkaryon/session/http_api.py"
  - "modules/模块i_EurekaProkaryon/session/router.py"
  - "modules/模块0_核适配层/test_bridge_global_sse_tail.py"
verdict: "ROUND3 PASS（条件）：RR1/RR2 已修实证 PASS；R1+叶C 契约实证 PASS；可进入主线程重建 Cherry out + 冷启动/重连活测（保留 writer-buffer ack、治理帧 id、out 未重建等残余）"
round1_verdict: "FAIL (core cold path PASS; 2 个修复声明内 FAIL + 2 个 GAP)"
round2_verdict: "条件性 PASS：FAIL-400/GAP-W/GAP-L/R2 PASS；R1 prelude 重复 + 无 header race 未闭合，R1 需叶 C + 桥侧修复"
round2_timestamp: "2026-12-16 00:10:00"
round3_timestamp: "2026-12-16 00:45:00"
---

# 独立复核报告：桥全局 SSE 尾随修复

> 一句话结论：**事故核心路径（桥全局 `/api/event` 冷启动不走 legacy compat-full、20k 历史不回放、新事件/新会话 <1s 到达、下游形状兼容 Cherry）已实证 PASS；但修复声明的两个关键重连语义实测 FAIL（HTTP 400 锚点回落 tail 未发生，重试 3 次耗尽即终止；共享 live 游标跨会话断窗丢事件），且 warm coalescer 下 `tail=1` 会被历史拖住不达 live（GAP）。不能直接进入主线程重建/活测，需先修 P1 项或由人类显式接受残余。**
>
> 复核结论分解：**FAIL（有条件）**——核心冷启动修复 PASS；重连/混合路径存在确认缺陷。
> 证据路径：本报告 `test_reports/incident_20261215_bridge/verify_global_sse_tail.md`；独立脚本 `C:\Users\jopsa\AppData\Local\Temp\opencode\leaf_va_verify.py`；机读结果 `C:\Users\jopsa\AppData\Local\Temp\opencode\leaf_va_verify_result.json`（关键数据已在正文摘录，可独立复算）。

---

## 0. 被复核对象与一致性

| 文件 | 声明 sha 前12 | 实测 sha 前12 | mtime | 结论 |
|---|---|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `E6C9AD17DAAD` | `E6C9AD17DAAD` | 2026-12-15 22:14:02 | 一致 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `7D4CEBE4E152` | `7D4CEBE4E152` | 2026-12-15 22:15:45 | 一致 |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | `C8CFDD23E33F` | `C8CFDD23E33F` | 2026-12-15 22:17:18 | 一致 |
| `modules/模块i_EurekaProkaryon/session/router.py` | `99DE67C8311D` | `99DE67C8311D` | 2026-12-15 22:01:04 | 一致 |
| `modules/模块0_核适配层/test_bridge_global_sse_tail.py` | `D6DF74240ECD` | `D6DF74240ECD` | 2026-12-15 22:21:19 | 一致 |

- 复核前后两次哈希一致 → **未被 anyaforger 并发覆盖**。
- 保护面：`public/**` 无 21:00 后修改；`.eureka/**` 仅 `sessions.index.db-wal` 运行期 wal 于 21:02 触碰（非人工改动，属活栈运行副产物）。目标改动均在 `modules/**` 与 `.trae/documents/**`，未发现 `public/**` / `.trae/rules/**` 违规改动。
- 活栈进程：`PID 44772/40792` 仍在，StartTime 分别为 20:56:01 / 20:56:12（早于修复时间，未被重启/杀）；复核全程未触碰。复核结束 `avail=7628MB`（>6144 硬门）。

---

## 1. 逐项验证（必须验证点）

### 1.1 代码审计 —— 核心路径 PASS；重连路径发现 2 个 FAIL

| 审计点 | 结论 | 证据 |
|---|---|---|
| 全局 `/api/event` 无 session_id/after_seq 不再调用 legacy `/event` | **PASS** | `u0_http_bridge.py:5855-5871` `connect_event_stream` 调 `_kernel_cfg.connect_native_event_stream(..., tail=(not last_event_id))`；`_handle_sse`（10987-10992）无 after_seq/Last-Event-ID 时走 `_sse_flow`，`_sse_flow:11258` 用该函数；旧 compat 仅保留在单会话重放路径 `_native_sse_session_flow:11034`。独立冷连接对 fake port 的 `fetch_events` 日志：`full_scan_calls_for_SA=[]`。 |
| tail 冷启动不做 O(历史) 回放/扫描 | **PASS** | `http_api.py:2426-2436` 取 `_sse_tail_cursors_snapshot`（669-738 → `RouterService.event_tail_cursors_snapshot`，router.py:3721-3747 仅 `discover_shard_sessions(force=True)` + 每会话 `_port_latest_event` → gateway `/internal/event/head` O(1)）；coalesced 冷启动 `router.py:3811-3829` 用显式游标 seed 共享 cursor/floor。实测 20k 历史：冷连接 0 帧；无 `fetch_events(session_id=SA, after_seq=-1)` 调用；`latest_event` 仅 1 次。 |
| head 快照/种子线程安全 | **PASS（附注）** | `RouterService.resolve_event_cursor`/快照读 `_meta` 有 `_lock`；`app._sse_live_cursors` 有 `_sse_live_lock`（http_api.py:991-1009）；`router._seed_global_cursors_from_clients` 持 `_global_state_lock`（3989-3999）。附注：`_seed_global_cursors_from_clients` 仅在 `_global_refresh_rounds==0` 调用（3813-3816），见 §1.1-GAP-W。 |
| 新会话在连上后创建的事件从 seq 0 到达 | **PASS** | 内核侧 case1：新 aggregate `SESSION_C` seq 0/1/2 全到（`session.created`/`message.user`/`session.terminal`）；桥侧 case2：新 `SESSION_B` seq 0/1/2/3 全到（`session.created`/`message.user`/`part.text`/`session.idle`+additive `terminal` confirmed）。 |
| 连接时已有会话之后的新事件不丢 | **PASS** | 内核 case1 live 0.003s；桥 case2 live 0.03s（阈值 <1s）。 |
| `after_seq`/`Last-Event-ID`/`tail=1` 组合与异常输入语义 | **PARTIAL（PASS 语义明确 / 有 1 项 FAIL + 2 项 minor）** | 见 §1.2 case3/case4：`after_seq` 优先于 `tail=1`（mode=after-seq，从 seq1 起）；`Last-Event-ID` 优先；未知锚点内核 400（显式）；`after_seq=abc` 400；`tail=0` 冷内核 full（保留 legacy 语义）；`session_id+tail=1` 走 session 路径（mode=session）；minor：`tail=banana` 不报 400（按 false 处理，冷内核会退 full），`after_seq=-2` 全局不拒绝（按全量处理）。**FAIL**：桥主全局流对 400 锚点失效不回落 tail，见 §1.2 case4。 |
| 重连不丢断窗且不重放历史 | **FAIL（多连接场景）/ 单连接 PASS** | 单连接内核 Last-Event-ID 断窗补齐 + 新 aggregate 从 0 送达 PASS（case3：`during-gap` 与 `session.created` 均到达，无 `hist-` 泄漏）。多连接（生产常态：桥主全局流 + 终端泵各一条内核 SSE）时，非锚点会话断窗事件被共享 `app._sse_live_cursors` 跳过，实测 `c3_got_B1_gap=false`（case6）。见 §1.1-GAP-L。 |
| 下游帧形状与 Cherry 兼容 | **PASS** | `map_native_event_row`（u0_kernel_adapter.py:4017-4062）复用 `_normalize_event` + `_map_v1_event`；实测桥下游 `message.user` 帧含 `id/type/data/sessionID/seq/appended_at_ms/durable`，`data.sessionID` 存在；完整 V2 terminal 正确映射为 `session.idle` + additive `terminal`（confirmed=true，terminal_event_id/seq/reason 等全）。Cherry `KernelEvent {id,type,data,sessionID,[key]}`（EurekaAgentService.ts:392-398）与 `fieldOf`（478-483，data 优先、顶层回退）兼容；新增顶层/额外字段为 additive。`decodeSubagentSseFrame`（4690-4705）只需 `data:` 行 JSON，新帧满足。 |
| 单会话 `/api/event?session_id&after_seq` 语义 | **PASS（功能）/ 残余性能风险** | 桥 case3：`?session_id=SD&after_seq=-1` 返回 seq [0,1,2,3,4] 文本 d-0..d-4，顺序正确；`after_seq` 缺洞/重复/未知锚点 409/400 原有测试通过（`test_u0_bridge_terminal_routes.py` SSE 段）。但上游仍走 legacy `connect_event_stream()` → 内核 `/event` compat-full（`u0_http_bridge.py:11034`），见 §4 残余 R2。 |
| `/api/event` 无 tail 普通全局兼容；`/event` legacy compat 保留 | **PASS** | 内核 `/event` 仍 `compat-full`：实测首帧 `server.connected` 后为 `hist-0`（case3）；bridge 独立 socket 的 `/event` 仍被 test 断言存在。内核无 tail 全局 `/api/event` 冷内核 mode=full 保留；`tail=0` 实测 mode=full、首帧 `hist-0`。 |
| `_NativeTerminalPump` / blackbox/health 探针受影响 | **PASS（功能）** | 泵首次连接改 `tail=1`（`u0_http_bridge.py:7114-7116`）、断窗 `_backfill_gaps` 保留；`test_r15_native_terminal.py` 16 passed、`test_r15_native_pump_reconnect.py` 9 passed。`f34_hang_guard.py:1257-1260` 已显式以 HTTP 200 为 ready（不依赖 `server.connected`），无首帧依赖；`_native_sse_session_flow` 与 CUI 使用 session 路径时行为见残余 R2。 |
| 被适配既有测试是否被削弱 | **未发现削弱（详见 §3）** | mock 改为同时服务原生 `/api/event`，断言保留/等效；`test_r15_native_terminal.py:347-351,376-379` 新增 0.25s 时序等待属测试时序脚手架，非断言弱化；`test_u0_bridge_sse_pool.py:176-178` 关闭共享泵做隔离不弱化被试语义。 |

#### GAP-W（warm coalescer 高游标饥饿）— 确认 FAIL/GAP

- 代码：`router.py:3813-3816` 仅在 `_global_refresh_rounds == 0` 时把调用方显式高游标写入共享 `_global_cursor/_global_floor`。当共享刷新器已被任一旧调用（典型：**单会话重放路径 `u0_http_bridge.py:11034` 仍打开内核 legacy `/event` compat**，其首次 `fetch_events_multi({}, default_after=-1)` 会把 rounds 置为 1 并从历史 seq 0 起爬）预热后，新 `tail=1` 连接不再 seed；该连接 `cursors[SA]=head=19999` 但共享缓冲只有旧行（≤cursor），`after+1 < floor` 不成立 → 不触发 backfill；新事件必须等 poller 从历史 cursor 逐轮爬到 head 才进缓冲。
- 独立实测（case5，20k 历史，env `EUREKA_ROUTER_GLOBAL_BUFFER_MAX=64` 以放大效应）：warm 后 `rounds=3, cursor_A=191`；`tail=1` 连接 mode=tail、无历史帧，但 append 新事件 `warm-live` 后 **3.0s 超时未送达**（`new_event_delivered=false`）；3.78s 后 `cursor_A_end=3839`（距 20000 仍远）。
- 影响：默认 `max_per_session=2048/50ms`，2.23GB 历史规模下等待仍为分钟级；触发现实路径存在（单会话 replay / compat 探针后，主全局流重连）。**新测试未覆盖 warm 状态**。

#### GAP-L（共享 live 游标跨会话断窗丢失）— 确认 FAIL/GAP

- 代码：`http_api.py:2401-2421` 全局 `Last-Event-ID` 重连 `seed = app.sse_live_cursors_snapshot()` 对所有会话作为 cursor，仅 `multi_cursors[anchor_sid] = anchor_seq` 钉死锚点会话；而 `_sse_live_cursor_advance`（1002-1005）是**跨连接共享**的全局 map。生产桥恒有第二条内核 SSE（`_NativeTerminalPump`，`u0_http_bridge.py:7114`），它收到并推进的会话游标会污染主全局流重连的 seed。
- 独立实测（case6，两会话 A/B）：c1 收 A1 后断开；c2（模拟泵/第二连接）收 B1 并把 `app_live_cursors` 推到 A=5/B=5；c1 带 `Last-Event-ID=A1` 重连后，**断窗事件 B1 未送达**（`c3_got_B1_gap=false`），后续 B2 正常到达（`c3_got_B2_live=true`），无历史泄漏。根因 = 非锚点会话依赖共享游标已被他连接推进。
- 影响：多会话（含 subagent 子会话）在断窗期间的事件可能丢失；与「重连锚点断窗补齐」声明不符。

#### FAIL-400（桥主全局流 400 锚点回落 tail 失效）— 见 §1.2 case4

---

### 1.2 独立复现/对抗（自写临时脚本，非其测试）

脚本与结果：`C:\Users\jopsa\AppData\Local\Temp\opencode\leaf_va_verify.py` / `..._result.json`；独立实现的 `Port` 双（20k 历史、`fetch_events` 记录 `after_seq`、O(1) `latest_event/get_event`），进程内真实 `RouterService/http_api` + `bridge.create_bridge_server`，临时端口，finally 清理，无子进程弹窗，全程未触活栈。

**case1 内核 `tail=1` 冷启动（20k 历史）— PASS**
- status 200，`X-Eureka-Sse-Cursor-Mode=tail`；0.6s 内 0 帧（无历史）；对 SA 无 `after_seq=-1` fetch；`latest_calls=1`。
- 既有会话新事件送达 **0.003s**；新 aggregate seq 0/1/2（`session.created`/`message.user`/`session.terminal`）全部到达。

**case2 桥全局 `/api/event` 冷启动 + 新会话 + 下游重连 — PASS（核心）/ 残余语义**
- status 200；0.6s 内 0 帧；对 SA 无 `after_seq=-1` fetch；新事件送达 **0.03s**。
- 帧形状：`["appended_at_ms","data","durable","id","seq","sessionID","type"]`；`data.sessionID=SA`；`seq=20000`（顶层 additive）；与 Cherry `decodeFrame`/`fieldOf` 兼容。
- 新会话 SB 事件全到：`session.created`（seq0）→ `message.user`（seq1）→ `part.text`（seq2）→ `session.idle`（seq3，含完整 additive `terminal`：`status=confirmed, terminal_event_id=evt_bbbb_000003, seq=3, reason=completed, confirmed_at=…, scope/cascade`）；终端投影 fail-closed 行为自负测试亦覆盖。
- 下游 Cherry 无锚点重连（新 GET `/api/event`）：无历史帧；重连后新事件 `bridge-after-reconnect` 到达；但**断窗期间既有会话事件 `bridge-gap-event` 未送达**（`gap_event_delivered_on_downstream_reconnect=false`）——见 §4 残余 R1。

**case3 内核 Last-Event-ID / legacy / 单会话 / 组合 — PASS（除注明 minor）**
- 单连接重连：`c1_mode=tail`，无历史；带 `Last-Event-ID=anchor` 重连 mode=`last-event-id`；断窗 `during-gap` 与新会话 `session.created` 均到达；`c2_history_leak=false`。
- 未知锚点：`status=400`，body `{"code":"EUREKA_BAD_REQUEST","message":"Last-Event-ID 不存在于任何可发现聚合",...}`（显式，不静默 0 回放）。
- legacy `/event`：mode=`compat-full`，首帧 `server.connected`，第二帧 `message.user/hist-0`（历史回放保留）。
- 桥单会话 `?session_id=SD&after_seq=-1`：status 200，回收 seq `[0,1,2,3,4]`，文本 `d-0..d-4` 正确。
- 组合/边界：`tail=1&after_seq=0` → mode=`after-seq`，首条 seq=1（after_seq 优先）；`after_seq=abc` → 400；`after_seq=-2` → 200 mode=`after-seq`（未拒绝，minor）；`tail=banana` → 不拒绝（warm 内核 mode=tail；冷内核会 full，minor）；`session_id=A&tail=1` → mode=`session`，首条 seq=0（tail 被忽略，语义明确）；冷内核 `tail=0` → mode=`full`，首帧 `hist-0`（保留旧语义）。

**case4 上游 400 锚点失效回落 tail — FAIL（确认）**
- 脚本化内核：首连 tail=1 发 `evt_first` 后 EOF；任何带 `Last-Event-ID` 的请求显式返回 400；无锚点 tail=1 再发 `after-fallback`。桥全局客户端只收到 `["first"]`，**未收到 `after-fallback`**。
- 内核收到请求序列：`/api/event?tail=1`(无锚) → `/api/event`(leid=`evt_first`) ×3，随后日志 `[WARN] SSE 桥接流终止（断流重连 3 次耗尽）`，下游挂起的 SSE 结束。另观测到 3 次 `StreamConsumed` 警告。
- 根因（`u0_http_bridge.py:11350-11383`）：
  1. `connect_event_stream(last_event_id=anchor)` 抛 `KernelConnectionError("…HTTP 400…")` 时 catch 设 `anchor=None` 后直接 `continue`，**未更新 `handle`**；下一轮 `_stream_events(handle, …)` 复用已 aclose/已消费的旧 handle → `StreamConsumed`（`kernel_error`），白耗 retry。
  2. 循环顶部 `new_anchor = getattr(handle, "last_seen_event_id", None)`（11353-11355）读取的仍是旧 handle 的 `evt_first`，**把刚清空的 anchor 重新装回**，导致 3 次重试都携带同一失效锚点。
  3. 最终 `retries > MAX_RECONNECT_ATTEMPTS` 直接 `return`（11361-11363），违反「400 锚点失效回落 tail 续接、不得从 0 回放」声明。
- 影响的声称点：背景修复声明「重连带 `Last-Event-ID`（400 回落 tail）」、变更档 §5.1/§七 第 2 项。新测试 `test_bridge_global_sse_tail.py:520-527` 的脚本内核**未覆盖 400 分支**（只测了 `evt_A` 正常续接）。

**case5 warm coalescer 高游标饥饿 — FAIL（确认）**
- 见 §1.1-GAP-W 实测数据；新事件 3s 未达，共享 cursor 仅爬到 3839/20000。

**case6 共享 live 游标跨会话断窗 — FAIL（确认）**
- 见 §1.1-GAP-L 实测数据；`app_live_cursors_after_c2={A:5,B:5}`；c3 锚点 A 只收到 `["B2-live"]`，缺 `B1-gap`。

### 1.3 独立重跑测试（非改 / 改写测试）

| 套件 | 结果 | 说明 |
|---|---|---|
| `modules/模块0_核适配层/test_bridge_global_sse_tail.py` | **5 passed**（8.62s） | 与修复声明一致；但未覆盖 400 回落 / warm coalescer / 多连接共享游标 / 下游断窗。 |
| `session/test_compat_opencode.py` + `session/test_r15_e9_sse_longconn.py` + `wire/test_wire.py` + `event/test_event.py` | **57 passed**（10.28s） | 内核回归全绿。 |
| 6 个被适配测试（`test_u0_bridge_sse_pool.py` / `test_u0_http_bridge.py` / `test_u0_bridge_compat_reconcile.py` / `test_u0_bridge_terminal_projection.py` / `test_u0_bridge_terminal_routes.py` / `test_r15_native_terminal.py`） | **192 passed, 6 failed**（127.96s） | 6 失败全部为修复声明已列的基线/环境项：`TestHealthzB7Contract` 5 项（httpx 读系统代理返回空体）——单独撤代理/设 `NO_PROXY=127.0.0.1,localhost` 后该用例 **1 passed** 复证；`test_u0_bridge_terminal_routes::test_green_no_bridge_aggregation_or_aep` 1 项（`/api/session` 已被并发新增代理，返回 200 vs 旧断言 404）。 |
| `test_r15_native_terminal.py` 单跑 | **16 passed**（6.27s） | 适配后 0.25s 窗口下稳定通过。 |
| `test_r15_native_pump_reconnect.py` | **9 passed**（18.26s） | 终端泵重连未回归。 |

---

## 2. 并发/边界

- 文件 sha 前后一致（见 §0），复核期间无 anyaforger 覆盖。
- 保护面：`public/**` 无改动；`.eureka/**` 仅运行期 wal；目标文件均不在保护面。未写入任何产品代码；仅写本报告与系统临时目录脚本/结果。
- 活栈 PID 44772/40792 复核前后均存活、StartTime 20:56 未变；未重启/未杀、未连接其端口。复核结束后系统 `avail=7628MB`。

---

## 3. 被修改测试审查（具体 file:line 与风险）

| 文件 | 改动性质（依现状/变更档对照） | 弱化判定与风险 |
|---|---|---|
| `test_bridge_global_sse_tail.py`（新增） | 5 用例：内核 tail/Last-Event-ID、桥集成、legacy 反事实、桥重连（脚本核正常锚点） | 断言实质有效（含旧路径 RED 对照）。**盲区**：未测 400 回落、warm coalescer、多连接共享游标、下游 Cherry 无锚重连断窗、>1 并发全局连接。 |
| `test_u0_http_bridge.py` | 162-177 新增 `_raw_native_rows` 把 mock 旧帧转原生 durable 行；184-196 `/event` 与 `/api/event` 分流；其余断言 391-445/1530+ 保留 | 断言强度未降（仍校验 type/delta/id/finish/sessionIDs）；但 mock `/api/event` 返回的是由旧帧机械转换的行，`seq` 按 index 填充，不模拟真实 seq 语义；无独立产品缺陷。 |
| `test_u0_bridge_compat_reconcile.py` | 327-343 `/api/event` 直接下发 `live_events`（v1 `{properties}` 形状，经 `map_native_event_row:4028-4034` 兼容分支）；断言 536-585 完整保留 | 未弱化；但该文件经混合形状分支而非原生 durable 行验证映射；原生行路径由新测试覆盖（可接受）。 |
| `test_u0_bridge_terminal_projection.py` / `test_u0_bridge_terminal_routes.py` | 295-299 / 230 等 fake `/api/event` 服务原生行或混合帧；`test_green_sse_global_replay_explicitly_unsupported`(873-888) 仍断言全局 Last-Event-ID→501 | 未弱化；既有断言行保留。注意 501 是桥下游语义（与上游重连 Last-Event-ID 是两回事；变更档未声称桥下游支持全局 Last-Event-ID）。 |
| `test_u0_bridge_sse_pool.py` | 91-115 mock 同时接受 `/event`、`/api/event`；176-178 `_native_pump=None` 隔离共享泵 | 隔离只移除额外上游连接，不断言降级；sse_active/池上限断言仍真实测量单客户端订阅；未弱化。 |
| `test_r15_native_terminal.py` | 341-379 fake `/api/event` 同时下发 `live_events` 原生行 + `native_rows`；**347-351 / 376-379 新增 `time.sleep(0.25)`** | 断言未弱化（canonical/legacy 各恰一次、无重复、计数、instrument self-check 全保留）；0.25s 为异步泵 ingest 窗口脚手架，风险是慢机上仍可能偶发时序红（不是掩盖产品缺陷），建议后续改为事件驱动等待而非固定 sleep。 |

结论：**未发现通过修改测试掩盖 bug 的弱化**；但测试覆盖面未覆盖本次复核发现的 3 个失败面（400、warm coalescer、多连接共享游标），故实现者「重连语义已闭合」的结论证据不足。

---

## 4. 残余判定与风险清单

| # | 残余/风险 | 级别 | 依据/建议 |
|---|---|---|---|
| R1 | **下游 Cherry 重连无锚点丢断窗事件**：`GlobalEventStream.ts:237` 仅 `fetch GET /api/event`，无 Last-Event-ID；桥以 `tail=1` 连接，已有会话断窗期间事件被 head 快照跳过（实测 case2 `gap_event_delivered_on_downstream_reconnect=false`）。旧 compat-full 重连会通过回放补上（代价 2.23GB）。 | 高（语义变更需裁决） | 需确认 Cherry 侧是否有终态/历史重拉兜底（B7/会话重载/终端泵缓存）覆盖 chunk 缺失；建议主线程活测断网重连；若要保留断窗补齐，需 Cherry 携带游标或桥侧持久 cursor/短期缓冲。 |
| R2 | **单会话 SSE 路径仍开 legacy `/event` compat-full**：`u0_http_bridge.py:11032-11034` 的 `handle = connect_event_stream()` 对内核 `/event` compat-full 建连，历史须全量流过内核→桥再被 session 过滤；2.23GB 下仍 CPU/带宽重且可能推迟该连接 live 事件；同时是 GAP-W 的现实触发源。 | 高（残余性能/饥饿） | 功能验证通过（小历史）；建议单会话 live 也切内核原生 `/api/event?session_id=`（并保留原重放校验），或至少避免打开全局 compat 流。 |
| R3 | **核重启窗口新建会话丢早期事件**（变更档自述） | 中 | 重连无 seed 时用 head 快照兜底，若新会话在重启窗口创建则早期事件可能被跳过；无锚点下游重连同样存在。 |
| R4 | **全局每下游连接一条上游流**：`_sse_flow` 每客户端各建一条内核 `/api/event`，多下游订阅者 N 倍上游扇出（终端泵另共享 1 条）。 | 中 | 变更档已列；单实例 Cherry 目前 1 下游，可接受；高并发需合并泵。 |
| R5 | **共享 live 游标跨连接污染（GAP-L）与 400 回落失败（FAIL-400）** | **高（确认缺陷）** | 必须修：kernel live cursor 改为 per-connection 或重连锚点覆盖全会话；bridge 重连失败处理改结构（失败时不重入旧 handle、清 anchor 后直接建新连接/回落 tail）。 |
| R6 | **warm coalescer 高游标饥饿（GAP-W）** | **高（确认缺陷）** | 建议 `_fetch_events_multi_coalesced` 每次收到显式高游标时都对齐 shared cursor/floor（不只冷启动），并让 tail 连接绕过或立即拉齐 live 事件。 |
| R7 | healthz/blackbox/探针首帧语义变化 | 低-中 | 桥全局流不再下发 legacy 的 `server.connected` 首帧；`f34_hang_guard` 已按 HTTP 200 ready 处理；若其他黑盒探针等首帧需核查（CUI producer 无 session 时凭 live 事件工作）。 |
| R8 | 参数边界 minor | 低 | `tail=banana` 不拒绝（冷内核回 full）；全局 `after_seq=-2` 不拒绝；`tail=1` 与 `after_seq` 组合静默取 after_seq；建议显式 400/文档化。 |

---

## 5. 是否可进入主线程重建/活测

**不建议直接进入。** 核心事故路径已可证明修复有效（冷启动 0 历史回放、实时 <0.1s、新会话/终态到达、下游兼容），但：

1. **必修 P1**：FAIL-400（`u0_http_bridge.py:11350-11383`）——否则核重启/锚点失效时桥全局流断流重连耗尽；修法明确且小（重连失败分支不要复用已消费 handle；重连前不再从失败旧 handle 重读 `last_seen_event_id`；清 anchor 后直接发起无锚 `connect_event_stream()` 即 tail；并补 400 红先证测试）。
2. **必修/或人类裁决 P1**：GAP-W（`router.py:3813-3816`）与 GAP-L（`http_api.py:2401-2421`）——否则混合路径（单会话 replay 后、终端泵并存时）仍会卡或丢事件。
3. R1/R2 需主线程与人类裁决是否接受为残余；活测时需覆盖「Cherry 断网重连」与「单会话 replay + 全局流并发」。

修复上述 P1（至少 FAIL-400 + GAP-W）并补对应红先证测试后，可再进入主线程重建/活测；核心冷启动实现无需回滚。

---

# 第二轮复核（返修轮；2026-12-16 00:10）

> 说明：以上 §0–§5 为第一轮原文留档，不删改；本节为返修轮独立复核结论。已读 `.trae/documents/20261215_模块0_桥全局事件流尾随修复.md` 第八章与 `rework_20261215/rework_verification.md`；不采信其自述，独立写脚本并重跑。

## R2.0 被复核对象与一致性

| 文件 | 任务给定/变更档 sha 前12 | 实测 sha 前12 | mtime | 结论 |
|---|---|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `b148d79ba1c4` | `B148D79BA1C4` | 2026-12-15 23:26:13 | 一致 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `1ccdede01b27` | `1CCDEDE01B27` | 2026-12-15 23:25:56 | 一致 |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | `d60f5ab76dd3` | `D60F5AB76DD3` | 2026-12-15 23:01:19 | 一致 |
| `modules/模块i_EurekaProkaryon/session/router.py` | `3b692382091c` | `3B692382091C` | 2026-12-15 23:04:49 | 一致 |
| `modules/模块0_核适配层/test_bridge_global_sse_tail.py` | `d0385be2b632` | `D0385BE2B632` | 2026-12-15 23:31:13 | 一致 |
| `cherry-studio-v1.9/.../GlobalEventStream.ts` | 声明未改 | `0D03509F0179` | 2026-12-07 16:41:10 | 未改（无 Last-Event-ID） |

- 复核前后目标文件 sha 一致；本轮未被 anyaforger 覆盖。复核全程未写产品代码、未碰活栈 PID 44772/40792（仍在，StartTime 20:56 未变）；复核后 `avail=10152MB`。目标文件不在保护面；`public/**` 无本轮写入；`.eureka/.anchors/**` 在 23:11–23:14 有 `anyaforger-full-wiring` 治理更新（其他工作面，非本修复叶目标文件，也非本次复核所写）。
- 独立证据目录：`test_reports/incident_20261215_bridge/rework_20261215/leaf_va_round2.py` + `leaf_va_round2_case1..9.json`、`leaf_va_dup.py`/`leaf_va_dup_result.txt`、`leaf_va_race.py`/`leaf_va_race_result.txt`（均我方新增，未覆盖实现者文件）。测试均进程内临时端口/线程，finally 清理。

## R2.1 逐项复核结果

| # | 返修点 | 结论 | 独立证据与判读 |
|---|---|---|---|
| 1 | **FAIL-400 重连** | **PASS** | `leaf_va_round2_case4.json`（独立脚本、独立脚本化核）：HTTP 400 锚点失效请求序列严格为 `tail=1(无leid) → /api/event(leid=evt_first, 400) → tail=1(无leid)`，收到 `["first","after-fallback"]`；`stream_consumed_warn=0`；失效锚点只出现 1 次；无死循环/无旧句柄回灌。代码 `u0_http_bridge.py:11573-11639`：外层旧 handle 先显式 `aclose()` 并置 None，内层重试循环不重回 `_stream_events`；`KernelConnectionError` 中仅 `"HTTP 400"` 且 `anchor` 存在时清 anchor 并立即无锚重连（11620-11629）。**负向对照**：HTTP 503 时保持同锚重试（3 次后预算耗尽终止，不发无锚 tail），不把其他 4xx/5xx 误当锚点失效（case4 `http_503.requests` 3 个均带 leid，warning=重连 3 次耗尽）。 |
| 2 | **GAP-W warm coalescer** | **PASS** | `leaf_va_round2_case5.json`：20k 历史 A + 空 B，env buffer=64/50ms，先 legacy `/event` 预热（rounds=3, cursor_A=191）→ 新 `tail=1` 连接 mode=tail、0 历史；tail 时 floor_A=20000/cursor_A=19999；A 新事件 **0.046s**、B 新事件 **0.061s** 到达；另一低游标 legacy `/event` 仍拿到 `hist-0`（未被 floor 截断丢史）；结束时 buffer 每会话 ≤max（观测 0），`_global_cursor/_global_floor` keys=2 有界。代码 `router.py:4111-4177`：每次执行 seed，`_append_global` 丢弃 `<floor` 陈旧批且 `_global_cursor` 只进不退；并发写有 `_global_state_lock`；`_refresh_global_round_locked` 读 `_global_cursor` 虽未持该锁，但陈旧批次被 floor 过滤丢弃，实测无冲突。低游标连接按 `after+1<floor` 走单会话 backfill（3977-3981）保留历史语义。 |
| 3 | **GAP-L 共享 live 游标** | **PASS** | `leaf_va_round2_case6.json`：c2（模拟泵/另一连接）读走 B1 并把共享 `app.sse_live_cursors` 推到 A=5/B=5；c1 仅带 A1 锚点重连 → 收到 `["B1-gap","B2-live"]`，无 `hist-`（旧实现丢 B1）。同文件 tie-break 实测：`event_cursors_at_or_before` 对同 ms 多会话/前后锚点返回 `{A:0,B:0,C:0,D:-1}` 与预期逐项一致；缺 `appended_at_ms` 返回 None。代码 `http_api.py:2452-2491` 优先用 `event_cursor_row/event_cursors_at_or_before` 建 per-connection 游标；`router.py:3783-3879` 按 `(ms, aggregate_id, seq)` 二分。残余见 R2.4。 |
| 4 | **R2 全局/单会话 live 不碰 legacy `/event`** | **PASS** | `leaf_va_round2_case8.json`：单会话桥 `?session_id=SD&after_seq=-1` 返回 200、seq `[0,1,2,3,4]`、文本 `d-0..d-4`；`?session_id=SD` + `Last-Event-ID=evt_dddd_000002` 返回 `[3,4]`；spy `kernel.connect_event_stream` 全程 **0 次**；内核 `session_id+tail=1` → mode=`session-tail`、无历史、live **0.033s**；内核 session 无 tail → mode=`session` 首 seq=0（旧语义保留）；桥 `session_id+tail=1` → 200、无历史、live 到达。grep 确认 `u0_http_bridge.py` 无 `"/event"`/legacy adapter connect 调用（仅保留同名的桥原生 `connect_event_stream` 与 `_kernel_cfg.connect_native_event_stream`）；内核 `/event` 仍仅由路由 1790 行映射 `_serve_sse(opencode_compat=True)` 保留给外部 compat。单会话 live 段 `u0_http_bridge.py:11222-11223` 已用原生 `session_id+tail=1`。 |
| 5 | **R1 下游断窗（桥侧）** | **部分 PASS / 2 个新问题** | 显式 header 断窗：case3 → gap-h + 新 aggregate + live(0.042s)，无历史、0 legacy connect；无 header 同进程：case2 → gap-existing + 新 aggregate + live(0.083s)，无历史；桥未知锚点：case9 → 200、无历史、后续 live 到达（回落 tail 诚实）。**但**见 R2.2/R2.3：（a）prelude 会重复投递已送达的 mapped-seq 事件；（b）无 header 同进程重连存在旧连接读走 gap 后推进隐性锚点导致丢 gap 的 race。 |
| 6 | **输入校验** | **PASS（附 1 minor）** | `leaf_va_round2_case9.json`：内核 `tail=banana/after_seq=-2/after_seq=abc/session_id+tail=banana/session_id+after_seq=-2` 全 400；`tail=1&after_seq=0` → mode=after-seq、首 seq=1；`Last-Event-ID+tail=1` → mode=last-event-id、首 seq=3；桥 `tail=banana/after_seq=-2/after_seq=abc/session_id+tail=banana` 全 400；桥全局 `after_seq=0` → 501（显式 unsupported 保留）；桥 `tail=0` → 200 无历史（桥不提供冷 full，minor）；冷内核 `tail=0` → mode=full、首帧 `hist-0`。无 500/未捕获异常。 |
| 7 | **回归 / 测试完整性** | **PASS** | 新测试 **13 passed**（16.17s，独立重跑）；内核 7 文件 **102 passed**（24.50s）；桥核心 7 文件（含 `test_u0_http_bridge.py`，设 `NO_PROXY=127.0.0.1,localhost`）**206 passed, 1 failed**（唯一失败 `test_green_no_bridge_aggregation_or_aep`：并发 `/api/session` proxy 返回 200 vs 旧 404 断言，基线既有）。改写测试未削弱：`test_u0_bridge_terminal_routes.py:826-828` 加强为 `/event==0`、`:904-912` 全局 Last-Event-ID 断言 200（新契约）；`test_r15_native_terminal.py:386-389` 增 `api_second.wait` + `sleep(1.0)` 属时序脚手架（慢机风险，非断言弱化）；`test_u0_bridge_compat_reconcile.py` fake 双端适配但事件序列/字段断言（536-585）保持。新测试仍未覆盖 prelude 重复投递与无 header race。 |
| 8 | **残余** | 见 R2.4 | — |

## R2.2 新确认 FAIL：桥 prelude 重复投递已送达的 mapped-seq 事件（R1 回归）

- 独立复现：`leaf_va_dup.py` / `leaf_va_dup_result.txt`。桥全局 c1 依次收到 `message.user(evt_aaaaaa_000000)`、`session.status busy(…000001)`、`session.status idle(…000002)`；检查 server：`_global_sse_cursors={SA:0}`（仅推进到 seq 0），`_global_sse_last_event_id=evt_aaaaaa_000002`。随后新全局连接 c2 带 `Last-Event-ID=evt_aaaaaa_000002`（=最后已投递帧 id，即 Cherry 补丁将发送的值；也可由隐性续接触发）→ **c2 收到 `[evt_aaaaaa_000001, evt_aaaaaa_000002]`，`duplicate_prior_ids` 两项全是已送达事件**。
- 根因链（代码级）：
  1. `u0_http_bridge.py:11914-11915` 在映射后 `event` 上调 `_remember_global_event_cursor`；而 `_bp2_event_seq`（5767-5770）只读顶层 `seq`。
  2. `u0_kernel_adapter.py:3259-3261` `_mk_mapped_event` 丢顶层 `seq`；`session.status`（3990-3995）、`permission/question`、`message.part.*` 映射出的 `session.next.text/reasoning.delta`（`_map_part_delta:3524-3552`）等均无顶层 seq → `_global_sse_cursors` 严重滞后（只在透传事件/带 seq 的 terminal 帧推进）。
  3. `_global_resume_prelude`（`u0_http_bridge.py:5943-6001`）按滞后游标 `_tx_replay_raw_events(sid, cursor)` 重读，把已送达的 raw 行 prepend 到新 handle；`_NativeMappedEventStream._accept_raw`（5845-5861）只在新 handle 内按 raw event_id 去重，不排除 ≤锚点/上一连接已投递的行。
- 影响：映射事件（尤其流式 `session.next.text/reasoning.delta`、`session.status`、`permission.v2.asked`）在重连补偿时可能被重复投递；与「按 raw event_id 去重后先于 live 转发」声明不符（跨连接未去重）。**必须修**：per-session 游标应从 raw 流（如 handle.raw_cursors）记录，或 prelude 排除全局序 ≤ 锚点行的事件（并补 mapped delta/status 重连测试）。本项不阻断核心冷启动，但阻断「R1 断窗续接已闭合」结论。

## R2.3 新确认 GAP：无 header 同进程重连的隐性锚点 race（丢断窗事件）

- 独立复现：`leaf_va_race.py` / `leaf_va_race_result.txt`（三次时序）：
  - `wait0_after_close_0`（close→立即 append gap→立刻查）：`remembered_after_gap=anchor`，no-header 重连 `noheader_got_gap=true`；
  - `wait0_after_close_0_2`（close→append gap→等 0.2s 让旧桥流读到 gap）：`remembered_after_gap=evt_aaaaaa_000001`（=gap 本身），随后 **无 header 重连 `noheader_texts=[]` / `noheader_got_gap=false`**（丢掉 gap）；同一场景 **带 `Last-Event-ID=anchor` 的显式 header 重连 `header_got_gap=true`**；
  - `wait1_after_close_0_2`（等待 >1s 让旧桥检测断开后再 append）：`remembered=anchor`，no-header 正确补 gap。
- 根因：`_stream_events_with_reconnect`（`u0_http_bridge.py:11589-11596`）记录 `_global_sse_last_event_id` 以及 `_remember_global_event_cursor`（11870-11915）都在**上游读/处理时**推进，不是下游送达时；旧下游连接刚断（桥尚未探测到 EOF）时，旧桥流仍可能把断窗首事件读入并推进隐性锚点；新无 header 连接 `_sse_flow:11453-11463` 用该已推进锚点作为 effective_anchor，从而跳过该事件。Cherry 现状（`GlobalEventStream.ts:237` 不带头）正好走无 header，重连延迟 1s 窗口内可复现；带显式 header（叶 C 补丁）不受此 race 影响。
- 结论：桥侧隐性续接只能算「同进程有竞态、非可靠」；**跨桥重启 + 无 header 可靠续接必须依赖叶 C 的 Cherry `Last-Event-ID` 改动**；且即便有叶 C，R2.2 prelude 重复也必须先修（否则 header==remembered 时重复，header!=remembered 时不走 prelude、靠内核锚点正确）。另：R2.2/R2.3 叠加意味着当前 R1 尚不能宣布闭合。

## R2.4 残余（第二轮更新）

| # | 残余 | 级别 | 说明 |
|---|---|---|---|
| RR1 | 桥 prelude 重复投递（R2.2） | **高（确认缺陷）** | 修 mapped 事件 seq 记录或 prelude 锚点过滤；补测试。 |
| RR2 | 无 header 同进程隐性续接 race（R2.3） | **高（确认 GAP）** | 显式 header 可规避；需叶 C 或改为送达后游标/慢窗口。 |
| RR3 | R1 与叶 C 依赖 | **高（结论依赖）** | 跨桥重启/跨实例可靠续接必须由 Cherry 带 `Last-Event-ID`；叶 C 最小补丁契约（文档 §8.4）与桥实现核对：GET `/api/event` 支持 header 返回 200（未知锚点自动无锚 tail）、下游帧均有顶层 `id`（`_remember_global_event_cursor`/`_forms` 注入 + `_bp2_sse_frame` 单会话有 `id:`；case2/3/7 实证），Cherry `decodeFrame` JSON.parse 可容忍 additive `id`（`GlobalEventStream.ts:285` + `EurekaAgentService.ts:4690-4705` 读 `data:` 行）。**故：R1 闭环 = 桥侧修 RR1 + 叶 C 携带 Last-Event-ID；仅桥侧不够。** |
| RR4 | 心跳/idle 解耦 | PASS（附注） | `_tx_replay_raw_events`（adapter 4578-4680）支持 `client/idle_s`，心跳行不刷新业务 idle（4645-4648）；独立实测 hb=300ms 与 hb=2000ms 单会话 replay 均在 ~2.4–2.6s 返回 5 帧无挂死（旧实现心跳高频会拖到超时）；terminal replay 相关回归 206 passed。注：单会话 replay 响应头仍有 ~2.4s 固定耗时（非本轮回归；与旧 `/event` 头延迟同量级），未修。 |
| RR5 | 单会话 replay >5000 行上限 | 中 | `_tx_replay_raw_events` `_TERMINAL_REPLAY_MAX_EVENTS=5000`；超限显式 503 TX_UNAVAILABLE（不静默），为既有边界；`after_seq=-1` 对 >5000 历史会话不可全量重放（既有）。 |
| RR6 | event_cursors_at_or_before 假设与旧端口兜底 | 中 | 依赖每会话 seq 连续/`appended_at_ms` 单调；缺失 `appended_at_ms` 返回 None → 回落共享 live seed（旧 GAP-L 可能复现，仅老内核/无 get_event 端口）；每连接 O(S log N) 次上游读，会话多时需观察性能。 |
| RR7 | 隐性游标/预读有界与长闲置 | 中 | 桥内存 `_global_sse_last_event_id/_global_sse_cursors` 进程内、≤4096 会话；桥长闲置后新无 header 连接会按旧锚点补自上次全局流转的所有事件（非 0 回放但可能大量）；桥重启即失效。 |
| RR8 | 治理注入帧无 `id` | 低-中 | `_pending_governance_events`（11686-11689）/`_sse_bus_publish` 帧不带 id；若 Cherry 以最后帧 id 作 Last-Event-ID，可能落后于其间已送达的内核帧导致重连重复（与 RR1 同类）；建议治理帧也带稳定 id 或 Cherry 只对内核帧更新。 |
| RR9 | 其它既有残差 | 低 | 全局每下游一条上游流（未合流）；核重启 400 回落 tail 窗口的早期事件；`tail=0` 冷桥仍 tail（非 full）；全局 `after_seq=0` 501 保留。 |

## R2.5 第二轮结论 / 是否可进入构建与活测

- **结论：条件性 PASS（核心修复项 PASS；R1 尚不闭合）。**
  - **已闭环（PASS）**：FAIL-400、GAP-W、GAP-L、R2（含单会话/全局不再开 legacy `/event`）、输入校验、心跳 idle 解耦、核心回归（13 + 102 + 206，唯一基线失败）。
  - **未闭环（必须处理或人类显式接受）**：RR1 桥 prelude 重复投递（高，用户可见重复帧/重复文本风险）；RR2 无 header 同进程隐性续接 race；RR3 R1 跨桥重启依赖叶 C。
- **主线程问：R1 是否必须配叶 C 的 Cherry `GlobalEventStream.ts` 改动才算闭环？**
  - **是（跨桥重启/无 header 场景必须）**。桥侧隐性续接只覆盖同进程且有 RR2 race，不能作可靠闭环；叶 C 最小补丁（读 `event.id`、`connect()` 带 `Last-Event-ID`）与桥实现契约一致（200 续接 / 未知锚点自动 tail / 顶层 id 已在全部内核映射帧与单会话帧）；`decodeFrame` 兼容新增 `id`。但**只加叶 C 仍不够**：必须同时修 RR1（否则 `header==remembered` 时 prelude 会把已送达的 mapped 帧再发一遍）；RR2 在带 header 路径下被规避，可保留为无 header 退化说明。
- **是否可进入主线程构建/活测**：**可进入“核心链路”构建/活测（冷启动全局、tail/live、400 回落、warm coalescer、共享游标跨会话、单会话 R2、输入校验），但不要以此宣称 R1 已闭合**；主线程活测前建议先修 RR1（预计小改动：prelude 按锚点全局序过滤或 mapped 事件从 raw/归一化保留 seq 记游标；并补 mapped delta/status 重连不回放测试），并决定叶 C 是否随本批下发/人类接受「无叶 C 时跨桥重启断窗不保证」。修 RR1 后，桥+叶 C 可一起进入 R1 断窗活测。

---

# 第三轮（最终）复核：RR1/RR2 桥侧返修 + Cherry 叶 C（2026-12-16 00:45）

> 对象：桥第三轮（`.trae/documents/20261215_模块0_桥全局事件流尾随修复.md` 第九章）+ Cherry 叶 C（`.trae/documents/20261215_模块0_全局事件流重连续接.md`）。独立复核，不采信自述；证据落在 `test_reports/incident_20261215_bridge/round3/`。

## R3.0 一致性与边界

| 文件 | 任务给定/变更档 | 实测 sha 前12 | mtime | 结论 |
|---|---|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `7096B888B8D2` | `7096B888B8D2` | 2026-12-16 00:02:57 | 一致 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `1CCDEDE01B27` | `1CCDEDE01B27` | 2026-12-15 23:25:56 | 一致（未变） |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | `D60F5AB76DD3` | `D60F5AB76DD3` | 2026-12-15 23:01:19 | 一致（未变） |
| `modules/模块i_EurekaProkaryon/session/router.py` | `3B692382091C` | `3B692382091C` | 2026-12-15 23:04:49 | 一致（未变） |
| `modules/模块0_核适配层/test_bridge_global_sse_tail.py` | `6697B44AA352` | `6697B44AA352` | 2026-12-16 00:04:32 | 一致（16 tests） |
| `cherry-studio-v1.9/.../channels/GlobalEventStream.ts` | `3C3EDF37E1F2D49F...` | `3C3EDF37E1F2` | 2026-12-15 23:59:12 | 一致 |
| `cherry-studio-v1.9/.../__tests__/GlobalEventStream.lastEventId.test.ts` | `FE4B13BDF80C...` | `FE4B13BDF80C` | 2026-12-15 23:58:30 | 一致（5 tests） |

- 复核前后 sha 一致，无 anyaforger 并发覆盖。另见非目标并发写：`session/execution.py`、`session/test_purge.py` 于 00:20 被其他工作修改（不在本修复范围，未触碰本复核目标）。
- 活栈 PID 44772/40792 仍在（StartTime 20:56:01/20:56:12 未变）；复核完 `avail=9100MB`。无保护面本轮写入（`public/**`、`.eureka/**` 23:30 后无改动）。**Cherry `out/` 未重建**：`cherry-studio-v1.9/out/**` 无 23:00 后新文件（叶 C 自述一致，待主线程重建）。

## R3.1 RR1（prelude 重复投递）— PASS

- **原始反例脚本复跑**（`leaf_va_dup.py`，输出 `round3/leaf_va_dup_round3_stdout.txt`）：c1 收 `evt_…000000/000001/000002`（message.user + 两 mapped `session.status`）；修复后 server `_global_sse_cursors={SA:2}`、`_global_sse_last_event_id=evt_…000002`、c2（`Last-Event-ID=…000002`）**`c2_ids=[]`、`duplicate_prior_ids=[]`**（第二轮同脚本曾复现 `[000001,000002]` 重复）。
- **独立 mapped delta/part 扩展**（`round3/leaf_va_round3_extra.py`/`..._result.txt`）：c1 收 `message.user`、`session.next.text.started`、`session.next.text.delta`（**顶层 seq 缺失**实测 `null`）、`session.next.text.ended`；cursors 正确推进 `{SA:3}`；断窗 mapped delta `gap-delta` + 新 aggregate `session.created` + live 后，带锚点重连：`c2_dup_prior=[]`、无 `hist-`、`gap-delta`/新 aggregate/live 均达（live 0.034s）；随后无 header 同进程重连仅收到 `gap2` delta，`c3_dup_prior=[]`、无历史。注：该脚本跨会话 B 的 `B-prev` 因传入锚点（SA seq3）早于 B-prev 的全局时刻而被内核合法补发，非 prelude 重复；实际 Cherry header 取最后已收帧 id（见叶 C）。
- **实现审计**：`_NativeMappedEvent`/`_TrackedFrame`/`_SseFrame`（`u0_http_bridge.py:5813-5827`）为内部容器，不改 JSON 输出形状；`_wrap_mapped_event`（5873-5889）把 raw durable `event_id/aggregate_id/seq/appended_at_ms` 挂到每个映射事件；`_event_cursor_meta`（5829-5862）优先内部属性、回退 data.seq；`_attach_frame_cursor_meta`（5865-5870）覆盖 mapper 派生帧/held terminal；`_remember_global_cursor_meta`（5959-6001）加 `_global_sse_cursor_lock`、per-session cursors 有界 4096、anchor（id/sid/seq）单值；`_global_resume_prelude`（6056-6134）按 `anchor_meta` 严格排除：锚点 id、同锚点会话 `seq<=anchor_seq`、per-session `seq<=cursor_map[sid]`，跨会话各自游标保留；并发≤8/≤32 会话/预算 2.5s 有界。`_drain` 仅在写路径后提交 meta（R3.2）。新测试 `test_bridge_prelude_no_duplicate_mapped_seq_gap_live`（994-1067）实质断言无重复/补 gap+新 aggregate/live/无历史；覆盖 mapped status（delta 由本独立脚本补齐验证）。
- 附：`_global_sse_last_anchor` 与 `_global_sse_cursors` 在 `allow_resume` 时快照加锁，未见死锁/无界增长。

## R3.2 RR2（无 header 同进程续接竞态）— PASS（附交付语义残余）

- **原始 race 三时序复跑**（`leaf_va_race.py`，`round3/leaf_va_race_round3_stdout.txt`）：`wait0_after_close_0` / `wait0_after_close_0_2` / `wait1_after_close_0_2` 全部 `remembered_after_gap=anchor`、`cursors_after_gap={SA:0}`、`noheader_got_gap=true`、`header_got_gap=true`（第二轮曾复现 `wait0_after_close_0_2` 丢 gap）。
- **扩展时序矩阵**（`round3/leaf_va_round3_race2.py`/result）：mapped（delta）/非 mapped（message.user）× close 后 gap 等待 0/0.05/0.2s，6 组全部 `remembered=anchor`、cursors 不推进、无 header 重连 `got_gap=true`。
- **实现审计**：`_stream_events_with_reconnect` reason=client 分支（11724-11726）不再写锚点；`_drain`（11837-11866）先把批次写入 `wfile`，随后仅当 `_CoalescingWriter.failed==False` 且 `self._client_closed()`（直接 select+MSG_PEEK，不依赖节流缓存）为 False 时提交该批 `cursor_meta`；旧连接未交付事件不推进 remembered/cursors。旧句柄/新连接互不串写。
- **残余（非阻塞，登记）**：`_CoalescingWriter.flush()` 为 no-op（3899-3900），`_drain` 提交时帧只交给写泵内存缓冲、泵线程异步 `sendall`（3922-3939）；且 `write()` 在缓冲超 `_buf_bytes+n>_max_buf` 时直接丢弃新帧并返回 n，`failed` 仍为 False（3882-3897）。即「确认交付」= 交付写泵且当时未失败/未探测断开，不是 socket ACK：泵失败/客户端在 flush 间隔内断开/写缓冲背压丢弃时，游标可能已前移（至多一次语义风险窗口）。本次测试未见游标停滞/无限重放/过度保守丢失其他会话；如后续需严格 ACK 级续接，建议写泵批次完成回调后再提交或 `write` 丢帧时使该批 meta 不提交。

## R3.3 Cherry 叶 C（`GlobalEventStream` Last-Event-ID）— PASS（代码/单测）；端到端待 rebuild

- **代码审计**（`GlobalEventStream.ts` 现 sha `3C3EDF37E1F2`）：
  - 字段 `lastEventId`（91）；`connect()` 仅当 `lastEventId` 非空携带 `headers: {'Last-Event-ID': this.lastEventId}`（242-245），首连 `undefined`；URL/`signal`/timeout/abort 语义保持；`eurekaLocalFetch`（`eurekaLocalFetch.ts:59-66`）将 `init.headers` 原样透传（undici spread）。
  - `consume()` 解帧成功后、`dispatch(event)` 前，仅当 `this.controller === controller` 调用 `recordEventId(event)`（299-303）；`recordEventId`（332-344）顶层 `id` 优先，回退 `event_id`；空/非字符串忽略且不覆盖旧游标；损坏帧 `decodeFrame=undefined` 不触碰游标。
  - `consume()` finally（316-325）、`connect()` catch（270-283）、consume-start catch（259-268）均以 `isCurrent = this.controller === controller` 守卫 `setConnected(false)`/controller 复位/`scheduleReconnect`；T-02 就绪 waiter、外部 abort 抑制重连、`connectPromise`、看护定时器逻辑保持。无 URL/路径变更。
  - 契约兼容：桥全局帧顶层 `id` 已由 `_frames` 注入（12024-12032）+ 映射事件原始 id；terminal pump canonical/legacy 帧自身带 `id/event_id`（6908/6949）；Cherry `decodeFrame` JSON.parse 可容忍 additive 顶层 id。
- **独立测试重跑**（Python subprocess 调 node + vitest，日志 `round3/leaf_va_cherry_new_r3.log` / `leaf_va_cherry_channels_r3.log`）：
  - `GlobalEventStream.lastEventId.test.ts`：**1 file / 5 tests passed**（rc=0，2.27s；覆盖首连无 header、断流后带最后 id、多帧/无 id/event_id 回退/损坏帧/重连新 id、外部 abort 不重连、T-02/decode 兼容、旧连接迟到帧不污染）。
  - `channels/__tests__`：**17 files / 206 tests passed**（rc=0，3.44s）；与叶 C `REG_channels.log` 一致。
  - typecheck：叶 C 日志（`leaf_c/typecheck_node.log`）18 条为仓库既有无关错误；`GlobalEventStream*` 0 error（未独立重跑 tsgo，作为其日志证据）。
- **桥↔Cherry 集成口径**：桥显式 `Last-Event-ID` 端到端已由独立 Python（case3/extra）验证：200、补齐 gap/新 aggregate/live、无历史、无重复；未知锚点桥返回 200 自动回落 tail（`test_bridge_downstream_unknown_anchor_falls_back_tail` + 我的 case9）；帧顶层 id 全在。Cherry 侧以 `lastEventId` 发送同 header，语义闭合。**但 `out/` 未重建（无 23:00 后产物）**，真实主进程运行的是旧代码，需主线程重建后做端到端活测。

## R3.4 回归/测试完整性 — PASS

| 套件 | 独立结果 | 说明 |
|---|---|---|
| `test_bridge_global_sse_tail.py` | **16 passed**（24.85s） | 新增 3 项（RR1 no-dup mapped status、RR2 noheader race、unknown anchor fallback）断言实质强（无重复/无历史/gap+new agg+live）。 |
| 内核 7 文件（e9/compat/execution/tx5/compat-compat/wire/event） | **102 passed**（24.52s） | 无回归。 |
| 桥核心 7 文件（sse_pool/r15_native_terminal/native_pump_reconnect/compat_reconcile/terminal_projection/terminal_routes/http_bridge，`NO_PROXY=127.0.0.1,localhost`） | **206 passed, 1 failed** | 唯一失败 `test_green_no_bridge_aggregation_or_aep`（既有并发 `/api/session` proxy 200 vs 旧 404 断言），基线既有。 |
| Cherry 新测试 + channels | **5 passed；17 files / 206 passed** | 独立 subprocess 重跑。 |

- 第三轮只改 `test_bridge_global_sse_tail.py`（新增 3 用例）与 Cherry 新测试文件；既有断言未削弱；第二轮改写的 `/event==0`、全局 Last-Event-ID 200 断言保留。未发现假闭合测试。

## R3.5 残余登记与最终判定

| # | 残余 | 级别 | 处置建议 |
|---|---|---|---|
| Q1 | 写泵缓冲/交付语义窗：`_CoalescingWriter.flush` no-op + 缓冲满静默丢帧（RR-W） | 中 | 活测关注慢读/突发；后续可批次 ACK 后提交 meta 或丢帧时撤销 meta |
| Q2 | 治理注入帧（`_pending_governance_events`/`_sse_bus_publish`）无稳定顶层 id；若恰为最后帧，Cherry lastEventId 停在更早内核帧，重连可能重复其间内核帧 | 中低 | 后续治理帧补稳定 id 或 Cherry 对仅内核帧更新且桥去重；本次未改 |
| Q3 | prelude 有界（≤32 会话/并发8/2.5s）与桥内存锚点仅同进程；跨桥/核重启可靠续接靠 Cherry Last-Event-ID + 内核锚点；核重启后锚点不可解析→桥 400 回落 tail（不保 gap，诚实） | 中 | 已在变更档声明；活测需含「桥重启」与「核重启」场景验证不挂/不历史回放 |
| Q4 | 每下游连接一条独立上游流（未单例扇出）；单会话 replay >5000 行仍 503 上限；`tail=0` 桥全局仍 tail；全局 `after_seq` 501 保留 | 低-中 | 已有声明/既有契约；规模大时再优化 |
| Q5 | `event_cursors_at_or_before` 依赖每会话 seq 连续与 ms 单调、O(S logN) 上游读、无 get_event 旧端口回退共享 seed | 低 | 真实内核当前契约满足；老端口/并发极端场景登记 |
| Q6 | Cherry `out/` 未重建；typecheck 18 条基线无关错误 | 阻塞活测生效 | 主线程统一重建 `out/` 后再活测 |

**最终判定：PASS（条件通过）**。RR1、RR2、FAIL-400、GAP-W、GAP-L、R2、输入校验与叶 C 代码/单测均已独立实证 PASS；可进入**主线程统一重建 Cherry `out/` + 冷启动/断窗重连活测**。活测必须验证：① 重建后真实 Cherry 主进程首连无历史、新事件/新会话 <1s；② 断网/断桥/看门重启后 Cherry 带 `Last-Event-ID` 重连补齐断窗既有会话+新 aggregate+后续 live、无重复（状态/文本 delta/终态）、无 history 回放；③ 无 header 同进程重连仍补 gap；④ 核重启锚点失效回落 tail 不挂不死循环；⑤ 单会话 replay/health/blackbox 探针不回归；⑥ 活栈重启按 STARTUP 协调、不误杀他路实例。残余 Q1/Q2 建议后续补强但不阻断本轮重建/活测。
