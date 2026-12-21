# 事故调查 B 线结论（Cherry main 恢复 / 写回 / 状态映射面）

- 调查时间：2026-12-17（只读；未改源码、未写 current-note、未调 Homura、未重启/终止任何进程）
- 共享基线：`test_reports/incident_20261217_restart_delegation/BASELINE.md`
- 冻结证据：`test_reports/incident_20261217_restart_delegation/raw/`（新增只读重查 = `raw/agents_db_readonly_fixed.json`，查询脚本 = `verify/query_agents_db_fixed.py`）
- 现场日志原始文件（只读）：
  - `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-17.1.log`（下称 app.log；行号为该文件真实行号；过滤副本 = `raw/app_log_filtered.txt`）
  - `D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log`（过滤副本 = `raw/bridge_log_filtered.txt`）
- 三值口径：**已证实** / **推断** / **当前不可判定**。

---

## 0. 结论摘要（先给主因 / 放大因素 / 排除项）

1. **【主因-C1｜已证实·双端语义错配】** 内核在重启后把 `ses_k2wqv4ykh6vmzbqhfwrs57py`（主会话）与 `ses_vuvcq2khqkvmc4hmoiunxbnb`（子会话 G-B4）以 **W2「陈旧 busy 自愈」** 路径写成 `lifecycle=interrupted, terminal_resumable=true`，但该路径**明确不入 resume 队列、不续跑**（`modules/模块i_EurekaProkaryon/session/router.py:1158-1257`，尤其 `:1253-1255` 注释「只收口…不入 resume 队列（分叉2=A）」）；证据：`raw/ring_snapshot.json` processBus KRL 计数器 `stale_busy_healed_total=2`、`recover_total=0`，且两行 `updated_at_ms` 同为 22:16:14（`1797516974136` / `1797516974057`），`run_id` 仍为 `rs0`、`seq` 未前进。
2. **【主因-C2｜已证实·Cherry 映射语义】** Cherry 主进程把 `interrupted(resumable=true)` 直接映射为 **running / 可续等待（等待自动续跑）**：
   - task truth：`settleTaskChildFromKernelState` → `status: 'running'`，decision 文案「等待自动续跑」（`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:7667-7674`）；
   - 协调器：`classifySubagentTurnTerminal` 对 `interrupted + resumable=true/null` 返回 `wait`（不结算、保留 running 订阅）（`EurekaAgentService.ts:4779-4811`；`channels/ChildSessionCoordinator.ts:450-472`）；
   - 唯一状态机：`mapMadokaStatus('interrupted',{terminalResumable:true/null}) → blocked`（`channels/subagentState.ts:264-270`）；
   - watchdog：`interrupted-resumable` 只升级+等待「自动续跑新 run」，不 fail-close（`EurekaAgentService.ts:2760-2771, 2598-2600, 3173-3198`）。
   - 内核确实**存在**真正的自动续跑实现（`execution.py:384-389` `EUREKA_AUTO_RESUME_INTERRUPTED` 默认 True；`enqueue_resume` `:7742-7759`；`resume_interrupted_session` `:7785-7864`；`reconcile_startup_orphans` 入队 `:7412-7464`）——所以该映射有书面语义依据；但**本次重启走的是不续跑的 W2 路径**，于是「等待自动续跑」永远不会发生。
   - 后果（已证实）：子会话 G-B4（`session_1797516392493_m22qnwxxn` / `ses_vuvcq2khqkvmc4hmoiunxbnb`）在 22:16:22.504 被协调器 `idle→running`（`raw/ring_snapshot.json` stateTimeline），6 个 completed 兄弟在 22:16:23.813 `running→succeeded`，**唯独它保持 running**（restore 后 T-03 `getGovernanceChildStatus` 走 kernel truth 返回 `running`，`EurekaAgentService.ts:5585-5633, 6081-6135, 7637-7711`）；主会话本体的内核 state 为 `terminal/interrupted/terminal_resumable=true`，在快照中显示 idle（`raw/session_status.json`、`raw/sessions_list.json`、`ring.tree` 主节点 `status=idle`），**未被判 running**（主会话无活跃 turn，watchdog 未运行）。
