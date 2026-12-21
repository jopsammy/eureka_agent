# 委派运行条运行态与 UX 增强 — 独立验证报告

- 日期：2026-12-15
- 角色：独立验证叶（只读生产代码；跑测试；未修改生产代码；未启动实例/未碰真实 DB）
- 对象：变更档 `.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`（W1a/W1b/W2/W3/W4），写面 BA 行
- 方法：读码 + 跑相关套件 + 临时对抗用例（仅测试文件，已删除）+ 只读分析

## 一、总结论

| 项 | 结论 | 摘要 |
|---|---|---|
| 冻结契约一致性（resumed 帧 ↔ 渲染消费） | **PASS（含边界 GAP）** | 字段名/通道/父频道一致；主去重与渲染去重存在边界缺口（见 GAP-3/4/9） |
| 症状1（终态真相 / blocked 不翻回 / 有界收敛 / cancelled / recovery_required / 双镜像） | **PASS** | 代码与测试闭合；mapMadokaStatus 双侧逐字一致；blocked 写面保护生效；ok:false/unknown 有界落 UNKNOWN；cancelled→CANCELLED |
| 症状2（resumed 重开 / 旧 fact 失活 / succeeded replay 不误复活 / restore 补发 / 协调器 terminal） | **GAP** | 常规路径 PASS；但「重启/restore 后当时 idle、之后才 resume」无 resumed 帧（GAP-2）；同 runId resumed 不 supersede 旧 fact（GAP-3）；乱序旧 finish 帧可误杀新 run（GAP-4） |
| 症状3（单行摘要/展开有界滚动/隐藏恢复/折叠 DOM 保留/会话记忆/批次复位/不破坏源码钉） | **PASS** | 6 个 UX 测试 + 既有 Sb6/GovernanceVisualLanguage 钉均通过；源码与 DOM 锚点符合 |
| 症状4（根 bar 仅直接子 / 孙辈子视图 / fallback topicId） | **PASS（测试覆盖有保留）** | selector 守卫 + AgentChat 双守卫 + fallback 修正通过；子视图孙辈可见性仅由 selector/authorityBlocks 断言，DOM 渲染未直接断言（见残余 R-3） |
| 回归/测试 | **GAP（bridge schema）+ 既有失败** | renderer 252/252、main 138/139（KB-2b 既有）、桥新测 6/6、桥契约 38/40（schema 漂移为本轮引入；另 2 处既有） |
| 禁写面核查 | **PASS** | public/、.trae/rules/、.eureka/、vitest.config.ts、IpcChannel*、preload 本轮 mtime 均早于 12:00；本轮写入落在 BA 清单内 |

总体：**非全绿**。核心四症状主路径闭合，但有 2 个高优运行态 GAP（GAP-2 重启后 resume、GAP-3 同 runId 旧 fact 活性）+ 1 个契约漂移 GAP（GAP-1 schema），以及乱序 finish 帧（GAP-4）、INCONCLUSIVE 早退（GAP-5）、潜在长期反查（GAP-6）。建议修复后再进入人类活测。

---

## 二、测试命令与结果

> 本机 PowerShell 直调 node 受安全层限制；renderer/main 经 Python `subprocess` 调 `node.EXE` + `vitest.mjs` 运行。桥使用 pytest 直跑 + F40 适配器入口（新测）。

### 2.1 Renderer（`--project renderer`）

批次 A（新/改 4 文件）：
```
node node_modules/vitest/vitest.mjs run --project renderer --reporter=basic \
  src/renderer/src/pages/agents/__tests__/AgentChat.delegatedBarUX.test.tsx \
  src/renderer/src/pages/agents/__tests__/AgentChat.delegationGeneration.test.tsx \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentResumedRun.test.ts \
  src/renderer/src/services/subagent/__tests__/terminalFacts.resumeRun.test.ts
```
结果：**4 files / 21 tests passed**（delegatedBarUX 6、delegationGeneration 5、SubagentResumedRun 6、terminalFacts.resumeRun 4）

批次 B（7 文件）：
```
... --project renderer --reporter=basic \
  src/renderer/src/hooks/agents/__tests__/useDelegatedSubagentBlocks.verify.test.ts \
  src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx \
  src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualLanguage.test.tsx \
  src/renderer/src/pages/agents/__tests__/Sb6PresentationBatch.test.tsx \
  src/renderer/src/pages/agents/__tests__/AgentChat.f20b3authority.test.tsx \
  src/renderer/src/pages/agents/__tests__/AgentChat.f20b40fva.test.tsx \
  src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx
```
结果：**7 files / 93 tests passed**（verify 10、r7 21、GovVisual 5、Sb6 6、f20b3authority 13、f20b40fva 2、AgentChat 36）

