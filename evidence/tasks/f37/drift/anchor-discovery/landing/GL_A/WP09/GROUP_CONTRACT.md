# GL-A · WP-09 组级契约与 Δ100 优化基线（frozen 2026-11-14）

- 组 lead：GL-A；波次：W3（与 GL-B WP-03 并行，写面不相交：CUI tree/checkpoint vs HTM1）。
- 性质：**组级基线与叶契约**；不产生 PASS；闭合归 F40 证据 + L4 独立核验 + GN-004/人类。
- 上游：`tasks.md §2 WP-09`、`topology.md §3/§7`、WP-02 `landing/GL_A/WP02/{CLOSEOUT.md,evidence/RESULTS.md,verify/VERIFY_REPORT.md}`。
- 人类裁决：WP-02 持久化口径已闭合；端到端 Δ100（322–532ms）红转 WP-09。

## 1. 目标与验收

1. **1e4 Δ100 字面**（100 change ingest + 一次 checkpoint；median of 6 轮，同 WP-02 `probe_delta.py` 口径）**≤50ms**。
2. Δ100 storage（100 ingest + `journal.fsync()`）≤50ms（不回归）。
3. 1e4 baseline ≤30s（不回归）。
4. 崩溃恢复：真 kill → 新进程重开，confirmed 0 丢失、非静默 seq=0、`integrity_check=ok`。
5. root/verify/proof/GC 无损；`CUI_TREE_COMPACT=1` 与 `=0` 的 **root/entries/proof** 语义各自自洽；旧 full-depth 树可读。
6. **f38 回归**：`python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider` = **103 passed, 37 subtests passed**；**测试文件不得修改**。
7. 红先证：同一 Δ100 判据在 `CUI_TREE_COMPACT=0` 下必 >50ms（RED）；compact 下 ≤50ms（GREEN）。消融证明压缩承重。

## 2. 写面

| 节点 | 允许写 | 禁止写 |
|---|---|---|
| GL-A（lead） | 本目录、变更档 | 产品代码 |
| L1 tree/checkpoint 叶 | `cui/root/tree.py`、`cui/core/checkpoint.py`、`cui/core/runtime.py`（**仅 checkpoint 区段**）、`landing/GL_A/WP09/leaves/L1/**` | 其他产品文件、`cui/api.py`、HTM1、`public/**`、`.trae/**`、测试文件 |
| L2 ingest/序列化叶 | `cui/hash.py`、`cui/core/journal.py`、`cui/adapters/sqlite/storage.py`、`cui/core/runtime.py`（**仅 ingest 同步点/性能区段**）、`cui/cbor.py`（仅 dict 键编码快速路径，字节等价）、`cui/root/nodes.py`（仅序列化/规范化快速路径，语义等价）、`landing/GL_A/WP09/leaves/L2/**` | `cui/root/tree.py`、`cui/api.py`、HTM1、`public/**`、`.trae/**`、测试文件 |
| L3 探针叶 | `landing/GL_A/WP09/probes/**`、`leaves/L3/**` | 产品代码、`public/**`、`.trae/**`、测试文件 |
| L4 核验叶 | `landing/GL_A/WP09/verify/**` | 产品代码、实现叶证据（只读） |

> `cui/api.py` 若必须改 → 回报主线程取文件级令牌（本设计**不需要**）。不改 `public/**`/契约字段/HTM1。测试文件（`tests/`、`test_wp*.py`）**只读**。

## 3. 冻结设计

### 3.1 HAMT canonical compact（L1，主优化）

- 开关：`CUI_TREE_COMPACT`（默认 `1`；`0/legacy/false` = 旧 full-depth build/update）。读/verify/proof **恒支持两种**。
- **shard 级规则**：
  - 目标 shard 条目数 == 1 ⇒ **保持旧 full-depth 物化**（leaf 在 `MAX_DEPTH=13`，13 层 internal）。**必须保留** `test_cui_root.py::test_single_shard_materialization`（`internal == MAX_DEPTH`、`leaf == 1`、`shardnode == SHARD_MERKLE_DEPTH`）。
  - 目标 shard 条目数 ≥2 ⇒ 压缩：单条目子树写 `Leaf`（可在任意 depth；`h_leaf` 无 depth）；≥2 条目 13 槽全碰撞写 `CollisionBucket`（depth 13）；否则 `Internal`。
  - `build` 与 `apply` 对同一 entry 集必须产出**同一 root**；更新后 shard 条目数降为 1 ⇒ 用 full-depth 重建该 shard（canonical）。
