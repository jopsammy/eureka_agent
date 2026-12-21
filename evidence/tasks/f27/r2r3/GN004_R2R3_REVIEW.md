# GN-004 独立检查点审查 · W1-β / R2∥R3「终止语义 + 回合/治理」批（T2）

> 审查角色：GN-004 独立审查（无知之幕；不参与实现）
> 审查日期：2026-10-24（本机时间 01:44–01:52）
> 审查类型：**T2 关键检查点审查**（组级交付后、主线程收口前）
> 判据正本：`.opencode` 治理宪法（13 条件）+ `test_reports/f27/v10_3_contract/m13/contract.md`
> 结论：**警示放行（CAUTION-PASS）**，P0 = 0，P1 = 4，观察项 = 7，未独立验证项 = 6

---

## 1. 审查对象

| # | 对象 | 范围 |
|---|---|---|
| 1 | R2（终止/守卫，G2） | `useClusterTreeActions.ts`、`EurekaAgentService.ts`（终止/级联段）、`sessionStreamIpc.ts`、`preload/index.ts`、`F34EMainActionServer.ts`、`f34_eureka_guard.py`、`f34_hang_guard.py`、`TerminationModal.tsx`、`ReceiptDrawer.tsx`、`ClusterTreeCard/Canvas/Node/Iso.tsx` |
| 2 | R3（回合/治理，G3） | `clusterTree.ts`、`turnArchive.ts`、`governanceGroup.ts`、`subagentSpec.ts`、`useChildSessions.ts`、`SessionService.ts`、`rootInput.ts`、`useRootInputId.ts`、`ClusterTreeTrigger.tsx`、`types/agent.ts`、`api/agent.ts` |
| 3 | 计划/台账/残余 | `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md`、`g2/G2_REPORT.md` + `wp-1..wp-4/REPORT.md` + `GROUP_CONTRACT.md`、`g3/G3_REPORT.md`（含 §10 round-2）、`g3/TASK_IDS.md` |
| 4 | 契约/红基线 | `test_reports/f27/v10_3_contract/m13/contract.md`（§2.1/§2.2/§2.3、§3、§4 C3/C4/C5、§5 H1~H4、§6 R-M13-01..25）、`red/R0_RED.md`、`red/m13/R0_M13_RED.md` |
| 5 | 任务/现状锚点 | `.trae/specs/f27-agent-cluster-tree/{spec,tasks,topology,checklist,note}.md`（tasks.md 末尾 R2∥R3 追加节）、`current-note.md` |
| 6 | 证据 | `test_reports/f27/r2r3/**`（g2/g3/merge/logs/snapshots）、`test_reports/f27/r1/integration/logs/verify_r2r3_*.log`、`test_reports/f27/r1/integration/logs/verify2_{web,node}.log` |

---

## 2. 读取实体（独立读取，非执行者摘要）

