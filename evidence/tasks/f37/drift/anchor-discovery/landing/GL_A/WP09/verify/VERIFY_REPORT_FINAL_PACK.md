# WP-09 · L4 FINAL 独立核验（Pack 默认 on 轮）

> 角色：GL-A / WP-09 · 最终独立核验叶（Pack 默认 on 轮）。
> **不采信 L1/L2/L3 自述**；只读产品代码 + 独立复跑；只跑 1e4（1e5 仅轻量），未跑 1e6。
> 日期：2026-11-15（本机安静窗口，avail ≈ 10.3–11.0GB）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）；重活经 `heavy_case_lock.py run`（owner `GL-A-WP09-L4`，锁已释放）。
> 新证据根：`verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`（每 case 九件套齐全）。
> **不宣称闭合**；闭合仍按 GN-004 + 人类。

## 0. 一句话结论

**本轮代码事实成立：`CUI_TREE_NODE_PACK` 默认 on**（`tree.py:104-122`，env 未设 → True）。独立复跑（3 次）1e4 Δ100 compact 默认 **中位 45.22 / 34.45 / 39.77ms，均 ≤50ms → 本轮字面判据 GREEN（PASS）**；v3 回退（`NODE_PACK=0`）功能/读回正常（fmt3、packs0、10000/verify）；`COMPACT=0` 消融 **112.40ms >50（RED 成立）**。pack 结构（1 CAS pack + 1 root、v4 `node_pack_oids`+`shard_vector_oid`、restart/prev 链/GC nodepack、篡改/删 pack/删 packed node 必红、v4→v3 回退自包含）独立全绿。f38 `103+37`、redteam `14+45`（A-OSS-05 已转绿）、crash 真 kill、baseline/读回、P 全绿。
**但**：中位判据为**临界/负载敏感**（首轮 6 样本中 2 个 >50ms，中位才压线过）；本叶只给机判结论与证据，**不宣称 WP-09 闭合**。残差见 §8（pack prev 链历史增长/retention、sqlite GC blob hash pre-existing、v1–v4 旧 reader）。

## 1. 四值判定（PASS / FAIL / BLOCKED / UNDECIDABLE）

| # | 判据 | 门槛 | 独立实测（本叶） | 四值 |
|---|---|---|---|---|
| 1 | Δ100 compact **默认（pack on）** 1e4，6 轮中位 | ≤50ms | **45.2163**（run A）/ **34.4528**（r2）/ **39.7699**（r3） | **PASS**（临界，见 §2.2） |
| 2 | Δ100 构成 | checkpoint/ingest/written | ckpt 21.2–37.4 / ingest 15.3–25.5 / written **305** / fmt4 / packs 1 | — |
| 3 | `CUI_TREE_NODE_PACK=0`（v3）回退 | 功能/读取正常（或 Δ>50） | fmt **3**、packs **0**、written **304**、entries 10000 / verify；中位 46.59ms | **PASS**（功能） |
| 4 | `CUI_TREE_COMPACT=0` 消融 | >50ms（RED） | **112.4036ms**（171.85/112.40/112.06），written 1359，verify ok | **PASS**（RED 成立） |
| 5 | Δ100 P（ingest+fsync） | ≤50ms | **18.3252ms**（p_fsync 0.7172） | **PASS** |
| 6 | 1e4 baseline | ≤30s | 3.0106s（probe）/ 3.8301s（pack_default 内） | **PASS** |
| 7 | 读回 N/N | 10000/10000/10000 | journal 10000 / tree 10000 / reverse 10000；reopen seq/root 一致 | **PASS** |
| 8 | 崩溃恢复（真 kill） | 0 丢失/非静默/integrity ok | 1000/1000，seq=1，`integrity=ok`，真进程 `alive_after=false rc=1` | **PASS** |
| 9 | pack 结构 / restart / proof / 内容 | 全绿 | entries 10000、verify 12583 checked、proof ok、content_oid 命中 | **PASS** |
| 10 | packed 不落 CAS | =0 | packed_nodes 303（leaf100/internal202/shardvector1），in CAS **0** | **PASS** |
| 11 | pack 篡改 | 必红 | verify False；`_resolve_root` `CUI-E-203`（sqlite 内容校验先命中） | **PASS**（红成立） |
| 12 | 删 pack | 必红 | verify False；GC abort `CUI-E-226` | **PASS**（红成立） |
| 13 | 删 packed node（pack sha 自洽 + 重写 root） | 必红 | verify False（missing=1）；GC abort `CUI-E-226` | **PASS**（红成立） |
| 14 | pack prev 链多 checkpoint | 旧 root 可读 | 5 个旧 root 全 entries 10000 + verify；head pack `prev` 存在 | **PASS** |
| 15 | v4→v3 回退自包含 | 重启可读 | v3 root restart entries 10000 / verify ok / fmt3 / packs0 | **PASS** |
| 16 | tree 契约（build/apply/proof/GC/legacy/pack_v4） | 全绿 | `tree_contract` **PASS**；red_first roots/proof/gc 全 true；machinery 全 true | **PASS** |
| 17 | vector 契约（v3/pack_v4/pack_missing） | 全绿 | `vector_contract` **PASS**；formats 3；pack_missing_abort true；red_first true | **PASS** |
| 18 | canonical parity（字节/哈希等价） | 0 mismatch | **2025 cases / 0 failures** | **PASS** |
| 19 | pack rollback 契约 | 重启可读 | v4→v3：reload_entries 60、fmt3、verify ok | **PASS** |
| 20 | f38 四文件 | 103 passed + 37 subtests | **`103 passed, 37 subtests passed in 11.38s`** | **PASS** |
| 21 | `test_cui_redteam.py`（A-OSS-05） | 无红色 | **`14 passed, 45 subtests passed`**；A-OSS-05 由红转绿 | **PASS** |
| 22 | GC（真实 sqlite） | 不误删/显式失败 | abort `CUI-E-226 hash_mismatch`；abort_oid = **blob**（非 packed、非 node row）；marked 14409→swept/tombstoned 0，verify_after ok | **残差（pre-existing，非 pack 红）** |
| 23 | 1e5 轻量（不跑 1e6） | 轻量可跑 | baseline 38.30s、entries 100000、fmt4/1 pack；Δ100 61.28ms（1e5 非目标） | **PASS**（轻量） |

