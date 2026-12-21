# f27 集群树状态投影缺陷审计：刚启动的委派 subagent 直接显示为「已完成」

> **性质**：只读审计。未修改任何生产代码；未启停 dev/核/桥。
> **审计对象快照**：2026-10-22 工作区（`subagentState.ts` 最后改动 00:29、`subagentCallbacks.ts` 00:30、`ClusterTreeTrigger.tsx` 02:09）。
> **输入依据**：人类 2026-10-22 报告第 5 条（`20261022_模块0_f27集群树视觉交互重构.md:22`）。
> **证据口径**：所有判断均附 `文件:行号`；推导线（未被执行的）在文中显式标注「静态推导」。

---

## 0. 结论摘要

### 0.1 主根因（P0，桥侧）

**桥侧 task 子会话合成器把「出生后的第一帧 idle」当成「回合完成」，合成 `subagent-finish status=completed`。**

- 出生帧 `session.created`：`u0_task_subagent_synthesizer.py:222-251` 合成 `subagent-start`，并在 `:241` 向桥侧状态机**伪造喂入 busy**（`feed_kernel_event(child, "busy")`），但**没有把 child 记入 `_seen_busy`**（`_seen_busy` 只在 `:258-259` 的真实 `session.status busy` 分支写入）。
- 紧随其后的出生 idle（spawn 初始 idle / 状态重放）：`u0_task_subagent_synthesizer.py:261-294` 的「首帧即 idle」分支命中 `:263`，因 `_seen_busy` 不含 child，直接走到 `:280-282` 的 `settle_session(child, "succeeded")`，并在 `:286-294` 发出 `status: "completed"` 的 finish。
- 渲染侧 `settleFinishOnBlock`：`subagentCallbacks.ts:417-426` 把 `"completed"`（以及任何非 `failed/cancelled/error/unknown` 的 token）一律落成 `MessageBlockStatus.DONE`；`:450` 以 `ingestBlockStatus('done')` 写入唯一状态机。
- 唯一状态机：`subagentState.ts:207-209` `done → succeeded`，经 `:618-620` `driveTo` 到达 `succeeded`。
- 集群树：`ClusterTreeTrigger.tsx:233` 读 `projectSubagentState(id).state`；`clusterTree.ts:120-130` 的 `bucketOfState('succeeded') = 'completed'`；`ClusterTreeNode.tsx:47` 文案 `succeeded = 已完成`。

⇒ **刚创建的节点在下一次渲染就进入 completed 桶，显示「已完成」。**

### 0.2 为什么不是「闪一下」而是「整轮都显示已完成」

`succeeded` 是终态，唯一可逆终态是 `unknown`（`subagentState.ts:82`、`:106`、`:536-548`）。
此后真实 `busy` / `writing` 证据到达时，`driveTo` 的终态分支**静默 `return cur`**（TS：`subagentState.ts:536-548`；Python：`u0_subagent_state.py:385-395`）。
所以错误完成一旦写下，后续整个真实运行期都无法自愈——这与人类观察（刚启动就已完成、且持续如此）完全一致。

### 0.3 三条同族次根因（均为 fail-open）

| # | 位置 | 失效语义 |
|---|---|---|
| A | `subagentCallbacks.ts:417-426` | finish 的 `status` **缺省或词表外 token** 一律默认 `DONE`（「不是失败就是成功」）。测试已把它当契约（见 §4）。 |
| B | `EurekaAgentService.ts:4140-4152` | task 类反查在「kernel busy 不含该 child」且父侧守卫 `null` 时**默认 `succeeded`**（「idle = 完成」）。该路径被 `useRunningDelegatedSessions.ts:55-90` 在 DB-only 新行上真实调用。 |
| C | `EurekaAgentService.ts:6250-6274` | restored 帧可仅凭父 task part `completed` 打 `succeeded` 戳；不校验当前核 busy（只查 mirror，mirror 未就绪即落到父 part）。 |

### 0.4 一条潜伏链（非本次直接触发，但测试把它当契约）

`stateFromTopicLoading(false) => 'succeeded'`（`subagentState.ts:224`）。
当前生产代码**没有** `ingestTopicLoading` 调用点（全仓 `src` 检索只命中定义 `:623-625` 与测试），所以它不是这次的直接触发链；但它是公开写面 + 被测试固定为契约（`subagentState.test.ts:165`、`:379`），一旦接线即成为同族 P0。

### 0.5 视觉放大（同屏可误读）

即便状态是 `requested`/`spawning`（正确文案「已请求/启动中」），等轴测立方体在 `ClusterTreeIso.tsx:641-698` 里**没有为 requested/spawning/settling 写任何样式**，落回 `:647-655` 的默认实心填充；而 `succeeded` 同样走默认实心填充。也就是说：**刚启动的实心立方体与「已完成」的实心立方体完全同形**，只有标签小圆点颜色不同（`:34-41`）。统计行又只显示「运行中/已完成/被终止/总计」（`:346-362`），把 requested/unknown 隐藏掉，进一步放大误读。

### 0.6 最危险的 3 个测试盲区（详见 §3.3）

1. **合成器单测直接把「出生即 idle ⇒ completed」写成期望**：`test_u0_task_subagent_synthesizer.py:282-289`。
2. **状态机单测把「absence = success」写成契约**：`subagentState.test.ts:165`、`:201`、`:379`。
3. **finish 缺省/未知 token → DONE 被当成正确行为**：`R18J2OrphanFinishBuffer.test.ts:145,184`、`SubagentBlockPersistIdempotency.test.ts:191,197,205`。

