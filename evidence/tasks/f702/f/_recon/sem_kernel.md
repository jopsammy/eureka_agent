# 核语义基线（prokaryon session）· 面=核 · 全量枚举

> 归属：F702 面-E（统一中层）· 核语义枚举叶
> schema：`SEM_BASELINE_CONTRACT.md` §一（id / 面 / 入口类型 / 具体入口 / 期望功能语义 / 当前实现状态 / 证据 / 与136案映射 / 差距）
> 枚举源（只读）：`modules/模块i_EurekaProkaryon/session/{http_api,router,execution,event_port,config,tool_intent,model_runner,settings,server,errors}.py`；`aep/{pool,controller,autoscaler}.py`（无独立 `sharding.py`，分片语义在 aep 池/控制器）；`event/{gateway,store,terminal_txn,terminal_txn_exec}.py`；`readmodel/projector.py`；`modules/模块0_核适配层/u0_kernel_adapter.py`。
> 本轮新增：`execution.py` 已加入 F2 `kernel-recv` 打点（`_emit_kernel_recv_timing`，additive-only），已纳入 KRN-052。
> 状态口径：绿 = 实现 + 有测；黄 = 实现有但缺测 / 部分；红 = 有缺陷；未实现 = 无实现；未测 = 存在但无验证。
> 136 映射口径：136 案清单源自 `test_reports/f24/channelB/selfcheck_audit.md` §4.5（CS-xx / caseN）。核内部语义多数不在 136 的行为链映射边界内 → 标 `无（136 未覆盖）`。本表映射为**语义构造性映射**，须组级合成时复核（同 selfcheck_audit §7.2 的诚实边界）。
> 红线执行：只读枚举；未跑测试 / 未起进程 / 未连端口 / 未改产品。

---

