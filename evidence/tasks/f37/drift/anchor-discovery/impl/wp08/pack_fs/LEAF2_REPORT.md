# Leaf-2 报告 · WP-08 GC `CUI-E-226` / pack retention / fs 退役

- 日期：2026-11-16
- 角色：GL-C / WP-08 GC+pack+fs 产品叶（Leaf-2）
- 依据：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/GL_C_WP08_WIRING_ADDENDUM.md`（§1 写面 / §4 不变量）、`.trae/documents/20261115_模块14_WP08_GC保留fs退役_pack.md`
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（叶角色参考已读），结论外置独立核验留待 Leaf-4（本报告只交数据，不判 PASS/FAIL、不宣称闭合）
- 约束：1e4 级别；未跑 1e6 / dev / live；未 pip；未重启核/桥；无弹窗（无子进程）；单案 <120s，未持 `heavy_case_lock`（全部 <1s）

## 0. 一句话结论（数据，不是判据）

A) GC 端到端：pre-fix 以 `CUI-E-226 / hash_mismatch` 中止（abort_oid = 一个 blob 的 `object_oid`）→ post-fix 不中止，dead blob + 旧 root 经 tombstone→sweep 被回收，live blob 可读、tree entries 原样、verify ok。
B) pack 链：不压缩 12 次 apply 深度 1→13；`CUI_TREE_PACK_MAX_CHAIN=3` 时深度循环 1,2,3（max 3，final 1）；显式 `compact_packs` 13→1，root_hash 不变、verify/get 通过、旧链被后续 GC 扫除。
C) fs 退役：`CUI_FS_RETIRED=1` 时 fs 可写 open / 写入 / fs runtime verify+rollback 全部 `CUI-E-506` + `FS_RETIRED`；关闭时原行为；sqlite 后端不受该标志影响。
旧 reader：v1/v2/v3/v4 四种持久化 root 形状在**只读重开 + 新 RootTree** 下真实读取（entries + verify + proof）全部成立。

## 1. 根因（A · GC `CUI-E-226`）

三条叠加缺陷（前两条必须一起修，端到端才成立）：

1. **blob 完整性判据与适配器 CAS 的 oid 语义不一致**（`tree.py` GC 主循环旧代码）
   - 适配器 CAS（sqlite/memory/fs）对象布局 = `8 字节 header || payload`；`object_oid = sha256(stored)`，而 `cas.get(oid)` 返回的是**解压后的 raw payload**。
   - leaf entry 的 refs 给 GC 的是 `object_oid`（kind=`blob`），旧判据 `sha256(raw) == oid` 对真实 blob **恒假** → GC 对任何 live blob 都 abort `CUI-E-226 hash_mismatch`。
   - pre-fix 复现（`GC_REPRO.py` / `GC_REPRO.json`）：`aborted=true, code=CUI-E-226, reason=hash_mismatch, abort_oid=87da65…`（该值正是 `blobs[*].object_oid` 之一）。
2. **sqlite 存储缺 GC 时相访问器**：`gc_mark_sweep` 依赖 `cas.tombstone_ts(oid)` / `cas.lease_until(oid)` 判定 grace 与租约；`SqliteStorage` 两者皆无 → `_tombstone_ts` 永远 `None`，即使已 tombstone 也**永不 sweep**（端到端表现为「能标 tombstone、不能删」；旧实现下表现为 nothing swept / 误判）。
3. **pack 存活性盲标历史节点**：旧 nodepack 分支 `marked.update(packed_oids)` 把 pack 内**全部**节点（含历史代际已不可达的 leaf）标活，并继续下推其 blob 引用 → 只要 `prev` 链还在，被删除 entry 的 blob 就永远「活着」，与「dead 正确 sweep」矛盾。

## 2. A/B/C 改动（file:line）

### A · GC 修复

| 文件 | 位置 | 改动 |
|---|---|---|
| `cui/root/tree.py` | `:2448 _cas_digest_ok` | 新增：`sha256(raw)==oid` 仍先判（兼容 content-addressed node / 极简 CAS）；否则用 CAS `stat(oid).content_oid` 对比 raw 摘要 → 真实适配器 blob 完整性判据正确，且损坏仍 abort（`cas.get` 的 `CUI-E-203`/`stat` 不一致不会被静默信任） |
| `cui/root/tree.py` | `:2523-2620` GC 主循环 | `kind=="blob"` 与 `kind in (None,"auto")` 解码失败分支改用 `_cas_digest_ok`；节点数据统一走 `_get_node_bytes`（可解析 pack 内节点）；nodepack 改为 `_mark_pack_chain`：整条 `prev` 链保持 live（`_load_pack` 重启必需），但**只把从当前 root 图可达的节点标活**；root 有 pack 时额外压入 `shard_vector_oid` |
| `cui/adapters/sqlite/storage.py` | `:1080 tombstone_ts` / `:1097 lease_until` | 新增只读 GC 访问器（epoch 秒；monotonic→wall 偏移换算）。未改 `iter_oids_interruptible` / 写路径 / WAL / 锁 |

保留语义：`sweep` 对真正 live（`tombstoned=0`）仍抛 `CUI-E-226`（storage.py:1043 原样）；missing object 仍 abort；损坏仍 abort。

### B · pack retention / compaction

| 文件 | 位置 | 改动 |
|---|---|---|
| `cui/root/tree.py` | `:130 _pack_compaction_enabled` / `:142 _pack_max_chain` | `CUI_TREE_PACK_COMPACT`（默认 on，`0/legacy/false/off/no` = 回退无界链）；`CUI_TREE_PACK_MAX_CHAIN`（默认 8，`<=0` 回退默认） |
| `cui/root/tree.py` | `:438 _encode_pack_bytes` | 从 `_write_pack` 抽出 pack 编码（字节不变；`prev` 键排序规则不变） |
| `cui/root/tree.py` | `:468/:492 _pack_chain_depth/pack_chain_depth` | 链深可观测（对不可读/空返回 0） |
| `cui/root/tree.py` | `:497 _collect_pack_nodes` / `:529 _rebuild_pack` | 从 shard vector 遍历**当前可达节点并集**（排除 blob/dir/pack），写一个无 `prev` 的新 pack；不变量：未变化 shard HAMT root 仍被包含 |
| `cui/root/tree.py` | `:544 compact_packs` | 显式入口：重打包 + 发布引用新 pack 的新 root（同 logical `root_hash`，`prev_root_hash`/generation 保持），返回 `{compacted, chain_before, chain_after, pack_oid, root_ref}` |
| `cui/root/tree.py` | `:1876-1887` apply 打包段 | 若 `old_head` 链深 +1 将超过上限，则改为 `_rebuild_pack(vector_key)`（不再写带 `prev` 的新链节） |
| `cui/root/tree.py` | `:104-123 _node_pack_enabled` docstring | 更新残留说明（链已由 max chain 约束，回退开关 = `CUI_TREE_PACK_COMPACT=0`） |

不变量：pack 格式（cbor map，`prev` 可选）与 pack oid 语义不变；root/verify/f38/tree 契约不改；`CUI_TREE_NODE_PACK=0` 的 v3 回退路径未动（`_materialize_packed_nodes` 原样）。

### C · fs 退役

| 文件 | 位置 | 改动 |
|---|---|---|
| `cui/adapters/fs/retirement.py` | 新文件 | `fs_retired()`（`CUI_FS_RETIRED`，默认 off）、`retired_error()`、`guard_open/guard_write`（写路径 fail-closed `CUI-E-506` + `FS_RETIRED`；read-only 仍以 `CUI-E-400` 表达原有只读语义） |
| `cui/adapters/fs/__init__.py` | `:3-16` | 导出 `fs_retired/guard_open/guard_write/retired_error`（其余导出不变） |
| `cui/adapters/fs/storage.py` | `:61-69 open`、`:98-103 _write_guard` | 退役时拒绝**可写 open**（read-only 打开允许用于检查/迁移）；已打开实例在标志翻转后写操作 fail-closed |
| `cui/adapters/fs/cas.py` | `:94-99 __init__`、`:111-116 _write_guard` | 同上（CAS 写路径 fail-closed） |
| `cui/core/runtime.py` | `:97 fs_backend_retired`（env 直读，core 不 import adapter）、`:903 _fs_branch_retired`（按端口模块/类名 duck-typing）、`:923 _require_fs_branch` | 仅 fs 后端生效：`verify`（`:1929`）/`rollback`（`:1904`）在退役态显式 `CUI-E-506` + `FS_RETIRED`；sqlite/memory 同标志下不受影响；未改 C-AD-14 / freshness / lock / status |

## 3. 红先证与绿证（数据）

### A

| 侧 | 结果 |
|---|---|
| RED（旧判据 monkeypatch 回 GC） | `aborted=true`、`code=CUI-E-226`、`reason=hash_mismatch`、`abort_oid` ∈ blob `object_oid`；gc1/gc2 均不 tombstone/sweep；dead blob、旧 root 仍在 |
| GREEN（现行实现） | gc1 `aborted=false`，tombstoned=2（dead blob + 旧 root）；gc2 swept=2；`dead_blob_present=false`、`live_blob_readable=true`、entries=`[b,c,d]`、`verify ok=true` |

复现证据：`GC_REPRO.json`（pre-fix 原始记录形态由 `LEAF2_SMOKE.py` 的 RED 分支可重复生成）；`LEAF2_SMOKE_RESULT.json` A 段。A fixture 以两次 root 代际（build → unlink apply）模拟 checkpoint 边界；产品 GC 入口即 `RootTree.gc_mark_sweep`（runtime 未暴露 GC 端口）。

### B（`applies=12`，`max_chain=3`）

| 侧 | 链深序列 | final |
|---|---|---|
| RED 不压缩（`CUI_TREE_PACK_COMPACT=0`） | 1,2,3,4,5,6,7,8,9,10,11,12,13 | 13 |
| GREEN 自动压缩 | 1,2,3,1,2,3,1,2,3,1,2,3,1 | 1（max 3） |
| 显式 `compact_packs`（对 13 链） | before=13 → after=1 | root_hash 不变；verify ok；get 全通过；之后 GC tombstone/sweep=38，旧 pack head 不存在 |

`root/verify`：所有代际 `tree.verify(final).ok=true`；entries 恒为 `a,b,c,d`。
f38 定向：`pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider` → **103 passed, 37 subtests passed in 13.06s**（F40 证据 `evidence_f40/f38/`）。

**1e4 规模（`PACK_GC_1E4.py`，默认 `MAX_CHAIN=8`）**：10,000 entries；build tree 0.443s、verify 0.527s；10 次 apply 链深 max 8 / final 3（第 9 次触发自动重打包）；显式 `compact_packs` 3→1（0.652s）、root_hash 不变、verify ok、entries 仍 10,000；随后 GC tombstone/sweep=32（旧 pack/root），无 abort；总 wall 7.02s（<30s，未用重活锁）。

### C

| 项 | 结果 |
|---|---|
| GREEN 关闭标志 | `FsStorage` 可写 open；`put_blob/get_blob` 往返、`write_root/read_root` 往返成立 |
| RED 退役：可写 open | `CUI-E-506` + `FS_RETIRED`（"fs storage writable open rejected; open read-only to inspect"） |
| RED 退役：已打开实例写 | `CUI-E-506` + `FS_RETIRED`（"fs storage write rejected"） |
| 只读检查通道 | `FsStorage(read_only=True)` 仍可 open/read_root（root 往返成立） |
| RED 退役：`create_runtime(backend="fs")` | `CUI-E-506` + `FS_RETIRED`（在 `FsStorage.open` 处 fail-closed；**无需改 api.py**） |
| RED 退役：fs runtime 分支 | `verify` / `rollback` 均 `CUI-E-506` + `FS_RETIRED`；关闭标志后 `verify` 正常返回 dict |
| sqlite 不受影响 | 标志=1 时 `create_runtime(backend="sqlite")` state=ready、`verify` 正常返回（无 FS_RETIRED） |

## 4. 旧 reader v1–v4 兼容登记（真实读取）

`OLD_READER_COMPAT.py`：每种形状**写入持久化 sqlite → 关闭 → 只读重开 → 新 `RootTree` 读取**。

| 形状 | root format | pack_oids | vector descriptors | entries | verify | proof |
|---|---|---|---|---|---|---|
| v1（shardnode merkle，无 vector；`COMPACT=0,SHARD_VECTOR=0`） | 1 | 0 | 0 | a,b,c,d | ok | 生成成功 |
| v2（ShardVector，leaves=ShardRoot oid，无 descriptors；由 v1 形状重构） | 2 | 0 | 0 | a,b,c,d | ok | 生成成功 |
| v3（ShardVector+descriptors，per-node CAS；`NODE_PACK=0`） | 3 | 0 | 4 | a,b,c,d | ok | 生成成功 |
| v4（ShardVector+descriptors+pack；默认） | 4 | 1（chain depth 1） | 4 | a,b,c,d | ok | 生成成功 |

字节不变佐证：v4 fixture 的 `root_oid = aae9c7b4d30a…` 与修复前 `GC_REPRO` 生成值一致（`_write_pack` 重构字节等价）。

## 5. 回归

| 命令（均经 F40 唯一入口适配器） | 结果 | 证据 |
|---|---|---|
| `tests/test_cui_storage_native.py` | `Ran 32 tests in 0.353s` / `OK` | `evidence_f40/storage_native/` |
| f38 定向 4 文件 | `103 passed, 37 subtests passed` | `evidence_f40/f38/` |
| `tests/test_cui_redteam.py`（含 GC 用例） | `14 passed, 45 subtests passed` | `evidence_f40/redteam/` |
| `LEAF2_SMOKE.py`（A+B+C） | 3/3 案 `all_true=true`，总 0.36s | `evidence_f40/leaf2/` |
| `OLD_READER_COMPAT.py` | v1–v4 8/8 断言 `true` | `evidence_f40/old_reader/` |
| `PACK_GC_1E4.py`（10k entries / 10 applies / compaction / GC） | `all_true=true`，wall 7.02s | `evidence_f40/pack_gc_1e4/` |

## 6. 实际写过路径

- `modules/模块14_崔判官系统/cui/root/tree.py`
- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`
- `modules/模块14_崔判官系统/cui/adapters/fs/retirement.py`（新）
- `modules/模块14_崔判官系统/cui/adapters/fs/__init__.py`
- `modules/模块14_崔判官系统/cui/adapters/fs/storage.py`
- `modules/模块14_崔判官系统/cui/adapters/fs/cas.py`
- `modules/模块14_崔判官系统/cui/core/runtime.py`（仅 fs 单分支）
- `test_reports/f37/drift/anchor-discovery/impl/wp08/pack_fs/`：`GC_REPRO.py`、`GC_REPRO.json`、`LEAF2_SMOKE.py`、`LEAF2_SMOKE_RESULT.json`、`OLD_READER_COMPAT.py`、`OLD_READER_COMPAT.json`、`PACK_GC_1E4.py`、`PACK_GC_1E4.json`、`LEAF2_REPORT.md`、`evidence_f40/**`