- **读取/验证**：
  - `_hamt_get`：逐 depth 加载 `("internal","leaf","bucket")`；leaf/bucket 即终端（匹配 path/entries）；internal 校验 `depth` 并下降；13 层后仍按原逻辑。
  - `verify.walk_hamt`：leaf 允许 `depth ≤ MAX_DEPTH`；bucket 必须 `depth == MAX_DEPTH`；internal `depth` 必须等于遍历 depth。
  - `proof_generate`：遇到 leaf/bucket 即停，记录实际层数 `d`，头部写 `bytes([d, d])`；bucket 的 `d` 必须 13。
  - `proof_verify`：接受 `hamt_depth == level_count and level_count <= MAX_DEPTH`；bucket flag 时要求 `hamt_depth == MAX_DEPTH`；从 `level_count-1` 降到 0 重算（现有循环不变）。旧 13 层 proof 继续可验。
  - `_walk_hamt`/`entries`/`diff`/`_shard_entries` 已兼容任意 depth leaf，不需改。
- **节点 LRU**：`RootTree._node_cache: OrderedDict[oid, node]`，容量 `CUI_TREE_NODE_CACHE`（**默认 16384**；0=off）；`_load_node` 命中仍校验 `expected_types`；内容寻址不可变，无需失效。写入后可预热缓存。1e4 基线约 13.3k 节点，默认容量可全留（RSS 实测 ~97MB）。
- **`_build_hamt(records, depth, compact)` 伪代码**：
  ```
  if not records: return None,0,0
  if len(records)==1 and compact: write_leaf at depth; return hash,1,size
  if depth==MAX_DEPTH: leaf/bucket (bucket if >1)
  group by slots[depth]
  for slot: recurse(depth+1, compact)
  write_internal(depth,...)   # 即使单 child（count>1 才走到这）
  ```
  shard 调用：`compact = COMPACT and len(records)>=2`。
- **`_update_hamt(old, depth, updates, compact)` 伪代码要点**：
  - 旧节点可能是 internal / leaf / bucket（compact 树）。leaf/bucket 在任意 depth 都按终端处理。
  - terminal 路径：load 旧 entries → 应用 updates（保留 no-op 判定）→ 0 条 ⇒ None；1 条且 `compact` ⇒ 写 leaf 于当前 depth；1 条且非 compact ⇒ 用 `_build_hamt(..., compact=False)` 重建 full-depth；≥2 ⇒ `depth==MAX_DEPTH` 写 bucket，否则 `_build_hamt(..., depth, compact)` 建子树（或按 group 递归）。
  - internal 路径：按 slot 分组递归；若 `compact and new_count==1` ⇒ 直接返回唯一 child hash（不写 internal；递归应已折叠为 leaf；若 child 仍是 internal 则向下找唯一 leaf）。否则 `_write_internal`。
  - 计数/字节：leaf=1/entry_size；internal=sum(children)；collapse 时返回 child 的 count/size；prior/old 值用于 delta。
  - 每次 update 前后 `_written_nodes`/`_reused_nodes` 语义保持。
- **apply 的 shard 调用**：
  - `old_count = old_shard.entry_count`（无则 0）。
  - `compact_flag = COMPACT and (old_count >= 2 or 存在新增/变更可使其≥2)`；保守可先 `_hamt_get` 判定 update 是否引入新 path（≤k，缓存后 cheap）。
  - 调 `_update_hamt(..., compact=compact_flag)`；若 `new_count == 1` 且用了 compact ⇒ 从未压缩结果取唯一 entry，`_build_hamt([...], 0, compact=False)` 重建 full-depth，作为该 shard 的 root。
  - `new_count == 0` ⇒ 移除 shard；否则 `_write_shard`。
- **注意**：`CollisionBucket` 仍强制 depth 13；`Internal` depth 0..12；`Leaf` 无 depth。

### 3.2 ingest 微优化（L2，配套）

