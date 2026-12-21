# WP-09 · L4 独立核验（Batch node pack 轮）

> 角色：GL-A/WP-09 · L4 独立核验叶。**不采信 L1/L2/L3 自述**；只读代码 + 独立复跑；四值（PASS / FAIL / BLOCKED / UNDECIDABLE）。
> 日期：2026-11-15（本机；新证据 `verify/runs/20261115T185848Z_FINAL_PACK/**`）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）；重活经 `heavy_case_lock.py run`（owner `GL-A-WP09-L4`，锁已释放）。只跑 1e4，未跑 1e6；未重跑 vector contract。

## 0. 一句话结论

**WP-09 不可关闭（`can_close_wp09=false`）**。pack 轮达成「304 逻辑节点写 → 每 checkpoint 仅 2 个 CAS 节点（1 pack + 1 root）」的几何事实（独立 SQL 复算：node 行 2 → 14，+2/轮），但 **Δ100 端到端仍 56.1–71.1ms（5 次独立中位）> 50ms**——checkpoint 主导成本不在 CAS 写入，而在 305 节点的构造/cbor/hash 与 pack 编码本身。

另独立查出两条**非性能红线**：
1. **回退不自包含**：v4 基座 + `CUI_TREE_NODE_PACK=0` 产出的 v3 root 引用了只存在于旧 pack 内的节点 → 换 CAS 视图（≡ 重启）读回 `CUI-E-202`（55 个 missing）。
2. **GC 在真实 sqlite 树上 abort**：`CUI-E-226 hash_mismatch`，abort 对象是 2048B 的 **blob**（非 pack、非节点行），且 **v3（无 pack）同样复现** ⇒ 既有缺陷（非 pack 引入），但「GC 无损」判据在真实后端不成立。

## 1. 四值判定

| 判据 | 门槛 | 独立实测 | 四值 |
|---|---|---|---|
| Δ100 F（compact，1e4，6 轮中位） | ≤50ms | **71.0968ms**（最终轮；5 次独立中位 56.12–71.10） | **FAIL（产品红）** |
| Δ100 F 消融（`CUI_TREE_COMPACT=0`） | >50ms | **194.6043ms**（3 轮中位；首轮 2028.74 含一次性 v4→v3 全重建） | PASS（RED 成立） |
| Δ100 P（ingest+fsync） | ≤50ms | **25.0373ms** | PASS |
| 1e4 baseline | ≤30s | **4.5358s**（我的探针）/ 3.9156s（WP-02 probe 复跑） | PASS |
| 读回 N/N | 10000/10000/10000 | tree 10000 / reverse 10000 / journal 10000，reopen root+seq 一致 | PASS |
| 崩溃恢复（真 kill） | 0 丢失 / 非静默 / integrity ok | 1000/1000，seq=1，`integrity_check=ok`，`tree_entries=1000`，真实退出 rc=1 | PASS |
| tree 契约（pack v4） | 全绿 | 自写 **12/12**；L1 `tree_contract.py` 复跑 **10/10** | PASS |
| f38 回归 | 103 passed + 37 subtests | `103 passed, 37 subtests passed in 12.38s`（测试文件未改） | PASS |
| pack 篡改 / 缺 pack | 必红 | verify=False；resolve `CUI-E-230`（内存 CAS）/ `CUI-E-203`（sqlite 内容校验）；GC abort `CUI-E-226` | PASS（红成立） |
| restart（pack 链） | 10000 条 + verify + proof | entries=10000、verify ok（12583 checked）、proof ok、内容 content_oid 一致 | PASS |
| **GC 无损（真实 sqlite）** | 不 abort / 不误删 | **abort `CUI-E-226 hash_mismatch`**（blob 2048B；v3 同样） | **FAIL（产品红）** |
| **`NODE_PACK=0` 回退可重启** | v3 root 自包含 | **restart 读回 `CUI-E-202`（55 missing）** | **FAIL（产品红）** |
| `CUI_TREE_SHALLOW_BUCKET` 默认 | off | `_shallow_bucket_enabled()=False`；1e4 pack 内 bucket 节点 0 个 | PASS |