## A. HTTP API 路由（核心数 = 26 条具体端点规则 + catch-all 404 + not-ready 闸门）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-001 | 核 | API | `GET /api/health` | 就绪探针：就绪返回 200 `{healthy:true,ok:true,...}`；未就绪 503 `{healthy:false,code:EUREKA_NOT_READY}`；不泄内部结构 | 绿 | `session/http_api.py:578,811-836`；`test_compat_opencode.py:288,300` | 无（136 未覆盖） | 无（136 净增项） |
| KRN-002 | 核 | API | `GET /healthz` | 执行面健康：200 `{ok,role,pid,uptime_ms,ready,now_ms,pool,counters,model,instance}`；未就绪/无活分片 503；counters 含 lease/淘汰/续租/queue/lag 观测 | 绿 | `session/http_api.py:581,798-809`；`test_execution.py:470`；`test_healthz_counters.py:170,277`；`test_router_lease_healthz.py` | 无（136 未覆盖） | 无（136 净增项） |
| KRN-003 | 核 | API | `POST /permission/{requestID}/reply` | opencode 兼容别名；prokaryon 无该能力 → 显式 501 `EUREKA_CAPABILITY_MISSING`，不得 404/200 静默 | 绿 | `session/http_api.py:30,586,838-848`；`test_compat_opencode.py:471` | CS-04 | 能力缺口：核不实现 permission reply；U0 strict 后端在网络前 fail-closed（`u0_kernel_adapter.py:1689-1692`） |
| KRN-004 | 核 | API | `POST /question/{requestID}/reply` | opencode 兼容别名；prokaryon 无 question reply → 显式 501 fail-closed | 绿 | `session/http_api.py:31,589,838-848`；`test_compat_opencode.py:471` | CS-05 | 能力缺口：EC-7 回流不由核该端点承载（治理走 governance_submit / 桥侧） |
| KRN-005 | 核 | API | `GET /settings` | 返回当前档位配置 + telemetry + readonly_fields；事件面未就绪也允许读 | 绿 | `session/http_api.py:594-596`；`session/settings.py:112-122`；`test_settings.py:222` | 无（136 未覆盖） | 无 |
| KRN-006 | 核 | API | `PUT /settings` | 校验并应用 adaptive/manual/fixed 配置；持久化；失败回滚不动 pool；非法 400 EUREKA_BAD_CONFIG | 绿 | `session/http_api.py:597-599`；`session/settings.py:125-282`；`test_settings.py:46,67,97,117,133,222` | 无（136 未覆盖） | 无 |
| KRN-007 | 核 | API | `GET /telemetry` | 只读遥测（pool/lease 压力等）+ `load_error`；不暴露密钥 | 绿 | `session/http_api.py:600-602`；`session/settings.py:107-110`；`test_settings.py:155,222` | 无（136 未覆盖） | 无 |
| KRN-008 | 核 | API | `POST /session` | 创建会话：校验 agent/model（兼容 opencode model 形状）；201 创建 / 200 同 id 同 agent+model 幂等；400 / 409 SESSION_CONFLICT；响应补 `id` | 绿 | `session/http_api.py:607-610,90-128`；`session/execution.py:788-932`；`test_execution.py:126,150`；`test_a1_model.py:172,204,226`；`test_compat_opencode.py:322,518,530,555` | CS-01 | 无 |
| KRN-009 | 核 | API | `POST /session/adopt` | 迁移/重放置接手既有会话：从账本重建，不重写历史；本地已有返回当前帧；账本无会话 → 404（不造幻影会话） | 绿 | `session/http_api.py:612-618`；`session/execution.py:2552-2640`；`session/router.py:1290`；`test_run_revival.py:273,327`；`test_compat_opencode.py:568` | 无（136 未覆盖） | 无（A0 内部端点，非产品面） |
| KRN-010 | 核 | API | `POST /session/{id}/prompt` | 投递：`text` 与 `parts` 恰好一个非空；delivery ∈ {steer,queue}；幂等（message_id+载荷指纹）202/200；终态后同 id 新 prompt 开启新 run；404/409 PROMPT_CONFLICT | 绿 | `session/http_api.py:619-623`；`session/execution.py:982-1030`；`test_execution.py:174`；`test_a1_model.py:274`；`test_run_revival.py:115,217` | CS-01 | 无 |
| KRN-011 | 核 | API | `POST /session/{id}/prompt_async` | opencode 兼容别名：parts 提取 text 转 prompt；成功 204 无体；失败透传状态/错误 | 绿 | `session/http_api.py:23,625-633,62-89`；`test_compat_opencode.py:338,347,358` | CS-01（语义） | 无 |
| KRN-012 | 核 | API | `POST /session/{id}/interrupt` | 中断：idle/terminal → 200 noop；busy → 置 cancel/halt，durable 终态（interrupted/failed），202 + fencing_token/terminal_pending；持 lease 分片不可达 → 409 SHARD_DOWN | 绿 | `session/http_api.py:634-639`；`session/execution.py:2118-2196`；`test_cancel.py:346,400,437`；`test_execution.py:215,246,278,294` | B04-F01 | 无 |
| KRN-013 | 核 | API | `POST /session/{id}/terminate` | durable V2 终止受理（受理≠终止）：只写控制事务 accepted（202）/幂等回放 200；scope node/subtree/set；schema/requester/expected fence/seq 校验；无执行能力 503；已终态 409 | 绿 | `session/http_api.py:642-650`；`session/router.py:866-1094`；`test_terminal_route.py:117,159,180,212,263,276,344,361`；`test_tx4_terminal_exec.py`；`test_tx6_fencing.py`；`test_tx7_consumer_contract.py` | CS-18 | 无 |
| KRN-014 | 核 | API | `POST /session/{id}/abort` | opencode 兼容别名：转 interrupt；成功投影 `{success,affectedSessionIds,targetSessionId,...}` | 绿 | `session/http_api.py:26,651-666`；`test_compat_opencode.py:370,382` | B04-F01（语义） | 无 |
| KRN-015 | 核 | API | `GET /session/{id}/state` | 状态帧（idle/busy/terminal + version/seq/fencing/active/terminal/title/parentID/metadata/run_start_seq）；读路径自愈过期 busy lease；不存在 404；分片死 → 409/终态 | 绿 | `session/http_api.py:667-670`；`session/execution.py:2375-2381`；`session/router.py:1097`；`test_execution.py:385,403`；`test_r15_e12_lease_reclaim.py:111` | CS-12 | 无 |
| KRN-016 | 核 | API | `GET /session/status` | opencode 兼容：`{sessionID:{type:busy\|idle}}`；有界翻页只读 list_sessions；退化为 idle 即非 busy | 绿 | `session/http_api.py:672-674,131-155`；`test_compat_opencode.py:412` | CS-01（语义） | 无 |
| KRN-017 | 核 | API | `GET /session/{id}` | opencode 兼容：返回 state 帧并补 `id`；不存在 404 | 绿 | `session/http_api.py:676-683`；`test_compat_opencode.py:392,401` | CS-12（语义） | 无 |
| KRN-018 | 核 | API | `GET /session/{id}/message` | 消息读面：按 after_seq/limit 分页（1..200）；不存在 404；淘汰后从账本只读重建；分片不可达时按账本重放 | 绿 | `session/http_api.py:684-689`；`session/execution.py:2452-2466`；`session/router.py:1237,1251`；`test_execution.py:202,411`；`test_tx7_consumer_contract.py:180` | CS-01 | 无 |
| KRN-019 | 核 | API | `GET /session` | 会话列表：limit 1..200、state 过滤、cursor 分页（created_at DESC, id ASC）；首屏触发有界过期 lease 回收；非法 400 | 绿 | `session/http_api.py:690-707`；`session/execution.py:2383-2410`；`session/router.py:1350`；`test_r3_list_start_wiring.py:175,332`；`test_execution.py:429` | CS-01（语义） | 无 |
| KRN-020 | 核 | API | `GET /session?start=<epoch-ms>` | 增量列表：updated_at ≥ start（含下界），排序/limit/游标不变；start 非法（负数/非整数）400；不带 start 走旧路径逐字不变 | 绿 | `session/http_api.py:694-706`；`session/execution.py:2412-2450`；`session/router.py:1378,1409`；`test_r3_list_start_wiring.py:193,208,226,256,267,290,299,347,370` | 无（136 未覆盖） | 无 |
| KRN-021 | 核 | API | `GET /api/event` | durable 事件 SSE：每帧 `id/event/data`；心跳注释 `: hb`；游标模式 full/after-seq/tail/last-event-id；跨聚合每会话独立游标；客户端断开零消费探测 | 绿 | `session/http_api.py:708-710,889-1123`；`session/router.py:1496-1604,1713`；`test_execution.py:515,545`；`test_r15_e9_sse_longconn.py:909` | B04-F06 | 无 |
| KRN-022 | 核 | API | `GET /event` | opencode 兼容 SSE：envelope `{id,type,properties}`，事件名映射（含 `session.terminal`→`session.idle`），首帧 `server.connected`；保持每次全量透传语义 | 绿 | `session/http_api.py:49-59,158-171,712-714,1006-1063`；`test_compat_opencode.py:435,498` | 无（136 未覆盖） | 无 |
| KRN-023 | 核 | API | `GET /aep/leases` | AEP 管理面返回租约列表（controller/service.leases → to_dict） | 黄 | `session/http_api.py:852-856`；`session/router.py:1470`；`aep/controller.py:169`；路由存在性 `wire/test_wire.py:141-152` | 无（136 未覆盖） | 仅路由存在性与底层 leases 有测；HTTP 路由行为无专门断言 |
| KRN-024 | 核 | API | `GET /aep/scale-events` | AEP 扩缩事件流（每次实例化写一条 scale event） | 绿 | `session/http_api.py:857-859`；`aep/pool.py:933-966`；`aep/test_aep.py:356,462` | 无（136 未覆盖） | 无 |
| KRN-025 | 核 | API | `POST /aep/drain/{id}` | 会话排水：busy → interrupt 后 draining；idle → 交接/迁移到目标分片；终态幂等；202 | 绿 | `session/http_api.py:860-870`；`session/router.py:1998-2037`；`aep/controller.py:187-263`；`test_healthz_counters.py:258`；`test_autoscaler.py:158,183` | 无（136 未覆盖） | 无 |
| KRN-026 | 核 | API | `POST /aep/shards/scale` | 分片扩缩受理：`n`（兼容 `n_target`）必须 int；202；越界 400；资源门/冷却可抑制；scale events/counters 同步 | 绿 | `session/http_api.py:871-885`；`session/router.py:1993-1996`；`aep/pool.py:1060-1146`；`aep/test_aep.py:347,373,389,419,446,486,513` | 无（136 未覆盖） | 无 |
| KRN-027 | 核 | API | 任意未知路径 | 未知 `METHOD path` → 404 `EUREKA_SESSION_NOT_FOUND`（闭集错误码，不静默） | 绿 | `session/http_api.py:722,734-737`；`session/errors.py:8-53`；`test_compat_opencode.py:485` | 无（136 未覆盖） | 口径瑕疵：未知路径复用 SESSION_NOT_FOUND 码（保持既有兼容，未新增码） |
| KRN-028 | 核 | API | 执行面未就绪统一闸门 | 事件面未就绪时，除 `/healthz` `/api/health` `/settings` `/telemetry` 与 501 别名外，一律 503 `EUREKA_NOT_READY`（不自行实现内存账本） | 绿 | `session/http_api.py:603-605,727-731`；`session/server.py:109-161`；`test_execution.py:433`；`test_compat_opencode.py:300` | 无（136 未覆盖） | 无 |

---

