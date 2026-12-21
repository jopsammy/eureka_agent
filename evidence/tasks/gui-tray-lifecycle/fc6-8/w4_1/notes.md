# f48 W4.1 · Gap1（census verifyShellIdentity）+ Gap3（X close 路由）— 通道 A 证据

> 判据：W4 报出的三条集成缺口之 Gap1/Gap3。
> **三值：未闭合**（单测通道 A 成立；live MDLT / 真实多开夹具未跑，不宣称全局闭合）。

## 1. Gap1：census 默认 verifyShellIdentity（C1 收尾）

**缺口**：`createDefaultCensusDeps` 未注入身份校验 → 永远 fail-safe `multi` → 单实例共享面清理（FC6）不执行。

**实现**（`src/main/services/EurekaInstanceCensus.ts`）：
- 新增 `defaultVerifyShellIdentity(record, pid, ctx)`：仅 **self 候选**（`record.tag === selfTag`）可在进程内核实；
  - `record.dev.pid === selfPid / selfPpid` → true（packaged 直接记录 / dev 模式 electron-vite wrapper = 本 Electron 父进程）；
  - `dev.pid` 缺失时：记录 shell pid === `selfPid / selfPpid` → true；
  - 非 self、或 pid 均不匹配 → **false**（不可核实）。
- `createDefaultCensusDeps` 未注入 `verifyShellIdentity` 时**默认使用**上述实现；`false` 经 `probeShell` → `unverifiable` → census `multi`（fail-safe，绝不为 single 放宽）。
- 显式注入的 `verifyShellIdentity` 仍优先（测试可覆盖）。

**单测**（`__tests__/EurekaInstanceCensus.test.ts` 追加 `f48 W4.1` 两组）：
- `defaultVerifyShellIdentity`：dev.pid=本进程 / ppid / 记录 pid=本进程 / 不匹配→false / 非 self→false。
- `createDefaultCensusDeps 接线`：可核实 → `probeShell=alive` 且 `census=single`；不可核实 → `probeShell=unverifiable` 且 `census=multi`（`sharedSurfacesKillable=false`）。

## 2. Gap3：X close → 统一确认 → hide→hideAll（B1/B2 收尾）

**缺口**：`WindowService` eureka close 的 hide/quit 处理器是日志桩（`deferred to B2/C2`），隐藏未真正调 `WindowRegistry.hideAll`。

**实现**：
- `EurekaLifecycleBootstrap.ts` 新增纯逻辑 `routeEurekaWindowClose(deps)`：
  - 非 eureka / 已退出中 → `intercepted=false`（走既有 chatbox 路径）；
  - eureka 且非退出中 → `intercepted=true` + **先弹确认**：`hide`→`hideAll`、`quit`→`requestQuit`、`cancel`→无动作。**绝不静默 hide**。
- `WindowService.ts` close 处理委托该路由：`confirm` = `confirmEurekaCloseChoice`（原三选项 dialog）；`hideAll` = `eurekaWindowRegistry.hideAll()`；`requestQuit` = `requestEurekaSystemQuit()`（`app.isQuitting=true; app.quit()` → `before-quit` → C2 编排，本函数不自行 kill）。

**单测**（`__tests__/EurekaLifecycleBootstrap.w41.test.ts`）：
- 隐藏 → confirm 被调用 + hideAll 被调用（RC 红先证：静默 hide 不调确认必失败）。
- 彻底退出 → requestQuit（不 hideAll）；取消 → 无动作；非 eureka/退出中 → 不接管。

## 3. 红先证（两跑制）

| 跑 | env | 结果 | 日志 |
|---|---|---|---|
| GREEN | 无 | RC=0，Tests 26 passed / 2 skipped | `GREEN.log` |
| RED | `EUREKA_F48_W41_RED=1` | RC=1，2 RED 反事实按预期失败（其余 26 passed） | `RED.log` |

RED 反事实：
- census：`self 不可核实仍应判 single` → 必失败。
- close：`X 关闭静默 hide、不弹确认` → 必失败。

## 4. 回归（W1–W4 相关）

`EurekaInstanceCensus / EurekaLifecycleBootstrap / EurekaControlEndpoint / EurekaExitOrchestrator / EurekaExitConfirmService / EurekaWindowRegistry(+showAllNarrow) / EurekaBackendHealthService / TrayService.eureka / preload.eureka` 全绿（117 passed / 12 skipped），无回归。
- 注：`EurekaExitConfirmService.test.ts` 的「WindowService 引用统一确认服务」源扫描断言随重构更新为引用 `routeEurekaWindowClose(` + `eurekaWindowRegistry.hideAll(`（行为由 W4.1 route 测试 + 确认服务测试覆盖）。

## 5. 类型检查

`tsgo --noEmit -p tsconfig.node.json`：本批 4 文件与 3 测试文件 0 错误；仅 `traceAggregator.ts:308` 一条**改前既存、与本批无关**的类型错误。

## 6. 残余 / 三值

- 三值：**未闭合**（单测通道 A 成立；live MDLT 未跑）。
- 残余：live FC6/FC7/FC8 未跑；opencode 4096 精确停止 = BLOCKED（V2）；`candidateSetComplete` 语义未改（无 state 目录仍 fail-safe multi）；before-quit 编排 fire-and-forget 时序待 live 确认。
- 未越写面；未做 live kill；未按名 kill。