3. **【放大因素-A1｜已证实·restored 帧缺 status】** `F19 R4a restoreDelegationBlocksForView` 每次视图订阅重发直接子 `restored:true`；`resolveRestoreFrameStatus` 的三序解析中 ① mirror busy 对非 busy 子为空、② 父侧 `settleFromParentTaskPart` 查 `tool part.metadata.sessionId`，但实际父消息投影的 task tool part **没有 `metadata`**（子核 id 在 `state.output.child_session_id`，且 `fetchKernelSessionMessages` 只拷贝 metadata/state 的 status/input/content/error，不拷贝 output），③ 生于 10:23–14:06 UTC 的子会话均超 180s 出生宽限窗 → 全部得到 `null` → 帧中 `status` 键被省略（`EurekaAgentService.ts:12713-12737, 7487, 7545-7593, 4010-4038, 12841-12882`）。`name` 不缺失（来自 agents.db 行 name，7 行均非空）。
4. **【放大因素-A2｜已证实·restore 重复附着非法状态迁移】** 22:17:02 人类发起停止（app.log:18399-18403，coordinatorState=running，stop 短路走 `ChildSessionCoordinator.stop` → `stopping`）；22:17:06 视图重入触发 restore，对非终态子（`stopping`）调 `startChildStreamBridge → attach → beginRun → transition('opening')`，经唯一状态机断言 `stopping(settling)→opening(spawning)` 无可达路径而抛错（app.log:18410「W1b restore child relay/bridge registration failed (soft)」；代码 `EurekaAgentService.ts:12886-12903, 5585-5608`；`ChildSessionCoordinator.ts:247-279`；`subagentState.ts:58-77, 183-195`）。同类路径对 `running` 但无订阅者亦非法（静态可见，**推断**为潜在同族缺陷）。restore 在重启后重复触发 7 次（22:16:21 / 22:17:00 / 22:17:06 / 22:17:34 / 22:17:58 / 22:18:50 / 22:28:11，app.log:17052, 18310, 18411, 18707, 18820, 19708, 21823）。
5. **【放大因素-A3｜已证实+推断·delegation backfill 重启后静默空转】** 22:16:22 日志 `listed=401, backfilled=0, failed=0, skippedBridged=0, skippedGovernance=0, skippedNoParent=0`（app.log:17090）。按代码只有「`!parentKernelSessionId` 的根 continue 不计入任何计数」能产生全 0（`EurekaAgentService.ts:12256-12278`），说明该次 list 的 401 行**全部缺 parentKernelSessionId**（已证实由算术+分支唯一性推出；且若父锚在场，22:16:21 已 bridged 的 7 个直接子应至少计入 `skippedBridged`）。原因（**推断**）：内核 23336 在 22:16:11 冷启动，`GET /session` 列表读模型只用内存 `_meta` 补齐 `title/parentID`（`modules/模块i_EurekaProkaryon/session/router.py:3942-3981`），冷启瞬间未水合；同一内核在 22:24 再查 `/session?limit=200` 三页 = 401 行、18 行带 `parentID`（只读实测），且 `sessions_list.json` 的 `parentID/title` 均在场。此为旧缺陷+可观测性缺陷（根跳过不计 `skippedRoot`，全 0 掩盖无操作）。
6. **【放大因素-A4｜已证实·停止后核真相仍把子判 running】** 22:17:09 人类停止确认已发 `terminal=failed, reason=human_aborted, cause=stop-confirmed`（app.log:18426；`raw/app_log_filtered.txt:257`），但内核侧该子仍是 `terminal/interrupted/terminal_resumable=true`（`raw/sessions_list.json`）；此后任何 `getGovernanceChildStatus` 仍经 `settleTaskChildFromKernelTruth → settleTaskChildFromKernelState → interrupted(resumable=true) → running`（`EurekaAgentService.ts:6095-6100, 6121-6124, 7667-7674`），bridge 日志在 22:17:53–22:24:05 仍持续出现 `/api/governance/child/ses_vuvcq…/status`、`/session/ses_vuvcq…/state`、`/api/event?…after_seq=318` 轮询（`raw/bridge_log_filtered.txt:24, 398` 等）。
7. **【放大因素-A5｜已证实+推断·同 child 自然终态帧双发】** 重启后多个子出现同一 `cause=natural-settle` 的 terminal 帧在 0.2–3s 内发两次/三次：例 `ses_u5e5yhzyd4l44ogari566ih7`（childSessionId `session_1797492193835_alxlaqm7v`）22:16:23.721 / 22:16:24.766 两次（app.log:17656 & 17788；`raw/app_log_filtered.txt:244-245`）；`ses_xogi4gc2ihqwgqbeeamyecnh` 22:17:20 / 22:17:23（app.log:18465 & 18469；raw:258 & 262）；`ses_aeqar6adhoaiqrcgqvf6ijmg` 22:17:45 / 22:17:48（app.log:18730 & 18731）；另 `ses_ougjfcwbs2q5nfhd57yadqv6`、`ses_uyoycd7tvkhtqkxzmtjcym2x`、`ses_ekpnyhcm6e2fu2bwms6bgxjm`、`ses_4y6lhdjyzlfwzy4mqbktex6m`、`ses_66yued26pu4c52gh6oj5dev5` 等在 22:18:34–22:18:43 各有 2 次（19268/19271、19269/19272、19270/19352、19518/19615、19524/19616）。`emitChildTerminalFrame` 幂等键 = `child+runToken(epoch)`（`EurekaAgentService.ts:8874-8899`），而 `registerChildRelay` 对 `session.created` / 条件 `session.status busy` 会 bump epoch（`:5151-5204`）；推断为重放/重复投递的 created/busy 在两次 terminal 投递之间 bump 了 epoch（旧缺陷/幂等缝隙；确切事件序列需帧级日志）。
8. **【排除项（已证实）】** 当日 BA「会话侧栏按工程仓过滤」改动**未造成映射写回异常/覆盖**：agents.db 只读重查主行 1 条、7 个直接子行齐、`agent_session_id` 无重复/无错写、`parent_session_id` 全指向主行、`workspace_key` 全为 `d:/视频与音乐产出模块`、全表 `workspace_key IS NULL = 0`；`session_messages` 全库 0 行（无 Cherry 消息副本写回）；`data_0010` 迁移已于 2026-12-17 01:43:34 执行（`raw/agents_db_readonly_fixed.json`）。运行中 `out/main/index.js` 构建于 16:45:14，包含 01:06 的 SessionService 改动（源文件 mtime 均早于构建）。

---

## 1. 现场时序（均【已证实】，取自冻结 raw）

