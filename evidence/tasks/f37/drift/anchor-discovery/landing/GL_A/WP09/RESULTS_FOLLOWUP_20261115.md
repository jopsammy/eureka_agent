# GL-A · WP-09 续优化叶（node/cbor/hash/update 构造）· 结果 2026-11-15

> 性质：**叶自检结果**，非闭合声明；**WP-09 仍不可关闭**（Δ100 字面 >50ms）。
> 写面：仅 `cui/cbor.py`、`cui/root/nodes.py`、`cui/root/tree.py`（cbor 未改，见 §1）+ 本目录。
> 未碰 `runtime.py` / `storage.py` / `api.py` / `tests/**` / `public/**` / HTM1 / `.trae/**`。

## 0. 一句话

节点层（Leaf/Internal/Bucket/ShardRoot/ShardVector/RootNode 的 canonical 字节与 hash）改为**单遍直构 + 缓存**，`_update_terminal` 复用未变 entry 的已编码 CBOR（不再重编码）；1e4 Δ100 **checkpoint −16.7%（pack 配置，36.39→30.32ms）/ −7.9%（v3，48.95→45.09ms）**，组件级节点构造 **−42.9%**。同时修好 **v4→v3 回退不自包含**（`NODE_PACK=0` 时把 packed 节点 materialize 回 CAS，重启读回 60/60，pre-fix 为 `CUI-E-202`）。**默认 flag 未改**；当前机器负载下 total 仍 65–67ms；quiet 基线折算 ≈50ms（临界）。

## 1. 改动（file:line）与字节等价

| 文件 | 改动 | MD5 before → after |
|---|---|---|
| `cui/root/nodes.py` | `_ABCMapping`（`_no_float`/`normalize_entry` 去 `typing.Mapping.__instancecheck__`，L6/L74/L272）；`_int_bytes`/`_bytes_value`/`_text_value`/`_hash_list`（join 单次）/`_canonical_map`（L161–L213）；固定键序常量 `_K_*`（L217）；`_leaf_canonical_bytes`+`_cache_leaf`（L343/L360）；`_internal_canonical_bytes`+`_cache_internal`（L370/L399）；`_shard_vector_canonical`+`_cache_shard_vector`（L424/L448）；`Leaf.from_normalized(..., entry_bytes=)` 与 canonical/hash 缓存（L455+）；`Internal.from_children` 32B 快路径 + 缓存（L527+）；`CollisionBucket` 缓存 `_hash`/`_path_bytes`（L681+）；`ShardRoot` 缓存（L807+）；`ShardVector.from_normalized` + 缓存（L893+）；`RootNode.__post_init__` 缓存 canonical、`root_oid` 复用（L1069+） | `E3F7FD71…` → `A2F1462E…` |
| `cui/root/tree.py` | `_write_leaf(..., entry_bytes=None)`（L524）；`_write_shard_vector` 用 `ShardVector.from_normalized`（L604）；`_build_hamt(..., entry_bytes=)`（L937，single-leaf / shallow bucket / depth-13 bucket 走已编码字节）；`_update_terminal` 去掉 `dict()` 拷贝、`entry_bytes=encoded`、修 `_digest` 重复计算（L997）；`_materialize_packed_nodes`（L437）+ apply 调用（L1762–1769）；`_node_pack_enabled` docstring 更新（L104） | `9E2E74A4…` → `EDE36A3B…` |
| `cui/cbor.py` | **未改**（`dumps`/`_encode` 保持；字节等价由 nodes 层直构承担） | `42FE47DA…` → 同 |

- **字节等价**：`canonical_parity.py` 对 6 类节点 × 随机实例 2025 断言：`node.canonical_bytes() == cbor.dumps(node.to_map())`、`node_hash()` 等于重算域分离 hash、`decode` 回环、fast/entry_bytes 路径 == 慢路径。GREEN 2025/2025；RED（取反）2025/2025 全红 → 判据非恒真。
- 语义等价：仅缓存「由输入唯一决定」的值；节点仍 immutable，外部输入（构造器/`from_map`/`decode`）仍全量校验。
- 快照：`evidence/followup_20261115/{before,after}/{cbor,nodes,tree}.py`。

## 2. 1e4 Δ100（两次正式 microbench，`heavy_case_lock` owner GL-A-WP09，timeout 180）

命令：`python .../leaves/L1/microbench.py --n 10000`（4 配置；STALL=30；ingest+1 checkpoint；6 轮中位）

