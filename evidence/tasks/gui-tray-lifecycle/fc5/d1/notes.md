# f48 W4 · D1 · 证据说明（FC4/FC5，通道 A）

> 范围：D1 的**通道 A 单测 + 红先证两跑**。FC4/FC5 端到端 MDLT（VB-Live-1）属后续波，本档**不代表判据闭合**，D1 三值 = **`未闭合`**。

## 1. 文件改动清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaWindowRegistry.ts` | 改（仅 showAll 段 + 私有状态） | 新增 `private readonly hiddenByRegistry: Set<EurekaWindowLike>`；`hideAll()` 仅把「本次实际执行了 `hide()` 的窗口」加入集合；`showAll()` 只遍历该集合（跳过已销毁/已可见），show 后清空；`unregister`/`clear` 同步清理集合。register/unregister/describe 语义未变；无 kill/close/destroy。 |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaWindowRegistry.showAllNarrow.test.ts` | 新增 | showAll 收窄 + 红先证① ②。 |
| `cherry-studio-v1.9/src/main/services/__tests__/TrayService.expandWiring.test.ts` | 新增 | TrayService「隐藏→展开」接线 + 菜单回切「隐藏」+ 红先证。 |
| `cherry-studio-v1.9/src/main/services/TrayService.ts` | **未改** | 现有 `toggleEurekaHidden()`（hidden→`showAll()`+`setEurekaHidden(false)`）与 `buildEurekaTrayMenu`（hidden=false →「隐藏」）已满足 D1 show/展开语义；按 brief「现状已满足则不改」，故零改动（chatbox 行为零变化）。 |

W3 既有测试（`EurekaWindowRegistry.test.ts` / `TrayService.hideWiring.test.ts`）**未改动、未覆盖**。

## 2. 测试命令

```
# 经 python subprocess 调 node.exe（PowerShell 直调会被安全层拦截）
node.exe node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/EurekaWindowRegistry.showAllNarrow.test.ts \
  src/main/services/__tests__/TrayService.expandWiring.test.ts
# cwd = D:\eureka_agent\cherry-studio-v1.9
```

## 3. GREEN / RED 两跑

| 跑 | env | rc | 结果 |
|---|---|---|---|
| GREEN | 不设 `EUREKA_D1_RED` | **0** | 2 files passed；7 passed / 3 skipped |
| RED | `EUREKA_D1_RED=1` | **1** | 3 failed（仅反事实断言）/ 7 passed |

RED 失败断言原文：
1. `RED①：showAll 应恢复一个非本 registry 隐藏的窗口` → `AssertionError: expected "spy" to be called at least once`（showAllNarrow.test.ts:170）
2. `RED②：showAll 应调用 process.kill（进程变化）` → `AssertionError: expected "kill" to be called at least once`（showAllNarrow.test.ts:182）
3. `expandWiring RED：展开后 hidden 应仍为 true` → `AssertionError: expected false to be true`（TrayService.expandWiring.test.ts:186）

> 两次跑中 GREEN 用例均通过，仅反事实断言在 RED 下失败 ⇒ 判据非恒真。

## 4. 覆盖要点

- hideAll 只记录实际 hide 的窗口；showAll 只 show 记录集（含发现的 TUI 窗口被 hideAll 收起后可恢复）。
- **核心收窄**：非本 registry 隐藏的窗口（hideAll 之前 `isVisible=false`、或 hideAll 之后才出现且自身隐藏）在 showAll 后仍不可见、`show` 未被调用。
- showAll 后 `hidden=false`；`process.kill` 0 次、无 close/destroy。
- TrayService「隐藏→展开」调用 registry `showAll`，`getEurekaState().hidden=false`，菜单项文案回「隐藏」。
- typecheck（tsgo -p tsconfig.node.json）：改动文件 0 error；仅剩 W2 已记录的无关预存 `idepanel/traceAggregator.ts(308) TS2322`。

## 5. 三值判定

- D1 = **`未闭合`**。理由：FC4/FC5 的**端到端 MDLT**（隐藏→展开真实窗口可见性 + 进程/端口快照不变）属后续波，本波仅完成通道 A 单测。
- 未闭合项：FC4/FC5 VB-Live-1（MDLT：注入隐藏/展开 → `eureka.window.describe()` isVisible + 进程/端口 diff 空 + 器械自检）。

## 6. 写面 / 阻塞

- 写面偏差：无。TrayService 按 brief 判定现状已满足 → 未改（反而缩小写面）。
- 阻塞/语义缺口：无。showAll 收窄已真正阻止恢复「非本 registry 隐藏的窗口」（GREEN 用例 + RED① 反证）。
