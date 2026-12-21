# F34 · B0 v3 · 既有资产复用取证（只读分析）

> ⚠️ **superseded（v6/v7 权威，2026-10-19）**：**冲突处以 `ledger/B0_design.md` v7 为准**。已知冲突行：本件 §「不要设计 per-dispatch `hangWindow`」+ 实例/env 覆盖主张 —— **与人类裁 ⑦（仅 per-task、动核）相反**，作废；参数名以 `hangWindow` 为准（非 `hangMs`）。

> **锚位**：`f34-subagent-hang-guard` B0 v3 设计输入（GN-004 二审 §⑬ 指出的「既有资产未盘点」补件）。
> **取证方式**：只读代码/契约原文，行号级引用；**未修改任何代码/文件**（本文件为唯一产出）。
> **取证日期**：2026-10-19。
> **结论口径**：区分三种状态——**可直接复用**（现成实现可直接调用）/ **可复用其契约或模式**（语义可借用，实现需新增适配）/ **不可复用为判据**（存在语义错位，只能作辅助证据）。

---

## 〇、结论摘要（先给判定）

1. **动作面有现成实现，但不是「无副作用单会话终止」**：cherry 侧 `stopGovernanceChild` / `terminateClusterNode(...,'node')` 已封装「§5.5 越权闸门 → 解析核 id → interrupt → 三态确认 → 终态帧」，**可直接复用为 F34-E 的终止入口**；但其底层核 `abort` 仍会按 `parentSessionId` 递归取消后代（`run-state.ts` `cancelBackgroundJobs`），**BLK-1 不会被复用消解**，必须由 v3 的 E-1 定向改核补「单会话终止模式」。
2. **确认面有现成的「三态确认」模式，但没有「卡死确认」语义**：`ChildSessionCoordinator.stop`（`interrupt → pollBusy → false 才 failed(human_aborted)`）与 `pollKernelSessionIdle` 可直接借用节奏与三态红线；但它们的 `idle = 不在 busy 集`，**无法区分「runner 已消失」与「runner 仍在但无事件」**，也不能证明「终止已生效」。F34 须新增「确认窗口 + 最后活动证据 + 终止结果」三元确认。
3. **活动面没有可复用的「最后活动时钟」**：`u0_subagent_state.reconcile_stale` 的 `asOf` **只在状态迁移时刷新**（同态 `apply` 直接返回，见 `L336-355`），且生产写面只喂 `session.status`（`u0_task_subagent_synthesizer.py L141-159`），**不能当「窗口内零增量」判据**；`kernel busy mirror` 只有 busy/idle，**不是活动流**。F34 必须新建 per-session last-activity 注册表，信号源取桥 SSE 全帧（含 `delta`）。
4. **上报有现成运输，但没有「送达被阻塞父」的能力**：cherry `sendClusterParentMessage`（`POST /api/session/:parent/prompt`）是现成的机→父投递；但父若阻塞在 `task` 上（case C），prompt 不会被处理。`subagent_signal` 契约当前 **`additionalProperties:false` 且无 `payload`**，**不能承载结构化「疑似卡死」**；无论加 `payload` 还是加新枚举，**都必须走 s0601**（v2「复用 notification 不改契约」不成立）。
5. **参数面可低改动扩展**：`u0_subagent_signal._load_limits` 与 `u0_subagent_batch._load_limits` 都按 `properties.timeouts.properties.*.default` **自动读取新键**（`L118-123` / `L91-96`），新增 `hangMs` 无需改加载器；但 `subagent_limits.schema.json` 的 `timeouts.additionalProperties=false`（`L38`），必须走 s0601 MINOR。
6. **没有 `GET /session/:id/children`**：核 v2 protocol 无此端点（`opencode/packages/protocol/src/groups/session.ts` 的端点清单 `L109-360` 无 children）；cherry 的会话树派生走「拉全量 session + `parentID` BFS」`kernelTreeDescendants`（`L5072-5103`）。F34 的树/所有权判定复用这一派生方式，不复用不存在的端点。

---

## 一、逐资产盘点表

> 说明：「可复用于」列为 F34 四环——**终止 / 确认 idle / 活动态 / 上报**。  
> 「复用方式」= 可直接调用、可借用契约/模式、或仅作辅助证据。

### A. cherry 主进程（F34-E 侧 / 可被 E 侧直接调用）

