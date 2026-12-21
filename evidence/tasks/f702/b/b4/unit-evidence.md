# F702 面-C · B4（父停止 → 子孤儿中断）单元证据

- 写者：面-C Leaf①（内建工具支线）
- 目标文件：`D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py`
- 判据来源：面-C 变更档 §2.2「B4 孤儿中断」+ `test_reports/f702/red/cases.md` RED-B4-01/02（gate=`live`）
- 时间：2026-11-26

## 一、改了什么（B4）

| 臂 | 旧 | 新 |
|---|---|---|
| 同步开关臂 | 轮询 `service.state(child)`，halt → `_safe_interrupt(child)` + `task_cancelled` | **保持不变**（已覆盖 `test_task_cancelled_when_parent_halted`） |
| 异步臂 | 不存在（旧实现全同步） | 新增「按 `parent_sid` 的在途 child 注册表」：`_INFLIGHT_CHILDREN` / `_INFLIGHT_WATCHERS`；异步臂登记 child；每个父会话起 **daemon** 线程 `_halt_watcher` 阻塞式 `parent.halt.wait()`（**无 busy loop / 无界循环**），置位后遍历该父会话在途 child 逐个 `_safe_interrupt`，并自清理登记 |
| execution.py | — | **未修改**；优雅 halt（interrupt / 安全阀 / `_on_model_cancelled` 均置 `sess.halt`）即可覆盖，无需级联 |

新增函数：`_register_inflight_child(parent_sid, parent, service, child_sid)`、`_halt_watcher(...)`、`_inflight_children_for(parent_sid)`（只读诊断/测试视图）。

## 二、命令与原文输出（通道 A）

```powershell
python -m pytest test_task_bash.py -q
```

```text
.........................                                                [100%]
25 passed in 5.73s
```

新增/相关用例：
- `test_parent_halt_interrupts_all_async_children_no_orphans`：父派 2 async child（slow），父 `halt` 后两 child 均 `terminal_reason=interrupted`，`session.terminal` 为 child 最后事件（停后无输出），登记表清空。
- `test_task_async_default_returns_running_and_registers`：async 返回后 child 在登记表；drain 后 interrupted 且清空。
- `test_task_cancelled_when_parent_halted`：同步开关臂保留（父 halt → `task_cancelled` + child interrupted）。

## 三、红先证（反事实 RED → GREEN）

```powershell
python "C:\Users\jopsa\AppData\Local\Temp\opencode\red_first_f702c.py"
```

原文（B4 段）：

```text
RED   B4 no-orphan-claim-before-halt: AssertionError (expected) :: in-flight child exists before parent halt
GREEN B4: parent halt interrupted in-flight async child; orphans=0
```

- RED 反事实：未 halt 就宣称「无在途 child」→ 登记表非空，断言失败（证明孤儿判据有区分力）。
- GREEN：父 halt 后 child 终态 `interrupted`，登记表清空（`len(orphans)==0`）。

## 四、逐点三值

| 通道 | 状态 | 说明 |
|---|---|---|
| 通道 A（单元） | **已闭合** | async 注册 + halt 遍历中断 + 登记自清理；同步臂保留 |
| 通道 B（live MDLT，RED-B4-01/02） | **BLOCKED(pending kernel window)** | 无运行栈；未自起栈；未写 PASS |

### 通道 B 后续 live 步骤（未执行）
1. P0：实例/端口/agent API 前置（当前无栈 → `BLOCKED`）。
2. P1：父会话委派 1 child（长任务），随后 `interrupt()` 父。
3. P2/P3：核对 child 终态 `interrupted`、停后 30s 采样 `child_emitted_after_stop=0`、`orphans=[]`，经唯一入口适配器取证。

## 五、闸门包结论（B4 是否需要 execution.py 级联）

**不需要。** 证据：
- `execution.interrupt()`（`execution.py:1888-1892`）置 `sess.cancel_event`/`sess.halt` 并写终态；安全阀 `_trip`（`execution.py:1158-1159`）与 `_on_model_cancelled`（`execution.py:1259`）同样置 `halt`。
- 异步他人 halt 监护线程监听同一 `sess.halt`，halt 置位即遍历中断，闭环不依赖执行引擎改动。
- 残余（非本面可闭合）：父**进程级硬崩溃**（进程死亡）时 in-process 守护线程无法执行；这属进程外监督，超出 builtin 写面，登记为残差，不伪造闭合。
