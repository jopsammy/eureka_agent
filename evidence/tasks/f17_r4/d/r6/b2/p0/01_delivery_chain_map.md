# B2-P0 · 交付链全图（文件/函数级）

> 2026-10-07 · 只读审计（代码现状核对，证据 = 行号直引）
> 范围：核 SSE → 屏幕更新的每一站；两条路径（path1 直连 SSE / path2 频道流）
> 口径：`mT` = `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts`；其余相对 `src/renderer/src/`

## 0. 总链（一图）

```
核事件(SSE) → U0 桥 → Cherry 主进程泵 → renderer 入口
  ├─ path1: createAgentMessageStream → [代际门→哨兵观测→UPC 观测→揭示器] → adapter(累积) → 回调 → BlockManager → throttledBlockUpdate(150ms+F2) → rAF 合并 → store → React → Markdown → smooth → fastTail 直写/DOM
  └─ path2: pushChunk(物化/缓冲) → ReadableStream → [揭示器] → adapter(累积) →（同上后段与 path1 共用）
```

## 1. 逐站表 —— 两路径入口段

| # | 站 | 文件:行 | 函数 | 数据形态 | 同步/异步 | 门闸 |
|---|---|---|---|---|---|---|
| 1 | 核 SSE → U0 桥 | `modules/模块0_核适配层/`（既往 St1a 卷宗；本批未重读） | — | SSE 帧 1:1 flush（dropped=0，St1a 实证） | async（网络） | — |
| 2 | Cherry 主进程泵 | `GlobalEventStream.ts:39-44,145-157` → `SessionStreamBus.ts:13,18,28` → `EurekaAgentService.ts:2423-2432` → `sessionStreamIpc.ts:33-38,51-60` → `preload/index.ts:757/781`（C-B2B3 登记） | 泵/总线/代理 | 事件帧 | async（IPC） | M1 连接态 |
| 3a | path1 流源 | mT`:1118-1127`（`createAgentMessageStream` :1121；abortController :1119 注册） | fetchAndProcessAgentResponseImpl :921 | TextStreamPart 流 | async（fetch 流） | 代际门（外层） |
| 3b | path2 入流 | mT`:3018-3044` `pushChunk`（身份 drop :3021；哨兵观测 :3023；终态检测 :3028-3031；未物化缓冲/物化 :3034-3043）→ ReadableStream `:2763-2767` | setupChannelStream :2693 | TextStreamPart | sync 入流/async 处理 | 物化门（E5）/复用门（E4 :2713-2730） |
| 4 | 包裹层（path1） | mT`:1227-1234`：`withSupersedeGate(:1227)` → `withSentinelObservation(:1228)` → `withUpcIdentityObservation(withBurstReveal(stream))(:1229)`；终态回调 `:1231` | — | 流包装（pull-based） | sync 包装 | **代际门**（XR6）/哨兵/UPC/揭示器 |
| 4b | 包裹层（path2） | mT`:3006` 仅 `withBurstReveal(stream)`；哨兵经 pushChunk 观测（`noteChunk :3023`/`noteTerminalFrame :3030`） | — | 同 | sync | 揭示器（**path2 无代际门**——差异登记 D4） |
| 5 | 适配器 | `aiCore/chunk/AiSdkToChunkAdapter.ts`：text-delta `:212-263`（累积 `:236-240`；`onChunk{TEXT_DELTA, text: 累积全文}` `:257-261`）；text-end `:265-274`（TEXT_COMPLETE） | processStream/handleChunk | 累积全文 delta | sync（逐 chunk） | accumulate=true（双路径：mT`:1211`/`:3002`） |
| 6 | 分发 | `services/StreamProcessingService.ts`：`createStreamProcessor :66`；`TEXT_DELTA → callbacks.onTextChunk :85-86` | — | 累积全文 | sync | — |

## 2. 逐站表 —— 共用后段（状态道 + 显示道）

