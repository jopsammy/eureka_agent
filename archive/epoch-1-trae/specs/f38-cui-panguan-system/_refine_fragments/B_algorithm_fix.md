# B_algorithm_fix · 算法 HARD 严格 patch 清单

> **来源**：`17A_算法HARD修复方案.md`（B 叶 / GL-FIX-FULL）。
> **性质**：**严格 patch 清单**，供 GL 合并；**只描述改动**，不改既有 spec 本体。
> **格式**：每条 patch 六字段 —— `目标文件 | 节/锚 | 旧片段（引文）| 新片段（完整可粘贴）| 理由 | oracle`。
> **三值**：**未闭合 / 未实测**；所有 oracle 未执行，统一 `[未实测]`。
> **纪律**：未写 `modules/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、`.trae/documents/**`；未调用 `question`；未 kill；未碰共享核 4096 / 桥 8770。

---

## 〇、Patch 索引（覆盖 11 / 12 / 13 / 14 / 06 / 01 / 02 / 03）

| ID | 目标文件 | 节/锚 | HARD/SOFT | 一句话 |
|---|---|---|---|---|
| P-00 | `11` | `§1.4` | 01/03 | 追加旧表述引文（平铺 shards / 首组件 / owner_hint），不删除 |
| P-01 | `11` | `§4.1.3A`（新增） | 01 | 新增 `ShardTreeNode` |
| P-02 | `11` | `§4.1.4` | 01/03 | `ShardRoot` 去 owner/fencing，`shard_key`→uint8 |
| P-03 | `11` | `§4.1.5` | 01 | `RootNode` 去 `shards[]`，加 `shard_tree_format_version`/`shard_merkle_root`，`shard_count=256` |
| P-04 | `11` | `§4.2` | 01/02/03 | 新 `H_internal`/`H_shardnode`/`H_shard`/`H_root` + 空叶常量 |
| P-04b | `11` | `§4.8.1` | 04 | proof 布局加 `shard_count` + 每层 counts |
| P-05 | `11` | `§4.1.2` 后 | 02 | `INV-NODE-1` + 新 `H_internal` 尾注 |
| P-06 | `11` | `§4.7.1` | 01/05 | `build_root` 第 1/4 步改 hash-range + shard Merkle |
| P-07 | `11` | `§4.7.2` 第 5 步 | 01 | publish O(Δ·D+8) |
| P-08 | `11` | `§4.7.3` | 01 | diff 按 shard Merkle 剪枝 |
| P-09 | `11` | `§4.7.5` | 04 | `proof_verify` 信任源前置 |
| P-10 | `11` | `§4.8.2` | 04/05 | 9 步精确修订（含 2b） |
| P-11 | `11` | `§4.9.1` | 01/05 | `shard_key_of` = sha256[0]；Leaf.path 完整 |
| P-12 | `11` | `§4.9.2` | 01 | 取消平铺 `ShardManifest`（format 1） |
| P-13 | `11` | `§4.9.4` | 03/07 | `ShardLease` 定义 + 校验路径 + 单机 |
| P-14 | `11` | `§4.11.1/3/4` | 06/07 | keep 参数拆分 + mark abort 前提 + 参数表 |
| P-15 | `11` | `§4.13` | 01/09/12/19 | 复杂度/阈值单点 |
| P-16 | `11` | `§5.1` | 01 | RootNode JSON 示例 |
| P-17 | `11` | `§5.2` | 01/03 | ShardDescriptor/ShardLease 示例 |
| P-18 | `11` | `§5.7` | 02/11 | `put_node` 字段集断言；`object_oid` 口径 |
| P-19 | `11` | `§7` | 09/12/19 | 预算表两套阈值标注 |
| P-20 | `11` | `§12` | 01/06 | 自检清单：6 类节点、256 片、双参数 |
| P-21 | `11` | `§4.5.1/§4.5.3` | S-06 | `path_normalize`（纯）+ `FsPort.resolve`（IO） |
| P-22 | `11` | `§3.1` 不变量 | S-02 | 中段 CRC 坏 ≠ torn tail |
| P-23 | `11` | `§4.4.1` | S-03 | 解码严格：短读/重复键/float |
| P-24 | `11` | `§4.10.2` | S-07 | v1 仅单机、跨机接管禁用 |
| P-25 | `12` | `§2.5` | S-01 | 三 watermark 分 source + min |
| P-26 | `12` | `§5.1/§5.6` | 11 | 逐字节三层口径 + 测试改名 |
| P-27 | `12` | `§5.2/§5.3` | S-16/S-17 | native 不 fsync/不删 temp；复合 key |
| P-28 | `12` | `§5.3/§5.5` | S-13 | 10 热路径 + 1 元函数 |
| P-29 | `13` | `§3.2` | S-12 | `concurrent` 定义 |
| P-30 | `13` | `§4.6` | S-11 | rename+edit 不配对 |
| P-31 | `13` | `§4.12` | S-10 | `line_diff_computed` 替代 `large` 键 |
| P-32 | `13` | `§5.4` | 08 | provenance 链重放 |
| P-33 | `13` | `§5.5/§5.6/§5.7/§5.8` | 08 | 链式归因、上限、候选暴露 |
| P-34 | `14` | `FC19-1/2/9/12` | 01/06/09/12 | 字段集/keep-set/阈值 |
| P-35 | `14` | `FC19-7` / `A-ROOT-06` | 04 | proof 信任/绑定 oracle |
| P-36 | `14` | `FC22-1/2` | 11/S-13 | 10+1 函数；三层字节 |
| P-37 | `14` | `A-ROOT-08/11`、`A-NAT-02` | 06/09/11/12 | 子案与口径 |
| P-38 | `06` | `§U.4.8/9/11/13`、`§U.7`、`§U.14`、`§B.3.2` | 全部 | 摘要同步 |
| P-39 | `01` | `§2.2` | 10 | 9.9 = 口径命名常数 |
| P-40 | `01` | `§6.3` | 13 | 18.55% `[未复现]` + 条件值 |
| P-41 | `02` | `V4.14`（含 `V1.5`） | 13/06 | 判据 `corrected ≤0.05`；K=7 改名 |
| P-42 | `03` | `ID-99` | 10 | 常数回归 |
| P-43 | `03` | `DE-CORR` | 13 | 18.55% 下线、双值报告 |
| P-44 | `03` | `§2.1 RTO-SINGLE`、`§3` | 06 | `keep_versions_per_path=7` |

---

## P-00 · `11_统一底座_架构与存储.md` · `§1.4`（append-only 旧引文）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§1.4 旧表述引文`
- **旧片段（引文）**：`§1.4` 现有「旧引文 1/2/3/4」块末。
- **新片段（完整可粘贴）**：

```markdown
> **旧引文 5（本文件 v1 原文，2026-11-03；历史引文，非活性）**：「`shard_key` | string | 是 | 首组件（§4.9）；根级文件 = `""`；≤255B」；「`shards` | `ShardDescriptor[]` | 是 | 按 `shard_key` UTF-8 字节升序；`""` 最前」；「`owner_hint` | string/null | 否 | 仅提示；权威 = lease」。
> **取代**：`shard_scheme_version=1` 重定义为**固定 256 片 hash-range**（`shard_key: uint8`）；`RootNode` **不再含平铺 `shards[]`**，改 `shard_count=256` + `shard_merkle_root`；`owner_hint/fencing_token` 移入 `ShardLease`（非 CAS）。首组件分片降级为 `shard_tree_format_version=2`（只读）。
```

- **理由**：`rules-5` 要求旧表述保留、不静默删除；H-ALG-01/03 属语义重定义，必须留痕。
- **oracle**：`Select-String 11 -SimpleMatch '旧引文 5'` 命中 1；同文件 `shard_tree_format_version=2` 出现 ≥1。`[未实测]`

---

## P-01 · `11` · `§4.1.3A`（新增 `ShardTreeNode`）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.1.3A`（紧接 `§4.1.3 CollisionBucket` 之后）
- **旧片段（引文）**：无（新增节）。
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.1.3A ShardTreeNode」` 表 + 三条要点（`node_hash = H_shardnode`；固定完全二叉树 depth 8 无奇数上提；`EMPTY_SHARD_LEAF(i)` / `EMPTY_SHARD_MERKLE_ROOT`）。
- **理由**：H-ALG-01 需要持久化 shard Merkle 的中间节点承载 O(log 256) 更新；否则 publish 必须重算 O(S)。
- **oracle**：`grep -c 'cui.shardnode' 11` ≥1；`grep 'ShardTreeNode' 11` 在节点类型表出现；`SA-U-05` 由 5 类改 6 类（见 P-20）。`[未实测]`

---

## P-02 · `11` · `§4.1.4`（`ShardRoot` 去协调元数据）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.1.4 ShardRoot`
- **旧片段（引文）**：
  > 「| `shard_key` | string | 是 | 首组件（§4.9）；根级文件 = `""`；≤255B |」…「| `owner_hint` | string/null | 否 | 仅提示；权威 = lease |」「| `fencing_token` | uint64 | 否 | 默认 `0`；集群写者使用 |」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-03「§4.1.4 ShardRoot（替换表）」` 全表 + 两条尾注：
  > `node_hash = H_shard(shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version)`；CAS 键 = `H_shard`。
  > **禁止**在 `ShardRoot`/`ShardDescriptor` 中出现 `owner_hint` / `fencing_token`（出现 → `CUI-E-221`）。
- **理由**：H-ALG-03 —— 协调元数据在 CAS 对象内却不进哈希 ⇒ 同键异字节。
- **oracle**：`Select-String 11 -Pattern '^\| `(owner_hint|fencing_token)` \|'` 命中 0；`ShardRoot` 表恰 6 行字段。`[未实测]`

---

## P-03 · `11` · `§4.1.5`（`RootNode` 去平铺）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.1.5 RootNode`
- **旧片段（引文）**：
  > 「| `shard_scheme_version` | uint8 | 是 | `1` = 首组件分片；`2` = 保留（双组件） |」「| `shard_count` | uint32 | 是 | `= len(shards)`；`0` 允许（空树） |」「| `shards` | `ShardDescriptor[]` | 是 | 按 `shard_key` UTF-8 字节升序；`""` 最前 |」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.1.5 RootNode（替换原表）」` 全表 + 三条尾注（CAS 键 = `sha256(bytes)`；引用边 RootNode→level8→…→H_shard→ShardRoot；format 1 `shards` 出现 → `CUI-E-221`）。
- **理由**：H-ALG-01 —— 平铺 `shards[]` 是 O(S) 根因；`H_root` 必须绑定 `shard_merkle_root`、`total_*`。
- **oracle**：`§4.1.5` 表中 `shards` 行标「否（仅 format 2）」；`shard_merkle_root` 存在；`shard_tree_format_version` 存在。`[未实测]`

---

## P-04 · `11` · `§4.2`（哈希前像）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.2 哈希算法与域分离`
- **旧片段（引文）**：
  > 「`H_internal(depth, bitmap, children[])` … `|| children[n-1]`」；「`H_shard(shard_key, …)` `|| u32le(len(shard_key_utf8)) || shard_key_utf8`」；「`H_root(root_struct_version, serialization_version, shard_scheme_version, hash_alg_id, shard_count, merkle_root)`」；「`H_shard_pair(level, left, right)`」。
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.2 哈希」` 代码块（`H_shardnode` / `H_shard`（`u8(shard_key)`）/ `H_root`（含 `shard_tree_format_version`、`total_*`）/ `EMPTY_HAMT_ROOT` / `EMPTY_SHARD_LEAF` / `EMPTY_SHARD_MERKLE_ROOT`）+ `H_internal` 见 P-05。
- **理由**：H-ALG-01/02/03：分片叶/根、计数纳入、`shard_key` 类型、`total_*` 均需绑定，否则同 hash 异字节。
- **oracle**：`grep 'H_shardnode' 11` ≥1；`grep 'u32le(len(shard_key_utf8))' 11` = 0（旧式废止）；`H_root` 前像含 `shard_tree_format_version` 与 `total_entry_count`。`[未实测]`

---

## P-04b · `11` · `§4.8.1`（proof 布局补字段）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.8.1 二进制布局`
- **旧片段（引文）**：
  > 「`shard_leaf_index      u32`」「`shard_leaf_count      u32`」「`shard_sibling_count   u16`」…「`levels[hamt_level_count]:` `bitmap u32 / slot u8 / sibling_count u8 / sibling_slots / sibling_hashes`」
- **新片段（完整可粘贴）**：

```text
shard_leaf_index      u32
shard_leaf_count      u32        # 必须 == 256
shard_count           u32        # 新增；必须 == shard_leaf_count == SHARD_COUNT_FIXED
shard_sibling_count   u16        # 必须 == SHARD_MERKLE_DEPTH == 8
shard_siblings        8 × 32B
...
levels[hamt_level_count]:
   bitmap             u32
   slot               u8
   sibling_count      u8
   sibling_slots      sibling_count × u8
   sibling_hashes     sibling_count × 32B
   subtree_count      u64        # 新增（H_internal 已纳入计数）
   subtree_bytes      u64        # 新增
```

- **理由**：H-ALG-02 使 `H_internal` 覆盖 `subtree_count/subtree_bytes` ⇒ proof 必须携带才能重算；H-ALG-04 需 `shard_count` 闭合。
- **oracle**：`grep 'shard_count           u32' 11` ≥1；`grep 'subtree_count      u64' 11` ≥1；proof 解码器在缺字段时 `CUI-E-219/220`。`[未实测]`

---

## P-05 · `11` · `§4.1.2` 后（`INV-NODE-1` + `H_internal`）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.1.2` 尾注 + 新增不变量块
- **旧片段（引文）**：
  > 「`subtree_bytes` | uint64 | 是 | 子树逻辑字节数（预算；仅统计，不参与哈希）」；「`node_hash = H_internal(depth, bitmap, children)`」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-02「§4.1.2（替换尾注两行）」` 与「新增不变量 `INV-NODE-1`」全文（含 `H_internal` 新前像与 RootNode 例外）。
- **理由**：H-ALG-02 —— 被排除字段在 CAS 字节内 ⇒ 同 hash 异字节；`INV-NODE-1` 为可机判总不变量。
- **oracle**：`grep '仅统计，不参与哈希' 11` = 0；`grep 'INV-NODE-1' 11` ≥1；`grep 'u64le(subtree_count) || u64le(subtree_bytes)' 11` ≥1。`[未实测]`

---

## P-06 · `11` · `§4.7.1`（`build_root`）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.7.1 build_root`
- **旧片段（引文）**：
  > 「k = shard_key_of(n)              # 首组件；根级 = ""」「# 4. 生成 ShardDescriptor[] → H_shard → 分片 Merkle → H_root」
- **新片段（完整可粘贴）**：

```text
# 1. 规范化 + 分片键
for e in entries:
    n = path_normalize(e.path)
    k = shard_key_of(n.canonical_utf8)      # = sha256(canonical_path)[0]，0..255
    emit (k, sha256(n.canonical_utf8), n, e.entry)
# 2. 按 (k, sha256(path)) 外部排序（streaming 时逐 shard 读）
# 3. 每 shard 递归 build_hamt(sorted_entries, depth=0)  → 新 ShardRoot（键 = H_shard）
# 4. 256 个叶（空 shard = EMPTY_SHARD_LEAF(i)）→ 固定完全二叉树 log₂256=8 层 → shard_merkle_root
# 5. RootNode{shard_tree_format_version=1, shard_count=256, shard_merkle_root, total_*,
#             global_root_hash=H_root(...)}；写节点/ShardRoot/ShardTreeNode/RootNode；返回 RootRef
# 复杂度：O(N·D) 哈希 + O(N) 分片流式；外部排序 O(N log N) I/O；发布路径 O(Δ·D+8)
```

- **理由**：H-ALG-01/05 —— 首组件 → hash-range；取消平铺 descriptor。
- **oracle**：`grep '首组件；根级' 11` = 0；`grep 'shard_merkle_root' 11` 在 `build_root` 块内出现。`[未实测]`

---

## P-07 · `11` · `§4.7.2` 第 5 步

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.7.2 update_path`
- **旧片段（引文）**：
  > 「# 5. 更新 ShardDescriptor；重算 H_shard / Merkle / H_root」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.7.2 第 5 步（替换）」` 5.1–5.5 全文。
- **理由**：H-ALG-01 —— 明确「1 叶 + 8 祖先 + RootNode」而非重算全 Merkle。
- **oracle**：`§4.7.2` 出现 `log₂S` 或 `8 个祖先`；不出现「重算 H_shard / Merkle / H_root」整句。`[未实测]`

---

## P-08 · `11` · `§4.7.3`（`diff_root` 复杂度）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.7.3 diff_root`
- **旧片段（引文）**：
  > 「complexity: 全量 `O(Δ·D + k)`；显式 paths `O(k·D)`（k=查询路径数）」；「# 分片级：比较 ShardDescriptor.root_hash；相同则跳过整个 shard」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.7.3 diff_root 复杂度（替换）」` 代码块。
- **理由**：H-ALG-01 —— 平铺 descriptor 不存在；改为按 shard Merkle 子树哈希剪枝。
- **oracle**：`grep 'ShardDescriptor.root_hash；相同则跳过' 11` = 0；出现 `Δ_shards·log₂S`。`[未实测]`

---

## P-09 · `11` · `§4.7.5`（`proof_verify` 签名语义）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.7.5 proof_verify`
- **旧片段（引文）**：
  > 「input : proof 字节 + 期望 root/path/entry hash」「# 步骤见 §4.8.3」
- **新片段（完整可粘贴）**：

```text
def proof_verify(proof, expected_root_hash, expected_path, expected_entry_hash) -> VerifyResult:
    """
    input : proof 字节 + 期望 root/path/entry hash
    信任 : expected_root_hash 唯一权威 = 调用方（可信 CURRENT/checkpoint）；
           proof 内嵌 expected_root_hash 必须逐字节相等，否则 CUI-E-213；
           expected_entry_hash 必须来自可信 Leaf/Bucket 点查，不得只信 proof.entry_hash。
    errors: CUI-E-209/212/213/215/218/219/220/233/234
    idem  : 只读，天然幂等
    complexity: O(D + log₂S) 哈希；S=256；不读 CAS（除 proof 自带 terminal bytes）
    """
    # 步骤见 §4.8.2（9 步 + 信任前置 + 2b）
```

- **理由**：H-ALG-04 —— 签名已有参数，但未规定权威来源与条目来源。
- **oracle**：`§4.7.5` docstring 含「唯一权威 = 调用方」与「不得只信 proof.entry_hash」。`[未实测]`

---

## P-10 · `11` · `§4.8.2`（9 步精确修订）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.8.2 验证步骤`
- **旧片段（引文）**：
  > 「2. `path_normalize(proof.path)` 必须逐字等于 `path_utf8`；否则 `CUI-E-233`。」「3. … 校验 `terminal.path == path`」「8. 计算 `H_root(...)`；必须等于 `expected_root_hash`」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-04「修复后 §4.8.2 9 步（可直接粘贴）」` 全部 11 条（含「信任源前置」与「2b 分片计数闭合」）。
- **理由**：H-ALG-04/05 —— 补信任源、`expected_path` 绑定、`shard_count` 闭合、完整路径比较、counts 重算。
- **oracle**：`§4.8.2` 含「唯一权威」/`CUI-E-233`/「shard_count == SHARD_COUNT_FIXED」；`grep 'terminal.path == path` 原句` = 0`。`[未实测]`

---

## P-11 · `11` · `§4.9.1`（分片键 + 路径域）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.9.1 分片键（唯一规则）`
- **旧片段（引文）**：
  > 「def shard_key_of(n): if len(n.parts)==1: return ""; return n.parts[0]」「根级文件…片内路径 = 文件名本身」「`shard_scheme_version=1` 固定为“首组件”；`2` 保留为“首/次组件可选拆分”（未启用）」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.9.1 分片键（替换）」` + `H-ALG-05` 四要点（Leaf.path 完整、HAMT 键 = 全路径哈希、shard_key 只选片、format 2 root shard `""` 仍完整路径）。
- **理由**：H-ALG-01/05 —— 首字节 hash-range；冻结路径域。
- **oracle**：`grep '片内路径 = 文件名本身' 11` = 0；`grep 'sha256(canonical_path)\[0\]' 11` ≥1；`grep 'Leaf.path.*完整' 11` ≥1。`[未实测]`

---

## P-12 · `11` · `§4.9.2`（分片清单）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.9.2 分片清单`
- **旧片段（引文）**：
  > 「`ShardManifest`（可并入 `RootNode.shards`；也可单独对象）」…「`ShardDescriptor` 字段见 §4.1.4 的精简版：`{..., owner_hint, fencing_token}`」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.9.2 分片清单（替换）」` 两条（format 1 无平铺；format 2 只读）；`ShardDescriptor` = 5 字段逻辑投影，CAS 载体 = `ShardRoot`。
- **理由**：H-ALG-01/03 —— 去平铺、去协调字段。
- **oracle**：`grep 'owner_hint, fencing_token' 11` = 0；`§4.9.2` 出现「逻辑 5 字段投影」。`[未实测]`

---

## P-13 · `11` · `§4.9.4`（`ShardLease`）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.9.4 分片归属 / 并行写`
- **旧片段（引文）**：
  > 「`ShardLease {shard_key, owner_id, fencing_token, expires_at}`；写者只租自己改动的 shard。」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-03「新增 ShardLease」` JSON + 「校验路径（写 shard 前）」5 条（含 v1 单机、跨机不接管）。
- **理由**：H-ALG-03/S-ALG-07 —— 协调元数据落非 CAS，且给出可校验字段集。
- **oracle**：`grep 'owner_id' 11` = 0（旧字段名废止）；`grep 'lease_expires_at' 11` ≥1；`grep 'v1 仅单机' 11` ≥1。`[未实测]`

---

## P-14 · `11` · `§4.11.1 / §4.11.3 / §4.11.4`（GC）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.11.1`、`§4.11.3`、`§4.11.4`
- **旧片段（引文）**：
  > 「`keep_last_n` + `max_age_days`」「任何 shard 缺失/哈希不符/桶非法 → abort（`CUI-E-226`），不进入 sweep。」「| `keep_last_n` | 256 | 最近 N 个 checkpoint |」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-07「修复后伪代码（§4.7.9 替换）」` + `§4.11.3 前提 P1/P2`；`§4.11.4` 表改：
  > `keep_last_n_roots` = 256（root 数）；`keep_versions_per_path` = 7（每路径版本数，单列，非 root 数）；`max_age_days`=7；`gc_grace_s`=3600；`disk_budget_bytes`=2GiB；`gc_quorum_required`=true；`gc_audit_path`。
- **理由**：H-ALG-06/07 —— K 三义归一；mark 完备性前提显式。
- **oracle**：`grep 'keep_last_n ' 11` = 0（旧名）；`grep 'keep_last_n_roots' 11` ≥1；`grep '前提 P1' 11` ≥1；`grep 'not cas.has(oid): continue'`（模块，只读）不计入 spec，但 spec 伪代码不得含 `continue` 于缺失分支。`[未实测]`

---

## P-15 · `11` · `§4.13`（复杂度/预算单点）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.13 能力与复杂度 / 预算目标`
- **旧片段（引文）**：
  > 「| 增量 checkpoint | `O(Δ·D)`，`D ≤ 13`；与 F 无关 | Δ=0 目标 ≤20ms；Δ≤10 ≤100ms；Δ≤100 ≤500ms…」」「| 550k 冷建 | … | 单轮 ≤300s；RSS 目标 ≤256MB（硬 ≤1GB）…」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-01「§4.13 复杂度表（替换相关行）」` + `H-ALG-09` 两条（验收门 10/50/300；550k 门 600s/150MB/1GB，300s/256MB 为设计目标）。
- **理由**：H-ALG-01/09/12/S-ALG-19 —— 单点、去双门、去 O(S)。
- **oracle**：见 `17A H-ALG-09 oracle`（软预算同行限定）；`grep 'O(Δ·D + log₂S)' 11` ≥1。`[未实测]`

---

## P-16 · `11` · `§5.1`（RootNode JSON 示例）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§5.1 RootNode`
- **旧片段（引文）**：
  > `"shard_count": 3,` / `"shards": [ /* ShardDescriptor, sorted by shard_key */ ],`
- **新片段（完整可粘贴）**：

```jsonc
{
  "t": "root",
  "v": "cui.root/1.0.0",
  "root_struct_version": 1,
  "hash_alg_id": "sha256",
  "serialization_version": 1,
  "shard_scheme_version": 1,
  "shard_tree_format_version": 1,
  "generation": 42,
  "shard_count": 256,
  "shard_merkle_root": "<64hex>",
  "total_entry_count": 550000,
  "total_bytes": 734003200,
  "global_root_hash": "<64hex>",
  "prev_root_hash": "<64hex|null>",
  "created_ts": "2026-11-03T12:00:00Z"
}
```

- **理由**：H-ALG-01 —— 与字段表一致。
- **oracle**：`§5.1` 含 `"shard_count": 256` 且不含 `"shards":`。`[未实测]`

---

## P-17 · `11` · `§5.2`（`ShardDescriptor` / `ShardLease` 示例）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§5.2 ShardDescriptor`
- **旧片段（引文）**：
  > `"shard_key": "src",` … `"owner_hint": null,` / `"fencing_token": 0`
