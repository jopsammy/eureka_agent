# B3-P1 刀口设计（草案 v0，待 B3-P1 归因轮定案）

> 2026-10-08 · 输入 = B3-P0 因果实锤（`B3P0_STATUS.md`）+ St1b 归因链（pre-a2）+ 源码落点
> 状态：**设计进行中**；主刀定案依赖「精确归因」（见 §4，st1b 轮 live 两次未成）

## 1. 输入（已确立）

1. **因果实锤（B3-P0）**：状态提交（`messageBlocks/updateOneBlock` 派发）→ 同步派发仅 **4ms**，但随后调度执行的 **React 渲染/提交 = ~121ms longtask**（139/139 提交均覆盖）；该 longtask 顶掉显示道帧拍（跨-uob 帧间隙 **127ms** vs 无-uob **8.1ms**）。显示道无提交时 8.1ms（≈120Hz，健康）。
2. **重渲染链（St1b，pre-a2；B2 已落 a1 窄化 + a2 克隆复用）**：`updateOneBlock` → `entities` 新引用 → 容器 `AgentSessionMessages:126` 全量订阅 → `messageHasVisibleContent`（deps `[blockEntities]`）→ `groupedMessages` useMemo 重算 → 曾致**全部挂载消息**重渲染（a2 后逻辑面复用应已收敛）；`MessageBlockRenderer` 自订阅（`Blocks/index.tsx:295-300`，a1 窄化 = 仅本消息块变化触发）。
3. **显示道已接管**：`fastLane` 到达即直写（fastTail，0.1~1ms）；`Markdown` 有段 memo + 直写归属。
4. **未闭合（归因缺口）**：121ms 精确落点（容器 O(N) / 流式块 Markdown / AnimatePresence-motion / 次生提交）——**未确证**。

## 2. 候选刀口（机制 / 落点 / 红先证 / 误伤面）

| # | 候选 | 机制 | 落点（file:line） | 红先证 | 误伤面 |
|---|---|---|---|---|---|
| **A** | **主线程隔离** | 提交引发的 React 重渲染降级为**可被显示帧抢占**的过渡更新（或对显示道接管块抑制重渲染） | `Blocks/index.tsx:290-300`（MB 选择器等价面）/ `MainTextBlock.tsx:58` / `Markdown.tsx`（laneOwned 判据 :170/:228-238） | 注入突发 → 提交 longtask 应 ≥100ms（红）；修复后应 ≪ | 收敛点须仍全量渲染（status→success）；laneOwned 误判 → 显示不回退（等价护栏） |
| **B** | 显示道不依赖 rAF | 显示写入走非 rAF 路径 | `fastTail.ts`/`fastLane.ts` | — | **不适用**：单主线程，提交长任务同样阻塞任何 JS 路径（B3-P0 已证） |
| **C** | **降提交成本** | 把每次提交压进帧预算：流式期对 lane-owned 块**跳过 markdown 重解析/降低渲染面** | `Markdown.tsx:301-337`（displayedContent 段）/ `MainTextBlock.tsx` | 注入突变 → DOM 突变数/耗时（St1b 口径 600 vs 36） | 结构变化须触发重同步（既有 §3.3）；否则显示与全量重解析不等价 |
| **D** | 提交与直写互不阻塞的调度 | 提交的 rAF 让位显示 / 时间片分段 | `messageThunk.ts:723-740`（`commitBlockUpdateToStore` 的 rAF） | 提交 rAF 延后 → 显示间隙应降 | 语义不变（仅时序）；但提交仍 121ms，只是移动位置——**不降总量** |

## 3. 归因结果（st1b-C，2026-10-08）—— 主因 = 流式块 Markdown 重解析

> 数据源：`runs/B3P0ONC/run_B3P0ONC.json` 的 `st1b_suite`（4/4 轮有帧；suite 用**合成 dispatch** `updateOneBlock` 直测提交成本）。

| 观测量 | 值 | 判读 |
|---|---|---|
| 合成提交 `main_root_ms`（目标消息 commit 渲染总时） | **52.4ms**（md plain6000）；`census` mut_dt 89.8 | 单提交渲染 ≈50~90ms（与 B3-P0 longtask 121ms 同量级） |
| `main_dur` / `main_self_top` 头部 | `div` / **Markdown（self-time 头部）** | **Markdown 系为 self-time 头部** |
| `md` 步：plain6000 vs markdown-heavy（`seg_ablation on`） | mut_dt **95.7 vs 178.2**；muts **36 vs 279** | **markdown 复杂度 = 主成本放大器**（重 markdown DOM 写入 ~8×） |
| `main_mb`（重渲染 MB） | **2 个**（目标消息 + round 消息）；目标 MB `schg=1`（自订阅） | **扇出已被 a1/a2 收敛**（非全消息扇出；ST1b pre-a2 的 4/4 全扇出已消除） |
| `idle_churn`（无操作 8s） | 33 commits，root **0.3ms** | 空转提交廉价 ⇒ 52ms 是**目标块渲染**，非 chrome |
| `main_fibers` | 2837 | 目标消息 commit 内纤维量级大（markdown 子树） |

