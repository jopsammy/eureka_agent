# R15.5d D1 · F2 终态扇出分析（只读）

> 角色：叶（只读分析）。未改任何产品代码、未启停进程、未跑测试。
> 证据等级口径：`已读码` = 直接读到 file:line；`已读码+依赖源` = 含 node_modules 中 react-dom 源码行号；`待实测` = 静态不可判定。
> 承重前提（上游已证实，不重论证）：`LT_dur=(commit−LT_start)+D_DOM`；`t_ui` = 长任务结束 20/20；首 commit 已带终态属性。

---

## §0 结论摘要

1. 一个 `subagent-terminal` 帧到「DOM 可观测」之间，**至少 3 段彼此分离的同步收敛 + 1 条晚到的第二发事件**：段①（帧同步段：facts 事件 + 两个 hook 各自 `rememberTerminalFact`/`setFacts`/全表扫描）、段②（`await import()` 之后的块 dispatch + registry settle + clear intent）、段③（IPC 返回后的第二发 `eureka:cluster-terminal` + 父块收敛 + `session-terminal`）。
2. `useClusterTerminalFacts` 在 `ClusterTreeTrigger.tsx` 被实例化**两次**（`:845` Entry、`:1174` PanelHost），二者是**同一 React root 的父子**（`:1081-1094` 父渲染子），不是两个 root；`shared store` 默认 OFF（`f02OptimizationSwitches.ts:21-23`），故生产路径是**两个独立 `useState` + 两个 window 监听 + 两次全表扫描 + 两次 localStorage 写**。
3. `f02Mark('commit')` **只存在于 PanelHost**（`ClusterTreeTrigger.tsx:1604-1617`），且 `deps=[vm, rootSessionId]`：面板关闭时该 mark 完全不发；nplus=ON 且 vm 引用被复用时即便发生 commit 也不发。**故现有 commit 计数 ≠ React commit 总数**（且 `f02Mark` 每 stage 只记首点）。要计提交数须用 `f02Seq('commit')`（需 `EUREKA_F02R9B_SEQ=on`，上限 32 条）或另加无依赖 layout 计数器。
4. React 19.2 **自动批处理在同一同步段内生效**（`useState` 更新合批），但**不跨 `await` 边界**，也**不把 `useSyncExternalStore` 的 SyncLane 与 `useState` 的 DefaultLane 合并**：redux/外部 store 的更新由 `forceStoreRerender` 强制 **lane 2**（`react-dom-client.development.js:8260-8263`），在微任务中先提交，`useState` 批处理落在 Scheduler 任务后提交 ⇒ **帧路径天然至少 2 个 React commit**（块状态 commit 在前、facts commit 在后），这正是 F2 的 `D_DOM` 载体。
5. F2 最小补丁可做到：**一次 facts 事件处理 / 一次 notify / 一次持久化写 / facts 相关 hook 只一次 commit**；但**不能**在不引入 `flushSync`（P1-b，实测负收益）或把块状态搬进 facts 投影的前提下，把「redux 块 commit」与「facts commit」合并成同一个 commit —— 这须显式写成有界结论（§3/§7）。
6. **不需要改 `ClusterTreeTrigger.tsx`**：补丁全部落在 `subagentTerminal.ts` / `useClusterTerminalFacts.ts` / `terminalFacts.ts` / 新增一个 fan-out 调度模块，hook 签名与两个调用点不变，nplus/布局/commit 探针均不受影响。

---

## §1 扇出枚举表（一个 `subagent-terminal` 帧 → DOM 可观测）

### 0) 帧入口

| # | 通知源 / 动作 | file:line | tick / microtask | 触发的 React 更新 | 证据等级 |
|---|---|---|---|---|---|
| E1 | `handleTerminalRaw`（chunk 通道） | `AgentSessionMessages.tsx:594-599` → `:388-408` | IPC 回调（非 React 事件）⇒ 本 microtask 内合批 | —（构造 deps） | 已读码 |
| E2 | `handleTerminalRaw`（专用通道） | `AgentSessionMessages.tsx:670-676` | 同上 | — | 已读码 |
| E3 | `f02Mark('stream'/'route_chunk'/'route_dedicated')` | `:390` / `:597` / `:674` | 同步 | — | 已读码 |
| E4 | `isTerminalFlushSyncEnabled()` 决定 deps 是否带 `flushSync` | `:392-404`；门 `terminalFlushSync.ts:13-24` | 同步（每帧求值） | 默认 **OFF** ⇒ 普通 dispatch；ON ⇒ 每块一次 `flushSync`（另行 A/B，F2 不改） | 已读码 |
| E5 | `void handleSubagentTerminal(raw, deps)`（不 await、catch 落 warn） | `:405-407` | 同步进入 | — | 已读码 |

### A) 段①：帧同步段（`handleSubagentTerminal` 内，无 await 之前）