**综合四值**：Δ100 字面（pack 默认 on）= **PASS（临界）**；其余判据 **PASS**；GC sqlite = **残差**（pre-existing，不写成 pack 红）。无 BLOCKED；无器械不足导致的 UNDECIDABLE。

## 2. 独立 Δ100 复跑（1e4，6 轮，F40 新证据）

### 2.1 证据 run（原文，`cmd.json` 可复算）

| batch | run_id | 目录 | counts |
|---|---|---|---|
| A（preflight 拦截，零 spawn，**非证据**） | `20261115T144544Z_28900` | `A_pack_delta/` | BLOCKED 3 |
| **A（最终）** | **`20261115T144557Z_8704`** | `A_pack_delta_v2/` | **PASS 3 / FAIL 0**（58.912s） |
| B（1e5） | `20261115T144709Z_7304` | `B_n1e5/` | PASS 1（87.926s） |
| C（契约） | `20261115T144840Z_26616` | `C_contracts/` | PASS 4（3.72s） |
| D（回归） | `20261115T144848Z_8756` | `D_regression/` | PASS 5（40.944s） |
| E（pack 重复） | `20261115T145016Z_22220` | `E_pack_repeat/` | PASS 2（51.832s） |

> A 的第一次 `20261115T144544Z_28900`：适配器审批门拒（whole=300s>120s 缺 `--approved-overrun`）→ **BLOCKED 3，零 spawn、零产品红绿**；补审批后重跑 → `A_pack_delta_v2`（追加式，不覆盖）。

### 2.2 Δ100 样本（逐轮，独立探针 `verify/probe_independent_pack_default.py`）

| 运行 | 6 轮 total(ms) | 中位 | checkpoint(ms) | ingest(ms) | written |
|---|---|---|---|---|---|
| **A / pack_default** | 59.91, 52.81, 39.18, 40.07, 39.75, 50.37 | **45.2163** | 37.39, 27.31, 23.84, 22.62, 21.15, 27.91 | 22.51, 25.49, 15.35, 17.45, 18.59, 22.46 | 305×6 |
| **E / r2** | 34.80, 34.02, 34.10, 31.87, 35.55, 36.41 | **34.4528** | — | — | 305×6 |
| **E / r3** | 37.51, 39.92, 41.05, 34.04, 55.57, 39.62 | **39.7699** | — | — | 305×6 |
| v3（A） | 60.52, 42.46, 42.37, 48.06, 45.12, 50.77 | 46.5932 | 44.07, 26.43, 26.59, 30.36, 27.88, 35.18 | 16.45, 16.03, 15.78, 17.71, 17.25, 15.59 | 304×6 |
| legacy（A） | 171.85, 112.40, 112.06 | **112.4036** | 155.47, 97.20, 96.38 | 16.38, 15.21, 15.68 | 1359×3 |