## B. execution：投递 / 终态 / 中断 / lease / 淘汰 / session_kind

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-029 | 核 | 行为 | `ExecutionService.create_session` 参数校验 | agent 非空、model.provider/model_id 非空、metadata object \| null、session_id/parentID 格式；非法 400 | 绿 | `session/execution.py:788-847`；`test_execution.py:126` | CS-01 | 无 |
| KRN-030 | 核 | 状态迁移 | 同 id 重复 create | 同 agent+model → 200 既有帧；不同 → 409 CONFLICT；账本已有 `session.created` 不重复追加；append 失败 → 释放 lease 且 fail-closed | 绿 | `session/execution.py:850-911,944-959`；`test_a1_model.py:172,204,226` | case1 | 无 |
| KRN-031 | 核 | 行为 | `session_kind` 投影 | 仅 fork/branch/compact/spawn 合法值写入 `session.created.data` 与 `info` 顶层；缺省/未知不写（不伪造） | 绿 | `session/execution.py:294,808-815,891-895`；`test_a1_model.py:1197,1212` | CS-12 | 无 |
| KRN-032 | 核 | 行为 | title / parentID 委派锚 | 出生事件带 `<description> (@<agent> subagent)` 形态 title 与父 session id（兼容 parent_id/parent_session_id）；parentID 非法 400 | 绿 | `session/execution.py:817-839,868-890`；`test_task_bash.py:315,324`；`test_execution.py:150`；`session/router.py:598-613` | CS-12 | 无 |
| KRN-033 | 核 | 行为 | prompt 载荷校验 | text 与 parts 恰好一个非空；parts 仅 `{type:'text',text}`；delivery 必须 steer \| queue；message_id 格式 | 黄 | `session/execution.py:985-1011`；`test_execution.py:416-420` | CS-01（语义） | text/parts 互斥与空载荷有测；`delivery` 非法枚举值无单独用例 |
| KRN-034 | 核 | 行为 | prompt 幂等重放 | 同 message_id + 同指纹 → 返回既有受理结果（即使已终态）；同 id 异载荷 → 409 PROMPT_CONFLICT | 绿 | `session/execution.py:1013-1022`；`test_a1_model.py:274`；`test_execution.py:423-427` | CS-01 | 无 |
| KRN-035 | 核 | 事件帧投递 | `_admit_locked` → `message.user` | 先 durable 落 `message.user`（message_id/role/text/parts/delivery）再改内存态；写失败不改态 | 绿 | `session/execution.py:1111-1130`；`test_execution.py:174` | CS-01 | 无 |
| KRN-036 | 核 | 状态迁移 | idle → busy + `session.status` | 真实跃迁点先落 `session.status{status:'busy'}` 再置 busy/version++/active_message；队列态不置 busy | 绿 | `session/execution.py:1131-1149,1164-1177`；`test_a1_model.py:240`；`test_execution.py:174,385` | CS-01 | 无 |
| KRN-037 | 核 | 状态迁移 | `delivery=queue` 串行 | busy 期间新 prompt 入 pending，当前 turn 结束后按 FIFO 启动下一 turn | 绿 | `session/execution.py:1146-1149,2057-2066`；`test_run_revival.py:217` | 无（136 未覆盖） | 无 |
| KRN-038 | 核 | 行为 | 模型-工具回合循环 | 不设工具/模型轮次硬上限（计数仅观测）；tool_call_id 幂等缓存；支持多轮/并行 tool_calls | 绿 | `session/execution.py:1565-1648`；`test_a1_model.py:876,900,922,759,791,816` | CS-02 | 无 |
| KRN-039 | 核 | 事件帧投递 | assistant / `part.text`（单条形） | 每轮模型响应落一条 `message.assistant`（含 usage/latency/http_status/tool_calls/tool_intent）；文本落单条 `part.text` | 绿 | `session/execution.py:1887-1953`；`test_a1_model.py:658` | CS-01 | 无 |
| KRN-040 | 核 | 事件帧投递 | delta_sink 生命周期 | 流式：`part.text.started` → 多次 `part.text.delta` → `part.text.ended`；首写阈值/字节/字符/时间/行数预算；关开关回退单条形 | 绿 | `session/execution.py:116-124,1661-1830`；`test_a1_model.py:1072,1087,1095,1105,1150,1169` | CS-01 | 无 |
| KRN-041 | 核 | 行为 | tool.call 先于执行 | 模型请求的每个调用**先 durable 落 `tool.call`**（causation=assistant 事件），再 dispatch；落账失败 fail-closed | 绿 | `session/execution.py:1604-1615,1955-1990`；`test_a1_model.py:922,759` | CS-02 | 无 |
| KRN-042 | 核 | 行为 | tool.result 后于执行 | 执行后落 `tool.result`（causation=tool.call，ok=false 也如实，不假成功）；dispatch 抛异常 → 失败结果 + 终态 | 绿 | `session/execution.py:1616-1644,1991-2024`；`test_a1_model.py:951`；`test_governance_file_tools.py` | CS-02 | 无 |
| KRN-043 | 核 | 状态迁移 | turn 完成 → terminal completed | 无 pending 时 `_terminate_locked(completed)`；pending 时启动下一 turn | 绿 | `session/execution.py:2057-2070,2081-2115`；`test_execution.py:323`；`test_run_revival.py:248` | CS-01 | 无 |
| KRN-044 | 核 | 状态迁移 | 终态后新 prompt 开启新 run | 旧 run terminal 只读不动；本 run 终态字段清零；轮换 fencing token（旧 run 迟到写 FENCING_STALE）；run_start_seq=当前 seq | 绿 | `session/execution.py:1023-1073`；`test_run_revival.py:115` | B04-F05 | 无 |
| KRN-045 | 核 | 状态迁移 | 每 run 唯一条 `session.terminal` | 每 run 恰好一次（账本唯一索引 + 状态守卫）；第二次 → EUREKA_SESSION_TERMINAL | 绿 | `session/execution.py:2081-2102`；`event/store.py:57,669-736,955-968`；`test_execution.py:323`；`test_r15_authority_layers.py:109`；`test_event.py:393,475` | CS-12 | 无 |
| KRN-046 | 核 | 行为 | 终态后禁止再追加事实 | terminal 后任何追加 → 409（fencing/账本门），不产生 post-terminal 事件 | 绿 | `event/store.py:485-529,630-645`；`test_execution.py:349`；`test_a1_model.py:362`；`test_event.py:601` | B04-F02 | 无 |
| KRN-047 | 核 | 行为 | interrupt 于 idle/terminal = noop | 不写事实、返回 200 `{noop:true,state_at_accept}`；计数 interrupt_noop | 绿 | `session/execution.py:2142-2156`；`test_execution.py:336` | B04-F01 | 无 |
| KRN-048 | 核 | 状态迁移 | interrupt 于 busy | 置 cancel_event/halt → durable 终态 → 202 `{fencing_token,terminal_pending,terminal_reason}`；受理后停止发事实 | 绿 | `session/execution.py:2157-2196`；`test_cancel.py:346`；`test_execution.py:215` | B04-F01 | 无 |
| KRN-049 | 核 | 行为 | interrupt 前 holder-lease 校验 | 当前 holder 缺失/token 不符/非 active \| draining → 409 SHARD_DOWN（不静默成功） | 黄 | `session/execution.py:2157-2168` | B04-F01（语义） | 仅 stale token 场景被 lease hardening 间接覆盖；holder 缺失/非 active 无专门用例 |
| KRN-050 | 核 | 行为 | interrupt terminal 覆盖校验 | 仅 interrupted/failed；error_code 必须在闭集目录；非法契约 → 拒绝（不伪造成功/失败） | 绿 | `session/execution.py:153-160,2090-2092,2136-2140`；`test_execution.py:278,294` | B04-F02 | 无 |
| KRN-051 | 核 | 行为 | interrupt 后 worker 回收 | 默认后台 join（202 不阻塞），`EUREKA_INTERRUPT_JOIN_SYNC=1` 回退同步；join 上限 interrupt_join_ms | 绿 | `session/execution.py:2185-2230`；`test_cancel.py:369` | B04-F05 | 无（回退开关无专门断言） |
| KRN-052 | 核 | 行为 | F2 kernel-recv 逐跳打点 | abort 真落点进入时刻：stderr 一行 `hop=kernel-recv sid/recv_epoch_ms/own_ms/status`；测试隔离实例（truth_db 命中 `test_reports/instances/dev-`）追加 `kernel_recv_timing.log`；纯观测不改控制流 | 未测 | `session/execution.py:36-65,2119-2121,2147-2149,2193-2195`；`session/router.py:638-670` | 无（136 未覆盖） | 新增观测无任何测试/判据引用（本轮 F2 待纳入活测取证） |
| KRN-053 | 核 | 状态迁移 | create 取 lease | 放置分片并 acquire lease；fencing_token 写入出生事件；无 controller/分片时退化为 token=1 | 绿 | `session/execution.py:863-865,939-942,912-926`；`aep/controller.py:118-132`；`test_aep.py:74,155` | 无（136 未覆盖） | 无 |
| KRN-054 | 核 | 行为 | turn 级租约心跳 | 长模型/工具阻塞期间按 interval ≤ margin/2 续租；锁竞争计 timeout 不误停；到期窗口内有界退避重试（≤5 次） | 绿 | `session/execution.py:73-99,1246-1390`；`test_f701a_lease_heartbeat.py:371,424,506,566,640`；`test_f701a_lease_renew_retry.py:287,328,378` | 无（136 未覆盖） | 无 |
| KRN-055 | 核 | 行为 | 租约丢失/续租耗尽可观测 | FENCING_STALE → lease_lost 落内部诊断；retry_exhausted 可见；healthz 暴露续租失败/锁超时/丢失计数 | 绿 | `session/execution.py:1322-1355,2487-2526`；`test_f701a_lease_hardening.py:307,358,402,505`；`test_f701a_lease_renew_retry.py:428` | 无（136 未覆盖） | 无 |
| KRN-056 | 核 | 状态迁移 | 过期 lease 回收 busy→idle | 独立于 interrupt：仅 busy 且 lease 过期/缺失；确定性 event_id + 状态守卫双幂等；落 `session.status{status:'idle',reason:'lease_expired'}`；有界扫描 | 绿 | `session/execution.py:2233-2372`；`test_r15_e12_lease_reclaim.py:111,139,163,202,240,268,295,387` | 无（136 未覆盖） | 无 |
| KRN-057 | 核 | 行为 | 回收失败不得中止在飞回合 | 接管（acquire）成功前不 halt/cancel；落 idle 事实失败则不改内存态、不中止回合，留待重试 | 黄 | `session/execution.py:2312-2372` | 无（136 未覆盖） | 无专门用例覆盖「takeover_failed / idle_append_failed 不中止」路径 |
| KRN-058 | 核 | 行为 | 有界会话淘汰（LRU） | 超 max_sessions 时只淘汰 terminal/idle 且无活跃引用者；活跃 run 永不淘汰；批量到低水位；全活跃则记 rejected；max_sessions≤0 关闭 | 绿 | `session/execution.py:614-688,928-929`；`test_b9_per_shard_bound.py:63,81,101` | 无（136 未覆盖） | 无 |
| KRN-059 | 核 | 行为 | 淘汰后读面账本回落 | 内存未驻留时从 durable 账本只读重建（不取 lease、不落缓存），读面不伪造存在 | 黄 | `session/execution.py:690-761`；`test_run_revival.py:286` | 无（136 未覆盖） | `_rebuild_readonly` 的淘汰回落路径无专属判据（仅有 adopt/history 重建测） |
| KRN-060 | 核 | 行为 | adopt 会话重建 | 本地已有返回帧；账本 terminal 直接呈现终态；否则 acquire lease 按账本 seq 继续；账本无会话 404 | 绿 | `session/execution.py:2552-2640`；`session/router.py:1290-1349`；`test_run_revival.py:273,327` | 无（136 未覆盖） | README 标注为 A0 内部端点（非产品面） |
| KRN-061 | 核 | 行为 | shutdown 收口 | 停 SSE、停心跳/安全阀、停 pool/autoscaler/gateway；不误杀他路 | 黄 | `session/execution.py:2662`；`session/router.py:2117`；`session/server.py:263-277`；`aep/pool.py:1147` | 无（136 未覆盖） | 多在 fixture 中调用，无「shutdown 后无悬挂/无新事实」专门断言 |
| KRN-062 | 核 | 行为 | 非计数安全阀 | 无进展（900s）/单 run 墙钟（7200s）/资源（RSS>4096MB 或 avail<1024MB）→ 经唯一终态写路收口 failed（TX_STOP_TIMEOUT/TX_UNAVAILABLE）；0=关闭 | 未测 | `session/execution.py:155-161,1391-1460,1486-1522`；`session/config.py:107-121` | 无（136 未覆盖） | 三阀无任何测试（阈值/触发/收口均无判据） |

