# A 叶 · 统一底座架构/存储 · append-ready fragments

> **用途**：GL-REFINE 合并用。每个 fragment 标注目标文件 + 插入点；**内容可直接追加**，不要重写正文。
> **来源**：`11_统一底座_架构与存储.md`（A 叶）。**不写**目标文件；只提供片段。
> **纪律**：append-only；不删除旧 FC/旧表述；旧 FC 只标“已被新 FC 吸收”。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F1  target=_contract.md  insertion=append §14 -->
<!-- ============================================================ -->

## §14 统一底座与分层 root（细化轮 A 叶 · append-only，2026-11-03）

> **性质**：本节为 `_contract` 的**追加约束**；不重开 §2 R1–R10、§4 术语、§5 FC1–FC18、§11 深化轮、§12 V1、§13 统一底座裁决。冲突时：§2/§4/§13 优先，本节只做**命名与映射的活性登记**。
> **来源**：`11_统一底座_架构与存储.md`（A 叶）。

### 14.1 活性命名（逐字）

| 层 | 规范名 |
|---|---|
| 统一底座 | `cui.core`（`cui.core.journal` / `cui.core.checkpoint` / `cui.core.root` / `cui.core.rollback` / `cui.core.coverage` / `cui.core.retention` / `cui.core.policy`） |
| 端口 | `cui.ports`：`StoragePort` / `HashPort` / `CompressionPort` / `ClockPort` / `FsPort` / `EventSourcePort` / `HostPort` / `SettingsPort` / `TelemetryPort` / `GovernancePort` / `TreePort` / `DiffPort` / `CasPort` |
| 适配器 | `cui.adapters.opencode` / `cui.adapters.eurekaagent` / `cui.adapters.fs` / `cui.adapters.sqlite` / `cui.adapters.git`（可选） / `cui.adapters.memory` / `cui.adapters.test` |
| 原生 | `cui.native`（可选 Rust，PyO3/maturin） |
| 入口 | `cui.cli` / `cui.api` |
| 活性协议 | `cui.core/1.0.0` / `cui.root/1.0.0` / `cui.signals/1.0.0` / `cui.timeline/1.0.0` / `cui.control/1.0.0` / `cui.adapters.opencode/1.0.0` / `cui.adapters.eurekaagent/1.0.0` |
| 历史/被吸收 | `cui.trackA/1.0.0` / `cui.djct/1.0.0`；WP3 内部 `cui.tree/1.0.0`（未列入活性规范，由 `cui.root/1.0.0` 取代；只读保留） |

### 14.2 旧 FC 吸收映射（**不删除旧 FC**）

| 旧 FC | 状态 | 新归属 |
|---|---|---|
| FC5 | **已被新 FC 吸收** | FC20 + FC21 |
| FC6 | **已被新 FC 吸收** | FC21 |
| FC7 | **已被新 FC 吸收** | FC19 |
| FC8 | **已被新 FC 吸收** | FC19 + FC20 |
| FC9 | **已被新 FC 吸收** | FC19 |
| FC10 | **已被新 FC 吸收** | FC20 + FC21 |

### 14.3 新 FC / WP（A 叶贡献 + 全局对齐）

| # | 判据（摘要） | 承载 WP | A 叶贡献 |
|---|---|---|---|
| **FC19** | 分层 root/storage：节点/哈希/序列化/路径/证明/分片/GC/迁移可施工且可机判 | **WP8** | **主责**（本文 §4–§10） |
| **FC20** | core + ports：7 子模块边界 + 13 端口 + 依赖规则/导入检查 | **WP7** | **主责**（本文 §2–§3） |
| **FC21** | 双适配器：opencode / eurekaagent 各自事件/路径/生命周期/设置边界 | **WP9** | 供给（§8.3） |
| **FC22** | Python/Rust：热路径清单 + PyO3 边界 + 纯 Python 回退 + 逐字节对拍 | **WP10** | **存储热路径**（§4.13、§10 U7） |
| **FC23** | IDE 时间线：action/round/session API + Monaco 薄视图 | **WP11** | 不主责（引用 `13`） |
| **FC24** | 开源解耦：核心纯/适配器薄/协议稳/可选依赖 | **WP12** | 供给（§2、§8.3） |
| **FC25** | 验证/红队：双通道 + 红先证 + 器械自检 | **WP13** | 供给（证据路径 §7） |
| **FC26** | 迁移映射：旧 WP1/WP2/WP3 → 新底座/适配器 keep/refactor/retire | **WP12** | **存储迁移主责**（§9） |

### 14.4 错误码增量（只登记，不重定义旧码）

