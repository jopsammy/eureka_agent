# F38 双腿（session/artifact）接线 · 独立复核叶报告

- 日期：2026-11-05
- 角色：read-only verifier（仅写 `test_reports/ursl/p2b_20261105/leaf_v3_f38/**`）
- 复核对象：`modules/模块14_崔判官系统/cui/api.py`（`ControlServer.__init__` / `_run_session_leg` / `_execute_plan` / `create_control`）、`cui/session_leg.py`、`tests/test_cui_ursl_p2b.py`
- 口径：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称 P2b 或 URSL 整体闭合**。

---

## 复审轮 2（2026-11-05，针对 F-1/F-2/F-3 修复）

### 一、逐项四值（本轮）

| # | 复核目标 | 四值 | 关键证据 |
|---|---|---|---|
| 1 | artifact-only 计划不回归 | **PASS** | C1：`session_calls=0`、`applied=["a.txt"]`、`status=applied`；C6f 之外无 session 调用 |
| 2 | 双腿 revert：注入执行器 + rollback；并集；单次执行 | **PASS** | C2：session `["msg_1"]`、artifact `["a.txt"]`、顶层并集、`applied`；C7 二次 `noop`、执行器仍 1 次 |
| 3 | 未注入 session 执行器：`partial` + `session_leg_unwired`，整体 `partial` | **PASS** | C3 / C6e：均 `partial`，reason 命中 `session_leg_unwired` |
| 4 | 注入 partial/failed/异常 → 整体 partial（fail-closed） | **PASS** | C4a–C4f；artifact 失败也不能被 session `ok` 掩盖 |
| 5 | fork/branch/terminal/compact 到达 session 腿，artifact 不收 ref | **PASS** | C5a–d；模块3 P2b 映射测试 17/17 |
| 6 | 攻击假绿（含 F-1/F-2/F-3 场景） | **PASS** | C6a–C6f 全 PASS；见 §二 |
| 7 | 幂等 / 不 import 模块3 / 边界四零 | **PASS** | C7 `executions_index_size=1`；grep 无输出；`check_imports` 四零 |

### 二、F-1 / F-2 / F-3 闭合状态

| ID | 上轮问题 | 状态 | 本轮实测 |
|---|---|---|---|
| **F-1** | `status=ok` + 非空 `skipped` 未降级 | **FIXED** | C6c：session `partial`、顶层 `partial`、`coverage=partial`（`api.py:896-902` 已检查 `conflict/skipped`） |
| **F-2** | 重复 applied 掩盖缺路径（按列表长度比较） | **FIXED** | C6b：请求 `msg_1,msg_2`、返回 `["msg_1","msg_1"]` → session `partial`、顶层 `partial`、`coverage=partial`；`msg_2` 未被误报（`api.py:889-895` 使用 set） |
| **F-3** | ops-only 无 paths 时无 applied 证据仍报 ok | **FIXED** | C6d：`applied=[]` → session `partial`、顶层 `partial`、`coverage=partial`；C6f：合法返回 `applied=["msg_1"]` → 仍 `ok/applied`（未过度降级） |

### 三、未误伤核对（修复反例）

- 合法 session 执行器：C2 / C5a–d `applied` 恰好覆盖 paths ∪ ops.refs 且无 skipped/conflict → session `ok`、顶层 `applied`。
- ops-only 合法路径：C6f `applied=["msg_1"]` → `ok/applied/complete`。
- artifact-only：C1 `session_calls=0`、`applied=["a.txt"]`、`status=applied`。
- 双腿成功：C2 两腿均 `ok`、顶层 `applied`。
- 仓库新增专项用例：`SessionLegDowngradeTests` 4/4 通过（`test_ok_with_skipped_is_downgraded` / `test_duplicate_applied_does_not_mask_missing_path` / `test_ops_only_applied_must_cover_all_refs` / `test_invalid_status_is_failed`）。

### 四、新 finding

本轮攻击矩阵 **20/20 PASS、0 FAIL、0 BLOCKED**，未发现新增缺陷。保留一条**观察项**（非缺陷）：`_run_session_leg` 对 `applied` 中超出 expected 的额外条目不做拒绝（仅要求 expected ⊆ applied）；C6b 因此 applied 里仍保留重复项，但状态已正确降级。按当前端口契约可接受，未判红。