---

## C. event_port / gateway（真相热面端口）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-063 | 核 | 行为 | `Envelope` 校验 | aggregate_id 非空；type 点分小写；data object；fencing_token ≥1；schema_version ≥1；执行面只追加 durable；event_id `evt_` 格式；causation/correlation 禁空串 | 绿 | `session/event_port.py:40-40,148-164`；`event/store.py:268-280` | 无（136 未覆盖） | 无 |
| KRN-064 | 核 | 行为 | append 语义 | 幂等 event_id 去重；反向同 id 异载荷 409；expected_seq/seq 连续；stale fencing 显式失败；outbox 同事务 | 绿 | `session/event_port.py:170-172`；`event/store.py:474-736`；`test_event.py:208,220,288,311,329,354,567`；`test_gateway.py:195,241` | 无（136 未覆盖） | 无 |
| KRN-065 | 核 | 行为 | request_terminal（V2） | 当前 run 唯一 `session.terminal`；V2 生命周期字段（cause/forced/interrupt_id/error_code）；第二次同 run 409 | 绿 | `session/event_port.py:173-179`；`event/store.py:669-736`；`test_event.py:676`；`test_gateway.py:268`；`test_terminal_txn.py` | 无（136 未覆盖） | 无 |
| KRN-066 | 核 | 行为 | lease acquire/renew/release/get/list | 单活跃 holder；renew/re-acquire 轮换 token；stale token 拒绝；release→released；过期 active 拒写；list/get 只读 | 绿 | `session/event_port.py:181-194`；`event/lease.py`；`test_gateway.py:314,336,396,553,579,618`；`test_event.py:238,587` | 无（136 未覆盖） | 无 |
| KRN-067 | 核 | 行为 | fetch_events | 支持 session 过滤 / after_seq / after_event_id 锚点；Last-Event-ID 必须存在；跨聚合查询需 aggregate_id | 绿 | `session/event_port.py:196-199,320-342`；`event/gateway.py:437-455`；`test_gateway.py:644` | 无（136 未覆盖） | 无 |
| KRN-068 | 核 | 行为 | counters | 返回 events_appended_total/queue_depth/queue_depth_max/rejected_total/terminal_total/lease_acquired_total/lease_conflicts_total/lag 等；add-only | 绿 | `session/event_port.py:200-201`；`event/gateway.py:270-299`；`test_gateway.py:444`；`test_healthz_counters.py:170` | 无（136 未覆盖） | 无 |
| KRN-069 | 核 | API | gateway 内部端点 | `POST /internal/event/{append,terminal}`、`GET /internal/event/query`、`POST/GET /internal/lease/{acquire,renew,release,get,list}`、`GET /internal/counters`、`/internal/healthz`；token 401 | 绿 | `event/gateway.py:8-26,71-80,306-462`；`test_gateway.py` 全篇 | 无（136 未覆盖） | 未暴露 `/internal/lease/drain`（G-EXEC-1，README:114） |
| KRN-070 | 核 | 行为 | 事件面不可用 fail-closed | 包缺席 / 无写通道 / `EUREKA_EVENT_PLANE=disabled` → 抛 EventPlaneUnavailable，执行面不得自实现内存账本 | 绿 | `session/event_port.py:466-519`；`session/server.py:128-133`；`test_execution.py:433`；`test_gateway.py:713,731` | 无（136 未覆盖） | 无 |

