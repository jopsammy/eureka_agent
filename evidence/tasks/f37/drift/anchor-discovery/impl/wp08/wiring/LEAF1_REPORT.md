# Leaf-1 报告 · C-AD-14 产品接线（reconcile 预算循环 + 抢占点 + storage 可中断点）

- 日期：2026-11-16
- 角色：GL-C / C-AD-14 产品接线叶（Leaf-1）
- 范围：仅 `runtime.py` C-AD-14 区段 + `storage.py` 新增 `iter_oids_interruptible`；**不做 GC/pack/fs（Leaf-2）、不做独立核验、不判 PASS/FAIL、不宣称闭合**。
- 依据：`GL_C_WP08_WIRING_ADDENDUM.md` §2（API 冻结）/§4（不变量）＋ `.trae/documents/20261115_模块14_CAD14产品接线.md` + `C_AD_14_METRIC_ALIGNMENT.md`。
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf 角色参考已读）。

## 1. 改动（file:line + API）

### 1.1 `modules/模块14_崔判官系统/cui/core/runtime.py`

| 位置 | 改动 |
|---|---|
| `:129-147` | 新增模块级 `_cancel_requested(cancel)`：兼容 `None` / callable / `threading.Event.is_set()` |
| `:2114-2266` | 新增 `WorkspaceRuntime.reconcile_walk(...)`（C-AD-14 区段，清晰注释） |
| 未改 | `status()`（现 `:2268`）、`write_session()`（`:490`）、`_write_mutex`（`:369`）、freshness/healthz/lock 语义均未改；插入点位于 `read_entries()` 之后、`status()` 之前 |

冻结 API 实现为：

```python
def reconcile_walk(
    self, *, cancel=None,
    slice_files=20_000, slice_bytes=64*1024*1024, slice_wall_s=20.0,
    preempt_files=64, preempt_bytes=4*1024*1024, preempt_wall_s=1.0,
) -> dict
```

- 数据源优先级：`self._storage.iter_oids_interruptible(cancel=...)` → `self._storage.all_oids()`（用 `cas.stat(...).size_stored` 计量）→ `self._tree.entries(root, None)`（entry `size` 计量）；返回值 `source` 标注实际来源。
- 切片：files / bytes / wall 任一先到即结束该 slice，落一条 `slice_walls_ms` / `slice_files` / `slice_bytes`。
- 抢占：每 `preempt_files` / `preempt_bytes` / `preempt_wall_s`（先到）检查 `cancel`；置位即 `preempted=True`、`stop_reason="preempted"`；迭代完为 `"completed"`。
- 返回字段：`{slices, files, bytes, wall_ms, preempted, stop_reason, slice_walls_ms[], slice_files[], slice_bytes[], preempt_checks, source}`。
- **不写任何状态、不开写事务**；仅只读遍历。

### 1.2 `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

| 位置 | 改动 |
|---|---|
| `:124-141` | 新增 `_cancel_requested(cancel)`（同三种形态兼容） |
| `:1125-1147` | 新增 `SqliteStorage.iter_oids_interruptible(*, cancel=None, chunk=256)` |
| 未改 | `all_oids()`（`:1080`）、`iter_oids()`（`:1120`）、写路径、WAL、锁（`_writer_lock` `:255`/`:296`/`:332`，`_begin` `:438`，`BEGIN IMMEDIATE` `:445`） |

- SQL：`SELECT oid, length(stored) FROM cas ORDER BY oid`；`fetchmany(chunk)` 逐块 yield `(oid, stored_size)`；每个 chunk 边界（含首块前）调用 `cancel`，真值即停。
- 只读；沿用既有 `_flush_node_buffer()`（与 `all_oids` 同路径）使 buffered CAS 行可见。

## 2. 冒烟（`impl/wp08/wiring/LEAF1_SMOKE.py`，结果 `LEAF1_SMOKE_RESULT.json`）

代码级墙：单案 ≤120s / stall 30s / RSS<1GB / avail≥6144MB；subprocess 全部 `CREATE_NO_WINDOW`；tempdir 在 `finally` 清理。