- `CUI-E-1xx` 新增：`111 path_too_long` / `112 segment_too_long` / `113 invalid_unicode` / `114 trailing_slash` / `115 drive_relative` / `116 nul_or_control` / `117 normalization_version_unsupported`。
- `CUI-E-2xx` 新增：`211 shard_not_found` / `212 shard_root_mismatch` / `213 root_hash_mismatch` / `214 collision_bucket_overflow` / `215 proof_size_or_verify` / `216 lock_timeout` / `217 lock_stale_takeover` / `218 root_struct_version_unsupported` / `219 serialization_unsupported` / `220 node_decode_error` / `221 unknown_field` / `222 canonicalization_failed` / `223 path_hash_collision` / `224 shard_merge_conflict` / `225 shard_split_conflict` / `226 gc_aborted` / `227 keep_set_unresolved` / `228 refcount_underflow` / `229 fsync_root_failed` / `230 immutable_overwrite` / `231 generation_regression` / `232 shard_ownership_conflict` / `233 proof_path_mismatch` / `234 bucket_membership_mismatch`。
- `CUI-E-9xx` 新增：`908 root_undecidable_shard` / `909 proof_undecidable_serialization` / `910 gc_undecidable_keep_set` / `911 migration_undecidable_flat_root` / `912 schema_version_unknown` / `913 hash_alg_unavailable`。
- 既有 `100–110 / 200–210 / 300–308 / 400–407 / 500–508 / 900–907` **不重定义**。

### 14.5 迁移纪律

- 旧 `cui.trackA/1.0.0` / `cui.djct/1.0.0` / `cui.tree/1.0.0` **只读兼容**；**新写入**一律 `cui.core/1.0.0` / `cui.root/1.0.0`。
- 旧 FC5–FC10 证据**保留**为迁移输入；**不得**当作 FC19–FC26 的新证据；新证据落 `modules/模块14_崔判官系统/evidence/cui_*`。
- 旧 `06 §A/§B` 保留为历史设计输入；活性语义 = `06 §U` + `11`。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F2  target=06_工程规格.md  insertion=append §U -->
<!-- ============================================================ -->

## §U 统一底座（cui.core）存储与分层 root 深规格（append-only，2026-11-03）

> **来源**：`11_统一底座_架构与存储.md`（A 叶）。本节为**活性施工正本**；`§A/§B` 保留为历史设计输入与迁移参考（`_contract §13.2`）。冲突：`_contract` > 本节 > `§A/§B`。
> **三值**：未闭合。`§U` 完成 ≠ FC19/FC20 闭合；须 GN-004 独立审查 + 机判 + 人类裁决。

### §U.1 定位与取代关系

- 统一底座 = `cui.core`（journal / checkpoint / root / rollback / coverage / retention / policy）+ 两适配器（`cui.adapters.opencode` / `cui.adapters.eurekaagent`）。
- 取代：`06 §A.4.2` 的 git tree OID root 后端、`track_b/tree.py` 的 16 路/8 层 HAMT、`track_a/runtime.py` 的 flat manifest root。旧 `trackA`/`djct`/`tree` 只读。
- 不纳入：electron/cherry/opencode 宿主细节（→ `12`）、IDE 时间线（→ `13`）、测试/红队（→ `14`/`04`）、治理三族裁决（`GovernancePort` 注入）。

### §U.2 目录树与依赖规则

```text
cui/core/{journal,checkpoint,root,rollback,coverage,retention,policy}/
cui/ports/{storage,hash,compression,clock,fs,eventsource,host,settings,telemetry,governance,tree,diff,cas}.py
cui/adapters/{opencode,eurekaagent,fs,sqlite,git,memory,test}/
cui/native/  cui/cli/  cui/api/
```

| 源 \ 目标 | `cui.ports` | `cui.core` | `cui.adapters` | stdlib | 第三方 | 宿主 |
|---|---|---|---|---|---|---|
| `cui.core.*` | ✅ | ✅ | ❌ | ✅（纯） | ❌ | ❌ |
| `cui.ports.*` | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ |
| `cui.adapters.*` | ✅ | ❌ | ✅ | ✅ | ✅ | ✅（仅对应宿主） |
| `cui.cli`/`cui.api` | ✅ | ✅ | ✅（组合根） | ✅ | ✅ | ❌ |

**硬规则**：core 不得 import `hashlib/zlib/zstandard/sqlite3/socket/subprocess/pathlib/shutil/tempfile`；不得模块级可变全局；不得 `os.environ`；adapter 不得反向 import core；import 图 SCC 全为 1。机检脚本 `tools/check_imports.py`（规则见 `11 §2.3`）。

### §U.3 7 个 core 子模块边界（摘要）