---

## D. 事件帧（每类 durable 帧 + SSE 流级帧）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-071 | 核 | 事件帧 | `session.created` | 出生：session_id/agent/model/created_at_ms；含 title/parentID/info（opencode 投影）；可选 session_kind；seq=0 | 绿 | `session/execution.py:868-908`；`test_a1_model.py:172,1197`；`test_execution.py:133` | CS-12 | 无 |
| KRN-072 | 核 | 事件帧 | `message.user` | 用户消息事实：message_id/role/text/parts/delivery；作为 turn 起点 | 绿 | `session/execution.py:1113-1122`；`test_execution.py:174` | CS-01 | 无 |
| KRN-073 | 核 | 事件帧 | `session.status` | 生命周期帧：status=busy（跃迁点）/ idle（lease_expired 回收，带 reason）；供桥映射 | 绿 | `session/execution.py:1164-1177,2336-2345`；`test_a1_model.py:240`；`test_r15_e12_lease_reclaim.py` | CS-01 | 正常 completed 不发 idle 状态帧（依赖 session.terminal→桥侧映射），口径需桥侧确认 |
| KRN-074 | 核 | 事件帧 | `message.assistant` | assistant 事实：text/model/usage/latency/http_status/tool_calls/tool_intent/ttft/stream/chunks | 绿 | `session/execution.py:1887-1919`；`test_a1_model.py:658` | CS-01 | 无 |
| KRN-075 | 核 | 事件帧 | `part.text` | 单条文本 part（非流式默认形）：message_id/part_id/type/text | 绿 | `session/execution.py:1934-1952`；`test_a1_model.py:658,1095` | CS-01 | 无 |
| KRN-076 | 核 | 事件帧 | `part.text.started` | 流式首写（幂等一次），建 part 生命周期 | 绿 | `session/execution.py:1737-1760`；`test_a1_model.py:1072` | CS-01 | 无 |
| KRN-077 | 核 | 事件帧 | `part.text.delta` | 流式增量片段；窗口合并（字节/字符/时间/行数预算）；runner=None 合成旧形 | 绿 | `session/execution.py:1762-1792,1527-1562`；`test_a1_model.py:1072,1150,1169` | CS-01 | 无 |
| KRN-078 | 核 | 事件帧 | `part.text.ended` | 流式结束收口；携带全文；异常退出尽力收口不悬挂 | 绿 | `session/execution.py:1794-1817,1710-1730`；`test_a1_model.py:1072,690` | CS-01 | 无 |
| KRN-079 | 核 | 事件帧 | `tool.call` | 模型请求的工具调用（先于执行）：tool_call_id/name/arguments；causation=assistant | 绿 | `session/execution.py:1955-1990`；`test_a1_model.py:922` | CS-02 | 无 |
| KRN-080 | 核 | 事件帧 | `tool.result` | 工具执行结果：ok/content/error_code；causation=tool.call；失败如实 ok=false | 绿 | `session/execution.py:1991-2024`；`test_a1_model.py:951`；`test_governance_file_tools.py` | CS-02 | 无 |
| KRN-081 | 核 | 事件帧 | `session.terminal` | run 终态：reason∈{interrupted,completed,failed} + V2 生命周期字段 + interrupt_id/error_code；每 run 一次 | 绿 | `event/store.py:57-58,165-209,669-736`；`session/execution.py:2081-2115`；`test_execution.py:323`；`test_event.py:676` | CS-01 | 无 |
| KRN-082 | 核 | 事件帧 | SSE 帧封装 + 心跳 | 每帧 `id: <event_id>\nevent: <type>\ndata: <row json>`；空闲按 heartbeat 发 `: hb`；响应头 X-Eureka-Sse-* | 绿 | `session/http_api.py:974-984,1048-1087`；`test_execution.py:515` | B04-F06 | 无 |
| KRN-083 | 核 | 事件帧 | SSE `event: error`（易失） | 流建立后上游故障 → 显式 error 帧（复用闭集 code/message/session_id/details/retryable），再正常关闭；不塞 HTTP 状态行 | 绿 | `session/http_api.py:442-466,521-540,1113-1120`；`test_sse_error_frame_contract.py:143,162,170,187,198,204,221` | B04-F06 | 无 |
| KRN-084 | 核 | 事件帧 | `server.connected`（compat） | `/event` 首帧订阅就绪信号（properties={}），供 U0 判定订阅建立 | 绿 | `session/http_api.py:1006-1015`；`test_compat_opencode.py:435` | B04-F06 | 无 |
| KRN-085 | 核 | 行为 | SSE 游标模式 | 响应头 `X-Eureka-Sse-Cursor-Mode` ∈ full/tail/after-seq/last-event-id/session/compat-full/single-cursor；tail 仅原生 `/api/event` | 绿 | `session/http_api.py:926-965,980`；`test_r15_e9_sse_longconn.py:657-734` | B04-F06 | 无 |
| KRN-086 | 核 | 行为 | SSE 入口饱和墙 | 达入口预算 → 503 + `Retry-After`，未饱和不拒；原子占槽防并发竞态；`EUREKA_SSE_ENTRY_GUARD=0` 回退 | 未测 | `session/http_api.py:227-263,365-390,542-555,967-972` | 无（136 未覆盖） | 无任何测试覆盖饱和 503 / Retry-After / 占槽释放 |

---