| # | 资产 | 位置（行） | 现有能力 | 可复用于 F34 的哪一环 | 复用方式 | 缺口 |
|---|---|---|---|---|---|---|
| A1 | `stopSessionCascade` + `kernelTreeDescendants` | `EurekaAgentService.ts L5047-5250`；树派生 `L5072-5103` | 会话树全集派生（registry 腿 `sessionRelay.layeredDelegation` + kernel 腿全量 session parentID BFS）；busy 过滤；逐子走既有停止链；kernel-only 直停 + `pollKernelSessionIdle` 确认；在途去重 `sessionCascadeInflight`；S4 观测报告 | **终止**（子树）/ **树枚举** | **可直接复用**：F34 需要「终止某会话的整棵子树」时直接调用；其 `kernelTreeDescendants` 可作为「会话树 + 所有权谓词」的现成派生器（BFS + 环保护 `L5089`） | 这是**子树级**，不是 F34 默认的「单会话终止」；依赖 cherry 映射（`getKernelSessionMapping` `L5151/5170`），kernel-only 会话无 cherry 父名；底层 abort 仍递归（BLK-1） |
| A2 | `stopGovernanceChild` | `L4760-4861` | §5.5 越权闸门（`guardChildAction` `L4766`）→ cherry→核 id 解析（`L4768`）→ 未解析 fail-close（`L4772-4778`）→ task 类短路（`L4799-4817`）→ 治理首停 + unknown 回收腿（`L4818-4848`）→ 协调器 `interrupt → pollBusy` 三态确认 → 唯一出口终态帧（`L4850-4859`） | **终止 / 确认 idle** | **可直接复用**：F34-E 终止单会话的**首选入口**；返回 `ChildLifecycleStatus`（`failed/succeeded/unknown`），已含「HTTP 200 不是证据」与「unknown 不等于已停」纪律 | ① 底层 `interruptKernelSessionById` 打的是核 `abort`，**后代会被级联取消**（BLK-1）；② 终止原因固定为 `human_aborted`（`L4855`），无法表达 `hang_suspected/timeout`；③ 无「最后活动」入参，无法把仲裁证据写入终态帧 |
| A3 | `terminateClusterNode` | `L4918-4952` | f27 WP-D 单节点/子树终止：节点域直接走 `stopGovernanceChild`；subtree 域再走 `stopSessionCascade`；返回 `ok = isGovernanceStopConfirmedState(state)`（`L4947`，仅 `failed/succeeded` 为真） | **终止 / 确认** | **可直接复用**：F34-E 的「终止并确认」语义与它完全同构；`ok` 的三值判定（unknown/idle/stopping 均非确证 `L4356-4358`）可直接作为 F34 的「终止确认」口径 | 同上：无 hang 原因；node 域的 `ok` 只代表协调器终态，不代表核 runner 真实退出；无升级/上报 |
| A4 | `ChildSessionCoordinator.stop` | `ChildSessionCoordinator.ts L49-65, L166-223` | 停止确认闭环：`interrupt` → `pollBusy` 三态（`true=busy / false=确认停止 / 'unknown'=无证据`）→ 仅 `false` 结算 `failed(human_aborted)`（`L203-210`）→ 超时落 `unknown`（`L213-214`）→ `unknown` 可重试（`L180-190`）；`stopConfirmations` 防重复（`L191-192`） | **终止 / 确认 idle** | **可直接复用其模式**：F34-D 外部看护无 cherry 协调器时，按同一三态循环实现「abort → poll → 仅 false 才确认」；F34-E 则直接经 A2/A3 使用现成协调器 | 默认 `confirmIntervalMs=200 / confirmAttempts=10`（`L195-196`，约 2s）；`stopGovernanceChild` 覆盖为 50×40（`EurekaAgentService.ts L159-160/4815-4816`）。**2s 窗口对「卡死 abort」过短**；`unknown` 只是「无证据」，不能升级/上报；不记录最后活动 |
| A5 | `pollKernelSessionIdle` | `EurekaAgentService.ts L4424-4444` | 轮询 `getKernelBusySessionIdsCoalesced()`，`busy` 集不含该 id ⇒ `false`（确认 idle）；单次异常继续轮询；到上限 ⇒ `'unknown'` | **确认 idle** | **可直接复用**：F34-E 终止后的确认循环；三态口径与 A4 一致 | `idle = 不在 busy 集`：核重启/会话消失/runner 已死都表现为「不在表」⇒ **假确认**；窗口默认 10×200ms（`L4432-4433`），`stopSessionCascade` 用 40×50ms（约 2s）；无退避/无升级 |
| A6 | `interruptKernelSessionById` / `WithRetry` | `L4360-4422` | 桥 `POST /api/session/:id/interrupt`（`L4366-4370`，超时 `INTERRUPT_TIMEOUT_MS=5s` `L100`）；传输级失败单次退避重试（`L4406-4421`） | **终止** | **可直接复用**：F34-E 的实际 abort 发送；重试策略可直接沿用 | 只发不确认（确认由 A4/A5 做）；桥不可达时返回 false；`INTERRUPT_TIMEOUT_MS=5s` 对 hung 场景可能偏短但可配 |
| A6b | `interruptGovernanceChildConfirmed` / `tryGovernanceChildInterruptOnce` | `L4173-4244` | 治理子中断单发：桥 `/api/governance/child/:sid/interrupt`（`L4180-4183`，5s 超时）；HTTP ok 且桥答非 false 才算受理（`L4193-4196`）；传输级失败单次退避重试（`L4229-4243`）；P3 观测日志（`L4186-4192`） | **终止（治理族专用）** | **可直接复用**：F34-E 对 Geass/Homura/GN-004 子会话的 abort 发送；与 A6 并列（治理端点 vs 会话流端点） | 只发不确认；治理端点对 task 类子会话注定 `{ok:false}`（A2 `L4790-4793` 已说明）；需配合 A15/A5 确认；重试仅传输级 |
| A7 | kernel busy mirror | `L3628-3743`；`applyKernelBusyMirrorEvent L3670-3688`；`seedKernelBusyMirrorFrom L3691-3703`；`probeKernelBusyNearRealTime L3710-3736`；`getSessionRunningState L3761-3780` | 用核原生 `session.status`（busy/retry/idle）维护 in-process busy 集；seed = 真实 `/session/status` 快照；1200ms 有效期（`L3651-3654`）；未就绪/过期/断连回退 coalesced；不可达 `'unknown'`；**绝不构造 idle**（`L3636-3639`） | **活动态（仅 busy/idle 门）** / **确认 idle 的快路径** | **可直接复用为「活跃态谓词」**：F34 的 E-5（只仲裁 running/busy）可读 `probeKernelBusyNearRealTime` / `getSessionRunningState`，避免对 idle/awaiting_human 会话误触发 | **不是活动时钟**：只认 `session.status`，不认 `message.part.*`/`delta`；TTL 1.2s 后回退 HTTP；随主进程死亡；`getSessionRunningState` 对 `'unknown'` 返回 `running:false`（`L3771-3773`）——**「无证据」被投影成「不在跑」**，F34 不能直接拿它当「确认已停」 |
| A8 | `getKernelBusySessionIds` / `Coalesced` + 桥 `/api/session/status` | `L3840-3913`；桥路由 `u0_http_bridge.py L1633-1636` | 直连桥 `GET /api/session/status` → 核 `GET /session/status`；返回 busy/retry id 全集；coalesced 短 TTL 单飞；异常上抛（fail-closed） | **活动态 / 确认 idle** | **可直接复用**：F34-D 外部看护的批量活动/存活查询（一次取全集，避免 N 次 HTTP）；也是 A5 的数据源 | 空表 = 无 busy；**不在表 ≠ 已终止**（会话可能已消失）；不能区分「从未启动」与「已结束」；无 per-session 最后活动时间 |
| A9 | turn watchdog | 常量 `L106-125`；实现 `subscribeTurn L1452-1628`；`runWatchdog L1511-1558`；`reconcileTurnState L1647+` | 每回合一个「无事件窗口」计时器：**每个事件重置**（`L1579-1580`）；默认 90s（`L110`）；超窗 → 经桥 `GET /api/session/:sid/message` 对账；`completed` 收口 / `busy` 重臂（上限 20 窗 ≈30min `L118`）/ `stalled` 失败关闭 / 桥不可达 3 次退避后失败关闭（`L1547-1557`） | **活动态（计时模式） / 确认（历史对账）** | **可复用其模式**：①「每个事件重置计时器」正是 F34 需要的活动语义；②「对账而非盲判」的流程可借；③ `reconcileTurnState` 的历史证据读法可借 | **仅根回合**（`subscribeTurn` 绑定主会话 invoke），**不覆盖 subagent 会话**；**只失败关闭、不 abort 会话**；90s 与 F34 的 15min 语义不同；busy 重臂上限 30min 是「回合」不是「会话生命周期」；没有父/上级上报 |
| A10 | `emitChildTerminalFrame` | `L4610-4758` | 终态帧：`subagent-terminal` + `terminal/reason/cause` + `atMs`；同子同终态幂等（`L4688-4695`）；路由到呈现父频道，回退 actor（`L4696-4706`）；`sessionStreamBus.publish` + dirty 兜底（`L4729-4738`）；失败 best-effort 不破坏停链（`L4739-4746`） | **上报（UI/渲染层）** | **可直接复用**：F34 终止后向 f27/渲染层广播「已终止（疑似卡死）」；`cause` 是内部 raw 枚举（`L4652`），可 add-only 扩为 `hang-suspected`（非 public 契约） | 只到渲染层/父频道，**不是机→父 agent 的语义消息**；`terminal` 只允许 `failed/succeeded/cancelled`（`L4631`），无「疑似」态；`reason` 只允许 `error/human_aborted/timeout`（`L4633`），无 `hang` |
| A11 | `sendClusterParentMessage` | `L4975-5036` | 机→父投递：空留言短路 → §5.5 越权闸门（`assertClusterMessageAuthorized L4994`）→ cherry→核 id 归一（`L4996`）→ 未解析 fail-close（`L4998-5004`）→ `POST /api/session/:parent/prompt`（`L5006-5014`）→ 仅「HTTP ok 且桥答非 false」才算 delivered（`L5018`）→ 传输失败返回 `bridge-error`（`L5027-5034`） | **上报（机→父）** | **可直接复用**：F34-E 的「向直接上级发疑似卡死」现成运输；鉴权、id 归一、fail-close、不伪造成功都已具备 | **父被阻塞时 prompt 不会被处理**（case C）——送达 ≠ 生效；无 payload 结构（只有纯文本 `text`）；无重试/队列/墓碑；`actorSessionId` 必填（`L4963-4970`），看护进程需有合法 actor |
| A12 | `settleFromParentTaskPart` | `L3974-4009` | 父会话 task tool part 反查：`metadata.sessionId == 子核 id`；`state.status = pending/running ⇒ running`；`completed ⇒ succeeded`；`error ⇒ failed`；出生宽限窗 180s（`L3935`）；父消息 TTL 15s + 单飞（`L3942-3971`） | **确认（父侧证据）** | **可复用为第二证据源**：F34 确认 task 类子会话的终态时，可读父侧 task part；尤其适合「runner 消失但父 part 仍 running/error」的判定 | 父本身卡死时该证据可能不更新（case C）；只适用 task 类（依赖父消息里的 task part）；不覆盖治理族子会话；不是活动时钟 |
| A13 | 会话树/所有权闸门 | `guardChildAction` 调用点 `L4766`；`assertClusterMessageAuthorized L4962-4973`；`sessionRelay.layeredDelegation L5142-5143`；`parentOf` 用于终态帧 `L4697` | 严格祖先校验（FORBIDDEN/MISSING_ACTOR fail-loud）、森林父子关系、呈现父频道解析 | **终止 / 上报（授权与路由）** | **可复用**：F34-E 的「谁能终止/上报谁」直接走既有闸门；树关系用 `layeredDelegation`/`parentOf` | 仅 cherry 侧内存/DB 森林；F34-D 外部看护无法直接调用；跨实例/跨支线所有权谓词仍需自建（B0 §2.3） |
| A14 | 历史消息证据 | `fetchKernelSessionMessages L2214+`；`reconcileTurnState L1647+` | 读核会话消息投影（含 part/time/finish），用于回合完成对账 | **活动态（最后活动时间） / 确认** | **可复用为兜底**：SSE 丢失时用消息历史推断「最后一条 part 时间」与「是否终态」 | 轮询成本高；流式 `delta` 不落库（GN-004 二审已证），**活动判断会漏**；不能作为主活动源 |
| A15 | `getGovernanceChildStatus` / `isGovernanceChildBusy` | `L4275-4283`；`GOVERNANCE_TERMINAL_STATUSES L4261-4268` | 治理子会话事务状态查询；终态词表（`execution_succeeded/failed/rejected` 等）视为收口 | **确认 idle（治理族专用）** | **可复用**：治理族（Geass/Homura/GN-004）子会话的停止确认，可与核 busy 双源互证 | 只覆盖治理上交会话；task 类无上交记录（`L4790-4793` 已述）；不是活动时钟 |

