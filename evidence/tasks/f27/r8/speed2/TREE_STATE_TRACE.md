# TREE_STATE_TRACE — 集群树立方体出现时点（静态代码/数据流核对）

> 范围：f27 R8 speed2 静态核对。**未改代码、未跑 live、未重启 dev、未杀核/桥**。
> 时间刻度沿用 `test_reports/f27/r8/R8_SPEED_RESEARCH.md:20-25`：
> T0=UI 发送；T1=委派块 `createdAt`；T2=核 `session.time.created`；T3=cherry `sessions.created_at`；T4=首条 child 文本；T5=终态。
>
> 一句话结论：**立方体（子节点）的数据源是 `delegatedSessions`（DB 行 ∪ 消息流 block），不是 terminal fact，也不是首 token；在“当前回合窗口已知”的正常态下，block-only 条目会被当前回合过滤掉，节点必须等到 DB 行（T3）经 reload 进入 VM 才可见；代码语义上没有把立方体绑定到 T4/T5。**

---

## 1. 立方体 VM 节点由哪个数据源创建，`createdAt` 取谁

### 1.1 装配链

1. 入口/面板的数据源 = `useDelegatedSessions(agentId)`：
   - 面板宿主自己再取一次：`ClusterTreeTrigger.tsx:736-741`（`ClusterTreePanelHost` 内 `useDelegatedSessions(agentId)`）。
   - 合并口径 = DB 直接子（BFS 子树）∪ 当前 topic 的 `SUBAGENT` 消息块：
     `useDelegatedSessions.ts:101-113`；合并实现 `useDelegatedSessions.ts:46-94`。
2. 节点创建 = `buildHostClusterTree`：
   - 只收 `childSessionId` 非空的条目：`ClusterTreeTrigger.tsx:556-581`（过滤在 `:568-570`）。
   - `parentId` 取 **DB 行** `child.parent_session_id`，缺省挂根：`:572`。
   - 状态取状态机/终止事实：`:578-579`（`stateOfChild` 定义在 `:814-819`）。
   - 根节点恒在：`modules/模块12_集群树可视化/dist/index.js:599-606`（root 先注册，不依赖 child）。
3. 关键细节：**block-only 条目也能提供 `childSessionId` 从而进入 VM**（`useDelegatedSessions.ts:68-91`，`child` 为 null 但 `childSessionId` 可非空），因此“数据源”严格说是 **DB 行或 block 任一**；但能否留在**当前树**见 §3 的当前回合过滤。

### 1.2 `createdAt` 的来源（重要）

- VM 节点本身**没有** `createdAt` 字段：节点字段见 `dist/index.js:686-703`（id/parentId/depth/state/displayName/children/terminated/origin… 无时间戳）。
- 详情卡/详情数据源的 `createdAt` = **DB 行** `entry.child?.created_at`，**没有 block 兜底**：
  `ClusterTreeTrigger.tsx:597-638`，取值在 `:633`。
- 当前回合归属（决定是否进当前树）也用 **DB 行** `created_at`：
  `ClusterTreeTrigger.tsx:790-798`（`:796`）。
- `block.createdAt` 只在这些地方被消费，**不决定节点是否存在**：
  - 工时兜底：`ClusterTreeTrigger.tsx:839-858`（`:847`）；
  - 运行态 run 起点证据：`useRunningDelegatedSessions.ts:43-52`；
  - 终止 fact 的 run 起点兜底：`useClusterTerminalFacts.ts:30-61`。
- DB 行的 `created_at` 写于 `registerChildSession` 内 `const now = new Date().toISOString()` 并直接入库：
  `SessionService.ts:733`、`:798`、`:842`（= T3 口径）。
- T2（核 `session.time.created`）在渲染层**没有**被用于节点创建/时间展示；它只在“重放 vs live”判定里被读取：
  `EurekaAgentService.ts:7337-7350`（`isRestoredSubagentStart`）。

**结论（1）**：立方体节点由 `delegatedSessions` 创建（DB 行优先；block-only 也能提供 id 但见 §3 过滤），节点展示/回合归属的 `createdAt` **取 cherry DB 行 `created_at`（T3）**；terminal fact 只改状态，VM 不自造时间。

