# leafB — 思考链渲染异常：渲染层/块顺序/工作态指示器 根因证据

> 角色：只读取证叶（investigation leaf）。边界：未修改任何产品代码；仅写本文件。
> 代码根：`cherry-studio-v1.9/src/renderer/src/`（下文省略该前缀）。
> 取证时间：2026-12-04。**证据状态口径**：`已证实`（代码/单测可直接复算）｜`推断`（代码机制成立、触发时序未取原始帧）｜`当前不可判定`（需上游帧序/运行时采集）。

---

## 0. 结论摘要（先给判断）

1. **块渲染顺序 = `message.blocks` 数组顺序**（非 createdAt 排序）：`Blocks/index.tsx:316` + `newMessage.ts` reducer。任何「后创建的块」都渲染在数组尾部。
2. **THINKING 块创建走两套不一致路径**：`upsertBlockReference` 对 THINKING 是**前插**（`newMessage.ts:337-343`），但流式建块走 `handleBlockTransition` 先经 `blockInstruction` **尾插**（`BlockManager.ts:539-545`），随后 upsert 因已存在而空转 ⇒ **新 THINKING 实际落在尾部**。设计意图（前插）与运行时（尾插）不一致 = 症状③的机制基础（`已证实`）。
3. **迟到的 `reasoning-start` 被当作「新回合开头」**：`isNewActivityStart` 显式包含 `reasoning-start`（`sessionFlowIdempotency.ts:49-53`），`mayConsumeChunk` 在已收口态会复位守卫放行（:77-84）；随后 `setupChannelStream` 因上一条 assistant 已 `success`（非活动态）**新建一条 assistant 消息**（`messageThunk.ts:3185-3231`）⇒ 正文之后多出一条「只有思考」的气泡（`已证实`机制；「帧确实在 complete 之后到达」为 `当前不可判定`）。
4. **绿色等待灯闪现根因 = 可见内容判据翻转**：`messageHasVisibleContent` 对流式 THINKING 记可见、对**完成态近空 THINKING（<200 字符）记不可见**（`AgentSessionMessages.tsx:846-853`）；`showWorkingIndicator` 在「最新 assistant 活跃但无可见内容」时挂载（:903-908, :1090）。思考段 finalize 瞬间可见性 true→false ⇒ 工作灯挂载 ⇒ 正文首 token 后卸载 = 闪现（`已证实`）。
5. **近期两处改动是高相关嫌疑**：Phase-2 B（2026-12-01，补 `part.reasoning.*` 映射，`EurekaAgentService.ts:711-750`）+ Wave-5（2026-12-02，流式思考常显/完成近空隐藏，`ThinkingBlock.tsx:55-63`）。二者共同把「reasoning 首次可见」与「short 段补隐藏」引入渲染链。

---

## 1. 逐环证据

### A. 助手消息的 block 渲染顺序由什么决定？

**判据：数组顺序（`message.blocks`），不是 createdAt、不是全局排序。** `已证实`

- `pages/home/Messages/Blocks/index.tsx:304-323`
  ```tsx
  const renderedBlocks = blocks.map((blockId) => blockEntities[blockId]).filter(Boolean)
  ...
  const groupedBlocks = useMemo(() => groupSimilarBlocks(renderedBlocks, ...), [...])
  ```
  `groupSimilarBlocks`（:232-294）只对**相邻**同类（IMAGE/VIDEO/TOOL）聚组，**不改变** THINKING/MAIN_TEXT 的相对顺序。
- 渲染 switch：MAIN_TEXT `:432-451`、THINKING `:468-470`，均按 `groupedBlocks` 迭代序逐个输出（:336-493）。
- `message.blocks` 的写入：`store/newMessage.ts`
  - `updateMessage` 的 `blockInstruction`：无 position 时 `currentBlocks.push(...)`（:225-247，push 在 :234）。
  - `upsertBlockReference`：**THINKING 前插**，其余后插（:324-343）：
    ```ts
    if (!currentBlocks.includes(blockId)) {
      if (blockType === MessageBlockType.THINKING) {
        changes.blocks = [blockId, ...currentBlocks]   // 前插
      } else {
        changes.blocks = [...currentBlocks, blockId]   // 尾插
      }
    }
    ```

