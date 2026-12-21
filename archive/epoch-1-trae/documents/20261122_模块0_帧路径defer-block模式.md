---
timestamp: "2026-11-22 01:20:00"
issue_id: "模块0-20261122-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.deferBlock.r17.test.ts"
affected_modules: ["模块0"]
---

# 帧路径 `defer-block` 模式（P5 renderer 收口叶 E）

> 支线：P5 renderer 收口（R17 帧路径）。上游冻结证据 n=23 见上级 lead 派发说明。
> 边界：不改 `public/` / 模块0 治理代码 / `current-note` / 模块12；不连 CDP、不启停栈、不改默认。

## 第一章：问题分析

### 问题现象（已冻结，n=23）

- `D` p50 356.8ms / p95 848.4ms；`A_main` p50 104.6ms（已修好）。
- `B` p50 260.8ms / p95 760.6ms。
- `B` 快峰 226–283ms = `ev_gap`（帧路径块 + registry 渲染）170–200ms + `rend`（facts 提交）52–83ms；
  慢峰 `rend` 149–544ms。

### 根因

- flip（集群树 panel 状态翻转）**只依赖 registry**；聊天块 `updateOneBlock` 不需要在 flip 前提交。
- 现有帧模式：
  - `deferred`：事件**提前 flush** 并与 registry 渲染合并成大提交（`rend` 330ms+，已证劣化）；
  - `inline`：不 flush 但块仍在 flip 前提交（`ev_gap` ~170ms）。
- ⇒ 目标形态 = **块延后一个宏任务、事件不提前 flush**（只 enqueue）：registry 渲染先提交（flip 小），
  事件与聊天块随后，两者都不进 flip 关键路径。

### 影响范围

仅终态帧路径的**提交时机**；终态语义（changes、保护集、persist、settle、clear、帧校验）不变，
默认仍为 `inline`（不改默认）。

## 第二章：修复方案

1. `TerminalFrameBlockMode` 联合新增 `'defer-block'`；`readTerminalFrameBlockMode()` 识别它
   （默认仍 `inline`，未知值仍回落 `inline`）。
2. `bridgeTerminalFrameFact`：仅 `'after-facts' | 'deferred'` 同步 flush；`'defer-block'` 与
   `'inline'` 只 enqueue（defer-block 事件最终由合帧队列/测试 hook 派发，不丢）。
3. `writeTerminalFrameBlock`：`'defer-block'` = `scheduleDeferredFrameBlock(blockId, status,
   () => commitDispatch(deps, action))`——复用既有有界队列（`MAX_DEFERRED_FRAME_BLOCKS`），
   **不**在 commit 后 flush 事件。
4. `isFrameBlockProtected`：延后提交期间的第二参照（pending 状态保护集）对 `'defer-block'`
   与 `'deferred'` 同口径生效，防第二帧降级/重复写入。
5. `persistDelegationBlockFields` / settle / clear 的既有顺序与时机不变（persist 不读 store
   内存态，与块提交时机无顺序耦合）。

### 替代方案与否决

- `deferred`（事件先 flush）：已证把 registry 渲染 + facts 并成大提交，`B_render` 劣化 ⇒ 否决。
- `inline`（块先提交）：块仍在 flip 关键路径（`ev_gap` ~170ms）⇒ 非目标。
- `after-facts` / `block-first`：与目标语义相反（分别牺牲块/事件时机）⇒ 保留为可复验臂，不改。

## 第三章：实现步骤

- [x] `subagentTerminal.ts`：类型联合 + read + bridge 注释 + write 分支 + 保护集口径。
- [x] 新增 `subagentTerminal.deferBlock.r17.test.ts`：
      defer-block 返回时块未写、事件未命中；`__flushDeferredTerminalFrameBlocksForTests()` 后块写；
      `__flushTerminalEventsForTests()` 后事件命中；最终块状态 CANCELLED（最终一致）；
      inline / deferred 对照臂 + 反事实红锚 + 第二帧禁降级。
- [x] 红先证：把 `defer-block` 临时退化为 inline（块立即写）⇒「返回时块未写」必红；还原后绿。
- [x] 回归：既有 4 件 + `R7TerminalBlockSync` / `terminalRecordPresetOrder.r17` /
      `subagentTerminal.blockFirst.r17` 全绿；默认回退不受影响。

## 第四章：预期效果与回滚

- 预期：`defer-block` 臂下块与事件均退出 flip 关键路径，`ev_gap`/`rend` 不叠加。
- 回滚：不设开关（默认仍 `inline`）；`__eureka_terminal_frame_block_mode='defer-block'` 仅为
  显式复验臂，不改变默认。

## 结果（第四章验证结论）

- 新套件 `subagentTerminal.deferBlock.r17.test.ts`：**5/5 绿**（defer-block 主臂 / deferred 跨臂判别 /
  inline 跨臂判别 / 默认回退 / 第二帧禁降级）。
- 既有套件（renderer 项目，7 文件）：**50/50 绿**——
  `subagentTerminal.test.ts` 24、`subagentTerminal.f2batch.r15` 3、
  `subagentTerminal.serialization` 4、`subagentTerminal.flushSync` 3、
  `terminalRecordPresetOrder.r17` 5、`subagentTerminal.blockFirst.r17` 6、新套件 5。
- `R7TerminalBlockSync.test.tsx`（renderer-browser/chromium，headless）：**2/2 绿**。
- 红先证（消融：`writeTerminalFrameBlock` 的 `'defer-block'` 临时退化为 inline，块立即写）：
  新套件 **2 failed / 3 passed**（a、e 红，`AssertionError: expected "spy" to be called +0 times,
  but got 1 times` @ 测试 209/311 行）⇒ 证明 defer-block 延后分支为承重实现（非恒真）；还原后 5/5 绿。
- 未跑：cherry 全量；未连 CDP / 未启停栈（按指令）。

### 剩余风险（未闭合项）

1. `defer-block` 未设独立回滚开关：默认仍 `inline`；如需禁用，只能不显式设置该模式（
   `__eureka_terminal_frame_block_mode` 为 `'defer-block'` 才生效）。
2. persist 在延后块 commit 之前完成（与 `deferred` 同构）：`persistDelegationBlockFields` 只写
   自有字段、不读 store 内存态，故无顺序耦合；若未来 persist 改为读 store 快照，需重新评估。
3. 事件与块均延后一个宏任务：极端洪泛下队列有界（`MAX_DEFERRED_FRAME_BLOCKS=256`，先 drain
   再入队）；`ev_gap`/`rend` 的实际收益仍需 live 复测（本叶按指令不连 CDP）。

