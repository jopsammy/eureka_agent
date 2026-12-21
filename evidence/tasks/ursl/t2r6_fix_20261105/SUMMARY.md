# URSL T2-R6 回修批证据总览（2026-11-05）

> **三值：本批实现 + 证据 = 已完成（执行态）；URSL/F38 整体 = 未闭合**（待主线程最终确认与 G2；本叶不自报 `task_id`）。
> 前置：GN-004 T2（P2b/传输/i18n/f27）= 警示放行（无 SOFT_BLOCK）；本批只处理唯一条件性 P1 + RecoveryPlan 对称 + P2 证据口径。

---

## 一、必修项

### 1. 条件性 P1：未列 legs 的 R/D(R) 不得回落 artifact

| 项 | 修复 | 证据 |
|---|---|---|
| `_plan_paths` | 删除「缺失即 artifact」隐式追加，只读 `legs.session` / `legs.artifact` | `self_check.json.checks.plan_paths_no_fallback` |
| 入口强校验 | 新增 `_plan_legs_violation`；`undo()` / `recovery()` 在副作用前校验 `legs == R ∪ D(R)` 且两腿不相交 | `cui/api.py`；下列 4 测 |
| required 缺失 | → `blocked`（`reason=control_version_unsupported`，`evidence.reason=plan_legs_invalid`，`missing=["a.txt"]`），文件不变 | `RawPlanLegBypassTests::test_required_object_missing_from_legs_is_blocked` |
| dependency 缺失 | → `blocked`（`missing=["dep_1"]`） | `...::test_dependency_missing_from_legs_is_blocked` |
| 两腿相交 | → `blocked`（`overlap=["a.txt"]`） | `...::test_overlapping_legs_are_blocked` |
| recovery 入口 | 缺失 legs → `blocked` 且不进入 recovery（`recovery_in_progress=False`） | `...::test_recovery_raw_plan_missing_legs_is_blocked_before_begin` |

未新增 `BlockedReason` 枚举值（避免 `public/schema` 契约变更）；`BLOCKED` 使用既有 `control_version_unsupported`，具体归因放 `evidence`。

### 2. RecoveryPlan 对称校验

| 项 | 修复 | 证据 |
|---|---|---|
| `RecoveryPlan.__post_init__` | 增加与 `UndoPlan` 相同的 leg_sets：两腿不相交 + 并集 == R ∪ D(R)（missing/extra 报错同构） | `dto.py` |
| 合法 / 缺失 / 相交 / 多出 | 合法通过；其余 `ValueError` | `RecoveryPlanLegInvariantTests`（4） |
| in-process `orchestrator.execute_recovery` | 编译产物必经 DTO 校验；F38 入口再校验 raw plan，双层不绕过 | 同上 + 入口 4 测 |

### 3. 证据口径更正

| 文件 | 更正 |
|---|---|
| `test_reports/ursl/p2b_20261105/SUMMARY.md §一` | redo 4→**5**；terminal 3→**4**；revert 4→**9**（compact 4 / fork 2 不变，合计 5/4/2/4/9） |
| `.trae/specs/ursl-undo-semantics/checklist.md §十九` | 同上：redo 5 / compact 4 / fork 2 / terminal 4 / revert 9 |
| `test_reports/ursl/p2b_20261105/leaf_v2_transport/commands.txt` | targeted **13→15 collected/passed** |
| `test_reports/f28/w1/c7c8_20261104/i18n_canonical_projection_20261105.md` | 补列 `scripts/tsconfig.cli.json(7,5) TS5102` 为**预存在无关项**（`typecheck_scripts_20261105.txt`，仅此 1 条，EXIT_CODE=2） |

---

## 二、测试 / 红先证 / 器械自检

| 项 | 结果 | 文件 |
|---|---|---|
| 定向（2 个 P2b 文件） | **45 passed** | `green_targeted.txt` |
| 兄弟回归（10 文件，含 transport） | **186 passed / 12 skipped**（11:27 快照） | `green_siblings.txt` |
| 模块3 全量 | **565 passed / 16 skipped**（+4） | `m3_full_regression.txt` |
| F38 URSL 子集 | **82 passed**（+4） | `f38_ursl_regression.txt` |
| F38 全量 | run1: 2 failed / 288 passed（perf/migration 负载敏感）；**run2: 290 passed / 113 subtests** | `f38_full_regression_run1.txt` / `f38_full_regression.txt` |
| 红先证两跑 | **7/7 RED（AssertionError）+ 7/7 GREEN** | `red_first.json` |
| 器械自检 | **PASS**：collection 28/15/17、raw plan blocked 且文件不变、`_plan_paths` 无回落、RecoveryPlan 抛错、import boundary 四零、public manifest 与 P2b 基线逐文件一致 | `self_check.json` |

红先证判据（RED 编码修复前行为，GREEN 编码修复后行为）：`raw_plan_missing_leg_blocked` / `raw_plan_dependency_blocked` / `raw_plan_overlap_blocked` / `raw_recovery_plan_blocked` / `plan_paths_no_implicit_artifact` / `recovery_plan_rejects_missing_leg` / `recovery_plan_rejects_overlap`。

---

## 三、并发外部影响（诚实边界，不在本批写面）

- **现象**：11:35 起，并行支线（P3.2 DR drill）新增 `modules/模块14_崔判官系统/cui/dr/drill.py`，该文件在 `cui/` 内 `from 模块3_控制面闸门.undo_semantics import ...`。
- **影响**：既有 `test_undo_semantics_transport.py::ImportBoundaryTests::test_f38_does_not_import_undo_semantics` 失败（该测试扫描整个 `cui/**/*.py`）。本批改动前（11:27–11:32 快照）该测试通过；本批未写 `cui/dr/**`。
- **留证**：`transport15_concurrent_dr_conflict.txt`（冲突原样）；`transport14_of_15.txt`（其余 14 项全绿）；`transport` 收集数仍为 15。
- **处置**：不越界修改 `cui/dr/**`，交主线程/并行支线按跨支线协同裁决（drill 是否应移出 `cui/` 扫描面或调整测试扫描范围）。

---

## 四、边界合规

- 写面：模块3 `undo_semantics/dto.py` + `test_undo_semantics_p2b.py`；模块14 `cui/api.py` + `tests/test_cui_ursl_p2b.py`；本证据目录；`p2b_20261105/{SUMMARY.md,leaf_v2_transport/commands.txt}`；f28 i18n 证据；URSL/F38 四锚 + note；`.trae/documents/20261105_模块3_URSLT2R6条件P1回修.md`。
- 未写：`public/**`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git。
- 不自报 `task_id`；不宣称整体闭合；交主线程最终确认。

## 五、残余

1. 主线程最终确认 + G2。
2. `BlockedReason` 无 `invalid_plan` 值：本批复用 `control_version_unsupported` + evidence；若升一等字段需 s0601。
3. 历史「未列 legs」的手工 plan 将被拒绝（编译产物不受影响）。
4. 并发 P3.2 `cui/dr/drill.py` 的 import boundary 冲突（见 §三）。
5. F38 全量 run1 的 2 条 perf/migration 失败为既有负载敏感，隔离复跑与二次全量均绿。
