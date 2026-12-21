# R15.5c · L1 叶 · D_DOM（commit→DOM）静态机制勘察（只读）

> 角色：R15.5c L1 叶（只读）。上级冻结组级契约见 `test_reports/r15_5c/CONTRACT.md`（已读）。
> 纪律：G0（Zero/lelouch，叶参照）→ `popper-sword` → `popper-sword-coding`；**先布探针后判定**；探测候选不写成结论。
> **本文件不产出 D_DOM 归因结论**，只产出候选假设、判定方案与现有证据的只读复算（见 §6）。
> 写面：仅本文件（未改任何产品代码 / `public/` / `test_reports/r15/**` / `.trae/**`；未启动 dev、未跑 live、未杀进程）。

---

## 0. 口径与零号事实（读码前先钉住，避免漂移）

| 项 | 事实 | 证据 |
|---|---|---|
| t_commit | `__f02m['commit'][child]`，**首次写入**（同 stage+id 只记第一次） | `cherry-studio-v1.9/src/renderer/src/services/subagent/f02Probe.ts:32-42` |
| commit 打点位置 | `ClusterTreePanelHost` 的 `useLayoutEffect`，deps `[vm, rootSessionId]` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1604-1617` |
| t_ui | 探针 `MutationObserver` 的回调里 `now()`（**回调执行时刻**，不是 mutation 真实发生时刻） | `test_reports/r15/_harness/e14/probe_r15_e14.py:974-984`（`chk()` 内 `t.flips[id]=now()`），读回 `:985` |
| 观察的终态条件 | `data-cluster-state ∈ {cancelled, failed}` **或** `data-cluster-terminated === 'true'` | 同上 `:980` |
| D_DOM 公式 | `t_ui − t_commit` | `test_reports/r15/_harness/e14/probe_r15_e14.py:226` |
| 本批实际运行开关 | `facts-store=off`（旧 per-hook 路径）、`flush_sync=off`、`nplus=off`、`terminal_channel=off`、`mirror_wake=on` | `test_reports/r15/w1/e14/f40/c03/01_probe_r15_e14.py/cmd.json`（argv）+ `cases/c16/timeline.json` → `renderer_flags` |
| seq | **未采到**（`window.__f02seq` 恒为 null） | 见 §3.3 |

---

## 1. 代码路径事实（逐条 file:line；已逐行读过）

### 1.1 `f02Probe.ts` —— mark 语义（first-write-only / 门控 / f02SetTerm）

| 事实 | 位置 |
|---|---|
| 开关判定：`globalThis.__eureka_f02_instrument === true` 优先；否则 `process.env.EUREKA_F02_INSTRUMENT === 'on'`；renderer 无 node process ⇒ 默认 OFF | `f02Probe.ts:15-28` |
| `f02Mark(stage,id)`：**同 stage+id 只在 `slot[id] == null` 时写入**（= 首写锁定，后续 commit 不覆盖）；时间为 `performance.timeOrigin + performance.now()` | `f02Probe.ts:32-42` |
| `f02Seq(stage,id)` 额外要求 **`process.env.EUREKA_F02R9B_SEQ === 'on'`**（只认 process.env，不认 global 标志），上限 32 条 | `f02Probe.ts:55-67` |
| `f02SetTerm(id)`：把 id 写入全局 `__f02TermId`（**不清空、不随样本重置**） | `f02Probe.ts:82-89` |
| `f02TermId()`：读最近一次终态 id | `f02Probe.ts:91-98` |

**要点（仪器语义，不是产品语义）**：`commit` / `paint` / `vm` / `render_start` / `render_end` 都按 `f02TermId()` 归键；一旦写入就**永不被后续 commit 改写**。所以 `t_commit` 的含义是「`f02SetTerm` 之后**第一次**执行到该 `useLayoutEffect` 的时刻」，不等于「渲染出终态属性那一次 commit」。

### 1.2 `clusterTerminalFactsStore.ts` —— 共享 store（**本批未启用**）

| 事实 | 位置 |
|---|---|
| 模块级唯一 `window.addEventListener('eureka:cluster-terminal')`（首次订阅时 `install()`） | `clusterTerminalFactsStore.ts:214-219` |
| 事件体：`f02Mark('evt')` → `f02SetTerm(id)` → `noteRunIdEvidence` → `blockCreatedAtOf(id)`（全量扫 `messageBlocks.entities`）→ `rememberTerminalFact` → `f02Mark('store_pre')` → 逐桶写 `raw` + `localStorage` → `f02Mark('store_post')` | `clusterTerminalFactsStore.ts:230-299`（mark 在 `:247`、`:248`、`:286`、`:293`） |
| 出 `suppressDepth` 后 `refreshAllBuckets(true)`：对每个桶重算投影、内容不变则保持旧引用，变化则 `notifyBucket` 同步调 listener | `clusterTerminalFactsStore.ts:298`、`:180-188`、`:162-178` |
| 订阅/快照：`subscribe()` / `getSnapshot()`（供 `useSyncExternalStore`） | `clusterTerminalFactsStore.ts:305-325` |
| **启用门控默认 OFF**：`isSharedFactsStoreEnabled()` 只在 `globalThis.__eureka_facts_store_shared === true` 时为真 | `f02OptimizationSwitches.ts:21-23` |

> 本批 `renderer_flags.r10_facts_store="off"`（`cases/c16/timeline.json`），故该文件的 `onTerminalEvent` **未安装**。它属于「另一条事实通路」，仅作对照。

### 1.3 `useClusterTerminalFacts.ts` —— 本批实际生效的旧 per-hook 路径（另一套 evt/store 路径）

| 事实 | 位置 |
|---|---|
| 分支选择：`shared = isSharedFactsStoreEnabled() && !isTerminalFactsFlushSyncEnabled()` | `useClusterTerminalFacts.ts:372-374` |
| shared 模式：`useSyncExternalStore(subscribeShared, readShared, readShared)` | `useClusterTerminalFacts.ts:382-391` |
| 旧路径（本批）：`useState(loadFacts(key))` + `useEffect` 里 `subscribeTerminalFacts(()=>setVersion(v=>v+1))` | `useClusterTerminalFacts.ts:377`、`:393-401` |
| 旧路径事件体：`f02Mark('evt')` → `f02SetTerm` → `blockCreatedAtOf` → `rememberTerminalFact` → `f02Mark('store_pre')` → `setFacts(...)` + `localStorage` → `f02Mark('store_post')`；`flushSync` 仅在 `__eureka_terminal_facts_flush_sync` 时启用（默认 OFF） | `useClusterTerminalFacts.ts:527-607`（mark `:544/545/579/590`；flushSync 门 `:596-604`；默认值 `terminalFlushSync.ts:35-46`） |
| **旧路径**才装 window 监听：`useEffect` 里 `shared ? return : addEventListener('eureka:cluster-terminal', onTerminal)` | `useClusterTerminalFacts.ts:609-613` |
| 另有一条 **V2 `/state` 5s 轮询**通道（`v2Facts`），与事件通路独立 | `useClusterTerminalFacts.ts:406-525` |
| 返回值：`projectV2Facts(baseFacts, v2Facts, v2GateMeta)`（`baseFacts = shared ? sharedFacts : legacyActive`） | `useClusterTerminalFacts.ts:615-633` |

**两套 evt/store 路径的关系**：本批走 `:527-613`（每 hook 实例一份：Entry 一个、PanelHost 一个）；`:230-299` 的 store 只在共享开关 ON 时接管。两者 mark 语义一致（都是 `evt/store_pre/store_post` + `first-write-only`），**不构成两倍打点**（首写锁定）。

### 1.4 `ClusterTreeTrigger.tsx` —— render_start / vm / commit / paint / render_end 的确切位置

| 事实 | 位置 |
|---|---|
| `ClusterTreeEntry`（入口）实例化 hook | `ClusterTreeTrigger.tsx:845` |
| 入口订阅整片 `messages` / `messageBlocks`：`useSyncExternalStore(store.subscribe, getBlocksSnapshot, …)`（`entryNarrow` 默认 OFF ⇒ 返回 `store.getState().messageBlocks`，**任何 block 变更即换引用**） | `ClusterTreeTrigger.tsx:912-922`（`:921-922`）；另有 `narrowEvidence` `:947` |
| `useSyncExternalStore(subscribeClusterFs, …)`（全屏开关） | `ClusterTreeTrigger.tsx:351` |
| `ClusterTreePanelHost`（面板宿主）实例化 hook | `ClusterTreeTrigger.tsx:1174` |
| `render_start`：函数体第一行附近，按 `f02TermId()` 归键 | `ClusterTreeTrigger.tsx:1149-1150` |
| `vm`：`useMemo(buildHostClusterTree({ … stateOfChild … }))`，deps 含 `stateOfChild`（其身份随 `terminalFacts` 变） | `ClusterTreeTrigger.tsx:1502-1539` |
| 节点 state 来源：`terminalFacts[id]?.state ?? registry state ?? 'unknown'` | `ClusterTreeTrigger.tsx:1406-1411`（`stateOfChildStatic`）、`:1412-1427`（`stateOfChild`） |
| `vm` 副作用打点 | `ClusterTreeTrigger.tsx:1598-1603` |
| **`commit` + `paint`**：`useLayoutEffect(..., [vm, rootSessionId])`，`f02Mark('commit')` → `f02Seq('commit')` → 双 rAF 后 `f02Mark('paint')` | `ClusterTreeTrigger.tsx:1604-1617` |
| 早退：`if (!rootSessionId \|\| !vm \|\| !layout) return <PanelFrame …unavailable>`（位于 `commit` 之后、`render_end` 之前） | `ClusterTreeTrigger.tsx:1689-1691` |
| `render_end`：`return (...)` 前 | `ClusterTreeTrigger.tsx:1693` |
| 其他 mark：`shell_start/end`（`:350/:457`）、`probe_skip`（`:1330`） | 同文件 |

**关键静态事实（必须写清，不做结论）**：`commit` 的 deps 是 `[vm, rootSessionId]`，而 `vm` 在 `nplus=off` 时**每次重算都换新引用**（`:1520` `if (!nplus) return next`）⇒ 只要 Parent 因任何原因重渲染，`vm` 换引用，`useLayoutEffect` 就会执行并（若 `tid` 已设）写入 `commit`。**因此 `t_commit` 锚定的是「事件后第一次 Parent 重渲染的 commit」，不保证该次 commit 的 vm 已含终态 state。**

### 1.5 `modules/模块12_集群树可视化/src/view/*` —— 属性到底由谁驱动

| 事实 | 位置 |
|---|---|
| 目标属性写在 `IsoNodeImpl` 的 `NodeWrap`：`data-cluster-state={node.state}`、`data-cluster-terminated={node.terminated ? 'true':'false'}`、`data-node-activity={nodeActivity}`、`data-cluster-node={node.id}` | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:275-320`（`:285`、`:290`、`:292`、`:300-301`） |
| `node` 来源（iso 路径）：`const rawNode = vm.nodes[point.id]`；仅当 `terminalFactOf(point.id)` 命中时叠加 `{state, terminated:true}` | `ClusterTreeCanvas.tsx:1521-1529` |
| 该 `terminalFactOf` 是**组件内 useCallback**（读 prop `terminalFacts`），且被 `isTerminalPriorityEnabled()` 门控 | `ClusterTreeCanvas.tsx:614-630` |
| 门控链：`isTerminalPriorityEnabled() = isIncrementalEnabled() && __eureka_is_terminal_priority`；`isIncrementalEnabled()` 默认 **false** | `modules/模块12_集群树可视化/src/domain/structureState.ts:137-157` |
| **生产链路没有人给 Canvas 传 `terminalFacts`**：`ClusterTreePanel` → `ClusterTreeIso` → `ClusterTreeCanvas`（`:523-534`、`:626-647`）均未传该 prop；全仓 `terminalFacts=` 只出现在测试 | `ClusterTreePanel.tsx:329-330`、`ClusterTreeIso.tsx:523/626`、`__tests__/isTerminalPriority.test.tsx:86` |
| ⇒ 生产上 `terminalFactOf()` 恒 `undefined`，`ClusterTreeCanvas.tsx:1527-1528` 的终态 overlay **是死代码**；属性只由 `vm.nodes[].state/terminated` 驱动 | 同上 |
| `node.state` / `node.terminated` 的生成：`readState(input.stateOf, id)`；`terminated: bucketOfState(state) === 'terminated'`；`bucketOfState` 把 `failed`/`cancelled` 归 `terminated` | `modules/模块12_集群树可视化/src/domain/clusterTree.ts:450-464`、`:185` |
| 归档/回退路径另用 `ClusterTreeNode.tsx` 的 `data-cluster-state` / `data-cluster-terminated`（`data-cluster-render-node`） | `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:182/189`、`ClusterTreeArchive.tsx:55` |
| `r12Mark` 只在 Canvas/Panel/Iso/Cube/Label 的 render 体起止，与 `t_commit` 无先后契约 | `ClusterTreeCanvas.tsx:604/801/1426`、`ClusterTreePanel.tsx:177/311`、`ClusterTreeIso.tsx:248/385/610`、`CubeNode.tsx:208/273`、`LabelLayer.tsx:604/817/939` |

### 1.6 相关开关 / transition / flushSync / useDeferredValue 实际使用点

| 设施 | 在 commit→DOM 路径上的实际使用 |
|---|---|
| `refreshAllBuckets` | 仅 `clusterTerminalFactsStore.ts:180/187/298`（本批该路径未安装） |
| `useSyncExternalStore` | `ClusterTreeTrigger.tsx:351/921/922/947`；`useClusterTerminalFacts.ts:391`；`clusterTerminalFactsStore.ts:305/324`（subscribe/getSnapshot） |
| `flushSync` | `useClusterTerminalFacts.ts:598`（默认 OFF）；`AgentSessionMessages.tsx:398`（默认 OFF，`:392` 门控）；`terminalFlushSync.ts:13-24/35-46` |
| `startTransition` | **本路径无**（全仓命中仅 `SessionItem.tsx:75`、`AgentChat.tsx:316`、`HomePage.tsx:81/93` 等无关处） |
| `useDeferredValue` | **本路径无**（命中均无关，如 `SessionItem.tsx:46`、`Topics.tsx:261`） |

### 1.7 事件来源与同 tick 序列（决定「长任务从何时开始」）

| 事实 | 位置 |
|---|---|
| 终态帧到达即桥接：`handleSubagentTerminal` 先 `f02Mark('handle')` → **`f02SetTerm(childSessionId)`** → `bridgeTerminalFrameFact(...)`（同步 `dispatchEvent('eureka:cluster-terminal')`）→ `f02Mark('bridge')` | `subagentTerminal.ts:274-279`、`:96-120` |
| 随后同 tick：扫 `messageBlocks.entities` 全量匹配块 → 逐块 `updateOneBlock` dispatch → `settleFromEvidence` | `subagentTerminal.ts:281-286`、`:300-339` |
| record 路径也会**成对同步**派发：`eureka:cluster-terminal` 紧接 `eureka:session-terminal` | `useClusterTreeActions.ts:388-394`、`:449-451` |

---

## 1.8 必须回答的问题：t_commit 所在的那次 commit，是否已包含目标节点的 `data-cluster-terminated`？

**结论：不可由静态读码判定。**

静态上可确证的只有两侧：
- **写入侧**：属性只在 `vm.nodes[].state/terminated` 变化时于该次 commit 被 React 写入（§1.5，overlay 死代码）；
- **打点侧**：`t_commit` 是「`f02SetTerm` 之后第一次 Parent 重渲染的 layout effect」（§1.4），而 Parent 在 `nplus=off` 下会因**任何** props 变化（含 messageBlocks 驱动的 `delegatedSessions` 变化）而重渲染——该次重渲染时 `terminalFacts` 可能仍是旧值（`setFacts` 尚未 flush）。

两者之间的先后取决于 React 在本任务内的 flush 次序（`useSyncExternalStore` 的 sync-lane 渲染 vs `setState` 的批处理 / `await import` 的微任务边界，见 `subagentTerminal.ts:294`），**这属于运行期事实，静态推不出**。

**判定探针（最小、决定性）**：在 `ClusterTreeTrigger.tsx:1604-1607` 的同一个 `useLayoutEffect` 里，`f02Mark('commit')` **之前**读一次目标节点 DOM 属性并记录：

```ts
// 只读、+4 行、可整体移除；不改产品语义（仍在同一 layout effect 内）
const el = document.querySelector(`[data-cluster-node="${tid}"]`)
const st = el?.getAttribute('data-cluster-state') || ''
f02Mark(st === 'cancelled' || st === 'failed' ? 'attr_seen_at_commit' : 'attr_absent_at_commit', tid)
```

- `attr_seen_at_commit` 存在 ⇒ 该 commit **已含**终态属性 ⇒ `D_DOM` 的后半段是 **commit 之后的同任务阻塞 + MutationObserver 微任务投递**（仪器/任务边界问题，见 H4）。
- `attr_absent_at_commit` 存在 ⇒ 该 commit **不含**终态属性 ⇒ 属性来自**后续 commit**（见 H1/H3）。

---

## 2. 3–5 个可证伪假设

> 每条：断言 / 对应观察点 / 能区分它的证据 / 最小消融方式 / 成立与证伪的波形。**均为候选，不是结论。**

### H1（首选）二次 commit：`commit` 记在「尚无终态属性」的第一次 commit，属性在后续 commit 落地

- **断言**：`f02SetTerm` 后第一次 Parent 重渲染由 `messageBlocks`/registry 变化驱动（`delegatedSessions` → `vm` 换引用），此时 `terminalFacts` 仍旧；`setFacts` 的 flush 产生**第二次** commit 才把 `node.state` 写成 `cancelled`。
  - 依据：`ClusterTreeTrigger.tsx:921-922`（blocks 用 `useSyncExternalStore`，sync-lane）先于 `setFacts`（`useClusterTerminalFacts.ts:580`，普通 setState）；`subagentTerminal.ts:315` 的 `updateOneBlock` 在 `dispatchEvent`（`:278`）之后同 tick 执行。
- **观察点**：`marks.commit[tid]`、`marks.vm[tid]`、`attr_seen_at_commit`、`Element.prototype.setAttribute` 写入日志（探针 B）。
- **成立应看到**：`attr_absent_at_commit` 存在；`data-cluster-state` 的**第 1 次写**发生在 `t_commit` 附近（值仍 `running`），**第 2 次写**（值 `cancelled`）晚 N 十~数百 ms；`t_ui − 第2次写` 很小（≤ 数 ms）。
- **证伪应看到**：`attr_seen_at_commit` 存在 且 `data-cluster-state` 的终态写在 `t_commit` 之前（或同一 commit 内且仅 1 次写）。
- **最小消融**：把 `__eureka_entry_narrow=true`（已有开关，`f02OptimizationSwitches.ts:41-43`）压掉 blocks 驱动的入口重渲染 ⇒ H1 成立时 `D_DOM` 与「第1次 commit 的提前量」应同时变化；若 `D_DOM` 不变，H1 被削弱。

### H2 延迟 flush / 通知（transition、批处理、长任务后再 flush）

- **断言**：`setFacts` 产生的更新不落在事件同 tick 的 commit，而被批处理到后续任务/微任务；`D_DOM` ≈ 等待 flush 的时长。
- **观察点**：`marks.store_post` → `marks.commit` 的**多次** commit 时刻（B 探针的写日志）；`marks.commit` 与 `t_ui` 的相对关系。
- **成立应看到**：存在一次显然晚于 `store_post`（≫ 一个 render 时长）的 commit，且该 commit 与属性终态写同时；`D_DOM ≈ 该 commit − t_commit`。
- **证伪应看到**：`store_post` 后仅一次 commit（即 `t_commit`），且它已含属性（= `attr_seen_at_commit`）。
- **最小消融**：`__eureka_terminal_facts_flush_sync=true`（现成开关，`terminalFlushSync.ts:35-46`）把 `setFacts` 变同步 flush。成立 ⇒ `D_DOM` 显著下降（或 `t_commit` 后移、`D_DOM` 下降）；不成立 ⇒ 与 flush 无关。（注：该开关历史 A/B 记录为「无收益且更慢」，`terminalFlushSync.ts:27-33`；此处只作**机制判别臂**，不作修复。）

### H3 节点属性由另一数据源驱动（registry / session-terminal / blocks），与 terminal facts 不同步

- **断言**：`data-cluster-state` 的终态翻转实际来自 `subagentStateRegistry` 的 `driveTo`（`useClusterTreeActions.ts:368-383`）或 `eureka:session-terminal` 的旁路，而非 `terminalFacts` 通路；两者不同步导致 `t_commit`（facts 相关 commit）早于属性翻转。
- **观察点**：`stateTick` 变化时刻；`eureka:session-terminal` 首达（`read.evt2`）；`flips`；`terminalFacts[tid]` 在翻转瞬间是否为空。
- **成立应看到**：属性翻转时刻同时/紧邻出现 `evt2`（session-terminal）或 registry tick，而 `marks.store_post` 距其很远；或翻转时 `vm.nodes[tid].state` 已变但 `terminalFacts` 投影未变。
- **证伪应看到**：翻转时刻紧邻 `store_post`/`commit`，且与 `evt2` 无关。
- **最小消融**：纯 CDP 在 `capture` 相位加只读时间戳监听（`eureka:cluster-terminal` / `eureka:session-terminal` / `store` 变化），**不做行为干预**；配合 B 探针定位属性写时刻。禁止用 `stopPropagation` 类破坏性手段。

### H4 观测器饥饿：commit 已含属性，但 MutationObserver 回调被同任务剩余同步工作延后

- **断言**：属性在 `t_commit` 那次 commit 已写入 DOM；`t_ui` 只是**回调投递时刻**（微任务在长任务末尾才跑），故 `D_DOM` = 该长任务在 commit 之后的剩余时长。
- **观察点**：`attr_seen_at_commit`；`longtask` 条目与 `evt` / `t_ui` 的对齐（探针 E，纯只读）。
- **成立应看到**：`attr_seen_at_commit` 存在；`t_ui` 恰为覆盖 `evt` 的那条 longtask 的**结束时刻**（±1ms）；`D_DOM` 与该 longtask 时长高度相关。
- **证伪应看到**：`attr_absent_at_commit`，或 `t_ui` 明显不在任何 longtask 边界。
- **最小消融**：不需要改产品——把 `t_ui` 换成**属性真实写时刻**（探针 B：`setAttribute` 钩子）即可消掉「回调投递」项；与 A 探针同时使用可完全二分。

### H5 mark 归属错误（旧 tid / 非目标节点 / Entry 实例）

- **断言**：`commit` 的 `tid` 不是本样本目标 child，或 mark 落在**另一个组件实例**（Entry 而非 PanelHost），或目标节点在期间被 remount（`key` 变化 ⇒ 新 DOM 节点），使 `t_commit` 与「该 DOM 节点的终态写」不同源。
- **观察点**：`marks.commit` 的 key 与 `child_cherry` 是否逐字一致；`flips` 的 key 与节点 `data-cluster-node` 是否同一个；`dom_nodes` 是否出现同 id 的重复/替换（MutationObserver `childList`）。
- **成立应看到**：key 失配，或观测到同 id 旧节点移除 + 新节点插入（新节点属性从一开始就是 `cancelled`，`t_ui` 是插入时刻）。
- **证伪应看到**：key 逐字一致、`dom_nodes` 中目标节点唯一且无 remount 迹象。
- **最小消融**：B 探针同时记录 `addedNodes` 与属性写；若终态属性来自「新节点插入」而非「属性变更」，B 会显示 `insert` 而非 `setAttribute`。

---

## 3. 现有证据的初步核对（只读复算；**相关≠因果**）

### 3.1 样本 × 可观测点（`test_reports/r15/w1/e14/cases/<c>/`）

单位 ms（epoch 已换算为相对 `evt`；`evt` = `__f02m.evt[child]` 首次写入）。

| 样本 | D_DOM | D_total | A_main | B_render | D_commit | evt→commit | commit→t_ui | 覆盖 evt 的 longtask 时长 | **LT 结束 − t_ui** | B_render − LT | `mut` 计数 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c03 | **36.3** | 390.1 | 164.2 | 225.9 | 174.0 | 174.1 | 36.3 | 210.0 | +0.4 | +15.9 | 13 |
| c20 | **71.2** | 400.4 | 114.1 | 286.3 | 199.2 | 199.5 | 71.2 | 261.0 | 0.0 | +25.3 | 40 |
| c16 | **337.1** | 731.1 | 251.1 | 480.0 | 141.2 | 141.3 | 337.1 | 478.0 | +0.3 | +2.0 | 10 |
| c18 | **374.6** | 798.4 | 300.5 | 497.9 | 119.7 | 119.8 | 374.6 | 494.0 | +0.4 | +3.9 | 12 |
| c30 | **359.5** | 605.1 | 124.5 | 480.6 | 118.5 | 118.6 | 359.5 | 472.0 | −0.3 | +8.6 | 22 |
| c01 | 343.3 | 606.7 | 114.6 | 492.1 | 146.1 | 146.5 | 343.3 | 489.0 | +0.2 | +3.1 | 2 |
| c45 | 489.2 | 802.4 | 135.0 | 667.4 | 172.5 | 172.6 | 489.2 | 661.0 | −0.1 | +6.4 | 49 |

**全 21 个 valid 样本的复算（同法）**：

- `t_ui` 与该样本中「覆盖 `evt` 的那条 longtask」的结束时刻：**21/21 落在 ±0.8ms 内**；
- 恒等式（算术，非因果）：`D_DOM + (commit − evt) = longtask 时长`（逐样本成立，误差 ≤ 0.8ms）；
- `pearson(D_DOM, longtask 时长) = 0.975`；`pearson(B_render, longtask 时长) = 0.644`；
- `B_render − longtask 时长 ∈ [+2.0, +25.3]` ms（21/21 为正且小）；
- `p50`：D_DOM = 359.5 / longtask = 489.0 / B_render = 492.1（n=21）。

> 读法（**只写事实**）：`D_DOM` 不是一条独立的「commit→DOM 延迟」测量，它在数值上等于「同一个长任务在 `t_commit` 之后剩下的部分」。该长任务从 `evt`（帧到达 / 桥接派发）开始（`evt→LT_start` 全样本 +0.2~+9.7ms）。`commit − evt`（= 现行 `D_commit`）本身就有 96.8~199.5ms 的跨度——即「事件→第一次 layout effect」这段也不小。

### 3.2 frames.jsonl（`frame_emit` / `confirm_poll`）

| 样本 | `frame_emit`（相对 evt） | `confirm_poll` |
|---|---|---|
| c03 | +15.4 | 第一条 `t=…730`（`d=1`）→ `…830`（`d=36, result=false`） |
| c16 | +1.3 | `t=…237`（`d=1`）→ `…433`（`d=8, result=false`） |

（`frames.jsonl` 内容 = dev stdout 的 `diag_header` / `diag_block` / `frame_emit` / `confirm_poll` 行；`frame_emit` 与 `diag_block` 只作旁证，不含 DOM 帧。）

### 3.3 `timeline.json` 的 `seq` 与 longtask

- **`seq` 未采到**：全部样本 `samples[0].seq === null`，`timeline.seq_env = {"ok": false, "reason": "no_process_env"}`。
  - 根因（静态可证）：`f02Seq` 只认 **`process.env.EUREKA_F02R9B_SEQ === 'on'`**（`f02Probe.ts:58-59`），renderer 无 node `process` ⇒ 永不记录。**这是仪器通道缺口，不是产品行为**。
- `longtask` 已采到（`LONGTASK_INSTALL/READ`，`probe_r15_e14.py:1004-1009`、`:1731-1735`），且与 `evt`/`t_ui` 对齐良好（§3.1）。
- `t_record` 全为 `null`（这 21 个样本 `D_proj = null`，`null_reason: missing_t_record`），**不影响 `D_DOM`**（`D_DOM` 只用 `t_ui` 与 `t_commit`）。

### 3.4 旁证：`read.evt2`（`eureka:session-terminal` 首达）

| 样本 | `evt2 − evt` | `t_ui − evt` | 备注 |
|---|---|---|---|
| c03 | +2.4 | +210.4 | evt2 很早，翻转晚 208ms ⇒ **evt2 不是翻转触发** |
| c20 | +13.3 | +270.7 | 同上 |
| c16 | +483.8 | +478.4 | 翻转 **早于** evt2 5.4ms |
| c18 | +500.5 | +494.4 | 翻转早于 evt2 6.1ms |
| c30 | +485.4 | +478.1 | 翻转早于 evt2 7.3ms |

读法：`evt2` 与 `flip` 的先后**不稳定**（c03/c20 是 evt2 先、c16/c18/c30 是 flip 先），故 `evt2` 既不是翻转的必要前提，也不能作为翻转时刻的替代源。它只说明「慢样本里 session-terminal 的投递也被同一条长任务推后」。

---

## 4. 最小消融 / 插桩清单（交给 L3/L4）

> 原则：**优先纯 CDP 外挂**（不改产品文件）；必须改产品的一律标注「需 Q-L2 写面登记 + rules-6 变更档 + 登记 file:line」。所有探针**只读、可整体移除**。

| # | 探针 | 落点 / 方式 | 期望波形 | 区分什么 | 写面 |
|---|---|---|---|---|---|
| **A** | `attr_at_commit` | `ClusterTreeTrigger.tsx:1604-1607`，在 `f02Mark('commit')` 之前读 `data-cluster-state`/`data-cluster-terminated`，命中终态则 `f02Mark('attr_seen_at_commit', tid)`，否则 `f02Mark('attr_absent_at_commit', tid)`（+4 行） | 每次 commit 一个布尔；配合 `commit` 首写锁定得「首个 commit 是否已含属性」 | **H1/H2 vs H4 的决定性二分** | **需 Q-L2** |
| **B** | `setAttribute` 时间戳钩子 | 纯 CDP `Page.addScriptToEvaluateOnNewDocument`：包装 `Element.prototype.setAttribute`，仅当 `name ∈ {data-cluster-state,data-cluster-terminated,data-state}` 且元素 `data-cluster-node`/`data-cluster-render-node` 存在时 push `{t, name, value, id}`（上限 512 条，无界即断言停手） | 得到**属性真实写出时刻**（区分「写晚」vs「回调晚」）；同时给出该节点的写次数 | H1（多次写，终态写晚）/ H4（终端写就在 commit 内）/ H5（是否只有 `insert` 无 setAttribute） | **纯 CDP（优先）** |
| **C** | 事件链耗时 | 纯 CDP：`window.addEventListener('eureka:cluster-terminal', h, {capture:true})` 与 bubble 各记一个 `performance.now()`，同样处理 `eureka:session-terminal`；**只读、不 stopPropagation** | 每条事件的「capture→bubble」耗时 = 监听链阻塞量 | 判定长任务里「监听链」占比（H2/阻塞归因） | 纯 CDP |
| **D** | longtask 对齐导出 | 纯探针侧：把 `LONGTASK_READ` 结果与 `evt`/`t_ui`/`commit` 一起导出 `covering_lt`（起止、覆盖判定） | 每样本一条覆盖 `evt` 的 LT | 复核 §3.1 恒等式；防「t_ui 落在拼接边界」误读 | 纯探针（改 harness 脚本，不改产品） |
| **E** | flush 判别臂 | `globalThis.__eureka_terminal_facts_flush_sync = true`（现成开关，`terminalFlushSync.ts:35-46`） | `D_DOM`/`D_commit` 相对基线臂的变化 | H2 | 只改全局标志（A/B 臂，非修复） |
| **F** | 入口窄化判别臂 | `globalThis.__eureka_entry_narrow = true`（`f02OptimizationSwitches.ts:41-43`） | 若 blocks 驱动的首 commit 被压掉，`commit−evt` 与 `D_DOM` 同时变化 | H1/H3 | 只改全局标志 |
| **G** | shared store 判别臂 | `globalThis.__eureka_facts_store_shared = true`（`f02OptimizationSwitches.ts:21-23`） | 该臂历史记录为「双订阅触发两次同步提交（D_total +121ms）」（同文件注释） ⇒ 若 `D_DOM` 随 commit 次数变化，支持「commit 次数/归属」敏感 | H1/H5 | 只改全局标志 |
| **H** | `is_terminal_priority` 探针（**不建议作为主线**） | `__eureka_is_incremental=true` + `__eureka_is_terminal_priority=true`（`structureState.ts:150-157`） | **注意**：即便开这两个开关，`ClusterTreeCanvas` 的 `terminalFacts` prop 在生产线路上**从未传入**（§1.5），故该通道不会生效；只能作为「若未来接线，会怎样」的对照 | 说明该优化通道当前不可用（避免误当作消融手段） | 只改全局标志（但预期无效） |

**A vs B 的组合是结论级判据**（两跑制，先在 A_clean 与 B_storm 各跑 2–3 样本）：

- `attr_seen_at_commit` + B 的终态写时刻 ≈ commit 时刻 ⇒ **H4**（属性早写，`D_DOM` 是「同任务剩余 + 回调投递」）；
- `attr_absent_at_commit` + B 的终态写时刻 ≫ commit 时刻（且接近 `t_ui`）⇒ **H1/H2/H3**（写晚），再用 E/F/G 分 H1/H2/H3。

**禁止**：用 `stopPropagation`、改 `data-*` 属性值、注入 synthetic 事件来「制造」翻转；禁止把 A/B 臂标志留在产品默认值上。

---

## 5. 红归因锚（模板 + 本任务怎么填）

### 5.1 三件套模板（popper-sword-coding §红归因锚）

```yaml
red_attribution_anchor:
  defect_stack:                 # ① 缺陷栈：指向产品代码位置
    - "FAIL 原文/断言摘录（如 expect(D_DOM.p50).toBeLessThan(100) 失败：实测 359.5）"
    - "归因指向的产品 file:line（例：ClusterTreeTrigger.tsx:1604-1617 的 commit 打点 / :921-922 的 blocks 同步订阅）"
  log_line:                     # ② 日志行：可观测时序
    - "同一样本的 marks 摘录：evt/commit/render_start/render_end + longtask 覆盖区间（起止）"
    - "探针 B 的 setAttribute 记录（name/value/t/id，取最小连续跨度）"
  state_snapshot:               # ③ 状态快照：注入前后关键状态对照
    - "commit 时刻：attr_seen/attr_absent、vm.nodes[tid].state、terminalFacts[tid] 是否存在"
    - "t_ui 时刻：DOM 属性终值、longtask 是否已结束、registry/facts 是否已收敛"
  attribution_argument:
    - "本红的触发路径为 <file:line> 的 <隐含前提>（如「首写锁定 + vm 每渲染换引用」），三件套共同排除仪器/消融自身的解释"
```

### 5.2 本任务每条 D_DOM 结论必须附什么

1. **一次 A_clean 与一次 B_storm 的同法证据**（各 ≥5 valid；`CONTRACT.md` §2/§3），**并列出 p50/p95 与样本 id**；
2. **A 探针**的 `attr_seen/absent` 计数（按样本），**B 探针**的属性写时刻与写次数；
3. **D 探针**的 `covering_lt`（起止 + 是否覆盖 `evt`/`t_ui`），用于证明 `t_ui` 不是拼接/拼接边界产物；
4. **器械自检 4 项**（`CONTRACT.md` §3）：DOM 锚点命中、注入核侧可检索、端口 owner ∈ 自起 PID 树、观测 raw/stages 非空；
5. **红先证两跑制**：RED（对期望值反事实断言，期望 `AssertionError`）+ GREEN（正向断言），并附复算命令；
6. **归因论证 + 独立复核**：结论须由非执行者盲复算（复算输入 = 原始 `case.json`/`timeline.json` + A/B 探针日志；不得只给摘要）；
7. **不得**把「`D_DOM` 与 longtask 高相关」写成「长任务导致 D_DOM」——那只是算术恒等式的同义反复（见 §3.1 读法）。

---

## 6. 结论边界（硬边界）

- 本叶**只产出候选与判定方案**，**不产出 D_DOM 归因结论**；`D_DOM` 是「产品回归」还是「污染/仪器放大」由 **L3/L4 的 live 消融**（A/B 探针 + A_clean/B_storm 分臂）给出。
- 本文**所有代码事实**均为 file:line 可复核；**所有数值**均由 `test_reports/r15/w1/e14/cases/**` 的 `case.json` / `timeline.json` 只读复算得出（命令见 §3）。
- 本文**未**对产品代码、`public/`、`test_reports/r15/**`、`.trae/**` 做任何写操作；未启动 dev/live；未杀进程。
- 明确登记的两项**仪器缺口**（不是产品缺陷，也不是本轮结论）：
  1. `f02Seq` 只认 `process.env`（`f02Probe.ts:58-59`）⇒ renderer 永不采 `seq`；本批 `seq` 全 null 属**预期**。
  2. `ClusterTreeCanvas` 的 `terminalFacts`/`is_terminal_priority` 通道在生产链路上**未接线**（`ClusterTreeIso.tsx:523/626` 未传 prop）⇒ 该通道当前不可用作消融手段。
- 另登记一项**口径风险**（供上级判断，不作结论）：`D_DOM` 与 `B_render` 在数值上高度重叠（`B_render` ≈ 覆盖 `evt` 的长任务时长，`D_DOM` = 该长任务的后段），**两者不可相加**；R16 若同时汇报这两个分量，需在报告中声明其非独立性。

---

## 7. 三段交接

### (1) 工程过程

1. 读组级契约 `test_reports/r15_5c/CONTRACT.md`（冻结口径 / 写面 / 停手条件）。
2. 逐行读 `f02Probe.ts`、`clusterTerminalFactsStore.ts`、`useClusterTerminalFacts.ts`、`ClusterTreeTrigger.tsx`（render/vm/commit/paint 区段）、`ClusterTreeCanvas.tsx`（属性与 memo/comparator）、`ClusterTreeIso.tsx`/`ClusterTreePanel.tsx`（接线缺失）、`clusterTree.ts`（state/terminated 生成）、`useClusterTreeActions.ts`/`subagentTerminal.ts`（事件来源与同 tick 序列）、`f02OptimizationSwitches.ts`/`terminalFlushSync.ts`/`structureState.ts`（开关默认值）。
3. 读探针 `test_reports/r15/_harness/e14/probe_r15_e14.py` 的观察面（`OBS_MULTI` / `READ_MULTI` / `LONGTASK_*`）与指标定义（`:206-226`），并核对本批实际 argv（`f40/c03/.../cmd.json`）与 `renderer_flags`。
4. 只读复算 21 个 valid 样本的 `D_DOM / evt→commit / commit→t_ui / 覆盖 evt 的 longtask / B_render / D_commit / mut`，得出 §3.1 的恒等式与相关性（**仅事实，不作因果**）。
5. 形成 H1–H5、A–H 消融清单、红归因锚模板与结论边界。

### (2) 交接状态

**未闭合**（三值口径；本叶的闭合判据 = 「机制候选 + 判定方案」已交付，而 D_DOM 归因本身**不属于本叶闭合范围**）。

- 已闭合：§1 代码路径事实；§1.8 的「静态不可判定 + 判定探针」；§3 只读复算；§4 消融清单；§5 锚模板。
- 未闭合：A/B 探针尚未执行（需 L3/L4）；`attr_at_commit` 尚不存在；`seq` 通道仍缺（仪器缺口，已在 §6 登记）。
- 回退点：若 A/B 探针发现「观测点本身错」（如 `commit` 的 tid 归属系统性错误），回到 §1.4/§1.5 重读，不要在错误观测面上继续消融。

### (3) 最终结果

- 产物：`test_reports/r15_5c/ddom_mechanism.md`（本文件）。
- 已证（可复算）：见 §1 全部 file:line；§3.1 的 21/21 恒等式与相关性数字；§3.3 的 `seq` 全 null 及其静态根因；§1.5 的「Canvas `terminalFacts` 生产未接线」；§1.2/§1.3 的「本批走旧 per-hook 路径」。
- 未证（**不得当作结论**）：`t_commit` 那次 commit 是否已含 `data-cluster-terminated`；`D_DOM` 的主体是「属性写晚」还是「回调投递晚」；长任务内部各段（监听链 / Redux / React commit / 其他组件）的占比；`D_DOM` 属产品回归还是污染/仪器放大。

---

## 8. 返回给上级（摘要）

- **产物**：`D:\eureka_agent\test_reports\r15_5c\ddom_mechanism.md`
- **假设一句话**：
  1. **H1**：`commit` 记在 blocks/registry 驱动的第一次 commit（vm 仍 `running`），终态属性在**后续 commit** 才落地（首写锁定 + `useSyncExternalStore` 同步订阅先于 `setFacts`）。
  2. **H2**：`setFacts` 的 flush 被批处理/推到长任务后，`D_DOM` ≈ 等 flush 的时长。
  3. **H3**：属性实际由 registry / `session-terminal` 旁路驱动，与 facts 通路不同步。
  4. **H4**：属性其实在 `t_commit` 那次 commit 已写入，`t_ui` 只是 MutationObserver 回调在长任务末尾投递（21/21 `t_ui` = 覆盖 `evt` 的 longtask 结束，±0.8ms）。
  5. **H5**：mark 归属错误（旧 tid / 另一实例 / 节点 remount）。
- **最推荐先消融 1 个点**：`ClusterTreeTrigger.tsx:1604-1607` 的 `useLayoutEffect` 内、`f02Mark('commit')` **之前**读目标节点 `data-cluster-state`（探针 A）。一行布尔即可把 H4 与 H1/H2/H3 二分；配合纯 CDP 的 `setAttribute` 钩子（探针 B）再给出属性真实写时刻，即可定位「写晚 vs 回调晚」。
- **残余未决**：A/B 探针未执行；`seq` 通道不可用（`f02Probe.ts:58-59`）；`is_terminal_priority` 通道生产未接线；`D_DOM` 与 `B_render` 非独立（不可相加）。