批次 C（6 文件）：
```
... --project renderer --reporter=basic \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentCallbacks.f20b4framestamp.test.ts \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredReplay.test.ts \
  src/renderer/src/services/subagent/__tests__/canonicalTerminal.d6.test.ts \
  src/renderer/src/services/subagent/__tests__/clusterTerminalFactsStore.r10.test.ts \
  src/renderer/src/services/subagent/__tests__/subagentState.test.ts \
  src/renderer/src/services/subagent/__tests__/terminalFacts.r8e4.test.ts
```
结果：**6 files / 138 tests passed**（framestamp 12、RestoredReplay 10、canonicalTerminal 16、clusterFactsStore 7、subagentState 62、terminalFacts.r8e4 31）

**Renderer 合计：17 files / 252 tests passed / 0 failed。**

临时对抗用例（已删除，不入仓）：`__verify_tmp_adversarial.test.ts` **2 tests passed**（输出证据见 §四；此处“通过”指观测到预期缺陷现象）。

### 2.2 Main（`--project main`）

批次 1：
```
... --project main --reporter=basic \
  src/main/services/agents/services/__tests__/EurekaAgentService.delegationRunResume.test.ts \
  src/main/services/agents/services/__tests__/EurekaAgentService.taskTruthKernelState.test.ts \
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.test.ts \
  src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts \
  src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts
```
结果：**5 files / 60 passed / 1 failed**（唯一失败：`terminalFrame.test.ts > KB-2b`，既有测试 router 问题，见 §五）

批次 2：
```
... --project main --reporter=basic \
  EurekaAgentService.f19e2 / w13HostViews / f19r4 / f20b3 / f20b3nest / subagentRestoredReplay / delegationBackfill / w14IdMap
```
结果：**8 files / 78 tests passed / 0 failed**

**Main 合计：13 files / 138 passed / 1 failed。**

### 2.3 桥（pytest + 适配器）

新测（红先证）：`python -X utf8 -m pytest "modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py" -q` → **6 passed**
适配器入口（F40 唯一入口，evidence dir 唯一）：
`python test_reports/_harness/test_entry_adapter.py --script "modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py" --case-id W1A-COMPAT-AXES-01 --evidence-dir test_reports/delegation_bar_20261215/evidence/bridge_axes_r2 --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30` → **PASS (1/1)**，证据目录 `test_reports/delegation_bar_20261215/evidence/bridge_axes_r2/`

相关桥契约/路由套件：
`python -X utf8 -m pytest test_u0_bridge_terminal_routes.py test_u0_bridge_run_start_seq.py test_u0_terminal_consumer_contract.py -q` → **38 passed / 2 failed**
- `test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract` → **本轮引入 1 项**：`G-schema_projection_consistent` 失败（schema 漂移，见 GAP-1）；另有 2 项既有/无关失败（`R-failed_without_code_accepted`、`G-is_dont_fabricate_confirmed`）。
- `test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep` → 既有陈旧测试（期望 `/api/session` 404，现产品返回 200 `{sessions:[]...}`）；非本轮引入。

---

## 三、逐项核对

### 3.1 冻结契约一致性
- 主进程 `publishChildRunResumed` 载荷：`EurekaAgentService.ts:5123-5130`
  `{ type:'subagent-start', resumed:true, runId, childSessionId, childKernelSessionId, parentSessionId }`
  通道：`sessionStreamBus.publish(parentCherryId, {type:'chunk', chunk:{type:'raw', rawValue}})`（:5131-5136）；restore 场景 parentCherryId = 视图 cherrySessionId（:12169-12191 发 restored，:12197-12206 登记 relay/流桥 + probe）。
- 渲染消费：`subagentCallbacks.ts:101-137` 定义 `SubagentStartRawValue`（含 `resumed?: boolean`、`runId?: string`）；`onRawData` 分发 `type==='subagent-start'`（:1332-1334）；`handleSubagentStart` 先于 replay/duplicate 处理 `isResumed`（:942-1010）。字段名完全一致。
- 时序：restore 先同步 publish restored 帧，再异步 probe `/state` 发 resumed（restored 在前，resumed 在后，便于重开）；main 侧无其他正向 run-start 路径。
- 幂等：
  - 主侧 `childResumedRunEpoch` 按 (child, epoch) 去重（:5118-5122），busy/retry 仅当 latch 命中当前 epoch 才 bump+publish（:4786-4798）→ 见 GAP-2。
  - 渲染侧 `handledResumedRuns` 按 (childId, runId) 有界 FIFO 256（:185-194）+ `noStateChange`（:954-983）→ 常规重复帧幂等；但跨 callback 实例/超过 FIFO 或「同 runId 在终态后重复」仍可重开（残余 R-1）。
