# GL-A · WP-05 变更源四值 · 组级契约与叶契约（f37-anchor-discovery）

- 组 lead：GL-A；波次 W4（与 GL-C WP-07 并行，写面不相交：CUI freshness vs HTM1/CUI 事务）。
- 性质：**组级基线与叶契约**；不产生 PASS；闭合归 F40 证据 + L4 独立核验 + GN-004 + 人类。
- 上游：`tasks.md §2 WP-05`、`topology.md §10.3`、`checklist.md C-AD-4 / C-AD-11`、
  `gap-plan.md §1.4`、`lifecycle-plan.md D3 / §13.3`。
- 人类裁决：WP-02 持久化口径已闭合；WP-03 未闭合不阻断 WP-05 的只读/状态面（本叶不改
  WP-02 持久化区段、不改 WP-03 索引实现）。

> **强制召回块 · 逐字保留并向下传递**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

## 1. 目标与验收

| 判据 | 门槛 | 证据 |
|---|---|---|
| C-AD-4 | 回绕/降级/失联显式四值；无静默 FRESH | 四值矩阵（状态×case） |
| C-AD-11 | watcher-only 永不 FRESH；停机窗口 STALE/DEGRADED | stop50 / watcher-only case |
| 1e4 捕获 | `expected=observed=10000`、`capture_ratio=1.0` | `capture_1e4` |
| overflow | `count==0` 仅 TRUE+零字节计 overflow；普通空批不溢出 | `overflow_zero_byte` / `normal_empty_batch` |
| 目录分类 | `add/modify/delete/rename` 归一；rename 需 `from`；非法 op issue | `directory_classification` |
| 预算 | 每片 ≤20k files / 64MiB / 15–20s；覆盖全部 | `reconcile_budget` |
| 回归 | f38 四文件 `103 passed + 37 subtests`；测试不改 | F40 `f38_regression` |
| 红先证 | 每个判据有必红的反事实 + 器械自检 | 探针 `red_*` / `instrument_*` |
| 时间墙 | case ≤120s、whole ≤300s（本次取 120s）、stall 30s、RSS<1GB、avail≥6144MB | F40 `result.json/time_wall.json/resources.json` |

## 2. 写面

| 节点 | 允许写 | 禁止写 |
|---|---|---|
| GL-A（lead） | 本目录、变更档 | 产品代码 |
| WP-05 叶（general） | `cui/core/freshness.py`（新建）、`cui/core/runtime.py`（**单点接线区段**）、`landing/GL_A/WP05/**`、`.trae/documents/20261115_模块14_WP05_变更源四值.md` | 其他 CUI 产品文件、`cui/api.py`、HTM1、`public/**`、`.trae/**`（变更档除外）、测试文件、`current-note.md`、`rdcw_watcher.py` 产品化改写 |

> 叶未改 `cui/root/nodes.py` 等 WP-09 文件；执行期该文件被并行支线临时改坏（22:04:41–22:06:16），
> 叶仅等待其恢复后复跑，不越界修复。

## 3. 冻结设计

### 3.1 四值状态机（`cui/core/freshness.py`）

- 默认 `UNKNOWN`。
- `FRESH` **仅当**：`persistent source + armed + shards_complete + reconcile_covered +
  lag==0 + overflow_count==0 + stop_missed==0 + 无 blind spot`。
- 优先级：`UNKNOWN`（无源/未 armed/closed）> `STALE`（overflow/lag/stop/rebaseline）>
  `DEGRADED`（watcher-only/read-only/blind spot/shards incomplete/unreconciled/非 persistent）>
  `FRESH`。
- `watcher-only` 因 `persistent=False` **结构上永不 FRESH**。
- `on_reconcile(covered, lag, slices)`：仅当全部计划片 covered 才 `covered=True`；
  `covered && lag==0` 清除 `rebaseline_required/stop_missed`（overflow 仍需 `on_rebaseline`）。
- `on_rebaseline()` 重置 `overflow_count/stop_missed` 并置 `rebaseline_required=True`。

### 3.2 overflow 判据（GAP-S1）

- `on_overflow(evidence)`：
  - `evidence=None` → 调用方已判定 overflow；
  - mapping 且 `read_ok/read_returned/returned is True` 且 `bytes/count==0` → overflow；
  - 显式 `overflow/is_overflow is True` → overflow；
  - 普通空批（无 TRUE 语义）→ **不溢出**，记 `overflow_ignored` issue。

