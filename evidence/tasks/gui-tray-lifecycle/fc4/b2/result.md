# f48 W3 · B2 — FC4 结果（WindowRegistry hideAll 通道 A）

- 点：`B2`（topology §三 B2 行 / §九 B2 brief）
- 判据承载：`FC4`（hide 后窗口可见性 false、后台进程/端口不变）；`FC3` 的窗口登记/隐藏语义前置
- 三值：**B2 通道 A 单测 = 通过（仅单测）**；**FC4/FC9 端到端 MDLT（进程表+端口 owner 快照）属后续 = 未闭合**

## 命令

在 `cherry-studio-v1.9` 经 Python subprocess 调 `node` 执行 `node_modules/vitest/vitest.mjs`：

```
node <cherry>/node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/EurekaWindowRegistry.test.ts
```

## 两跑制（红先证）

| 跑 | env | RC | passed / failed / skipped | 证据 |
|---|---|---|---|---|
| GREEN | （无） | `0` | 9 passed / 0 failed / 1 skipped（RED 用例默认跳过） | `GREEN.log` |
| RED | `EUREKA_B2_RED=1` | `1` | 9 passed / 1 failed / 0 skipped | `RED.log` |

RED 失败行（反事实，GREEN 下被 skip）：

```
FAIL main src/main/services/__tests__/EurekaWindowRegistry.test.ts > RED 反事实（必须失败） > RED：hideAll/showAll 应调用 process.kill（反事实）
AssertionError: expected "kill" to be called at least once
```

> RED 失败 = 判据非恒真；GREEN 全绿 = 正向判据成立。两跑同时成立。

## GREEN 覆盖（9 条）

1. hideAll 收起 main / mini / 发现的 TUI **可见**窗口；已不可见窗口不触发 hide。
2. hideAll 幂等：连调两次终态一致、第二次返回 0、不重复 hide、`isHidden()===true`。
3. 隐藏后 showAll 恢复全部窗口可见、`isHidden()===false`。
4. showAll 幂等：全可见时再调返回 0、不重复 show。
5. register/unregister/describe 正确。
6. 发现源未登记窗口归类 `tui`。
7. 已登记窗口同时出现在发现源时不重复、保留登记 kind。
8. destroyed 窗口 hide/show/describe 全部安全跳过。
9. J5：hideAll+showAll 全程 `process.kill` / `window.close` / `window.destroy` 均 0 调用。

## 说明

- 单测经 `tests/main.setup.ts`；本文件 `vi.mock('electron')` 提供 BrowserWindow 替身，并用注入的 `listAllWindows` 假窗口列表，**不真实开窗**。
- `process.kill` 在 beforeEach 用 `vi.spyOn(...).mockImplementation(() => true)` 拦截，防止误杀；断言 0 调用。
- 未做：多实例真实窗口/进程表/端口 owner 快照（MDLT，属 D1/C4 后续波）。

## 新增 typecheck

`node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.node.json --composite false`：本点改动文件（`EurekaWindowRegistry.ts` / `WindowService.ts` / `TrayService.ts` / 测试）**0 error**；全仓仅剩 W2 已记录的无关预存 `idepanel/traceAggregator.ts(308,11) TS2322`。详见 `typecheck.node.log`。
