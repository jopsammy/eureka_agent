# GN-004 独立审查 · WP-08 重审（C-AD-14 产品接线 + GC/retention/fs）

- 日期：2026-11-16
- 审查角色：GN-004 独立审查（无知之幕；非实现者、非探针作者、非组 lead）
- 触发类型：关键检查点 / 收口前重审（T2 性质：对照计划基线 + 13 条件测量执行轨迹）
- 仪器判定（O1）：审查对象 = WP-08 **落地执行产物与证据链**（`landing/GL_C/WP08/**` + 产品代码 + 变更档），四锚作**基线**。按 O1「只按审查对象判定」本可不加载 G3；但本任务显式把 `tasks.md/checklist.md` 的 C-AD-14/16/18 **状态行**列为审查点，故本轮加载 `G3-gn004-eurekaspec-review` 作为该子项的加审仪器，仅适用其 SP-03/SP-05/SP-07/PR-06 子集，落地证据审查仍以宪法为准。
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（本回合多来源/多文件/自建产物结论，过门成立）。**未再下派子代理**：GN-004 独立审查要求审查者本人独立读取原文（P1）；委派会破坏独立证据源，故本节点亲自收口。

---

## 0. 结论（先行）

**警示放行（CAUTION-PASS）/ HARD 阻断 = 0 / SOFT_BLOCK = 0 / 观察项 = 12。**

- **C-AD-14 只能且应当记为 `UNDECIDABLE(scope)`**：四项「同时成立」不满足。preempt / slice / RSS 三项有产品实测数字，但 **ratio 的 `during` 定义未冻结**（同一公式同一语料可 0.93–1.07，也可 2.06–2.64），故不得写 PASS，也不得写 FAIL。执行者文档**未写 PASS**，方向正确。
- **不是假闭合、不是自审替代**：C-AD-14 明确标 UNDECIDABLE；独立核验叶（Leaf-4）为独立 harness（未 import 探针）、独立复跑、GC `abort_oid` 逐字一致；GL-C CLOSEOUT 明确「WP-08 整体不闭合」。
- **但存在三类「标签/状态可信度」缺陷**（不改数字、改可读性与审计可信）：① 四锚 `checklist.md` 的 C-AD-14/16/18 三行仍是旧状态（product_wiring / 未测），与已发生的接线/验证不一致；② `ledger.json` 的 `items.c_ad_14/fs_retirement` 与 `write_surface_self_proof.did_not_write` 自相矛盾；③ `GC_REPRO.json` 被当「pre-fix RED」引用，实际内容是 post-fix GREEN；`INTEGRATION_ADDENDUM` 编码损坏不可读；`WM_CAD14_ROUND.md` 仍留「四项全过 → PASS」的旧代理结论。
- **必须交人类裁定**：during 定义、是否要求 1e6/满扫、preempt 的「触发」是否需真实触发条件接线、G-7 是否要求显式 `root_pointer.stale`、GC keep-roots 收紧是否接受。

> 一句话可复述：**GC / pack retention / fs 退役三项可采信（红/绿 + 独立复跑）；C-AD-14 是「产品原语已落地、无生产调用者」的原语级测量，只能 UNDECIDABLE；不闭合的判定是对的，但状态锚点/台账/证据标签必须先去漂移，否则人类最终签收会被误导。**

---

## 1. 审查对象

- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/**`（含 `C_AD_14_MEASURED_PRODUCT.md`、`C_AD_14_MEASUREMENT.md`、`C_AD_14_METRIC_ALIGNMENT.md`、`WP08_GC_RETENTION_FS.md`、`GL_C_WP08_GROUP_CONTRACT.md`、`GL_C_WP08_WIRING_ADDENDUM.md`、`GL_C_WP08_INTEGRATION_ADDENDUM.md`、`GL_C_WP08_CLOSEOUT.md`、`RESULTS.md`、`WM_CAD14_ROUND.md`、`ledger.json`、`impl/**`）
- `.trae/documents/20261115_模块14_CAD14产品接线.md`
- `.trae/documents/20261115_模块14_WP08_GC保留fs退役_pack.md`
- `.trae/specs/f37-anchor-discovery/{tasks.md, checklist.md, spec.md, topology.md}` 中 C-AD-14/16/18 与 WP-08 段
- 产品只读：`cui/core/runtime.py`、`cui/adapters/sqlite/storage.py`、`cui/root/tree.py`、`cui/root/nodes.py`、`cui/adapters/fs/**`、`cui/compat.py`、`modules/模块0_核适配层/u0_anchor_index.py`、`u0_anchor_d2.py`

## 2. 读取实体（独立读取原文，未采信摘要）

### 2.1 组包（全文）

- `C_AD_14_MEASURED_PRODUCT.md`（73 行）、`C_AD_14_MEASUREMENT.md`（96）、`C_AD_14_METRIC_ALIGNMENT.md`（93）
- `WP08_GC_RETENTION_FS.md`（59）、`GL_C_WP08_GROUP_CONTRACT.md`（106）、`GL_C_WP08_WIRING_ADDENDUM.md`（61）
- `GL_C_WP08_INTEGRATION_ADDENDUM.md`（41，**编码损坏，见 O-6**）、`GL_C_WP08_CLOSEOUT.md`（94）、`RESULTS.md`（88）、`WM_CAD14_ROUND.md`（58）、`ledger.json`（129）
- `impl/wiring/LEAF1_REPORT.md`（89）、`impl/pack_fs/LEAF2_REPORT.md`（147）、`impl/probe/LEAF3_REPORT.md`（156）、`impl/verify2/VERIFY_WP08.md`（215）

### 2.2 证据 JSON（逐项读取）

- `impl/wp08/probe/results/{CAD14_PREEMPT,CAD14_SLICE,CAD14_RATIO,CAD14_RSS,WP08_GC,WP08_PACK,WP08_FS}.json`
- `impl/wp08/verify2/results/{CODE_FACTS,GC,PACK,PREEMPT,RATIO,RSS,SLICE,FS,READER}.json`
- `impl/wp08/pack_fs/{GC_REPRO.json,LEAF2_SMOKE_RESULT.json}`
- `impl/wp08/**/evidence_f40/*/summary.json`（probe 7 案、verify2 13 案、pack_fs 6 案）
- `landing/GL_C/WP08/impl/probe/results/{WVERIFY,G7,F2,RENAME,OVERSIZE,CRC,CAD16}.json`（首轮四项边界）

### 2.3 变更档（全文）

- `20261115_模块14_CAD14产品接线.md`（52 行；`status: 已完成`；L51 `UNDECIDABLE(scope)`）
- `20261115_模块14_WP08_GC保留fs退役_pack.md`（56 行；`status: 已完成`；L52 fs retired）

### 2.4 四锚基线

- `checklist.md:45/47/49`（C-AD-14/16/18）、`spec.md:482/484/486`、`topology.md:501/507`、`tasks.md:63/160-161/214`

### 2.5 产品代码（只读原文 + 静态核对）

- `cui/core/runtime.py:142-154`（`_cancel_requested`）、`:2159-2310`（`reconcile_walk`）、`:752/:808/:2325-2326`（`_root_pointer_stale`）
- `cui/adapters/sqlite/storage.py:485-533`（`_flush_node_buffer` 实际 INSERT）、`:662-672`（crc32c→`CUI-E-301`）、`:757-846`（`read_root`/`root_binding`/`CUI-E-213`）、`:1011-1111`（GC `tombstone/sweep/tombstone_ts/lease_until`）、`:1159-1180`（`iter_oids_interruptible`）
- `cui/root/tree.py:104-156`（pack 开关/链上限）、`:497-598`（`compact_packs`/`_rebuild_pack`）、`:1865-1909`（apply 超限重打包）、`:2448-2473`（`_cas_digest_ok`）、`:2475-2680`（`gc_mark_sweep`/`_mark_pack_chain`）
- `cui/adapters/fs/retirement.py:19-48`、`cui/adapters/fs/storage.py:61-103`、`cui/adapters/fs/cas.py:94-116`
- `cui/compat.py:183-204`（F-2 `missing_content`）
- `modules/模块0_核适配层/u0_anchor_index.py:1275-1307`（`_reload_mmr`）、`:1544/:1606`（append 前调用）
- `modules/模块0_核适配层/u0_anchor_d2.py:49`（`PROBE_BYTES=4096`）、`:493-497`（path-only rename）

### 2.6 静态核验手段

- `grep reconcile_walk` 全 `modules/**` → **仅定义处一处，无调用者**（O-2 关键证据）
- 产品文件 mtime/hash：`runtime.py 11-16 08:35`、`storage.py 11-16 08:32`、`tree.py 11-16 08:34`、`fs/* 11-16 08:34-08:35`；`cbor.py 11-14`、`api.py 11-13`、`nodes.py 11-15 22:11`（本轮未改）；`freshness.py sha256=8d4419…d61e`、`lock.py sha256=7f7201…cc09`（与 LEAF1 声称逐字一致）
- `public/` 最新 mtime 11-14、`.trae/rules/` 最新 mtime 10-15（本轮未见越界写迹象；非全仓穷举）

---

## 3. 核心证据

### 3.1 C-AD-14 四项（产品 `WorkspaceRuntime.reconcile_walk`）

| 项 | 数字（Leaf-3 / Leaf-4） | 证据 | 判定 |
|---|---|---|---|
| preempt | p50 0.411/0.396；p95 **0.621/0.685**；max 0.670/0.701 ms；valid 20/20 | `probe/results/CAD14_PREEMPT.json`、`verify2/results/PREEMPT.json` | 数字可复现；**语义=cancel 已置位→停在抢占点**（见 O-2） |
| slice | 1 片 / 10000 files / 20,560,000 B / **27.61 / 24.50 ms** | `CAD14_SLICE.json`、`verify2/results/SLICE.json` | 远低于 20s；但 1e4 为**结构性绿**（files/bytes/wall 预算均未触顶，仅 sensitivity 触 file cap）→ O-4 |
| ratio | real_full **1.069 / 0.928/0.926**；CPU-spin **2.061/2.639**；proxy 0.79–1.12 | `CAD14_RATIO.json`、`verify2/results/RATIO*.json` | **同公式可 ≤2 可 >2**，定义敏感 → **只能 UNDECIDABLE** |
| RSS | peak **102.17 / 82.31 MB** | `CAD14_RSS.json`、`verify2/results/RSS.json` | <1GB；1e4 结构性绿 → O-4 |

- 四项「同时成立」：**不成立**（ratio 无冻结定义）→ C-AD-14 = `UNDECIDABLE(scope)`。**正确。**
- 方向口径核对：四锚 `≤`（checklist:45、spec:482、topology:501/507）；文档未把方向写反。✅
- ratio 的 `during` 自证：`CAD14_RATIO.json.self_check.during_bg` = `{iters:1, last_files:10000, elapsed_s:0.5733, sample_elapsed_s:0.4783, overlapped:true}` → 单次在飞 walk，且被采样线程 GIL 拉长（同 walk 在 slice 用例仅 27ms）。→ O-3
- **RED 不是产品红**：产品 `iter_oids_interruptible` 自带 chunk-256 cancel，`preempt_*` 调到极大仍 `files=4864<10000`（Leaf-4 独立证实）；RED 为参考 end-only 循环（p95 13.2ms）。文档已明示，未把 RED 当产品结论。✅

### 3.2 GC `CUI-E-226`

- 代码：`_cas_digest_ok`（`tree.py:2448`，`sha256(raw)==oid` 或 `stat(oid).content_oid==sha256(raw)`）、`_mark_pack_chain`（`:2564`，整条 `prev` 链活、仅当前 root 可达节点标记）、sqlite `tombstone_ts/lease_until`（`storage.py:1080/1097`）、`sweep` 仍拒 live（`:1043`）。
- RED：`LEAF2_SMOKE_RESULT.json` A.red = `aborted=true, CUI-E-226/hash_mismatch, abort_oid=bd08d43f…`，tombstoned 0/swept 0。
- GREEN：A.green = 不中止、tombstoned 2 → swept 2、`dead_blob_present=false`、live 可读、`entries=[b,c,d]`、verify ok。Leaf-3 / Leaf-4 独立复跑 `abort_oid` **逐字相同**（`verify2/results/GC.json`）。
- 判定：**红/绿成立，独立复现一致**。[HC-1][EC-3][EC-1]

### 3.3 pack retention / compaction

- 代码：`CUI_TREE_PACK_COMPACT`（默认 on）、`CUI_TREE_PACK_MAX_CHAIN`（默认 8）、apply 超限 `_rebuild_pack`（`tree.py:1876`）、显式 `compact_packs`（`:544`，新 root 保 `shard_merkle_root/total_*/generation/prev_root_hash`）。
- 证据：RED 1→13；GREEN 1,2,3,1…（max 3 / final 1）；显式 13→1、**root_hash 不变**、verify/get ok、GC swept 38；1e4 max 8 / entries 10000。两叶一致（`PACK.json`、`LEAF2_SMOKE_RESULT.json`）。
- 判定：**成立**。[HC-1][EC-3][SC-2]

### 3.4 fs 退役

- 代码：`fs/retirement.py`（`CUI_FS_RETIRED`，默认 off；`guard_open/guard_write` → `CUI-E-506`+`FS_RETIRED`）、`fs/storage.py:61-103`、`fs/cas.py:94-116`、`runtime.py:903/923/1904/1929`（fs 单分支 verify/rollback fail-closed）。
- 证据：标志关往返成功；标志开可写 open/已开实例写/`create_runtime("fs")`/verify/rollback = 三处 `CUI-E-506`；只读检查通道允许；sqlite 标志=1 仍 ready/verify ok。两叶一致（`WP08_FS.json`）。
- 判定：**成立**（env-gated switch，默认不改行为）。[HC-1][EC-3][EC-1]

### 3.5 W-VERIFY-1 / G-7(C-AD-18) / F-2 / rename / >4KB / crc32c

| 项 | 证据 | 判定 |
|---|---|---|
| W-VERIFY-1 | `u0_anchor_index._reload_mmr:1275`，append 前 `:1544/:1606`；`WVERIFY.json` RED 21 / GREEN 41（shards 1/8）、root 与单实例同序逐字一致、1e5 100000 | **成立（叶级+通道A）**；R4 跨片 2PC 仍残差 |
| G-7 / C-AD-18 | `storage.py:757-846` `root_binding` + `read_root` 交叉校验 → `CUI-E-213`；`G7.json` GREEN `degraded`+213、RED 消融 `ready`、写回 ready、G-1 保持 | **「非 ready」成立**；`status().root_pointer.stale` = null（`_root_pointer_stale` 未在 G-7 路径赋值）→ O-9 |
| F-2 | `compat.py:183-204` 消费 `missing_content`；`F2.json` ok=false/missing_content、旧 compat ok=true、写回恢复 | **成立** |
| rename | `u0_anchor_d2.py:493-497` path-only；`RENAME.json` red_proven（改 anchor_id 必红） | **成立（D2 层）**；tree 层缺口按 spec §13.8 保留 |
| >4KB | `PROBE_BYTES=4096` + `oversize_blind` + DEGRADED；`OVERSIZE.json` red_proven | **成立** |
| crc32c | `storage.py:669-672` → `CUI-E-301`；`CRC.json` tamper→301、red_proven | **成立** |

### 3.6 F40 / 时间墙 / 资源

- probe `evidence_f40/*/summary.json`：7/7 `PASS`；verify2：13/13 `PASS`；pack_fs：6/6 `PASS`；`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`orphans` 空；`max wall` 15.5s。
- 但 **F40 PASS = 脚本墙内 exit 0，不是产品 PASS**；执行者文档已明示（LEAF3 §3、VERIFY §7）。✅
- 时间墙：probe `tool_contract.case_wall_s 115`、stall 30；适配器参数 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref`；未触 >5min。✅

### 3.7 写面 / 回归

- `cbor.py`/`api.py`/`nodes.py` 本轮 mtime 未变（`api.py 11-13`、`cbor.py 11-14`、`nodes.py 11-15 22:11`）；`freshness.py`/`lock.py` 哈希与 LEAF1 声称逐字一致 → WP-05/WP-07 语义未见改动。
- 回归：f38 103/37、tree 55/16、storage_native 32 OK、redteam 14/45（F40 证据 summary 均 PASS）。
- `public/`、`.trae/rules/` 最新 mtime 早于本轮 → 未见越界写迹象（非全仓穷举）。[EC-2]

---

## 4. 结论等级

**警示放行 / CAUTION-PASS。** HARD = 0，SOFT_BLOCK = 0。

### 4.1 阻断点

无 HARD 阻断。以下**不构成**阻断：C-AD-14 未 PASS（执行者已正确标 UNDECIDABLE）；fs 为 env-gated 开关（WIRING_ADDENDUM 允许）；G-7 stale 字段 null（「非 ready」已达成）。

### 4.2 观察项（按优先级）

| ID | 观察项 | 条件映射 | 建议 |
|---|---|---|---|
| **O-1** | **四锚/台账状态漂移**：`checklist.md:45/49` 仍 `UNDECIDABLE(product_wiring)`/`未测（G-7 未验证）`、`:47` C-AD-16 未测；`RESULTS.md §6`/`CLOSEOUT §0` 仍 `C-AD-14 BLOCKED(pending_WP06)`、`fs 未做`；`ledger.items` 与 `wiring_round` 互相矛盾。已在代码/证据层完成的事，锚点层未同步。 | HC-3 / SC-3 / EC-6 | 交付人类前统一：C-AD-14 → `UNDECIDABLE(during_def+scope)`、C-AD-18 → 「非 ready 已达成 / stale 字段待裁」、C-AD-16 → 「healthz PASS / 8 态 PARTIAL」、fs → 「env-gated 已落地」；`CLOSEOUT/RESULTS` 追加「接线轮补记」 |
| **O-2** | **「产品接线」能力边界未标全**：`reconcile_walk` 仅定义于 `WorkspaceRuntime`，**全仓无调用者**；无「注入/prompt/checkpoint/avail/RSS → cancel」触发接线。实测 preempt = `Event.set()`→停，不含触发检测延迟。顶部测量文档却写「触发→停在抢占点」。**判级取决于「接线」的意图**：按冻结 `WIRING_ADDENDUM §2` 的「API 落地」口径 → 不构成假完成（观察项）；若人类意图是「接入真实对账循环并让路」→ `tasks.md:63`「C-AD-14 产品接线完成」即构成假完成（应升 BLOCKED）。 | EC-5 / EC-6 / HC-1 | 标签改为「产品原语落地（reconcile_walk + iter_oids_interruptible）；无生产调用者/无触发接线；preempt=cancel→stop」；先由人类裁定「接线」口径（见 D3） |
| **O-3** | **ratio `during` 退化定义**：单次在飞 walk（iters=1），且被采样线程 GIL 拉长（0.57s vs 27ms）；非稳态多 walker。 | SC-3 / EC-7 | 交人类冻结 during 定义（I/O vs CPU-bound、单次 vs 连续、暖机与否）；冻结前不得设稳定门 |
| **O-4** | **slice/RSS 在 1e4 是结构性绿**：slice 24–27ms≪20s 且 bytes/wall 预算从未触顶（仅 sensitivity 触 file cap）；RSS 82–102MB≪1GB。不可外推 1e6。 | HC-1 / SC-3 / EC-7 | 人类裁是否要求 1e6/满扫；若不要求，C-AD-14 记 `UNDECIDABLE(scope=1e4)` 并保留 |
| **O-5** | **证据标签错位**：`WP08_GC_RETENTION_FS.md §1` 把 `pack_fs/GC_REPRO.json` 当「RED（pre-fix）」引用，而该文件实为 post-fix GREEN（`aborted=false, tombstoned 2, swept 2, ok=true`）。真 RED 在 `LEAF2_SMOKE_RESULT.json A.red` 与 probe/verify2 GC。 | EC-3 / SC-3 | 改引用为 `LEAF2_SMOKE_RESULT.json#A.red`（或注明 GC_REPRO.json=GREEN 复现） |
| **O-6** | **文档损坏 + 旧结论残留**：`GL_C_WP08_INTEGRATION_ADDENDUM.md` 编码损坏（mojibake，不可干净恢复）→ 无法独立全文读取；`WM_CAD14_ROUND.md §3` 仍留旧代理结论「四项全过 → PASS」，与当前 UNDECIDABLE 冲突。 | EC-6 / SC-3 / P1 | 重修 INTEGRATION_ADDENDUM（或标注作废并由 WIRING_ADDENDUM 取代）；WM_CAD14_ROUND 标注「旧代理轮，已被接线轮取代」 |
| **O-7** | **ledger 自证不可信**：`write_surface_self_proof.did_not_write` 列出本轮**实际写过**的 `runtime.py` / `tree.py`（`nodes.py` 本轮 mtime 未变、实际未写）；`leaves` 缺接线轮 4 个 task_id（仅在 WIRING_ADDENDUM §5）；`tasks.md §3.2` 落地台账仍「未开始/待回填」。 | HC-3 / SC-3 / EC-3 / rules-7-a §四 | 重写 `write_surface_self_proof`；把接线轮 task_id 补入 ledger 与 `tasks.md` |
| **O-8** | **GC keep-roots 语义收紧**（行为变化）：只保留 `keep_roots` 可达 blob；未保留的旧 root blob 会被回收，回滚到未保留旧 root 会缺 blob。已登记 GC-KEEP-ROOTS，但属可观察语义变更。 | SC-2 / EC-7 / EC-6 | 人类显式确认接受该 retention 语义（非仅「知悉」） |
| **O-9** | **C-AD-18 显式 stale 未落地**：G-7 以 `attach_gates_failed` degrade，`_root_pointer_stale` 未被赋值 → `status().root_pointer.stale=null`。「非 ready」满足字面判据；checklist 判据另列 `root_pointer.stale`。 | SC-3 / HC-1 / EC-7 | 人类裁是否要求显式 stale 字段（需 runtime 接线 / GL-A 令牌） |
| **O-10** | **「read-only」声明不准确**：`iter_oids_interruptible` 先调 `_flush_node_buffer()`（`storage.py:1171` → INSERT `:529`）；`reconcile_walk` 注释称「never writes state / read-only」。在主 storage 上并非纯读，作为后台 walker 有潜在并发写风险（当前无调用者=latent）。 | HC-1 / EC-5 / SC-3 | 改注释为「不新开写事务；可能 flush 既有节点缓冲」；若接后台，需换只读连接或加锁 |
| **O-11** | **旧 reader v2 为重建形状**，非历史真实产物（D-T3）；v1/v3/v4 为真实持久化形状。 | EC-3 / SC-3 | 以真实历史 v2 产物补一次只读兼容（可选） |
| **O-12** | **`CUI_TREE_PACK_COMPACT` 默认 ON** 是默认行为变更（自动重打包/链有界）；root_hash 不变已双叶验证，但须在人类验收记录中显式。 | SC-2 / EC-6 | 验收记录明示「pack 默认 on + retention 默认启用」 |

---

## 5. 未独立验证项

1. **未重跑数值**：未自行复跑 C-AD-14/GC/pack/fs 探针（依赖 Leaf-3/Leaf-4 证据 + 静态代码核对）。数值可信度建立在：两叶独立、`abort_oid` 逐字一致、代码事实可对；但**非我方运行**。
2. **未做 1e6 / dev / live**：与执行者同边界；1e6、production-scale、真实工作区语料均未测 → 所有 1e4 结论不可外推。
3. **GC 损坏路径未独立注入**：`_cas_digest_ok` 对「真实损坏」仍 abort 的语义，未由我注入验证（依赖 redteam/回归）。
4. **WP-05「未改」锚定弱**：`CODE_FACTS.json` 自注 `no wp05 artifact -> check not anchored`；哈希与 LEAF1 声称一致，但非对 WP-05 证据原件。
5. **写面无全仓穷举**：仅核对 `public/`、`.trae/rules/`、`cbor.py`、`api.py`、`nodes.py` 的 mtime/hash；未对全仓逐文件证明零越界。
6. **`GL_C_WP08_INTEGRATION_ADDENDUM.md` 无法全文独立读取**（编码损坏）——其内容以 `WM_CAD14_ROUND.md` + `WIRING_ADDENDUM.md` 替代核对。

---

## 6. 后续动作

### 6.1 执行者须修正（不涉产品语义）

1. **对齐四锚/台账状态（O-1、O-7）**：`checklist.md` C-AD-14/16/18 三行、`RESULTS.md §6`、`CLOSEOUT §0/§2`、`ledger.items` 全部按接线轮结果重写；`write_surface_self_proof` 更正；接线轮 4 个 `task_id` 补入 `ledger.leaves` 与 `tasks.md §3.2`。
2. **修正证据/标签（O-2、O-5、O-6）**：「产品接线」改为「产品原语 + 无生产调用者/无触发接线」；`GC_REPRO.json` 引用改为 `LEAF2_SMOKE_RESULT.json#A.red`；修复/作废 `INTEGRATION_ADDENDUM`；`WM_CAD14_ROUND.md` 标旧轮作废。
3. **修正注释（O-10）**：`iter_oids_interruptible` / `reconcile_walk` 的 read-only 表述。

### 6.2 可继续

- GC / pack retention / fs 退役 / W-VERIFY-1 / G-7（非 ready）/ F-2 / rename / >4KB / crc32c 的**叶级 + 通道 A + 独立核验**结论可继续采信（在 §5 未验证边界内）。
- 不得宣称「C-AD-14 PASS」或「WP-08 整体闭合」或「跨库多写者 root 安全（R4）」。

### 6.3 交人类裁定（EC-7 选择题）

- **D1 during 定义**：(A) 冻结为 I/O-bound 单次/连续 `reconcile_walk`（ratio 可能 ≤2）；(B) 冻结为 CPU-bound 重负载（ratio >2 → C-AD-14 FAIL）；(C) 保留 UNDECIDABLE、不设门。
- **D2 规模**：(A) 接受 1e4 为闭合规模、1e6 记残差；(B) 要求 1e6 满扫后再判。
- **D3 preempt 语义**：(A) 接受「cancel→stop」为 preempt 指标（触发器由调用方提供）；(B) 要求接入真实触发条件（注入/prompt/checkpoint/avail/RSS）后再测。
- **D4 G-7 stale**：(A) 接受「非 ready」即满足 C-AD-18；(B) 要求 `root_pointer.stale` 显式（GL-A 令牌 / runtime 接线）。
- **D5 GC keep-roots**：(A) 接受新语义（未保留旧 root 可失 blob）；(B) 要求保留旧 root 语义/兼容期。

### 6.4 复审条件

- O-1/O-2/O-5/O-6/O-7 修正后，提交一次轻量复审（状态锚点一致性 + 标签）；**D1/D2/D3 人类裁定后**再决定 C-AD-14 终态，并据此决定是否重跑。

---

## 7. 审查自身可证伪性

- 本审查读取实体见 §2；结论可由后续审查者读同一批文件复算：`grep reconcile_walk`（无调用者）、`GC_REPRO.json`（GREEN 而非 RED）、`checklist.md:45/49`（旧状态）、`ledger.json`（自相矛盾）、`storage.py:1171→529`（flush 写）。
- 本审查未修改产品/契约/四锚，仅写本目录。
- `task_id`：**当前不可判定**（本审查会话未由我捕获 `task` 工具返回的 `task_id`；须由拉起方从 task 工具结果逐字回填；不得以任何自述/标签替代）。
