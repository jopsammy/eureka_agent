# GL-A · WP-05 · L4 独立核验报告（四值 · 不采信实现叶自述）

- 角色：**GL-A/WP-05 · L4 独立核验叶**（只读产品代码 + 独立复跑；不采信实现叶自述）。
- 日期：2026-11-15（UTC 14:26–14:29）。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。
- 证据根：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/verify/runs/20261115T142648Z_WP05/**`。
- 写面：本叶**只写** `landing/GL_A/WP05/verify/**`；未改任何产品代码 / 测试 / `public/**`。
- **不宣称 WP-05 闭合**：闭合归 main-thread G2 + GN-004 + 人类 `[V]`。

> **强制召回块 · 逐字保留并向下传递**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

---

## 0. 四值结论（本叶所用两套「四值」）

### 0.1 变更源 freshness 四值（C-AD-4 / C-AD-11 内核判据）

| 值 | 独立核验结论 | 关键证据 |
|---|---|---|
| `FRESH` | **仅** persistent+armed+shards complete+reconcile covered+lag0+overflow0+无 stop/blind 时成立 | 矩阵 `persistent...→FRESH`；`overflow_reconcile_only_still_stale=true` |
| `STALE` | overflow / lag>0 / stop_window / rebaseline_required 时成立 | `overflow_stale` / `stop_stale` / `lag_stale` / `rebaseline_stale` |
| `DEGRADED` | watcher-only / read-only / blind / shards incomplete / unreconciled / 非 persistent | `watcher_degraded` / `read_only_degraded` / `blind_degraded` / `shards_incomplete_not_fresh` / `unreconciled_not_fresh` |
| `UNKNOWN` | 无源 / 未 armed / closed | `no_source_unknown` / `close_unknown` |

> **无静默 FRESH**：watcher-only 强制 FRESH 必红；未 reconcile 强 FRESH 必红；overflow 后仅 reconcile（不 rebaseline）仍 STALE（`overflow_count=1` 不被清零）。

### 0.2 本叶执行四值（MDLT 四值）

| 用例 | run_id | 值 | 墙 | 说明 |
|---|---|---|---:|---|
| `indep_wp05`（自写独立探针） | `20261115T142837Z_5344` | **PASS** | 2.075s / 120s | 7 案 95 断言全真，`status=GREEN` |
| `f38_regression`（四文件） | `20261115T142707Z_30032` | **PASS** | 11.882s / 120s | `103 passed, 37 subtests passed` |
| `redteam_oss_a_oss_05` | `20261115T142730Z_26012` | **PASS** | 1.564s / 120s | `A-OSS-05` verdict=PASS，`hits=[]` |

- 无 `FAIL` / `BLOCKED` / `UNDECIDABLE`；三案 `orphans=[]`，`child RSS ≤ 92MB < 1GB`，`avail ≥ 11117MB ≥ 6144MB`。
- f38 与 redteam 在 `heavy_case_lock.py run --owner GL-A-WP05-L4 --timeout 300` 下执行（lock 已释放）。

---

## 1. 代码事实核验（只读，file:line）

产品路径：`modules/模块14_崔判官系统/cui/core/freshness.py`、`cui/core/runtime.py`、`cui/adapters/test/event_source.py`。

### 1.1 四值计算（`freshness.py:689-711`）

- 默认 `_state = UNKNOWN`（`:243`），初值 reasons `["no_source","unarmed"]`（`:245`）。
- `_compute_state` 优先级：`UNKNOWN`（closed/未 armed/源 none）→ `STALE`（rebaseline/overflow/lag/stop）→ `DEGRADED`（watcher-only/read-only/blind）→ `FRESH`（persistent+shards+reconcile_covered+lag0+overflow0+stop0+无 blind）→ 否则 `DEGRADED`。
- watcher-only：`FRESH` 分支**硬要求 `_persistent=True`**，且 `_is_watcher_only()` 先行判 `DEGRADED` ⇒ 结构上永不 FRESH（`:686-687, :699-711`）。
- `on_reconcile`（`:446-468`）：仅当全片 covered 才置 `_reconcile_covered=True`；`covered && lag==0` 清 `rebaseline_required/stop_missed`；**不清 `overflow_count`**（故 overflow 后仅 reconcile 仍 STALE，须 `on_rebaseline` 清 overflow）。
- `on_rebaseline`（`:437-444`）：重置 `overflow_count/stop_missed` 且置 `rebaseline_required=True` ⇒ STALE。

### 1.2 overflow 判据（`freshness.py:379-428`）

- `evidence=None` → 计 overflow（调用方已判定）。
- mapping：`overflow/is_overflow is True` → overflow；`is False` → 不计。
- `read_ok/read_returned/returned is True` 且 `bytes/bytes_read/count/lp_bytes == 0` → overflow。
- 其余（普通空批 / 非 TRUE 读 / 非零字节）→ **不溢出**，记 `overflow_ignored` issue。

### 1.3 目录事件归一（`freshness.py:53-136, :582-652`）

- CUI/HTM1 词表：`add/create/symlink→add`、`change/modify/write/update→modify`、`unlink/delete/remove→delete`、`rename/rename_old/rename_new/move→rename`（必须带 `from/src/old_path/old/from_path`）。
- 未知/缺失 op → `unknown_op` / `missing_op` issue，不计入 `op_counts`；rename 缺 from → `rename_missing_from` issue。
- `dir_events`：`is_dir/is_directory`、`object_type/type ∈ {dir,directory}`、路径以 `/` 结尾。

### 1.4 对账预算（`freshness.py:146-235`）

- `ReconcileBudget(max_files=20000, max_bytes=64MiB, slice_seconds∈[15,20], round_seconds=300)`；非法参数（`max_files<=0` 等）抛 `CuiError`。
- `plan_slices`：片数 `max(1, ceil(files/20k), ceil(bytes/64MiB))`，均匀分配 + 余数；每片 `slice_seconds=20`。
- `plan_round` 另报 `covers_files/covers_bytes/within_slice_budget/round_within_budget`；超额整轮（片数×20s>300s）`round_within_budget=False`（**不静默接受**，须调用方拆片）。

### 1.5 runtime 单点接线（`runtime.py`）

| 接线点 | 行 | 核验 |
|---|---:|---|
| `from .freshness import FreshnessTracker` | 41 | ✓ 唯一 import |
| `self._freshness = FreshnessTracker()` | 326 | ✓ 构造于 `__init__`，不入持久化/树/checkpoint 路径 |
| `freshness` property / `freshness_signal` | 373-386 | ✓ 唯一外部入口（signal 分派） |
| `attach` 从 `event_source.status()` 推断源 | 695-715 | ✓ open 失败置 `armed=False` |
| `close` → `on_close` | 761-763 | ✓ UNKNOWN/unarmed |
| `ingest` 接受路径末尾 `observe_event(ev)` | 941-942 | ✓ dedup 路径提前返回、不重复计数 |
| `_health_view` 新键 | 821/832-833 | ✓ `freshness_state` / `freshness` |
| `status()` 新键 | 2094/2128-2129 | ✓ `freshness_state` / `freshness` |

> **文档口径更正**：实现叶 `RESULTS.md §1` 把 `status()` 与 `_health_view()` 的行号标签写反了（832-833 实为 `_health_view`，2128-2129 实为 `status()`）。属文档互换，非产品缺陷。

### 1.6 core 无 host 名 + core 不 import 适配器

- `freshness.py` 仅依赖标准库 + `..errors`；无 `from ..adapters` / `import ...adapters`（`:19-20` 文档声明，本叶扫描确认）。
- 本叶只读扫描 `cui/core/*.py`(12) + `cui/ports.py`：`eureka|cherry|opencode|崔判官`（不区分大小写）**命中 0**。红队 `A-OSS-05` 独立复跑同样 `hits=[]`、`files_scanned=12`。

### 1.7 未改持久化/树/checkpoint（取证边界说明）

- `freshness` 符号在 `cui/` 下**仅出现**于 `cui/core/freshness.py` 与 `cui/core/runtime.py`；`checkpoint.py/journal.py/storage/tree` 等**零 freshness 引用**。
- `runtime.py` 全部 freshness 引用均落于上表 8 处**纯增量**接线点；`ingest` 的 `observe_event` 在 journal 成功 append 之后、返回之前调用，不改持久化逻辑；`attach` 的源推断在 `event_source.open()` 之后，不改 open 行为；`close` 的 `on_close` 在清理之后。
- **限制（诚实边界）**：模块 14 未被 git 跟踪（`git ls-files` 计数 0），无参照 baseline，**无法做机械 diff**。故「未改持久化/树/checkpoint」以「符号隔离 + 逐点只读 + 零跨模块引用」取证，而非 git diff。此限制不影响四值/overflow/目录/预算/wiring 的行为结论。

---

## 2. 独立复跑（本叶自写探针）

探针：`verify/probe_independent_wp05.py`（**不复用**实现叶探针；自带时限/停滞/RSS 墙 + 器械自检 + 红先证）。仅 1e4 / 1e5，**未跑 1e6**。

### 2.1 1e4 runtime ingest（`indep_capture_1e4_runtime`）

| 项 | 值 |
|---|---|
| `accepted` | 10000 |
| `observed` | 10000 |
| `expected` | 10000 |
| `capture_ratio` | 1.0 |
| `op_counts` | `{"add":10000}` |
| `elapsed_s` | 1.096 |
| `state` | `UNKNOWN`（该 case 无 event_source；捕获统计与源 armed 态解耦，非缺陷） |
| 红先证 | `red_1e4_minus_1_fails=true` |

### 2.2 1e5 tracker 直测（`indep_capture_1e5_tracker`）

| 项 | 值 |
|---|---|
| `observed` | 100000 |
| `capture_ratio` | 1.0 |
| `op_counts.add` | 100000 |
| `elapsed_s` | 0.298 |
| 红先证 | `red_1e5_minus_1_fails=true` |

### 2.3 四值矩阵（`indep_four_value_matrix`，13 行）

| case | state | 期望 |
|---|---|---|
| persistent+armed+shards+reconcile | `FRESH` | FRESH |
| watcher-only | `DEGRADED` | 永不 FRESH |
| overflow（TRUE+零字节） | `STALE`（overflow_count=1, rebaseline_required=true） | STALE |
| overflow → 仅 reconcile（不 rebaseline） | `STALE`（overflow_count 仍 1） | **不静默 FRESH** |
| 普通空批 | `FRESH`（overflow_count=0） | 不溢出 |
| stop window 50 | `STALE`（stop_missed=50） | STALE |
| lag 7 → 0（persistent） | `STALE→FRESH` | recovery→FRESH |
| lag 4 → 0（watcher-only） | `DEGRADED` | recovery→DEGRADED |
| rebaseline → reconcile | `STALE→FRESH` | 恢复 |
| no source | `UNKNOWN` | UNKNOWN |
| persistent 未 reconcile | `DEGRADED` | 不 FRESH |
| read-only | `DEGRADED` | DEGRADED |
| blind spot / shards incomplete | `DEGRADED` | 不 FRESH |

### 2.4 目录分类（`indep_directory_classify`）

- `op_counts = {"add":4, "modify":2, "delete":2, "rename":1}`（CUI `add/change/unlink/symlink` + HTM1 `modify/add/delete` + dir add）。
- `issue_kinds = ["rename_missing_from","unknown_op"]`（缺 from 与非法 op 均不猜测、不计入）。
- `dir_events=1`、`observed=11`；`normalize_op/canonical_source_kind` 抽样全对。

### 2.5 对账预算（`indep_reconcile_budget`）

- 默认 20000 / 64MiB / 15–20s / 300s 全对。
- 100000 files / 200MiB → **5 片**；`covers_files/bytes=true`、`within_slice_budget=true`、`max_slice_files=20000`、`max_slice_bytes=41943040`（40MiB）、`slice_seconds=20`、`round_within_300=true`。
- 20001 files → 2 片精确覆盖；空输入 → `[]`。
- 超额整轮（320000 files → 16 片 → 320s>300s）`round_within_budget=false`（拒绝式告警）；非法预算 `ReconcileBudget(max_files=0)` 抛 `CuiError`。

### 2.6 runtime 接线（`indep_runtime_wiring`）

- `status()`/`healthz()` 含 `freshness`/`freshness_state`；attach(scripted replay) → armed、`source_kind=persistent`、非 FRESH。
- `ingest` 使 `observed` +1；`shards+reconcile` → `FRESH`（`status` 反映一致）；`stop 50`→STALE；`overflow(TRUE+zero)`→STALE；`rebaseline+reconcile`→FRESH；`close`→UNKNOWN/unarmed。

---

## 3. 对抗 / 红先证（本叶独立探针内，均 `true`）

| 对抗点 | 断言 | 结果 |
|---|---|---|
| 普通空批不得 overflow | `overflow_count==1` 故意断言 → 必 `AssertionError` | PASS（`red_empty_as_overflow`） |
| watcher-only 强制 FRESH 必红 | 断言 `state==FRESH` → 必红 | PASS（`red_force_watcher_fresh`） |
| 未 reconcile 强 FRESH 必红 | 断言 `state==FRESH` → 必红 | PASS（`red_force_unreconciled_fresh`） |
| capture 9999/10000 必红 | 断言 `observed==9999` → 必红 | PASS（`red_1e4_minus_1_fails`） |
| 1e5 差 1 必红 | 断言 `observed==99999` → 必红 | PASS |
| rename 缺 from 必 issue | 分离断言计数==2 → 必红 + issue 存在 | PASS（`red_rename_count_2` + `rename_missing_from_issue`） |
| 预算超额必拒绝 | 非法预算抛错 + 超额整轮 flagged + 片超预算必红 | PASS（`invalid_budget_rejected`/`over_round_flagged`/`red_over_budget_slice`） |
| closed 强 FRESH 必红 | 断言 `state==FRESH` → 必红 | PASS（`red_close_fresh`） |

器械自检：`instrument_observed_gt_0`、`instrument_transitions_gt_0`、`instrument_op_total_9`、`instrument_scanned_gt_0`、`red_seeded_host_name_detected` 全真（观测动作确实发生，判据非恒真）。

---

## 4. f38 回归 + 红队

- **f38 四文件**（`test_cui_core.py` / `test_cui_root.py` / `test_cui_adapters.py` / `test_cui_anti_disaster.py`，`-q --no-header -p no:cacheprovider`）：
  `103 passed, 37 subtests passed in 10.71s`（wall 11.882s，exit 0，`run_id=20261115T142707Z_30032`）。与实现叶自述 `103/37` **一致**。
- **红队 A-OSS-05**（`RedTeamTests::test_oss_host_names` → group `oss`）：`1 passed, 1 subtests passed`；`redteam.json` 中 `A-OSS-05-core-no-host-names` `verdict=PASS`、`observed.hits=[]`、`files_scanned=12`、`red_first.status=verified`（`run_id=20261115T142730Z_26012`）。
- 说明：红队测试 `tearDownModule` 会按自身既有设计写 `modules/.../evidence/cui/verify/*.json`（测试自带行为，非本叶越界写）；本叶**作者写入**仍仅 `verify/**`。

---

## 5. 与实现叶对照

| 维度 | 实现叶 `RESULTS.md` | 本叶独立复跑 | 对照 |
|---|---|---|---|
| 1e4 capture | accepted/observed/expected=10000, ratio=1.0, add=10000 | 同 | ✅ 一致 |
| 1e5 tracker | observed=100000, ratio=1.0 | 同 | ✅ 一致 |
| 四值矩阵 | FRESH/DEGRADED/STALE/UNKNOWN 见 §3.2 | 同（另补「overflow 后仅 reconcile 仍 STALE」） | ✅ 一致 + 补强 |
| 目录分类 | add4/modify2/delete2/rename1, issues 2 | 同 | ✅ 一致 |
| 预算 | 5 片, covers, ≤budget | 同（另补超额整轮 flagged + 非法预算抛错） | ✅ 一致 + 补强 |
| wiring | attach/signal/status/close | 同 | ✅ 一致 |
| f38 | 103 passed + 37 subtests | 103 + 37 | ✅ 一致 |
| 红队 | （实现叶未单独附 A-OSS-05） | A-OSS-05 PASS, hits=[] | ✅ 补证 |

> 实现叶未发现被本叶证伪的结论。唯一文档瑕疵：`RESULTS.md §1` 的 `status()`/`_health_view()` 行号标签互换（不影响行为）。

---

## 6. 残差（不在本叶范围，未核验/未闭合）

- R-1 **8 态机 / 40 迁移**（`INITIALIZING/REBUILDING/QUARANTINED/DRAINING`）→ 归 WP-08/LIFE-02；本叶未涉及。
- R-2 **`rdcw_watcher.py` 产品化**（OVERLAPPED/IOCP）→ 本叶只核验 core 侧 overflow 判据与唯一入口，未核验 watcher 产品化。
- R-3 **真实运行期 `source/persistent/shards` 声明** → 调用方经 `freshness_signal("source"/"shards")` 显式注入；attach 仅从 `event_source.status()` 推断。属调用方责任，本叶仅验推断链。
- R-4 **1e6 / dev / live** → 按指令只跑 1e4/1e5；未跑 1e6。
- R-5 **机械 diff 缺失** → 模块未被 git 跟踪，`runtime.py` 无法与 baseline 对比（见 §1.7 取证边界）。

---

## 7. 结论（交 main-thread 判定）

- **代码事实成立**：四值（默认 UNKNOWN；FRESH 严格前置；watcher-only 永不 FRESH；overflow/lag/stop/rebaseline→STALE；blind/read-only→DEGRADED）、`count==0` 仅 TRUE+零字节判 overflow（普通空批不溢出）、目录归一/rename-from/非法 op issue、预算 20k/64MiB/15–20s/300s、runtime 单点接线、core 无 host 名且不 import 适配器 —— 本叶独立复跑与只读核验均成立。
- **独立证据成立**：1e4 `10000/10000/1.0`、1e5 `100000/1.0`；四值矩阵 13 行无静默 FRESH；目录 `4/2/2/1` + 2 issue；预算 5 片覆盖且超额可拒；wiring 全绿；f38 `103+37`；红队 A-OSS-05 PASS。
- **可交 main-thread**：就本叶核验范围，WP-05 可提交 main-thread 进入 **G2 / GN-004 / 人类 `[V]`** 流程。**本叶不宣称 WP-05 闭合。**
- 残差见 §6（8 态/40 迁移、rdcw 产品化、调用方显式声明、1e6/dev/live、机械 diff 缺失）不在本叶闭合判据内。

---

## 8. 自证

- **写路径**：本叶作者写入仅 `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/verify/**`（`probe_independent_wp05.py`、`VERIFY_REPORT.md`、`runs/20261115T142648Z_WP05/**`）。未改产品代码、测试文件、`public/**`、`.trae/**`、`current-note.md`。
- **唯一入口**：三案均经 F40 `test_entry_adapter.py`；f38/redteam 在 `heavy_case_lock.py run --owner GL-A-WP05-L4` 下执行，lock 已释放（`status.held=false`）。
- **时间墙**：case ≤120s / whole ≤120s / stall 30s；实测 2.075s / 11.882s / 1.564s；RSS ≤92MB<1GB；avail ≥11117MB≥6144MB；`orphans=[]`。
- **嵌套**：本叶**未嵌套**（未拉起任何下级 subagent；无下级 `task_id`）。
