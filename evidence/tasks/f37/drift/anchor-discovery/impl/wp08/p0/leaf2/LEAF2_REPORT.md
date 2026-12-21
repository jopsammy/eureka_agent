# Leaf-2 报告 · B-REC-01（reconcile 预算耗尽 / 游标 / 续跑 / PAUSED）

> 角色：GL-C / P0 修复叶 Leaf-2。范围：仅 `cui/core/runtime.py::reconcile_walk` 区段 + 本目录证据。
> 结论性质：**测量与实现记录，不判产品 PASS/FAIL，不宣称闭合。**
> 证据主档：`evidence_f40_run2/`（F40 适配器 PASS，`wall_actual=17.094s`）；产物：`LEAF2_SMOKE_RESULT.json`。

## 1. 改动（file:line）

文件：`D:\eureka_agent\modules\模块14_崔判官系统\cui\core\runtime.py`（唯一代码改动文件）

| 区段 | 行 | 内容 |
|---|---|---|
| 签名扩展 | `runtime.py:2420` | `reconcile_walk(..., round_wall_s: float = 300.0, cursor_path: str \| None = None, resume: bool = True)` |
| 局部 `json` 导入 | `runtime.py:2469` | `import json as _json`（保持模块级 import 面不变） |
| 游标读回 | `runtime.py:2472` | `_load_resume_key()`：仅 `schema=cui.reconcile.cursor/1` **且 `state=PAUSED`** 且 `last_key` 非空时续跑；坏文件/缺失/IDLE → `None` |
| 游标原子写 | `runtime.py:2489` | `_write_cursor()`：`tmp → write → flush → os.fsync(file) → os.replace`；目录 fsync best-effort（Windows 不支持则跳过，不影响 `cursor_fsynced`）；失败清理 tmp 并返回 `False` |
| 续跑过滤 | `runtime.py:2529-2533` | `resume=True` 命中 cursor → 生成器过滤 `key > last_key`（源按 key 有序 ⇒ 同 shard 重做 0 片，满足 ≤1） |
| round 预算检查 | `runtime.py:2601-2608` | slice 起点 + 内层每项前检查 `round_wall_s > 0 and elapsed >= round_wall_s` → `budget_exhausted=True` 停走（`0` = 关闭，与 `slice_wall_s` 语义一致） |
| last_key 跟踪 | `runtime.py:2617` | 每消费一项记录 `last_key` |
| 收口判定 | `runtime.py:2654-2672` | `complete = exhausted and not preempted and not budget_exhausted`；`coverage/paused/undecided_ranges/cursor`；`cursor_fsynced=_write_cursor(cursor)` |
| stop_reason | `runtime.py:2673-2675` | 保留既有字面 `"preempted" if preempted else "completed"`；预算耗尽覆盖为 `BUDGET_EXHAUSTED` |
| 返回扩展 | `runtime.py:2676-2696` | 新增 8 字段 + `q_effect_advanced=False`；既有 11 字段原样保留 |

默认行为：不传 `cursor_path` ⇒ **不写盘**（`cursor_fsynced=False`），默认 `round_wall_s=300.0` 对既有 C-AD-14 短走查无行为变化；`resume` 仅在传入 `cursor_path` 时生效。未改 `freshness.py` / `lock.py` / `compat.py` / storage / tree / nodes / cbor / HTM1 / public。

### 1.1 新增返回字段

`budget_exhausted`、`coverage`（`complete|partial`）、`undecided_ranges`、`paused`、`resume_from`、`cursor`、`cursor_fsynced`、`round_wall_s`、`q_effect_advanced`。

`cursor` 形态（实测）：

```json
{"schema":"cui.reconcile.cursor/1","last_key":"sha256:…","slice_index":1,
 "files":5121,"bytes":143388,"coverage":"partial",
 "undecided_ranges":[{"from":"sha256:…","reason":"BUDGET_EXHAUSTED"}],
 "state":"PAUSED","ts":1794816690.004}
```

## 2. 实测（1e4 语料，sqlite 后端）

来源：`evidence_f40_run2/leaf2-b-rec-01/stdout.log` + `LEAF2_SMOKE_RESULT.json`。

