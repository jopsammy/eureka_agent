# 契约 2.0.0（并发 0/0）测试对齐 —— 证据汇总

- 日期：2026-11-18
- 范围：`modules/模块0_核适配层/test_u0_subagent_batch.py`（仅测试期望 + 注释 + 新增正向用例）
- 产品代码：**零改动**（`u0_*.py` 未修改）
- 契约：`public/config_template/subagent_limits.schema.json` @2.0.0 只读消费（未修改）
- 入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）
- 时间墙：step=30s / case=120s / whole=300s（`--approved-overrun --approval-ref parent-task:contract_0_0_tests whole<=300s`）/ stall=30s
- 资源：RSS<1GB、avail≥6144MB（实测 avail ≥13.0GB、child RSS ≤109MB）

## 1. RED 先证（改前）

| 项 | 值 |
|---|---|
| 证据目录 | `red_batch/`（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans 齐备） |
| 退出状态 | `FAIL` rc=1（自然退出，非 TIMEOUT/STALL） |
| 失败点 | `test_u0_subagent_batch.py::TestConcurrencyBudget::test_default_limits_from_frozen_contract` |
| 原始输出 | `AssertionError: 0 != 2`（`test_u0_subagent_batch.py:124`）；`1 failed, 16 passed in 2.62s` |
| 归因 | 测试断言字面 2/3，而 `DEFAULT_LIMITS` 由冻结契约 default=0 加载 → **测试期望落后于契约**，非产品缺陷、非基建缺陷（无 collect 错误、其余 16 例全绿） |

## 2. 红先证（新正向判据非恒真，反事实消融）

- 探针：`red_proof_zero_cap_probe.py`（进程内 monkeypatch，把 0 误解释为上限 1，**不改产品文件**）
- `red_proof2/` = PASS rc=0：`PART_A red_detected=YES` + `PART_B green_ok=YES (global=16 batch=16)` + `VERDICT=JUDGE_NOT_TAUTOLOGICAL`
- `red_proof/` = FAIL rc=1：**探针自身缺陷**（sys.path 指向仓库根而非 `modules/`，D-T2 器械缺陷），已在 `red_proof2` 修正并复跑通过；**未据此判定任何产品红/绿**
- 判据区分力的第二证据：同一 N=8 probe 形态在显式 2/3 下必抛 `ConcurrencyLimitError`（`test_admit_batch_execution_point` / `test_over_*_fail_loud`）

## 3. GREEN（改后，全部经 F40 适配器）

| 套件 | 证据目录 | 状态 | 数字 | wall |
|---|---|---|---|---|
| test_u0_subagent_batch.py | `green_batch/` | PASS rc=0 | 20 passed | 4.2s |
| test_u0_subagent_spawn_budget.py | `green_spawn_budget/` | PASS rc=0 | 9 passed | 5.3s |
| test_u0_governance_consumer.py | `green_gov_consumer/` | PASS rc=0 | 32 passed | 3.7s |
| test_u0_governance_submission.py | `green_gov_submission/` | PASS rc=0 | 57 passed | 22.6s |
| test_u0_kernel_backend_r13_5.py | `green_kernel_backend/` | PASS rc=0 | 22 passed | 30.9s |
| test_u0_gov_recall_routes.py | `green_gov_recall_routes/` | PASS rc=0 | 5 passed | 5.8s |
| test_u0_subagent_signal.py | `green_subagent_signal/` | PASS rc=0 | 37 passed | 3.7s |

- 无 BLOCKED / UNDECIDABLE / TIMEOUT / STALL
- 每个 case 目录均含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`
- `orphans.json` 全为空（`orphans: []`），无残留进程

## 4. 用例保留确认（未删除、未放宽）

- 保留：`test_over_batch_limit_fail_loud`、`test_over_global_limit_fail_loud`、`test_admit_batch_execution_point`（显式 2/3 → `ConcurrencyLimitError`）、`test_invalid_limits_fail_loud`（-1 / True → `BatchError`）
- 新增（仅正向 0/0）：`test_zero_limits_no_cap_same_batch`（N=16 同批）、`test_zero_limits_no_cap_across_batches`（N=16 跨批）、`test_zero_limits_explicit_dict_no_cap`（显式 0/0 + release/幂等）
- 只改断言值：`test_default_limits_from_frozen_contract`（2/3 → 0/0，随契约 2.0.0）

## 5. 未闭合项 / 残留风险

1. **产品侧 stale docstring（未改，属产品文件）**：`u0_governance_consumer.py:121`「缺省用冻结契约默认 2/3」、`:542`「None = 用冻结契约默认（2/3）」。行为已随契约变 0/0，仅注释未同步 → 建议单列文档改动（非语义缺陷，不影响行为）。
2. `u0_governance_consumer.py` 其余「并发上限拒绝」日志/文案为条件触发，0/0 下不触发，无需改。
3. `test_u0_subagent_signal.py:386` 与 `test_u0_subagent_spawn_budget.py` 的 2/3 均为**显式注入**（测预算机制本身），语义应保留，未改。
