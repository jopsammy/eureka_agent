# P3(f) · 4096 legacy absent 静态判定

- 角色：f48 红队 P1 代码级叶（只读）
- 判定对象：`cherry-studio-v1.9/src/main/services/EurekaExitOrchestrator.ts`（`KernelSurfaceSpec.backend='opencode'` 且 `disposeOwnedAvailable` 缺省/为 false 的分支）+ `__tests__/EurekaExitOrchestrator.test.ts`
- 结论：**PASS（BLOCKED 语义正确、无按名兜底、有单测覆盖）**。

## 一、源码事实（file:line）

`buildExitPlan()` 的 single+shared 分支内，共享核处理：

- `EurekaExitOrchestrator.ts:227` `if (kernel?.used)` →
- `:228` `if (kernel.backend === 'opencode')` →
  - `:229-236` `disposeOwnedAvailable === true` → 追加 target
    `{kind:'shared-kernel', entry: EXIT_ENTRY.disposeOwned('opencode-dispose-owned'), args:[], shared:true}`（精确停止能力）。
  - `:237-241` `else`（缺 `disposeOwnedAvailable` / false）→
    `blockedReasons.push('共享核 opencode(4096) 无 standalone --stop 且缺 disposeOwned 精确停止能力 → 该路径 BLOCKED；禁止按名兜底（J1）')`
    ——**只记 BLOCKED，不追加任何 target、不报产品红、无按名兜底**。
- 守卫兜底：`:277` `assertNoNameKill(targets)` + `:279-281` multi 含共享面即抛（J2 不变量），执行期 `:343` 再 `assertNoNameKill(plan.targets)`。
- `EXIT_ENTRY.disposeOwned = 'opencode-dispose-owned'`（`:113`），是一个**精确停止入口名**，非进程名匹配。

语义：legacy 4096（opencode）缺精确停止能力时 → 该共享核路径记 `blockedReasons`（BLOCKED），bridge/guardian 等其他共享面仍按「实际使用」入 kill；**绝不退化为按名 kill 兜底**。

## 二、单测覆盖（test 名作为证据）

`EurekaExitOrchestrator.test.ts` `describe('opencode 4096 缺口')`：

1. **`single+shared 但 4096 使用且无 disposeOwned → 4096 路径 blocked，且无按名兜底 target`**（test.ts:208-225）：
   - 夹具 `kernel:{used:true, backend:'opencode', disposeOwnedAvailable:false}`；
   - 断言 `blockedReasons` 含 `'4096'` 且含 `'BLOCKED'`（:219）；
   - 断言无 `EXIT_ENTRY.disposeOwned` target（:220）；
   - 断言 `sharedKinds(plan)` 不含 `'shared-kernel'`（:221）；
   - 断言其他共享面 bridge 仍入 kill（:223）；
   - 断言 `assertNoNameKill(plan.targets)` 不抛（:224）→ **无按名兜底**。
2. **`4096 使用且 disposeOwned 可用 → 以 disposeOwned 能力入 kill 集（不按名）`**（test.ts:227-241）：
   - `disposeOwnedAvailable:true` → target entry === `opencode-dispose-owned`，且 `assertNoNameKill` 不抛（正例对照）。

## 三、304/运行态

- 本文件已被任务 A（主进程 vitest `EurekaExitOrchestrator.test.ts`）跑绿：17 tests / 1 skipped / 0 failed（见 `redteam/P1/vitest_batch1.log`）。
- 不报产品红：BLOCKED 是路径级 `blockedReasons`，不是产品 FAIL。

## 四、结论

4096 legacy absent 分支：**精确 BLOCKED、无按名兜底、无产品红**，且由上述两个 test 直接钉住 → **PASS**。