未写：`cui/cbor.py`、`cui/api.py`、`cui/compat.py`、`u0_anchor_index.py`(HTM1)、`public/**`、`tests/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`、C-AD-14 区段。

## 7. 是否需 api.py 令牌

**no**。fs 退役经 `FsStorage/FsCas` 自身 guard 与 runtime fs 分支完成；`create_runtime(backend="fs")` 在存储 open 处即 fail-closed，未改后端选择逻辑。

## 8. 残留 / 边界（不判 PASS/FAIL）

1. **keep-roots 语义收紧（行为变化）**：GC 现在只把当前 root 图可达的 blob 标活，不再因历史 pack 内不可达 leaf 而隐式保留。因此只要调用方**不**把旧 root 放进 `keep_roots`，其 blob 会被回收（回滚到未保留的旧 root 会缺 blob）——这是「dead 正确 sweep」的应有语义，但属于可观察行为变化。
2. **pack `prev` 链整体保持 live**：链完整性是 `_load_pack` 重启读取的前提；回收历史 pack 的唯一路径是 compaction（丢 `prev`）后再 GC。未做「中间链节按需剪枝」。
3. **`tombstone_ts` 时钟换算**：sqlite `tombstone_ns` 存 monotonic，GC `now` 用 wall；换算用进程内 `time.time()-time.monotonic()` 偏移，同一次开机稳定；跨重启的历史 `tombstone_ns` 不是 wall 稳定值（属既有存储语义，未改写入路径）。
4. **compaction 成本**：O(可达节点) 串行；上限由 `CUI_TREE_PACK_MAX_CHAIN` 间接控制，未加单次节点预算开关。
5. **fs 退役默认关闭**（env gated）；开启后 fs 后端只允许 read-only 检查，写入/verify/rollback 显式失败。
6. 未跑 1e6 / dev / live / 独立核验；A/B/C 判据的独立复算归 Leaf-4。
