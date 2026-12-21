# URSL T2-R4 最后 P0 回修证据（2026-11-05）

> **状态：未闭合。** 本目录登记 T2-R3 GN-004 三审仅剩 P0（`confirm_receipt` 假完成）的回修与验证证据；整体闭合待主线程再拉 GN-004 T2-R4。**本叶不自报 `task_id`。**

## 一、P0 修复（confirm 假完成）

| # | 修复 | 证据 |
|---|---|---|
| P0-1 | `confirm_receipt` 传入 `pending.cancelled` + `_has_partial_evidence(pending)`（`preempted` / `coverage∈{partial,undecidable}` / 任一 leg 非 `ok`）；`undecidable` 仍优先 | `test_undo_semantics_receipt.py::TestIdempotencyAndConfirmation::test_confirm_accept_cannot_flip_cancelled_pending_to_complete` / `..._keeps_undecidable_priority_over_cancellation` |
| P0-2 | verify 失败持久化为 `OBS / IN_SCOPE_UNRESOLVED / ref=verify_all` residual（spec §4.4 的 `verify_failed`），confirm 重算不可抹除 | `test_confirm_accept_cannot_flip_verify_failure_to_complete` |
| P0-3 | schema 投影反例：cancelled pending + confirm(accept) → `verdict=partial` 且 `undo_receipt.schema.json` 0 errors | `test_undo_semantics_contract.py::TestContractProjection::test_confirmed_cancelled_receipt_projects_without_schema_errors` |

## 二、P1 文档状态

| # | 修复 | 落点 |
|---|---|---|
| P1-1 | spec:870 改为「已完成（执行态）；未闭合（待 GN-004 T2）」 | `spec.md` §13.4 |
| P1-2 | §4.4 / §4.6 / §4.8 增加 §13 交叉引用，避免双版本 | `spec.md` §4.4 / §4.6 / §4.8 + 新增 §13.5 |

## 三、P2 一致性

| # | 修复 | 落点 |
|---|---|---|
| P2-1 | 「14 reason」→「15 reason」 | `p4_1_contracts_20261104/alignment_table.md:10`、`20261105_模块0_URSLP41契约扩展.md:45` |
| P2-2 | 「可空 bool」→「bool，默认 false」 | `alignment_table.md:31` |
| P2-3 | 新增 `blocked_outcome.valid.write_locked.json` 正样例 | `contract/fixtures/**`；validator 正样例 22→23 |
| P2-4 | 补 `f38_p0_lock.txt` 42 passed 对应命令 | `t2_repair_20261104/commands.txt`、本目录 `commands.txt` |

## 四、验证汇总

| 套件 | 结果 | 证据 |
|---|---|---|
| 模块3 全量 | **512 passed / 16 skipped** | `m3_full_regression.txt` |
| F38 全量 | **273 passed / 113 subtests** | `f38_full_regression.txt` |
| F38 P0 repair + lock | **42 passed** | `f38_p0_lock.txt` |
| contract validator | **PASS**：meta 0 errors / 正 23/23 / 反 44/44 / harness_can_red=True | `validate_result.json` / `validate_stdout.txt` |
| DTO↔schema alignment | **PASS** | `alignment_check.json` / `alignment_stdout.txt` |
| 红先证 | **PASS**（7/7，含 `confirm_cancelled_stays_partial`） | `red_first.json` / `red_first.py` |
| 器械自检 | **PASS**：cancelled pending→confirm 仍 partial；schema 0 errors；clean pending→complete（防过度 fail-closed）；verify 失败保留 `verify_all` residual；import boundary 0/0/0/0 | `self_check.json` / `self_check.py` |

## 五、残余 / 未闭合

1. GN-004 T2-R4 未执行；本批不宣称闭合。
2. 取消同 `request_intent_key` 的 noop 语义（取消收据是否参与幂等命中）未在本批改动。
3. `preempted` 目前作为 partial 证据强制降级；其与 `cancelled` 的独立语义仍待裁。
4. `UndoReceipt` 版本仍为 `eureka.undo.receipt/1`；若后续将 verify 证据升级为一等字段（而非 residual），需走 MINOR/版本推进。
5. A-GAP-2 `event_fidelity` 无 DTO 字段；V-URSL-3 跨模块传输未裁；retention 只分级不删除。

## 六、复算命令

见 `commands.txt`。