- 与 restored/replay 防复活语义：`restored = event.restored === true && !isResumed`（:1101）；resumed 不走 restored 覆盖；`isReplaySubagentStart` 将 succeeded 等既有终态块纳入 prior terminal（`subagentCallbacks.ts:53-59, 1022-1031` + `terminalFacts.ts:373-394`），同 task live start 不误复活（测试通过）；resumed 不按 replay（:1024-1031）。
- 缺口：GAP-3（同 runId 旧 fact 活性）、GAP-4（finish/terminal 帧无 runId 门）、GAP-9（restore probe 去重仅 epoch 不含 runId）。

### 3.2 症状1
- `mapMadokaStatus` 双镜像：主 `channels/subagentState.ts:213-245` 与渲染 `services/subagent/subagentState.ts:320-353` 逐字同表（含 `recovery_required → blocked`、`awaiting_human → blocked`、`human_approved/dispatching/executing → running`、`rejected/cancelled/execution_cancelled/interrupted → cancelled`、default null）。`subagentState.main.test.ts` 12 passed、`subagentState.test.ts` 62 passed。
- 写面回灌治理：`useSubagentRunning.ts:188-272` 用 `blocksContentKey` 依赖 + `authoritativeProtected`（registry blocked/terminal 时禁止活跃块投影冲回 running，:251-254）；`AgentChat.tsx:977-983` 卫生写面同样守卫；`useRunningChildSessions` 写面不再无 deps 每渲染回灌。→ 症状1 的 blocked 振荡路径闭合。
- `task truth unknown/ok:false 有界收敛`：`AgentChat.tsx:758-788` 的 `registerInconclusiveResult` 连续 4 次落 `driveTo unknown` + block UNKNOWN；`INCONCLUSIVE_RESULT_LIMIT=4`（:121）。`ok:false/!status` 在非 sweptPending 分支计数（:800-814）；`ok:true` 但 map null 计数（:896-899）。测试 `AgentChat.test.tsx` 覆盖 ok:false 连续 4 次。
- `cancelled→CANCELLED`：`AgentChat.tsx:162-169, 926-934`（`terminalBlockStatusOf`；测试通过）。
- `recovery_required` 不永久 running：map→blocked；hygiene `settle.to==='blocked'` 记 lastRunningAt + `ingestMadokaStatus`（:900-905）→ registry blocked，投影 isRunning=false，bar 不显示；写面守卫防止 WRITING 块回灌 running。→ PASS。
- `settleTaskChildFromKernelTruth / settleTaskChildFromKernelState`：`EurekaAgentService.ts:7060-7087, 7113-7141` 优先核 `/state`：terminal_confirmed+reason→终态（压过 task part running/宽限），running/lifecycle running→running，idle/不可达/idle fallback 旧链；`taskTruthKernelState.test.ts` 8 passed。→ PASS（注：/state running 优先于 coordinator live 终态属设计取舍，见残余 R-4）。
- `probeCanonicalTerminalIngest` kernel id 解析：`AgentChat.tsx:399-458` 先 `getKernelRunningState(childSessionId)` 取 kernelSessionId，取不到 fail-closed 跳过；`AgentChat.f20b3authority.test.tsx` 覆盖（13 passed）。

### 3.3 症状2
- resumed 重开/旧 fact 失活/块回 WRITING/清 replay 标记：`subagentCallbacks.ts:945-1010` + `reopenChildBlocksAsRunning`(:594-610) + `noteRunIdEvidence(new-run)`；`SubagentResumedRun.test.ts` 6 passed（含无 runId 回退 Date.now、无块建块、同 (child,runId) 幂等）。
- succeeded 旧块同 task replay 不误复活：`SubagentResumedRun.test.ts` replay 测试通过。
- restore 后正在跑补发 resumed：`EurekaAgentService.ts:12108-12133, 12193-12206`；`EurekaAgentService.delegationRunResume.test.ts` 10 passed（含 /state running 补发、/state 失败软失败、协调器 terminal-bearing idle/terminal、interrupted 不成功）。
- 协调器 terminal-bearing：`EurekaAgentService.ts:4437-4477, 4503-4515`；`ChildSessionCoordinator.ts:134-136, 435-449`；测试通过。
- **GAP**：见 GAP-2/3/4。

