# f35-TF · 测试类型修复与 middleware 形态回归简报

> **批次**：F35-TF（F35 测试 / typecheck 修复叶）｜**日期**：2026-11-08｜**角色**：F35-TF 叶
> **边界**：只修 W2-C3 遗留的 `adapters.test.ts(81,39) TS2322`，并为 DEBUG-F35 的 middleware 形态补回归测试。**不跑 live / 听感**、**不改 F35 产品语义**、**不改** `public/` / `current-note.md` / 用户 `DECISION_SHEET.md`。
> **测试入口**：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；未直跑 vitest/tsgo。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（f35）+ `note.md`、`ledger/debug_renderer_crash.md`、`ledger/w4p4_impl_brief.md`、W2-C3 报告（`f26-mode-switch-system/ledger/w2c3_brand_cleanup.md §校验`）。
> **wall**：单案 ≤120s；无 live / 无 dev / 无核 / 无桥 / 无浏览器 / 无会话注入。

---

## 一、TS2322（W2-C3 遗留）

**现象**：W2-C3 跑 `tsgo --noEmit -p tsconfig.web.json` 时，唯一错误 = f35 `soundscape/__tests__/adapters.test.ts(81,39): error TS2322`（与本叶无关的其他支线遗留）。

**RED 先证**（修前，经 F40）：
`tsgo --noEmit -p scripts/f35/tsconfig.soundscape-tests.json` →
`src/renderer/src/services/soundscape/__tests__/adapters.test.ts(81,39): error TS2322: Type 'string' is not assignable to type 'never'.`（证据 `test_reports/f35/f35_tf/tsgo_red/**`，FAIL，wall 1.594s）。

**根因**：测试桩 `makeState()` 里 `u6Signal: { questionCards: [], awaitingHuman: [] }` 的空数组字面量被推断为 `never[]`；第 81 行 `state.u6Signal.questionCards = ['sig_1']` 赋 `string[]` → 类型不可赋。

**修复**（只改测试桩类型，不改断言、不降覆盖）：
```ts
u6Signal: { questionCards: [] as string[], awaitingHuman: [] as string[] },
```

**GREEN**（修后，经 F40）：`tsconfig.soundscape-tests.json` → **PASS**（证据 `test_reports/f35/f35_tf/tsgo_green2/**`，wall 1.604s）。

> 说明：`tsconfig.soundscape-tests.json` 为本叶新增的**测试作用域静态类型**配置（extends `tsconfig.soundscape.json`，只 include 两个测试文件），用于在核心 tsgo 不含测试文件的情况下独立钉死 `adapters.test.ts` 与新增回归测试的类型。它不是产品契约、不改任何 `public/`。

---

## 二、DEBUG-F35 middleware 三层形态回归测试

**背景**：`ledger/debug_renderer_crash.md` §三 —— `soundscapeActionMiddleware` 曾是两层工厂 `() => (next) => (action)`，Redux 要求 `storeAPI => next => action`；首个 dispatch 抛 `next is not a function` → `store/index.ts` 求值中断 → 渲染层 `0x80000003`。原单测从未调用该 middleware，concat 处 `as any` 吞掉类型，故漏检。

**新增**：`services/soundscape/__tests__/actionBus.test.ts`（3 例，全部走真实 `configureStore` / 真实 middleware 形态）。

| 用例 | 断言 | 目的 |
|---|---|---|
| factory returns three-layer `storeAPI => next => action` | `soundscapeActionMiddleware()` 及逐层调用均返回 function；`dispatch` 返回原 action | 钉死工厂产出是三层 curry |
| dispatching through a real store never throws "next is not a function" | 真实 store（`getDefaultMiddleware().concat(soundscapeActionMiddleware())`，与 `store/index.ts` 同形）dispatch `probe/inc` 不抛；reducer 状态 +1；`onSoundscapeAction` 观测到该 action | 复现生产接线，正向守护 |
| **red proof**: the old two-layer factory throws "next is not a function" | 旧两层工厂 `() => (next) => (action) => next(action)` 代入同一真实 store → 断言抛 `/next is not a function/` | **红先证**：证明判据能红、非恒真；错误形态必失败 |

**红先证说明**：第 3 例是确定性反事实断言——把 DEBUG-F35 的错误形态放进同一 `configureStore` 接线，必然抛 `next is not a function`（Redux 5 `compose(...chain)(store.dispatch)` 在构链/首次 dispatch 时触发）。若产品码回退为两层，第 2 例即失败、第 3 例的期望形态被破坏。两例共同构成「正确形态 PASS / 错误形态 FAIL」的可区分判据。