| run | 配置 | writes/轮 | total median | checkpoint | ingest | baseline | CAS/pack |
|---|---|---|---|---|---|---|---|
| `mb_final_1` | **v4 pack** (fmt4) | 307 | **65.41ms** | 36.48 | 31.08 | 4.91s | 1 pack+root |
| `mb_final_1` | v3 (pack off) | 306 | 81.30ms | 49.64 | 31.66 | 5.58s | 306 CAS |
| `mb_final_1` | shallow+pack | 81 | 86.47ms | 55.37 | 30.00 | 4.55s | 1 pack+root |
| `mb_final_1` | legacy (`COMPACT=0`) | 1602 | **217.63ms** | 186.77 | 30.73 | 10.23s | 1602 CAS |
| `mb_final_2` | **v4 pack** | 307 | **67.39ms** | 35.23 | 31.22 | 4.37s | 1 pack+root |
| `mb_final_2` | v3 (pack off) | 306 | 66.35ms | 41.73 | 25.09 | 4.43s | 306 CAS |
| `mb_final_2` | shallow+pack | 81 | 85.48ms | 56.31 | 28.95 | 4.59s | 1 pack+root |
| `mb_final_2` | legacy | 1602 | 224.12ms | 189.87 | 31.94 | 8.45s | 1602 CAS |

> 本机当前处于持续负载（ingest 25–32ms；WP-09 历史 quiet baseline 为 4.50s / ingest 19–22ms）。两次正式跑的绝对值被负载抬高。

### 2.1 受控 A/B（同机交替，before/after 同轮次对跑；因负载漂移只比 checkpoint）

| 配置 | 对次 | checkpoint before | checkpoint after | Δ | total before→after |
|---|---|---|---|---|---|
| pack=1 | 4 | median **36.39ms**（35.34/37.44/43.31/34.98） | median **30.32ms**（29.18/32.45/30.92/29.73） | **−6.07ms / −16.7%** | 64.50 → 56.62 |
| pack=0 (v3) | 3 | median **48.95ms**（48.57/52.47/48.95） | median **45.09ms**（45.09/47.46/42.40） | **−3.86ms / −7.9%** | 79.20 → 75.15 |

### 2.2 组件级（CPU-bound，无 I/O；9 轮中位；`leaves/L1` 外的临时脚本）

delta 形状节点集（100 Leaf + 204 Internal×30 children + 1 ShardVector + 隐式 root）：

| | before | after | Δ |
|---|---|---|---|
| leaf(build+hash) | 2.37ms | 1.29ms | −46% |
| internal ×204 | 10.29ms | 6.11ms | −41% |
| shardvector | 1.01ms | 0.24ms | −76% |
| **合计** | **13.58ms** | **7.76ms** | **−42.9%（1.75×）** |

### 2.3 1e5 轻量（未跑 1e6；>30s 已持锁）

`--single --n 100000 --pack 1 --rounds 2`：baseline **40.09s**（ingest 20.02 + checkpoint 20.07）、build 132,420 节点写、pack=1、Δ100 median **72.10ms**（ckpt 52.46 / ingest 19.64，writes 381）、RSS 533MB。

## 3. 契约 / 回归

- **F40 唯一入口**（`evidence/followup_20261115/adapter/`，run `20261115T141728Z_29788`，whole 120s）：**PASS 5 / FAIL 0** —— `canonical_parity` / `tree_contract` / `vector_contract` / `pack_rollback` / `f38_regression`，total_wall 21.91s。
- `tree_contract.py`：10/10（含 build/apply 等价、compact↔legacy、proof base 0/1、GC、篡改/缺节点必红、LRU、**pack_v4 含 pack 篡改 → verify False**）。
- `vector_contract.py`：9/9（v1/v2/v3 互转、GC、篡改 vector/proof 必红、flags_and_legacy）。
- `f38` 四文件：**103 passed + 37 subtests**（test 文件未改）。
- `test_cui_native_built.py`：14 passed + 3 subtests。
- `test_cui_redteam.py`：14 passed + 44 subtests，**1 subtest 红（pre-existing，非本写面）**：`A-OSS-05-core-no-host-names` → `cui/core/freshness.py:96-97` 含 `"opencode"`/`"eurekaagent"`（该 case 只扫 `cui/core/**` + `cui/ports.py`，与本叶改动无因果；`freshness.py` mtime 2026-11-15 22:02:09，非本叶所写）。

## 4. 红先证 / 消融 / 器械自检