---

## 2. `subagent-start` 与 child 注册、首 token 的先后

### 2.1 turn 内主路径（父回合活跃；本轮 live 场景）

代码顺序：

1. 归属校验：`EurekaAgentService.ts:1764-1784`。
2. **先 await 登记**：`registerChildSession`：`EurekaAgentService.ts:1799-1819`（调用在 `:1805`，返回 null 直接抛错）。
3. **再 await 一次核反查**（判断 restored）：`EurekaAgentService.ts:1826-1829` → `isRestoredSubagentStart` 内部 `await fetchKernelSession(...)`：`:7337-7350`。
4. **然后才发 start 帧**：`emitChunk({ type:'raw', rawValue:{ type:'subagent-start', ... } })`：`EurekaAgentService.ts:1831-1843`。
5. **最后才建立/启动 child 流转发**：`registerChildRelay` + `startChildStreamBridge`：`:1850-1855`。
6. `emitChunk` 的出口 = aiStream + SessionStreamBus：`:1111-1129`。

因此：

- `subagent-start` **不可能早于** `registerChildSession`（显式 await 后才 emit）。
- 在 turn 路径，**child 文本转发桥晚于 start 帧建立**（1831→1855），所以渲染层不会先看到 child 文本、后看到 start 块。
- 但 `start 帧` 相对 **T3** 之间还夹着一个**核 HTTP 反查**（1826-1829），这是“后台已注册但渲染层还没收到 start/块”的合法延迟段。
- “是否可能晚到首 token”：在**核墙钟**意义上，父会话的 start 事件与 child 的 token 是两条独立事件流，没有跨 lane 顺序保证；且上面登记/反查都是 await，start 帧可能晚于 child 已开始生成。但在**渲染层可观测性**上，turn 路径先把 start 帧入队、之后才接 child 桥，所以用户看到的“块/行”不会由首 token 抢先创建。

### 2.2 relay 路径（无活动 turn；治理/后台 spawn）

- 同样是**先 await 登记**：`EurekaAgentService.ts:3302`。
- 但这里**先**注册 child 转发桥（`:3322-3323`），**后**把 start 帧 publish 到父频道（`:3340-3355`）。
- 含义：若 child 在桥建立后立即出 token，child 侧 chunk 可能先被转发到 **child 自己的 cherry 频道**，而父频道的 start 帧稍后才到；两频道无跨频道顺序保证。根会话视图仍不会因此长出根 topic 的委派块（详见 §3 孙辈）。

**结论（2）**：`subagent-start` 在 child 注册之后；turn 路径中它也在 child 文本桥之前。start 帧可以因 `registerChildSession`（DB）和 `isRestoredSubagentStart`（核 HTTP）两个 await 而晚于“child 已 created/已开始生成”的墙钟时刻，但**立方体节点不依赖首 token**。

---

## 3. 面板/树的刷新触发点、debounce、动画、当前回合过滤

### 3.1 刷新/重建触发点

| # | 触发 | 代码证据 | 影响的层 |
|---|---|---|---|
| 1 | `SUBAGENT_MANIFESTED`（渲染层**建块后**发射） | `subagentCallbacks.ts:1131-1139`；订阅+按 parent 过滤后 `reload()`：`useChildSessions.ts:155-164`；事件名：`EventService.ts:31` | DB 子树（BFS）→ `delegatedSessions` |
| 2 | `DELEGATION_SUBTREE_REFRESH`（AgentChat 卫生反查 running 证据分支，≥15s 节流一次） | 发射：`AgentChat.tsx:429-434`、调用点 `:511`/`:579`；周期驱动 `:683-700`；冷却常量 `:99`；订阅：`useChildSessions.ts:172-181` | 补“孙辈 DB-only 行”的发现面 |
| 3 | hook 挂载 / `activeSessionId` 变化 | `useChildSessions.ts:128-148` | 首次/切会话 reload |
| 4 | window `focus` / `visibilitychange→visible` | `useChildSessions.ts:189-200` | 断连/后台窗口补偿 |
| 5 | Redux `SUBAGENT` 块 selector 变化 | `useDelegatedSubagentBlocks.ts:50-67`（窄订阅 + `shallowEqual`） | block 侧即时进入 `delegatedSessions` |
| 6 | 状态机注册表 `subscribeSubagentState` | `ClusterTreeTrigger.tsx:760-761`（面板宿主 `stateTick`）、`:673`（入口呼吸）；`useRunningDelegatedSessions.ts:81-82` | 重建 VM / 呼吸态 |
| 7 | 终止事实 `subscribeTerminalFacts` | `useClusterTerminalFacts.ts:109-113`；VM 读取 `ClusterTreeTrigger.tsx:753`/`:814-819` | **只改状态/有效 fact 集合**，不新增节点 |
| 8 | 仲裁 `subscribeWindowArbitration` / `subscribeArbitration` | `ClusterTreeTrigger.tsx:711-712`、`:768-770` | 叠加态重算 |
| 9 | 根回合 meta 1s tick（running 时） | `useRootTurnMeta` 调用：`ClusterTreeTrigger.tsx:786-787` | HUD 时间，不创建节点 |