---

## 1. 代码路径（producer → renderer → VM → UI）

### 1.1 总览

```
核 session.created ──► 桥合成 subagent-start ──► 渲染建块 WRITING ──► registry running
核 session.status idle（出生 idle）
   └─► 桥合成 subagent-finish status=completed
        └─► settleFinishOnBlock → DONE → registry succeeded
             └─► ClusterTree VM state=succeeded → bucket=completed → 文案「已完成」
```

### 1.2 主链逐步证据

| # | 发生点 | 代码 | 结果 |
|---|---|---|---|
| 1 | 桥 tap `session.created` | `u0_http_bridge.py:2392-2396` 调 `_task_synthesizer.consume(event)` 并把合成帧直接 `_sse_bus_publish_sync` 给父会话 | start 帧进入同一 SSE 总线 |
| 2 | 合成 birth | `u0_task_subagent_synthesizer.py:222-251`；`:241` 伪造 busy 喂桥状态机；`:238` 记 `_started`；`:242-251` 发 start | 桥状态机 `running`；**`_seen_busy` 仍为空** |
| 3 | 渲染建块 | `subagentCallbacks.ts:783-798`（建块）、`:813`（live 状态 WRITING）、`:888-891`（ingest `writing`） | registry `running` |
| 4 | 核出生 idle | `u0_task_subagent_synthesizer.py:253-294`；`:257` 先把 idle 喂桥状态机（`running→settling`）；`:258-259` 仅真实 busy 才写 `_seen_busy`；`:263` 命中首帧 idle 分支 | 桥状态机 `settling` |
| 5 | 桥结算 | `u0_task_subagent_synthesizer.py:280-282`：`proj_state == 'settling'` ⇒ `settle_session(child,"succeeded")`；`:286-294` 发 `subagent-finish status="completed"` | 桥状态机 `succeeded` |
| 6 | 渲染收口 | `subagentCallbacks.ts:417-426`：`completed` 不在失败集、也不是 `unknown` ⇒ `DONE`；`:432` 更新块；`:450` ingest `done` | 块 `DONE`，registry `succeeded` |
| 7 | 树投影 | `ClusterTreeTrigger.tsx:233` `stateOf: (id) => projectSubagentState(id).state`；`clusterTree.ts:120-130`；`:240-243` 统计 | bucket `completed`，`stats.completed += 1` |
| 8 | UI 文案 | `ClusterTreeNode.tsx:41-51`（`succeeded: '已完成'`）、`ClusterTreeIso.tsx:121,265` | 节点标签「已完成」 |

> **静态推导**：第 4 步的「出生 idle」是代码自己承认存在的形态——`:110-112` 注释明确写「避免 spawn 初始 idle 或桥重启后的伪 idle 被误判为完成」，但实现的首帧 idle 分支（`:263-294`）仍然完成结算。注释与实现相反，是本次缺陷的核心矛盾。
>
> **触发条件（诚实边界）**：主链要求 child 在**首个真实 `busy` 之前**先出现一帧 `session.status idle`（spawn 初始 idle、连接时状态重放，或桥重启丢 busy 都属此族）。若某次运行内核没有发这帧，则主链不触发——但 §1.4/§1.5/§1.6 的 fail-open 次链仍可独立产生同一结果（finish 缺省/词表外 token、核态 idle fallback、restored 戳被子块早退吞掉）。因此修复不能只堵「出生 idle」单点。

### 1.3 为什么终态不可逆让它变成持续错误

- 渲染侧：`subagentState.ts:536-548`，`isTerminalState(cur.state)` 且 `to !== failed`（无证据）时 `return cur`。
- 桥侧：`u0_subagent_state.py:385-395` 同语义。
- 后果：真实 `busy`（`mapKernelEvent` → `running`，`subagentState.ts:293-296`）到达时被静默吞掉；`useRunningChildSessions.ts:23-39` 每渲染重复 ingest 也无法回退。错误 `succeeded` 锁定整轮。
- 并且 `useRunningDelegatedSessions.ts:66-69` 对真终态（`succeeded/failed/cancelled`）**直接跳过反查**——一旦误判 succeeded，连权威 running 反查都不会再发起。这是「永不复查」的第二道锁。

### 1.4 次链 A：finish 缺省/未知 token → DONE

```ts
// subagentCallbacks.ts:417-426
const eventFailed = event.status === 'failed' || event.status === 'cancelled' || event.status === 'error'
const nextStatus = priorTerminal && !correctionAllowed
  ? prior!.status
  : eventFailed
    ? MessageBlockStatus.FAILED
    : event.status === 'unknown'
      ? MessageBlockStatus.UNKNOWN
      : MessageBlockStatus.DONE          // ← 缺省 / 'running' / '已闭合' / 任意词表外 token 都到这里
```

- 词表外 token 不 fail-closed，而是**fail-open 到成功**。
- 现有测试直接使用 `status: '已闭合'` 和**无 status** 的 finish 并断言 DONE：`R18J2OrphanFinishBuffer.test.ts:145,184`、`SubagentBlockPersistIdempotency.test.ts:191,197,205`。
- 孤儿 finish 缓冲（`subagentCallbacks.ts:475-505`、`:918-927`）让「finish 先于 start」也能在建块同 tick 直接落 DONE，进一步扩大窗口。