**临界声明（不得读成"宽裕达标"）**：A 轮 6 样本中 **2 个 >50ms**（59.91/52.81），中位 45.22 压线过；E 两轮更稳（34.45/39.77）。判据是 6 轮中位，故本轮 **PASS**；但余量薄、对机器负载敏感（见 §6 与 L4 PACK 轮高负载 56–71ms 的对照）。本叶**未放宽任何阈值**。

### 2.3 pack 结构事实（独立 SQL + 产品解析）

- baseline：10000 entries、fmt **4**、packs **1**、node 行 **2**（1 pack + 1 root）、cas 行 10002（10000 blob + 2 node）。
- 每轮 Δ：cas 行 **+102 = 100 content blob + 2 node（1 pack + 1 root）**；node 行累计 `4,6,8,10,12,14`（= 2 + 2×6）。**CAS 树节点 304 逻辑写 → 2/轮**（1 pack≈137KB + root）。
- pack 内节点 **303**（leaf 100 / internal 202 / shardvector 1）；`packed_also_in_cas = 0`（packed 节点不落 CAS）。

## 3. 代码事实（只读核对；独立于任何叶自述）

产品根：`modules/模块14_崔判官系统/cui/`。本轮关键文件 mtime：`tree.py` 2026-11-15 22:30:31（默认翻转落在此）、`nodes.py` 22:11:50、`cbor.py` 2026-11-14 05:17:16（未改）、`api.py` 11-13 13:18:56。

| 事实 | 核对点（file:line） |
|---|---|
| **`CUI_TREE_NODE_PACK` 默认 on** | `_node_pack_enabled()`：`raw = os.environ.get(...)`；`if raw is None: return True`（tree.py **116-118**）；docstring 明写 "default on"（**104-113**） |
| pack 仅 compact+vector+pack 且 total≥3 | build `pack_enabled=...`（**1375**）、`if pack_enabled and total_count>=3`（**1419**）；apply（**1536/1696**） |
| **1 CAS pack + 1 root** | `_write_pack` 单遍直编 cbor map（`prev` + 排序 oid→raw），`pack_oid=sha256(payload)`，`_put_node_bytes(pack_oid, payload, pack=False)`（**404-427**）；root 另行 `_write_root`→`pack=False`（**617-620**） |
| v4 `node_pack_oids` + `shard_vector_oid` | `RootNode` 字段（nodes.py **1076-1077**）；v4 必须带 pack、非 v4 禁带、去重校验（**1136-1148**）；写 root `node_pack_oids=(pack_oid,)` + `shard_vector_oid=vector_key` + fmt `VECTOR_PACKED`（tree.py **1424-1433 / 1706-1715**） |
| `prev` 链（单 head） | apply `old_head=old_node.node_pack_oids[-1]` → `_write_pack(old_head)`（**1697-1702**）；pack 内 `prev` 递归加载（**464-477**） |
| `_load_pack` | sha256(pack)==pack_oid 否则 `CUI-E-230`；必须解码为 map（**454-477**） |
| `_load_node`/`_get_node_bytes`/`_cas_has` 先查 packed | `_get_node_bytes` 查 `_pack_nodes`→`_packed_nodes`→CAS（**383-399**）；`_load_node` 哈希校验（**487-519**）；`_resolve_root` 载入 `node_pack_oids`（**672-674**） |
| GC `nodepack` | root 子边 kind `nodepack`（**2080-2082**）；标记 pack sha + 每个 packed 节点哈希 → 递归 prev（**2326-2367**） |
| **v4→v3 回退自包含** | apply 末尾：新 root 无 pack 且旧 root 有 pack ⇒ `_materialize_packed_nodes()`（**1762-1769**）；实现把 `_packed_nodes` 全量物化回 CAS（**437-452**） |
| `CUI_TREE_SHALLOW_BUCKET` 默认 off | `_shallow_bucket_enabled()` `if raw is None: return False`（**88-101**） |
| 其他默认 | `CUI_TREE_COMPACT` 默认 1（**55-69**）；`CUI_TREE_SHARD_VECTOR` 默认 1（**72-85**）；`NODE_CACHE` 16384（**125-135**） |
| 公共契约 | pack 未渗入 `public/schema/**`（内部 root/vector 格式 v1–v4；`root_hash` 仍全局 root hash，值随格式推进变化 → 旧 reader 归 WP-08） |

