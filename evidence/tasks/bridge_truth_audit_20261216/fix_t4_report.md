# T4 修复报告 · 桥 P1 健壮性加固（readiness / prewarm / SSE 评估）

- 角色：实施叶（只负责模块0 桥 P1 健壮性加固；未触碰 `public/**` / `.eureka/**` / cherry / 模块10/12；未启停/未杀任何进程）
- 时间：2026-12-16
- 变更档：`.trae/documents/20261216_模块0_桥健壮性P1加固.md`
- 结论口径：本报告为实施叶自测结果（**待独立复核**）；live 桥行为因未 reload 为 `UNDECIDABLE`。

## 1. 每项状态总表

| 项 | 状态 | 摘要 |
|---|---|---|
| 1. `/healthz` readiness（add-only 纯缓存） | **完成（自测 PASS，待独立复核）** | 新增 `payload["readiness"]`：`ready/state(ready\|degraded\|unready)/reasons/asOfMs/thresholdVersion/signals`；healthz 仍恒 200；不采样/不探测；阈值矩阵 + 异常降级 + 纯缓存单测覆盖 |
| 2. prewarm 陈旧快照校正 | **完成（自测 PASS，待独立复核）** | add-only 时间戳/age/stale；`prewarm()` incomplete 可安全重试；桥 `_prewarm_shared_client` 有界重试（次数/退避/总时长封顶）后转 complete；幂等保持 |
| 3. 全局 `/api/event` 共享扇出 | **未做 · 阻断分析（BLOCKED：超本叶安全边界）** | 现有架构评估 + 影响面 + 下一波设计建议见 §4；未改任何 SSE 代码，既有 SSE 回归全绿 |
| 4. 守护 `probe_miss` 可观测 | **不额外改（既有日志足够）** | 不改「health miss 不杀活桥」冻结策略；`test_reports/bridge_standalone_events.log` 已记 `probe_miss` 事件；本轮不改守护代码，见 §5 |
| 5. 验证 / 改前改后 SHA / T1 保留 | **完成** | 见 §2/§3/§6 |