### 1.5 次链 B：主进程 task 核态对账的 idle→succeeded fallback

```ts
// EurekaAgentService.ts:4140-4152
const busyIds = await getKernelBusySessionIdsSingleFlight()
if (busyIds.includes(kernelSessionId)) return { ok: true, status: 'running' }
const parentGuard = await settleFromParentTaskPart(childSessionId, kernelSessionId)
if (parentGuard) return parentGuard
return { ok: true, status: 'succeeded', ... }   // ← 「不在 busy」= 成功
```

- 父侧守卫在多种形态直接 `null`：无 mapping `:4043`、无 parent 锚且超 grace `:4057`、无父核 mapping `:4059`、无 task part 且超 grace `:4070`、未知 part 状态且超 grace `:4081`。
- `:4049-4050` 的 birth grace 依赖 `created_at`；字段缺失/不可解析即 `withinGrace=false`，直接落到 `null → succeeded`。
- 该函数是 `getGovernanceChildStatus` 的 task 分流（`:3604-3605`），而渲染侧新行反查正走此口：`useRunningDelegatedSessions.ts:74-87`。

### 1.6 次链 C：restored 已有块时，权威状态被丢弃

```ts
// subagentCallbacks.ts:731-740
if (event.restored === true && ...) {
  if (hasRestoredBlockInTopic(event.childSessionId)) {
    logger.debug('subagent-start(restored) duplicate in topic, skip create', ...)
    return                    // ← 直接返回：不 ingest event.status，也不 reconcile
  }
}
```

- 主进程 restored 帧可能携带权威状态戳（`EurekaAgentService.ts:6328`，`resolveRestoreFrameStatus` `:6250-6274`）。
- 只要同 topic 已存在同 child 的块，`handleSubagentStart` 在 `:731-740` 早退，**status 戳被丢弃**；持久化的旧 `done` 保持，registry 保持 succeeded。刷新/重开视图时，正在运行的 child 会继续显示已完成。
- 同一早退也阻断 `reconcileRestoredTerminal`（`:894-902` 在其后）。

### 1.7 潜伏链：`stateFromTopicLoading(false)`

- 定义：`subagentState.ts:224` `loading ? 'running' : 'succeeded'`。
- 写面：`:623-625` `ingestTopicLoading(topicId, loading)`。
- 生产调用点：**无**。全仓 `src` 只有 `isTopicRunning` 的读面（`AgentSessionMessages.tsx:778`、`AgentSessionInputbar.tsx:384`），而 `isTopicRunning` 只取 `.isRunning`（`:354`），所以当前 `false → succeeded` 不会外泄为终态。
- 但它是公开写面且被测试固定（`subagentState.test.ts:165`、`:379`）。任何一次接线（或未来「统一 topic loading 到 registry」的重构）都会立刻产生「初始 loading=false ⇒ 刚创建即成功」。同类还有 `mapKernelEvent({type:'session.idle'}) → succeeded`（`:299-301`），没有「先跑过」的 latch。

### 1.8 视觉放大：requested/spawning 与 completed 同形

- 立方体样式只对 `running/terminated/blocked/unknown` 作了覆盖（`ClusterTreeIso.tsx:657-697`）。
- `requested`、`spawning`、`settling`、`succeeded` 共用默认实心填充（`:647-655`）。
- 统计只列 `running/completed/terminated/total`（`:50`、`:346-362`），不显示 requested/unknown。
- 标签当前始终渲染（`:247-289`），与人类要求 12（非全屏默认隐藏、hover 浮出）不符；若按该要求隐藏标签，实心立方体将**只剩「已完成」一种可读含义**——这正是人类感知「刚启动就已完成」的视觉通路。

---

## 2. 最小事件序列（真实缺陷）

> 下列为**静态推导的最小序列**；JSON 版见同目录 `state_projection_trace.json`（标注 `derived_from_source`，未执行）。

| 时刻 | 事件/动作 | 生产点 | 状态观测 |
|---|---|---|---|
| t0 | 父 task 工具拉起 child 核会话 | 核 | child 不存在 |
| t1 | `session.created`（title 带 `(@… subagent)` 签名） | `u0_task_subagent_synthesizer.py:222-251` | 桥 `_started[child]`；桥状态机 **running**（伪造 busy `:241`）；`_seen_busy` **空** |
| t2 | 渲染收 `subagent-start` | `subagentCallbacks.ts:707-928` | 块 **WRITING**；registry **running** |
| t3 | `session.status {status:'idle'}`（出生 idle / 状态重放） | 核 | 桥状态机先 `settling`（`:257`） |
| t4 | 首帧 idle 分支 | `u0_task_subagent_synthesizer.py:263-294` | `settle_session('succeeded')` ⇒ finish **completed** |
| t5 | 渲染收 `subagent-finish status=completed` | `subagentCallbacks.ts:417-450` | 块 **DONE**；registry **succeeded** |
| t6 | 树重算 | `ClusterTreeTrigger.tsx:219-236` | node `succeeded` → bucket **completed** → 文案 **已完成** |
| t7 | 真实回合开始，核发 `busy` | 核 | `mapKernelEvent → running`，但 `driveTo` 终态分支静默 `return cur`（TS `:536-548` / Py `:385-395`） ⇒ **仍 succeeded** |
| t8 | 委派区反查 | `useRunningDelegatedSessions.ts:66-69` | 真终态跳过反查 ⇒ **不再自愈** |