**综合：FAIL**（3 项产品红：Δ100 F、GC、回退自包含）。无 BLOCKED；无因器械不足而 UNDECIDABLE 的判据（器械自检全绿，见 §5）。

## 2. 独立 Δ100 复跑（1e4，6 轮，compact，pack 默认）

同一探针 `verify/probe_independent_pack.py`，5 次独立运行（含本机负载波动的完整留痕；加载越低越接近 L1 锁内 56.3ms）：

| 运行 | run_id / 目录 | 6 轮样本(ms) | 中位 |
|---|---|---|---|
| PILOT | `20261115T185848Z_FINAL_PACK/PILOT` | 59.38, 58.31, 59.07, 58.63, 59.36, 58.41 | **58.8529** |
| PILOT2 | `.../PILOT2` | 54.84, 57.40, 53.53, 58.23, 60.14, 50.84 | **56.1170** |
| PILOT3 | `.../PILOT3` | 59.87, 60.11, 67.40, 60.85, 66.03, 61.60 | **61.2211** |
| PILOT4 | `.../PILOT4` | 70.57, 68.60, 77.78, 69.12, 73.31, 69.75 | **70.1626** |
| **FINAL** | `.../B`（F40 最终证据） | 68.29, 63.35, 81.15, 73.90, 78.03, 48.22 | **71.0968** |

（PILOT/PILOT2–4 为探针开发迭代轮，非最终证据；最终证据 = `B`。）

**最终轮构成（逐轮独立取证）**：

| 轮 | ingest_ms | checkpoint_ms | total_ms | written_nodes | CAS 节点行增量 | tree_format | pack | pack 字节 |
|---|---|---|---|---|---|---|---|---|
| 0 | 27.58 | 40.71 | 68.29 | 305 | +2 | 4 | 1 | 137,243 |
| 1 | 27.03 | 36.33 | 63.35 | 305 | +2 | 4 | 1 | 137,243 |
| 2 | 33.64 | 47.51 | 81.15 | 305 | +2 | 4 | 1 | 137,243 |
| 3 | 31.52 | 42.38 | 73.90 | 305 | +2 | 4 | 1 | 137,243 |
| 4 | 33.62 | 44.41 | 78.03 | 305 | +2 | 4 | 1 | 137,243 |
| 5 | 21.68 | 26.54 | 48.22 | 305 | +2 | 4 | 1 | 137,243 |

- baseline：4.5358s（12585 逻辑节点写，实际 2 个 CAS 节点：1 pack + 1 root），entries 10000，verify ok。
- 每轮 sqlite `cas` 行 +102 = **100 个内容 blob + 2 个节点行**（pack + root）；节点行 `flags&1=1` 计数 2 → 4 → … → 14，**恰 = 2 + 2×6**（独立 SQL，不经产品自报）。
- 结论：**CAS 写次数已不是瓶颈**（304→2）。pack 编码（137KB）+ 305 节点构造约占 checkpoint 的 40ms 量级；ingest ~28ms。这与 L1 锁内 microbench（checkpoint 33.8 / ingest 22.3 / total 56.30）同向。

**消融（aux，`CUI_TREE_COMPACT=0`）**：3 轮 total = 2028.74（首轮：v4→v3 全量重建）/ 194.60 / 142.35，中位 **194.6043ms**，written 35877→1359/轮；tree_format=3（无 pack）。RED 成立（>50）。

## 3. 代码事实（只读核对；独立于任何叶自述）

产品根：`modules/模块14_崔判官系统/cui/`（`tree.py` 116,417B @11-15 18:47；`nodes.py` 40,842B @11-15 18:50）。

