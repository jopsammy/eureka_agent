# f48 W2 · C2（EurekaExitOrchestrator）证据与交接

> 叶 C2：`EurekaExitOrchestrator` = 退出作用域决策 + 精确 kill 编排 + 证据日志。
> 本波只做**通道 A 纯决策/编排**；**不 wiring index.ts（C4）、不改 C1/TrayService、不 live kill**。
> 三值：**`未闭合`**（C2 决策树通道 A 完成 ≠ FC6/7/8 端到端；live/MDLT 与 C4 属后续）。

## 一、变量

| 项 | 值 |
|---|---|
| 实现 | `cherry-studio-v1.9/src/main/services/EurekaExitOrchestrator.ts`（新增） |
| 单测 | `cherry-studio-v1.9/src/main/services/__tests__/EurekaExitOrchestrator.test.ts`（新增） |
| 运行 | `python subprocess -> node_modules/.bin/vitest.CMD run --project main src/main/services/__tests__/EurekaExitOrchestrator.test.ts` |
| 红先证开关 | `EUREKA_C2_RED=1` |

## 二、三段交接

- **(1) 工程过程**：读四锚（spec §二/§三/§八、topology §六(a)(d)+§九 C2、checklist FC6/7/8/13/14+§6.1）→ 读 C1 `census()`/`sharedSurfacesKillable()`、C3 `start_dev --stop --exclude-pid`（已落地）、三 standalone `--stop` 入口 → 实现纯决策 `buildExitPlan` + 可注入执行 `executeExitPlan`（runner / rerunCensus 注入）→ 17 条单测（16 GREEN + 1 RED gated）→ 两跑取证。
- **(2) 交接状态**：C2 通道 A GREEN 通过（rc=0, 16 passed / 1 skipped）；RED 通过（rc=1, 反事实断言 AssertionError）→ 红先证成立。三值 = **`未闭合`**（未 live、未 wiring C4）。
- **(3) 最终结果**：`ExitPlan`（scope/killShared/failSafe/targets/blockedReasons/toctouRecheckRequired）决策树全分支 PASS；无按名 kill 审计 PASS；4096 缺口与 TOCTOU 按 BLOCKED/未判定建模。

## 三、决策树与分支结果

| 分支 | 决策 | 结果 |
|---|---|---|
| single+shared（四条件 AND 真） | `killShared=true`；共享核/桥/guardian（按实际使用）入 kill；instance = `start_dev --stop --exclude-pid <selfPid>`；`toctouRecheckRequired=true` | PASS |
| 未实际使用的共享面 | 不入 kill 集（J4 实际使用口径） | PASS |
| multi（aliveCount>1） | `killShared=false`；共享面不在 targets；仅 instance | PASS |
| SI(full) | 独占 kernel/bridge/guardian 全停；共享面概念不触碰；`killShared=false` | PASS |
| SI 组件 unverifiable | 该组件 blocked 不杀 | PASS |
| H1 ①hasUnverifiable ②self∉alive ③candidateSetIncomplete ④aliveCount==2 | 均判 multi + `killShared=false` + 共享面不入 kill | PASS ×4 |
| opencode 4096（无 disposeOwned） | 4096 路径 blocked（含 BLOCKED 标记）；无 shared-kernel / 无按名 target；bridge/guardian 仍入 kill | PASS |
| opencode 4096（disposeOwned 可用） | `shared-kernel` entry=`opencode-dispose-owned`（能力注入，不按名） | PASS |
| TOCTOU→multi | 共享 kill 中止、`skippedShared=true`、`toctou.aborted=true`、记 blocked、仅执行 instance | PASS |
| TOCTOU→仍单实例 | 全量执行、`complete=true` | PASS |
| TOCTOU rerunCensus 未注入 | 共享 kill 中止（BLOCKED），不沿用旧结论 | PASS |
| 无按名 kill 审计（FC13 正向） | 各分支 target 均不含按名 shape；正反例命中正确 | PASS |

## 四、红先证（两跑制）

- **GREEN**（默认，`EUREKA_C2_RED` 未设）：`RC 0`，`16 passed | 1 skipped`（RED describe 跳过）。
- **RED**（`EUREKA_C2_RED=1`）：`RC 1`，`1 failed | 16 passed`；唯一失败 = 反事实断言
  `expect(multi plan 含 shared-kernel).toBe(true)` → `AssertionError: expected false to be true`。
  证明「multi 不含共享面」判据**非恒真**。
- 两跑同时成立 → 判据可红可绿，红先证成立。

## 四·补、类型检查（tsgo · node project）

- `tsgo --noEmit -p tsconfig.node.json --composite false` → `RC 2`。
- **C2 两文件 0 错误**（首次跑暴露测试文件的 `CensusResult` 误从 orchestrator 导入，已改为从 `../EurekaInstanceCensus` 导入，复查通过）。
- 唯一剩余错误 = **pre-existing** `src/main/services/idepanel/traceAggregator.ts(308)` 类型不符（非 C2 写面、未改动；cherry 仓内本已 untracked 的既有文件）。
- 日志：`_typecheck_node.log`。

## 五、无按名 kill 审计（FC13 正向，本波范围）

- 模块**无** `child_process` / `exec` / `spawn` 导入；执行完全经**注入 runner**（本波绝不真杀）。
- `assertNoNameKill` 在**构建**与**执行**两处守卫；`findNameKillViolation` 覆盖 7 类按名形态
  （taskkill /IM、Stop-Process -Name、pkill -f、wmic process where name=、Get-Process|Stop-Process、psutil name==、killall）。
- 源文件内仅 `NAME_KILL_PATTERNS` 定义处出现模式字面量（审计表本身），**非 kill 调用点**。
- 断言：所有分支 `ExitPlan.targets` 审计 0 命中。

## 六、未闭合 / 阻塞（如实上报）

1. **opencode 4096 共享核精确停止 = 路径级 BLOCKED**：无 standalone `--stop`，需 provider `disposeOwned` 能力注入；
   缺则 4096 路径 `BLOCKED`，**绝不按名兜底（J1）**。C2 已建模（`backend:'opencode'` + `disposeOwnedAvailable`），
   未 live 验证真实能力。
2. **TOCTOU 机制 = 当前不可判定（未 live）**：C2 已实现 `rerunCensus` 注入 + 二次复核四条件 + 不一致中止共享 kill；
   真实串行锁 / lease 语义与跨进程并发退出竞态须 **C4 live/MDLT** 验证。
3. **通道 B / C4 集成 / live kill = 未闭合（后续）**：本波仅通道 A；不 wiring `index.ts`、不改 C1/TrayService、不 live kill。
   **FC6/7/8 端到端未闭合**；C2 通道 A 完成 ≠ 判据闭合。

## 七、回退点

- 实现/单测为新增文件，回退 = 删除这两个文件（不动 C1/TrayService/index.ts）。
- 接线交由 C4；若 C4 发现接口需调整，回到本文件 `ExitPlan`/`ExitTarget` 契约重定，不改已通过的分支语义。
