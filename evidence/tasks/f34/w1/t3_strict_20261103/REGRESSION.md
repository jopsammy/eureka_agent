# 回归结果 · f34 T3 严格口径（2026-11-03）

> 执行：`python run_regression.py`（串行；无窗旗标；单次均 < 5min）。
> 目的：**T3-4 既有绿项与主进程归因不回退**，并证明本轮只改判定/夹具、未伤产品行为。

## 1. 总表

| # | 项 | 命令（cwd） | 结果 | 日志 |
|---|---|---|---|---|
| A | pytest · f34 四套件 | `python -m pytest test_f34_eureka_guard.py test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py test_f34_session_mapping.py -q`（`modules/模块0_核适配层`） | **90 passed / 55.2s** | `pytest_all_f34.log` |
| B | vitest · 主进程行动服务器 | `pnpm exec vitest run --project main …/F34EMainActionServer.test.ts`（cherry） | **22 passed / 3.0s** | `vitest_main_action_server.log` |
| C | vitest · 终止/归因回归 4 文件 | `pnpm exec vitest run --project main` f27ClusterActions(43) + m13AbortTerminal(6) + terminalFrame(11) + e1e2(8) | **68 passed / 6.8s** | `vitest_regression.log` |
| D | typecheck:node | `pnpm run typecheck:node`（cherry） | **exit=2**，唯一错误 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（**未改动文件·既有基线**） | `typecheck_node.log` |

## 2. 与 fix_r3 基线对照

| 项 | fix_r3 | 本轮 | 说明 |
|---|---|---|---|
| pytest（4 套件） | 88 passed | **90 passed** | +2 = 新增 T3-1 逐层 / T3-2 fallback 两个用例 |
| vitest 主行动 | 22 passed | **22 passed** | 不变 |
| vitest 终止回归 | 68 passed | **68 passed** | 不变（T3-4 不回退） |
| typecheck:node | exit 2（1 个既有错误） | **exit 2（同一既有错误）** | 不变 |

## 3. T3-4 专项（从产物复算，不依赖单测）

| artifact | record | mismatch | 判定 |
|---|---|---|---|
| `fix_r3_live/T3/result.json` | `guard / failed / arbitrated` | false | **成立（不回退）** |
| `guard_map_20261103/T3/result.json` | `human / cancelled / human_terminated` | true | 不成立（旧 human 驱动样本；证明判据有区分力） |

## 4. 结论

- 产品侧行为**未改动**：本轮只新增/修改判定模块（纯函数）与 live 夹具的证据字段；
  `f34_eureka_guard.py` / `f34_hang_guard.py` runtime **零改动**。
- human 缺省路径（`cancelled/human_terminated`）由 68 passed 覆盖，**逐字不变**。
- cherry 三文件（I 组）**未再做修改**；既有 `driver=guard` 归因在 fix_r3 已落地并回归通过。
