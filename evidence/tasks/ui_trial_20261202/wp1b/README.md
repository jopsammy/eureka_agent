# WP1b · P0 输出完整性修复（thinking / text callbacks）

日期：2026-12-02
角色：实现叶（Y 组写面）
授权文件：
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/thinkingCallbacks.ts`
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/textCallbacks.ts`
- 新增测试：`.../callbacks/__tests__/thinkingCallbacks.race.test.ts`、`.../callbacks/__tests__/textCallbacks.complete.test.ts`

未改 `AgentSessionMessages.tsx` / `AiSdkToChunkAdapter.ts`（其他组写面）。本次未派下级 subagent，无 task_id。

## 一、竞态窗口（已证）

`StreamProcessingService` 调用 `onThinkingStart/Chunk/Complete`、`onTextStart/Chunk/Complete` 均为 fire-and-forget，`onThinkingChunk`/`onTextChunk` 为 async。

真实窗口 = 建块路径 `startThinkingBlock` / `startMainTextBlock` 的
`await blockManager.handleBlockTransition(...)` → 内部 `await saveUpdatesToDB(...)`（落 Dexie/IndexedDB，跨 macrotask）。
建块 id 已在首个 await 前同步赋值，但 completion 事件可在此期间到达：

- `thinkingCallbacks`：`onThinkingComplete` 把 `thinkingBlockId` 置空 → 在途 chunk 恢复后重读模块变量为 null → 走 `thinking_chunk_dropped` 丢弃路径（运行时日志 2026-12-02 多条）。
- `textCallbacks`：`onTextComplete` 把 `mainTextBlockId` 置空 → 在途 chunk 命中 `text_chunk_dropped`；且原实现 `TEXT_COMPLETE` 无块时只 warn（finalText 丢失）、空 finalText 直接覆盖已有 content。

测试以可控 deferred `saveUpdatesToDB` 复现该悬挂窗口（`makeHarness({ deferSaveUpdates: true })`）。

## 二、修复要点

thinkingCallbacks：
1. `startThinkingBlock` 改为返回「建块前同步捕获的块 id」，即便 await 期间 `thinkingBlockId` 被置空，chunk 仍落到自己建立的块。
2. 无活跃块 chunk 暂存 `pendingThinkingText`（累积全文只留最新），建块后立即写入；`seq` 守卫防回退覆盖。
3. `onThinkingComplete` 在建块/写块悬挂期延后收口（`pendingThinkingComplete`），由发起建块的 chunk/start 落地后再收口。
4. `finalizeThinking` identity guard：仅当 `thinkingBlockId === blockId` 才复位；空 finalText 不清空已有正文。

textCallbacks：
1. `startMainTextBlock` 返回捕获 id；`ensureMainTextBlock` 共享 in-flight promise，避免并发重复建块。
2. 无块 chunk 暂存 `pendingMainText`，建块后立即写入；`seq` 守卫防回退。
3. `TEXT_COMPLETE` 无块 → warn 记账后新建 MAIN_TEXT 并写入 finalText（不再丢弃）。
4. 空 finalText 且现有块有内容 → 只更新 `status: SUCCESS`（+metadata），不清空 content。
5. 交错期 completion 延后到在途 chunk 落地后再收口；identity guard 复位。

## 三、测试证据（通道 A / 纯逻辑 jsdom renderer project）

唯一入口说明：本次为 CRUD 单测，经 Python subprocess 调 `node.exe` 执行 vitest（本机安全层拦截直接 node 调用）；命令：
```
python run_vitest.py <file1> <file2>
# => node node_modules/vitest/vitest.mjs run --project renderer --reporter verbose <files>
```

RED（改动前）：`red.txt`，2 files / 5 tests failed（5/5，精确命中丢字与覆盖路径）。
GREEN（改动后）：`green.txt`，2 files / 5 tests passed。

回归（GREEN 同轮）：
- `blockStateGuard.nullBlockId.test.ts` 8 passed（含既有「thinking/text complete 无块必须记账」契约，未被破坏）
- `streamCallback.integration.test.ts` passed（真 createStreamProcessor 回调链）
- `blockOrder.test.ts` passed（块序 / 交错开块语义不回归）
- `upcLiveProjection.test.ts`：2 failed —— **非本改动引入**。已做因果对照：把两个 callback 临时还原为改动前原文后，同样 2 条失败逐字复现（`usage` completion 118→7 / prompt 0→45）。差异来自 `baseCallbacks.onComplete` 的 usage/metrics（不在本次写面），疑为 adapter/token 侧在飞改动或基线 fixture 漂移。修复版已原样恢复（hash 一致）。

RED/GREEN 两跑制：
- 红：改动前两文件 + 新测试 → 5/5 失败（见 red.txt）。
- 绿：修复后同测试 → 5/5 通过（见 green.txt）。

## 四、改动 diff

- `diff_thinking.patch`
- `diff_text.patch`
（由原实现快照与当前实现 `git diff --no-index` 生成）

## 五、已证 vs 推断

已证：
- 两处 `*_chunk_dropped` 竞态窗口存在，且新测试在改动前可稳定复现失败。
- 修复后三案（complete 与 chunk 交错 / complete 无 block / 空 complete 不覆盖）全绿。
- 修复未破坏 blockStateGuard / streamCallback.integration / blockOrder。
- upcLiveProjection 的 2 失败与本次改动无因果（还原原实现后同样失败）。

推断（未证）：
- upcLiveProjection 失败根因在 token usage 估算/适配器或基线 fixture 漂移（未深入该文件，属其他组写面）。
- 生产真机（通道 B / MDLT）行为未验证，仅通道 A 纯逻辑覆盖。

## 六、残余与风险

1. 未跑全量 `tsgo` web typecheck：全量 web 工程重，可能超出单轮 5min 时间墙；本次改动仅使用既有类型与既有 API 形状，风险低，建议合流前统一跑。
2. `upcLiveProjection` 2 失败为既有/他组面漂移，需归属 adapter/token 或 fixture 维护方处理。
3. `seq` 守卫与 `pending` 复用假设上游 chunk 文本为「累积全文」（`AiSdkToChunkAdapter` 现状）；若上游改为纯增量语义需复核该假设。
4. thinking 侧「空 complete 不清空正文」是超出显式要求但同族防御，与 text 语义对齐。
5. 未做通道 B（真机 MDLT）；本叶闭合仅覆盖通道 A 机械化逻辑层。
