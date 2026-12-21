# LEAF_A_CODE_AUDIT — GUI/TUI subagent 运行态非幂等 · 代码审计叶（只读）

> 职位：Leaf A（代码审计叶，只读）。不修改产品代码/测试/配置；不重启/杀进程/注入实例。
> 谱系：group lead → Leaf A（与 Leaf B 运行时取证并行、互不依赖）。
> 方法：popper-sword 六步骨架 **仅执行 ①②③**（定标尺 / 布探针 / 证据勘察）；不实施注入、不修复、不做先红后绿。
> 对端性质：coding 域「事件流 → 状态投影 → UI 显示」确定性机制（决策点内部不可直接读出、其一致性声明不可直接采信；已过对端两问）。
> 基准输入（唯一：「直播陈旧 / 刷新正确」）：
> 「委派 subagent 后，偶发 subagent 已返回内容并完成，但 UI 仍显示进行中；刷新后 UI 正确显示已完成。」
> 元纪律：G0-zero-mask-meta-discipline-ritual 已加载（叶子角色路由 `references/leaf.md`）。

---

## 0. 判定口径与证据粒度

- 判定值：`证实` / `证伪` / `当前不可判定`（禁用「可能/疑似」）。
- 证据粒度：`file:line`（最小连续跨度）；行号以本仓 2026-12-10 断面源码为准。
- 本叶只做静态证据；凡需运行时日志/时序量（Leaf B）或桥侧（Python）词表才能定案的，显式标「当前不可判定 + 缺什么」。

---

## 1. 第①步 · 定标尺（幂等不变量）

**不变量**：同一子会话的「运行态投影」在**直播通道**与**刷新/重载通道**必须收敛到同一结论（幂等）。

三选一合格判据（任一条成立即合格；静默永久错误 = FAIL）：
- (a) **自愈收敛**：直播漏终态后，在 N 窗口内自愈（15s 反查 / canonical 探针 / 刷新重建）到正确终态。
- (b) **失败关闭**：漏终态时显式失败并给语义化错误。
- (c) **对账收口**：存在**第二证据源**（刷新/重载重建 = 内核历史真相）把状态对平。

**本场景实测形态**：刷新通道 = 第二证据源（内核/DB 历史）；直播通道陈旧而刷新正确 ⇒ **直播通道未收敛（静默）**。按判据，这是直播通道的 **FAIL** 候选——本叶的职责是定位「直播为什么漏/不收敛」，而非判产品红绿。

**关键基线发现（贯穿全文）**：刷新「正确显示已完成」在多数面**并非**来自「读到 succeeded 终态事实」，而是来自**空注册表 fail-closed 默认值**：
- `SubagentStateRegistry.get()` 对**缺席**会话返回默认 `state:'requested'`（`services/subagent/subagentState.ts:752-756`）；
- `deriveProjections('requested').isRunning = false`（`subagentState.ts:186`）；
- ⇒ 刷新后 registry 为空 ⇒ `projectSubagentState(childId).isRunning === false` ⇒ 委派区/集群树「不显示运行中」。
- 语义=「absent ⇒ 非运行」，而非「present ⇒ succeeded」。这意味着：**直播侧只要不让 registry 收敛到 {succeeded|failed|cancelled|unknown}，就停在 isRunning=true（spawning/running/settling），UI 持续显示进行中；刷新靠『空=非运行』蒙对**。这是本次现象最关键的机制锚。

---

## 2. 第②步 · 布探针（观测面 + 参考通道）

| 观测面 | 采什么 | 参照通道（基线） |
|---|---|---|
| renderer `subagentStateRegistry` 投影 | `project(sid).isRunning/state` | 刷新后空 registry 默认值（absent⇒false）+ 内核历史（`loadAgentSessionMessagesThunk`） |
| messageBlocks `block.status` | SUBAGENT 块 status | Dexie/kernel 历史重建后的块 status |
| `terminalFacts` store | cancelled/failed 事实 | sessionStorage/localStorage 恢复（`hydrateFromSessionStorage`） |
| main `kernelBusyMirror` | busy Set / terminal seq | 内核快照 re-seed（`seedKernelBusyMirrorFrom`） |
| module12 集群树 VM | `stateOfChild` 投影 | terminalFacts + registry + subtreeActivity 快照 |
| TUI event_adapter ViewState | busy / turn_closed / subagent 行 | 桥原始帧流（无回放） |