- CRC-32C：slicing-by-4/8（或等价 C 速度实现）于 `cui/hash.py::crc32c` 与 `cui/core/journal.py::crc32c`；必须与旧表实现**逐值相等**（随机 0..N 字节 + 边界）。
- `Journal.append`：仅当 `key in self._by_key` 时才计算幂等哈希；新 key 拼接后直接写。
- sqlite `append_journal`：`idempotency_fingerprint(record)` 移到 `SELECT ... WHERE idem=?` 命中之后；新 key 不计算。
- `hash._normalize_hex`：`len==64` 后用 `int(lowered,16)` 校验（Capture `ValueError` → `CUI-E-109`）；保持 `"sha256:"` 前缀/大小写语义。
- 不改协议、错误码、耐久边界、journal 帧格式；不改 `CUI_DURABLE_*` 语义。

### 3.2b 序列化与批量 CAS（L2 追加，WP-09 收口）

- `cui/cbor.py`：`_encode` 的 dict 分支对 **str key** 直接编码 `_head(3,len)+utf8`（不再递归 `dumps(k)`），仍按 `(len(key_bytes), key_bytes)` 排序；非 str key 回退旧路径。**输出必须逐字节等价**（随机嵌套 dict/list/bytes/int/str 对拍 + 节点 `to_map` 对拍）。
- `cui/root/nodes.py`：仅做**语义等价**的序列化快速路径（如 `Leaf` 内缓存 entry CBOR 供 `node_hash` 复用、`Internal.children_map()` 缓存）；不得改字段/校验/错误码。
- `sqlite storage` durable：`put_node` **批量缓冲 + `executemany`**（默认每 256 行或 `fsync_journal`/`close`/读未命中时 flush）；必须保留：
  - 同 oid 同字节 → dedup；同 oid 异字节 → `CUI-E-230`；
  - 读己之写（`get`/`stat`/`has`/`all_oids`/`object_for_content` 前 flush 或查缓冲）；
  - 事务/提交边界与 `CUI_DURABLE_BATCH` 语义不变；legacy 模式不变。
  - flush 前用批量 `SELECT oid, stored FROM cas WHERE oid IN (...)`（分块）判定已存在行，避免 `IntegrityError` 整批失败。
- L1 可在 `cui/root/tree.py` 内使用快速 Leaf/Bucket 构造（entry 已在 `build/apply` 规范化），但不得绕过外部输入的规范化校验。
- 目标：checkpoint 写路径（620 次节点写）显著下降；最终以 L3 的 F40 6 轮中位数判据为准。

### 3.2c 提交合并与 put_node 冗余哈希（收口微优化）

- `CheckpointPublisher.publish(..., sync: bool = True)`：durable 的运行时 checkpoint 传 `sync=False`，由 `_checkpoint_locked` 在 **reverse 追加之后** 调一次 `journal.fsync()` —— checkpoint/ROOT/reverse 在**同一提交边界**持久（少 1 次 commit，原子性更强）；`publish_checkpoint_marker`/perf/其他调用保持 `sync=True`；legacy 保持旧提交时序。
- sqlite `put_node`：**节点 `oid` 是域分离 `H_*`，不等于 `sha256(canonical_bytes)`**（L2 实证；`content_oid` 必须保留 `sha256(raw)`，否则 `get`/`stat` 校验失败）。`object_oid` 列对节点无读者，可置 `key_oid`（L2 已 grep 确认并实施）。`CUI-E-230` 语义由 flush 前 SELECT/缓冲内比较保证。
- cbor 可继续压 `_encode` 的调用开销（内联常见类型/list of bytes/dict str-key 快速路径），必须字节等价；`bytearray` 方案已实证更慢，不采用。

### 3.3 回退

- `CUI_TREE_COMPACT=0`：build/update 回到旧 full-depth（读/verify/proof 仍支持 compact）。
- 代码回滚：`tree.py` 单文件回滚到 WP-02 状态；L2 四个文件各自最小回滚。
- 失败回 WP-02 检查点（`landing/GL_A/WP02/**`）。

### 3.4 几何优化 v2：ShardVector（2026-11-15 人类裁决：格式/几何优化，不放宽）