## E. config / settings / 分片池（sharding）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-087 | 核 | 配置 | `ExecConfig` 默认值 / `from_env` | 环境/JSON 覆盖 host/port/offset/cdp/kernel/turn/sse/lease/aep/autoscale/safety/max_sessions；缺省 instance_id=inst-<pid>；数值下限 clamp | 绿 | `session/config.py:76-195`；`test_execution.py:47-57`；`aep/test_capacity.py` | 无（136 未覆盖） | 无 |
| KRN-088 | 核 | 配置 | SSE 心跳 / 写超时派生 | `sse_heartbeat_s = max(0.01, ms/1000)`；`sse_write_timeout_s` 保证 > heartbeat+margin（旧 5s < 15s 误掉流的教训） | 绿 | `session/config.py:54-74`；`session/http_api.py:913-917,986-988`；`test_execution.py:515`；`test_r15_e9_sse_longconn.py:657-658` | 无（136 未覆盖） | 无 |
| KRN-089 | 核 | 配置 | 安全阀阈值配置 | progress 900s / wall 7200s / rss 4096MB / avail 1024MB / interval 5s；0=关闭 | 未测 | `session/config.py:89-121,161-180`；`session/execution.py:1391-1460` | 无（136 未覆盖） | 与 KRN-062 同：无测试 |
| KRN-090 | 核 | 配置 | `max_sessions` / 淘汰开关 | EUREKA_MAX_SESSIONS（0=关闭）；`session_evict_ignore_active` 仅红先证消融用 | 绿 | `session/config.py:117-122,181-189`；`test_b9_per_shard_bound.py:63,101` | 无（136 未覆盖） | 无 |
| KRN-091 | 核 | 配置 | `aep_control` 管理面开关 | 非测试实例默认关闭（分片侧 `aep_control=False`）；关闭时 `/aep/*` → 404 EUREKA_SESSION_NOT_FOUND | 黄 | `session/config.py:90,131-132`；`session/http_api.py:716-720`；`session/server.py:145-147`；`aep/shard_worker.py:128`；`aep/pool.py:423`；`wire/test_wire.py:141-152` | 无（136 未覆盖） | 关闭态的 404 拒绝无专门断言（仅路由存在性/配置存在性） |
| KRN-092 | 核 | API/行为 | `SettingsService.get/put/load` | get 返回 mode/config/telemetry/readonly_fields；put 校验→长期化（原子写 tmp+fsync+replace）→应用；load 失败 fail-closed 不动文件 | 绿 | `session/settings.py:61-99,112-239,282-306`；`test_settings.py:46,67,97,117,133,222` | 无（136 未覆盖） | 无 |
| KRN-093 | 核 | 配置 | adaptive/manual/fixed 档位 | adaptive：全字段可调；manual：n_shards 钉死、min/max/target 只读且必须等于 n；fixed：不允许扩缩；非法 → EUREKA_BAD_CONFIG | 绿 | `session/settings.py:100-105,125-169`；`test_settings.py:97` | 无（136 未覆盖） | 无 |
| KRN-094 | 核 | 行为 | autoscaler.evaluate | 非 adaptive hold；按 active/target 算 ideal；高水位/会话数扩容；低水位/空闲缩容；资源门缩到 min；冷却期抑制并报 remaining | 绿 | `aep/autoscaler.py:318-385`；`aep/test_autoscaler.py:49,69,84,105,128,145,197,204` | 无（136 未覆盖） | 无 |
| KRN-095 | 核 | 行为 | autoscaler.run_once | 应用 scale_up/shrink（带 migrator）；记录 last_action/migration_count；冷却与资源门生效 | 绿 | `aep/autoscaler.py:387-446`；`aep/test_autoscaler.py:158,183,243` | 无（136 未覆盖） | 无 |
| KRN-096 | 核 | 行为 | Pool 放置与分片生命周期 | session-affine place；spawn 子进程（无窗）；wait_ready/serviceable；refresh/mark_dead/alive/dead；bind/migrate | 绿 | `aep/pool.py:346-856`；`session/e2e_harness.py`；`aep/test_aep.py:74,111,143,249`；`test_execution.py:641,656` | 无（136 未覆盖） | 无 |
| KRN-097 | 核 | 行为 | Pool.scale / shrink / drain | 扩缩到 n_target（资源门/上限/冷却可抑制）；缩容先 drain+migrate 活跃会话；scale events 方向化计数 | 绿 | `aep/pool.py:828-846,967-1146`；`aep/test_aep.py:111,143,216,334,373,419,446,462,486,513` | 无（136 未覆盖） | 无 |
| KRN-098 | 核 | 行为 | AepController lease/handoff | acquire/renew/release/verify_write 写门；handoff = release(旧)→acquire(新) token+1；released_tokens/assert_single_active | 绿 | `aep/controller.py:102-275`；`aep/test_aep.py:74,155,216`；`test_healthz_counters.py:258` | 无（136 未覆盖） | gateway 无 `/internal/lease/drain`，draining 仅 router 侧语义（G-EXEC-1） |
| KRN-099 | 核 | 行为 | 终止事务存储/执行 | durable terminal_txn：accepted→confirmed/failed；幂等 (session_id,request_id)+载荷；scope 快照；恢复；单 worker 执行 | 绿 | `event/terminal_txn.py`；`event/terminal_txn_exec.py`；`session/router.py:698-760`；`test_terminal_txn.py:147-408`；`test_tx4_terminal_exec.py` | CS-18 | 无 |

---

## F. tool_intent（工具提供策略）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-100 | 核 | 行为 | `has_tool_intent` | 确定性词表判断本轮是否表达用工具：从 TOOL_SPECS 自动提取工具名 + 通用中英短语；词边界（toolbox/前缀不得误命中）；大小写不敏感；仅观测/提示 | 绿 | `session/tool_intent.py:44-92`；`test_tool_intent.py:57,76,80,85`；`test_governance_file_tools.py:150` | CS-02（语义） | 无 |
| KRN-101 | 核 | 行为 | `resolve_tool_policy` | `EUREKA_TOOL_POLICY=legacy` 逐字回退旧硬门；其它/缺省 = default | 绿 | `session/tool_intent.py:97-106`；`test_tool_intent.py:105` | 无（136 未覆盖） | 无 |
| KRN-102 | 核 | 行为 | `should_provide_tools`（V5=A） | default：除空/纯空白文本外一律给工具；legacy：无词表意图则不给 | 绿 | `session/tool_intent.py:109-128`；`test_tool_intent.py:114,128,134,143`；`test_a1_model.py:549,585,620` | CS-02（语义） | 无 |

---

## G. model_runner（provider 调用）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-103 | 核 | 配置 | `ModelRunner.from_env` | 从 F701_MODEL_* env 构造；enabled/stream/timeout 解析 | 绿 | `session/model_runner.py:291-301`；`test_provider_contract.py:102,114` | 无（136 未覆盖） | 无 |
| KRN-104 | 核 | 行为 | `from_provider_contract` | 按显式 provider 契约映射 model_ref（provider/model 或 provider:model）；base_url/api_key_env/models 缺件 fail-closed；密钥只从 env 读，契约内 key 忽略 | 绿 | `session/model_runner.py:303-365`；`test_provider_contract.py:128,137,149-229,249-310` | 无（136 未覆盖） | 无 |
| KRN-105 | 核 | 行为 | `blocked_reason` / `status` | disabled→model_disabled；无 key→model_credential_missing；status 不含密钥/长度/指纹 | 绿 | `session/model_runner.py:367-386`；`test_provider_contract.py:218,229`；`test_a1_model.py:444` | 无（136 未覆盖） | 无 |
| KRN-106 | 核 | 行为 | `chat` 非流式 | `tools=None` 时请求体不含 tools/tool_choice；解析 choices[0] message/usage/tool_calls；HTTP 错误/超时/网络映射 ModelCallError | 绿 | `session/model_runner.py:394-431,509-596`；`test_a1_model.py:511,523,534`；`test_provider_contract.py` | 无（136 未覆盖） | 无 |
| KRN-107 | 核 | 行为 | `chat` 流式 | SSE 逐片累积 delta.content / delta.tool_calls（按 index 聚合 id/name/args）；遇 [DONE] 收口；on_delta 主循环同步回调 | 绿 | `session/model_runner.py:598-801`；`test_a1_model.py:658,1072,1105,1150,1169` | 无（136 未覆盖） | 无 |
| KRN-108 | 核 | 行为 | cancel 语义 | 置位 cancel 后 ≤CANCEL_POLL_S 察觉，关闭 response，抛 ModelCancelled（读线程退出）；不阻塞到模型自然结束 | 绿 | `session/model_runner.py:394-415,509-566,598-680`；`test_cancel.py:264,324,346,437` | B04-F01（语义） | 无 |
| KRN-109 | 核 | 行为 | 模型错误映射 | HTTP 非 2xx→model_http_<code>；socket 超时→model_timeout；URLError→model_network_error；坏 JSON→model_bad_response；执行面转 terminal failed（目录内码） | 绿 | `session/model_runner.py:524-596,617-760`；`session/execution.py:1207-1220,2026-2043`；`test_a1_model.py:287,310` | B04-F02（语义） | 无 |

