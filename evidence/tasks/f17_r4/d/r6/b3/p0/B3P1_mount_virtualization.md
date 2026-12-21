# B3-P1 枪6 —— 挂载策略 / DOM 虚拟化现状 + 「挂载面 vs 唤醒面」占比量化

> 2026-10-08 · F17 支线 R7-B3-P1 · **纯静态 + 只读分析**（不改产品码 / 不跑 live / 不占端口）
> 输入 = B3-P0 因果实锤（`B3P0_STATUS.md`）+ B3-P1 归因 v2（`B3P1_DESIGN.md §3ter`）+ 既有 run 存量数据
> 目的：判定「虚拟化属挂载层」与「本次 121ms 属更新层唤醒面」的关系与各自占比，回答「虚拟化能否治本次病」。

---

## 0. 一句话结论（先给）

**消息列表 = 分页全量挂载，无虚拟化**；**虚拟化只落在代码查看器 / 文件树 / 知识库 / 模型列表 / 会话(topic)列表等侧栏**，**从未用于消息流**。
存量数据实测：census 时点 `#messages` 仅 **400 DOM 节点 / 5 个挂载消息项**，而**一次状态提交唤醒 3020 纤维（≈ React root 总纤维 3394 的 89%）**——**挂载面已经很小，121ms 成本几乎全在「更新层唤醒面」**。
⇒ **虚拟化（挂载层）治不了本次病**：它削减的是「页面里活着多少 DOM」，而本病的病灶是「一次 `updateOneBlock` 提交重渲了多少纤维/组件」（主刀仍是 B3 状态道解耦 / 主线程隔离，即 A 方向；C 方向已被 `_b3attr2` CPU profile 否决）。

---

## 1. 挂载策略现状判定：分页全量挂载（**非虚拟化**）

### 1.1 Agent 会话消息列表（本次被测视图）