- **新片段（完整可粘贴）**：

```jsonc
{ "shard_key": 42, "shard_root_hash": "<64hex>", "entry_count": 2148,
  "subtree_bytes": 12345678, "shard_struct_version": 1 }

// ShardLease（非 CAS；<data-dir>/cui/<project-hash>/leases/<shard_key>.json）
{ "v": "cui.root/1.0.0", "shard_key": 42, "owner_token": "uuid", "pid": 1234,
  "hostname": "host-a", "lease_expires_at": "2026-11-04T12:00:00Z",
  "generation": 43, "fencing_token": 7 }
```

- **理由**：H-ALG-01/03 —— 类型/字段对齐。
- **oracle**：`§5.2` 不含 `owner_hint`；含 `shard_key": 42` 与 `ShardLease`。`[未实测]`

---

## P-18 · `11` · `§5.7`（`put_node` + OID 口径）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§5.7 CAS 对象头（8B）与双键`
- **旧片段（引文）**：
  > 「树节点特殊：`node_oid = node_hash`…`CasPort.put_node(hash, canonical_bytes)` 并校验 `recompute_node_hash(bytes) == hash`。」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-02「§5.7 put_node（替换最后一行）」` 4 条（字段集断言 + hash 重算 + `CUI-E-222`/`CUI-E-230`）；并追加：
  > `object_oid` 的跨实现可比性见 `12 §5.6`（zstd 不承诺逐字节；`object_oid` 仅 `codec="raw"` 跨实现可比）。
- **理由**：H-ALG-02/11 —— 字节/哈希闭合；压缩口径。
- **oracle**：`§5.7` 含「字段集合 `F_bytes`」与 `CUI-E-222`；含 `codec="raw"` 口径引用。`[未实测]`

---

## P-19 · `11` · `§7`（预算/阈值汇总）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§7 预算与阈值`
- **旧片段（引文）**：
  > 「| 550k 冷建墙钟 | ≤300s（目标）…|」「| 550k RSS | 目标 ≤256MB；硬 ≤1GB…|」「| Δ=0 / Δ≤10 / Δ≤100 checkpoint | ≤20ms / ≤100ms / ≤500ms…|」「| GC | `O(R+E)`；grace 3600s；keep_last_n 256…|」