对照产生信号：GUI 与 TUI 的读源**不同**（见 §3），故存在天然的 GUI≠TUI 分叉观测面。

---

## 3. 第③步 · 证据勘察

### 3.0 现象图谱表（每个「运行态显示面」四元组）

> 列：`面` | `(a) 读哪条状态源` | `(b) 直播路径终态触发点（事件/frame/回调/file:line）` | `(c) 刷新/重载路径（file:line）`

| # | 面 | (a) 状态源 | (b) 直播终态触发点 | (c) 刷新/重载路径 |
|---|---|---|---|---|
| A | **GUI SUBAGENT 消息块（任务卡）** `block.status` | messageBlocks store 的 `block.status`（经 `useDelegatedSubagentBlocks`/`useRunningChildSessions` 交叉） | **自然完成**：`subagent-finish` → `handleSubagentFinish`(`services/messageStreaming/callbacks/subagentCallbacks.ts:1190`) → `settleFinishOnBlock`(:426) → 块 DONE `smartBlockUpdate`(:466) + registry `ingestBlockStatus(...nextStatus)`(:487)。**stop/cascade**：`subagent-terminal` → `handleSubagentTerminal`(`services/subagent/subagentTerminal.ts:457`) → `matched` 扫描(:520-524) → `writeTerminalFrameBlock`+settle(:581/642) | `loadAgentSessionMessagesThunk` 重建内核/DB 历史块（`pages/agents/components/AgentSessionMessages.tsx:618` reattach 内亲调）；`useRunningChildSessions` 写面再 ingest（`hooks/agents/useSubagentRunning.ts:188-237`） |
| B | **左侧委派区**（`Sessions.tsx:208`） | `projectSubagentState(childId).isRunning`（registry 投影）+ `terminalFacts` 压制 | `subscribeSubagentState(bumpIfRunningChanged)`(`hooks/agents/useRunningDelegatedSessions.ts:115`)；`subscribeTerminalFacts`(:117)；反查 `getGovernanceChildStatus`→`ingestMadokaStatus`(:146-180) | reload → `delegatedSessions` 重载（`hooks/agents/useDelegatedSessions.ts:101-112`）；**registry 空 ⇒ 默认 requested ⇒ isRunning=false**（`subagentState.ts:752-756/186`） |
| C | **集群树 module12**（`ClusterTreeTrigger`） | `stateOfChild` = `terminalFacts[id]?.state ?? (registry.has ? project.state : 'unknown')`（`pages/agents/components/ClusterTreeTrigger.tsx:1576-1581`）+ subtreeActivity 覆盖门（`domain/state.ts:259-290`） | `stateTick` 订阅 `subscribeSubagentState`(`ClusterTreeTrigger.tsx:903-904/1319-1320`)；terminalFacts 订阅；`nodeFactsStore`（store-first，**仅 cancelled/failed**，`view/nodeFactsStore.ts:196`） | `delegatedSessions` 重载 + facts `hydrateFromSessionStorage`(`services/subagent/terminalFacts.ts:119-167`) |
| D | **会话列表/标题 busy**（`getSessionRunningState`） | main `kernelBusyMirror`（`src/main/services/agents/services/EurekaAgentService.ts:5174-5192/5782`）经 `probeKernelBusyNearRealTime` | `session.terminal` / terminal-bearing `session.idle` → `applyKernelBusyMirrorEvent`(:5453) → busy=false + per-sid seq 门(:5474-5489) | mount 单发 IPC `getKernelRunningState`（`channels/sessionStreamIpc.ts:683`）；mirror re-seed `seedKernelBusyMirrorFrom`(:5522) |
| E | **输入栏运行指示/终止按钮**（`useTopicRunActive`） | `runIntent ∨ rootAuthoritativeRunning ∨ kernelProbeRunning`（`pages/agents/hooks/useTopicRunActive.ts:287`） | `eureka:cluster-terminal`/`eureka:session-terminal` **仅 cancelled/failed** 清 intent（:257-278，见 :262 守卫）；自然完成靠 authority 2s 轮询 ≥2 连否（:46-48） | mount 探针 `getKernelRunningState`（:15 注） |
| F | **TUI `transcript.rs`「进行{running}」** | **工具态计数**（`tool_state` 非 completed/done/success 即 running），**非**子会话运行态（`modules/模块16_TUI终端面/src/ui/transcript.rs:778-795` 与 :964-985） | 无关子会话态；见 F' 与 F'' | 无（流式，无回放） |
| F' | **TUI 回合 busy（选中会话）** | `ViewState.busy/turn_closed`（`bridge/event_adapter.rs`） | `session.terminal`/`session.idle` → `is_turn_terminal`(:594-616) → `close_turn`(:578-589)；`update_status`(:852-876) | 无（重连即新流） |
| F'' | **TUI 子代理行（子树）** | 桥原始帧 `subagent-start`/`subagent-finish`（`event_adapter.rs:234-237`→`handle_subagent_lifecycle:681-725`） | `subagent-finish` → `surface_child_done_with`(:712-715)；descendant `turn_terminal` → `surface_child_done`(:290-294) | 无（**不消费 `subagent-terminal`**：module16 全仓 grep 该 token 零命中） |