| 模块 | 职责 | 不做什么 | 状态机 | 关键错误码 |
|---|---|---|---|---|
| `cui.core.journal` | WAL 帧/fsync/恢复/watermark | 不决定 checkpoint/root | `closed→opening→recovering→ready→draining→closed`；`ready→degraded` | 300–308 |
| `cui.core.checkpoint` | 五时点/发布/`ROOT` 32B/registry/`checkpoint_ref` | 不算 root、不裁决、不 GC | `idle→validating→publishing→published/diverged/failed` | 303/304/306/407 |
| `cui.core.root` | 分层 root（HAMT+分片+Merkle）/pathnorm/proof/GC mark/迁移 | 不做 checkpoint/rollback/retention 决策 | 对象 `absent→building→published→superseded→tombstoned→swept`；指针 `old→writing→fsync→swapped` | 209/211–234 |
| `cui.core.rollback` | 守卫式逐路径/expected post-image/三列表/审计 | 不算 diff、不签 capability、不强制覆盖 | `idle→validating→applying→verifying→journaling→done/partial/undecidable` | 202/203/401/403/404 |
| `cui.core.coverage` | 三 watermark 合成三值/缺失归因 | 不发布、不裁决、不猜缺失 | 纯函数，单调取最坏 | 900–907 |
| `cui.core.retention` | keep-set/P5/SA/两阶段 GC/lease/quorum | 不删未确认、不改 checkpoint、不写工作区 | `idle→planning→marking→tombstoning→grace_wait→sweeping→done/deferred/aborted` | 208/508/901 |
| `cui.core.policy` | θ/IG7/clamp/risk/R(D)/σ/scope/设置校验 | 不读宿主、不直接持久化、不减强制点 | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |

### §U.4 分层 root

#### U.4.1 节点类型与字段

- `Leaf`：`t="leaf"`, `v="cui.root/1.0.0"`, `root_struct_version=1`, `path`, `entry`；单路径；`node_hash=H_leaf`。
- `InternalNode`：`t="internal"`, `depth∈0..12`, `bitmap:uint32`, `children:bytes32[]`（slot 升序）, `subtree_count:uint64`, `subtree_bytes:uint64`；`node_hash=H_internal`。
- `CollisionBucket`：`t="bucket"`, `depth=13`, `entries:[{path,entry}]`（path 升序，2..64）；`node_hash=H_bucket`；超 64 → `CUI-E-214`。
- `ShardRoot`：`t="shard"`, `shard_key`, `shard_struct_version=1`, `root_hash:bytes32`, `entry_count`, `subtree_bytes`, `owner_hint`, `fencing_token`；`node_hash=H_shard`。
- `RootNode`：`t="root"`, `root_struct_version=1`, `hash_alg_id="sha256"`, `serialization_version=1`, `shard_scheme_version=1`, `generation`, `shard_count`, `shards:ShardDescriptor[]`, `total_entry_count`, `total_bytes`, `global_root_hash:bytes32`, `prev_root_hash?`, `created_ts?`（后二者不参与 root hash）。

#### U.4.2 哈希与域分离（SHA-256；整数 little-endian）

```text
H_leaf   = SHA256("cui.leaf\0" || u32le(len(path)) || path || u32le(len(entry_cbor)) || entry_cbor)
H_internal = SHA256("cui.internal\0" || u8(depth) || u32le(bitmap) || u16le(n) || child[0..n-1])
H_bucket = SHA256("cui.bucket\0" || u8(depth) || u16le(n) || Σ(u32le(len(path))||path||u32le(len(entry_cbor))||entry_cbor))
H_shard  = SHA256("cui.shard\0" || u32le(len(key)) || key || root_hash || u64le(entry_count) || u64le(bytes) || u16le(shard_struct_version))
H_pair   = SHA256("cui.shardpair\0" || u16le(level) || left || right)
H_root   = SHA256("cui.root\0" || u16le(root_struct_version) || u8(serialization_version) || u8(shard_scheme_version)
                 || u8(len(hash_alg_id)) || hash_alg_id || u32le(shard_count) || merkle_root)
EMPTY_MERKLE = SHA256("cui.root.empty\0")
```

分片 Merkle：叶子 = `H_shard`，按 `shard_key` 升序；两两 `H_pair`；奇数上提；`global_root_hash=H_root(...)`。

#### U.4.3 扇出/深度/碰撞桶

| 参数 | 值 | 理由 |
|---|---|---|
| `FANOUT` | **32**（5 bits/level） | 32 路；缓存友好 |
| `MAX_DEPTH` | **13** | 65-bit 地址；550k 期望深度 ≈3.79；生日上界 ≈4.1e-9；残余碰撞由 bucket 确定性承接 |
| `BUCKET_MAX` | **64** | 超限 `CUI-E-214` |
| `LEAF_MAX_ENTRIES` | **1** | proof 最小 |
| `LOAD_FACTOR_TARGET` | **≤0.75** | 仅告警/缓存，不改结构 |

#### U.4.4 规范序列化

- 活性 = canonical CBOR（RFC 8949 deterministic）：map key 按编码长度+字节序；整数最短；禁 float/indefinite/重复键；text UTF-8 NFC；数组语义顺序（children slot 升序 / bucket path 升序 / shards shard_key 升序 / chunks 索引升序）。
- fallback = canonical JSON（JCS），仅 `serialization_version=2` 且 `H_root` 域标签 `"cui.root.json\0"`；**不得**与 CBOR root 互比。
- 违反 → `CUI-E-222`。

#### U.4.5 路径规范化（`normalization_version=1`）

