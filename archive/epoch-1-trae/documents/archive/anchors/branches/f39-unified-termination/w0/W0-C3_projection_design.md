# f39 W0-C3 · 投影设计（`subtreeActivity` / `deriveNodeActivity` / usageInstances / terminalFacts）

> **状态**：**设计冻结，未实现。** 写面归 AUTH-CH（cherry）/ AUTH-UI（module12，f27 owner + V5）；W0 只定义形状与判据。
> **依据**：f39 `spec.md` §2.0.2/§2.0.3/§5.2/§5.2.3/§5.3.1；`父会话 idle 调查` §6/§7；`run 设计` §2.2/§四.5。

---

## 一、`subtreeActivity(sessionId)`（cherry 聚合；权威）

### 1.1 API 形状（W0 冻结）

```ts
type SubtreeActivitySource = 'kernel_status_children' | 'cherry_projection' | 'mixed' | 'unknown'

interface RunRef {
  sessionId: string          // **cherry id 空间（session_*）**；公共 API 只出 cherry
  kernelSessionId?: string   // 核 id（ses_*），仅审计/对账用，可选
  runId?: string | null
  state: string              // SubagentState（9 态；blocked 属非终态）
  idSpace: 'cherry'          // **frozen：RunRef.sessionId 恒为 cherry**
}

interface SubtreeActivity {
  sessionId: string          // 入参/回显 = cherry session id
  active: boolean            // 任一非终态 run，或 activityUnknown，或命中 spawn 宽限
  runningRuns: RunRef[]      // cherry id 空间
  runningSessionIds: string[]// **cherry id 空间**（unique(runningRuns.sessionId)）
  activityUnknown: boolean   // 查询失败/超时/映射失败 => true；不得判 completed/inactive
  source: SubtreeActivitySource
  observedAt: string         // ISO
  spawnGraceUntil?: string   // 出生宽限窗口结束时间（ISO）；命中宽限内 = active/unknown
  kernelRootSessionId?: string // 起始 cherry→kernel 解析结果（审计）
  kernelOnlyAudit?: string[] // 无 cherry 映射的核 child（R-SUBTREE-KERNEL-ONLY；审计面）
}
```

- **权威 = cherry 聚合**；renderer **只投影**，不得自行 BFS 取代（红线 #7）。
- **W0 additive**：RunRef 增 `idSpace:'cherry'` 与可选 `kernelSessionId`；SubtreeActivity 增可选 `kernelRootSessionId` / `kernelOnlyAudit`——均为**审计/对账字段**，不改变 `runningSessionIds` 的 cherry 语义；V1 确认后可正式投影。
- 数据源：核 `/session/status` + `/session/:id/children` BFS（本会话 + 全部后代）。
- **id 空间（P1-2 冻结）**：API 入参/输出都是 cherry；起始用 `resolveGovernanceChildId(cherrySessionId) -> kernelRootId`；BFS 全在核 id 空间；每个核 child 用 `M` 转回 cherry 后才进入 `runningRuns/runningSessionIds`。**无法映射的核 child 不进 cherry 数组**，记 `R-SUBTREE-KERNEL-ONLY` 到审计（不得静默丢）；**但 kernel-only busy 必须计入 `active`**（否则会把真实活动误判为静默）；根映射失败 ⇒ `activityUnknown=true`。
- **resolver fallback**：`resolveGovernanceChildId` 现有失败会 fallback 到 raw id；若 raw id 不是核 id（`/status`/`/children` 查询失败），必须按映射失败处理（`activityUnknown=true`），**不得**把 raw cherry id 当核 id 继续 BFS 并判 inactive。
- **`M_subtree` ≠ `K_target` 的冻结 M**（P1-2）：`subtreeActivity` 需要覆盖**整棵子树**，不能用“仅目标 abort 的 K_target 映射快照”代替；`M_subtree` 用 DB 反查（agents.db 会话登记）/`sessionRelay`，逐 child 解析；无行/不可解析 ⇒ `R-SUBTREE-KERNEL-ONLY` + `activityUnknown` 保守处理。
- **非终态** = `requested / spawning / running / blocked / settling`；终态 = `succeeded / failed / cancelled / unknown`（unknown 是终态但证据不足，活动判定按保守处理）。
- **blocked 的探测**：核 `/status` 在等待权限/问答时可能仍显示 idle；`blocked` run 必须由 cherry registry/state 补入 `runningRuns`（`source='mixed'`）。核与 cherry 都无法判定时 ⇒ `activityUnknown=true`，不得判 inactive。
- `active=true` 当且仅当任一非终态 run **或** `activityUnknown` **或** 命中 spawn 宽限。