| 项 | 实测 |
|---|---|
| 预算耗尽 | `budget_exhausted=True`、`stop_reason=BUDGET_EXHAUSTED`、`coverage=partial`、`paused=True`；`files=5121 / full=10000`；`budget_s=0.009099`（= 0.5×full walk 18.2ms） |
| `undecided_ranges` | `[{"from":"sha256:82949e…14cc","reason":"BUDGET_EXHAUSTED"}]`，`from == cursor.last_key` |
| 游标 | 文件存在；`schema=cui.reconcile.cursor/1`、`state=PAUSED`、`coverage=partial`、`last_key` 非空；`cursor_fsynced=True`（`os.replace` 后文件可读回） |
| 默认不写盘 | 无 `cursor_path` 时 `cursor_fsynced=False`，`q_effect_advanced=False`，`q_effect` 前后均为 0 |
| 续跑 | `resume_from == last_key`；`partial.files=6401`、`remaining(>last_key)=3599`、`resumed.files=3599`、`6401+3599=10000`；从断点继续、**不重头**；续跑完成 → `completed/complete/paused=False/undecided=[]`，cursor 覆写为 `state=IDLE` |
| 完成态 | `completed / budget_exhausted=False / coverage=complete / paused=False / undecided_ranges=[] / files=10000`；cursor `state=IDLE`、`coverage=complete`；`resume_from=None` |
| preempt | `preempted=True`、`stop_reason=preempted`、`coverage=partial`、`paused=True`、`undecided=[{from: last_key, reason: "preempted"}]`、cursor `state=PAUSED`、`cursor_fsynced=True` |

## 3. 红先证（两跑制）

`red_first` case（实测全绿，证据在 `LEAF2_SMOKE_RESULT.json → cases.red_first`）：

| 反事实（RED，须 `AssertionError`） | 结果 | 正向（GREEN） |
|---|---|---|
| `assert "budget_exhausted" not in result` | 红（AssertionError） | `budget_exhausted is True` |
| `assert coverage == "complete"`（预算耗尽后） | 红 | `coverage == "partial"` |
| `assert cursor_fsynced is True`（无 cursor_path） | 红 | `cursor_fsynced is False` |
| `assert coverage == "complete"`（preempt 后） | 红 | `coverage == "partial"` / `paused=True` |

即：判据非恒真；「未覆盖不得确认空」由 `coverage=partial + undecided_ranges` 承载。

## 4. 回归

| 回归项 | 结果 |
|---|---|
| C-AD-14 既有行为（500 blobs 默认走查） | `completed`、`files=500`、`source=storage.iter_oids_interruptible`；既有 11 字段齐全；`coverage=complete`（`case legacy_cad14`） |
| `tests/test_cui_storage_native.py` | `Ran 32 tests … OK`（rc=0，0.603s） |
| f38 定向 `test_cui_core/root/adapters/anti_disaster` | `103 passed, 37 subtests passed in 13.52s`（rc=0，14.791s） |
| 静态冻结面 | 既有 preempt/slice 判据字面与 6 个冻结默认值仍在（`verify2/independent_wp08.py` 的 needle 检查面未被破坏） |

正式执行入口：F40 适配器（`test_reports/_harness/test_entry_adapter.py`），外层套 `heavy_case_lock.py`（owner `GL-C-P0-LEAF2`），`run2` 结果 `PASS / exit 0 / 17.094s`；`run1` 因 `whole_timeout_s=240 > 120` 被适配器审批门 `BLOCKED`（未执行），已改用 `whole=120`。

## 5. 残留 / 未闭合项

1. **P0 探针硬编码 `False`**（事实记录）：`scenarios/B/scripts/probe_b_hom_rec_ret_scn.py` 对该子项仍硬编码 `budget_exhausted_cursor_contract=False`；本批不改探针（`scenarios/**` 只读），P0 重跑仍会显示该子项红，需场景 owner 更新探针后才能反映产品面。
2. **`freshness.py` 未改**（按要求优先不改）：`ReconcileBudget.plan_round` 仅作为既有预算口径，本实现未接入它的 `round_seconds` 参数（`round_wall_s` 由调用方显式给定，默认 300.0 与 `round_seconds` 默认一致）。
3. **游标 `state=IDLE` 不续跑**：`resume=True` 只续 `PAUSED` 游标（完成后的下一次调用按全量新走查处理，避免「跳过全部」的假完成）。若调用方需要强制全量，传 `resume=False`。
4. **`tree.entries` 回退源不保证 key 有序**：该回退路径下 `key > last_key` 过滤可能少计/漏计；sqlite / memory 的 `all_oids` 均按 key 排序，生产 sqlite 路径不受影响。未在本次修复范围内改 storage。
5. **Windows 目录 fsync**：`os.open(dir)+fsync` 在 Windows 失败被捕获并跳过；文件本身已 `fsync` + `os.replace`，故 `cursor_fsynced=True` 表示「文件级原子落盘」，不含目录项持久化保证。
6. **变更档回填**：`.trae/documents/20261116_模块14_P0三红修复.md` 第 2 步勾选与第五章结果回填归变更档 owner（`.trae/**` 不在本叶写面）。

## 6. 实际写过路径

- `D:\eureka_agent\modules\模块14_崔判官系统\cui\core\runtime.py`（仅 `reconcile_walk` 区段）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf2\LEAF2_SMOKE.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf2\LEAF2_SMOKE_RESULT.json`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf2\evidence_f40_run1\**`（BLOCKED 证据）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf2\evidence_f40_run2\**`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf2\LEAF2_REPORT.md`