- 动机：Δ100 每轮 650–657 节点写中 **185 为 shardnode**；`_update_shard_tree` 18ms（cProfile）。改为 **256 叶 shard-leaf 向量**（单个 CAS 节点）替代 shardnode 树。
- 规则：
  - `RootNode` 增加可选 `shard_vector_oid`；`shard_tree_format_version=2`（v1 旧树仍可读）；`h_root` 不变（仍含 merkle root + format version）。
  - 新节点 `ShardVector`：`leaves[256]`（32B，空槽为 `empty_shard_leaf`）；`node_hash=sha256(canonical)`；`_load_node` 对 vector 校验 sha256。
  - 总条目 **≥2** 的新树/更新用 v2：写 ShardRoot（保留）+ 向量（1 写）+ root；**不写 shardnode**；merkle root 由向量计算（255 次 hash，无 CAS）。
  - 总条目 **0/1** 保持 v1（full-depth shardnodes），以保留 `test_single_shard_materialization` / `test_delete_last_entry` 的结构契约。
  - 旧 v1 树 apply：先收集 256 shard leaves（walk shardnodes，一次性），迁移到 v2；v2 降为 1 时回 v1。
  - `_shard_leaf_hash`/`_shard_path`/`verify`/GC 对 v2 从向量读；proof 兄弟由向量计算；proof header `tree_format=2`，verifier 接受 1/2；旧 v1 proof 继续可验。
  - `CUI_TREE_SHARD_VECTOR` 默认 `1`；`0` = 旧 v1 shardnode 路径（回退）。读/verify/proof 恒支持 v1/v2。
- 预期：shardnode 185 → 1 写；checkpoint 48→~32–38ms；Δ100 F 目标 ≤50ms。
- 不改变 `public/schema/**`/`ShardManifest.root_hash` 公共语义（root hash 仍为全局 root hash；仅内部 root 节点格式版本推进）。

### 3.5 HAMT depth0 单 child 链压缩（v2 shard root）

- 现状（vector 后）：466 写/轮，其中 **80 个 depth0 internal 恒为单 child**（所有条目共享 shard key）。
- 规则：shard 条目 **≥2** 时，HAMT 从 **depth1** 起（depth0 省略），`ShardRoot.shard_struct_version=2`、`shard_root_hash`=depth1 root；shard==1 保持 v1 full-depth（保 `test_single_shard_materialization`）。
- `_hamt_get`/`verify`/`proof_generate` 按 shard version 选 start depth（0/1）；proof header `(terminal_depth, level_count)`；`_proof_verify` 用 `base = hamt_depth - level_count`（0/1）重算 `h_internal(base+i,...)`；旧 v1 proof/base0 继续可验。
- apply：v2 从 depth1；v1(≥2) 从 depth0 更新后若 depth0 单 child，取 child 写 v2（跳过 depth0）；v2 降为 1 回 v1。
- 预期：80 internal 写 → 0；checkpoint 再降 ~6–7ms；`CUI_TREE_COMPACT=0` 消融仍 >50ms。

### 3.6 ShardVector v3：向量携带 shard 描述符，消除 ShardRoot 节点

- 现状：v2 每轮仍写 **~80 个 ShardRoot**（`_write_shard`）且 `_load_shard` 需 CAS 取；vector 只存 leaf hash，root/count/size 在 ShardRoot。
- 规则：`ShardVector` v3 增 `descriptors: [(shard_key, root_hash, entry_count, subtree_bytes, struct_version)]`（非空 shard）；`leaves[256]` 仍由 `h_shard(descriptor)` 计算用于 merkle/proof；`RootNode.shard_tree_format_version=3`。
- `build/apply`：v3 只写 **HAMT 节点 + 1 vector + 1 root**；**不写 ShardRoot**。`_load_shard` 对 v3 从 descriptor **合成** ShardRoot（无 CAS）；`_shard_leaf_hash`/proof/verify/GC 用 descriptor/向量。
- 旧 v1/v2 树继续可读/验/更新；v1/v2→v3 迁移时一次性收集 descriptors（v2 需读 ShardRoot）。
- proof header `tree_format=3`，verifier 接受 1/2/3；`ShardRoot` 仅在 v1/v2 持久化，v3 为内存合成。
- 预期：再消 **~80 写/CAS 读**；checkpoint ~42→~35ms；目标 Δ100 ≤50ms。
- 公共契约不变（root hash 仍全局 root hash；内部 root/vector 格式版本推进）。

