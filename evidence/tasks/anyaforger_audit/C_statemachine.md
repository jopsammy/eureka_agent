# C · 会话状态机依赖链勘察（只读叶 C）

> 范围：会话状态机四轴 / 双态（生命周期×传输）/ 三套词汇（`state`、`NodeLifecycle`、`SubagentState`）各消费者与修复项对 `anyaforger` 的真实依赖。
> 只读勘察：未改源码、契约、规则、配置；仅写本报告。
> 关键结论的证据均给 `file:line`；`public/` 为只读消费面，未写入。

---

## ① 一页结论

1. **生产消费者没有一条真正依赖 `anyaforger` 的 Phase1 shadow（`axes_shadow` / `StateEnvelope`）**。核执行面虽然按 `EUREKA_STATE_AXES_SHADOW` 开关产出 `axes_shadow`，但默认关闭（`state_axes_shadow.py:40,70-80`，`execution.py:1258-1262,1384-1386`）；桥 `u0_kernel_adapter` 白名单只允许 6 个四轴键、不认 `axes`/`axes_shadow`（`u0_kernel_adapter.py:4007-4015,5004-5046,5235-5246`）；TS 侧全仓无 `axes_shadow`/`StateEnvelope` 消费；`模块17_anyaforger-system/state_envelope.py` 仅被自身单测导入，且缺 `axes_shadow` 直接抛 `ShadowNotAvailable`（`state_envelope.py:303-332,388-412`）。
2. **当前所有“状态机修复项”实际依赖的是“核内直接四轴”而非 anyaforger system**：`execution.py` 直接产 `lifecycle/liveness/suspend_kind/terminal_resumable`（`execution.py:1245-1256,1375-1380`）→ `projector.py` 直接写 `rm_session` 四轴列（`projector.py:1189-1302,1857-1931`）→ `query.py` 直接读（`query.py:145-208,223-265`）→ 桥 `_tx_state_from_compat` 原值透传这 6 键（`u0_kernel_adapter.py:5235-5246`）→ cherry/模块12 直接消费。这条链**不经过** `state_envelope.py`，也不读 `axes_shadow`。
3. **`anyaforger` 命名是双层的**：文档标题里的“模块17 anyaforger”多指治理品牌/连接韧性架构（`20261211_...设计立项.md`、`20261212_...波动非死亡...`）；代码层 anyaforger = `state_axes_shadow.py` + `模块17_anyaforger-system/state_envelope.py` 的 Phase1 shadow。修复项文档（四轴、双态、三套词汇）虽以模块17/anyaforger 立项，实际落的是**直接四轴 + comm_health 传输**，不是 `state_envelope`。
4. **核心冲突已存在于实链**：router 活体读面 `SessionMeta.frame()` 丢掉 `liveness`/`suspend_kind`/`run_id`，且被红队测试显式钉死为“不得臆造缺失 optional 轴”（`router.py:344-430,1266-1294`；`test_state_idempotency_redteam.py:880-896`）；桥因此对活体会话拿不到四轴中的两轴（`u0_kernel_adapter.py:5235-5246`）。durable 读面有 `liveness/suspend_kind`（`router.py:3159-3163`），live 读面没有，形成同一 API 双形状。
5. **修复项之间出现语义打架**：
   - 核 v2 回收已改为 `interrupted(resumable=true)` 并自动 `enqueue_resume`，不再写 `status(idle, lease_expired)`（`execution.py:6654-6687,6762-6858`）；但 cherry 的 `reclaimed` 路径仍按 `idle + last_status_reason=lease_expired` 判定（`EurekaAgentService.ts:3088-3105,6235-6273`），且其单测仍按旧形状造数（`EurekaAgentService.phase0WatchdogReclaim.test.ts:303-324`）。
   - cherry watchdog 仍把 `terminal_reason=interrupted` 归成 `failed` 并 `failCloseWithAbort`（`EurekaAgentService.ts:3070-3076,2722-2735`），不读 `terminal_resumable`；这与核“可续中断自动续跑”直接冲突。
   - cherry 把 `lease_expired` 当“三重独立死亡证据”之一来 abort 核（`EurekaAgentService.ts:2741-2761`），而 anyaforger 设计明确 `lease_expired` 只是 fencing、不进死亡原因、`unknown≠dead`（`20261211_模块17_anyaforger-system_设计立项.md:79-83`；`state_axes_shadow.py:30-32,107-109`）。
   - `terminal_resumable` 的“三态（true/false/null 不可判定）”在运行期读面被压成 bool，legacy interrupted 缺 resumable 走 `False` 而非 `None`（`execution.py:842-863,1090,1289-1297,1873-1876`；基线要求 null 不得臆测：`20261213_模块17_三套状态词汇映射基线.md:35-36,112`）。
6. **三套词汇仍未合并**：模块12 `NodeLifecycle`（`ClusterTreeCardModel.ts:162-181,247-305`）与 cherry `SubagentState`（`subagentState.ts:21-30,81-82`）只做了成文映射、保留独立状态机；模块10 黑盒甚至仍是另一套 `SessionStatus`/`FiveState`（`orchestrator.ts:1596-1597`；`types.ts:45-59`；`shared/types.ts:10`）。`SubagentState` 的 `unknown` 是唯一可逆终态（`subagentState.ts:81-82,117-120`），与会话 `lifecycle` 的“未判定、不得压扁终态”是不同语义（基线 B-1：`20261213_模块17_三套状态词汇映射基线.md:104-110`）。

**总判断**：现状是“**直接四轴（部分贯通、live 缺轴） + 旧分散机制（cherry watchdog/registry/terminalFacts、模块10、黑盒）并行**”；`anyaforger` shadow 是一条未接生产的旁路观测岛。若统一到 anyaforger，不是“改消费端字段名”，而是要把 shadow 提升为 canonical、补齐 router/bridge/schema/UI/guard/registry 全链并处理上述语义冲突（见 §⑤）。

---

## ② 依赖矩阵表

> 图例：`axes_shadow` = `execution.py` 的 `axes_shadow` 子结构（`state_axes_shadow.py`）；`模块17四轴` = 核内直接四轴 `lifecycle/liveness/suspend_kind/terminal_resumable`；`旧分散` = `state/terminal_reason/last_status_reason`、9 态 registry、terminalFacts、NodeLifecycle、黑盒环、watchdog 本地判定等。