| # | 通知源 | file:line | tick / microtask | 触发的 React 更新 | 证据等级 |
|---|---|---|---|---|---|
| A1 | 载荷校验（fail-closed，零写入） | `subagentTerminal.ts:265-272` / `isSubagentTerminalRawValue:150-162` | 同步 | — | 已读码 |
| A2 | `f02Mark('handle')` + `f02SetTerm` | `:275-276` | 同步 | —（探针） | 已读码 |
| A3 | `bridgeTerminalFrameFact` 校验 + `window.dispatchEvent('eureka:cluster-terminal')` | `:278`；`:96-120`（dispatch `:106-116`） | **同步派发**（同 tick 内所有 listener 顺序执行） | 见 A4/A5 | 已读码 |
| A4 | hook#1（Entry）`onTerminal`：`f02Mark('evt')`/`f02SetTerm` | `useClusterTerminalFacts.ts:544-545` | 同步（A3 派发内） | — | 已读码 |
| A5 | hook#1 `noteRunIdEvidence`（**bridge detail 无 `runId` ⇒ 跳过**） | `:547-549`；bridge detail 字段 `subagentTerminal.ts:108-114` | 同步 | `terminalFacts.notify()` → 各 `subscribeTerminalFacts` 订阅者 `setVersion`（**帧路径实际不触发**） | 已读码 |
| A6 | hook#1 `blockCreatedAtOf` **全 messageBlocks 扫描**（每 child 一次 O(#blocks)） | `:556`；实现 `:321-352` | 同步 | —（纯读；阻塞渲染主线程） | 已读码 |
| A7 | hook#1 `rememberTerminalFact`（写事实，触发 `notify`） | `:577`；`terminalFacts.ts:250-295`（`notify` `:293`） | 同步 | 订阅者 `setVersion`：hook#1 `:400`、hook#2 `:400`、`useRunningDelegatedSessions.ts:82-84`、`useSubagentRunning.ts:95-97` ⇒ DefaultLane | 已读码 |
| A8 | hook#1 `setFacts(updater)`，**updater 内同步写 `localStorage`** | `useClusterTerminalFacts.ts:578-591`（写 `:584`） | 同步派发 setState；updater 在 dispatch 的 eager 计算与 render 期可能各执行一次 | **React 更新 #1**（DefaultLane）；顺带在 render 期做 `JSON.stringify` + `setItem`（渲染期副作用，阻塞 render） | 已读码 |
| A9 | hook#2（PanelHost）`onTerminal`：同上 `f02Mark('evt')`/`f02SetTerm`/`blockCreatedAtOf`（**第二次全表扫描**） | `:544-556` | 同步 | — | 已读码 |
| A10 | hook#2 `rememberTerminalFact` ⇒ 同 run 且 `existingEnded <= endedMs` 时**返回 existing、不 notify** | `:577`；`terminalFacts.ts:287-289` | 同步 | 无（正常路径） | 已读码 |
| A11 | hook#2 `setFacts(updater)` ⇒ **第二次 localStorage 写**（prev 不同，必然不同引用） | `:580-589` | 同步 | **React 更新 #2**（DefaultLane，与 A8 同批 ⇒ 理论上同一 commit） | 已读码 |
| A12 | `f02Mark('bridge')` | `subagentTerminal.ts:279` | 同步 | — | 已读码 |
| A13 | `matched` 扫描（`Object.values(entities).filter`） | `:281-286` | 同步 | —（纯读） | 已读码 |
| A14 | `await import('@renderer/services/delegationAbort')` | `:291-298` | **microtask 边界**（模块已缓存）；**首帧可能是 macrotask**（模块图求值） | — | 已读码 |

> 段① 的净效果：1 次 window 事件 → 2 次全表扫描 → 1 次 `notify`（多订阅者 `setVersion`）→ 2 次 `setFacts` → 2 次 `localStorage.setItem`。这些 DefaultLane 更新在同一同步段内，**合为一个 commit**（React 19 自动批处理，`已读码` + §3）。

### B) 段②：`await import()` 之后

| # | 通知源 | file:line | tick / microtask | 触发的 React 更新 | 证据等级 |
|---|---|---|---|---|---|
| B1 | `isTerminalFrameSerial()` 求值 | `:303`；实现 `:196-208` | 同步（await 后 microtask） | —（默认批量路径） | 已读码 |
| B2 | 逐块 `commitDispatch(deps, updateOneBlock(...))` | `:306-315`；`commitDispatch :242-258` | 同步循环（同一 microtask） | **redux dispatch** → `store.subscribe` → react-redux `useSyncExternalStore` ⇒ **SyncLane（lane 2）**，微任务内先提交（**commit #A**） | 已读码+依赖源：`react-dom-client.development.js:8243-8249`（subscribeToStore）`:8260-8263`（`enqueueConcurrentRenderForLane(fiber, 2)`）、`:18825-18853`（微任务 flush） |
| B3 | `persistFields`（字段级落库，fire-and-forget / 串行路径 await） | `:317-334` | Promise 链（微任务，Dexie IO） | — | 已读码 |
| B4 | `subagentStateRegistry.settleFromEvidence` → `driveTo` → `apply` → listeners | `:337-355`；`subagentState.ts:674-682 / 628-668 / 583-621`（listener 通知 `:613-619`） | 同步（同一 microtask） | `setStateTick`：Entry `:822`、`:986`；PanelHost `:1184`；`useRunningDelegatedSessions.ts:82` ⇒ DefaultLane | 已读码 |
| B5 | `f02Mark('settle')` | `:346` | 同步 | — | 已读码 |
| B6 | `clearSubagentStopIntent`（**仅当该 child 有 intent 时**才 emit） | `:357`；`store/subagentStopIntent.ts:100-104`（`emit` `:34-42`） | 同步 | `getSubagentStopIntentVersion` 的 `useSyncExternalStore` 订阅者 ⇒ **SyncLane** | 已读码 |
| B7 | 批量路径 `await Promise.all(persistTasks)` | `:360-362` | 微任务 | — | 已读码 |
| B8 | `f02Mark('vm')`（PanelHost effect，deps `[rootSessionId, vm]`） | `ClusterTreeTrigger.tsx:1600-1603` | passive effect（commit 后） | —（探针） | 已读码 |
| B9 | `f02Mark('commit')` + `f02Seq('commit')`（PanelHost `useLayoutEffect`，deps `[vm, rootSessionId]`） | `:1604-1617` | **layout effect（commit 阶段内）** | —（探针；**仅 vm 身份变化才触发**） | 已读码 |
| B10 | `f02Mark('paint')`（rAF×2） | `:1609-1612` | 帧回调 | —（探针） | 已读码 |

