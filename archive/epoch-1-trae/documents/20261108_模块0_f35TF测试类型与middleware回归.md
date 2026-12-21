---
timestamp: "2026-11-08 06:00:00"
issue_id: "模块0-20261108-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/adapters.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/actionBus.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/scripts/f35/tsconfig.soundscape-tests.json"
affected_modules: ["模块0"]
---

# f35-TF · 测试类型修复与 middleware 形态回归

## 第一章：问题分析

- **问题现象**：W2-C3 的 `tsgo --noEmit -p tsconfig.web.json` 唯一遗留错误 = `src/renderer/src/services/soundscape/__tests__/adapters.test.ts(81,39): error TS2322: Type 'string' is not assignable to type 'never'`。
- **影响范围**：仅 f35 soundscape 单测的类型检查；不影响运行时。但该错误会阻塞全量 `typecheck:web` 变绿，且 DEBUG-F35 的 middleware 形态缺陷此前无单测覆盖。
- **根因分析**：`makeState()` 中 `questionCards: []` / `awaitingHuman: []` 空数组被推断为 `never[]`；第 81 行赋 `['sig_1']` 触发 TS2322。另：原单测从未调用 `soundscapeActionMiddleware`，故 DEBUG-F35 的「少一层 curry」缺陷无法被单测发现。

## 第二章：修复方案

- **方案描述**：① 测试桩显式标注 `questionCards: [] as string[]` / `awaitingHuman: [] as string[]`（不降低断言）；② 新增 `actionBus.test.ts`：真实 `configureStore` 接线正向守护 + 旧两层工厂红先证；③ 新增 `tsconfig.soundscape-tests.json` 作为测试作用域静态类型入口。
- **替代方案**：给 `makeState` 整体加显式返回类型——可行但改动面更大，无额外收益，否决。
- **风险评估**：仅测试与测试配置改动，无产品运行时影响；不改 `actionBus.ts` 实现与 F35 语义。

## 第三章：实现步骤

- [x] 修 `adapters.test.ts` 测试桩类型（`string[]`）。
- [x] 新增 `__tests__/actionBus.test.ts`（3 例：三层形态、真实 store dispatch 不抛、红先证错误形态必抛）。
- [x] 新增 `scripts/f35/tsconfig.soundscape-tests.json`。
- [x] 经 F40 唯一入口跑 RED/GREEN typecheck + 单测 + 核心 tsgo。

## 第四章：预期效果

- **验证方式**：F40 单测 8 files / 36 tests PASS；测试作用域 tsgo PASS；核心 tsgo PASS；集成 tsgo BLOCKED(resource) 如实登记。证据 `test_reports/f35/f35_tf/**`。
- **回滚方案**：回退三处测试文件/配置即可；不影响产品码。

## 最终结果

- TS2322 已修复（RED `tsgo_red/**` → GREEN `tsgo_green2/**`）。
- middleware 三层形态回归 + 红先证已落（`vitest_green2/**`，8 files / 36 tests）。
- 未落：集成/UI 全量 typecheck = BLOCKED(resource)，无类型结论；未跑 live / 通道 B / 人类听感 / GN-004。F35 支线仍未闭合。