**未改产品语义**：`actionBus.ts` 未改动（DEBUG-F35 已修好）；仅新增测试 + 测试桩类型修复。

---

## 三、F40 证据（唯一入口）

| 执行 | 命令要点（经 F40） | 结果 | 证据 |
|---|---|---|---|
| 单测 | `run_vitest.py run --config scripts/f35/vitest.f35.config.ts --reporter=verbose` | **PASS 8 files / 36 tests**（33 旧 + 3 新） | `test_reports/f35/f35_tf/vitest_green2/**`（wall 4.219s） |
| 测试作用域 typecheck | `tsgo -p scripts/f35/tsconfig.soundscape-tests.json` | **PASS**（含 `adapters.test.ts` + `actionBus.test.ts`） | `test_reports/f35/f35_tf/tsgo_green2/**`（wall 1.604s）；RED = `tsgo_red/**` |
| 核心 soundscape typecheck | `tsgo -p scripts/f35/tsconfig.soundscape.json` | **PASS** | `test_reports/f35/f35_tf/tsgo_core/**`（wall 1.073s） |
| 集成 typecheck（含 store/主进程） | `tsgo -p scripts/f35/tsconfig.f35.json` | **BLOCKED(resource)**：`resource_rss_high`（tsgo RSS 超 F40 1024MB 上限）；**未取得类型结论，不写 PASS** | `test_reports/f35/f35_tf/tsgo_integration/**`（wall 3.646s） |
| UI typecheck（`SoundscapeSettingsPanel`） | `tsgo -p scripts/f35/tsconfig.ui.json` | **BLOCKED(resource)**：`resource_rss_high`；**未取得类型结论** | `test_reports/f35/f35_tf/tsgo_ui/**`（wall 12.5s） |
| 全量 `typecheck:web` | — | **未跑**：预计 RSS 远超 F40 上限；按纪律不越权加高（与 W4-P4 N10 同口径） | — |

> 中间过程：首次 vitest 复跑曾 FAIL（红先证例在 `configureStore` 构造期即抛，原断言只包住 `dispatch`）；已把构造 + dispatch 一起纳入 `expect(...).toThrow`，复跑 PASS。此失败为测试装置口径问题，非产品缺陷，已修。

---

## 四、未落 / 边界

1. **集成 / UI 全量 typecheck 仍 BLOCKED(resource)**（W2-C3 与 W4-P4 既有环境约束，非本修复引入）；本次只取得 soundscape 测试作用域 + 核心作用域的类型 PASS。全量 `typecheck:web` 无结论。
2. **未跑**：live、通道 B B1–B11、人类听感/逐音审批、GN-004 —— 均超出本叶边界。
3. **不改 F35 产品语义**：未动 20 音 / settings / D4 / D5 / `actionBus.ts` 实现；仅测试桩类型 + 新增回归测试 + 测试 tsconfig。
4. **未碰**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、共享核/桥、`codeToolsService.run()`、claudecode。
5. **不宣称 F35 闭合**：F35 支线整体仍未闭合。

---

## 五、写面（本叶）

- 修改：`cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/adapters.test.ts`（测试桩类型）。
- 新增：`cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/actionBus.test.ts`（3 例回归）。
- 新增：`cherry-studio-v1.9/scripts/f35/tsconfig.soundscape-tests.json`（测试作用域 typecheck）。
- 新增：`test_reports/f35/f35_tf/**`（F40 证据）。
- 文档：本简报 + `note.md §九` append + `.trae/documents/20261108_模块0_f35TF测试类型与middleware回归.md`。

---

## 六、三段交接

- **(1) 工程过程**：读四锚 + DEBUG/W4-P4 brief + 源码 + W2-C3 报告 → 复现 TS2322（RED）→ 修测试桩类型（GREEN）→ 设计 middleware 形态回归（真实 store + 红先证）→ F40 单测 8/36 PASS + 测试作用域 tsgo PASS + 核心 tsgo PASS → 集成 tsgo 记录 BLOCKED(resource) → 登记证据。
- **(2) 交接状态**：**本叶任务已闭合**（TS2322 已修、回归已加、证据已落）。F35 支线整体**未闭合**（live/通道 B/人类听感/W9/GN-004/全量 typecheck 未做）。
- **(3) 最终结果**：`adapters.test.ts` TS2322 修复；`actionBus.test.ts` 三层形态正向守护 + 红先证；F40 单测 8 files / 36 tests PASS；测试作用域与核心 tsgo PASS；集成/UI typecheck BLOCKED(resource) 如实登记。