### B. U0 桥 / 核适配层（F34-D 侧 / 可被外部看护直接调用）

| # | 资产 | 位置（行） | 现有能力 | 可复用于 F34 的哪一环 | 复用方式 | 缺口 |
|---|---|---|---|---|---|---|
| B1 | `interrupt_session` | `u0_kernel_adapter.py L793-807` | `POST /session/:id/abort`；空闲 no-op；核不可达/非 2xx 抛 `KernelConnectionError`；超时抛 `KernelTimeoutError` | **终止** | **可直接复用**：F34-D 外部看护（或桥内）发 abort 的底层函数；桥已有 `/api/session/:sid/interrupt` 路由（`u0_http_bridge.py L1324`，handler `L1751-1758`） | 无确认、无重试、无「单会话 vs 子树」模式；`abort` 仍触发核递归取消（BLK-1）；桥路由无 body |
| B2 | `fetch_session_busy` | `L979-1005` | `GET /session/status`；`type != idle` ⇒ busy；**会话不在表 ⇒ False**（注释明示「核重启后旧会话消失」`L997-1001`）；形状漂移 fail-closed | **确认 idle** | **可直接复用**：单会话确认；三态可由调用方包装（异常 → `'unknown'`） | **不在表 = False** 是设计性语义，不是「已终止」证据；不能区分 runner 消失/会话删除/从未运行 |
| B3 | `fetch_busy_session_ids` | `L1008-1030` | 一次取 busy/retry 全集；空表 = 无处理中；形状漂移 fail-closed | **活动态 / 确认 idle** | **可直接复用**：外部看护的批量活动查询，避免 N 次 HTTP | 同上：全集只表达 busy，不表达「最近一次活动」；不覆盖「runner 已死但状态表残留」 |
| B4 | 事件归一/映射 | `_map_v1_event L1569-1612`；`_map_part_delta L1540-1565`；`session.status` 归一 `L1598-1607`；part 映射 `L1608-1611` | 把 V1 `message.part.updated/delta` 映射为 `session.next.*`；`session.status` 归一为 `{sessionID,status}`；`delta` 保留在桥流（`L1553-1562`） | **活动态（信号源）** | **可直接复用**：F34 的活动白名单按桥面事件名（`session.next.text.delta/reasoning.delta/tool.*/step.*` + `session.status`）采集；**不要按 DB 的 `message.part.delta` 采**（不落库） | 桥事件名与核原生名不同（词表错配风险，GN-004 BLK-3）；`server.heartbeat` 需排除；多客户端 loop 会重复消费（需 dedup） |
| B5 | 桥 SSE 转发 loop | `u0_http_bridge.py L2379-2406` | 每帧：治理消费入队（`L2383`）→ task 子会话合成（`L2391-2395`）→ 全局透传（`L2398`）→ 读状态机 `running_sessions`（`L2400-2407`） | **活动态（tap 点）** | **可作为活动时钟的 tap 点**：在 `L2391` 同点更新 per-session last-activity；或由外部看护作为 SSE 客户端订阅 `/api/event` 自行计时（不改桥） | 桥死则 tap 死（I2 要求检测器独立）；多 SSE 客户端共享合成器幂等集，但活动 tap 需自己 dedup；`server.heartbeat` 会进 loop |
| B6 | `u0_subagent_state` 状态机 + 投影 | `u0_subagent_state.py`：常量 `L64-80`；`map_kernel_event L225-242`；`apply L336-355`；`is_stale/reconcile_state L267-274`；`reconcile L410-418`；生产封装 `L462-513` | 9 态唯一状态机；`running`/`unknown`/`failed(timeout)` 合法路径（`L83-95`）；`running_sessions()`、`project_session()`、`settle_session()`；`reconcile_stale()` 把陈旧非终态扫成 `unknown`（30min `L65`） | **活动态（投影） / 确认（状态落账）** | **可复用投影与结算**：F34 判定后可用 `settle_session(child,'failed','timeout')` 落「超时终止」；用 `project_session`/`running_sessions` 给 f27/UI 提供状态 | **`asOf` 只在状态迁移时更新**：`apply` 在同态早退（`L339-340`），重复 `busy` 不刷新 ⇒ `reconcile_stale` 是「迁移年龄」不是「活动年龄」；`map_kernel_event` 不认 `message.part.*`/`delta`；**出生写面**只覆盖 task 签名子会话，`session.status` 写面对所有 sessionID 生效但只承载 busy/idle（见 B7）；`reconcile_stale` **无生产调用者**（仅定义/测试），不是运行中的看护 |
| B7 | `u0_task_subagent_synthesizer` | `L106-183`；birth feed `L141-143`；status feed `L155-159`；finish `L167-174` | tap `session.created/updated/status`，按 `task.ts` title 签名合成 `subagent-start/finish`；把 `busy/idle` 喂状态机；idle 时 `settle_session(succeeded)`；幂等/有界排除集 | **活动态（状态机写面）** | **可直接复用**：task 类子会话的出生/结束投影；F34 可在此同点记录最后活动 | 只喂 `session.status`，不喂 part/delta；`start/finish` 只合成带 title 签名的 task 子会话（治理桥 spawn 无签名，`L135-136`；status 喂状态机则对所有 sessionID 生效）；不覆盖所有 subagent 类型；不能作为活动时钟 |
| B8 | `u0_subagent_signal` 协议 | `_load_limits L102-124`；`SIGNAL_TYPES L70`；`BLOCKED_TIMEOUT_POLICIES L82`；`build_signal L235-266`；`validate_signal L268-297`；`resolve_blocked_timeout L522-535`；`resolve_delivery L445-462` | 冻结 SignalEnvelope（8 字段）；路由/穿透/回传计划；blocked 超时三选一（escalate_one/default_decision/unknown）；**禁止静默悬挂** | **上报（信封/路由）** | **可复用信封与路由**：F34 的「疑似卡死」可按 `level=L2`、`route=escalate_one`、`scope=node` 构造；`resolve_delivery` 给出 target/path（但需自己投递） | **无 payload 字段**（见 C1）；`BLOCKED_TIMEOUT_POLICIES` 是 blocked 态专用、仅 3 值，不能直接表达「abort + 上报」；`resolve_delivery` 无生产调用者，实际投递须另接 A11/B1；`DEFAULT_LIMITS` 启动期一次加载，运行期不热更 |
| B9 | 核会话枚举（无 children 端点） | `u0_kernel_adapter.py` 无 `children` 函数；`opencode/packages/protocol/src/groups/session.ts L109-360` 无 `/session/:id/children` | 核 v2 只提供 `session.list/get/history/...`；子会话关系在 `Session.Info.parentID` | **树枚举 / 所有权** | **复用「全量列表 + parentID BFS」模式**：cherry `kernelTreeDescendants L5072-5103` 是现成参考；F34-D 外部看护调用 `GET /api/session` 分页（cherry `listKernelSessionsFromKernel L6417-` 是现成实现参考）后自建 BFS | **不存在** `GET /session/:id/children`——不要在设计里引用；全量列表有分页/deadline/旧路由降级复杂度（cherry 已处理 `L6406-6456`）；跨实例需按所有权谓词过滤 |