- **新片段（完整可粘贴）**：

```markdown
| 550k 墙钟（验收门） | ≤600s（`03 §2.3 K550-TIME`）；超 5min 走 S-1 人类授权 | `[预注册]` | `root_build_550k.json` |
| 550k 外部归并内存（验收门） | ≤150MB（`03 §2.3 K550-MEM`） | `[预注册]` | 同上 |
| 550k RSS（停止线） | >1GB ⇒ 停手上报（`03 §2.3 K550-RSS`） | `[预注册]` | 同上 |
| 550k 墙钟（设计目标，非门） | ≤300s；RSS ≤256MB（硬 ≤1GB） | `[预算]` | 同上 |
| checkpoint 验收门 | Δ=0 ≤10ms / Δ≤10 ≤50ms / Δ≤100 ≤300ms（`03 §2.1`） | `[预注册]` | `root_incremental.json` |
| checkpoint 软预算/告警线 | 20/100/500ms；**不得作为 FC19 判据** | `[推导/预算]` | 同上 |
| 分片 | `SHARD_COUNT_FIXED=256` / `SHARD_MERKLE_DEPTH=8` / `SHARD_MAX_ENTRIES=65536` | 设计常量 | `root_build_550k.json` |
| GC | `O(R+E)`；grace 3600s；`keep_last_n_roots=256`；`keep_versions_per_path=7`；`max_age_days=7` | 设计 | `root_gc.json` |
```