| 时间(本地) | 事件 | 证据 |
|---|---|---|
| 22:15:53.8 | 桥进程启动（pid 16856） | `raw/bridge_healthz.json`（startedAt=1797516953824） |
| 22:15:59 | app 启动；kernel mirror registration / delegation backfill 接线打印 started（backfillDelayMs=20000） | app.log:16939-16940；`raw/app_log_filtered.txt:234` |
| 22:16:03 → 22:16:11 | Cherry 冷启内核 helper；`kernel ready pid:null pool n=7→…`；processBus 显示 KRL pid 20648 启动（uptime 472s@22:24:03 → 启动≈22:16:11） | app.log:16986, 16991；`raw/ring_snapshot.json` processBus |
| 22:16:14.136 / .057 | 主 `ses_k2wqv4ykh6vmzbqhfwrs57py` 与子 `ses_vuvcq2khqkvmc4hmoiunxbnb` 被写终态 `interrupted(resumable=true)`（两行 `updated_at` 同秒）；processBus `stale_busy_healed_total=2` | `raw/session_main_state.json`；`raw/sessions_list.json`；`ring.processBus` KRL counters |
| 22:16:15 | GES connected（subscriberCount=0） | app.log:16994 |
| 22:16:19 | `kernel mirror gap heal done` listed=401 skippedExisting=300 failed=1 truncated=true | app.log:16997 |
| 22:16:21.173 | renderer hydrated（hydratedAtMs），主视图订阅 | `ring.rendererProbe.hydratedAtMs`；app.log:17018 |
| 22:16:21.5–22.5 | restore 向主会话频道发 **7** 个 restored 帧（children 7 / emitted 7）；协调器 7 子 `idle→running`（22:16:22.504） | app.log:17052；`ring.stateTimeline` |
| 22:16:22 | `delegation presentation backfill done` listed=401 backfilled=0 failed=0 其余全 0 | app.log:17090 |
| 22:16:23.813 | 6 个 completed 子协调器 `running→succeeded`；G-B4（interrupted/resumable=true）保持 running | `ring.stateTimeline` |
| 22:17:02–22:17:09 | 人类对 `session_1797516392493_m22qnwxxn` 发起 stop（`P1 governance child interrupt IPC requested`，coordinator=running；`F20 C1-3 stop short-circuit`）；22:17:06 restore 重入触发「W1b … stopping(settling)→opening(spawning) 无可达路径」软失败；22:17:08 interrupt 请求超时；22:17:09 `stop-confirmed` 发 failed(human_aborted) 终态帧 | app.log:18399-18427；`raw/app_log_filtered.txt:255-257` |
| 22:17:34 起 ~22:24 | bridge 仍持续接受 renderer 对 `ses_k2…` 的 `after_seq=2626` 轮询、对 `ses_vuvcq…` 的 governance/state/event(318) 轮询（C 线游标面另论） | `raw/bridge_log_filtered.txt:10-24, 398` |

---

## 2. F19 R4a `restoreDelegationBlocksForView` 与 restored 帧（EurekaAgentService.ts）

### 2.1 行为【已证实】
- 入口：IPC 订阅 `sessionStreamIpc.ts:527-563` 在建立 bus 订阅后 fire-and-forget 调 `restoreDelegationBlocksForView(sessionId)`（`:553-561`）。
- 实现：`EurekaAgentService.ts:12825-12925`
  - 直接子来源 = `sessionService.listChildSessions(cherrySessionId)`（DB `sessions.parent_session_id` 查询，`SessionService.ts:1543-1587`），**不是**内核事件；
  - 每次调用对每个直接子发一帧 `raw/subagent-start`，`restored: true`，`subagent.name = row.name || governanceType || 'subagent'`，`task = row.name`（`:12860-12882`）；
  - 随后对每个有 `childKernelId` 的子登记 `registerChildRelay`，并在协调器非终态时 `startChildStreamBridge`（`:12886-12907`）；并起后台 `/state` 探针 `probeRestoredChildRunningResumed`（`:12785-12823`）。
- 幂等语义只在渲染层（注释 `:12692-12696`）；主进程侧**每次订阅都重发**。本次重启后 22:16:21–22:28:11 共重发 7 次（见 §0-C2 列表）。

### 2.2 `resolveRestoreFrameStatus` 解析路径（`:12713-12737`）
- ① kernel busy mirror：`STOP_BUSY_PUSH_ENABLED && kernelBusyMirror.ready && 龄≤1200ms && busy.has(childKernelId)` → `'running'`（`:12718-12725`；常量 `:6201-6212`）。本次 7 子均非 busy（kernel 侧皆 terminal/idle，见 `raw/session_status.json`），且重启后 mirror 刚 seed，不会命中。
- ② `settleFromParentTaskPart(childCherryId, childKernelId)`（`:7545-7593`）→ `pending/running→running`、`completed→succeeded`、`error→failed`；无映射/无 part/超 180s 宽限窗 → `null`。
- ③ 其余异常/无证据 → `null`，帧中 `...(status ? { status } : {})` 省略 status（`:12878`）。

### 2.3 restored 帧实际 status/name（【已证实】来自代码+现场数据）
- **name：不缺失**。7 个直接子在 agents.db 的 `name` 均非空（`raw/agents_db_readonly_fixed.json.direct_children`：N1 / G-B0 / G-B1 / G-B2 / N12 / N13 / G-B4）。
- **status：7 帧全缺（null）**，依据：
  1. 现场只读拉取 bridge 投影的父消息（`GET http://127.0.0.1:8770/api/session/ses_k2wqv4ykh6vmzbqhfwrs57py/message`，projSeq=2624）：79 个 tool part 中 **0 个带 `metadata`**；其中 9 个 `name='task'` 的 part，`state.status` 全为 `completed`，子核 id 实际在 `state.output.child_session_id`（8 个有；最后一个 seq=2624 的 G-B4 task 调用 `call_56bd…` **只有 status+input，无 output、无 child_session_id**）。
  2. `settleFromParentTaskPart` 的匹配键是 `part.metadata.sessionId`（`:7571-7577`）→ 对上述投影**恒不命中**（`lastPart=null`）。
  3. `fetchKernelSessionMessages` 的 tool part 投影只取 `metadata / state.status / state.input / state.content / state.error`，**不拷贝 `state.output`**（`:4010-4038`）。
  4. 出生宽限窗 `TASK_CHILD_BIRTH_GRACE_MS=180_000`（`:7487`），7 子 `created_at` 为 07:23–14:06 UTC（≈15:23–22:06 本地），22:16:21 时最短龄 G-B4 也 ≈589s > 180s → `withinGrace=false` → `null`（`:7556-7565`）。
  5. 推论（**已证实**：由 1–4 与 restore 调用时序推出）：22:16:21 的 7 个 restored 帧均未携带 `status`。
- **附带旧缺陷（已证实数据形状 / 推断影响）**：即便把匹配键修到 `state.output.child_session_id`，G-B4 的父 task part 也因无 output 而无法命中；且父 task part 的状态全部是 `completed`（连被中断的 G-B4 也无 running/error 表达），会把中断子误报 `succeeded`。这是「父 task part 权威」对当前内核消息投影的适配缺口。

