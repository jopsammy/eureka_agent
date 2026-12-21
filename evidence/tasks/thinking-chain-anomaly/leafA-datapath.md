# leafA — 「Eureka 思考链渲染异常」数据通路只读取证

> 角色：只读取证叶（investigation leaf）。本文件是唯一产物，未改动任何产品代码 / `public/` / `src/main/` / `.eureka/`。
> 取证范围：AI SDK 流 → `AiSdkToChunkAdapter` → chunk → `StreamProcessingService` → `callbacks` → `BlockManager` → store/渲染；并上溯到新核 Prokaryon 的 `part.reasoning.*` 事件顺序。
> 路径约定：`cherry` = `cherry-studio-v1.9/src`；`prokaryon` = `modules/模块i_EurekaProkaryon`。

---

## 结论摘要（≤10 行，先给判断）

1. **主根因（高置信，机制已证实）**：`prokaryon` 的 delta_sink 把 reasoning 的「剩余增量」推迟到**单步模型调用返回之后**才 flush（`_finalize_reasoning` 在 `runner.chat` 返回后才执行、且 `max_delta_rows=8` 之后停止流中 flush）。于是**同一 step 内 reasoning 尾部会晚于 text-delta 到达渲染层**。adapter 在 `text-start` 已把前段 reasoning flush 成 `THINKING_COMPLETE` 并 finalize 掉第一个 thinking 块；迟到的 `reasoning-delta` 命中了 `thinkingCallbacks` 的「无活跃 THINKING 块 → 显式新建块」兜底 → **在正文之后追加一段 thinking 块**，即用户看到的「文段末尾又出现一段思考链」。
2. **不是** finish 残留导致的「末尾再处理」：`finish` 把 `final.reasoningContent` 放进 `baseResponse.reasoning_content`，但 renderer 侧 `onComplete` 不消费该字段（`onLLMResponseComplete` 甚至未定义），**残留会被丢弃，而非在尾部再渲染一次**。
3. **放大/第二根因（代码已证实，影响为推断）**：`reasoning-start` **不重置** `final.reasoningContent`；text 侧有分段基线 `partContentBaseLength` 处理交错，thinking 侧**没有**对应基线。多段 reasoning 交错时会把上一段残留带进下一段（尤其在缺 `text-start` 冲刷的段边界）。
4. **绿色等待灯（次要，推断）**：`AgentWorkingIndicator` 的显示条件是「最新 assistant 活跃 且 `!messageHasVisibleContent`」；think→text 边界若完成态 thinking 块被判「近空(<200)」或短暂只剩空的 UNKNOWN 占位块，就会闪一下工作态。需专门活测确认具体触发点。
5. 现有测试**没有**覆盖真正的问题向量：adapter 单测零 reasoning；blockOrder 直驱用例 fixture 无 reasoning；集成用例用 mock chunks 且是单段连续 thinking。

---

## 逐环证据

### 环 1 · `AiSdkToChunkAdapter` 的 reasoning 状态机（已证实）

**`final` 状态每流重建一次**，`reasoningContent` 是流内单一累加器：

`cherry/renderer/src/aiCore/chunk/AiSdkToChunkAdapter.ts:124-133`
```ts
const final = {
  text: '', reasoningContent: '', webSearchResults: [],
  reasoningId: '', providerMetadata: undefined,
  tokens: undefined, cost: undefined
}
```
agent 直驱路径**整回合只调用一次** `processStream`（见环 3），所以多 step 共用同一个 `final`。

**何时累加**：`reasoning-delta` 无条件累加，`THINKING_DELTA.text` 是**累计全文**（不是增量）：

`AiSdkToChunkAdapter.ts:300-309`
```ts
case 'reasoning-delta':
  final.reasoningContent += chunk.text || ''
  if (chunk.text) this.markFirstTokenIfNeeded()
  this.onChunk({ type: ChunkType.THINKING_DELTA, text: final.reasoningContent || '' })
  break
```

**何时清零**：唯一清零点是 `emitThinkingCompleteIfNeeded`，由 `reasoning-end` 与 `text-start` 两处触发：