**乱序变体（同样成立）**：t5 的 finish 先于 t2 的 start 到达渲染层 → 进入孤儿缓冲（`subagentCallbacks.ts:939-945`），t2 建块后同 tick 归位 `settleFinishOnBlock`（`:475-505`、`:918-927`） ⇒ 仍直接 DONE。进程间先后顺序**不构成保护**。

---

## 3. 现有测试为什么没抓住

### 3.1 通道 A（过饱和机械化测试）

| 测试 | 断言了什么 | 漏了什么状态序列 |
|---|---|---|
| `subagentStateWiring.test.ts:116-129` | 产品路由 `subagent-start` → registry `isRunning=true` | 只测 start→running；**没有 start→出生 idle** |
| `subagentStateWiring.test.ts:181-229` | 三面一致性用 `busy` 驱动 | 没有「首次 idle 先于 busy」；没有 finish→busy 的非法回退 |
| `subagentState.test.ts:196-202` | `session.idle → succeeded` 无条件成立 | 没有「从未运行过的会话」前置；把 absence 当成功 |
| `subagentState.test.ts:163-166,369-380` | topic loading `false = succeeded`，且等价于 `done` | 正是缺陷的语义；无「初始 false」区分 |
| `clusterTree.test.ts:58-69,141-186` | 9 态→6 桶纯映射、requested→requested、succeeded→completed | 输入是**手工状态存根**，不是 producer 序列；无法发现上游把 requested 写成了 succeeded |
| `ClusterTreePanel.f27b1.test.tsx:39-58` | 组件渲染/导航/统计 | fixture 无 requested/spawning 节点（w1a 直接 `succeeded`），且没有「刚创建」节点 |
| `R18J2OrphanFinishBuffer.test.ts:141-193` | finish 先到（`status:'已闭合'`）→ 建块后 DONE | 把 fail-open 默认和乱序收口都固化为正确行为 |
| `SubagentBlockPersistIdempotency.test.ts:180-211` | 无 status 的 finish → DONE | 同上 |
| `SubagentCallbacks.f20b4framestamp.test.ts:162-163` | restored `status:'succeeded'` → DONE | 把「历史戳」和「本回合完成」混为一谈，无 origin 区分 |
| `Fva2B3UnknownRunningEdge.test.ts:27-56` | 故意断言 `unknown→running` 合法（当前应红） | 它仍在 `vitest.config.ts:305` 的 include 列表里；若全量宣称全绿，只能说明该文件被运行期过滤——**永久红基线不是回归闸门**，还正常化了红 |

### 3.2 通道 B（MDLT）

`test_reports/f27/live_iso/REPORT.md:18-23` 的机测结论是**稳态快照**：

- 「1 running / 1 completed」「节点数 = 3」「bucket 与 VM 一致」——都是在任务已进入稳态后采样。
- 探针自身也不做状态序列断言：`iso_review/cdp_probe.py:23` 只统计节点数/trigger 数；`iso_review/cdp_dom.py:26-35` 只 dump `data-cluster-*` 的当前值。
- 没有在 **spawn 窗口（t1~t3）** 采样，也没有断言「completed 之前必须出现过 running / 核侧 busy」。
- 因此「出生 idle → 假完成」在 MDLT 中要么发生在采样间隙，要么被后续真实完成掩盖；探针无法区分「先完成后运行」与「正常运行后完成」。

### 3.3 三个最危险盲区

1. **合成器把缺陷写成期望**：`test_u0_task_subagent_synthesizer.py:282-289`
   ```
   consume(created) → consume(idle) ⇒ finish status='completed'，桥状态 succeeded
   ```
   这条测试的 docstring 是「A HARD-1 liveness」，它把「出生 idle」当成「真实短任务」来保证活性；但两者在现有证据面上不可区分，正是缺陷来源。
2. **状态机把 absence 写成契约**：`subagentState.test.ts:165` / `:201` / `:379`
    `loading=false → succeeded`、`session.idle → succeeded`、`topic 非 loading ≡ block done`。修复「absence 不得推导成功」时，这些断言会先红——它们保护的是错误行为。
3. **两通道都只测稳态、不测序列**：`clusterTree.test.ts` 是纯函数存根；`ClusterTreePanel.f27b1.test.tsx` 的 fixture 没有 requested/spawning；MDLT 只在任务完成后采样。**没有一条测试把「桥帧 → 块 → registry → VM → DOM」串成时间序列并断言「completed 之前必须出现 running/busy 证据」。**

---

## 4. 现有测试中「保护错误行为」的断言清单