**图谱结论**：
1. **GUI 全部面均以 renderer registry / block.status / kernelBusyMirror 为源**；TUI 以**桥原始帧流**为源。二者读源不同（F 系 vs A–E），这是 GUI≠TUI 分叉的**结构基础**（详见 H6）。
2. **`natural-settle` 终态帧在产线零发射**（见 §3.1）；GUI 自然完成**没有** `subagent-terminal` 权威帧，只能靠 `subagent-finish`（块路径）+ 15s 自愈 + D6 canonical。
3. **TUI「进行{running}」不是子会话运行态**，是工具态计数；不应作为「subagent 运行态非幂等」的独立证据面（避免误立项）。

### 3.1 终止触发点与丢失窗口清单（逐条 file:line）

#### W1 — 自然完成无 `subagent-terminal` 帧（结构性，证实）
- `emitChildTerminalFrame` 的 6 个发射点全部为 **stop-confirmed / cascade-complete**：`EurekaAgentService.ts:7682/7711`（`cause:'stop-confirmed'`）、`:9754/9785/9853/9862`（`cause:'cascade-complete'`）。
- `cause:'natural-settle'` 仅出现在类型联合（`EurekaAgentService.ts:7370`）；**产线 grep `natural-settle` 在 cherry src 零命中**。
- ⇒ 自然完成（人类场景「已返回内容并完成」）**不经过** `subagent-terminal` 权威帧路径；其直播终态只能来自 `subagent-finish`（§3.2 W2）/15s 自愈（W3）/D6 canonical（15s 节流，W5）。任何这些通道的丢失窗口都会让直播停在 running；刷新重建则正确。

