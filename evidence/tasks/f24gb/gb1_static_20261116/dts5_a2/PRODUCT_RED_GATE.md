# 产品红闸门包 · f24 GB1 A2（GN-004 spawn 失败未收口）

- 日期：2026-11-18
- 来源：f24 GB1 · A2 D-T5 叶（同一 task 续接）
- 变更档：`.trae/documents/20261118_模块0_f24_A2_DT5与迁移mock对齐.md`
- 测试落点：`tests/integration/test_fault_injection.py::test_bridge_restart_rebuilds_projection_from_ledger`
- 判定：**产品红（未修复）**；本叶只改测试，不改产品

## 1. 现象

GN-004 上交在 2.0.0 下由 madoka 自动 `decision=allow` / `status=decision_approved`
并异步 dispatch。当 spawn 失败（离线父会话 / 核不可达）时，事务**应**经失败路径收口为
`execution_failed`；**实测滞留 `decision_approved`**（无终态出口，直到进程重启
`recover_unconfirmed()` 才标 `recovery_required`）。

## 2. 复现（离线、确定、不碰共享资源）

- 核基址钉到私有**未监听端口**：`kernel.KERNEL_BASE_URL = http://127.0.0.1:<free_port>`；
- 上交 `submission_type=GN-004`，`session_id="itest-offline-parent"`（离线父会话）；
- 断言：`decision_approved + decision.value==allow`（PASS）→ 冷重建 version 不变（PASS）
  → 账本链 accepted/question_asked/human_approved（PASS）→ 终态必须 `execution_failed`（**RED**）。

命令（经 F40 唯一入口）：

```
D:\miniconda3\python.exe -X utf8 test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f24gb/gb1_static_20261116/dts5_a2/run_pytest_case.py \
  --script-arg --timeout --script-arg 240 --script-arg -- \
  --script-arg tests/integration/test_fault_injection.py \
  --script-arg -k --script-arg bridge_restart --script-arg -v \
  --case-id DTS5-A2-fault-GN004 --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref f24-DTS5-A2-20261118 \
  --evidence-dir test_reports/f24gb/gb1_static_20261116/dts5_a2/evidence_fault_gn004
```

## 3. 期望 / 实测

| 项 | 期望 | 实测 |
|---|---|---|
| 重启前 status | `decision_approved`（decision=allow） | 同（PASS） |
| 冷重建后 version | 不变 | 不变（PASS） |
| 账本链 | accepted → question_asked → human_approved | 同（PASS） |
| spawn 失败终态 | `execution_failed` | **`decision_approved`（滞留，RED）** |

## 4. 根因（file:line）

1. `modules/模块0_核适配层/u0_governance_consumer.py:1362-1375`：`_spawn_gn004()` 通用
   异常分支调用 `_submission_store().report_execution(submission_id, False, error=...)`。
2. `modules/模块3_控制面闸门/submission_store.py:38`：`execution_failed` 仅允许
   `("dispatching", "executing", "recovery_required")`；`decision_approved` 不在其中。
3. `submission_store.py:263-264`：`_append()` 对非法迁移抛 `SubmissionStoreError`。
4. `u0_governance_consumer.py:1374-1375`：`except Exception: pass` 吞掉该异常 →
   失败未结算、事务滞留 `decision_approved`。
5. 对照：`u0_governance_consumer.py:167-173`（`_settle_spawn_rejected`）对同窗口先
   `dispatch_started(submission_id, agent, "<sentinel child>")`（`decision_approved→dispatching`）
   再 `report_execution(False)`；通用失败路径未复用该哨兵。

## 5. 影响

- 事务无终态出口（`/api/governance/submission/<sid>/status` 永久 `decision_approved`）；
- 依赖终态的消费方（wait/观测器/UI/对账）看不到失败，可能挂起或误判；
- 仅重启后可被 `recover_unconfirmed()` 标 `recovery_required`（仍需人工/系统按事实结算，
  不自动收口），即失败不可及时观测。

## 6. 建议修法（由人类裁决，本叶未实施）

- **方案 A（首选，最小）**：`_spawn_gn004()` 失败分支复用 `_settle_spawn_rejected()` 的
  哨兵策略——若当前状态为 `decision_approved`，先 `dispatch_started(..., sentinel child)`
  再 `report_execution(False)`；或直接把该分支改为调用 `_settle_spawn_rejected(...)`。
- **方案 B（契约面）**：评估 `submission_store._TRANSITIONS["execution_failed"]` 是否应
  纳入 `decision_approved`（改变状态机语义，需契约/迁移影响评估）。
- 两条均属模块0/模块3 所有权；需 GN-004/状态机契约复核。

## 7. Owner

- 模块0（`u0_governance_consumer.py` 失败分支）+ 模块3（`submission_store.py` 状态机）。
- 测试侧保持 RED 断言（不得 xfail/skip/改接受 `decision_approved`）。