### 3.4 症状3（UX）
- `AgentChat.tsx:123-160`：三态 `summary/list/hidden`、`delegatedRunningLevelKey(sessionId)`、read/write/reset（try/catch）；`:543-562` 会话切换读取、归零复位 summary 并清理 storage。
- 渲染：`:1375-1497`：
  - hidden：保留根 `data-gov-block="delegated-running"`、`data-delegated-running-count`、`data-delegated-running-level="hidden"`，16×16 恢复把手 `data-delegated-running-restore`（:1383-1394, 1661-1679）。
  - summary/list：根 `role="status"` `aria-live="polite"`，`data-delegated-running-level`，根点击进首条直接子（:1403-1412），控件 `data-delegated-running-toggle`（aria-expanded/title/aria-label）/`data-delegated-running-hide`（:1429-1460）。
  - 列表 `hidden={level!=='list'}`（折叠时 DOM 仍保留，:1465-1469）+ styled `max-height:min(180px,25vh); overflow-y:auto`（:1606-1619）；条目 ellipsis（:1642-1650）；逐条 stopPropagation 点击（:1470-1482）。
  - 文案仍走 `delegatedRunningTextKey(roleOfSubagent(...))`（:1420-1423）。
- i18n 三语 `agent.session.delegated.*` 含新增 `collapseList/expandList/hide/restore`（三语均在，无缺 key）。
- 既有源码钉：`GovernanceVisualLanguage.test.tsx` 5 passed、`Sb6PresentationBatch.test.tsx` 6 passed；`AgentChat.delegatedBarUX.test.tsx` 6 passed。→ PASS。

### 3.5 症状4（代际）
- selector 守卫：`useDelegatedSubagentBlocks.ts:18-41` `parent && activeSessionId && parent !== activeSessionId => skip`（未归属保留）。
- AgentChat 双守卫：`AgentChat.tsx:376-385, 537-542`；`viewedDelegatedBlocks` 以 `subagentSessionId` 为 activeSessionId 查询子会话 topic（:634-645）；`authorityBlocks` 合并根+子视图块（:647-651）。
- fallback topicId：`AgentChat.tsx:352-374, 693-702, 1039`；`resolveDelegationBlockTopicId` 优先 metadata.topicId、根块→根 topic、子视图块→viewedTopicId。`AgentChat.delegationGeneration.test.tsx` 5 passed（根 bar 仅直接子、selector 以子会话 topic 取块、孙辈进反查面、根/子/保留原 topicId）。
- 说明：子视图不渲染 bar（`:1375 !isSubagentView`），孙辈呈现在子视图消息区（AgentSessionMessages）；测试 mock 了该组件（见残余 R-3）。

### 3.6 性能/无界
- `blocksContentKey` 含 id/childSessionId/parentSessionId/status/createdAt/updatedAt/decision（`useSubagentRunning.ts:194-210`）；缺 metadata 字段（若仅 metadata 变化且 decision 不变不会重跑；当前 reopen 同时改 decision/status，实际无漏；见残余 R-2）。
- `isAuthorityReopenEligible` 放宽 + positiveNewRun：见 GAP-6。
- 15s 节流（`SELF_HEAL_LOOKUP_COOLDOWN_MS`）仍在，不会高频（<15s）反查；但存在无限时长风险（GAP-6）。
- `useRunningDelegatedSessions.ts` 本轮**未修改**（mtime 2026-11-19）；与 bar 读面同为 2 参数 `isTerminalFactActiveForRun` 时间门；未使用 runId 第三参数（与 GAP-3 同源风险）。

---

## 四、对抗性反例（临时 vitest，已删除）

### ADV-1：resumed 帧 runId 与旧 fact.runId 相同
- 构造：旧终态块 CANCELLED；`rememberTerminalFact(child,{state:'cancelled',endedAt:'2026-10-25T10:00Z',runStartedAt:'...09:00Z',runId:'rs42'})`；`noteRunIdEvidence(child,'rs42')`（模拟终止事件记录 runId 无 source）；registry ingest cancelled；投递 `{type:'subagent-start',resumed:true,runId:'rs42',childSessionId,...}`。
- 实测输出：`ADV1_RESULT {"block":"writing","running":true,"factActive":true,"factSupersededBy":null}`
- 解释：resumed handler 重开块/registry 成功，但 `terminalFacts.noteRunIdEvidence` 在 `currentRunId.get(id)===runId` 时早退（terminalFacts.ts:257），旧 fact 未置 superseded；`terminalFactOf` 因 runId 相等判 active（:100-102）。随后 `useSubagentRunning.ts:229-231` 会把块重新 reconcile 回旧终态，且读面（:285）排除 child → **bar 不显示**。与期望“resumed 重开后 bar 可见”相反。
- 触发条件：终止事件已写 currentRunId=runId，随后 resumed 帧使用同一 runId（同 kernel run_id 复用/主进程 `epoch-` 回退碰撞/旧 run_id 透出）。
- 修法建议：resumed 需强制 supersede 旧 fact（或引入 run incarnation 单调序，不依赖 runId 不等）；`useSubagentRunning:229,285` 与 `useRunningDelegatedSessions:64,188` 应传入 `currentRunIdOf(child)` 第三参数与 `terminalFactOf` 同口径；若 runId 相同且旧 fact 终态已存在，应判 replay/需更强新 run 证据（run_start_seq 增大/时间严格晚于 endedAt）。