### 1.2 BFS 与失败语义

```text
subtreeActivity(cherryRoot, deadlineMs=5000):
  # P1-2：起始 cherry -> kernel
  kernelRoot = resolveGovernanceChildId(cherryRoot)
  if kernelRoot == null: return {sessionId:cherryRoot, active:true, runningRuns:[],
                                runningSessionIds:[], activityUnknown:true,
                                source:'unknown', observedAt:now, kernelRootSessionId:null}
  deadline = now + deadlineMs
  visitedKernel = {kernelRoot}
  queue = [kernelRoot]
  kernelBusy = Set()
  kernelOnly = []                 # R-SUBTREE-KERNEL-ONLY 审计
  activityUnknown = false
  usedKernel = false
  while queue:
    if now > deadline: activityUnknown = true; break     # BFS deadline（P2-12）
    kid = queue.pop()
    try status = kernel.getStatus(kid)                   # busy/idle
    catch/timeout: activityUnknown = true; continue
    usedKernel = true
    if status.busy: kernelBusy.add(kid)
    try children = kernel.children(kid)
    catch/timeout: activityUnknown = true; children = []
    for c in children:
      if c not in visitedKernel: visitedKernel.add(c); queue.push(c)

  # P1-2：核 id -> cherry id；unmapped 进审计，不静默丢
  cherryBusy = []
  for kid in kernelBusy:
    cid = M(kid)                       # 受理快照/DB 反查/sessionRelay
    if cid and cid.parsed: cherryBusy.append({sessionId:cid, kernelSessionId:kid})
    else: kernelOnly.append(kid); record R-SUBTREE-KERNEL-ONLY

  # P1-3：blocked / requested / settling 由 cherry registry/state 补入
  cherryActive = cherryRegistry.runs(cherryRoot)        # 含 blocked/requested/settling/running
  cherryRuns = cherryBusy ∪ cherryActive                # 按 cherry sessionId 去重
  usedCherry = cherryActive.length > 0

  # 宽限：刚 spawn、核尚未登记 busy
  inGrace = spawnGraceUntil != null && now < spawnGraceUntil
  # kernelOnly = 核显示 busy 但无 cherry 映射；不得静默丢，也必须计为活动
  active = activityUnknown || cherryRuns.length > 0 || kernelOnly.length > 0 || inGrace
  source = (usedKernel && usedCherry) ? 'mixed'
         : usedKernel ? 'kernel_status_children'
         : usedCherry ? 'cherry_projection' : 'unknown'
  return {sessionId:cherryRoot, active, runningRuns:cherryRuns,
          runningSessionIds:[...new Set(cherryRuns.map(r=>r.sessionId))],
          activityUnknown, source, observedAt:now, spawnGraceUntil, kernelRootSessionId:kernelRoot,
          kernelOnlyAudit: kernelOnly}
```