## 2. 变更文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `532C16B582FB3D714C0FFE3B435117D2D61B05EB91374805F43494ED5BCA1B0A` | `3DFA5BA98C377AFA24C58AB3EB24421621ACA7CF428DB5D89383402ABA159748` |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `C21210750B2877310DA945FEB3AF48D45AFD8F104092EA44D27F56FE81130F19` | `8F22290A199F11775C56F6E03C71A61914FA153968B05FE2046BBB3510EF9D66` |
| `modules/模块0_核适配层/test_bridge_p1_hardening.py` | 新增 | `B7BBD85613D429041B88F5D6D14A72CA88F1E2BE8417641A04FC9A36860FEB43` |
| `modules/模块0_核适配层/test_u0_blackbox.py` | `（变更前未取，仅改 add-only 白名单一行）` | `175B0026CD58DB6E1D2F4858F6D779DD409472F1D3E968F27DF3B9B308FCCB49` |
| `modules/模块0_核适配层/comm_health.py` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` | 未改（同值） |
| `modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py` | `3FAC964A9D539C8754B0C54210F58DBD8080CC9F2FBF48AFB384C00A15EBC48D` | 未改（同值） |
| `modules/模块0_核适配层/test_u0_http_bridge.py` | `99FD73B256D434318BA51177D1F548404604E2CE21678D003850BDC9EA5109E0` | 未改（同值） |
| `modules/模块0_核适配层/test_bridge_global_sse_tail.py` | `6697B44AA352DFCF2DCC9F769B8DDC7CF8FC06479D00C77D40A413E798FD1B40` | 未改（同值） |

> T1 传输上报保留检查：`u0_kernel_adapter.py` 本次仅改 prewarm 段（`PREWARM_STALE_AFTER_MS` / `prewarm_healthz_block`）；`_report_bridge_transport_sample`、`_request_json` 上报、`_bridge_transport_report_enabled` 等 T1 改动原样未动。`u0_http_bridge.py` 的 T1 采样器（`make_bridge_kernel_transport_sampler` / `_wrap_bridge_transport_transient_hold` / `start|stop_bridge_transport_sampler` / `run_bridge` 接线）原样保留；本次只在 readiness 常量/函数、healthz 接线、prewarm 重试常量/函数区段新增。

## 3. 实现细节与红先证

### 3.1 `/healthz.readiness`（add-only）

- 位置：`u0_http_bridge.py` 新增 `READINESS_VERSION='bridge-readiness/1'`、阈值常量、`_readiness_number`、`build_readiness_block(payload, now_ms)`；`_handle_healthz_impl` 在 `_send_success` 前接线；异常降级为 `state=degraded/reasons=['readiness_error:<Type>']`，healthz 仍 200。
- 纯缓存读：只读已组装 payload 的 `kernelChannel` / `kernelChannelSource` / `comm.channels.bridge_to_kernel` / `bridgeCounters.queueProfile.*` / `queueDepth` / `workerBusy|workerCapacity` / `sseClientBusy|sseClientCapacity` / `build.stale`；不触发采样/探测/锁等待（单测断言 `comm_health.collect_once` 被 patch 抛错时 builder 仍正常）。
- 核通道口径：`up` 可判可用；`down` → `unready(kernel_channel_down)`；`unknown` + `comm.bridge_to_kernel.state=healthy` 且 `sampled_at_ms` 为真实数值（T1 采样）→ 视为桥↔核可用（空闲 60s stale→unknown 不误判 unready）；否则 `unknown`：来源含 stale → `kernel_channel_stale`，其余 → `kernel_channel_unavailable`；`comm.state=dead` → `comm_bridge_to_kernel_dead`（unready）。
- 降级阈值（env 可覆盖）：
  - loop lag p95：`>=200ms` degraded `loop_lag_p95_high`；`>=1000ms` unready `loop_lag_p95_critical`。
  - queueDepth：`>=8` degraded `queue_backlog`；`>=32` unready `queue_backlog_critical`。
  - 池饱和（cap>0 且 busy>=cap）：`worker_saturated` / `sse_saturated`（degraded）。
  - `build.stale=true` → degraded `build_stale`。
- 状态机：任一 unready → `unready`；否则任一 degraded → `degraded`；否则 `ready`；`reasons` 去重保序（unready 在前）。
- `test_u0_blackbox.py` 的 healthz add-only 白名单登记 `readiness`（避免既有严格键集断言误报未登记字段）。

### 3.2 prewarm 陈旧快照

- `u0_kernel_adapter.prewarm_healthz_block()` add-only 新增：`captured_at_ms` / `started_at_ms` / `finished_at_ms` / `age_ms` / `stale_after_ms`（默认 30000，env `EUREKA_PREWARM_STALE_AFTER_MS`）/ `stale`（`status=="incomplete"` 且 age 超阈才 True）；原字段（`status/complete/incomplete/prewarm_incomplete/elapsed_ms/profiles/errors`）保留；异常分支同样带时间字段。
- `prewarm()` 幂等语义不变：仅 `warming/complete` 直接返回，`incomplete` 状态可被再次调用重试；重试成功转 `complete`，`complete` 后再调不重复构造（新增测试断言）。
- `u0_http_bridge._prewarm_shared_client()` 改为有界重试：默认最多 4 次（`EUREKA_BRIDGE_PREWARM_RETRY_ATTEMPTS`）、指数退避基数 1s（`..._BASE_DELAY_S`）、单次≤8s（`..._MAX_DELAY_S`）、总时长≤30s（`..._MAX_TOTAL_S`）；`complete/disabled` 即退出；不新建线程（复用既有 daemon 线程）、不阻塞 healthz；未完成/异常仅告警（首次请求自愈语义不变）。

### 3.3 红先证（两跑制）与测试结果

- 新测试：`modules/模块0_核适配层/test_bridge_p1_hardening.py`（16 例：readiness 基线、loop lag 两级、核 idle unknown+comm healthy、kernel unknown 无 healthy、kernel down、stale 两级、worker/sse 饱和、queueDepth 两级、build stale、异常降级 200、builder 纯缓存；prewarm 时间字段保留旧键、旧 incomplete stale/新 incomplete 非 stale、incomplete→重试→complete→幂等、桥重试到 complete、桥重试到上限停止）。
- 改前红先证（先写测试、未改代码）：
  - `python -B -m pytest modules/模块0_核适配层/test_bridge_p1_hardening.py -q -p no:cacheprovider`
  - → `15 failed, 1 passed`（缺 `readiness` / 缺 `build_readiness_block` / prewarm 无时间字段 / 重试常量缺失）。
- 改后绿：
  - `test_bridge_p1_hardening.py` → **16 passed in 0.82s**。
  - 批量回归（`NO_PROXY=127.0.0.1,localhost`）：`test_bridge_kernel_transport_sampling.py` + `test_m17_comm_healthz_block.py` + `test_healthz_channel_truth.py` + `test_comm_health.py` + `test_comm_health_transport.py` + `test_u0_module17_wiring.py` + `test_w2_healthz_prewarm_decouple.py` + `test_u0_blackbox.py` + `test_bridge_global_sse_tail.py` → **139 passed, 1 failed**；唯一失败 = 预存无关项 `TestRouteFreeze::test_no_stat_mtime_anywhere_in_bridge_source`（`u0_http_bridge.py:5162` 既有 `os.stat(path)` 被全文件正则命中；本轮未改该区段，新增代码无 stat/mtime）。
  - `test_u0_http_bridge.py` → **79 passed in 57.44s**（`NO_PROXY=127.0.0.1,localhost`）。
  - `test_f702_yellow_bridge_semantics.py` → **16 passed, 1 failed**；失败 = 预存无关项 `test_brg011_checkpoint_decodes_query_and_delegates`（测试 `_fake` 缺 `session_id` 形参，既有失配；本轮未改 checkpoint）。
- 单轮耗时均 <5min；未启长驻进程；测试全程 `-B`/`-p no:cacheprovider`。

## 4. 项 3 阻断分析：全局 `/api/event` 共享扇出（本叶不做）

### 4.1 现有架构事实（只读代码）

- 全局下游（无 `session_id`、无 `Last-Event-ID`）在 `_handle_sse` → `_sse_flow("", ...)`：`_sse_flow` 每个下游独立 `connect_event_stream()`（`GET /event` compat 流）+ 每流独立 `_CoalescingWriter` 写泵/`_DroppingQueue`/`_DurableTextMapper`/`_DurableToolMapper`/`_DurableReasoningMapper`/`_Bp3TerminalTracker`，并在读循环里逐条调用 `_dispatch_governance_event(event)` 与 `_task_synthesizer.consume(event)`（有模块级幂等集但多流并存仍靠共享状态去重）。
- 已有 `_NativeTerminalPump`（`u0_http_bridge.py:7399+`）仅共享**原生 durable terminal 帧**上游（`connect_native_event_stream(tail/Last-Event-ID)`），按每会话 cursor 去重/canonicalizer 广播给订阅者；**非终态帧/治理事件/session 状态帧仍走每下游各自的 compat `_sse_flow` 上游**。即「N 下游 ≈ N 条上游 `/event` + N 组写泵与变换器」，核 SSE 容量（48）被下游数线性放大。
- 每流还承载 tail/Last-Event-ID 断窗补齐（`_global_resume_prelude`）、隐性续接锚点（`_remember_global_cursor_meta` 仅在 RR2 确认写成功且连接仍活时提交）、BP-3 terminal 契约（per-stream `_Bp3TerminalTracker`）、f37 帧停流看门（active turns 跟踪）、客户端断连回收、SSE α token 移交/归还等语义。

### 4.2 为什么不在本叶硬做

- 共享上游要求把「逐下游独立解析/变换/确认」改为「单上游消费 + 广播 + 每下游有界队列 + 逐下游 cursor/确认」；至少涉及：非终态帧与 terminal 帧的统一去重/顺序、每下游 `Last-Event-ID` 锚点与断窗 prelude 的语义等价（核游标是事件 id 级，而不是广播队列级）、RR2 确认（未确认帧不得推进下游隐性锚点）、慢客户端断开策略（drop/close 与心跳）、治理投递恰一次、任务合成幂等与归属、`_Bp3TerminalTracker` 每流状态与 BP-3 exactly-once、重连退避与 tail 回落、backpressure 与内存上界、SSE α 槽位生命周期。这是跨语义大重构，需独立 spec/双通道测试与主线程裁决，超出本实施叶「小步加固 + 不破坏既有 SSE 语义」的安全边界；硬改风险远高于收益。

### 4.3 建议下一波设计（最小可行）

1. 新增桥内 `_GlobalEventBus` 单例：单条上游 compat `/event`（或复用 native pump 扩展到全帧）+ 单消费协程，完成一次 `_Bp3TerminalTracker`/mapper 解析与治理/合成派发（确保持久幂等键全局唯一）；产物为不可变帧 + raw cursor meta。
2. 每个下游订阅者：独立有界队列（沿用 `_DroppingQueue` 语义：delta 丢弃计数、terminal/控制帧旁路）+ 独立 `_CoalescingWriter`；订阅时注册 token，断连即退订；队列满/写超时按策略丢弃 delta 或断开慢客户端，不阻塞广播。
3. 游标/确认：bus 持有全局“最后事件 id”与 per-session 轻量状态；下游 RR2 确认仅按其自己队列写成功推进其 anchor；`Last-Event-ID`/断窗 prelude 继续用核 `_tx_replay_raw_events`（走兼容路径）或由 bus cursor 映射校验，先以「带锚点的下游仍走既有/有界重放分支、仅无锚全局实时流共享上游」缩小改动面。
4. 观测：`bridgeCounters` 增 `globalBusUpstreamConnects/Reconnects/Subscribers/MaxQueueDepth/DroppedBySubscriber`；测试保留 `test_bridge_global_sse_tail.py`（tail/Last-Event-ID/断窗/反事实 legacy 回放）并新增订阅者并发共享上游计数=1、逐下游游标/RR2、慢客户端不拖累其他下游、断连回收测试。
5. 仍不共享：带 `session_id` 的原生重放路径（`_native_sse_session_flow`）与单会话订阅（每会话语义/游标独立）可后续再评估。

## 5. 项 4：`probe_miss` 观测

- 策略冻结：`health miss != death`，守护只记录/升级人类，不杀存活桥（`bridge_guardian.py`）；本轮不改策略与守护代码。
- 既有证据足够：`test_reports/bridge_standalone_events.log` 已按 JSON 行记录 `probe_miss`（12-15/16 共 3 次，均未触发 respawn）；桥内 `readiness` 已把 loop lag / 队列 / 池饱和 / 核通道 / build stale 暴露给上层，无需在桥 `/healthz` 增设守护侧计数器（避免跨进程耦合）。

## 6. 残余 / 未闭合 / 待复核

- **独立复核**：本报告测试与结论为实施叶自建，按纪律须由独立方复算/复核；不宣称独立验证通过。
- **未做 live reload / build**：live 桥仍为旧进程（旧代码）；`/healthz.readiness` 与 prewarm 重试在 live 生效状态 = `UNDECIDABLE`，需主线程统一 build/reload 后复验（共享桥重启走 §4.15 协同）。
- **预存无关测试失败**（非本改动引入；未改相关代码）：`test_u0_blackbox.py::TestRouteFreeze::test_no_stat_mtime_anywhere_in_bridge_source`、`test_f702_yellow_bridge_semantics.py::test_brg011_checkpoint_decodes_query_and_delegates`；建议主线程另案处理。
- **readiness 语义边界**：`state=ready` 不代表核业务读面全部可用（仅核通道可达 + 桥 loop/池/队列未越阈 + 构建未 stale）；`comm.bridge_to_kernel=healthy` 依赖 T1 采样线程正常接线，若 T1 接线失败且 `kernelChannel=unknown` 会如实 unready。阈值可用 env 覆盖但非契约字段（版本 `bridge-readiness/1`）。
- **prewarm 残余**：重试总时长上限 30s；若核在 30s 后才就绪，快照仍可能停在 `incomplete`（此时 `stale=true` + `age_ms` 明确标记陈旧，不再误导为「持续失败」）；未改 `wait_prewarm_ready` 与 healthz 解耦语义。
- **项 3 未做**：全局 SSE 共享扇出仍为既有每下游独立上游结构；结构性放大风险保留，建议按 §4.3 另开波次（需主线程裁决与独立拓扑）。
- **T1 保留确认**：`u0_kernel_adapter.py` T1 传输上报改动未丢弃；`test_bridge_kernel_transport_sampling.py` 10 passed（含在 139 passed 批量内）。