> 段② 的关键：`updateOneBlock` 是 **redux SyncLane**，会在微任务中抢在段① 的 DefaultLane 之前提交 ⇒ 出现「块终态已上屏、facts 尚未应用」的中间态；facts 的 DefaultLane commit 随后落地 = **第二个 commit**。F2 的 `D_DOM` 就落在这一段。

### C) 放大器：`useRunningChildSessions` 的无依赖写 effect

| # | 通知源 | file:line | tick | 触发的 React 更新 | 证据等级 |
|---|---|---|---|---|---|
| C1 | `subscribeSubagentState` + `subscribeTerminalFacts` → `setVersion` | `useSubagentRunning.ts:95-97` | 同步 notify（A7/B4 内） | DefaultLane（AgentChat / Inputbar 侧） | 已读码 |
| C2 | 无依赖 effect：逐块 `reconcileTerminalBlock` → `store.dispatch(updateOneBlock)` | `useSubagentRunning.ts:100-149`（dispatch 于 `reconcileTerminalBlock` 内） | passive effect（每次 render 后） | **额外 SyncLane dispatch**（幂等，但每次都会走一次 store 通知） | 已读码 |

> 这条链与 F2 正交，但会叠加额外 commit；F2 若不处理，仍会有非 facts 来源的提交（风险 R6）。

### D) 段③：晚到的第二发（IPC 返回 / main 推送）

| # | 通知源 | file:line | tick | 触发的 React 更新 | 证据等级 |
|---|---|---|---|---|---|
| D1 | `applyTerminalRecordToRenderer`：registry `driveTo` | `useClusterTreeActions.ts:344-383`（`:371-379`） | IPC 返回的 microtask（远晚于帧） | DefaultLane（幂等，通常 no-op） | 已读码 |
| D2 | `applyTerminalToParentBlocks` → 逐块 `store.dispatch(updateOneBlock)` | `:384`；实现 `:254-294`（dispatch `:289`） | 同上 | **SyncLane commit** | 已读码 |
| D3 | 第二发 `eureka:cluster-terminal`（**带 `runId`**，故 `noteRunIdEvidence` 在此路径生效） | `:388-392` | 同上 | 两 hook `onTerminal` 再来一次：2× 全表扫描、`rememberTerminalFact` 返回 existing（**不 notify**）、`setFacts` 值等（bail-out，但仍做 `JSON.stringify` 比较与 2 次 `f02Mark`） | 已读码 |
| D4 | `eureka:session-terminal` → `setTopicLoading{loading:false}` + 流收口 | `:393`；`AgentSessionMessages.tsx:343-357` | 同上 | redux SyncLane | 已读码 |
| D5 | 第二发（record 缺失回退路径）`eureka:cluster-terminal` | `:432-451` | 同上 | 同 D3 | 已读码 |

> 段③ 是 `f39 W2 runId 门` 的实际生效点：**帧桥接事件不带 runId**，`noteRunIdEvidence` 要等第二发或 V2 轮询。F2 **不得**顺手给 bridge 加 runId（会改门语义）。

### E) 后台旁路（非本帧驱动，但会在窗口内叠加提交）

| # | 通知源 | file:line | tick | 证据等级 |
|---|---|---|---|---|
| E1 | V2 `/active`+`/state` 5s 轮询 → `setV2Facts`/`setV2GateMeta` | `useClusterTerminalFacts.ts:412-525`（`:506-508`） | 定时器 | 已读码 |
| E2 | 子树活动探测 + 1.5s 有界重探 → `setSubtreeActivities` | `ClusterTreeTrigger.tsx:1308-1381` | Promise/定时器 | 已读码 |
| E3 | 共享 facts store（默认 OFF）：单监听 + 单订阅 + 桶刷新 | `clusterTerminalFactsStore.ts:214-227`（安装）、`:230-299`（事件体）、`:298`（刷新） | 同步事件（无 defer，全同步） | 已读码 |

---

## §2 实例与 commit 计数分析

### 2.1 实例数 = 2，位置与关系

| 实例 | 组件 | file:line | 生命周期 |
|---|---|---|---|
| #1 | `ClusterTreeEntry`（入口按钮，常驻） | `ClusterTreeTrigger.tsx:845` | 常驻挂载（面板开关不卸载） |
| #2 | `ClusterTreePanelHost`（面板宿主） | `ClusterTreeTrigger.tsx:1174` | 仅 `open === true` 时挂载（`:1081-1094`） |

- **同一 React root、同一树、父子关系**：`ClusterTreeEntry` 在 `:1081-1094` 内渲染 `ClusterTreePanelHost`（经 `ClusterPanelErrorBoundary`）。不是两个 independent root，也不是兄弟。
- 推论 1：Entry 的任何 re-render 都会连带 PanelHost re-render（`ClusterTreePanelHost` 未做 `memo`，见 `:1136` 定义）。
- 推论 2：两个 hook 的 `setFacts` 若在同批，React 会**一次渲染遍历同时处理两者**（父更新触发子渲染，子自身 pending update 在同一次 render 内应用）⇒ 一个 commit。
- 推论 3：面板关闭时只有实例 #1 存在 ⇒ 事件只做 1 次扫描 / 1 次 `setFacts` / 1 次 `localStorage` 写。