**生产源码（原文）**
1. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts`（全文 195 行）
2. `.../src/main/services/agents/services/EurekaAgentService.ts`（终止段 L4690-4700、4708-4812、4894-5336、5340-5637）
3. `.../src/main/services/agents/services/channels/sessionStreamIpc.ts`（L272-318）
4. `.../src/preload/index.ts`（L785-830）
5. `.../src/main/services/agents/services/F34EMainActionServer.ts`（L150-270、L340-360、L500-530）
6. `.../src/main/services/agents/services/channels/ChildSessionCoordinator.ts`（L160-219、L225-304）
7. `.../src/renderer/src/pages/agents/components/ClusterTreeCard.tsx`（L30-254）
8. `.../src/renderer/src/services/subagent/clusterTree.ts`（L265-444）
9. `.../src/renderer/src/services/subagent/turnArchive.ts`（L80-242）
10. `.../src/renderer/src/services/subagent/governanceGroup.ts`（L20-149）
11. `.../src/renderer/src/services/subagent/rootInput.ts`（全文）、`.../hooks/agents/useRootInputId.ts`（全文）
12. `.../src/renderer/src/hooks/agents/useChildSessions.ts`（L20-149）
13. `.../src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`（L205-264，含 `:125/:215/:232/:250`）
14. `modules/模块0_核适配层/f34_eureka_guard.py`（L730-894、L1020-1099）、`f34_hang_guard.py`（`CANCEL_SOURCES` L94）
15. `public/schema/subagent/subagent_cluster_actions.schema.json`（机器解析 `definitions.TerminalRecord` / `ClusterTerminateResult` / `ClusterTerminateRequest`）

**测试原文 + 改前快照逐行 diff**
16. 改前快照（`snapshots/pre/g2/**`）与当前逐文件行级 diff：`R0RedH2Terminate`、`R0M13TerminateRecord`、`useClusterTreeActions.test`、`ClusterTreeActions.f27f`、`EurekaAgentService.f27ClusterActions`、`sessionStreamIpc.f27ClusterActions`、`clusterActionsContract`、`EurekaAgentService.terminalFrame`、`EurekaAgentService.e1e2`、`preloadActorForward`、`ClusterTreeArbitration.f27b6`、`ClusterTreeTrigger`、`ClusterTreeStateIntegration.r1`、`R0RedF2ClickV103`
17. 新增/重写测试：`R2TerminateAction.r2.test.tsx`、`R2TerminationAtomic.r2.test.tsx`、`R3TurnOrigin/GovernanceGroup/TruncationOrphan.r3.test.ts`、`clusterTree.test.ts`、`SessionService.test.ts`（L505-570）

**日志原文（失败形态 + 计数）**
18. `g2/wp-1/logs/red_pre_R0M13.browser.log`、`red_options_guard.main.log`、`red_pre_R2TerminateAction.browser.log`、`green_stop_chain.main.log`
19. `g2/wp-3/logs/RED_pre_impl.log`、`green_required.log`、`regression_extra.log`、`f27f_actions.log`
20. `g2/logs/browser_merged.log`（59）、`main_merged.log`（164）、`test_f34_*.log`（60）、`typecheck_{web,node}.log`
21. `g3/r3_1/{red,green}*.log`、`g3/r3_2/{red_no_impl,green_full,green_subagentSpec_regression}.log`、`g3/r3_3/{red_truncation_orphan,green_final_instructed_cmd,typecheck_web_red_probe,typecheck_web_after_probe}.log`
22. `g3/merge/{g3r2_red_trigger,g3r2_green_trigger_after_restore,g3r2_red_schema,g3r2_green_schema_after_restore,g3r2_final_*}.log`
23. 主线程复跑：`test_reports/f27/r1/integration/logs/{verify_r2r3_browser,verify_r2_main,verify_r2r3_reg_browser,verify_r2r3_reg_renderer,verify2_web,verify2_node}.log`

**运行信号（本审查独立执行，非采信执行者）**
24. `main` project（4 文件：`clusterActionsContract` + `sessionStreamIpc.f27ClusterActions` + `EurekaAgentService.f27ClusterActions` + `F34EMainActionServer`）→ **rc=0 / 4 files / 138 tests passed**（2.9s）
25. `renderer` project（`clusterTree.test` + `subagentSpec.test`）→ **rc=0 / 2 files / 56 tests passed**（2.8s）
26. `renderer-browser`（`R0RedH2Terminate` + `R2TerminateAction` + `R2TerminationAtomic` + `ClusterTreeActions.f27f` + `R3TurnOrigin` + `R3GovernanceGroup` + `R3TruncationOrphan`）→ **rc=0 / 7 files / 117 tests passed**（5.8s）
27. Python：`python -m pytest test_f34_eureka_guard.py test_f34_hang_guard_logic.py` → **52 passed**（35.8s）
28. 写面 mtime/哈希扫描：`public/`（48 文件，max 2026-10-23 22:20）、`opencode/`（7987 文件，max 2026-10-22 02:37）、`AGENTS.md`（2026-10-21）、`.trae/specs`（max 2026-10-24 01:40）、`vitest.config.ts`（01:40:16）、`current-note.md`（00:09:14）
29. 共享面运行期事实：`modules/模块0_核适配层/data/logs/kernel_instance.json`（`startedAt=2026-10-23T21:57:01`、`generation=1`、`adopted=false`）、`bridge_instance.json`（mtime 21:57:24）、`test_reports/runtime_ports.json`（mtime 2026-10-22）

> 工具链：node 经 Python `subprocess` 调用，`creationflags=0x08000000`（无窗），三次运行均 <10s。

---

## 3. 逐项核验结论

### 3.1 原子性 / H2=E（一次 terminate = 一条 TerminalRecord）— **通过**（附一处未覆盖缝隙 → P1-2）

| 判据 | 结论 | 证据 |
|---|---|---|
| 一次 terminate 只产生一条 record | ✅ | `terminateClusterNode` 内单次 `buildHumanTerminalRecord`（`EurekaAgentService.ts:5294`），`run` 只构造一次（`:5253-5306`）；`succeeded`（:5283）/非确证（:5286）**均不生成 record**；无 parent 不生成（:5291） |
| 载体 = `ClusterTerminateResult.record` | ✅ | `EurekaAgentService.ts:5055-5062`；`useClusterTreeActions.ts:99-105`；public schema `ClusterTerminateResult.record` → `$ref TerminalRecord`（schema 原文已机器解析） |
| 无 `frame`/`receipt` 双对象 | ✅ | 生产面扫描：`terminal_irreversible/parent_user_msg_diff/receiptId/transactionId/reason_text` 仅 2 处命中且均**非** record 字段（`subagentState.ts:672,677` = 既有 action-receipt 证据入参；`ReceiptDrawer.tsx:102` = DOM 徽标，§2.3.3 允许） |
| `note/tags/reasonCode` 同帧 | ✅ | 同一 options 对象进同一 record（`:5156-5158`）；UI 一次 `terminateNode(node.id, scope, {reasonCode, note, idempotencyKey})`（`ClusterTreeCard.tsx:147-151`）；hook 固定 4 实参（`useClusterTreeActions.ts:163`） |
| 15 字段 / 不扩张 | ✅ | `TerminalRecord` interface 15 字段（`:4729-4745`）；public schema `additionalProperties:false` + `required` 12 项（note/tags/reasonCode 可选、键恒存在） |
| 幂等 | ✅ | 进程内 Map + 256 FIFO（`:5084-5094`）；同 key 返回同一 promise/record（测试 `EurekaAgentService.f27ClusterActions:164-171`，frameId 同值） |

> **缝隙（→ P1-2）**：M9 投影 `terminalProjection` **无任何测试触及**（全仓 `terminalProjection` 仅 6 处，全部在 `EurekaAgentService.ts`）；且 subtree 级联把**同一 `frameId`** 传给每个子节点的投影，子投影 `targetSessionId` = 子节点（`:4993-5012` + `:5561-5565`）。

### 3.2 H1=A（人类终止 cancelled + human_terminated；failed 仅 guard/system；human_aborted 只作历史读取）— **条件成立（record/IPC/UI 面）／主进程 registry 面未落地 → P1-1**

| 判据 | 结论 | 证据 |
|---|---|---|
| record/result/frame = cancelled + human_terminated | ✅ | `buildHumanTerminalRecord` 固定 `actor:'human'`/`state:'cancelled'`/`cause:'human_terminated'`（`:5142-5145`）；`terminateClusterNode` 返回 `state:'cancelled'`（`:5292,5305`）；终态帧 `terminal: terminalContext.state`（`:4997`） |
| 新写 `failed(human_aborted)`？ | ❌ **仍存在（M10 层）** | `ChildSessionCoordinator.stop()` 在核确认 idle 后**无条件** `transition(childSessionId,'failed','human_aborted')`（`ChildSessionCoordinator.ts:209`）；`stopGovernanceChild` 只把 `terminalContext` 用于帧发射（`:4990-5013`），**未**回写协调器终态；`getGovernanceChildLifecycle`（`:5402-5407`）仍返回 `{state:'failed',reason:'human_aborted'}` |
| `failed` 只允许 guard/system（record 值域） | ✅ | record 构造路径恒 human/cancelled；guard/system 路径未在本批新写 record（f34 侧 record 只透传） |
| `human_aborted` 只作历史读取（**声明**） | ⚠️ **声明与实现不符** | G2 §7-8 写「`SUBAGENT_TERMINAL_REASONS` 保留 `human_aborted` 仅历史读取；新终止路径不再写入」；事实上终止路径经协调器**仍写入** `failed/human_aborted`（同上） |

> 影响半径：M10 观察面与同一 record 的 `state` 不一致（§2.3.2 表中 `state` 对 M10 标 ✓，且 K6 要求 M10 是同一 record 的观察面）；用户可见面存在真实分叉通道：`renderer/src/services/delegationAbort.ts:76-84` 读 `getGovernanceChildLifecycle`，`failed/human_aborted` 会驱动委派块 `failureReason`（`AgentChat.tsx:1158-1159` 渲染「已中止」）。

### 3.3 零父 user message / H4=A — **通过**（结构面 + 运行时 mock 面双证）

| 判据 | 结论 | 证据 |
|---|---|---|
| 新路径无 `/prompt` / `sendParentMessage` / `delivery=steer` | ✅ | 动作面仅返回 `{terminateNode}`（`useClusterTreeActions.ts:194`）；`terminateClusterNode`/`stopGovernanceChild` 无 `/prompt`、无 `sendClusterParentMessage` 调用（`:4898-5025`、`:5234-5315`）；UI 无 `[data-cluster-message-input]`、无调用（`ClusterTreeCard/Node/Canvas` 仅注释提及退役） |
| 父会话 user 增量 = 0（运行时） | ✅（hook/main-action 层） | `R0RedH2Terminate:208-215` 断言 `clusterSendParentMessage.mock.calls.length === 0`；`F34EMainActionServer.test:91,112,365` 断言 terminate 不调 `sendParentMessage` |
| 父信号只结构化投影 | ✅（record 路径） | `emitChildTerminalFrame(terminalProjection)`（`:4786-4787,4858,4994-5013`）；f34 有 record ⇒ 跳过父 prompt fallback（`f34_eureka_guard.py:1087-1092`） |
| legacy 1.1.0 保留、新面零使用 | ✅ | `sessionStreamIpc.ts:311-317`、`preload/index.ts:821-830` 保留；新 hook/UI 不调用（grep 全 production 面仅注释） |

> 注意：f34 **无 record** 路径仍保留 `parent_notification_fallback`（`/prompt`，`f34_eureka_guard.py:778-894`），条件退役 = `M2/M3_landed`；已登记（G2 §7-5、批档 §7.2-4），**不计本批闭合**。

### 3.4 证据门（evidence ≥2 且异源 / record 缺失 ⇒ unknown / affected 与 scope）— **部分通过（P1-3/P1-4）**

| 判据 | 结论 | 证据 |
|---|---|---|
| evidence ≥2 且运行期异源 | ✅（语义成立）／⚠️ 证据 id 为同进程合成（观察项 O-4） | `evidence` 固定两条：`{kind:'action_receipt',source:'main', at:requestedAt}` + `{kind:'idle_confirm',source:'kernel', at:confirmedAt}`（`:5147-5155`）；`sources.size>=2` 有测试（`R0RedH2Terminate:161-165`、`clusterActionsContract` 同源负例） |
| record 缺失 ⇒ unknown（不伪造） | ✅ | UI `record` 缺失 ⇒ `recordAbsent` + `notice('record 缺失 · unknown')`（`ClusterTreeCard.tsx:160-165`）；`ReceiptDrawer` 有 `data-record-absent-unknown`；契约测试 `R-M13-25` 有正负例（`clusterActionsContract:624-641`） |
| `affected` 与 scope 一致 | ⚠️ 两处未收口 | ① **少报**：`registeredDescendantsOf` 只取 registry 已登记后代（`:5097-5115`），kernel-only 后代被级联停掉但不入 `affected`（G2 §7-6 已登记，**批档 §7.2 未承接**）；② **多报**：`affected` 取「全部已登记后代」，而级联只停 busy 面（`:5550-5556`），空闲后代未受影响却计入 `affected`；契约 A6「实际受影响后代」两解 |
| 叶子 subtree `affected=[]` 口径澄清 | ⚠️ 合理但需契约正本修正 | public schema `affected` 无 `minItems`（已机器解析），A6 = 「有后代时不得漏」的解释可成立；但 §2.2.1 字段表原写「subtree 必填非空」——**行为对、文档未正**，应在 s0601 正本改一处措辞，不得只留变更档 |

### 3.5 R3 H3=D（无 turnKey / origin 继承 / Trigger 真源 / 归档只读 / 跨原点交集 0）— **通过（数据层）**（附观察项 O-1）

| 判据 | 结论 | 证据 |
|---|---|---|
| 无 `turnKey`/`turn_key`/`round_*` 存储 | ✅ | production 面仅注释（`rootInput.ts:19`、`turnArchive.ts:14`、`clusterTree.ts:10,270`）；负例断言 3 处（`R3TurnOrigin:321-402`、`clusterTree.test:153-154`、`R0RedH3Origin:47`）；`round_msg_*` 命中为**既有消息主键前缀**，非回合存储（观察项 O-6） |
| origin 继承 / 缺失 unassigned / derived 需证据 | ✅ | `resolveOrigin`（`clusterTree.ts:281-340`）：覆盖缺 evidenceId ⇒ fail-closed `unassigned`；子节点只 `spawn_inherited`；`newTurn` 纯派生；synthetic 仅 root |
| Trigger 注入真实根输入 id（非伪造） | ✅ | `useRootInputId` 读 `state.messages.messageIdsByTopic[buildAgentSessionTopicId(sessionId)]` → 最后一条 `role==='user'` 的 `Message.id`（`rootInput.ts:33-64`、`useRootInputId.ts:13-15`）；畸形 ⇒ null，不回退旧回合；Trigger `:215` 注入、`:231` 注释、`:125` 诊断锚 |
| 归档快照只读 | ✅ | `deepFreezeTree` 深拷贝 + 递归冻结（`turnArchive.ts:88-99`）；`createTurnSnapshot` 冻结 record + nodeIds（`:134-142`）；`normalizeRecord` 再冻结（`:147-155`） |
| 跨原点 id 交集 = 0（fail-loud） | ✅ | `buildTurnArchive:208-233` 三重校验（当前↔历史、历史↔历史）抛 `TurnArchiveError` |

### 3.6 R3 C4（治理三族/unknown 单列/主树零治理）与 C3（64 截断/孤儿/守恒）— **通过（数据层）**

| 判据 | 结论 | 证据 |
|---|---|---|
| 三族 + unknown 单列、unknown 不归 Homura | ✅ | `normalizeGovernanceType`/`governanceFamilyOf`（`governanceGroup.ts:27-63`）：显式 type > `source==='governance'` > role（role 只判成员）；无 type 且 governance 源 ⇒ `unknown` |
| rel/abs 深度 | ✅ | `absDepth=node.depth`；`relDepth=absDepth-族最小`（`:140-149` 起） |
| 主树零治理节点 | ✅ | `partitionClusterTree`（`clusterTree.ts:419-444`）：治理节点及后代剔除、root 永不剔除、stats 重算；`buildGovernanceGroupVM.main` 由其派生 |
| BFS 64 显式截断 | ✅ | `MAX_SUBTREE_NODES=64`（`useChildSessions.ts:25`）；超限计入 `omitted`（`:86-89`），`truncated`（`:96`） |
| 孤儿可见、不静默挂根 | ✅ | 空/空白/错父 ⇒ `orphans`、不入 childSessions、不入队（`:78-85`）；clusterTree 侧空串 parent 不再当 null 根（G3 §3.1 末行） |
| 计数守恒 | ✅ | `seen++` 于去重后单点（`:76-77`），三桶互斥 ⇒ `seen === childSessions+omitted+orphans`；R3TruncationOrphan 20 案含守恒反事实断言 |

### 3.7 反向锁：旧测试修改是否留旧期望引文 / 是否静默削弱 — **通过**

逐文件 diff（改前快照 vs 当前）：

| 文件 | 变更形态 | 判断 |
|---|---|---|
| `R0RedH2Terminate` | 229→275 行，重基为 record 15 字段；旧 receipt/snake 口径整组退役 | 有逐字旧引文（G2 §5.1 == 快照原文）；新断言**更强**：`Object.keys(record).length===15`、`sources.size>=2`、`FORBIDDEN_RECORD_KEYS=[]`、父留言 IPC=0 |
| `useClusterTreeActions.test` | 155→174，二步/父留言用例整组退役 | 有逐字旧引文（G2 §5.2 == 快照原文）；保留越权 fail-loud/缺 actor/接口缺失 |
| `ClusterTreeActions.f27f` | 242→286，两步 UI 重写 | 有逐字旧引文（G2 §5.3）；「非根入口/根无入口/已终止禁用/不 emit NAVIGATE」保留 |
| `EurekaAgentService.f27ClusterActions` | 278→383，仅 F3-α/β 两处期望改 | 有逐字旧引文（G2 §5.4 == 快照原文）；legacy 留言用例原样保留（新增 110 行） |
| `R0M13TerminateRecord` | 451→452，仅 1 行（默认 mock 加合规 record） | **断言函数零改动**（§5.5 陈述与 diff 一致） |
| `clusterActionsContract` | 215→728（+514） | 旧 12 案逐字保留（唯一 1 行删除为夹具改形） |
| `sessionStreamIpc.f27ClusterActions` | 148→286（+138，0 删） | 纯新增 |
| `terminalFrame` / `e1e2` / `preloadActorForward` / `ClusterTreeArbitration.f27b6` | **0 增 0 删** | 回归锁原样 |
| `ClusterTreeTrigger` / `ClusterTreeStateIntegration.r1` | 仅新增（0 删） | 加性 mock/接线 |
| `R0RedF2ClickV103` | 184→183，**仅删 mock 的 `sendParentMessage` 键** | 断言零改动（独立 diff 证实） |
| `SessionService.test` | 旧 `toEqual` 原文以注释逐字保留（L529-539），新期望 L540-550 | 符合 rules-5/反向锁 |

### 3.8 写面 / 保护面 — **通过**

| 判据 | 结论 | 证据 |
|---|---|---|
| 未改 `public/**` | ✅ | 48 文件 max mtime = 2026-10-23 22:20（本批窗口 = 2026-10-24 00:25–01:40） |
| 未改 `opencode/**`（内核） | ✅ | 7987 文件 max mtime = 2026-10-22 02:37（`tool/task.ts`，早于本批；R0_M13_RED §6 已 pin SHA256） |
| 未改 `AGENTS.md` | ✅ | mtime 2026-10-21 10:29 |
| `.trae/specs/**` 仅主线程追加 | ✅（时间窗判定） | `tasks.md` mtime 01:40:06，内容为**主线程 append-only** 的 R2∥R3 台账节（含残余），G2/G3 报告均声明不写该面 |
| `vitest.config.ts` | ✅（归属主线程；**一处时点更正**） | mtime 01:40:16 > G3 §5.4 审计时点 00:22；内容含批档 §五 预登记的 5 个文件（L348-352）+ 既有 `R0RedH2`（L335），另含 7 个 **R4 计划文件（磁盘尚不存在）** ⇒ 判定为**并发 R4 预登记**，非 G2/G3 越界；但 G3 §5.4「未改」的表述已过期 |
| 未重启共享核/桥 | ✅ | kernel lease `startedAt=2026-10-23T21:57:01`、`generation=1`、`adopted=false`；`bridge_instance.json` mtime 21:57:24 |
| 未启 dev / 未跑 MDLT | ✅（负向声明，见 §5） | `test_reports/runtime_ports.json` mtime 2026-10-22；本批窗口无新 `runtime_ports_dev-*.json` |

### 3.9 证据真实性（RED→GREEN 与主线程复跑）— **通过**

- **本审查独立复跑**：main 4/138、renderer 2/56、browser 7/117、Python 52 —— 全部 rc=0，**与执行者计数口径可逐项对齐**（83+12+25+18=138；35+21=56；18+9+24+23+20+R0RedH2/R2TerminateAction=117）。
- **RED 真实性**（抽查 8 例）：`red_options_guard.main`（5 failed/20 passed，`promise resolved instead of rejecting`）、`red_pre_impl`（15 failed/3 passed）、`red_pre_R2TerminateAction`（7 failed/4 passed）、`r3_3/red_truncation_orphan`（20 红，含 `expected undefined to be 1`）、`g3r2_red_trigger`（`expected 'unassigned' to be 'root_input'`）、`g3r2_red_schema`（`expected true to be false`）、`red_pre_R0M13`（6 条 `AssertionError`，含 `expected 'failed' to be 'cancelled'`）。**无 `TypeError`/`SyntaxError` 冒充红**；r3_1/r3_2 的 RED 形态为**收集期模块缺失**（G3 已自陈，且文件内含反事实 `toThrow` 断言：R3TurnOrigin 14、R3GovernanceGroup 5、R3TruncationOrphan 5、clusterTree 19）。
- **主线程复跑日志存在且计数一致**：`verify_r2r3_browser.log` 9/136、`verify_r2_main.log` 4/151、`verify_r2r3_reg_browser.log` 7/46、`verify_r2r3_reg_renderer.log` 4/106、`verify2_{web,node}.log` 空 stderr（= 0 error）。
- **G3 typecheck 归因**：round-1 `typecheck:web` 13 error 全落 G2 写面（G3 §5.3 表逐条具名），round-2 最终两腿日志为空 ⇒ 0 error；本审查未发现 G3 文件命中。

### 3.10 残余诚实性 — **基本诚实，但台账有 3 处漏承接（P1-3）**

已显式登记且与本审查一致：内核 M2/M3（当前不可判定）、f34 真机/R2-4（当前不可判定）、R4-5 归档/治理/回执 UI（未闭合）、`parent_notification_fallback` 条件未满足、幂等表进程内 256、全局停止 `human_aborted` 未统一、e19 浏览器白名单缺口、Trigger 冷启动 `unassigned`。

**漏承接 / 不准确**：
1. G2 §7-6「`affected` 不含 kernel-only 后代」→ **批档 §7.2 无此项**；
2. `R0RedF2` 的 **5 条已知红仍在**（C6-01/02、C2-01/02/03，R4 归属）→ 批档 §7.2 无此项（只在 G2 §4 旁支回归出现）；
3. G2 §7-8「新终止路径不再写入 `human_aborted`」→ **与 `ChildSessionCoordinator.ts:209` 矛盾**（P1-1）；
4. `R0_M13_RED` 的 K 系列源码静态（9 案）本批**未复跑**，其中 `K6`（`sendClusterParentMessage` 体内 `/prompt` 命中=1）按设计仍为红（legacy 保留）——无任何文档写明 K 系列当前红绿态。

---

## 4. 结论等级

### P0（阻断）= 0

逐条对照 P0 判据：无假绿（本审查独立复跑全绿；RED 为真实 `AssertionError`）；无静默削弱（逐文件 diff + 旧引文核对）；未越界写 `public/**`/内核；无「不可判定写成闭合」（内核/真机/UI 均显式标注）；**原子性未被破坏**（一次 terminate 一条 record，无双对象）。

### P1（警示放行必列，须修正或正式登记后方可进入 W1-β 收口）

| # | 问题 | 证据 | 影响 | 条件 |
|---|---|---|---|---|
| **P1-1** | **H1=A 未落到 M10 主进程 registry**：人类经集群树终止后，`childSessionCoordinator` 仍以 `failed + human_aborted` 收口；record/IPC/UI 为 `cancelled + human_terminated`。G2 §7-8 的「新终止路径不再写入」表述与实现相反 | `ChildSessionCoordinator.ts:209`；`EurekaAgentService.ts:4990-5013`（只用于帧）、`:5264`（未向协调器传上下文）；`getGovernanceChildLifecycle:5402-5407`；`delegationAbort.ts:76-84` | 同一终止在两个观察面产生不同终态（§2.3.2 M10 `state` ✓ / K6）；委派块徽标可见分叉；按 R-M13-06 口径属「人类终止新写 failed+human_aborted」 | HC-1/EC-3/SC-3 |
| **P1-2** | **M9 投影零覆盖 + 级联 frameId 别名**：`terminalProjection` 无任何测试；subtree 级联把同一 `frameId` 传给每个子节点投影（`targetSessionId` = 子），一个 frameId 对 N 个 target | `EurekaAgentService.ts:4786-4787,4993-5012,5561-5565`；全仓 `terminalProjection` 仅 6 处且全在生产文件；`clusterActionsContract:521-570` 的 M9/M10 断言是**测试侧从 record 重建**（同义反复，不触生产 emit 路径） | §2.3.2 / A10 / K1「同一 record 的投影」在生产路径未被验证；级联子帧可能被读成「该子另有 record」 | EC-3/SC-3/P3 |
| **P1-3** | **残余台账漏承接 3 项**：kernel-only `affected` 缺口、`R0RedF2` 5 条已知红、`R0_M13_RED` K 系列（K6 仍红=设计内）未登记 | G2 §7-6/§4；批档 §7.2（9 项，无以上）；`R0_M13_RED:91`（K6） | 交 R4/R5 时易被读作「已闭合」 | HC-3/SC-3/EC-7 |
| **P1-4** | **`affected` 语义双向未收口**：①少报 kernel-only；②多报「非 busy 的已登记后代」。且 §2.2.1「subtree 必填非空」与 A6 措辞冲突，仅以变更档澄清、契约正本未改 | `EurekaAgentService.ts:5097-5115`（登记后代全集）vs `:5550-5556`（仅 busy 面）；批档 §7.2-7；contract §2.2.1 vs A6 | 回执「实际受影响」可被质疑不实；后续若被当合规判据会误伤 | HC-1/SC-3 |

### 观察项（不阻断，建议随批登记）

| # | 观察 | 证据 |
|---|---|---|
| O-1 | **origin 每轮重建即重算**：`originInputId` 由当前 rootInputId 继承派生（契约明定不持久化），新用户回合后既有子节点被**重新归属到新回合**；结合 `buildTurnArchive` 的跨原点交集 fail-loud，长生命周期子会话跨回合时归档构建会**抛错**（R4-5 集成需先裁决建模） | `clusterTree.ts:314-337`；`turnArchive.ts:208-233`；G3 §10.4-2 未覆盖此点 |
| O-2 | record 缺失但 `ok:true/cancelled` 时 hook 仍 `driveTo(cancelled)`（M10 渲染层），而回执显示 unknown —— 两层语义并存（G2 §6-4 已登记），建议 UI 文案显式区分 | `useClusterTreeActions.ts:178-188`；`ClusterTreeCard.tsx:160-165` |
| O-3 | `ReceiptDrawer` 硬编码 `user_messages_added: 0` 徽标：§2.3.3 允许 DOM 展示常量，但生产页面未区分「常量」与「实测」 | `ReceiptDrawer.tsx:102` |
| O-4 | evidence 的 `source:'kernel'` 元素 id 由主进程合成（`idle:<sid>:<confirmedAt>`），真实核证据经 in-process busy mirror 中介；R5 真机应保留原核观测引用，否则「异源」可被质疑为同进程自证 | `EurekaAgentService.ts:5149-5154`；`probeKernelBusyNearRealTime`（`:4952,4979`） |
| O-5 | 两个旧测试仍保留 `sendParentMessage: vi.fn()` mock 键（生产已无该键）：非削弱，但属陈旧桩，易误导后继读者 | `ClusterTreeTrigger.test.tsx:43`；`ClusterTreeStateIntegration.r1.test.tsx:76` |
| O-6 | `round_*` 禁令与既有 `round_msg_*` 消息主键前缀同名域碰撞：机械扫描须限于 VM/存储键（R3 测试已按 `/^(turnKey\|turn_key\|round_)/` 作用于节点键，正确） | `R3TurnOrigin:76`；`fixtures/bisimulation/expected_keys_round1.json:5` |
| O-7 | 幂等表 256 FIFO 淘汰的是 **promise**（含在飞项）：>256 并发时极旧的在飞 key 被淘汰后重放会二次触发停止链（边界概率极低；G2 已登记「进程内 256 FIFO」，此子边界未细分） | `EurekaAgentService.ts:5087-5094` |

---

## 5. 未独立验证项（不得伪装已证伪）

1. **`clusterTree.test.ts` / `governanceGroup` 等 G3 旧测试的改前原文**：`snapshots/pre/g3/` 仅存 SHA256/manifest，**无文件副本**；本仓无有效 commit（`git rev-parse HEAD` 失败），故 G3 侧「旧 32 案 + 3 新案、无静默削弱」**仅基于执行者声明 + 计数自洽（35+21=56 与本审查实跑 56 一致）**，未做逐行 diff。G2 侧 13 个旧测试因有 pre 副本，已逐行 diff 验证。
2. **`R0_M13_RED` K1–K9 源码静态与 guard**：本批未复跑；K6（`sendClusterParentMessage` 内 `/prompt`）按设计仍红，其余状态**当前不可判定**。
3. **「未重启共享核/桥/dev」「未跑 MDLT」**：为负向声明。已用 kernel lease（`startedAt/generation/adopted`）、`bridge_instance.json`、`runtime_ports*.json` mtime 佐证窗口内无重启/无新 dev；**无法证明「绝对未发生」**。
4. **`test_reports/f27/r1/integration/logs/verify_r2r3_*.log` 的运行者归属**：日志内容与时间戳支持「主线程独立复跑」，但日志本身不自证调用者；本审查以**自己复跑**（4/138、2/56、7/117、Python 52）作为独立证据源替代。
5. **UI 观感 / 380 面板溢出 / 弹层绝对定位**：纯 DOM 单测通过 ≠ 真机观感（wp-3 §7-4/7-5 自陈），归 R4/R5。
6. **`public/schema/subagent/subagent_cluster_actions.schema.json` 1.1.0 的 s0601 流程留痕**：本次仅确认 schema 已含 `TerminalRecord`（15 字段、`additionalProperties:false`、`evidence.minItems:2`、`affected` 无 `minItems`）与 CHANGELOG 文件存在；**未核验其 1.1.0 变更是否走了 s0601 → GN-004 → 人类 → Geass 全链留痕**（属 22:20 上一批，不在本批写窗）。

---

## 6. 后续动作

1. **P1-1 必须先处置再谈 W1-β 收口**（二选一，均须留痕）：
   - (a) 修：`stopGovernanceChild` 在有 `terminalContext` 时，把协调器终态按 `terminalContext.state/cause` 收口（或 `settleFromEvidence(...,'cancelled')` 等价路径），并补一条**主进程侧**断言（`getGovernanceChildLifecycle` → `cancelled`）；
   - (b) 登记：删除/更正 G2 §7-8「不再写入」表述，把「M10 主进程 lifecycle 仍 failed/human_aborted」列为**未闭合**，归 R4 或单独修复批，且不得在本批任何面向人类的呈报中使用「终止已按 H1=A 统一」。
2. **P1-2**：补一条触生产 `emitChildTerminalFrame` 的断言（M9 投影 `frameId` 与 record 同值、`targetSessionId` 等于 record），并对「subtree 级联子帧是否允许共享 frameId」做出裁决（Geass/契约 §2.3.1 增一句）。
3. **P1-3/P1-4**：批档 §7.2 补 3 项残余；`affected` 语义（含 kernel-only / busy 过滤）与「subtree 必填非空」措辞，走 s0601 正本修正（只改文档，不改行为）。
4. 观察项 O-1（origin 跨回合重归属 + 归档 fail-loud）在 R4-5 建模前须显式裁决；O-4 在 R5 真机取证中补原核观测引用。
5. 四锚更新（spec/topology/checklist/note）建议在 P1-1 处置结论落定后统一收口，避免「已闭合」字样提前进入锚点。

---

## 7. 三值状态登记（本审查自身）

| 项 | 状态 |
|---|---|
| R2 原子性/H2=E（record 层） | **已闭合**（实体证据：代码 + 独立复跑 138/117） |
| R2 H1=A（record/IPC/UI 层） | **已闭合**（同上） |
| R2 H1=A（M10 主进程 lifecycle 层） | **未闭合**（P1-1，实体证据 `ChildSessionCoordinator.ts:209`） |
| R2 H4 / 零父 user message | **已闭合**（结构 + hook/main-action 断言；真机待 R5） |
| R2 f34 真机 / 内核 M2/M3 | **当前不可判定**（执行者声明，未复跑；本审查不升格） |
| R3 H3=D 数据层（origin/归档/C4/C3） | **已闭合**（代码 + 独立复跑 56/117） |
| R3 生产 UI 消费（M0/M1/M2、治理 dock） | **未闭合**（R4-5，执行者已声明） |
| 本批整体（W1-β 收口） | **未闭合**（P1-1..P1-4 未处置前不得宣称） |