### 3.1 未写面核验

| 对象 | 事实 | 结论 |
|---|---|---|
| `tests/test_cui_{core,root,adapters,anti_disaster}.py` | mtime **2026-11-04**；sha256 前缀 `E2B8A397…/8C24FD15…/2277A6D8…/6D0B64E8…`（与 L4 PACK 轮一致） | **未改** |
| `tests/test_cui_redteam.py` | mtime **2026-11-04**；前缀 `BE8BDB53…` | **未改** |
| `cui/api.py` | mtime **2026-11-13 13:18:56** | 未改 |
| `cui/cbor.py` | mtime **2026-11-14 05:17:16** | 未改 |
| `cui/core/runtime.py` / `cui/adapters/sqlite/storage.py` | mtime **22:08:21 / 22:04:19**（早于 tree.py 默认翻转 22:30:31，属实现轮） | **本核验粒零写入（只读）**；模块 `cui/` 在 git 中为未跟踪（`??`），无基线 diff 可做，如实登记 |

> `runtime.py`/`storage.py` 的 22:04/22:08 改动**不是本核验叶所为**（本叶全程只读产品代码）；本报告不对其内容做背书，只报告当前行为经 f38/契约/崩溃/baseline 独立复跑全绿。

## 4. pack / restart / GC / 对抗（独立用例）

证据：`A_pack_delta_v2/delta_f_pack_default`（自写探针，非 L1/L2/L3 结果文件）。

| 用例 | 独立事实 |
|---|---|
| restart（新 `SqliteStorage`+新 `RootTree`） | entries **10000**、verify **ok（12583 checked）**、proof **ok**、content_oid 与 `sha256(data)` 一致；fmt4、packs1 |
| pack 内容读取 | packed_nodes 303，类型 leaf100/internal202/shardvector1；`packed_also_in_cas=0` |
| prev 链 | 前 5 个 checkpoint root 全 **entries 10000 + verify ok**；head pack 含 `prev` |
| GC（sqlite） | abort `CUI-E-226 hash_mismatch`；abort_oid = **blob**（`abort_oid_is_packed=false`、`abort_oid_is_node_row=false`）；packs/root/packed 全 marked；`swept=0/tombstoned=0`；GC 后 verify ok → **pre-existing blob-hash，非 pack 引入** |
| 对抗控制臂 | 篡改前 `verify ok`（保真对照），其后注入才判红 → 判据有区分力 |
| 篡改 pack 字节 | verify **False**；`_resolve_root` **`CUI-E-203`**（sqlite 内容校验先命中） |
| 删 pack | verify **False**；GC abort **`CUI-E-226`** |
| 删 packed node（pack sha 自洽 + 重写 root 引用） | verify **False / missing=1**；GC abort **`CUI-E-226`** |
| v4→v3 回退（`NODE_PACK=0` apply 后 fresh-view restart） | v3 root：restart entries **10000**、verify **ok**、fmt **3**、packs **0** ⇒ **自包含成立** |

### 4.1 契约 / 回归（独立复跑，非采信叶自述）

| case | 独立输出 |
|---|---|
| `leaves/L1/tree_contract.py` | `status=PASS`；red_first {roots, proof, gc}=true；machinery {nodes_present, apply_changed_root, proof_depth_matches, proof_shallow, cache_hits, **pack_v4**}=true；8+ 子用例 ok（含 compact_vs_legacy、gc_no_false_delete 578=578、tamper_and_missing_red） |
| `leaves/L1/vector_contract.py` | `status=PASS`；red_first {tampered_vector, tampered_proof}=true；machinery {vector_present, shardnode_zero, shard_root_zero, proof_format_v3, merkle_recomputed, proof_shallow, shallow_bucket_ablation, **pack_v4**, **pack_missing_abort**}=true；sizes 2/64/500 formats=[3] |
| `leaves/L1/canonical_parity.py` | `2025 cases / failure_count 0 / PASS`（字节等价 + 哈希等价） |
| `leaves/L1/pack_rollback.py` | v4_seq1 → v3_seq2，`reload_entries=60 / reload_format=3 / verify_ok=true`，PASS |
| `probes/wp09_f38_regression.py` | `103 passed, 37 subtests passed in 11.38s`，exit 0 |
| `verify/probe_redteam.py` | `14 passed, 45 subtests passed in 1.04s`；**A-OSS-05 不再出现失败**（`freshness.py` 现无 eureka/cherry/opencode/崔判官 命中，非本叶所改；test 文件未改） |
| `WP02/probe_crash_recovery.py`（green） | confirmed 1000 / journal 1000 / seq=1 / integrity ok / tree_entries 1000；真 kill（writer pid 12244、alive_after=false、rc=1）；machinery 全 true |
| `WP02/probe_baseline_readback.py` | elapsed 3.0106s（≤30s）；journal/tree/reverse **10000×3**；reopen seq/root 一致；无 204；checks 全 true |
| `WP02/probe_delta_persistence.py` | **P 中位 18.3252ms**（p_fsync 0.7172）；F 中位 37.7673ms（事实记录） |