### 3.7 浅层 CollisionBucket（≤64 条目子树单节点，最终几何收口）

- 现状 v3：304 写/轮（HAMT internal ~203 + leaf 100 + vector/root）。1e4 每 shard 平均 ~39 条目，远低于 `BUCKET_MAX=64`。
- 规则（compact/vector 路径）：
  - `CollisionBucket` 允许 **depth 0..13**（默认 13；`h_bucket` 已含 depth）；`_write_bucket(entries, depth=...)`。
  - compact shard（≥2）从 depth1 起；若当前子树 **2..64 条目** → 直接写 `CollisionBucket@depth`（单节点），不再建 internal/leaf；>64 才分组为 internal，子组 ≤64 仍 bucket。
  - 单条目 → Leaf；0 → None；shard==1 仍 v1 full-depth。
  - update：旧 bucket 在任意 depth，应用后 ≤64 → bucket@depth；>64 → 从该 depth 重建 HAMT（子组 bucket）；旧 internal 子组降为 ≤64 可折叠为 bucket（需收集 entries，罕见）。
  - 读取/verify/proof/GC 接受 bucket 任意 depth；proof header `(terminal_depth, level_count)`，verifier `base=hamt_depth-level_count`（0/1）；旧 v1/v2/v3 bucket@13 继续可验。
- 预期：Δ100 写从 304 → ~85–90（85 changed shard buckets + vector + root）；checkpoint ~10–15ms；Δ100 total ≤50ms（即使 ingest 20ms）。
- 不改变 root/vector/公共契约；`CUI_TREE_COMPACT=0` 仍 legacy HAMT。

### 3.8 Batch node pack（本轮，格式级）

- `CUI_TREE_NODE_PACK` **默认 on**（仅 compact+vector 且 total≥3）；`0` 回退 v3 逐节点 CAS。2026-11-15 最终：CAS 树节点 304→2/轮（1 pack+root）；节点构造单遍直构 −42.9%；1e4 Δ100 L4 独立 **45.22/34.45/39.77ms（≤50，临界）**；`NODE_PACK=0` v3 46.59ms；`COMPACT=0` 112.40ms（RED）。v4→v3 回退已自包含（`_materialize_packed_nodes`）；残差：pack prev 链历史增长、sqlite GC blob hash（WP-08）、v1–v4 旧 reader。
- 构建/更新期间 `_put_node_bytes` 缓冲到 **node pack**（oid→canonical bytes）；flush 时 `cbor.dumps({oid_hex: bytes})` → pack_oid=sha256；pack 作为 CAS 节点写 1 次。
- `RootNode` v4：`node_pack_oids: tuple[bytes,...]` = 旧根 pack 列表 + 新 pack（去重）；root 仍单独 CAS 写（不在 pack）。root 不引用 vector 子边（vector 在 pack 内）。
- `_resolve_root` 加载根的所有 packs（合并 `_packed_nodes`）；`_load_node`/`_get_node_bytes`/`_cas_has` 先查 packed；`_load_pack` 校验 sha256 与节点哈希。
- **跨 checkpoint**：旧 pack 列表随根携带（未变 shard 的 HAMT 根仍在新旧 pack 中可达）；不复制全树。GC：root v4 子边 = 各 pack（kind `nodepack`）；GC 加载 pack、标记全部 packed oid、遍历非 packed 子节点（blobs/旧 CAS）；pack 本体可被 GC 标记/清扫。
- 旧 v1/v2/v3 无 pack 继续可读；v3→v4 apply 时生成新 pack + 携带旧 pack 列表；`CUI_TREE_NODE_PACK=0` 走 v3 逐节点。
- proof/verify/entries/崩溃恢复全部经 `_load_node`；proof `tree_format=4`，verifier 接受 1–4。
- 预期：304 节点 CAS 写 → 1 pack + 1 root；checkpoint 再降；目标 Δ100 ≤50ms。

## 4. 判据与证据