### 2.2 `f02Mark('commit')` 的计数含义（重要）

- `f02Mark` 是 **stage+id 首点只记一次**（`f02Probe.ts:32-42`，`if (slot[id] == null)`）⇒ 单次运行内无法用它数提交次数。
- commit mark 只在 **PanelHost** 的 `useLayoutEffect`（`ClusterTreeTrigger.tsx:1604-1617`），deps = `[vm, rootSessionId]`：
  1. **面板未打开 ⇒ 零 commit mark / 零 paint mark**（F02 采样必须注明「面板打开」前提）。
  2. **nplus=ON 且 vm 值等价 ⇒ vm 引用被复用**（`:1525-1529` `reuseEqualClusterNodes` / `clusterTreeValueEqual`）⇒ layout effect 不重跑 ⇒ **发生了 commit 但无 mark**。
  3. Entry 自身没有 commit mark ⇒ 入口侧的提交不可见。
- 因此：现有 441→321 的 commit 口径 = 「PanelHost 的 vm 身份变化提交」，**不是**「React 提交总数」，更不是「首 commit/次 commit」区分。
- 要数提交：用 `f02Seq('commit')`（需 `EUREKA_F02R9B_SEQ=on`，`f02Probe.ts:55-67`，上限 32）或新增 `useLayoutEffect(() => counter++)`（无依赖）；二者都属探针，须另行落地（§7）。

### 2.3 提交计数（静态推断，待实测）

| 阶段 | 提交（推断） | 载体 | 备注 |
|---|---|---|---|
| 段① 结束 | 1 个 DefaultLane commit（Entry+PanelHost 合并） | facts / version / stateTick（仅 A7 的订阅者） | 段① 内无 dispatch ⇒ 无 SyncLane 抢跑 |
| 段② 块 dispatch | **1 个 SyncLane commit**（commit #A） | redux messageBlocks | 微任务内先跑（`:18825-18853`） |
| 段② settle/clear | 与段① facts 同批或紧随（DefaultLane；intent 另为 SyncLane） | registry setStateTick / intent version | `clearSubagentStopIntent` 仅在有 intent 时触发 |
| 段② 结束 | **1 个 DefaultLane commit**（facts + stateTick） | 若 facts 在段① 已批，则本批只含 stateTick | 待实测 |
| 段③ | 1 个 SyncLane（父块）+ 1 个 DefaultLane（stateTick，多为 no-op） | `applyTerminalToParentBlocks` 等 | 需实测是否真的触发 commit |
| 放大器 C2 | 若干 SyncLane dispatch（幂等，可能不产生新快照值） | `useRunningChildSessions` | 待实测 |

---

## §3 批处理可行性判定

### 3.1 React 18/19 自动批处理是否生效

| 问题 | 判定 | 依据 |
|---|---|---|
| `useState`（facts / version / stateTick）是否合批 | **是**（同一同步段内） | React 19 自动批处理；更新在 IPC 回调（非 React 事件）中调度，仍按「同一 microtask 内合批」处理。仓库版本：`react ^19.2.0` / `react-dom ^19.2.0` |
| 是否跨 `await import()` 合批 | **否** | `subagentTerminal.ts:291-298` 明确在 `await` 处把函数切成两段；首帧模块未缓存时甚至是 macrotask |
| `useSyncExternalStore`（redux / 外部 store）是否与 `useState` 合批 | **否**（不同 lane） | `forceStoreRerender` 固定用 lane `2`（SyncLane）：`react-dom-client.development.js:8260-8263`；`subscribeToStore` 同处 `:8243-8249`。SyncLane 在**微任务**里先 flush（`:18764-18776`、`:18825-18853`、`:18979-18993`），DefaultLane 走 Scheduler 任务（后） |
| Redux dispatch 是否经 `unstable_batchedUpdates` / `batch` | **否**（RTK `configureStore` 原样 dispatch；react-redux 9 走 `useSyncExternalStore`） | `store/index.ts`（`configureStore`）；`react-redux ^9.1.2` |
| 本路径是否已启用 `flushSync` | **否**（默认 OFF） | `terminalFlushSync.ts:13-24`、`:35-46` |

**结论**：帧路径上「块状态 commit」与「facts commit」**结构上就是两个 commit**；`unstable_batchedUpdates` 无法改变这一点（它只统一 React 事件派发批处理，不改变 SyncLane 由 `useSyncExternalStore` 强制的事实）。

### 3.2 是否可在静态层面判定「补丁后只剩一次 commit」

**UNDECIDABLE（需实测）**。可静态确定的是：
- 补丁后 facts 相关 `setFacts` 能合并为**一次** DefaultLane 更新（一次 render）；
- 块 dispatch 仍是独立 SyncLane commit，除非用 `flushSync`（P1-b 负收益）或把块状态并入 facts 投影（超 F2 范围）。
- 因此「一次 render」应限定为 **facts 扇出只产生一次 render**，不得宣称「整帧只有一个 React commit」。

**实测方法（不伪造数值）**：
1. 在 `ClusterTreePanelHost` 与 `ClusterTreeEntry` 各加**无依赖** `useLayoutEffect(() => { counter++ })`（探针，OFF 默认），或把现有 `f02Seq('commit', tid)` 复制到 Entry。
2. 注入单帧（MDLT 或单测 + `window.dispatchEvent`），读 `__f02seq` 中 `stage==='commit'` 条数（≤32 截断注意），并与 `f02Read().commit[id]`（首点）对比。
3. 用 React `Profiler` `onRender` 计数（测试环境）验证 Entry/PanelHost 在同一次 commit 内各渲染一次。
4. 对照 `t_ui`（MutationObserver）与 `LT_start/commit` 三个 mark 判 `D_DOM` 变化。