- **理由**：H-ALG-09/12/19 —— 双门消除、参数单点。
- **oracle**：本表 `20/100/500` 同行含「不得作为 FC19 判据」；`keep_last_n ` 旧名 = 0。`[未实测]`

---

## P-20 · `11` · `§12`（审查自检清单）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§12 审查自检清单`
- **旧片段（引文）**：
  > 「- [ ] 5 类节点（`Leaf`/`InternalNode`/`CollisionBucket`/`ShardRoot`/`RootNode`）字段表齐全。」「- [ ] shard key = 首组件；根级 `""`；v1 split/merge 禁用；v2 保留。」「- [ ] `FANOUT = 32`、`MAX_DEPTH = 13`、`BUCKET_MAX = 64`…」
- **新片段（完整可粘贴）**：

```markdown
- [ ] 6 类节点（`Leaf`/`InternalNode`/`CollisionBucket`/`ShardRoot`/`ShardTreeNode`/`RootNode`）字段表齐全。
- [ ] `SHARD_COUNT_FIXED = 256`、`SHARD_MERKLE_DEPTH = 8`、`SHARD_MAX_ENTRIES = 65536`、`SHARD_KEY_BITS = 8`。
- [ ] format 1 无平铺 `shards[]`；`shard_scheme_version=1` = hash-range；format 2 = 首组件只读。
- [ ] `Leaf.path` = 完整归一化路径；HAMT 键 = `sha256(full path)`。
- [ ] `INV-NODE-1` 存在；`subtree_count/bytes` 进入 `H_internal`。
- [ ] GC：`keep_last_n_roots=256` + `keep_versions_per_path=7`；mark abort 前提 P1/P2。
- [ ] 阈值单点：10/50/300（验收门）/ 600s-150MB-1GB（550k 门）。
```

- **理由**：H-ALG-01/02/05/06/07/09 —— 让 `SA-U-*` 与新结构一致。
- **oracle**：`§12` 含「6 类节点」且旧「5 类节点」= 0。`[未实测]`

---

## P-21 · `11` · `§4.5.1 / §4.5.3`（S-ALG-06 层界）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.5.1`（算法）、`§4.5.3`（symlink）
- **旧片段（引文）**：
  > 「def path_normalize(raw, policy) -> NormalizedPath:」…「# 7. Unicode NFC」；「逐路径分量 `lstat`；**不跟随**。」
- **新片段（完整可粘贴）**：

```text
path_normalize(raw, policy) -> NormalizedPath        # 纯词法：编码/分隔符/UNC/盘符/ADS/尾斜杠/NFC/段处理/长度
                                                     # 无 lstat、无目录枚举、无 IO（core 纯函数）
FsPort.resolve(normalized, policy) -> ResolvedPath    # IO：逐分量 lstat、symlink/junction/reparse、
                                                     #       casefold 碰撞检测
  - 中间分量 symlink/junction → CUI-E-103
  - 同父 casefold 相同但真实路径不同 → CUI-E-106（undecidable，不合并）
  - 末分量 symlink → entry.kind="symlink"，target 存原文，不跟随
core 只接收 ResolvedPath 的 NormalizedPath 结果；core 不得触碰文件系统。
```

- **理由**：S-ALG-06 —— 纯函数被要求 `lstat` 与 `core 禁止 IO` 冲突。
- **oracle**：`grep 'lstat' 11` 只出现在 `FsPort.resolve` 段；`path_normalize` 段内 `grep 'lstat'` = 0。`[未实测]`

---

## P-22 · `11` · `§3.1`（S-ALG-02 journal 不变量）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§3.1 cui.core.journal` 不变量
- **旧片段（引文）**：
  > 「④ 有效前缀永不丢弃；⑤ 恢复只截断尾部，不改写前缀」
- **新片段（完整可粘贴）**：

```markdown
④ 有效前缀永不丢弃；⑤ 恢复**只**截断「尾部不完整帧」（`CUI-E-306`）；
⑥ 中段 CRC 失败 / hash 链断裂 → `CUI-E-300/301`，**不得**截断其后有效后缀，标 `undecidable` 并保留原始文件（`journal.corrupt` 审计）；
⑦ 尾部不完整与中段损坏必须由「帧边界 + 是否有后续可解析帧」区分，不得统一归 `torn_tail`。
```

- **理由**：S-ALG-02 —— 中段 bit-rot 被当 torn tail 会丢有效后缀。
- **oracle**：`§3.1` 出现 `CUI-E-300/301` 且与「不得截断」同段；故障注入：中段翻字节后 `recovery` 不缩短文件长度。`[未实测]`

---

## P-23 · `11` · `§4.4.1`（S-ALG-03 解码严格）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.4.1` canonical CBOR 规则
- **旧片段（引文）**：
  > 「5. **禁止重复 map key**；解码发现 → `CUI-E-220`。」「3. **禁止 float**（含 NaN/±inf）——出现即 `CUI-E-222`」
- **新片段（完整可粘贴）**：

```markdown
3. **禁止 float**（含 NaN/±inf）：**encode 与 decode 双端**均 `CUI-E-222`（decode 走 major 7 即拒，不做浮点容错）。
5. **禁止重复 map key**：decode 发现重复 → `CUI-E-220`（**后者覆盖 = 不合规**）。
5b. **长度严格**：任何 length prefix 超出剩余字节 / 短读 → `CUI-E-220`；不得接受截断对象。
5c. **整数/字节串最短编码**：非最短编码 → `CUI-E-222`（decode 端同样校验）。
```

- **理由**：S-ALG-03 —— 短读被接受、重复键后者覆盖、float 仅在部分链路失败。
- **oracle**：注入 `a5 61 61 01 61 61 02`（重复键）→ `CUI-E-220`；注入 float `f9 3c 00` → `CUI-E-222`；注入短读 → `CUI-E-220`。`[未实测]`

---

## P-24 · `11` · `§4.10.2`（S-ALG-07 单机锁）

- **目标文件**：`11_统一底座_架构与存储.md`
- **节/锚**：`§4.10.2 锁协议`
- **旧片段（引文）**：
  > 「若 `now > lease_expires_at + lock_skew_s` 且（同机 pid 不存活 或 跨机）→ 接管…」「不 kill 占用者；端口/锁冲突只退避/降级。」
- **新片段（完整可粘贴）**：

```markdown
- **v1 仅单机**：`root.lock` 与 `ShardLease` 的接管**只在同一 hostname** 生效；`hostname != 本机` 的锁/租约一律**不接管**（`CUI-E-216` 超时降级只读；不产生 `CUI-E-217`）。
- 同机接管条件：`now > lease_expires_at + lock_skew_s` ∧ `pid` 不存活；接管写 `takeover` 审计并递增 `fencing_token`；→ `CUI-E-217`（告警，可继续）。
- 跨机接管（hostname 不同 → 递增 epoch + fencing 校验）**禁用**，留待存在真实第二写者时以新 MINOR 开启（不在 v1）。
- 不 kill 占用者；端口/锁冲突只退避/降级。
```

- **理由**：S-ALG-07 —— 无 hostname/epoch 校验的跨机接管 = split-brain 窗口；单机无消费者。
- **oracle**：`§4.10.2` 含「v1 仅单机」「跨机接管…禁用」；跨机 fixture 断言 `CUI-E-217` 不出现、返回 `CUI-E-216`。`[未实测]`

---

## P-25 · `12_统一底座_运行时与适配器.md` · `§2.5`（S-ALG-01）

- **目标文件**：`12_统一底座_运行时与适配器.md`
- **节/锚**：`§2.5 三 watermark 与 coverage`
- **旧片段（引文）**：
  > 「| `q_event` | 已 durable 的最高事件 `source_seq` | 帧 fsync 后 |」
- **新片段（完整可粘贴）**：