| # | 文件:行 | 断言 | 为什么是保护错误 |
|---|---|---|---|
| 1 | `subagentState.test.ts:165` | `stateFromTopicLoading(false) === 'succeeded'` | 把「没有 loading」等同于「成功」；初始态/未开始也是 false |
| 2 | `subagentState.test.ts:379` | `deriveProjections(stateFromTopicLoading(false))` 等于 `stateFromBlockStatus('done')` | 把 absence 与显式 done 画等号，堵死 fail-closed 修复 |
| 3 | `subagentState.test.ts:201` | `mapKernelEvent({type:'session.idle'}) === {to:'succeeded'}` | 没有「本会话是否运行过」的前置；出生 idle 同样命中 |
| 4 | `test_u0_task_subagent_synthesizer.py:282-289` | 出生后首帧 idle ⇒ finish `completed` + 桥状态 `succeeded` | 直接固化 P0 主链 |
| 5 | `R18J2OrphanFinishBuffer.test.ts:145,184` | finish `status:'已闭合'`（词表外）→ DONE | 词表外 token 应 fail-closed，不应默认成功 |
| 6 | `SubagentBlockPersistIdempotency.test.ts:191,197,205` | 无 `status` 的 finish → DONE 且 update 字段为 `status: DONE` | 缺省即成功，证据门失效 |
| 7 | `SubagentCallbacks.f20b4framestamp.test.ts:162-163` | restored `status:'succeeded'` → 直接 DONE | 历史完成与本回合完成未区分；刷新后旧完成可覆盖现场 |
| 8 | `vitest.config.ts:305` + `Fva2B3UnknownRunningEdge.test.ts:27-56` | 永久红基线被纳入 include | 终态/unknown 边没有真正的绿色回归闸门，红被正常化 |

---

## 5. RED-first 测试设计（T1~T8）

> 统一字段：**落点 / 前置 / 步骤 / 主断言（GREEN 目标）/ 观测点 / 红侧预期（当前代码）/ 红先证两跑 / 器械自检**。
> 红先证「两跑制」：RED = 故意断言反事实（期望 `AssertionError` 以证明判据有区分力）；GREEN = 正向断言。
> 所有新用例必须先在**当前代码**上得到红（或证明其反事实会抛错），再进入修复。

### T1 桥侧：出生即 idle 不得收口为 completed（P0 主链）

- **落点**：`modules/模块0_核适配层/test_u0_task_subagent_synthesizer_f27.py`（新增，Python 单测）。
- **前置**：`TaskSubagentSynthesizer(enabled=True)`；`_created(child, parent, TASK_TITLE, 'eureka')`。
- **步骤**：
  1. `out1 = consume(created)`
  2. 断言 `_started[child]` 存在、`_state.project_session(child)['state'] == 'running'`（器械自检：出生动作确实发生）
  3. `out2 = consume(_status(child,'idle'))`
- **主断言**：
  - `out2` 不含 `type='subagent-finish' && status in {'completed','failed'}`；
  - `_state.project_session(child)['state'] not in {'succeeded','failed','cancelled'}`（允许 `unknown` 或 `running`）。
- **观测点**：`out2` 列表、`_started` 键集合、`_state.project_session(child)`。
- **红侧预期（当前）**：`out2 == [{'type':'subagent-finish','status':'completed',...}]`，桥状态 `succeeded` ⇒ 主断言失败。
- **红先证两跑**：
  - RED：`expect(out2[0]['status']).toBe('completed')` —— 当前通过（证明缺陷存在且判据能观测到）；
  - GREEN：`expect(out2.some(e => e.get('status') === 'completed')).toBe(false)` —— 当前失败。
- **器械自检**：`out1` 长度 = 1 且类型 = `subagent-start`；`_started` 含 child；`_seen_busy` 不含 child（证明走的是首帧 idle 分支，而不是别的路径）。
- **反事实对照**：临时移除 `:241` 的 `feed_kernel_event(busy)`（仅测试内替换，不碰生产）后，当前会落 `unknown`——用来证明「伪造 busy + 首帧 idle」是充分条件。

### T2 状态机：先 completed 后 running 不得静默回退/静默忽略

- **落点**：`src/renderer/src/services/subagent/__tests__/F27TerminalRunningEdge.test.ts`（新增）。
- **前置**：真 `SubagentStateRegistry`。
- **步骤**：`ingestKernelEvent(child,{type:'session.status',status:'busy'})` → `ingestBlockStatus(child,'done')` → `ingestKernelEvent(child,{type:'session.status',status:'busy'})`。
- **主断言**：第二次 busy 后，必须满足其一：
  - 抛出 `SubagentStateError`（fail-loud）；或
  - 仅在携带 `action_receipt/cancel_reason` 或显式 `reopen` 原语时回到 `running`，并在 `lastEvidence/audit` 留痕；
  - **不得**静默保持 `succeeded` 且无任何信号。
- **观测点**：`reg.get(child).state`、`reg.project(child).isRunning`、`lastEvidence`/`audit`、异常类型。
- **红侧预期（当前）**：`driveTo` 的终态分支 `return cur`（`subagentState.ts:536-548`）⇒ 状态仍 `succeeded`、无异常、无留痕 ⇒ 主断言失败。
- **红先证两跑**：RED `expect(reg.get(child).state).toBe('succeeded')` 当前通过；GREEN `expect(state).toBe('running')`（或 `expect(()=>...).toThrow()`）当前失败。
- **器械自检**：第一步后 `state==='running'`；第二步后 `state==='succeeded'`（证明观测动作确实发生，而非空跑）。

### T3 finish 状态缺省/词表外不得默认 DONE

- **落点**：`src/renderer/src/services/messageStreaming/callbacks/__tests__/F27FinishStatusDefault.test.ts`（新增）。
- **前置**：真 `createSubagentCallbacks` + 捕获式 BlockManager；先 `subagent-start` 建块（WRITING）。
- **步骤**：对同一块分别发 finish：`undefined`、`'running'`、`'已闭合'`、`'completed'`、`'failed'`。
- **主断言**：
  - `undefined/'running'/'已闭合'` ⇒ 块状态为 `UNKNOWN`（或拒绝），**不得 DONE**；registry 不得 `succeeded`；
  - `'completed'` 仅在「先前有 busy/running 证据」时允许 DONE；
  - `'failed'` ⇒ FAILED。
