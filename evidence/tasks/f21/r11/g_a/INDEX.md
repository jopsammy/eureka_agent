# F21 R11 G-A 组证据索引（GN-004 委派假失败根修）

> 变更档：`.trae/documents/20261010_模块0_R11P0治理结算假失败根修.md`
> 全部为 python 直跑（unittest）输出原文；RC=0 = 全绿。

## 基线（修前）

| 文件 | 结果 |
|---|---|
| `baseline_test_u0_governance_submission.txt` | 54 tests OK |
| `baseline_test_u0_governance_consumer.txt` | 28 tests OK |
| `baseline_test_e22_consumer_advisory.txt` | OK |
| `baseline_test_u0_p4_process_state.txt` | 7 tests，1 FAIL（`test_same_process_stale_file_still_dispatches`，mtime/时序敏感既有红） |
| `baseline_test_u0_subagent_spawn_budget.txt` | OK |
| `baseline_test_u0_http_bridge.txt` | 55 tests，1 FAIL + 1 ERROR（kernel-unreachable 族 ×2，活体核在场既有红） |
| `baseline_test_u0.txt` | OK |

## 红先证（修前必红）

| 文件 | 结果 |
|---|---|
| `red_run_r11ga.txt` | 新用例组 3/3 红：①`execution_failed != execution_succeeded`（核心复现，旧串「SSE 兜底结算无事件循环」假失败）；②注入不被咨询同型假失败；③旧④级错误串无「全部调度兜底不可用」 |

## 绿跑（修后）

| 文件 | 结果 |
|---|---|
| `green_run_r11ga.txt` | 新用例组 3/3 绿（succeeded + conclusion=通过 + evidence 非空；注入命中；④级双子串命中） |

## 回归（修后，零新增红）

| 文件 | 结果 |
|---|---|
| `regression_test_u0_governance_submission.txt` | 57 tests OK（54 基线 + 3 新增） |
| `regression_test_u0_governance_consumer.txt` | 28 tests OK（恢复复核后重采） |
| `regression_test_e22_consumer_advisory.txt` | OK |
| `regression_test_u0_p4_process_state.txt` | 7 tests OK（基线 1 既有红翻绿——环境时序，非行为变更） |
| `regression_test_u0_subagent_spawn_budget.txt` | OK |
| `regression_test_u0.txt` | OK |
| `regression_test_u0_http_bridge_grouped.txt` | 组2（ThinWrapper+SubagentBus）14 OK + 组3（Ec7AskGate+ResolvePendingU6）10 OK；组0/1 受既有退出挂起超时（见下） |
| `regression_test_u0_http_bridge_byclass.txt` | 逐类：Session 6 / Sse 3 / DroppingQueue 3 / Reply 3 / InterruptAndMessage 3 / HumanWait 2 OK；ErrorMapping 1 FAIL = 基线同款 `test_kernel_unreachable_maps_502`；Config 1 ERROR = 基线同款 `test_sse_kernel_unreachable_returns_500`（httpx.ReadTimeout 形态，活体核在场）；EndToEnd 1/1 测试过（超时仅为退出挂起） |

## 既有异常 A/B 判定（非本批引入）

- Session+Sse 组合「测试全过但进程退出挂起」：线程清单非 daemon 仅 MainThread（疑 b7-reconcile executor atexit join 被机器负载放大）。
- A/B：临时回退本批全部代码 → 同样 45s 挂起（KILLED）；恢复修复版 → 新用例仍 3/3 绿。⇒ 挂起 = 既有环境态。