顺序：UTF-8 校验 → NUL/控制符拒绝 → `\→/` → UNC 拒绝 → 盘符/绝对拒绝 → ADS 拒绝 → 尾斜杠拒绝 → NFC → 段处理（丢 `.`、消解 `..`、单段 ≤255B）→ 全路径 ≤4096B。大小写：保留原字节 + 同父 casefold 碰撞检测（`CUI-E-106`）。symlink/junction：中间分量拒绝（`CUI-E-103`）；末分量可记录为 `kind=symlink`，不跟随。

拒绝码：`100/101/102/103/104/105/106/107/111/112/114/115/116`。

#### U.4.6 rename

`rename(A→B) = unlink(A) + add(B, entry)`；`rename_hint` 仅 UI/diff 提示（`identity=false`），不参与 root/回滚身份。

#### U.4.7 算法签名（每项 input/output/errors/idem/complexity 见 `11 §4.7`）

`build_root` / `update_path` / `diff_root` / `proof_generate` / `proof_verify` / `shard_merge`（v1 `CUI-E-224`）/ `canonical_serialize` / `path_normalize` / `gc_mark_sweep`。

#### U.4.8 Merkle proof

- 二进制 head：`"CUP1"` + `proof_version=1` + `root_struct_version` + `hash_alg_id` + `serialization_version` + `shard_scheme_version` + flags + path + entry_hash + shard_key/index/count + shard_siblings + shard_descriptor_cbor + hamt_depth/levels(bitmap,slot,siblings) + terminal + expected_root_hash。
- 验证 9 步：头校验 → path 归一化相等 → terminal 解码/`H_leaf` 或 `H_bucket` → 自底向上 `H_internal` → 比 `ShardDescriptor.root_hash` → `H_shard` → 分片 Merkle → `H_root` → 比 `expected_root_hash`；任一不符 → `212/213/215/233/234`。
- 上界 `PROOF_MAX_BYTES=65536`；典型 ≤16KiB。

#### U.4.9 分片

- `shard_key = 首组件`；根级文件 = `""`（root shard）；v1 固定；v2 保留（双组件）。
- `ShardDescriptor`：`{shard_key, shard_root_hash, entry_count, subtree_bytes, shard_struct_version, owner_hint, fencing_token}`。
- `global_root_hash = H_root(..., merkle(H_shard))`。
- v1：split/merge **禁用**（`CUI-E-224/225`）；空 shard publish 时移除。v2：`SHARD_SPLIT_ENTRIES=65536` / `SHARD_SPLIT_BYTES=256MiB` / `SHARD_MERGE_ENTRIES=8192`（未启用）。

#### U.4.10 并发/发布

- 每 worktree 单 root publisher；分片可并行写（`ShardLease`）。
- 锁 `lock.json={owner_token,pid,hostname,worktree,acquired_at,lease_expires_at,generation,version}`；`O_CREAT|O_EXCL`；超时 `CUI-E-216`；陈旧接管 `CUI-E-217`；心跳 `lease_ttl/3`。
- 发布：写不可变 RootNode → fsync 对象+目录 → 写 `CURRENT.tmp` → fsync → rename `CURRENT` → fsync 目录；保留 `CURRENT.prev`。
- reader：读 `CURRENT` → 校验 root_oid/root_hash/generation → 读不可变对象；不符 → `CUI-E-213` → 回退 `.prev` → 否则 `CUI-E-901`。

#### U.4.11 GC

- keep-set = checkpoint keep-set + `CURRENT` + 未过期 lease + 迁移窗口旧 root。
- mark 从 keep+leases 出发；`mark ⊇ R(keep)`；只删 `tombstone ∧ ¬mark ∧ age>grace ∧ lease≤now` ⇒ `deleted ∩ R(keep)=∅`。
- 结构缺失/哈希不符/桶非法 → abort（`CUI-E-226`），不 sweep；分区/quorum 失去只 mark（`CUI-E-508`）。
- 参数：`keep_last_n=256` / `max_age_days=7` / `gc_grace_s=3600` / `disk_budget=2GiB`；审计 `gc_audit.jsonl`。

#### U.4.12 版本化/迁移

| 字段 | 值/规则 |
|---|---|
| `root_struct_version` | `1`；结构变更 → 2.0 |
| `hash_alg_id` | `"sha256"`；换算法 → 2.0 + 全量重哈希 |
| `serialization_version` | `1` CBOR / `2` JSON（不互比） |
| `shard_scheme_version` | `1` 首组件 / `2` 保留 |
| `normalization_version` | `1` |
| `proof_version` | `1` |

- flat manifest → layered：`migrate_flat_manifest()`；旧行 `root_format="flat-manifest"` 只读；新行 `cui.root/1.0.0`。
- `cui.tree/1.0.0` → layered：`migrate_tree_v1()`；旧对象只读；双读窗口 ≥1 保留周期；禁降级写。

#### U.4.13 复杂度/预算

