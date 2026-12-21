# Leaf-1 报告 · WP-03 分片索引 + InjectionSegment formatter（产品代码）

- 角色：**叶（Leaf-1，产品代码）**；中层 = GL-B；任务 = f37-anchor-discovery / WP-03。
- 日期：2026-11-14
- 依据（唯一设计基线）：`test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/GL_B_WP03_GROUP_CONTRACT.md` §2 / §3 / §4 / §5.1。
- 性质：**叶级交付 + 轻量 smoke**；**不产生任何 PASS 闭合**，不是 F40 闭合证据，不越级宣称整体闭合。
- 召回/纪律：`G0-zero-mask-meta-discipline-ritual`（叶角色 → `references/leaf.md`）+ `popper-sword-coding`（schema 生成 fixture / 红先证 / 归因锚 / 器械自检 / 禁手写镜像 mock），本报告逐项留痕。

---

## 1. 文件清单

| 类型 | 路径 | 说明 |
|---|---|---|
| 产品代码（新建） | `modules/模块0_核适配层/u0_anchor_index.py` | 常量/错误、`IncrementalMMR`、`MemoryIndex`、`ShardedIndex`、`open_index`、真实 schema 校验 |
| 产品代码（新建） | `modules/模块0_核适配层/u0_injection_formatter.py` | `build_segment` / `is_confirmed_empty` / `segment_items` |
| Smoke（新建） | `test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_SMOKE.py` | N≈2k 轻量自测（deadline 30s + RSS/avail 断言 + finally 清理） |
| 报告（新建） | `test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_REPORT.md` | 本文件 |
| 解释器副产物（非手写） | `modules/模块0_核适配层/__pycache__/u0_anchor_index.cpython-313.pyc`、`u0_injection_formatter.cpython-313.pyc` | `py_compile` / import 生成，可随时删除 |

未新建、未修改（只读复用）：`u0_anchor_d2.py`（mtime 2026-11-14 00:34:38，早于本叶开工）、`u0_hsg_signal.py`、`public/**`、CUI、桥、cherry、`.anchors/**`、`.eureka/**`、`.trae/**`、`current-note.md`、根 `AGENTS.md`。

---

## 2. 机制摘要

### 2.1 索引（`u0_anchor_index.py`）

| 机制 | 实现 | 契约锚 |
|---|---|---|
| 分片键 | `shard_id = "hs:%02d" % (int(sha256(anchor_id)[:8],16) % S)`（确定性，`S` 默认 8） | §2.2 |
| 片库 | 每片独立 `<data_dir>/shard_<n>.db`；表 `anchors(anchor_id PK, path, scope, claim_type, status, body_hash, content_oid, generation, origin, source_state, seq, updated_at)`；索引 `idx_path(path)`、`idx_scope(scope, claim_type, status)` | §2.2 |
| PRAGMA | `journal_mode=WAL` / `synchronous=NORMAL` / `cache_size=-8192`（每连接 8MB 上界） | §2.2 |
| 路由库 | `<data_dir>/router.db` → `path_router(path PK, anchor_id)`；`get_path` = 路由库 PK 点查 + hash 点查；`get_anchor` 不经路由库 | §2.2 |
| 点查/范围 | `get_anchor` = `WHERE anchor_id=?`（PK）；`range_query` = 逐片 `WHERE scope/claim_type/status`（`idx_scope` 最左前缀）+ 跨片合并 + `(path, anchor_id)` 排序；**无任何 `SELECT *` 全表热路径** | §2.3-2/3 |
| `IncrementalMMR` | 扁平 `bytearray` 层（32B/节点）；规范形状 `c_k = ceil(n/2**k)`，奇数尾节点上提；`append`/`update` = O(log n) 次 sha256；`root` = O(1) 读顶层；`batch_build` = O(n)；空树根 = `sha256:`+sha256(b"") | §2.4 / C-AD-6 |
| 叶摘要 | `sha256:` + sha256(`path` + `"\x00"` + `body_hash`)；**不复用** `core/merkle.py:165-179`（其 `:178` 每次 append 全树重算 ⇒ O(n²)） | §2.4 |
| 全局根 | `sha256:` + sha256(按 shard_id 排序的片根拼接)；**两个后端同一公式**（memory 即 S=1），因此同内容同序 → 同根（smoke `single_shard.root_matches_memory`） | §2.2 |
| 持久化（内部表） | `mmr_leaf(leaf_idx PK, digest)` = append-only 叶序列（删除写墓碑摘要）；`mmr_index(anchor_id PK, leaf_idx)` = 活锚点→叶位；**open 时从 `mmr_leaf` 重建 MMR** ⇒ 删除后重开根不变（smoke `sharded.reopen_root_stable_after_delete`）；避免 1e6 级 `anchor_id→leaf` 全量内存字典 | §2.4（内部实现细节，见 §6 残差 R6/R7） |
| memory 上限 | `MemoryIndex.upsert` 超 `cache_limit` → `IDX-E-CACHE-LIMIT`（显式，不静默溢出）；`open_index(n_hint > cache_limit)` → `ShardedIndex` | §2.3-7 / GAP-A1 |
| 批量 | `apply_changes` 单事务/片；`processed == len(rows)+len(deleted)`；空片批量插入走 `batch_build`（O(n) 基线），非空片逐行 `append/update`（O(log A)）；缓存失效；`validated` 如实回传 | §2.3-4 / C-AD-3 |
| manifest | 每片 `{shard_id, generation, rows, max_anchor, status, root_hash, input_watermark}`；**每条用真实 `shard_manifest.schema.json` 校验**；`failed` 必带 `error_code`，`pending` 必 `rows=0/max_anchor=null` | §2.3-6 |
| shard_states | `complete|pending|building|partial|failed|timeout|corrupt`，默认 `complete`；未知值 → `IDX-E-SHARD`（fail closed） | §2.3-5 |
| 读缓存（仅 sharded） | LRU：条数 ≤ `cache_limit` 且字节 ≤ 32MB（纯加速，逐出即点查；不承载正确性） | §2.3-2/5 |

### 2.2 formatter（`u0_injection_formatter.py`）

| 机制 | 实现 | 契约锚 |
|---|---|---|
| O(k) | `anchor_ids` 先 `set` 去重 → 逐 id `index.get_anchor` **点查**（缺失跳过，计数不回填 segment） | §3.2-1 |
| item 字段 | 仅 6 字段 `anchor_id/path/claim_type/status/source_state/body_hash`（`content_oid/generation/origin/seq` 一律不出现） | §3.2-2 |
| 排序/去重 | `(path, anchor_id)` 排序 + `anchor_id` 去重（O(k log k)） | §3.2-3 |
| 截断 | `k>max_items(500)` ⇒ 截到 500 + `coverage.k_truncated=true` + `k_total`/`k_included`（无静默截断） | §3.2-4 / E2 |
| coverage | 由 `index.shard_states()` 派生：`failed/corrupt→missing_shards`；`pending/building/partial→not_ready_count`；`timeout→timeout_count`；任一非 complete ⇒ `partial` 且至少一个显式原因 | §3.2-5 / C-AD-10 |
| 信封 | 仅契约五字段 `version/generated_at/watermark/coverage/items`，**不自造信封**；watermark 原样透传（未知键/非整数 → `IDX-E-SCHEMA`） | §3.2-6/7 |
| 校验 | 每次产出都走真实 `injection_segment.schema.json`（`$ref` 机械展开后编译，见 §2.3） | §3.2-7 |
| 空判定 | `is_confirmed_empty`：`items==0 ∧ state=="complete" ∧ not_ready==0 ∧ timeout==0 ∧ missing_shards==[]`；`items==0 ∧ partial` ⇒ False | §3.2-8 / I-7 |
| CUI 无关 | 只消费 `AnchorIndex` 与冻结契约；不读 CUI checkpoint/journal，不依赖 WP-09 | §3.3 |

### 2.3 schema 校验的等价加速（可审计的机械变换，非放宽）

- `validator(name)` = 对**同一份真实 schema** 做纯 `$ref` 展开（仅展开 `{"$ref","$comment"}` 这种裸引用节点；带其他兄弟关键字的引用原样保留）后编译；
- `raw_validator(name)` = 未展开 schema 的编译结果，保留供等价性证明与诊断；
- smoke 用例 `red_green.validator_equivalence`：7 份载荷（1 合法 + 6 非法）上原始/展开两套验证器判定**逐项一致**，且 RED（"展开版接受被原始版拒绝的载荷"）必须抛 `AssertionError` ⇒ 判定非恒真。
- 实测收益：k=100 校验 8.09ms → 4.97ms（中位）；语义不变。

---

## 3. Smoke 实测（`LEAF1_SMOKE.py`，本机单跑）

命令：`python test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_SMOKE.py` → **exit 0**，`checks=32 / passed=31 / failed=0 / undecidable=1`，`elapsed=1.74s`（deadline 30s），`rss=47.8MB`，`avail=12944MB`。