**debounce**：`reload` **没有**防抖/合并——每个事件直接 `void reload()`（`useChildSessions.ts:155-164`、`:172-181`），BFS 内部逐层 `await list(...)`（`:50-98`），多次事件可并发、可乱序返回。15s 只用于“权威反查/子树刷新发射”的冷却（`useRunningDelegatedSessions.ts:28`、`AgentChat.tsx:99`），不是 UI reload 防抖。

### 3.2 当前回合过滤（会隐藏“已存在”的节点）

- `turnPlan` 的 child 输入**只用 DB 行** `created_at`：`ClusterTreeTrigger.tsx:790-798`。
- `planTurnTimeline` 口径：`createdAt` 为空或没有边界 ⇒ `unassigned`；早于首个边界 ⇒ `beforeFirstBoundary`；只有落在**最后一个边界**的才进 `currentChildIds`：
  `dist/index.js:1287-1335`（`:1288` 定义 `currentWindowKnown`；`:1294-1296`；`:1303-1306`；`:1316`；`:1329-1333`）。
- 当前树过滤：`currentWindowKnown` 为真时，**只保留 `currentChildIds`**；带 `childSessionId` 但不在集合里的条目被丢弃（仅无 id 的条目保留）：
  `ClusterTreeTrigger.tsx:800-812`。
- 推论：
  - **block-only 条目**（DB 行尚未 reload 到，`child=null` ⇒ `createdAt=null`）会被判为 `unassigned`，**在窗口已知时被过滤出当前树**；即“块已建”并不保证“立方体可见”。
  - 若 child 的 DB `created_at` 落在上一个 user 边界之前（例如上一回合仍在跑、用户又发了新消息），它同样会从“当前树”过滤掉（进入历史/归档），不是终态语义。
  - `currentWindowKnown=false`（边界缺失/最后边界 `startedAt` 不可解析）时 `allowedChildKey='*'`，此时 block-only 条目可以立即成节点（这就是 T1 可早于 T3 的唯一常见分支）。

### 3.3 动画（不决定存在性，影响“看见”的感知）

- 新节点 `growth` 700ms 入场高亮：`ClusterTreeCanvas.tsx:117-118`、`:388-408`、渲染 `:1076-1099`；`data-cluster-growth`/`data-cluster-fresh` 由 `:233-235` 暴露。
- 立方体状态入场/沉降动画 620/500/420ms：`CubeNode.tsx:602-610`（`riseIn`/`settleIn`/`settleDown`）。
- 早态视觉很淡：`requested` fill-opacity 0.2、`unknown` 0.28、`spawning` 0.55、其余 1：`CubeNode.tsx:152-158`。
- 相机 fit 在布局后 `useLayoutEffect` 执行：`ClusterTreeCanvas.tsx:448-450`。

**结论（3）**：树的重建触发面多、无 debounce；**当前回合过滤是“节点已到数据源但不显示”的第一嫌疑**；动画只影响出现后的观感，不延迟数据存在。

---

## 4. “后台注册成功” → “立方体可见”的延迟清单

按链路顺序（每段都可能叠加）：