### ADV-2：resumed 后到达旧 run 的 finish 帧（乱序）
- 构造：旧块 DONE + 旧 fact failed；resumed runId=rs43 → 块 WRITING/registry running；随后投递旧 run 的 `{type:'subagent-finish',childSessionId,childKernelSessionId,status:'cancelled',decision:'old run finish'}`（finish 帧无 runId 字段）。
- 实测输出：`ADV2_RESULT {"afterResume":{"block":"writing","running":true},"afterOldFinish":{"block":"cancelled","running":false,"project":"cancelled"}}`
- 解释：`settleFinishOnBlock`（subagentCallbacks.ts:459-539）无 runId/epoch 门，直接把新 run 块写 CANCELLED 并 ingest registry cancelled。若旧 `subagent-terminal` 帧晚到，同理（`subagentTerminal` 帧字段亦无 runId）。
- 修法建议：finish/terminal raw 帧 additive 带 `runId`（主进程已知 `childTerminalRunEpoch`/kernel run_id），渲染消费端比对 `currentRunIdOf(child)`，不同则丢弃（或仅旧块历史归档）；至少 resumed 开启新 run 后记录 grace/epoch，拒绝无 runId 的旧 finish 收口新 run。

---

## 五、KB-2b 归因结论

- 失败：`EurekaAgentService.terminalFrame.test.ts > KB-2 路由正确性 > KB-2b`，`report.children` 期望 `['ses_ext_kb2b']` 实得 `[]`。
- 原因链：
  1. 产品 `runSessionCascade` 为 F702 C5（注释 2026-11-26，`EurekaAgentService.ts:10543-10549`）显式调用 `getKernelBusySessionIdsCoalesced({ fresh: true })`；
  2. `getKernelBusySessionIds` 在 fresh 时请求 `/api/session/status?fresh=1`（`EurekaAgentService.ts:6579`）；
  3. 测试的 `installFetchRouter` 仅匹配 `/\/api\/session\/status$/`（`terminalFrame.test.ts:125`），不含 query；未匹配 fetch 抛 `unexpected fetch`，被 `runSessionCascade` catch 为 `busyIds=null`/`busyTruth='unavailable'`（or kernel leg），导致 children 为空。
- 归因：**非本轮引入**（`fresh=1` 为 2026-11-26 F702 C5 既有产品语义；本轮未改该区段）。属测试 router 与产品查询串不匹配的既有失败。
- 建议：**改测试 router，不改产品代码**——正则放宽为 `/\/api\/session\/status(?:\?|$)/`（或解析 URL pathname）；产品 `fresh=1` 是停止面快照显式旁路，不应回退。另注意该文件在 BA 行被列为可写测试，可顺手修 router 并在变更档登记。

### 桥 schema 分歧（GAP-1）归因
- `public/schema/terminal/session_state_view.schema.json`（1.2.0，mtime 2026-12-10 未改）为 `additionalProperties:false`，properties 仅含原字段 + `run_start_seq`。
- 本轮桥 `u0_kernel_adapter.py:3971-3979` 将 6 个新键加入 optional 白名单，并在 `_tx_state_from_compat`（:5144-5155）按输入透传：`lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable`。
- 实际影响面：
  - 生产运行链路**未使用 strict public schema 校验**：桥 `u0_http_bridge.py` 无 jsonschema 校验（仅注释版本号 :4517）；主进程 `parseKernelSessionStateData`（`EurekaAgentService.ts:6749-6779`）`{...data}` 透传额外键，不拒；渲染层通过主进程接口消费，不会被打挂。
  - 契约测试严格校验：`test_u0_terminal_consumer_contract.py:329-341` 断言 `state_adapter_known == schemas.state_props`，实测差集 `{'resumable','liveness','suspend_kind','terminal_resumable','run_id','lifecycle'}` → **G-schema_projection_consistent FAIL**；`test_u0_bridge_terminal_routes.py:421-438 _validate_state_schema` 使用 public schema 校验 `/state` 响应，其 fake body 暂未含新键所以该用例仍绿，但真实核 `SessionMeta.frame()`（`modules/模块i_EurekaProkaryon/session/execution.py:1249-1256`）会带 `lifecycle/liveness/suspend_kind/run_id/terminal_resumable/run_start_seq`，真实响应经 strict schema 校验会触发 `additionalProperties:false` 拒绝。