`AiSdkToChunkAdapter.ts:179-187`
```ts
private emitThinkingCompleteIfNeeded(final) {
  if (final.reasoningContent) {
    this.onChunk({ type: ChunkType.THINKING_COMPLETE, text: final.reasoningContent })
    final.reasoningContent = ''
  }
}
```
`AiSdkToChunkAdapter.ts:221-228`（`text-start` 先冲刷 reasoning 再 `TEXT_START`）
`AiSdkToChunkAdapter.ts:310-312`（`reasoning-end` → 上述 flush）

**关键判定**：
- `reasoning-start` 分支只写 `reasoningId` + 发 `THINKING_START`，**不清零 `reasoningContent`**：
  `AiSdkToChunkAdapter.ts:292-299`
  ```ts
  case 'reasoning-start':
    // if (final.reasoningId !== chunk.id) {
    final.reasoningId = chunk.id
    this.onChunk({ type: ChunkType.THINKING_START })
    break
  ```
- `finish-step` 里对 `reasoningId` 的清零被注释掉（`// final.reasoningId = ''`，`AiSdkToChunkAdapter.ts:390`）。
- ⇒ **多段 reasoning 之间没有"段边界"复位**。若上一段未被 `reasoning-end`/`text-start` 冲刷，下一段 `reasoning-start` 之后的新 delta 会叠加在上一段残留上（`reasoningContent` 从残留继续 `+=`）。

**同一段 reasoning 会不会被发两次 `THINKING_COMPLETE`？——不会（对同一批内容）**：`emitThinkingCompleteIfNeeded` 清零后，后到的一方看到空串即 no-op。但会产生**「迟到 complete」被算到下一段头上**：若 `text-start` 已先冲刷并清空，晚到的 `reasoning-end` 只对「此后新到的 delta」收口（见环 4），从而形成「第二段 thinking」而不是重复第一段。

**`finish` 的残留**（`AiSdkToChunkAdapter.ts:470-490`）：
```ts
const baseResponse = { text: final.text || '', reasoning_content: final.reasoningContent || '' }
this.onChunk({ type: ChunkType.BLOCK_COMPLETE, response: { ...baseResponse, usage, metrics } })
this.onChunk({ type: ChunkType.LLM_RESPONSE_COMPLETE, response: { ...baseResponse, usage, metrics } })
```
若此前没有 `reasoning-end`/`text-start` 冲刷，这段残留会进入 `response.reasoning_content`；**但渲染层没有消费者**（见环 2），所以它是「静默丢弃」而非「末尾再渲染」——这一点排除了「finish 残留 = 尾部思考链」的假设。

**`finish-step` 的 `tool-calls` 派发**（`AiSdkToChunkAdapter.ts:385-387`）：
```ts
if (finishReason === 'tool-calls') {
  this.onChunk({ type: ChunkType.LLM_RESPONSE_CREATED })
}
```
- 每遇到一个 `finishReason==='tool-calls'` 的 step 发一次。一个回合若有 N 个工具步 + 1 个终止步（`stop`），则发 **N 次**。
- 每次都会在下游 `onLLMResponseCreated` 处 `handleBlockTransition(UNKNOWN 占位块)`（环 2/环 3），即**每个工具步边界制造一个新占位块**。这与「绿色等待灯在边界闪现」相关（H3），但与「尾部 reasoning」不是同一机制。

### 环 2 · 回调层：thinking 块如何被"收口/重建"（已证实）

`thinkingCallbacks.onThinkingChunk` 在**没有活跃块**时会**显式补建块**——这正是迟到 reasoning-delta 被渲染成尾部新块的落点：

`cherry/renderer/src/services/messageStreaming/callbacks/thinkingCallbacks.ts:135-159`
```ts
onThinkingChunk: async (text: string) => {
  const seq = ++thinkingChunkSeq
  const currentBlockId = thinkingBlockId
  if (!currentBlockId) {
    logger.warn(`[BlockStateGuard] thinking_chunk_without_block: ... recovering by creating one.`)
    pendingThinkingText = text; pendingTextSeq = seq
    const blockId = await startThinkingBlock()
    ...
    settleThinking(blockId)
    return
  }
  ...
}
```
`finalizeThinking` 收口后会把 `thinkingBlockId` 置空（identity guard）：
`thinkingCallbacks.ts:81-95`
```ts
blockManager.smartBlockUpdate(blockId, changes, MessageBlockType.THINKING, true)
if (thinkingBlockId === blockId) { thinkingBlockId = null; thinking_millsec_now = 0 }
```

