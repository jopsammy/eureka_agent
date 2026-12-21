# W2 修复提案 —— #8 并行渲染失配 + 收口误判（精确文件 + 行 + 补丁草案）

> 上游报告：`w2_report.md`（同目录）。本文件只给提案，不改产品代码；落位权归对应支线（F17/F19）。
> 优先级：P0 = 因②热修（跨回合迟到帧的配对健壮性，低成本高收益）；P1 = 因①可观测与收敛防误判；P2 = 投递积压段位定位与根治（F17 域）。

---

## P0-1 `mapSubagentFinish` 补齐 `childSessionId/parentSessionId` 映射（因②·主键缺失）

**文件**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:561-572`

**现状**：`subagent-finish` 帧只映射 `ref/anchorPath/status/decision`——而桥合成器（`u0_task_subagent_synthesizer.py:175-183`）**本来就带 `childSessionId`**；渲染层注释（`subagentCallbacks.ts:536`）明示"按**主键 childSessionId（优先）**"。当前恒丢主键 ⇒ 恒走 ref 回退 ⇒ task 类完成帧的匹配面被削弱（ref 仅单键、且跨回合/重键后易漂移）。

**补丁草案**（对齐 `fieldOf` 口径）：
```ts
function mapSubagentFinish(event: KernelEvent): TextStreamPart<any> {
  return {
    type: 'raw',
    rawValue: {
      type: 'subagent-finish',
      ref: asString(fieldOf(event, 'ref')),
      anchorPath: asString(fieldOf(event, 'anchorPath')),
      status: asString(fieldOf(event, 'status')),
      decision: asString(fieldOf(event, 'decision')),
      // W2 提案：桥合成器已产 childSessionId/parentSessionId（synthesizer:175-183），
      // 补齐映射使渲染层主键配对（subagentCallbacks.ts:236 findBlockIdByKey 首查）生效。
      childSessionId: asString(fieldOf(event, 'childSessionId')) || undefined,
      parentSessionId: asString(fieldOf(event, 'parentSessionId')) || undefined
    }
  } as unknown as TextStreamPart<any>
}
```
**兼容性**：纯字段增补；治理类 finish（无 childSessionId）不受影响（undefined 走原 ref 回退）。已有测试面：`EurekaAgentService.f19r4.test.ts`（ref 断言）不变式保持。

---

## P0-2 跨回合迟到帧的主题域迟绑（因②·配对表补健壮性）

**文件**：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:236-261`（`findBlockIdByKey`）与 `:537-570`（`handleSubagentFinish`）

**现状**：配对表 per-callbacks 实例 + 库存扫描限定 `block.messageId === assistantMsgId`（仅当前回合）。迟到帧进入新回合实例 ⇒ 双重不命中 ⇒ 块永不收口（转由自愈轮询兜底，重负载下加剧轮询风暴）。

**补丁草案**（两段）：

A. `findBlockIdByKey` 增加 topic 域回退（复用现成 `hasRestoredBlockInTopic` 的遍历口径；只读、只在前两级未命中时启用）：
```ts
// 第三级：topic 域回退（W2：交付积压下的跨回合迟到帧——findBlockIdByKey 的双不命中路径）。
// 语义：同 topic 内同 childSessionId/ref 的 SUBAGENT 块 = 迟到帧的真实归属块；
// 命中后写入 per-instance 缓存（本回合后续 finish 仍走快路径）。
const topicFallback = (cid: string | null, ref: string): string | null => {
  const state = getState()
  for (const block of Object.values(state.messageBlocks.entities)) {
    const sub = block as SubagentMessageBlock | undefined
    if (!sub || sub.type !== MessageBlockType.SUBAGENT) continue
    const msg = state.messages?.entities?.[sub.messageId] as { topicId?: string } | undefined
    if (!msg || msg.topicId !== topicId) continue
    if (cid ? sub.childSessionId === cid : sub.ref === ref) {
      if (cid) childToBlockIdMap.set(cid, sub.id)
      refToBlockIdMap.set(ref, sub.id)
      return sub.id
    }
  }
  return null
}
```
（在 `findBlockIdByKey` 末尾 `return topicFallback(cid, ref)`；并给该路径加 `logger.info('SUBAGENT block late-bound via topic fallback', {...})` 供活测判读。）

