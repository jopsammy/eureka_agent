# URSL P0 修复 + 单编译器重构证据（2026-11-05）

> **状态：未闭合。** 本目录只登记 P0 修复与重构的执行证据；闭合待主线程再拉 GN-004 T2。

## 一、结论

| 项 | 结果 |
|---|---|
| P0-4 单编译器 | F38 `ControlServer.undo` 只执行 P2a `UndoPlan`/`RecoveryPlan`；raw intent → `BlockedOutcome(control_version_unsupported)` |
| P0-1 空选区 | `R ⊆ scope(I)`；显式 `paths=[]` = 无操作 |
| P0-2 空执行结果 | `applied ⊇ R ∪ D(R)`；缺口 → `IN_SCOPE_UNRESOLVED` + `partial/undecidable` |
| P0-3 out_of_scope | plan 的 `out_of_scope` 只可追加、不可覆盖/清空 |
| P0-5 旧 checkpoint | DAG 同分支祖先判断；restore 非 head；版本不支持 → Blocked |
| P0-6 residue | 按 root/seq/session 过滤 |
| P0-7 G10 | marker 写 `receipt_id/open_branch/keep_class/quarantine/undo_key`；retention 生产调用 |
| G1 | per-checkpoint reverse delta；旧 target 用 τ 后累计 delta |
| Recovery | `RecoveryIntent/Plan/Receipt` + `compile_recovery` + `safe(τ)` oracle；无风险分级 |
| git 保留分级 | linear / cold / drop；receipt/open branch 永不 drop |
| CUI | `cui.recovery`；`cui.undo --priority=preempt`；Recovery 中默认 Undo blocked |

## 二、调用链

```
UndoIntent / RecoveryIntent
  → P2a compile_intent / compile_recovery
  → ExecutionRequest {plan, request_intent_key, undo_key, receipt_id}
  → F38 ControlServer.undo / recovery（DAG / reverse delta / rollback / marker / retention）
  → ExecutionResult
  → P2a apply_plan_result / apply_recovery_result
  → UndoReceipt / RecoveryReceipt
```

- P2a 侧：`modules/模块3_控制面闸门/undo_semantics/orchestrator.py`（注入 `PlanExecutor`，不 import `cui.*`）。
- F38 侧：`modules/模块14_崔判官系统/cui/api.py`。
- 真实链测试：`tests/test_cui_ursl_p0_repair.py::P2aToF38ChainTests`。

## 三、测试与回归

| 套件 | 命令 | 结果 | 证据 |
|---|---|---|---|
| P2a P0 + orchestrator | `pytest modules/模块3_控制面闸门/test_undo_semantics_p0_repair.py test_undo_semantics_orchestrator.py -q` | 22 passed | `p2a_p0_green.txt` |
| 模块3 全量 | `pytest modules/模块3_控制面闸门 -q` | 499 passed / 16 skipped | `m3_full_regression.txt` |
| F38 P0 | `pytest modules/模块14_崔判官系统/tests/test_cui_ursl_p0_repair.py -q` | 18 passed | `f38_p0_green.txt` |
| F38 全量 | `pytest modules/模块14_崔判官系统/tests -q` | 249 passed / 113 subtests | `f38_full_regression.txt` |
| 合并回归 | `pytest modules/模块3_控制面闸门 modules/模块14_崔判官系统/tests -q` | 748 passed / 16 skipped / 113 subtests | `combined_regression.txt` |
| 红先证 | `pytest ... -k "red_first or would_fail" -q` | 4 passed（反事实断言均触发 AssertionError） | `red_first_run.txt` |
| 器械自检 | F38 P0 run | journal 增长 / marker 存在 / 文件复原 | `p0_selfcheck.json` |

**不回归**：P1 原 231 passed（F38 全量 249 = 231 + 18）；P2a 原 98 passed（模块3 499 = 477 + 22）。

## 四、红先证（RED = 反事实期望 AssertionError；GREEN = 正向通过）

- P0-1：`test_p0_1_widening_would_fail` — GREEN 空选区 `reversible == ()`；RED 断言含 `msg` → AssertionError。
- P0-2：`test_p0_2_empty_result_would_fail` — GREEN `partial`；RED 断言 `complete` → AssertionError。
- P0-3：`test_p0_3_clear_would_fail` — GREEN `out_of_scope` 仍含 plan 项；RED 断言空 → AssertionError。
- P0-4：`test_red_first` — GREEN raw intent blocked；RED 断言 applied / 非 blocked → AssertionError。

## 五、残余 / 未闭合

1. GN-004 T2 未执行（本批不宣称闭合）。
2. V-URSL-3 跨模块传输未裁；当前 in-process `PlanExecutor`。
3. F38 FC27 RTO/SA 未实测；`RecoveryReceipt` 只承载字段。
4. P2b/P2c/P5（能力接线 / UI / 一等体验）未开始。
5. P4.1 `BlockedOutcome` schema 已由 P4.1 契约扩展补齐（`contract/blocked_outcome.schema.json`）；`write_locked` 已随 2026-11-05 单写锁批次加入 DTO `BlockedReason` 并在 T2 回修后同步 validator。
6. 跨进程幂等当前由 F38 `undo_execution` journal 承载；旧 `undo_receipt` 不再作为 F38 幂等索引，P2b/V-URSL-3 需统一 receipt store。
7. F38 当前把双腿都交给 artifact 执行器；session 腿（消息/片段）语义待 P2b-1 接线。
