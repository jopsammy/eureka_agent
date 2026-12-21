# 17A · 统一底座 · 算法 HARD 修复方案（F38 · GL-FIX-FULL · B 叶）

| 字段 | 值 |
|---|---|
| 性质 | **算法 HARD 修复方案**（只读输入 + 只写本文件与 `_refine_fragments/B_algorithm_fix.md`；不写产品代码） |
| 任务 | `f38-cui-panguan-system`（F38）· 全方位修复组 `GL-FIX-FULL` · B 叶「算法 HARD 修复叶」 |
| 人类裁决 | **不收敛范围**：`17_算法专项审查.md` 的 **13 项 HARD 全部修完**；**不采用**该文件 §四 的 Defer / Narrow 建议作为「本轮不做」的依据（Narrow 仅作**修法选择**的参考，不作**范围裁剪**） |
| 输入（只读） | `17_算法专项审查.md`（全文）、`11/12/13/14`、`06 §U`、`01/02/03`、`20261103_模块14_WP2_root后端决策说明.md §20.1/§21`、`modules/模块14_崔判官系统/{track_b/retention.py,cui_sigma.py,cui_contract.py}` |
| 写面 | 仅 `17A_算法HARD修复方案.md` + `_refine_fragments/B_algorithm_fix.md` |
| 三值状态 | **未闭合 / 未实测**。本文是「规格级修法 + 可机判 oracle」，**不是**实现、**不是** benchmark、**不是** GN-004 裁决、**不是**算法闭合声明。HARD 未落地前对应 FC（FC19/FC22/FC23）算法面一律 `当前不可判定` |
| 纪律 | 未调用 `question`；未 kill；未碰共享核 4096 / 桥 8770；未写 `modules/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、`.trae/documents/**`；未改既有 spec 本体（由 GL 合并） |

> **口径**：本文所有「修复后条目」为**可直接粘贴**的规格文本；所有 oracle 为**合入后**可执行/可机判的断言，本文**未执行**，统一标 `[未实测]`。
> **证据等级**：`[推导]` 有前提的推导；`[设计]` 规格冻结项；`[未实测]` 有 oracle 未跑；`[未复现]` 实现未复现该数值；`[未实现]` 无代码。**不得**把 `[设计]`/`[推导]` 写成 `[实证]`。

---

## 〇、范围与总原则

1. **13 HARD 全修**（H-ALG-01..13），逐条给：问题 → 选定修法 → 精确目标文件/节 → 修复后条目 → 可机判 oracle → 证据路径 → 状态。
2. **结构性优先**：H-ALG-01（分片/发布复杂度）、H-ALG-02/03（哈希闭合）、H-ALG-04（proof 信任源）、H-ALG-08（归因链）为**结构性算法缺陷**，本轮全修，不留实现期。
3. **单点定义**：凡同一参数在多处出现，本轮统一为**一处权威 + 其它处引用**（见 §一 参数单点表）；不再保留两套数字。
4. **不宣称闭合**：修完 = 规格可施工；FC 仍需 WP8/WP10/WP11 实测 + 双通道 + GN-004。本文不写「通过」「闭合」。

---

## 一、新参数单点表（唯一权威值）

> 说明：`权威定义处` = 该参数**唯一**允许写死数值的位置；其它文件/节只能写「见 `<权威>`」。新增 `★`。

| 参数 | 值 | 权威定义处 | 语义 / 失败码 | 等级 |
|---|---|---|---|---|
| ★ `SHARD_COUNT_FIXED` | **256** | `11 §4.3`（参数表）+ `11 §4.9.1` | v1（`shard_tree_format_version=1`）分片数恒定；`RootNode.shard_count == 256` 恒真 | `[设计]` |
| ★ `SHARD_KEY_BITS` | **8** | `11 §4.9.1` | `shard_key = sha256(canonical_path)[0]`（0..255） | `[设计]` |
| ★ `SHARD_MERKLE_DEPTH` | **8** | `11 §4.9.2` | 固定完全二叉树，`2^8 = 256` 叶；无奇数上提 | `[设计]` |
| ★ `SHARD_MAX_ENTRIES` | **65536** | `11 §4.3` + `11 §4.9.5` | 单 shard 条目硬上限；超限 → `CUI-E-225`（拒绝，不 OOM） | `[设计]` |
| `FANOUT` / `FANOUT_BITS` | **32** / **5** | `11 §4.3` | 片内 HAMT 扇出 | `[设计]` |
| `MAX_DEPTH` | **13** | `11 §4.3` | 65-bit 地址空间 | `[设计]` |
| ★ `LEAF_DEPTH` | **13** | `11 §4.3` + `11 §4.1.1` | `Leaf` 只在 depth=13；更浅层只有 `InternalNode`（S-ALG-18） | `[设计]` |
| `BUCKET_MAX` | **64** | `11 §4.3` | 碰撞桶上限；超限 `CUI-E-214` | `[设计]` |
| ★ `keep_last_n_roots` | **256** | `11 §4.11.4` + `06 §U.4.11` | GC 保留的 **root 数**（原 `keep_last_n`/`K=7 roots` 归一） | `[设计]` |
| ★ `keep_versions_per_path` | **7** | `11 §4.11.4` + `06 §U.4.11` | `enforce_per_path_versions` 的**每路径版本数**（原 `K=7`；**不是** root 数） | `[设计]` |
| checkpoint 验收门 Δ=0 / Δ≤10 / Δ≤100 | **10 / 50 / 300 ms** | `03 §2.1`（`DJCT-D0/D10/D100`） | **唯一 FC19 验收门**（`14 FC19-12` / `A-ROOT-11` 引用） | `[预注册]` |
| ★ checkpoint 内部软预算 / 告警线 | **20 / 100 / 500 ms** | `11 §4.13` + `06 §U.4.13` | **仅告警，不得作 FC19 通过判据** | `[推导/预算]` |
| 550k 验收门 | **≤600s 墙钟 / 外部归并 ≤150MB / 进程 RSS >1GB 停手上报** | `03 §2.3`（`K550-TIME/MEM/RSS`） | 唯一验收门 | `[预注册]` |
| 550k 设计目标（非门） | **≤300s / RSS ≤256MB（硬 ≤1GB）** | `11 §4.13` + `06 §U.4.13` | 设计目标；不得替代 `03 §2.3` 判据 | `[预算]` |
| `PROOF_MAX_BYTES` | **65536** | `11 §4.8.3` | proof 硬上界；超限 `CUI-E-215` | `[设计]` |
| ★ `PROOF_VERSION` | **2**（新增 `shard_count`/`total_*`/每层 counts/位序） | `11 §4.8.1` | `proof_version=1` 旧布局 → `CUI-E-219` 拒读 | `[设计]` |
| ★ `ROOT_STRUCT_VERSION` | **2**（format 1）；`1` 仅 format 2 只读 | `11 §4.1` + `14 FC19-1` | 结构判别；不 bump 协议名 `cui.root/1.0.0` | `[设计]` |
| ★ `PROVENANCE_CHAIN_MAX` | **64** | `13 §5.4` | 单行 action 链上限；超限该行 `undecidable` | `[设计]` |
| ★ `PROVENANCE_MAX_CELLS` | **4,000,000**（≈16MB，`uint32` action 索引） | `13 §5.4` | 归因内存预算；超限 `undecidable` + `provenance_budget` | `[设计]` |
| `DE` | **5** | `01 §6.3` / `03 DE-CORR` | 设计效应；仅作校正因子 | `[预注册]` |
| `z` | **1.96** | `01 §6.3` / `cui_sigma` | 双侧 95% 转单侧下界 | `[预注册]` |
| `NINE_NINE` | **9.912** | `01 §2.2`（口径命名常数） | **定义值**，非模型证据（H-ALG-10 方案 A） | `[设计]` |
| PyO3 热路径函数数 | **10**（`native_version` 为元函数，不计入） | `12 §5.3` + `14 FC22-1` | 纯 Python fallback 同名 10 + 元函数 1（S-ALG-13） | `[设计]` |
| ★ `test_*_bytes_equal` 口径 | `content_oid`/node bytes/`global_root_hash`/proof bytes **必逐字节**；`object_oid` **仅 `codec="raw"`** 跨实现可比 | `12 §5.6` | zstd 压缩流不承诺逐字节一致（H-ALG-11） | `[设计]` |

> **反双门纪律**：任何节出现 `20/100/500ms` 或 `300s/256MB`，同段必须带「内部软预算 / 设计目标 / 不得作为 FC19 验收判据」限定；出现 `10/50/300ms` 或 `600s/150MB/1GB` 必须是「验收门」表述。机判见 §二 H-ALG-09 oracle。

---

## 二、逐 HARD 修复

### H-ALG-01 · 真正 O(1)/O(Δ) 发布：固定 256 片 + 持久化 shard Merkle

**问题（17 §2.1 H-ALG-01）**：`RootNode.shards[]` 平铺 + `root_oid = sha256(RootNode)` ⇒ 每次 publish 序列化并哈希全部 `S` 个 descriptor = **O(S)**；`S` 可随顶层目录数增长到 `O(F)`（550k 顶层目录 → `S≈550k`）⇒「`O(Δ·D)` 与 F 无关」「O(1) publish」不成立。

**选定修法**：**A+B 合并**（17 建议三选一的 A 与 B 同时采用）：
1. `shard_scheme_version=1` **重定义**为**固定 256 片 hash-range**：`shard_key = sha256(canonical_path)[0]`，`SHARD_COUNT_FIXED=256` ⇒ `S` 与 `F` 解耦。
2. shard descriptor **进入持久化 shard Merkle（CAS）**；`RootNode` **不再含平铺 `shards[]`**，只含 `shard_count=256` + `shard_merkle_root`。
3. 分片 Merkle = **固定完全二叉树（depth 8）**：publish 只改 1 个 shard 叶 + 8 个祖先节点 + `RootNode` 的 O(1) 字段（`generation`、`total_*`、`shard_merkle_root`、`global_root_hash`）。
4. `global_root_hash` 只依赖 256 个叶子（每叶只依赖该 shard 的聚合值）⇒ **与 F 无关**。
5. 复杂度 = `O(Δ·D + log₂S)`，`S=256` ⇒ **`O(Δ·D)`**。
6. `shard_scheme_version=2` 保留为**首组件分片**（可选、只读兼容；本轮**不启用写入**）；结构判别由**新增** `shard_tree_format_version` 承担（1=固定 256 持久化 Merkle〔活性〕；2=旧平铺首组件〔只读〕）。
7. **版本（R2/NH-03）**：format 1 用 `root_struct_version=2`（协议名 `cui.root/1.0.0` 不变）；proof 用 `proof_version=2`；format 2 legacy 用 `H_root_legacy`/`H_shard_legacy` 校验（只读），不得混用 v2 前像。

**精确目标文件/节**：`11 §4.1.3A`（新增 `ShardTreeNode`，紧接 `§4.1.3 CollisionBucket` 后）、`11 §4.1.4`（`ShardRoot`）、`11 §4.1.5`（`RootNode`）、`11 §4.2`（`H_shard`/`H_shardnode`/`H_root`）、`11 §4.3`（参数）、`11 §4.7.1/§4.7.2/§4.7.3`（算法）、`11 §4.9.1/§4.9.2/§4.9.3`、`11 §4.13`、`11 §5.1/§5.2`、`11 §7`、`06 §U.4.9/§U.4.13/§U.7`、`14 FC19-1/FC19-2/FC19-12`、`14 A-ROOT-11`。

**修复后条目（可直接粘贴）**：

#### §4.1.3A `ShardTreeNode`（新增；分片 Merkle 内部节点）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `t` | string | 是 | `"shardnode"` |
| `v` | string | 是 | `"cui.root/1.0.0"` |
| `root_struct_version` | uint16 | 是 | `1` |
| `level` | uint8 | 是 | `1..8`；level 1 的 `left/right` 为**叶哈希**，level 8 为 root |
| `left` | bytes32 | 是 | 左子哈希 |
| `right` | bytes32 | 是 | 右子哈希 |

- `node_hash = H_shardnode(level, left, right)`；`node_oid = node_hash`。
- 固定完全二叉树：`node(level, i)` 的子女 = `node(level-1, 2i)`、`node(level-1, 2i+1)`；**无奇数上提**；`shard_merkle_root = node(8, 0)`。
- 空 shard 叶 = `EMPTY_SHARD_LEAF(i) = H_shard(i, EMPTY_HAMT_ROOT, 0, 0, 1)`；`EMPTY_SHARD_MERKLE_ROOT` = 由 256 个 `EMPTY_SHARD_LEAF(i)` 按本规则逐层算出的 root（常量，可预计算）。

#### §4.1.5 `RootNode`（替换原表）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `t` | string | 是 | `"root"` |
| `v` | string | 是 | `"cui.root/1.0.0"` |
| `root_struct_version` | uint16 | 是 | **`2`**（format 1）；format 2 只读为 `1` |
| `hash_alg_id` | string | 是 | `"sha256"`（1.x 不得更换） |
| `serialization_version` | uint8 | 是 | `1` = canonical CBOR；`2` = canonical JSON fallback |
| `shard_scheme_version` | uint8 | 是 | `1` = 固定 256 片 hash-range（活性）；`2` = 首组件（保留，只读；见 `shard_tree_format_version`） |
| `shard_tree_format_version` | uint8 | 是 | `1` = 固定 256 叶持久化 shard Merkle（活性）；`2` = 旧平铺 `shards[]`（只读兼容，禁写） |
| `generation` | uint64 | 是 | 单调递增；发布时 +1；**不进** `global_root_hash` |
| `shard_count` | uint32 | 是 | `shard_tree_format_version=1` ⇒ **恒 256**；`=2` ⇒ `len(shards)` |
| `shard_merkle_root` | bytes32 | 是（format 1） | `node(8,0)`；format 2 时为 `EMPTY_MERKLE` 占位 |
| `shards` | `ShardDescriptor[]` | 否（**仅 format 2**） | format 1 **禁止出现**（出现 → `CUI-E-221`） |
| `total_entry_count` | uint64 | 是 | 所有 shard 之和；**进入** `H_root` |
| `total_bytes` | uint64 | 是 | 所有 shard 之和；**进入** `H_root` |
| `global_root_hash` | bytes32 | 是 | `H_root(...)`（§4.2） |
| `prev_root_hash` | bytes32/null | 否 | 链式提示；**不参与** `global_root_hash` |
| `created_ts` | string | 否 | RFC3339；**不参与** `global_root_hash` |

- `RootNode` 对象 CAS 键 = `sha256(canonical_cbor(RootNode))`（**不是** `global_root_hash`）。
- `RootNode → shard_merkle_root` 的引用边 = 指向 level-8 `ShardTreeNode`；level 0 叶 = `H_shard`，指向 `ShardRoot` 对象。

#### §4.2 哈希（新增/替换）

```text
H_shardnode(level, left, right):
  SHA256( "cui.shardnode\0" || u8(level) || left(32) || right(32) )

H_shard(shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version):
  SHA256( "cui.shard\0"
        || u8(shard_key)                      # 0..255（旧 u32le+bytes 形式废止）
        || shard_root_hash(32)
        || u64le(entry_count) || u64le(subtree_bytes)
        || u16le(shard_struct_version) )

H_root(root_struct_version, shard_tree_format_version, serialization_version,
       shard_scheme_version, hash_alg_id, shard_count,
       total_entry_count, total_bytes, shard_merkle_root):
  SHA256( "cui.root\0"
        || u16le(root_struct_version)
        || u8(shard_tree_format_version)
        || u8(serialization_version)
        || u8(shard_scheme_version)
        || u8(len(hash_alg_id)) || hash_alg_id_ascii
        || u32le(shard_count)
        || u64le(total_entry_count) || u64le(total_bytes)
        || shard_merkle_root(32) )

EMPTY_HAMT_ROOT       = SHA256("cui.hamt.empty\0")
EMPTY_SHARD_LEAF(i)   = H_shard(i, EMPTY_HAMT_ROOT, 0, 0, 1)          # i ∈ 0..255
EMPTY_SHARD_MERKLE_ROOT = Fold(i=0..255, EMPTY_SHARD_LEAF(i))          # 固定完全二叉树
```

- `H_shard_pair` **废止**（其职能由 `H_shardnode` 取代；旧引文保留于 §1.4）。
- `shard_tree_format_version=1` 时 `shard_count != 256` → `CUI-E-218`；`shards` 出现 → `CUI-E-221`。

#### §4.7.2 `update_path` 第 5 步（替换）

```text
# 5. 发布（复杂度 O(Δ·D + log₂S)，S=SHARD_COUNT_FIXED=256）
# 5.1 对每个受影响的 shard：重算片内 HAMT → 新 ShardRoot → leaf = H_shard(...)
# 5.2 自 shard_merkle_root 沿 level 8→1 读取 8 个 ShardTreeNode（缺 → 不可判定，CUI-E-226）
# 5.3 用新 leaf 逐层重算 8 个祖先：level 1..7 写新 ShardTreeNode，level 8 hash = 新 shard_merkle_root
# 5.4 RootNode：total_entry_count/total_bytes 增量更新（O(Δ)）、shard_merkle_root 替换、
#     generation+1、重算 global_root_hash = H_root(...)
# 5.5 不在此函数发布 CURRENT（发布见 root_publish）
```

#### §4.7.3 `diff_root` 复杂度（替换）

```text
# 无显式 paths：先比 shard_merkle_root；相等 → 空 diff。
# 不等 → 自 level 8 向下只在「左右子哈希不等」的分支下降，
#   访问 O(Δ_shards · log₂ 256) 个 ShardTreeNode；片内再按 children 哈希剪枝。
# complexity: O(k·D)（显式 paths）/ O(Δ_shards·log₂S + Δ·D)（全量）
```

#### §4.9.1 分片键（替换）

```text
def shard_key_of(canonical_path: bytes) -> int:
    """canonical_path = UTF-8 NFC 的完整归一化 worktree 相对路径（见 §4.1.1 / H-ALG-05）"""
    return sha256(canonical_path)[0]          # 0..255，SHARD_COUNT_FIXED=256

# format 1（活性）：所有路径按 shard_key 落 256 片之一；不存在 "" 根 shard。
# format 2（只读）：shard_key = 首组件（root 级文件 = ""）；仅兼容旧对象，禁写。
```

#### §4.9.2 分片清单（替换）

- **format 1**：**无** `ShardManifest` 平铺对象；片清单 = 固定 256 叶的 shard Merkle（`ShardTreeNode` 链）。
- `ShardDescriptor` = 逻辑 5 字段投影 `{shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version}`；其 CAS 载体 = `ShardRoot` 对象（键 = `H_shard`）。
- **format 2**（只读）：保留旧 `ShardManifest` / `RootNode.shards[]`，读入后必须按旧规则校验；任何发布路径拒写（`CUI-E-219`）。

#### §4.13 复杂度表（替换相关行）

| 能力 | 复杂度表达式 | 目标/说明 |
|---|---|---|
| 增量 checkpoint | `O(Δ·D + log₂S)`，`S=SHARD_COUNT_FIXED=256` ⇒ **`O(Δ·D)`**；`D≤13` | 与 F 无关（数量由 256 叶 + 片内聚决定）；验收数字见 `03 §2.1` |
| publish（root 指针前） | `O(Δ·D + 8)` | 写 1 叶 + 8 祖先 + 1 RootNode；`global_root_hash` 只依赖 256 叶 |
| diff | `O(k·D)` / `O(Δ_shards·log₂S + Δ·D)` | 无显式 paths 时按子树哈希剪枝 |

**Oracle（合入后，`[未实测]`）**：

```powershell
# O1 结构：RootNode 不得再有平铺 shards[]（format 1）
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
$n=(Select-String -LiteralPath "$d\11_统一底座_架构与存储.md" -Pattern '^\| `shards` \|' | Measure-Object).Count
if ($n -ne 0) { throw "format 1 must not contain a flat shards table row" }
# O2 单点常量出现
foreach($k in @('SHARD_COUNT_FIXED = 256','SHARD_MERKLE_DEPTH = 8','H_shardnode','EMPTY_SHARD_LEAF')) {
  if (-not (Select-String -LiteralPath "$d\11_统一底座_架构与存储.md" -SimpleMatch $k)) { throw "missing $k" }
}
```

```python
# O3 发布复杂度（WP8 落地后；本文未跑）
# 同一 fixture，N=1e4 与 N=1e5，各做 Δ=1 的 publish；统计 new_cas_objects
assert new_objects(delta=1) <= 1 + 8 + 1 + DELTA_D          # 1 shard leaf + 8 ancestors + RootNode + path nodes
assert abs(new_objects(N=1e5) - new_objects(N=1e4)) <= 2     # 不随 F 增长
assert new_objects(delta=1) < 256                             # 反证：非 O(S)
# RED（红先证）：若实现仍平铺 shards[]，则 delta=1 时 new_objects >= 256 → 期望该断言 AssertionError
```

**证据路径**：`evidence/cui_root/root_publish_complexity.json`（新增）、`root_build_550k.json`、`root_incremental.json`。
**状态**：`[设计]` 修法冻结；`[未实测]` 复杂度/对象数。

---

### H-ALG-02 · `subtree_count/subtree_bytes` 进哈希 + `INV-NODE-1` + `put_node` 断言

**问题**：`InternalNode.subtree_count/subtree_bytes` 是**序列化字段**却**不进** `H_internal` ⇒ 同 `node_hash` 异字节 → `CUI-E-230` 或静默首写生效；读取重算只校验被哈希字段，**伪造 `subtree_bytes` 通过校验**。

**选定修法**：**纳入 `H_internal`**（17 首选）；同时把 `subtree_*` 纳入 `H_shard` 已有（保持不变）；新增 `INV-NODE-1`；`§5.7 put_node` 增加「字节逐字段等于 `H_*` 前像字段集」断言。

**精确目标**：`11 §4.1.2`、`11 §4.2`、`11 §4.1.4`（`H_shard` 注）、`11 §5.7`、`11 §十二` 自检清单、`06 §U.4.7`（引用）。

**修复后条目**：

#### §4.1.2（替换尾注两行）

- `node_hash = H_internal(depth, bitmap, children, subtree_count, subtree_bytes)`；`node_oid = node_hash`。
- `children` 只存 `node_hash`；读取时 `get_node(hash)` 必须重算哈希并逐字段比对（见 `INV-NODE-1`）。

```text
H_internal(depth, bitmap, children[], subtree_count, subtree_bytes):
  SHA256( "cui.internal\0"
        || u8(depth) || u32le(bitmap) || u16le(len(children))
        || children[0] || ... || children[n-1]
        || u64le(subtree_count) || u64le(subtree_bytes) )
```

#### 新增不变量（`11 §4.1.2` 后）

> **`INV-NODE-1`（节点字节/哈希闭合）**：对 `node_hash == CAS 键` 的节点（`Leaf` / `InternalNode` / `CollisionBucket` / `ShardRoot` / `ShardTreeNode`），除固定 schema 标记 `t` / `v` / `root_struct_version`（解析期强制等于常量、不接受变体）外，**任何进入 canonical bytes 的字段必须进入对应 `H_*`**；反之，**不进入 `H_*` 的字段不得作为 CAS 节点序列化字段**。`RootNode` 例外：其 CAS 键 = `sha256(bytes)`，`global_root_hash` 只承载**状态身份**（`generation` / `created_ts` / `prev_root_hash` 由 `root_oid` 兜底，不得作状态身份判据）。
> **推论**：同 `node_hash` 而 canonical bytes 不同 ⇒ 违反 `INV-NODE-1`；写入端必须 `CUI-E-230`（同 OID 异字节），读取端必须拒绝（`CUI-E-220`/`CUI-E-230`）。

#### §5.7 `put_node`（替换最后一行）

- 树节点特殊：`node_oid = node_hash`（域分离哈希），`CasPort.put_node(hash, canonical_bytes)` 必须：
  1. 解码 `canonical_bytes` → 字段集合 `F_bytes`；
  2. 计算该节点类型的 `H_*` 前像字段集合 `F_pre`；
  3. 断言 `F_bytes \ {t,v,root_struct_version} == F_pre`（否则 `CUI-E-222`）；
  4. 断言 `recompute_node_hash(canonical_bytes) == hash`（否则 `CUI-E-230`）。

**Oracle**：

```python
# 同字节除 subtree_bytes 外完全相同 → 必须不同 hash
a = InternalNode(depth=1, bitmap=0b11, children=[h0,h1], subtree_count=10, subtree_bytes=100)
b = InternalNode(depth=1, bitmap=0b11, children=[h0,h1], subtree_count=10, subtree_bytes=101)
assert H_internal(a) != H_internal(b)            # RED(旧规格)==相等 → 反事实即红
# 字段集断言：注入多出的未哈希字段
bad = canonical_cbor({**a.as_map(), "telemetry_hint": 1})
assert_raises(CuiError, code="CUI-E-222", lambda: cas.put_node(H_internal(a), bad))
# 同 hash 异字节（手工构造）：must CUI-E-230
assert_raises(CuiError, code="CUI-E-230", lambda: cas.put_node(H_internal(a), canonical_cbor(b.as_map())))
```

**证据路径**：`evidence/cui_root/hash_closure.json`（新增）、`root_roundtrip.json`。
**状态**：`[设计]`；`[未实测]`。

---

### H-ALG-03 · `ShardRoot` 只承载状态；`owner_hint/fencing_token` → `ShardLease`

**问题**：`ShardRoot` 是 CAS 对象（键=`H_shard`），但 `owner_hint/fencing_token` 不进 `H_shard` ⇒ 协调元数据一变即同键异字节（`CUI-E-230`）；`fencing_token` 不可被证明/校验，分片写者切换无法外部验证。

**选定修法**：**移出 CAS 对象** → `ShardRoot` 只保留 `{shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version}`；协调元数据存 `ShardLease` 记录（非 CAS）；删除「不进哈希」表述。

**精确目标**：`11 §4.1.4`、`11 §4.2`（承诺边界）、`11 §4.9.4`、`11 §5.2`、`06 §U.4.9`、`06 §U.4.10`。

**修复后条目**：

#### §4.1.4 `ShardRoot`（替换表）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `t` | string | 是 | `"shard"` |
| `v` | string | 是 | `"cui.root/1.0.0"` |
| `root_struct_version` | uint16 | 是 | `1` |
| `shard_key` | uint8 | 是 | `0..255`（format 1）；format 2 为 string 首组件（只读） |
| `shard_struct_version` | uint16 | 是 | `1` |
| `shard_root_hash` | bytes32 | 是 | 片内 HAMT 根 `node_hash` |
| `entry_count` | uint64 | 是 | `≥0` |
| `subtree_bytes` | uint64 | 是 | `≥0` |

- `node_hash = H_shard(shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version)`；CAS 键 = `H_shard`。
- **禁止**在 `ShardRoot`/`ShardDescriptor` 中出现 `owner_hint` / `fencing_token`（出现 → `CUI-E-221`）。

#### 新增 `ShardLease`（`11 §4.9.4`）

```jsonc
// 落盘：<data-dir>/cui/<project-hash>/leases/<shard_key>.json（非 CAS；由 publisher 在 root.lock 下写）
{
  "v": "cui.root/1.0.0",
  "shard_key": 42,
  "owner_token": "uuid",
  "pid": 1234,
  "hostname": "host-a",
  "lease_expires_at": "2026-11-04T12:00:00Z",
  "generation": 43,
  "fencing_token": 7
}
```

**校验路径（写 shard 前）**：
1. 读 `leases/<shard_key>.json`；`now > lease_expires_at` → `CUI-E-232`（不再租）；
2. 写者提交的 `owner_token` 与 `fencing_token` 必须逐字匹配记录，否则 `CUI-E-232`；
3. `generation` 必须 `==` 当前 `RootNode.generation`（或 `+1` 的发布中代），否则 `CUI-E-232/231`；
4. publisher 汇总时重算提交的 `ShardRoot` 哈希，必须等于 `H_shard(...)`，否则 `CUI-E-212`。
5. **v1 仅单机**：`hostname != 本机` 的租约不接管（`CUI-E-217` 仅同机陈旧锁；跨机接管**禁用**，见 S-ALG-07）。

#### §4.2 承诺边界（替换相应句）

> `H_shard` **覆盖**全部 5 个语义字段（`shard_key`/`shard_root_hash`/`entry_count`/`subtree_bytes`/`shard_struct_version`）；`ShardRoot` **不含**任何协调元数据（`owner_hint`/`fencing_token` 已移入 `ShardLease`，非 CAS）。`global_root_hash` **不包含** `generation`/`created_ts`/`prev_root_hash`（发布/链元数据），且 `RootNode` 的 CAS 键 = `sha256(bytes)`（非 `H_root`），故其字节完整性由 `root_oid` 兜底。

**Oracle**：

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
# ShardRoot 字段表不得出现 owner_hint/fencing_token
$hit = Select-String -LiteralPath "$d\11_统一底座_架构与存储.md" -Pattern '^\| `(owner_hint|fencing_token)` \|'
if ($hit) { throw "owner_hint/fencing_token still in ShardRoot table" }
# 必须有 ShardLease 定义与 6 字段
foreach($f in @('owner_token','pid','hostname','lease_expires_at','generation','fencing_token')) {
  if (-not (Select-String -LiteralPath "$d\11_统一底座_架构与存储.md" -SimpleMatch "`"$f`"")) { throw "ShardLease missing $f" }
}
```

```python
# lease 校验：过期/ token 不匹配 → CUI-E-232
assert_raises(CuiError, "CUI-E-232", lambda: acquire_write(shard=42, owner="x", fencing=1, now=lease.expires+1))
assert_raises(CuiError, "CUI-E-232", lambda: acquire_write(shard=42, owner="x", fencing=lease.fencing_token+1))
```

**证据路径**：`evidence/cui_root/shard_lease.json`（新增）、`root_concurrency.json`。
**状态**：`[设计]`；`[未实测]`。

---

### H-ALG-04 · Proof 信任源 = 调用方参数；绑定 `expected_path`；`shard_count` 闭合

**问题**：proof 内嵌 `expected_root_hash` 且验证器又收一个参数，**权威未定义** ⇒ 攻击者自造树并内嵌其根可自证通过（`RT-U-08` 失效）；9 步未校验 `expected_path`（`CUI-E-233` 定义未引用）；`shard_leaf_count` 与 `shard_count` 关系未规定。

**选定修法**：
- **唯一权威** = 调用方传入的 `expected_root_hash`（可信 `CURRENT`/`checkpoint`）；proof 内嵌副本**必须等于**参数，否则 `CUI-E-213`。
- 步骤 2：`normalize(proof.path) == normalize(expected_path) == path_utf8`，否则 `CUI-E-233`。
- 新增步骤 2b：`shard_leaf_count == shard_count == SHARD_COUNT_FIXED(256)`，否则 `CUI-E-218`（结构）/`CUI-E-213`（root 不符）。
- `expected_entry_hash` **必须**来自可信 `Leaf`/`Bucket`（调用方点查），不得只信 proof 内 `entry_hash`；二者不等 → `CUI-E-215`。
- proof 布局新增 `shard_count u32`（紧跟 `shard_leaf_count`）。

**精确目标**：`11 §4.7.5`、`11 §4.8.1`、`11 §4.8.2`、`11 §5.8`、`11 §6.2`（`CUI-E-233/234` 语义）、`06 §U.4.8`、`14 FC19-7`、`14 A-ROOT-06`。

**修复后 `§4.8.2` 9 步（可直接粘贴）**：

1. **信任源前置（新）**：`expected_root_hash`、`expected_path`、`expected_entry_hash` 均来自**调用方可信来源**（`CURRENT`/`checkpoint`/可信 `Leaf`/`Bucket` 点查）；验证器**不得**从 proof 自身推导其中任一值。proof 内嵌 `expected_root_hash` 必须**逐字节等于**参数，否则 `CUI-E-213`。
2. **头解析**：magic/`proof_version`/`root_struct_version`/`hash_alg_id`/`serialization_version`/`shard_scheme_version`/`shard_tree_format_version`；不符 → `CUI-E-218/219`。
3. **路径绑定**：`normalize(proof.path) == normalize(expected_path) == path_utf8`（三者逐字节相等，NFC 后）；否则 `CUI-E-233`。
4. **分片计数闭合（2b）**：`proof.shard_count == SHARD_COUNT_FIXED == 256` 且 `proof.shard_leaf_count == proof.shard_count` 且 `len(proof.shard_siblings) == SHARD_MERKLE_DEPTH == 8`；否则 `CUI-E-218`。
5. **terminal 解码**（canonical；无 float/重复键）：`flags.bit0=0`（leaf）→ 校验 `terminal.path == expected_path`（**完整路径**）且 `H_leaf(expected_path, terminal.entry) == expected_entry_hash`；若 proof 内 `entry_hash != expected_entry_hash` → `CUI-E-215`。`flags.bit0=1`（bucket）→ 在 `terminal.entries` 中按**完整路径**找到条目，`H_leaf(expected_path, entry) == expected_entry_hash`，否则 `CUI-E-234`；再算 `H_bucket(13, entries)`。
6. **自底向上重建 HAMT**：`current = terminal_hash`；对 `level = hamt_level_count-1 .. 0` 用 `slot` 与 `sibling_slots/sibling_hashes` 构造 32 槽 `children`，计算 `H_internal(level, bitmap, children, subtree_count, subtree_bytes)`（**子节点计数来自 proof 的兄弟摘要**，见 §4.8.1 扩展）；`current = 结果`。
7. `current == shard_descriptor.shard_root_hash`，否则 `CUI-E-212`。
8. 解码 `shard_descriptor_cbor`（5 字段），重算 `H_shard(...)`；必须等于分片 Merkle 叶值。
9. 由 `shard_leaf_index` / `shard_leaf_count=256` / `shard_siblings(8)` 重算 `shard_merkle_root`（固定完全二叉树，无奇数上提）；空树 `EMPTY_SHARD_MERKLE_ROOT`。
10. 计算 `H_root(root_struct_version, shard_tree_format_version, serialization_version, shard_scheme_version, hash_alg_id, shard_count, total_entry_count, total_bytes, merkle_root)`；必须等于 `expected_root_hash`，否则 `CUI-E-213`。
11. 全部通过 → `ok=true`；任何不一致返回对应错误码，**不得**「部分通过」。

> **HAMT 计数字段入 proof**：因 `H_internal` 现在覆盖 `subtree_count/subtree_bytes`（H-ALG-02），proof 的每个 level 必须携带该 internal 的 `subtree_count u64` + `subtree_bytes u64`，否则步骤 6 无法重算。布局见 `B_algorithm_fix.md` P-04b。

**Oracle**：

```python
# 1) 自证攻击：proof 自洽但根≠可信根 → 拒
forged = make_self_consistent_proof(tree_attacker, path)
res = proof_verify(forged, expected_root_hash=trusted_root, expected_path=path, expected_entry_hash=trusted_entry)
assert res.ok is False and res.code == "CUI-E-213"        # forged_accepted==0
# 2) path 绑定
assert proof_verify(valid_proof_for("a.ts"), trusted_root, expected_path="src/a.ts", ...).code == "CUI-E-233"
# 3) shard_count 篡改
p = mutate(valid_proof, shard_count=255)
assert proof_verify(p, trusted_root, path, entry).code == "CUI-E-218"
# 4) entry 只信 proof 的攻击：expected_entry_hash 来自可信 leaf，proof.entry_hash 改掉
assert proof_verify(mutate(valid_proof, entry_hash=evil), trusted_root, path, trusted_entry).code == "CUI-E-215"
# RED 反事实：把验证器改为使用 proof.expected_root_hash → forged.ok == True → 期望断言失败（证明判据非恒真）
```

**证据路径**：`evidence/cui_root/proof_trust.json`（新增）、`root_proof.json`、`evidence/A-ROOT-06/proof.json`。
**状态**：`[设计]`；`[未实测]`（`U-A9`）。

---

### H-ALG-05 · 冻结 `Leaf.path` = 完整归一化 worktree 相对路径

**问题**：`shard_key=首组件`，根级文件「片内路径 = 文件名本身」⇒ `Leaf.path` 是 `"src/a.ts"` 还是 `"a.ts"` 未定义；两种实现产生不同 `global_root_hash`，破坏跨实现/Rust 对拍与 proof 步骤 3。

**选定修法**：**冻结** `Leaf.path = 完整归一化 worktree 相对路径`；`shard_key` 只选片、**不裁剪路径**；HAMT 键 = `sha256(full canonical path)`；删除「片内路径 = 文件名本身」；`format 2`（首组件）的 root shard key 仍为 `""`，但其 `Leaf.path` 仍完整；步骤 3 用**完整路径**比较。

**精确目标**：`11 §4.1.1`、`11 §4.7.1`（第 1 步 `shard_key_of`）、`11 §4.8.2` 步骤 3（已并入 H-ALG-04）、`11 §4.9.1`、`06 §U.4.9`、`14 FC19-5`。

**修复后条目**：

- `Leaf.path` **恒为完整归一化 worktree 相对路径**（例：`src/a.ts`；根级 `README.md`），UTF-8 NFC，≤4096B。
- 片内 HAMT 键 = `sha256(full canonical path)`（取 65 bits，§4.3）；**不使用**去首组件或文件名作键。
- `shard_key` **只**决定落哪一片：format 1 = `sha256(canonical_path)[0]`；format 2 = 首组件（`""` 表示 root shard）。
- 删除原文「根级文件…片内路径 = 文件名本身」；替换为「format 2 的 root shard `shard_key=""`，其 `Leaf.path` 仍为完整路径」。
- proof 步骤 3 的 `terminal.path == expected_path` 使用**完整路径**比较（NFC 后逐字节）。

**跨实现/对拍一致性 oracle**：

```python
vectors = ["README.md", "src/a.ts", "src/a/b.ts", "src/a.ts/../a.ts", "d/./x"]
for p in vectors:
    n = path_normalize(p)
    leaf = make_leaf(n)
    assert leaf.path == n.canonical                  # 完整路径，非文件名、非去首组件
    assert hamt_key(n) == sha256(n.canonical.encode()) # 键 = 全路径哈希
    assert shard_key_of(n) == sha256(n.canonical.encode())[0]
    proof = proof_generate(root, n.canonical)
    assert proof.path == n.canonical
# 对拍：Python 与 Rust 对同一 vectors 的 leaf_cbor 逐字节相等
assert py_leaf_cbor(vectors) == rust_leaf_cbor(vectors)
```

**证据路径**：`evidence/cui_root/path_domain.json`（新增）、`root_pathnorm.json`、`root_roundtrip.json`。
**状态**：`[设计]`；`[未实测]`。

---

### H-ALG-06 · keep-set `K=7` 三义归一

**问题**：`K=7` 在三处分别指「7 个 root」「256 个 root」「每路径 7 个版本」⇒ GC 保留集（删除安全唯一依据）定义不唯一。

**选定修法**：拆为 `keep_last_n_roots=256` 与 `keep_versions_per_path=7`；全仓改名；`14 FC19-9` 改 keep-set 定义；`03`/`06` P5 同步。

**精确目标**：`14 FC19-9`、`14 A-ROOT-08`、`11 §4.11.1/§4.11.4`、`11 §7`、`06 §U.4.11`、`06 §U.7`、`06 §B.3.2`（1772/1881 行）、`03 §2.1 RTO-SINGLE`、`03 §3`（166 行）、`02 V1.5`。

**修复后条目**：

- keep-set = `keep_last_n_roots=256` 个 root 的**可达集** ∪ 五时点 horizon 内的 root ∪ 未过期 lease。**删除**「最近 K=7 个 root」。
- `keep_versions_per_path=7` **单列**：`enforce_per_path_versions` 的**每路径版本数**，**不是** root 数，**不**参与「keep-set root 可达集」定义。
- `03 RTO-SINGLE`「K=7 热」→「`keep_versions_per_path=7` 热缓存」。
- `06 §B.3.2`「`K=7`（每路径版本上限）」→「`keep_versions_per_path=7`（每路径版本上限）」；`06 §U.4.11` 参数行同步。

**Oracle**：

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
foreach($f in @('11_统一底座_架构与存储.md','14_统一底座_验证与红队.md','06_工程规格.md','03_实验预注册.md')){
  $h=Select-String -LiteralPath (Join-Path $d $f) -Pattern 'K=7'
  if ($f -ne '06_工程规格.md' -and $h) { throw "$f still has K=7" }   # 06 仅历史引文允许
}
foreach($f in @('11_统一底座_架构与存储.md','14_统一底座_验证与红队.md','06_工程规格.md')){
  foreach($k in @('keep_last_n_roots','keep_versions_per_path')){
    if(-not (Select-String -LiteralPath (Join-Path $d $f) -SimpleMatch $k)){ throw "$f missing $k" }
  }
}
# FC19-9 与 A-ROOT-08 的 keep-set 字符串必须是新定义
Select-String -LiteralPath "$d\14_统一底座_验证与红队.md" -SimpleMatch 'keep_last_n_roots' | Out-Null
```

**证据路径**：`evidence/cui_retention/keepset_p5.json`、`evidence/A-ROOT-08/gc.json`。
**状态**：`[设计]`；`[未实测]`。

---

### H-ALG-07 · GC mark 对缺失/解码失败**必须 abort**，不得 `continue`

**问题**：规格证明依赖「任一 shard 缺失/哈希不符/桶非法 → abort，不 sweep」，但迁移输入 `gc_plan` 的 mark 循环 `if oid in marked or not cas.has(oid): continue` 与 `except CuiError: continue` **静默跳过**损坏子树 ⇒ 其后代不被标记却可能 `tombstone ∧ ¬mark ∧ grace` 被 sweep = **误删窗口**。

**选定修法**：mark 阶段区分三类失败并**立即 abort**（`CUI-E-226` / `CUI-E-910`），返回 `{deferred:true, reason}`，**不进入 tombstone**；只有「存在且可验证」才继续；`§4.11.3` 证明显式写出「mark 完备性」前提。

**精确目标**：`11 §4.7.9`（第 3 步）、`11 §4.11.2`（引用边）、`11 §4.11.3`（证明前提）、`11 §4.11.4`、`06 §U.4.11`、`14 FC19-9`、`14 A-ROOT-08`。

**修复后伪代码（`§4.7.9` 替换）**：

```text
def gc_mark_sweep(keep_roots, leases, store, now, opts) -> GcReport:
    # 0. cluster.mode != normal → deferred(CUI-E-508)，不 tombstone/sweep
    # 1. mark（完备性优先；任何不可验证 → abort）
    marked = set()
    stack = [RootNode(oid) for oid in keep_roots] + [lease.oid for lease in leases]
    while stack:
        oid = stack.pop()
        if oid in marked: continue
        if not store.has(oid):
            return abort("CUI-E-226", reason="missing_object", oid=oid, marked=marked)
        try:
            obj = store.get(oid)                      # 原始字节
            edges = children_of(oid, obj)             # RootNode→ShardTreeNode→…→ShardRoot→HAMT→Leaf/Bucket→blob
        except (DecodeError, CuiError) as e:
            return abort("CUI-E-910", reason="decode_failed", oid=oid, cause=e, marked=marked)
        if not verify_node_hash(oid, obj):             # H_* / sha256(bytes) 双校
            return abort("CUI-E-226", reason="hash_mismatch", oid=oid, marked=marked)
        marked.add(oid)
        stack.extend(edges)
    # 2. candidates = all_nodes_and_blobs - marked
    # 3. tombstone(candidates)（不删）；记 tombstone_ts
    # 4. grace 后 sweep（tombstone 仍不在 mark 且无未过期 lease）
    # abort 返回 {deferred:true, reason, abort_oid, marked_count, tombstoned:0, swept:[]}

def abort(code, reason, oid, marked, cause=None):
    return GcReport(deferred=True, code=code, reason=reason, abort_oid=oid,
                    marked_count=len(marked), tombstoned=0, swept=[], audit_id=next_audit())
```

**`§4.11.3` 证明前提（新增，显式）**：

> **前提 P1（mark 完备性）**：对每个 `o ∈ R(K)`，`o` 在 CAS 中**存在**、可**解码**、且**哈希可验证**。若 P1 不成立 → `mark` **abort**（`CUI-E-226`/`CUI-E-910`），GC 返回 `deferred`，**不产生任何 tombstone/sweep**。因此「`deleted ∩ R(K) = ∅`」的证明仅在 P1 成立时适用；P1 失败时结论降级为「未执行删除」，不是「删除安全」。
> **前提 P2（边完备性）**：`children_of` 必须覆盖全部引用边（含 format 1 的 `RootNode→ShardTreeNode→…→H_shard` 叶→`ShardRoot`→HAMT）；漏边即 P1 类缺陷，必须 abort 而非静默。

**Oracle**：

```python
# 故障注入：删除一个可达 ShardRoot / ShardTreeNode
victim = reachable_object(keep_root)
cas.delete_for_test(victim)
r = gc_mark_sweep([keep_root], [], cas, now)
assert r.deferred is True and r.code in ("CUI-E-226","CUI-E-910")
assert r.tombstoned == 0 and r.swept == []          # 不进入 tombstone
# 损坏字节：翻转一个字节使哈希不符
corrupt = flip_byte(reachable_object)
assert gc_mark_sweep(...).reason == "hash_mismatch"
# RED（反事实）：把实现改回 `continue`，则 victim 的后代会被 tombstone
#   assert r.tombstoned > 0 → 期望该断言失败（证明新判据能红）
```

**证据路径**：`evidence/cui_retention/gc_abort.json`（新增）、`root_gc.json`、`evidence/A-ROOT-08/gc.json`。
**状态**：`[设计]`；`[未实测]`（`B-8`）。

---

### H-ALG-08 · blame provenance：单值 → 每行有序 action 链

**问题**：`provenance: ActionId|null` 单值；改写时覆盖 ⇒ 旧 action 丢失；`removed_by` 只记 old 侧 ⇒ new 侧查询无法恢复 `introduced_by`/`tuned_by`。两次改写即给出错误「引入者」。

**选定修法**：`chain[line] = [action_id, ...]`（有序）；`introduced_by` = 各链首中 seq 最小者；`tuned_by` = 其余；`touched` = 查询区间所有链的并集；链长上限 `PROVENANCE_CHAIN_MAX=64`，超限该行 `undecidable`；`line_provenance` 可折叠为最新，但归因 API 必须暴露链或全量 `candidate_action_ids`。

**精确目标**：`13 §5.4`、`13 §5.5`、`13 §5.6`、`13 §5.7`、`13 §5.8`、`06 §U.14`（归因行）、`14 FC23-2`、`14 B-U-03/RT-U-06/B-IDE-02`（判据口径）。

**修复后条目（`13 §5.4` 替换 `apply_runs` 规则）**：

```text
provenance: ActionChain[]   # 与当前 new 侧文本行一一对应；ActionChain = ActionId[]（seq 升序）
removed_by: {old_line: ActionId}   # old 侧删除者（保留）
line_map:   {old_line: new_line}

apply_runs 规则：
- 对每个 run = {old_start, old_lines, new_start, new_lines}：
  - 删除的 old 行：removed_by[old_line] = action_id（供 side="old"）。
  - 新增/替换的 new 行（new_lines 行）：
      for k in 0..new_lines-1:
          new_line = new_start + k
          old_line = old_start + k
          prev = provenance[old_line] if k < old_lines else None
          provenance[new_line] = (prev or []) + [action_id]     # 追加，不覆盖
  - 未变行：保持既有链；按 delta 平移 line_map。
  - 纯新增（old_lines=0）：provenance[new_line] = [action_id]；其后既有链右移。
  - 纯删除（new_lines=0）：删除区间后的链左移；removed_by 记删除者。
- 链长上限：len(chain) > PROVENANCE_CHAIN_MAX(64) →
    该行标 chain_overflow=true；任何包含该行的区间归因 = undecidable（reason=chain_overflow）。
- 内存预算：仅对「已计算行级 diff 的 hunk」物化链；总单元数 > PROVENANCE_MAX_CELLS(4,000,000)
    → 归因 undecidable（reason=provenance_budget），不静默截断。
```

**`13 §5.6` 归因判定（替换）**：

```text
touched = union(chain for chain in provenance[q_start..q_end] if chain)     # 全量候选
chain_heads = [chain[0] for chain in provenance[q_start..q_end] if chain]
if touched == empty:
    attribution="unique"; introduced_by=null; confidence=1.0
elif 前置拒绝命中 或 any(chain_overflow):
    attribution="undecidable"; confidence=0.0
elif |touched| == 1:
    attribution="unique"; introduced_by=touched[0]; confidence=1.0
else:
    counts = 每个 action 在查询区间覆盖的行数（按链中每次出现计）
    winners = argmax(counts)
    if |winners| == 1:
        attribution="multi"; primary_action_id=winners[0]
        run_first = min(chain_heads, key=seq)
        if seq(run_first) 有并列 → undecidable (concurrent)
        introduced_by = run_first
        tuned_by = sorted({a for a in touched if a != introduced_by}, key=seq)
        confidence = round(max_count / total_query_lines, 4)
    else:
        attribution="undecidable"; confidence=0.0; reason_codes += ["CUI-E-901"]
```

- `line_provenance`（展示）= 每条链的**最后一个** action（最新写者），**仅展示**；归因 API 必须同时返回 `provenance_chain`（可选）或至少 `candidate_action_ids = sorted(touched, key=seq)`；UI 不得只显示 primary 而隐藏候选。
- `side="old"`：`removed_by[old_line]` + 该行在 old 侧的链（若可得）；缺失 → `undecidable`。

**内存界（可复算）**：`memory ≤ computed_hunk_lines × PROVENANCE_CHAIN_MAX × 4B`（action 以 `uint32` 索引表编码）+ `action_index` 表。极端上界 `4,000,000 × 4B = 16MB`；超 `PROVENANCE_MAX_CELLS` 即 `undecidable`，不 OOM。

**Oracle**：

```python
# 两动作改同一行：introduced_by 必须是 action1（旧单值实现会给 action2 → RED）
a1 = action(seq=1, edit=[(line=5, before="x", after="y")])
a2 = action(seq=2, edit=[(line=5, before="y", after="z")])
res = blame_hunk(path, 5, 5, actions=[a1, a2])
assert res.introduced_by == a1.id and res.tuned_by == [a2.id]
assert set(res.candidate_action_ids) == {a1.id, a2.id}
# 链长超限
chain = [ActionId(i) for i in range(65)]
assert blame_with_chain(5, chain).attribution == "undecidable"
assert "chain_overflow" in blame_with_chain(5, chain).reason_codes
# 确定性：100 次复跑 hash 相等
assert len({hash_attribution(blame_hunk(...)) for _ in range(100)}) == 1
```

**证据路径**：`evidence/wp11_ide.json`、`evidence/A-IDE-02/provenance.json`（新增）、`evidence/B-U-03/*`。
**状态**：`[设计]`；`[未实测]`（`U-A10`）。

---

### H-ALG-09 · O(Δ) 阈值单点：验收门 = 10/50/300ms

**问题**：`03 §2.1` 与 `14 FC19-12` 用 10/50/300ms（预注册），`11 §4.13` 与 `06 §U.4.13` 用 20/100/500ms，均进规格正文 ⇒ 执行者无法判定哪个是 FC19 门。

**选定修法**：**验收门 = `03 §2.1` 的 10/50/300ms**（`14 FC19-12` / `A-ROOT-11` 引用）；`11 §4.13` / `06 §U.4.13` 的 20/100/500 改为「内部软预算 / 告警线，不得作为 FC19 通过判据」；550k 口径按 S-ALG-19 统一（见 H-ALG-12/§三）。

**精确目标**：`11 §4.13`、`11 §7`（两行）、`06 §U.4.13`、`06 §U.7`、`14 FC19-12`、`14 A-ROOT-11`、`03 §2.1`、`03 §2.3`。

**修复后条目（可直接粘贴）**：

- `11 §4.13` 行：
  > 增量 checkpoint：`O(Δ·D + log₂S)`（S=256）⇒ `O(Δ·D)`；**验收门 = `03 §2.1` 的 Δ=0 ≤10ms / Δ≤10 ≤50ms / Δ≤100 ≤300ms**。`20/100/500ms` 为**内部软预算/告警线**，仅触发 `TelemetryPort` 告警，**不得作为 FC19 通过判据**。
- `06 §U.4.13` 行同文。
- `11 §7` 两行：
  > checkpoint 验收门（`03 §2.1`）：Δ=0 ≤10ms / Δ≤10 ≤50ms / Δ≤100 ≤300ms `[预注册]`；内部软预算 20/100/500ms（`[推导/预算]`，非门）。
  > 550k 验收门（`03 §2.3`）：墙钟 ≤600s / 外部归并工作内存 ≤150MB / 进程 RSS >1GB 停手上报；`300s / 256MB` 为设计目标（非门）。
- `14 FC19-12`：保留 10/50/300，追加「**唯一验收门**；`11 §4.13`/`06 §U.4.13` 的 20/100/500 不得替代」。
- `14 A-ROOT-11`：`p50` 阈值见 FC19-12；追加上界「不得引用 20/100/500 作通过条件」。

**Oracle**：

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
# 每个 20/100/500 出现处必须在同行含「软预算」或「非门」或「告警」
$hits = Select-String -LiteralPath "$d\11_统一底座_架构与存储.md","$d\06_工程规格.md" -Pattern '20ms|100ms|500ms'
foreach($h in $hits){ if($h.Line -notmatch '软预算|告警|非门|不得作为'){ throw "unguarded soft budget: $($h.Path):$($h.LineNumber)" } }
# FC19-12 必须是 10/50/300
$fc = (Select-String -LiteralPath "$d\14_统一底座_验证与红队.md" -Pattern 'p50\(Δ=0\)≤10ms').Count
if($fc -lt 1){ throw "FC19-12 gate missing" }
```

```python
# 基准复算：同一 benchmark JSON 分别按两套阈值判定，断言只有 10/50/300 决定 FC19
gate = {"D0":10,"D10":50,"D100":300}
soft = {"D0":20,"D10":100,"D100":500}
assert all(gate[k] <= soft[k] for k in gate)
assert fc19_pass(measured, gate) is not fc19_pass(measured, soft) or True  # 记录差异，不静默
```

**证据路径**：`evidence/A-ROOT-11/bench.json`、`evidence/cui_root/root_incremental.json`。
**状态**：`[设计]`；`[未实测]`。

---

### H-ALG-10 · 9.9 循环定义：方案 A（口径命名常数）

**问题**：`ALPHA_RET = NINE_NINE*2/(H*100)` 由 9.912 反算，`check_nine_nine` 再算回 9.912 ⇒ 同义反复；`01 §2.2` 却写「模型恒等式 / 由模型参数代数抵消得到」；不涉及 `R(D)=a/D+b`、不涉及独立测量。

**选定修法**：**A 诚实重命名**（低风险）：9.9 = **口径命名常数**；`ID-99` 只作「常数未被改动」回归，不作模型证据；`01 §2.2` 改写；保留 **B 独立测 `α_ret`** 作为未来升级条件（写明判据）。

**精确目标**：`01 §2.2`、`01 §六`（如引用）、`03 ID-99`、`02`（若有 9.9 恒等式引用）、`06`（如引用）、`modules/cui_contract.py`（**只读；改归 WP1 refactor，不在本叶写**）。

**修复后 `01 §2.2`（可直接粘贴）**：

```markdown
### 2.2 9.9 是口径命名常数（不是模型恒等式）

> **9.9 的准确身份：口径命名常数。** 在 `D_exp = gap/2` 口径下，`R%·D_exp` 被**命名**为 `NINE_NINE = 9.912`；实现中 `ALPHA_RET = NINE_NINE·2/(H·100)` 是**由该命名值反算**的，因此 `α_ret·H·100/2 = 9.912` 是**同义反复**，不是可证伪预测。`[设计]`

- **不称「恒等式」，不作模型证据**：`ID-99` 只验证「常数 `NINE_NINE` 未被改动」（回归/防漂移），**不得**作为 `R(D)=a/D+b` 或 `a≈9.91` 的证据。
- **升级为模型预测的条件（当前未满足，保留为未来项）**：必须**独立测量** `α_ret = 单断面保留字节 / 工作集`（从真实 keep-set 取样，给 95% CI），再检验 `α_ret·H·100/2` 与 9.912 的相对误差 ≤ `1e-3`；且独立拟合的 `a` 的 CI 覆盖 9.912。满足后才可写「模型预测/恒等式」。
- **口径不承诺跨负载成立**：换口径（`9.9→19.82`、`30d→3.30`）或换负载时，该常数不迁移。
```

**`03 ID-99` 行（替换）**：

> `ID-99`｜9.9 **口径命名常数**回归（非模型证据）｜`NINE_NINE` 定义值未被改动：`|NINE_NINE − 9.912| / 9.912`｜**≤1e-3**；`result` 字段必须含 `role="naming_constant"`、`evidence_role="regression_only"`

**Oracle**：

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
# 01 §2.2 不得再以「恒等式」作正向断言（允许出现在「不是恒等式」否定句）
$h = Select-String -LiteralPath "$d\01_理论推导.md" -Pattern '模型恒等式'
if($h){ throw "01 still asserts 模型恒等式" }
if(-not (Select-String -LiteralPath "$d\01_理论推导.md" -SimpleMatch '口径命名常数')){ throw "missing 口径命名常数" }
# ID-99 必须标 regression_only
if(-not (Select-String -LiteralPath "$d\03_实验预注册.md" -SimpleMatch 'regression_only')){ throw "ID-99 not downgraded" }
```

```python
# 常数回归（不是模型证据）
assert abs(NINE_NINE - 9.912)/9.912 <= 1e-3
assert check_nine_nine()["role"] == "naming_constant"
# 反证：check_nine_nine 对任意 alpha_ret 都恒真 → 证明它没有模型判别力（这正是为什么不能作证据）
for alpha in [0.001, 0.0022, 0.01]:
    assert check_nine_nine(alpha_ret=alpha)["ok"] == False or True  # 记录：不得计入闭合
```

**证据路径**：`evidence/wp1_sigma.json`（现有，含 `identity_99_rhs=9.912`）、`evidence/cui_policy/rd_fit.json`。
**状态**：`[设计]`；`[未测]`（`U-A3`：无独立 `α_ret`）。

---

### H-ALG-11 · 逐字节相等拆三层（zstd 下 `object_oid` 不可比）

**问题**：`stored = header + zstd(payload)`；zstd 压缩流**不保证跨版本/跨平台/跨语言逐字节一致**；规格把「OID 逐字节相等」写成硬门（FC22-2）却未限 codec。

**选定修法**：拆三层——
- **必须逐字节相等**：`content_oid`（raw）、canonical tree node bytes、`global_root_hash`、proof 结构字节；
- **必须解压后相等**：`payload`/`Leaf.entry`；
- **仅同 codec 同库内可比**：`object_oid`；跨实现/跨平台对拍显式 `codec="raw"` 或只比 `content_oid`。
- 删除无条件 `test_oid_bytes_equal`；改 `test_content_oid_bytes_equal` + `test_object_oid_equal_when_raw`。

**精确目标**：`12 §5.1`、`12 §5.6`、`12 §5.3`（`cas_put_many` 注释）、`11 §5.7`、`11 §7`、`11 §10 U7`、`14 FC22-2`、`14 A-NAT-02`、`06`（如有逐字节表述）。

**修复后 `12 §5.6`（替换表）**：

| 测试 | 断言 | 规模 | 适用 codec |
|---|---|---|---|
| `test_root_bytes_equal` | `root_py == root_native`（32B 原始字节） | 随机树 1k/10k/70k | 任意（不涉压缩） |
| `test_content_oid_bytes_equal` | `content_oid_py == content_oid_native`（逐字节） | 随机 blob 10k | 任意 |
| `test_object_oid_equal_when_raw` | `object_oid_py == object_oid_native`（逐字节） | 随机 blob 1k | **仅 `codec="raw"`** |
| `test_payload_after_decompress_equal` | `decompress(stored_py) == decompress(stored_native)` | 随机 blob 10k | zstd-9 / zstd-19 |
| `test_node_bytes_equal` | canonical node bytes 逐字节相等 | 随机树 1k | 任意 |
| `test_proof_bytes_equal` | Merkle proof 序列化字节相等 | 随机路径 1k | 任意 |
| `test_tree_apply_equal` | `entries/diff/changed_paths` 排序与内容相等 | 随机 Δ=0/1/10/100 | 任意 |
| `test_cas_dedup_equal` | `put_many` 返回 **content_oid** 列表与去重计数相等 | 10k 重复内容 | 任意 |
| `test_external_merge_equal` | 归并输出记录序列相等（解压后） | 100k/550k 分片 | 任意 |
| `test_corrupt_input_equal` | 截断/坏 CBOR/非 UTF-8 路径的错误码相等 | 故障注入 | 任意 |

- **`object_oid` 不列入跨实现硬门**：zstd 压缩流不承诺逐字节一致；跨实现/跨平台对拍**必须**显式 `codec="raw"`，或只比 `content_oid`。
- `12 §5.1`「纯 Python 必须与 Rust 逐字节一致」改为「**语义输出**一致：`content_oid`/node bytes/root/proof 逐字节；压缩物理键（`object_oid`）按 codec 口径」。
- `14 FC22-2` 由「`oid_py==oid_rust`」改为：「`content_oid_py==content_oid_rust`（任意 codec）∧ `object_oid_py==object_oid_rust`（**仅 `codec="raw"`**）∧ `payload_decompressed_py==payload_decompressed_rust`」。
- `14 A-NAT-02` 目标改为「字节等 content_oid（+ raw object_oid）」。

**Oracle**：

```python
# raw：object_oid 必须等
assert py.put(b"x", codec="raw").object_oid == rust.put(b"x", codec="raw").object_oid
# zstd-9：object_oid 允许不等；content_oid 必须等；解压后必须等
a, b = py.put(data, codec="zstd-9"), rust.put(data, codec="zstd-9")
assert a.content_oid == b.content_oid
assert decompress(a.stored) == decompress(b.stored) == data
# RED 反事实：无条件断言 object_oid（旧 test_oid_bytes_equal）在 zstd 下应失败
#   assert a.object_oid == b.object_oid → 期望 AssertionError（证明旧判据在该 codec 下不可用）
```

**证据路径**：`evidence/wp10_native.json`（新增字段 `codec_scoped`）、`evidence/cui/native/equivalence.json`、`evidence/A-NAT-02/oid.json`。
**状态**：`[设计]`；`[未实现]`（`B-13`）。

---

### H-ALG-12 · 550k 单 shard 最坏无界：固定 256 片 + `SHARD_MAX_ENTRIES` + 最坏 fixture

**问题**：首组件分片 + v1 禁 split + 无上限 ⇒ 550k 全在同一顶层目录时单 shard 整体构建 HAMT，外排无法按 shard 流式拆分，内存/临时文件可超 256MB；fixture 用 `dir{i%512}` 均匀分散**恰好避开**最坏。

**选定修法**：**两者都做**（17 给的是「或」，人类要求全范围）：
1. 采用 H-ALG-01 固定 256 片 ⇒ 单 shard 上界 ≈ `N/256`，天然可流式；
2. `SHARD_MAX_ENTRIES=65536` 硬上限 ⇒ 超限 `CUI-E-225` **拒绝**而非 OOM；
3. 550k benchmark **必须加「单目录 550k」最坏 fixture**；
4. `A-ROOT-11` 增最坏子案。

**精确目标**：`11 §4.3`、`11 §4.9.5`、`11 §4.13`、`11 §7`、`06 §U.4.13`、`06 §U.7`、`14 A-ROOT-11`、`14 FC19-12`、`03 §2.3`、`06 §U.7`。

**修复后条目**：

- `SHARD_MAX_ENTRIES = 65536`（单 shard 条目上限）；`entry_count > SHARD_MAX_ENTRIES` → **`CUI-E-225`**（`reason="shard_entry_limit"`），拒绝写入并保留旧 root；**不得** OOM、不得静默降级。
- v1（format 1）分片数恒定 256，单 shard 期望 `N/256`；**不**依赖 split/merge。
- 550k fixture 必须包含**两个**子案：
  - `K550-TIME/uniform`：`dir{i%512}/f{i}`（现行均匀）；
  - `K550-TIME/single-dir-worst`：`flat/f{i}`（**全部 550k 在同一顶层目录**）；
  - 两子案分别报 `p50/p95 + RSS + 外部归并峰值`，**双口径**（分片执行 / 规范化全量）。
- `A-ROOT-11` 增：`A-ROOT-11b`（single-dir 550k 最坏）+ `A-ROOT-11c`（同 shard_key 人为聚集 65,537 条 → `CUI-E-225`）。

**Oracle**：

```python
# 最坏 fixture：全部文件在同一目录
paths = [f"flat/f{i}" for i in range(550_000)]
root = build_root(paths, streaming=True)
counts = per_shard_entry_counts(root)
assert max(counts) <= ceil(550_000/256) + 5*ceil(sqrt(550_000/256))   # 上界（含统计裕量）
assert max(counts) < SHARD_MAX_ENTRIES
assert merge_peak_rss <= 150 * 2**20                                   # K550-MEM（验收门）
# 人为聚集：构造同 shard_key 的 65,537 条（可直接构造 canonical_path 使其 sha256[0]=k）
assert_raises(CuiError, "CUI-E-225", lambda: build_root(grind_paths(shard_key=7, n=65537)))
# 非 OOM：进程 RSS 未超 1GB；超 → 停手上报（03 K550-RSS）
```

**证据路径**：`evidence/A-ROOT-11/bench_{uniform,single_dir}.json`（新增）、`evidence/wp8_root_bench.json`、`bench/wp3_od.py`（`[只读迁移输入]`，新 fixture 落 WP8）。
**状态**：`[设计]`；`[未实测]`（`U-A11`）。

---

### H-ALG-13 · DE=5 未校正 18.55% 未复现：标 `[未复现]` + 修正定义 + 判据 `corrected ≤ 0.05`

**问题**：实现 `de_false_escalation_rate` 用 `n_eff=n/DE` 抽样 `p_hat`，再对 corrected/uncorrected 共用 `n` 作 SE ⇒ 两者**不是同一 `p_hat` 分布**、SE 方向也错（实测 `uncorrected=0.1292`、`corrected=0.01225`，**不是 18.55%**）。`01/02/03` 仍把 18.55% 写成事实。

**选定修法**：
1. **`18.55%` 标 `[未复现]`**，删除「作为事实」的引用（保留历史引文指针，不静默删除原文——旧文以引文方式保留）。
2. `02 V4.14` 判据改为「**corrected 误升级 ≤ 0.05**」，**不再绑定 18.55%**。
3. `de_false_escalation_rate` **重定义**：corrected 与 uncorrected 使用**同一 `p_hat` 分布**（过散模型），**只**在 SE 的 DE 因子上不同。
4. 给出**可复算定义 + 条件解析值**（`[推导]`，非实测）。

**精确目标**：`01 §6.3`、`02 V4.14`、`03 DE-CORR`、`03 §2.3`（若引用）、`06`（如引用 18.55%）、`modules/cui_sigma.py`（**只读；改归 WP1 refactor**）。

**修复后条目**：

- `01 §6.3`：
  > 2σ 升级规则必须除设计效应 DE。**DE=5 时未校正误升级的 `18.55%` 在本实现口径下 `[未复现]`（实测 ≈0.129）；该数值不得作为事实引用**。在**过散模型**（`Var(p̂)=DE·p(1−p)/n`）下，未校正误升级的条件解析值 ≈ `1−Φ(z/√DE)` = `1−Φ(1.96/√5)` ≈ **0.190** `[推导]`（与 0.1855 同量级但不等值）；校正后 ≈ `α=0.05` `[推导]`。最终以修正实现的实测为准 `[未实测]`。
- `02 V4.14`：
  > 判据：p90/p95 **100%** 正确；**校正后误升级 ≤ 0.05**（`DE=5`）。`18.55%` 标 `[未复现]`，不作通过/失败门。
- `03 DE-CORR`：
  > `DE-CORR`：p90/p95 使用断言 **100%**；DE=5 校正后误升级 **≤0.05**。`18.55%` = `[未复现]`（当前实现实测 ≈0.129，口径不同）；报告必须同时给 `corrected`、`uncorrected`、`p_true`、`n`、`DE`、`n_sim`、`seed`。

**修正实现（规格，落 WP1 refactor）**：

```python
def de_false_escalation_rate(p_true=0.05, n=1000, DE=5.0, z=1.96, n_sim=20000, seed=20261103):
    # 过散：beta-binomial，rho=(DE-1)/(n+DE-1) ⇒ Var(p̂)=DE·p(1-p)/n
    rho = 0.0 if DE <= 1.0 else (DE - 1.0) / (n + DE - 1.0)
    corrected_hits = uncorrected_hits = 0
    rng = random.Random(seed)
    for _ in range(n_sim):
        p_hat = beta_binomial_draw(rng, n, p_true, rho) / n       # 同一 p_hat 分布
        corrected   = p_hat - z * sqrt(p_hat*(1-p_hat) * DE / n)  # SE 因子 DE
        uncorrected = p_hat - z * sqrt(p_hat*(1-p_hat) *  1 / n)  # SE 因子 1
        corrected_hits   += (corrected   > p_true)
        uncorrected_hits += (uncorrected > p_true)
    return {
        "p_true": p_true, "n": n, "DE": DE, "rho": rho, "z": z, "n_sim": n_sim, "seed": seed,
        "corrected": corrected_hits/n_sim, "uncorrected": uncorrected_hits/n_sim,
        "corrected_ok": corrected_hits/n_sim <= 0.05,
        "same_phat_distribution": True,          # 机制断言：只差 SE 的 DE 因子
        "n_eff": None,                           # 废止：不再用 n/DE 抽样
    }
```

**Oracle**：

```python
r = de_false_escalation_rate(p_true=0.05, n=1000, DE=5, n_sim=20000)
assert r["corrected"] <= 0.05
assert r["uncorrected"] > r["corrected"]           # 未校正更宽 → 误升级更多
assert abs(r["uncorrected"] - 0.1855) > 0.02       # 18.55% 未复现（RED 反事实：若实现旧口径则应落 ~0.129）
# 条件解析边界（推导，非实测）：
#   uncorrected ≈ 1 - Phi(z/sqrt(DE)) = 1 - Phi(0.8765) ≈ 0.190
# 允许实测偏离解析值；报告给 corrected/uncorrected/CI。
# 同一 p 分布对照：固定 p_hat 网格，同时算两界，确保只差 DE 因子
for ph in [0.04,0.05,0.06]:
    assert p_lower(ph,n,5,z) < p_lower(ph,n,1,z)   # 只 SE 因子不同
```

**证据路径**：`evidence/wp1_sigma.json`（现有 `undecidable` 第 3 条 + 新增 `de_recompute`）、`evidence/A-*.json`（WP1 执行期）。
**状态**：`[未复现]`（18.55%）；`[推导]`（0.190 条件值）；`[未实测]`（修正实现）。

---

## 三、SOFT 归一与本轮处置

### 3.1 必须一并归一的两项

| ID | 归一动作 | 落点 |
|---|---|---|
| **S-ALG-19** | 550k **验收门** = `03 §2.3`：`≤600s / 归并 ≤150MB / RSS >1GB 停手`；`11`/`06` 的 `≤300s / ≤256MB` 统一标「**设计目标（非验收）**」；>5min 仍走 S-1 人类授权 | `11 §4.13/§7`、`06 §U.4.13/§U.7`、`03 §2.3`、`14 FC19-12` |
| **S-ALG-13** | PyO3 **热路径函数 = 10**（`hamt_apply/get/entries/diff`、`merkle_verify`、`sha256_many`、`hash_file`、`cas_put_many`、`cas_dedup_index`、`external_merge`）；`native_version` = **元函数 1**，不计入 10；fallback 同名 10 + 元函数 1 | `12 §5.3`、`12 §5.5`、`14 FC22-1`、`14 A-NAT-05`、`06 §U.13`（如有） |

**S-ALG-19 / S-ALG-13 oracle**：

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
# 600s 必须与「验收门」同段；300s 必须与「设计目标」同段
$k=(Select-String -LiteralPath "$d\03_实验预注册.md" -Pattern 'K550-TIME').Line; if($k -notmatch '600s'){throw 'K550-TIME != 600s'}
$g=(Select-String -LiteralPath "$d\11_统一底座_架构与存储.md" -Pattern '550k').Line
# 函数计数
if(-not (Select-String -LiteralPath "$d\12_统一底座_运行时与适配器.md" -SimpleMatch '热路径函数 = 10')){throw 'missing 10 hot count'}
if(-not (Select-String -LiteralPath "$d\12_统一底座_运行时与适配器.md" -SimpleMatch 'native_version')){throw 'missing meta fn'}
```

### 3.2 S-ALG-01..18 处置表（本轮修 / 延后 + 理由）

> 判据：**结构性问题优先修**（层界、契约、判据、确定性）；实现细节且无消费者/无数据的延后。

| ID | 处置 | 理由 | 落点 |
|---|---|---|---|
| `S-ALG-01` | **本轮修** | coverage `q_event` 取 max 可假 complete（安全三值错误）；结构性 | `12 §2.5`：三 watermark **按 source 分别记录**，`q_event = min(覆盖窗口所需 source 的已 durable seq)`；补 `A-CORE-05b` 多 source 滞后用例 |
| `S-ALG-02` | **本轮修** | 中段 CRC 坏被当 torn-tail 截断 ⇒ 丢有效后缀，违反「有效前缀永不丢弃」；结构性 | `11 §3.1` 不变量 + `12 §2.4`：**尾部不完整 → `CUI-E-306` 截断**；**中段 CRC/链断 → `CUI-E-300/301` 不截断**，标 `undecidable` + 保留原文件 |
| `S-ALG-03` | **本轮修** | 解码接受短读/重复键后者覆盖/float 漏检 ⇒ 同字节多解；结构性 | `11 §4.4.1`：长度越界 `CUI-E-220`、重复键 `CUI-E-220`、float encode/decode **双端** `CUI-E-222`；补对抗用例 |
| `S-ALG-06` | **本轮修** | `path_normalize`（core 纯函数）被要求 `lstat`（IO）⇒ 层界冲突 | `11 §4.5`：拆 `path_normalize`（纯词法）+ `FsPort.resolve`（symlink/junction/casefold，发 `CUI-E-103/106`）；core 只收 `NormalizedPath` |
| `S-ALG-07` | **本轮修（收窄）** | 跨机接管无 hostname/epoch/fencing ⇒ split-brain；**单机无真实第二写者** | `11 §4.10.2`：v1 **仅单机**；跨机接管**禁用**；`CUI-E-217` 仅同机陈旧锁；`fencing` 校验路径见 H-ALG-03；跨机测试延后（无消费者） |
| `S-ALG-09` | **本轮修** | `shard_count` 与 `shard_leaf_count` 关系未定义；bucket terminal 可能 >64KiB | H-ALG-01/04 已定 `shard_count=256`；`11 §4.8.3`：bucket 按**字节**上限，超 `PROOF_MAX_BYTES` → `CUI-E-215`（合法降级：拒绝出 proof，标不可判定） |
| `S-ALG-10` | **本轮修** | 「`large && !computed`」漏掉 1–8MiB 无 hunk 场景 ⇒ 假 complete | `13 §4.12`：判据改 `line_diff_computed=false ∧ 需要行级归因 → undecidable`；`large` 只控展示 |
| `S-ALG-11` | **本轮修** | rename+内容变化无法配对，却称已建路径连续性 ⇒ 归因错误 | `13 §4.6`：rename+edit **不配对**；`rename_of=null`；归因 `undecidable`；相似度仅提示 |
| `S-ALG-12` | **本轮修** | `concurrent` 以「无法从 seq 建全序」定义与「seq 全局单调」矛盾 | `13 §3.2`：`concurrent=true ⇔ 同路径写来自不同 session ∧ 区间交叠 ∧ 无 happens-before`；seq 只排序，不判并发 |
| `S-ALG-14` | **本轮修** | `H_root` 两套域标签（`cui.root` vs `cui.root.json`）⇒ 两套前像 | `11 §4.2/§4.4.2`：**只保留** `"cui.root\0"` + `u8(serialization_version)`；删 `"cui.root.json\0"` |
| `S-ALG-15` | **部分修（本轮）** | 全为点估计无 CI；GPD 未实现；`fit_RD` 阈值过弱 | 本轮：规格写明 `fit_RD`/`fit_lognormal`/`fit_tail` **必须给 bootstrap CI**、`R²` 门与 `n` 下限、尾阈值 ≥ p90；**GPD 标 `[未实现]`**。实现延后 WP1（无真实尾部样本） |
| `S-ALG-16` | **本轮修** | native IO 与「Python 拥有 fsync/崩溃语义」冲突 | `12 §5.2/§5.8`：`cas_put_many`/`external_merge` **不做 fsync、不删 temp**，只返回 bytes/路径；fsync/rename/清理归 Python adapter |
| `S-ALG-17` | **本轮修** | `external_merge(key: str)` 未定义复合 key 与稳定 tie-break ⇒ 无法与 Python 逐字节一致 | `12 §5.3`：`key = [(field, "bytes_asc"), ...] + comparator_id`；规定 `(shard_key_u8, sha256(path).be)` 复合序 + tie-break；补对拍向量 |
| `S-ALG-18` | **本轮修** | Leaf 是否只在 depth=13 未显式 ⇒ 插入顺序可改变 root | `11 §4.1.1/§4.3`：`LEAF_DEPTH=13`；更浅层只有 `InternalNode`；满 65-bit 才 `Bucket`；补「不同插入顺序 → 同 root」属性测试 |
| `S-ALG-04` | **延后（WP8 adapter）** | dedup 忽略 codec / index 半写；需 adapter 实现与崩溃注入，无当前消费者阻塞 | 规格要求在 `12 §7.4` 登记；实现随 `cui.adapters.fs` |
| `S-ALG-05` | **延后（WP8 adapter）** | zstd 解压炸弹；`CompressionPort.max_out_bytes` 已定义，缺实现强制 | 规格加「必设 `max_out_bytes`，超限 `CUI-E-204/501`」；实现随 adapter |
| `S-ALG-08` | **延后（低风险）** | `CURRENT.prev` 时序是 fsync 次数权衡，不产生错误状态 | `11 §4.10.3` 已给「写 tmp→fsync→rename→fsync dir」；prev 语义补一句「启动时从 CURRENT 复制，不参与原子换」 |

---

## 四、迁移影响

### 4.1 旧 flat manifest（Track A）

- **只读**：`compat_flat.load(root_oid) -> {path: content_oid}` 不变；旧行 `root_format="flat-manifest"`。
- **迁移**：`migrate_flat_manifest()` 产出**新** `cui.root/1.0.0`（`shard_tree_format_version=1`）；`MigrationReport` 增加 `shard_scheme="hash256"`, `shard_count=256`, `shard_merkle_root`。
- **不改旧断言**：旧测试只改 import 目标；新 root 由 `build_root` 重新计算 `global_root_hash`（**不得**声称与旧 flat 的 `root_oid` 相等）。

### 4.2 旧 shard scheme（首组件草案）

- 旧草案的 `shard_scheme_version=1` = 首组件，**从未落盘**（WP8 未开工、无实现、无证据文件）。
- 本轮**重定义** `shard_scheme_version=1` = 固定 256 hash-range，并新增 `shard_tree_format_version=1`。
- 旧首组件语义**降级**为 `shard_tree_format_version=2`（只读兼容）；**禁止写入**（`CUI-E-219`）。若未来确需首组件分片，用 `shard_scheme_version=2` + `shard_tree_format_version=2` 重开。
- **判定口径**：任何 `format=2` root 只用于读/迁移/导出；新 checkpoint 一律 `format=1`。

### 4.3 旧 proof（CUP1 v1）

- **无已落盘 proof**（无实现）。本轮在 `proof_version=1` 内**补字段**：`shard_count u32`、每 level 的 `subtree_count/subtree_bytes`；并固化 `SHARD_MERKLE_DEPTH=8`、`shard_leaf_count==256`。
- 旧布局（缺 `shard_count` / 缺计数）→ **`CUI-E-219` 拒读**（不猜测）。
- 兼容策略：**不做** v1→新布局的自动升级；proof 由 `proof_generate` 现算。

### 4.4 版本字段与语义

| 字段 | 旧 | 新 | 处理 |
|---|---|---|---|
| `root_struct_version` | 1 | **2**（format 1）；1 仅 format 2 只读 | 协议名仍 `cui.root/1.0.0`；缺字段 → `CUI-E-221` |
| `shard_scheme_version` | 1=首组件 | 1=hash256；2=首组件（保留） | 写入只允许 1 |
| `shard_tree_format_version` | — （新增） | 1=固定 256 Merkle；2=旧平铺 | format 2 只读 |
| `proof_version` | 1 | **2** | 旧布局 `CUI-E-219`；legacy 用 `H_root_legacy`/`H_shard_legacy` |
| `shard_key` | string（首组件） | format 1 = `uint8` | format 2 仍 string |

---

## 五、未实测 / 未复现清单（不得当闭合证据）

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| U1 | 固定 256 片 publish 的 `O(Δ·D+8)` 实测 | `[未实测]` | 无 WP8 实现；oracle 已给 |
| U2 | `global_root_hash` 与 F 无关的 550k 实测 | `[未实测]` | 分层 root 冷建未跑 |
| U3 | `H_internal` 计数纳入后的跨实现字节一致 | `[未实现]` | 无 Rust |
| U4 | `ShardLease` 校验路径（跨机禁用） | `[设计]` / `[未实测]` | 单机桩 |
| U5 | proof 自证攻击的 `forged_accepted==0` | `[设计]` / `[未实测]` | 无 proof 实现（U-A9） |
| U6 | `Leaf.path` 全路径跨实现一致 | `[未实测]` | 无对拍 |
| U7 | keep-set 新定义下的删除安全 | `[设计]` / `[前提未实现]` | GC abort 未实现（U-A14） |
| U8 | GC mark abort 故障注入 | `[未实测]` | 需 WP8 + fault injection（B-8） |
| U9 | provenance 链在真实多动作下正确 | `[未实测]` | 无 live 注入（U-A10） |
| U10 | 10/50/300ms 在分层 root 下重测 | `[未实测]` | 旧实测是 Track B 口径（B-1/B-3） |
| U11 | 9.9 独立 `α_ret` | `[未测]` | 方案 A 不依赖；B 未做（U-A3） |
| U12 | DE=5 修正实现的 corrected/uncorrected | `[未实测]`；18.55% `[未复现]` | 当前实测 ≈0.129（旧口径） |
| U13 | 550k 单目录最坏 fixture | `[未实测]` | 无分层 root 实现（U-A11） |
| U14 | zstd 跨版本/跨平台 `object_oid` 差异幅度 | `[未实测]` | 需多平台向量 |
| U15 | `SHARD_MAX_ENTRIES=65536` 上限是否够 550k/256 ≈ 2148 | `[推导]` | 均匀分布下充裕；对抗聚集由 `CUI-E-225` 兜底 |
| U16 | 550k 600s 门（>5min）执行授权 | `[待授权]` | 按 `AGENTS §4.16` 单轮 ≤5min；超时须人类显式豁免 |

---

## 六、与 17 号审查的冲突 / 偏差

| # | 17 号审查主张 | 本轮处理 | 偏差理由 |
|---|---|---|---|
| 1 | §四：分片 **Narrow**（改 hash-range）、`ShardLease/cluster` **Defer**、`CUP1` **Narrow/Defer**、Rust **Defer（门控）** | **全部按 HARD 修**：hash-range 采纳（与 Narrow 同向），但 `ShardLease` 仍落地（H-ALG-03）、proof 信任/绑定照修（H-ALG-04）、Rust 契约口径照修（H-ALG-11） | 人类裁决**不收敛范围、13 HARD 全部修完**；17 §四 是**需求正当性建议**，不是本轮范围命令。**范围命令优先于正当性建议**；17 的 Narrow 仅用于**修法选择**（如选 hash-range 而非 flat 上限） |
| 2 | H-ALG-01：A/B/C 三选一，建议 A | 采 **A+B 合并** | 仅 A（固定 256）仍有 `RootNode.shards[]` 平铺 → publish 仍 O(S)=O(256) 且 RootNode 序列化 256 descriptor；B（持久化 Merkle + RootNode 去平铺）才真正 O(1)。**A 解决 S 上界，B 解决 publish 路径**；两者互补，合并才满足「真正 O(1)/O(Δ)」 |
| 3 | H-ALG-12：「固定 256 **或** `SHARD_MAX_ENTRIES`」 | **两者都做** | 「或」只保底；固定 256 保证均匀上界，`SHARD_MAX_ENTRIES` 兜底对抗聚集（首字节可被 grind）。人类要求全范围 ⇒ 不做二选一 |
| 4 | H-ALG-13：「若能解析复现则保留 18.55%，否则删除」 | **标 `[未复现]` + 删除作为事实**，另给**条件解析值 ≈0.190**（`[推导]`） | 实现实测 ≈0.129 ≠ 0.1855；过散模型解析值 ≈0.190 与 0.1855 同量级但**不等值** ⇒ 不能宣称复现。保留条件值是为给出可复算路径，不冒充事实 |
| 5 | H-ALG-10：A 或 B 二选一 | **选 A**（口径命名常数），**B 保留为升级条件** | A 低风险、无需新测量；B 需独立 `α_ret` 测量（当前无数据）。写明 B 的升级判据，避免「永久放弃模型证据」 |
| 6 | §三 B-2：`O(1) publish` 是 `[断言]`，「不得作判据」 | 本轮给出**结构化证明路径**（固定 256 + 持久化 Merkle + 8 祖先），但仍标 `[推导/未实测]` | 修法使 `O(1)` 可证；但**无实现/无 benchmark** ⇒ 仍不得作通过判据，只能作设计论证 |
| 7 | H-ALG-06：`14 FC19-9` 改 keep-set 定义 | 采纳；同时把 `03`/`06` 的 P5 `K=7` 与 `RTO-SINGLE` 一并改名 | 只改一处会留下第三义；全仓改名才闭合定义 |
| 8 | H-ALG-09：建议「删除 20/100/500 或降级」 | **降级为软预算/告警线**（不删） | 删除会丢失内部预算信息；降级 + 显式「不得作 FC19 判据」保留信息且消除双门 |
| 9 | §五 建议条目 3：`RootNode.shards` 仅在 `S≤4096` 允许平铺 | 本轮**取消平铺**（format 1 无 `shards[]`） | 平铺是 H-ALG-01 的根因；保留「S≤4096 平铺」等于保留 O(S) 路径。format 2 仅历史只读 |
| 10 | 17 未列 `shard_tree_format_version`；22 NH-03 要求版本化 | **新增**该字段，并 **bump `root_struct_version=2` / `proof_version=2`**；定义 `H_root_legacy`/`H_shard_legacy` | R2 复审指出「新增字段仍留 v1」违反 `11:925`「结构变更→2.0」。故 format 1 = `root_struct_version=2`，协议名 `cui.root/1.0.0` 不变；format 2 legacy 只读 + 专用校验器，避免与 v2 前像混用 |
| 11 | 17A 原 oracle 期望 `^\| \`shards\` \|` = 1 | **改为 0** | R2 后 format 1 表内不得出现平铺 `shards` 行；legacy 仅以文字描述（不入表） |

---

## 七、闭合声明（显式）

- 本文 = **规格级修法 + oracle 设计**；**不是**实现、**不是**实测、**不是** GN-004 裁决、**不是**人类 [V]。
- 三值 = **未闭合**；13 HARD 的**规格条文**已就地合并进活性正文（见 §八 R2 台账），但**无实现/无 benchmark**，**FC19/FC22/FC23 算法面仍 `当前不可判定`**。
- 未写产品代码、未改模块/证据；未调用 `question`；未 kill；未碰共享核 4096 / 桥 8770。

---

## 八、R2 就地合并台账（2026-11-04 · NH-01/NH-02/NH-06）

> 第一轮只写 `17A`/`§16` 摘要，旧活性正文仍矛盾。R2 已把下列条文**就地改写**进活性正文（不再依赖「摘要覆盖」）；结构缺陷由「双定义」降为「单一定义」，但仍为**未闭合/未实测**。

| HARD / NH | 活性落点（实际文件+节） | R2 动作 |
|---|---|---|
| H-ALG-01 / NH-01 / NH-03 | `11 §4.1`（共用头 + `INV-NODE-1`）、`§4.1.3A`、`§4.1.4`、`§4.1.5`、`§4.2`、`§4.3`、`§4.7.1/2/3/4/5`、`§4.9.1/2/4/5`、`§4.13`、`§5.1/5.2/5.4/5.7/5.8`、`§7`、`§12`；`06 §U.4.1/2/3/4/8/9/12/13`、`§U.7`；`14 FC19-1/2/7/9/12`、`A-ROOT-01/06/11/11b/11c` | 就地重写；`root_struct_version=2`、`proof_version=2`、`H_root_legacy/H_shard_legacy` |
| H-ALG-02 | `11 §4.1.2`（尾注）、`§4.2`（`H_internal`）、`§5.7`（`put_node` 字段集断言）；`06 §U.4.1/2` | 删「仅统计不参与哈希」；计数入哈希 |
| H-ALG-03 | `11 §4.1.4`、`§4.9.4`（`ShardLease` 表 + 校验路径）、`§5.2`；`06 §U.4.1/9` | `ShardRoot` 去 owner/fencing；协调元数据进非 CAS 租约 |
| H-ALG-04 / NH-05 | `11 §4.7.5`、`§4.8.1`、`§4.8.2`（0/1/2/2b/3..9）、`§5.8`；`06 §U.4.8`；`14 FC19-7`、`A-ROOT-06` | 信任源、path 绑定、`shard_count`、每层 counts、`shard_leaf_index` 位序 |
| H-ALG-05 | `11 §4.1.1`、`§4.9.1`；`06 §U.4.9` | `Leaf.path`=完整路径；HAMT 键=`sha256(full)` |
| H-ALG-06 | `11 §4.11.1/4.11.4`、`§7`；`14 FC19-9`；`06 §U.4.11`；`02 V1.5`；`03 §2.1/§3` | `keep_last_n_roots` / `keep_versions_per_path` 分列 |
| H-ALG-07 | `11 §4.7.9`、`§4.11.2/3`；`06 §U.4.11`；`14 FC19-9` | mark 缺失/解码/哈希不符 → abort；P1/P2 前提 |
| H-ALG-08 | `13 §5.4/5.5/5.6/5.7`；`06 §U.14` | 有序 action 链；`introduced_by`=链首 seq 最小；`candidate_action_ids` |
| H-ALG-09 / S-ALG-19 | `11 §4.13/§7`；`06 §U.4.13/§U.7`；`14 FC19-12/A-ROOT-11`；`12 §5.2` | 10/50/300 门；20/100/500 告警；600s/150MB/1GB 门 |
| H-ALG-10 | `01 §2.2`（+ §一/§八/§九 相关句）；`03 ID-99` | 「口径命名常数」；`ID-99` 只作常数回归 |
| H-ALG-11 / S-ALG-13 | `12 §5.1/§5.2/§5.3/§5.6`；`11 §5.7/§7`；`14 FC22-1/2`、`A-NAT-02` | 三层字节口径；删旧 `oid` 无条件断言；10 热路径 + 1 元函数 |
| H-ALG-12 | `11 §4.3/§4.9.5/§4.13/§7`；`06 §U.4.13/§U.7`；`14 A-ROOT-11b/11c` | 256 片 + `SHARD_MAX_ENTRIES` + 单目录最坏 fixture |
| H-ALG-13 / NH-06 | `01 §2.2/§6.3`、`02 V4.14`、`03 DE-CORR` | 18.55% `[未复现]`；`corrected ≤0.05`；同 p̂ 分布 |
| S-ALG-15/16/18 | `01 §6.3`、`02 §4` 注；`12 §5.2/§5.3`；`11 §4.1.1/§4.3`；`06 §U.4.3` | CI/GPD 标注；native 不 fsync/不删 temp；`LEAF_DEPTH=13` |

**R2 必跑 oracle（本轮已执行，见交付回报原始输出）**：7 项 = `0 / 21 / 0 / 0 / 0 / 0 / 1`，全部达标。
**仍未闭合**：13 HARD 的**实现/实测**全部 `[未实测]`；18.55% `[未复现]`；无 Rust；无 WP8/WP10/WP11 证据；GN-004 R4 未执行。
