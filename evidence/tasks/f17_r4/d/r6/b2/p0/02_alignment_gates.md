# B2-P0 · 门闸清单（必须严格对齐的边界）

> 2026-10-07 · 只读审计。每条给 `文件:行号` + 当前语义。用途：P1/P2 分轨后，显示道与状态道在下列边界**必须**按对账规则收敛；P2 结构重同步与平仓的直接输入。
> 口径：`mT` = `store/thunk/messageThunk.ts`；`tc` = `services/messageStreaming/callbacks/textCallbacks.ts`；`bc` = `.../baseCallbacks.ts`；`BM` = `services/messageStreaming/BlockManager.ts`；`MK` = `pages/home/Markdown/Markdown.tsx`；`coord` = `services/messageStreaming/connectionRecoveryCoordinator.ts`；相对 `src/renderer/src/`

## A. 完成 / 终态

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| A1 | 文本完成（块级） | `tc:164-184` | `onTextComplete` → `smartBlockUpdate(..., true)` 直派 + DB（绕过节流） |
| A2 | 完成刷写（防丢尾） | `tc:114-118`；调用点 `bc:197`（abort/error）/`bc:323`（success） | 终态/停止时把 `lastFullText` 全量刷入 store——**状态道收敛点（对账 #1/#3 的现成保证）** |
| A3 | 回合完成（消息级） | `bc:321-343` | success：final block SUCCESS 提交 `:342`；通知（:348-359） |
| A4 | 停止/错误扫尾 | `bc:196-210`（目标块 PAUSED/ERROR）；`:212-279`（全 STREAMING 块清扫）；`:290-305`（消息状态 SUCCESS(abort)/ERROR）；`:311` saveUpdatesToDB | 用户停止 = PAUSED 语义（不渲染错误块） |
| A5 | 终态帧检测 | path2 `mT:3028-3031`（finish/abort/error → `noteTerminalFrame`）；path1 `mT:1231`（`notifyTerminalFrame`） | 收敛窗口起算 |
| A6 | 终态后内容补平（P1 机制） | `coord:393 notifyTerminalFrame` → `:410 verifyContentAfterTerminal`（读 `localText :435` vs `kernelText :440`；`localText.length >= kernelText.length` 即无缺口 `:441`；缺口 ⇒ `pullResume :457`；`normTextLocal :37`） | **读 store 文本**——终端刷写（A1/A2）保证其时状态道已收敛 |
| A7 | 哨兵收兵 | path1 `mT:1258`（`noteStreamFinished`）；path2 `:3047/:3064` | 与显示道解耦（观测 chunk 流） |

## B. 结构（增量形态变化 → 重同步/全量渲染）

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| B1 | 纯文本判定/围栏 | `fastTail.ts:19`（STRUCTURAL_CHAR）/`:22-28`/`:31-41` | 含任一结构字符或未闭合围栏 ⇒ 不走直写 |
| B2 | 直写守卫 | `MK:175-184` | 尾文本节点须在 P/LI/TD/TH/DIV 且非 strong/em/a/code 语境 |
| B3 | 结构回退（sync） | `fastTail.ts:70-82`（非前缀/结构 ⇒ sync）；`MK:202`（setState 全量） | **重同步语义现成**（P2 复用） |
| B4 | 内容重置/追加 | `MK:238-247`（非前缀 ⇒ `reset`；前缀 ⇒ `addChunk(delta)`） | 显示侧与 store 的 diff 契约 |
| B5 | 制品投影 | `tc:146-155`（`createStreamingTextProjection`——html 制品进度占位文本） | **store 内容 ≠ 原始累积文本**：显示道若取自更上游须复制该投影（候选 A 的坑，04 号件） |
| B6 | 分段/切片 | `tc:80-92`（段交错 → 旧块收口 + 新块）；`tc:128 slicePartText` | 多 part 交错时的块边界——显示道按块键隔离 |
| B7 | 切分渲染 | `MK:265-270`（`splitMarkdownSafe` segments/tail）；StableMarkdownSegment `:276-289` | 已完成段冻结（St2b） |
| B8 | 工具卡 | `toolCallbacks.ts:45-158`（TOOL 块全生命周期） | 非文本形态——显示道不管辖（走状态道） |
| B9 | 子代理/委派卡 | `subagentCallbacks.ts:347/:463/:551`；跳过错误态 `bc:185-193` | 委派块自持生命周期（显示道不接入） |
| B10 | 引用/图片/思考/错误块 | `citationCallbacks.ts:43-117`；`imageCallbacks.ts:31-89`；`thinkingCallbacks.ts:41-97`；`bc:293-294` | 同上（走状态道） |