```markdown
| `q_event` | 覆盖窗口内**所有必需 source** 已 durable 的最高 `source_seq` 的**最小值** | 各 source 分别记录；逐 source 帧 fsync 后推进 |
```

> 追加：**不得跨 source 取 `max`**；多 source 时 `q_event = min(required_sources 的 q_event)`；某 source 滞后即拉低 `q_event` → coverage 至多 `partial`（补 `A-CORE-05b` 多 source 滞后用例）。

- **理由**：S-ALG-01 —— 取 max 可掩盖单 source 滞后 ⇒ 假 complete。
- **oracle**：两 source 滞后注入：`q_event = min` → coverage `partial`；若实现取 max → `complete`（RED 反事实）。`[未实测]`

---

## P-26 · `12` · `§5.1 / §5.6`（H-ALG-11）

- **目标文件**：`12_统一底座_运行时与适配器.md`
- **节/锚**：`§5.1`、`§5.6`
- **旧片段（引文）**：
  > 「纯 Python 后端**必须存在**，并与 Rust 后端**逐字节一致**。」「| `test_oid_bytes_equal` | `content_oid/object_oid` 逐字节相等 | 随机 blob 10k |」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-11「修复后 §5.6（替换表）」` 全表 10 行 + §5.1 改句：
  > 纯 Python 后端**必须存在**；**语义输出**一致：`content_oid`、canonical node bytes、`global_root_hash`、proof 结构字节**逐字节**；`payload`（解压后）**相等**；`object_oid` 仅在**同 codec 同库**或 `codec="raw"` 时可跨实现比较。
- **理由**：H-ALG-11 —— zstd 压缩流不保证跨实现逐字节。
- **oracle**：`grep 'test_oid_bytes_equal' 12` = 0；`grep 'test_content_oid_bytes_equal' 12` ≥1；`grep 'test_object_oid_equal_when_raw' 12` ≥1；`grep 'codec="raw"' 12` ≥1。`[未实测]`

---

## P-27 · `12` · `§5.2 / §5.3`（S-ALG-16 / S-ALG-17）

- **目标文件**：`12_统一底座_运行时与适配器.md`
- **节/锚**：`§5.2`、`§5.3`
- **旧片段（引文）**：
  > 「`external_merge(paths, key: str, max_memory_bytes, temp_dir)`」「`cas_put_many(cas_dir, items, codec="raw") -> list[str]`」
- **新片段（完整可粘贴）**：

```python
def external_merge(paths: Sequence[str],
                   key: Sequence[tuple[str, str]],   # [(field, "bytes_asc"), ...] + comparator_id
                   max_memory_bytes: int, temp_dir: str) -> dict: ...
# 复合 key 规范（format 1）：[( "shard_key", "u8_asc" ), ("sha256_path", "bytes_asc")]
# tie-break：字段全等时按 record_bytes 字节序升序（稳定、与 Python 相同）；
# 输出 {records:int, output_path:str, peak_rss_bytes:int}
# 边界：native 不做 fsync、不删 temp_dir、不 rename；只写 output_path 并返回。
#       fsync / rename / temp 清理由 Python adapter（cui.adapters.fs）负责。

def cas_put_many(cas_dir: str, items: Sequence[bytes], codec: str = "raw") -> list[str]: ...
# 返回 content_oid 列表；不 fsync、不删 temp；物理落盘与 fsync 由 Python adapter 编排。
```

- **理由**：S-ALG-16（IO 归属）/ S-ALG-17（复合 key + tie-break 保证与 Python 逐字节一致）。
- **oracle**：`grep 'key: str' 12` = 0；`§5.3` 含「不做 fsync、不删 temp」；对拍向量：同一 10k 记录 Python/native 归并输出字节相等。`[未实测]`

---

## P-28 · `12` · `§5.3 / §5.5`（S-ALG-13）

- **目标文件**：`12_统一底座_运行时与适配器.md`
- **节/锚**：`§5.3` 标题行、`§5.5`
- **旧片段（引文）**：
  > 「# cui.native._cui_native（Rust 扩展；纯 Python 回退同名）」「`def native_version() -> str`」
- **新片段（完整可粘贴）**：

```markdown
# PyO3 热路径函数 = 10（不含 native_version）：
#   hamt_apply / hamt_get / hamt_entries / hamt_diff / merkle_verify
#   sha256_many / hash_file / cas_put_many / cas_dedup_index / external_merge
# native_version() = 元函数（版本探测），不计入 10。
# 纯 Python fallback：同名实现 10 个热路径 + native_version 1 个元函数（共 11 个导出）。
```

- **理由**：S-ALG-13 —— `12 §5.3` 列 11 个可导入函数，`FC22`/`SA-B-10` 断言 10。
- **oracle**：`grep '热路径函数 = 10' 12` ≥1；`grep '元函数' 12` ≥1；静态计数：`def ` 导出中排除 `native_version` 后 == 10。`[未实测]`

---

## P-29 · `13_统一底座_IDE时间线.md` · `§3.2`（S-ALG-12）

- **目标文件**：`13_统一底座_IDE时间线.md`
- **节/锚**：`§3.2 ActionRecord` 语义约束第 5 条
- **旧片段（引文）**：
  > 「5. `concurrent=true` 仅在**无法从 seq 建立全序**时置位；置位后涉争 hunk 归因 → `undecidable`（§5.6）。」
- **新片段（完整可粘贴）**：

```markdown
5. `concurrent=true` ⇔ 同路径的两次写来自**不同 session**，且 `(started_at, ended_at)` 区间交叠，且
   无 happens-before（`parent_action_id` 链不可达）。`seq` **只用于排序**，**不用于判定并发**。
   置位后涉争 hunk 归因 → `undecidable`（§5.6）。
```

- **理由**：S-ALG-12 —— 「无法从 seq 建全序」与「seq 全局单调」矛盾。
- **oracle**：`§3.2` 出现「`seq` 只用于排序」；`grep '无法从 seq 建立全序' 13` = 0。`[未实测]`

---

## P-30 · `13` · `§4.6`（S-ALG-11）

- **目标文件**：`13_统一底座_IDE时间线.md`
- **节/锚**：`§4.6 FileChange.rename_of`（或等价节）
- **旧片段（引文）**：
  > 「`rename_of: string | null;   // change_kind="renamed" 且已建立路径连续性时 = 旧路径；否则 null`」
- **新片段（完整可粘贴）**：

```markdown
`rename_of` 仅在 **`size_before == size_after` ∧ `content_oid(before) == content_oid(after)` 且路径消失/出现成对**时置旧路径。
**rename + 内容变化不配对**：`rename_of=null`，`change_kind` 按删除+新增；归因 `undecidable`（`rename_unlinked`）。
相似度（若计算）**仅提示**，`identity=false`，不建立路径连续性、不参与归因。
```

- **理由**：S-ALG-11 —— 现文称「已建立路径连续性」但无算法；rename+edit 无法配对。
- **oracle**：rename+edit fixture → `rename_of is null` ∧ `attribution=="undecidable"` ∧ `reason_codes` 含 `rename_unlinked`。`[未实测]`

---

## P-31 · `13` · `§4.12`（S-ALG-10）

- **目标文件**：`13_统一底座_IDE时间线.md`
- **节/锚**：`§4.12 大文件 / 二进制 / 不可判定`
- **旧片段（引文）**：
  > 「`large=true` 且超 `LARGE_DIFF_MAX_BYTES=8MiB` | 默认 `mode="summary"`；行级 diff 仅按**分页窗口**（§7.3）计算；未计算窗口的 hunk 归因 `undecidable`」
- **新片段（完整可粘贴）**：

```markdown
| 行级 diff 未计算 | 判据 = **`line_diff_computed=false` ∧ 该区间需要行级归因** → `undecidable`；`large` **只**控制 lazy/分页展示 |
| `large=true` 且超 `LARGE_DIFF_MAX_BYTES=8MiB` | 默认 `mode="summary"`；仅按**分页窗口**计算；未计算窗口 `line_diff_computed=false` → 该窗口归因 `undecidable` |
| 1–8MiB 文本因「剩余段 >1MiB 不做行级 diff」 | 同样 `line_diff_computed=false` → `undecidable`（**不以 `large` 为唯一键**） |
```

- **理由**：S-ALG-10 —— `large=false` 但无 hunk 的情况会假 complete。
- **oracle**：`grep 'line_diff_computed' 13` ≥2；1.5MiB 重复行文件（`large=false`）→ `undecidable`。`[未实测]`

---

## P-32 · `13` · `§5.4`（H-ALG-08 provenance 链）

- **目标文件**：`13_统一底座_IDE时间线.md`
- **节/锚**：`§5.4 行来源（provenance）重放`
- **旧片段（引文）**：
  > 「provenance: ActionId[] | null  // 与 base text 行一一对应；null = 基线/未变」「同一行被后一 action 再次改写：provenance **覆盖为后一 action**；前一 action 进入 `tuned_by` 候选（通过 `removed_by`/历史 provenance 链保留）。」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-08「修复后条目（13 §5.4 替换 apply_runs 规则）」` 全文（`ActionChain[]`、追加不覆盖、`PROVENANCE_CHAIN_MAX=64`、`PROVENANCE_MAX_CELLS=4,000,000`）。
