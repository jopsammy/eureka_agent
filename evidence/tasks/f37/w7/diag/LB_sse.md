# f37/B7 卡滞根因诊断 · 叶 L-B（SSE/桥链路）

- 范围：`modules/模块0_核适配层/u0_http_bridge.py`（/api/event → _sse_flow → _stream_events → 核 SSE）
- 手法：只读代码走查 + 本地 fake kernel harness（`C:\Users\jopsa\AppData\Local\Temp\opencode\f37LB\harness.py`，未碰共享 4096/8770，未改产品代码，未 kill 任何进程）
- 结论口径：**不宣称闭合**；区分 产品缺陷 / 装置缺陷 / 环境；未证实标「当前不可判定」

---

## 一、假设清单（先立后证）

| # | 可证伪假设 | 判定 |
|---|---|---|
| H1 | `/api/event` 在事件循环线程里做**同步阻塞读**（resp.fp.readline），一旦上游静默就冻死 loop，超时/看门狗都不再执行 | **证伪**（读路径全 async；harness 证明 loop 1s 超时照常触发） |
| H2 | 上游 `read=None` 导致 `anext` 永久阻塞，从而桥永久静默且无法自愈 | **部分成立**：`anext` 确实可无限阻塞，但被 `wait_for(shield(...))` 包裹，**不阻塞 loop、不阻塞看门狗**；pending 读在后续帧到达时恢复（harness 证实） |
| H3 | 7 帧后静默是**桥侧帧映射/过滤**丢弃（v2 envelope / sessionID / 白名单） | **当前不可判定（对本次现场）**；但代码存在**真实静默丢弃路径**（part.delta / part.updated 未知 part 类型 `return []`），且 `session.status idle` **必定透传**（本次连 idle 都没到上游→主因不在映射层） |
| H4 | 停流后 B7 **必然** kick | **证伪**：kick 只有两条触发路径（SSE 终态帧 / D2 prompt 轮询），两者都依赖各自前置条件；前置任一失效即永不 kick |
| H5 | D1/D2 覆盖「上游 SSE 静默但 TCP 未断」 | **D1/D2 设计上覆盖，但有条件**：D1 需 `session.status=busy` 帧先被跟踪到 + 轮询周期粒度；D2 需 prompt 受理时已登记回合（3014-3015） |
| H6 | 19:45 现场无 stall/kick 日志 = D1/D2 失效 | **不成立（环境/装置归因）**：站点 bridge 进程 10:56 启动，三个源文件 mtime 均晚于事故（22:27/22:28/22:37）；且 `bridge.log` **只有 16 行启动日志、mtime 10:56:27**，19:40-19:50 窗口在该日志中**根本不存在**（运行时日志无落点） |

---

## 二、完整读路径（问题 1）

| 环节 | 位置 |
|---|---|
| 路由 | `u0_http_bridge.py:2677` → `_handle_sse` `:3498` → `_run_async(self._sse_flow(...))` `:3517` |
| 建核订阅（就绪屏障） | `_sse_flow` `:3563` → `u0_kernel_adapter.py:1262 connect_event_stream` |
| 连接/池 | `:1278` `_get_shared_client(SSE_TIMEOUT, KERNEL_SSE_LIMITS)`；`:1282` `client.send(request, stream=True)`；`:1285/:1287` PoolTimeout/Timeout 分支；`:1307` 非 2xx 失败关闭 |
| 超时 | `u0_kernel_adapter.py:287-292` `SSE_TIMEOUT: connect=SSE_CONNECT_TIMEOUT, read=None, write=..., pool=...` → **读无超时** |
| 读迭代 | `EventStreamHandle.aiter` `:1230` → `_iter_sse_events` `:1372` → `response.aiter_lines()` `:1384`（**async**，httpx）→ `_normalize_event` `:1404` → `_map_v1_event` `:1697` |
| 桥消费 | `_stream_events` `:3681`；`anext` task + `asyncio.wait_for(asyncio.shield(pending_event), SSE_CLIENT_CHECK_INTERVAL_MS/1000)` `:3757-3762`；`SSE_CLIENT_CHECK_INTERVAL_MS` 默认 **15000** `:1937` |
| 写客户端 | dropping 队列 + `_drain` 协程 `:3728-3741`；合并写泵 `_CoalescingWriter` `:3606-3613`；心跳 `:3866`；客户端断开探测 `select+MSG_PEEK` `:3887` |
| 断流重连 | `_stream_events_with_reconnect` `:3636`；reason ∈ client/kernel_eof/kernel_error/kernel_frame_stall；仅 `client` 正常结束；其余重连 ≤ `MAX_RECONNECT_ATTEMPTS`(默认 3)，退避 1/2/4s `:3651-3679` |