### 2.4 restore 期间 bridge 重附着与停止阶段冲突（【已证实】）
- `restoreDelegationBlocksForView` 对 `coordState` 非 4 终态（succeeded/failed/cancelled/unknown）即调用 `startChildStreamBridge`（`:12891-12896`）；`startChildStreamBridge` 通过 `childSessionCoordinator.attach()` 幂等附着（`:5585-5608`）。
- `attach()` 仅在「已有未注销订阅」时短路，否则 `beginRun()` → `transition('opening')`（`ChildSessionCoordinator.ts:247-279`）；`transition` 每次都跑 `assertChildLifecycleLegal(current, next)`（`:166-195`）。
- 停止链 `stop()` 会先 `generations++`、注销订阅、再 `transition('stopping')`（`:287-315`）。因此处于 `stopping` 的子被 restore 重新 `attach` 时必然走 `stopping(settling)→opening(spawning)`，而 `TRANSITIONS` 中无该路径（`subagentState.ts:59-77`）→ 抛 `SubagentStateError`（`:183-195`）。
- 现场命中：22:17:06 app.log:18410（`raw/app_log_filtered.txt:255`）。
- **推断（静态）**：`running` 但无订阅者的子（如 `stop()` 无 options 断流后，状态仍 running）同样会在 restore 触发 `running(running)→opening(spawning)` 非法路径；属同族潜在缺陷。

### 2.5 `probeRestoredChildRunningResumed`
- 仅当核 `/state` 的 `state ∈ {running,busy}` 或 `lifecycle=running` 时补发 `resumed`（`:12793-12815`）；本次 7 子在 22:16:21 均为 terminal/idle，探针不发 resumed（【已证实】按代码 + raw/session_status；无对应 resumed 日志）。
- 探针用 `canonicalAxesOfView` 读取四轴（`:12794`），但**不把 `interrupted(resumable=true)` 视作 running**；这与 `settleTaskChildFromKernelState` 的映射不同源，属同进程内两套口径（见 §3）。

---

## 3. canonical 四轴映射 `interrupted(resumable=true) → running` 与「真实自动续跑」

### 3.1 映射点与语义依据（【已证实】代码 + C1 测试）
| 消费点 | 当前行为 | 位置 |
|---|---|---|
| task truth（治理子无记录时的第二证据源） | `interrupted` + `terminal_resumable=true` → `{ok:true, status:'running'}`，decision「可续中断，等待自动续跑（非终态，非永久取消）」 | `EurekaAgentService.ts:7647-7711`（映射 `:7667-7674`） |
| 治理/task status 查询链 | 桥 `/api/governance/child/<sid>/status` 返回 `data.ok===false`（task 类注定无上交记录）→ 进 `settleTaskChildFromKernelTruth` → 上述映射优先于协调器/父侧 | `EurekaAgentService.ts:6081-6135`（`:6095-6100`）、`:7737-7834` |
| 协调器终态分类 | terminal-bearing 事件 reason=interrupted：显式 `resumable=true/null` → `{kind:'wait'}`（不 transition、不 cleanup，保持 running）；`false` → `cancelled` | `EurekaAgentService.ts:4779-4811`；`ChildSessionCoordinator.ts:40-47, 450-472` |
| 唯一状态机词表 | `mapMadokaStatus('interrupted',{terminalResumable:true/null}) → blocked`；`false → cancelled`；单参旧调用仍 `cancelled` | `channels/subagentState.ts:213-270` |
| watchdog `/state` 对账 | `interrupted` + `terminal_resumable=true` → `interrupted-resumable` → `waitThroughUnknown` 升级「等待自动续跑」，不 fail-close/不 abort | `EurekaAgentService.ts:3173-3198, 2760-2771, 2598-2600` |
| C1 冻结测试 | 明确钉定 `interrupted(resumable=true)` → running/blocked/wait；`false` → interrupted/cancelled/reject；`null` → unknown/wait | `__tests__/EurekaAgentService.canonicalAxes.test.ts:1-23, 393-419, 483-517, 804-816` |

### 3.2 内核侧是否存在真正自动续跑（【已证实】有；但本次重启未触发）
- 内核有完整 P3「中断(可续)」自动续跑：
  - 开关：`ENV_AUTO_RESUME_INTERRUPTED = "EUREKA_AUTO_RESUME_INTERRUPTED"`，`DEFAULT_AUTO_RESUME_INTERRUPTED = True`（`modules/模块i_EurekaProkaryon/session/execution.py:384-389`）；
  - 续跑原语：`enqueue_resume`（`:7742-7759`，lazy 起 `resume-consumer` 线程）、`resume_interrupted_session`（`:7785-7864`，同会话新代 run + 续跑 prompt「[续跑] 上一次运行因传输/进程中断…」`TASK_RESUME_PROMPT`，不重投已完成副作用）、`drain_resume_queue`（`:7866-7919`）；
  - 启动孤儿对账：`reconcile_startup_orphans` 对写出的 `interrupted(resumable=True)` 调 `enqueue_resume`（`:7412-7464`）。
- **但存在一条明确不续跑的旁路（本次命中）**：router W2「陈旧 busy 自愈」`_heal_one_stale_busy` 写 `interrupted(resumable=True)`，注释与实现均不入 resume 队列（`router.py:1158-1257`；`:1253-1255`「只收口（事实=重启打断/残留 busy），**不入 resume 队列**（分叉2=A）」；`heal_stale_busy_sessions` 说明 `:1260-1265`「收口 interrupted 不续跑」）。
- 本次归属 **【推断（强证据）】**：`ring.processBus` KRL 计数器 `stale_busy_healed_total=2`、`recover_total=0`、`stale_busy_heal_rounds_total=92`；而主 + G-B4 恰为 2 个 `interrupted/terminal_resumable=1` 会话，`updated_at` 同在 22:16:14。结合主会话 `run_id=rs0`、`seq=2627` 未变、无新 run / 无 resume 日志，判定两者由 W2 stale-busy 自愈收口且**未被自动续跑**。`reconcile_startup_orphans` 是否先跑并因分片冷启无会话而漏掉，属**推断**（证据缺口：内核无逐会话 heal 日志）。

