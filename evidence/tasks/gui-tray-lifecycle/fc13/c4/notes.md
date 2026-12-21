# f48 W4 · C4 — FC13 测试自省通道不可达门控（证据 notes）

> 判据：测试自省通道 `eureka.test.requestClose` / `eureka.tray.invoke` / `eureka.exit.request` /
> `eureka.tray.describe` / `eureka.window.describe` / `eureka.test.describe` **仅 `EUREKA_TEST_HOOKS==='1'`**
> 注册与暴露；非 test env 下主进程不注册、preload 不暴露（生产不可达）。

## 1. 门控实现（静态可复算）

**主进程**（`src/main/services/EurekaLifecycleBootstrap.ts` → `registerIpc`）
- 始终注册生产 handler：`eureka:tray:get-health` / `-hide-all` / `-show-all`。
- `if (!testHooksEnabled()) return` —— `testHooksEnabled` 缺省 `process.env.EUREKA_TEST_HOOKS === '1'`；
  非 test env 提前 return，**不注册**任何 `eureka.test.*` / `eureka.tray.invoke` / `eureka.exit.request` handler。

**preload**（`src/preload/index.ts`）
- `EUREKA_TEST_HOOKS_ENABLED = process.env.EUREKA_TEST_HOOKS === '1'`
- `eurekaApi = EUREKA_TEST_HOOKS_ENABLED ? { ...eurekaCore, test: eurekaTestHooks } : eurekaCore`
- 非 test env：`window.eureka` 核心面存在，**`window.eureka.test` 不存在**。

## 2. 单测证据

| 文件 | 用例 | 断言 |
|---|---|---|
| `__tests__/EurekaLifecycleBootstrap.test.ts` | 非 test env：只注册生产 handler，测试自省 handler 不可达 | `handlers.has('eureka.test.requestClose'/'eureka.tray.invoke'/'eureka.exit.request'/'eureka.test.describe') === false`，生产 handler 存在 |
| `__tests__/EurekaLifecycleBootstrap.test.ts` | test env：注册全部测试自省 handler | 6 个 test 通道均存在 |
| `__tests__/preload.eureka.test.ts` | 非 test env：核心存在且 test 不存在 | `typeof eureka.getHealth === 'function'` 且 `eureka.test === undefined` |
| `__tests__/preload.eureka.test.ts` | test env：核心 + test.* 均暴露 | `test.requestClose` / `test.tray.invoke` / `test.exit.request` / `test.window.describe` / `test.tray.describe` / `test.describe` 均为函数 |

## 3. 红先证（门控反事实）

`EUREKA_C4_RED=1` 时 `preload.eureka` 的
「RED：非 test env 仍暴露 window.eureka.test（反事实）」断言 `toBeDefined()` →
实际 `undefined` → **按预期失败**（rc=1），证明门控非恒真。

## 4. 跑次

命令（经 Python subprocess 调 node.exe，cwd=`D:\eureka_agent\cherry-studio-v1.9`）：
```
node.exe node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/EurekaLifecycleBootstrap.test.ts \
  src/main/services/__tests__/preload.eureka.test.ts
```
- rc=**0**（GREEN）；日志 `gating.log`。
- 完整四文件 GREEN/RED 见 `../fc6-8/c4/GREEN.log` / `RED.log`。

## 5. 三值

- **C4/FC13 门控 = 单测证据成立**，但 FC13（kill 全路径精确 PID 正向证明 + 执行日志）整体仍随 C2/C3 **未闭合**。
- 本目录只承载「test-hook 生产不可达」这一门控断言，不宣称 FC13 全局闭合。