| 能力 | 表达式 | 目标 |
|---|---|---|
| 增量 checkpoint | `O(Δ·D)`，D≤13 | Δ=0 ≤20ms / Δ≤10 ≤100ms / Δ≤100 ≤500ms（`[推导/预算]`） |
| diff | `O(Δ·D+k)` | 显式路径 `O(k·D)` |
| proof | `O(D+log S)` | ≤64KiB |
| 分片并行 | `O(Δ·D/S)` | v1 一 shard 单写者 |
| 550k 冷建 | `O(N·D)` + 外部排序 | ≤300s；RSS ≤256MB（硬 ≤1GB） |
| GC | `O(R+E)` | 只 mark/sweep |
| 缓存 | ≤65536 节点/64MiB | LRU |

### §U.5 数据模型

见 `11 §5`（RootNode / ShardDescriptor / Entry / CheckpointRecord / CoverageRecord / JournalFrame / CAS 8B 头 / MerkleProof）。关键：`content_oid = sha256(raw)`；`object_oid = sha256(header||stored)`；`checkpoint_ref()` 载荷仍为 `{root, seq, manifest_oid, coverage}`，`manifest_oid = root_oid`。

### §U.6 错误码

见 `_contract §14.4`（与本节同源）；`06 §1.4` 旧码不重定义。

### §U.7 预算/阈值

`FANOUT=32` / `MAX_DEPTH=13` / `BUCKET_MAX=64` / `MAX_PATH_BYTES=4096` / `MAX_SEGMENT_BYTES=255` / `PROOF_MAX_BYTES=65536` / `NODE_CACHE_MAX_NODES=65536` / `NODE_CACHE_MAX_BYTES=64MiB` / `550k ≤300s` / `RSS ≤256MB 目标、≤1GB 硬` / `GC grace=3600s, keep_last_n=256, max_age_days=7`。

### §U.8 迁移 keep/refactor/retire（摘要）

- Track A：`tree.py` retire（compat_flat 只读）；`cas.py`/`checkpoints.py`/`journal.py`/`runtime.py`/`patches.py`/`five_tp.py`/`events.py`/`lock.py` refactor；`crc32c.py`/`util.py` keep。
- Track B：`tree.py`/`manifest.py`/`cas.py`/`oid.py`/`cbor.py`/`retention.py`/`djct.py`/`cluster.py`/`rd.py`/`settings.py` refactor；`aggregate.py` keep。
- 旧证据保留为迁移输入，不作新 FC 证据；新证据 `evidence/cui_*`。

### §U.9 未验证/假设

见 `11 §10`（U1–U12）；`§Z` 追加同源条目。

### §U.10 静态断言锚（SA-U-*）

| 断言 | grep/计数 | 下限 |
|---|---|---|
| `SA-U-01` | `## §U` 存在 + `### §U.1`…`§U.10` | 1 + 10 |
| `SA-U-02` | 7 个 `cui.core.*` 子模块名全部出现 | 7 |
| `SA-U-03` | 13 个 `*Port` 名全部出现 | 13 |
| `SA-U-04` | `FANOUT = 32` 与 `MAX_DEPTH = 13` | 2 |
| `SA-U-05` | 5 类节点名 `Leaf`/`InternalNode`/`CollisionBucket`/`ShardRoot`/`RootNode` | 5 |
| `SA-U-06` | `root_struct_version`/`hash_alg_id`/`serialization_version`/`shard_scheme_version` | 4 |
| `SA-U-07` | `CUI-E-2[0-9][0-9]` 去重计数 | ≥20 |
| `SA-U-08` | `def build_root`…`def gc_mark_sweep` 签名 | ≥9 |
| `SA-U-09` | `MerkleProof` 二进制布局块存在 | 1 |
| `SA-U-10` | 迁移 keep/refactor/retire 行数 | ≥16 |
| `SA-U-11` | `evidence/cui_root/` | 1 |
| `SA-U-12` | 旧 `cui.trackA`/`cui.djct` 标历史 | 2 |

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F3  target=spec.md  insertion=§三 追加 -->
<!-- ============================================================ -->

### 3.2 追加闭合判据 FC19–FC26（统一底座＋双适配；**追加判据，不替代 FC1–FC18**）

> **来源**：`_contract §14.3` / `11 §十一`。**不重开/不改写** FC1–FC18。旧 FC5–FC10 **不删除**，只标“已被新 FC 吸收”。