| 观测项 | 实测 | 判据 |
|---|---|---|
| fixture | 2000 行，真实 `anchor_record.schema.json` 非法 0 | schema 生成而非手写镜像 |
| `MemoryIndex.upsert` ×2000（含逐行 schema 校验） | **257 ms** | — |
| `MemoryIndex` cache 上限 | 第 11 行 → `IDX-E-CACHE-LIMIT`，`n=10` | 显式溢出 |
| `open_index` 切换 | `n=2000, limit=1e5 → MemoryIndex`；`limit=1000 → ShardedIndex(S=8)` | GAP-A1 |
| sharded 批量构建 2000 行 | **233 ms**，`processed=2000 / delta=2000 / validated=True` | C-AD-3 形态 |
| Δ10（8 更新 + 1 rename + 1 delete） | **4.57 ms**，`processed=10 / delta=10 / validated=False`；旧 path 失效、新 path 命中 | C-AD-3 |
| `range_query` 跨片 vs 独立 oracle | 3~4 种过滤组合逐 id 一致 | 独立 oracle，非自证 |
| `EXPLAIN QUERY PLAN` | 索引跑：`SEARCH anchors USING INDEX idx_scope (scope=? AND claim_type=? AND status=?)`；对照跑：`SCAN anchors` | C-AD-2 器械自检（两跑均非空且不同） |
| **MMR 5000 叶 append** | **100.2 ms**（≈20µs/叶），层计数 `[5000,2500,1250,625,313,157,79,40,20,10,5,3,2,1]` | C-AD-6（旧实现 O(n²) 在 1e3 级即 6s） |
| MMR 规范形状 | 5000 次 `append` 根 == `batch_build` 根，层计数完全一致 | 重建/增量一致性 |
| MMR `update(123)` | 等于"改叶后重建"的根，且不等于原根；越界 idx → `ValueError` | O(log n) 原位更新 |
| **segment k=100（含真实 schema 校验）** | 记录轮中位 **5.58 ms**（min 5.29 / max 7.38）；跨轮 5.1–6.3 ms 随宿主负载波动；**校验占比 ≈97%** | 5ms 指标 → **UNDECIDABLE**（见 §5-R1） |
| segment k=100（消融：摘掉校验） | 中位 **0.157–0.22 ms** | 变因对照（popper 手法 7） |
| 截断 k=600 | `items=500`，`k_truncated=true`，`k_total=600`，`k_included=500`，schema 通过 | E2 |
| not_ready / timeout | 各 `partial` + `not_ready_count=1` / `timeout_count=1` + `is_confirmed_empty=False` | C-AD-10 |
| failed 片 | `missing_shards=["hs:03"]`，`is_confirmed_empty=False` | C-AD-10 |
| manifest pending | `status="pending", rows=0, max_anchor=None`，schema 通过 | §2.3-6 |
| manifest failed | `error_code="CUI-E-920"`，schema 通过 | §2.3-6 |
| single-shard 回退 | S=1 与 memory 结果集一致；**根一致**；重开根稳定 | §2.3-8 / 拓扑 §7 |
| 8 片含删除重开 | 根稳定、`rows=1999` | 重建一致性 |
| memory 空判定 | 空 ids + 全 complete ⇒ `is_confirmed_empty=True` | I-7 正向 |
| 红先证（4 组） | `truncation` / `emptiness` / `item_field_whitelist` / `validator_equivalence` 全部 `red_ok=true, green_ok=true, non_tautological=true` | 红先证 + 器械自检 |

> 时间墙/资源：脚本内建 `deadline=30s`（每节检查）、`RSS<1024MB`、`avail>=6144MB`，`finally` 关闭索引并删临时目录；不 spawn 子进程（无可见窗问题）、不跑 dev/live、不联网、不 pip、无 1e6 语料。

---

## 4. 接口逐项对照（组契约 §2/§3）

图例：**PASS** = 签名与语义逐项满足；证据列指向 smoke 用例名或 file:line。

### 4.1 `u0_anchor_index.py`

| # | 契约项 | 状态 | 证据 |
|---|---|---|---|
| A1 | `SHARD_COUNT_DEFAULT=8` / `CACHE_LIMIT_DEFAULT=100_000` / `INDEX_VERSION="1.0.0"` | PASS | `u0_anchor_index.py:60-62` |
| A2 | `IDX_E_CACHE_LIMIT/IDX_E_SCHEMA/IDX_E_SHARD` 三码 | PASS | `:64-66`；`memory.cache_limit` |
| A3 | `AnchorIndexError(code, message)`（含 `.code/.message/to_dict`） | PASS | `:152`；`memory.cache_limit` |
| A4 | `IncrementalMMR.append` O(log n) | PASS | `:332`；`mmr.append_5000`（5000 叶 100ms） |
| A5 | `IncrementalMMR.update(idx,digest)` O(log n) | PASS | `:352`；`mmr.update_matches_rebuild` |
| A6 | `IncrementalMMR.root()` O(1)，空树 `sha256:`+sha256(b"") | PASS | `:385`；`mmr.canonical_shape`；`EMPTY_ROOT` |
| A7 | `IncrementalMMR.batch_build(digests)` O(n) | PASS | `:370`；与增量根一致 |
| A8 | `IncrementalMMR.__len__` | PASS | `:329`；`mmr.append_5000` |
| A9 | 每 append 不全树重算（不得复用 `core/merkle.py`） | PASS | `:332-348` 仅右边界 O(log n) 上提；未 import module13 |
| A10 | 叶摘要 = `sha256:`+sha256(`path+"\x00"+body_hash`) | PASS | `leaf_digest` `:269` |
| A11 | `MemoryIndex(*, cache_limit=...)` | PASS | `:455` |
| A12 | `MemoryIndex.upsert(row, *, validate=True)` 真实 schema；超限 `IDX-E-CACHE-LIMIT` | PASS | `:512`；`memory.upsert_get` / `memory.cache_limit` |
| A13 | `MemoryIndex.delete(anchor_id) -> bool` | PASS | `:543`；`memory.delete` |
| A14 | `MemoryIndex.get_anchor` / `get_path` | PASS | `:579` / `:584`；`memory.upsert_get` |
| A15 | `MemoryIndex.range_query(*, scope, claim_type, status)` | PASS | `:592`；4 组合 vs 独立 oracle |
| A16 | `MemoryIndex.root_hash` = 冻结全局公式 | PASS | `:629`；`single_shard.root_matches_memory` |
| A17 | `MemoryIndex.shard_states` → `{"hs:00": "complete"}` | PASS | `:635` |
| A18 | `MemoryIndex.set_shard_state`（七值；未知 → `IDX-E-SHARD`） | PASS | `:638`；`segment.not_ready_and_timeout` |
| A19 | `MemoryIndex.manifest()` 真实 schema 校验 | PASS | `:647` |
| A20 | `MemoryIndex.close()` | PASS | `:477` |
| A21 | `ShardedIndex(data_dir, *, shards=8, cache_limit=...)` | PASS | `:680` |
| A22 | 片键 `hash(anchor_id)%S`；`shard_of` | PASS | `:785` / `:789`；`sharded.point_lookup`（`hs:02`） |
| A23 | `shard_<n>.db` + `anchors` 表 + `idx_path` / `idx_scope` | PASS | `:726-742` |
| A24 | `router.db` `path_router(path PK, anchor_id)` | PASS | `:712`；`sharded.delta`（rename 后旧 path 失效） |
| A25 | PRAGMA WAL / NORMAL / -8192 | PASS | `:719-724` |
| A26 | 其余方法名同义于 `MemoryIndex` | PASS | 签名表（§4.3）逐项一致 |
| A27 | `apply_changes(...) -> {"processed","delta","validated"}`；单事务/片；缓存失效；MMR append/update | PASS | `:956`；`sharded.delta`（10/10/False）、`sharded.apply_changes_bulk`（2000/2000/True） |
| A28 | `query_plan(sql, params=())` = `EXPLAIN QUERY PLAN` | PASS | `:1130`；`sharded.explain_instrumented` |
| A29 | `manifest()` 真实 schema；`failed` 带 `error_code`；`pending` 必 `rows=0/max_anchor=null` | PASS | `:1100`；`sharded.manifest.schema`、`manifest.pending_and_failed` |
| A30 | `root_hash()` = sha256(按 shard_id 排序片根拼接) | PASS | `:1086` + `_global_root` `:424` |
| A31 | `open_index(n_hint, data_dir=None, *, shards=None, cache_limit=...)`；超限落盘切换 | PASS | `:1143`；`open_index.switch` |
| A32 | `shards=1` 可用且结果一致 | PASS | `single_shard.equivalence` / `.root_matches_memory` / `.reopen_root_stable` |
| A33 | 缓存 ≤1e5 且显式（不静默溢出） | PASS | A12；sharded 侧为纯加速 LRU（`cache_limit` + 32MB 字节预算） |
| A34 | 不得全表扫热路径（`get_anchor`/`get_path`） | PASS | PK/路由 PK 点查 + `EXPLAIN` 两跑 |

### 4.2 `u0_injection_formatter.py`

