# leafR — 思考链尾部乱序：渲染层纵深防御修复（3 处修复 + 红先证）

> 角色：渲染侧修复叶（业务攻坚 leaf）。边界：仅改 3 个产品文件 + 对应测试 + 本证据文件；未动 `public/`、`src/main/`、`.eureka/`、`BlockManager.ts`、`callbacks/index.ts`、`newMessage.ts`、`sessionFlowIdempotency.ts`。
> 代码根：`cherry-studio-v1.9/src/renderer/src/`（下文文件名省略该前缀）。
> 日期：2026-12-04。根因已由上游/取证叶证实，本叶不复查，只做纵深防御与绿灯闪现消除。
> 复跑命令均经 Python subprocess：`python run_pnpm.py <script> <file>`。

---

## 0. 结论摘要

一句话：核侧 reasoning 尾部迟到（排在 text 之后）在渲染层被三重兜住——(A) 适配器 `reasoning-start` 分段复位防跨段累计；(B) 迟到 reasoning 并入最近收口的 THINKING 块，不再新建块尾插正文后；(C) 回合进行中近空 SUCCESS 思考仍计可见，消除「思考→正文」间隙的整条消息滤除与工作灯闪现。三处均红先证→修复→绿。

---

## 1. 改动摘要（file:line）

### 修复 A — `aiCore/chunk/AiSdkToChunkAdapter.ts`（分段复位）

- `case 'reasoning-start'`（约 292-301 行）：进入分支先 `this.emitThinkingCompleteIfNeeded(final)`（若上一段攒有未冲刷 reasoningContent，先发 `THINKING_COMPLETE` 并清零），再设 `final.reasoningId = chunk.id` 并发 `THINKING_START`。其余分支未改。
- 效果：无 `reasoning-end`/`text-start` 的跨段场景下，第二段 `THINKING_DELTA.text` 不再混入第一段。

### 修复 B — `services/messageStreaming/callbacks/thinkingCallbacks.ts`（迟到 reasoning 并入最近思考块）

闭包新增状态（约 30-37 行）：`lastFinalizedThinkingBlockId` / `lastFinalizedThinkingContent` / `lastAppliedThinkingText` / `mergeTail`。

- `applyThinkingChunk`（约 85-93 行）：写入时同步 `lastAppliedThinkingText = text`。
- `finalizeThinking`（约 109-112 行）：收口后记录 `lastFinalizedThinkingBlockId = blockId`、`lastFinalizedThinkingContent = finalText || lastAppliedThinkingText`。
- `startThinkingBlock` 新建块路径（约 71-75 行）：清空 `lastFinalizedThinkingBlockId` / `lastFinalizedThinkingContent` / `lastAppliedThinkingText` / `mergeTail`，防新 step 并进旧块。
- `onThinkingStart`（约 144-145 行）：`mergeTail` 非空时先清空（合法新 step 走新建）。
- `onThinkingChunk` 的 `!currentBlockId` 分支（约 159-181 行）：`mergeTail` 非空，或 `lastFinalizedThinkingBlockId && blockManager.lastBlockType === MAIN_TEXT` 时进入并入模式——首次设 `mergeTail = { blockId, base }`，把块内容更新为 `base + text`、`status=SUCCESS`（保持收口、不 reopen STREAMING）、保留 `thinking_millsec`；**不新建块、不设 `thinkingBlockId`**，return。否则维持原「无块→新建」行为。
- `onThinkingComplete`（约 206-220 行）：`mergeTail` 非空时把块内容更新为 `base + (finalText || '')`、SUCCESS，清空 `mergeTail` 与 `lastFinalized*`，return（不 warn）。
- 既有 seq 守卫 / pending / commit 语义未改；`thinkingCallbacks.race.test.ts` 全绿。

### 修复 C — `pages/agents/components/AgentSessionMessages.tsx`（回合进行中近空思考计可见）

