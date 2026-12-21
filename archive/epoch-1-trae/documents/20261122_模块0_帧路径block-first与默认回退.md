---
timestamp: "2026-11-22 00:00:00"
issue_id: "模块0-20261122-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.blockFirst.r17.test.ts"
affected_modules: ["模块0"]
---

# 帧路径 `block-first` 模式 + 回退劣化默认（P5 renderer 收口叶 C）

> 支线：P5 renderer 收口（R17 帧路径）。上游证据见 `20261121_模块0_终端停止渲染收口.md` 附节。
> 边界：不改 `public/` / 模块0 治理代码 / `current-note` / 模块12；不连 CDP、不启停栈。

## 第一章：问题分析

### 问题现象

P5 afterfix 分布（n=21，默认当时 = `after-facts`）：

- `B_render` p50 **437ms** / p95 640.6ms；而此前 `inline` 默认下 `B_render` p50 **242.9ms** / p95 790ms。
- `A_main` p50 91.4ms（19/21 < 300，已修复）。

⇒ `after-facts` 把 `B_render` p50 从 242.9 拉到 437，**默认必须回退 `inline`**。

### 根因

`B` 双峰：`t_ui − event` ≈ 55ms（7 例，快峰）vs 160–532ms（14 例，慢峰）。慢峰 =
**终态事件与块渲染落入同一提交**——`eureka:cluster-terminal` 的 MessageChannel 与 React
Scheduler 的 MessageChannel 形成 race。块 `dispatch` 与事实事件谁先进宏任务不确定，
一旦事件等待聊天重渲染，尾部就被吃掉。

### 影响范围

仅终态帧路径的**提交时机**；终态语义（changes、保护集、persist、settle、clear、帧校验）
不变。

## 第二章：修复方案

1. **回退默认**：`readTerminalFrameBlockMode()` 默认由 `'after-facts'` 改回 `'inline'`
   （逐字旧行为），保留 `__eureka_terminal_frame_block_mode` 回滚/复验开关。
2. **新增 `'block-first'` 模式**：
   - `bridgeTerminalFrameFact`：仅 `'after-facts' | 'deferred'` 同步 flush；`'block-first'`
     与 `'inline'` 只 enqueue。
   - `writeTerminalFrameBlock`：`'block-first'` 先用**同步提交**执行 `deps.dispatch(action)`
     （优先 `deps.flushSync`，否则用 `react-dom` 的 `flushSync`；抛错回退普通 dispatch），
     随后**立即** `flushTerminalEvents()`（同一帧只 flush 一次，局部 boolean 保护）。
   - 语义：块渲染**先同步 commit**（聊天渲染落地），再派发终态事实事件 ⇒ 消除 race；
     facts 提交只做 panel 增量。

### 替代方案与否决

- 继续 `after-facts`：`p50 437 > inline 242.9`，已证劣化 ⇒ 否决。
- `deferred`：`B_render` 334–429（改前 200–283），已证劣化 ⇒ 否决。

## 第三章：实现步骤

- [x] `subagentTerminal.ts`：类型联合加 `'block-first'`；默认回退 `'inline'`；bridge 条件；
      block-first 同步提交 + 单帧一次 flush；既有 deferred/inline 路径逐字不变。
- [x] 新增 `subagentTerminal.blockFirst.r17.test.ts`：a) 注入 `deps.flushSync` 顺序臂；
      b) 无 `deps.flushSync` 走 react-dom 回退；c) flushSync 抛错仍 dispatch + 事件送达不重复；
      d) inline 对照臂（enqueue 语义）；e) 默认回退 = inline。
- [x] 回归：既有 4 件 + `R7TerminalBlockSync` / `terminalRecordPresetOrder.r17` 全绿。
- [x] 消融：把 block-first 退化为普通 dispatch ⇒ 新套件红，还原后绿。

## 第四章：预期效果与回滚

- 预期：默认行为回到 `B_render` 更优基线（p50 242.9）；`block-first` 作为可复验臂，
  待稳定窗口 live 复测。
- 回滚：`__eureka_terminal_frame_block_mode='inline'`（默认即此值）。

## 结果（第四章验证结论）

- 新增套件 `subagentTerminal.blockFirst.r17.test.ts`：6/6 绿（a/b/c/c2 + inline 对照 + 默认回退）。
- 既有套件（renderer 项目，6 文件）：45/45 绿——
  `subagentTerminal.test.ts` 24、`subagentTerminal.f2batch.r15` 3、
  `subagentTerminal.serialization` 4、`subagentTerminal.flushSync` 3、
  `terminalRecordPresetOrder.r17` 5、新套件 6。
- `R7TerminalBlockSync.test.tsx`（renderer-browser/chromium）：2/2 绿。
- 消融（block-first 临时退化为普通 dispatch）：新套件 4 failed / 2 passed
  （a/b/c/c2 红；inline 对照 + 默认回退绿）⇒ 证明 block-first 分支为承重实现（非恒真）。
- 未跑：cherry 全量；未连 CDP / 未启停栈（按指令）。

### 剩余风险（未闭合项）

1. `flushSync` 在 React 生命周期内调用会抛错 ⇒ 已 try/catch 回退普通 dispatch；但若
   `dispatch` 自身在回调内抛错，仍按既有语义上抛（block-first 该帧后续事件 flush 不执行）。
2. batch 多块（同一 childSessionId 多块）时：仅在首个块同步 commit 后 flush 一次事件；
   其余块随后 commit ⇒ 首个块之后的块与新到事实可能同帧，尾部收益有限。
3. 静态 `react-dom` 导入进入 `subagentTerminal` 模块图（renderer 已单实例，成本可忽略），
   但新增了模块级依赖；若未来在非浏览器环境单测需 mock。