- **unknown fail-closed**：任一查询失败/超时/BFS deadline/根映射失败 ⇒ `activityUnknown=true`；**不得**判 `completed`/`inactive`；终止门按 active 处理（不 no-op）；审计 `R-SUBTREE-ACTIVITY-UNKNOWN`。
- **spawn→runner-busy 出生宽限**：子会话刚创建、`/status` 尚未登记 busy 时，用 `spawnGraceUntil`（默认 **180s**）兜底；宽限内 `active=true`/unknown，**不得**判不活跃；宽限后仍无 busy 才转 idle。
- **blocked-only（P1-3）**：核 `/status` 全 idle 但 cherry registry 有 `blocked` run ⇒ `active=true`（`source='cherry_projection'` 或 `mixed`）；no-op 判定前**必须先 merge cherry registry**；新增 blocked-only 样本（T4/S10 红先证）。
- **no-op 条件**：只有 `runningRuns(subtree)=∅` **且** `activityUnknown=false` **且**不在宽限内 **且**merge 后 cherry registry 无 blocked/requested/settling ⇒ `already_terminal`（`record=null`、无 K/frame、`R-ALL-SILENT-NOOP`）。
- **P2-10 `activityUnknown`/grace 且 `K=∅` 的无 record 路径**：若 `active=true` 仅因 `activityUnknown` 或 spawn 宽限、且 abort 返回 `K_target=∅`、无 `cherryLegConfirmed`/`treeLegConfirmed` ⇒ **不产 record、不发 frame、不伪造 already_terminal**；返回 `{ok:false, state:'unknown', reason:'activity_unknown_no_cancel'}`，登记 `R-ACTIVITY-UNKNOWN-NO-K`，UI 呈 unknown。只有“真静默”（非 unknown/非宽限）才 `already_terminal`。
- **不阻塞 background**：activity-scoped 只影响终止门与节点投影，不改变父回合结束语义（D9）。

### 1.3 IPC / preload

- 新增 invoke：`agent-session-stream:cluster-subtree-activity`
  - request `{sessionId}`
  - response `SubtreeActivity`
- 主进程实现落 `EurekaAgentService.ts`（AUTH-CH）；preload 对应方法（AUTH-CH）；`sessionStreamIpc.ts` 通道常量（AUTH-CH）。
- §4.2.1 补列：`sessionStreamIpc.ts` / `preload/index.ts`（主线程 M1）。

---

## 二、`deriveNodeActivity(runState, subtreeActivity)`（renderer 派生投影）

### 2.1 正本与签名

```ts
type NodeActivity = 'running' | 'waiting_children' | 'completed' | 'terminal' | 'idle' | 'unknown'

function deriveNodeActivity(runState: SubagentState | null | undefined, subtree: SubtreeActivity | null | undefined): NodeActivity
```

- **canonical 纯函数落 `modules/模块12_集群树可视化/src/domain/state.ts`**（经 `@eureka/cluster-tree` 导出）；cherry renderer `services/subagent/subagentState.ts` 消费/转出同一实现，**不另造第二套逻辑**。
- **不改 `deriveProjections(state)` 签名/输出**；**不改 run 状态机**；**不改 `subagent_tree` 1.0.0**。

### 2.2 映射优先级（钉死）

| # | 条件 | 输出 |
|---|---|---|
| 1 | `runState ∈ {requested,spawning,running,settling}` | `running`（`requested`/`spawning` 为活动前态；`settling` 为收尾中） |
| 2 | `runState === 'blocked'` | `running`（**仍在活动**；blocked 不是终态；不映射为 waiting_children） |
| 3 | `runState ∈ {succeeded,failed,cancelled}` 且 (`subtree.active` 或 `subtree.activityUnknown` 或命中宽限) | `waiting_children` |
| 4 | `runState === 'succeeded'` | `completed` |
| 5 | `runState ∈ {failed,cancelled}` | `terminal` |
| 6 | 无 run / idle | `idle` |
| 7 | `runState === 'unknown'` | `unknown`（不伪造 completed） |