**交错到达时如何排？** 逐块按**创建/引用写入顺序**追加到数组尾部（除 THINKING 的 `upsertBlockReference` 前插分支）。因此若 reasoning 段在 text 之后才建块，thinking 会排在 text 之后。

**关键不一致（`已证实`）**：流式建块主路径 `BlockManager.handleBlockTransition`（`services/messageStreaming/BlockManager.ts:522-567`）的执行序是：
1. `dispatch(updateMessage({ blockInstruction: { id: newBlock.id } }))` → **尾插**（:539-545）；
2. `dispatch(upsertBlockReference(...))` → 此时 `currentBlocks.includes(blockId)` 已为真 → **不触发前插**（:547-554；配合 `newMessage.ts:337`）。

⇒ `upsertBlockReference` 的 THINKING 前插分支对**流式新块路径实际是死代码**；新 THINKING 一律尾插。设计意图（思考置顶）与运行时（思考落尾）分叉，这就是「正文后出现思考链」的直接排列机制。

### B. 约 690 行「start 类帧」注释与逻辑：会把迟到 reasoning 渲染到正文后吗？

**会（以「新 assistant 消息」形态），机制成立；触发时序待上游取证。** `已证实`机制 / `当前不可判定`时序

- `pages/agents/components/AgentSessionMessages.tsx:691-707`（F2 kernel 回合可见性注释 + 复位逻辑）：
  ```ts
  const chunkType = (event.chunk as { type?: string }).type
  const rawType   = (event.chunk as { rawValue?: { type?: string } }).rawValue?.type
  if (!exchangeGuard.mayConsumeChunk(sessionId, chunkType, rawType)) return
  ...
  getOrCreateStream()?.pushChunk(event.chunk)
  ```
  注释原文要点：`start 类帧（text-start/reasoning-start）只可能是新回合开头…据此复位守卫开新流；孤立迟到 delta 仍被丢弃`。
- `services/subagent/sessionFlowIdempotency.ts:49-53`：
  ```ts
  export const isNewActivityStart = (chunkType, rawType) =>
    chunkType === 'text-start' ||
    chunkType === 'reasoning-start' ||   // ← reasoning-start 也在白名单
    chunkType === 'tool-call' ||
    (chunkType === 'raw' && rawType === 'subagent-start')
  ```
  `mayConsumeChunk`（:77-84）：已收口态遇到新活动开头帧 → `completed.delete(sessionId)` 并返回 true（复位放行）。
- 复位后 `getOrCreateStream()`（`AgentSessionMessages.tsx:483-496`）→ `setupChannelStream`（`store/thunk/messageThunk.ts:3165-3231`）：
  - `reuseActiveAssistant`（:3185-3202）只复用 `PROCESSING/PENDING/SEARCHING/INTERRUPTED`；上一回合在 `onComplete` 已被置 `success`（`callbacks/baseCallbacks.ts:413-421`）⇒ **不复用**；
  - 走新建：`createAssistantMessage(...)`（:3225-3231）；首个内容帧（reasoning-delta）触发 `materializeAssistant()`（:3295-3307、:3600-3609）⇒ **正文之后新增一条 assistant 消息**，其首个块为 THINKING。
- 结果：若 reasoning-start/delta 在 `complete`（event.type==='complete'，`AgentSessionMessages.tsx:708-715`）之后到达，就会呈现「正文吐完 → 文末又冒出思考链」的**独立气泡**。

> 证伪/定位缺口：需要采集原始 chunk 序列（`event.chunk.type` / `rawValue.type` 到达顺序与时间戳，CDP 或主进程帧日志），确认 `reasoning-start` 是否确实出现在 `complete` 之后、或出现在同回合 `text-end` 之后。渲染层机制此处已由代码钉死；「上游是否产生该倒序」归 next leaf（主进程/桥）。

### C. `messageHasVisibleContent` / `isNearEmptyReasoningContent` 可见性判据（流式态 vs 完成态）

**会导致「思考块中途隐藏 → 绿灯 → 再显示」。** `已证实`