**归因结论（初步，合成口径）**：主成本 = **目标流式块的 Markdown 重解析/重渲染**（markdown 越重越贵）。扇出已被 B2（a1+a2）收敛，**非容器扇出**。

**live vs 合成差异登记**：live longtask 121ms > 合成 52ms——疑因 live 期 markdown 上下文使 lane 直写回落（`tailNodeWritable` 在 `strong/code/li/heading` 内为假 ⇒ `setDisplayedContent` ⇒ React 重解析）。登记为 B3-P1 待验点（直写命中率 vs markdown 结构）。

## 3ter. 归因 v2（CPU Profiler 活跃窗，2026-10-08）—— **推翻 v1：markdown 不是主因**

> 数据源：`runs/B3ATTR2/cpu_profile.json`（`_window=active-from-first-delta`，采样窗 345.7s / 128 万样本；b3_run_one 并行 CDP Profiler，只在首个 text-delta 后采样）。分析器 = `b3_attr_analyze.py`。

| 项 | self-time 占比 | 说明 |
|---|---|---|
| `(idle)` | 42.1% | 活跃窗内仍含轮间静默（模型思考期） |
| **`measure`（native，scriptId 0）** | **32.7%（113s）** | **调用链 = `logComponentTrigger@react-dom(dev):2457` → `recursivelyTraversePassiveUnmountEffects` → `commitPassiveUnmountOnFiber`** —— **react-dom（dev 构建）为每个被触发组件做 `performance.measure` 的仪表开销** |
| `exports.createElement` / `jsxDEV` / `jsx` / `ReactElement`（react, 各文件） | **~8.5%** | React 元素创建（树面大） |
| `findStyles@styled-components(dynamicCSS)` | 1.18% | 样式重算 |
| `measureElement@tanstack_react-virtual` | 0.75% | 虚拟化度量 |
| `detectMutations/trackProperties@reduxjs_toolkit` | 0.55% | RTK dev immutability 检查 |
| **markdown 系（remark/rehype/micromark/…）** | **0.30%** | **可忽略 —— 推翻 §3 v1** |

**v2 结论**：一次状态提交的主线程成本 = **广泛 React 重渲染**（大量组件重渲/卸载遍历 → `createElement/jsx` + **react-dom dev 仪表 `measure`**），**不是** markdown 重解析（0.3%）。⇒ 刀口方向 **回到 A（主线程隔离 = 缩小提交的重渲染面）**，**C（降 markdown 成本）被否决**。

**v1 误判更正**：§3 v1 依据 st1b `main_self_top`（Markdown 73.4）判「markdown 为主」——**单位误读**（该值是 µs 级，73.4µs=0.07ms；真正的子树量级在 `main_dur` 的 `div/tag10`）。原文保真留档。

**待闭合（confound，重要）**：`measure` 33% 是 **react-dom DEV 构建的仪表**（`logComponentTrigger`），**生产打包版应不存在**。⇒ 需区分「dev 开销 vs 产品逻辑」：本次 crown 全部在 dev 构建上测（含此开销）。**登记 B3-P1 待办**：a) 量化 dev 仪表占比（对照 production build / 关 dev perf track）；b) 该 33% 若确为 dev-only，则「产品真实成本」远低于 121ms——影响刀口优先级判断（须人类裁决是否改测 prod 口径）。

**lane 直写口径**：全局 `fastlane_stats` = publishes 3594 → deliveries 635（coalesced 2959 / 82%，maxDelivery 4.2ms）⇒ **lane 的 rAF flush 被提交大量吞并/饿死**；per-instance `__f17_fasttail`/`__f17_fastlane_view` 暴露的是**最后挂载实例**（多为 idle 侧栏 Markdown），**不可作流式块归因**（登记器械缺口）。

## 3bis. 初步判断（待归因确认）

