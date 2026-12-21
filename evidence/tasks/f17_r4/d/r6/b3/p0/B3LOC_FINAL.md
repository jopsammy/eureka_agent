# F17 R7-B3-LOC 最后一枪：`updateOneBlock` 唤醒整片 App 壳的触发点定位

> 执行者：B3-LOC 子会话（probe-only）
> 日期：2026-10-09 02:08 ~ 02:37
> 工作目录：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\`
> 纪律：只动 `b3\`（证据域）；**零产品码改动**；不 commit；slot 0 串行独占；python 经 PowerShell 直调

---

## 0. TL;DR（结论级）

1. **`Notifications` 归属 = antd 库组件**（rc-notification 的 `React.forwardRef(function(props,ref){ useState(configList) ... })`），经 antd `notification.useNotification()` 返回的 **contextHolder** 入树；App 侧仅由 `context/NotificationProvider.tsx` 调用该 hook 并渲染 `{contextHolder}`。**不存在 App 自建 `Notifications`**。B3LOC3 的「唤醒根 = Notifications」实为**最浅的受害者（co-victim）**，而非唤醒者。

2. **增强探针（B3LOC4f）实锤**：一次 `updateOneBlock` = **2 次 React commit**：
   - commit A：`changedSlices=['messageBlocks']`，整壳 `rendered ~2157–2191 / visit ~2449`
   - commit B：`changedSlices=[]`（**零 store 变化**），整壳 `rendered ~1640–1710`
   两次 origin 均为 `Notifications`(depth 25)、`ctxChanges` 均含 **DndContext + PresenceChild**。

3. **关键反转**：整片壳重渲**并非 `updateOneBlock` 独有**——**空闲期**同样以 ~2Hz（实测 ~500ms 一对）发生整片壳重渲，且 `changedSlices=[]`、roots 集合与 synth 时**几乎逐字一致**（含 `AgentSessionMessages / ContentSearch / InputbarToolsProvider` 等）。⇒ **壳重渲是一个常驻的全树重渲基线**；`updateOneBlock` 只是在其上叠加了消息子树。

4. **放大机制已点名**：壳重渲伴随的 **context value 变化**恒为
   `react-dnd DndContext`（depth 48/50）+ `framer-motion PresenceChild`（depth 55/104/58）。
   这两个 context 的消费者**横跨整壳**（标签栏 `Sortable`、agents 侧栏 `DraggableVirtualList/SortableItem`、消息块 `Draggable`）⇒ 任一改动被 context 放大到整壳。

5. **仅靠 probe 无法落到「最初把整树叫醒的那一行 setter」**——需**产品码消融**（见 §6）。按任务边界**停手上报主线程**。

---

## 1. `Notifications` 归属判定

| 项 | 证据 | 判定 |
|---|---|---|
| 定义处 | `node_modules\.pnpm\node_modules\rc-notification\es\Notifications.js`：`var Notifications = React.forwardRef(function (props, ref) {... var [configList, setConfigList] = React.useState([]) ...})` | **库组件**（rc-notification） |
| 消费入口 | `antd@5.27.0/es/notification/useNotification.js`：`Holder`(forwardRef) 内 `const [api, holder] = useRcNotification({...})`，返回 `<Notifications prefixCls style className motion stack renderNotifications .../>`；`notification.useNotification` 即其公开面 | antd `notification.useNotification` 的 contextHolder |
| App 侧包装 | `cherry-studio-v1.9\src\renderer\src\context\NotificationProvider.tsx:24`：`const [api, contextHolder] = notification.useNotification({stack:{threshold:3}, showProgress:true})`；`:66` 渲染 `{contextHolder}` | 仅 wrapper，非自建 Notifications |
| 探针抓到的 origin_props | `keys=[container,ref,prefixCls,motion,maxCount,className,style,onAllRemoved,stack,renderNotifications]`，`changed=[container,motion,className,style,stack]` | 与 antd `Holder` 内联重建的 props 完全吻合 |
| 探针抓到的 owner | `origin_owner.owner_chain = ['fn','NotificationProvider','App']`（`fn` = antd `Holder` 的匿名 render） | 证实经 antd Holder 派生 |

`grep Notifications` 在整个 `src/renderer/src` **无命中**（无 App 自建同名组件）。

**结论**：`Notifications` = antd/rc-notification 库组件；它重渲是**被其 owner（antd `Holder`）重渲**牵动，而 `Holder` 又由 context/props 变化牵动——**不是触发源**。

---

## 2. 探针增强（均在 `b3\` 证据域）

改 `b3_run_one.py::B3_LOC_HOOK`（v2）+ `b3_instrument.py`（dispatch 时间线）：

| 增项 | 作用 |
|---|---|
| `roots` | **渲染根**：本纤维重渲而**父未重渲**者 = 独立唤醒点（订阅者/自身 state/context 消费） |
| `render_list` | 全部重渲纤维 `[name, depth, ownerName]`（前 200），重建唤醒画像 |
| `origin_owner` / `origin_props` | origin 的 `_debugOwner` 链 + memoizedProps 键集与「哪些键值身份变了」 |
| `app_shallow` / `app_list` | 最浅带 `_debugSource` 重渲组件（★本构建 `_debugSource` 全空，见 §6-3，退化为 names+owner） |
| `changedSlices` | 每次 commit 对比 `window.store.getState()`，点名**顶层 slice 身份变化** |
| `ctxChanges` | 扫描所有 `tag10`(Context.Provider)，点名 **value 身份变化的 context**（含 depth / owner / 首个消费者） |
| `lastDisp` / `synthN` | 末条核侧 dispatch（`b3_instrument` 新增 `disp_tl` 时间线）+ 合成提交计数 |
| ring 修正 | commits 由「保留最早 400」改为「保留最近 320」（此前 B3LOC4b 采样窗口漏掉 synth） |

---

## 3. 实测画像（数据源 `runs\B3LOC4f\b3loc.json`，valid 1/1）

`n_total=751`，采样窗口 160 commits **全部** `rendered>300`（即采样窗内**每一次 commit 都是整壳重渲**）。

### 3.1 一次 `updateOneBlock`（synthN=4）的两连 commit

| | n=734（commit A） | n=735（commit B） |
|---|---|---|
| `changedSlices` | `['messageBlocks']` | `[]`（零 store 变化） |
| `rendered / visit` | **2169 / 2449** | **1652 / 2449** |
| origin | `Notifications`(depth 25) | `Notifications`(depth 25) |
| owner | `fn → NotificationProvider → App` | 同 |
| `ctxChanges` | DndContext@48/50、PresenceChild@55/104/58、m@111 | DndContext@48/50、PresenceChild@55/104、m@111 |

### 3.2 空闲拍（synthN=8、`changedSlices=[]`）——与 synth **同构**

| | n=751（纯空闲） |
|---|---|
| `changedSlices` | `[]` |
| `rendered / visit` | **1652 / 2449** |
| origin / ctx | 同上（Notifications + 同组 context） |
| roots | 与 commit B **逐条一致**（且额外含 `AgentSessionMessages`/`ContentSearch`/`InputbarToolsProvider`） |

### 3.3 唤醒根（roots）——App 侧点名（`[name, depth, owner]`）

```
Notifications(25, fn)                            # 库
styled.div(39, HorizontalScrollContainer)        # 标签栏滚动容器
EurekaQuickStartButton(40, TabsContainer)        # 标签栏右端 Eureka 按钮  ← App
WindowControls(39) / MinAppTabsPool(39)          # 标签栏
PresenceChild/AnimatePresence(54) NavbarCenter(54) # 顶栏（framer-motion）
SpawnInstanceButton→Popover(59) / InstanceBadge→Tooltip(59)  # 顶栏实例徽标
DraggableVirtualList(64, Agents) / AddButton(80, Agents)     # agents 侧栏  ← App
AgentChat(53, AgentPage) / AgentSessionMessages(60) / ContentSearch(60)  # 聊天页 ← App
Markdown(113, MainTextBlock) / MessageMenubar(104, MessageItem) / ThinkingBlock(128)
ResourceQuickPanelManager(83, InputbarTools) / InputbarToolsProvider(60)
QuickPhrasesButton→Tooltip/Modal(113)
```

> `p=0, s=1`（props 未变、重渲）是绝大多数 root 的特征 ⇒ 它们是**独立订阅者**（store selector / context / 自身 state），而非父级 props 下传。

### 3.4 context 变化（每次 commit 恒定）

```
owner:DndContext$1   @48  → 消费者 tag10
owner:DndContext$1   @50  → 消费者 SortableContext
owner:PresenceChild  @55  → 消费者 motion.div
owner:PresenceChild  @104 → 消费者 AnimatedBlockWrapper
owner:m (motion.div) @111 → 消费者 ThinkingBlock / MainTextBlock / PlaceholderBlock
owner:PresenceChild  @58  → 仅 messageBlocks commit 额外出现
```

**判读**：`DndContext`(react-dnd v16) 与 `PresenceChild`(framer-motion AnimatePresence) 的 context value **每次 commit 都换身份**；其消费者横跨标签栏/侧栏/消息块 ⇒ 二者是「把局部改动放大成整壳」的**放大器**。

---

## 4. 静态订阅源候选（file:line）

| # | 落点 | 订阅 |
|---|---|---|
| 1 | `src/renderer/src/hooks/useRuntime.ts:5` | `useAppSelector((state) => state.runtime)`（**整 slice**；被 AgentPage/AgentChat/侧栏/useAgents 广泛使用） |
| 2 | `src/renderer/src/hooks/useSettings.ts:44` | `useAppSelector((state) => state.settings)`（**整 slice**） |
| 3 | `src/renderer/src/hooks/useApiServer.ts` | `state.runtime.apiServerRunning / apiServerActualPort / bridgeBaseURL` + `state.settings.apiServer` |
| 4 | `src/renderer/src/hooks/agents/useAgents.ts` | `useRuntime()` + **SWR**（不选 messageBlocks） |
| 5 | `src/renderer/src/hooks/useProvider.ts` | `createSelector(selectProviders, …map(normalizeProvider))`（memo，稳定） |
| 6 | `src/renderer/src/context/NotificationProvider.tsx:24` | antd `notification.useNotification` contextHolder |
| 7 | `src/renderer/src/App.tsx:34-55` | Provider 嵌套：`Provider → QueryClientProvider → StyleSheetManager → ThemeProvider → AntdProvider → NotificationProvider → CodeStyleProvider → PersistGate → {U6AwaitingGlobalMount, TopViewContainer→Router}` |

**重要否证**：`EurekaQuickStartButton` / `Notifications` / agents 侧栏 / 顶栏实例徽标 **均不 select `messageBlocks`**；`changedSlices` 在 messageBlocks commit 上**只显示 `messageBlocks`**（`runtime`/`settings`/`tabs` 均未变）。⇒ 「一次 messageBlocks 更新 → 整壳重渲」**无法由单条 store 订阅解释**。

App 侧重渲根 file:line 映射（供后续消融定位）：

| 组件（root） | 文件 | 备注 |
|---|---|---|
| `EurekaQuickStartButton` | `components/Eureka/EurekaQuickStartButton.tsx:49` | 用于 `components/Tab/TabContainer.tsx:286` |
| `HorizontalScrollContainer` | `components/HorizontalScrollContainer/index.tsx:29` | 标签栏 |
| `MinAppTabsPool` | `components/MinApp/MinAppTabsPool.tsx` | 标签栏 |
| `NavbarCenter` | `components/app/Navbar.tsx:36` | 顶栏 |
| `SpawnInstanceButton` | `pages/agents/components/SpawnInstanceButton.tsx:53` | 顶栏 |
| `InstanceBadge` | `pages/agents/components/InstanceBadge.tsx:85` | 顶栏 |
| `DraggableVirtualList` | `components/DraggableList/virtual-list.tsx:14` | owner = `pages/agents/components/Agents.tsx` |
| `AgentChat` | `pages/agents/AgentChat.tsx:154` | owner = `pages/agents/AgentPage.tsx` |
| `AgentSessionMessages` | `pages/agents/components/AgentSessionMessages.tsx` | 消息渲染主体 |
| `Markdown` | owner = `pages/home/Messages/Blocks/MainTextBlock*` | 目标块 |
| `MessageMenubar` | `pages/home/Messages/MessageMenubar*` | owner = `MessageItem`= `pages/home/Messages/Message.tsx` |
| `Notifications` | `rc-notification/es/Notifications.js` | 库 |

`DndContext$1` = react-dnd；`PresenceChild` = framer-motion AnimatePresence。

---

## 5. 触发链假设

```
updateOneBlock (messageBlocks slice)
   │
   ├─[A] messageBlocks 订阅者重渲（AgentSessionMessages / Markdown / MessageMenubar / ThinkingBlock …）
   │
   └─[常驻全树重渲基线]（~2Hz、changedSlices=[] 也发生；非 updateOneBlock 独有）
          │
          ▼
   沿途 provider 重渲 → context value 换身份
   ├─ react-dnd DndContext  (@48/50) → Sortable(标签栏) / DraggableVirtualList(侧栏) / Draggable(消息) 重渲
   └─ framer-motion PresenceChild (@55/104/58) → motion 消费者重渲
          │
          ▼
   累计 rendered ≈ 1650（基线）/ ≈ 2160（叠加 messageBlocks 消息子树）
   ```
   
`Notifications`(antd) / 标签栏各按钮 / 顶栏徽标 / 侧栏 = **被同一波 context 重渲牵动的 co-victim**，其 `origin` 深度最浅只是「第一个出现的 p||s 变化者」，**不表示它是唤醒源**。

**核心判断**：本工程**缺少 memo / 稳定 `children` 边界**，任意一次 store/context/局部 state 提交都会经 `DndContext` + `PresenceChild` 两个「每次重建 value」的 provider 放大到整壳。`updateOneBlock` 是整壳重渲的**触发者之一**，但整壳重渲的**基线**独立于它存在。

---

## 6. 仍需消融的点（停手上报——需产品码改动，越权）

1. **常驻 ~2Hz 全树重渲的「最初 setter」**：probe 只在 commit 后取树快照，拿不到触发调用的 JS 栈。需消融候选（`useBridgeBaseUrlSync` 4s / `frameBudgetSentinel` 1s / `AgentChat.runHygienePass` 15s / `useU6AwaitingRecovery`·`useU6GovernanceLedgerReconcile` 4s / `delegationAbort` 500ms）或对 `setState`/`dispatch` 加栈打点——**均属产品码/深层插桩**。
2. **为何 `updateOneBlock` 唤醒不 select `messageBlocks` 的组件**：疑为 (a) 上述常驻基线的巧合叠加；或 (b) 某高频 selector 返回新身份（需给 `useAppSelector` 注入 equalityFn 日志，属改产品码）。**消融 DndContext / PresenceChild**（临时替换为稳定 value）可直接判「放大器 vs 触发源」——需改产品码。
3. **`_debugSource` 在本构建全空**（vite/esbuild 的 jsx dev 未写入 `_source`），fiber 侧取不到 file:line；本报告以 **owner 名 + 静态映射**替代（§4 表）。若需 fiber 级 file:line，需改 vite jsx 编译配置（产品码）。
4. `delegationAbort.ts:34 STOP_CONFIRM_POLL_INTERVAL_MS=500` 经静态判读为**按需**（仅在人类中止确证流程内 500ms×10），**非**常驻 idle 源；登记为待排除项。

---

## 7. 器械 / 运行记录 / 证据（如实登记）

**器械改动（全部 `b3\` 证据域，零产品码）**
- `b3_run_one.py`：`B3_LOC_HOOK` 升 v2（roots / render_list / ctxChanges / changedSlices / owner / props diff）；`SYNTH_JS` 加 `t_start`；ring 修正为「最近 320」；reader `slice(-160)`。
- `b3_instrument.py`：新增 `disp_tl` dispatch 时间线（并回读）。
- 事故登记：中途一次 PowerShell `Set-Content` 误以 GBK 读 UTF-8 致 `b3_run_one.py` 编码损坏 → **已用 Write 全量重建 + 去 BOM + `node --check`/`ast.parse` 双校验通过**（未影响任何已产数据）。

**运行记录（slot 0 串行；`--recon ","` `--quiescent-min 90` `--runtime-timeout 480` `--st1b`）**

| tag | 结果 | 备注 |
|---|---|---|
| `B3LOC4` | `ENV-UNOBSERVABLE`（raf 1Hz） | **env 失败，非产品判定**；计数为第 1 次失败 |
| `B3LOC4b` | valid 1/1（rc=0, 51s） | 探针 v2 首采（ring 有缺陷，仅得背景拍） |
| `B3LOC4c` | valid 1/1（42s） | 抓到 synth；发现「2 commit/次 + `changedSlices=[]`」 |
| `B3LOC4d` | valid 1/1（43s） | 加 `changedSlices` 实锤「零 store 变化也整壳重渲」 |
| `B3LOC4e` | valid 1/1（48s） | 加 `ctxChanges`（名缺失，得 depth） |
| `B3LOC4f` | valid 1/1（44s） | 加 ctx 名/owner/消费者 → 点名 DndContext + PresenceChild |

> env 失败累计 **1 次**（≤2 上限，未超）。

**数据文件**：`runs\B3LOC4{b,c,d,e,f}\b3loc.json`（主证据 `B3LOC4f`）；`cpu_profile.json`/`cpu_synth.json` 同目录。

**纪律**：零产品码改动；无 commit；slot 0 独占；输出全程落 `b3\p0\`。