## 5. 与 L2 / L3 / 前 L4 的对照

| 项 | L3（`wp09_followup_pack_delta` 等） | 前 L4（`VERIFY_REPORT_PACK.md`，高负载） | **本 L4 FINAL（安静窗口）** | 一致性 |
|---|---|---|---|---|
| `NODE_PACK` 默认 | 文档记 **off**（followup 时） | off（pack 实验） | 代码 **on**（22:30 翻转） | 本轮行为变化已由代码事实确认 |
| Δ100 默认包 | 47.3566ms（followup；当时默认口/环境） | 56.12–71.10（pack on，高负载） | **45.22 / 34.45 / 39.77 中位（pack on，默认）** | 同向：pack on 比 v3 ckpt 低；均对本轮中位判据 |
| v3 Δ | 66–81ms（负载） | — | 46.59ms（功能 PASS） | 负载差异 |
| legacy 消融 | 190–225ms | 194.60 / 112.40 | 112.40ms（RED） | 一致（>50） |
| 回退自包含 | followup 已修（60/60） | 前 L4 曾红（CUI-E-202）→ followup 修复 | **10000/verify ok（本叶独立）** | 与修复一致 |
| f38 | 103+37 | 103+37 | **103+37** | 一致 |
| redteam | 44 subtests + 1 红（A-OSS-05） | — | **45 subtests 全过**（A-OSS-05 转绿） | 缺陷已由 owner 修复 |

> 差异说明：本叶 Δ100 数值明显低于前 L4 PACK 轮，**主因是本机负载**（本轮回 baseline 3.0–3.8s、P 18ms；前 L4 高负载 baseline 4.5s、P 25–32ms）。判据是 6 轮中位，故本叶按当轮运行给 PASS，并保留全部样本与临界声明，**不以低载单轮掩盖负载敏感性**。

## 6. 红先证 / 器械自检 / 归因锚

- **红先证（本叶独立探针内置）**：控制臂先 green（篡改前 verify ok），注入后必红（篡改/删 pack/删 packed node）；legacy 消融 112.40>50（同判据可红）；v4→v3 回退以 fresh-view restart 验证（失败即 CUI-E-202）。
- **器械自检（观测动作确已发生）**：`M1 rounds==6/3`、`M2 processed==100×n`、`M3 written>0`、`M4 entries==10000 且 verify ok`（或 legacy final verify / 1e5 baseline entries）；packed_nodes=303>0、proof checked=12583、GC marked 14409。f38/redteam/crash 皆记录原始 pytest/kill 输出（见各 case `stdout.log`）。
- **归因锚**：`tree.py:apply → _update_hamt/_write_leaf/_write_internal/_write_shard_vector → _write_pack`（1 pack + 1 root）；`_materialize_packed_nodes`（回退）；`Gc: nodepack`（tree.py:2080/2326-2367）；`sqlite storage.get` 内容校验（`CUI-E-203`）与 `object_oid=sha256(stored)`（GC blob `CUI-E-226`，pre-existing）。
- **D-T2 陷阱留痕（测试自身，非产品）**：
  1. 适配器审批门：`whole>120s` 必须 `--approved-overrun --approval-ref`；否则 BLOCKED（首跑 `20261115T144544Z_28900` 即此，非产品红）。
  2. sqlite 读连接持旧快照：删/改 pack 前须先关 runtime/先删再开，否则假绿（本叶对抗已按「删→重开」顺序执行）。
  3. 初版探针把测量 `TempCase` 在 restart 前清理 → 假 `cas miss`；已改用独立持久临时库（本报告数据均来自修复后的探针）。