**回答**：谁建连接 = 每个 `/api/event` 客户端在 `_sse_flow` 内**独立**调 `connect_event_stream()`（不是全局单订阅；对照 `u0_kernel_adapter.py:1553` 注释「每个 /api/event 客户端独立连核」）。**无 socket/read 超时**（`read=None`）。**不用 `resp.fp.readline()`**，用 httpx `aiter_lines()`，在**事件循环内异步读**，不阻塞 loop。`anext` 本身可无限阻塞（这是设计：业务静默≠网络失败），但外层 `wait_for` 保证 15s 周期回到循环，执行心跳 + 客户端探测 + D1 帧活性判定。

---

## 三、7 帧后静默的候选路径逐条判定（问题 2）

| 候选 | 代码证据 | 判定 |
|---|---|---|
| a) 上游连接被复用/覆盖 → 只订阅一次 | `:1278` 独立 SSE 池 `max_keepalive_connections=0`（`u0_kernel_adapter.py:309-313`）；每客户端各自建连；无模块级单订阅替换点。现场「核侧探针只收到 server.connected」而桥侧同时仍收到 25.5–26.8s 帧 → **探针未夺走桥的订阅**；但 `26.8s 之后两侧都无帧` | **当前不可判定**（需核侧 /event 订阅语义取证：多订阅者是否都收到、事件总线是否在会话中途脱挂） |
| b) 帧映射/过滤丢弃（v2 envelope / sessionID / 白名单） | `_normalize_event:1416` 只丢 `server.heartbeat`；`_map_v1_event:1740` 未知类型**原样透传**；`session.status` 映射保留 sessionID `:1726-1735`；**但** `_map_part_updated:1665` 与 `_map_part_delta:1694` 对未知/未登记 part 类型 **`return []` 静默丢弃**（无日志） | **潜在产品缺陷（静默丢弃路径）证实存在；对本次现场当前不可判定**——本次连 `session.status idle` 都未出现在上游证据中，映射层不是 7 帧后全静默的解释 |
| c) readline 阻塞在 keepalive/无换行 | `read=None` `:289`；`aiter_lines` 对无换行半帧会一直缓冲；`server.heartbeat` 在 `_normalize_event:1416` 被过滤（不产生帧，但**不阻塞**） | **成立但不致卡死**：会表现为「无业务帧」，由 D1 帧活性看门覆盖（harness 证实 1s 超时照常、pending 读可恢复） |
| d) 客户端断连误判/写回失败 | `_client_closed:3887` 仅在 select 可读且 `MSG_PEEK==b""` 判断开；写失败经 `_CoalescingWriter.failed` 异步确认 `:3878/:3906` | **证伪为主因**：误判只会**提前回收**（客户端侧会看到流结束），不会造成桥「报 running 但静默而客户端连接仍在」；本次客户端仍在等帧 |
| e) 全局锁 / 单订阅者替换 | `_sse_sinks_lock` 仅保护治理定向投递登记 `:3713`；核订阅 per-client | **证伪**（无共享单订阅者） |
| f) 线程泄漏 / 异常被吞 | `:3850` 捕获 OSError 静默；`:3852` 其它异常 → `reason=kernel_error` + WARN → 重连；drain 任务 finally join `:3844-3849` | **当前不可判定（无日志证据）**；异常路径有 WARN，现场日志不可读（见第六节） |

---

## 四、B7 kick 触发点与「停流是否必然 kick」（问题 3）

**路径 1（事件路径）**：`_stream_events:3815` `_dispatch_governance_event(event)` → `u0_governance_consumer.py:2729 feed_kernel_event` → `_b7_turn_boundary:2683` → `_b7_kick_quiet:2671` → `b7_kick:399`。触发事件：`session.next.step.ended` 与 D2 并入的 `session.status=idle`（`:2686-2700`）。**依赖后续事件到达**；停流时永不触发。
- 终态标记另有前置：`_stream_events:3818-3819` 仅当终态帧**成功入队**才 `_b7_mark_prompt_turn_terminal`。

**路径 2（D2 兜底）**：prompt 受理路径 `u0_http_bridge.py:3014-3015` `_b7_register_prompt_turn` + `_b7_start_prompt_poll` → `_b7_prompt_poll_loop:1366`，1s 轮询 `:1980`、120s 硬墙 `:1981`，完成则 `kick_fn("prompt.poll.completed")` `:1433`；判定 `_b7_prompt_completed:1285`（核 `/session/{id}/message` + `/session/status`）。事件路径已 `terminalSeen` 时**不重复 kick** `:1404-1406/:1430-1431`。
- **不依赖后续 SSE 事件** → 理论上覆盖「上游静默」；但要求：① prompt 受理时已登记（3014 之前不得提前 return/异常）；② 轮询线程确实启动；③ 投影读不超时（`_b7_run_bounded` 5s/次）。