---

## §4 F2 最小补丁设计（只设计，不实施）

### 4.0 总原则

- **同步收敛段在前，持久化在后**：把 facts 事件、块 dispatch、registry settle、clear intent 放进**同一个同步段**；把 `await import()` 的**等待**移到该段之后。
- **一次 notify**：`noteRunIdEvidence` + `rememberTerminalFact` 用 batch 原语包住，只在最后 notify 一次。
- **一次持久化写**：`localStorage` 写移出 `setFacts` updater，改为模块级「有效事实投影」单点写（每事件每 storage key 一次）。
- **一次 facts render**：新增 fan-out 调度器，把一次事件产生的快照在**一个 microtask** 内投给所有 hook sink（`useState`，非 `useSyncExternalStore`）。
- **不改 `ClusterTreeTrigger.tsx`**（理由见 §4.5）。

### 4.1 补丁 A — `subagentTerminal.ts` 重排（`:274-345`）

**改动前（现状骨架）**
```ts
// 274-286: 校验、f02、bridge 事件、matched 扫描
bridgeTerminalFrameFact(childSessionId, terminal, raw.terminalProjection)  // :278
...
let persistFields = null
if (matched.length > 0) {
  try {
    persistFields = (await import('@renderer/services/delegationAbort')).persistDelegationBlockFields  // :291-298  ← microtask 边界
  } catch (e) { ... }
}
const serial = isTerminalFrameSerial()
for (const block of matched) {
  ...
  commitDispatch(deps, updateOneBlock({ id: block.id, changes }))   // :315
  if (serial) { await persistFields(...) } else { persistTasks.push(persistFields(...)) }
}
subagentStateRegistry.settleFromEvidence(...)   // :339
clearSubagentStopIntent(childSessionId)         // :357
if (!serial) await Promise.all(persistTasks)    // :361
```

**改动后（设计骨架；serial 路径逐字保留）**
```ts
// ---- 0) 先发起模块导入（不等待；首帧模块求值不阻塞收敛）----
const persistModulePromise: Promise<typeof import('@renderer/services/delegationAbort') | null> =
  matched.length > 0
    ? import('@renderer/services/delegationAbort').catch((error) => {
        logger.warn('F20 terminal frame persist module unavailable (memory state kept)', { error })
        return null
      })
    : Promise.resolve(null)

const serial = isTerminalFrameSerial()

if (serial) {
  // ===== 旧串行路径：逐字保留（含 await import 位置、逐块 await persist、settle/clear 在 persist 之后）=====
  //  （为保证 `EUREKA_TERMINAL_FRAME_SERIAL=on` 字节语义不变，此分支不重排）
  ... 原 291-362 逻辑原样 ...
  return result
}

// ===== 批量路径：同步收敛段（无 await）=====
bridgeTerminalFrameFact(childSessionId, terminal, raw.terminalProjection)   // 1) facts 事件（fan-out 单次派发）
f02Mark('bridge', childSessionId)
for (const block of matched) {
  if (SUBAGENT_TERMINAL_PROTECTED_STATUSES.has(block.status)) { result.skipped += 1; continue }
  const changes = buildTerminalChanges(terminal, reason, decision)
  commitDispatch(deps, updateOneBlock({ id: block.id, changes }))           // 2) 块状态（同一同步段）
  result.written += 1
}
try {
  subagentStateRegistry.settleFromEvidence(childSessionId, terminal, ...)    // 3) registry（同一同步段）
  f02Mark('settle', childSessionId)
} catch (error) { ... }
clearSubagentStopIntent(childSessionId)                                      // 4) intent

// ===== 异步持久化段 =====
const persistFields = (await persistModulePromise)?.persistDelegationBlockFields ?? null
if (persistFields) {
  await Promise.all(matched.map((block) =>
    persistFields(block.id, buildTerminalChanges(terminal, reason, decision), block)
      .catch((error) => logger.warn('F20 terminal frame block persist failed (memory state kept)', { blockId: block.id, error }))
  ))
}
```
> 语义要点：旧批量路径的「persist 收集→末尾 `Promise.all`」保持不变（只是不再夹在 dispatch 之间）；`matched` 扫描位置不变；`SUBAGENT_TERMINAL_PROTECTED_STATUSES` 守卫不动（红线④）；`bridge` 仍先于块 dispatch（保持「帧先桥接、record 后到」的既有语义）。

### 4.2 补丁 B — `terminalFacts.ts` 加「单次 notify」批原语（`:167-175` 附近）

```ts
let batchDepth = 0
let dirtyInBatch = false

const notifyNow = (): void => { for (const l of listeners) { try { l() } catch { /* isolation */ } } }

const notify = (): void => {
  if (batchDepth > 0) { dirtyInBatch = true; return }
  notifyNow()
}

/** 把一个终止事件内的多次写（noteRunIdEvidence → rememberTerminalFact …）合成一次 notify。 */
export const runFactsBatch = <T>(fn: () => T): T => {
  batchDepth += 1
  try { return fn() } finally {
    batchDepth -= 1
    if (batchDepth === 0 && dirtyInBatch) { dirtyInBatch = false; notifyNow() }
  }
}
```
调用点（fan-out 的事件体，或旧 hook 的 `onTerminal` 首段）：
```ts
const stored = runFactsBatch(() => {
  if (typeof detail.runId === 'string' && detail.runId.trim() !== '') noteRunIdEvidence(id, detail.runId)
  return rememberTerminalFact(id, fact) ?? fact
})
```
> 顺序不变：`noteRunIdEvidence`（run 门证据）**先于** `rememberTerminalFact`（`terminalFacts.ts:250-295` 依赖 `currentRunStart` / `currentRunId`）——红线③。