### 3.3 目录事件归一（GAP-D1）

| 源词表 | 归一 |
|---|---|
| CUI `add` / HTM1 `add` / `create` | `add` |
| CUI `change` / HTM1 `modify` / `write/update` | `modify` |
| CUI `unlink` / HTM1 `delete` / `remove` | `delete` |
| `rename/rename_old/rename_new/move` | `rename`（**必须带 `from`**） |
| CUI `symlink` | `add` |

- 未知/缺失 op → 显式 issue（`unknown_op` / `missing_op`），不猜测、不计入 `op_counts`。
- `dir_events`：`is_dir`/`object_type=directory`/路径以 `/` 结尾。

### 3.4 周期对账预算

- `ReconcileBudget(max_files=20000, max_bytes=64MiB, slice_seconds=15–20, round_seconds=300)`。
- `plan_slices(total_files,total_bytes)`：片数 = `max(ceil(files/20k), ceil(bytes/64MiB))`，
  均匀分配 + 余数；每片文件/字节 ≤ 预算，`slice_seconds=20`。
- `plan_round` 另报 `covers_files/covers_bytes/within_slice_budget/round_within_budget`。

### 3.5 runtime 单点接线

- `self._freshness = FreshnessTracker()`；`freshness` property。
- `freshness_signal(kind,payload)` = 唯一外部入口（`overflow/reconcile/stop/rebaseline/source/shards`）。
- `ingest` 非 dedup 接受路径末尾 `observe_event(ev)`。
- `attach` 从 `event_source.status()` 推断 `source_kind/armed/persistent`；open 失败 → unarmed。
- `status()` / `_health_view()` 增 `freshness` / `freshness_state`（旧键不变）。
- `close` → `UNKNOWN / unarmed`。

## 4. 判据与证据

- 唯一入口 F40 `test_reports/_harness/test_entry_adapter.py`；证据九件套。
- 六值状态；`BLOCKED/UNDECIDABLE` 不写成产品红/绿。
- 红先证：每判据一反事实（必 `AssertionError`）+ 器械自检。
- 证据：`landing/GL_A/WP05/evidence/**`。

## 5. 叶任务与台账

| 叶 | 任务 | 闭合判据 | 证据落点 |
|---|---|---|---|
| WP-05 叶 | freshness 四值 + runtime 单点接线 | 探针 GREEN + f38 103/37 + 红先证/器械自检 | `landing/GL_A/WP05/**` |

- 叶 `task_id` **由 GL-A 从 `task` 工具结果逐字捕获**；本叶**不自填**。
- 叶未嵌套（无下级 `task_id`）。

## 6. 残差（初始登记）

- 四值不等同于 `lifecycle-plan.md §2.2` 的完整 8 态机（`INITIALIZING/REBUILDING/
  QUARANTINED/DRAINING` 与 40 迁移）——归 WP-08/LIFE-02，本叶不越界。
- `rdcw_watcher.py` 产品化（OVERLAPPED/IOCP）不在本叶；本叶只提供 core 侧 overflow 判据与
  唯一入口。
- `persistent` 推断对 `opencode/eurekaagent/scripted` 视为持久 replay 源；真实运行期仍须
  调用方经 `freshness_signal("source", ...)` 显式声明 `armed/persistent/shards`。
- 未跑 1e6 / dev / live。

## 7. 8-state extension addendum (2026-11-15)

This contract's original ?1/?3 four-value baseline remains as history. The human ruling added 8-state / 40 legal / 16 illegal transitions (C-AD-8/9/12). The frozen extension is `GROUP_CONTRACT_EXT_8STATE.md`; product `cui/core/freshness.py` now implements `STATES` (8), `LEGAL_TRANSITIONS` (40), `ILLEGAL_TRANSITIONS` (16), `ALL_TRANSITIONS` (56), `classify()` (candidate only) and `FreshnessTracker.transition()` (single write entry). Old four-value constants/signals remain for compatibility; `STALE->FRESH` now requires `REBUILDING`. Results/evidence: `RESULTS_EXT_8STATE.md`, `SPEC_ALIGNMENT_EXT_8STATE.md`, `impl/wp05/verify/VERIFY_EXT_WP05_8STATE.md`. R-4 is superseded; real D1-D8 recovery remains WP-08. WP-05 overall still not closed (GN-004/human).