- 约束：run 仍 running/requested/spawning/settling/blocked ⇒ **即使后代也活跃，也不得标 waiting**。
- run 终态 + 子树活跃/unknown ⇒ waiting_children（保守）。
- **`isRunning` 仍只含 `{spawning,running,settling}`**；`requested`/`blocked`/`waiting_children` 不是 `isRunning` 成员；`waiting_children` 不是 run 状态，不进 `isRunning`、不进 `derivedProjections`、不进 `states`/`transitions`。
- `coerceLegacyState` **行为不变**：`waiting_children` → `unknown`，不抛错；新增独立 `coerceNodeActivity`（**只产出 NodeActivity 6 值**）：

| 输入 `coerceNodeActivity` | 输出 |
|---|---|
| `running` / `requested` / `spawning` / `settling` / `blocked` | `running` |
| `waiting_children` | `waiting_children` |
| `completed` / `succeeded` | `completed` |
| `terminal` / `failed` / `cancelled` | `terminal` |
| `idle` / null / undefined / `''` | `idle` |
| `unknown` / 词表外 | `unknown`（不抛错、不伪造 completed） |

- 调用点（`delegationAbort`/`useSubagentRunning`/`useClusterTreeActions`/`AgentChat`/`subagentCallbacks`/`DelegationGroup`/`SubagentBlock`/module12 `clusterTree`）**全部不改**，继续接收 9 态/unknown；`coerceNodeActivity` 只用于 `data-node-activity` 投影。

### 2.3 UI 锚点

- `data-state` **保留 run state（9 态）不变**。
- 新增 `data-node-activity="<NodeActivity>"` 承载父等待。
- T13 断言 `[data-cluster-node="<parentId>"]` + `[data-node-activity="waiting_children"]`；**不得**断言 `data-state=waiting_children`。
- 子孙运行中父显示 `completed` ⇒ T13 FAIL。

---

## 三、`usageInstances` 跨回合存在性

- 节点身份 = **sessionId**（唯一）；**不引入 occurrence 节点**、不重复 node id。
- 跨回合「存在」复用现有 usage 机制：
  - origin 实例 id = 真实 `childSessionId`；
  - 复用实例 id = `reuse:<usageOriginInputId>:<childSessionId>`；
  - `planUsageInstances` / `annotateUsageNodes` / `projectUsageInstanceIds` 既有。
- 当前回合按 usage 注记呈现；旧回合由 `turnArchive`/归档保留。
- 不变量：`subagent_tree.id` 唯一；`turnArchive` 跨原点业务节点 id 交集 = 0（会话根除外，`intersectTurnIds` 既有口径）；复用实例 id 只活在 usage/归档投影，**不回写真实树 nodeId**。
- W0 结论：`subagent_tree` **保持 1.0.0**（见契约草案）。

---

## 四、`terminalFacts` run-aware 与旧 record 保留

### 4.1 现状（已 run-aware）

- `terminalFacts` = **sessionId 键 + runId/runStartedAt 有效性门**（不是字面 `(sessionId,runId)` 复合键）。
- 已有 `isTerminalFactActiveForRun` / `noteRunStartEvidence` / `supersededAt`；内存 `factHistory` max 8；localStorage 只持久化每个 session 的当前 fact（不持久化全部 history）。

### 4.2 目标（W0 冻结）

- record 到达时写入 `runId`；消费侧**优先 `fact.runId === currentRunId`**；`runId` 不可得时回退 `runStartedAt` 门。
- legacy 无 runId 数据按 `runStartedAt` 安全门处理；**迁移不删除**。
- **7 处消费点统一要求**：消费 `useClusterTerminalFacts` 的有效事实表或显式 `terminalFactOf(id)`；**不得直接读原始 `facts` map**；新 run 后旧 fact 不得压制。
- **按语义重定位（P2-6；行号仅历史参考，实现前以语义锚点复核）**：