| 判据 | 门槛 | 证据 |
|---|---|---|
| Δ100 F（compact） | ≤50ms median | L3 `probe_delta`（6 轮） |
| Δ100 F（`CUI_TREE_COMPACT=0`） | **>50ms（RED）** | 同探针 flag 消融 |
| Δ100 P | ≤50ms | `probe_delta_persistence` |
| 1e4 baseline | ≤30s | `probe_baseline_readback` |
| 读回 N/N | 10000/10000/10000 | 同上 |
| 崩溃恢复 | 0 丢失/非静默/integrity ok | `probe_crash_recovery` green + red |
| tree 契约 | build/apply 等价；compact/legacy 各自 verify/proof/GC；篡改必红 | `wp09_tree_contract` |
| f38 | 103 passed + 37 subtests | `wp09_f38_regression`（pytest 子进程） |
| 回退 | `CUI_TREE_COMPACT=0` 可用 | tree 契约 case |

- 唯一入口 F40；证据九件套；六值；case ≤120s、whole ≤300s、stall 30s、RSS<1GB、avail≥6144MB。
- 重性能 case 串行（W3 若 GL-B 1e6 case 在跑，冲突则排队；以 avail/RSS 门为准）。
- 红先证：Δ100 flag 消融（同判据两跑）；tree 契约用篡改/缺对象/删节点反事实；器械自检（节点计数>0、proof 层数=d、segments>0、PID 一致）。
- 归因锚：`tree.py` 具体函数/行 + profile 计数（write_internal 1252→?、load_node 2257→?）+ 状态快照（root/entries/verify）。

## 5. 叶任务与台账

| 叶 | 任务 | 闭合判据 | 证据落点 |
|---|---|---|---|
| L1 | tree compact + LRU + read/verify/proof | microbench N=3000/1e4 K=100；tree 契约自测；target tests 全绿 | `leaves/L1/**` |
| L2 | ingest 微优化 | CRC 对拍；100 ingest 实测下降；storage/journal 契约测试绿 | `leaves/L2/**` |
| L3 | 探针/正式证据 | F40 全绿 + RED 集建立 | `probes/**` + `evidence/**` |
| L4 | 独立核验 | 不采信自述；独立复跑 + 代码事实 | `verify/**` |

- 委派 prompt 逐字携带 G0 召回块；叶不写 `current-note.md`、不改测试、不跑 dev/live、不重启核/桥、不 pip、不弹窗。

## 6. 残差（初始登记）

- 旧 full-depth 树（升级前构建）在首次更新时按路径折叠；未触达 shard 仍为旧结构；**不承诺**旧库一次性变 compact。
- compact 改变 root hash（同一 entry 集）；不 bump `SHARD_TREE_FORMAT_VERSION`（节点格式未变；旧代码的 verify/proof 假设被扩展）。外部旧 reader 兼容性不在本仓范围，需在 WP-08 对账时登记。
- 单条记录 >256KB / 1e5 内存 / R1 sqlite 帧守卫等 WP-02 残差不变。
- `u0_anchor_d2.py` 属 GL-B WP-04（非本组）。
- **WP-09 字面 Δ100 未达**：L3 55.40ms / L4 57.94ms > 50ms（gap +5.4～+7.9ms）；checkpoint 38–49ms（650–657 节点写）+ ingest 13.5–16.3ms。→ 需 GL-A/GN-004/人类裁决（见 `CLOSEOUT.md §5`）。

## 7. 叶 task_id 台账（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| L1 tree/checkpoint | general | `ses_e297c783dffe4cORmnwN9ofk9E` | 已交付（compact + LRU + 提交合并） |
| L2 ingest/序列化/CAS | general | `ses_e297c561fffe4QQOAS15WI2lhZ` | 已交付（CRC/cbor/批量 CAS） |
| L3 探针/正式证据 | general | `ses_e297c23cdffeLgU3c0bPKfpbux` | 已交付（A2/B 轮 F40） |
| L4 独立核验（前轮） | general | `ses_e22f3f736ffeqBVZJAd7wZ3dh4` | 已交付（`verify/VERIFY_REPORT.md`） |
| L4 独立核验（V3 轮） | general | `ses_e21475b0affeft6P2Q0VSasZ2w` | 已交付（`verify/VERIFY_REPORT_V3.md`） |
| GL-A 组 lead | general | `ses_e2a4c9f89ffeS4EFuhR8gGecXY`（由主线程捕获） | 本组主持 |