- `AgentSessionMessages.tsx:835-858`
  ```ts
  if (block.type === MessageBlockType.MAIN_TEXT) {
    const content = (block as MainTextMessageBlock).content
    return typeof content === 'string' && content.trim().length > 0
  }
  if (block.type === MessageBlockType.THINKING) {
    // Wave-5（2026-12-02）：流式态思考块计为可见
    const thinkingBlock = block as { content?: string; status?: MessageBlockStatus }
    if (thinkingBlock.status === MessageBlockStatus.STREAMING) return true
    return !isNearEmptyReasoningContent(thinkingBlock.content)   // 完成态 <200 记不可见
  }
  return true
  ```
- `pages/home/Messages/Blocks/nearEmptyReasoning.ts:15-19`：阈值 200，`trim().length < 200` ⇒ 近空。
- `pages/home/Messages/Blocks/ThinkingBlock.tsx:61-63`：近空**仅当非流式**隐藏（`&& !isThinking`）——与上判据同口径。

**状态翻转链（症状②）**：某 reasoning 段 `STREAMING`（可见=true）→ `finalizeThinking` 置 `SUCCESS`（`thinkingCallbacks.ts:81-95`）→ 若该段 `<200` 且此刻尚无非空 MAIN_TEXT/其他可见块 ⇒ 整条 message 可见性 `true→false` → 工作灯挂上 → 正文首 token / 下一段思考出现 ⇒ `false→true` → 工作灯撤。**绿灯闪现即这一对翻转**。

### D. BlockManager + thinkingCallbacks + textCallbacks：迟到 reasoning 会新建 thinking 块吗？占位块如何复用？

**会新建（无活跃 thinking 时）并尾插到正文之后。** `已证实`

- `callbacks/thinkingCallbacks.ts:41-70` `startThinkingBlock`：
  - 有 UNKNOWN 占位块 → 复用占位 id（:47-58，`smartBlockUpdate` 原地 rekey，**位置不变**，首块= pos0）；
  - 无占位 → `createThinkingBlock` + `handleBlockTransition`（:59-65）⇒ **尾插**。
- `callbacks/thinkingCallbacks.ts:135-160` `onThinkingChunk`：`thinkingBlockId` 为空时（上一段已 finalize）→ `startThinkingBlock()` 新建块再写入（:138-154）。**这正是「正文之后又收到迟到 reasoning-delta/d-start」时新建 thinking 块的路径**。
- `callbacks/thinkingCallbacks.ts:162-181` `onThinkingComplete`：`thinkingBlockId===null` 且无在途 → 仅 warn、不落库（"completion not persisted"）。
- `callbacks/textCallbacks.ts:112-146` `startMainTextBlock`：优先复用占位；否则 `createMainTextBlock` + `handleBlockTransition`（尾插）。段交错边界（:113-128）对**旧 text 段**收口并累加切片基线。
- `callbacks/textCallbacks.ts:240-258` `onTextChunk`：无活跃 text 块时 `ensureMainTextBlock()` 重建（:244-254）。
- `aiCore/chunk/AiSdkToChunkAdapter.ts`：
  - `text-start` 会先 flush 未完成思考（`emitThinkingCompleteIfNeeded`，:221-228）——但**只在 `final.reasoningContent` 非空时**发 THINKING_COMPLETE；
  - `reasoning-start`（:292-299）**不重置** `final.reasoningContent`（仅设 reasoningId + 发 THINKING_START）；
  - `reasoning-delta`（:300-309）以累积全文发 THINKING_DELTA；`reasoning-end`（:310-312）flush。
  - ⇒ 若空 reasoning 段（start 无 delta 即 text-start），不会发 THINKING_COMPLETE，THINKING 块可能停留 STREAMING（潜在「常亮思考」异味，见 §3-H4 旁支）。