**结论**：停流后 kick **不必然**；本次 trips 3→3 / watermark 0 与「无 kick」一致。**但 19:45 现场不能据此判 D2 缺陷**——见第六节环境归因。

---

## 五、D1/D2 是否覆盖「上游静默但 TCP 未断」（问题 4）

| 看门狗 | 检查对象 | 阈值/周期 | 覆盖判据与缺口 |
|---|---|---|---|
| D1 帧活性（`_stream_events:3783-3802`） | **上游核帧**（`active_turns`，由 `session.status=busy` 进入，`_sse_track_turn:404-408`；`idle` 退出 `:409-413`） | `B7_SSE_FRAME_STALL_S` 默认 **30s** `:1966`；检查周期 = `SSE_CLIENT_CHECK_INTERVAL_MS` 默认 **15s** `:1937` ⇒ 实际检出 30–45s | **覆盖** TCP 未断但上游无帧；**缺口**：① `busy` 帧未到/无 `data.sessionID` → `active_turns` 为空 → **永不触发**（`:425` `if not active: return None`）；② 多会话取静默最久者；③ 触发后 `reason=kernel_frame_stall` 走重连 `:3646-3649`，重连不成功则最终 `:3660` 终止 |
| D2 回合轮询（`:1366`） | **核侧投影**（message + busy），与 SSE 无关 | 1s / 120s | 覆盖上游静默；**缺口**：未登记则无兜底；120s 后 outcome=deadline **不 kick** `:1409-1411` |
| 客户端活性（`:3887`） | **下游客户端 socket** | 15s 周期 + 15s 写超时 | 只判客户端，不判上游 |

---

## 六、阻塞读/锁/线程泄漏是否导致探针卡死（问题 5）+ 本地实验

**实验文件**：`C:\Users\jopsa\AppData\Local\Temp\opencode\f37LB\harness.py`
**实验设计**：本地 `ThreadingTCPServer` 伪核，发 3 帧后**保持 TCP 不断、静默**，4s 后再补 1 帧；客户端用与产品一致的 `httpx.Timeout(read=None)`，按 `_stream_events` 同构做 `anext` + `wait_for(shield(...), 1.0)`。总时长 22s 上限。
**实测输出（原始）**：

```
{"step": "connect", "status": 200}
{"step": "frame", "n": 1, "line": "data: {\"id\": \"evt_0\", ...", "t": 0.0}
{"step": "frame", "n": 3, ...}
{"step": "frame", "n": 5, ...}
{"step": "wait_for_timeout", "n": 1, "pending_alive": true, "t": 1.02}
{"step": "wait_for_timeout", "n": 2, "pending_alive": true, "t": 2.03}
{"step": "wait_for_timeout", "n": 3, "pending_alive": true, "t": 3.04}
{"step": "frame", "n": 7, "line": "data: {\"id\": \"evt_late\", ...", "t": 4.01}
{"step": "wait_for_timeout", "n": 4, "pending_alive": true, "t": 5.02}
{"step": "wait_for_timeout", "n": 5, "pending_alive": true, "t": 6.04}
{"step": "wait_for_timeout", "n": 6, "pending_alive": true, "t": 7.05}
{"step": "summary", "frames_seen_data": 8, "timeouts": 6, "late_frame_resumed": true}
{"step": "stall_detector", "threshold": 0.0, "hit": true}
{"step": "cancel_cleanup", "pending_cancelled": true}
{"step": "closed"}
HARNESS_DONE
```

**判定**：
- **loop 不被阻塞**（每 1s 稳定 TimeoutError，pending 读仍存活）；
- **静默期是「无限 await」而非「死锁」**；upside：后到帧立即恢复（`late_frame_resumed=true`）⇒ 若上游只是慢/暂停，桥会恢复而不会永久丢连接；
- **取消可干净收束**（`pending_cancelled=true`），D1 的 `_cancel_pending_task` 路径不会悬挂；
- 本实验**未**复现「探针脚本卡死」；若探针自行用裸 `anext`/无超时读，则会永久挂起（装置缺陷，非产品）。

---

## 七、bridge.log 19:40-19:50 检查（问题 6）

- 站点文件：`test_reports/f37/w7/si/logs/bridge.log`（**2037 字节**）。
- 内容**只有 16 行启动日志**，`10:56:26.249`–`10:56:27.002`：桥启动、U1/U6 注入、B7 ldr 接线（workerPid=20168）、共享 client 预热。**文件 mtime = 10:56:27**。
- **19:40–19:50 窗口无任何行**：无异常栈、无 keepalive、无超时、无 `kernel_frame_stall`、无重连日志。
- `logs/` 下无轮转文件（仅 b7.log / b7_worker.log / bridge_stderr.log / guard_stdout.log / kernel_stub.log，时间均为 10:5x）。
- 结论：**该日志不承载运行时事件**（装置/可观测性缺陷）。因此「19:45 无 stall/kick 日志」**不能**作为 D1/D2 失效证据；同时**也无法**用日志证实 D1/D2 当时在跑。

