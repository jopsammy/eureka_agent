# F702 面-C · B6 · live 机制探针（RED-B6-01 默认异步臂）

- 写者：面-C 叶「B4/B5/B6 live 机制探针」
- 目标（只读）：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`（`_run_task` 异步臂 / `_task_async_enabled` / `_register_inflight_child`）
- 方法：**进程内真实 `ExecutionService` + 真实 `builtin_tools.dispatch_tool`**，`fake runner = HangingRunner`（child 真挂住）；**不涉 Electron / 真核 / 真模型**。脚手架对齐已验收 B3（`test_reports/f702/b/b3/run-20261125T181410Z/b3_probe.py`）。
- 时间：2026-11-26
- 唯一入口：**经 `test_reports/_harness/test_entry_adapter.py`**（代码级时间墙 + 证据契约）；探针自带代码级 watchdog（Timer + `os._exit`）作纵深防护。

## 一、结论（四值）

| 点 | RED id | verdict | 关键实测 |
|---|---|---|---|
| B6 | RED-B6-01 | **PASS** | 3 次 dispatch 耗时 **0.0008–0.0016s**（均 <1s，父上下文未被同步阻塞）；`arm="async"`/`status="running"` ×3；**fan-out=3**（3 child 均 `busy`）；每个 child 账本有 `session.created`（器械自检）；补充：同步开关臂 `EUREKA_TASK_ASYNC_DEFAULT=0` 仍返回文本（parity=true）。 |

adapter 终态：`status=PASS case_verdict=PASS verdict_conflict=false exit=0 wall≈0.52s orphans=0 wall_violation=false`。

## 二、复算命令（原文）

正式（经 adapter，唯一入口）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg D:\eureka_agent\test_reports\f702\b\b6\live-20261126T050951Z\probe.py `
  --script-arg b6 --case-id b6 `
  --evidence-dir D:\eureka_agent\test_reports\f702\b\b6\live-20261126T050951Z\evidence `
  --json-out D:\eureka_agent\test_reports\f702\b\b6\live-20261126T050951Z\summary.json `
  --case-timeout-s 90 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --mdlt-gate off
```

直跑冒烟（不构成正式证据）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\f702\b\b6\live-20261126T050951Z\probe.py b6
```

## 三、证据文件

- `probe.py` —— 探针本体（argv=b6）
- `b6_metrics.json` —— 详细判据值 / 耗时 / 逐次结果 / watchdog 状态
- `result.json` —— 探针自写四值 verdict 摘要
- `summary.json` —— adapter 汇总（status/case_verdict/exit/orphans）
- `evidence/b6/` —— adapter run-scoped 证据（`result.json`/`time_wall.json`/`preflight.json`/`orphans.json`/`phases.jsonl`/`stdout.log`/`stderr.log`/`cmd.json`/`resources.json`/`case_result.json`）

## 四、判据口径与说明

- **判据**：每次 `dispatch_tool("task")` 快速返回（<1s，父上下文未被 ≤600s 同步阻塞）、`content.arm=="async"`、`status=="running"`、3 child 同时 running（fan-out>1）。
- 父 `SessionState` 为 idle 执行上下文（`parent_prompted=false`）；`runner=HangingRunner` 使 child 真挂住——因此「快速返回 + child 仍 running」直接证明 `_run_task` 走了异步臂、未轮询 child 终态。与 `test_task_bash.py::test_task_default_async_fanout_exceeds_one` 同法（通道 A）在本探针升级为独立进程机制级 live。
- 补充覆盖：同步开关臂（`EUREKA_TASK_ASYNC_DEFAULT=0`）行为与现状一致（返回 child 最终文本、无 `arm` 键），证明异步改造未破坏同步臂（仅供旁证，不改变 RED-B6-01 主判据）。
- 未改任何产品源码 / 契约；探针仅本目录内新增。

## 五、发现

- 本点**未发现缺陷**：默认异步臂与文档/单元证据一致。
- 已知范围边界（非缺陷，V4=B 契约直接后果）：默认异步「创建即返回」不回传 child 终态文本；需终态者应显式切同步臂。