| # | 追加闭合判据（可机判/可复算） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC19** | **分层 root/storage**：`11`/`06 §U` 含 5 类节点字段、`FANOUT=32`/`MAX_DEPTH=13`、6 个域分离哈希、canonical CBOR、路径规范化 12 类拒绝、rename=删除+新增、9 个算法签名、proof 二进制+9 步验证、shard key=首组件、并发/GC/版本化/迁移；`SA-U-*` 可机判；缺任一 → 不成立 | **WP8** | `11` + `06 §U` + `SA-U-*` 输出 + `evidence/cui_root/*` |
| **FC20** | **core + ports**：7 子模块边界齐（职责/不做什么/输入/输出/状态机/错误码/不变量/证据/消费者）+ 13 端口 + 依赖规则；`tools/check_imports.py` 输出 `cycle=0/adapter_to_core=0/host_leak=0/core_io=0` | **WP7** | `11 §2–§3` + `evidence/cui_root/root_import_rules.json` |
| **FC21** | **双适配器**：`cui.adapters.opencode` 与 `cui.adapters.eurekaagent` 各自事件源/路径/scope/五时点/生命周期/设置/治理边界可施工；共享仅经 ports/core；无反向 import | **WP9** | `12` + 适配器边界表 + 导入检查 |
| **FC22** | **Python/Rust**：热路径清单（HAMT/proof/path hash/CAS 批量/550k）+ PyO3 边界 + 纯 Python 回退 + property 双后端逐字节对拍；无 native 时纯 Python 必须通过 | **WP10** | `11 §4.13/§10 U7` + `evidence/cui_root/root_roundtrip.json` |
| **FC23** | **IDE 时间线**：`cui.timeline/1.0.0` action/round/session API + hunk 归因 + coverage 三值 + Monaco 薄视图 + `sessionBaseline` 回退 | **WP11** | `13` + `evidence/cui_timeline/*` |
| **FC24** | **开源解耦**：核心纯（无宿主名/IO/全局/隐式配置）、适配器薄、协议稳（semver+版本字段）、可选依赖（`cui[git]`/`cui[native]`/`cui[zstd]`）、安全默认 | **WP12** | `11 §2/§8.3` + 导入检查 + 依赖清单 |
| **FC25** | **验证/红队**：双通道（A 过饱和 + B MDLT 提示词注入）+ 红先证两跑 + 器械自检；覆盖 550k/增量/proof/路径/分片/并发/GC/迁移 | **WP13** | `14` + `04` + `scenarios` + `evidence/cui_root/*redgreen*` |
| **FC26** | **迁移映射**：旧 WP1/WP2/WP3 → 新底座/适配器；keep/refactor/retire 逐文件；旧测试保持绿；旧证据只作迁移输入 | **WP12** | `11 §9` + `migration_test_map.json` + `evidence/cui_root/root_migration.json` |

> **旧 FC 吸收（保留原表，只加状态列）**：FC5→FC20+FC21；FC6→FC21；FC7→FC19；FC8→FC19+FC20；FC9→FC19；FC10→FC20+FC21。**不得删除旧 FC 行**。
> **双向覆盖**：FC19–FC26 均挂 WP7–WP13；WP7–WP13 至少各承载一条（见 A-F5）；FC1–FC18 原映射不变。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F4  target=checklist.md  insertion=§一 追加 -->
<!-- ============================================================ -->

### 1.2 追加判据 → 工作包 → 独立证据（FC19–FC26；**不替代 FC1–FC18**）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC19** | WP8 | `11` + `06 §U` 的节点/哈希/序列化/路径/算法/proof/分片/并发/GC/版本/迁移节齐；`SA-U-01..12` 命中 | `grep -c '^### §U\.' 06` ≥10；`grep 'FANOUT = 32'`/`MAX_DEPTH = 13`；`grep -c 'def '` ≥9；`evidence/cui_root/root_build_550k.json` |
| **FC20** | WP7 | 7 子模块边界表 + 13 端口 + 依赖规则；导入检查四项全 0 | `python tools/check_imports.py --root cui --json` → `cycle=0/adapter_to_core=0/host_leak=0/core_io=0` |
| **FC21** | WP9 | 两适配器边界表（事件/路径/五时点/生命周期/设置/治理）+ 无反向 import | `grep` 适配器节 + 导入检查 `adapter_to_core=0` |
| **FC22** | WP10 | 热路径清单 + PyO3 边界 + 纯 Python 回退 + 逐字节对拍 | `evidence/cui_root/root_roundtrip.json` → `byte_identical=true` 或无 native 时 `python_only_pass=true` |
| **FC23** | WP11 | `13` 的 action/round/session API + hunk 归因 + coverage + Monaco + 回退 | `13` 节存在 + `evidence/cui_timeline/*` |
| **FC24** | WP12 | 核心纯度/适配器薄/协议稳/可选依赖/安全默认 | 导入检查 + 依赖清单 grep |
| **FC25** | WP13 | 双通道 + 红先证两跑 + 器械自检；8 类存储用例 | `14` + `04` + `scenarios` + `evidence/cui_root/root_redgreen.json` |
| **FC26** | WP12 | keep/refactor/retire 逐文件 + 旧测试保持绿 + 旧证据只作迁移输入 | `11 §9` + `migration_test_map.json` + `evidence/cui_root/root_migration.json` |

