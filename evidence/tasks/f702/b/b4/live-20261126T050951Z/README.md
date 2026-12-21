# F702 面-C · B4 · live 机制探针（RED-B4-01 孤儿中断）

- 写者：面-C 叶「B4/B5/B6 live 机制探针」
- 目标（只读）：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`（`_halt_watcher` / `_register_inflight_child` / `_safe_interrupt` / `_inflight_children_for`）
- 方法：**进程内真实 `ExecutionService` + 真实 `builtin_tools.dispatch_tool`**，`fake runner = HangingRunner`（child 真挂住）；**不涉 Electron / 真核 / 真模型**。脚手架对齐已验收 B3。
- 时间：2026-11-26
- 唯一入口：**经 `test_reports/_harness/test_entry_adapter.py`**；探针自带代码级 watchdog（Timer + `os._exit`）。

## 一、结论（四值）

| 点 | RED id | verdict | 关键实测 |
|---|---|---|---|
| B4 | RED-B4-01 | **PASS** | dispatch 1 async child（`state=busy`，已登记在途）→ `parent.halt.set()` → child 在 **~0.02s** 内转 `terminal` / `interrupted`；`_safe_interrupt` 被 halt 守护线程实际调用 **1 次**（命中同一 child）；`registry_remaining=[]`、`busy_children=0`、**orphans=0**。 |

adapter 终态：`status=PASS case_verdict=PASS verdict_conflict=false exit=0 wall≈0.52s orphans=0 wall_violation=false`。

## 二、复算命令（原文）

正式（经 adapter，唯一入口）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg D:\eureka_agent\test_reports\f702\b\b4\live-20261126T050951Z\probe.py `
  --script-arg b4 --case-id b4 `
  --evidence-dir D:\eureka_agent\test_reports\f702\b\b4\live-20261126T050951Z\evidence `
  --json-out D:\eureka_agent\test_reports\f702\b\b4\live-20261126T050951Z\summary.json `
  --case-timeout-s 90 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --mdlt-gate off
```

直跑冒烟（不构成正式证据）：
```powershell
D:\miniconda3\python.exe D:\eureka_agent\test_reports\f702\b\b4\live-20261126T050951Z\probe.py b4
```

## 三、证据文件

- `probe.py`（argv=b4）、`b4_metrics.json`、`result.json`、`summary.json`、`evidence/b4/`（adapter run-scoped）

## 四、判据口径与说明

- **判据**：委派 async child 后父异常停止（`parent.halt.set()`，模拟父中断）→ child 终态 `terminal` 且 `terminal_reason=="interrupted"`，无在跑 child，`orphans==0`。
- 机制自证：探针在探针内 monkeypatch `builtin_tools._safe_interrupt` 计数（**不改产品源码，收尾复原**），证明 halt 守护线程确实经 `_safe_interrupt` 路径中断 child（`safe_interrupt_calls=1`，无异常）。
- `orphans` 定义 = max(在途登记残余, 该父名下仍非 terminal 的 child 数) = 0。
- 与 `test_task_bash.py::test_parent_halt_interrupts_all_async_children_no_orphans` 同法（通道 A）在本探针升级为独立进程机制级 live。

## 五、发现 / 范围边界

- 本点**未发现缺陷**：graceful halt（interrupt / 安全阀 / `_on_model_cancelled` 均置 `sess.halt`）→ 守护线程遍历在途 child `_safe_interrupt` → child `interrupted` 且登记自清，机制闭环成立。
- 范围边界（非本探针可覆盖、与 `b4/unit-evidence.md` §五 残差一致）：父**进程级硬崩溃**（进程死亡）时进程内 daemon 守护线程无法执行；这属进程外监督，超出 builtin 写面。本 live 探针证明的是「同进程内父 halt 传播」。