- `messageHasVisibleContent` 的 THINKING 分支（约 852-855 行）新增：`if (isActiveMessageStatus(m.status)) return true`（在 STREAMING 判定之后、近空判定之前）。`isActiveMessageStatus` 文件顶部已 import（line 56），无新增导入；`showWorkingIndicator` 表达式本身未改。

### 测试

| 文件 | 用例 | 红证（修复前） |
|---|---|---|
| `aiCore/chunk/__tests__/AiSdkToChunkAdapter.test.ts`（新增 describe @148） | `reasoning-start A → delta A → reasoning-start B → delta B`（无 text-start/reasoning-end）断言最后 `THINKING_DELTA.text === 'BBB'`、不含 AAA，且 A 段 `THINKING_COMPLETE` 已发。 | `expected 'AAABBB' to be 'BBB'` |
| `services/messageStreaming/callbacks/__tests__/thinkingCallbacks.lateReasoning.test.ts`（新增，真 BlockManager + 真 thinking/text callbacks） | `THINKING_START → DELTA(R1) → COMPLETE(R1) → TEXT_START → DELTA(T) → DELTA(late R2) → COMPLETE(late R2)`：断言仅 1 个 THINKING 块、仍在 MAIN_TEXT 之前、content 含 R1+R2、状态 SUCCESS。 | `expected [...2 items...] to have a length of 1 but got 2` |
| `pages/agents/components/__tests__/AgentSessionMessages.r14e.test.tsx`（新增 W7 @393；`mkBlock` 扩展为 THINKING 也带 content @209） | 活跃 assistant（processing）+ SUCCESS 近空（<200）THINKING ⇒ 消息上屏且无 `[data-agent-working="true"]`。 | `器械自检：活跃回合消息应上屏: expected null not to be null` |

---

## 2. 红 → 绿原始输出（复算命令 + 关键行）

### 2.1 适配器（红）

`python run_pnpm.py test:renderer src/renderer/src/aiCore/chunk/__tests__/AiSdkToChunkAdapter.test.ts`

```
× reasoning-start B flushes segment A so the second-segment THINKING_DELTA is pure B
  → expected 'AAABBB' to be 'BBB' // Object.is equality
Received: "AAABBB"
Tests  1 failed | 11 passed (12)
EXIT_CODE = 1
```

### 2.1 适配器（绿）

```
✓ ...reasoning segment reset... > reasoning-start B flushes segment A so the second-segment THINKING_DELTA is pure B 3ms
Test Files  1 passed (1)
     Tests  12 passed (12)
EXIT_CODE = 0
```

> 注：该文件位于 `src/renderer/src/aiCore/**`，属 `renderer`（jsdom）project；`test:aicore`（`--project aiCore`，仅含 `packages/aiCore/**`）匹配不到它。故按仓库既有配置用 `test:renderer` 复跑，补 `test:aicore` 的等价语义。已按任务命令执行 `test:aicore` 并留证：
>
> ```
> > vitest run --project aiCore "src/renderer/src/aiCore/chunk/__tests__/AiSdkToChunkAdapter.test.ts"
> No test files found, exiting with code 1
> filter: src/renderer/src/aiCore/chunk/__tests__/AiSdkToChunkAdapter.test.ts
> projects: aiCore
> include: packages/aiCore/**/*.{test,spec}.{ts,tsx}, packages/aiCore/**/__tests__/**/*.{test,spec}.{ts,tsx}
> EXIT_CODE = 1
> ```

### 2.2 迟到 reasoning 并入（红）

`python run_pnpm.py test:renderer src/renderer/src/services/messageStreaming/callbacks/__tests__/thinkingCallbacks.lateReasoning.test.ts`

```
× thinking 迟到尾部 reasoning 并入最近思考块 > ...
  → expected [ { id: 'test-uuid-1', …(7) }, …(1) ] to have a length of 1 but got 2
Test Files  1 failed (1)
     Tests  1 failed (1)
EXIT_CODE = 1
```

### 2.2 迟到 reasoning 并入（绿）