### C. 契约层

| # | 资产 | 位置（行） | 现有能力 | 可复用于 F34 的哪一环 | 复用方式 | 缺口 |
|---|---|---|---|---|---|---|
| C1 | `subagent_signal.schema.json` | `SignalEnvelope L12-59`；`additionalProperties:false L14`；required `L15`；`signalType` 枚举 `L33-37`；无 `payload` | 4 类信号：`question_card/awaiting_human/notification/governance_status`；8 个必填字段；严格闭合 | **上报（语义/路由）** | **仅可复用外壳**：`notification` + `level=L2` + `route=escalate_one` + `scope=node` 可表达「通知上级」；结构化详情无处安放 | **无 payload**：会话 id 可用 `originatorSessionId`，但「沉默时长/最后活动摘要/终止结果」**没有字段**；`additionalProperties:false` 使任何附加字段直接非法；v2 的「复用 notification 不改契约」**不成立** |
| C2 | `subagent_limits.schema.json` | `timeouts L34-59`；`additionalProperties:false L38`；`required [spawnMs,blockedMs,settleMs] L37`；`defaults L60-87` | spawn 30s / blocked 300s / settle 10s；超时策略「升级一级/默认决策/unknown，禁止静默悬挂」；缺失字段按 defaults 补齐 | **参数面** | **可扩展**：新增 `hangMs`（默认 900000）后可被 `_load_limits` 自动读取（见 §三） | 当前无 hang 键；`timeouts` 闭合（`L38`）⇒ 必须改契约；`defaults.timeouts` 也闭合（`L74`）；加载器只读 top-level `timeouts.properties.*.default`，不读 `defaults.timeouts` |
| C3 | `subagent_state.schema.json` | 状态/转移 `L10-59`；`FailureKind` `L35-42/L79-83`；`unknown` 可逆 `L58` | 9 态；`running → failed(timeout)` 合法（`L55`）；`running → unknown` 合法（`L57`）；`unknown → failed` 可逆（`L58`）；`timeout` 是既有 failureKind | **确认（状态落账）** | **可直接复用**：F34 终止后可落 `failed(timeout)`（或先 `unknown` 再 `failed(timeout)`）；`isRunning/isTerminal` 投影可给 f27 | 契约没有「hang」failureKind；若需区分「疑似卡死」与普通 timeout，要么复用 `timeout` + payload/原因字段，要么新增枚举（s0601）；不能把 `unknown` 当「已终止」 |
| C4 | U6 信号 payload | `u0_governance_consumer.py L1160-1188` | U6 的 signal dict 含 `payload`（`L1166`），可承载 `source/question/request_id` 等；`publish(signal)` 走网关 | **上报（人可见）** | **可复用其 payload 形态作为「人可见通知」**：F34 可发 `notification` + payload 给 U6/f27 | 这是**机→人**网关信号，不是 E58 `SignalEnvelope`；`subagent_signal` 契约与 U6 signal 是两套结构；不能拿来当「机→父 agent」运输 |