- **观测点**：`smartBlockUpdate` 调用、`entities[blockId].status`、`registry.project(child).state`。
- **红侧预期（当前）**：`undefined/'running'/'已闭合'` 全部落 DONE（`subagentCallbacks.ts:417-426`）⇒ 失败。
- **红先证两跑**：RED `expect(block.status).toBe(DONE)` 对 `'已闭合'` 当前通过；GREEN `expect(block.status).not.toBe(DONE)` 当前失败。
- **器械自检**：start 后 `handleBlockTransition` 调用 1 次、块存在；finish 后 `smartBlockUpdate` 调用 ≥1 次（证明 finish 路由确实发生）。

### T4 冷启动 restored 的权威状态不得被「已有块」早退吞掉

- **落点**：`src/renderer/src/services/messageStreaming/callbacks/__tests__/F27RestoredAuthority.test.ts`（新增）。
- **前置**：store 中已有同 child 的历史块（status `done`，模拟上次误完成）；registry 为 `succeeded`。
- **步骤**：投递 `subagent-start {restored:true, status:'running', childSessionId:child, ...}`。
- **主断言**：`handleSubagentStart` 即使不新建块，也必须消费 `status:'running'` 并驱动 registry 到 `running`（或返回 `unknown` 并显式拒绝历史块），**不得保持 succeeded**。
- **观测点**：registry 投影、块是否被更新（`smartBlockUpdate` / `entities`）、`hasRestoredBlockInTopic` 分支的日志。
- **红侧预期（当前）**：`subagentCallbacks.ts:731-740` 早退 ⇒ registry 仍 `succeeded` ⇒ 失败。
- **红先证两跑**：RED `expect(state).toBe('succeeded')` 当前通过；GREEN `expect(state).not.toBe('succeeded')` 当前失败。
- **器械自检**：构造后确认 topic 内确实存在同 child 块（`querySelector`/store 命中数 > 0），否则测试会走建块路径而非早退路径。

### T5 父线程时序：finish 先于 start、且无证据，不得产生「已完成」

- **落点**：`src/renderer/src/services/messageStreaming/callbacks/__tests__/F27FinishBeforeStart.test.ts`（新增，扩展 R18J2 场景）。
- **前置**：空 store。
- **步骤**：
  1. 投递 `subagent-finish {ref, status:'completed'}`（无 child id，模拟桥非 submission 路径）；
  2. 投递 `subagent-start {ref, childSessionId:child,...}`；
  3. 子用例：`subagent-finish {status:'failed', correction:true}` 但**无 `cause`**。
- **主断言**：
  - 建块后块状态不得 DONE（应为 UNKNOWN，等待证据）；
  - 父侧结构化反馈（SUBAGENT 块）不得在无 terminal 证据时显示成功；
  - 无 `cause` 的 correction 不得被当作 `cancel_reason` 证据（当前 `subagentCallbacks.ts:437-448` 用 `source: event.cause?.source || 'bridge_task_part'` 伪造来源）。
- **观测点**：块 status、registry state、`lastEvidence`/audit、`persistDelegationBlockFields` 写入。
- **红侧预期（当前）**：R18J2 路径建块同 tick DONE（`:475-505`、`:918-927`）；无 cause 的 correction 也会写 `cancel_reason` 证据 ⇒ 失败。
- **红先证两跑**：RED `expect(block.status).toBe(DONE)` 当前通过；GREEN `expect(block.status).toBe(UNKNOWN)` 当前失败。
- **器械自检**：finish 先到时块数 = 0；start 后块数 = 1；`logHas('orphan finish consumed')`（证明归位路径确实执行）。

### T6 重连/刷新：陈旧 done 不得把 running 洗成 completed

- **落点**：`src/renderer/src/hooks/agents/__tests__/F27StaleDoneNoWash.test.tsx`（新增，renderHook）。
- **前置**：真 registry；`ingestKernelEvent(child, busy)` ⇒ running（asOf=now）。
- **步骤**：`ingestBlockStatus(child,'done', staleAsOf)`，`staleAsOf = now - 10min`（模拟重连回灌的历史 done 块）。
- **主断言**：状态保持 `running`（或显式 `unknown`），**不得**因更旧证据升级为 `succeeded`；若允许升级，必须要求 `asOf >= 当前记录 asOf` 或显式终态证据。
- **观测点**：`reg.get(child).state`、`asOf`、`useRunningChildSessions`/`useRunningDelegatedSessions` 投影。
- **红侧预期（当前）**：`driveTo` 不比较 asOf，`running→succeeded` 合法 ⇒ 变 `succeeded` ⇒ 失败。
- **红先证两跑**：RED `expect(state).toBe('succeeded')` 当前通过；GREEN `expect(state).toBe('running')` 当前失败。
- **器械自检**：两次 ingest 的 asOf 都被记录（spy 或记录读出），证明「更旧」条件成立；`project(child).isRunning` 在第二步前为 true。

### T7 无证据不得成功：topic loading=false / kernel idle 的契约级闸门