```
✓ ...THINKING(R1) → TEXT(T) → late THINKING(R2)：并入 R1 块、仍先于正文、不尾插第二块 16ms
Test Files  1 passed (1)
     Tests  1 passed (1)
EXIT_CODE = 0
```

### 2.3 可见性绿灯闪现（红）

`python run_pnpm.py test:renderer src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r14e.test.tsx`

```
× W7【回合进行中近空思考计可见】...
  → 器械自检：活跃回合消息应上屏: expected null not to be null
Test Files  1 failed (1)
     Tests  1 failed | 6 passed (7)
EXIT_CODE = 1
```

### 2.3 可见性绿灯闪现（绿）

```
✓ W7【回合进行中近空思考计可见】活跃 assistant + SUCCESS 近空 THINKING ⇒ 不滤除、锚缺席  ... 
Test Files  1 passed (1)
     Tests  7 passed (7)
EXIT_CODE = 0
```

---

## 3. 回归 / typecheck

| 运行 | 结果 |
|---|---|
| `test:renderer thinkingCallbacks.race.test.ts` | 2/2 PASS（既有竞态语义未破） |
| `test:renderer blockOrderDirectDrive.test.ts` | 4/4 PASS（adapter+callbacks 块序；canvas/xterm stderr 为 jsdom 既有噪声，EXIT 0） |
| `test:renderer streamCallback.integration.test.ts` | 10/10 PASS（thinking block SUCCESS 等集成语义未破；同有 jsdom/window.api stderr 噪声，EXIT 0） |

**typecheck（`python run_pnpm.py typecheck:web`）— EXIT 2，全部与本改动无关（均未触及）：**

1. `src/main/services/idepanel/traceAggregator.ts(308,11): TS2322` —— 主进程文件，本叶未触碰。
2. `src/renderer/src/components/app/__tests__/SemGuiSidebar.f702.test.tsx(90,64): TS2345` —— 既有测试文件，本叶未触碰。
3. `src/renderer/src/pages/home/Inputbar/tools/__tests__/SemGuiInputbarTools.f702.test.tsx(52,31): TS2554` —— 既有测试文件，本叶未触碰。

本叶改动的 3 个产品文件与 3 个测试文件在 typecheck 输出中无任何报错。

---

## 4. 设计判定与残差

1. **并入模式用 `smartBlockUpdate(..., isComplete=true)`**：强制立即落库、清 `activeBlockInfo`，避免用节流路径时被后续 text 块 `cancelThrottledBlockUpdate` 取消而丢并入内容。副作用：`BlockManager._lastBlockType` 短时变为 THINKING；后续 text 写入走「类型变化」即时写路径（不丢、仅少一层节流）。`text-end` 的 `TEXT_COMPLETE` 会以全文重写正文，兜底最后一段 text 不被节流取消影响。
2. **并入入口守卫 = `lastBlockType === MAIN_TEXT`**：仅覆盖「reasoning 尾部紧跟正文」的主异常形态。若 reasoning 尾部与正文之间插入了 tool-call（`lastBlockType=TOOL`），不进入并入、仍走新建块（保持原行为）。属已知边界，非本叶回归。
3. **适配器分段复位会令「多 reasoning 段同一 step」变为多 THINKING 块**（逐步分块显示，符合 F21 R11 #2「保留逐步分块、不聚合」取向）；原「跨段累计成一块」不再发生。集成/竞态/块序测试均绿。
4. **`onThinkingComplete` 并入收口 `finalText` 为空时回落 `base`**（按契约原样）：正常迟到尾部 complete 携带全文非空，不影响；仅当「先有并入 delta、再收到空 complete」这一非常规序列才可能只保留 base。按任务契约字面实现，登记为残差。
5. **未运行 MDLT/通道 B**：本叶为渲染层代码级修复 + 单测红绿；真机行为验收归后续通道 B/人类活测。
6. 未启动/重启 dev，未触碰共享核/桥。
