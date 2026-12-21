---
timestamp: "2026-11-27 00:00:00"
issue_id: "模块0-20261127-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts"
affected_modules: ["模块0"]
---

# 第一章：问题分析

- **问题现象**：`renderer-browser`（真 Chromium，headless）运行
  `src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts` 时，
  26 案中 2 案失败（4-01 子集 24 过 / 2 败）：
  1. `P5 B_render … deferred（显式）`：断言「`await handleSubagentTerminal` 返回时块仍未写」失败——
     实际 `dispatch` 已被调用 1 次。
  2. `P5-H store-before-VM … ON`：断言「帧强制 defer-block：块延后一个宏任务」（同步期 `dispatch` = 0）
     失败——实际 `dispatch` 已被调用 1 次。
- **影响范围**：仅渲染层终态帧提交时序（deferred / defer-block 臂）测试；产品代码零改动。
- **根因分析（实证）**：临时插桩显示 `[DBG-DEFER] drain` 恒落在
  `before-await-persist` 与 `after-await-persist` 之间——即 `handleSubagentTerminal` 内部的
  `await persistModulePromise`（动态 `import('@renderer/services/delegationAbort')`）在
  **真实 Chromium 下跨一个宏任务边界**，使 `setTimeout(0)` 的延后块定时器在 handler 自身 await
  期间即被触发。故「`await` 返回时块仍未写」只在 jsdom 微任务语义下成立；浏览器模式下该断言必然失败。
  产品语义（事实/store 先写、块移出同步收敛段）未破坏，失败属**测试观测边界选错**（pre-existing 环境口径）。

# 第二章：修复方案

- **方案描述**：把两处观测点从「`await handleSubagentTerminal` 返回之后」改为
  「**同步收敛段结束**」——async 函数在首个 `await` 前同步执行，此时 `converge()`（bridge 已
  flush/入队事件、块已入延后队列、store 已写、settle 已跑）刚结束，可确定性观察延迟语义；
  断言后手动 `__flushDeferredTerminalFrameBlocksForTests()` 再 `await pending`。
- **替代方案及否决**：
  - 直接删掉「块未写」断言 → 否决（放宽凑绿，失去延迟语义判别力）。
  - 改产品：把块调度移到 persist 之后 → 否决（破坏 F2-BATCH-ORDER「模块未 resolve 时块已
    dispatch」契约；且非本缺陷根因）。
- **风险评估**：仅改测试观测边界，不放宽判据；新断言在 deferral 被破坏时必须变红（见第四章红先证）。

# 第三章：实现步骤

- [x] `subagentTerminal.test.ts` deferred 案：`await handleSubagentTerminal(...)` → `const pending = ...`，
      在同步边界断言事件已 flush、块未写，再 flash + `await pending`。
- [x] `subagentTerminal.test.ts` P5-H ON 案：同上；同步边界断言 `order=[fact,driveTo]`、store 事实可用、
      块/事件未提交，再 flush + `await pending`。

# 第四章：预期效果

- **验证方式（红先证两跑）**：临时把 `writeTerminalFrameBlock` 的 deferred/defer-block 分支
  以 `false &&` 短路（强制 inline）⇒ 两案在新断言处变红
  （deferred:`sync 收敛段不提交块` / defer-block:`块延后一个宏任务`）；还原后两案复绿。
- **回归**：`subagentTerminal.test.ts` 26/26 通过（renderer-browser，真 Chromium，peak 树 RSS
  ≈ 664.7MB < 2048MB 例外）；`+ subagentTerminal.serialization.test.ts` 30/30 通过；
  `subagentTerminal.f2batch.r15.test.ts`（renderer/jsdom）3/3 通过。
- **回滚方案**：还原测试改动即可（产品代码未改）。