| # | 语义角色 | 现位置（历史） | 适配 |
|---|---|---|---|
| 1 | 生成 terminal 摘要文本 | `ClusterTreeTrigger.tsx:675` | 有效事实表；`fact.runId === currentRunId` 才展示 |
| 2 | 活动/呼吸判定排除已终止 child | `:748` | 有效事实表；新 run 已激活则不计终止 |
| 3 | 回合视图排除已终止 child | `:896` | 有效事实表；旧 turn 由归档保留，不用旧 fact 屏蔽新 run |
| 4 | 详情弹层排除已终止 child | `:1058` | `terminalFactOf(id)` |
| 5 | 状态列 `state` | `:1140` | 有效事实表；state 仅对当前 run |
| 6 | 历史/原因 | `:1167` | 可读 `latestTerminalFactOf(id)` 作历史，但**不得回写当前 state** |
| 7 | 选中会话详情 | `:1264` | 有效事实表；选中会话当前 run 判定 |

- **中央服务写面（P1-4）**：`terminalFacts.ts` 必须纳入 WP9-F27 / AUTH-UI/V5；直接/间接消费者审计 = `useClusterTerminalFacts`、`useRunningDelegatedSessions`、`useSubagentRunning`、`SubagentBlock`、`subagentCallbacks`。`terminalFacts.ts` 的 runId 门与 history 改动未取 f27 owner 令牌前不得写。
- 旧 run record 保留：run 级 record store（主键 `(sessionId,runId)`）+ terminalFacts history + 归档；**新 run 不覆盖旧 record**。

### 4.3 record store（W0 形状；WP8-R）

```ts
interface TerminalRecordStore {
  get(key: { sessionId: string; runId: string }): TerminalRecordLike | undefined
  list(sessionId: string): TerminalRecordLike[]
  getByFrameId(frameId: string): TerminalRecordLike | undefined
  put(record: TerminalRecordLike): void   // append-only; same (sessionId,runId) returns existing
}
```

- retention：本轮沿用 256（仅淘汰最旧）+ renderer history max 8 + 归档；跨重启持久化/长期 retention = `R-RETENTION-1`（另轴）。
- **不得**覆盖同一 `(sessionId,runId)` 的既有 record；重试幂等。
- 新增查询 API 供 T10 使用：main `terminalRecordStore.get/list`；renderer `terminalFactOf` / `terminalFactHistoryOf` / `latestTerminalFactOf`。

---

## 五、消费者与写面（W0 只登记）

| 面 | 文件 | 令牌 / 门 |
|---|---|---|
| cherry subtreeActivity | `EurekaAgentService.ts`（AUTH-CH f39-only）、`sessionStreamIpc.ts`、`preload/index.ts` | AUTH-CH + G-CHERRY；§4.2.1 补列 |
| cherry nodeActivity / coerce | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | AUTH-CH + G-RUN；§4.2.1 ⑧ |
| module12 canonical deriveNodeActivity | `modules/模块12_集群树可视化/src/domain/state.ts` | AUTH-UI + f27 owner + V5；`src/domain/**` REC 独占；f14/F19 owner ack |
| **terminalFacts 中央服务** | **`cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts`**（runId/runStartedAt 门、history、supersededAt） | **f27 owner + AUTH-UI/V5（WP9-F27）**；直接/间接消费者审计见下表 |
| f27 terminalFacts 7 点 | `useClusterTreeActions.ts` / `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts` | f27 owner + AUTH-UI + V5 |
| terminalFacts 直接/间接消费者 | `useClusterTerminalFacts.ts`（直接）、`useRunningDelegatedSessions.ts`、`useSubagentRunning.ts`、`SubagentBlock.tsx`、`subagentCallbacks.ts`（间接） | 同窗口审计；旧 fact 不得压制新 run |
| module12 usage/归档 | `src/domain/{turnArchive,clusterTree}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts` | AUTH-UI + f27 owner + V5 |
| record store / 重激活 | `EurekaAgentService.ts`（record 区段） | AUTH-CH + G-RUN + JOINT-F34 |

---

## 六、W0 未做

- 未改 cherry/module12；未实现 `subtreeActivity`/`deriveNodeActivity`/IPC/store；未跑 UI/live。
- 未取得 AUTH-UI/V5/f14-F19 ack；未宣称 T9/T10/T11/T13 通过。