⇒ 迟到的 `reasoning-delta`（发生在 `text-start` 已收口第一块之后）：
1. `THINKING_DELTA` 到达 → `thinkingBlockId === null` → 进入 138 分支 → **新建 THINKING 块**（`handleBlockTransition` 会把新块 append 到消息 blocks 尾 → 位于正文之后）；
2. 随后的 `reasoning-end` → `THINKING_COMPLETE` → 收口这个新块。
结果 = **正文后多出一个独立的 thinking 块**。**已证实**（代码路径完整可推导）。

**thinking 与 text 的不对称**（第二根因的代码证据）：text 侧有分段基线，thinking 侧没有。

`cherry/renderer/src/services/messageStreaming/callbacks/textCallbacks.ts:50-71`
```ts
// T9-B.5 E6：段切片基线 …
let partContentBaseLength = 0
const slicePartText = (accumulatedText: string): string => {
  if (partContentBaseLength === 0) return accumulatedText
  if (accumulatedText.length < partContentBaseLength) { ... }
  return accumulatedText.slice(partContentBaseLength)
}
```
thinking 侧（`thinkingCallbacks.ts`）没有等价的 `partContentBaseLength`；`applyThinkingChunk` 直接把 adapter 给的累计全文写入 `content`（`thinkingCallbacks.ts:72-79`）。⇒ 一旦 adapter 的 `reasoningContent` 跨段未清零，第二段 thinking 会显示「上一段 + 本段」污染。

**`finish` 的 `reasoning_content` 无消费者**（已证实）：
- `baseCallbacks.onComplete`（`cherry/.../callbacks/baseCallbacks.ts:321-430`）只消费 `response` 的 `usage/metrics`，**不读 `reasoning_content`**；
- `StreamProcessingService.ts:154-156` 把 `LLM_RESPONSE_COMPLETE` 分发给 `callbacks.onLLMResponseComplete`，但 `createCallbacks` 产出的对象里**未定义**该回调（grep 全 renderer 仅见 interface + 分发点）。
⇒ 残留 reasoning 在 finish 被丢弃，不是尾部来源。**已证实（排除性）**。

### 环 3 · `messageThunk` agent 直驱路径（已证实）

agent 模式走的是「单 adapter + 单 `final` + 单次 `processStream`」直驱路径，`accumulate=true`：

`cherry/renderer/src/store/thunk/messageThunk.ts:1613-1624`
```ts
const adapter = new AiSdkToChunkAdapter(
  streamProcessorCallbacks,
  [],
  true,   // accumulate=true
  false,
  (sessionId) => { void persistAgentSessionId(sessionId) },
  () => sessionWasCleared
)
```
`messageThunk.ts:1626-1648` 只调用一次 `adapter.processStream({ fullStream: withSupersedeGate(withSentinelObservation(withUpcIdentityObservation(withBurstReveal(stream), blockManager), ...), isSuperseded), text: ... })`。

`messageThunk.ts:1505-1508` 在 `processStream` 前先人为发一次 `LLM_RESPONSE_CREATED`（初始 UNKNOWN 占位块）。

⇒ 选项确认：
- **实际流**：`createAgentMessageStream` POST `…/messages` 得到 SSE（`messageThunk.ts:838-886`），SSE 的 `data:` 是**主进程已映射好的 `TextStreamPart` JSON**，直接 `JSON.parse` 后 `enqueue`（`messageThunk.ts:698-749`）——渲染层**不再重排**，完全遵循主进程/kernel 事件顺序。
- **`accumulate` = `true`**（`:1618`）。
- **多 step 之间**：adapter 实例与 `final` 状态**全程复用**（`processStream` 只调一次），所以跨 step 的 `final.reasoningContent` 若未清零会累积。

### 环 4 · 上游真实事件顺序（关键，已证实"可实现逆序"）