### 五、本轮证据

- `attack_result.json`：20 cases / 20 PASS / 0 FAIL；关键观测：
  - C6b `{"session_status":"partial","top_status":"partial","coverage":"partial"}`
  - C6c `{"session_status":"partial","top_status":"partial","coverage":"partial"}`
  - C6d `{"session_status":"partial","top_status":"partial","coverage":"partial"}`
  - C6f `{"session_status":"ok","top_status":"applied","coverage":"complete"}`
- `red_first.json`：8/8 判据 `all_discriminating=true`。
- `self_check.json`：本轮执行计数与四零边界。
- `attack_f38_legs_stdout.txt`：脚本原始 stdout。

### 六、本轮复算命令

```powershell
$env:PYTHONDONTWRITEBYTECODE="1"; python "test_reports\ursl\p2b_20261105\leaf_v3_f38\attack_f38_legs.py"
python -m pytest modules/模块14_崔判官系统/tests/test_cui_ursl_p2b.py -q
python -m pytest modules/模块14_崔判官系统/tests/test_cui_ursl_p2b.py -q --collect-only
python -m pytest modules/模块14_崔判官系统/tests/test_cui_ursl_p0_repair.py modules/模块14_崔判官系统/tests/test_cui_ursl_lock.py -q
python -m pytest modules/模块3_控制面闸门/test_undo_semantics_p2b.py -q
python modules/模块14_崔判官系统/cui/tools/check_imports.py --json
```

结果：p2b **13 passed**（收集 13）；p0_repair+lock **42 passed**；模块3 P2b **17 passed**；import boundary **四零**。

---

## 复审轮 1（2026-11-05，历史，保留）

### 一、逐项四值

| # | 目标 | 四值 | 证据 |
|---|---|---|---|
| 1 | artifact-only 不回归 | **PASS** | C1：session executor 0 次；`applied=["a.txt"]`、`status=applied` |
| 2 | 双腿 revert / 并集 / 单次执行 | **PASS** | C2 并集 `{msg_1,a.txt}`；C7 二次 undo=`noop`、执行器仍 1 次 |
| 3 | 未注入 session 腿诚实 partial | **PASS** | C3：`partial` + `session_leg_unwired` |
| 4 | 注入 partial/failed/异常 fail-closed | **PASS** | C4a–C4f；artifact 失败也不能被 session ok 掩盖 |
| 5 | fork/branch/terminal/compact 路由 | **PASS** | C5a–d ops 实际到达 session；artifact 腿空；编译器映射测试通过 |
| 6 | 攻击假绿 | **FAIL** | C6b、C6c 未降级；C6d ops-only 空 applied 报 applied |
| 7 | 幂等 / 不 import 模块3 / 四零 | **PASS** | C7；grep 无输出；`check_imports` 四零 |

### 二、上轮缺陷（本轮已 FIXED）

- **F-1**：`cui/api.py:886-890` 仅校验 applied 数量，未看 skipped/conflict；顶层仍 `applied`、`coverage=complete`。证据：`attack_result.json` → `C6c_ok_with_nonempty_skipped_not_downgraded`（轮 1 快照）。
- **F-2**：`api.py:889` 用 `len(applied)` 对比 `len(set(paths))`，重复 applied 掩盖缺路径。证据：`attack_result.json` → `C6b_duplicate_applied_masks_missing_path`（轮 1 快照）。
- **F-3**：ops-only 无 paths 时 `status=ok`、`applied=[]` 仍报 applied，未与 `ops[].ref` 对账。证据：轮 1 C6d/C6e。

> 轮 1 原始 `attack_result.json` 已被轮 2 覆盖；轮 1 结论以本段文字与轮 2 复算对照保留。

---

## 边界声明

未修改生产代码、测试、`public/`、锚点或 `current-note`；未启动 dev；未触碰共享核/桥；未执行任何 git 命令；未自报 `task_id`。本叶不宣称 P2b / URSL 闭合，不越级宣称任何检查点通过。
