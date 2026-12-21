# B1 / G02 · P2 实施与修形（实现者视角）

> 依据：`p0/forensics.md`（无固定上限已确认 + 四类阀缺失）+ `test_reports/f702/gate/SAFETY_VALVE_BASELINE_TEMPLATE.md §二 V1–V4`。
> 纪律：不引入任何「轮次上限」；四类阀经**唯一 durable writer** 收口；不改 public/、bridge、http_api、router、builtin_tools、cherry、current-note。

## 一、设计（非计数安全阀）

每 turn 启动一个看护线程 `_start_safety_watchdog`（仅模型路径）。看护线程**不直接写终态**，只：
1. 置 `sess.safety_valve / safety_error_code / safety_detail` + `sess.last_error`；
2. `sess.cancel_event.set()`（打断阻塞中的 provider 读）+ `sess.halt.set()`。

终态仍由 **turn 退出路径**经既有唯一 writer 收口：
- `ModelCancelled` 路径 → `_on_model_cancelled`（识别 `safety_valve` → `_terminate_locked("failed", error_code=<目录内>)`；否则保持 `interrupted`）；
- 其他退出 → `_ensure_turn_terminal`（`failed` 时携带 `sess.safety_error_code`）。

⇒ exactly-once（`_terminate_locked` 状态守卫 + `request_terminal`）与单 durable writer 不被破坏；无第二条终态写路。

判据（非计数、可观测）：

| 阀 | 触发判据 | 冻结默认 | 动作 | 终态 |
|---|---|---|---|---|
| V1 无进展 | `now - last_progress_mono >= progress_timeout`（进度点 = 新 assistant / tool.call / tool.result append） | 900s | 终止本 run | failed + `TX_STOP_TIMEOUT` |
| V2 墙钟 | `now - turn_started_mono >= run_wall_clock` | 7200s | 终止本 run | failed + `TX_STOP_TIMEOUT` |
| V3 资源 | `rss > rss_limit` 或 `avail < avail_floor`（psutil；不可测则 fail-open 不误杀） | RSS 4096MB / avail 1024MB | 终止本 run | failed + `TX_UNAVAILABLE` |
| V4 interrupt | 人类/治理 `interrupt()` | — | 立即写终态（不依赖 worker 响应） | interrupted |

采样周期 `safety_check_interval_s`（默认 5s；0 阈值 = 关闭该阀，用于消融/RED 臂）。

> **默认阈值选择理由**：V1/V2 取 `900s / 7200s`（而非更小值），以高于既有同步 task 阻塞上界（~600s），避免把合法长工具误判为「无进展」；其目标是防「永久挂住」而非限速。体积/时间无关。注入用例按比例缩到 1.0s（语义不变），正式冻结值以 `SAFETY_VALVE_BASELINE.md` 为准。最终默认值定稿后已重跑 P1/P3 与回归。

## 二、改动文件 + 行号 + diff 摘要

### `modules/模块i_EurekaProkaryon/session/config.py`（sha256 `2728c32…` → `5db77a5…`）

| 区段 | 摘要 |
|---|---|
| `ExecConfig`（约 104-113） | 新增 `safety_progress_timeout_s=900.0` / `safety_run_wall_clock_s=7200.0` / `safety_rss_limit_mb=4096` / `safety_avail_floor_mb=1024` / `safety_check_interval_s=5.0` |
| `from_env`（约 178-197） | 新增 `EUREKA_SAFETY_*` env/json 解析（0 = 关闭） |

### `modules/模块i_EurekaProkaryon/session/execution.py`（sha256 `3686d63…` → `aea301f…`）

| 区段 | 行号 | 摘要 |
|---|---|---|
| 安全阀常量 + 资源读数 | 83-107 | `SAFETY_VALVE_*` / `SAFETY_ERROR_CODE_*`；`_read_resource_usage()`（psutil，可故障注入，fail-open） |
| `SessionState` | 246-252 | add-only 内部字段 `turn_started_mono/last_progress_mono/safety_valve/safety_error_code/safety_detail`（不进 frame） |
| `_reopen_run_locked` | ~636 | 新 run 重置安全阀字段 |
| `_run_turn` | 758-797 | 记录 turn 起点/进度点；启动/停止看护线程 |
| `_start_safety_watchdog` | 822-900 | 看护线程：V1/V2/V3 判据 → 置标记 + cancel/halt（不写终态） |
| `_ensure_turn_terminal` | 918 | `failed` 携带目录内 `error_code`；探针记录 `safety_valve` |
| `_on_model_cancelled` | 947-956 | 阀触发 → failed+目录码；否则 interrupted（V4/用户） |
| `_append_assistant` / `_append_tool_call` / `_append_tool_result` | 1148 / 1211 / 1246 | append 成功 = 进展，重置 V1 计时 |

**未新增任何轮次上限**；`DEFAULT_MAX_TOOL_ROUNDS=None` 保持。

## 三、写面纪律（并行环境观察）

本叶**只写** `execution.py`、`config.py` 与 `test_reports/f702/b/b1/**`。pre/post sha256 对账：
- `execution.py` / `config.py`：变更（预期，本叶写面）。
- `http_api.py`（mtime `17:05:17Z`，46707→51314）/ `router.py`（mtime `17:10:51Z`，72380→74275）/ `u0_http_bridge.py`（mtime `17:09:33Z`，472096→480058）：**由并行兄弟车道**（C4b http_api / C2·A5 router / A3 bridge）在本叶窗口内写入，**非本叶**（本叶无任何对这三文件的工具写调用；大小变化为真实内容改动）。属面-B 默认并行态（AGENTS §4.15），不构成本叶越界。
- 其余受保护面（`public/**`、`u0_kernel_adapter.py`、`event_port.py`、`builtin_tools.py`、`model_runner.py`、`current-note.md`）：sha256 未变（`public/schema/terminal/terminal_error_codes.json` 前后一致）。

## 四、回归自检（实现者侧）

| 套件 | 结果 |
|---|---|
| `test_r15_e12_lease_reclaim.py`（E12 lease） | 8 passed |
| `test_cancel.py` + `test_execution.py` | 26 passed |
| `test_tx4_terminal_exec.py`（exactly-once 终态） | 1 passed |
| `test_tx6_fencing.py` + `test_run_revival.py` | 7 passed |
| `test_r15_run_contract.py` + `test_r15_authority_layers.py` + `test_terminal_route.py` | 16 passed |

## 五、残余

- 内部模型失败码（`model_*` / `TOOL_ROUND_LIMIT`）仍属另一命名空间，未迁入 public 目录（需契约 owner + s0601；不在本叶写面）——本叶新增的安全阀终态**不使用**这些码。
- V3 资源读数依赖 psutil；缺失时阀 fail-open（不误杀），基线以 psutil 可用为口径。
