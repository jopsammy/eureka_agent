# WP-06 生产接线实现报告（PRODUCTION_IMPL_REPORT）

- 日期：2026-11-16
- 角色：WP-06 生产接线实现叶（`general`）
- 性质：**实现 + 非正式 smoke**；不是 F40 正式证据，不是闭合声明
- 写面：`cui/core/runtime.py`（单点接线）、`landing/GL_A/WP06/**`（本报告 / 变更档 / smoke 产物）
- 未改：`cui/api.py`、`cui/core/sharding.py`（无必要修复）、`public/**`、`storage.py`、`tree.py/nodes.py/cbor.py`、HTM1、`.trae/**`、`current-note.md`、根 `AGENTS.md`

## 1. 实际改动（file:line）

| 项 | 位置 |
|---|---|
| `import re` | `modules/模块14_崔判官系统/cui/core/runtime.py:11` |
| `from .sharding import MANIFEST_NAME, MANIFEST_PREV_NAME, ShardReader, ShardedBaseline` | `runtime.py:53-58` |
| `_SHARD_ANCHOR_RE` / `_entry_field` | `runtime.py:245, 248` |
| `__init__`：`_sharding`, `_sharding_reader`, `_sharding_lock`, `_sharding_rows_count` | `runtime.py:406-412` |
| `close()` 调 `_close_sharding()` | `runtime.py:824` |
| `_SHARD_ANCHOR_RE` 用法 / 行构造 `_sharding_rows` | `runtime.py:2211-2244` |
| `sharding_root` property | `runtime.py:2186-2196` |
| `start_sharded_baseline(...)` | `runtime.py:2247-2319` |
| `sharded_reader` property | `runtime.py:2322-2327` |
| `sharding_status()` | `runtime.py:2328-2354` |
| `read_sharded_entries(prefix=None)` | `runtime.py:2356-2396` |
| `_close_sharding()` | `runtime.py:2398-2417` |
| `status()` 轻量 `sharding_started` | `runtime.py:2609` |

`attach()` 未改（不自动构建）；`checkpoint()` 未改；`read_entries()` / tree / freshness 语义未改。

## 2. 生产 API（行为）

| API | 行为 |
|---|---|
| `sharding_root` | `<host.workspace_root()>/.cui/shards`；异常/空回退 `os.getcwd()`；不写 public/storage/tree |
| `start_sharded_baseline(rows=None, *, background=True, resume=False, generation=None, input_watermark=None)` | `rows=None` → 当前 checkpoint `tree.entries(root, None)` 构造行；无 root → `{"status":"not_ready","reason":"no_checkpoint"}`；先 cancel/close 旧 builder（锁内）再 `ShardedBaseline(sharding_root)`；`background` → `start` 否则 `build`；read_only 且无现成 shards → `not_ready/read_only` 且不写 |
| `sharded_reader` | 惰性 `ShardReader(sharding_root)` |
| `sharding_status()` | builder `status()` + reader `coverage()`；未启动 → `not_ready/reason=not_started` + coverage |
| `read_sharded_entries(prefix=None)` | 未启动先 `start_sharded_baseline(resume=True)`；`ShardReader.read_all()`；`prefix` 过滤 `items.path`（保留 coverage/status）；**不 fallback 到 tree**；无 checkpoint → `not_ready/no_checkpoint` |
| `close()` | `_close_sharding()` 取消/关闭 builder 与 reader（锁内取引用、锁外 join） |

行构造：`anchor_id=path` 若匹配 `^[A-Za-z0-9][A-Za-z0-9._:/-]*$`，否则 `cui:`+`sha256(path)[:32]`；`path` 保留；`body_hash=_entry_hash(entry)` 或 `sha256:`+`sha256(path)`；payload 保留 `path/content_oid/size/body_hash`。

默认：`input_watermark={q_event:seq,q_write:seq}`、`generation=seq or 1`（`seq=checkpoint_ref()`，异常回退 1）。

## 3. Smoke（memory runtime + 合成行；非正式）

脚本：`landing/GL_A/WP06/production/smoke_sharding.py`
产物：`landing/GL_A/WP06/production/SMOKE_RESULT.json`（全 31 项检查 `true`）