---

## 二、F34 动作面接法建议

### 2.1 终止（abort + 确认 idle）

**建议接法（F34-E，cherry 侧）**

```
仲裁器判定 hang
  → terminateClusterNode(childSessionId, 'node', actorSessionId)   // A3，内部 = A2
      → stopGovernanceChild(childSessionId, actor)
          → guardChildAction(...)                                   // A13 越权闸门
          → resolveGovernanceChildId(...)                           // A2 L4768
          → task 类短路 / 治理首停                                  // A2 L4799-4848
          → ChildSessionCoordinator.stop(kernelSessionId, {
                interrupt: interruptKernelSessionById,              // A6
                pollBusy: probeKernelBusyNearRealTime               // A7
             })
          → emitChildTerminalFrame(...)                             // A10
  → sendClusterParentMessage(parentSessionId, 结构化文本, actor)     // A11
  → emitChildTerminalFrame / U6 notification                        // A10 / C4
```

**可复用**

- `terminateClusterNode(...,'node')` 的「终止并确认」语义（A3）。
- `stopGovernanceChild` 的鉴权、id 归一、fail-close、协调器确认、终态帧（A2）。
- `ChildSessionCoordinator.stop` 的三态红线：**只有 `probe === false` 才结算 `human_aborted`**（A4 `L203-210`）。
- `interruptKernelSessionByIdWithRetry` 的传输级单次重试（A6 `L4406-4421`）。
- `probeKernelBusyNearRealTime` 的 push 快路径（A7），失败回退 coalesced，不构造 idle。

**必须新增**

1. **E-1 单会话终止模式**：现有 `abort` 会递归取消后代（`run-state.ts` `cancel` → `cancelBackgroundJobs`，`L77-143`；`task.ts` 前台注册子 job `L272-285`），复用 A2/A3 **不能**得到「只终止本级」。必须在核侧加「不递归」模式（或由 F34 明确接受级联并改判据）。
2. **hang 原因**：现有终态只写 `human_aborted`（A2 `L4855`），F34 需要 `hang_suspected`/`timeout`；建议用 `failed(timeout)`（C3 已合法）+ 结构化 payload/帧字段表达 `hang`，避免新增 failureKind。
3. **确认窗口与升级**：现有确认约 2s（50×40 / 200×10），F34 需要「abort 后 N 秒未确认 → 重试/收窄/上报」；可复用 A4 循环但要把 `attempts/interval` 参数化并加上升级动作。
4. **终止证据三段**：`abort 已发` ≠ `runner 已停` ≠ `会话已收口`。建议确认判据 = `idle 证据` + `确认窗口内无新 part` + `状态机落 failed(timeout)`；三者缺一记 `unknown`，不得报「已终止」。
5. **所有权谓词**：复用 A13 的严格祖先校验；外部看护另建 `{project_id, agent, 树根 id}` 谓词（B0 §2.3）。

**建议接法（F34-D，本工程侧外部看护）**

```
看护进程（独立于被监视会话）
  → 发现窗口内零活动
  → POST <bridge>/api/session/<sid>/interrupt        // B1 / 桥 L1324
  → 轮询 GET <bridge>/api/session/status             // B2/B3
      → 不在 busy 集 ⇒ 候选 idle
      → 读 GET /api/session/:sid/message 的最后 part 时间 // A14 / B4 兜底
  → 确认/未知/升级
  → 上报：POST <bridge>/api/session/<parent>/prompt  // A11 同款端点
    或写 U1 事件 + UI/blackbox 可见通道
```

**可复用**：B1/B2/B3、桥路由、A4 的三态模式、A14 的历史证据兜底。  
**必须新增**：外部看护自己的确认循环（不能依赖 cherry 内存协调器）、deadline/资源护栏（§4.16）、所有权谓词、上报运输的父可达性处理。

### 2.2 确认证据源（建议分层）

| 层 | 证据源 | 现成实现 | 能证明什么 | 不能证明什么 |
|---|---|---|---|---|
| ① 快路径 | `session.status idle` 事件 → busy mirror | A7 `L3670-3688` | 核报告该会话 idle | 事件可能丢失；mirror 1.2s 过期；断连即失权威 |
| ② 轮询真相 | `GET /session/status` busy 集 | A5/A8/B2/B3 | 核当前不认为该会话 busy | 「不在表」≠「已终止」（核重启/会话消失/从未运行） |
| ③ 最后活动 | 桥 SSE 最后帧时间 / 消息历史最后 part 时间 | B4/B5/A14 | 会话最后确实动过的时间 | `delta` 不落库，历史兜底会低估活动；桥死则无 |
| ④ 父侧 task part | `settleFromParentTaskPart` | A12 | task 子会话在父侧的状态（pending/running/completed/error） | 父卡死时不更新；仅 task 类 |
| ⑤ 治理事务 | `getGovernanceChildStatus` | A15 | 治理子会话事务终态 | 仅治理族；task 类无记录 |
| ⑥ 状态落账 | `settle_session(child,'failed','timeout')` | B6/C3 | F34 自己的终态记录（可查、可投影） | 不是外部真相；不得用它替代①② |

**建议判据**：`确认已终止` = ② 在确认窗口内持续为 idle（至少 2 次采样）**且** ③ 在窗口内无新活动 **且** ⑥ 已落终态；否则 `unknown` 并升级。**禁止**仅凭 ② 的单次「不在 busy 集」报「已终止」（A5/B2 的已知假确认面）。

### 2.3 上报运输