1. **登记 DB 写入**：`registerChildSession` 内查重 + 父查询 + insert，`created_at=now`：`SessionService.ts:747-844`（T3 落点）。
2. **restored 判定核反查**：turn 路径 `await fetchKernelSession...`：`EurekaAgentService.ts:1826-1829`、`:7337-7350`；失败/超时也 `false`（fail-closed），但**这段时间 start 帧尚未 emit**。
3. **start 帧投递**：`emitChunk` → aiStream/SSE 或 SessionStreamBus：`EurekaAgentService.ts:1111-1129`、`:1831-1843`；渲染层适配器消费后进入 `handleSubagentStart`。
4. **建块（T1）**：`createSubagentBlock` 的 `createdAt` = 渲染层 `new Date()`：`create.ts:347-375`（`:357`、`:367`）；块落 store 后 Dexie 异步落库：`subagentCallbacks.ts:1022-1090`（persist 调用 `:1071`/`:1089`，实现 `:277-294`）。
5. **`SUBAGENT_MANIFESTED` 发射**：同函数尾部 `subagentCallbacks.ts:1131-1139`（**在块创建之后**）。
6. **DB 子树 reload（BFS）**：`useChildSessions.ts:128-148`；每层一次 `await listChildSessions`（`:50-98`，`list` 调用 `:134-136`）。这是纯 IPC/DB 往返，无缓存、无防抖；多层树按层串行累加。
7. **当前回合过滤**：`currentWindowKnown=true` 时 block-only 不入树，必须等 DB 行并映射到 `currentChildIds`：`ClusterTreeTrigger.tsx:790-812`。
8. **面板打开/冷启动**：面板只在 `open` 时挂载：`ClusterTreeTrigger.tsx:688`、`:723-729`；面板宿主用自己的 `useDelegatedSessions`（`:736-741`），**不共享入口 hook 已加载的 state**，所以打开面板会重新走一次空初始态 → mount reload（`useChildSessions.ts:146-148`）。块侧数据仍在 Redux，可即时；DB-only 节点要等 BFS。
9. **React 渲染/布局**：`vm` 重建 `ClusterTreeTrigger.tsx:872-895` → `layoutClusterTree` `:931` → `ClusterTreeCanvas` `sceneNodes` `ClusterTreeCanvas.tsx:376-383` → `IsoNode` `:1076-1099`。
10. **视觉动画/淡态**：growth 700ms、`riseIn` 620ms、早态 opacity 0.2/0.28（见 §3.3）。
11. **孙辈特有**：根会话 topic 通常**没有**孙辈的 `SUBAGENT` 块（relay 把 start 投到 child 自己的 cherry 频道：`EurekaAgentService.ts:3322-3355`），所以根树只能靠 DB BFS 发现；触发面 = `DELEGATION_SUBTREE_REFRESH`（≥15s 节流：`AgentChat.tsx:99`、`:429-434`）或 focus/visibility（`useChildSessions.ts:189-200`）或面板重开。**这是最容易被感知成“很久才出现”的合法延迟。**

---

## 5. 明确结论

### 5.1 应在 T2/T3 的哪一点？

- **T2（核会话创建）在渲染层没有可见产物**：没有任何节点/行从 `session.time.created` 派生（T2 只在 `isRestoredSubagentStart` 用于重放判定：`EurekaAgentService.ts:7337-7350`）。所以“立方体应绑 T2”在代码上不成立。
- **T3（cherry DB 行 `created_at`）才是立方体的结构锚点**：
  - DB 行在 `subagent-start` 帧发出**之前**写入（`EurekaAgentService.ts:1805` → `:1831`）；
  - 节点归属/详情时间取 DB `created_at`（`ClusterTreeTrigger.tsx:633`、`:796`）；
  - 当前回合窗口已知时，block-only 条目被过滤，必须等 DB 行经 reload 进入 VM（`ClusterTreeTrigger.tsx:800-812`）。
  - 因此正常态下：**立方体可见 ≈ T3 + reload 触发 + BFS 往返 + React render**；通常 reload 触发器就是 T1 建块后的 `SUBAGENT_MANIFESTED`，所以实际是 **max(T3, T1)+manifest/BFS**，而不是 T2。