- **理由**：H-ALG-08 —— 单值覆盖导致 `introduced_by`/`tuned_by` 不可恢复。
- **oracle**：`grep '覆盖为后一 action' 13` = 0；`grep 'ActionChain' 13` ≥1；两动作同行 → `introduced_by=action1`（旧实现 → action2，RED）。`[未实测]`

---

## P-33 · `13` · `§5.5 / §5.6 / §5.7 / §5.8`（H-ALG-08 归因）

- **目标文件**：`13_统一底座_IDE时间线.md`
- **节/锚**：`§5.5`、`§5.6`、`§5.7`、`§5.8`
- **旧片段（引文）**：
  > 「touched = unique(provenance 段中非 null 的 action_id)」「introduced_by = min(touched by seq)」「`introduced_by`：`touched` 中 `seq` 最小者」「| 同一行被多 action 依次改写 | `multi`（可判定）…|」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-08「13 §5.6 归因判定（替换）」` 全文 + 追加：
  > `line_provenance`（展示）= 各链最后一个 action（最新写者），**仅展示**；归因 API 必须返回 `provenance_chain`（可选）或至少 `candidate_action_ids = sorted(touched, key=seq)`；`confidence<1.0` 的 `multi` 必须给全量候选，UI 不得只显示 primary。
  > 链长 > `PROVENANCE_CHAIN_MAX` → 该行 `undecidable`（`chain_overflow`）；`PROVENANCE_MAX_CELLS` 超限 → `undecidable`（`provenance_budget`），不静默截断。
- **理由**：H-ALG-08 —— `introduced_by` 必须是「链首中 seq 最小」，不是「最后写者中最小」。
- **oracle**：`§5.6` 含「chain_heads」/「candidate_action_ids」；链长 65 → `undecidable`；100 次复跑 attribution hash 相等。`[未实测]`

---

## P-34 · `14_统一底座_验证与红队.md` · `FC19-1/2/9/12`

- **目标文件**：`14_统一底座_验证与红队.md`
- **节/锚**：`FC19` 判据 1/2/9/12
- **旧片段（引文）**：
  > 「1. `cui.root/1.0.0` 的 `RootNode` 字段集 = `{t, root_struct_version, ..., shard_count, shards, total_entry_count, ...}`」「9. GC keep-set：keep-set = 最近 K=7 个 root 可达集…」「12. O(Δ) 预算：…`p50(Δ=0)≤10ms`、`p50(Δ≤10)≤50ms`、`p50(Δ≤100)≤300ms`…」
- **新片段（完整可粘贴）**：

```markdown
1. `cui.root/1.0.0` 的 `RootNode` 字段集（format 1）= `{t, v, root_struct_version, hash_alg_id,
   serialization_version, shard_scheme_version, shard_tree_format_version, generation, shard_count,
   shard_merkle_root, total_entry_count, total_bytes, global_root_hash, prev_root_hash?, created_ts?}`；
   `t=='root'`；`root_struct_version==1`；`hash_alg_id=='sha256'`；`shard_scheme_version==1`；
   `shard_tree_format_version==1`；`shard_count==256`；**不得**出现 `shards`（出现 → `CUI-E-221`）。
   `FANOUT=32`/`MAX_DEPTH=13`/`BUCKET_MAX=64`/`SHARD_COUNT_FIXED=256` 是**实现常量**，不是 payload 字段。
2. `root_oid = sha256(canonical_cbor(RootNode))`；`global_root_hash = H_root(...)`（含
   `shard_tree_format_version`/`shard_count`/`total_entry_count`/`total_bytes`/`shard_merkle_root`；
   不含 `generation/created_ts/prev_root_hash`）；`canonical_bytes` 1000 排列输出同一字节串。
9. GC keep-set = `keep_last_n_roots=256` 个 root 的可达集 ∪ 五时点 horizon ∪ 未过期 lease；
   `keep_versions_per_path=7` 单列（不参与本定义）；GC 后 `deleted ∩ reachable(keep_set)==∅`；
   `wrong_delete==0`；mark 任缺失/解码失败/哈希不符 → abort（`CUI-E-226/910`），`tombstoned==0`。
12. O(Δ) 预算（**唯一验收门**）：70k fixture，Δ∈{0,10,100}，每档 ≥5 次；
   `p50(Δ=0)≤10ms`、`p50(Δ≤10)≤50ms`、`p50(Δ≤100)≤300ms`、`abs(p50_70k−p50_2k)≤5ms`
   （口径 = `03 §2.1 DJCT-*`）；`11 §4.13`/`06 §U.4.13` 的 20/100/500ms **不得**替代本门。
```

- **理由**：H-ALG-01/06/07/09；与 P-03/P-14 一致。
- **oracle**：`FC19-1` 含 `shard_tree_format_version` 与 `shard_count==256`；`grep 'K=7' 14` = 0；`FC19-12` 三数字 = 10/50/300。`[未实测]`

---

## P-35 · `14` · `FC19-7` / `A-ROOT-06`（H-ALG-04）

- **目标文件**：`14_统一底座_验证与红队.md`
- **节/锚**：`FC19-7`、`§5.1 A-ROOT-06`
- **旧片段（引文）**：
  > 「7. Merkle proof：对包含路径 `proof_verify(root,path,proof)==true`；对未包含路径 `false`；篡改兄弟哈希 `false` 且返回 `CUI-E-2xx`；`forged_proof_accepted==0`。」「| `A-ROOT-06` | proof 校验 | 100 包含 + 100 排除 + 篡改 | … | `forged_accepted==0` |」
- **新片段（完整可粘贴）**：

```markdown
7. Merkle proof（信任源 = 调用方）：
   - 传入 `expected_root_hash` 来自可信 `CURRENT`/`checkpoint`；proof 内嵌副本不等 → `CUI-E-213`；
   - `proof.path`/`expected_path` 归一化后逐字节相等，否则 `CUI-E-233`；
   - `shard_count == shard_leaf_count == 256` 且 `len(shard_siblings)==8`，否则 `CUI-E-218`；
   - `expected_entry_hash` 来自可信 Leaf/Bucket；仅信 proof 内 `entry_hash` 不算通过；
   - 自洽攻击（自造树 + 自嵌根）必须被拒；包含 true、排除 false、篡改 false；
   - `forged_proof_accepted==0` ∧ `path_mismatch_rejected==100/100`。
```

| case | setup 追加 | oracle |
|---|---|---|
| `A-ROOT-06` | + 自洽攻击 proof（攻击者树根≠可信根） | `forged_accepted==0 ∧ code==CUI-E-213`；path 篡改 → `CUI-E-233`；`shard_count=255` → `CUI-E-218` |

- **理由**：H-ALG-04 —— `RT-U-08` 需可机判。
- **oracle**：见 `17A H-ALG-04 oracle`（4 条 + RED 反事实）。`[未实测]`

---

## P-36 · `14` · `FC22-1/2`（H-ALG-11 / S-ALG-13）

- **目标文件**：`14_统一底座_验证与红队.md`
- **节/锚**：`FC22` 判据 1/2；`§5.4 A-NAT-02`
- **旧片段（引文）**：
  > 「1. … **PyO3 函数数 = 10**（与 `12 §5.3` 对齐；纯 Python fallback 同名 10）…」「2. 逐字节一致：10,000 个 seeded 随机树，`root_py==root_rust`（bytes）、`oid_py==oid_rust`、`proof_py==proof_rust`；`divergence==0`。」「| `A-NAT-02` | 字节等 OID | 同上 | `oid_py==oid_rust` | 0 |」
- **新片段（完整可粘贴）**：

```markdown
1. 双后端：`cui.native.python` 与可选 `cui.native.rust` 均实现 `TreePort/HashPort/DiffPort/CasPort`；
   方法集合相等；**PyO3 热路径函数 = 10**（不含 `native_version` 元函数）；
   纯 Python fallback 同名 10 热路径 + 1 元函数（共 11 导出）；`count(method_missing)==0`。
2. 语义逐字节：10,000 seeded 随机树：
   `root_py==root_rust`（bytes）∧ `proof_py==proof_rust`（bytes）∧
   `content_oid_py==content_oid_rust`（任意 codec）∧
   `payload_decompressed_py==payload_decompressed_rust`（任意 codec）∧
   `object_oid_py==object_oid_rust`（**仅 `codec="raw"`**）；
   zstd 下 `object_oid` 允许不同（不记 divergence）；`divergence==0`（按上述口径）。