#### W2 — `subagent-finish` 路径的丢失/未配对窗口（证实）
- 消费入口：`AgentSessionMessages.tsx` onChunk 特判 raw `subagent-terminal`（`:762-768`）之后，**普通 raw 帧**走 `getOrCreateStream()?.pushChunk`（`:802`）→ 频道流 → `onRawData`（`subagentCallbacks.ts:1206-1215`）→ `subagent-finish` → `handleSubagentFinish`(:1190)。
- **onChunk 按本会话过滤**：`if (event.sessionId !== sessionId) return`（`AgentSessionMessages.tsx:708`）。⇒ 子会话终态/完成帧必须发到**父会话频道**且**父会话 `AgentSessionMessages` 已挂载、其 onChunk 订阅活跃**才可达（与 group lead 基线一致）。
- **未配对即缓冲**：`handleSubagentFinish` 若 `findBlockIdForFinish` 返 null（块未物化 / id 不匹配 / start 先行帧丢失）⇒ `enqueueOrphanFinish`（`subagentCallbacks.ts:1194`），**块不结算、registry 不 ingest**。若后续 start 永不归位 ⇒ 直播停在 WRITING=running；刷新由内核/DB 历史重建 ⇒ done。
- **SSE/无订阅者丢弃**：`emitChildTerminalFrame` 发布后若 `!hasSubscribers && !isDirty` 才 `markDirty`（`EurekaAgentService.ts:7459-7461`）；`subagent-finish` 为独立总线帧，会话无订阅者时丢失（`sessionStreamDelivery` 只做投递，不重放；`channels/sessionStreamDelivery.ts:177-202`）。离开父视图窗口 → 丢帧 → 重入靠 dirty 快照补（但如果未标 dirty 的 subagent-finish 则漏）。
- terminal 专用通道默认 **OFF**：`isTerminalDedicatedChannelEnabled()` 默认 false（`services/subagent/terminalFrameChannel.ts:52-59`），回退 chunk 通道；不影响 finish 路径但影响 terminal 帧时序。

#### W3 — 15s 自愈反查的收敛缺口（部分证实 + 词表当前不可判定）
- 反查节流：`DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS = 15_000`（`useRunningDelegatedSessions.ts:28`）、`SELF_HEAL_LOOKUP_COOLDOWN_MS = 15_000`（`AgentChat.tsx:106`）；Hygiene pass `setInterval(..., SELF_HEAL_LOOKUP_COOLDOWN_MS)`（`AgentChat.tsx:803`）。
- **永锁风险**：`reconciledRef` / `authorityConfirmedRef` 命中即 `continue`（`AgentChat.tsx:541/539`），仅 `isAuthorityReopenEligible` 可重开。
- **只迭代在场集合**：Hygiene 仅遍历 `authorityBlocks`（根主题 ∪ 子视图主题块，`AgentChat.tsx:525`）；委派区仅遍历 `entries`（`useRunningDelegatedSessions.ts:152`）。DB-only 且不入块/entries 的会话无任何反查面。
- **词表缺口（关键）**：`mapMadokaStatus`（两侧镜像）仅覆盖 `running / awaiting_human / succeeded / execution_succeeded / failed / execution_failed`（renderer `services/subagent/subagentState.ts:320-337`；main `channels/subagentState.ts:213-229`）；**不覆盖 `completed`/`done`/`cancelled`/`interrupted`/`execution_cancelled`/`terminal`**。词表外 ⇒ 返 null ⇒ `ingestMadokaStatus` no-op（`subagentState.ts:891-895`）。
- `getGovernanceChildStatus` 的**治理腿**直接透传桥 `data.status`（`EurekaAgentService.ts:5079`），未经词表归一；仅 `data.ok===false` 的 task 类才走 `settleTaskChildFromKernelTruth`（:5066），后者把内核 `completed`→`succeeded`、`error`→`failed`（:6289-6290、6344、6371、6395）。
- ⇒ 若桥对治理子会话返回 `completed`/`cancelled` 等词，自愈**永不落终态**（静默）。**桥实际返回哪些 token = 当前不可判定（需桥侧代码/Leaf B 运行日志）**；代码侧确认「词表不覆盖 + 透传」为风险结构。