| 目标 | 现成实现 | 复用方式 | 缺口 / 建议 |
|---|---|---|---|
| 直接父 agent | A11 `sendClusterParentMessage`（E 侧）/ 桥 `POST /api/session/:parent/prompt`（D 侧） | 直接调用；鉴权、id 归一、fail-close 已具备 | 父被阻塞时 prompt 不生效（case C）→ 必须定义**降级可见通道**（根/UI/U1 事件）并显式标记 `delivered:false`，不得假装送达 |
| 渲染层 / f27 | A10 `emitChildTerminalFrame` + `sessionStreamBus.publish` | 直接调用；可加 `cause:'hang-suspected'`（内部 raw 枚举 add-only） | 只到 UI，不是父 agent 语义消息；`terminal` 无「疑似」态，需另发 `notification` 或扩展 raw |
| 人类 / 治理信号 | U6 `publish(signal)`（C4） | 发 `notification` + `payload`（人可见） | 不是 E58 信封；不要与父 agent 上报混为一条通道 |
| 跨进程/审计 | U1 `events.jsonl` / 桥 `_sse_bus_publish` | 写治理事件（已有 append-only 日志） | 需要新事件类型/字段登记；日志不是「送达」 |

**结论**：**运输可复用，送达不可假设**。F34 必须把「已投递」与「已被父处理」分开记录；后者在 case C 形态下只能靠 E-3（pending promotion / 更上层 / UI）解决。

---

## 三、参数面：`subagent_limits.timeouts.*` 扩展可行性

### 3.1 可行性（已核实）

- `u0_subagent_signal._load_limits` `L118-123`：
  ```python
  tprops = (doc.get("properties", {}).get("timeouts", {}) or {}).get("properties", {}) or {}
  for key, spec in tprops.items():
      if isinstance(spec, dict) and "default" in spec:
          timeouts[key] = spec["default"]
  ```
  ⇒ **新增任何带 `default` 的 `timeouts.*` 键都会被自动装入 `DEFAULT_LIMITS.timeouts`**，无需改加载器。
- `u0_subagent_batch._load_limits` `L91-96` 是同一逻辑的第二份实现，**同样自动读取**；两处需同步验证。
- `SignalProtocol._normalize_limits` `L136-139` 只校验 `timeouts` 是对象，然后**原样拷贝**；因此 `DEFAULT_PROTOCOL.limits['timeouts']['hangMs']` 可直接读到。
- **但**：`subagent_limits.schema.json` 的 `timeouts` 是 `additionalProperties:false`（`L38`），`defaults.timeouts` 也是（`L74`）；**不在契约里加键，任何带该键的配置都会被判非法**。

### 3.2 建议扩展

```jsonc
// public/config_template/subagent_limits.schema.json（示意，实际走 s0601）
"timeouts": {
  "properties": {
    "spawnMs":  { "type": "integer", "minimum": 0, "default": 30000 },
    "blockedMs":{ "type": "integer", "minimum": 0, "default": 300000 },
    "settleMs": { "type": "integer", "minimum": 0, "default": 10000 },
    "hangMs":   { "type": "integer", "minimum": 0, "default": 900000,
                  "description": "会话窗口内零活动的判定阈值（默认 15min）；0 = 关闭仲裁。命中后按 F34 策略终止+上报。" }
  }
}
```

- **推荐键名**：`hangMs`（与 `blockedMs/settleMs` 同风格；含义 = 无活动窗口）。
- **默认值**：`900000`（15min，对齐人类指令）。
- **是否加入 `required`**：**不建议**。`timeouts.required` 当前是 3 键（`L37`）；把 `hangMs` 设为可选 + `default`，老配置可继续通过校验，`_load_limits` 仍能拿到默认值。
- **`defaults.timeouts`**：建议同步加同名键（保持模板一致性），但同样**不加入 required**；`_load_limits` 实际只读 top-level，`defaults` 是模板/文档面。
- **特批（突破 15min）**：`task` 工具 schema 在核基线内不可加参（B0 v2 已确认）⇒ **实例级/env 覆盖**（如 `EUREKA_HANG_IDLE_MS`）+ 配置表；不要设计 per-dispatch `hangWindow`。
- **测试用短窗口**：15min 超 §4.16 单次测试 5min 上限 ⇒ 必须支持 env/实例覆盖到 5~30s；契约默认值不变。

### 3.3 s0601 要件（参数面）

| 要件 | 内容 |
|---|---|
| 变更类型 | **MINOR**（新增可选字段，纯 additive；不删字段、不改类型、不反转必填） |
| 版本 | `subagent_limits.schema.json` `@version 1.0.0 → 1.1.0`；描述头部同步 |
| CHANGELOG | 记录新增 `timeouts.hangMs`、默认值、影响面（`u0_subagent_signal` / `u0_subagent_batch` 加载器自动读取；看护进程消费） |
| 契约测试 | ① 合法：含 `hangMs` 的配置通过 + `_load_limits` 读到 900000；② 缺省：老配置通过 + 默认补齐；③ 非法：负数/非整数/`additionalProperties` 额外键被拒；④ 0 = 关闭语义 |
| rubric | 字段描述/默认值/取值范围/超时策略全覆盖（rules-3 §五） |
| 消费者同步 | 两个 `_load_limits` 的取值断言；F34 看护读取点；文档/README 参数表 |
| 流程 | public/ 保护 → **不得直接编辑**；`governance_submit` contract → Geass → 人类批准；变更档 `.trae/documents/YYYYMMDD_模块0_*.md` |
| 回滚 | 删除 `hangMs` 即回 1.0.0 行为（但已写入的配置需同步移除；schema `additionalProperties:false` 会拒绝） |

**额外缺口（需在实现期补）**：`_normalize_limits` 不校验 `timeouts` 各值的类型/范围（只保证是对象）。若 F34 直接信任 `hangMs`，非法值（字符串/负数）会进入看护。建议在 F34 读取点做 fail-loud 校验，或顺带在 `_normalize_limits` 增加校验（后者属代码改动，需变更档）。

---

## 四、信号契约面：承载「疑似卡死」的可行方案

### 4.1 现状硬约束

- `subagent_signal.schema.json` `SignalEnvelope`：`additionalProperties:false`（`L14`），`required` 8 字段（`L15`），**无 `payload`**。
- `signalType` 闭合 4 值（`L33-37`）；`level` L1/L2/L3（`L38-42`）；`route` local/escalate_one/escalate_root（`L43-47`）。
- `u0_subagent_signal.SIGNAL_TYPES` `L70` 与契约同步闭合；`validate_signal` `L278-279` 直接拒绝非枚举值。
- 因此：
  - **不能**「复用 notification + 随便加字段」——`additionalProperties:false` 会拒绝。
  - **不能**把「沉默时长/最后活动/终止结果」塞进 `routeTrace` 或 `requestId`——语义错位，且 `routeTrace` 是审计轨迹（`L78-79` 注释）。
  - 任何承载方案都**必须 s0601**（契约变更），v2 的「不改契约」结论应撤回。

### 4.2 方案对比

