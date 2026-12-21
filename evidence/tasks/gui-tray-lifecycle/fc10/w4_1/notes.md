# f48 W4.1 · Gap2（TUI→控制端点贯通）— 通道 A 证据

> 判据：W4 报出的三条集成缺口之 Gap2（E3/C4）。
> **三值：未闭合**（单测通道 A 成立；live TUI/控制端点 MDLT 未跑）。

## 1. 缺口与根因

`index.ts` 里 C4 用 `createControlEndpoint: (options) => new EurekaControlEndpoint(options)` 建实例并启动；
而 `EurekaTuiLauncher.resolveControlEnv()` 读的是模块级单例 `eurekaControlEndpoint`（未启动 → `getControlEnv()` 返回 null）。
两者不是同一实例 → **TUI spawn 时拿不到 descriptor/env**（FC10 的注入面断链）。

## 2. 实现（写面：`EurekaLifecycleBootstrap.ts` + `EurekaTuiLauncher.ts`）

- `EurekaLifecycleBootstrap.ts`
  - 新增 `EurekaControlEnvSource` / `setEurekaControlEnvSource` / `getEurekaControlEnvSource`（模块级共享注册表）。
  - `createEurekaLifecycle.bootstrap()`：`await control.start()` 后 `applyControlSource(control)`（仅当可提供 `getControlEnv`）→ 注册为 TUI 注入源。
  - `shutdown()`：`control.stop()` 后 `applyControlSource(null)` 撤销（避免 TUI 注入已失效端点）。
  - 依赖可注入 `registerControlSource`（测试 spy）；缺省 = 上述注册表。
- `EurekaTuiLauncher.ts`
  - `resolveControlEnv()`：优先 `getEurekaControlEnvSource()` 的**同一实例**（同源 base/token/tag），并附 `getState().descriptorPath`；回退模块级单例；均无 → null。
  - `buildTuiSpawnEnv()`：注入 `EUREKA_CONTROL_BASE_URL` / `EUREKA_CONTROL_TOKEN` / `EUREKA_INSTANCE_TAG` + `EUREKA_CONTROL_DESCRIPTOR_PATH`。
  - `EUREKA_CONTROL_DESCRIPTOR_PATH` 加入 `TUI_SANITIZE_ENV_KEYS`（父实例上下文不串染）。

## 3. 单测

| 文件 | 用例 |
|---|---|
| `EurekaLifecycleBootstrap.w41.test.ts` | bootstrap 把实际启动端点注册为 TUI 源；shutdown 撤销（默认注册表） |
| 同上 | 注册回调可注入（spy 收到同一端点实例；shutdown 收到 null） |
| 同上 | 端点异常启动不崩溃：记录 lastError，仍注册可提供 getControlEnv 的实例 |
| `EurekaTuiLauncher.w41.test.ts` | `buildTuiSpawnEnv` 注入 base/token/tag + descriptor 路径 |
| 同上 | control 缺席 → 不注入；descriptor 路径键在消毒清单 |
| 同上 | `spawn()` PTY env 含注册端点同源 base/token/tag/descriptor |
| 同上 | 未注册源（单例未启动）→ 不注入 control env |

## 4. 红先证（两跑制）

| 跑 | env | 结果 | 日志 |
|---|---|---|---|
| GREEN | 无 | RC=0，Tests 12 passed / 2 skipped | `GREEN.log` |
| RED | `EUREKA_F48_W41_RED=1` | RC=1，1 RED 反事实按预期失败（其余 5 passed） | `RED.log` |

RED 反事实：「注册同源端点后仍不注入 control env」→ 正确实现下必失败。

## 5. 残余 / 三值

- 三值：**未闭合**（单测通道 A 成立；live TUI spawn + 控制端点收件 MDLT 未跑）。
- 残余：E2 Rust 生产 handler 用 env base/token/tag（descriptor 路径为诊断/备用注入）；before-quit/control-stop 与 TUI 退出竞态待 live 确认。
- 未越写面；未做 live kill / live spawn。
