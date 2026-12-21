# GL-A · WP-05 · RESULTS（实现叶证据摘要，2026-11-15）

- 性质：实现叶证据摘要；**不宣称 WP-05 闭合**（闭合归 L4 独立核验 + GN-004 + 人类 `[V]`）。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`。
- 证据根：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/evidence/**`。

## 1. 代码落点（file:line）

| 能力 | 落点 |
|---|---|
| 四值常量 / op 归一 / 源归一 | `cui/core/freshness.py:43-138` |
| `canonical_source_kind` / `normalize_op` | `cui/core/freshness.py:114-138` |
| `ReconcileBudget`（`plan_slices` / `plan_round`） | `cui/core/freshness.py:150-237` |
| `FreshnessTracker.__init__` / properties | `cui/core/freshness.py:241-305` |
| `on_attach` / `on_close` | `cui/core/freshness.py:308-379` |
| `on_overflow`（TRUE+零字节判据） | `cui/core/freshness.py:382-430` |
| `on_stop_window` / `on_rebaseline` | `cui/core/freshness.py:433-446` |
| `on_reconcile`（全片覆盖判定） | `cui/core/freshness.py:449-540` |
| `on_shards` / `expect` / `observe_event` | `cui/core/freshness.py:549-646` |
| `signal`（唯一入口分派） | `cui/core/freshness.py:658-686` |
| `_compute_state` / `_build_reasons` / `_recompute` | `cui/core/freshness.py:692-766` |
| `snapshot` | `cui/core/freshness.py:769-812` |
| runtime 接线：`_freshness` | `cui/core/runtime.py:326` |
| runtime 接线：`freshness` / `freshness_signal` | `cui/core/runtime.py:373-386` |
| runtime 接线：`attach` 推断源 | `cui/core/runtime.py:695-715` |
| runtime 接线：`close` UNKNOWN | `cui/core/runtime.py:761-763` |
| runtime 接线：`ingest` 末尾 observe | `cui/core/runtime.py:941-942` |
| runtime 接线：`status` / `_health_view` 新键 | `cui/core/runtime.py:832-833` / `2128-2129` |

> **更正（2026-11-15，独立核验发现）**：上表 `status()` / `_health_view()` 行号标签互换：`832-833` 实为 `_health_view()`，`2128-2129` 实为 `status()`。代码行为未变，已在 `verify/VERIFY_REPORT.md §1.5` 记录。新增 8 态扩展结果见 `RESULTS_EXT_8STATE.md`。

## 2. F40 结果

| case | run_id | status | wall | child RSS max | avail min | orphans |
|---|---|---|---:|---:|---:|---|
| `wp05_freshness_contract` | `20261115T140827Z_32620` | **PASS** | 3.098s / 120s | 58.6MB | 12838.3MB | `[]` |
| `f38_regression` | `20261115T140833Z_25684` | **PASS** | 18.254s / 120s | 92.2MB | 12406.2MB | `[]` |

- 探针自查：`status=GREEN`，`failed_checks=[]`，`elapsed_s=2.534`。
- 未用 `heavy_case_lock.py`：单 case 3.098s < 30s 重活门槛；F40 资源门已满足
  `RSS<1GB`、`avail≥6144MB`。

## 3. 关键数据

### 3.1 1e4 runtime 捕获（`capture_1e4`）

| 项 | 值 |
|---|---|
| `accepted` | 10000 |
| `observed` | 10000 |
| `expected` | 10000 |
| `capture_ratio` | 1.0 |
| `op_counts` | `{"add": 10000}` |
| `elapsed_s` | 1.841 |

### 3.2 四值矩阵（`four_value_matrix`）

| case | state | 期望 |
|---|---|---|
| persistent + armed + shards + reconcile | `FRESH` | FRESH |
| watcher-only | `DEGRADED` | DEGRADED（永不 FRESH） |
| overflow（TRUE+零字节） | `STALE`（`overflow_count=1`, `rebaseline_required=true`） | STALE |
| normal empty batch | `FRESH`（`overflow_count=0`） | 不溢出 |
| stop window 50 | `STALE`（`stop_missed=50`） | STALE |
| reconcile recovery（lag 5 → 0） | `FRESH` | FRESH |
| no source | `UNKNOWN` | UNKNOWN |
| persistent, not reconciled | `DEGRADED` | 不 FRESH |
| read-only | `DEGRADED` | DEGRADED |
| blind spot | `DEGRADED` | DEGRADED |