- **B 否决**（B3-P0 已证：单线程物理限制）。
- **D 非主刀**（不降总量）。
- **A ∥ C 为主刀候选**：核心 = **利用「显示道已接管视觉」事实，让状态提交在流式期不触发昂贵的 React 内容渲染**，收敛点再全量对齐。
  - 若归因 = **流式块 Markdown/块渲染**为主 → 主刀 = A（MB 等价面忽略 lane-owned 流式块的内容变化）+ C（抑制 markdown 重解析）。
  - 若归因 = **容器 O(N) 扇出**为主 → 主刀 = 容器订阅窄化（`AgentSessionMessages:126` 只订阅结构，不订阅内容）。

## 3quinquies. 六枪钉死结论（2026-10-08；live 串行组 + 静态并行组）

> 证据：`B3P1_live.md`（枪1~4）+ `B3P1_mount_virtualization.md`（枪6）+ 本档 §3ter（枪5 静态）。

| 枪 | 结果 | 判读 |
|---|---|---|
| 1 measure 计数 | `measure_n=246,033` / `uob=375` ⇒ **≈656 次/提交**（≈72/delta） | dev 仪表量**巨大** |
| 2 消融（measure→no-op） | ON longtask p50 192/p95 262 → **no-op 150/165**（n=6，降 ~22~37%）；**未塌** | measure = **显著加法项，非唯一杠杆**；样本稀疏 ⇒ 正式「当前不可判定」；器械缺陷（首次桩未生效）已修 |
| 3 单提交 profile（去 churn） | 非 idle = React 元素创建 `createElement`3.4%/`jsxDEV`1.9% + GC 2.5% + styled `findStyles`1.3% + `rtk detectMutations`；**markdown 0.15%** | 组成 = 元素创建/渲染，**markdown 排除** |
| 4 唤醒面 | 一次提交 **`main_mb=2`**（块级扇出已收敛）但 **`main_fibers≈2684~3020（≈89% 全树）`**、`main_root_ms≈55~58` | 唤醒发生在**应用/容器级**，非块级 |
| 5 dev/prod（静态） | `logComponentTrigger`/`performance.measure` 仅 `react-dom-client.development.js`；production 缺失；`supportsUserTiming` 在 Chrome **恒 true** | **dev-only**（非 harness 造成） |
| 6 挂载/虚拟化 | 消息列表 = **分页全量挂载**（`AGENT_PAGE_SIZE=5`/`LOAD_MORE_COUNT=20`，只增不减）；虚拟化**全在侧栏/查看器**，消息流**零命中**；挂载面小（400 节点/5 项） | **虚拟化不治本次病**（挂载层另一桩欠账） |

### 钉死（最终）
1. **本次 121ms 的真杠杆 = 更新层「唤醒面」**：一次块更新唤醒 **~89% 全树（~3000 纤维）**（本应只唤醒目标块）—— **订阅扇出在应用/容器级**（`main_mb=2` 证明已非块级）。
2. **`measure`（dev 仪表，656/提交）是 dev-only 放大器**（~22~37% 且未塌），**prod 不存在** ⇒ 非 prod 杠杆；但拉高了我们 dev 口径的数字（**crown 在 dev 上测，含此开销**——登记供人类裁决是否改 prod 口径）。
3. **markdown 排除**（0.15~0.3%）；**虚拟化排除**（挂载层无关）。
4. ⇒ **刀口 = A（主线程隔离 / 唤醒面收窄）**：定位「一次块更新即触发全树重渲」的**高层订阅**并窄化（gated + 红先证）。**C 否决；虚拟化另立项（长会话挂载层）。**

## 3sexies. 定位结果（B3-LOC，2026-10-08）—— 点名「谁把整树叫醒」

> 器械：`b3_run_one.py` 的 `B3_LOC_HOOK`（react DevTools 钩子，document-start 注入；按 commit 抓「最浅的真·重渲组件（props/state 变化者）+ 祖先链 + `_debugSource`」）；数据 `runs/B3LOC3/b3loc.json`；分析 `b3_loc_analyze.py`。合成单提交（8 次 `updateOneBlock`），无 churn。