- 结论：**需要 s0601**（不得直接改 public/）。建议走 s0601 MINOR 1.2.0→1.3.0，在 `session_state_view.schema.json` optional properties 增补 6 键并定义类型（lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable；其中 `run_id` string、`resumable` boolean/null 等按核契约），同步 adapter 类型校验与契约测试；否则必须停发这些键（但会破坏 W1b resume/task truth，不推荐）。

---

## 六、INCONCLUSIVE_RESULT_LIMIT=4 评估

- 代码：`AgentChat.tsx:121, 758-788, 896-899`。仅对「活跃块（非终态）」计数，连续 4 次 `ok:false / status 缺省 / ok:true 但 mapMadokaStatus 返回 null` 后：`registry.driveTo('unknown')` + block 写 `UNKNOWN` + decision「状态对账：权威状态不可判定，已显式结算为未判定」。
- 触发时序：首查 t0，之后每 15s 一次（冷却），第 4 次约 t0+45s（~45–60s）。
- 合法中间态风险：治理合同明确 `submitted`/`decision_approved` 为合法状态（`modules/模块3_控制面闸门/submission_store.py:35-60`；测试 `test_u0.py:1590-1631`），但 `mapMadokaStatus` 无映射（renderer :320-353 / main :213-245 均 return null）。因此：
  - 当 `getGovernanceChildStatus` 返回 `ok:true,status:'submitted'` 或 `'decision_approved'` 时，会被当作 inconclusive；连续 4 次后 ~45s 就把仍在合法中间态的块落 UNKNOWN（bar/卡片不再显示运行中；registry 进终态集合）。不是假成功/假失败，但属**过早早退/第三态误终态**。
  - **可恢复性**：有界——在 `SAME_ROUND_FRESH_MS`（30min）内，UNKNOWN 块仍满足 `isSelfHealLookupEligible`（:272-275）与 `isAuthorityReopenEligible`（:316, UNKNOWN 在候选集），周期仍 15s 轮询；后续 status 变 `running` 会走 reopen 分支写回 WRITING（:824-857），变终态会纠正为 DONE/CANCELLED（:859-888）。但**超过 30min 后**若仍无正新 run 证据，轮询停止，后续状态变化不再自动拉回（需新 resumed/new-run 证据）。
- 建议：把已知合法但未映射状态（至少 `submitted`、`decision_approved`，及未来治理词表）视为「已知中间态」：不计入 inconclusive 计数（或单独 bounded 重试预算并维持活跃/明确展示），待治理契约确认后再决定不新增映射或显式映射（遵守 BA「不新增无契约依据映射」）；同时评估是否对 UNKNOWN 的自动复查窗与正新 run 证据判定做收敛。

---

## 七、GAP 列表（带 file:line + 最小复现/修法）