| 方案 | 契约改动 | 语义 | 消费者影响 | 评价 |
|---|---|---|---|---|
| **P1：复用 `notification` + 新增可选 `payload`** | `SignalEnvelope.properties.payload`（object，optional，`additionalProperties:true` 或受控 schema）；`required` 不变 | 「通知上级」+ 结构化详情；`payload.kind='hang_suspected'` 区分 | 老 producer 不受影响；老 consumer 若用旧 schema 校验会因 `additionalProperties:false` 拒绝新信封 → 需同步升级；`SIGNAL_TYPES` 不变 | **推荐首版**：最小语义扩张，不动闭合枚举；F34 的判别靠 `payload.kind`。适合「先打通、后细分」 |
| **P2：新增 `signalType='hang_suspected'` + `payload`** | 枚举 + 新字段 | 一等「疑似卡死」语义；f27/UI 可直接按类型分流 | 所有闭合枚举消费者（`SIGNAL_TYPES`、校验、路由、U6 映射、测试）都要改；跨版本混跑风险高 | 语义最清晰，但**消费者面大**；建议在 P1 稳定后作为 MINOR 演进，或与 f27 状态模型一起做 |
| **P3：不加 E58 契约，另发 U6 `notification` + payload** | 不改 `subagent_signal`；走 U6 信号 | 人可见通知 | 不能作为「机→父 agent」的结构化协议；与 E58 双轨 | **不推荐单独用**；可作为 P1 的「人可见」补充通道 |
| **P4：只写 U1 事件/日志，不造信号** | 新事件类型登记 | 审计可查 | 父 agent/UI 不可见 | 仅作兜底，不作为主上报 |

**推荐**：**P1 首版**（`notification` + optional `payload`，`level=L2`、`route=escalate_one`、`scope=node`），`payload` 建议字段：

```jsonc
{
  "kind": "hang_suspected",
  "childSessionId": "ses_...",
  "parentSessionId": "ses_...",
  "silenceMs": 900123,
  "windowMs": 900000,
  "lastActivityAt": "2026-10-19T06:00:00.000Z",
  "lastActivityType": "session.next.tool.called",
  "detectedAt": "2026-10-19T06:15:00.000Z",
  "termination": {
    "attempted": true,
    "confirmed": false,
    "state": "unknown",
    "abortSentAt": "2026-10-19T06:15:01.000Z",
    "confirmWindowMs": 5000
  }
}
```

- `originatorSessionId` = 被疑卡死子会话；`routeTrace` 由 `escalate` 逐层追加（`u0_subagent_signal.escalate L324-392`）。
- 若父不可处理，`termination.confirmed=false` 且 `delivered` 另记；不要用 `notification` 假装「已上报成功」。

### 4.3 s0601 要件（信号面）

| 要件 | 内容 |
|---|---|
| 变更类型 | **MINOR**（新增可选 `payload`；不删字段、不改类型、不反转必填）。若新增 `signalType` 枚举值，仍按 MINOR 但**须列消费者清单并同步**；若消费者无法兼容，按 MAJOR 协调 |
| 版本 | `subagent_signal.schema.json @version 1.0.0 → 1.1.0` |
| CHANGELOG | 新增 `payload`（可选）、字段语义、`kind` 取值、兼容性说明（旧信封仍合法；新信封需新版校验器） |
| 契约测试 | ① 旧 8 字段信封通过；② 带 `payload` 的 `notification` 通过；③ 非法 `payload` 类型/缺必填子字段被拒；④ 未知顶层字段仍被拒（保持 `additionalProperties:false`）；⑤ `routeTrace` 与实际路由一致（I6.2） |
| 代码同步 | `SIGNAL_TYPES`（P2 时）、`build_signal` 增加 `payload` 参数、`validate_signal` 增加 payload 校验、`_publish_question_signal`/U6 映射（若复用） |
| 流程 | `governance_submit` contract → Geass → 人类；变更档；public/ 保护 |
| 回滚 | 移除 `payload` 字段/参数；旧信封路径不变 |

---

## 五、推荐 + 验证判据

### 5.1 推荐（按优先级）

1. **动作面：复用，不另造停止路径。**
   - F34-E 用 `terminateClusterNode(...,'node')` / `stopGovernanceChild`（A2/A3）。
   - F34-D 用 `interrupt_session`（B1）+ `fetch_session_busy/ids`（B2/B3），按 A4 三态模式实现确认。
   - **但必须同时落 E-1（单会话 abort）与 E-2（结构化取消原因）**；否则复用只能得到「级联终止 + human_aborted」，不满足 F34 语义。

2. **活动面：必须新建 per-session last-activity 时钟，不复用 `reconcile_stale`。**
   - 信号源：桥 SSE 全帧（B4/B5），白名单含 `session.next.*.delta/tool.*/step.*` + `session.status`，排除 `server.heartbeat`；按 `sessionID` 归属。
   - 活动时钟：每个事件刷新 `lastActivityAt`（同 session 单调更新）；**不要**用 `u0_subagent_state.asOf`（只在迁移时更新）。
   - 活跃态门：复用 A7/B2 的 busy/idle + `awaiting_human` 排除，避免对空闲/等待人类会话误触发。
   - 树级豁免：父在等待活跃子时，用子树最后活动时间（逐层取 max）豁免；但须声明上界（B0 v3 §12.6 要求）。

3. **确认面：三态 + 双证据 + 升级。**
   - `abort` 后按 A4 循环确认；`false` 才允许结算；`unknown` 不得当已停。
   - 确认证据 = ② busy 集 idle + ③ 最后活动无新增 + ⑥ 状态落账；仅②单次不够（A5/B2 假确认面）。
   - 超窗未确认 → 升级（重试/收窄/上报），不得静默。

4. **上报面：复用运输，显式记录「送达/未送达」。**
   - E 侧：`sendClusterParentMessage`（A11）为主；`emitChildTerminalFrame`（A10）给 f27/UI；U6（C4）给人可见。
   - D 侧：桥 `/api/session/:parent/prompt`（A11 同端点）+ U1 事件 + UI/blackbox。
   - 父被阻塞时：记录 `delivered=false`，走降级可见通道；不要用 prompt 的 HTTP 200 当「已处理」。

5. **参数面：`timeouts.hangMs=900000` + env 覆盖；s0601 MINOR。**
   - 复用 `_load_limits` 自动读取（B8/§三）；不要新增第二套配置加载器。
   - 特批 = 实例/env 覆盖，不做 per-dispatch。

6. **信号面：P1（notification + optional payload）首版；P2（新枚举）后置。**
   - 先打通「结构化上报 + 父投递」；`payload.kind='hang_suspected'` 提供判别。
   - 等 f27 状态模型需要一等类型时，再评估 P2。