#### W4 — `handleSubagentTerminal` 的 `matched=0` 分支（证实「registry 终态但块不写」分叉）
- `matched` = `messageBlocks.entities` 中 `type===SUBAGENT && childSessionId===childSessionId` 的块（`subagentTerminal.ts:519-524`）。
- `matched=0` 时：块循环为空、**无写入**；但 `subagentStateRegistry.settleFromEvidence(...)` 仍执行（`:581/642`）⇒ **registry 落终态、块仍 running**。
- ⇒ 面 B（读 registry）显示 done，面 A（读 block.status）显示 running —— **同一会话两面对立**。
- 触发窗口：帧 `childSessionId`（cherry）与块 `childSessionId` 不一致（id 空间/cherryId vs kernelId）/ 块尚未物化 / 块 `childSessionId=null`。**id 空间错配的实际频率 = 当前不可判定**（需运行取证）；但「块未物化 ⇒ matched=0 ⇒ registry done / block 未写」在代码层**证实**。
- 注：本分支仅存在于 **stop/cascade**（terminal 帧）路径，**不作用于自然完成**；故对人类「自然完成」场景继承性弱，但对「停止后仍显示运行」的子型强。

#### W5 — D6 canonical terminal：已接线但 15s 节流（证伪「未接线」，证实「非实时」）
- 生产 caller **存在**：`probeCanonicalTerminalIngest`（`AgentChat.tsx:275-301`）在 hygiene pass 内 `:554` 调用；`ingestCanonicalTerminal(childSessionId, res.data, at)`（:292）。经 `window.api.agentSessionStream.getKernelSessionState`（F701-a 既有通路）。
- 触发频度：位于冷却门之后（`:545` 之后），即**同块每 15s 一次**；非实时。
- `ingestCanonicalTerminal` fail-closed：要求 `terminal.status==='confirmed' && confirmed===true && integrity==='verified' && source==='kernel'`，且 `reason ∈ {completed,failed,interrupted}`（`subagentState.ts:439-498`）；runId 门拒绝旧 run（`:986-1007`）。
- ⇒ **「D6 未接线」证伪**；「D6 非实时、仅作为 15s 第二直达路径」**证实**。它能解释「稍后（轮询/刷新）收敛」，但不能实时收敛。

#### W6 — `terminalFacts` 仅存 cancelled/failed（结构性不对称，证实）
- 类型：`TerminalFactState = 'cancelled' | 'failed'`（`terminalFacts.ts:19`）；写入闸门要求 state ∈ {cancelled,failed}（`:140`）；`rememberTerminalFact` 仅接收该类型。
- ⇒ **自然完成（succeeded）没有 terminal fact**。面 B / C 对「自然成功」的压制不来自 facts；只来自 registry 投影是否收敛。若 registry 停在 running，facts 不会救它（无 succeeded 事实）；刷新靠「空 registry 默认非运行」（§1）。
- 面 C `nodeFactsStore.applyStoreFirstTerminalFacts` 同样**仅写 cancelled/failed**（`view/nodeFactsStore.ts:196`），succeeded 走既有非 facts 通路。

#### W7 — 集群树 subtreeActivity 覆盖门对「自然成功」缺少 endedAt 锚（部分证实）
- `stateOfChild = runStateFromOwnActivityGuarded(...) ?? staticState`（`ClusterTreeTrigger.tsx:1582-1596`）。
- 覆盖门 `runStateFromOwnActivityGuarded`：仅当 `staticTerminal`（succeeded/failed/cancelled）且 `terminalEndedAt` 非空才以「新 run 证据」压回 running（`domain/state.ts:259-290`）。
- 自然成功无 terminal fact ⇒ `terminalEndedAt=''` ⇒ 走 `if (endedAt === '') return ownState`（:270-271）⇒ **保留 activity 的 running**，直到 2s 轮询快照更新且子树不再含该 run（`useClusterActivity` 2s，`ClusterTreeTrigger.tsx` 语境 + `AUTHORITY_POLL_MS=2000`）。若子树活动快照持续误报 running（或该 child 仍被列为 runningSessionIds），节点可持续 running。