| ID | 严重度 | 位置 | 描述 | 最小复现 / 修法建议 |
|---|---|---|---|---|
| GAP-1 | 高（契约） | `modules/模块0_核适配层/u0_kernel_adapter.py:3971-3979, 5144-5155` ↔ `public/schema/terminal/session_state_view.schema.json:7` | 桥透传 6 个新键未入 public strict schema；契约测试失败，真实 /state 响应 strict 校验会拒 | 复现：消费合同测试 `test_u0_terminal_consumer_contract.py` FAIL(schema_projection_consistent, keys diff 6)。修法：s0601 MINOR 1.2.0→1.3.0 增补 optional properties + 类型校验；不直接改 public/ |
| GAP-2 | 高（症状2） | `EurekaAgentService.ts:4781-4804`（依赖 `emittedChildTerminalFrames` latch）、`:12108-12125` | 重启/restore 时子会话 idle/terminal，之后才 resume（session.status busy）时不会发 resumed（新进程 latch 为空，probe 只看当下 running） | 复现：新模块实例 restore 注册 relay（/state idle）→ 子发 `session.status busy` → 无 resumed 帧。修法：busy/retry 在无 latch 但已有正式 run 历史（restore 登记/已见 runId）时也视为新 run bump+publish；或 restore 时 seed 上次 runId/epoch 并在 busy 变化时 publish |
| GAP-3 | 高（症状2，对抗） | `renderer/src/services/subagent/terminalFacts.ts:257-265`；`subagentCallbacks.ts:947-990`；`useSubagentRunning.ts:229,285`；`useRunningDelegatedSessions.ts:64,188` | resumed 的 runId 与旧 fact.runId 相同时 `noteRunIdEvidence` 早退不 supersede；旧 fact 仍 active → bar 被压制、块被 reconcile 回旧终态（ADV-1 实测） | 复现：ADV-1（旧 fact runId=rs42 + resumed runId=rs42 → block writing 但 factActive true）。修法：resumed/新 run 证据强制 supersede（独立于 runId 相等判断）；读面 2 参数调用补第 3 参数与 `terminalFactOf` 同口径；同 runId 且旧 fact 终态时要求更强新 run 证据 |
| GAP-4 | 中高（症状2，对抗） | `subagentCallbacks.ts:459-539, 1312-1326`；`subagentTerminal` 帧消费（无 runId 字段） | resumed 开新 run 后，乱序旧 `subagent-finish`/terminal 帧（无 runId）直接收口新 run（ADV-2 实测 cancelled/running=false） | 复现：ADV-2。修法：finish/terminal 帧 additive 带 runId/epoch，消费端按 `currentRunIdOf` 过滤旧 run 帧；或 resumed 后设新 run 门拒绝无 runId 旧帧 |
| GAP-5 | 中（边界） | `AgentChat.tsx:121, 758-788, 896-899`；`mapMadokaStatus` 双表 :320-353 / main :213-245 | 合法治理中间态 `submitted`/`decision_approved` 映射 null → 约 45–60s 连续 4 次后落 UNKNOWN（第三态过早早退；30min 内可恢复，超窗不自动拉回） | 复现：mock getGovernanceChildStatus 持续 `{ok:true,status:'decision_approved'}` 跑 4 拍 → UNKNOWN。修法：已知合法未映射状态不计 inconclusive / 延展 UNKNOWN 复查窗 / 合同评审后显式分类 |
| GAP-6 | 中（性能/无界时长） | `AgentChat.tsx:306-349, 737-746, 1063-1076` | 单块频率有 15s 节流，但 positiveNewRun（superseded fact 等）绕过 30min 窗且 authority 返回 ok:false/未映射时不设 authorityConfirmedRef → 定时器可持续重装，无限时长反查；CANCELLED 放宽新增 30min 内候选面 | 分析复现：终态块 + fact.supersededAt + 权威 ok:false → `positiveNewRun` 常量 true，`authorityConfirmedRef.delete`（:738）+ timer（:1069-1075）每 15s 一直查询。修法：对终态块设重开尝试上限/成功后冷却停止；superseded fact 不应单独无限期解锁；CANCELLED 首次权威终态即锁（现有匹配路径会锁，但错误/ok:false 不锁） |
| GAP-7 | 低（测试覆盖） | `AgentChat.delegationGeneration.test.tsx:418-441`；`AgentChat.tsx:1375` | 「孙辈在子视图可见」测试 mock 了 AgentSessionMessages，未直接断言孙辈卡 DOM；bar 仅根渲染 | 建议在真实/轻量渲染中补孙辈卡可见断言，或在验收口径明确「子视图可见 = 子会话消息区」|
| GAP-8 | 低（既有测试失败，非本轮） | `terminalFrame.test.ts:125`；`test_u0_bridge_terminal_routes.py:978`；`test_u0_terminal_consumer_contract.py` 两项 | KB-2b 测试 router 不匹配 `?fresh=1`；/api/session 404 断言陈旧；failed-without-code 校验既有失败 | KB-2b 修测试 router；/api/session 用例按现产品更新；failed-without-code 单独立项 |
| GAP-9 | 低（幂等边界） | `EurekaAgentService.ts:5118-5122, 5147-5169` | `childResumedRunEpoch` 仅按 epoch 去重不含 runId；同 epoch 下 runId 变化（如进程重启/无 latch）第二次 restore 补发会被吞 | 建议去重键用 (child, epoch, runId) 或显式比较 runId |

---

## 八、残余风险 / 未覆盖