### 3.3 目录分类（`directory_classification`）

- `op_counts = {"add":4, "modify":2, "delete":2, "rename":1}`（含 CUI `symlink→add`、
  HTM1 `modify/add/delete`、dir add）。
- `issues = ["rename_missing_from", "unknown_op"]`（rename 缺 `from` 与非法 op 都不猜测）。
- `dir_events = 1`；`observed = 11`。

### 3.4 对账预算（`reconcile_budget`）

- 100000 files / 200MiB → **5 片**；`covers_files=true`、`covers_bytes=true`、
  `within_slice_budget=true`；`max_slice_files=20000`、`max_slice_bytes=41943040`；
  每片 `slice_seconds=20`（∈[15,20]）。
- 20001 files → 2 片且精确覆盖。

### 3.5 runtime 接线（`runtime_wiring`）

- attach（scripted replay 源）→ armed、`source_kind=persistent`、**非 FRESH**（DEGRADED）。
- `freshness_signal("shards") + ("reconcile")` → `FRESH`；`status()["freshness_state"]=FRESH`。
- `freshness_signal("overflow", {read_ok:true,count:0})` → `STALE`；
  `freshness_signal("rebaseline") + ("reconcile")` → `FRESH`。
- `ingest` 一个事件 → `observed` +1。
- `close` → `UNKNOWN`、`armed=false`。

### 3.6 1e5 tracker 直测（`capture_1e5_tracker`）

- `observed=100000`、`capture_ratio=1.0`、`op_counts={"add":100000}`、`elapsed_s=0.470`。

## 4. 红先证 / 器械自检

- 红先证（全部 `true`）：`red_capture_9999`、`red_empty_as_overflow`、
  `red_unreconciled_fresh`、`red_watcher_fresh`、`red_rename_without_from`、
  `red_over_budget`、`red_close_fresh`、`red_capture_1e5_minus_1`。
- 器械自检：`instrument_observed_gt_0`（1e4/1e5）、`instrument_transitions`
  （状态机确实迁移）、`instrument_op_total`（分类确实执行）。

## 5. 回归

- `python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py
  tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`
  → **`103 passed, 37 subtests passed in 16.86s`**（exit 0）。
- 测试文件**未修改**。

## 5A. L4 独立核验（2026-11-15）

- L4 task_id：`ses_e2069485cffeuWA06GAHM3Lisf`；报告：`verify/VERIFY_REPORT.md`；探针：`verify/probe_independent_wp05.py`；证据：`verify/runs/20261115T142648Z_WP05/**`。
- 独立结果：1e4 runtime `accepted/observed/expected=10000/10000/10000`、`ratio=1.0`；1e5 tracker `100000/1.0`；13 行四值矩阵全对；overflow→STALE、仅 reconcile 仍 STALE；stop50→STALE；未 reconcile/read-only/blind/shards 未全→DEGRADED；无源→UNKNOWN；目录/预算全对。
- 对抗/红先证：空批不 overflow、watcher 强 FRESH 必红、未 reconcile 强 FRESH 必红、capture 9999/10000 必红、rename 缺 from 必 issue、预算超额必拒；器械自检通过；95 断言全真。
- 回归：f38 `103 passed, 37 subtests`；`test_cui_redteam.py::RedTeamTests::test_oss_host_names`（A-OSS-05）**PASS**（`freshness.py` 已移除 host 名 `opencode`/`eurekaagent`）；锁已释放、orphans=[]。
- 实现叶 L1 task_id：`ses_e2080d840ffeV3qVl8oqA3muYM`；可交主线程进入 GN-004/人类 `[V]`；**本文件不宣称 WP-05 闭合**。

## 6. 执行期外部事件（跨支线瞬态，不计入本叶判据）

- 22:04:41–22:06:16（本地）`cui/root/nodes.py` 被并行支线临时改坏：
  `_V_BYTES = _int_bytes(ROOT_VERSION)`（str 传 int），`import cui.api` 失败。
- 本叶**未改该文件**（非本叶写面），于 22:06:16 其恢复（`IMPORT OK`）后复跑，
  上述 F40 结果为恢复后证据。
- 两次失败 run_id：`20261115T140425Z_21992`（wp05）、`20261115T140426Z_17176`（f38）。