- **渲染根 = `Notifications`（depth 25，`pchg=1` + `schg=1`；`elementType=Notifications`；`_debugSource=None` ⇒ provider/库组件）**。祖先链 = `fn → tag10 → NotificationProvider → … → LocaleProvider → MotionWrapper → ProviderChildren → ConfigProvider → AntdProvider → ThemeProvider` ⇒ **位于 antd/App provider 栈的「App 内容根」**（`App.tsx:34-55` 的 provider 嵌套）。
- **级联 = rendered 1282 / visit 1961（≈56% 树）**，且**明确含整个会话侧栏**：`Sortable(45) → DndContext(46) → SortableContext(51) → SortableItem(55) → ItemRenderer(56) → House(67)` = 拖拽 topic 列表（`home/Tabs/.../Topics`）。⇒ **一次「块内容更新」把 App 壳 + 整个侧栏都重渲了**（与块内容毫无关系）。
- **解开存疑**：`visit`(1961)=树大小、`rendered`(1282)=真重渲 ⇒ 先前「~3000/89% 全树」= **树大小**；**真实重渲范围 = 56%**。
- **排除**：消息容器 `AgentSessionMessages`（非渲染根）、块级扇出（`main_mb=2`）。病在**更上面的 App 壳/Provider 层**。
- **未完全钉死**：触发根自身 **props 且 state 均变**（`Notifications`/`NotificationProvider` 层），但其 `_debugSource` 缺失（库/provider 组件），**具体「哪一行订阅把这一层叫醒」还差一枪**（候选：该 provider 层消费的 context/store 变化；或 provider 内 `notification.useNotification` 的 context 值不稳定导致整壳重渲）。

## 3septies. 最后一枪定位（B3LOC_FINAL，2026-10-09）—— 反转：整壳重渲是常驻基线 + Dnd/motion 放大器

> 详 = `B3LOC_FINAL.md`；证据 = `runs/B3LOC4f/b3loc.json`。

1. **`Notifications` = antd/rc-notification 库组件（受害者，非源）**——它重渲是被其 owner antd `Holder`（`NotificationProvider.tsx:24` 调用 `notification.useNotification`）牵动。
2. **反转**：整壳重渲**非 `updateOneBlock` 独有**——**空闲期亦以 ~2Hz（~500ms 一对）整壳重渲**，且 `changedSlices=[]`（零 store 变化），roots 集合与合成提交时**逐条同构**（含 `AgentSessionMessages/ContentSearch/InputbarToolsProvider`）。⇒ **整壳重渲是常驻全树基线**；`updateOneBlock` 只在其上叠加消息子树（commit A `changedSlices=['messageBlocks']` rendered≈2169；commit B `changedSlices=[]` rendered≈1652）。
3. **放大器已点名**：每次 commit 恒有 **`react-dnd DndContext`(@48/50) + `framer-motion PresenceChild`(@55/104/58) 的 context value 换身份**，消费者横跨标签栏 `Sortable` / 侧栏 `DraggableVirtualList` / 消息块 `Draggable` ⇒ 局部改动被放大成整壳。
4. **App 侧重渲根已点名 + file:line**（`EurekaQuickStartButton`/`NavbarCenter`/`SpawnInstanceButton`/`InstanceBadge`/`DraggableVirtualList`(Agents)/`AgentChat`/`AgentSessionMessages`/`Markdown`/`MessageMenubar`…，多 `p=0,s=1` 独立订阅）。**静态否证**：这些均**不** select `messageBlocks`，且 messageBlocks commit 上 `runtime/settings/tabs` 均未变 ⇒ 单条订阅无法解释。
5. **未落行**：常驻 ~2Hz 基线的**最初 setter**（probe 取不到调用栈）与「放大器 vs 触发源」的判定 —— **需产品码消融**（稳定 `DndContext`/`PresenceChild` 的 value；或对 `setState`/`dispatch` 加栈打点）。器械 `_debugSource` 本构建全空（vite jsx dev 未写），fiber 级 file:line 取不到，用 owner+静态映射替代。

## 3octies. 消融三枪定论（可靠度量，2026-10-09）—— 反转收敛：**无整壳基线；成本 = 消息子树渲染 + dev 仪表**

> 证据 = `runs/B3R7_FINAL_DECOMP.json` + `B3ABL_FINAL.md`（③④⑤⑥）；变更档 `20261009_模块0_F17R7B3第三枪NotificationProvider消融.md`。

**可靠度量**（弃用被证不可靠的 `rendered`；改用 **commit 速率**（`onCommitFiberRoot` 次数/s）+ **每 commit longtask**）：

| 度量 | 值 | 判读 |
|---|---|---|
| 空闲 commit 速率 | ~3.7 次/s | 有提交，但… |
| **空闲 commit 每 longtask** | **0.0ms**（idle longtask 条数 = 0） | ⇒ **空闲提交是廉价的；`rendered≈1662` 是器械假阳性 —— 所谓「常驻昂贵整壳重渲基线」不存在** |
| 合成 `updateOneBlock` commit longtask | p50 **93ms** / mean 98ms | 真成本在**消息块更新提交** |

**一次 `updateOneBlock` 的 121(98)ms 可靠拆解**：