### 3.3 重启后主/子是否因此被判 running
- **主会话 `ses_k2wqv4ykh6vmzbqhfwrs57py`**：内核状态 `state=terminal, terminal_reason=interrupted, lifecycle=interrupted, terminal_resumable=true, run_id=rs0`（`raw/session_main_state.json`；`raw/sessions_list.json`）；`/session/status` 类型 `idle`（`raw/session_status.json`）；blacksessionRing/ring.tree 主节点 `status=idle`。Cherry 主进程无该主会话的进行中 `subscribeTurn`（重启后无 prompt），watchdog 未对主会话运行 → **主会话未被判 running**（【已证实】对于快照/日志可观测面；renderer 状态条裁量归 A 线，`当前不可判定`）。
- **子会话 G-B4 `ses_vuvcq2khqkvmc4hmoiunxbnb`**：**被判 running**（【已证实】）。链：restore 登记并 `startChildStreamBridge` → `attach` 成功（当时协调器 idle）→ 协调器 `idle→running`（ring 22:16:22.504）→ `getGovernanceChildStatus` 的 T-03 反查（`:5609-5626`）→ 桥返回 `{ok:false}`（task 类无上交记录）→ `settleTaskChildFromKernelTruth` → `settleTaskChildFromKernelState` 读到 `/state = terminal/interrupted/resumable=true` → 返回 `status:'running'` → `mapMadokaStatus('running')={to:'running'}`，不结算 → 协调器保持 running。6 个 completed 兄弟在同拍被 `settleFromEvidence(succeeded)` 结算（ring 22:16:23.813），唯 G-B4 留存 running。
  - 该 running 是「等待自动续跑」的占位态；因 §3.2 的 W2 旁路不会续跑，它成为**永不收敛的 running/可续等待**（直到人工停止）。
  - 停止后 **【已证实】**：22:17:09 协调器落 failed(human_aborted) 并发帧，但内核仍是 `interrupted/resumable=true`；之后任何 `getGovernanceChildStatus` 仍会返回 `running`（见 §0-A4），bridge 日志证实 22:17:53–22:24:05 仍在反复轮询该子 `/status` 与 `/state`（`raw/bridge_log_filtered.txt:24, 398` 及中间多行）。这会让渲染/编排侧在停止后仍可能把该子视为运行/未知（renderer 侧行为归 A 线）。

---

## 4. delegation backfill（重启后 401/0 空转）

- **【已证实】** 日志：app.log:16940（started 22:15:59）、17090（done 22:16:22：`listed:401, backfilled:0, failed:0, skippedBridged:0, skippedGovernance:0, skippedNoParent:0`）；同刻 `kernel mirror reconcile done listed=401 registered=0 skipped=400 failed=1`（app.log:17112）。
- **【已证实】** 代码：`runDelegationBackfillOnce` 循环中 `if (!parentKernelSessionId) continue // 根会话` 不递增任何计数（`EurekaAgentService.ts:12256-12269`）；因此全 0 的唯一自洽解释是 401 条 list 条目全都无 `parentKernelSessionId`（含 18 个实际子会话）。另：若 list 带父锚，22:16:21 restore 已 bridged 7 个直接子，至少 `skippedBridged≥7`——反证亦然。
- **【已证实】** 内核当前（22:24 后只读实测 `GET :23336/session?limit=200` 翻页 3 页）：总数 401、`parentID` 非空 18 行（正是本次 tree 的 7 直接子 + 11 孙辈），`title` 均带 `(@… subagent)` 签名；`raw/sessions_list.json`（默认 50 条）亦含 parentID/title。
- **【推断】** 为什么 22:16:22 的 401 条缺父锚：`list_sessions`/`_readmodel_list_sessions` 的 `title/parentID` 只从 router 内存 `_meta` 补齐（`modules/模块i_EurekaProkaryon/session/router.py:3808-3823, 3942-3981`，尤其 `:3959-3980` 对不在 `meta_map` 的行直接保留 readmodel 行、不补 parentID）；内核 22:16:11 冷启后 `_meta` 尚未水合这些会话（processBus 显示 shard-1 `sessions_total=20` 是 22:24 的值，冷启头 10 秒内更少）。**证据缺口**：无 22:16:22 时刻的 `/session` 原始响应；无内核 `_meta` 数量时序日志。
- **影响评估**：backfill 只影响「非当前视图/无订阅」的新增子呈现补充；当前主视图由 restore（DB 直读 children）兜住（restore 22:16:21 发出 7 帧），所以 backfill 空转是**放大因素/旧缺陷**而非本次主因；但全 0 的日志形态是**可观测性缺陷**（把根跳过计入 `skippedRoot` 才能暴露）。

---

## 5. relay / coordinator / terminal frame / stop 链

### 5.1 `registerChildRelay`（EurekaAgentService.ts:5121-5231）【已证实】
- 每个子核会话建常驻 GES 订阅；消费 `subagent-start`（孙链登记）与 `session.created`/`session.status busy|retry`（epoch bump，`:5151-5204`）、`mirrorTerminalEventOf(event)`（自然终态 `cause:'natural-settle'`，`:5207-5229`）。
- 终态 `naturalSettleTerminalOf` 只认 `completed` 类自然 reason；`interrupted/failed` 不在自然 settle 分支（对 `interrupted(resumable=true)` 不发终态帧，保持等待语义——与 §3 一致）。
- 实际日志（app.log:17656 & 17788、18465 & 18469、18730 & 18731、19268/19271、19269/19272 等，见 §0-A5）出现同一子 `natural-settle` 帧双发/三发；推断为两次 terminal-bearing 投递之间发生 epoch bump（如重放 `session.created`/`busy` 命中 `opensNewRun`，`:5164-5204`），使 `emittedChildTerminalFrames` 的 `epoch:N` 键变化而放行第二帧（`emitChildTerminalFrame` `:8874-8899`）。旧缺陷/幂等缝隙；具体事件序列**当前不可判定**（需帧级日志/ring eventTail 细查）。