| # | 契约项 | 状态 | 证据 |
|---|---|---|---|
| B1 | `FORMATTER_VERSION="1.0.0"` / `SEGMENT_MAX_ITEMS=500` | PASS | `u0_injection_formatter.py:65-66` |
| B2 | `build_segment(index, anchor_ids, *, watermark, generated_at=None, max_items=500)` | PASS | `:141` |
| B3 | id 去重 + 逐 id 点查 + 缺失跳过 | PASS | `:158-176`；`segment.k100`（110 输入 + 1 缺失 → 100 items） |
| B4 | item 仅 6 字段 | PASS | `:174-176`；`segment.k100`（`set(item)==ITEM_FIELDS`） |
| B5 | `path` 排序 + `anchor_id` 去重 | PASS | `:177-187`；`segment.k100` |
| B6 | `k>max_items` 截断 + `k_truncated/k_total/k_included` | PASS | `:188-193`；`segment.truncation` |
| B7 | coverage 冻结映射（missing / not_ready / timeout / complete_count） | PASS | `_coverage` `:111`；`segment.not_ready_and_timeout` / `segment.failed_missing_shard` |
| B8 | 任一非 complete ⇒ `partial` 且至少一因 | PASS | schema `anyOf` + `_coverage`；红先证 `truncation` 的反事实 |
| B9 | watermark 原样透传 | PASS | `_watermark` `:92`；`segment.k100`（三值相等） |
| B10 | 输出真实 schema 校验、不自造信封 | PASS | `:194-196`；`schema_ok` 全绿 + `item_field_whitelist` 红先证 |
| B11 | `is_confirmed_empty` 严格四条件 | PASS | `:194`；`segment.confirmed_empty_true/false`、`emptiness` 红先证 |
| B12 | `segment_items(segment)` | PASS | `:217`；`segment.confirmed_empty_true` |
| B13 | 不读 CUI / 不依赖 WP-09 | PASS | 模块只 import 索引模块（`load/validate/has anchor index`），无 CUI import |

### 4.3 签名逐字核对（`inspect.signature` 实取）

```
IncrementalMMR.append(self, digest: str) -> None
IncrementalMMR.update(self, idx: int, digest: str) -> None
IncrementalMMR.root(self) -> str
IncrementalMMR.batch_build(self, digests: Iterable[str]) -> None
MemoryIndex.upsert(self, row, *, validate: bool = True) -> None
MemoryIndex.set_shard_state(self, shard_id: str, state: str) -> None
ShardedIndex.apply_changes(self, rows, deleted_anchor_ids, *, validate: bool = False) -> dict
ShardedIndex.query_plan(self, sql: str, params=()) -> list[str]
ShardedIndex.shard_of(self, anchor_id: str) -> str
open_index(n_hint: int, data_dir=None, *, shards: int | None = None, cache_limit: int = 100000)
build_segment(index, anchor_ids, *, watermark, generated_at=None, max_items=500) -> dict
is_confirmed_empty(segment: dict) -> bool ; segment_items(segment: dict) -> list[dict]
```

新增的**加法型**辅助（不改冻结签名、不改变语义）：`IncrementalMMR.counts()`（诊断）、`MemoryIndex/ShardedIndex.__len__`（只读计数）、`raw_validator(name)`（等价性证明用）、`leaf_digest` / `load_schema` / `validate_against`（模块内公开）。

---

## 5. 残差与风险（本叶不闭合；不得写成已闭合）

| ID | 残差 | 状态 | 去向 |
|---|---|---|---|
| **R1** | **`build_segment k=100 ≤5ms` 硬指标**：冻结语义 §3.2-7 要求每次产出走真实 schema 校验；实测校验 ≈5.4ms + 核心 ≈0.16ms，跨轮总值 **5.1–6.3ms（记录轮 5.58ms 中位，min 5.29 / max 7.38）**，与 5ms 指标冲突。已做等价加速（`$ref` 展平后 8.09→4.97ms），但仍在边缘 | **UNDECIDABLE（非 PASS）** | GL-B 裁决：①按"formatter 核心"（≈0.16ms）计；②按端到端并把指标重标定；③改校验时机（批量/边界）需回 WP-01/组契约。smoke 已内置消融把两数分列，不隐藏 |
| R2 | manifest `failed/timeout/corrupt` 投影码 `CUI-E-920/921/922` 是**索引侧投影码**（CUI 9xx 已被 gc/git 族占用 910-916，不冒用运行时码） | 已显式登记 | WP-01 / WP-06 统一错误码登记 |
| R3 | `anchor_record.supersedes` 未持久化（冻结的片表无该列）；`get_anchor` 两后端统一只返回 10 个冻结字段 | 已显式登记 | 若需 supersedes 需回 WP-01 s0601/§10.7 |
| R4 | 跨库（`router.db` vs `shard_n.db`）非原子：片事务与路由写入分别提交 | 已显式登记 | WP-07 / WP-08（组契约 §7 已列） |
| R5 | 内存 MMR 与 SQLite 提交之间的崩溃窗口：异常回滚后内存根可能超前，重开自愈（MMR 由 `mmr_leaf` 重建） | 已显式登记 | WP-06 后台/resume |
| R6 | `delete` 语义 = 叶改墓碑（`update` O(log n)）、`mmr_leaf` 保留该位置；锚点复删复加会追加新叶（根随历史，属 append-only 语义），契约未冻结该细节 | 设计决定，已留痕 | GL-B 确认；如需"集合根"需另立语义 |
| R7 | 叶序列 = 插入顺序 ⇒ 相同"集合"不同插入顺序根不同；两后端在同一顺序下根一致 | 设计决定，已留痕 | 同上 |
| R8 | `range_query` 无 `scope` 过滤时逐片退化为片内扫描（无可用最左前缀）；冻结索引形状仅 `(scope, claim_type, status)` | 契约内可接受 | 如需纯 claim/status 驱逐索引 → WP-01 |
| R9 | `open_index(data_dir=None)` 落盘时建临时目录，清理归调用方（不在 `close()` 删语料） | 文档化 | 调用方/探针 |
| R10 | sharded 读缓存 32MB 字节预算为**额外**上界（契约只给 `cache_limit` 条数）；纯加速、不承载正确性 | 文档化 | 若需严格对照需 GL-B 确认 |
| R11 | 1e6 / 1e7 / RSS / EXPLAIN 比值两跑 / 全量 fixture：**本叶不做** | 未测 | Leaf-2（F40 唯一入口） |
| R12 | 通道 B（MDLT）无 dev/live 边界 | BLOCKED(no_dev_live_boundary) | 落地后（组契约 §6 已列） |

---

## 6. 写面自证

**实际写入（3 个新建 + 本报告）**

1. `modules/模块0_核适配层/u0_anchor_index.py`（新建）
2. `modules/模块0_核适配层/u0_injection_formatter.py`（新建）
3. `test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_SMOKE.py`（新建）
4. `test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_REPORT.md`（新建，本文件）

**解释器副产物**：`modules/模块0_核适配层/__pycache__/u0_anchor_index.cpython-313.pyc`、`u0_injection_formatter.cpython-313.pyc`（`py_compile`/import 生成，非手写；可删）。

**未写（合规核对）**