## C. 断线 / 中断 / 恢复（R5 机制）

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| C1 | 协调器注册（path1/path2） | `mT:984-1005`；`:2922-2971` | binding（含 `localText`/`hadExecutionEvidence`/`pullResume`） |
| C2 | 中断上报 | `mT:2874-2897`（channel）；`reportChannelRecovered :2898-2909`；`reportChannelStopped :2910-2921` | INTERRUPTED（`types/newMessage.ts:233`） |
| C3 | 断面续接（采纳） | `mT:973-980`（buildPullResume）；path2 `:2945-2956`（`onAdopted ⇒ materialized=true`） | 采纳 = 快照物化，**store 被整体改写** ⇒ 显示道必须整体重同步（对账 #3；`MK:238` 内容重置路径天然覆盖） |
| C4 | 停止语义（人类主权） | `coord:299-308`（paused/stopped-by-human）；输入栏 `AgentSessionInputbar.tsx:451 abortCompletion(askId)` | 停止 = 停恢复不杀核 |
| C5 | 卡 A 重投 | `mT:1002-1005`（requeue guard）；`f17RequeueGuard` | 显示道随新代重建 |

## D. 会话切换 / reload

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| D1 | 会话消息加载 | `mT:1559 loadAgentSessionMessagesThunk` | DB → store → React 全量重放 |
| D2 | 初始同步/滚动恢复 | `AgentSessionMessages.tsx:150/:164`（`didInitialSyncRef`/`isInitialSynced`）；`:423 useScrollPosition` | reload 后显示完全来自状态道（对账 #4） |
| D3 | 组件重挂载 | `MK:152-153`（state 初始化自 `block.content`） | 显示道为**瞬态**（DOM 直写不落盘）⇒ reload 前须已由状态道兜底（150ms + 终态刷写） |

## E. 代际切换（XR6 机制）

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| E1 | 代际表/递增 | `mT:257`（`f17StreamGeneration`）；`:929-931`（重入递增 + `isSuperseded`） | 同一 userMessageId 重投 = 递增 |
| E2 | 旧代丢帧 | `mT:893-919 withSupersedeGate`（适配器前静默丢帧；哨兵仍观测） | **仅 path1 接线 `:1227/:1233`** |
| E3 | 代际守卫/清理 | `mT:1263-1271`（finally：旧代不得 unregister/清理新代） | 跨代生命周期隔离 |
| E4 | path2 单写者替代 | `mT:2713-2730`（复用活动 assistant，含 INTERRUPTED `:2724`）+ coordinator | **path2 无代际门（差异 D4）**——分轨不得假定两路径同构 |

## F. 持久化回读

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| F1 | 块持久化 | `mT:2573-2575 updateSingleBlock`（节流 150ms 内）；完成直写 `BM:511`；`saveMessageAndBlocksToDB :2527` | 显示道**不新增**持久化职责（状态道独占） |
| F2 | 物化落库 | `mT:2823-2835`（首内容帧物化 + `appendMessage :2827`） | 首内容帧 = 消息出现门（见 04 号件 T-R1） |
| F3 | 会话切换时持久化 | `mT:1180-1204`（sessionId 变更刷写） | 不变 |

## G. 分轨清扫（P1 需同构新增）

| # | 门闸 | 文件:行 | 当前语义 |
|---|---|---|---|
| G1 | 块级取消 | `mT:755-770 cancelThrottledBlockUpdate` | 计数器 + 载荷 + rAF + 节流器全清 |
| G2 | 批量清理 | `mT:775 cleanupMultipleBlocks` | 消息删除时 |
| G3 | LRU 逐出 | `mT:645-653`（dispose：cancel + 清 `pendingBlockUpdates`） | 防陈旧提交 |
| G4 | 显示道清扫（新） | —（P1 新增） | 分轨后显示道队列/注册表须有对称清扫（消息删除/代际/终止） |

## 备注

- 门闸 A6/C3/D2 均**读状态道**——这正是分轨后可保持"消费者语义不变"的原因：状态道节奏未变（150ms + 终态刷写），只是显示不再等它。
- B5 是**内容语义唯一的坑**（投影/链接转换/切片发生在适配器-回调层）——04 号件以此否决候选 A、推荐候选 B。
- B9/B10/D4：显示道作用域 = **仅主文本 tail**；其余块与路径语义不变。