---

## 八、现场三源时间线（只读既有证据）

| 时刻(UTC) | 事实 | 来源 |
|---|---|---|
| 11:45:24.495 | 核侧探针建流，只收 `server.connected` | `w7/shared/sse_compare.json` |
| 11:45:24.53 | 桥侧建流，`server.connected` | 同上 |
| 11:45:25.52–25.57 | 桥侧 session.updated / message.updated / text.started / session.updated / **session.status busy** / message.updated | 同上 |
| 11:45:26.811 | 桥侧最后帧 `session.updated`（title 变更） | 同上 |
| 11:45:45 左右 | 核实际完成（21.4s） | 已知事实 |
| 11:46:24.55 | abort；期间桥侧/探针均无新帧 | `sse_compare.json` `finishedAt` |

关键：`active_turns` 若在现场构建中存在，`busy` 在 25.565 已被跟踪，30s 阈值最迟 11:45:55 + 15s 周期 ⇒ **≤11:46:10 应打 `kernel_frame_stall`**，早于 11:46:24 abort。**无该日志** → 指向「现场构建无 D1」或「日志不落盘」，**不指向 D1 逻辑本身失效**。

**环境归因证据**：桥进程启动 `2026-10-29 10:56:26`（bridge.log 首行）；当前源文件 mtime 为 `u0_http_bridge.py 22:27:52`、`u0_governance_consumer.py 22:28:08`、`u0_kernel_adapter.py 22:37:13` —— **均晚于 19:45 事故**，也晚于进程启动时刻。⇒ 19:45 运行的进程**不可能**加载当前含 D1/D2 的源码。此项将事故归因为 **环境（旧构建未重启）+ 装置（运行时日志缺失）**，非产品 D1/D2 逻辑缺陷。

---

## 九、判定表（产品缺陷 / 装置缺陷 / 环境）

| 项 | 分类 | 判定 | 证据 |
|---|---|---|---|
| 同步阻塞读 / loop 冻死 | 证伪 | 非缺陷 | 全 async；harness 1s 超时×6 |
| 上游静默导致 7 帧后无帧 | 产品/环境待定 | **当前不可判定**（上游证据双通道同时静默；需核侧 /event 订阅取证） | sse_compare 核侧仅 1 帧 |
| 帧映射静默丢弃 part 帧 | **产品缺陷（潜在，已证实代码路径）** | 存在且无日志：`u0_kernel_adapter.py:1665`、`:1694` `return []` | 代码直证；与本次全静默非同一因（idle 必透传） |
| 停流后 kick 不必然 | 产品设计事实 | 成立：两条路径各有前置 | `:3785` / `:1433` |
| D1 漏检条件（无 busy 帧/无 sessionID） | 产品边界 | 成立；`active_turns` 空则永不触发 | `:404-408`、`:425` |
| D2 依赖 prompt 登记 | 产品边界 | 成立；120s 后 deadline 不 kick | `:3014-3015`、`:1409-1411` |
| 19:45 无 stall/kick 日志 | **环境 + 装置** | 进程为 10:56 旧构建；bridge.log 无运行时行 | mtime 对比 + 日志全文 |
| 探针卡死 | 装置（未复现） | 裸读会挂；产品读有 wait_for 包裹 | harness |

---

## 十、给主线的可执行后续（不宣称闭合）

1. **复跑前置**：确认 dev/桥进程启动时间晚于源文件 mtime（否则 D1/D2 不在内存里）。这是本次现场的第一嫌疑。
2. **补运行时日志落点**：桥运行时无日志行 ⇒ 所有基于「日志缺行」的推断都不可用；建议先修观测面再判 D1。
3. **核侧取证**：同一时刻第二个 `/event` 订阅只收 `server.connected` —— 在核仓 `groups/event.ts` 侧确认多订阅者广播与「会话中途停发」是否成立（本叶无权限、未碰核）。
4. **产品侧待议（非本次改动）**：`part.delta`/`part.updated` 未知类型的**静默丢弃**应至少 WARN 计数；否则「上游有帧、前端无帧」仍不可观测。
5. **D1 增量建议（若主线要闭合覆盖）**：`active_turns` 为空时的长静默目前完全无信号（`:425`）；建议加「无 active 但上游 N 分钟零帧」的低价健康日志（不 kick）。

**本叶结论：不宣称闭合。** 事故现场不满足「当前构建 + 可观测日志」两个前提，D1/D2 是否有效**不能由现场证据判定**；已确证的只有读路径无同步阻塞、帧映射存在静默丢弃路径、以及 kick 的非必然性。