### 5.2 `startChildStreamBridge` / T-03（EurekaAgentService.ts:5585-5633）【已证实】
- 建 coordinator listener；`attach` 幂等附着（`:5608`）；立即可 `getGovernanceChildStatus` 终态 reconcile（`:5610-5626`）；仅 `mapMadokaStatus` 得 succeeded/failed 才 `settleFromEvidence`，其余（如 running/blocked）保持事件驱动。
- 本次 6 个 completed 子由此在 22:16:23.813 收口 succeeded；G-B4 因 `running` 不收口（见 §3.3）。
- 桥/协调器异常路径：`attach` 同步抛错会在 `startChildStreamBridge` 直接冒泡（`void childSessionCoordinator.attach(...)` 无 try/catch，`:5608`），由 restore 的 try/catch 记 soft warn（`:12897-12903`）——与 22:17:06 日志吻合。

### 5.3 `emitChildTerminalFrame`（EurekaAgentService.ts:8865-8954）【已证实】
- 幂等键 `childSessionId + runToken`（默认 `epoch:<n>`，`:8874-8899`）；路由 = `sessionRelay.parentOf(child)` 直接父频道，回退 `fallbackChannelId`；无路由则丢弃 warn。
- `noteChildTerminalObserved` 递增终态观测序号（使在途 restore `/state running` 探针失效，`:8868-8870, 12791, 12799`）。

### 5.4 stop 链与 canonical 后验不一致（【已证实】）
- 22:17:02 人类停止 G-B4：`P2 stopGovernanceChild invoked`（coordinatorState=running）→ task 短路（`shouldShortCircuitTaskStopDeduped`，`:9072-9096`）→ `ChildSessionCoordinator.stop` → `stopping`。
- interrupt 请求超时（app.log:18423 `Eureka kernel request timeout`），随后 `pollBusy` 取到 idle → `transition('failed','human_aborted')`（`ChildSessionCoordinator.ts:318-335`）→ 22:17:09 `stop-confirmed` 终态帧 failed（`:9183-9192`；app.log:18426；`raw/app_log_filtered.txt:257`）。
- **不一致**：内核并未收到/未消费该 interrupt（请求超时；内核状态仍是 `interrupted/resumable=true`，`terminal_locked=1`），所以「Cherry 协调器 failed」与「内核可续中断」并存；后续 `getGovernanceChildStatus` 的核真相覆盖（M05/M06，`:6119-6124`）会把同一子重新判回 `running`（见 §3.3 / §0-A4）。
- 另外 `stop` 完成时 `emitChildTerminalFrame` + `invalidateKernelSessionRunningState`（`:9176-9178`）只清 Cherry 内缓存，不改内核四轴。

---

## 6. TURN_WATCHDOG / `probeTreeAndDecideWait`（背景，非本次主因）

- **【已证实】** 重启前 app.log 显示主回合 watchdog 反复命中「parent turn waiting on active subagents (tree-active)」（如 app.log:220 21:14:24 treeWaitMs=1,353,368；app.log:11992 21:52:23 `capHit:true, reason=tree-wait-max, waitedMs≈3,632,50x` 达 `TURN_WATCHDOG_TREE_MAX_WAIT_MS=3_600_000`；`raw/app_log_filtered.txt` 含对应行）。按代码 `probeTreeAndDecideWait` 在超顶时**只升级人类信号 + 继续等**（`EurekaAgentService.ts:2680-2722`，超顶 `:2691-2705`），树活跃（父等子）不递增 busyWindows、不 fail-close（`:2706-2721`）。这是 P3 设计语义（不杀活簇），不是本次重启后异常的直接原因。
- **【已证实】** 重启后（22:15 起）app.log 中**无** watchdog 日志（`raw/app_log_filtered.txt` 全部 watchdog 行止于 22:05 左右；主会话无活跃 turn / 无 subscribeTurn）；黑盒 `stateTimeline` 中 22:16:21.732 的 `ses_k2…` kernel `session.status busy` 属重启后事件流观测（推断为历史/合成 status 重放，C 线可核），未触发 Cherry watchdog。
- 相关阈值/判定：`EurekaAgentService.ts:136-190`、`probeKernelTreeActivity` 列表源 `childrenOfKernelSession`/`listDescendantKernelSessionIds`（`EurekaAgentService.ts:5289-5314, 10939-10978`）；`stateKind=busy` 分支 `:2850-2868`。

---

## 7. agents.db 只读复核（新增：`raw/agents_db_readonly_fixed.json`）

查询方式：`sqlite3.connect("file:C:/Users/jopsa/AppData/Roaming/EurekaAgent/Data/agents.db?mode=ro", uri=True)`；真实列见 `sessions_cols`（21 列，无 `title`；名称列 = `name`）。脚本：`verify/query_agents_db_fixed.py`。

| 核查项 | 结果 | 判定 |
|---|---|---|
| 主行 `session_1797491930006_22ecwt7mt` | 仅 1 行；`name=媒体模块全面推进`；`source=user`；`parent_session_id=NULL`；`agent_session_id=ses_k2wqv4ykh6vmzbqhfwrs57py`；`accessible_paths=["D:\\视频与音乐产出模块"]`；`workspace_key=d:/视频与音乐产出模块`；`created_at=2026-12-17T07:18:50.006Z`、`updated_at=2026-12-17T13:54:10.469Z`（重启前） | **已证实·完好，无覆盖/改写** |
| 直接子行 | 7 行，全部 `parent_session_id=main`、`source=delegation`、`workspace_key=d:/视频与音乐产出模块`、`configuration.kind=task-child`、`parentRef=main`；`agent_session_id` 逐一对上 ring.tree 的 7 个核 id | **已证实·映射完整** |
| `agent_session_id` 重复 | 全表重复组 = 0；按主/子核 id 查各仅 1 行（`main_kernel_bindings=1`、`vuvcq_bindings=1`） | **已证实·无重复/错写** |
| `sessions.id` 重复 | 0 | **已证实** |
| `workspace_key IS NULL` 行 | 全表 0；当日新建/近 40 条同仓行均带 key；`accessible_paths LIKE %eureka_agent%` 无命中（主/子皆为视频模块仓） | **已证实·BA 侧栏过滤改动未留 NULL 或错仓写** |
| `data_0010_backfill_sessions_workspace_key` | 已执行（version=10010，executed_at=1797443014257 = 2026-12-17 01:43:34.257），应用日志 22:16:01「No pending data migrations」 | **已证实·迁移已落** |
| `session_messages` 表 | 全库 0 行 | **已证实·无 Cherry 消息副本写回；hydration 不依赖该表**（`ipc.ts:352-359`） |
| `configuration.parentCherryId=main` 行 | 0（子行均用 `parent_session_id` + `parentRef` 直接锚定，无滞留待自愈行） | **已证实** |
| 探针残留行（`agent_session_id LIKE 'ses_probe%'`） | 0（探针会话在 `registerKernelMirrorSession` 被跳过，app.log:16995-16996） | **已证实** |
| 主行 `description` 为「工作目录 D:\eureka_agent」而 `accessible_paths` 为视频模块仓 | 静态文本字段（非映射指针）；`workspace_key/accessible_paths/agent_session_id/parent_session_id` 均正确 | **已证实为展示文本，不参与映射写回**；是否属旧脏字段 → 当前不可判定 |