**生产确实启用 delta_sink 增量流**：`modules/模块0_核适配层/kernel_guardian.py:1371` → `"EUREKA_DELTA_SINK": "1"`（注入核子进程）。所以走 reasoning 生命周期增量路径。

**reasoning 的"剩余增量"被推迟到单步模型调用返回之后才发**：

`prokaryon/session/execution.py:2492-2512`（`_feed_reasoning`，窗口合并 + 行数上限）
```python
if rstate["chunks"] >= cfg["max_delta_rows"]:
    # R-9：单 turn 行数预算已满——停止流中 flush，剩余缓冲 finalize 一次落账。
    return
...
if byte_hit or char_hit or time_hit:
    self._r_delta_flush(...)
```
`execution.py:2514-2526`（`_finalize_reasoning` 把 `rstate["buf"]` 里剩余的全部一次性 flush，再 `_r_delta_end`）
```python
def _finalize_reasoning(safe: bool) -> None:
    if rstate["started"] and not rstate["ended"]:
        if rstate["buf_len"]:
            self._r_delta_flush(..., time.monotonic())
        self._r_delta_end(...)
```
`execution.py:2545-2554`（**调用顺序**：先 `runner.chat`，返回后才 `_finalize_reasoning`，再 `_finalize`(text)）
```python
try:
    response = runner.chat(messages, tools=tools, cancel=sess.cancel_event, **chat_kwargs)
except BaseException:
    _finalize_reasoning(safe=True); _finalize(safe=True); raise
_finalize_reasoning(safe=False)
_finalize(safe=False)
```
默认阈值：`DEFAULT_DELTA_START_MS=180 / START_CHARS=48 / FLUSH_MS=120 / FLUSH_BYTES=256 / MAX_ROWS=8`（`execution.py` 常量区）。

**推导（已证实机制 + 与环 1/2 合成）**：
- 同一 step 内模型通常「先出 reasoning，再出 text」。reasoning 前 ~8 行/若干窗口随流发出；超过 `max_delta_rows=8` 或末尾不足一个 flush 窗口的部分留在 `rstate.buf`。
- text 在 `runner.chat` 返回前已随 `_feed` 流出（`part.text.started/delta`）。
- `runner.chat` 返回后 `_finalize_reasoning` 才把 reasoning 剩余 flush（`part.reasoning.delta`）并 `part.reasoning.ended` —— **这些 reasoning 事件晚于 text 事件进入 SSE 序**。
- 主进程映射：`part.reasoning.started/delta/ended → reasoning-start/delta/end`（`cherry/main/.../EurekaAgentService.ts:717-750`、`TYPE_MAPPERS` `:900-903`）。执行器按事件到达顺序 `emitChunk`，故渲染层顺序 = 上述逆序。

**对"`reasoning-end` 是否一定先于 `finish`"的回答**：是，`reasoning-end` 一定先于回合级 `finish`（`finish` 由 turn-listener 在 `isTurnComplete` 时补发，`EurekaAgentService.ts:2252-2260`；而 `_finalize_reasoning` 在 `runner.chat` 返回即执行，早于回合收口）。**但"end 先于 finish"不足以避免 bug**——bug 发生在 **delta 级**：reasoning-delta 可晚于 text-delta。

**旁证（真实回合 fixture）**：`cherry/main/.../__tests__/fixtures/bisimulation/chunks_round1.json` 中，step1 = reasoning→text→tool→`finish-step(tool-calls)`，step2 = text→`finish-step(stop)`；该 fixture 的 reasoning 是**做在 text 之前**（说明正常形成），但它是历史/合成序列，没有体现 `max_delta_rows` 截断后 finalize 尾部的逆序（fixture 不是 live 抓的 delta_sink 尾部）。⇒ 「尾部逆序」**当前不可判定为 fixture 已覆盖**，需 live 抓流确认（见证据补强）。

### 环 5 · 绿色等待灯（推断）