---

## H. router / readmodel（多分片读面）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-110 | 核 | 行为 | readmodel 投影 | 从 durable 事件投影 rm_session/rm_message/part（含流式双形、tool 事件、terminal）；catch-up/watermark；重建 hash | 绿 | `readmodel/projector.py:351-1227`；`readmodel/test_readmodel.py` | 无（136 未覆盖） | 无 |
| KRN-111 | 核 | 行为 | readmodel 回落 | readmodel 不可用/异常 → fail-closed 回落 core（不静默丢字段/不假空） | 绿 | `session/router.py:1123-1250`；`test_r3_list_start_wiring.py:256,267` | 无（136 未覆盖） | 无 |
| KRN-112 | 核 | 行为 | `discover_shard_sessions` | 周期性发现分片上的会话并入 router 登记；strict 模式下发现失败 → 显式失败（不静默窄化） | 黄 | `session/router.py:377-495`；`session/router.py:978` | 无（136 未覆盖） | 无直接判据（多在栈测试中间接调用） |
| KRN-113 | 核 | 状态迁移 | 分片死亡恢复 | 首次请求 → 409 SHARD_DOWN；恢复按账本写 `session.terminal{failed}` 恰好一次、释放旧 lease、重新放置/adopt；其他分片不受影响 | 绿 | `session/router.py:2040-2115`；`test_execution.py:656`；`aep/test_aep.py:155,216` | B04-F07 | 无 |
| KRN-114 | 核 | 行为 | `fetch_events_multi` | 跨聚合按每会话游标取事件，避免 seq 小的会话被饿死；direct/coalesced 两路 | 绿 | `session/router.py:1496-1604`；`test_r15_e9_sse_longconn.py:909` | B04-F06 | 无 |
| KRN-115 | 核 | 行为 | `resolve_event_cursor` | Last-Event-ID → (aggregate_id, seq)；不存在显式 400（不静默） | 绿 | `session/router.py:1713-1735`；`test_r15_e9_sse_longconn.py:697` | B04-F06 | 无 |
| KRN-116 | 核 | 行为 | 全局订阅轮询 | 后台按轮拉取各分片新事件、追加全局队列、统计；有界刷新锁 | 黄 | `session/router.py:1604-1712` | 无（136 未覆盖） | 仅通过 SSE tail 行为间接覆盖；轮询器本身无专门判据 |
| KRN-117 | 核 | 行为 | lease 计数聚合 | healthz.lease：各分片聚合；全不可达→null（不伪造 0）；部分→partial；慢分片不阻塞请求 | 绿 | `session/router.py:1783-1943`；`test_router_lease_healthz.py:186,219,243,271,333` | 无（136 未覆盖） | 无 |
| KRN-118 | 核 | API/行为 | `RouterService.healthz` | 200 `{ok,role,ready,pool,counters,lease,instance}`；ready=有活分片；lag 为 null/int 不伪造 | 绿 | `session/router.py:1946-1990`；`test_healthz_counters.py:170,277`；`test_router_lease_healthz.py` | 无（136 未覆盖） | 无 |
| KRN-119 | 核 | 行为 | 终止执行器 | 受理后 daemon 单 worker 推进；confirmed/failed + cascade_report 落同事务；恢复可重放 | 绿 | `session/router.py:674-865,729-760`；`test_tx4_terminal_exec.py`；`test_tx7_consumer_contract.py` | CS-18 | 无 |
| KRN-120 | 核 | 行为 | `scale` / `drain`（router 侧） | scale 转发 pool 并 refresh；drain：terminal→终态、busy→interrupt、idle→handoff+adopt（token+1、next_seq） | 绿 | `session/router.py:1993-2037`；`aep/test_aep.py:216`；`test_healthz_counters.py:253-258` | 无（136 未覆盖） | 无 |

---

## I. 核适配层 U0（`u0_kernel_adapter.py`，核对外语义投影）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| KRN-121 | 核 | 行为 | backend 识别 | 显式 `EUREKA_KERNEL_BACKEND` 或探测 `/healthz`+`/api/health` 判定 prokaryon/opencode；strict 后端走 prokaryon 语义 | 绿 | `u0_kernel_adapter.py:212-228,299-386`；`test_u0_kernel_backend_r13_5.py`；`test_f37_w1_kernel_identity.py` | 无（136 未覆盖） | 无 |
| KRN-122 | 核 | 行为 | `kernel_backend_info` | add-only 观测：backend/health/role/instance；healthz 查询不放大探测 | 绿 | `u0_kernel_adapter.py:387-449`；`test_f37_w1_kernel_identity.py:340-417` | 无（136 未覆盖） | 无 |
| KRN-123 | 核 | 行为 | 共享核端点 / lease 文件 | 解析 runtime_ports / lease 文件，TTL 校验、PID 存活、/api/health 同步探测；reanchor 换基址 | 绿 | `u0_kernel_adapter.py:450-1010`；`test_kernel_lease_ttl.py`；`test_u0_kernel_reanchor.py`；`test_u0_kernel_guardian.py` | 无（136 未覆盖） | 无 |
| KRN-124 | 核 | 行为 | prewarm | 预建客户端/SSE 预热；状态/healthz block/wait 就绪；可关闭 | 黄 | `u0_kernel_adapter.py:1126-1325`；`test_u0_blackbox.py:175`；桥侧测试 | 无（136 未覆盖） | 无 prewarm 本体专门判据（多为桥/守护侧间接） |
| KRN-125 | 核 | 行为 | `create_session` | 发 `POST /session`；model 缺省取默认；已存在 404 则新建；网络/超时→KernelConnectionError/Timeout | 绿 | `u0_kernel_adapter.py:1556-1613`；`test_u0.py:288-362,501,507` | CS-01 | 无 |
| KRN-126 | 核 | 行为 | `send_prompt` | 发 `POST /session/{id}/prompt_async`（parts 形）；瞬态 503 有界重试（3 次，不重建会话）；204→{id} | 绿 | `u0_kernel_adapter.py:1614-1669`；`test_u0.py:362-388`；`test_u0_send_prompt_transient_retry.py` | CS-01 | 无 |
| KRN-127 | 核 | 行为 | `reply_permission` | strict 后端（prokaryon）在网络前 fail-closed（PermissionReplyError）；非 strict 透传 reply 三值 | 绿 | `u0_kernel_adapter.py:1672-1704,1086-1125`；`test_u0_session_capability_bridge.py` | CS-04 | 能力缺口：prokaryon 无 permission reply（与 KRN-003 同源） |
| KRN-128 | 核 | 行为 | `reply_question` / `reply_question_answers` / `reject_question` | question 答复：answers[i]=第 i 题标签数组；形状非法 fail-closed；旧单串兼容包装 | 绿 | `u0_kernel_adapter.py:1707-1800`；`test_u0.py:390-468` | CS-05 | 能力缺口：prokaryon 无 question reply（与 KRN-004 同源） |
| KRN-129 | 核 | 行为 | `interrupt_session` | 发 `POST /session/{id}/abort`；兼容旧布尔响应；可携 terminal 体；参数校验 | 绿 | `u0_kernel_adapter.py:1801-1880`；`test_u0.py:527-588` | B04-F01 | 无 |
| KRN-130 | 核 | 行为 | `fetch_session_messages` | 读 `/session/{id}/message` 并投影/排序（desc）；finish 等 add-only 字段；坏形→[] | 绿 | `u0_kernel_adapter.py:1881-2188`；`test_u0.py:592-727` | CS-01 | 无 |
| KRN-131 | 核 | 行为 | `fetch_session_busy` / `fetch_busy_session_ids` | busy 谓词：type≠idle；全表翻页；坏形→空（不假 busy） | 绿 | `u0_kernel_adapter.py:2189-2290`；`test_u0.py:735,762`；`test_u0_fetch_busy_shape_drift.py` | CS-01 | 无 |
| KRN-132 | 核 | 行为 | `spawn_subagent` | 创建子会话（agent/parentID/model），返回 AgentHandle{session_id}；缺 id/网络错显式失败 | 绿 | `u0_kernel_adapter.py:2291-2383`；`test_u0.py:469-499,729`；`test_e22_consumer_advisory.py:39` | CS-12 | 无 |
| KRN-133 | 核 | 行为 | 事件流订阅/映射 | `connect_event_stream` / `subscribe_events`；v2 envelope 双层回退（data.*）；`_normalize_event` + `_map_v1_event` 映射 terminal/tool/part/permission/question | 绿 | `u0_kernel_adapter.py:2389-3411`；`test_r15_native_terminal.py:123,171`；`test_r15_run_scope_terminal.py:136`；`test_f701a_g1_lease_reclaim_consumer.py:50` | CS-01 | 无 |
| KRN-134 | 核 | 行为 | `request_termination` | durable V2 终止请求：schema/fence/seq/scope 校验；幂等回放；断连重放原始事件兜底 | 绿 | `u0_kernel_adapter.py:3584-4881,4715`；`test_u0_terminal_adapter.py`；`test_u0_terminal_consumer_contract.py` | CS-18 | 无 |
| KRN-135 | 核 | 行为 | state / adopt / terminal / replay | `fetch_session_state`、`adopt_session`、`fetch_terminal`、`replay_session_events`（after_seq 早停） | 绿 | `u0_kernel_adapter.py:4882-5035`；`test_r4_replay_early_stop.py:151`；`test_u0_terminal_adapter.py` | B04-F07 | 无 |

