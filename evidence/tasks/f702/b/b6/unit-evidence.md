# F702 面-C · B6（task 默认异步臂）单元证据

- 写者：面-C Leaf①（内建工具支线）
- 目标文件：`D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py`
- 判据来源：面-C 变更档 §2.2「异步开关」+ `test_reports/f702/red/cases.md` RED-B6-01（gate=`live`）
- 时间：2026-11-26

## 一、改了什么（B6）

| 项 | 旧 | 新 |
|---|---|---|
| 默认臂 | 同步轮询 `while service.state(child)` 到终态（`DEFAULT_TASK_TIMEOUT_S=600`），父 worker 被占用 | **异步**：创建 child + `prompt` 后立即返回 `{"ok":True,"content":{"child_session_id":<sid>,"arm":"async","status":"running"}}`，不轮询终态；父 worker 释放，支持 fan-out>1 |
| 同步开关臂 | 即旧行为 | `EUREKA_TASK_ASYNC_DEFAULT=0`（或 `false/no/off`）→ 走现状同步轮询到终态（`DEFAULT_TASK_TIMEOUT_S`） |
| 两臂一致性 | — | child 创建参数一致（agent/model/metadata/title/parentID）；async child 纳入 B4 在途注册表 |
| 开关解析 | — | `_task_async_enabled()`：缺省 / 空 = async；显式假值 = sync |

## 二、命令与原文输出（通道 A）

```powershell
python -m pytest test_task_bash.py -q
```

```text
.........................                                                [100%]
25 passed in 5.73s
```

防回归：

```powershell
python -m pytest test_a1_model.py test_governance_file_tools.py test_governance_entry.py -q
```

```text
...................................................................      [100%]
67 passed in 9.37s
```

新增用例：
- `test_task_default_async_returns_running_and_registers`：默认臂立即返回 `arm="async"`/`status="running"`，dispatch 耗时 <2s，child 仍 running，登记在途。
- `test_task_default_async_fanout_exceeds_one`：连续派 3 child 立即返回，`running>1`（fan-out>1），dispatch 总耗时 <3s（无同步阻塞）。
- 既有同步语义用例通过 `EUREKA_TASK_ASYNC_DEFAULT=0` 保留（`test_task_creates_child_and_returns_nonce` / `test_task_governance_child_born_with_family_agent` / `test_task_child_birth_carries_delegate_anchors` / `test_task_cancelled_when_parent_halted` / `test_task_child_failure_returns_task_failed`）。

## 三、红先证（反事实 RED → GREEN）

```powershell
python "C:\Users\jopsa\AppData\Local\Temp\opencode\red_first_f702c.py"
```

原文（B6 段）：

```text
RED   B6 released-before-terminal under sync arm: AssertionError (expected) :: sync arm blocked 2.02s
GREEN B6: async arm returned in 0.007s, fan-out running=3
```

- RED 反事实：同一「父 worker 立即释放（<1s）」判据在**同步开关臂**下阻塞 2.02s → AssertionError（证明判据可红，非恒真）。
- GREEN：默认异步臂 3 次 dispatch 共 0.007s 返回，3 child 并发 running（fan-out=3）。

## 四、逐点三值

| 通道 | 状态 | 说明 |
|---|---|---|
| 通道 A（单元） | **已闭合** | 默认 async 立即返回 running；fan-out>1；同步开关臂保留；两臂参数一致；async child 纳入 B4 注册 |
| 通道 B（live MDLT，RED-B6-01） | **BLOCKED(pending kernel window)** | 无运行栈；未自起栈；未写 PASS |

### 通道 B 后续 live 步骤（未执行）
1. P0：实例/端口/agent API 前置（当前无栈 → `BLOCKED`）。
2. P1：默认臂父并发派 3 child。
3. P2/P3：核对 `parent_worker_released=true`、`fanout_degree>1`、`sync_blocked=false`、账本 `arm=async`；经唯一入口适配器取证。

## 五、口径说明

- 安全阀基线 `sv-baseline-v1` 是**资源/时间/无进展/interrupt** 四类非计数阀，**不是轮次上限**；本臂并发受其资源阈值约束（V3 4096MB/1024MB），不新增计数限制。
- 默认异步为「创建即返回」语义：child 最终成功/失败不回传父 tool.result（父只拿 `status=running`）；需终态文本的调用方应显式切同步臂（这是 V4=B 契约的直接后果，非缺陷）。