## 7. 是否可交主线程 / 是否可关闭

- **可交主线程复核的机判结论**：本轮 **Δ100 默认 pack 中位 ≤50ms（PASS，临界）**、v3 回退功能正常、legacy 消融 RED、pack/restart/prev/GC/对抗/回退自包含全绿、f38+redteam+crash+baseline+P 全绿。
- **不可由本叶宣称闭合**：WP-09 闭合仍按 **GN-004 独立审查 + 人类裁决**。本叶只给独立四值与证据，未写 `current-note`、未改契约/阈值/默认、未自我闭合。
- **建议主线程在裁决前显式处理**：
  1. 中位判据仅**压线**（45.22，2/6 样本 >50）——是否接受"6 轮中位"口径下判 PASS，属**契约口径/人类裁决**，本叶不代裁；
  2. 若要求更稳健余量：需进一步减节点构造/移出临界路径（非本叶写面）。

## 8. 残差（登记，不自行放宽）

1. **pack prev 链历史增长 / retention**：每个产 pack 的 checkpoint 追加一个新 pack，root 仅携单 head + 链内 `prev`；**冷进程需加载整条链 O(checkpoints)**。默认 on 后该增长面被放大；需 retention/compaction 策略（`node_pack_oids` 现为单 head，非契约 §3.8 的"旧列表"文字，功能等价但需回写契约或实现以消歧）。
2. **sqlite GC blob hash（pre-existing，WP-08）**：`get` 返回 raw，而 `object_oid=sha256(stored)`，GC blob 分支用 raw 比对 → 恒 `CUI-E-226`；v3/v4 均现，**非 pack 引入**，不影响 pack 正确性，但"GC 无损"承诺在真实 sqlite 后端不成立。
3. **v1–v4 旧 reader 兼容性（WP-08）**：内部 root/shard-vector/pack 格式版本 1–4；外部旧 reader 未必接受，需 WP-08 对账。
4. **负载敏感**：本机安静窗口 PASS；高负载窗口（前 L4）pack on 达 56–71ms >50；结论对负载敏感，需在人类活测/复核时注意窗口。
5. **1e5 Δ100 61.28ms**（每 shard 更深路径）：非 WP-09 目标，仅记录。
6. 未跑 1e6、未跑 dev/live、未重启核/桥、无 pip/弹窗。

## 9. 写路径自证 / 嵌套

- **本叶只写** `verify/**`：
  - `verify/probe_independent_pack_default.py`、`verify/probe_redteam.py`
  - `verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/{A_pack_delta,A_pack_delta_v2,B_n1e5,C_contracts,D_regression,E_pack_repeat}/<case>/**`（每 case 九件套：`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）
  - 本文件 `verify/VERIFY_REPORT_FINAL_PACK.md`
- **未写**：产品代码（`cui/**`）、`cui/api.py`、`tests/**`、`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、HTM1、cherry、`current-note.md`、根 `AGENTS.md`、`.trae/specs/**`；未启动/重启核或桥、未 pip、无弹窗、未跑 1e6/dev/live。
- **重活**：全部正式 case 经 F40 唯一入口，且经 `heavy_case_lock.py run`（owner `GL-A-WP09-L4`，锁已释放；`heavy_case_last_run.json` 可核）。
- **嵌套**：未嵌套（本叶未拉起任何 subagent，无下级 `task_id`）。
- **本叶 task_id**：由 GL-A 主线程从 `task` 工具结果捕获（本叶不自报）。

---

### 附：证据 run 目录（一跳）

`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/`
- `A_pack_delta/`（preflight BLOCKED，零 spawn，非证据）
- `A_pack_delta_v2/`（pack_default / v3 / legacy，run `20261115T144557Z_8704`）
- `B_n1e5/n1e5_light/`（run `20261115T144709Z_7304`）
- `C_contracts/{l1_tree_contract,l1_vector_contract,l1_canonical_parity,l1_pack_rollback}/`（run `20261115T144840Z_26616`）
- `D_regression/{f38_regression,redteam_aoss05,crash_green,baseline_1e4,delta_p}/`（run `20261115T144848Z_8756`）
- `E_pack_repeat/{delta_f_pack_default_r2,delta_f_pack_default_r3}/`