文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx`

| file:line | 证据 | 判读 |
|---|---|---|
| `:58` | `const AGENT_PAGE_SIZE = 5` | 分页步长 = **5**（按「用户消息 + assistant 回复组」计，非原始条数） |
| `:126` | `const blockEntities = useAppSelector(messageBlocksSelectors.selectEntities)` | **容器级全量订阅块表**（B2 前的扇出根；a1/a2 后已窄化为逻辑面复用，见 §4） |
| `:443-453` | `useEffect` → `paginateMessages(messages, 0, AGENT_PAGE_SIZE)` → `setDisplayMessages(page.messages)` | **首屏挂载 = 末页 5 组消息**（全量渲染，非窗口） |
| `:578-604` | `loadMoreMessages`：`setDisplayMessages((prev) => [...prev, ...page.messages])` | 「上翻加载更多」= **分页 append**（渲染数组**只增不减**） |
| `:617-629` | 自有 `scroll` 监听：`el.scrollTop <= TOP_LOAD_THRESHOLD_PX` → `loadMoreMessages()` | 触顶预取下一页（**非虚拟滚动缩窗**） |
| `:606-612` | `useAutoLoadMore({ itemCount: displayMessages.length, ... })` | 计数驱动加载，非 windowing |
| `:740-747` | `groupedMessages.map(...) => <MessageGroup .../>` | 渲染**当前已挂载的全部组** |
| `:761` | `<MessageAnchorLine messages={displayMessages} />` | 用**全量 displayMessages** 画锚点线（进一步证明全量在册） |

### 1.2 Home 通用消息列表

文件：`.../pages/home/Messages/Messages.tsx`

| file:line | 证据 | 判读 |
|---|---|---|
| `:4` + `config/constant.ts:29` | `import { LOAD_MORE_COUNT }` = **20** | home 分页步长 20 |
| `:93-98` | `paginateMessages(messages, 0, displayCount)` → `setDisplayMessages` | 首屏全量渲染 |
| `:256-272` | `loadMoreMessages`：`[...prev, ...page.messages]` | append 式，只增不减 |
| `:323-348` | `<InfiniteScroll inverse scrollableTarget="messages">` 包 `<MessageGroup>` 列表 | 分页加载（`react-infinite-scroll-component`），**非虚拟化** |

### 1.3 渲染链与分页函数

- `MessageGroup.tsx:305` `{messages.map(renderMessage)}`；`:245` 每条渲染 `<MessageItem>`（`Message.tsx:61` `const MessageItem`）
- `Message.tsx:231` → `MessageContent.tsx:23` → `Blocks/index.tsx:290` `MessageBlockRenderer`
- `utils/messageUtils/pagination.ts:14` `paginateMessages(...)`：按 `userIds ∪ assistantAskIds` 去重计数切片 —— **纯分页，无窗口/无回收**

**判定**：消息列表 = **分页全量挂载**。首屏按步长挂载（agent=5 / home=20），**上翻只 append、从不卸载** ⇒ 长会话（如本 run 基线 196 条）一旦滚到顶，**全部消息组悉数挂载**。**无任何虚拟化窗口**。

---

## 2. 虚拟化真实落点清单（全仓 `@tanstack/react-virtual` / `useVirtualizer` / `VirtualizedRow`）

**结论：全部落在「列表/侧栏/查看器」类组件，消息流零命中。**

| 落点（实现） | file:line | 消费方（真实使用处） |
|---|---|---|
| `CodeViewer.tsx`（`useVirtualizer` + `VirtualizedRow`） | `components/CodeViewer.tsx:7,345,465,501` | 代码查看器逐行渲染 |
| `VirtualList/dynamic.tsx`（`DynamicVirtualList`） | `components/VirtualList/dynamic.tsx:2,202` | `pages/files/FileList.tsx:85`（文件树）、`pages/notes/NotesSidebar.tsx:403`、`pages/translate/TranslateHistory.tsx:172`、`pages/knowledge/items/{KnowledgeFiles:177,KnowledgeNotes:97,KnowledgeUrls:134,KnowledgeSitemaps:103,KnowledgeDirectories:84}.tsx`、`settings/ProviderSettings/ModelList/{ModelListGroup:79,ManageModelsList:143}.tsx` |
| `DraggableList/virtual-list.tsx`（`DraggableVirtualList`） | `components/DraggableList/virtual-list.tsx:11,104` | `settings/ProviderSettings/ProviderList.tsx:395`（provider 列表）、**`pages/home/Tabs/components/Topics.tsx:564`（会话/topic 侧栏列表）** |
| `rc-virtual-list`（第三方虚拟列表） | `pages/knowledge/items/KnowledgeVideos.tsx:13,104` | 知识库视频列表 |

> 注：消费方里的 `Topics.tsx` 是**会话侧栏（topic 列表）**的虚拟化——**不是消息流**。`pages/home/Messages/*`、`pages/agents/*` 两个消息视图 **grep 命中 0**。

---

## 3. 挂载面 / 唤醒面量化表（存量数据）

数据源：
- `runs/B3P0ONC/run_B3P0ONC.json`（唯一带 `st1b_suite` + `st1b_fiber_census` 的 run）
- `runs/B3P0ONC/run_B3P0ONC.json` 的 census `c.*`（合成单提交，`updateOneBlock` 直测）
- `runs/B3ATTR2/cpu_profile.json`（CDP CPU Profiler，`_window=active-from-first-delta`，345.7s / 128.5 万样本）
- 器械口径（生产者源码）：`test_reports/f17_r4/d/d_d_run_arm.py`
  - `dom.nodes` = `document.querySelector('#messages').querySelectorAll('*').length`（`:1020`）
  - `dom.msg_items` = `document.querySelectorAll('#messages [class*="message-"]').length`（`:1021` / `:1245`）
  - `main_fibers` = 该次 commit 内 `rendered` 组件纤维计数之和（`:1069`）
  - `st1b_fiber_census.*` = React root 全树按组件名计数（`:932-976`）

### 3.1 挂载面（census 时点）

| 量 | 值 | 来源 |
|---|---|---|
| `#messages` 内 DOM 节点总数 | **400** | `st1b_suite.dom.nodes` |
| `#messages` 内 `message-*` 元素数 | **52** | `st1b_suite.dom.msg_items`（注意：`[class*="message-"]` 是**类名子串代理**，含 `message-content`/`message-menubar` 等，**≠ 消息条数**） |
| 挂载 `MessageItem` 纤维 | **5** | `st1b_fiber_census.msg_item_total` |
| 挂载 `MessageContent` 纤维 | **5** | `msg_content_total` |
| 挂载 `MessageBlockRenderer` 纤维 | **5** | `mb_total` |
| 挂载 `Markdown` 纤维 | **80** | `md_total` |
| React root 总纤维 | **3394** | `total_fibers` |
| 会话总消息数（run 末会话） | **8** | `end_snap.n`（4 轮 × 2 条；`n_before=196` 为**被播种的基线会话**规模） |
| 分页步长 | **5** | `AGENT_PAGE_SIZE`（`:58`） |
| **挂载 / 总** | **5 / 8 = 62.5%**（基线长会话口径 = 5/196 = 2.6%） | 计算 |

> **关键**：`MessageItem=5` 恰等于分页步长——**首屏只挂 5 组**；其余消息在 store 但不挂 DOM。**若用户上翻，挂载数按 5 递增且永不回收**（§1.1），并非「视口窗口」。

### 3.2 唤醒面（一次 `updateOneBlock` 提交）

| 量 | 值 | 来源 |
|---|---|---|
| **commit 唤醒组件纤维数** | **3020** | `st1b_suite.steps.census.c.main_fibers`（cost 步 plain 500 亦 3020） |
| 唤醒占比 | 3020 / 3394 = **≈89% 全树纤维** | 计算 |
| 重渲 `MessageBlockRenderer` 数（`main_mb`） | **2 条消息**（`round_msg_11b3` + `msg_11b36869c0`） | `census.c.main_mb`（扇出已被 B2 a1/a2 收敛到 2） |
| 合成单提交渲染总时 `main_root_ms` | **55.2 ms**（`main_total`=55.2；`sum_dur`=58.9） | `census.c.main_root_ms` |
| 合成提交突变耗时 `mut_dt` | **89.8 ms** | `census.m.mut_dt` |
| live longtask（提交覆盖，主线程） | p50 **121.0** / p95 154.9 / max 327.0 ms | `_b3p0on_analysis.json` `longtask` |
| `main_comps` Top（唤醒面构成） | `div 334` / `styled.div 204` / `path 189` / **`StableMarkdownSegment 154`** / `CSSVarRegister$1 123` / `DomWrapper$1 112` / `fn 109` / `p 102` / `Markdown 80` / `Trigger·Tooltip·Dropdown…` | `census.c.main_comps` |

### 3.3 CPU Profiler 活跃窗家族占比（`B3ATTR2`，唤醒面定性）

| 家族 | self-time % | 说明 |
|---|---|---|
| native/other | **84.14%** | 含 `(idle)` 42.14（轮间思考静默）+ `(program)` 7.69 + GC 1.36 … |
| other | 12.80% | 余项 |
| **react** | **2.75%** | `exports.createElement` **5.44** / `jsxDEV` **3.11** / `ReactElement` / `react-dom`（分列在 top 与 other） |
| **markdown** | **0.30%** | **可忽略 —— markdown 非主因（推翻 B3P1_DESIGN §3 v1）** |
| 关注点 | `measure` **32.69%** | **react-dom（DEV 构建）逐组件 `performance.measure` 仪表开销**（见 `B3P1_DESIGN §3ter`；confound：生产版应不存在） |
| 关注点 | `measureElement@tanstack_react-virtual` **0.75%** | **虚拟化度量成本存在但极小**（且属其它虚拟列表，非消息流） |
| 关注点 | `findStyles@styled-components` 1.18% / `detectMutations·trackProperties@RTK` 0.55% | 样式重算 / RTK dev 检查 |

Top（`_b3attr2_analysis.json`）：`(idle) 42.14` → `measure 32.69` → `(program) 7.69` → `createElement 5.44` → `jsxDEV 3.11` → `GC 1.36` → `findStyles 1.18` → `measureElement(@tanstack_react-virtual) 0.75`。

### 3.4 占比归因（挂载面 vs 唤醒面）

- **挂载面**：census 时点仅 400 DOM 节点 / 5 项；profiler 中与「挂载」直接相关的虚拟化度量 `measureElement` 仅 **0.75%**，且不属消息流。
- **唤醒面**：单提交唤醒 **3020 纤维（≈89% 全树）**，live 主线程 longtask **p50 121ms**；profiler 非 idle 部分以 **react 渲染（createElement/jsxDEV + react-dom measure）为主**（≈54% 活跃窗），**markdown 0.3%**。
- **判读**：本次 121ms ≈ **唤醒面成本**（单块提交引发的广泛 React 重渲染），**挂载面占比可忽略**。

---

## 4. opencode 对标：「已采纳 / 缺口」

opencode 时间线（`opencode/packages/app/src/pages/session/timeline/`）**两手法并存**：

| 手法 | opencode 落点 | 本仓（cherry eureka 消息流） |
|---|---|---|
| **① 虚拟化（挂载面）** | `message-timeline.tsx:18,416` `createVirtualizer`（`@tanstack/solid-virtual`，`rangeExtractor`+`measureElement`+`overscan`）；`virtual-items.ts:1` `filterVirtualIndexes`（区间约束） | **无**（消息流 grep 0；仅侧栏/查看器有虚拟化，见 §2） |
| **② 行对账 / 增量投影（唤醒面）** | `row-reconciliation.ts:6` `reuseTimelineRows`（`TimelineRow.equals` 命中即**复用上一轮行对象**，`projection.ts:45` 接入）；`timeline-row` keyed 稳定 | **部分采纳**：`AgentSessionMessages.tsx:487-535`（**a2** 群组「逻辑面等值复用」：同 id/位次/role/status/blocks ⇒ 复用上一轮克隆体，保住 `MessageGroup` memo）；`Blocks/index.tsx:295-300`（**a1** 选择器窄化：仅本消息 blocks 变化才触发）。**缺**：无跨组/跨消息的**行级 `equals` 复用**（opencode 的 TimelineRow 粒度） |
| 附：sticky 滚底/锚定、区间 key | `message-timeline.tsx:439 anchorTo:"end"` | 本仓：正值域 prepend 保位 + 贴底跟随（`AgentSessionMessages.tsx:569-667`）——**已等价采纳** |

> 结论：opencode = **虚拟化（挂载）× 行对账（唤醒）双管**；本仓 = **仅「唤醒面」做了局部窄化（a1+a2），「挂载面」整条缺失**。但按 §3 数据，**本病的瓶颈在唤醒面而非挂载面** ⇒ opencode 的**①虚拟化对本病无效**，其**②行对账方向与本仓 a1/a2 同向（本仓已部分采纳）**。

---

## 5. 一句结论：虚拟化与本次 121ms 的关系（能否治本次病）

> **不能。** 虚拟化属**挂载层**，只减少「页面里活着的 DOM/组件数」；而存量实测显示 census 时点挂载面**本已极小**（`#messages` 400 DOM 节点 / 5 挂载消息项 / MessageItem=5），**121ms longtask 来自更新层唤醒面**——一次 `updateOneBlock` 提交唤醒 **3020 纤维（≈89% React root）**，CPU 活跃窗以 **react 重渲染**为主（`createElement/jsxDEV` + react-dom dev `measure` ≈54%），**markdown 仅 0.3%**。
> ⇒ 刀口方向仍是 **A（缩小一次提交的重渲染面 / 主线程隔离 = B3 状态道解耦）**，而非挂载层虚拟化；虚拟化至多优化「上翻长会话」的**静态挂载量**（§1.3 只增不减的隐患），**与本 121ms 病无关**。

---

## 附：证据文件索引

| 件 | 路径 |
|---|---|
| census / fiber 存证 | `test_reports/f17_r4/d/r6/b3/p0/runs/B3P0ONC/run_B3P0ONC.json`（`st1b_suite` / `st1b_fiber_census`） |
| B3-P0 H1 分析 | `test_reports/f17_r4/d/r6/b3/p0/_b3p0on_analysis.json`（longtask p50 121.0） |
| CPU Profiler 家族 | `test_reports/f17_r4/d/r6/b3/p0/runs/B3ATTR2/cpu_profile.json` + `_b3attr2_analysis.json` |
| 器械口径源码 | `test_reports/f17_r4/d/d_d_run_arm.py:932-976`(fiber census) `:1020-1021`(dom) `:1069`(main_fibers) |
| 归因 v2 / 待验 confound | `test_reports/f17_r4/d/r6/b3/p0/B3P1_DESIGN.md §3ter` · `B3P0_STATUS.md §7` |

> 纪律：本任务**只读**（未改任何产品码、未 commit、未跑 dev/live、未占端口）。本报告落在**证据域** `test_reports/**`，非 §4.1 自建资产路径。