- **不应绑 T4（首条 child 文本）**：首 token 只更新子会话内容/可能的状态，不参与 `delegatedSessions` 成员资格；child 文本桥在 turn 路径中甚至晚于 start 帧建立（`EurekaAgentService.ts:1831-1855`）。
- **不应绑 T5（终态）**：terminal fact 只在 `stateOfChild`/running 计数/详情中生效（`ClusterTreeTrigger.tsx:753`、`:814-819`；`useClusterTerminalFacts.ts:179-186`），**不会创建节点**；`useChildSessions` 的 reload 触发面里也**没有终态事件**（`useChildSessions.ts:155-200`）。代码上不存在“终态才长立方体”的路径。

### 5.2 若用户实际看到 T5，最可能是哪一段延迟？

按可能性排序（静态证据支持）：

1. **面板当时未打开 / 打开得晚**：立方体只在面板 `open` 时挂载（`ClusterTreeTrigger.tsx:723-729`）；入口只显示呼吸点。用户在结束时才开面板，自然“看到 T5”。
2. **面板打开后的冷启动 BFS + 当前回合过滤**：面板宿主不共享入口 hook 的数据（`:736-741`），初始 `childSessions=[]`；block-only 条目因 `createdAt=null` 被当前回合过滤（`:790-812`），必须等 `listChildSessions` 返回 DB 行。IPC/DB 慢或 BFS 多层时，延迟会被放大。
3. **DB-only（尤其孙辈）没有根 topic block，只能等 15s 节流的子树刷新**：`DELEGATION_SUBTREE_REFRESH` 冷却 15s（`AgentChat.tsx:99`、`:429-434`），且只在卫生反查出现 running 证据时发射（`:556-579`）；否则要等 focus/visibility（`useChildSessions.ts:189-200`）或重开面板。跑得短的子会话可能直到结束附近才被这一拍扫到。
4. **start 帧自身被前置 await 拖后**：`registerChildSession`（DB）+ `isRestoredSubagentStart`（核 HTTP）都在 `emitChunk` 之前（`EurekaAgentService.ts:1805-1829`）；核忙/反查慢会推迟建块，从而推迟 `SUBAGENT_MANIFESTED` 与 BFS。
5. **感知层**：早态视觉过淡（requested 0.2 / unknown 0.28 / spawning 0.55，`CubeNode.tsx:152-158`）或 700ms growth 动画，用户可能把“状态变实”误记为“刚出现”。

**但要强调**：以上 1–3 都是“节点数据已/未到达渲染层”的时机问题；**终态本身不能解释立方体出现**。若观测确实是“节点在 T5 才第一次进入 VM”，则应优先排查：面板是否在此之前关闭、`SUBAGENT_MANIFESTED` 是否被 parent 过滤/错过、以及该 child 是否为无根 topic block 的孙辈（只能等 15s 刷新）。这需要 live 时间戳/DOM 快照才能定案。

---

## 6. 不可判定项（本次静态核对无法坐实）

1. 用户所说的“看到 T5”具体指哪一次观测、cube 是根节点还是某个 child（无原始时间戳/DOM 证据）。
2. 该 child 是直接子还是孙辈（孙辈没有根 topic block，走 15s 刷新；直接子有 MANIFESTED 快路径）。
3. 观测时面板是否已经打开、打开了多久（`open` 是渲染前置条件）。
4. 观测时 `currentWindowKnown` 是否为真（依赖 user 消息是否已进 store；决定 block-only 是否被过滤）。
5. 本轮 `listChildSessions` IPC/DB 的实际往返时延与 BFS 层数。
6. `isRestoredSubagentStart` 的核反查（HTTP）实际耗时。
7. `SUBAGENT_MANIFESTED` 是否实际发射/被订阅到（无该轮日志）。
8. 视觉上“看见”的阈值（早态 opacity/动画）无法从代码推断人类感知时点。

---

## 7. 任务标识

- `task_id`: **当前子会话不可自述**（按 `rules-7`，`task_id` 由拉起方从 `task` 工具返回结果捕获并回填；本会话结果中无可用自报值）。
- 交付物：本文件 `test_reports/f27/r8/speed2/TREE_STATE_TRACE.md`。
- 未执行：代码修改 / live / dev 重启 / 核桥操作。