> 四叶均未嵌套（无下级 task_id）。L4 自身 id 由 GL-A 从 `task` 工具结果逐字捕获。

## 8. 最终判定（2026-11-15）

- **V3 最终几何（2026-11-15）**：ShardVector v3 descriptors（无 ShardRoot）+ depth0（shard≥2 base1）+ compact HAMT；`CUI_TREE_SHALLOW_BUCKET` 默认 off（浅 bucket 80 写但 cbor/h_bucket 回归）。
- Δ100 F compact：L3 **68.5952ms** / L4 **73.5896ms**（median，6 轮）→ **>50ms，产品红**；`can_close_wp09=false`。
- Δ100 legacy 消融：L4 **145.2791ms**（L1 锁内 190–215ms）>50ms（RED 成立）。
- Δ100 P：L4 **32.0345ms** ≤50；1e4 baseline L4 4.5023s；读回 10000/10000/10000；崩溃恢复 0 丢失/非静默/`integrity=ok`；tree 契约 L3 17/17、L4 55/55；f38 `103 passed + 37 subtests`（测试未改）。
- 写入量：650–657 → **304**（vector v2 466 → depth0 385 → v3 304；shallow bucket 80 默认 off）。
- depth0 FAIL 诊断：`nonzero_exit:1` = 阈值红；`error_code=null`、`machinery_ok=true`、median 69.06ms、written 385、verify ok——非崩溃/非测试 bug。
- **Pack 最终（2026-11-15）**：`CUI_TREE_NODE_PACK` 默认 **on**；CAS 树节点写 304→**2/轮**；节点构造 −42.9%；1e4 Δ100 L4 **45.22/34.45/39.77ms（≤50，临界）**、GL-A 单跑 36.87ms；P 18.33ms；baseline 3.01s；f38 103+37；redteam A-OSS-05 PASS；`NODE_PACK=0` v3 46.59ms；`COMPACT=0` 112.40ms RED；v4→v3 回退已自包含。残差：pack prev 链增长/retention、sqlite GC blob hash（pre-existing，WP-08）、v1–v4 旧 reader。
- 结论：**WP-09 1e4 字面目标达成（临界 PASS）**，可交主线程进入 GN-004/人类；**不是已闭合**。1e5 Δ 61.28ms 记录（非 1e4 目标）；残差：pack prev 链增长/retention、sqlite GC blob hash（pre-existing，WP-08）、v1–v4 旧 reader；无 public 契约写入。

---

## 9. OB 收口修订段（2026-11-15 · 追加，保留旧文）

> 本节为 OB-2..OB-6 收口口径，**追加不删旧文**；明细与证据映射见 `OB_CLOSEOUT_20261115.md`，台账见 `ledger.json`。

- **§8 旧表述引文（保留）**："Δ100 F compact：… → >50ms，产品红；`can_close_wp09=false`"、"结论：WP-09 1e4 字面目标达成（临界 PASS）"。该等表述已被本轮口径收敛，原文保留以便回溯。
- **OB-4 ledger**：`ledger.json` 新增 `user_verdict`（1e4 median ≤50 PASS；不跑 1e6）、`verdict=PASS_USER_MEDIAN_LE_50`、`closeout_status=docs_complete_pending_pack_default_and_review`、`can_close_wp09=false`、`remaining_gates`；L1/L2/L3/L4/GL-A `task_id` **逐字保留**（§7 表内 id 未被本轮合并/改写）。
- **OB-5 表述**：收敛为"**用户裁决 median ≤50 PASS；仍负载敏感（记录样本）；不据此宣称闭合**"；数字以 `VERIFY_REPORT_FINAL_PACK.md` 与 ledger 为准，未改。
- **OB-6 git baseline**：模块14 **未被 git 跟踪**（`??`；`git ls-files`=0），**无机械 diff baseline**；以只读证据 + 快照/哈希为准，**不声称 git diff 证明**。
- **OB-2 pack default**：当前实现默认 **on**（`tree.py:104-122`，`118` `return True`）；**最终 on/off 待用户裁，本轮未翻转/不改产品**；v3 fallback 仍可用。
- **OB-3 GC**：sqlite GC blob hash 为 **pre-existing，归 WP-08**；**非 WP-09 红**；未修 storage。
- **闭合口径**：`CUI_TREE_NODE_PACK` 最终默认 + GN-004 + 人类 `[V]` 未闭合前，**不得宣称 WP-09 闭合**；本契约仅更新为 docs-ready。