#### W8 — `kernelBusyMirror` 的 seed/seq 窗口（会话列表 busy）
- terminal 处理：`session.terminal`/terminal-bearing `session.idle` → `applyKernelBusyMirrorEvent`（`EurekaAgentService.ts:5453`）→ per-sid terminal seq 单调门（`:5474-5489`）+ terminal id 去重（`:5408-5419`）。
- seed 窗口内到达的增量入 `pendingDeltas` 回放（`:5429-5430`），降低丢终态风险。
- 风险窗：mirror `ready===false` 或 `Date.now()-seededAt > STOP_BUSY_MIRROR_MAX_AGE_MS(1200ms)`（`:5169-5172/5571-5572`）⇒ 回退 coalesced/http；若全局事件流 tap 漏 `session.terminal`（重连跨过）⇒ busy 残留 true。刷新 re-seed from kernel 快照（`seedKernelBusyMirrorFrom:5522`）⇒ 正确。

#### W9 — renderer `projectionNotifyKey` 同投影不 fan-out（终态纠正静默）[次要残差]
- `projectionNotifyKey = isRunning|isTerminal|isBlocked|failureKind`（`subagentState.ts:721-724`）；`apply` 仅当 key 变化才通知（`:810`）。
- ⇒ `unknown → succeeded`、`succeeded → cancelled` 等**同投影终态纠正不触发订阅回调**（都 isRunning=0/isTerminal=1/isBlocked=0/failureKind=''）。
- **不解释核心症状**（核心症状 isRunning=true，running→succeeded 的 key 由 1→0 会 fan-out，`ClusterTreeTrigger` 的 `stateTick` 也确有订阅 `:904`）；但会**掩盖终态之间的纠正**（附加残差，需注意后续修复别被此门吞掉）。

---

## 4. 可证伪假设逐条裁决（H1–H7）

### H1 直播帧丢失（子会话未订阅/SSE 停顿/重连跨过终态）→ **证实（结构性）**
- 证据：自然完成**无** `subagent-terminal` 帧（W1：6 发射点全 stop/cascade；`natural-settle` 产线零发射）；直播终态仅靠 `subagent-finish`（W2，父会话 onChunk 挂载且活跃才可达，`:708`）+ orphan finish 缓冲（`:1194`）+ 15s 自愈。父视图卸载/无订阅者时总线丢帧（`EurekaAgentService.ts:7459-7461`）。
- 结论：自然完成的直播终态通道单一且存在可证丢失窗（未订阅 / orphan / 15s 节流）；刷新重建为第二证据源 ⇒ 直播陈旧 / 刷新正确。**证实**。

### H2 `matched=0`（cherryId vs kernelId 不匹配）→ **部分证实（机制）/ 当前不可判定（频度）**
- 机制证实：`matched=0` 时 registry 仍 settle 但块不写（`subagentTerminal.ts:519-524` + `:581/642`）⇒ 面 A/B 分叉（W4）。
- 场景限定：仅 **stop/cascade 终态帧**路径，不作用于自然完成。
- id 空间错配的**实际是否发生** = 当前不可判定（需运行取证块.childSessionId 与帧.childSessionId 实例对照）。
- 结论：**机制部分证实**（块未物化/未匹配 ⇒ registry done/block running）；**cherry↔kernel 错配频度当前不可判定**。

### H3 自愈反查漏（冷却 / 只迭代 entries / token 词表不覆盖 / 返回 ok=false）→ **证实（词表与节流）**
- 词表不覆盖 `completed/done/cancelled/interrupted`（`subagentState.ts:320-337` + `channels/subagentState.ts:213-229`），治理腿透传桥 `data.status`（`EurekaAgentService.ts:5079`）⇒ 词表外 no-op。**证实（代码侧）**。
- 冷却 15s + `reconciledRef`/`authorityConfirmedRef` 永锁 + 只迭代 `authorityBlocks`/`entries`（W3）。**证实（有界延迟 / 局部永锁）**。
- 桥实际 token 词表 = **当前不可判定**（需桥侧代码 / Leaf B 日志）。