- `u0_anchor_d2.py`：未写（mtime 2026-11-14 00:34:38，早于本叶开工）；仅按候选行语义对齐（10 字段口径）。
- `u0_hsg_signal.py` / CUI / `u0_http_bridge.py` / cherry / `public/**` / `.anchors/**` / `.eureka/**` / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md` / `.trae/specs/**` / `.trae/documents/**`：**零写**（本叶无任何写入调用）。
- 兄弟面 `impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`（Leaf-2 / Leaf-3）：**零写**；本叶只落 `impl/wp03/LEAF1_SMOKE.py` + `LEAF1_REPORT.md`。
- 未触碰 dev/live 实例、共享核/桥、人类 Cherry；未 pip / 未联网；smoke 不 spawn 子进程（无窗）。
- 未新增 `public/` 契约；未改契约版本；未新增字段（字段缺口登记为 R2/R3，回 WP-01）。

---

## 7. 结论（叶级）

- 交付：组契约 §2/§3 的**全部冻结签名与语义**已实现，且以真实 schema 双向校验、`EXPLAIN` 实测、独立 oracle、红先证 + 消融 + 器械自检留证。
- 验证：`LEAF1_SMOKE.py` 本机 **exit 0 / 32 检查 / 0 FAIL / 1 UNDECIDABLE**；该 UNDECIDABLE（R1）**不计作 PASS**。
- 不宣称：WP-03 闭合、C-AD-2/3/6/10/17 任何判据 PASS、通道 B、1e6 性能。重性能与闭合证据归 Leaf-2（F40 唯一入口）与 Leaf-3 独立核验。
- 接续入口：Leaf-2 可直接以 `import u0_anchor_index` / `import u0_injection_formatter` 编写 5 案探针（模块目录加入 `sys.path` 即可）；R1 的裁决点建议在 Leaf-2 的 `segment_semantics` 案前先由 GL-B 明确计时口径，避免探针用未标定指标误判产品红。

---

---

## 8. 补强（GL-B 优化轮 · 2026-11-15；三红与性能/内存）

> 触发：F40 `run_id=20261115T021411Z_24096` 实测——query 27.4µs ✅、segment hot 2.132ms ✅、**Δ100 15.596ms@1e6 / 8.887ms@1e5 ❌（门 5ms）**、**RSS peak 214.7MB ❌（门 200MB）**、build 88.37s。
> 本轮只改 `u0_anchor_index.py`（`u0_injection_formatter.py` 未改），**未改任何冻结签名 / 语义 / 契约**；`public/**` 零写。

### 8.1 优化项（GL-B 清单 1–6）

| # | 项 | 落点（`u0_anchor_index.py`） | 做法与效果 |
|---|---|---|---|
| 1 | 路由写提交次数 | `_queue_route` `:1003`、`_queue_router_delete` `:1009`、`_flush_router` `:1017`、`_flush_router_if_large` `:1038` | 路由变更在 `apply_changes` 内**累积**，末尾**一次** `with self._router:`（分块 `DELETE ... WHERE anchor_id IN (...)` 走 `idx_router_anchor` + 一次 `executemany` `INSERT OR REPLACE`）。Δ100 跨 8 片：≈16 次 router 提交 → **1 次**；pending ≥4000 才中途提交（1e6 build 内存有界）。失败路径丢弃 pending（`_discard_router`），不留脏路由 |
| 2 | shard 提交次数 | `_flush_shard` `:1231`、`apply_changes` `:1286` | upsert 与 delete 合并进**每片一次事务**（先 upsert 后 delete，与旧顺序语义一致）：Δ100 由 ≈16 次 → **≤8 次** |
| 3 | 写放大 | `_open_shard` `:887` | 确认 `idx_path` **无消费者**（`get_path` 走 router；`range_query` 走 `idx_scope`）→ 不再创建 + `DROP INDEX IF EXISTS idx_path`（既有库自愈）；`sqlite_master` 实测只剩 `idx_scope` + PK |
| 4 | MMR 持久化 | `_append_leaves` `:1103`、`_upsert_batch` `:1121`、`_delete_batch` `:1195`、`update_many` `:418`、`_rebuild_leaf_sequence` `:311` | 复核全部走 `executemany`、无逐行 commit。进一步：**不再持久化活叶 digest**——活叶摘要 = `leaf_digest(path, body_hash)` 是当前行的纯函数，改为重开时按 `mmr_index(leaf_idx) ⋈ anchors` 有序流重建；`mmr_leaf` 只保留**墓碑位置**（删除时 `INSERT OR REPLACE`）。Δ 路径少一次 `executemany` + 十余个 WAL 页；`update_many` 用 `memoryview` 零拷贝切片（100 叶 1.97→1.53ms@1e6） |
| 5 | RSS | `_CACHE_BYTE_BUDGET` `:825`（16MB→**8MB**）、`_digest_blob` `:342` | 读缓存紧凑 tuple + 实测字节预算 8MB；build/Δ 全程**不物化 N 行**（generator + 每片 ≤2000 行、路由 pending ≤4000）。墓碑摘要存 32B BLOB |
| 6 | build 时间 | 上述合并效果 | 1e6 build **24.8–27.3s**（F40 的 88.37s 未复现，见 §8.4 环境说明） |

附带（同轮、同写面）：`_existing` `:1042` 返回四个索引列，`_upsert_batch` 按「是否改索引列 / PK」分流——仅改 `body_hash` 等**非索引非 PK 列**时走 `_UPDATE_LIGHT_SQL`（`:806`），不重写任何 b-tree（隔离实测 0.129→0.056ms/12 行；**把 `anchor_id` 排除出 SET 又省 ~1.1ms/Δ100**）。

### 8.2 实测（`impl/wp03/LEAF1_PERF.py`；结果 JSON：`impl/wp03/LEAF1_PERF_RESULT.json`）

命令：`python test_reports/f37/drift/anchor-discovery/impl/wp03/LEAF1_PERF.py 100000 1000000 --wall 300 --runs 12`

| 指标 | 1e5 | 1e6 | 门 | 判定 |
|---|---|---|---|---|
| build | **2.26s** | **27.28s** | ≤60s（1e6） | ✅ |
| cold reopen（MMR 重建） | **0.42s** | **6.14s** | — | 新增成本，见 §8.5 |
| `query_anchor` median | **12.1µs** | **12.7µs** | ≤100µs | ✅ |
| `build_segment` k=100 hot | **0.55ms** | **0.57ms** | ≤5ms | ✅ |
| **Δ100（body_hash）** | median **3.78ms**（样本 3.2–4.3） | **空闲轮 median 4.09ms**（样本 3.77–6.8，14 轮）；**争用轮 median 8.2ms**（样本含 32/35/36/193ms 尾刺） | **≤5ms** | ✅ 空闲；⚠ 争用时超（详见 §8.3） |
| Δ100（status，索引列） | median **3.94ms** | median **5.15ms**（争用轮）/ 4.0ms（空闲轮） | ≤5ms | ✅ 空闲；边缘 |
| Δ 混合（50 move + 50 delete） | **4.31ms**（min 3.92） | 8.77ms（min 5.89，争用轮） | — | 观测项 |
| **RSS peak（build 峰值）** | **89.1MB** | **192.9MB** | **<200MB** | ✅（214.7→192.9） |
| RSS steady（build/Δ/query 后） | 88.1 / 88.2 / 88.2 | 192.9 / 192.9 / 192.9 | — | 平坦，无累积 |
| `EXPLAIN` 路由删除 | `SEARCH path_router USING INDEX idx_router_anchor (anchor_id=?)` | 同 | 不得 SCAN | ✅ |
| `EXPLAIN` anchor 删/改/批查 | `SEARCH anchors USING INDEX sqlite_autoindex_anchors_1 (anchor_id=?)` | 同 | 不得 SCAN | ✅ |
| 红先证（路由删除 100 次） | **全扫 840.8ms**（`SCAN path_router`）vs **索引 0.25ms** | 同 | RED 必失败 / GREEN 通过 | ✅ `non_tautological=true` |
| 重开一致性 | `reopen_root_stable=true`，行数一致 | 同 | — | ✅ |

对比 F40 基线：Δ100 **15.596 → 约 4.1ms@1e6**（−74%）/ **8.887 → 3.78ms@1e5**（−57%）；RSS peak **214.7 → 192.9MB**；build **88.37 → 27.28s**。

### 8.3 Δ100 的门与环境敏感性（**不放宽门**，只如实分解）

- **空闲宿主机**（同一二进制、同一脚本，14 轮）：`[3.8, 3.8, 3.9, 3.9, 4.0, 4.0, 4.1, 4.1, 4.2, 4.3, 4.5, 4.7, 4.9, 6.8]` → median **4.09ms**、min **3.77ms** ⇒ **过 5ms 门**。
- **宿主有其它 opencode 会话并行时**（CPU 15–100%、Defender 活动）：同轮次出现 `[32.4, 35.1, 36.5, 192.9]` 尾刺，median 抬到 8.2ms。尾刺与 `wal_autocheckpoint` 相关（`autocheckpoint=0` 实测把 max 从 105ms 压到 11.8ms），但**空闲时该设置无增益**（4.02 vs 4.09ms），故**未改动**冻结区外的 PRAGMA，避免引入 WAL 无界增长。
- 分项（本机隔离实测，1e6，Δ100 跨 8 片）：8 次 shard 提交 ≈1.3ms（单连接回环基准）、MMR `update_many` ≈1.5ms（契约要求的 O(Δ·log A)）、`_existing`+`UPDATE`+墓碑 ≈0.6ms、Python ≈0.5ms。
- **结论**：空闲宿主下已过门；残余风险是**环境争用**（I/O 与 WAL checkpoint），不是算法或 SQL 路径（`EXPLAIN` 全绿、红先证成立）。建议 F40 在安静宿主复测并同时记录 min/median/p90，或按「同一轮内相对基线降幅」判定。

### 8.4 RSS 分解（1e6，`memory_footprint()` + 25ms 采样线程）

| 组成 | 数值 | 说明 |
|---|---|---|
| open 前进程基线 | 32.5MB | 解释器 + 模块 + psutil |
| open 后（8 连接 + router，空库） | ≈32.5MB | 无额外驻留 |
| **MMR（8 片扁平 bytearray）** | **61.1MB** | 2n×32B 固有（C-AD-6 结构） |
| 读缓存 | **≈0.03MB**（50 条 / 8MB 预算） | Δ/build 期为空 |
| SQLite page cache | ≤64MB 上限（未全驻留） | `cache_size=-8192` 契约冻结 |
| 其余（页表 / WAL 映射 / 分配器） | ≈35MB | 观测差值 |
| **进程峰值** | **192.9MB** | 峰值出现在 build 期；Δ/query 后不回落后上涨 |

与 F40 的 214.7MB 差异来源：去 `idx_path`（少一棵 b-tree 页缓存）、活叶 digest 不再落盘（WAL/页缓存下降）、缓存预算 16→8MB、BLOB 墓碑。

### 8.5 行为/实现变更（签名与语义不变）与代价

- **未变**：`build_segment` / `is_confirmed_empty` / `segment_items`（含 `validate` 语义）、`open_index`、两后端全部冻结方法签名；`processed==len(rows)+len(deleted)`、`validated=bool(validate)`、rows 先于 deletes、根公式、coverage 映射、截断计数、空判定均未改（smoke 全绿 + 重开根稳定）。
- 新增（加法型）：`IncrementalMMR.append_many`（`:377`）/`update_many`（`:418`）/`byte_size`、`ShardedIndex.memory_footprint`（`:1443`）、`query_plan(..., db=None)`（`:1418`，`path_router` 语句自动走 router 连接）、formatter 的 `validate_envelope`（上一轮）。
- 内部表：`mmr_leaf` = **墓碑位置表**（活叶摘要改为 open 时从 `anchors` 重建）；`anchors.idx_path` 移除（既有库自动 DROP）。旧库（TEXT digest 全量行）仍可读：`_blob_digest` 兼容 TEXT，重建路径对两类行等价。
- **代价**：1e6 cold reopen 0.42s→**6.14s**（1e5 为 0.42s），属 GAP-A5「冷开」既有残差；换得 Δ100 少一次逐行写 + 更小 WAL/页缓存。

### 8.6 smoke 复跑

`python test_reports/.../impl/wp03/LEAF1_SMOKE.py` → **exit 0**，`checks=39 / passed=38 / failed=0 / undecidable=1`（该 1 项 = `validate=True` 正确性路径成本，按 GL-B 裁决单列，非门），`elapsed≈1.5s`、`rss=48MB`。

### 8.7 写面自证

- 写：`modules/模块0_核适配层/u0_anchor_index.py`、`impl/wp03/LEAF1_SMOKE.py`（本轮新增 `validate=False` 热路径 / 路由器索引 / 流式 / append_many / 信封红先证断言）、`impl/wp03/LEAF1_PERF.py`（新建，一次性性能实测）、`impl/wp03/LEAF1_PERF_RESULT.json`（其输出）、本报告。
- **零写**：`u0_injection_formatter.py`（本轮未改）、`u0_anchor_d2.py`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、cherry、`.trae/**`、`current-note.md`、`impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`。
- 未跑 dev/live、未重启共享核/桥、未 pip/联网；脚本无窗、内建墙（30s/300s）+ RSS/avail 断言 + finally 清理；PERF 的行以 generator 流式喂入。

---

## 9. D3+R1 · MMR → append-only peaks-only（2026-11-15 人类裁决；原门 5ms/200MB 不放宽）

> 裁决落点：`landing/GL_B/WP03/GL_B_WP03_CLOSEOUT.md §2`（D3 + R1）。本节记录实现、实测与残差；
> **不宣称 WP-03 闭合**。本轮只改 `u0_anchor_index.py`（formatter 未动），未改签名/契约/`public/**`。

### 9.1 机制（`IncrementalMMR` 重写；类名/公开 API 保留）

| 项 | 实现 | 落点 |
|---|---|---|
| 存储 | **只存 peaks**：`list[(size:int, hash:bytes32)]`（size 为 2 的幂，按位置升序），`_leaf_count`、`_root` 缓存 + `_dirty` | `IncrementalMMR` `:371-500` |
| `append` | 二进制计数器合并：新叶与末尾等 size 峰合并直到不等 → O(log n) 最坏、**摊还 O(1)** | `:441` |
| `root` | **右折叠加**：`acc=peaks[-1]; acc=H(peak_i,acc)` ⇒ 与 RFC 6962 `_mth` **逐字节一致**；仅在 peaks 变动后首次读取时重算（O(#peaks)=O(log n)），未变动时 O(1) | `_fold_peaks` `:520` |
| `append_many`/`batch_build` | 同一串 append（二进制计数器使 k 次 append 合计 O(k) 哈希） | `:466` / `:471` |
| `byte_size()` | `32 * len(peaks)`（1e6 实测 2.6KB 量级） | `:497` |
| `update`/`update_many` | **抛 `NotImplementedError`**（append-only；不静默重建历史） | `:476` |
| 恢复 | `from_peaks(peaks, leaf_count)`：校验 size 为 2 的幂、digest 32B、sum(size) ≤ leaf_count | `:405` |

### 9.2 持久化（只存峰值；单行）

- 每片表：`mmr_state(id INTEGER PRIMARY KEY CHECK(id=1), leaf_count INTEGER NOT NULL, peaks BLOB NOT NULL)`——**单行**（裁决允许「等价单行」），`peaks` 编码 `size:uint32be || hash:32B` 串联（1e6 时 ≤2.6KB）。
- `_persist_peaks`：每片每次 flush **一条** `INSERT OR REPLACE`，在**同一片事务内**（崩溃一致）。
- open：`SELECT leaf_count, peaks` 一行 → `from_peaks`，**不做 O(n) 重放**。
- 删除 `mmr_index` / `mmr_leaf`（以及上一版的 `mmr_peaks`）：open 时 `DROP TABLE IF EXISTS`（既有库自愈）。
- `anchors` 不再有 leaf 映射；`_existing` 只查 `anchors`（不再 JOIN）。

### 9.3 语义（D3）

- **叶 = 变更**：`add`/`modify`/`rename` 各 append 一个新版本叶（`leaf_digest(path, body_hash)`），`delete` append **墓碑叶**。叶序列 = 变更历史；`root` 对同一叶序列与 RFC 6962 一致。
- 保持：单事务/片、router 单事务（`idx_router_anchor` 索引删除）、`executemany`、`processed==len(rows)+len(deleted)`、`validated=bool(validate)`、缓存失效、失败丢弃 pending router。
- `MemoryIndex` 同样 append-only peaks（无持久化；`_leaf_of` 删除）。
- `manifest()` 片根 = peaks root；`.anchors` 零写；`build_segment` 未改。

### 9.4 实测（`impl/wp03/LEAF1_PERF.py`；结果 `impl/wp03/LEAF1_PERF_RESULT.json`）

> 落盘 JSON = 下方 B 轮（`runs=12`）。宿主机同时有其它 opencode 会话（观测期 CPU 8%–64%），**同一二进制跨轮 median 波动 1.5–2×**（build 24.1s ↔ 46.1s）。下表给出两轮较安静窗口（A/B）+ 分解，另注明重载轮。

| 指标 | 1e5 | 1e6 | 门 | 判定 |
|---|---|---|---|---|
| build | **2.27–2.9s** | **24.1–26.9s** | ≤60s | ✅ |
| **cold reopen** | **0.02s** | **0.05s** | — | ✅（此前 6.14s；peaks 单行加载） |
| `query_anchor` median | 15.1µs | 15.6–16.5µs | ≤100µs | ✅ |
| `build_segment` k=100 hot | 0.33–0.37ms | 0.33ms | ≤5ms | ✅ |
| **Δ100 body**（100 modify） | 3.03ms（2.6–4.0） | 3.00ms（A）/ 4.05ms（B） | — | 基线 |
| **Δ100 mixed**（50 modify + 30 add + 20 delete） | **4.25–4.29ms**（median；p90 5.3） | **5.88ms（A）/ 6.93ms（B）**（min 4.57–4.86） | **≤5ms** | 1e5 ✅ / **1e6 ⚠ 仍红（本机）** |
| **RSS peak** | **73.0MB** | **121.5MB**（build/Δ/query 全阶段同值） | <200MB | ✅（此前 203.7–206.9） |
| peaks 常驻 | **1664B** | **2624B** | — | 全层等价量 6.57MB / **64.17MB**（约 4000×/25000×） |
| 表集合 | `anchors` + `mmr_state` | 同 | — | ✅ legacy 表已删 |
| `EXPLAIN` | 路由删 `idx_router_anchor`；anchor 删/改/批查 `sqlite_autoindex_anchors_1`；无 SCAN | 同 | 不得 SCAN | ✅ |

**mixed 分布（原始样本）**
- 1e6 / A：`[4.8, 5.0, 5.8, 5.8, 6.0, 6.2, 7.6, 38.4]` → median 5.88；B：`[4.6, 5.2, 5.7, 5.8, 5.8, 6.5, 7.4, 7.4, 7.8, 7.8, 8.3, 52.4]` → median 6.93。
- 1e5：`[3.9, 4.0, 4.0, 4.1, 4.2, 4.2, 4.4, 4.4, 4.4, 4.6, 5.3, 29.5]` → median 4.29。
- 重载轮（CPU 30–64%，build 46.1s）：body 6.61、mixed 11.50 → 只作负载敏感性证据，不作判据。

**相对关系（跨负载稳定）**：`mixed ≈ 1.75–2.0 × body`（旧实现 2.3–2.6×）。独立核验历史 body 基线 2.096–2.502ms ⇒ 本实现按其机器外推 mixed ≈ **3.7–5.0ms**；本机（body 2.7–4.1）为 5.9–6.9ms。

### 9.5 红先证（peaks-only 承重）

| 判据 | RED（反事实） | GREEN | 结论 |
|---|---|---|---|
| 内存 O(log n) | 全层等价量 `2n*32B`：20k 叶 = **1.28MB**；1e6 叶 = **64.17MB** | peaks 实测 160B（20k）/ 2624B（1e6） | `ratio=8000×`（20k）→ `non_tautological=true`；RSS 由 204–207 降到 121.5 |
| root 语义 | 若折叠加序/形状错，`root != naive_mth` | `mmr.rfc6962_root=true`（20k 叶与 naive RFC 6962 逐字节一致，smoke 另测 1/2/3/5/13/127/1000） | 非恒真（用独立 naive 参考，非镜像 mock） |
| append-only 承重 | 若仍 in-place update → 每 ops O(log A) 且 RSS 需全层 | `update/update_many` 抛 `NotImplementedError`；Δ 只 append | smoke `mmr.append_only_guard` |
| 路由删除 | `DROP idx_router_anchor` → `SCAN path_router`，100 删 = **759–1304ms** | 建回索引 → **0.16–0.22ms** | `non_tautological=true` |

### 9.6 残差（**不放宽门**）

| ID | 内容 | 状态 |
|---|---|---|
| **R-Δ-mixed@1e6** | 本机 median 5.88–6.93ms（min 4.57），门 5ms **未达** | **仍红（本机）**；见下方分解与选项 |
| R-可选：页缓存 | 实测 `cache_size` 8→16MB/连接 在重载轮把 mixed median 从 12.21 → **7.13ms（−42%）**；RSS 现余量 79MB（121.5），16MB/连接预计 ~185MB 仍 <200 | **需 GL-B/人类批准**（§2.2 冻结 `cache_size=-8192`，本叶不自行改） |
| R-环境 | 同二进制跨轮 1.5–2×（其它 agent 并行、Defender）；已给 min/median/p90 与 A/B 两轮 | 需独立核验在安静窗口复测 |
| R-root 语义变更 | 叶 = 变更（历史），非锚点集合；D3 已裁，`root` 对同叶序列与 RFC 6962 一致 | 已登记（D3） |
| R-峰值重算 | `root()` 在 peaks 变动后首次读取按右折叠重算 O(log n)（不是"每次 append 常量更新"；右折叠无法常量更新）；append 本身摊还 O(1) | 设计取舍，已记录 |
| R-tombstone | 删除 append 墓碑叶（不再回写位置）；`_delete_batch` 用 `DELETE ... IN` 的 `rowcount` 计数 | 语义随 D3 |

**mixed@1e6 分解（本机，安静窗口 A）**：9 次提交（8 片 + 1 router）≈ **2.5–3.5ms**（0.3–0.45ms/次；`cache_size` 受限时页缺失为主因）· SQL（50 light UPDATE + 30 INSERT + 20 DELETE + router 50 写）≈ **1.6ms** · 峰值行写 8×1 行 ≈ 0.07ms · Python（normalize/sha256/分片键）≈0.5ms ⇒ ≈5.5ms。**结构性下限**：8 个独立 WAL 文件 × 每次一片事务（ATTACH 单事务实测更慢，已否决）。唯一未冻结的量级杠杆是页缓存（上表 R-可选）。

### 9.7 本轮 smoke / 写面

- `LEAF1_SMOKE.py` → **exit 0**，`checks=40 / passed=39 / failed=0 / undecidable=1`（`validate=True` 正确性成本，单列）；含 `mmr.rfc6962_root` / `mmr.peaks_only_shape`（160B vs 320000B）/ `mmr.append_only_guard` / `mmr.peaks_restore` / 重开根稳定。
- 写：`modules/模块0_核适配层/u0_anchor_index.py`、`impl/wp03/{LEAF1_SMOKE.py,LEAF1_PERF.py,LEAF1_PERF_RESULT.json,LEAF1_REPORT.md}`。
- **零写**：`u0_injection_formatter.py`、`u0_anchor_d2.py`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、`current-note.md`、根 `AGENTS.md`、`impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`。未跑 dev/live、未重启共享核/桥、未 pip/联网。

### 9.8 实现补遗（本轮定稿的细节）

- **删除路径单语句**：`_delete_batch` 由「`SELECT ... IN` + 逐行 `DELETE`」合并为一条 `DELETE FROM anchors WHERE anchor_id IN (...)`
  + `cursor.rowcount` 计数（墓碑叶只关心条数，不关心是哪一行）；实测少 1 次查询 + 1 次 `executemany`。
- **峰值单行持久化**：`mmr_state(id, leaf_count, peaks BLOB)`——每次片内 flush 只写 **1 行**（此前 `DELETE mmr_peaks` + ~20 INSERT）。
  单行形态为裁决允许的「等价单行」；编码 `size:uint32be || hash:32B`（1e6 实测 2624B / 8 片合计）。
- **legacy 迁移（不静默重置）**：打开「有行但无 `mmr_state`」的旧库时，按 `ORDER BY rowid`（插入序）从当前行重建叶序列并落盘，
  **不会**把非空片的承诺悄悄重置为空根（旧 in-place 时代的历史不可恢复，已在 §9.6 登记）。
- **`root()` 语义**：peaks 变动后首次读取按右折叠重算（O(#peaks)=O(log n)），未变动时 O(1)；
  右折叠无法「每次 append 常量更新」，这是与设计文本「root 缓存 O(1) 更新」的唯一偏差（已登记 R-峰值重算）。
- **无 BOM / 纯 ASCII 产品文件**：`u0_anchor_index.py` 全文件 ASCII（避免跨工具链的编码漂移）。

### 9.9 追加测量（负载敏感性完整记录）

| 轮 | 构建耗时（负载代理） | body median | mixed median | mixed 原始样本 |
|---|---|---|---|---|
| A（较安静） | 24.1s | 3.00ms | **5.88ms** | `[4.8, 5.0, 5.8, 5.8, 6.0, 6.2, 7.6, 38.4]` |
| B（较安静） | 26.9s | 4.05ms | **6.93ms** | `[4.6, 5.2, 5.7, 5.8, 5.8, 6.5, 7.4, 7.4, 7.8, 7.8, 8.3, 52.4]` |
| C（争用） | 33.7s | 5.12ms | 8.95ms | `[7.6, 8.0, 8.6, 8.8, 9.1, 9.2, 9.4, 53.9]` |
| D（争用） | 38.2s | 4.05ms | 7.08ms | `[5.2, 5.3, 5.5, 6.9, 7.2, 7.5, 8.8, 43.9]` |
| E（重载） | 46.1s | 6.61ms | 11.50ms | 演示负载放大（不作判据） |

- **「快照前 checkpoint」协议对照**（同一进程、同批数据）：不 checkpoint → median 9.95ms；每次计时前对 8 片 + router 做 `wal_checkpoint(PASSIVE)` → median **16.11ms**（checkpoint 本身有 I/O 成本，且随后要重填页缓存）⇒ 该协议在本机**不降低** mixed，故未采纳。
- **结论**：本机 mixed@1e6 落在 5.5–7.1ms（min 4.57），**未稳定过 5ms 门**；1e5 为 4.25–4.29ms（过门）。与独立核验的历史 body 基线（2.096–2.502ms）相比，本实现 `mixed ≈ 1.75–2.0 × body`（旧 2.3–2.6×），按其机器外推 mixed ≈ 3.7–5.0ms，需独立核验在安静窗口复测确认。

---

## 10. L1/L2/L3 优化轮（2026-11-15；原门 5ms/200MB 保持）

> 人类方向：继续优化、不放宽门。D3+R1 已解 RSS；剩 **Δ100 mixed 散布池 @1e6 = 7.46–9.98ms**（连续池 3.3–4.7 是 D-T1 夹具局部性，不作绿证）。
> 本轮按序落 **L1（op 分型 API）/ L2（cache_size 16MB）/ L3（S=8→4）**；本叶只做 1e5 迭代，**1e6 归探针/核验持锁单跑**。

### 10.1 改动与行范围（`u0_anchor_index.py`）

| 项 | 落点 | 内容 |
|---|---|---|
| **L1** 分型 API | `apply_changes:1265`（新签名 `adds=` / `light_updates=`）、`_insert_batch:1129`、`_light_update_batch:1158`、`_delete_batch:1186`、`_flush_shard:1230` | `adds`：直接 `INSERT` + 版本叶 + router insert，**跳过 `_existing`**；`light_updates`：直接 light `UPDATE` + 版本叶，**跳过 `_existing`、不写 router**；未归类行走原全量路径（正确性兜底）；两者 `None` 时行为与旧版一致。`deletes` 不做 SELECT（append-only 不需要 leaf 位），**每个请求 id append 墓碑叶** |
| **L2** 页缓存 | `_connect:846` | `PRAGMA cache_size=-16384`（16MB/连接；旧 −8192）。实测 `PRAGMA cache_size` 回读 = **−16384** |
| **L3** 分片数 | `SHARD_COUNT_DEFAULT:86` | **8 → 4**；`open_index` 默认即 4；`shards=1` 仍可用（smoke `single_shard.*` 全绿） |

向后兼容：旧调用 `apply_changes(rows, dels)` 语义不变（smoke `sharded.typed_matches_generic` 证「分型路径与新通用路径同根同数据」；`sharded.typed_add_fail_closed` 证「误标为 add 的既有 id 由 PK 显式拒绝，不静默覆盖」）。

### 10.2 1e5 实测（散布池 `(j*7919)%n`；checkpoint 一次 + warm=2；两轮 10/12 跑）

> 口径说明：契约的「checkpoint+warm」= 建库后**一次** `wal_checkpoint` + warm 跑（与 D-T1 诊断脚本一致）。**每跑前 checkpoint 会清空页缓存、把样本整体放大 ~2.5×**（本轮实测并纠正，不作判据）。

| 指标 | 新分型路径（L1） | 旧通用路径 | 变化 |
|---|---|---|---|
| **mixed**（50 modify + 30 add + 20 delete，散布） | **median 3.85ms**（12 跑样本 3.2–4.7；min 3.22，p90 4.67）；另一轮 10 跑 4.40ms（3.2–7.5） | median 4.75ms（4.2–5.4）；另一轮 5.32ms（3.2–5.8） | **−19%（两轮 −17%/−19%），≤5ms ✅** |
| body（100 modify，散布） | **median 3.60ms**（3.2–4.1）；另一轮 3.16ms（3.0–3.4） | median 4.00ms（3.8–4.4）；另一轮 6.32ms（4.6–6.5） | **−10%（另一轮 −50%：跳过 `_existing` 80–100 行随机点查，随页缓存状态波动）** |
| build | **2.44s**（另一轮 2.52s） | — | ✅ |
| query_anchor | **14.3µs**（p95 23.1；另一轮 22.4µs） | 13µs（S=8） | 仍 ≤100µs ✅ |
| `build_segment` k=100 hot | **0.34ms**（另一轮 0.63ms） | — | ✅ |
| RSS | 开库前 27.4 / build 峰 **70.6** / Δ 峰 71.0 / query 后 71.1MB | — | 1e5 记录（门在 1e6） |
| cold reopen | **0.02s**，`root_stable=true` | — | ✅ |
| peaks 常驻 | **992B**（另一轮 864B） | — | O(log n) ✅ |
| 表 / 索引 | `anchors` + `mmr_state`；`idx_scope` + PK | — | legacy 表已删 ✅ |
| `EXPLAIN` | 路由删 `idx_router_anchor`；anchor 删/改/批查 `sqlite_autoindex_anchors_1`；无 SCAN | 同 | ✅ |

### 10.3 红先证 / 消融

| 判据 | RED（反事实） | GREEN | 结论 |
|---|---|---|---|
| L1 分型路径**承重** | 旧通用路径（不传 dds/light_updates）同负载：mixed **4.75–5.32ms** / body **4.00–6.32ms** | 分型路径：mixed **3.85–4.40ms** / body **3.16–3.60ms** | 两轮均更快（mixed −17%/−19%），且两者**数据/根一致**（smoke E3） |
| L1 **不牺牲正确性** | 误把既有 id 声明为 add | 抛 `sqlite3.IntegrityError`（不静默覆盖） | smoke `typed_add_fail_closed` |
| 路由索引承重 | `DROP idx_router_anchor` → `SCAN path_router`，100 删 = **947.64ms** | 建回索引 → **0.19ms** | `non_tautological=true` |
| 散布池（D-T1） | 连续池会把 100 次变更压在相邻页 → 乐观 3.3–4.7ms | 本脚本 **`(j*7919)%n` 散布池**，首/末位置 `0,560,741,922,1482,1663 … 99457,99638,99819` | 不作连续池绿证 |
| MMR peaks-only | 全层等价 20k×2×32B = 1.28MB | peaks **160B**（ratio 8000×），`root == naive RFC 6962` | jsonschema 之外的独立参考 |

### 10.4 1e6 预期与风险（本轮未跑；归探针/核验）

- **结构性变化**：S=8→4 使一次 Δ 的提交数从 **9（8 片+router）降到 5（4 片+router）**；L1 省掉 80 次 `_existing` 随机页查；L2 每片页缓存 8→16MB（片更大、命中更差，属对冲）。
- **预期**：mixed@1e6 应从 7.46–9.98ms 明显下降（body 在 1e5 已 −50%，mixed −17%），但**必须由探针持锁单跑确认**；本叶**不**声明 1e6 达标。
- **风险**：① S=4 使单片更大（1e6/4 = 250k 行/片），点查 b-tree 更深（1e5 已观测 13→22µs，仍 ≤100µs）；② 跨片证据面收窄（C-AD-2 的「跨片聚合」仍由 `range_query` 覆盖，smoke 全绿）；③ 页缓存 4×16MB = 64MB 上界与旧 8×8MB 持平，RSS 预期 127–132MB 量级（D3+R1 已测）。
- **1e6 必测项**：mixed（散布池，50m+30a+20d，≥8 跑 median）、RSS 三阶段、build、cold reopen、query/segment、`root == naive`。

### 10.5 本轮 smoke / 写面自证

- `LEAF1_SMOKE.py` → **exit 0**，`checks=42 / passed=41 / failed=0 / undecidable=1`（`validate=True` 正确性成本单列）；新增 `sharded.typed_matches_generic`（分型 vs 通用：`processed`、行数、**root**、抽样数据全等）与 `sharded.typed_add_fail_closed`。
- 写：`modules/模块0_核适配层/u0_anchor_index.py`、`impl/wp03/{LEAF1_SMOKE.py, LEAF1_PERF.py, LEAF1_PERF_RESULT.json, LEAF1_REPORT.md}`。
- **零写**：`u0_injection_formatter.py`、`u0_anchor_d2.py`、`landing/GL_B/WP03/**`、`impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、根 `AGENTS.md`、`current-note.md`；未跑 dev/live、未重启共享核/桥、未 pip/联网；脚本无窗 + 代码级墙 + finally 清理。

---

## 11. O1/O2/O3 优化轮（2026-11-15；原门 5ms/200MB 保持；本叶只测 1e5）

> 人类方向：一轮定胜负。依据 `CLOSEOUT §2`：delete 随机页主导（3.6–4.1ms/20），S=4 时 16MB 仅覆盖 ~26%，S=8 覆盖 ~64%。

### 11.1 改动与行范围（`u0_anchor_index.py`）

| 项 | 落点 | 内容 |
|---|---|---|
| **O1** 回 S=8 | `SHARD_COUNT_DEFAULT:86` | 4 → **8**（撤销 L3；`shards=1` 仍可用，smoke `single_shard.*` 全绿） |
| **O2** 批内排序 | `SORT_WRITE_BATCHES:790`、`_ordered_rows:803`、`_ordered_ids:812`、`_insert_batch:1149`、`_light_update_batch:1173`、`_upsert_batch:1082`、`_delete_batch:1193` | 每片批内的 **SQL 参数表**按 `anchor_id` 升序（INSERT / light UPDATE / full UPDATE / `DELETE ... IN` / router `IN`）；**版本叶仍按输入顺序 append** ⇒ 叶序列与 `root` **逐字节不变**（smoke `sharded.o2_root_invariant` 实测 root_equal=True）。`SORT_WRITE_BATCHES` 为诊断可见常量（默认 True），供 A/B |
| **O3** cache 32MB | 未采用 | 1e5 对照：16MB **3.95ms** vs 32MB **4.18ms**（无收益；1e5 页集已被 16MB 覆盖）。按契约「仅当 1e5 明显更好才改」→ **保留 16MB**；1e6 的 32MB 收益/风险见 §11.4 |

### 11.2 1e5 实测（散布池 `(j*7919)%n`；checkpoint 一次 + warm=2；12 跑）

| 指标 | 本轮（O1+O2，出厂配置 S=8/16MB） | 对照 | 变化 |
|---|---|---|---|
| **mixed**（50 modify + 30 add + 20 delete，散布） | **median 3.95 / 3.97ms**（两轮 12 跑；min 3.65 / 3.47，p90 4.51 / 5.11） | **O2 关**（同 L1 API）：5.16 / 4.34ms（**−23% / −9%**）；**L1 关**（通用 API）：7.00 / 5.81ms（**−44% / −32%**） | **≤5ms ✅（两轮 median 均 <4ms）** |
| body（100 modify） | 5.60ms（4.0–6.7，本轮噪声偏高；另一轮 4.11/3.60） | 通用 API 7.07ms（4.8–7.6） | −21%（另一轮 −10%~−50%） |
| build | **2.47s** | — | ✅ |
| query_anchor | 23.5µs（p95 40.6；另一轮 14.3–16.8µs） | — | ≤100µs ✅ |
| `build_segment` k=100 hot | **0.45ms**（另一轮 0.34/0.56） | — | ✅ |
| RSS | 开库前 27.7 / build 峰 **76.4** / Δ 峰 76.6 / query 后 77.4MB | — | 1e5 记录（门在 1e6） |
| cold reopen | **0.02s**，`root_stable=true` | — | ✅ |
| peaks 常驻 | **1952B** | — | O(log n) ✅ |
| `cache_size` 回读 | **−16384**（16MB） | 32MB 对照 −32768 | O3 未采用 |
| `EXPLAIN` | 路由删 `idx_router_anchor`；anchor 删/改/批查 `sqlite_autoindex_anchors_1`；无 SCAN | — | ✅ |

### 11.3 红先证 / 消融（器械自检）

| 判据 | RED（反事实） | GREEN | 结论 |
|---|---|---|---|
| **O2 承重** | `SORT_WRITE_BATCHES=False`（同一 L1 API、同一池）：mixed **5.16 / 4.34ms**（两轮） | 排序开：**3.95 / 3.97ms** | `−23% / −9%`（两轮均为正收益），非恒真（同一代码开关切换） |
| **O2 不改变语义** | 若排序影响了叶序，root 会变 | `sharded.o2_root_invariant`：on/off 两库 `root_hash` 相同、`processed` 相同、行数相同、删除生效 | root 不变 ✅ |
| **L1 承重** | 通用 API（无 `adds/light_updates`）：mixed 7.00ms / body 7.07ms | 分型：3.95 / 5.60ms | −44% / −21% |
| **L1 正确性** | 误标 add（既有 id） | `sqlite3.IntegrityError`（fail-closed） | ✅ |
| **router 索引** | `DROP idx_router_anchor` → `SCAN path_router`，100 删 **1029.06ms** | 建回 → **0.26ms** | `non_tautological=true` |
| **散布池**（D-T1） | 连续 id 会落在相邻页（乐观） | 本脚本 `(j*7919)%n`，首/末 `0,560,741,922,1482,1663 … ` | 不作连续池绿证 |
| 器械自检 | — | `processed==len(rows)+len(del)`、`segment_items==k`、行数断言、checkpoint 口径（一次） | ✅ |

### 11.4 1e6 预期与风险（本轮未跑；归探针/核验持锁单跑）

- **结构**：S=8 → 125k 行/片（16MB 覆盖 ~64%，CLOSEOUT 实测）；O2 把每片的 SQL 页访问从随机变单调（delete 随机页是主因：3.6–4.1ms/20）。
- **预期**：mixed@1e6 从 8.15–10.0ms 降到 ~4–5ms 区间（1e5 已 −23%，1e6 的页缺失更多、排序收益应更大）；**本叶不声明 1e6 达标**。
- **O3 备选（未启用）**：若 1e6 仍贴门，`cache_size=-32768`（8×32MB 上界）预计命中率 ~100%，CLOSEOUT 估计 RSS 170–190MB（<200 但需实测）；1e5 无收益，故本轮不改。**启用条件**：1e6 持锁实测 + RSS 实测 <200MB。
- **风险**：① 提交数 5→9（S=8）——但每次提交的页集更小；② 1e6 RSS 需复测（peaks-only 使 MMR 仅 ~2KB，主项是 SQLite 页缓存 ≤128MB 上界 + 读缓存 8MB + 解释器）；③ query 在 S=8 下 b-tree 更浅（1e5 已回到 14–23µs）。

### 11.5 本轮 smoke / 写面自证

- `LEAF1_SMOKE.py` → **exit 0**，`checks=43 / passed=42 / failed=0 / undecidable=1`（`validate=True` 成本单列）；新增 `sharded.o2_root_invariant`，并把 `segment.k100` 的 hot/validated 对拍改为**固定 `generated_at`**（消除跨秒抖动，D-T2 夹具修正）。
- 写：`modules/模块0_核适配层/u0_anchor_index.py`、`impl/wp03/{LEAF1_SMOKE.py, LEAF1_PERF.py, LEAF1_PERF_RESULT.json, LEAF1_REPORT.md}`。
- **零写**：`u0_injection_formatter.py`、`u0_anchor_d2.py`、`impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`、`landing/GL_B/WP03/**`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、根 `AGENTS.md`、`current-note.md`；未跑 1e6、未跑 dev/live、未重启共享核/桥、未 pip/联网；脚本无窗 + 代码级墙 + finally 清理。

---

## 12. Soft delete / tombstone + 全局 delete 预排序（2026-11-15；仅 1e5；不跑 1e6）

> 人类方向：先用技术手段真降 Δ。软删为 **feature flag（默认关）**；本轮只做 1e5 迭代，**未跑 1e6**（等新门并入后由探针/核验持锁单跑）。

### 12.1 机制与行范围（`u0_anchor_index.py`）

| 项 | 落点 | 内容 |
|---|---|---|
| 开关 | `SOFT_DELETE_ENV:92`、`soft_delete_enabled():101` | `ANCHOR_INDEX_SOFT_DELETE` ∈ {1,true,on,yes}；**默认关 = 物理删除原语义**；调用时读取（同一进程可 A/B） |
| 列 + 迁移 | `_open_shard:878` | `anchors(... deleted INTEGER NOT NULL DEFAULT 0)`；旧库 `ALTER TABLE ... ADD COLUMN`（`PRAGMA table_info` 幂等） |
| 软删写 | `_delete_batch:1250` | flag on：`UPDATE anchors SET deleted=1, updated_at=? WHERE deleted=0 AND anchor_id IN (...)`（**不删 anchors / path_router**）；flag off：原 `DELETE` + router 删除。两模式**每请求 id 都 append 一个墓碑叶** ⇒ 叶序列/`root` 对同一请求相同 |
| 读过滤 | `get_anchor:1446`、`get_path`（经 get_anchor）、`range_query:1472`、`rows():1502`（新增）、`__len__`（`_counts`）、`manifest().rows/max_anchor:1534` | 一律 `deleted = 0`；`get_path` 命中 router 后由 `get_anchor` 过滤 → 墓碑返回 `None` |
| 复活 | `_existing:1068`（多返回 `deleted`）、`_upsert_batch:1101` | 已墓碑的 id 走 **full UPDATE + `deleted = 0`** 并 `_counts += 1`（不是 INSERT，避免 PK 冲突）；路由重新注册 |
| 全局 delete 预排序 | `SORT_DELETE_GLOBAL:810`、`apply_changes:1422` | 分片前按 `(shard_id, anchor_id)` 排序；每片 chunk 内再按 `anchor_id`（O2）。只改语句顺序 ⇒ `processed`/结果集/`root` 不变 |
| compaction | **不做** | 残差 `R-WP03-COMPACT`（物理清除墓碑 + MMR 历史处理留后续） |

`processed == len(rows)+len(deleted)` 不变；not_ready/truncation 不变；`MemoryIndex` 保持物理删除（内存缓存，无持久墓碑）。

### 12.2 1e5 实测（散布池；checkpoint(TRUNCATE) 一次 + warm=2；12 跑；S=8 / cache 16MB）

> 四轮独立复测（宿主机有其它会话，跨轮波动 ±20%；下表给两轮代表值 + 全轮区间）。

| 指标 | soft **关**（物理删除，现行默认） | soft **开**（tombstone） | 变化 |
|---|---|---|---|
| **delete-only 100** | **6.14 / 7.48 / 6.35 / 6.63ms**（min 4.96） | **3.67 / 2.59 / 2.76 / 2.52ms**（min 1.94） | **−40% ~ −65%（主项）** |
| **mixed**（50m+30a+20d） | 4.57–7.06ms（各轮 5.37/4.57/5.19/7.06） | 4.79–6.70ms（4.79/5.70/6.23/6.70） | **无稳定收益**（mixed 80% 是 update+add，软删不覆盖） |
| update-only 100 | 4.15–6.47ms | 4.39–7.79ms | 噪声内（同一代码路径） |
| add-only 100 | 4.41–6.42ms | 4.71–7.36ms | 噪声内 |
| RSS raw（build 峰 / Δ 后） | 75.4 / 76.5MB | 76.6 / 78.0MB | 墓碑行 +约 1.5MB（1e5） |
| RSS **`shrink_memory` 后** | **41.1–42.1MB** | **42.4–42.9MB** | 页缓存可释放，二者接近 |
| query_anchor | 17.9–26.6µs | 18.2–26.4µs | 不回归（`deleted=0` 走 PK/idx_scope 前缀） |
| `build_segment` k=100 hot | 0.36–0.40ms | 0.36–0.57ms | 不回归 |
| `len()` / `rows_after` | 99140–100140 | 同值（**逐值一致**） | 软删 live 计数与物理删除等价（强一致信号） |

### 12.3 红先证 / 消融（器械自检）

| 判据 | RED（反事实） | GREEN | 结论 |
|---|---|---|---|
| **软删 vs 物理删** | 同一负载、同一阶段序列的物理删除：delete100 **6.14–7.48ms** | 软删：**2.52–3.67ms** | **−40%~−65%**，`non_tautological`（同轮对照） |
| **墓碑过滤** | `assert get_anchor(deleted_id) is not None`（smoke `red_tombstone_visible`）→ **AssertionError** | `assert get_anchor(...) is None` 通过 | smoke `soft.tombstone_filter_non_tautological=true`；同时断言 `get_path None`、`len`/`manifest.rows`/`range_query`/`rows` 均不含、物理行 `deleted=1`、router 映射保留 |
| **复活** | 若复活走 INSERT → PK 冲突 | upsert 后 `get_anchor` 恢复且 `len` 回补 | smoke `soft.resurrect_on_upsert` |
| **删除排序**（interleaved A/B，消除阶段顺序偏差） | `SORT_WRITE_BATCHES=False + SORT_DELETE_GLOBAL=False`：delete100 **5.93ms**（物理）/ **3.52ms**（软删） | 排序开：**6.14ms / 3.67ms** | **1e5 无显著差异**（≤900/chunk 的 O2 排序已提供单调页走查；16MB 页缓存覆盖 1e5 片）。如实记录，不作绿证 |
| **router 索引** | drop `idx_router_anchor` → `SCAN` | 建回 | 867.90ms vs **0.28ms**（`non_tautological=true`） |
| 器械自检 | — | `take()` 池耗尽即 `AssertionError`（本轮曾真的触发并修正池尺寸，避免「空批=0ms」假绿）；`processed`/`len`/`rows_after`/`segment_items` 断言；RSS 采样；temp 清理 | ✅ |

### 12.4 结论（不宣称达标，停手等新门）

- **软删确实真降 delete**：delete-only 100 从 **6.1–7.5ms → 2.5–3.7ms（−40%~−65%）**，这是 CLOSEOUT 指认的「delete 随机页主导」项（1e6 时 delete 100 = 17.97–20.50ms）。
- **1e5 mixed 未显示稳定 ≤5ms**：mixed 的 50% update + 30% add 不受软删影响，跨轮 4.79–6.70ms（min 3.93），与物理删除 4.57–7.06ms 在噪声内交叠。
- 依据指令「soft-on 1e5 mixed 仍 >5ms → 停手报告、不跑 1e6」：本轮**不跑 1e6**，**不宣称 1e6 达标**。
- **1e6 预期（未实测，仅供裁决）**：软删把 delete 从「删行 + 删 router（2 棵 b-tree + 随机页）」降为「单表单列 UPDATE（PK 定位）」，按 1e5 的 −40%~−65% 外推，mixed@1e6（delete 占比 20%，但单项占比最高）有实质下降；仍需探针在新门并入后持锁实测 + RSS<200MB 同时确认（软删会保留墓碑行：1e6 全量软删的额外行数取决于删除量，本轮 1e5 增 ~1.5MB）。

### 12.5 本轮 smoke / 写面自证

- `LEAF1_SMOKE.py`：**flag 关 / 开两种模式各跑一遍均 exit 0**（`checks=46 / passed=45 / failed=0 / undecidable=1`，`validate=True` 成本单列）；新增 `soft.delete_hides_row`、`soft.tombstone_filter_non_tautological`、`soft.resurrect_on_upsert`。
- 写：`modules/模块0_核适配层/u0_anchor_index.py`、`impl/wp03/{LEAF1_SMOKE.py, LEAF1_PERF.py, LEAF1_PERF_RESULT.json, LEAF1_REPORT.md}`。
- **零写**：`u0_injection_formatter.py`、`u0_anchor_d2.py`、`impl/wp03/{probe*,build*,artifacts,evidence,verify}/**`、`landing/GL_B/WP03/**`、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、根 `AGENTS.md`、`current-note.md`；**未跑 1e6**、未跑 dev/live、未重启共享核/桥、未 pip/联网；脚本无窗 + 代码级墙 + finally 清理。