| # | 用例 | 结果 |
|---|---|---|
| 1 | `reconcile_walk(cancel=None)` on sqlite runtime（500 blobs） | `stop_reason=completed`、`preempted=false`、`slices=1`、`files=500`、`bytes=14000`、`wall_ms=1.018`、`slice_files=[500]`（≤20000）、`slice_walls_ms=[1.005]`（≤20s）、`source=storage.iter_oids_interruptible` |
| 2a | callable 计数抢占（第 3 次调用触发） | `preempted=true`、`stop_reason=preempted`、`preempt_checks=2`、`files=64`（<500，确实提前停）、`bytes=1792` |
| 2b | `threading.Event` 预置位 | `preempted=true`、`stop_reason=preempted`、`preempt_checks=1`、`files=0`（<500） |
| 3 | storage `iter_oids_interruptible` | 6 行 `(oid,size)` 与 `stat_blob().size_stored` 一致；`cancel` 后 2 行（<6，首 chunk 后停）；`all_oids()` 前后完全相同 |

单项耗时：0.147s / 0.032s / 0.033s / 0.023s；总回归 15.197s（<30s，未触发 `heavy_case_lock`）。

## 3. 回归

| 项 | 结果 |
|---|---|
| `python tests/test_cui_storage_native.py`（cwd=模块根） | rc=0，`Ran 32 tests in 0.358s` / `OK` |
| f38 定向（`pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`） | rc=0，`103 passed, 37 subtests passed in 13.38s` |
| 1e4 / 1e6 / dev / live / pip / 核 / 桥 | 未运行（按令牌约束）；1e6 明确未跑 |

## 4. WP-05 / WP-07 未改证据

- **WP-05（freshness）**：`cui/core/freshness.py` 当前 SHA-256 = `8d4419117dad1fb8d3f95883fbf98e5e9887585f7e1f490a8c3f372c7e39d61e`，与 WP-05 证据 `impl/wp05/artifacts/code_fingerprint.json` 记录的 before/after 哈希逐字相同；未触碰 `freshness.py`。
- **WP-07（单写者锁）**：`cui/core/lock.py` SHA-256 = `7f72012ffb669661ec4b7a06c4f299884d373ef870a37dea7705cc0ccffdcc09`（未改）；`runtime.py` 的 `_write_mutex`（`:369`）与 `write_session`（`:490`）原样保留；`storage.py` 的 `_writer_lock`（`:255/:296/:332`）、`_begin`（`:438`）、`BEGIN IMMEDIATE`（`:445`）原样保留；f38 套件（含 `test_cui_core.py` 锁/运行时与 `test_cui_anti_disaster.py`）103 项通过。
- 说明：模块14 源码在本仓 git 中为未跟踪（`git status` 显示 `??`），无可用 git diff 基线；以上以插入边界 + 哈希 + 回归为准。

## 5. 实际写过路径

- `D:\eureka_agent\modules\模块14_崔判官系统\cui\core\runtime.py`
- `D:\eureka_agent\modules\模块14_崔判官系统\cui\adapters\sqlite\storage.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\wiring\LEAF1_SMOKE.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\wiring\LEAF1_SMOKE_RESULT.json`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\wiring\LEAF1_REPORT.md`

未写：`tree.py`/`nodes.py`/`fs/**`、`compat.py`、`u0_anchor_index.py`、`cui/cbor.py`、`cui/api.py`、`public/**`、`tests/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。

## 6. 残留 / 边界（不判 PASS/FAIL）

1. **撤销令牌调用次数**：storage 迭代器在 chunk 边界也会调用 `cancel`，因此计数型 callable 会看到 runtime 抢占点之外的额外调用（Event 幂等，无影响）；冒烟以第 3 次触发避开该交互。
2. **无真实 F40 证据**：本文件是叶级冒烟（非 F40 适配器正式证据）；preempt p95 / ratio / RSS 四指标与独立核验归 Leaf-3 / Leaf-4。
3. **抢占粒度**：按设计为 ≤64 files / ≤4MiB / ≤1s（先到）；单片 wall 在逐条检查间可能略超软墙（默认 20s 硬墙），未做 µs 级截断。
4. **回退源**：当 storage 无 `iter_oids_interruptible` 时回退 `all_oids`（逐 oid `cas.stat` 取 size）或 `tree.entries`，`source` 字段会标注；未在本轮冒烟中单独压测这两条回退路径。
5. 未运行 1e6 / dev / live；未重启核/桥；未 pip；未弹窗；未持 `heavy_case_lock`（总时长 15.2s < 30s）。