- **旧 FC 行保留**：FC5–FC10 原行不删除；在“备注”列追加“已被新 FC 吸收：FC5→FC20+FC21；FC6→FC21；FC7→FC19；FC8→FC19+FC20；FC9→FC19；FC10→FC20+FC21”。
- **双向覆盖**：FC19–FC26 ↔ WP7–WP13 无漏无余；FC1–FC18 原映射不变。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F5  target=topology.md  insertion=§十七 追加 -->
<!-- ============================================================ -->

## 十七、统一底座细化轮拓扑（v3 · append-only，2026-11-03）

> **性质**：追加；不改 §一–§十六。根 = `GL-REFINE`；A 叶 = 架构/存储/分层 root；其余叶由 GL 按 `_contract §13.3` 指派。

### 17.1 工作图（WP7–WP13）

```
GL-REFINE（根 / 合并者）
├─ A 架构/存储/分层 root（本叶）── WP7 + WP8（core/ports + layered root/storage）
├─ B 运行时/适配器 ───────────── WP9（双适配）
├─ C IDE 时间线 ──────────────── WP11
├─ D 验证/红队 ───────────────── WP13（+ WP10 对拍证据）
└─ E 迁移/开源解耦 ───────────── WP12（消费 A 的 §9 映射）
```

### 17.2 点级矩阵（追加）

| 点 | 写面（文件/区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **A** | `11_统一底座_架构与存储.md` + `_refine_fragments/A_arch_storage.md` | 无 | `_contract §13` + `06` + 现有 track_a/b | VB-R-A | 可隔离 | FC19/FC20 的节/字段/签名/错误码/预算齐；旧 FC 吸收标注；不写产品代码 |
| **B** | `12_统一底座_运行时与适配器.md` | 无 | `_contract §13` + A 的 ports | VB-R-B | 可隔离 | 两适配器边界齐；无反向 import |
| **C** | `13_统一底座_IDE时间线.md` | 无 | A 的 `cui.root`/`cui.timeline` | VB-R-C | 可隔离 | action/round/session + hunk 归因 + Monaco 薄视图 |
| **D** | `14_统一底座_验证与红队.md` + `04` 追加 | runner（stdlib） | A/B/C + `_contract FC19–FC26` | VB-R-D | 可隔离 | 双通道 + 红先证 + 覆盖矩阵；FC19–FC26 证据路径 |
| **E** | `11 §9` 消费 + `migration_test_map.json` + `05 §G` | 无 | A/B | VB-R-E | 可隔离 | keep/refactor/retire 逐文件；旧测试保持绿 |

### 17.3 冲突图 / MIS（追加）

| # | 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|---|
| R-E1 | 同文件（四件套合并） | 全叶 → GL | 合并边 | GL 单点合并；叶只交片段 |
| R-E2 | 接口 | A → B/C/D/E | 接口边 | A 的 ports/root 契约先冻结；其余按 A 命名 |
| R-E3 | 严格依赖 | A → E | 串行边 | E 消费 A 的 §9 映射 |
| R-E4 | 严格依赖 | A/B/C → D | 串行边 | D 必须消费完整规格 |
| R-E5 | 调度（证据装置） | A（静态）↔ D（runner） | 调度边 | 纯文档；runner stdlib、不连 4096/8770 |

```
MIS-R1 = { A, B, C }   （3 点；写面 11 / 12 / 13 不相交；无严格依赖）
MIS-R2 = { E }         （1 点；消费 A）
MIS-R3 = { D }         （1 点；严格后置 A/B/C）
```

- **逐对复算**：A=`11`+fragments；B=`12`；C=`13`；三写面互斥；无装置；`MIS-R1` 最大独立集 = 3（E 依赖 A、D 依赖 A/B/C，不可并入）。**未人为缩宽**。
- **动态复核**：每波开始/结束、A 冻结后、D 完成后、资源 <6144MB → 显式回答串并行/深度/宽度/装置；资源紧张减宽度/串行，**不删除语义层**。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F6  target=tasks.md  insertion=§一/§七 追加 -->
<!-- ============================================================ -->

### T7–T13（WP7–WP13，细化轮追加批）

- [ ] **T7 WP7 core+ports**（A 叶）：`11 §2–§3`；7 子模块 + 13 端口 + 依赖规则 + `tools/check_imports.py` 规格　`[P]` P-R-A　判据 FC20　回退：`_contract §14`
- [ ] **T8 WP8 layered root/storage**（A 叶）：`11 §4–§10`；节点/哈希/序列化/路径/算法/proof/分片/并发/GC/版本/迁移　`[P]` P-R-A　判据 FC19　回退：`11 §1.4` 旧引文
- [ ] **T9 WP9 双适配器**（B 叶）：`12`；opencode/eurekaagent 边界　`[P]` P-R-B　判据 FC21　回退：`_contract §13.2`
- [ ] **T10 WP10 Python/Rust**（D 叶协同）：热路径 + PyO3 + 纯 Python 回退 + 对拍　`[P]` P-R-B　判据 FC22　回退：纯 Python 基线
- [ ] **T11 WP11 IDE 时间线**（C 叶）：`13`；action/round/session + Monaco　`[P]` P-R-B　判据 FC23　回退：`sessionBaseline`
- [ ] **T12 WP12 开源解耦 + 迁移**（E 叶）：`11 §9` + `migration_test_map.json` + 依赖/协议/安全默认　`[S]`（消费 A）　判据 FC24/FC26　回退：旧测试保持绿
- [ ] **T13 WP13 验证/红队**（D 叶）：`14` + `04` 追加 + 双通道 + 红先证 + 器械自检　`[S]`（严格后置）　判据 FC25　回退：该案 `UNDECIDABLE`

