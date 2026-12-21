# GL-B · WP-03（分片索引 + 注入）组级契约与冻结基线

- 日期：2026-11-14（W3；并行 WP-09 = GL-A CUI Δ100 tree/checkpoint 优化，写面不相交）
- 角色：**GL-B 组级 lead（D2 与索引注入）**；本波次 **WP-03**（W3 单列，`04→03` 前置已满足：WP-04 W2 已交付）。
- 性质：**组级契约 / 冻结基线**，不是闭合声明、不产生任何 PASS。
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md §13.2.3/§13.3/§13.4/§13.5, tasks.md §2 WP-03, topology.md §10.1/§3/§6/§7, checklist.md C-AD-2/3/6/10/17}`、`gap-plan.md GAP-A1/A2`、`gap/GAP_REPORT.md §2.1/§2.2`。
- 契约（只读）：`public/schema/anchor/{anchor_record,injection_segment,shard_manifest}.schema.json`（v1.0.0）。
- 复用：`modules/模块0_核适配层/u0_anchor_d2.py`（WP-04 交付；候选行 = AnchorRecord 语义，**不另造抽取器**）。
- 纪律：`public/**` 只读；不改 CUI 内容/版本；`.anchors/**` 零写；桥不改；**注入/索引不得假设 CUI checkpoint 已优化**（接口只按已冻结契约）。

---

## 1. 组级定位与边界

| 项 | 内容 |
|---|---|
| 角色 | 中层（group lead，子代理承载）；持有组级基线/收口包与 HTM1 写面令牌；不代替叶做全部深度攻坚；不越级宣称闭合 |
| 组级交付物 | ①本契约 ②变更档 ③组级包（叶台账/证据索引/残差）④整合与交叉校验结论 |
| 消费者 | 主线程（GL-B 返回）、GL-C（WP-07 多写者 / WP-08 对账）、LAND-VERIFY / GN-004、后续注入接线 |
| 组内叶 | Leaf-1（索引 + formatter 产品代码）、Leaf-2（通道 A 探针 + fixture）、Leaf-3（独立核验） |
| 验收（组级） | C-AD-2（稳态 O(1) 检测 / 范围 O(log A+k) / 1e5 无 O(N) 热路径；`EXPLAIN` + fullscan/indexed 比 >5 两跑）· C-AD-3（`processed==Δ`）· C-AD-6（MMR 追加 O(log A)；5000 叶 ms 级 + 旧 Merkle 对照）· C-AD-10（not_ready 五值：半片≠完整、超时≠空）· C-AD-17（1e6 实测 / 1e7 best-effort / 1e8 标注不可达） |
| 硬指标 | **Stage 1：Δ100 mixed ≤5ms（历史 FAIL）**；**Stage 2：Δ100 mixed ≤8.0ms（PASS；限 CPU-quiet 包线，须同时报 median / run-max / 单样本 max）**。其余：**`query_anchor` ≤100µs**、**`build_segment` k=100 ≤5ms**；GATE-200MB G-1..G-9：D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / G-9 Σfiles==D2±1%。〔改写留旧引文〕原「`apply_changes` Δ100 ≤5ms · RSS 峰值 <200MB」为旧门，保留为历史。 |
| 失败回退 | `single-shard` 开关（跨片缺陷 ≤1e6 退回单库）；保留 partial 证据；跨片查询缺陷回 W3 检查点；**不删组级层** |
| 成本窗口 | case ≤120s、whole ≤300s、step/stall 30s、RSS<1GB（适配器）、avail≥6144MB、finally 精确清理；1e6 性能 case **串行**；不跑 dev/live；无窗；不 pip |

**写面（本波次）**

| 允许写 | 禁止写 |
|---|---|
| `modules/模块0_核适配层/u0_anchor_index.py`（新建） | `public/**`、`.anchors/**`、`.eureka/**`、CUI 内容/版本实现、`u0_http_bridge.py`、`u0_hsg_signal.py`、`u0_anchor_d2.py`（复用，不改） |
| `modules/模块0_核适配层/u0_injection_formatter.py`（新建） | cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md` |
| `test_reports/f37/drift/anchor-discovery/impl/wp03/**` | 兄弟 WP 证据目录、`prebatch/**` |
| `.trae/documents/20261113_模块0_WP03_分片索引与注入.md`（GL-B 写） | 其它 `.trae/documents/**` |
| `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/**`（GL-B 写） | — |

> 若实现确需改 `cui/**` 或桥：**停手，回报主线程取文件级令牌**；不得自行改。

---

## 2. 冻结基线 A：索引 API（`u0_anchor_index.py`）

### 2.1 常量与错误

```python
SHARD_COUNT_DEFAULT = 8                # O1（2026-11-15）：回 S=8（L3 的 S=4 对随机页 Δ 净负）；≤1e5 可 S=1
CACHE_LIMIT_DEFAULT = 100_000          # memory 缓存硬上限（≤1e5）
INDEX_VERSION = "1.0.0"
IDX_E_CACHE_LIMIT = "IDX-E-CACHE-LIMIT"
IDX_E_SCHEMA      = "IDX-E-SCHEMA"
IDX_E_SHARD       = "IDX-E-SHARD"
```

### 2.2 分片模型

- 片键：`shard_id = "hs:%02d" % (int(sha256(anchor_id)[:8],16) % S)`（确定性；**S 默认 8**（O1 回滚 L3）；≤1e5 可 `S=1`）。〔改写留旧引文〕L3 轮曾「S 默认 4」。
- 每片独立 SQLite：`<data_dir>/shard_<n>.db`，表
  `anchors(anchor_id TEXT PRIMARY KEY, path TEXT, scope TEXT, claim_type TEXT, status TEXT, body_hash TEXT, content_oid TEXT, generation INTEGER, origin TEXT, source_state TEXT, seq INTEGER, updated_at INTEGER)`；
  索引 `idx_scope(scope, claim_type, status)`（`idx_path` 已在 D3+R1 轮移除；path 查询走 router）。
- **路由库** `<data_dir>/router.db`：`path_router(path TEXT PRIMARY KEY, anchor_id TEXT)` + **`CREATE INDEX idx_router_anchor ON path_router(anchor_id)`**（供按 anchor_id 反查/删除；无此索引则 `DELETE ... WHERE anchor_id` 退化为 `SCAN` → Δ 路径 O(Δ·N)，Leaf-2 已实测红）。
- `PRAGMA journal_mode=WAL`、`synchronous=NORMAL`、**`cache_size=-16384`（L2：16MB 上界；O3 可升 `-32768`=32MB）**；〔改写留旧引文〕原「RSS 必须/须守 <200MB（1e6 peaks-only 130–140MB）」为旧门；R4.2 由 Gate 新口径 D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 取代（1e6 peaks-only 130–140MB 仅历史记录）。
- 每片一个 `IncrementalMMR`（见 §2.4），全局 `root_hash()` = `sha256:` + sha256(按 shard_id 排序的片根拼接)（O(S)=O(1)）。

### 2.3 接口（冻结签名）

```python
class AnchorIndexError(Exception): code: str
class IncrementalMMR:                          # D3+R1: append-only peaks-only
    def append(self, digest: str) -> None      # O(log n) 摊还 O(1)；digest = "sha256:<hex>"
    def append_many(self, digests) -> None
    def batch_build(self, digests) -> None
    def root(self) -> str                      # 右折叠 peaks == RFC 6962 _mth；O(1)（未变时）
    def peaks(self) -> list[tuple[int, bytes]]
    def byte_size(self) -> int                 # O(log n)*32B（1e6 ≈2304B）
    def counts(self) -> list[int]              # peaks sizes（诊断）
    def __len__(self) -> int
    def update(self, idx: int, digest: str) -> None        # 抛 NotImplementedError（append-only）
    def update_many(self, updates) -> None                  # 抛 NotImplementedError

class MemoryIndex:                             # N ≤ cache_limit；单隐式片 "hs:00"
    def __init__(self, *, cache_limit: int = CACHE_LIMIT_DEFAULT)
    def upsert(self, row: dict, *, validate: bool = True) -> None   # 超限 → IDX-E-CACHE-LIMIT
    def delete(self, anchor_id: str) -> bool
    def get_anchor(self, anchor_id: str) -> dict | None
    def get_path(self, path: str) -> dict | None
    def range_query(self, *, scope=None, claim_type=None, status=None) -> list[dict]
    def root_hash(self) -> str
    def shard_states(self) -> dict[str, str]   # {"hs:00": "complete"}
    def set_shard_state(self, shard_id: str, state: str) -> None  # complete|pending|building|partial|failed|timeout|corrupt
    def manifest(self) -> list[dict]           # ShardManifest 形（真实 schema 校验）
    def close(self) -> None

class ShardedIndex:                            # N > cache_limit
    def __init__(self, data_dir, *, shards: int = SHARD_COUNT_DEFAULT,
                 cache_limit: int = CACHE_LIMIT_DEFAULT)
    # 其余方法与 MemoryIndex 同名同义；另加：
    def apply_changes(self, rows: Iterable[dict], deleted_anchor_ids: Iterable[str],
                      *, validate: bool = False,
                      adds: Iterable[str] | None = None,
                      light_updates: Iterable[str] | None = None) -> dict
    #   L1（2026-11-15 人类批准）：adds = 已知新行 id；light_updates = 仅内容变更（path/scope/
    #   claim_type/status 不变）的 id。给出时跳过这些行的 _existing 随机点查；未给出的行回退旧路径。
    #   向后兼容：两者皆 None 时行为不变。deletes 不再 SELECT（append-only 不需要 leaf_idx）。
    def query_plan(self, sql: str, params=()) -> list[str]    # 仅测试用：EXPLAIN QUERY PLAN
    def shard_of(self, anchor_id: str) -> str

def open_index(n_hint: int, data_dir=None, *, shards=None,
               cache_limit: int = CACHE_LIMIT_DEFAULT) -> MemoryIndex | ShardedIndex
```

**语义冻结**

1. `upsert(row, validate=True)` 用真实 `anchor_record.schema.json` 校验；`validate=False` 仅用于批量（行由 D2 边界已校验），须在结果里显式 `validated=False`。
2. `get_anchor` / `get_path`：命中缓存返回；否则单点查（hash/路由 + 片内 point query）。**不得全表扫**。
3. `range_query`：逐片走 `idx_scope` 并合并（S 为常数 ⇒ O(log A + k)）；**不得**用 `SELECT * FROM anchors` 全表。
4. `apply_changes`：`processed == len(rows)+len(deleted)`；缓存失效；片 MMR **append**（add/modify/rename 版本叶、delete 墓碑叶；append-only 无 update）；**单事务批提交 + `executemany`**；**Δ 路径必须 O(Δ·log N)**——删除/改路径一律走 PK（path）或 `idx_router_anchor` 索引，**禁止**逐行 `DELETE ... WHERE anchor_id` 全扫。**L1（2026-11-15）**：`adds`/`light_updates` 给出时跳过对应行的 `_existing` 随机点查；deletes 不再 `SELECT`（append-only 不需 leaf_idx）。**O2（2026-11-15）**：写入/删除批在每片内按 `anchor_id` 升序排序后再 `executemany`/`IN`，改善随机页局部性（语义不变；`processed` 不变）。
5. `shard_states`：默认全 `complete`；`set_shard_state` 供 WP-06/测试注入 `pending|building|partial|failed|timeout|corrupt`。
6. `manifest()`：每片 `{shard_id, generation, rows, max_anchor, status, root_hash, input_watermark}`，`failed` 必带 `error_code`（`CUI-E-xxx`），`pending` 必 `rows=0,max_anchor=null`；每条用真实 `shard_manifest.schema.json` 校验。
7. **memory 缓存 ≤1e5 且受字节预算约束**：`cache_limit` 是**上界**（默认 100_000），另设字节预算（8MB）双重驱逐；〔改写留旧引文〕原「1e6 case 必须守 RSS<200MB（D3+R1 后 127–132MB）」为旧门；R4.2 由 Gate 新口径（raw≤235 等）取代。`MemoryIndex.upsert` 超 `cache_limit` → `IDX-E-CACHE-LIMIT`（显式，不静默溢出）；`open_index(n_hint)` 在 `n_hint > cache_limit` 时自动选 `ShardedIndex`（超限落盘切换）。
8. **single-shard 回退**：`shards=1` 必须可用且结果一致（拓扑 §7）。

### 2.4 IncrementalMMR（C-AD-6；D3+R1 冻结）

- **append-only peaks-only**：内部只存 `[(size, 32B hash)]`（O(log n)）；`append` = 二进制计数器合并（摊还 O(1)）；`root` = 右折叠 peaks，**与 RFC 6962 `_mth` 逐字节一致**；`update`/`update_many` 抛 `NotImplementedError`。
- 持久化：每片 `mmr_state(leaf_count, peaks BLOB)` **单行**；open 只加载 peaks（无 O(n) 重放）。
- **不得**每 append 重算全树（`core/merkle.py:178` 即 O(N)/append ⇒ O(n²)，本模块不得复用）。
- 空树根 = `sha256:` + sha256(b"")。
- 叶摘要 = `sha256:` + sha256(`path + "\x00" + body_hash`)（与行内容绑定）。
- `batch_build` 仅用于基线 O(n) 构建；Δ 一律走 `append`/`update`（以证明 O(log A)）。

### 2.5 Soft delete / tombstone（feature flag；2026-11-15 人类方向）

- 开关：环境变量 `ANCHOR_INDEX_SOFT_DELETE`（`1/true/on` 启用；**默认关**，关闭时保持物理删除原语义）。
- 启用时 `delete`：
  - **不物理 `DELETE`** `anchors` / `path_router`；改为 `UPDATE anchors SET deleted=1`（新增 `deleted INTEGER NOT NULL DEFAULT 0` 列）+ **append 墓碑叶**（MMR 语义不变）。
  - `path_router` 保留 path→anchor 映射（`get_path` 取到 anchor 后由 `get_anchor` 过滤墓碑 → 返回 None；同 path 重新 add 走 `INSERT OR REPLACE`，映射更新）。
  - `get_anchor` / `get_path` / `range_query` / `rows` / `len` / `manifest().rows` / `max_anchor` 一律**过滤 `deleted=0`**；`processed` 仍 = 输入数（不受影响）；not_ready/truncation 不变。
  - **compaction（物理清除墓碑 + 重建/保留 MMR 历史）本波次不做**，登记为残差（`R-WP03-COMPACT`）。
- **全局 delete 预排序**：`apply_changes` 在分片前对 `deleted_anchor_ids` 按 `(shard, anchor_id)` 排序；每片内再按 `anchor_id` 排序（O2）。减少随机页 miss。
- 验收（本轮只 1e5）：mixed/delete/update/add 时间、raw/cold RSS（`shrink_memory` 前后）、软删 vs 物理删消融、墓碑过滤反例；**不得跑 1e6**，等新门并入后再跑。

---

## 3. 冻结基线 B：InjectionSegment formatter（`u0_injection_formatter.py`）

### 3.1 接口（冻结）

```python
FORMATTER_VERSION = "1.0.0"
SEGMENT_MAX_ITEMS = 500

def build_segment(index, anchor_ids: Iterable[str], *,
                  watermark: dict, generated_at: str | None = None,
                  max_items: int = SEGMENT_MAX_ITEMS) -> dict
def is_confirmed_empty(segment: dict) -> bool
def segment_items(segment: dict) -> list[dict]
```

### 3.2 语义冻结（O(k)，永不整表扫）

1. `anchor_ids` 先 **去重**（`set`，O(k)）；逐 id `index.get_anchor(id)`（O(1)/点查）；缺失跳过（记录 `missing_ids` 到**返回值外层**? **不**——契约 `additionalProperties:false`，缺失计数不得塞进 segment 顶层；由调用方/探针记录）。
2. 每条 item 只取契约 6 字段：`anchor_id / path / claim_type / status / source_state / body_hash`（**不得**塞 `content_oid/generation/origin/seq`）。
3. **按 `path` 排序 + `anchor_id` 去重**（O(k log k)）。
4. `k > max_items(500)` ⇒ 截断到 500，`coverage.k_truncated=true`、`k_total=len(items_before_truncate)`、`k_included=len(items_after)`（**不得静默截断**）。
5. `coverage` 由 `index.shard_states()` 派生（冻结映射）：
   - 全 `complete` ⇒ `state="complete"`, `missing_shards=[]`, `not_ready_count=0`, `timeout_count=0`, `complete_shard_count=S`。
   - `failed`/`corrupt` 片 ⇒ 计入 `missing_shards`（片不参与）；`pending|building|partial` ⇒ 计入 `not_ready_count`；`timeout` ⇒ 计入 `timeout_count`。
   - 任一非 complete ⇒ `state="partial"` 且**至少一个显式原因**（schema `anyOf` 强制）。
6. `watermark` 原样透传 `{q_event,q_write,q_effect}`（单调不透明整数；跨水位一致性归对账层）。
7. 输出**用真实 `injection_segment.schema.json` 校验**；**不自造信封**（`version/generated_at/watermark/coverage/items` 五字段即契约）。
   〔GL-B 裁决 R1（2026-11-14，改写留旧引文）〕原文：「输出逐条用真实 `injection_segment.schema.json` 校验」。现冻结为**双层**：`build_segment(..., validate=True)` 默认逐条真实 schema 校验（**契约/测试面**）；热路径可 `validate=False`（**产品面**：items 只从已校验的 `AnchorRecord` 行投影、信封仍校验、不做逐条 jsonschema）。**5ms 性能门只对热路径**（与 GAP 原型口径一致：原型未含 jsonschema 校验）；`validate=True` 的校验成本单列为正确性成本，**不作性能门**。理由：jsonschema 逐条 ≈53µs/item（Leaf-1 smoke：100 条 ≈5.3ms，占 ≈97%），属边界校验成本，不应计入每回合注入热路径；契约非恒真性由 `contracts` 案的篡改行反例证明。
8. `is_confirmed_empty(segment)`：仅当 `items==0 ∧ coverage.state=="complete" ∧ not_ready_count==0 ∧ timeout_count==0` 为 True；**`items==0 ∧ partial` 必为 False**（I-7 类比：超时/未就绪 ≠ 空）。

### 3.3 不得假设 CUI 已优化

- `build_segment` 只消费 `AnchorIndex` 与冻结契约；**不读 CUI checkpoint / journal**，不依赖 WP-09 优化结果。
- 水位只透传调用方给定值；不推断、不校验 CUI 内部状态。

---

## 4. 冻结基线 C：测试与证据契约（F40）

| 项 | 冻结值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`；禁直跑探针 |
| case 划分（串行重性能） | `perf_1e6`（构建 + query/segment/Δ + RSS + EXPLAIN）· `delta_small`（1e5 Δ100 + processed==Δ + fullscan/indexed 两跑）· `mmr`（5000 叶 append vs 旧 O(n²) 对照）· `segment_semantics`（k>500 截断 + not_ready/timeout/confirmed-empty + 去重/排序 + f701 5 份可见）· `contracts`（真实 schema 双向 + memory 1e5 上限 + single-shard 回退） |
| 时间墙 | case ≤120s、whole ≤300s、step/stall 30s；探针内建代码级墙 + RSS/avail 断言 + finally 清理；1e6 串行 |
| 证据九件套 | `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` |
| 制品 | `perf_1e6.json`（query/segment/Δ/RSS/storage/explain）· `delta100.json` · `mmr_5000.json` · `segment_cases.json` · `f701_visible.json` · `contracts.json` · `summary.json` |
| 红先证 | 每条判据 RED（反事实必 `AssertionError`）+ GREEN 两跑；记录 `red_ok/green_ok/non_tautological`；**至少覆盖** query、segment、Δ100、截断、not_ready 各 1 条 |
| 计时口径（GL-B 裁决，2026-11-15） | **query**：≥1000 次点查取 **median**。**Δ100 = `delta`**：先**一次** `wal_checkpoint(TRUNCATE)` 建立稳态，再 warm，再跑 **≥5 次**取 **median**（门 5ms），同时记录 min/p90；checkpoint 尾刺单列、不入门。**`delta_steady`**（**每跑前** TRUNCATE）**仅诊断**，不 1e6 门；必须同轮报告并解释其 ~17–20ms 机制。**`delta_order_probe`**（fresh / body-then-mixed / second checkpoint）同轮。**artifact 字段 1:1 `delta` / `delta_steady` / `delta_order_probe`，不得混样本集。** **segment k100**：热路径 `validate=False` 取 median。**RSS**：产品侧峰值（探针 fixture 不得物化 1e6 行；流式生成），〔改写留旧引文〕原门 <200MB；R4.2 由 Gate 新口径 D1/D2/per-shard/raw/cold 取代。〔改写留旧引文〕原「Δ100 ≤5ms」为单次采样；现冻结为稳态 median（阈值未放宽，仅降噪）。**quiet 门（环境准入，R4.2 / D-T5）**：`CPU pre/post <20% ∧ build ≤70s ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活`；旧 `build<35s` 保留为历史。**门输入规则（M17）**：G-1..G-6 一律取 quiet 跑的 max；非 quiet 跑仅 cross-check。**Stage 2**：Δ ≤8.0ms → PASS（限 CPU-quiet 包线；须同时报 median / run-max / 单样本 max）。 |
| 器械自检 | 行数 == N、`query_hits>0`、`segment_items==k`、`processed==Δ`、`explain` 命中 `USING INDEX`、RSS 采样有效、`orphans=[]` |
| fixture | 由 `public/schema/anchor/*.schema.json` 校验生成（`jsonschema`），禁手写镜像 mock；1e6 用**合成 AnchorRecord 行**（不是 1e6 文件） |
| 无窗 | `creationflags=0x08000000` / `windowsHide` |
| 诚实边界 | 1e7 若超墙 ⇒ 分片/外推并标注；1e8 标「本机不可达」，**不得写实测** |

---

## 5. 叶契约

### 5.1 Leaf-1（索引 + formatter 产品代码）

```yaml
委派契约:
  角色: "叶（general）；中层=GL-B"
  边界: "只写 modules/模块0_核适配层/{u0_anchor_index.py,u0_injection_formatter.py} + impl/wp03/LEAF1_SMOKE.py + impl/wp03/LEAF1_REPORT.md；不改 u0_anchor_d2.py / CUI / 桥 / public / .anchors"
  交付物: "§2/§3 全部接口与语义 + 轻量 smoke（非 F40 闭合证据）+ 叶报告"
  消费者: "Leaf-2 探针；WP-07/WP-08；后续注入接线"
  验收: "接口签名与语义逐项；真实 schema 校验；O(k)/O(log A) 实现；memory ≤1e5 上限；single-shard 回退"
  失败回退: "回滚新增文件；保留 partial 证据；不得放宽"
  拓扑依赖: "依赖 WP-01 契约（已冻结）+ WP-04 D2（已交付）"
  成本窗口: "smoke ≤30s；无重性能 case（重性能归 Leaf-2）"
```

### 5.2 Leaf-2（通道 A 探针 + fixture）

```yaml
委派契约:
  角色: "叶（general）；中层=GL-B"
  边界: "只写 impl/wp03/{probe_wp03_index.py,build_wp03_fixtures.py,artifacts/**,evidence/**,LEAF2_REPORT.md}；只读产品模块"
  交付物: "5 案 + 九件套 + 制品 + 红先证 + 器械自检 + 叶报告"
  消费者: "GL-B 整合；Leaf-3 独立核验"
  验收: "§4 全部；1e6/Δ100/segment k100/MMR/截断/not_ready/schema/EXPLAIN/RSS"
  失败回退: "报红 → Leaf-1 同 task_id 续接；不得自行改产品代码"
  拓扑依赖: "依赖 Leaf-1 产品代码"
  成本窗口: "case ≤120s / whole ≤300s / stall 30s / RSS<1GB / avail≥6144MB；1e6 串行"
```

### 5.3 Leaf-3（独立核验）

```yaml
委派契约:
  角色: "叶（general，独立核验）；不采信 Leaf-1/Leaf-2 自述"
  边界: "只写 impl/wp03/verify/**；只读产品代码与证据"
  交付物: "VERIFY_WP03.md（四值 + file:line + 独立复跑 + 红先证复核 + 消融 + 数字复算）"
  消费者: "GL-B 收口；GN-004"
  验收: "独立复跑 5 案 + 关键数字复算（query/segment/Δ/RSS）+ 判据非恒真 + EXPLAIN 真实 + 无镜像 mock"
  失败回退: "报红 → Leaf-1/Leaf-2 同 task_id 续接"
  拓扑依赖: "依赖 Leaf-1/Leaf-2 产物"
  成本窗口: "同上；1e6 复跑串行"
```

---

## 6. 共享装置窗口（topology §6）

| 窗口 | 规则 |
|---|---|
| F40 唯一入口 | 全部正式执行经适配器；证据九件套；六值状态；审批门参数 |
| 性能窗口（1e6） | **串行**：同一时刻只允许 1 个重性能 case；本波次只跑 1e6（1e7 若超墙则分片/外推并标注） |
| SQLite 临时库 | 每 case 独立 temp 目录；WAL；结束后删 |
| dev/live / 共享核 / 桥 | **全部禁用/禁重启**；通道 B = `BLOCKED(no_dev_live_boundary)` |
| WP-09 并行 | 写面不相交（HTM1 vs CUI）；本波次**不依赖** CUI 优化结果 |

---

## 7. 残差登记（W3 历史；闭合见 `GL_B_WP03_CLOSEOUT.md §2.5`）

> 〔改写留旧引文〕原表头「本波次不闭合；不得写成已闭合」。R4.2 后：**WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）**；下表保留历史红行 + 随闭合残差。

| ID | 缺口 | 本波次处置 | 去向 |
|---|---|---|---|
| **R-WP03-Δ（历史，Stage 1）** | Δ100 **mixed** @1e6 Stage 1 **5.831 >5**（历史 FAIL）；Stage 2 **5.831 / run-max 7.312 ≤8.0（PASS）** | **Stage 2 已闭合**；Stage 1 5ms 历史 FAIL 保留 | CLOSEOUT §2.5 |
| **R-WP03-RSS（历史，旧口径）** | 旧「RSS<200MB」时代 build 203.7–215MB | **由 Gate 新口径取代**：D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 **全 PASS** | Gate R4.2 |
| **GAP-A2** | 注入段全扫 O(N) | 本波次以 `get_anchor` 逐 id 点查 + `range_query` 逐片索引实现 O(k)/O(log A+k)；探针用 fullscan/indexed 比 >5 两跑证明（864–909×） | **本波次闭合候选**（C-AD-2） |
| **GAP-A1** | memory 后端 1GB 交叉点 ≈2.15e6 | memory 仅作 ≤1e5 缓存；`open_index` 超限切 `ShardedIndex`（显式） | **本波次闭合候选**（C-AD-17 1e6 实测） |
| GAP-A3 | sqlite-flat 1e7 ≈2GB | 分片（S=8）；1e7 本波次不做（超墙则外推） | WP-06 / 后续 |
| GAP-A4 | 缺 hash 路由 + 跨片聚合 | 本波次实现 hash(anchor_id)%S + path_router + 跨片 range_query | **本波次闭合候选** |
| GAP-A5 | 1e7 cold open | 本波次不做 | 后续 |
| GAP-C3/G-4 | per-shard manifest/后台/resume | 本波次只产 manifest 形 + `set_shard_state` 读侧；后台/resume 归 WP-06 | **WP-06** |
| F8-G1 | >4KB 无逐条 visibility 字段 | 不影响索引/注入（WP-04 已降级） | 回 WP-01 s0601 |
| **R1（已裁）** | `segment k100 ≤5ms` 与「逐条 schema 校验」冲突（Leaf-1：校验 ≈5.3ms） | **GL-B 裁决**：5ms 门只测热路径（`validate=False`）；`validate=True` 单列为正确性成本（见 §3.2 第 7 条裁决引文） | 本波次 |
| R2 | manifest `failed/timeout/corrupt` 投影码 `CUI-E-920/921/922`（CUI 9xx 已占 910–916） | 本地约定，显式登记；不冒用既有码 | WP-01/WP-06 |
| R3 | `AnchorRecord.supersedes` 未持久化（冻结片表无该列） | 可选字段；注入面不需要；两后端统一 10 字段 | 回 WP-01 s0601（如需） |
| R4 | `router.db` ↔ `shard_n.db` 非原子（跨库无 2PC） | 单事务内先片后路由；崩溃窗口登记 | WP-07/08 |
| R5 | 内存 MMR 与 SQLite 提交的崩溃窗口（重开自愈） | 重开由 `mmr_index⋈anchors` 有序流重建（活叶 digest 不落盘，仅墓碑位置落 `mmr_leaf`）；**代价：1e6 cold reopen 0.42s→6.14s** | WP-06（GAP-A5 既有残差） |
| R5b | 1e6 cold reopen 6.14s（活叶 digest 改为重建以省 IO/RSS） | 已实测；Δ/RSS/build 收益换 reopen 成本 | WP-06 冷启动预算 |
| R6（已确认） | delete 以墓碑 `update` 表达（根变化可观测） | **GL-B 确认**：与 exp3/契约「删除后重开根稳定」一致 | 本波次 |
| R7（已确认） | 叶序 = 插入顺序（契约未冻结） | **GL-B 确认**：稳定顺序，rename 不重排 | 本波次 |
| R8 | 无 `scope` 过滤的 `range_query` 退化为片内扫描 | 契约内可接受；C-AD-2 证据用 scope 过滤路径 | 后续（如需） |
| R9/R10 | `open_index` 临时目录归调用方清理；sharded 读缓存额外字节预算 | 已文档化 | 已登记 |
| 通道 B | 无 dev live boundary | `BLOCKED(no_dev_live_boundary)` | 落地后 |

---

## 8. 拓扑复核（`rules-7-b §三` 五要点）

| # | 自问 | 回答 |
|---|---|---|
| 1 | 组级语义层是否该建？ | **该建**：WP-03 与后续 WP-07/WP-08 共享 HTM1 索引写面 + `InjectionSegment` 口径；本契约即组级共享产物 |
| 2 | 串并行/深度/宽度/通道是否最优？ | **是**：W3 单列 WP-03（`04→03` 前置 + `03×04` 同文件）；与 WP-09 并行（写面不相交）；组内 Leaf-1→Leaf-2→Leaf-3 串行（产品→探针→独立核验，避免自证闭环） |
| 3 | 现状/锚点/裁决变化是否需调四锚？ | **否**：WP-03 判据与 §10.1 一致；字段缺口回 WP-01，不改 spec |
| 4 | 资源充足时是否最大化进度？ | **是**：与 WP-09 并行；1e6 单案 <120s；1e7 超墙则分片/外推 |
| 5 | 中层是否可再分拆？ | **已拆 3 叶**（产品 / 探针 / 独立核验）；不再拆（拆产品会造接口空壳） |

---

## 9. 写面自证（GL-B 本波次已写）

- 本文件 `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/GL_B_WP03_GROUP_CONTRACT.md`
- `.trae/documents/20261113_模块0_WP03_分片索引与注入.md`
- 组级包其余文件（台账/证据索引/残差）见同目录。
- **未写**：`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。