### 4.3 补丁 C — `useClusterTerminalFacts.ts`：updater 纯化 + 单次持久化 + 单批 sink

**(a) 把 localStorage 写移出 updater（`:578-591`）**
```ts
// before（副作用在 updater 内，render 期执行、可能执行两次）
setFacts((prev) => {
  if (JSON.stringify(prev[id]) === JSON.stringify(stored)) return prev
  const next = { ...prev, [id]: stored }
  try { window.localStorage.setItem(key, JSON.stringify(next)) } catch {}
  return next
})

// after（updater 纯；持久化由单点 writer 在事件内同步做一次）
const next = mergeFactInto(factsRef.current, id, stored)     // 纯函数；值等返回原引用
if (next !== factsRef.current) {
  factsRef.current = next
  persistEffectiveFacts(key)                                 // 同步一次（§4.3(c)）
  setFacts(next)                                             // 直接给值 ⇒ React 可安全 bail
}
```
`factsRef` 是渲染期同步的镜像（`factsRef.current = facts`），**不是第二状态源**（只用于事件回调里计算 next）。

**(b) 单批 sink 注册（替换 per-hook window 监听，`:609-613`）**
```ts
// hooks 侧（签名/返回值不变）
useEffect(() => {
  if (shared || isTerminalFactsFlushSyncEnabled()) return   // flushSync / shared 路径保持原样
  return registerFactSink(key, (snapshot) => {
    if (snapshot === factsRef.current) return
    factsRef.current = snapshot
    setFacts(snapshot)                                     // 同一 microtask 内所有 sink 一起执行 ⇒ 一次 DefaultLane render
  })
}, [key, shared])
```
```ts
// services/subagent/terminalFactFanout.ts（新增；结构同 clusterTerminalFactsStore 的「单监听 + 引用计数」）
let installed = false
const sinks = new Map<string, Set<(snap: ClusterTerminalFacts) => void>>()
const pending = new Set<string>()
let scheduled = false

const flush = (): void => {
  scheduled = false
  for (const key of pending) {
    const snap = snapshotOf(key)                            // 由 terminalFacts 投影（terminalFactOf）生成，内容同值复用旧引用
    for (const sink of sinks.get(key) ?? []) { try { sink(snap) } catch { /* isolation */ } }
  }
  pending.clear()
}
const schedule = (key: string): void => { pending.add(key); if (!scheduled) { scheduled = true; queueMicrotask(flush) } }

const onTerminalEvent = (event: Event): void => {
  // 逐字沿用旧 onTerminal 语义（:529-576）：校验 → f02 → noteRunIdEvidence → fact 归一 → rememberTerminalFact
  // 持久化：persistEffectiveFacts(key) 同步执行（必须在 defer 之前，保证 reload 收敛）
  // React 侧：schedule(key) —— 不直接 setState
  ...
}

const install = (): void => { if (installed) return; installed = true; window.addEventListener('eureka:cluster-terminal', onTerminalEvent) }
const uninstall = (): void => { if (!installed) return; installed = false; window.removeEventListener('eureka:cluster-terminal', onTerminalEvent) }
export const registerFactSink = (key: string, sink): (() => void) => { ...install(); ... }
```
> **与 R10 共享 store 的关键差别**：R10 用 `useSyncExternalStore`（强制 SyncLane，两个实例各自同步提交，实测 +121ms，见 `f02OptimizationSwitches.ts:19-23`）；本设计用 `useState` + 微任务合并，落 **DefaultLane 单批**，不产生 SyncLane 抢跑。

**(c) 单点持久化（authoritative projection）**
```ts
// terminalFacts.ts 新增（add-only）：
export const listActiveFacts = (): Record<string, TerminalFact> => {
  const out: Record<string, TerminalFact> = {}
  for (const id of facts.keys()) { const f = terminalFactOf(id); if (f) out[id] = f }
  return out
}
```
```ts
// fan-out 侧：content-hash 去重，每个 storage key 每事件最多写一次
const lastWritten = new Map<string, string>()
const persistEffectiveFacts = (key: string): void => {
  try {
    const json = JSON.stringify(listActiveFacts())
    if (lastWritten.get(key) === json) return
    lastWritten.set(key, json)
    window.localStorage.setItem(key, json)
  } catch { /* storage unavailable: in-memory fact 仍生效 */ }
}
```
> 旧 hook 分支（`shared === false && flushSync === false`）不再自行写 `localStorage`；水合（`:393-396` 的 `loadFacts`）不变。

### 4.4 补丁 D（可选，独立）— 去掉重复的全表扫描

`blockCreatedAtOf` 在段① 被执行两次（`useClusterTerminalFacts.ts:556`，两个 hook 实例）。设计：把 run 起点补录移到 fan-out 单点（每事件一次），并在 detail 上携带 `runStartedAt`（扩展字段，add-only）；hook 侧优先读 `detail.runStartedAt`，缺失时**仍回退本地扫描**（fail-safe）。此补丁可单独合入，也可与 C 合并。

### 4.5 是否需要改 `ClusterTreeTrigger.tsx`