> **P-R-A** = `{A}`（T7+T8 同叶同写面，内部串行）；**P-R-B** = `{B,C,D 的规格部分}`（写面 `12`/`13`/`14` 不相交）；**S** = T12/T13 严格后置。计数：`T7=1 / T8=1 / T9=1 / T10=1 / T11=1 / T12=1 / T13=1`（若 GL 细分可再拆，不改变语义）。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F7  target=README.md  insertion=§一/§二 追加 -->
<!-- ============================================================ -->

### 统一底座细化轮入口（append）

- **读序追加**：`11_统一底座_架构与存储.md`（A 叶：core/ports + 分层 root + 存储 + 迁移）→ `_refine_fragments/A_arch_storage.md`（GL 合并片段）。
- **文件职责追加**：`11` = 统一底座架构/存储深规格（活性施工正本，待 GL 合并为 `06 §U`）；`_refine_fragments/A_arch_storage.md` = append-ready 片段（不直接生效）。
- **状态追加**：细化轮 A 叶产物已落盘；**未闭合**；旧 Track A/B 为历史/迁移输入；新 FC19–FC26 待 GL 合并与 GN-004。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F8  target=note.md  insertion=§一/§二 追加 -->
<!-- ============================================================ -->

### 细化轮 A 叶（架构/存储/root）追加

- **工程过程**：读 `_contract §4/§11/§13` + `06 §0/§1/§A/§B` + `topology §十六` + `track_a/track_b/**` → 产出 `11_统一底座_架构与存储.md` + `_refine_fragments/A_arch_storage.md`（A-F1..A-F9）→ 不改产品代码/四件套/`_contract`/`06`。
- **交接状态**：A 叶产物已落盘；**未闭合**；旧 FC5–FC10 标“已被新 FC 吸收”；迁移 keep/refactor/retire 已给；未验证 U1–U12 显式。
- **接续入口**：GL 合并 A-F1→`_contract §14`、A-F2→`06 §U`、A-F3→`spec §三`、A-F4→`checklist §一`、A-F5→`topology §十七`、A-F6→`tasks §一/§七`、A-F7→`README`、A-F8→`note`、A-F9→`06 §Z`；合并后 GL 拉起 GN-004 T1'。

---

<!-- ============================================================ -->
<!-- FRAGMENT A-F9  target=06_工程规格.md  insertion=§Z 追加 -->
<!-- ============================================================ -->

### §Z.5 统一底座存储未判定/假设（append）

| # | 项 | 状态 | 取证路径 |
|---|---|---|---|
| U1 | opencode SSE 精确事件名/agent 字段 | `[待实测]` | WP2 attach 核对 |
| U2 | 550k 分层 root 冷建 ≤300s / ≤256MB | `[预算/未实测]` | `evidence/cui_root/root_build_550k.json` |
| U3 | FANOUT=32 / MAX_DEPTH=13 优于 16/8 | `[推导]` | `root_incremental.json` |
| U4 | 深度 13 对对抗路径充分性 | `[推导]`（生日界 + bucket） | `root_build_550k.json` + redteam |
| U5 | Windows reparse point/junction 全类型 | `[部分实证]` | `root_pathnorm.json` |
| U6 | Windows 目录 fsync 等价性 | `[推导]` | `root_concurrency.json` |
| U7 | Rust/PyO3 与纯 Python 逐字节一致 | `[未实现]` | `root_roundtrip.json` |
| U8 | v2 分片 split/merge 阈值 | `[设计/未启用]` | `CUI-E-224/225` |
| U9 | GC 跨分区/quorum 分布式行为 | `[设计级]` | `root_gc.json`（单机） |
| U10 | `dir` 类型递归目录树 | `[未实现]`（v1 仅 file/symlink/chunked） | 设计扩展 |
| U11 | 旧 flat manifest 非 file 条目 | `[未覆盖]` | `root_migration.json` |
| U12 | `serialization_version=2` JSON root 互操作 | `[设计]`（不与 CBOR 互比） | `serialize_vectors.json` |

---

> **合并校验（GL 用）**：A-F2 的 `§U.10 SA-U-*` 必须能在合并后的 `06` 上机判；A-F3/A-F4 的 FC19–FC26 必须与 A-F5 的 WP7–WP13 双向覆盖；A-F1 的旧 FC 吸收映射必须逐字保留旧 FC 行。**A 叶不代 GN-004 裁决。**