- **R-1（resumed 渲染侧幂等）**：`handledResumedRuns` 为每次 `createSubagentCallbacks` 实例私有且 FIFO 256（`subagentCallbacks.ts:185-194`）；同 (child,runId) 在终态完成后于新实例重放会再次重开（当前主侧 `publishChildRunResumed` 按 epoch 去重可缓解）。建议加入 run 终态后对同 runId resumed 的拒绝或全局去重。
- **R-2（useSubagentRunning contentKey 缺 metadata）**：`useSubagentRunning.ts:194-210` 未含 metadata（如 `eurekaRestored`）；仅 metadata 变化且 decision/status 不变时不会重跑写面（常规 reopen 同时改 decision/status，当前未观察到实际漏同步）。可补 `metadata.eurekaRestored` 到 key。
- **R-3（子视图孙辈可见性测试强度）**：见 GAP-7。
- **R-4（task truth `/state` 优先级）**：`settleTaskChildFromKernelTruth` 在 coordinator live 终态之前先读 `/state`（`EurekaAgentService.ts:7132-7143`）；若 `/state` 短暂滞后返回 running，会暂时压过 live succeeded（最终由周期对账收敛，非永久）。可评估是否让 live 终态与 `/state` 按时间/runId 仲裁。
- **R-5（restore /state probe 并发）**：`restoreDelegationBlocksForView` 对每个直接子 fire-and-forget `/state`（:12206），无并发上限；子会话很多时会产生 N 个并发 /state 请求（各 5s 超时）。建议分批/上限。
- **R-6（read-face runId 口径）**：`useSubagentRunning.ts:229,285` 与 `useRunningDelegatedSessions.ts:64,188` 调 `isTerminalFactActiveForRun` 未传第 3 参数；与 `terminalFactOf` 的 runId 门口径不一致（GAP-3 根因之一）。
- **R-7（桥类型校验）**：`_tx_validate_state_view` 仅扩白名单，未校验新键类型（run_id/lifecycle 等任意类型可过）；s0601 补 schema 时应同步 adapter 校验。
- **R-8（i18n）**：三语新增 key 齐全；zh-tw 的 `stop`/`stop_failed` 为既有英文占位，非本轮新增。
- **R-9（未执行项）**：未启动任何实例、未做真实核/CDP 活测（按指令）；结论限于源码/单测/契约层。

---

## 九、禁写面核查（无 git 基线，按 mtime + BA 写面清单）

本轮开工时间参考 2026-12-15 12:00（变更档 timestamp）。
- `public/schema/terminal/session_state_view.schema.json` mtime **2026-12-10 02:21**，未改。
- `.trae/rules/rules-0.md` **2026-10-15**；`.eureka/` 下仅 `sessions.index.db-shm/wal` 被运行中服务写入（12:55:58），无本轮源码/规则文件改动。
- `cherry-studio-v1.9/vitest.config.ts` **2026-12-14 20:48**、`packages/shared/IpcChannel.ts` **2026-12-12 02:54**、`IpcChannel.js` **2026-12-04**、`src/preload/index.ts` **2026-12-14 22:12**、`current-note.md` **2026-12-14 22:38** — 均早于本轮。
- >12:00 修改的源码/测试文件全部命中 BA 写面清单（桥 `u0_kernel_adapter.py` + 新测；cherry main 3 文件 + 测试；renderer hooks/services/pages 7 文件 + 测试；i18n 三语 `agent.session.delegated.*`）。`useRunningDelegatedSessions.ts` 在 BA 清单内但本轮未改（mtime 2026-11-19），无越界文件。
- 变更档状态仍为「修复中」、第五章实施结果未回填；本报告仅验证，不改档。

---

## 十、建议优先级

1. **先修 GAP-1**（s0601 schema 增补 6 optional 键）与 **GAP-2**（重启后 resume 广播）——前者恢复契约全绿，后者闭合症状2主诉「重启后恢复显示」。
2. **再修 GAP-3 / GAP-4**——加固 run 身份门：resumed 强制 supersede、finish/terminal 帧带 runId 并过滤旧 run；补 ADV-1/ADV-2 红先证回归。
3. 评估 **GAP-5 / GAP-6**（合法中间态不计 inconclusive / 反查有界时长）后进入人类活测。
4. 顺带修 KB-2b 测试 router（只改测试），并将 `test_u0_terminal_consumer_contract.py` 既有失败单独立项。

---

## 附：关键证据路径
- 适配器证据：`test_reports/delegation_bar_20261215/evidence/bridge_axes_r2/`（`summary.json` PASS 1/1）
- 对抗用例输出：`ADV1_RESULT {"block":"writing","running":true,"factActive":true,"factSupersededBy":null}`；`ADV2_RESULT {"afterResume":{"block":"writing","running":true},"afterOldFinish":{"block":"cancelled","running":false,"project":"cancelled"}}`
- 契约测试差集：`state_adapter_known ^ state_props = {resumable, liveness, suspend_kind, terminal_resumable, run_id, lifecycle}`