**`initialPlaceholderBlockId` 在 thinking→text→thinking 交错时如何复用？** `已证实`
- 首段 thinking 复用占位（pos0），text 无占位后新建尾插（pos1）；**第二段 thinking 时 `hasInitialPlaceholder` 已为 false**（`BlockManager.ts:106-112` 判定 `UNKNOWN`），不会复用占位，只能新建尾插（pos2）⇒ 顺序 = [thinking1, text, thinking2]，**thinking2 渲染在正文后**。
- 占位本身不会「错位」；问题在于「占位只够首块用」，后续交错段一律尾插。

---

## 2. 根因假设（按优先级排序）

| # | 机制 | 对应症状 | 如何证伪 | 最小修复落点（file:line） |
|---|------|---------|---------|--------------------------|
| **H1** | 已收口后迟到的 `reasoning-start` 被 `isNewActivityStart` 判为「新回合开头」，复位 `exchangeGuard` → `setupChannelStream` 因上一条 assistant 已 `success` 不复用而**新建 assistant 消息**（只含思考）⇒ 正文后独立气泡；该新消息 processing 且仅近空思考时 → 绿灯。 | ②闪烁 + ③正文末思考 | 采集原始帧序：`reasoning-start/reasoning-delta` 是否出现在 `complete` 之后；若同一回合内正常序则否证本假设主支。对照：把 `reasoning-start` 移出 `isNewActivityStart` 后复跑，症状应消失或转为 H2 形态。 | `services/subagent/sessionFlowIdempotency.ts:49-53`（是否保留 `reasoning-start`）+ `AgentSessionMessages.tsx:702` 位序；或在 `messageThunk.ts:3185-3202`（迟到起始帧复用「最近一条 assistant（含 success）」而非新建） |
| **H2** | 同回合内 reasoning 在 text 之后到达（未收口）：`thinkingBlockId` 为空 → 新建 THINKING 块，`handleBlockTransition` 经 `blockInstruction` **尾插**（THINKING 前插分支因已存在而空转）⇒ thinking 落正文后。 | ③正文末思考（同气泡） | 抓帧确认 reasoning 落在 text 后但早于 `complete`；或构造 thinking→text→thinking 帧序跑 `blockOrder` 系测试，断言顺序。 | `services/messageStreaming/BlockManager.ts:539-554`（统一走 THINKING 前插语义，或让 `upsertBlockReference` 前插生效）；`store/newMessage.ts:337-343`（确认前插意图）/`:234`（尾插） |
| **H3** | 完成态近空思考（<200）被隐藏 + Wave-5 流式态常显 ⇒ 单条消息可见性在 reasoning `STREAMING→SUCCESS` 瞬间 `true→false`，工作灯挂载；正文/下一段出现后卸载。 | ②绿灯闪现 | 单测：仅一个 STREAMING THINKING(120字) → 断言无灯；置 SUCCESS(120字) → 断言 `[data-agent-working="true"]` 出现；再填 MAIN_TEXT 非空 → 断言消失。红先证可判。 | `pages/agents/components/AgentSessionMessages.tsx:903-908`（assistant 分支加「存在任意 THINKING 块则不算空白」或要求 `isTopicRunning(topicLoading)`）/ `:846-853` |
| **H4** | 「思考链表现奇怪」：短 reasoning 段（约 <200 字，deepseek-flash 每步常见）流式可见、finalize 即隐藏；多段独立块各自计时（`thinking_millsec` 每块重置）+ 空 reasoning 段不发 COMPLETE（`AiSdkToChunkAdapter.ts:179-187` 仅非空才发）⇒ 思考行闪进闪出、计时碎、偶发常亮。 | ①思考链奇怪 | 真机录屏/帧日志统计 reasoning 段长度分布；若绝大多数 ≥200 则否证主支。 | `ThinkingBlock.tsx:61-63` + `nearEmptyReasoning.ts:15`（阈值/口径）/ `AiSdkToChunkAdapter.ts:179-187`（空段是否也补 COMPLETE） |
| **H5** | 渲染层回合合并 `turnCoalesce.mergeRun` 按块 `createdAt` 排序（`turnCoalesce.ts:52-69`，sort 在 :68）：多 fragments 合并时，迟建 reasoning 的 `createdAt` 更晚 ⇒ 排到正文后（reload/多 step 碎片场景）。 | ③（尤其 reload/多步） | 构造多 fragment（含迟 reasoning）走 `coalesceTurnFragments`，断言块序。 | `pages/agents/components/turnCoalesce.ts:68`（思考块排序权重/稳定序） |