B. `handleSubagentFinish` 未命中时不再只 warn：升级为"warn + 主题域迟绑重试 + 兜底对账标记"：
```ts
if (!blockId) {
  const lateBound = topicFallback(normalizeChild(event.childSessionId), ref)
  if (!lateBound) {
    logger.warn('[subagent-finish] No matching SUBAGENT block found (topic fallback also missed)',
      { ref, childSessionId: event.childSessionId ?? null, topicId })
    // 提案：置 topic 级 dirty，交既有 AgentMessageDataSource 快照对账兜底（不新建通道）
    return
  }
}
```

## P0-3 `onToolCallComplete` 的跨回合迟绑（因②·工具块）

**文件**：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/toolCallbacks.ts:110-119`

**现状**：`toolCallIdToBlockIdMap` per-instance；旧回合 task 工具的 `tool.success` 迟到 ⇒ `No existing block found` ⇒ 旧 tool 块永久停在 PENDING（本次 3 例实锤）。

**补丁草案**：
```ts
const existingBlockId = toolCallIdToBlockIdMap.get(toolResponse.id)
toolCallIdToBlockIdMap.delete(toolResponse.id)

// W2 提案：跨回合迟到 completion 的主题域迟绑——按 metadata.rawMcpToolResponse.id 反查
// topic 内的 TOOL 块（与 subagentCallbacks 的 topicFallback 同构；命中即补终态）。
let resolvedBlockId = existingBlockId
if (!resolvedBlockId && toolResponse?.id) {
  for (const block of Object.values(store.getState().messageBlocks.entities)) {
    const b = block as ToolMessageBlock | undefined
    if (!b || b.type !== MessageBlockType.TOOL) continue
    const msg = store.getState().messages?.entities?.[b.messageId] as { topicId?: string } | undefined
    if (!msg || msg.topicId !== topicId) continue
    if (b.metadata?.rawMcpToolResponse?.id === toolResponse.id) { resolvedBlockId = b.id; break }
  }
}
if (!resolvedBlockId) { logger.error(/* 原文 + fallback-missed 标注 */); return }
```
（注意：`toolCallbacks` 现有闭包无 `topicId` 注入，需在 `createToolCallbacks` deps 增补 `topicId`——`callbacks/index.ts` 装配点同步传参；改动量为 4 处。）

---

## P1-1 收敛防误判：投递积压态下抑制/绕行 D_div（「收口错误」防再犯）

**文件**：`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:241-304`（tick）+ `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1101-1122`（onConverge 接线）

**机制**：D_div 判据只看"15s 无事件 + 核 idle"，无法区分「通道死」与「通道活着但在积压排空」。本批实测：事件间隔 86s（积压突发间隙）触发条件成立，而通道健康。

**补丁草案**（择一或组合）：
1. **积压在场判据**：GES 层暴露"最近一次事件的核时间戳 vs 本地时刻"（或在主进程入口为每个 raw 事件附 `__kernelTs`）；sentinel 在 `now - lastEventAt >= T_DIV` 且 **存在未排空积压证据**（如 GES `pendingLagMs > T_DIV`）时**不触发 D_div**，改为拉长窗口（如 `T_DIV_BACKLOG = 120s`）。
2. **收敛前必先核真相**：现在 `tryResumeOnSentinel` 仅在 `isConnectionRecoveryEnabled() && hasBinding` 时先行；提案改为**无条件先做一次核态拉平**（桥 `/api/session/:id/message` 直查终态），成功即 `settled`，失败才走错误呈现——把"误报中断"降为最后一档。
3. **错误文案前置条件**：`TURN_CONVERGED_TEXT` 增加"（通道积压/事件延迟场景请先重试刷新）"类提示，避免人类把误报当成真失败（低成本兜底）。

## P1-2 投递时延可观测化（积压可见性，全局盲区）

**落点建议**（F17 域，低成本）：主进程 `probeEvent`（`EurekaAgentService.ts:288`）已在投递点；为 raw/核心 6 类事件附 `kernelTs`（桥 envelope 已含 `time.created/updated` 或事件 id 内嵌时间），聚合为 `deliveryLagMs` 直方图（p50/p99/max）入 blackbox ring（`services/blackbox/index.ts` 的 `rendererProbe` 同款节拍），并暴露于 GES `isConnected` 邻近读面。
- 触发式告警：`deliveryLag > 30s` 时 `logger.warn('event delivery backlog', {lagMs, sessionId})`——本批若有此探针，00:57-01:09 的积压可即时定谳（现只能事后复算）。

## P1-3 F20 自查项（登记）

F20 B6（10-07 16:27）修改过 `subagentCallbacks.ts`（re-put guards / onError guard）。请 F20 自查：
- re-put guard 对"迟到 finish 帧命中旧块"路径是否有副作用（尤其与 P0-2 迟绑的组合语义）；
- `F20B6SubagentRePutGuards.test.ts` 是否覆盖跨回合迟到形态（当前样本为同回合）。

---

## P2 投递积压段位定位与根治（F17 域·主修）

**现状**：四段候选未定（`w2_report.md` §五 U1）。**定位工具已存在**：桥侧 `F17R6_ST1_BRIDGE_TRACE`（`u0_http_bridge.py:112-144,1784,1800,1862`，「in/out/stat」逐帧时间）——在共享桥上启用后，一次积压复现即可切段：
```powershell
# 复现前（仅测试桥，勿动 live 桥 27488）：
$env:F17R6_ST1_BRIDGE_TRACE = "test_reports/f21/r10/w2_followup/bridge_trace.jsonl"
```
**候选段与验方**：
1. kernel→bridge：trace 的 `in` 时刻 − 核 part 时刻；
2. bridge→GES：trace 的 `out` 时刻 − `in` 时刻 + 桥队列深度（`_st1_trace` 已带 `qlen`）；
3. GES→dispatch：主进程 probe 时刻 − GES 收帧时刻（需 P1-2 探针）。
**根治方向（待段位定谳后择一）**：共享桥多客户端 loop 的编码吞吐（批量编码/复用 buffer/按客户端背压丢非终态）或主进程消费循环饱和（taps 让出/异步化）。

---

## 四、回归与复现配方（供修复批验收）

### 通道 A（过饱和机械化）——必测用例（红先证）
1. **跨回合迟到 finish 迟绑**（对应 P0-2）：单测构造 回合N 建 SUBAGENT 块（childSessionId=X）→ 结束回合N 的 callbacks 实例 → 回合N+1 用新实例投递 `subagent-finish{childSessionId:X}` ⇒ 断言：**回合N 的块被正确置 DONE**（现红：No matching；修后绿）；反事实臂：无 topic 回退时断言 miss（RED 留档）。
2. **跨回合迟到 tool.success 迟绑**（P0-3）：同构，断言旧 TOOL 块收终态；反事实臂同上。
3. **同回合语义不回归**：现 `SubagentBatchParallel` / `SubagentBlockPersistIdempotency` / `blockOrder` 全量。
4. **sentinel 积压抑制**（P1-1）：注入 `pendingLagMs=T_DIV×2` ⇒ 断言 D_div 不触发；`pendingLagMs=0` 且真断流 ⇒ 触发（区分力红先证）。

### 通道 B（MDLT 活体）——复现配方（标定用）
- 触发路径：隔离实例（offset-1xx，`--no-kill`）+ 提示词 `N 路并行 task + M 跳`（N≥8、M≥2 逼近峰值）→ **同时**在另一进程用共享桥/核制造次生负载或对 GES 消费侧施加节流（仅测试环境），直至 `deliveryLagMs` 探针 >30s；
- 机判判据：`[subagent-finish] No matching` 或 `[onToolCallComplete] No existing block found` 命中数 >0（= 复现）；且 `deliveryLag > 30s` 在场（= 根因条件在场）；
- 已知陷阱规避：多行提示词注入（逐行 insertText）；实例需先 `跳过引导` + `#/agents`；API 建会话显式 `model`；清场用 launcher 树（勿杀共享桥/核）。

---

## 五、非提案（明确不建议）

1. **不建议**把配对表改成"全局跨回合常驻映射"——会回收 F19 刻意防的历史残留误命中；应走 P0-2/3 的**只读迟绑 + 主题域限定**。
2. **不建议**直接放大 T_DIV 到分钟级（掩盖真断连）；正确做法 = P1-1 的积压在场判据 + 核真相先行。
3. **不建议**在 F21 侧修——本问题根在投递链与渲染一致性（F17/F19 域）；F21 侧仅需协同登记（R10 W7 收口时附本报告）。
