# f48 W1 / A1 — EurekaBackendHealthService（FC1 通道 A）证据与说明

- 日期：2026-12-04
- 叶：A1（parent = W1 group lead）
- 判据：FC1（通道 A 部分）
- 三值：**A1 本叶单测闭合判据 = 已闭合**；**FC1 整体 = 未闭合**（FC1 证据形态为 A1/A2 的 MDLT，A1 仅完成服务与单测；A2 托盘消费与 MDLT 未在本叶范围）

## 一、实现摘要

新增 `cherry-studio-v1.9/src/main/services/EurekaBackendHealthService.ts`：

- 构造注入 `resolveHandles()`、`fetchImpl`、`pollIntervalMs`、`timeoutMs`；
- `start()` 立即探一次并按周期轮询；`stop()` 幂等停止（在途结果按 generation 丢弃）；
- 对解析到的 kernel/bridge baseUrl 各探 `GET <base>/healthz`（URL 由 baseUrl 规范化，**不含 4096/23336 字面量**）；
- 任一 2xx → `orange`；二者皆不可达（非 2xx / 超时 / 异常）→ `gray`；
- `getState()` / `getSnapshot()`；`on('health', cb)` / `onHealthChange(cb)`，**仅状态变化时发事件**；
- 不按进程名探活；不 import TrayService / EurekaRuntimeManager；不改任何既有文件。

新增单测 `cherry-studio-v1.9/src/main/services/__tests__/EurekaBackendHealthService.test.ts`（12 例）：

| 用例 | 断言 |
|---|---|
| kernel 200 | orange + 事件 `['orange']` |
| bridge-only 200 | orange |
| 404 + 异常 | gray 且无事件 |
| 双后端组合（200/500、404/200、500/404） | orange / orange / gray |
| 超时 | 先 orange，后双 hang → 一个轮询周期 + 超时窗内变 gray |
| 解析 baseUrl | fetch 仅命中 `resolveHandles` 返回的 54321/54322 `/healthz`，无 4096/23336 |
| 空 handles / resolveHandles 抛错 | gray、不 fetch、不崩 |
| 状态不变 | 连续两周期只发一次事件 |
| 恢复检测 | 一个轮询周期内 gray → orange |
| stop | fetch 调用数冻结 |
| 取消订阅 | 不再收事件 |

## 二、红先证（两跑制）

- **RED**：首例反事实断言「kernel healthz 200 应判 gray」→ 运行失败。
  - `vitest rc=1`；`Tests 1 failed | 11 passed (12)`；`AssertionError: expected 'orange' to be 'gray'`（`EurekaBackendHealthService.test.ts:82`）。
  - 证据：`RED.log`。
- **GREEN**：把该断言改回正向（200 → orange）→ 全绿。
  - `vitest rc=0`；`Tests 12 passed (12)`。
  - 证据：`GREEN.log`。
- 最终提交的测试只保留 GREEN 版；RED/GREEN 差异仅首例断言（gray ↔ orange）。

## 三、类型检查

- **A1 两文件隔离 typecheck**：`rc=0; 0 errors`（`typecheck.a1.log`）。
- **全项目 `typecheck:node`**：`rc=2; 1 error`，位于无关的 `src/main/services/idepanel/traceAggregator.ts:308`（`"glob"` 不在目标联合类型中；非 A1 文件、非本任务改动，判定为既有/他支线问题）。A1 两文件未被报错。证据：`typecheck.project.log`。
- **过程观察（瞬态）**：首次全项目 typecheck 曾报 12 个解析错误，全部指向 `EurekaInstanceCensus.ts`；稍后重跑仅剩上述 1 个无关错误 → 判断为同波 C1 写入期的瞬态竞态，非稳定缺陷。A1 未触碰该文件。

## 四、证据清单（`test_reports/gui-tray-lifecycle/fc1/`）

| 文件 | 内容 |
|---|---|
| `RED.log` | 反事实断言失败的完整 vitest verbose 输出（rc=1） |
| `GREEN.log` | 正向断言全绿输出（rc=0，12 passed） |
| `result.json` | FC1 / A1 的 RED/GREEN 命令、期望、实际、证据路径 |
| `typecheck.a1.log` | A1 两文件隔离 typecheck（rc=0） |
| `typecheck.project.log` | 全项目 typecheck 输出（12 errors，均在 C1 文件） |
| `notes.md` | 本文件 |

> 命令适配说明：任务给定模板中的 `print(r.stdout)` 在本机 GBK 控制台遇到 `✓` 抛 `UnicodeEncodeError`（首次尝试即此因失败），故改用 Python 将 vitest stdout/stderr 以 UTF-8 写入日志、仅打印 ASCII 摘要；node 仍经 Python `subprocess` 调用，满足工具链约束。

## 五、锚点漂移（观察）

1. **A.7 落点口径**：`spec.md §附录A.7` 原文仍写「二选一，执行前定并登记」，未记录「选项①（cherry `__tests__`）」已定；任务 brief 称「A.7 已定（选项①，已登记）」。冻结锚点与执行口径存在记录缺口，建议主线程/Homura 追加登记（本叶只读，未改锚点）。
2. **同波写入竞态（瞬态）**：首次全项目 typecheck 时 `EurekaInstanceCensus.ts` 报 12 个解析错误；重跑后消失，仅剩无关的 `traceAggregator.ts:308` 既有错误。判断为 C1 并发写入的瞬态现象，非 A1 缺陷；A1 未触碰该文件。
3. **A1 brief 接口措辞**：topology §九 A1 写「读 `EurekaRuntimeManager.status()/handles`」，本叶按任务契约改为注入 `resolveHandles()`，未 import `EurekaRuntimeManager`；运行时接线留待 A2/C4。非矛盾，属可测性设计，需在 A2 brief 明确接线点。

## 六、残余 / 未闭合

- **FC1 未闭合**：需 A2（TrayService 消费 `onHealthChange`/`getState` + 橙/灰图标）与 MDLT 证据（切后端前后托盘图标资源名 + healthz 探针），不在本叶范围。
- **未接线**：服务尚未在 `index.ts`/A2 初始化；默认灰 fail-visible 符合回退约定。
- **轮询参数**：默认 `pollIntervalMs=3000`、`timeoutMs=1000`；「≤ 一个轮询周期」在 `timeoutMs <= pollIntervalMs` 时成立（默认满足）。产品若调整，需保持该关系或由 A2 明确可接受延迟。
- **初始事件**：初始状态为 `gray`，首探若仍 gray 不发事件（严格「仅变化时发事件」）；A2 初始化须先读 `getState()`。

## 七、回退

删除 `EurekaBackendHealthService.ts` 即回退；托盘默认灰 fail-visible。测试文件随实现同批删除即可，不影响既有文件。