**不需要**。理由：
1. 两个 hook 调用点（`:845`、`:1174`）签名与返回值不变；补丁只改 hook 内部与事件源。
2. fan-out 用 `useState`（不引入 `useSyncExternalStore`），`nplus` / `layout` memo（`:1590-1596`）/ `vm` 复用（`:1525-1529`）/ commit 探针（`:1604-1617`）语义不受影响。
3. 不触碰 `ClusterTreePanelHost` 的挂载条件（`:1081-1094`），面板关闭时的单实例路径自动成立。
4. 若未来要顺带消掉 Entry→PanelHost 的级联 re-render，才需要给 `ClusterTreePanelHost` 加 `memo` —— 那属另一议题（会改 props 比较语义），F2 不做。

### 4.6 与两条既有路径的兼容

| 路径 | 兼容方案 | 验证点 |
|---|---|---|
| `deps.flushSync`（P1-b，`terminalFlushSync.ts:13-24`，`subagentTerminal.ts:242-258`） | `commitDispatch` 原样保留；补丁 A 的同步段顺序不改变「每块 flushSync 立即提交」的既有语义；hook 侧 flushSync 分支（`useClusterTerminalFacts.ts:596-604`）**不注册 sink**，继续走 `flushSync(apply)` | A/B 开关切换前后：块状态序列、facts 序列、commit 次数应分别与改前一致（flushSync 本就是每次提交） |
| `EUREKA_TERMINAL_FRAME_SERIAL=on`（`subagentTerminal.ts:196-208`、`:303`） | 补丁 A 在 `serial === true` 时**整段走旧代码**（含 `await import` 位置、逐块 `await persist`、settle/clear 顺序），不共用新顺序 | 串行路径的 `await` 次数、persist 顺序、最终状态与改前逐字等价（单测：`subagentTerminal.serialization.test.ts` 现有断言不改） |
| 共享 facts store（`__eureka_facts_store_shared=true`） | hook 侧 `shared === true` 时不注册 sink；fan-out 不安装（引用计数为 0）；`clusterTerminalFactsStore` 的监听照旧 | 两条路径不得同时安装 window 监听（断言 `__isF02StoreInstalledForTests()` 与 fan-out installed 互斥） |

---

## §5 语义红线兼容表

| # | 红线 | 设计如何兼容 | 证据 / 落点 |
|---|---|---|---|
| ① | `completed/unknown` 不得合并 | facts 值域只有 `cancelled/failed`（`terminalFacts.ts:17`）；`succeeded` 不进 facts；`unknown` 只在 registry。fan-out 的 snapshot 逐 id 投影，**不做跨 id 聚合**，也不把不同 state 折成一个 | `terminalFactOf:368-375`；`subagentTerminal.ts:101`（bridge 仅 cancelled/failed） |
| ② | 终止事实单调（不得调小/推后 `endedAt`） | `rememberTerminalFact` 的单调判定（同 run 且 `existingEnded <= endedMs` ⇒ 返回 existing）**不改**；batch 只抑制通知，不改写入；单点持久化写的是 `listActiveFacts()` 的当前有效投影，不是本地合并副本 | `terminalFacts.ts:250-295`（`:287-289`）；本设计 `persistEffectiveFacts` |
| ③ | f39 run 门（`noteRunIdEvidence` / `currentRunStartOf`） | batch 闭包内**先** `noteRunIdEvidence`、**后** `rememberTerminalFact`（与现状同序）；`currentRunStartOf` 读取点（`useClusterTerminalFacts.ts:555`）不变；bridge 事件**不加** `runId`（runId 仍在第二发/ V2 轮询） | `useClusterTerminalFacts.ts:547-563`；`terminalFacts.ts:220-242` |
| ④ | 写者分权 / 禁降级 | `SUBAGENT_TERMINAL_PROTECTED_STATUSES`（`subagentTerminal.ts:128-133`）与循环内 `if (PROTECTED.has(block.status)) continue` 原样保留；补丁 A 只搬位置 | `:307-311` |
| ⑤ | 防分叉：事件丢失时 UI 仍须收敛 | `rememberTerminalFact`（内存）+ `persistEffectiveFacts`（同步 localStorage）都在 **defer 之前**完成；React 状态更新仅延后一个 microtask；页面若在此之前卸载，下次 `loadFacts`/`hydrateFromSessionStorage` 从持久化恢复；fan-out 的 sink 抛错被隔离（单个 hook 异常不阻断其它 sink） | `useClusterTerminalFacts.ts:393-396`；`clusterTerminalFactsStore.ts:92-120`；`terminalFacts.ts:117-165` |
| 附 | `flushSync` 语义不得改 | 该分支不注册 sink、保留原 `flushSync(apply)` | `useClusterTerminalFacts.ts:596-604` |
| 附 | fan-out 不得吞掉「无 hook 订阅」窗口 | fan-out 的事件体在**安装期**就执行 `rememberTerminalFact` + 持久化；即使 sinks 为空，事实与持久化仍落地（等价现状：无 hook ⇒ 无监听 ⇒ 事实只靠第二发；本设计反而更强） | 设计约束，写入实现注 |

---

## §6 风险假设 + 测试断言（可证伪）