`cherry/renderer/src/pages/agents/components/AgentSessionMessages.tsx:835-858`（`messageHasVisibleContent`；THINKING 流式计可见、完成态近空按 <200 隐藏）
`AgentSessionMessages.tsx:903-908`
```ts
const showWorkingIndicator =
  !showDelegatedLoading &&
  ((newestMessage?.role === 'user' && isTopicRunning(topicLoading)) ||
    (newestMessage?.role === 'assistant' &&
      isActiveMessageStatus(newestMessage.status) &&
      !messageHasVisibleContent(newestMessage)))
```
`AgentWorkingIndicator.tsx:57` 即 `[data-agent-working="true"]` 的「呼吸三点 + 文案轮播」工作态演出。

**推断的触发点**（需活测定位，当前不可判定具体哪一个）：
- (a) `text-start` 先 `THINKING_COMPLETE` 收口 thinking 块；若该块完成态内容 < 200 字符（短 reasoning），新块创建到首个 `text-delta` 之间 `messageHasVisibleContent=false` ⇒ 闪灯；
- (b) 每个 `finish-step(tool-calls)` 的 `LLM_RESPONSE_CREATED` 新建 UNKNOWN 占位块（`baseCallbacks.ts:135-140`）；若瞬时只剩 UNKNOWN（被 `messageHasVisibleContent` 忽略）而其它块短暂不可见 ⇒ 闪灯；
- (c) 与主根因同源：think→text 的 `THINKING_COMPLETE` 与 `TEXT_START/首个 TEXT_DELTA` 之间的提交/节流窗口。
（(a)/(b) 两者的共同判据都是 `showWorkingIndicator` 的 `!messageHasVisibleContent`。）

---

## 排序后的根因假设列表

### H1（主根因，高置信）—— reasoning 尾部晚于 text：adapter 无害旁路 + thinkingCallbacks 兜底新建块
- **机制**：kernel delta_sink 的 `_finalize_reasoning` 在 `runner.chat` 返回后执行 + `max_delta_rows=8` 停止流中 flush ⇒ 本 step reasoning 剩余以 `part.reasoning.delta` 晚于 text-delta 发出；adapter 在 `text-start` 已 flush 并清空 `final.reasoningContent`、且 `thinkingCallbacks` 已收口首块（`thinkingBlockId=null`）；迟到 delta 触发「无块→新建块」兜底，新块 append 到正文之后。
- **能解释**：症状③（正文末尾又出现一段思考链，且内容往往是 reasoning 的"后段/剩余"）；也可解释症状①（思考链被拆成前后两段、看起来"奇怪"）。
- **如何证伪**：
  1. live 抓一回合 SSE，按到达序打印 `type`；预期存在 `text-delta...` 之后再出现 `reasoning-delta/reasoning-end`。
  2. 若 SSE 中 reasoning 事件全部严格早于任何 `text-delta`，则 H1 证伪。
  3. 静态消融：把 `max_delta_rows` 调大 / 在 text 首次 `_feed` 前强制 `_finalize_reasoning`，观察末尾 thinking 块是否消失。
- **最小修复落点**（只指路，不执行）：
  - 核侧（首选、治本）：`prokaryon/session/execution.py` —— 在 reasoning→text 切换点（`_feed` 首次文本前）先 `_finalize_reasoning`；或把 reasoning 的 flush 与 text 分离为有序队列、finalize 顺序对齐内容顺序；或提高/分步重置 `max_delta_rows`。
  - 渲染侧（防御、治标）：`AiSdkToChunkAdapter.ts:300-312` + `thinkingCallbacks.ts:135-159` —— 迟到的 `reasoning-delta`（无当前活跃 thinking 段）应并入最近一个 thinking 块或缓冲，而非新建尾部块；或 adapter 记录「本回合已结束 thinking 段」后拒绝/重定向后续 reasoning-delta。