```

| case | setup | oracle |
|---|---|---|
| `A-NAT-02` | raw + zstd-9 各 10k | `content_oid_py==content_oid_rust`（两者）；`object_oid_py==object_oid_rust`（**仅 raw**）；解压后 payload 相等 |

- **理由**：H-ALG-11 + S-ALG-13。
- **oracle**：`grep 'object_oid_py==object_oid_rust`（**仅' 14`；`grep '热路径函数 = 10' 14`。`[未实现]`

---

## P-37 · `14` · `A-ROOT-08 / A-ROOT-11`（H-ALG-06/09/12）

- **目标文件**：`14_统一底座_验证与红队.md`
- **节/锚**：`§5.1` 表
- **旧片段（引文）**：
  > 「| `A-ROOT-08` | GC keep-set | K=7 roots | `deleted ∩ reachable(keep)==∅` | `wrong_delete==0` |」「| `A-ROOT-11` | O(Δ) 预算 | 70k/2k fixture，Δ∈{0,10,100} | `p50` 阈值见 FC19-12；`abs(70k−2k)≤5ms` | 见 FC19 |」
- **新片段（完整可粘贴）**：

| case | 目标 | setup | oracle | 阈值 |
|---|---|---|---|---|
| `A-ROOT-08` | GC keep-set | `keep_last_n_roots=256` roots + 五时点 + 未过期 lease | `deleted ∩ reachable(keep)==∅`；mark 缺失/解码失败 → `deferred ∧ tombstoned==0` | `wrong_delete==0` |
| `A-ROOT-11` | O(Δ) 预算（门） | 70k/2k，Δ∈{0,10,100}；**另** single-dir 550k 与 2k | `p50` 门 = FC19-12（10/50/300）；`abs(70k−2k)≤5ms` | 见 FC19-12 |
| `A-ROOT-11b` | 单目录 550k 最坏 | `flat/f{i}` × 550k | `max(per_shard) < SHARD_MAX_ENTRIES`；归并 ≤150MB；RSS ≤1GB | 见 `03 §2.3` |
| `A-ROOT-11c` | 单 shard 超限 | 构造同 `shard_key` 65,537 条 | `CUI-E-225`（`reason="shard_entry_limit"`），不 OOM | 拒绝 |

- **理由**：H-ALG-06/09/12 —— 最坏 fixture 与门单点。
- **oracle**：`grep 'A-ROOT-11b' 14` ≥1；`grep 'K=7' 14` = 0。`[未实测]`

---

## P-38 · `06_工程规格.md` · `§U.4.8/§U.4.9/§U.4.11/§U.4.13`、`§U.7`、`§U.14`、`§B.3.2`

- **目标文件**：`06_工程规格.md`
- **节/锚**：下列六处
- **旧片段（引文）**：
  - `§U.4.9`：「`shard_key = 首组件`；根级文件 = `""`（root shard）；v1 固定；v2 保留（双组件）。」「`ShardDescriptor`：`{..., owner_hint, fencing_token}`。」
  - `§U.4.11`：「参数：`keep_last_n=256` / `max_age_days=7` / `gc_grace_s=3600` / `disk_budget=2GiB`」
  - `§U.4.13`：「Δ=0 ≤20ms / Δ≤10 ≤100ms / Δ≤100 ≤500ms（`[推导/预算]`）」「550k 冷建 | … | ≤300s；RSS ≤256MB（硬 ≤1GB）」
  - `§U.7`：「`550k ≤300s` / `RSS ≤256MB 目标、≤1GB 硬` / `GC grace=3600s, keep_last_n=256, max_age_days=7`」
  - `§U.14`：「归因 | Myers…按 `seq` 重放；`unique/multi/undecidable`…」
  - `§B.3.2`：「`K=7`（每路径版本上限）」；「**每路径版本上限 K=7**：`enforce_per_path_versions`…」
- **新片段（完整可粘贴）**：

```markdown
#### U.4.8 Merkle proof（替换信任/绑定段）
`expected_root_hash` 唯一权威 = 调用方（可信 `CURRENT`/`checkpoint`）；proof 内嵌副本必须相等（`CUI-E-213`）；
`normalize(proof.path)==normalize(expected_path)==path_utf8`（`CUI-E-233`）；
`shard_count == shard_leaf_count == 256 == SHARD_COUNT_FIXED` 且 8 个 siblings（`CUI-E-218`）；
`expected_entry_hash` 来自可信 Leaf/Bucket；每层带 `subtree_count/subtree_bytes`。

#### U.4.9 分片（替换）
- `shard_scheme_version=1` = **固定 256 片 hash-range**：`shard_key = sha256(canonical_path)[0]`（0..255）；`format 1` 无平铺 `shards[]`。
- `RootNode` 字段：… `shard_tree_format_version=1`、`shard_count=256`、`shard_merkle_root`；`global_root_hash = H_root(...)`。
- `ShardRoot`（CAS，键=`H_shard`）：`{shard_key(u8), shard_root_hash, entry_count, subtree_bytes, shard_struct_version}`；**不含** `owner_hint/fencing_token`（→ `ShardLease`）。
- `SHARD_MAX_ENTRIES=65536` → 超限 `CUI-E-225`（`shard_entry_limit`），拒绝不 OOM。
- `Leaf.path` = **完整归一化 worktree 相对路径**；`shard_key` 只选片；HAMT 键 = `sha256(full path)`。
- format 2（首组件）只读；`shards[]` 仅 format 2 允许；写入拒（`CUI-E-219`）。

#### U.4.11 GC（替换）
- keep-set = `keep_last_n_roots=256` 的可达集 ∪ 五时点 horizon ∪ 未过期 lease；`keep_versions_per_path=7` **单列**（非 root 数）。
- mark 任「缺失/解码失败/哈希不符」→ **abort**（`CUI-E-226`/`CUI-E-910`），`deferred=true`，`tombstoned==0`，不 sweep。
- 前提 P1（mark 完备性）+ P2（边完备性）显式；证明仅在 P1/P2 成立时适用。
- 参数：`keep_last_n_roots=256` / `keep_versions_per_path=7` / `max_age_days=7` / `gc_grace_s=3600` / `disk_budget=2GiB`。

#### U.4.13 复杂度/预算（替换阈值行）
- 增量 checkpoint：`O(Δ·D + log₂S)`（S=256）⇒ `O(Δ·D)`；**验收门 = 10/50/300ms（03 §2.1）**；`20/100/500ms` = 内部软预算/告警线，**不得作 FC19 判据**。
- 550k：**验收门 = ≤600s / 归并 ≤150MB / RSS>1GB 停手（03 §2.3）**；`300s / 256MB` = 设计目标（非门）。

#### U.7 预算/阈值（替换）
`FANOUT=32` / `MAX_DEPTH=13` / `BUCKET_MAX=64` / `SHARD_COUNT_FIXED=256` / `SHARD_MERKLE_DEPTH=8` / `SHARD_MAX_ENTRIES=65536` / `MAX_PATH_BYTES=4096` / `MAX_SEGMENT_BYTES=255` / `PROOF_MAX_BYTES=65536` / `NODE_CACHE_MAX_NODES=65536` / `NODE_CACHE_MAX_BYTES=64MiB` / **550k 门 ≤600s、归并 ≤150MB、RSS>1GB 停手**（设计目标 ≤300s/≤256MB，非门） / `GC grace=3600s, keep_last_n_roots=256, keep_versions_per_path=7, max_age_days=7`。

#### U.14 IDE 归因（替换该行）
归因 | Myers/Patience；按 `seq` 重放；**每行有序 action 链**（`PROVENANCE_CHAIN_MAX=64`）；`introduced_by` = 链首中 seq 最小；`tuned_by` = 其余；`touched` = 区间所有链并集；API 暴露 `candidate_action_ids`；超链/超预算 → `undecidable`（`chain_overflow`/`provenance_budget`）。