| 事实 | 核对点 |
|---|---|
| `CUI_TREE_NODE_PACK` 默认 **1** | `_node_pack_enabled()`（tree.py:104-115）；env 未设时实测返回 True |
| pack 缓冲 / flush = 1 pack + 1 root | `_put_node_bytes(pack=True)` → `_pack_nodes`（:335-340）；`_write_pack` 手工编码 cbor map（`prev` + 排序 oid→raw）、`pack_oid=sha256(payload)`、`pack=False` 落 CAS（:397-420）；`_write_root(..., pack=False)`（:586-590） |
| 条件启用 | `pack_enabled = compact and vector and node_pack`，且 **total≥3**（build :1313/1357、apply :1474/1634） |
| `RootNode` v4 | `node_pack_oids: tuple[bytes,...]`；v4 必须携带、非 v4 禁止携带；去重校验（nodes.py:829/888-900）；`tree_format=4`（`SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED`） |
| `prev` 链（**与契约文字有偏差**） | 实现为「单 head pack + pack 内 `prev` 引用」，而非契约 §3.8 的「`node_pack_oids` = 旧列表 + 新 pack」；实测 `packs` 恒为 1、`prev` 指向上一轮 pack（注释：保持 root 节点大小恒定，f38 RD fit） |
| `_load_pack` | pack sha256 必须等于 oid（`CUI-E-230`）；必须解码为 map；key 必须 64 hex（`CUI-E-220`）；`prev` 递归加载（:430-453） |
| `_load_node` 节点哈希 | root/shardvector 用 `sha256(bytes)`；其他用 `node.node_hash()`；不匹配 `CUI-E-230`（:463-495） |
| packed 读取 | `_get_node_bytes`：`_pack_nodes`（本轮未落盘）→ `_packed_nodes`（已加载 pack）→ CAS（:376-392）；`_cas_has` 同样先查两缓冲（:272-289） |
| restart 加载 packs | `_resolve_root` 后遍历 `node_pack_oids` → `_load_pack`（:639-641）；`verify`/`entries`/`proof` 均经 `_load_node` ⇒ 自动覆盖 packed |
| GC nodepack | 子边 kind=`nodepack`（:2010-2012）；标记：pack sha 校验 + map 解码 + **每个 packed 节点 `decode_node` + 哈希校验** → 全量 marked → 递归非 packed 子节点 → `prev` 入栈（:2256-2297）；`_cas_has` 失败 ⇒ `CUI-E-226 missing_object`（:2249-2254） |
| `CUI_TREE_SHALLOW_BUCKET` 默认 off | `_shallow_bucket_enabled()` 默认 False（:88-101）；bucket 任意 depth 仍可读/验（:1973-1975） |
| 其他默认 | `CUI_TREE_NODE_CACHE=16384`（:118-128）、`MAX_DEPTH=13`、`BUCKET_MAX=64` |
| 公共契约 | `public/schema/anchor/shard_manifest.schema.json` 中 `shard_tree_format` / `node_pack` / `shard_vector` 命中 **0** ⇒ pack 未渗入公共 schema；`root_hash` 仍为全局 root hash（`h_root` 含 format version，值随格式推进变化——旧 reader 兼容性归 WP-08） |

### 3.1 未写面核验（mtime + 内容）

| 对象 | 事实 | 结论 |
|---|---|---|
| `tests/test_cui_{core,root,adapters,anti_disaster}.py` | mtime **2026-11-04**；sha256 前缀 `e2b8a397…/8c24fd15…/2277a6d8…/6d0b64e8…` | 未改 |
| `cui/api.py` | mtime **2026-11-13 13:18:56**（早于 pack 轮） | 未改 |
| `public/**` | 最新 mtime = `schema/anchor/*` **2026-11-14 00:06–00:12**，属 f37 WP-01（Geass 写入，`CHANGELOG.md` 明载）；此后无写入；本轮 pack 相关文件 0 命中 | 未写 |
| HTM1（`exp3/adapters/htm1.py`、`exp3/e5_verify/rerun_htm1.py`） | mtime **2026-11-13 01:53 / 02:22** | 未写 |
| 变更档 | `.trae/documents/20261113_模块14_WP09_Delta100优化.md`（18:33，§2.9 已写 pack；早于代码 18:47/18:50） | rules-6 先写后改成立 |

## 4. pack / restart / GC / 对抗（独立用例，12/12）

证据：`verify/runs/20261115T185848Z_FINAL_PACK/A/independent_tree_pack`（自写）+ `.../A/l1_tree_contract`（L1 复跑）。