- **落点**：`src/renderer/src/services/subagent/__tests__/F27NoSuccessWithoutEvidence.test.ts`（新增）。
- **前置**：空 registry（默认 `requested`）。
- **步骤/断言**：
  1. `stateFromTopicLoading(false)` 不得为 `'succeeded'`（期望 `'unknown'` 或 `'requested'`）；
  2. `isTopicRunning(false) === false` 保持（读面语义不变）；
  3. `reg.ingestKernelEvent(child,{type:'session.idle'})` 后，`project(child).state` 不得为 `succeeded`（期望 `unknown`/`requested`，或 fail-loud）。
- **观测点**：纯函数返回值、registry 投影、`mapKernelEvent` 返回。
- **红侧预期（当前）**：`stateFromTopicLoading(false)='succeeded'`（`:224`）；`mapKernelEvent` 返回 `{to:'succeeded'}`（`:299-301`）且 `driveTo` 走到 succeeded ⇒ 失败。
- **红先证两跑**：RED `expect(stateFromTopicLoading(false)).toBe('succeeded')` 当前通过；GREEN `expect(...).not.toBe('succeeded')` 当前失败。
- **器械自检**：`mapKernelEvent(...)` 非 null（观测动作发生）；registry 初始 `requested`（证明不是空记录误判）。

### T8 UI fail-closed：requested/spawning 不得与 completed 同形

- **落点**：`src/renderer/src/pages/agents/components/__tests__/ClusterTreeBirthF27.test.tsx`（新增，renderer-browser）。
- **前置**：VM = root running + `requested` child + `spawning` child + `succeeded` child。
- **步骤/断言**：
  1. `[data-cluster-node="<requested>"]` 的 `data-cluster-bucket` 必须为 `requested`，文案为「已请求」；
  2. `[data-cluster-node="<spawning>"]` 的 bucket 必须为 `running`（isRunning 集）或单独的 `spawning` 呈现，文案「启动中」；
  3. `[data-cluster-bucket="completed"]` 的数量 = 1（仅 succeeded 子）；
  4. 立方体必须暴露 `data-iso-bucket`，且 requested/spawning 的 `fill` **不等于** succeeded 的 `fill`（或明确使用空心/虚线）。
- **观测点**：`data-cluster-bucket`、`data-iso-state`、`data-iso-bucket`、`getComputedStyle(polygon).fill`、标签文本。
- **红侧预期（当前）**：第 1/2/3 条通过（VM 映射正确）；第 4 条失败——`ClusterTreeIso.tsx:641-698` 没有 requested/spawning 样式，且没有 `data-iso-bucket` ⇒ 立方体与 completed 同为实心。
- **红先证两跑**：RED `expect(requestedFill).toBe(succeededFill)` 当前通过（证明同形）；GREEN `expect(requestedFill).not.toBe(succeededFill)` 当前失败。
- **器械自检**：`document.querySelectorAll('[data-cluster-node]').length === 4`；四个节点的 `data-cluster-state` 逐一命中；`getComputedStyle` 返回非空 `fill`（Chromium 真实渲染，禁 jsdom）。

### T9（可选，MDLT 回归）spawn 窗口状态序列采样

- **落点**：`test_reports/f27/redesign/audit/probe_state_sequence.py`（只读探针，不写生产）。
- **步骤**：提示词注入（受控 textarea setter + input + Enter）拉起 ≥2 个 task 子代理；以 50ms 间隔轮询 ≥60s，记录每个 `data-cluster-node` 的 `(t, id, state, bucket)`。
- **主断言**：对每个 child，**首次出现 `completed` 之前必须至少出现过一次 `running`（或核侧 `session.status busy`）**；若先 completed 后 running ⇒ 红。
- **观测点**：渲染层 DOM 时间序列 + 核侧 `session.status` 事件（桥/核日志）。
- **红侧预期**：当前可在「出生 idle」窗口直接观测 `requested/running → completed` 而无 busy ⇒ 红。
- **器械自检**：注入消息 id 可在核侧检索（`session`/`part`）；`timeOrigin` 变化（若 reload 场景）；`data-cluster-node` 命中数 > 0；端口 owner 与本实例 offset 一致。
- **约束**：单轮 ≤5min、单文件执行、探针带 deadline 与资源断言（AGENTS §4.16）。

---

## 6. 建议修复方向（不实施）

### 6.1 状态来源优先级（唯一权威阶梯）

建议把「状态来源」显式分级，低优先级**永不能覆盖**高优先级；缺席**永不升级**为成功：

| 级别 | 证据 | 允许结论 |
|---|---|---|
| L0 | 主进程动作收据（`action_receipt`、`cancel_reason`，含 id/source） | terminal（可纠正终态） |
| L1 | 父 task part `state.status`（仅本回合、带 child kernel id） | completed/error/running |
| L2 | finish 帧 **显式** terminal token（`completed/failed/cancelled`） | 终态 |
| L3 | 块状态（`writing/done/failed/unknown`） | 投影 |
| L4 | 核 busy / mirror | running |
| L5 | 默认 | `requested`（新）或 `unknown`（未知） |

- 任何 L4/L5 的「不 busy / 不 loading / 无记录」都**不能**产生 terminal。
- terminal 必须绑定可审计证据 id（复用 `TransitionEvidence`，`subagentState.ts:34-42`）；无证据的 terminal→running 不得静默 `return cur`，应 fail-loud 或走显式 `reopen` 并留 `audit`。

### 6.2 默认值修正（fail-closed）