---

## 10. 裁决修订段（2026-11-15 · Pack on，追加，不删旧文）

> 本节记录人类对 OB-2 的最终裁决与残差归属；**数字未改**，§8/§9 原文保留以便回溯。

- **pack 默认 = on（已裁）**：人类裁决（2026-11-15）`CUI_TREE_NODE_PACK` 默认 **on**；**本轮产品零改动**（`tree.py:104-122` 代码本已 `raw is None → return True`）。旧表述引文（§9）："最终 on/off **待用户裁**，本轮未翻转/不改产品"——已被本裁决取代。
- **retention 归 WP-08**：pack `prev` 链随 checkpoint 历史增长 / 冷启整链加载 → **`retention_owner=WP-08`**；**不是 WP-09 的门**，不在本组契约内实现。OB-3（sqlite GC blob hash）与 v1–v4 旧 reader 同归 WP-08。
- **1e4 判据**：median **≤50 PASS**（L4 45.22/34.45/39.77ms；GL-A 36.87ms；6 轮中位，负载敏感——run A **3/6** 样本 >50：59.9064/52.8073/50.3669；旧 2/6 披露已修正）。
- **1e5 残差**：Δ **61.28ms**（baseline 38.3s）——**非 WP-09 目标**，仅记录。
- **产品翻转**：**无**（纯文档/台账同步）。
- **剩余门**：**GN-004 独立审查** + **人类 `[V]` 闭合裁决**；`can_close_wp09=false` 不变，**本节不是闭合声明**。裁决澄清了两点（OB-2 on、retention 归 WP-08），但**没有**关闭 WP-09。

### 10.1 写面（本节修订轮）

- 只写：`landing/GL_A/WP09/{ledger.json,OB_CLOSEOUT_20261115.md,CLOSEOUT_FINAL_20261115.md,RESULTS_FINAL_20261115.md,GROUP_CONTRACT.md}`。
- 未写：`cui/**`（含 `cui/root/tree.py` 只读确认）、`public/**`、HTM1、`.trae/**`、`.eureka/**`、`.anchors/**`、cherry、根 `AGENTS.md`、`current-note.md`、其它 WP。
- 未做：跑 1e6 / dev / live、重启核/桥、pip、F40（本轮纯文档）。
- **独立只读复核（外置）**：general 叶 `task_id=ses_e1e4ce75affevbWIV40IwgX5LH`（由本轮 D2 叶从 task 工具结果逐字捕获）——只读复核 12 项全部 PASS（JSON VALID、status/verdict、pack_default_decision、remaining_gates、user_verdict、OB-2、residuals/can_close、旧文保留、四要素、§10 追加、数字未改、未声称闭合），无 FAIL/BLOCKED；零写入。附注：`GL-A 36.87ms` 溯源自 `evidence/runs/20261115_wp09_pack_default`（ledger `f40_runs` run_id `20261115T143036Z_19904`），不在 `VERIFY_REPORT_FINAL_PACK.md` §1/§2.2 内，属既有记录、本轮未改。

---

## 11. R3 收口（2026-11-16 追加，不删旧文）

- **GN-004 R3 = CAUTION-PASS**（SB-B 已消解；`gn004/WP09_R3/GN004_REVIEW_R3.md`）。
- **1e4 pack 5/5 median ≤50**：38.9494 / 43.6423 / 43.5048 / 41.4107 / 49.6005ms（最差 49.6005）。
- 本轮 F40 重跑 `20261116T024855Z_31324`：pack **47.5483ms**；v3 **57.4467ms**（pack off 回退，**非产品门/scope 残差**）；f38 **103+37**；crash **1000/1000、seq=1、integrity ok**。
- `samples_over_50_run_A` = **3/6**（59.9064 / 52.8073 / 50.3669）；retention/GC 由 **WP-08 已交付**。
- **`can_close_wp09=false` 不变**（待人类 `[V]`）；§8/§9/§10 中「产品红 / 临界 PASS」为**旧表述引文**（历史）。