| # | 风险假设（可证伪） | 单元测试断言 | 观测点（file:line / mark） |
|---|---|---|---|
| R1 | **延后 setState 会让终态晚一帧可见** | dispatch 单帧后：`await Promise.resolve()` 之后 Entry/PanelHost 的 `terminalFacts[id]` 已含 fact，且 `stateOfChild(id) === 'cancelled'`；DOM（或 vm）在**同一 microtask 之后**即为终态 | `useClusterTerminalFacts.ts:588`；mark `store_post` → `vm` → `commit` 的间隔 |
| R2 | **持久化移出 updater 后，卸载/崩溃窗口会丢事实** | 事件到达后**立即**卸载两个 hook（不 flush React），`localStorage.getItem(key)` 仍含该 id 的 fact；重新挂载后 `useClusterTerminalFacts` 读数含该 fact | `persistEffectiveFacts`；`loadFacts` `clusterTerminalFactsStore.ts:92-120` |
| R3 | **batch notify 抑制会吞掉订阅者** | 注册 3 个 `subscribeTerminalFacts` 监听，其中一个抛错：断言其余 2 个各被调用**恰好一次**，且 `runFactsBatch` 结束后无残留 `dirtyInBatch` | `terminalFacts.ts:167-175`；`notifyNow` 隔离 |
| R4 | **串行开关路径被新顺序改变** | `EUREKA_TERMINAL_FRAME_SERIAL=on` 下逐块 `await persist` 的调用顺序与次数与改前一致（用 spy 记录 `[blockId, changes]` 序列）；settle/clear 在全部 persist 之后 | `subagentTerminal.ts:196-208`、`:303`；现测试 `__tests__/subagentTerminal.serialization.test.ts` |
| R5 | **首帧动态 import 变成 macrotask 后 persist 丢失/漏调** | mock `import()` resolve 延迟 50ms：断言块状态与 registry 在**不等待** persist 的情况下已同步收敛；persist 最终对每个 matched block 调用恰好一次 | `subagentTerminal.ts:291-298`（改后 `persistModulePromise`） |
| R6 | **两实例 fan-out 仍产生两次 render** | 用 `Profiler onRender`（或 render 计数器）：一次事件后 Entry.renderCount 与 PanelHost.renderCount 各 +1，且**同属一次 commit**（同一 `commitTime`）；不得出现 2 次 facts 相关 render | `ClusterTreeTrigger.tsx:845/1174`；mark `render_start`/`render_end`（`:1150`/`:1693`） |
| R7 | **`blockCreatedAtOf` 双扫描未消除**（补丁 D 未落地时） | spy 计数：一帧事件内 `blockCreatedAtOf` 调用次数 = hook 实例数（现状 2）；补丁 D 后 = 1 | `useClusterTerminalFacts.ts:556` |
| R8 | **空前缀帧（matched=0）应零 persist 导入** | `matched.length === 0` ⇒ 断言 `import('@renderer/services/delegationAbort')` **未**被调用，且不产生任何 dispatch | `subagentTerminal.ts:292` |
| R9 | **补丁把「块 commit」与「facts commit」合并了（过度宣称）** | 断言 commit 计数（无依赖 layout 计数器）在补丁后仍 ≥2（除非另开 flushSync 臂）；若出现 1，说明观察器漏计而非真合并 | §2.2 探针；`react-dom-client.development.js:8260` 的 SyncLane 行为 |
| R10 | **`clearSubagentStopIntent` 在有 intent 时产生额外 SyncLane commit** | 有 intent 场景：commit 计数 +1（intent version）；无 intent：计数不变 | `store/subagentStopIntent.ts:100-104` |

> 每条断言都须先跑红（改前应红/或对未改实现不成立）再跑绿；窗口常量（若用）须写标定依据。

---

## §7 未决 / 需实测项（显式，不沉默）

1. **UNDECIDABLE（需实测）**：补丁后 facts 扇出是否合并为**恰好一次** DefaultLane render/commit（§3.2 的 Profiler / 无依赖 layout 计数方案）。
2. **UNDECIDABLE（需实测）**：现状下 `commit` mark 对应的是「块 SyncLane commit」还是「facts DefaultLane commit」。静态只能给出「SyncLane 在微任务先于 DefaultLane」的排序，无法证明实测样本捕获的是哪一个；须用 `f02Seq` 或双计数器判定。若 F02 的 `commit` 实际捕获的是块 commit，则 F2 的收益必须用 `t_ui`（MutationObserver）而非 `commit` 差值衡量。
3. **待实测**：`f02Mark` 首点语义（`f02Probe.ts:32-42`）⇒ 现有的 441→321 若是「时长差值」则口径成立；若曾被当作「提交次数」解读则不成立。本报告按「时长差值（ms）」使用，需上游确认 F1 数字口径。
4. **待实测**：段③（IPC 返回第二发）在真实链路中的延迟与是否真的产生新 commit；若第二发总在长任务之外，则不影响 `D_DOM`，F2 可不处理。
5. **待实测**：`useRunningChildSessions` 的无依赖写 effect（`useSubagentRunning.ts:100-149`）产生的 SyncLane dispatch 是否会显著抬高 `D_DOM`；若是，属独立优化项（不在 F2 范围）。
6. **设计未定（需人类裁决）**：是否允许在 fan-out detail 上 add-only 增加 `runStartedAt`（补丁 D），从而让 hook 不再本地扫表；这会把「run 起点证据」的计算权从 hook 移到事件源，属语义归属变更（当前 `currentRunStartOf` 与 `blockCreatedAtOf` 分属两处）。
7. **设计未定（需人类裁决）**：单点持久化 writer 需要 `terminalFacts.ts` 新增 `listActiveFacts()` 导出（add-only，renderer 内部，不涉 `public/` 契约）；若认为服务层导出面受约束，改为 fan-out 内部维护 id 集合。
8. **未覆盖**：本报告未验证 shared store 开启臂（`__eureka_facts_store_shared=true`）在补丁后的行为；补丁设计与其互斥（§4.6），但「互斥是否在所有挂载顺序下都成立」需单测钉（含先开面板后切开关、先切开关后开面板两条序列）。
9. **未覆盖**：面板关闭时的 F02 采样（无 `commit`/`paint` mark）——若人类活测常在面板关闭状态观察，需另设 DOM-only 判据。