### H2（第二根因 / 放大，代码已证实、影响推断）—— `reasoning-start` 不复位 + thinking 无分段基线
- **机制**：`AiSdkToChunkAdapter.ts:292-299` 不清零 `reasoningContent`；`thinkingCallbacks` 无 `partContentBaseLength` 等价物（对比 `textCallbacks.ts:50-71`）。多 reasoning 段交错且中间无 `text-start` 冲刷时，后段 `THINKING_DELTA` 携带「前段+本段」累计全文。
- **能解释**：症状①（思考链内容重复/前段带进后段）；与 H1 叠加时尾部块可能显示被污染的累计文本。
- **如何证伪**：构造 `reasoning-start A → deltas A → reasoning-start B → deltas B`（中间无 text-start/reasoning-end）喂真 adapter，若第二段 `THINKING_DELTA` 不是纯 B 即 H2 成立。
- **最小修复落点**：`AiSdkToChunkAdapter.ts:292-299`（`reasoning-start` 时若 `reasoningContent` 非空先 flush 或清零）；`thinkingCallbacks.ts` 引入与 text 对称的段基线。

### H3（次要，推断）—— 每工具步 `LLM_RESPONSE_CREATED` 制造占位边界
- **机制**：`AiSdkToChunkAdapter.ts:385-387` 每个 `finish-step(tool-calls)` 发 `LLM_RESPONSE_CREATED` → `baseCallbacks.ts:135-140` 新建 UNKNOWN 占位块。
- **能解释**：症状②（绿色等待灯在边界闪现）的一部分；不解释尾部 reasoning。
- **如何证伪**：live 观察：若闪烁只出现在工具步边界且伴随 UNKNOWN 块创建，则 H3 成立；消融（去掉该 `LLM_RESPONSE_CREATED`）后闪烁消失则证实。
- **最小修复落点**：`AiSdkToChunkAdapter.ts:385-387`（多 step agent 流里不必要的占位块创建）或 `AgentSessionMessages.tsx:903-908`（显式排除瞬时 UNKNOWN-only 窗）。

### H4（已证实=丢弃，排除性）—— finish 残留 reasoning 无消费者
- **机制**：`AiSdkToChunkAdapter.ts:470-490` 写 `response.reasoning_content`；`baseCallbacks.onComplete` 不读它、`onLLMResponseComplete` 未定义。
- **能解释**：**不是**尾部来源；是「最后一段 reasoning 若缺 `reasoning-end` 会静默丢失」。
- **如何证伪/确认**：构造以 `reasoning-delta` 结尾、无 `reasoning-end`、直接 `finish` 的流，断言不产生 thinking 块（证明被丢弃）。
- **最小修复落点**：若需保留，`baseCallbacks.onComplete` 或自定义 `onLLMResponseComplete` 消费 `reasoning_content`。

### H5（待证）—— 绿色等待灯具体触发点
- **机制候选**：(a) 短 reasoning 完成态 <200 被隐藏；(b) UNKNOWN-only 窗；(c) THINKING_COMPLETE→首 TEXT_DELTA 的提交窗（见环 5）。
- **如何证伪**：CDP 活测，在 think→text 边界采样 `data-agent-working` 锚 + 当时 `messageHasVisibleContent` 求值输入（各块 type/status/content）。
- **最小修复落点**：`AgentSessionMessages.tsx:903-908`（工作态判据）/ `AgentWorkingIndicator` 挂载时机。

> 排序理由：H1 是唯一能把「正文之后」与「代码确定的 finalize 顺序 / 行数上限」直接连起来、且不依赖 UI 瞬态的机制；H2 是已证实的潜在污染源；H3/H5 主要解释闪灯；H4 是排除项。

---

## 测试缺口清单

1. **`cherry/renderer/src/aiCore/chunk/__tests__/AiSdkToChunkAdapter.test.ts`**
   - 覆盖：`finish` 的 finishReason 错误映射（`:65-120`）、`finish-step` 的 opencode token 回退（`:122-146`）。
   - **未覆盖**：任何 `reasoning-start/delta/end`；`text-start` 冲刷 reasoning；多段 reasoning 交错正文；reasoning 晚于 text；`finish` 携带未冲刷 `reasoningContent`；`reasoning-start` 不复位的残留；`finish-step(tool-calls)→LLM_RESPONSE_CREATED` 的多次派发。