| # | 站 | 文件:行 | 函数 | 数据形态 | 同步/异步 | 门闸/备注 |
|---|---|---|---|---|---|---|
| 7 | 文本回调 | `services/messageStreaming/callbacks/textCallbacks.ts`：`onTextChunk :121-156`（`slicePartText :128`；`createStreamingTextProjection :146`（html 制品投影）；`citationReferences :154`；`smartBlockUpdate :156`）；`flushPendingText :114-118`；`onTextComplete :164-184`（SUCCESS 直写） | — | 投影后全量内容 + blockId | sync | **「块内容已确定」点（候选接入点 B）**；分段边界 :80-92 |
| 8 | BlockManager（choke point） | `services/messageStreaming/BlockManager.ts`：`smartBlockUpdate :455-517`（null 守卫 `:467-474`；pending rekey `:477`；别名解析 `:480`；占位 rekey `:483-495`；分支 = 类型变更/完成 ⇒ 直派 `updateOneBlock :510` + DB `:511`；否则 ⇒ 节流 `:515`） | — | changes{content,status,...} + resolvedId | sync | UPC rekey/别名/状态机守卫 |
| 9 | 节流器（交付链残差①） | mT：LRU 节流器表 `:641-654`；`getBlockThrottler :672-683`（`throttle(…,150) :677`：`commitBlockUpdateToStore` + `await updateSingleBlock`〔DB 写〕）；F2 计数器 `:699-700`；`throttledBlockUpdate :737-750`（150ms 保底 `:740` + 每 5 段强制提交 `:744-746`） | — | blockUpdate | async（150ms 定时） | **F2=5**/150ms |
| 10 | 帧合并提交（交付链残差②） | mT：`commitBlockUpdateToStore :715-732`（`pendingBlockUpdates` latest-wins `:704`；已排程 rAF 不重排 `:716-721`；dispatch `:728`） | — | store dispatch | async（rAF 1 帧合并） | LRU 逐出清载荷 `:647-652` |
| 11 | 持久化 | mT：`updateSingleBlock :2573-2575`（DB）；`saveUpdatedBlockToDB`（完成态直写 `:511`）；`appendMessage`（物化点 `:2827`） | — | DB 行 | async | 状态道节奏 150ms |
| 12 | store → React 容器 | `pages/agents/components/AgentSessionMessages.tsx`：订阅 `selectEntities :124`；可见性 `messageHasVisibleContent :452-467`（deps `[blockEntities]`）；分组 `groupedMessages :474-521`（a2 克隆缓存 + 逻辑面等值复用）；渲染 `:726-727` → MessageGroup→MessageItem→MessageContent→MessageBlockRenderer→MainTextBlock→Markdown | — | Redux 实体 → props | sync（React 渲染） | a2/a1（St2 已落）；`filters.ts:96-114` 克隆缓存 = 去克隆修复现状（任务书 :99 为消融分支） |
| 13 | Markdown（显示道装配） | `pages/home/Markdown/Markdown.tsx`：状态 `:152-153`；fastTail 状态 `:159-165`；内容 diff 效应 `:232-255`（重置/`addChunk(delta)`）；`useSmoothStream :222-230`；渲染 `:274-289`（segments/tail `:265-270`；StableMarkdownSegment）；ReactMarkdown `:124-136` | — | block.content → 显示文本 | sync effect | `isFastTailWriteEnabled`/`isSegmentedMarkdownEnabled` |
| 14 | 平滑节拍 | `hooks/useSmoothStream.ts`：`addChunk :19-22`；`renderLoop :36-79`（minDelay=6 门槛 `:52-55`；paced `:62-71`：max(1,⌊q/5⌋)/帧） | — | 字符队列 → tick 文本 | async（rAF） | minDelay=6（St2c） |
| 15 | 直写/回退 | Markdown：`applyDisplayedText :186-209`（快路径直写 `:193-204`；sync 回退 `:202`）；尾节点定位 `:167-171`；守卫 `:175-184`；`markSynced :212-215`；`fastTail.ts :47-88`（push `:70-82`；STRUCTURAL_CHAR `:19`；围栏 `:31-41`） | — | 文本节点 append / setState | sync | 直写 tick 0.1~1ms（St2c 实证） |
| 16 | DOM | markdown root `:275`；`node.data += delta :197` | — | DOM 文本节点 | sync | 器械观测面（可见更新间隔探针） |

