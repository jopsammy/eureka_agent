# B1 / G02 · P0 取证（现状 vs 目标）

> 叶：F702 面-B ⑥执行引擎支线 B1（G02），T-exec 车道当前唯一写者。
> run-scoped：`test_reports/f702/b/b1/run-20261125T165744Z/`。
> 本文件只记录**改前**事实（可复算）；改后判定见 `p4/verdict.md`。

## 一、既有事实：工具/模型轮次无固定上限（CONFIRMED）

可复算证据（改前 `execution.py` sha256 `3686d632…027596`）：

| # | 证据 | 位置 |
|---|---|---|
| 1 | `DEFAULT_MAX_TOOL_ROUNDS = None` | `execution.py:42` |
| 2 | `DEFAULT_MAX_MODEL_CALLS = None` | `execution.py:43` |
| 3 | 主循环 `while True`，仅当 `response.tool_calls` 为空才 `break` | `_run_turn_model` 主循环 |
| 4 | `tool_rounds = 0` / `model_calls = 0` 仅用于**观测计数** | `execution.py:1001-1002`（改前 871-872） |
| 5 | `tool_rounds += 1` / `model_calls += 1` 之后**无任何比较/拒绝分支** | `execution.py:1012/1027` |
| 6 | grep 结论：`tool_rounds` / `model_calls` 只出现于初始化与 `+= 1`，从不进入条件判断 | 见 `forensics.json.facts.no_fixed_round_cap` |

**经验证据**：P3 `step5` 实测 5 轮串行工具任务 **5/5** 完成（`tool.call`×5 / `tool.result`×5 全 ok），`model_calls=6`（5 工具轮 + 1 终轮），终态 `completed`，无任何拒绝。
→ 本叶**不新增**任何「轮次上限 / 最大轮数」硬截断。

## 二、改前缺失：四类非计数安全阀（CONFIRMED-missing）

- `face-topology.md §9.1` B1 行：**「四类非计数安全阀缺失（无 progress/budget/stall 判据）」**。
- 改前执行面只有 **interrupt** 一条停止路径（`interrupt → cancel_event/halt → _terminate_locked("interrupted")`）；无「无进展 / 墙钟 / 资源」判据，模型流或工具阻塞时 run 会挂住且无终态。
- 改前 sha256 / mtime 见 `pre_edit_snapshot.json`。

## 三、终态 error_code 目录（只读）

来源：`public/schema/terminal/terminal_error_codes.json`（version 1.0.0，**20** 个 code）。
本叶四类阀映射（**全部目录内，无需新增 code**）：

| 阀 | terminal_reason | error_code |
|---|---|---|
| V1 无进展 | `failed` | `TX_STOP_TIMEOUT`（执行未在截止内静止/完成） |
| V2 单 run 墙钟 | `failed` | `TX_STOP_TIMEOUT` |
| V3 资源预算 | `failed` | `TX_UNAVAILABLE`（无法在当前资源条件下继续；retryable） |
| V4 interrupt | `interrupted` | —（非 failed 不得携带 error_code） |

## 四、资源门

`avail = 12115.0MB ≥ 6144MB`（P0 采样）→ PASS。