> 排序理由：H1/H2 直击症状③且能同时解释症状②（新消息空/近空）；H3 是症状②的最简自洽解释（即使 H1/H2 不成立也会闪）；H4 解释症状①；H5 是③的次要叠加面。

---

## 3. 工作态指示器（AgentWorkingIndicator）完整状态机

**挂载判定（唯一源 = `AgentSessionMessages.tsx:899-908`，渲染槽 `:1088-1090`）**

```
showDelegatedLoading = readOnly && groupedMessages.length===0 && reconcileInFlight && historyState?.status!=='unavailable'
showWorkingIndicator =
  !showDelegatedLoading
  && (
       (newestMessage.role==='user'      && isTopicRunning(topicLoading))
    || (newestMessage.role==='assistant' && isActiveMessageStatus(newestMessage.status)
                                          && !messageHasVisibleContent(newestMessage))
     )
```
- `newestMessage = displayMessages[0]`（`paginateMessages` 倒序，最新在前：`utils/messageUtils/pagination.ts:25-38`；注释 `:887`）。
- `isTopicRunning(loading)`：`loading===true`（`subagentState.stateFromTopicLoading` :228 + `deriveProjections` running）。
- `isActiveMessageStatus(status)`：`processing/streaming/pending`（及 searching/interrupted 等非终态）→ `running`（`subagentState.ts:231-245, 612-621`）。
- 消息状态流转：首个 streaming 块 → `upsertBlockReference` 置 `PROCESSING`（`newMessage.ts:345-363`）；`onComplete` → `SUCCESS`（`baseCallbacks.ts:413-421`）；`onError` → `ERROR`。

**卸载判定**：上述表达式变 false 即卸载（条件渲染，无独立卸载 effect）。触发源：
- 首可见内容出现（MAIN_TEXT 非空 / THINKING 流式 / THINKING 完成且≥200 / tool/subagent 等）；
- 消息进入终态（success/error）；
- user 分支：`topicLoading` 落 false；
- 被 `showDelegatedLoading` 抢占（readOnly 子会话）。

**为什么会「流式中途短暂卸载/重挂」**（`已证实`机制）：
1. 思考 `STREAMING` 时 `messageHasVisibleContent=true` ⇒ 灯**不在场**；
2. `finalizeThinking` 置 `SUCCESS`，若内容 `<200` 且消息内暂无其他可见块 ⇒ 可见性变 false ⇒ **灯挂载**；
3. 正文首 token（MAIN_TEXT 非空）或下一段思考（STREAMING / ≥200）⇒ 可见性变 true ⇒ **灯卸载**。
   ⇒ 「思考与正文之间瞬间闪绿灯」= 第 2→3 步。
4. 补充：`AgentWorkingIndicator` 每次挂载 `phraseIndex` 归 0（`AgentWorkingIndicator.tsx:44`）——**短暂闪现通常显示第 0 条「信息已发出…」**；观察到「正在等待一个Token…」（第 5 条，索引 4）需连续挂载约 8.8s（2.2s×4，`WORKING_PHRASE_ROTATE_MS` :33），这更可能来自**发送后→首 token 的初始空白窗**而非亚秒级思考↔正文间隙（`推断`：人类把两处灯现象合并叙述）。
5. 风险面：若 H1 新建的迟到思考消息一直停在 `PROCESSING`（无后续 complete 收口），灯可能**常驻**而非闪现。

---

## 4. 现有测试覆盖 vs 缺口