| 份 | ms | 占比 | 依据 |
|---|---|---|---|
| (b) 整壳基线 | **0.0** | **0%** | 空闲 commit longtask=0 |
| (a) dev-measure | **19.8** | **~20%** | measure ON→OFF 消融（`B3P1ABf` 口径） |
| **(c) 消息子树 React 渲染** | **78.3** | **~80%** | 98.1 − 0 − 19.8 |

**全部中间嫌疑一律否证（可靠口径）**：
- `NotificationProvider`/antd `Notifications`（消融后速率 3.73→4.14/s、longtask 93→101ms，**无下降**）；
- `@dnd-kit DndContext` / `framer-motion PresenceChild`（ctx 变化降但成本不降）；
- 黑盒 500ms pulse（主进程发、角侧仅本地 notify）；窗口定时器、`frameBudgetSentinel` 1Hz。

⇒ **「系统级整壳重渲」是 `rendered` 器械假象的产物；真实成本 = 目标消息块的 React 渲染（~80%）+ dev 仪表（~20%）**。刀口回到 **A：流式期让块更新不触发该 React 重渲（ownership 抑制）**。

## 3novies. 78ms 终极根因（B3-P2 归因，2026-10-09）—— **订阅面过宽（over-subscription）**，非增量/非 markdown

> 证据 = `B3P2_78MS.md` + `runs\B3R7...`；变更档 `20261009_模块0_F17R7B3P2单提交归因与markdown消融.md`。子 agent 显式走了 `popper-sword-coding`。

**根因（file:line）**：`hooks/agents/useDelegatedSubagentBlocks.ts:32-35`——
`useAppSelector((s)=>messageBlocksSelectors.selectEntities(s))` 订阅**整张 `entities` map**（**引用相等**），而其真实语义依赖只是「`type===SUBAGENT` 的块」。于是**任何 `updateOneBlock`（哪怕写一个孤儿块）→ entities 换引用 → 该 selector 换身份 → 其调用点 `AgentChat.tsx:175` / `AgentSessionInputbar.tsx:386`（未 memo、重 antd Tooltip/Trigger/Dropdown/ResizeObserver 子树）整体重渲 ~40ms**。该 hook 内 a2 `prevRef` memo 只稳**返回值**，**不阻止调用点重渲**。

**⇒ 78ms 与「增量/内容/markdown」无关，是「提交事件」触发的固定重渲**：
- **剂量-响应**：L=500→12000（24×）× {plain, md-heavy} → 单提交 longtask 全档 **67–76ms 持平**（固定，非线性）；纯文本 DOM 变更恒 44。
- **消融红绿**：`__b3_ablate_delsub=1`（`hits=12`，器械自检过）→ 主提交 `root_ms` **40.7~49.0 → 1.1~1.5ms**（**~30×**）；`mdstub`（跳 ReactMarkdown）**无效应**；`a1_off/presence/dnd/fasttail_off` 无效应；**孤儿块与目标块同值** ⇒ 排除 markdown/容器窄化/Dnd/Presence/内容渲染。
- 单提交 profile：createElement=29 / jsx=59 / **parse≈0**；LoAF 93ms 脚本、forcedLayout 仅 3ms。

**刀口（B3-P2）**：把 `useDelegatedSubagentBlocks.ts` 的订阅改为**只订阅派生 SUBAGENT 数组 + `shallowEqual`**（无关块更新时数组引用不变 ⇒ 消费者不重渲）。**不建议** C（降 markdown）/ 容器窄化 / Dnd-Presence（均已否证）。

## 4. B3-P1 归因子任务（必须先于改码）

- **手段**：st1b fiber（`--st1b`，`actualDuration` per-component）或 CDP CPU Profiler（function self-time）。
- **现状**：st1b live 两次未成（① rAF 节流；② r1 发送被阻 `isSendDisabled`）——env 抖动。
- **兜底**：**确定性合成突发**（不依赖模型）——`window.store.dispatch(updateOneBlock)` 以 150ms 节奏注入增长内容 + CDP Profiler 取样 → 拿 function self-time。零模型依赖、可复跑。
- **判据**：主因函数/组件 self-time 占比 ≥50% ⇒ 定主刀；否则标「当前不可判定（缺归因）」。

## 5. 等价护栏（实施时强制）

- 任意增量序列：显示 == 全量重解析（沿用 P1~P7 / B2-P2 等价单测族）。
- 收敛点（完成/结构/代际/reload）：显示 == store/核真值（既有对账 7 条）。
- 显示不回退（单调，既有 T-R2）。
- 默认门控 + flag 回退（B2 既有机制）。
