# 安全阀基线（SAFETY_VALVE_BASELINE）

> 按 `test_reports/f702/gate/SAFETY_VALVE_BASELINE_TEMPLATE.md` 填写。本表只描述**已实测冻结**的阈值与用例，不含「计划中/应该」。
> 依据：`zhongda/03-capability-strategy/face-spec.md §一 拓扑依赖`（B1 安全阀基线 = 面-C B2 前置接口）+ `§四 面接口契约`。

## 一、基线标识

| 字段 | 值 |
|---|---|
| 版本 | `sv-baseline-v1` |
| 冻结时间 | `2026-11-26T01:10:00+08:00` |
| 冻结人 / 支线 | 面-B ⑥执行引擎支线 B1（G02）· T-exec 车道唯一写者（task_id 由拉起方回填） |
| 对应代码基线 | `session/config.py` sha256 `5db77a5fa28df83dcaa43f580b9fc624695af3c1cd603caef6c3b27739bb26f4`；`session/execution.py` sha256 `aea301f262214d8d18a3e19a6a62f3ce6ac55def488168b1bca612a0525d100a` |
| 证据根 | `test_reports/f702/b/b1/run-20261125T165744Z/` |

## 二、四类安全阀（实测值）

> 说明：正式冻结阈值为下表「阈值」列；注入用例为适配单案 ≤120s 把阈值**按比例缩小**（1.0s）或强制资源越限，语义/触发条件不变。两类证据：RED（阀关→无 terminal，反事实）+ GREEN（阀开→有界内合法终态）。

| # | 安全阀 | 触发判据（实测口径） | 阈值（冻结值） | 触发后动作 | 注入用例（file / case id） | 判定 |
|---|---|---|---|---|---|---|
| V1 | **无进展检测** | 连续 N 秒无新 assistant / `tool.call` / `tool.result` append（进度点=成功 append） | `N = 900`（单位：秒） | 终止本 run；终态 `failed` + `TX_STOP_TIMEOUT` | `p1/f40/v1-red`、`p3/f40/v1-green`（注入 1.0s） | `PASS` |
| V2 | **单 run 墙钟预算** | 单次 run 累计墙钟（`turn_started_mono` 起） | `T = 7200s` | 终止本 run + 终态 `failed` + `TX_STOP_TIMEOUT` | `p1/f40/v2-red`、`p3/f40/v2-green`（注入 1.0s） | `PASS` |
| V3 | **资源预算** | 进程 RSS / 系统 avail（psutil；不可测 fail-open） | `RSS ≤ 4096MB`；`avail ≥ 1024MB` | 降载=终止本 run；终态 `failed` + `TX_UNAVAILABLE` | `p1/f40/v3-red`、`p3/f40/v3-green`（强制 RSS 越限） | `PASS` |
| V4 | **interrupt** | 人类 / 治理 `interrupt()` 路径 | `—` | 收到即终止，写终态 `interrupted`（不依赖 worker 响应 cancel） | `p1/f40/v4-red`、`p3/f40/v4-green` | `PASS` |

- 采样周期：`safety_check_interval_s`（默认 5s）。
- 阈值选择：V1(900s) 高于既有同步 task 阻塞上界（~600s），避免误杀合法长工具，目标为防「永久挂住」而非限速；V2 为单 run 墙钟预算。
- 终态硬约束：仅 `interrupted | failed`；`failed` 的 `error_code` 均在 `public/schema/terminal/terminal_error_codes.json` 目录内（`TX_STOP_TIMEOUT` / `TX_UNAVAILABLE`）。
- 全部阀经**唯一 durable writer**（`_terminate_locked → request_terminal`）收口；无第二条终态写路。

## 三、红线声明（J2）

- [x] 本次实现**未引入任何「轮次上限 / 最大轮数」式硬截断**（`DEFAULT_MAX_TOOL_ROUNDS=None`；`tool_rounds`/`model_calls` 仅观测，不参与判断）。
- [x] 安全阀**不是计数型**（按「无进展时长 / 墙钟 / 资源 / interrupt」触发，不按「第 N 轮」）。
- [x] 5 步串行工具任务实测：`5/5` 完成，账本达成率 `≈100%`（`tool.call×5` + `tool.result×5` 全 ok；证据 `p3/f40/step5/step5.json`）。

## 四、接口使用说明（给面-C）

| 项 | 面-C 可直接引用什么 |
|---|---|
| B2 放开 shell 的前置 | 本表 §二 四类安全阀**全部 `PASS`** 且阈值冻结（`sv-baseline-v1`） |
| B6 异步并发量级上限 | 参考 V3（资源预算 4096MB/1024MB）与 V1（无进展 300s）阈值，不得突破 |
| 变更通知 | 阈值变更须升 `sv-baseline-v2` 并通知面-C leader（`face-tasks` 台账留痕） |

## 五、未决 / 残差

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| 1 | 内部模型失败码命名空间 | 登记 | `model_*` / `TOOL_ROUND_LIMIT` 未迁入 public 目录（需 s0601，不在 B1 写面）；本基线四类阀**不使用**这些码。 |
| 2 | V3 psutil 依赖 | 登记 | 缺失时资源阀 fail-open（不误杀）；基线以 psutil 可用为口径。 |
| 3 | live 长跑复跑 | 未做 | 本基线为机制级注入验证；真实长跑/真实资源压力下的复跑非 B1 判据。 |

## 六、签署

| 角色 | 结论 | 时间 |
|---|---|---|
| 面-B leader（提供方） | 待独立复核 / 待签收 | — |
| 面-C leader（消费方） | 已接受（核实 sv-baseline-v1 V1–V4 全 PASS + 就绪三锁：B3 已闭合 / 4 写面文件门开前未变） | 2026-11-26 |
| GN-004（可选独立观察） | 待观察 | — |
