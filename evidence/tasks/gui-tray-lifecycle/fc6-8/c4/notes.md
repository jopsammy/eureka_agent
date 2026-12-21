# f48 W4 · C4（bootstrap/wiring/IPC/preload）证据 notes

> **范围声明**：本目录只记录 C4 的**代码接线 + 通道 A 单测 + 红先证两跑**。不做 live kill、不跑通道 B/MDLT。
> C4 三值 = **`未闭合`**（FC6/FC7/FC8 端到端 MDLT/live 属后续；单测完成 ≠ 判据闭合）。

## 1. 改动/新增文件

**新增（授权单文件）**
- `cherry-studio-v1.9/src/main/services/EurekaLifecycleBootstrap.ts`
  - 可注入生命周期装配单元：`createEurekaLifecycle(deps)` → `{ bootstrap, requestExit, shutdown, handleBeforeQuit, registerIpc, getState }`
  - `createBeforeQuitHandler`（before-quit 调度）、`createSpawnExitRunner` / `resolveExitCommand`（生产精确入口 runner）
  - `bootstrap` 幂等；`requestExit` 防重入 `census → buildExitPlan → executeExitPlan`；`shutdown` 幂等停 health/control；test-hook 按 env 门控
  - **不 import electron**（全副作用注入）→ 可在主进程 vitest 直接单测

**修改**
- `packages/shared/IpcChannel.ts` + `IpcChannel.js`：新增 tray/health/hide/show 常量 + 6 个测试自省常量（双文件同键同值）
- `src/preload/index.ts`：独立暴露 `window.eureka`（getHealth/onHealthChange/hideAll/showAll）；`test.*` 仅 `EUREKA_TEST_HOOKS==='1'`
- `src/preload/preload.d.ts`：`Window.eureka: EurekaApiType`（含 `test?`）
- `src/main/index.ts`：whenReady 内 `setupEurekaLifecycle()`（eureka 模式才启动）；`before-quit` → `handleBeforeQuit`；`will-quit` → `shutdown()`

**新增测试**
- `__tests__/EurekaLifecycleBootstrap.test.ts`（9：bootstrap 幂等 / mode off / requestExit 编排 / 防重入 / handleBeforeQuit / shutdown 幂等 / test-hook 门控 / RED）
- `__tests__/index.c4.test.ts`（2：before-quit 调度 / RED）
- `__tests__/IpcChannel.sync.test.ts`（2：全键值同步 / 新增键）
- `__tests__/preload.eureka.test.ts`（4：test env / 非 test env / onHealthChange 退订 / RED）

## 2. 测试命令与结果

命令（经 Python subprocess 调 node.exe，cwd=`D:\eureka_agent\cherry-studio-v1.9`）：
```
node.exe node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/EurekaLifecycleBootstrap.test.ts \
  src/main/services/__tests__/index.c4.test.ts \
  src/main/services/__tests__/IpcChannel.sync.test.ts \
  src/main/services/__tests__/preload.eureka.test.ts
```

| 跑次 | 环境 | rc | 结果 |
|---|---|---|---|
| GREEN | 默认 | **0** | 4 test files passed；14 passed / 3 skipped（RED 用例 skip） |
| RED | `EUREKA_C4_RED=1` | **1** | 3 failed（反事实断言按预期失败） |

日志：`GREEN.log` / `RED.log`。

### 红先证反事实（RED 失败原文摘要）
1. `EurekaLifecycleBootstrap`：`RED：requestExit 未调用 buildExitPlan（反事实）` → `expected "buildExitPlan" to not be called at all, but actually been called 1 times`（证明 requestExit 确实调用编排）
2. `index.c4`：`RED：before-quit 不调用退出编排（反事实）` → `expected "spy" to not be called at all, but actually been called 1 times`（证明 before-quit 确实触发编排）
3. `preload.eureka`：`RED：非 test env 仍暴露 window.eureka.test（反事实）` → `expected undefined to be defined`（证明非 test env 不暴露 test）

## 3. IpcChannel `.ts` / `.js` 同步

- `.ts` 键数 = 388，`.js` 键数 = 388；键集合逐项相等；**value mismatch = []**。
- 新增 10 键（EurekaTray_GetHealth / HealthChanged / HideAll / ShowAll；EurekaTest_RequestClose / TrayInvoke / ExitRequest / TrayDescribe / WindowDescribe / Describe）双文件同键同值。
- 说明：`.ts` 与 `.js` 既有 `Eureka*` 键插入位置不同（历史布局），测试按「键集合 + 逐键值」比对（顺序不构成语义差异）。

## 4. 类型检查

`tsgo --noEmit -p tsconfig.node.json --composite false` → rc=2，**唯一错误** `src/main/services/idepanel/traceAggregator.ts(308,11) TS2322`（既有存量、写面外、未修）。C4 新增/修改文件 **0 新错误**。日志见 `typecheck.node.log`。

## 5. Bootstrap 接线缺口 / 未闭合项

1. **census 身份校验缺失（关键）**：`createDefaultCensusDeps` 未注入 `verifyShellIdentity` → `probeShell` 返回 `unverifiable` → `hasUnverifiable=true` → 失效安全 **multi**；单实例共享面清理（FC6）当前不会执行。行为安全（J2 不误杀），但 FC6 未闭合；不得按名兜底。
2. **TUI→控制端点未贯通**：C4 以 `new EurekaControlEndpoint({ onSystemQuit })` 启动 wired 实例；但 `EurekaTuiLauncher` 单例读取模块级 `eurekaControlEndpoint`（无 onSystemQuit）。需 launcher `controlEnv` 注入或单例可配置化（均不在 C4 写面）→ E-chain live 未闭合。
3. **X→hideAll / 退出编排仍部分 deferred**：`WindowService.confirmEurekaClose` 的 hide/quit 是 deferred 日志（WindowService 属 B1/B2 写面，C4 不越写面）。C4 已接通：托盘 hideAll/showAll（registry 缺省）、托盘确认退出 → `requestExit`、before-quit → `requestExit`、IPC `eureka.exit.request` → `requestExit`。X 关闭路径的实际 hide/quit 需 B1/B2/后续接线。
4. **before-quit 不阻塞退出**：采用 fire-and-forget（不 `preventDefault`），避免与既有 before-quit 清理双重执行/quit 循环；真实 `--stop` runner 用 `detached:true` 降低被截断风险，但跨退出完成性属 live 未闭合。
5. **opencode 4096 共享核**：`disposeOwned` 精确停止能力未注入/核实 → 按 `topology §六(d)` 该路径 BLOCKED，禁按名兜底。
6. **standalone 入口解析未补全**：`start_dev.py` 已按 Python 解析；但 SI/单实例共享面 target 使用裸入口名（`u0_kernel_standalone` / `u0_bridge_standalone` / `f34_eureka_guard_standalone`），生产 runner 未补 `.py`/模块路径 → 该等路径 spawn 可能失败。属 SI/共享面 live 未闭合；C4 主路径 = 本实例 `start_dev --stop --exclude-pid`。census 当前 fail-safe multi，共享面本就不入 kill 集。

## 6. 三值

- **C4 = `未闭合`**：代码接线 + 通道 A + 红先证完成；FC6/FC7/FC8 端到端 MDLT/live（含 census 身份校验、真实 runner、共享面归属）未跑。
- 不宣称全局闭合；不做 live kill；不按名 kill；未越写面（除授权的单个新模块 + 指定修改文件）。