#### §B.3.2（替换）
`keep_versions_per_path=7`（每路径版本上限；**不是 root 数**）；root 保留数见 `keep_last_n_roots=256`（GC keep-set）。
```

- **理由**：GL 合并 `06 §U`（摘要层）必须与 `11/12/13/14` 同源；否则双门/双义复活。
- **oracle**：`grep 'keep_last_n ' 06` = 0；`grep 'K=7' 06`（除历史引文）= 0；`§U.4.13` 的 `20/100/500` 同行含「不得作 FC19 判据」。`[未实测]`

---

## P-39 · `01_理论推导.md` · `§2.2`（H-ALG-10）

- **目标文件**：`01_理论推导.md`
- **节/锚**：`§2.2`
- **旧片段（引文）**：
  > 「### 2.2 9.9 是模型恒等式（非拟合、非定律）」「> **9.9 的准确身份：模型恒等式** `R%·D_exp = α_ret·H·100/2 = 9.912`…」「- 它由**模型参数的代数抵消**得到…」
- **新片段（完整可粘贴）**：见 `17A §二 H-ALG-10「修复后 `01 §2.2`（可直接粘贴）」` 全文。
- **理由**：H-ALG-10 方案 A —— 反算是同义反复，不得称恒等式/模型证据。
- **oracle**：`grep '模型恒等式' 01` = 0；`grep '口径命名常数' 01` ≥1；`grep '升级为模型预测的条件' 01` ≥1。`[未测]`

---

## P-40 · `01` · `§6.3`（H-ALG-13）

- **目标文件**：`01_理论推导.md`
- **节/锚**：`§6.3 预算与 DE 校正`
- **旧片段（引文）**：
  > 「- **2σ 升级规则必须除设计效应 DE**：`DE = 5` 时若不除 DE，误升级 **18.55%**（不是名义的 2.3%）。`[推导]`（R10）」
- **新片段（完整可粘贴）**：

```markdown
- **2σ 升级规则必须除设计效应 DE**：`DE=5` 时未校正误升级的 **`18.55%` 在本实现口径下 `[未复现]`**（实测 ≈0.129，口径不同）；**该数值不得作为事实引用**。
- 在**过散模型**（`Var(p̂)=DE·p(1−p)/n`）下，未校正误升级的条件解析值 ≈ `1−Φ(z/√DE)` = `1−Φ(1.96/√5)` ≈ **0.190** `[推导]`（与 0.1855 同量级但**不等值**）；校正后 ≈ `α=0.05` `[推导]`。最终以修正实现实测为准 `[未实测]`。
```

- **理由**：H-ALG-13 —— 不把未复现数值写成事实；给可复算条件值。
- **oracle**：`grep '18.55%' 01` 命中同行含 `未复现`；`grep '\\[推导\\]（R10）'` 该句不再把 18.55% 作 `[推导]` 事实。`[未实测]`

---

## P-41 · `02_关键验证.md` · `V4.14`（+ `V1.5` 改名）

- **目标文件**：`02_关键验证.md`
- **节/锚**：`§4 V4.14`、`§1 V1.5`
- **旧片段（引文）**：
  > 「| V4.14 | **σ 预算 / DE 校正（FC4）** | p90/p95 分位使用断言；DE=5 时未校正误升级 18.55% → 校正后 | p90/p95 **100%** 正确；校正后误升级 **≤名义 α=0.05** |」「| V1.5 | 单路径 RTO（K=7 热） |」
- **新片段（完整可粘贴）**：

```markdown
| V4.14 | **σ 预算 / DE 校正（FC4）** | p90/p95 分位使用断言；DE=5 的 `de_false_escalation_rate`（corrected/uncorrected **同一 p̂ 分布**，只差 SE 的 DE 因子）；18.55% 标 `[未复现]`，不作门 | p90/p95 **100%** 正确；**校正后误升级 ≤ 0.05** | `[实证]`（执行期登记） | WP1 host 集成 |
| V1.5 | 单路径 RTO（`keep_versions_per_path=7` 热） | 守卫式逐路径恢复墙钟 p95 | **≤10ms** | `[实证]` | 同 V1.1 证据 |
```

- **理由**：H-ALG-13 + H-ALG-06。
- **oracle**：`grep '18.55% → 校正后' 02` = 0；`grep '校正后误升级 ≤ 0.05' 02` ≥1；`grep 'K=7' 02` = 0。`[未实测]`

---

## P-42 · `03_实验预注册.md` · `ID-99`（H-ALG-10）

- **目标文件**：`03_实验预注册.md`
- **节/锚**：`§2.6 ID-99`
- **旧片段（引文）**：
  > 「| `ID-99` | 9.9 恒等式复算 | \|`R%·D_exp − 9.912`\| / 9.912 | **≤1e-3** |」
- **新片段（完整可粘贴）**：

```markdown
| `ID-99` | 9.9 **口径命名常数**回归（**非模型证据**） | `NINE_NINE` 定义值未被改动：`|NINE_NINE − 9.912| / 9.912`；结果须含 `role="naming_constant"`、`evidence_role="regression_only"` | **≤1e-3**；`model_evidence==false` |
```

- **理由**：H-ALG-10 —— 只作常数回归，不作模型证据。
- **oracle**：`grep 'ID-99' 03` 同行含 `regression_only`；`grep '恒等式复算' 03` = 0。`[未实测]`

---

## P-43 · `03` · `DE-CORR`（H-ALG-13）

- **目标文件**：`03_实验预注册.md`
- **节/锚**：`§2.6 DE-CORR`
- **旧片段（引文）**：
  > 「| `DE-CORR` | σ 预算 / DE（FC4） | p90/p95 使用断言；DE=5 误升级率（未校正 18.55%）校正后 | p90/p95 **100%**；校正后 ≤名义 α=0.05 |」
- **新片段（完整可粘贴）**：

```markdown
| `DE-CORR` | σ 预算 / DE（FC4） | p90/p95 使用断言；`de_false_escalation_rate` 的 corrected/uncorrected **同一 p̂ 分布**（只差 SE 的 `DE` 因子）；报告 `corrected / uncorrected / p_true / n / DE / n_sim / seed`；`18.55% = [未复现]`（当前实现 ≈0.129，口径不同），**不作门** | p90/p95 **100%**；**校正后误升级 ≤0.05** |
```

- **理由**：H-ALG-13 —— 判据去 18.55% 绑定；定义可复算。
- **oracle**：`grep '未校正 18.55%' 03` = 0；`grep 'corrected / uncorrected' 03` ≥1；修正实现 `corrected ≤0.05 ∧ uncorrected > corrected`（见 `17A` oracle）。`[未实测]`

---

## P-44 · `03` · `§2.1 RTO-SINGLE` / `§3`（H-ALG-06）

- **目标文件**：`03_实验预注册.md`
- **节/锚**：`§2.1`、`§3`
- **旧片段（引文）**：
  > 「| `RTO-SINGLE` | 单路径 RTO（K=7 热）p95 | 恢复墙钟 | **≤10ms** |」「| **单路径 RTO** | K=7 热缓存，**≥5 次重复**（报 p50/p95） | …」
- **新片段（完整可粘贴）**：

```markdown
| `RTO-SINGLE` | 单路径 RTO（`keep_versions_per_path=7` 热）p95 | 恢复墙钟 | **≤10ms** |

| **单路径 RTO** | `keep_versions_per_path=7` 热缓存，**≥5 次重复**（报 p50/p95） | `北极星摘要 §一` |
```

- **理由**：H-ALG-06 —— 消除 `K=7` 第三义。
- **oracle**：`grep 'K=7' 03` = 0；`grep 'keep_versions_per_path=7' 03` ≥2。`[未实测]`

---

## 附：全量机判（合入后一次性跑，`[未实测]`）

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
$fail=@()
function Chk($cond,$msg){ if(-not $cond){ $script:fail += $msg } }

# 单点参数
$s11=Get-Content -LiteralPath (Join-Path $d '11_统一底座_架构与存储.md') -Raw
Chk ($s11 -match 'SHARD_COUNT_FIXED = 256') 'H-ALG-01: SHARD_COUNT_FIXED'
Chk ($s11 -match 'SHARD_MERKLE_DEPTH = 8')   'H-ALG-01: SHARD_MERKLE_DEPTH'
Chk ($s11 -match 'SHARD_MAX_ENTRIES = 65536') 'H-ALG-12: SHARD_MAX_ENTRIES'
Chk ($s11 -match 'INV-NODE-1') 'H-ALG-02: INV-NODE-1'
Chk ($s11 -match 'u64le\(subtree_count\) \|\| u64le\(subtree_bytes\)') 'H-ALG-02: counts in H_internal'
Chk ($s11 -notmatch 'owner_hint') 'H-ALG-03: owner_hint removed (except §1.4 quote)'
Chk ($s11 -match 'keep_last_n_roots') 'H-ALG-06: keep_last_n_roots'
Chk ($s11 -match 'keep_versions_per_path') 'H-ALG-06: keep_versions_per_path'

$s14=Get-Content -LiteralPath (Join-Path $d '14_统一底座_验证与红队.md') -Raw
Chk ($s14 -notmatch 'K=7') 'H-ALG-06: K=7 in 14'
Chk ($s14 -match 'p50\(Δ=0\)≤10ms') 'H-ALG-09: gate 10ms'
Chk ($s14 -match 'shard_leaf_count == 256') 'H-ALG-04: shard_count closure'

$s12=Get-Content -LiteralPath (Join-Path $d '12_统一底座_运行时与适配器.md') -Raw
Chk ($s12 -notmatch 'test_oid_bytes_equal') 'H-ALG-11: old test removed'
Chk ($s12 -match 'test_object_oid_equal_when_raw') 'H-ALG-11: raw-scoped test'
Chk ($s12 -match '热路径函数 = 10') 'S-ALG-13: 10 hot functions'

$s13=Get-Content -LiteralPath (Join-Path $d '13_统一底座_IDE时间线.md') -Raw
Chk ($s13 -match 'ActionChain') 'H-ALG-08: chain'
Chk ($s13 -match 'PROVENANCE_CHAIN_MAX') 'H-ALG-08: chain cap'
Chk ($s13 -match 'line_diff_computed') 'S-ALG-10: line_diff_computed'

$s01=Get-Content -LiteralPath (Join-Path $d '01_理论推导.md') -Raw
Chk ($s01 -notmatch '模型恒等式') 'H-ALG-10: no identity claim'
Chk ($s01 -match '口径命名常数') 'H-ALG-10: naming constant'

$s02=Get-Content -LiteralPath (Join-Path $d '02_关键验证.md') -Raw
Chk ($s02 -match '校正后误升级 ≤ 0.05') 'H-ALG-13: gate 0.05'
Chk ($s02 -match '未复现') 'H-ALG-13: 18.55% unreproduced'

if($fail.Count){ $fail | ForEach-Object { "FAIL: $_" }; exit 1 } else { "OK: all static checks" }
```

> 该脚本**未执行**（既有 spec 尚未合并 patch）；合入后由 GL/验证叶运行，结果落 `evidence/cui_root/alg_hard_static.json`。

---

## 附：不写清单（越界即违规）

- **不写**：`modules/**`、`test_reports/**`、`opencode/**`、`cherry-studio-v1.9/**`、`public/**`、`.eureka/**`、`.trae/documents/**`、其它 spec 本体（`01/02/03/06/11/12/13/14/17`）。
- **本文件只提供服务 GL 合并的 patch 文本**；合并动作、GN-004 审查、FC 取证均不在本叶。
- **三值**：**未闭合 / 未实测**；不得据本文件宣称算法闭合或 FC 通过。