**已覆盖（可复算）**
- `services/messageStreaming/__tests__/blockOrder.test.ts` / `blockOrderDirectDrive.test.ts`：`text A → tool → text B` 三块序 + 段内容隔离 + 消融对照（`text-start/text-delta/text-end/tool-call`；直驱 `adapter.processStream`）。断言 `message.blocks` 数组顺序。
- `pages/home/Messages/Blocks/__tests__/ThinkingBlock.nearEmpty.f21r11.test.tsx`：ThinkingBlock **组件级**近空隐藏（150/199 隐藏、200 渲染、STREAMING 常显、SUCCESS+120 隐藏）。
- `pages/agents/components/__tests__/AgentWorkingIndicator.r14e.test.tsx`：组件自身（锚/无障碍/轮播/降级）。
- `pages/agents/components/__tests__/AgentSessionMessages.r14e.test.tsx`：W1 settled 无灯；W2 pending+空 MAIN_TEXT 有灯→首内容撤；W2b 历史+新 pending；W4 error 撤；W5 user+loading 有灯→loading 落撤；W6 内容可见+loading 残留不叠加。
- `AgentSessionMessages.sb5Idempotency/f19e4/f19e5/r15f/snapshotLoop`：`text-start` 迟到开新流/`tool-call` 白名单等 exchangeGuard 行为。

**未覆盖（缺口）**
1. **`reasoning-*` 完全缺席**：blockOrder 两套测试只含 text/tool，无任何 reasoning/THINKING 帧；无「text 后 reasoning」交错序断言。
2. **THINKING 前后插语义**：无测试钉「新 THINKING 是否应在正文前/后」；`upsertBlockReference` 前插分支与 `handleBlockTransition` 尾插无一致性用例。
3. **迟 reasoning-start after complete → 是否新建 assistant 消息**：`isNewActivityStart('reasoning-start')` 无专门用例（现有仅 `text-start`/`tool-call`）。
4. **工作灯与 THINKING 完成态近空的联动**：无「仅一个 STREAMING/SUCCESS 近空 THINKING 块」的 `[data-agent-working]` 断言；无可见性 `STREAMING→SUCCESS` 翻转用例（症状②的关键红证点）。
5. **多段 reasoning（thinking→text→thinking）**：无块序/占位复用用例。
6. **`turnCoalesce` 迟建 reasoning 的 createdAt 排序**：无碎片合并含 thinking 的排序用例。
7. **空 reasoning 段（reasoning-start 无 delta）**：无「THINKING 块停留 STREAMING / 无 COMPLETE」用例。
8. **通道 B（MDLT）**：三步症状均无机器活测方案（需另立 recipe）。

---

## 5. 复算 / 证伪建议（交 next leaf，本叶不执行）

- **原始帧序取证（判定 H1/H2 主次）**：在真实 dev 会话抓 `eureka:chunk`/bus 帧，记录每个 `chunk.type`(+`rawValue.type`) 的 `t`；检查 `reasoning-start` 与 `complete`、`text-end` 的先后。若 `reasoning-*` 恒晚于 `text-end`/`complete` → H1 成立度高；若同回合 text 后、complete 前 → H2 成立度高。
- **上游事件族序（`part.reasoning.*` vs `session.next.text.*`）**：Phase-2 B 后 reasoning 走 `part.reasoning.*`、text 走 `session.next.text.*`（`EurekaAgentService.ts:711-716`）。两者可能由不同订阅/批量转发导致系统性倒序（`当前不可判定`，需主进程 relay 帧日志）。
- **红先证单测**（无需真机即可判 H3/H2）：
  - H3：仅 STREAMING THINKING(120) → 断言无灯；改 SUCCESS(120) → 断言灯在场；补 MAIN_TEXT 非空 → 断言灯消失。
  - H2：帧序 `text-start/delta` → `reasoning-start/delta`（同流未 complete）→ 断言 `message.blocks` 中 THINKING 落在 MAIN_TEXT 之后（当前应为"红/暴露"），并作为修复红锚。

---

## 6. 未闭合 / 边界

- 本叶**未修改任何产品代码**；未触 `public/`、`src/main/`、`.eureka/`。
- H1 的「上游是否确实在 complete 后发 reasoning-start」、H5 的「多 fragment 实际触发频率」为 `当前不可判定`，需上游帧序/活测证据。
- 「正在等待一个Token…」与「思考↔正文间闪灯」是否**同一处**灯现象：机制上更可能是两处（前者=初始空白窗长挂载，后者=近空思考 finalize 的亚秒翻转），待真机计时复核（`推断`）。
