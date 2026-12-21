# D5 红先证（两跑）· run=20261126T041422Z

> 承重判据 = `EurekaAgentService.mapToTextStreamPart` 对 durable `session.next.text.*` 的识别与文本可达。
> 「红」= 喂 **A3 前原始形** `part.text*`（复现 G20 原始缺陷：durable 文本不被 EAS 识别）；
> 「绿」= 喂 **A3 映射后** `session.next.text.*`（A3 已落地）。同一断言两输入，均真实 EAS 求值，不改产品。

## RED —— `p1_frames/red_raw_vitest.txt`（D5_INPUT=raw）
- 结果：**4 failed / 1 passed**（第 5 例 emit 在 raw 模式 no-op 跳过）。
- 失败原文（缺陷真实复现，非恒真）：
  - m1+m2：`AssertionError: expected [] to include 'text-start'`（`part.text*` 未映射 → 无 text-start）
  - m2b：`AssertionError: expected '' to be 'FullText'`（单条形原始 `part.text` → EAS 取不到文本）
  - m4：`TypeError: Cannot read properties of undefined (reading 'id')`（无身份帧）
  - m5：`AssertionError: expected +0 to be 1`（无 started/ended）
- 结论：RED 成立，缺陷可复现、断言非恒真。

## GREEN —— `p1_frames/green_mapped_vitest.txt`（D5_INPUT=mapped）
- 结果：**5 passed**（m1+m2 / m2b / m4 / m5 / emit）。
- 证明 A3 映射后三态齐、`text-delta` 累文 == 期望全文（"Hello" / "FullText"）、身份字段可采、无重复。

## 辅助 GREEN（真 store 归类）
- `p1_frames/green_store_renderer.txt`：真 EAS 产物 → 真 `setupChannelStream`→`AiSdkToChunkAdapter`→`BlockManager`→redux store，assistant 块归类 **MAIN_TEXT**、内容 == "Hello"，无 `unknown` 型块携带正文。

## LIVE（见 verdict §三与 p2_live/）
- 真核（deepseek-flash）回复 `EUREKA-D5-OK` 经桥 A3 → `session.next.text.started/delta/ended` → 真 EAS → 真 store 归 MAIN_TEXT（含 marker）。