### H4 terminal facts 与 block persist 不对称 → **证实**
- `terminalFacts` 仅存 cancelled/failed（`terminalFacts.ts:19/140`），自然成功无 fact（W6）；`nodeFactsStore` store-first 仅 cancelled/failed（`view/nodeFactsStore.ts:196`）。块侧自然完成有 persist（`subagentCallbacks.ts:469 persistSubagentBlockFinished`）。
- 结论：**证实**。自然成功在面 B/C 的收敛**依赖 registry 投影**而非 facts；registry 停 running 时 facts 不纠，刷新靠空默认。

### H5 React 订阅/选择器/memo 不重算 → **证伪（核心症状）+ 证实（终态纠正残差）**
- `stateTick` 已订阅 `subscribeSubagentState`（`ClusterTreeTrigger.tsx:904/1320`）；`useRunningDelegatedSessions` 订阅 registry+facts（`:115/117`）；`useRunningChildSessions` per-node coalesced（`useSubagentRunning.ts:154-161`）。`running→succeeded` 的 `projectionNotifyKey` 变化（isRunning 1→0）会 fan-out（`subagentState.ts:810`）。
- ⇒ 对「stuck running」核心症状**证伪**（终态转移会通知）。
- 残差证实：`unknown↔succeeded↔cancelled` 同投影不 fan-out（W9），会吞终态纠正；但这不是「显示进行中」的成因。

### H6 TUI 读源不同于 GUI 且不消费终态 → **证实**
- TUI 消费**桥原始帧**（`event_adapter.rs`），**不消费 `subagent-terminal`**（module16 全仓 grep 零命中）；`session.terminal`/`session.idle`→`is_turn_terminal`→`close_turn`（`:594/578`）；`subagent-finish`→`surface_child_done_with`(:712)。
- GUI 消费 renderer registry/block/`kernelBusyMirror`。二者读源不同 ⇒ **结构性可对 TUI 对而 GUI 错（或反之）**。
- `transcript.rs`「进行{running}」= 工具态计数（`:778-795`），**非子会话运行态**（不作为本症状证据）。
- 结论：**证实**（读源不同 + 不消费 terminal 帧）。

### H7 canonical terminal 未接线导致直播缺第二直达路径 → **证伪「未接线」；证实「非实时」**
- `probeCanonicalTerminalIngest` 生产装配在 hygiene pass（`AgentChat.tsx:275/554`）、`ingestCanonicalTerminal` 实调用（`:292`）。**接线存在**。
- 但其触发在 15s 冷却门后（`:545→554`）、且 `ingestCanonicalTerminal` 要求 canonical confirmed 终态（`subagentState.ts:439-498`）。⇒ **并非实时第二直达**，而是 15s 周期第二证据源。
- 结论：**「未接线」证伪**；**「仅 15s 节流，非实时，故不能解释直播实时陈旧」证实**。

---

## 5. 综合归因（代码侧、待 Leaf B 运行核验）

**主因链（自然完成场景，最贴合人类现报）：**
1. 自然完成**不发射** `subagent-terminal`（W1）——权威终态帧只覆盖 stop/cascade。
2. 直播终态唯一实时通道 = `subagent-finish`（W2），其可达性绑定「父会话 `AgentSessionMessages` 挂载 + onChunk 活跃 + 块已配对」；未配对即 orphan 缓冲不结算。
3. 一旦 finish 丢失/未配对，registry 停 `running/settling`（settling 亦 `isRunning=true`），面 A/B/C 持续「进行中」。
4. 自愈（15s）与 D6 canonical（15s）为周期兜底、非实时；且治理腿词表不覆盖 `completed/done/cancelled`（H3/W3）可能使兜底 no-op。
5. 刷新通道重建内核/DB 历史（块 done），且 registry 空 ⇒ 默认非运行（§1）⇒ 「正确显示已完成」。

**次因链（停止后仍运行子型）：**
- `matched=0` ⇒ registry done 但 block 未写 ⇒ 面 A vs B 分叉（W4/H2）。

**GUI≠TUI 分叉：** TUI 以桥原始帧为源、不消费 terminal 帧（H6），故两栈在丢帧窗口表现可不同。

