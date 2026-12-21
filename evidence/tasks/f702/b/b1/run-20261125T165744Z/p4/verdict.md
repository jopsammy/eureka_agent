# B1 / G02 · 判定（实现者视角 · 待独立复核 · 不自称闭合）

> 叶：F702 面-B ⑥执行引擎支线 B1（G02），T-exec 车道当前唯一写者。
> run-scoped 证据：`test_reports/f702/b/b1/run-20261125T165744Z/`。
> 装置：进程内（FakeEventPort + AepController + Pool + fake runner）。判定 owner ≠ 实现者；本条**不构成 B1 闭合**。

## 0. 预注册门

- `prereg.json` mtime `17:00:47.085Z` < P1 首次采样 `17:05:53Z` < P3 `17:06:31Z` → **gate_holds=true**。
- 阈值 spec-direct（定性），未后派生；P2 未改判据/阈值。

## 1. 判据与证据（四值）

| # | 判据 | RED（反事实） | GREEN（有界合法终态） | 证据 |
|---|---|---|---|---|
| V1 | 无进展检测 | PASS：无阀 → 8s 内无 terminal，worker 仍活 | PASS：`failed` + `TX_STOP_TIMEOUT`，marker=`no_progress` | `p1/f40/v1-red`、`p3/f40/v1-green` |
| V2 | 单 run 墙钟 | PASS：无阀 → 8s 内无 terminal | PASS：`failed` + `TX_STOP_TIMEOUT`，marker=`wall_clock` | `p1/f40/v2-red`、`p3/f40/v2-green` |
| V3 | 资源预算 | PASS：读数未越限 → 8s 内无 terminal | PASS：强制越限 → `failed` + `TX_UNAVAILABLE`，marker=`resource_budget` | `p1/f40/v3-red`、`p3/f40/v3-green` |
| V4 | interrupt | PASS：不 interrupt → 4s 内无 terminal | PASS：interrupt → `interrupted`（runner 忽略 cancel 仍收口） | `p1/f40/v4-red`、`p3/f40/v4-green` |
| S5 | 5 步串行工具 | — | PASS：5/5（tool.call×5 / tool.result×5 全 ok），terminal=`completed`，model_calls=6 | `p3/f40/step5` |
| L | 终态合法性 | — | PASS：reason ∈ {interrupted,failed}；failed 的 error_code 均在目录内 | `p3/green.json` |

Adapter：P1 `{PASS:4}` wall 30.026s；P3 `{PASS:5}` wall 5.07s（经 `test_reports/_harness/test_entry_adapter.py`，单案≤120s / 整轮≤300s）。

## 2. 既有事实确认

`DEFAULT_MAX_TOOL_ROUNDS=None` / `DEFAULT_MAX_MODEL_CALLS=None`；`tool_rounds`/`model_calls` 仅观测计数，从不参与条件判断；主循环 `while True`。本叶**未新增任何轮次上限**。证据 `p0/forensics.json` + `p3/f40/step5/step5.json`。

## 3. 回归

| 套件 | 结果 |
|---|---|
| E12 lease reclaim | 8 passed |
| exactly-once（tx4 terminal exec） | 1 passed |
| fencing + run revival | 7 passed |
| cancel + execution | 26 passed |
| r15 run contract + authority + terminal route | 16 passed |

## 4. 改动 / 写面

- 产品代码改动：`session/execution.py`（sha `3686d63…`→`aea301f…`）、`session/config.py`（`2728c32…`→`3252cde…`）。
- `public/**` 未触；无 s0601。
- `http_api.py` / `router.py` / `u0_http_bridge.py` 在本叶窗口内被**并行兄弟车道**（C4b / C2·A5 / A3）写入，非本叶；其余受保护面（含 `public/**`）sha256 未变（见 `p2/impl.md §三`）。

## 5. 残余 / 回退

- 内部模型失败码 `model_*` / `TOOL_ROUND_LIMIT` 仍属另一命名空间（需 s0601，不在本叶写面）。
- V3 依赖 psutil；缺失时 fail-open。
- 回退：`EUREKA_SAFETY_*` 置 0 关闭对应阀（不重新引入轮次上限）。

## 6. 结论（待独立复核）

机制级全 PASS（无固定上限 + 5/5 + 四阀 4 RED / 4 GREEN + 终态合法 + 回归通过）。**点级三值 = `未闭合`**（待独立复核 + 人类裁决）；本叶不自称 B1 闭合。