### 5.2 验证判据（建议写入 C-f34 / 双通道）

> 每条均须**红先证**（先证明判据能红，再判绿）；测试窗口用短值（5~30s），单次 ≤5min（§4.16）。

| # | 判据 | 观测面 | 红先证（反事实） | 绿（正向） |
|---|---|---|---|---|
| V1 | `hangMs` 被自动加载 | `DEFAULT_PROTOCOL.limits['timeouts']['hangMs'] == 900000`；`u0_subagent_batch` 同值 | 把 schema 的默认值改错/删键 → 断言失败（证明不是硬编码） | 加载器读到 900000 |
| V2 | 老配置兼容 | 不含 `hangMs` 的配置实例通过 jsonschema 校验并按默认值运行 | 构造缺 `spawnMs` 的非法配置 → 必须失败（区分「可选」与「必填」） | 老配置通过 |
| V3 | 非法 `hangMs` fail-loud | 配置校验层（jsonschema 或 F34 读取点）对负数/字符串/布尔拒绝 | 传 `hangMs=-1` 期望报错；若通过则判据无效（注意：当前 `_normalize_limits` 不做值校验，见 §3.3） | 报错 |
| V4 | 终止确认三态 | `stopGovernanceChild` / 看护循环返回 `failed/succeeded/unknown` | 假 poll 恒 busy → 必须 `unknown`（不得 `failed`）；假 poll 恒 idle → 必须 `failed` | 与预期一致 |
| V5 | 「不在 busy 集」不等于已终止 | 构造「runner 已消失」vs「runner 仍在但无事件」两种夹具 | 仅凭 busy 集为空就判已终止 → 该判据应红（证明必须加最后活动/终态证据） | 两种形态可区分（或至少 `unknown`） |
| V6 | 父等待活跃子不误杀 | 父静止、子持续有 part/delta | 若只看父自身 → 误触发（红）；加树级豁免后不触发 | 不触发 |
| V7 | 空闲/等待人类不误杀 | `session.status idle` / `awaiting_human` | 若不加活跃态门 → 误触发（红） | 不触发 |
| V8 | 活动时钟语义 | 重复 `busy` 事件刷新 `lastActivityAt` | 用 `u0_subagent_state.asOf` 断言：重复 busy 后 asOf 不变 → 证明不能复用（红） | 新注册表刷新 |
| V9 | 终止只作用于目标 | E-1 前：abort 后后代被取消（记录为已知红/约束）；E-1 后：只目标终止 | 断言后代仍 alive；E-1 前应失败（红），E-1 后通过 | 仅目标终止 |
| V10 | 上报运输 | `sendClusterParentMessage` 返回 `delivered`；父侧消息可检索 | 桥返回 500/非 ok → 必须 `delivered:false`（不得假成功） | `delivered:true` 且父消息可查 |
| V11 | 父阻塞时的上报 | 父阻塞在 task 上，发 prompt | 若只测 HTTP 200 → 假绿（红先证：父未处理却判成功） | 记录 `delivered:false`/降级可见，且 UI/事件可查 |
| V12 | 信号契约 | P1 信封通过；旧信封通过；非法 payload 拒绝 | 去掉 `payload` 字段仍用旧 schema 校验新信封 → 应失败（证明契约变更必要） | 新旧均按预期 |
| V13 | 检测器独立/自愈 | 杀看护进程 → 重启或被显式标红 | 杀进程后若仍报「全绿」→ 假绿（红） | 有看护/重启证据 |
| V14 | 器械自检 | 注入内容核侧可检索；PID/端口 owner 一致；DOM 锚点命中 >0 | 锚点命中 0 却报产品缺陷 → 器械假红（红） | 自检通过后再判产品 |
| V15 | 多级嵌套 | 叶静止 → 中间父静止 → 根解脱；短窗口 | 只挂叶 → 中间父不触发（红） | 逐层解脱 |

### 5.3 不能复用的红线（必须在设计中显式写死）

1. **`reconcile_stale` 不能当活动判据**（同态不刷新 `asOf`，且只喂 `session.status`）。
2. **`probeKernelBusyNearRealTime` / `getSessionRunningState` 不能当「确认已停」**（`'unknown'` 被投影成 `running:false`；TTL 1.2s）。
3. **`pollKernelSessionIdle` 的单次 `false` 不能当「终止成功」**（不在 busy 集 = 多种含义）。
4. **`sendClusterParentMessage` 的 HTTP 200 不能当「父已收到并处理」**（case C）。
5. **`subagent_signal` 当前不能承载结构化「疑似卡死」**（无 payload、闭合字段；必须 s0601）。
6. **不存在 `GET /session/:id/children`**（设计/测试不得引用；用全量列表 + parentID 派生）。

---

## 六、附：本次未能复核 / 明确否证项（诚实边界）

| 项 | 状态 | 说明 |
|---|---|---|
| `GET /session/:id/children` | **否证** | `opencode/packages/protocol/src/groups/session.ts L109-360` 无此端点；`u0_kernel_adapter.py` 无 children 函数；子会话关系在 `Session.Info.parentID` |
| `_load_limits 自动读 timeouts.properties` | **成立（措辞修正）** | 不是读外部 `timeouts.properties` 文件，而是读 `subagent_limits.schema.json` 的 `properties.timeouts.properties.*.default`（`L118-123`） |
| `turn watchdog` 覆盖 subagent 会话 | **否证** | 仅在 `subscribeTurn`（根回合）内实例化（`L1452-1628`），subagent 无对应 per-session 计时器 |
| `u0_subagent_state` 生产接线完整 | **部分否证** | 写面仅 `u0_task_subagent_synthesizer` 对 task 签名子会话 + `session.status`（`L141-159`）；`reconcile_stale` 无生产调用者；治理族子会话不经此写面 |
| `subagent_signal.resolve_delivery` 有生产投递 | **否证** | 仅返回投递计划（`L445-462`）；生产未见调用；实际投递靠 `prompt_async` 另接 |
| `BLOCKED_TIMEOUT_POLICIES` 已被 F34 类场景使用 | **否证** | 仅 `resolve_blocked_timeout` 定义/测试；无生产调用；且是 blocked 态专用 3 值，不等于 hang 仲裁 |
| 核 abort 是否必然级联 | **已复核（成立）** | `run-state.ts` `cancel` → `cancelBackgroundJobs`（按 `sessionId`/`metadata.parentSessionId` 递归，`L77-143`）；`task.ts` 前台注册子 job（`L272-285`）；`Task cancelled` 为通用错误（`L328`） |

---

*文件：`.trae/specs/f34-subagent-hang-guard/ledger/v3/assets.md`｜只读取证｜2026-10-19｜供 B0 v3 全文与 GN-004 三审引用*