- **pack 回退（v4→v3）**：`pack_rollback.py` —— after：v4→`NODE_PACK=0`→checkpoint→重启，`entries 60/60`、`verify ok`、fmt 3 → **PASS**；before（快照换回）：同一脚本 **FAIL `CUI-E-202` "cas miss: eadd9cc0…"** → 红线复现、修复承重。
- **篡改/缺节点**：tree_contract `tamper_and_missing_red`（删/改节点必抛，`details` 记录 tampered/dropped oid）；pack 字节翻转 → `verify False`。
- **节点字节/哈希**：canonical_parity RED（2025 全红）→ GREEN（2025 全过）。
- **消融 `CUI_TREE_COMPACT=0`**：legacy 217.63 / 224.12ms >50 → **RED 成立**（阈值判据可红）。
- **器械自检**：`entries == n`（脚本断言）、`written_nodes>0`（307/306/81/1602）、`proof` header 深度==层数（contract）、`pack` 计数 1、`canonical_parity` case 数 2025、PID/资源门记录（`heavy_case_last_run.json`、adapter `preflight.json`）。

## 5. 是否 ≤50 / 是否可关闭

- **默认（v3，pack off，未改默认）**：checkpoint 41.7–49.6ms + ingest 25–32ms → total 66–81ms，**红**。
- **`CUI_TREE_NODE_PACK=1`**：checkpoint 30.3ms（A/B 中位）+ ingest 26ms → total 56.6ms，**当前负载下仍红**；按本机 quiet 基线（ingest 22.3 / pack ckpt 33.8，本次 −6.1ms ≈27.7）折算 **≈50.0ms，临界**。
- **不可关闭**（`can_close_wp09=false`）；未改任何阈值/判据/默认 flag，未自行放宽。

### 5.1 1e4 checkpoint / ingest 构成（pack 配置，unprofiled phase 计时，308 节点档）

| 段 | 量级 | 归属 |
|---|---|---|
| 100× CAS blob put（2KB delta payload）+ journal/commit | ~8–12ms | `runtime/storage/journal`（**非本写面**） |
| 节点构造（100 leaf + 204 internal + vector + root + pack） | **~6–7ms（改前 ~12–13ms）** | nodes/tree（本写面） |
| `path_normalize` ×100 + `normalize_entry` ×100 + `_digest` | ~2–3ms | normalize.py（非本写面）/ nodes.py（已微优） |
| vector/merkle（256 leaf merkle + 78 h_shard） | ~1.5ms | tree.py（未再优，`h_*` 在 hashes.py） |
| ingest | 25–32ms（quiet 19–22ms） | `journal/storage/runtime`（**非本写面**） |

## 6. 残余 / 风险

1. **pack 默认仍 off**：pack 每轮新增一个 `prev` 链 pack，冷进程需加载整条链（O(checkpoints)），默认开启会把该增长面放大；建议默认口径由 GL-A/人类裁决（附本次已修的自包含回退）。
2. **sqlite GC blob hash**（`object_oid=sha256(stored)` vs GC raw）**pre-existing**，属 WP-08，未碰。
3. **`cui/core/freshness.py:96-97` 触发 redteam A-OSS-05**：非本写面、非本叶所写（mtime 22:02:09，疑似并行编辑）；需其 owner 处置。
4. 本机**持续负载**（baseline 4.37–4.91s vs quiet 4.50s；ingest 25–32 vs 19–22），绝对值不可与历史 quiet 轮直接比；结论以 §2.1 交替 A/B 与 §2.2 组件级为准。
5. 1e5 Δ100 72ms / 381 writes（每 shard ~390 条目更深路径）——非本叶目标，仅记录。
6. 未跑 1e6、未跑 dev/live、未重启核/桥、无 pip/弹窗。

## 7. 写路径自证

- 产品改动：`cui/root/nodes.py`、`cui/root/tree.py`（**cbor.py 未改**）。
- 证据/脚本：`landing/GL_A/WP09/evidence/followup_20261115/**`（before/after 快照、mb_baseline_1/mb_final_1/mb_final_2、adapter 5 case）、`leaves/L1/canonical_parity.py`、`leaves/L1/pack_rollback.py`。
- 未写：`cui/core/runtime.py`、`cui/adapters/sqlite/storage.py`、`cui/api.py`、`cui/hash.py`、`cui/core/journal.py`、`cui/core/checkpoint.py`、`public/**`、`tests/**`、HTM1、`.trae/**`、`.eureka/**`、`.anchors/**`、`current-note.md`、根 `AGENTS.md`；未嵌套任何 subagent（**未嵌套**）。
- 叶 task_id：**未自报（本叶由 GL-A 主线程从 `task` 结果捕获）**。
- **不宣称 WP-09 闭合。**