## 3. 揭示器（burstReveal）现状（两路径）

- `services/messageStreaming/burstRevealScheduler.ts`：`withBurstReveal :117-297`；常量 `:31-84`；到达背压密度门 `:166-187`；自适应批 `:228-252`；**平仓穿透 `:201-225`**；帧节拍 yield `:256-278`；上限 `:53-54/:279-285`。
- 接线：path1 `mT:1229`（UPC 观测外层）、path2 `mT:3006`。
- 职责边界：只拉**消费节拍**（排队 delta 跨帧），下游 chunk 序/内容恒等（`:17-19` 注释承诺）。

## 4. 分离点/哨兵消费点（现状）

| 项 | 位置 | 说明 |
|---|---|---|
| 状态道与显示道**当前唯一通道** | store commit（#10）→ Markdown（#13） | 显示完全由 store 提交驱动（"单道"现状；B′ 目标 = 在此分轨） |
| **候选接入点 A**（代际门后） | path1 `mT:1227` 与 `:1229` 之间；path2 `:3006` 前/pushChunk `:3034` 区 | 设计档 §3.1 提名；见 04 号件结论 |
| **候选接入点 B**（块内容已确定点） | `textCallbacks.ts:156`（`smartBlockUpdate` 调用边界）/ `BlockManager.ts:515` | 设计档备选；本批推荐（04 号件） |
| 哨兵观测点 | path1 `mT:1228`（`withSentinelObservation`）；path2 `:3023/:3030/:3047/:3064` | 观测对象 = **chunk 流**（与显示道同源，分轨不影响其观测序） |
| 终态回调点 | path1 `mT:1231`（`notifyTerminalFrame`）；path2 `:3030/:3047`（sentinel）+ coordinator `:393` | 对账 #1 触发器 |
| 终止清扫 | `cancelThrottledBlockUpdate mT:755-770`；`cleanupMultipleBlocks :775`；LRU dispose `:645-653` | 分轨后显示道需同构清扫（P1） |

## 5. 差异登记（任务书已知事实 vs 代码现状）

| # | 任务书表述 | 代码现状 | 判定 |
|---|---|---|---|
| D1 | `throttle(…,150)` 在 `:674` | `:677`（throttler 体 `:674-677`） | 行号微移，非差异 |
| D2 | F2 `:699/:744` | 一致 | ✓ |
| D3 | `filters.ts:99` 克隆【已去克隆】 | `:96-114` 克隆**缓存**（a2 修复）；`:99` 现为消融分支 | 措辞为历史口径，非差异 |
| D4 | （未提及） | **path2 无代际门**（仅 path1 有 `withSupersedeGate`）；path2 单写者纪律靠 coordinator + E4 复用门 | **新增事实**（P1 分轨须覆盖双路径语义） |
| D5 | （未提及） | adapter 双路径均 `accumulate=true`，`onChunk` 交付**累积全文**（`:236-259`） | 新增事实（候选 B 免自累积的依据） |
| D6 | `groupedMessages :470` | `:474` | 行号微移 |
| D7 | （未提及） | 停止/完成存在**收敛刷写**：`flushPendingText`（abort/error `baseCallbacks:197`；success `:323`） | 新增事实（对账 #1/#3 现成收敛点） |
| D8 | （未提及） | path1 流源 = `createAgentMessageStream`（mT`:1121`） | 补充登记 |

## 6. 结论要点（供主线程抽取）

1. 全链 16 站落图；**交付链残差 = #9（150ms）→#10（rAF 合并）→React 提交手交**（与 St2d 定名一致，代码复核成立）。
2. 「块内容已确定」点（#7/#8）同时具备：**已解析 blockId + 已投影内容 + 双路径共用**——是分轨的最佳观测面（04 号件）。
3. 显示道重构面比设计档预估更小：快路径（#14/#15）已存在且实证；分轨后主要新增 = 显示道队列/注册表 + 渲染源切换（04 号件 T-R1~R3）。
4. path2 缺代际门（D4）——分轨不得假定双路径同构；P1 需为 path2 保留 coordinator 语义。