| 项 | 实测 |
|---|---|
| `import cui.api` | ok（`D:\miniconda3\python.exe`，Python 3.13.5） |
| 1e4 baseline（background=False） | 0.288s（多跑 0.279–0.339s），rows/unique=10000/10000，dup=0，10/10 complete |
| 1e5 baseline（background=False） | 2.037s（多跑 1.820–2.044s，均 ≤5s），rows/unique=100000/100000，dup=0，10/10 complete |
| `read_sharded_entries()` 1e4 / 1e5 | `status=ok`，items=10000 / 100000，coverage=`complete`，`fallback_used=false` |
| prefix 过滤 `src/dir07/` | items=100（期望 100），`status=ok` |
| resume（隔离 workspace，新 runtime `resume=True`） | 0.587s（多跑 0.486–0.703s），`status=complete`、`resume_used=true`、rows/unique=100000/100000、dup=0、10/10 complete |
| 无 checkpoint 冷启动 | `read_sharded_entries()` → `not_ready` / `reason=no_checkpoint`（不返回空当真） |
| anchor 消毒 | `dir with space/a.txt` → `cui:<32hex>`（4+32），`path` 原样保留；`ok/path.txt` 保持字面 |

> 说明：resume 必须在「同一 checkpoint seq ⇒ 同一 generation/watermark」下验证；smoke 用独立 workspace 先建 1e5 再新 runtime resume，符合真实重启语义。首次 smoke 的 resume=false 是同一 runtime 连续两次构建导致 manifest generation 被 `_plan` 抬升（不是产品缺陷），已在隔离 workspace 复验为 true。

## 4. f38 回归

命令（四文件）：

```
python -m pytest tests/test_cui_core.py tests/test_cui_root.py \
  tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider
```

结果：**103 passed, 37 subtests passed**（exit 0，10.16s），日志 `landing/GL_A/WP06/production/f38_pytest.log`。

附加自检（非本任务要求）：`tests/test_cui_sharding.py` → 16 passed（`sharding_unit_pytest.log`）。

## 5. 未跑 / 未声称

- **未跑**：1e6、dev/live、MDLT、GN-004、LAND-VERIFY。
  - **口径同步（2026-11-16）**：F40 canonical 九件套**已由探针叶补跑** `20261116T070233Z_26004`（PASS=2 / FAIL=0），本行「F40 正式九件套未跑」为**该实现叶当时的表述**；现行结果见 `PRODUCTION_RESULTS.md`。WP-06 专属 MDLT 仍未跑（全局最小 MDLT 不等价）。
- **未声称**：本报告不是 PASS 闭合；1e4/1e5 的正式证据由 **Leaf-2 / GL-A** 执行。按 G0 元纪律，本叶自建产物（runtime 接线 + smoke）**必须外置独立核对**后才可用于闭合。

## 6. 风险 / 观察项

1. **惰性冷启动首调可能 `not_ready`**：`read_sharded_entries()` 首次触发后台 `resume=True` 构建，立即 `read_all()` 可能仍处于 `building/pending`（五值 `not_ready`）。这是契约预期行为，消费方需按五值轮询，不应把首调 `not_ready` 当空。
2. **`sharding_status()` 会读全片 hash**（`coverage()`），较重。因此 `status()` 只加轻量 `sharding_started`，未把完整 sharding status 塞进 `status()`，避免拖慢 f38 正常路径。
3. **read_only 有现成 shards**：`start_sharded_baseline` 不写，返回既有 coverage；`read_sharded_entries` 继续走 `read_all()`，不伪造完成。
4. **builder 替换顺序**：先 cancel/close 旧 builder 再建新 builder；`ShardedBaseline.close()` 最多 join 5s（仅在有后台构建时）。
5. **磁盘位置**：`.cui/shards` 位于 workspace 根，属于运行期产物；不是 `public/` / storage / tree，符合写面约束。
6. **变更档落点**：任务同时要求写变更档并禁止 `.trae/**`，故变更档落在 `landing/GL_A/WP06/20261116_模块14_WP06_生产接线.md`；若治理侧要求 `.trae/documents/` 正本，请主线程按授权迁移。

## 7. 请求外置核对（G0）

请独立核对：① `runtime.py:2185-2417` 行为与冻结契约 §1/§2 一致（尤其不 fallback tree、五值透传、read_only 不写、resume 语义）；② smoke 数字可复算（脚本 + JSON）；③ f38 103/37 为最终代码实跑（非缓存）。