| 入口 | 现 | 建议 |
|---|---|---|
| `stateFromTopicLoading(false)` `:224` | `succeeded` | `unknown`（或 `requested`；由调用方区分「未开始」与「已结束」） |
| `mapKernelEvent('session.idle')` `:299-301` | 直接 `succeeded` | 仅当该 child 有「运行过」latch 时 `settling→succeeded`；否则 `unknown` |
| `settleFinishOnBlock` 缺省/词表外 `:426` | `DONE` | `UNKNOWN` + 诊断（不冒充成功） |
| `ingestBlockStatus(undefined)` `:618-620` | 不驱动（已跳过） | 保持；补显式 unknown 语义测试 |
| `settleTaskChildFromKernelTruth` idle fallback `:4152` | `succeeded` | `unknown`（无 busy 且无父 part 证据 = 不可判定） |
| `resolveRestoreFrameStatus` 父 part completed `:6267` | `succeeded` | 先校验当前核 busy/mirror 新鲜度；不新鲜则省略 status（unknown） |

### 6.3 事件时序 / 去重

1. **出生 latch**：`_consume_birth` 后 `seen_start=true`，`seen_busy=false`；首个 `idle` 在 `seen_busy=false` 时**不 finish**，只记录 `spawn_idle`。真实短任务由父 task part `completed` 或后续显式 `busy→idle` 收口。
2. **finish 证据门**：无 `status`、词表外 token、无 prior busy/terminal 证据的 finish → `unknown`，不得 DONE；correction 必须携带真实 `cause`（禁止 `|| 'bridge_task_part'` 伪造 source）。
3. **asOf 单调**：`ingestBlockStatus`/`ingestMadokaStatus` 必须拒绝比当前记录更旧的 asOf（或至少不得用旧 `done` 覆盖新 `running`）。
4. **restored 早退修正**：`hasRestoredBlockInTopic` 命中时不得整帧丢弃——至少消费 `status` 戳（`running` 覆盖旧 done）并留日志；或返回「已存在 + 权威状态」给 reconcile。
5. **每 child 事件序号**：考虑 `(source, at, seq)` 三元组；同源乱序按序号丢弃，跨源冲突按 §6.1 优先级裁决并留痕。

### 6.4 UI fail-closed

1. **completed 只由 `succeeded` 渲染**；requested/spawning/settling/unknown 使用与 completed 明确不同的形态（空心/虚线/低饱和），`data-iso-bucket` 机判锚。
2. 状态文案永不被视觉覆盖：即使标签默认隐藏，hover/全屏必须能读出正确状态；**不得**用「实心 = 完成」作为唯一图例。
3. 统计行必须包含 `requested/unknown`（至少在全屏/详情），否则「刚创建」在头部无计数，只剩一个看起来像完成的立方体。
4. 图例与实际样式一一对应；`running` 空心、`completed` 实心、`terminated` 红、`blocked` 黄、`unknown` 低透明——requested/spawning 需要独立视觉（例如半透明轮廓 + 呼吸）。

### 6.5 契约/性质测试（防回归）

- 性质 1：**任何非 terminal 信号序列都不能把状态推到 terminal**（idle/loading=false/finish 缺省/旧 done 回灌）。
- 性质 2：**任何 terminal 状态都必须能追溯到一个证据 id**（`lastEvidence` 或 finish 帧 id / action receipt）。
- 性质 3：**同一 child 的状态时间线必须单调**（asOf 不得回退；终态不得被更旧证据反转）。
- 性质 4：**producer→VM→DOM 全链**：完成的节点必须至少有一次 running/busy 观测（T9）。
- 对这些性质做 mutation：删除 `_seen_busy` 守卫、把 finish 默认改为 DONE、把 restored 早退加回——任一 mutation 必须使测试红。

### 6.6 建议的最小回归集合

1. Python：T1 + 现有 `test_u0_task_subagent_synthesizer.py` 的 birth-idle 用例改写（把 `completed` 期望改为「不完成」）。
2. TS：T2/T3/T5/T6/T7（registry + callbacks + hook）。
3. Browser：T8。
4. MDLT：T9（spawn 窗口 50ms 序列 + 核 busy 对照）。
5. 全链路：一条「真实 task 子代理 sleep 3s」的 e2e，断言 DOM 时间线：`requested/spawning/running → completed`，且 `completed` 之前存在 `running` 采样。

---

## 7. 附件与复算

- 同目录 `state_projection_trace.json`：最小事件序列 + 证据索引（标注静态推导，未执行）。
- 复算入口（只读）：
  - `u0_task_subagent_synthesizer.py:222-294`（birth / first-idle / finish）
  - `subagentCallbacks.ts:409-467`（finish 映射）、`:731-740`（restored 早退）、`:475-505`（孤儿归位）
  - `subagentState.ts:196-224`（映射器）、`:536-548`（终态分支）、`:618-625`（ingest）
  - `EurekaAgentService.ts:4037-4163`（task 核态对账）、`:6250-6274`（restore 戳）
  - `useRunningDelegatedSessions.ts:55-90`（DB-only 行反查）、`useSubagentRunning.ts:23-39`（无依赖写面）
  - `clusterTree.ts:120-130,219-244`、`ClusterTreeTrigger.tsx:219-236`、`ClusterTreeNode.tsx:41-51`、`ClusterTreeIso.tsx:34-41,346-362,641-698`
- 本文未改动任何生产文件；审计目录外无写入。
