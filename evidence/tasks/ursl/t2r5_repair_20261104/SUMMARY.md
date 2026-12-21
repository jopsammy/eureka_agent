# URSL T2-R5 终修证据（2026-11-05）

> **状态：未闭合。** GN-004 T2-R4 复审轮 = 警示放行（无 SOFT_BLOCK）；本目录登记转 U5/U10 闭合前 P1-1/P1-2 终修与文档 P2 的证据。整体闭合待主线程做最终 GN-004 确认与 G2。**本叶不自报 `task_id`。**

## 一、P1-1（同类假完成）

| # | 修复 | 证据 |
|---|---|---|
| P1-1 | `apply_plan_result` 在 `status∈{partial,cancelled}` 或 `coverage∈{partial,undecidable}` 时把 receipt `coverage` 持久化为 `partial`；`status=partial + coverage=complete` 亦降级；`confirm(accept)` 保持 `partial` | `test_undo_semantics_receipt.py::test_partial_status_without_cancelled_cannot_confirm_complete` / `..._partial_status_with_complete_coverage_is_normalized_to_partial` |

## 二、P1-2（preempted / coverage 不对称，自然语义）

| # | 修复 | 证据 |
|---|---|---|
| P1-2a | `preempted` = 审计属性，从 `_has_partial_evidence` 移除；成功抢占 + 全部 applied + `accept` → `complete` | `..._successful_preemption_with_accept_is_complete` / `..._preempted_success_without_confirmation_is_complete` |
| P1-2b | `coverage=partial|undecidable` = partial 证据，apply/confirm/schema 三处同源 | `..._coverage_partial_with_accept_stays_partial` + schema 三例（含 partial status） |
| P1-2c | schema complete 分支约束 `coverage∈{complete,null}` 且不约束 `preempted`；partial 分支 `not` 纳入 `coverage=complete` | `undo_receipt.schema.json` + `validate_contracts.py` meta 断言 + 3 fixture |

## 三、文档 P2

| # | 修复 | 落点 |
|---|---|---|
| P2-1 | 合并重复 `## 十六`（第二个改为 `## 十七`），新增 `## 十八` T2-R5 | `checklist.md` |
| P2-2 | 统一 T2-R3（回修批）/ T2-R4（复审轮）措辞 | URSL/F38 四锚 + note |
| P2-3 | §13.5 交叉引用 `spec §4.4` → `spec §4.3` | `spec.md` §13.5 |
| P2-4 | §13.1 限定「被抢占的 recovery」而非「抢占的 undo」 | `spec.md` §13.1 |

## 四、验证汇总

| 套件 | 结果 | 证据 |
|---|---|---|
| 模块3 全量 | **521 passed / 16 skipped** | `m3_full_regression.txt` |
| F38 全量 | **273 passed / 113 subtests** | `f38_full_regression.txt` |
| F38 P0 repair + lock | **42 passed** | `f38_p0_lock.txt` |
| contract validator | **PASS**：meta 0 errors / 正 25/25 / 反 45/45 / harness_can_red=True | `validate_result.json` / `validate_stdout.txt` |
| DTO↔schema alignment | **PASS** | `alignment_check.json` / `alignment_stdout.txt` |
| 红先证 | **PASS**（7/7） | `red_first.json` / `red_first_stdout.txt` |
| 器械自检 | **PASS**：partial→partial、preempted→complete、coverage partial→partial、clean→complete、complete+partial coverage 被拒、import boundary 0/0/0/0 | `self_check.json` / `self_check_stdout.txt` |

## 五、残余 / 未闭合

1. 主线程最终 GN-004 确认与 G2 未执行；本批不宣称闭合。
2. 取消同 `request_intent_key` 的 noop 语义未改。
3. verify 证据是否升 `UndoReceipt` 一等字段/版本推进未裁。
4. A-GAP-2 / V-URSL-3 / retention 只分级不删除。

## 六、复算命令

见 `commands.txt`。