---

## 统计

| 指标 | 值 |
|---|---|
| 条目总数 | **135** |
| API 路由语义项 | **28**（26 条具体端点规则 + catch-all 404 + not-ready 503 闸门；含 4 条 AEP、6 条 opencode 兼容别名；`/session?start` 为 `GET /session` 查询变体） |
| 事件帧条目 | **16**（11 类 durable 帧 KRN-071..081 + 4 类 SSE 流级 KRN-082..085 + 1 项入口饱和 KRN-086） |
| 状态分布 | 绿 **121**（89.6%）· 黄 **10**（7.4%）· 未测 **4**（3.0%）· 红 **0** · 未实现 **0** |
| 与 136 映射 | **71** 条命中（构造性语义映射；其余标 `无（136 未覆盖）`） |
| 未映射（136 净增项/未覆盖） | 64 条（集中在 lease/淘汰/healthz/settings/AEP/model_runner 等核内部语义） |

> 状态明细：黄 = KRN-023/033/049/057/059/061/091/112/116/124；未测 = KRN-052/062/086/089。

---

## 关键缺口 Top 10

1. **KRN-052 F2 kernel-recv 打点零测试**：`execution.py` 新增 abort 真落点观测（stderr + 测试实例 `kernel_recv_timing.log`），当前无任何测试/判据引用；本轮面-E live 取证必须纳入，否则「观测动作确实发生」自检不成立。
2. **KRN-062 非计数安全阀未测**：no-progress / wall-clock / resource 三阀（含 TX_STOP_TIMEOUT/TX_UNAVAILABLE 收口）无任何触发/阈值/收口判据——生产默认开启却无验证。
3. **KRN-086 SSE 入口饱和墙未测**：503 + Retry-After、原子占槽、due 释放均无测试，饱和下行为当前不可判定。
4. **KRN-089 安全阀配置未测**：阈值 env 解析与 0=关闭语义无验证（与 #2 同源）。
5. **KRN-023 `/aep/leases` 仅路由存在性**：HTTP 路由行为无专门断言（底层 controller.leases 有测，但受理/序列化/错误面未测）。
6. **KRN-033 prompt delivery 枚举未测**：`delivery` 非法值无用例（text/parts 互斥有测）。
7. **KRN-049 interrupt holder-lease 校验覆盖不足**：holder 缺失 / 非 active \| draining 分支无专门用例（仅 stale token 间接覆盖）。
8. **KRN-057 / KRN-059 lease 回收与淘汰读面回落缺测**：`takeover_failed`/`idle_append_failed` 不中止回合、`_rebuild_readonly` 淘汰后回落均无专属判据。
9. **KRN-091 aep_control 关闭态未测**：关闭时 `/aep/*` 404 拒绝无断言（仅配置/路由存在性）。
10. **KRN-003/004 能力缺口 + README 口径陈旧**：prokaryon 无 permission/question reply（U0 strict 网络前 fail-closed）；`session/README.md:114-124` 仍称「不支持跨聚合 Last-Event-ID」「adaptive 无自启后台轮询」，与现行 `resolve_event_cursor`/`fetch_events_multi`/`autoscaler.start` 实现不符（口径不符，需对齐）。

### 附：136 覆盖侧的诚实边界
- 136 案面向 GUI/桥端到端行为链，核内部语义（lease/心跳/淘汰/settings/AEP/model_runner/安全阀）基本不在其映射边界内；本表 71 条映射是**构造性语义映射**（如 CS-01↔会话/消息/终态、CS-02↔工具调用、CS-12↔委派子会话、B04-F01/F05↔中断与中止持久化、B04-F06↔SSE、B04-F07↔IDE 断开/分片、CS-18↔终止），**不等于**这些核行为已被 136 实测。
- 64 条 `无（136 未覆盖）` 属基线净增项，需新测设计（多数已有通道 A 单测；缺的是通道 B/live 行为链与 136 层的语义对齐）。

---

## 三段交接

- (1) 工程过程：读组级契约 → 定位 `session/` + `aep/` + `event/` + `readmodel/` + `u0_kernel_adapter.py` 全部可调用入口 → 对照测试文件判定状态 → 逐条按 schema 落表。
- (2) 交接状态：`sem_kernel.md` 已产出（135 条，全量覆盖 26 条路由 / 11 类 durable 帧 / execution 六面 / config / tool_intent / model_runner / U0 适配）；**条目级闭合 = 已交付**；待组级合成（`SEM_BASELINE.md` + `SEM_GAP_vs_136.md`）复核 71 条构造性映射与 Top 10 缺口排序。
- (3) 最终结果：状态分布 绿 121 / 黄 10 / 未测 4 / 红 0 / 未实现 0；关键风险集中于 F2 打点与安全阀/SSE 饱和三处「有实现无验证」；未运行任何测试或进程（只读枚举）。