**BA 改动是否造成映射写回异常/覆盖：否（【已证实】）。** 当日改动（`.trae/documents/20261217_模块0_会话侧栏按工程仓过滤.md`）涉及：
- `SessionService.ts`：`listSessionsFromLocalDb` 严格 `workspace_key=key`；`backfillWorkspaceDirectoryOnce` TS 侧按 `effectiveWorkspaceKeyOfRow===workspaceKey` 过滤（`:474-530`）；`healWrongWorkspaceDirectoryRowsOnce` 只 tombstone 工作区目录 `<workspace>/.eureka/sessions.index.db` 的错仓行（`:656-713`）；`registerChildSession` 插入补 `workspace_key: effectiveWorkspaceKeyOfRow(parent[0])`（`:1836-1837`）；
- `SessionMessageService.ts`：`ensureSessionRowForAbortPersistence` 插入补 `workspace_key`（`:651-653`）；
- `workspaceSessionDirectory.ts`：只服务根用户会话目录，子会话不入目录（`:6-12`）、不写 `agents.db`。
这些路径都不修改 `parent_session_id`/`agent_session_id`（唯一的映射收敛 `bindKernelSessionMapping` 为 12-12 旧逻辑，`SessionService.ts:1267-1400`），与 DB 快照一致。

---

## 8. 消息 hydration / 映射写回路径

- **【已证实】历史读取**：`IpcChannel.AgentMessage_GetHistory` → `getAgentSessionHistoryEnvelope(sessionId)`，注释与实现明确「通过 sessions 表映射指针从内核拉取历史，不再读 Cherry 消息副本」（`cherry-studio-v1.9/src/main/ipc.ts:348-371`；`EurekaAgentService.ts:4282-4337`，`GetHistory: persisted converted` 在 `:4327`）。它只读 `sessions.agent_session_id`，不写库。
- **【已证实】映射写回路径**：回合结束/取消 `SessionMessageService.persistAgentSessionId` → `sessionService.bindKernelSessionMapping`（`SessionMessageService.ts:354-356, 405-411, 461-479, 673-683`；`SessionService.ts:1267-1400`，镜像行并入 + 孤儿父锚自愈 + 目录收敛）；本次 DB 显示主/7 子映射均正确、无重复（§7），无写回异常迹象。
- **【已证实】** 22:17:04/22:16:21/22:16:22 app.log 记录 `GetHistory called` / `GetHistory: persisted converted persistedCount=2` / `GetHistory: envelope built messageCount=2 status=ok`（app.log:17019, 17042, 17133, 18310 附近；`raw/app_log_filtered.txt` 外）。内核直查 `/session/ses_k2…/message` 返回 63 条消息、bridge 投影 63 行；rendererProbe `messageCount=5`。`persistedCount=2` 的筛选/压缩规则属 hydration 投影逻辑（非 DB 写回）；**当前不可判定**其是否异常（需 A 线/GetHistory 专项；B 线可确认「无 DB 覆盖、无映射丢失」）。
- **【已证实】** `session_messages` 全库 0 行 → 本次不存在「DB 消息写入/覆盖」类问题。

---

## 9. 最小修复建议（按优先级；仅建议，未改码）

1. **统一 `resumable=true` 的承诺与续跑事实（最优先，治主因）**
   - 方案 A（内核侧）：让 W2 `_heal_one_stale_busy` 在写 `interrupted(resumable=True)` 时同时 `enqueue_resume`（与 `reconcile_startup_orphans` `execution.py:7464` 对齐），或在确实不续跑时把 `resumable` 写 `false/unknown` 并在 README/契约注明语义。
   - 方案 B（Cherry 侧兜底）：不要把 `interrupted(resumable=true)` 直接等同 `running`；改为「可续等待」独立态/或带超时/或探知实际 resume 队列（内核 `/state`/resume 计数）后才转 running；`getGovernanceChildStatus` 在协调器已 failed(human_aborted) 后不要被核 `/state` 的 `interrupted(resumable=true)` 覆写回 running（`EurekaAgentService.ts:6119-6124, 7667-7674`）。
   - stop 链：interrupt 超时/未确认时不应仅凭 `pollBusy=false` 落 failed 而放任核仍 `resumable=true`；或把显式 stop 写成 `resumable=false`（内核 `request_terminal` 支持显式 resumable，见 `event/store.py:231-247`、`execution.py:7069` 注释）。
2. **修复 restore 帧 status 解析**
   - `settleFromParentTaskPart` 匹配键同时支持 `state.output.child_session_id`（并在 `fetchKernelSessionMessages` tool 投影里保留 `state.output.child_session_id`，或直接投影 `task` tool 结果字段）；
   - 对 G-B4 这类无 output 的 task part，勿以 `completed` 推断 succeeded（当前映射会误判）；建议 restore 状态解析优先用有界 `getKernelSessionState`（复用 `settleTaskChildFromKernelState` 口径）或明确 `unknown/blocked`，避免「restored 帧无 status → 渲染未知块」。
   - 至少在 restored 帧载荷中显式携带 `status: null`/`statusState:'unknown'` 的契约字段（与 A 线对齐），避免静默缺失。