**不属于本立项（避免重复）：**
- `transcript.rs`「进行N」= 工具态计数，非子会话运行态（§3.0 F/W 结论）。

**已知前科区隔：** current-note 2026-12-10「GN-004 返回后 GUI 不显示后续内容、终止才闪出（SSE 停摆）」= **同类残留面**（SSE/总线丢帧导致直播不收敛）；「question 切会话后不可答」= 不同面（question 通道），**不并入**。本审计聚焦「自然完成运行态不收敛」，与 SSE 停摆同源但更具体到「自然完成无 terminal 帧 + finish 单通道」。

---

## 6. 每条结论的证据粒度（供主线程三件套复算）

| 结论 | 证据（最小跨度） | 复算方式 |
|---|---|---|
| 自然完成无 terminal 帧 | `EurekaAgentService.ts:7370,7682,7711,9754,9785,9853,9862` + `natural-settle` 全仓 grep 零命中 | grep `natural-settle` / `cause:` 于 EurekaAgentService.ts |
| 刷新靠空 registry 默认 | `subagentState.ts:752-756,186` | 读 `get()`/`deriveProjections` |
| finish 单通道 + orphan | `subagentCallbacks.ts:1190-1204,426-513`；`AgentSessionMessages.tsx:687,708,802` | 读 onChunk 过滤与 handleSubagentFinish |
| matched=0 分叉 | `subagentTerminal.ts:519-524,581,642` | 读 matched 扫描与 settle |
| 词表缺口 | `subagentState.ts:320-337`；`channels/subagentState.ts:213-229`；`EurekaAgentService.ts:5079` | 比对两镜像 switch 分支 |
| facts 仅 cancelled/failed | `terminalFacts.ts:19,140`；`nodeFactsStore.ts:196` | 读类型与写入闸门 |
| D6 已接线但 15s 节流 | `AgentChat.tsx:275,545,554,803`；`subagentState.ts:439-498` | 读 probe 调用位与冷却门 |
| TUI 不消费 terminal / 进行N=工具态 | `event_adapter.rs:234,594,681,712`；`transcript.rs:778-795` | grep `subagent-terminal` module16；读计数循环 |
| H5 fan-out 正常 / 残差 | `subagentState.ts:721-724,810`；`ClusterTreeTrigger.tsx:904` | 读 notifyKey 与订阅 |

---

## 7. 当前不可判定项（缺什么 → 交 Leaf B / 桥侧）

1. **桥治理 `data.status` 的真实词表**（是否发 `completed/done/cancelled/interrupted`）→ 需桥侧 Python 代码或 Leaf B 抓取 `getGovernanceChildStatus` 原始返回。若桥确实发 `completed`，则 H3 词表缺口即为「自愈兜底失效」直接根因。
2. **自然完成时 `subagent-finish` 帧是否实际到达父会话 + 块是否配对**→ 需 Leaf B 运行日志（onChunk 命中 / orphan finish 计数 [`subagent-finish] orphan` 日志]）。
3. **块.childSessionId 与帧.childSessionId 是否同空间**（H2 matched 实际频度）→ 需运行实例对照 `[F20 terminal frame consumed] matched=0` 日志。
4. **kernelBusyMirror 是否漏 `session.terminal`**→ 需 Leaf B 取 mirror snapshot（`__getKernelBusyMirrorSnapshotForTest`）与内核 seq 对照。

---

## 8. 状态

- 六步骨架：仅 ①②③（定标尺 / 布探针 / 证据勘察）完成；④⑤⑥（注入 / 先红 / 收口）**不在本叶范围**（不修复、不注入）。
- 本叶交付：现象图谱（7 面四元组）+ 丢失窗口 W1–W9 + H1–H7 裁决 + file:line 证据 + 不可判定项。
- 闭合所有权：本叶不宣称全局闭合；运行态红绿与根因定案归 group lead（整合 Leaf B）+ 后续修复单元。