| 用例 | 事实 |
|---|---|
| build v4 | 60 条 → pack 内 **791** 节点（internal 730 / leaf 60 / vector 1）；CAS **仅 2 个节点对象**（pack + root）；root format=4 |
| packed 不落 CAS | packed 节点在 CAS 中出现次数 **0**（内存 CAS 与 sqlite 双证） |
| apply / prev 链 | 新 root format=4、pack 含 `prev` = 旧 pack oid；entries/verify 正确；未改动 path 经旧 pack 可达 |
| restart | 全新 RootTree（内存 CAS）与全新 `SqliteStorage`+RootTree（1e4）均：entries=10000、verify ok、proof ok、内容 content_oid 一致 |
| GC（内存 CAS） | marked 855 ⊇ pack 及各 packed oid；`swept=0`、`tombstoned=0`；GC 后 verify 仍 ok |
| 篡改 pack 字节 | 内存 CAS：verify=False、resolve `CUI-E-230`、GC abort `CUI-E-226 keep_set_unresolved`；**sqlite**：verify=False、resolve `CUI-E-203`（storage 内容校验先命中）、GC abort `CUI-E-226 keep_set_unresolved` |
| 删 pack | verify=False；GC abort `CUI-E-226`；`_resolve_root` 抛显式缺对象 |
| pack 内节点篡改（pack sha 自洽） | verify=False（decode_error / hash_mismatch），非静默 |
| pack 内节点被删（pack sha 自洽） | verify=False（missing=1）、GC abort `CUI-E-226` |
| shallow 默认 off | 300 条树内 bucket 节点 **0**；`_shallow_bucket_enabled()`=False |
| 升级 v3→v4 | v3 基座开 pack apply → v4 可重启（entries=60、verify ok） |
| **回退 v4→v3（红）** | `NODE_PACK=0` apply 出的 v3 root：同进程可读（packed 视图在内存），**fresh CAS 视图 restarts 失败 `CUI-E-202`，missing=55**；`verify` 也 False |

## 5. 红先证与器械自检