3. **修复 restore 对协调器状态机的非法重附着**
   - `restoreDelegationBlocksForView` 仅在协调器 `idle`（或明确允许的）状态调用 `startChildStreamBridge`；`stopping`/`running`（无订阅）应跳过或走幂等 `reattach`；`ChildSessionCoordinator.attach` 应包含 `running/stopping` 的合法路径（或明确拒绝并返回 typed 结果而非同步抛错），避免每次视图重入都触发 `stopping(settling)→opening(spawning)` 软失败。
4. **backfill 可观测性 + 冷启覆盖**
   - `runDelegationBackfillOnce` 增加 `skippedRoot` 计数（或把根跳过写明），避免全 0 日志掩盖空转；
   - 内核 `GET /session` 冷启列表补齐 `title/parentID`（或在 backfill 侧对缺父锚时回查 `/session/:id`/DB），使重启后 backfill 真正生效；至少让日志能区分「list 无父锚」与「无子会话」。
5. **terminal 帧幂等缝隙**
   - 复核 `registerChildRelay` epoch bump 条件（`EurekaAgentService.ts:5151-5204`）：确保重放的 `session.created`/`busy` 不会在 `natural-settle` 两次终态投递间 bump epoch；或在 `emitChildTerminalFrame` 以 kernel terminal event id/`seq` 作为第二幂等键。
6. **（验证项）** `GetHistory persistedCount=2 vs 63 messages`：请 A/C 线复核是否属压缩/投影预期；B 线仅确认无 DB 写回覆盖。

---

## 10. 证据缺口

1. **22:16:22 瞬间内核 `GET /session` 原始响应**未采集：无法直接证明 401 行缺 `parentID`（仅由 backfill 全 0 计数 + 代码分支唯一性 + 22:24 实测倒推；置信度高但属【推断】）。
2. **内核 W2 stale-busy 自愈逐会话日志**不存在（只有 processBus 聚合计数 `stale_busy_healed_total=2`）；「主 + G-B4 即这 2 行」由 `updated_at=22:16:14`、`terminal_resumable=1`、`run_id=rs0` 与计数吻合推得（【推断（强）】）。
3. **restored 帧载荷原文**未落盘（仅代码 + 输入时序可证 status 被省略）；若需要硬证据，应补一条帧级日志或在 ring 里保存 restored 帧。
4. **同 child `natural-settle` 双发的逐事件序列**：桥/核帧级日志不足，`terminalDuplicateSuppressed` 在 healthz 中为 0 而 app.log 出现双发，需 C 线用 eventTail/桥重放时序定位。
5. **`GetHistory` persistedCount=2 与 kernel 63 条的差异**：当前不可判定（超出 B 线范围；无映射/写回异常）。
6. **主会话 22:16:21.732 kernel `busy` 事件来源（重放 vs 合成）**：C 线游标/重放面（bridge 持续 `after_seq=2626`）；B 线未据此判定主会话 running。

---

## 附：本线引用的关键证据位置索引

- Cherry 主进程源码（`D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\`）：
  - `EurekaAgentService.ts:12785-12925`（probe / restore）、`:12713-12737`（resolveRestoreFrameStatus）、`:7545-7593`（settleFromParentTaskPart）、`:7637-7834`（settleTaskChildFromKernelState/Truth）、`:6081-6179`（getGovernanceChildStatus 链）、`:5585-5633`（startChildStreamBridge/T-03）、`:5121-5231`（registerChildRelay）、`:8865-8954`（emitChildTerminalFrame）、`:8990-9194`（stopGovernanceChild）、`:4779-4811`（classifySubagentTurnTerminal）、`:2440-2892`（watchdog/reconcile）、`:3102-3245`（reconcileTurnState）、`:3919-4070`（fetchKernelSessionMessages 投影）、`:4010-4038`（tool part 仅 metadata/state 子集）、`:4282-4337`（GetHistory envelope）、`:12231-12366/12370-12521`（backfill）、`:13054-13089`（mapKernelSessionRecord）、`:13520-13541`（生产接线）。
  - `channels/ChildSessionCoordinator.ts:40-47, 166-195, 247-279, 287-351, 363-385, 450-472`。
  - `channels/subagentState.ts:14-77, 101-123, 183-195, 213-277`。
  - `channels/sessionStreamIpc.ts:527-563`（订阅→restore 顺序）。
  - `SessionService.ts:474-530, 656-713, 1267-1400, 1543-1587, 1735-1892, 1914-2271`。
  - `SessionMessageService.ts:354-356, 405-411, 461-479, 635-683`。
  - `blackbox/index.ts:53-84`（词汇对齐：blackbox 状态仅观察、非 canonical 真相）。
  - `__tests__/EurekaAgentService.canonicalAxes.test.ts:1-23, 393-419, 483-517, 804-816`。
- 内核/桥：
  - `modules/模块i_EurekaProkaryon/session/router.py:1104-1155, 1158-1309, 3780-3806, 3808-3842, 3942-3981`。
  - `modules/模块i_EurekaProkaryon/session/execution.py:384-389, 7412-7464, 7587-7695, 7742-7919`。
  - `modules/模块i_EurekaProkaryon/event/store.py:231-247`（resumable 契约）。
- 冻结证据：`raw/session_main_state.json`、`raw/session_main.json`、`raw/session_status.json`、`raw/sessions_list.json`、`raw/app_log_filtered.txt`（行 234/236/237/244-245/254-257/307-308 等）、`raw/bridge_log_filtered.txt`（行 10-24、398）、`raw/ring_snapshot.json`（delegation/tree/stateTimeline/processBus/rendererProbe）、`raw/bridge_healthz.json`、`raw/agents_db_readonly_fixed.json`。