| 组件（证据） | 状态词汇 | oracle 来源 | 依赖 `axes_shadow`/anyaforger？ | 依赖模块17四轴？ | 修复档 / 主要测试 | 矛盾/漂移点 |
|---|---|---|---|---|---|---|
| 核执行面 `SessionState.frame/list_row`（`execution.py:1042-1100,1116-1121,1183-1199,1203-1263,1353-1387`） | `state`(idle/busy/terminal)；四轴 `lifecycle`(starting/running/completed/failed/interrupted)、`liveness`(active/suspended/stalled)、`suspend_kind`(task/question/io/phase)、`terminal_resumable`；`resumable`、`terminal_pending`、`terminal_reason`、`last_status_reason`；可选 `axes_shadow`（alive/unknown/dead、active/closed） | 内存 `SessionState` + durable 账本（`_reopen_run_locked:3426-3484`；`_terminate_locked:5699-5762`；`reclaim:6762-6858`）；`axes_shadow` 为 `compute_axes` 纯计算 | **仅 flag 开时产出**（`EUREKA_STATE_AXES_SHADOW` 默认关：`state_axes_shadow.py:40,70-80`；`execution.py:1258-1262,1384-1386`）；无消费者 | **是，直接写者/源头**（四轴由 `state/terminal_reason` 等派生：`execution.py:1281-1314`；terminate/reclaim 显式落 resumable：`5726-5753,6802-6807`） | 20261213 四轴 reducer/实施；`test_mod17_four_axes_events.py`、`test_mod17_edge_scenarios.py`、`test_mod17_resume_p3.py`、`test_mod17_reasoning_only_guard.py`、`test_mod17_task_wait_exempt.py`、`test_mod17_orphan_reconcile.py`、`test_mod17_leaf1_api_four_axes.py`；shadow：`test_state_axes_shadow.py`、`test_anyaforger_lease_stall_robustness.py` | ① `run_id` 字符串 `rs<run_start_seq>`（`execution.py:1116-1118,1252`）与 readmodel/事件 `run_id` 整数计数同名异义；② legacy interrupted 缺 resumable 被 `_derive_interrupted_resumable` 归一成 `False` 非 `None`（`842-863,1090`）；③ `axes_shadow.liveness/lifecycle` 与顶层四轴 `liveness/lifecycle` **同名不同枚举**（`state_axes_shadow.py:83-122` vs `execution.py:1249-1251`） |
| 核读模型/投影 `projector.py` + `query.py`（`projector.py:1081-1105,1189-1302,1421-1450,1857-1931,1938-1953`；`query.py:145-208,223-265`） | `rm_session.state` 派生列 + 四轴 `lifecycle/liveness/suspend_kind/run_id/terminal_locked/terminal_resumable`；`rm_terminal(session_id,run_id)` | 事件账本（`session.created/status/terminal/message.user`）；`session.terminal` 首义胜、run 维隔离、idle+lease_expired 不再回收终态 | **否**（完全不读 `axes_shadow`） | **是**（直接四轴 reducer/迁移；`run_id` 整数计数，`session.status idle→starting`） | 20261213 四轴设计/实施、红队六漏洞、20261214 B′；`readmodel/test_mod17_axes_reducer.py`、`readmodel/test_mod17_redteam_reducer.py`、`readmodel/test_leafA_gf1_idle_liveness.py`、`readmodel/test_leafA_redteam_fix_evidence.py`、`readmodel/test_l1_terminal_run_identity.py`、`event/test_leafA_rewind_axes.py` | ① 投影缺 resumable 缺省写 `0`（`projector.py:1873-1876`；`_on_session_created` 等）与“legacy null 不可判定”不合；② `event/rewind.py:219-302` 独立实现同语义（R3 登记需同步：`20261213_模块17_红队六漏洞修复.md:108`）；③ `run_id` 整数 vs 执行帧 `rs<seq>` |
| 核路由 `/session/:id/state` + `/session/status` + `list`（`router.py:344-430,451-469,1266-1294,2395-2437,2572-2625,2824-2852,3032-3061,3086-3173,3174-3243,3448-3464`；`http_api.py:275-305,325-368,527-582,1565-1613`） | `SessionMeta`：`state/lifecycle/terminal_resumable/last_status_reason/terminal_reason`（**无 `liveness`/`suspend_kind`/`run_id` 字段**）；`/session/status` add-only 四轴；`/session/:id` 直接 `state()` + 补 `terminal_resumable` | 活体：shard `/session/:id/state` 经 `_sync` 回填 meta→`meta.frame()`（`router.py:2395-2437`）；durable：readmodel `get_state/list_sessions` → `_durable_state_frame`（`router.py:3086-3173`）；无 readmodel fallback 按事件头重组（`3174-3243`） | **否**（`axes_shadow` 不在 `SessionMeta`/frame/`_sync` 中；bridge 也不认） | **半贯通**：durable 读面含 `liveness/suspend_kind`（`router.py:3159-3163`）；**活体 `SessionMeta.frame()` 仅 `lifecycle/resumable/terminal_resumable`，丢 `liveness/suspend_kind/run_id`**（`router.py:385-430`，`_sync:1266-1294` 只同步 lifecycle/terminal_resumable）；fallback 也无 liveness/suspend_kind（`3233-3235`）；`list_row` 无 lifecycle/liveness/suspend_kind（`451-469`） | 20261213 联动点与接线改造、三套词汇基线、红队六漏洞；`session/test_mod17_leaf1_api_four_axes.py`（fake service 不测 route 活体）；`session/test_redteam_20261215_health_recover.py`（GAP 覆盖 resumable，不覆盖 liveness）；`test_w3_session_status.py` | ① **live vs durable 形状不一致**（liveness/suspend_kind 只在 durable）；② `test_state_idempotency_redteam.py:880-896` 反而断言“router 未提供 optional 轴不得被桥臆造”，把缺轴锁死；③ `/session/status` 活体行由 readmodel 列表补轴（`http_api.py:343-368`），readmodel 关闭时 `SessionMeta.list_row()` 无四轴；④ `http_api` 只有 `_axis_fields` 四键，无 `run_id`/`axes` |
| 桥 U0 `u0_kernel_adapter` 状态视图（`u0_kernel_adapter.py:3960-4015,5004-5046,5173-5250`） | `session_state_view` 1.3.0：必填旧键 + optional `lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable` | 核 `/state` compat 帧（`_tx_state_from_compat` 显式键重建；native 走 `_tx_validate_state_view`） | **否**：`axes/axes_shadow` 不在 `_TERMINAL_STATE_VIEW_OPTIONAL_KEYS`，compat 不搬运，未知键被丢（`5008-5010,5235-5246`） | **仅透传**：6 键按 body 有才拷；缺键不新增（`5235-5246`），不补 live router 丢的 `liveness/suspend_kind`；`run_id` 校验 `^rs[0-9]+$`（`4061,5037-5042`） | 20261212 双态 #8（TransportHealth/comm）；20261215 W1b W1a/s0601 1.3.0；`modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`（rd01/02/04/05/07/09） | ① 桥视图对活体会话缺 `liveness/suspend_kind/run_id`，UI 无法显示 suspended/stalled；② `axes_shadow` 开启也会被静默丢弃（非 503，但无观测）；③ schema 1.3.0 六键无 `axes`，与 anyaforger `StateEnvelope` 无契约对接；④ 版本/错误契约仍有 B04 schema pattern xfail 残余（`20261215_模块8_委派条状态幂等加固批.md:83`） |
| 模块0 `comm_health` / 桥 `/healthz.comm` / cherry `transportHealthz`（`comm_health.py:184-250,589-601,643-660`；`u0_http_bridge.py:4380-4433`；`transportHealthz.ts:47-103`） | comm 四态 `healthy/slow/unknown/dead` → TransportHealth `normal/reconnecting/abnormal/disconnected_confirmed` | 旁路采样缓存 `snapshot()`；桥注入 `bridge_to_kernel` 来自 kernelChannel（`u0_http_bridge.py:4397-4409`） | **否** | **正交，不写 lifecycle**（INV-3：`comm_health.py:198-201,231-234`） | 20261212 双态架构/徽标；`test_comm_health_transport.py`、`test_f34_transport_retire.py`、`test_f34e_transport_wiring_and_root_strict.py`；cherry `sessionStatusView.anyaforger.test.tsx`/`useSessionStatusView.anyaforger.test.ts`（提取 comm） | ① `make_sampler_stub` 明确 TODO 真实旁路采样未接通（`comm_health.py:643-660`），生产更多通道可能是 unknown→abnormal，非“确认断开”；② `transport_health_view()` 与桥 `comm_healthz_block` 都可用但前者仅文档/state_envelope 候选，生产 UI 走后者原 comm 四态自行映射，存在双投影入口 |
| cherry 主进程 `EurekaAgentService` watchdog/reconcile/task truth（`EurekaAgentService.ts:131-174,2475-2813,3014-3114,6235-6273,7000-7035,7117-7128,7255-7343,7369-7454`） | 旧 `state/terminal_reason/terminal_confirmed/last_status_reason` + `suspend_kind=question`；task 对账读 `lifecycle`；不读 `liveness`/`terminal_resumable`（除透传字段） | 桥 `/api/session/:id/state`（经 `/api/session/...` fetch：`7062-7127`）、`/session/status`、SSE 事件、question relay（`kernelQuestionRelay`） | **否** | **部分**：`awaitingHumanOfState` 只读 `suspend_kind=question`（`6255-6262`），task 对账读 `lifecycle` 等价终态（`7284-7340`）；watchdog 主判定仍用旧 `state/terminal/last_status_reason`，**不读 `terminal_resumable`** | 20261211 Phase0 cherry 止血；20261215 W1b/GAP-04/08；`EurekaAgentService.phase0WatchdogReclaim.test.ts`、`watchdogAwaitingHuman.test.ts`、`wp4TerminalReconcile.test.ts`、`d3WatchdogStateSource.test.ts`、`taskTruthKernelState.test.ts`、`stateIdempotency.redteam.test.ts` | ① `interrupted`→`failed`+abort（`3070-3076,2722-2735`）与核 `interrupted(resumable=true)` 自动续跑冲突；② `reclaimed` 旧路径（`3088-3105`）已被核 v2 回收改为 terminal 取代（`execution.py:6654-6687,6762-6858`），成为陈旧/可能死路；③ 用 `lease_expired` 当死亡证据 abort（`2741-2761`）违反 anyaforger unknown≠dead/lease 不入死亡原因（`设计立项.md:79-83`）；④ 活体 router 丢 `liveness/suspend_kind`，仅靠 question relay 才能兜住等待人类；⑤ `parseKernelSessionStateData` 原样 spread，不做四轴归一（`7005-7035`） |
| cherry 渲染层 `useSessionStatusView` + `AgentSessionMessages` + 模块12 `SessionStatusStrip`（`useSessionStatusView.ts:1-14,26-46,73-145,166-260`；`AgentSessionMessages.tsx:1494-1506`；`sessionStatusView.ts:18-37,57,78-137,155-184,197-243`；`SessionStatusStrip.tsx:25-83`） | `Lifecycle`(starting/running/completed/failed/interrupted)、`Liveness`(active/suspended/stalled)、`SuspendKind`(task/question/io/phase)、`resumable`(bool/null)；传输 `TransportHealth`；`SessionStatusView` 仍保留 legacy `SessionLifecycle`(含 suspended/abnormal) 兼容并集 | 核 `/state`（经 IPC `getKernelSessionState` → 桥）；传输 `/healthz.comm`；`lifecycleFromKernelState` 四轴优先、legacy `state/terminal_confirmed` 回落（`99-145`），`stale=true` 不应用（`104-105`） | **否**（无 `axes_shadow` 导入；无 `StateEnvelope`） | **是，主要消费者**：读 `lifecycle/liveness/suspend_kind/terminal_resumable`（`108-119`、`readTerminalResumable:73-81`）；`SessionStatusStrip` 显式显示等待/可续（`sessionStatusView.ts:211-228`；`SessionStatusStrip.tsx:51-81`） | 20261212 双态徽标；20261213 四轴接线（叶2/叶3 AW）；20261213 红队六漏洞 R-A；20261214 L2 部分；`sessionStatusView.anyaforger.test.tsx`（实为双态/传输，不含四轴）、`sessionStatusView.axes.test.ts`、`sessionStatusStrip.axes.test.tsx`、`useSessionStatusView.anyaforger.test.ts`、`clusterTreeCardModel.kernelLifecycle.test.ts` | ① 活体 router 丢 `liveness/suspend_kind` 使真实 UI 对 running+suspended/stalled 退化为 running/null（代码能力有、链路缺数据）；② `SessionLifecycle` 类型仍含 legacy `suspended/abnormal`（`sessionStatusView.ts:22,271-279`）与“新四轴不再混入 legacy”注释（`useSessionStatusView.ts:35`）自相矛盾；③ 20261212 文档残留“resumable 依赖核 `/state.terminal.resumable` 核未提供显式中断”（`20261212_模块12_会话双态显式徽标.md:66-67`）已过时于叶1 `terminal_resumable`；④ 测试名 `anyaforger` 易误以为测 `axes_shadow`，实际测双态/四轴 |
| 模块12 集群树 `ClusterTreeCardModel` + `NodeLifecycle`（`ClusterTreeCardModel.ts:162-181,223-240,247-305,373-403`） | `NodeLifecycle`(preparing/running/stopped/unknown) + `NodeStoppedReason`(completed/terminated/failed/human_terminated/mechanical_stop)；映射输出 `KernelLifecycleProjection = Lifecycle | 'unknown'` + `resumable` | `SubagentState`/block/`lifecycleOfRunState`（映射为 `nodeLifecycleToKernelLifecycle`） | **否** | **仅映射层**：`preparing↔starting`、`running↔running`、`stopped+reason→终态族`、`human_terminated→interrupted(resumable=false)`、`mechanical_stop/无原因→interrupted(resumable=null)`、`unknown→unknown`（不压扁）(`275-305`）；**不带 `liveness/suspend_kind`**（基线 B-2：`20261213_模块17_三套状态词汇映射基线.md:107`） | 20261213 联动点叶2 / 三套词汇基线叶4；`modules/模块12_集群树可视化/src/__tests__/clusterTreeCardModel.kernelLifecycle.test.ts`、`sessionStatusView.axes.test.ts` | ① `NodeLifecycle` 粒度只到 lifecycle，无法表达 blocked/运行中等待(suspended)；② `canReviveLifecycle` 仅 `stopped` 可复活，`unknown` 不可（`ClusterTreeCardModel.ts:398-403`），与会话 `interrupted(resumable=true)` 语义不同，需显式边界；③ `unknown` 与 `SubagentState` 的 `unknown` 终态同名异义（基线 B-1） |
| cherry 子会话编排 `subagentStateRegistry` + `terminalFacts` + `useRunningDelegatedSessions`（`subagentState.ts:1-19,21-30,81-82,91-121,320-352`；`useRunningDelegatedSessions.ts:1-8,80-100,130-189,191-212`；`EurekaAgentService.ts:7255-7454`） | 9 态 `SubagentState`：requested/spawning/running/blocked/settling/succeeded/failed/cancelled/unknown；`TERMINAL_STATES` 含 `unknown`；`terminalFacts` 仅 `cancelled|failed`（`terminalFacts.ts:19`） | `subagentStateRegistry` 投影 + `terminalFacts`（localStorage/内存）+ governance child status + 核 `/state`（task truth 优先：`EurekaAgentService.ts:7306-7343,7388-7397`）+ resumed raw 帧（runId/epoch） | **否** | **仅边界映射/部分读**：`settleTaskChildFromKernelState` 读 `lifecycle` 并映射 completed/failed/interrupted 族（`7284-7340`），不读 `terminal_resumable`/`liveness`/`suspend_kind`；`mapMadokaStatus` 把 `interrupted`→`cancelled`（`subagentState.ts:320-352`）；registry 仍是 UI running/终止唯一投影（`useRunningDelegatedSessions.ts:81-88,191-212`） | 20261215 委派运行条运行态与 UX 增强、幂等加固批；`subagentState.test.ts`、`stateIdempotency.redteam.test.ts`、`SubagentIdempotency.redteam.test.ts`、`delegationRunningIdempotency.redteam.test.ts`、`AgentChat.delegationIdempotency.redteam.test.tsx`、`EurekaAgentService.stateIdempotency.redteam.test.ts`、`ChildSessionCoordinator.idempotency.redteam.test.ts`；桥 `test_state_idempotency_redteam.py` | ① **unknown 语义冲突**：registry 的 `unknown` 是终态（`subagentState.ts:81-82,117-120`），会话 lifecycle 的 unknown=未判定不得压终态（基线 B-1：`104-110`）；② `interrupted` 一律映射 `cancelled`（`348`），丢失 `resumable=true/false` 区分，与四轴可续/不可续冲突；③ `useRunningDelegatedSessions` 依赖 governance 反查+fact 时间窗（`130-189`），与核 `/state` 生命周期不是同源；④ `terminalFacts` 只持久化 cancelled/failed，succeeded 无 fact 的 reload 重开是已知残余（`20261215_模块8_委派条状态幂等加固批.md:86`） |
| 模块10 黑盒真相感知 `sessionRing`/面板（`orchestrator.ts:1575-1629`；`collector/types.ts:44-69`；`shared/types.ts:10`；`ui/panelModel.ts:48-66,284,371-399`；`ui/BlackboxPanel.tsx:468-476`） | `SessionStatus`(idle/opening/running/stopping/succeeded/failed/cancelled/unknown) 用于 `sessionRing`；`FiveState`(ACTIVE/IDLE/ABSENT/UNKNOWN/FAILED) 用于探针/模块矩阵 | `host.sessions.listSessions()`、`listActiveKernelSessionIds()`、`childStatus()`（`orchestrator.ts:1376-1390,1596-1597`）+ 事件流 | **否** | **否**：主会话仅 `active→running/idle`，子会话取 `childStatus`（不是 `lifecycle/liveness/suspend_kind/terminal_resumable`）；无 `suspended/stalled` | 20261215 blackbox 判别/历史窗口修复；`src/collector/__tests__/collector.test.ts`、`e29alpha.test.ts`、`src/ui/__tests__/panelModel.test.ts`、`shared/__tests__/states.test.ts` | ① 独立第三/第四套状态词汇，与四轴/三套映射基线未对齐；若未来当作会话真值会产生漂移（当前 AGENTS 声其不属关键路径/观测域）；② `SessionStatus` 的 `cancelled` 与 `lifecycle interrupted(resumable=false)` 无成文映射；③ `unknown` 语义为 fail-closed 未知，与 registry unknown 终态也不同 |
| 模块17 anyaforger Phase1 shadow（`modules/模块17_anyaforger-system/state_envelope.py:1-48,55-68,127-146,196-301,303-412`；`state_axes_shadow.py:1-33,40-80,83-282`） | 三轴：`liveness`(alive/unknown/dead)、`lifecycle`(active/closed)、`isolation`(attached/isolated/superseded)；信封另有 `observer/coverage/progress/last_action/reason_code/closed_cause/terminal`；#9 双轴 `transport_health` + `session_lifecycle`(starting/running/abnormal/completed/failed/interrupted) | `frame["axes_shadow"]`（`state_envelope.py:303-332`）+ 注入 `transport_health_view`；`compute_axes` 只算不判（`state_axes_shadow.py:186-282`） | **是（仅此岛）**：`axes_shadow` 默认关；`from_frame` 缺即 `ShadowNotAvailable`（`303-332`）；`get_child_state/subscribe/await` 均 `NotImplementedError` 桩（`388-412`）；**无生产模块 import**（仅 `test_state_envelope_stub.py`） | **否/尚未对接**：不使用顶层四轴 `liveness/suspend_kind/terminal_resumable`；仅用 `frame.resumable`（旧 bool，`350-355`）与 `terminal_reason/terminal_pending`；B 轴 `derive_session_lifecycle` 从 axes.lifecycle=closed + terminal_reason 派生（`249-300`），非四轴语义 | 20261211 Phase1 shadow 地基、写平面鲁棒化；`session/test_state_axes_shadow.py`（19 例）、`modules/模块17_anyaforger-system/test_state_envelope_stub.py`、`session/test_anyaforger_lease_stall_robustness.py` | ① 与四轴存在**同名枚举冲突**（shadow `liveness=alive/unknown/dead`、`lifecycle=active/closed` vs 四轴 `liveness=active/suspended/stalled`、`lifecycle=starting/running/...`）；② shadow 的 `lease_expired→unknown` 与 cherry watchdog 把 lease_expired 当死亡证据冲突；③ `derive_session_lifecycle` 未消费四轴 `liveness=suspended/stalled`/`suspend_kind`，统一前需重写；④ 0 生产消费者，不能宣称已被 UI/核 API 依赖 |

---

## ③ 修复项依赖链逐条（文档 → 代码 → oracle）

> 每条给出：文档声明 → 实际代码落点 → 实际依赖的 oracle → 测试。结论均落在“是否 anyaforger shadow / 是否直接四轴 / 是否旧分散”。

### 1. 会话双态显式徽标（`20261212_模块12_会话双态显式徽标.md`）
- 文档：`L37-41` 模块12 纯领域 `sessionStatusView`（comm 四态→TransportHealth，终态仅来自 lifecycle）；`L48-52` `SessionStatusStrip`；`L66-68` `resumable` 依赖核 `/state`。
- 代码：`modules/模块12_集群树可视化/src/domain/sessionStatusView.ts:78-112,115-137,197-243`；`src/view/SessionStatusStrip.tsx:42-83`；cherry `transportHealthz.ts:47-103`（桥 `/healthz.comm`）；`useSessionStatusView.ts:166-260`（`getKernelSessionState` + `getTransportHealth`）；`AgentSessionMessages.tsx:1494-1506`。
- oracle：lifecycle ← 核 `/state`（经桥）；transport ← 桥 `/healthz.comm` 的 comm 四态（`comm_health.py:184-250`）。**不依赖 `axes_shadow` / `state_envelope`**；**依赖直接四轴**（`lifecycle/resumable`，后补 `liveness/suspend_kind`）。
- 测试：`sessionStatusView.anyaforger.test.tsx`（实际双态+transport，`L27-210`）；`useSessionStatusView.anyaforger.test.ts`（四轴 `L18-237`）；`sessionStatusView.axes.test.ts`、`sessionStatusStrip.axes.test.tsx`。
- 漂移：文档残留“核未提供 resumable”已过时；`SessionLifecycle` 仍含 legacy `suspended/abnormal` 兼容并集（`sessionStatusView.ts:22,271-279`）。

### 2. 四轴 reducer 设计 + 实施组级包（`20261213_模块17_会话状态机四轴reducer设计.md` + `...实施组级包.md`）
- 文档：设计 `L24-33` 四轴，`L45-57` 转移表，`L61-68` 8 条硬不变量，`L72-79` 恢复路径只 append 事件，`L81-88` 终态口径；组级包 `L21-46` 契约、`L54-65` 语义裁决、`L93-99` 残差、`L128-185` v2/v3。
- 代码：`execution.py:1042-1100,1203-1263,1281-1314,3426-3484,4042-4072,4094-4159,5666-5762,6654-6687,6762-6858`；`projector.py:1081-1105,1189-1302,1421-1450,1857-1931,1938-1953`；`event/store.py:231-244,736-750`；`event_port.py:416-439`；`query.py:145-208,223-265`；模块12 `sessionStatusView.ts:155-243`。
- oracle：事件账本为唯一真相；`rm_session` 四轴列；`frame()`/`list_row()` 四轴直接投影。**不依赖 `axes_shadow`**（shadow 仅并列 flag 门控：`execution.py:1258-1262,1384-1386`）。
- 测试：`session/test_mod17_four_axes_events.py`（含 task wait/reasoning-only/transient/user interrupt/reclaim，`L270-427`）；`test_mod17_edge_scenarios.py`（`L171-400`）；`test_mod17_resume_p3.py`（`L146-284`）；`test_mod17_reasoning_only_guard.py`；`test_mod17_task_wait_exempt.py`（`L95-205`）；`test_mod17_orphan_reconcile.py`（`L119-265`）；`readmodel/test_mod17_axes_reducer.py`（`L301-779`）；`session/test_mod17_leaf4_schema_contract.py`。
- 漂移：设计 §六-8“恢复只 append 事件”在组级包 §0.4-3 解释为“append 后内存/pool 缓存镜像”，当前代码照后者；`run_id` 语义（见冲突 C6）；legacy null→false（C5）。

### 3. 状态机联动点与接线改造（`20261213_模块17_状态机联动点与接线改造.md`）
- 文档：`L11` 结论“四轴已在核内落地，尚未贯通 API/UI”；`L15-22` 三套词汇；`L26-52` 联动点/缺口（API 未透出、UI 未消费、resumable 未达 UI）；`L61-65` 四叶改造计划。
- 代码：核 API `http_api.py:275-305,325-368,527-582,1565-1613`；`builtin_tools.py:7727-7816`（task_status 四轴+真实 resumable）；`tools/archive_rm_sessions.py`（按 `terminal_locked=1`，见文档 `L153`）；模块12 `sessionStatusView.ts:155-243`、`SessionStatusStrip.tsx:25-83`；cherry `useSessionStatusView.ts:26-145`、`AgentSessionMessages.tsx:1499-1505`。
- oracle：直接四轴 + `rm_session.terminal_locked`。**非 anyaforger shadow**。
- 测试：`session/test_mod17_leaf1_api_four_axes.py:94-380`；`session/test_mod17_leaf4_schema_contract.py`；模块12 axes 测试；cherry `useSessionStatusView.anyaforger.test.ts`。
- 漂移：文档 status=`分析中`（`L5`）但多名叶已闭合；叶1/2/4 后续已落；cherry 叶3 授权缺口基线记录后续由 AW/红队推进（`20261213_三套状态词汇映射基线.md:184,198`；`20261213_红队六漏洞修复.md:74`）；实际活体 router 缺轴仍未解决（见冲突 C1）。

### 4. 三套状态词汇映射基线（`20261213_模块17_三套状态词汇映射基线.md`）
- 文档：`L29-41` 四轴真值；`L45-80` `state`/`NodeLifecycle`/`SubagentState` 映射；`L104-112` B-1..B-5 边界补注与 `resumable` 三态；`L116-123` API/UI 透出契约；`L125-135` cherry 只读审计；`L198-202` 残差。
- 代码：模块12 `ClusterTreeCardModel.ts:247-305`（映射函数）、`sessionStatusView.ts`（四轴类型）；cherry `subagentState.ts:21-30,81-82,320-352`（9 态边界）；`useSessionStatusView.ts:26-38`（只消费核四轴、不合并 registry）；`builtin_tools.py:7796-7816`（task_status 四轴）。
- oracle：`public/schema/session/session_lifecycle.schema.json`(1.0.2→2.0.0) + `rm_session_columns.schema.json`；文档声明为组级共享口径。**非 anyaforger shadow**，但语义上要求与 shadow 的 unknown≠dead/closed≠dead 一致。
- 测试：`clusterTreeCardModel.kernelLifecycle.test.ts`；`test_mod17_leaf4_schema_contract.py`；`test_mod17_leaf1_api_four_axes.py`。
- 漂移：`SubagentState` `unknown` 终态 vs lifecycle 未判定（B-1 已登记但仍是运行期风险：`useRunningDelegatedSessions.ts:165-185` 特意为 unknown 豁免）；`blocked→running+suspended` 需上游四轴，而模块12 `NodeLifecycle` 无 `liveness/suspend_kind`（B-2）；cherry 实际消费 `subagentStateRegistry` 而非 lifecycle（见冲突 C7）。

### 5. 红队六漏洞修复（`20261213_模块17_红队六漏洞修复.md`）
- 文档：`L23-29` schema 2.0.0 补齐 run_id / run 维隔离 / rm_terminal 复合键；`L33-56` V1/V2 created 守卫、GF1 suspend_kind 拒绝、GF2 迁移 BLOCKED、V3/V4 run 维与复合键；`L64-66` cherry 叶3 AW 接线；`L87-109` 续轮 R-A/cold/reconcile/rewind/GF1 收紧/残差。
- 代码：`projector.py:1081-1105,1149-1259,1857-1931,1938-1953`；`event/rewind.py:219-347`；cherry `useSessionStatusView.ts:99-145`；`AgentSessionMessages.tsx:1499-1505`；`u0_kernel_adapter.py`（V3/V4 相关 run 身份/投影）。
- oracle：投影事件账本 + schema 2.0.0；cherry 四轴消费。**非 anyaforger shadow**。
- 测试：`readmodel/test_mod17_redteam_reducer.py`（18 例）、`readmodel/test_leafA_redteam_fix_evidence.py`、`readmodel/test_mod17_axes_reducer.py`、`event/test_leafA_rewind_axes.py`、`useSessionStatusView.anyaforger.test.ts`。
- 漂移：文档 status=`分析中`（`L4`）但已附闭合结论；R3 rewind 四轴独立实现同语义（`L108`）；R4 `AgentSessionMessages.tsx` TS6307 既有；裂缝风险是 `terminal_resumable` 缺省 0 与 null 语义。

### 6. 会话终态 run 维与 UI 复活一致性（`20261214_模块17_会话终态run维与UI复活一致性.md`）
- 文档：`L29-43` R1 丢失 run 身份、R2 丢弃仍推水位、R3 复活后 UI 各面各自为政、R4 无 synthetic 标记；`L50-56` L1=B′ 采用真实库 `run_start_seq` 边界、L2 授权 cherry 三处；`L73-79` 实现步骤（L1 已勾，L2-1..L2-4/L3 未勾）。
- 代码：`event/store.py:699-750`（runtime/event_run_terminal/run_start_seq，文档引用）；`event_port.py:416-439`（`run_opener_seq`）；`projector.py:1879-1931`（默认归当前 run + 显式 run_id 不符隔离 + quarantine）；`readmodel/test_l1_terminal_run_identity.py:72-121`；cherry `useSessionStatusView.ts:104-132`（stale + terminal-before-state 修正）、`EurekaAgentService.ts:7284-7343`（task lifecycle）、`subagentCallbacks.ts`/`useRunningDelegatedSessions.ts`（resumed/reopen/facts 链）。
- oracle：canonical 账本事件序 + `session.terminal` 每 run 恰一次 + `run_start_seq` 边界；UI oracle 仍是 `/state` + registry/terminalFacts。**非 anyaforger shadow**。
- 测试：`readmodel/test_l1_terminal_run_identity.py:72-121`；cherry `stateIdempotency.redteam.test.ts`、`delegationRunResume`/`taskTruthKernelState`（文档 `20261215_模块8_委派运行条运行态与UX增强.md:114`）；`useSessionStatusView` stale 测试（`L200-224`）。
- 漂移：文档 status=`修复中` 且 L2/L3 未勾（`L4,73-79`），但代码已出现 L2-1 的 stale/优先 lifecycle 修正（`useSessionStatusView.ts:104-132`）和 L2-2 task lifecycle 对账（`EurekaAgentService.ts:7306-7343`）；L2-4 synthetic 标记/`stalled→resuming` 未在代码中见明确落点（应仍未闭合）。

### 7. 委派运行条 / 状态幂等加固（`20261215_模块8_委派运行条运行态与UX增强.md`、`...幂等红队剧本.md`、`...幂等加固批.md`）
- 文档：运行条 `L35-46` 终态证据缺口与回灌、复活无显示、桥丢四轴（明确写出 `_tx_state_from_compat` 丢 `lifecycle/liveness/suspend_kind/terminal_resumable/run_id`，仅搬 `run_start_seq`）；`L58-62` 唯一运行真相=核 run 生命周期；`L69-79` W1a–W4；`L101-108` W1a/W1b/W2/W4 台账与 schema 1.3.0；`L118-124` GAP1-7/残余。幂等加固 `L35-44` RG-01..18/M01..08/B01..04；`L69-90` 结果/残余；`L101-108` 结果明细。
- 代码：`u0_kernel_adapter.py:4007-4015,5004-5046,5175-5246`（6 键透传/校验，不认 axes）；`EurekaAgentService.ts:7005-7128`（parser/读 `/state`）、`7255-7454`（task truth 优先核 lifecycle）、`2705-2813`（watchdog）、`6235-6273`（lease/question）；`subagentState.ts:320-352`；`subagentCallbacks.ts`；`useRunningDelegatedSessions.ts:130-212`；`AgentChat.tsx`；`ChildSessionCoordinator.ts`；`terminalFacts.ts`。
- oracle：核 `/state` 四轴（`lifecycle/state/terminal/terminal_resumable/run_id/run_start_seq`）+ 主进程对账（governance/task truth/coordinator/relay）+ 渲染唯一投影 registry+fact+block（文档 `20261215_模块8_委派条状态幂等剧本.md:25-28`）。**不是 anyaforger shadow**；但桥透传四轴时依赖 live router 提供这些字段。
- 测试：`test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`；cherry `EurekaAgentService.stateIdempotency.redteam.test.ts`、`ChildSessionCoordinator.idempotency.redteam.test.ts`、`taskTruthKernelState.test.ts`、`watchdogAwaitingHuman.test.ts`；renderer `stateIdempotency.redteam.test.ts`、`SubagentIdempotency.redteam.test.ts`、`delegationRunningIdempotency.redteam.test.ts`、`AgentChat.delegationIdempotency.redteam.test.tsx`；报告 `redteam_delegation_idempotency_20261215/*_REPORT.md`。
- 漂移/冲突：`reclaimed` 旧假设与 v2 回收矛盾（C3）；`interrupted→failed/abort` 与自动续跑矛盾（C4）；`mapMadokaStatus interrupted→cancelled` 丢 resumable（C5/C7）；桥 schema 1.3.0 仅 6 键不含 axes（C2）；B04 schema pattern xfail 残余。

### 8. anyaforger Phase1 shadow / 写平面鲁棒化（设计立项、Phase1 shadow 地基、写平面鲁棒化）
- 文档：设计立项 `L79-83` 三轴分离、dead 仅独立死亡证据、unknown≠dead、closed≠dead、lease_expired 不进死亡原因；Phase1 地基 `L46-64` 字段映射、`L67-70` 开关隔离/不消费、`L117-133` shadow 与契约提案、`L195-200` 未闭合（Phase2 才消费）；写平面鲁棒化 `L90-98` 三态投影（`axes_shadow.liveness=unknown` for fenced/unknown）、`L79-81`（scan 行）不写终态。
- 代码：`state_axes_shadow.py:40-44,70-80,83-122,186-282`；`execution.py:1258-1279,1384-1386` 仅 flag 门控加键；`modules/模块17_anyaforger-system/state_envelope.py:303-332` 必须 `axes_shadow`，`388-412` 传输/父接口全为桩；`execution.py` 的 lease_fenced/lease_unknown 在 `3810-3885` 一带（文件扫描 `3576-3578,3869-3878`）并写 frame `lease_fenced`（`1217-1219`）。
- oracle：Phase1 自身 oracle = `compute_axes` 纯函数 + `test_state_axes_shadow.py`（`L96-107,107-160,153-245`）；生产 oracle 仍是直接四轴/旧机制，**没有任何消费者读取 shadow**。
- 测试：`session/test_state_axes_shadow.py`（19 例，含 flag off 无键 `107-113`、flag on 旧键等值 `119-128`、lease_expired unknown `153-163`、closed≠dead `178-210`、dead 仅 DEATH_CAUSES `212-221`、heartbeat≠progress `245-271`）；`modules/模块17_anyaforger-system/test_state_envelope_stub.py`（含缺 axes_shadow 抛 `ShadowNotAvailable`，扫描 `L80-90,260-297`）；`session/test_anyaforger_lease_stall_robustness.py`（`L493-508`）。
- 结论：这是**未接生产的 Phase1 shadow 岛**；与生产四轴存在枚举/语义双轨（C2）。

---

## ④ 冲突/不一致（附 file:line）

### C1（高）router 活体读面丢四轴，及测试锁死“缺失不补”
- `SessionMeta` 字段只有 `lifecycle/terminal_resumable/last_status_reason` 等，无 `liveness/suspend_kind/run_id`：`router.py:344-379`。
- `SessionMeta.frame()` 仅输出 `lifecycle/resumable/terminal_resumable`，无 `liveness/suspend_kind/run_id`：`router.py:399-430`。
- `_sync` 只同步 `lifecycle/terminal_resumable`（及旧字段），**不同步** shard 帧的 `liveness/suspend_kind/run_id`：`router.py:1266-1294`；`_apply_view_to_meta` 同样只接 lifecycle/terminal_resumable：`router.py:2824-2852`。
- `state()` 活体路径 `self._sync(meta,payload)` 后返回 `meta.frame()`：`router.py:2422-2437`；durable 路径却输出 `liveness/suspend_kind`：`router.py:3159-3163`；无 readmodel fallback 也无 liveness/suspend_kind：`router.py:3233-3235`。
- `list_row()` 无四轴字段：`router.py:451-469`（`/session/status` 依赖 readmodel 行补齐：`http_api.py:343-368`；readmodel 不可用时活体列表缺轴）。
- 桥对六个 optional 键按 body 透传、不认 axes：`u0_kernel_adapter.py:4007-4015,5235-5246`；因此活体会话经桥后 `liveness/suspend_kind/run_id` 缺失。
- 红队测试显式断言 router 缺省 optional 轴不得被桥臆造：`modules/模块0_核适配层/test_state_idempotency_redteam.py:880-896`（`L888: "run_id" not in router_frame and "liveness" not in router_frame`；`L891-892` 断言 view 不含三键）。这把“缺轴”固化为期望，统一/修复时必须先改此测试。

### C2（高）anyaforger shadow 不可达生产 + 双轨枚举
- shadow 默认关：`state_axes_shadow.py:40,70-80`；`execution.py:1258-1262,1384-1386` 只在 flag 开时加 `axes_shadow`。
- `state_envelope.from_frame` 依赖 `frame["axes_shadow"]`，缺失抛 `ShadowNotAvailable`：`state_envelope.py:303-332`；其 `get_child_state/subscribe_child_state/await_child_outcome` 均未实现：`state_envelope.py:388-412`。
- 桥白名单无 `axes`/`axes_shadow`，compat 重建只拷贝 6 键：`u0_kernel_adapter.py:4007-4015,5008-5010,5235-5246`；TS 代码无任何 `axes_shadow`/`StateEnvelope` 引用（本次全仓文本检索 0 命中，对照 `state_envelope.py` 唯一被 `test_state_envelope_stub.py` 导入）。
- 同名异义：shadow `liveness=alive/unknown/dead`、`lifecycle=active/closed`（`state_axes_shadow.py:49-58,83-122,186-282`；`state_envelope.py:56-61`） vs 四轴 `liveness=active/suspended/stalled`、`lifecycle=starting/running/completed/failed/interrupted`（`execution.py:1245-1256`；`session_status` schema 基线 `20261213_模块17_三套状态词汇映射基线.md:29-41`）。
- `state_envelope` 的 B 轴用 `frame.get("resumable")`（旧 bool，`state_envelope.py:350-355`），不是 `terminal_resumable`；`derive_session_lifecycle` 从 shadow `axes.lifecycle=="closed"`+`terminal_reason` 派生（`249-300`），完全不消费四轴 `liveness=suspended/stalled` 或 `suspend_kind`。
- 设计立项/Phase1 地基也明确 shadow 是“只算不判、Phase2 才消费”：`20261211_...设计立项.md:122-132`、`20261211_...Phase1-shadow地基.md:67-70,117-133,195-200`。

### C3（高）`lease_expired` 的死亡语义 + `reclaimed` 旧路径与 v2 回收冲突
- anyaforger 冻结规则：`dead` 仅独立死亡证据/死亡原因终态；`lease_expired` 是 fencing 事件、不进死亡原因、`unknown≠dead`：`20261211_模块17_anyaforger-system_设计立项.md:79-83`；代码 `state_axes_shadow.py:30-32,43-47,107-109`。
- cherry Phase0/连接韧性 #7 把 `reclaimed`（`idle + last_status_reason=lease_expired`）当“三重独立死亡证据”① 并 `failCloseWithAbort`：`EurekaAgentService.ts:2741-2761,3088-3105,6235-6273`；且 `reclaimed` 注释/文案称“中断(可续)”却执行 abort（`2753-2761`）。
- 核 v2（2026-12-13 人类裁决）已改回收：`reclaim_expired_leases` 终态 `reason=interrupted`、`cause=lease_expired`，**不再写 `session.status(idle)`**：`execution.py:6654-6687,6762-6768,6802-6807`；成功后 `enqueue_resume` 自动续跑：`execution.py:6852-6858`。因此 `idle + last_status_reason=lease_expired` 在 v2 回收路径不再产生（`last_status_reason` 仅残留于 lease_fenced/lease_unknown/旧账本重建：`execution.py:3576-3578,3655-3658,3855-3878,2204-2243`）。
- cherry `phase0WatchdogReclaim.test.ts` 仍以旧 `idle+lease_expired` 造 mock（`L303-324`），可能形成“测试绿但真实回收不进该分支”；且真实回收落 `terminal interrupted` 时反而走 C4 的 `failed/abort` 分支。

### C4（高）可续中断 `interrupted(resumable=true)` 与 watchdog/registry 的 failed/cancelled 语义冲突
- 核：传输瞬态/超时/V1V2/reasoning-only/回收均落 `interrupted(resumable=true)` 并 `enqueue_resume`：`execution.py:4115-4142,4182-4194,5666-5686,5726-5753,6802-6858`；用户显式 stop 才 `resumable=false`（文档 `20261213_四轴设计.md:79,86`；`execution.py:5726-5731`）。
- cherry watchdog `reconcileTurnState`：`reason === 'interrupted'` 返回 `'failed'`（`EurekaAgentService.ts:3070-3075`），`runWatchdog` 对 `failed` 调 `failCloseWithAbort`（`2722-2735`）；且 `reconcileTurnState` 全程不读 `terminal_resumable`/`lifecycle` 的 resumable 三态（`3026-3114`）。这与核自动续跑可同时发生（编译器不感知）。
- cherry task truth `settleTaskChildFromKernelState` 虽读 `lifecycle` 并返回 status `interrupted`（`EurekaAgentService.ts:7284-7340`），但不读 `terminal_resumable`；`mapMadokaStatus` 把 `interrupted` 映射 `cancelled`（`subagentState.ts:320-352`），下游 registry 无法区分“可续自动复活”与“永久取消”；虽 20261215 用 resumed 帧重开兜住一部分，但依赖帧可靠性（`useRunningDelegatedSessions.ts:130-189`；`subagentCallbacks.ts` 大量 reopened 逻辑）。
- 事件层 `request_terminal` 透传 `resumable`/`run_opener_seq`（`event_port.py:416-439`），但 `parseKernelSessionStateData` 仅校验旧字段后原样 spread（`EurekaAgentService.ts:7000-7035`），没有把 `lifecycle/terminal_resumable` 归一成 watchdog 决策语义。

### C5（中）`terminal_resumable` 三态被压扁为 bool，legacy null 丢失
- 基线/设计冻结三态：`true` 可续 / `false` 用户 stop 永久 / `null` legacy 未回填不可判定，null 不得解释为 true（`20261213_三套状态词汇映射基线.md:35-36,112`；`session_lifecycle.schema` 由文档声明）。
- execution：`interrupted_resumable: bool = False`（`execution.py:1090`）；`_derive_interrupted_resumable` 缺 `resumable` 字段返回 `False`（`execution.py:842-863`）；`_terminal_resumable_value` 对 interrupted 始终 `bool(self.interrupted_resumable)`（`1289-1297`）；因此运行帧对 legacy interrupted 输出 `terminal_resumable=False` 非 `None`。
- projector：`_on_terminal` 缺 resumable 时 `resumable = 0`（`projector.py:1873-1876`）；仅迁移脚本对存量矛盾行保留 `terminal_resumable=NULL`（组级包 `L93-99` 提到 legacy run_id=0/terminal_resumable NULL；迁移结果 `L120`）。
- cherry：`readTerminalResumable` 明确区分显式 `terminal_resumable`、`resumable` 别名、`terminal.resumable`（`useSessionStatusView.ts:74-81`）；但上游 execution 对 legacy 不给 null，UI 会走“不可续/失败语义”而非“不可判定”。
- `state_envelope` 同样读 `frame.resumable` 而非 `terminal_resumable`（`state_envelope.py:350-355`）。

### C6（中）`run_id` 同名异义：字符串 `rs<seq>` vs 整数 run 计数
- 执行帧把 `run_id` 定义为 `f"rs{run_start_seq}"`：`execution.py:1116-1118,1252`；`run_start_seq` 是 run 起点 seq（`1116-1118`）。
- readmodel/事件层 `run_id` 是**整数 run 计数**（0/1/2，`rm_session.run_id`，`rm_terminal` 复合键 `(session_id, run_id)`）：设计 `20261213_四轴设计.md:92-94`；`组级包 L37-45` 明确“run_id 整数计数，不是 rs<seq> 字符串”；`projector.py:88-93,152-180,1435-1444,1883-1913`；`event/store.py:736-750` 的 `event_run_terminal` 用 `run_start_seq`；`event/rewind.py:196-209,281-286` 用整数 run_id。
- 桥 schema 1.3.0 的 `run_id` optional 校验为 `^rs[0-9]+$`（`u0_kernel_adapter.py:4060-4061,5037-5042`）；cherry `runIdOfKernelEvent` 先读 `event.run_id` 字符串否则 `run_start_seq`→`rsN`；`runIdOfKernelStateView` 先读 `state_view.run_id` 否则 `run_start_seq`/`terminal.run_start_seq`（`EurekaAgentService.ts:6310-6335`）。同一字段名跨层含义不同，统一/迁移时易错（当前靠可选键缺失+fallback 规避，router live 又缺 `run_id` → 多走 `run_start_seq`）。

### C7（中）`SubagentState` 的 `unknown` 终态 / `interrupted→cancelled` 与会话 lifecycle 边界仍有缝
- registry：`TERMINAL_STATES=['succeeded','failed','cancelled','unknown']`，`unknown` 唯一可逆终态，`deriveProjections.isTerminal` 包含 unknown：`subagentState.ts:13-15,81-82,117-120`。
- 基线已警告“unknown 一词两义，不得把 isTerminal 当可写 lifecycle 依据”：`20261213_三套状态词汇映射基线.md:104-110,200`。
- 实际 `useRunningDelegatedSessions` 对所有记录（含 unknown）读 `projectSubagentState`，仅 unknown 额外放行治理反查（`useRunningDelegatedSessions.ts:147-185,191-212`）；`mapMadokaStatus` 把 `interrupted` 直接归 `cancelled`（`subagentState.ts:320-352`），没有 `terminal_resumable` 分支；`settleTaskChildFromKernelState` 虽用 lifecycle 但只输出 `'interrupted'`（`EurekaAgentService.ts:7284-7340`）。
- 结果：registry 的 `cancelled` 与 lifecycle 的 `interrupted(resumable=true)` 非一一对应；对自动续跑的新 run 只能依赖 resumed 帧/fact 机制重开（`useRunningDelegatedSessions.ts:130-152`；`subagentCallbacks.ts`；文档 `20261215_模块8_委派条状态幂等加固批.md:49-52,77-79`）。

### C8（中）模块10 黑盒仍是独立旧词汇，未与四轴/三套映射接轨
- `SessionStatus` 八态含 `opening/stopping/succeeded/cancelled/unknown`：`modules/模块10_黑盒真相感知/src/collector/types.ts:45-59`；`sessionRing` 主会话仅 `active→running / idle`、子会话取 `childStatus`：`collector/orchestrator.ts:1596-1597`；`FiveState` 是探针/模块矩阵判定：`src/shared/types.ts:10`；`panelModel.ts:48-66,284,371-399`；`BlackboxPanel.tsx:468-476`。
- 该模块不导入模块17/四轴/ axes_shadow（本次检索无命中），其状态源 = 宿主 `listSessions/listActiveKernelSessionIds/childStatus` + 事件流（`orchestrator.ts:1376-1390`）。它属于观测域（模块10 AGENTS 已声明不属关键路径），但若“统一到 anyaforger”清单未明确排除，它会成为第四套词汇漂移源。

### C9（低-中）文档状态/口径与代码现状漂移
- `20261214_模块17_会话终态run维与UI复活一致性.md`：`status: 修复中`（`L4`），步骤 L1-3/L1-4 勾、L2-1..L2-4/L3 未勾（`L73-79`）；但实际代码已有 stale 守卫与 lifecycle 优先（`useSessionStatusView.ts:104-132`）和 task lifecycle 对账（`EurekaAgentService.ts:7306-7343`）。文档未同步。
- `20261213_模块17_状态机联动点与接线改造.md` `status: 分析中`（`L5`）；`20261213_模块17_红队六漏洞修复.md` `status: 分析中`（`L4`）而正文已给闭环结论（`L68-103`）。
- `20261212_模块12_会话双态显式徽标.md:66-67` 仍称“resumable 依赖核 `/state.terminal.resumable` 核未提供显式中断”，但叶1 已提供 `terminal_resumable`（`execution.py:1253-1256`；`http_api.py:1597-1612`；`builtin_tools.py:7801-7811`）。
- `builtin_tools.py` task_status 工具描述仍写 `state (idle/busy/terminal)`（扫描 `builtin_tools.py:196-198`），返回体虽已补四轴（`7796-7816`）；`/session/status` 的 `_axis_fields` 仅四键（`http_api.py:275-305`），无 `run_id`/`axes`。

### C10（低）Transport 轴的生产接线仍是“缓存+注入”最小集
- `comm_health.make_sampler_stub` 标注 TODO 真实旁路采样未接（`comm_health.py:643-660`）；桥 `/healthz.comm` 只注入 `bridge_to_kernel`（来自 kernelChannel：`u0_http_bridge.py:4397-4409`），其余通道可能 unknown→abnormal。属双态轴的数据源残差，非状态机四轴核心冲突，但会影响“连接波动”呈现的可信度。

---

## ⑤ 若要统一到 anyaforger，必须重做/改动的清单

> 前置裁决（人类）：先定 canonical 形态——(A) 以 anyaforger `StateEnvelope`/`axes_shadow` 为唯一 canonical，四轴降为其投影/重命名；或 (B) 反向把 anyaforger 收缩为四轴的观测器（不改变四轴 canonical）。下面是“统一到 (A) anyaforger”所需重做/改动；若选 (B) 则至少需修 C1/C3/C4/C5 并让 shadow 只读四轴。

### A. 核内 canonical（执行 + 读模型 + 账本）
1. `modules/模块i_EurekaProkaryon/session/execution.py`
   - 取消 `axes_shadow` 仅 flag 门控或将其提升为必出 canonical（`1258-1262,1384-1386` → 重新对齐 `state_axes_shadow.py:70-80`）；决定 `axes_shadow` 与四轴同名枚举如何合并（建议 axes 内部重命名为 `liveness3`/`run_state` 或四轴迁移到 anyaforger 枚举）。
   - 统一 `run_id` 语义：`frame` 内 `run_id`（`1116-1118,1252`）与事件/readmodel 整数 `run_id` 二选一或改名为 `run_start_ref`；同步 `event_port`/`projector`/`rewind`/桥 schema/ cherry `runIdOfKernelEvent/StateView`。
   - 修 `_derive_interrupted_resumable`/`terminal_resumable` 三态（`842-863,1289-1297`）避免 legacy null→false；与迁移规则 `组级包 L93-99` 一致。
   - 处理 `state_axes_shadow.compute_axes` 与四轴 `liveness_state` 的关系（`state_axes_shadow.py:83-117` 的 `liveness_state` observer health 与顶层四轴 liveness 不能混用）。
2. `readmodel/projector.py` / `event/rewind.py`
   - 若 canonical 改 anyaforger，`rm_session` 四轴列与 `StateEnvelope` 字段的映射/持久化需成文；`_on_session_status`/`_on_terminal`/`_open_new_run`（`projector.py:1189-1302,1857-1931,1421-1450`）以及独立重算 `rewind.py:219-347` 双侧同步，避免 R3 双实现漂移（`20261213_红队六漏洞修复.md:108`）。
   - 修正缺 resumable 缺省 `0`（`projector.py:1873-1876`）与会话 `terminal_resumable` 三态契约（若保留 null=不可判定）。

### B. 核读 API（router / http_api / builtin / archive）
3. `session/router.py`
   - `SessionMeta` 增加/同步 `liveness/suspend_kind/run_id`（现缺失：`344-379,1266-1294,2824-2852`），`frame()`/`list_row()`/`_apply_view_to_meta` 输出（`399-430,451-469`）；`state()` 活体路径与 durable/frame 形状统一（`2395-2437` vs `3159-3163`，fallback `3233-3235`）。
   - 若 canonical 带 axes，`SessionMeta`/`_sync` 需承载/透传 `axes` 或在核内把 axes 投影成四轴字段（二选一，禁双源）。
4. `session/http_api.py` / `session/builtin_tools.py` / `tools/archive_rm_sessions.py`
   - `_axis_fields`（`http_api.py:275-305`）按新契约扩展（`run_id`/`axes` 若 public schema 新增）；`/session/:id` 不再靠“补 `terminal_resumable`”补丁（`1597-1612`）；`/session/status` 活体读面补轴不依赖 readmodel 完整性（`325-368,527-582`）。
   - `task_status` 输出/hint 同步（`builtin_tools.py:196-198,7796-7816`）；归档条件保持 `terminal_locked` 真实终态。

### C. 桥 / U0 / public 契约（s0601 + Geass）
5. `public/schema/session/` 与 `public/schema/terminal/session_state_view.schema.json`
   - 若要把 anyaforger `axes`（`StateEnvelope` 或 `axes_shadow` 子集）透给消费者：必须走 `s0601`（Geass）新增 optional `axes`，升 MINOR，更新 `CHANGELOG.md`/版本 pin；同时明确与现有 6 optional 键的映射（`lifecycle/liveness/...` 是否保留兼容）并更新基线文档 `20261213_三套状态词汇映射基线.md`。
   - 修 B04 `run_id` schema pattern 尾部换行残余（`20261215_模块8_委派条状态幂等加固批.md:83`；adapter 已 `fullmatch`）。
6. `modules/模块0_核适配层/u0_kernel_adapter.py` / `u0_http_bridge.py`
   - `_TERMINAL_STATE_VIEW_OPTIONAL_KEYS`/`_tx_validate_state_view` 增加 `axes`（及值域/不变量校验），`_tx_state_from_compat` 映射 `axes_shadow`→`axes` 或按新四轴（`4007-4015,5004-5046,5235-5246`）。
   - 使 compat 不静默丢 axes；版本 pin 同步（`u0_http_bridge.py`/`session/activation.py` 见 `20261215_...运行条...md:108`）。
   - 更新 `test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`（特别是 `L880-896` 必须改）。

### D. 模块17 anyaforger 本体
7. `modules/模块17_anyaforger-system/state_envelope.py`
   - `from_frame` 兼容真实四轴/新 canonical（`303-332`）；`resumable` 改读 `terminal_resumable`（`350-355`）；`derive_session_lifecycle` 消费 `liveness=suspended/stalled`+`suspend_kind` 或把四轴映射到其 SessionLifecycleAxis（`249-300`），不得丢 blocked/等待语义。
   - 明确 `liveness`(alive/unknown/dead)/`lifecycle`(active/closed) 与四轴的名称映射并写契约测试；实现 `get_child_state/subscribe_child_state/await_child_outcome` 传输（当前桩 `388-412`）或明确 Phase2 边界。
   - transport A 轴接 `comm_health` 真实采样/映射（`comm_health.py:589-601,643-660`；`state_envelope.py:196-246`）。

### E. Cherry UI / 主进程
8. `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
   - `parseKernelSessionStateData` 归一 `axes`/四轴（`7000-7035`）；`reconcileTurnState` + `runWatchdog` 改用 `lifecycle`/`terminal_resumable`，停止把 `interrupted(resumable=true)` 判 `failed`+abort（`2705-2813,3026-3114`）。
   - 退役/对齐 `reclaimed` 旧路径（`3088-3105,6235-6273`）与核 v2 reclaim（`execution.py:6654-6858`）；移除/重评“`lease_expired` 当死亡证据”（`2741-2761`）以匹配 `unknown≠dead`/`lease_expired` fencing 语义。
   - `settleTaskChildFromKernelState`/task truth 消费 `terminal_resumable`/新 axes（`7284-7454`）。
9. `src/renderer/.../useSessionStatusView.ts` / `AgentSessionMessages.tsx` / 模块12
   - `lifecycleFromKernelState`（`99-145`）改为消费新 canonical axes（或四轴与 axes 的显式投影）；保留 stale 守卫；`SessionStatusStrip`/`sessionStatusView` 去除 legacy `SessionLifecycle` 的 `suspended/abnormal` 兼容并集或明确仅内部兼容（`sessionStatusView.ts:22,271-279`）。
   - `AgentSessionMessages.tsx:1499-1505` 透传新字段；模块12 `NodeLifecycle` 映射（`ClusterTreeCardModel.ts:247-305`）需覆盖 suspended/stalled 或声明只到 lifecycle 粒度。
10. cherry 子会话编排 `subagentStateRegistry` / `mapMadokaStatus` / `terminalFacts` / `useRunningDelegatedSessions`
   - 显式映射 `interrupted(resumable=true/false/null)` 到 registry/block 与 UI（当前 interrupted→cancelled：`subagentState.ts:320-352`），不得丢可续性；`unknown` 终态与 lifecycle unknown 必须隔离（`subagentState.ts:81-82,117-120`；基线 B-1）。
   - 若统一到 anyaforger，registry 持有/消费 `axes`/四轴 fields；否则至少使其 task truth 与 lifecycle 对齐且写测试覆盖自动续跑/用户 stop 两路径（`useRunningDelegatedSessions.ts:130-212`）。

### F. 测试 / 文档 / 验证
11. 修改锁死旧形状的测试：`modules/模块0_核适配层/test_state_idempotency_redteam.py:880-896`（router 缺轴不得臆造）→ 改为 router 活体与 durable 同形断言；补 live router `liveness/suspend_kind/run_id`、桥 `axes` 透传、UI suspended/stalled 真链路测试（当前 `useSessionStatusView.anyaforger.test.ts` 仅 mock `/state`）。
12. 重跑/更新测试集合：
    - 核：`session/test_mod17_*`、`readmodel/test_mod17_*`、`session/test_state_axes_shadow.py`（flag 默认/开启双态需重定）、`session/test_anyaforger_lease_stall_robustness.py`、`session/test_redteam_20261215_*`；模块17 `test_state_envelope_stub.py`。
    - 桥：`test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`、handshake/version pin 测试。
    - cherry：`useSessionStatusView.anyaforger.test.ts`、模块12 `sessionStatusView.anyaforger.test.tsx`/`axes.test.ts`/`sessionStatusStrip.axes.test.tsx`、`EurekaAgentService.phase0WatchdogReclaim.test.ts`（须改 reclaimed 形状）、`watchdogAwaitingHuman.test.ts`、`taskTruthKernelState.test.ts`、`stateIdempotency.redteam.test.ts`、`SubagentIdempotency.redteam.test.ts`、`delegationRunningIdempotency.redteam.test.ts`。
13. 文档同步（rules-6 先写后改）：`20261213_三套状态词汇映射基线.md`、`20261213_联动点与接线改造.md`、`20261214_会话终态run维...md`（status/L2/L3 与实际对齐）、`20261212_模块12_双态...md` 残留口径、`20261213_红队六漏洞修复.md` status 与 R3 rewind 双实现、`20261211_Phase1-shadow地基.md` Phase2 消费清单；并决定是否把 anyaforger `axes` 纳入 `public/schema` 1.4.0（或 2.0.0 MAJOR）。

### G. 建议的“不统一也能先修”的止损（与 anyaforger 选择无关）
- 修 C1：router live 四轴补齐（`liveness/suspend_kind/run_id`）+ 更新锁死测试；桥不加 axes 也可让 UI 真正显示等待/可续。
- 修 C3/C4：cherry watchdog 对齐 v2 reclaim + `terminal_resumable`（区分可续自动续跑 / 用户 stop），移除 lease_expired 死亡证据或收窄至 anyaforger 允许的独立证据集。
- 修 C5/C6：三态 null 归一与 `run_id` 命名消歧；补 `rewind` 与 projector 语义同步测试。

---

## 附：本次检索到的“未闭合/残余”证据索引（供主线程裁决）

- `20261212_模块12_会话双态显式徽标.md:65-69`：续跑入口后端未接、resumable 依赖核 terminal、comm 未接线时 abnormal、未过 G2。
- `20261213_模块17_会话状态机四轴实施组级包.md:93-99,112,160`：rm_terminal 无 resumable 列、run_id 迁移期 0、模块12 组件未接 liveness/suspendKind、transport 未接、真实运行活测未做。
- `20261213_模块17_三套状态词汇映射基线.md:198-202`：cherry 授权缺口（历史）、B-1/B-2/B-5、lifecycleFromKernelState 半新（后续已部分修）。
- `20261213_模块17_红队六漏洞修复.md:80-85,105-108`：R-A、R-count、rewind 独立重算、既有环境红、GF1 边界、RefResolver。
- `20261214_模块17_会话终态run维与UI复活一致性.md:73-79`：L2-1..L2-4/L3 未勾（文档状态）。
- `20261215_模块8_委派运行条运行态与UX增强.md:118-124`：GAP-1 已收口、GAP-4 3s grace、GAP-6 5min 新鲜窗、GAP-7 测试强度、既有失败、活测待人类。
- `20261215_模块8_委派条状态幂等加固批.md:82-90`：B04 schema xfail、Inputbar 多块 stop-all、R-M1、succeeded 无 fact reload、Bridge `_bp2_state_view_problem` 未校验、既有失败、活测待人类。
- `20261211_模块17_anyaforger-Phase1-shadow地基.md:195-200`：shadow 未启用消费、Phase2 全待，`isolation` 无事实、real provider 活测未做。