2. **`cherry/.../services/messageStreaming/__tests__/blockOrderDirectDrive.test.ts`**
   - 覆盖：text 交错（A text → tool → B text，且 A 缺 `text-end`）的块序/内容隔离（`:257-284`）、UPC 观测层承重性消融（`:286-317`）。
   - **未覆盖**：fixture `chunks_fail_b5.json` / `chunks_control_b5.json` **完全不含 reasoning**（只 `raw/text-*/tool-call`，已核实）。因此「多段 reasoning 交错正文」「reasoning 晚于 text」「reasoning 残留 finish」全部零覆盖。

3. **`cherry/.../store/thunk/__tests__/streamCallback.integration.test.ts`**
   - 覆盖：回调层处理 thinking（`:447-474`），但用 `createMockCallbacks`（real `createCallbacks` + `BlockManager`，`processChunks` 直喂 `Chunk[]`，**绕过 `AiSdkToChunkAdapter`**），且是**单段连续 thinking**（START→DELTA×3→COMPLETE），无 text 交错、无多段、无迟到 delta。

4. **整体缺口（建议补的最小用例集）**：
   - `AiSdkToChunkAdapter` 真身：`[reasoning-start, deltas, text-start, text-deltas, reasoning-delta(迟), reasoning-end, finish]` → 断言迟到 reasoning 不产生「正文后新块」或按新契约合并（对应 H1）。
   - `[reasoning-start A, deltas A, reasoning-start B, deltas B, ...]`（无 text-start）→ 断言第二段不携带 A（对应 H2）。
   - `[reasoning-delta, finish]`（无 reasoning-end）→ 断言残留的归属（丢弃/保留，对应 H4）。
   - `blockOrderDirectDrive` 增加 reasoning 交错 fixture（当前 fixture 无 reasoning），复用 `derive_blockorder_fixtures.mjs` 派生而非手写。
   - 回调层：`THINKING_COMPLETE → 无活跃块` 的迟到 `delta` 是否新建尾部块（对应 H1 的 thinkingCallbacks 兜底）。
   - live/MDLT（通道 B）：抓真实 delta_sink 全程 SSE 事件序，断言「同一 step 内 reasoning 事件不晚于该 step 的 text-delta」；这是 H1 的直接证伪/证实用例。

---

## 证据补强建议（只读阶段未做，供后续活测叶）

- 抓一次真实回合的 SSE 原始事件序（`POST /v1/agents/.../messages`），按 `type` 记录到达顺序与 part id；重点看是否存在 **`text-delta` 之后仍出现 `reasoning-delta`**（H1 判据）。
- 同回合导出声书/DB `rm_part` 与 renderer store 的 block 终态序，核对「正文后 thinking 块」是否来自**迟到 reasoning** 而非「finish 残留」。
- 在 think→text 边界采样 `[data-agent-working]` 锚与各块 `type/status/content`，定位 H5 的具体触发点。

---

### 已证实 / 推断 / 当前不可判定 标注汇总

| 结论 | 状态 |
|---|---|
| adapter `reasoningContent` 只在 text-start/reasoning-end 清零，reasoning-start 不清零 | 已证实（代码） |
| `THINKING_DELTA.text` 是累计全文 | 已证实（代码） |
| `finish` 残留 reasoning 在渲染层无消费者（被丢弃） | 已证实（代码 + 排除性） |
| `finish-step(tool-calls)` 每步发一次 `LLM_RESPONSE_CREATED` | 已证实（代码） |
| agent 直驱路径单 adapter / 单 `final` / `accumulate=true` / 单次 `processStream` | 已证实（代码） |
| 生产启用 `EUREKA_DELTA_SINK=1` | 已证实（kernel_guardian:1371） |
| delta_sink 在 `runner.chat` 返回后才 finalize reasoning，且 `max_delta_rows=8` 后停流中 flush | 已证实（代码） |
| ⇒ reasoning 尾部可晚于 text-delta 到达渲染层，并触发 thinkingCallbacks 新建尾部块 | 机制已证实（代码合成推导）；**实测确认待 live 抓流** |
| 多段无冲刷时 thinking 累计污染 | 代码已证实风险；**实际触发条件为推断** |
| 绿色等待灯的具体触发点 | 推断/当前不可判定（需 CDP 活测） |
| 真实生产回合是否稳定出现「尾部逆序」 | 当前不可判定（需 live SSE 取证） |
