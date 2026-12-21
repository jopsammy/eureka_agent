# URSL T2 阻断回修证据（2026-11-05）

> **状态：未闭合。** 本目录只登记 T2 阻断回修的修复与验证证据；闭合待主线程再拉 GN-004 T2。**本叶不自报 `task_id`。**

## 一、P0 修复

| # | 修复 | 证据 |
|---|---|---|
| P0-1 | 取消/抢占收据链：`ExecutionResult` 接受 `partial`；收据映射 `status=applied + verdict=partial`；`UndoReceipt` 增 `cancelled/preempted/coverage`，`RecoveryReceipt` 增 `cancelled/preempted`；`_compute_verdict` 看取消状态 | `test_cui_ursl_p0_repair.py::CancellationReceiptChainTests`（execute_undo/execute_recovery 真实 F38 取消） |
| P0-2 | validator：`write_locked` 入枚举；invalid reason 改为真实非法值；取消字段/restore `skipped` schema 同步 | `validate_result.json` / `validate_stdout.txt` / `red_first_validator.json` |

## 二、P1 修复

| # | 修复 | 证据 |
|---|---|---|
| P1-3 | residue 窗口 `(target.seq, head.seq]`（session 维度，不锁 root） | `P06ResidueFilterTests`（含 c3 记 residue、undo target=c1） |
| P1-4 | `RestoreReceipt.skipped` MINOR 纳入；生产输出对 schema 校验 | `RestoreReceiptContractTests` |
| P1-5 | `policy.priority` → compiler → execution envelope → F38/CLI | `PriorityEnvelopeTests` / `PriorityWiringTests` |
| P1-6 | FC27 实测前 `rto_ms/sa=null` | `self_check.json`（observed rto_ms/sa null） |
| P1-7 | retention small/medium 改 OR；补 9/1MB、5/20MB 边界 | `GitRetentionTests::test_small_tier_uses_or_semantics_*` |

## 三、P2 建议项（已修）

- `TrackARuntime.read_only` 反映 `runtime.read_only`；`put_settings` 受写锁；`cui/core/lock.py` 去静态 re-export（`check_imports` 盲区）；`pid_alive` ACCESS_DENIED 视为存活；CLI bare plan 提升 P2a keys；`_load_executions` 重放 cancelled/partial；DTO 嵌套 `additionalProperties` 闭合；Recovery 同 seq tie-break。retention 仅分级不实际删除（登记 T2-O3）。

## 四、验证汇总

| 套件 | 结果 | 证据 |
|---|---|---|
| 模块3 全量 | **508 passed / 16 skipped** | `m3_full_regression.txt` |
| F38 全量 | **273 passed / 113 subtests** | `f38_full_regression.txt` |
| contract validator | **PASS**：meta 0 errors / 正 22/22 / 反 44/44 / counterfactual=44 | `validate_result.json` / `p4_1_contracts_20261104/validate_result.json` |
| DTO↔schema alignment | **PASS**（含 top-level priority 反事实） | `alignment_check.json` / `alignment_stdout.txt` |
| 红先证 | **PASS**（7/7：取消/priority/residue/retention/RTO/restore skipped + T2-R4 confirm 假完成） | `red_first.json` / `red_first.py` |
| 器械自检 | **PASS**：真实 F38 取消观测到 `status=partial`、`cancelled=true`、`coverage=partial`、`applied=[]`、`new_ref=null`、journal 增长、RTO/SA null；import boundary 0/0/0/0 | `self_check.json` / `self_check.py` |

## 五、残余 / 未闭合

1. GN-004 T2 未执行；本批不宣称闭合。
2. A-GAP-2 `event_fidelity` 无 DTO 字段（P2a 追加后再 MINOR）。
3. retention 只分级、不实际删除（设计取舍，登记）。
4. V-URSL-3 跨模块传输未裁。
5. `TrackARuntime` legacy / core lock 懒加载未做专项回归（建议项）。

## 六、复算命令

见 `commands.txt`。