- **红先证（两跑制，探针内置）**：`plain_false`（反事实必 AssertionError）/ `tamper_verify_true_is_false`（篡改后断言 True → 必炸）/ `gc_swept_empty`（断言 swept 非空 → 必炸）/ `no_packed_leak`（断言 packed 泄漏 → 必炸）；四项全 True。L1 复跑自带 `red_first={roots, proof, gc}` 全 True。
- **器械自检（观测动作确已发生）**：`M1 rounds==6`、`M2 processed==100×6`、`M3 written>0`、`M4 entries==10000 且 verify ok ×6`、`M5 pack≥1 且 format==4 ×6`、`M6 `node_rows_total==2+2×6`（独立 SQL）。全 True。
- **归因锚**：`tree.py:apply → _update_hamt/_write_leaf/_write_internal → _write_pack`；305 逻辑写 = 202 internal + 100 leaf + 1 vector + 1 pack + 1 root（节点计数取自 pack 解码与 `_written_nodes` 双源）。
- **D-T2 陷阱留痕（测试缺陷，非产品）**：sqlite 读连接会持旧快照 → 「先删 pack 再开 storage」才判得出缺 pack（首版 PILOT 曾因顺序错得假绿，已修正并重跑；不写成产品绿/红）。

## 6. 与 L3 / L1 对照

| 项 | L3（`20261115_wp09_pack_final`） | L1（锁内 microbench / tree 契约） | 本 L4（独立） | 一致性 |
|---|---|---|---|---|
| Δ100 F 中位 | 75.9501ms | 56.3006ms（in-process） | 71.0968ms（最终；5 次 56.12–71.10） | 同向（均 >50） |
| 构成 | ckpt 35.78–48.25 / ingest 28.11–37.24 / written 305 | ckpt 33.8 / ingest 22.3 / written 307 / pack_writes 1 | ckpt 26.54–47.51 / ingest 21.68–33.64 / written 305 / **CAS node +2/轮** | 一致 |
| tree 契约 | 1 case PASS（含 pack_v4） | 10/10 PASS | 12/12 PASS（+ 回退缺陷复现） | 一致（覆盖面更宽） |
| f38 | PASS | — | 103+37 PASS | 一致 |
| 结论 | `can_close_wp09=false` | 未判闭合 | **不可关闭** | 一致 |

差异：L4 发现的 **GC sqlite abort** 与 **v4→v3 回退不自包含**，在 L1/L3 证据中未被覆盖（L1 GC 用内存 CAS，object_oid==content_oid，掩盖了 sqlite 的 `sha256(stored)` 语义；L1 的 pack↔v3 迁移用例未做 fresh-view 重启）。属**证据缺口**，不是 L1/L3 结论被推翻。

## 7. 归因与差距

1. **Δ100 未达（主判据）**：pack 把 CAS 节点写从 304 降到 2，但 checkpoint 只从 v3 的 ~41–59ms 变为 ~27–48ms，端到端仍 56–71ms。⇒ 剩余成本 = 305 节点构造（cbor 编码、`h_*` 哈希、HAMT 递归）+ 137KB pack 组装 + 3 次 commit + 100 次 ingest 的 journal/blob 写。**继续压 CAS 写次数已无收益**。
2. **回退缺陷**：`NODE_PACK=0` 只改「新写入方式」，未把旧 pack 内节点物化/迁移，产出 root 失去 pack 引用 ⇒ 重启后 dangling。触发条件明确（v4 基座 + 关 pack + 有未改 shard），可机判。
3. **GC 缺陷（既有）**：leaf 的 `object_oid` = `sha256(stored=header+payload)`，而 GC blob 分支用 `sha256(_cas_get(oid)=raw)` 比对 ⇒ 在 sqlite durable 上恒 mismatch。内存 CAS（raw==stored）不暴露。v3/v4 同样 abort ⇒ 非 pack 引入；影响 `retention` 路径的「GC 无损」承诺。
4. **契约文字偏差（低危）**：`node_pack_oids` 实现为单 head + `prev` 链，与 `GROUP_CONTRACT §3.8`「旧列表 + 新 pack（去重）」文字不符；功能等价、root 尺寸恒定，但需回写契约或改实现以消歧。

## 8. 是否可关闭 · 选项（未自行选择，未放宽）

**不可关闭**。可选路径（按影响排序）：

1. **契约口径**：接受 checkpoint-only / P 口径（P=25.04ms、checkpoint≈27–48ms）或重基线（如 ≤80ms）；须人类 + GN-004 授权并回写变更档与 GROUP_CONTRACT。**不得**把未达的 F 写成绿。
2. **继续格式/几何**（不放宽判据）：pack 已证「减 CAS 写 ≠ 减时延」；下一步只能减**节点数**或**移出临界路径**（如 shard 级 entry-vector 单节点、异步 publish）——后者改变 F 的字面语义，需先裁决口径。
3. **维持红**：WP-02 持久化闭合不受影响；WP-09 记红并留三条缺陷。
4. **无论选哪条，建议先修两条正确性缺陷**（GC blob 哈希口径、`NODE_PACK=0` 回退自包含）——它们与性能取舍无关。

## 9. 写路径自证

- 本叶**只写** `verify/**`：
  - `verify/probe_independent_pack.py`、`verify/probe_independent_tree_pack.py`
  - `verify/runs/20261115T185848Z_FINAL_PACK/{A,A2,B,PILOT,PILOT2,PILOT3,PILOT4}/**`（每个 case 九件套：`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）
  - 本文件 `verify/VERIFY_REPORT_PACK.md`
- **未写**：产品代码（`cui/**`）、`cui/api.py`、`tests/**`、`public/**`、`.trae/**`、HTM1、`current-note.md`、`.anchors/**`、`.eureka/**`、cherry；未启动/重启核或桥、未 pip、无弹窗、未跑 1e6/dev/live。
- **非本叶写入（如实披露，均非我改动）**：
  - `modules/模块14_崔判官系统/evidence/cui_anti_disaster/*`（19:05:42–45）= f38 pytest 运行时的**测试副产物**；
  - `modules/模块0_核适配层/data/logs/*`、`data/b7/status.json` = 后台运行实例日志；
  - `modules/模块12_集群树可视化/src/__tests__/isNodeEdgeIncremental.test.tsx`（19:04:20）= 他工作线并发写入，与本叶无关。
- **嵌套**：未嵌套（本叶未拉起任何 subagent）。
