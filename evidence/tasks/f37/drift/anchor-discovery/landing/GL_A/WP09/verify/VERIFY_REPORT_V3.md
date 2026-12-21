# WP-09 · L4 独立核验报告 V3（depth0 / v3 / shallow 轮）

- 核验者：GL-A/WP-09 · L4 最终独立核验叶（general，叶角色）。
- 时间：2026-11-15T10:23–10:27Z（本机 Windows，Python 3.13 / miniconda）。
- 输入（只读）：`landing/GL_A/WP09/{GROUP_CONTRACT.md,RESULTS.md,CLOSEOUT.md}`、`evidence/runs/20261115_wp09_depth0_delta/**`、`evidence/runs/20261115_wp09_final_v3b/**`、`evidence/runs/20261115_wp09_final_v3/**`、`evidence/runs/20261115_wp09_v3_delta/**`；产品 `cui/root/tree.py`、`cui/root/nodes.py`、`cui/core/checkpoint.py`、`cui/core/runtime.py`、`cui/cbor.py`、`cui/adapters/sqlite/storage.py`、`cui/hash.py`、`cui/core/journal.py`；L3 `probes/**`、`leaves/L1/**`。
- 纪律：**不采信 L1/L2/L3 自述**；只读代码事实 + 独立复跑；四值（已证 / 证伪 / 当前不可判定 / BLOCKED）。**不重跑 vector contract（已 PASS）**；**只跑 1e4，不跑 1e6**；重活全部经 `test_reports/_harness/heavy_case_lock.py run`；正式执行全部经 F40 `test_reports/_harness/test_entry_adapter.py`。
- 写面自证：本叶只写 `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/**`（`probe_independent_v3.py`、`runs/20261115T102336Z_FINAL_V3/**`、本报告）。**未写**产品代码 / 测试 / `public/**` / `.trae/**` / `current-note.md`；未起 dev/核/桥；未嵌套 subagent（**未嵌套**）。
- **本报告不宣称 WP-09 闭合。**

---

## 0. 结论先行

| 判据 | 门槛 | 独立结果（本次运行） | 四值 |
|---|---|---|---|
| depth0 轮 FAIL 诊断 | 判定红因 | **阈值红（产品红）**：`status=RED`、`failed_checks=[f_median_le_50ms]`、`machinery_ok=true`、`error_code=null`；`nonzero_exit:1` 是探针设计的 RED 退出码；**非测试 bug** | **已证（阈值红）** |
| 1e4 Δ100（compact，100 change + checkpoint，6 轮中位） | **≤50ms** | **73.5896ms**（62.6099–90.1155）；checkpoint 42.35–56.96ms + ingest 20.26–33.15ms；`written_nodes=313`/轮 | **证伪（产品红）** |
| `CUI_TREE_COMPACT=0` 消融 | **>50ms（RED）** | **145.2791ms**（136.9175–225.0638）；`written_nodes=1368`/轮；`ablation_red_established=true` | **已证（RED 成立）** |
| Δ100 P（100 ingest + `journal.fsync`） | ≤50ms | **32.0345ms**（21.1136–35.1947；fsync 0.68–1.24ms） | **已证** |
| 1e4 baseline + 读回 | ≤30s；10000/N/N | **4.2377s**；读回 10000/10000/10000；`verify_ok=true` | **已证** |
| 崩溃恢复（真 `TerminateProcess` kill / 新进程） | 0 丢失 / 非静默 / `integrity=ok` | 1000/1000；`last_seq=1`；root 一致；`state=ready`；`integrity_check=ok` | **已证** |
| tree 契约（v3/depth0/shallow/proof base 0/1/GC/篡改） | 全绿 | 自写探针 **55/55 true**；修正后 L3 `wp09_tree_contract.py` **17/17 true** | **已证** |
| f38 回归 | 103 passed + 37 subtests；测试不改 | `103 passed, 37 subtests passed in 12.98s`（exit 0） | **已证** |
| 代码事实（v3 descriptor/无 ShardRoot/depth0/shallow 默认 off/proof base/verify/GC/entries） | 与设计一致 | 全部核对一致（见 §4） | **已证** |
| 测试 / `cui/api.py` / HTM1 未由 WP-09 写 | — | mtime 早于 WP-09 产品编辑；f38 103+37 | **已证（mtime；内容无 git 基线）** |
| `public/**` 未由 WP-09 写 | — | mtime 11-14 00:06–00:12，早于 WP-09 编辑（11-14 04:12+ / 11-15 18:01+）；CHANGELOG 归因 f37 WP-01/WP6 | **倾向已证 / 内容 diff 当前不可判定** |
| **WP-09 是否可关闭** | — | **否**（`can_close_wp09=false`） | **证伪（不可关闭）** |

**一句话**：depth0/v3/shallow 把每轮 checkpoint 节点写从 ~650 降到 **313**，但 1e4 Δ100 独立中位仍是 **73.59ms > 50ms**（L3 v3b 68.60ms 同向红）；机制成立、正确性面全绿，**字面门槛未达**。本次同机时段 ingest/P/baseline 同步升高（P 15.66→32.03ms、baseline 3.13→4.24s），故「相对 pre-depth0 55.4ms 的回退」**不能全部归因于 v3**；归因待同轮 A/B。

---

## 1. 独立复跑（F40 唯一入口 + heavy lock）

### 1.1 运行清单

| 轮 | 证据目录 | run_id | cases | 适配器结果 | 是否 heavy lock |
|---|---|---|---|---|---|
| PILOT2 | `verify/runs/20261115T102336Z_FINAL_V3/PILOT2/` | `20261115T102403Z_17048` | `codefacts_v3` / `tree_contract_v3` | PASS 2 | 否（轻量，无 1e4） |
| A2 | `…/FINAL_V3/A2/` | `20261115T102521Z_22664` | `delta_f_compact_v3` / `delta_f_legacy_red_v3` / `tree_contract_l3_v3` | PASS 2 + **FAIL 1（产品红）** | **是**（`heavy_case_lock.py run`，owner `GL-A-WP09-L4-V3`，PASS） |
| B | `…/FINAL_V3/B/` | `20261115T102624Z_5808` | `delta_persistence_v3` / `crash_green_v3` / `baseline_1e4_v3` / `f38_regression_v3` | PASS 4 | **是**（同上，PASS） |

保留但不作最终证据（只追加、未删除）：

- `…/FINAL_V3/PILOT/`（run `20261115T102336Z_7852`）：tree 首跑 4 项失败，暴露**本叶器械缺陷**（GC 控制臂误用被后续 apply 污染的 CAS；篡改错误码白名单过窄）。已修探针并重跑 PILOT2。
- `…/FINAL_V3/A/`（run `20261115T102416Z_31184`）：**M2 器械缺陷**——`_written_nodes` 在每次 checkpoint 起点重置，首版探针把它当累计计数器做差，得到负值 → `machinery_ok=false`（UNDECIDABLE）。修正为直接取 checkpoint 后的计数器（313/1368）后重跑 A2。**阈值/断言未改**。

### 1.2 九件套与资源

每个 case 目录均含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`（9/9）。关键资源：

- 所有 case `preflight.blocked=false`、`resource_ok=true`；`orphans=[]`。
- `avail_mb_min`：11704.6–12881.8MB（≥6144）；`child_rss_mb_max`：9.8–244.41MB（<1024）；`adapter_rss_mb_max`≤27.8MB。
- `wall_violation=false`、自然退出；A2 整轮 48.05s / B 整轮 43.39s（均 <120s whole；case 最大 30.95s <120s）。
- heavy lock：`held=false`；A2/B 均 `status=PASS`（未出现锁忙 / BLOCKED）。

### 1.3 复算命令（原文）

A2（heavy lock 包裹；B 轮把 `--script-arg`/`--case-id` 换成 persistence/crash/baseline/f38）：

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP09-L4-V3 --timeout 300 -- python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent_v3.py" `
  --script-arg delta --script-arg --mode --script-arg compact `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/probe_independent_v3.py" `
  --script-arg delta --script-arg --mode --script-arg legacy `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_tree_contract.py" `
  --case-id delta_f_compact_v3 --case-id delta_f_legacy_red_v3 --case-id tree_contract_l3_v3 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/runs/20261115T102336Z_FINAL_V3/A2"
```

PILOT2（轻量）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script ".../verify/probe_independent_v3.py" --script-arg codefacts `
  --script ".../verify/probe_independent_v3.py" --script-arg tree `
  --case-id codefacts_v3 --case-id tree_contract_v3 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" --evidence-dir ".../FINAL_V3/PILOT2"
```

---

## 2. depth0 FAIL 诊断（读原始证据，不重跑）

证据：`evidence/runs/20261115_wp09_depth0_delta/`（adapter `20261115T091108Z_10448`；case `delta_f_depth0_compact`）。

| 字段 | 原文值 | 判读 |
|---|---|---|
| adapter `status` / `reason` | `FAIL` / `nonzero_exit:1` | 适配器只翻译退出码 |
| 探针 `status` | `RED` | 探针判定产品红 |
| `checks` | `{"f_median_le_50ms": false, "no_204": true, "no_error": true}` | **阈值红**，非错误/非 204 |
| `failed_checks` | `["f_median_le_50ms"]` | 唯一失败项 = 50ms 门槛 |
| `machinery` | `M1_processed_eq_100/M1_journal_delta_eq_100/M2_written_nodes_positive/M3_root_entries_consistent/M4_baseline_checkpoint_published` **全 true** | 器械成立 |
| `median_ms` / `samples_ms` | **69.0628** / `[80.0703, 83.606, 68.5858, 66.3003, 63.8119, 69.5398]` | >50 |
| `rounds_detail` | checkpoint 43.3804–54.7557ms；ingest 18.4831–28.8503ms；`written_nodes=385`；`entries=10000`；`verify_ok=true` | 构成完整 |
| `error_code` / `abort` | `null` / `null` | 无产品异常 |
| `baseline` | 4.3481s、seq=1、root 非空、entries=10000、verify ok | 基线成立 |
| stderr | 仅 `PROGRESS` 心跳行 | 无测试栈/无崩溃 |

**结论：阈值红（产品红）**。`nonzero_exit:1` 是 `wp09_delta_f.py` 对 `MODE=compact` 且 `f_median_le_50ms=false` 的**设计退出码**（探针 `status=RED`），不是测试 bug；也**不是正确性 bug**（无 error/204，tree/f38/crash 本轮全绿）。

**附带事实（回归倾向，不写成代码 bug）**：

| 来源 / 轮次 | Δ100 中位 | written/轮 | checkpoint | ingest | baseline |
|---|---|---|---|---|---|
| L3 final（pre-depth0） | 55.4012ms | 650 | 38.11–43.04 | 13.52–16.32 | 3.1285s |
| L4 前轮（pre-depth0） | 57.9404ms | 657 | 40.94–49.45 | 13.55–15.27 | 3.1423s |
| L3 depth0 | **69.0628ms** | **385** | 43.38–54.76 | 18.48–28.85 | 4.3481s |
| L3 final_v3（tree 红） | 90.1833ms | 304 | 47.44–78.50 | 27.10–40.93 | 4.6490s |
| L3 final_v3b（tree 绿） | **68.5952ms** | **304** | 41.70–59.29 | 19.25–31.92 | 4.1128s |
| L4 A2（本报告） | **73.5896ms** | **313** | 42.35–56.96 | 20.26–33.15 | 4.5023s |

- 节点写 650/657 → 304/313/385，但 Δ100 没有下降；同时 **ingest 13.5–16.3 → 19–33ms、P 15.66→32.03ms、baseline 3.13→4.24s** 同向升高。这强烈提示**主机负载/IO 噪声**同时抬高了 ingest 与 checkpoint。
- checkpoint 未随写数下降而下降 → 当前瓶颈更可能在 **commit/fsync/主机 IO + Python 构造**，而非纯节点写数；`written_nodes` 不是唯一解释变量。
- 无同机同轮 pre-depth0 代码对照（产品无「关闭 v3/depth0」flag），因此 **「v3 是否引入真实性能回退」当前不可判定**；可确定的是**阈值红**与**机制仍承重**（legacy 145.28ms vs compact 73.59ms，≈2×）。

**L3 final_v3 的 tree_contract FAIL 是测试 bug，不是产品**：`20261115_wp09_final_v3/tree_contract` 的 `proof_header_depth_consistent=false`（compact child RED），原因是旧断言仍要求 `hamt_depth == level_count`；depth0 后 proof 头为 `(terminal_depth, level_count)`，产品 `_proof_verify` 已用 `base = hamt_depth - level_count ∈ {0,1}`。修正后的 `wp09_tree_contract.py` 在 final_v3b 与本轮 A2 均 **GREEN（17/17）**。属 D-T1（oracle 陈旧）测试缺陷，已留痕；**不得把 final_v3 的 tree 红写成产品红**。

---

## 3. Δ100 独立数字与构成

### 3.1 compact（GREEN 判据；本报告 A2）

样本（升序）：`62.6099, 68.5405, 69.3218, 77.8573, 78.8608, 90.1155`
中位 = `(69.3218 + 77.8573) / 2 = 73.5896ms` → **>50ms**。

| 轮 | elapsed | ingest | checkpoint | written_nodes | entries | verify |
|---|---|---|---|---|---|---|
| 0 | 90.1155 | 33.1527 | 56.9628 | 313 | 10000 | true |
| 1 | 68.5405 | 25.2605 | 43.2800 | 313 | 10000 | true |
| 2 | 78.8608 | 32.3347 | 46.5261 | 313 | 10000 | true |
| 3 | 77.8573 | 26.0292 | 51.8281 | 313 | 10000 | true |
| 4 | 62.6099 | 20.2621 | 42.3478 | 313 | 10000 | true |
| 5 | 69.3218 | 25.8185 | 43.5033 | 313 | 10000 | true |

- 构成：checkpoint **42.35–56.96ms**（约 60–63%）+ ingest **20.26–33.15ms**；baseline 4.5023s。
- 器械自检全 true：processed=100×6、journal delta=100×6、written=313>0、entries=10000 + verify=true×6、baseline seq=1。
- 与 L3 对照：L3 v3b 68.5952 / depth0 69.0628 / final（pre-depth0）55.4012；L4 前轮 57.9404。**同向红**。
- 语料差异说明：本探针前缀 `docs/l4v3wp09`，L3 前缀 `docs/baseline`，1e4 路径哈希分布不同 → 非空 shard 数与 written（313 vs 304）略有差异；Δ100 口径相同（100 change + 1 checkpoint，6 轮中位）。

### 3.2 legacy 消融（`CUI_TREE_COMPACT=0`；A2）

样本（升序）：`136.9175, 142.2847, 143.0475, 147.5107, 151.0118, 225.0638`
中位 = `(143.0475 + 147.5107) / 2 = 145.2791ms` → **>50ms，RED 成立**。

- checkpoint 118.4909–200.7713ms；ingest 18.4266–24.2925ms；`written_nodes=1368`/轮；baseline 8.6134s；末轮 entries=10000、verify=true。
- 与 L3 191.243 / L4 前轮 121.827 同向；压缩承重（≈2×），但不够跨 50ms。

### 3.3 P（storage 口径；A2）

样本（升序）：`21.1136, 27.9446, 31.4187, 32.6503, 32.8047, 35.1947`
中位 = **32.0345ms** ≤50；fsync 0.6796–1.2449ms。
**P 绿不得覆盖 F 红**；且本轮 P 也从前轮 15.66ms 升到 32.03ms，进一步说明主机负载显著升高。

---

## 4. 代码事实（逐项，file:line）

| # | 事实 | 结论 | 证据 |
|---|---|---|---|
| 1 | `CUI_TREE_COMPACT` 默认 **on**；`0/legacy/false/off/no` = legacy；每次 build/apply 调用读取（非模块加载期常量） | 已证 | `tree.py:54-68`；`_shard_compact_flag:1055-1079`；`build:1205,1214-1215`；`apply:1385-1444` |
| 2 | `CUI_TREE_SHARD_VECTOR` 默认 **on**；`0` = 旧 v1 shardnode；读/verify/proof 恒支持 v1/v2/v3 | 已证 | `tree.py:71-84`；`build:1232-1264`；`apply:1473-1532`；`verify:1808-1832` |
| 3 | `CUI_TREE_SHALLOW_BUCKET` **默认 off**；默认路径仍是 v3 HAMT；显式开启才在 2..64 条目子树写浅 bucket | 已证 | `tree.py:87-100`；`build:808-814`；`update:896-906,995-1009`；独立 `codefacts`：默认 64 同 shard 树 bucket=0/internal>0；`shallow=1` → bucket=1、depth=1 |
| 4 | v3：`RootNode.shard_tree_format_version=3`；`ShardVector` 携带 `descriptors=[(shard_key, root_hash, count, bytes, struct_version)]`；**不写 ShardRoot**；建/更新只写 HAMT + 1 vector + 1 root | 已证 | `nodes.py:34-40,662-719,818-898`；`tree.py:1232-1250,1473-1500`；独立 `v3_root_format=3`、`v3_no_shardnode_nodes=true`、`v3_descriptor_count=56`、`descriptor_leaf_recompute_ok=true` |
| 5 | depth0：compact shard（≥2 条目）从 **depth1** 起（省略 depth0 internal），descriptor `shard_struct_version=2`；shard==1 仍 v1 full-depth | 已证 | `tree.py:1214-1227,1385-1424,1047-1053`；独立 `depth0_descriptor={count:2, struct_version:2}`、`depth0_root_internal_depth1=true`、pair proof `{hamt_depth:2, level_count:1, base:1}` |
| 6 | proof base：头部写 `(hamt_depth, level_count)`；verifier 用 `base = hamt_depth - level_count ∈ {0,1}`，从 `level_count-1` 降到 0 重算；旧 v1 proof 继续可验 | 已证 | `tree.py:2216-2229`；`_proof_verify:2301-2302,2407-2439,2475+`；独立 pair base=1、compact 64 路径 base=0（13,13）、one-entry base=0（13,13）、legacy base=0（13,13） |
| 7 | `CollisionBucket` 允许 **depth 0..13**（`_uint(depth,0,MAX_DEPTH)`），`h_bucket` 含 depth；verify 接受任意 depth bucket（`depth<=MAX_DEPTH` 且 `current.depth==depth`） | 已证 | `nodes.py:465-496`；`tree.py:1804-1806`；独立 `CollisionBucket(depth=0)` accepted、`depth=14` → `CUI-E-220`；shallow bucket depth=1 verify ok |
| 8 | `verify`：v3 从 vector descriptors 取每个 shard 的 root；compact base=1、v1 base=0；leaf 任意 depth≤13、bucket 任意 depth≤13；GC 经 `_node_children_typed` 读 vector descriptors/leaf refs | 已证 | `tree.py:1787-1832,1838-1873`；独立 `gc_control` marked=7/tombstoned=0/swept=0；缺 internal → `CUI-E-226` abort；篡改 vector/leaf → verify red |
| 9 | `entries`：v3 从 vector/descriptor 走 256 shard；`_leaves_from_descriptors` 用 `h_shard` 复算；`_merkle_from_leaves` 复算 merkle | 已证 | `tree.py:1548-1554,630-671`；独立 entries=10000 且 verify=true |
| 10 | checkpoint 合并提交：durable 下 `publish(sync=False)` → reverse（`sync=False`）→ 单次 `journal.fsync()`；legacy 旧时序 | 已证 | `runtime.py:962-986`；`checkpoint.py:191-368`（`sync` 343-351）；独立 crash/baseline/P 均通过 |
| 11 | sqlite `put_node` 批量缓冲 + flush 前 `SELECT oid,stored` + `executemany`；`content_oid=sha256(raw)`、`object_oid=key_oid`；同 oid 同字节 dedup / 异字节 E-230 | 已证 | `storage.py:284-301,305-350,657-703`；L4 前轮 contract 独立对拍；本轮 timeline 通过（未重跑 contract） |
| 12 | CRC-32C slicing-by-8（`hash.py`/`journal.py`）；Journal 仅命中 `_by_key` 才计算幂等哈希 | 已证 | `hash.py:18-71`；`journal.py:35-71,356-408`；L4 前轮对拍 0 mismatch（本轮未重跑） |
| 13 | 节点 LRU 默认 **16384**（`CUI_TREE_NODE_CACHE`，0=off），命中仍校验 `expected_types` | 已证 | `tree.py:50,103-113,363-395`；独立 `node_cache_default_16384=true` |
| 14 | 根/vector 格式版本：v1=1、v2=2、v3=3；`SHARD_STRUCT_VERSION_COMPACT=2` | 已证 | `nodes.py:19-40`；独立 `markers={2,3}`、`v3_marker_is_3=true`、`compact_struct_marker_is_2=true` |

---

## 5. 对抗与门控（独立执行）

| 注入 / 门控 | 期望 | 独立结果 | 判读 |
|---|---|---|---|
| 篡改 ShardVector（1 字节） | verify 红 + get/proof 显式失败 | `tamper_vector_verify_red=true`；get=`CUI-E-218`；proof=`CUI-E-218` | 已证（显式） |
| 篡改 Leaf（1 字节） | verify 红 + get 显式失败 | `tamper_leaf_verify_red=true`；get=`CUI-E-218` | 已证（显式） |
| 篡改 proof（1 字节） | `proof_verify.ok=false` | `proof_tamper_rejected=true`；错 path / 错 entry 也 false；`proof_detector_discriminates=true` | 已证 |
| 删除 internal 节点 | verify `missing` 红 + get 显式 | `delete_node_verify_red=true`（missing 列出）；get=`CUI-E-202` | 已证 |
| 删除 ShardVector | verify 红 + get 显式 | `delete_vector_verify_red=true`；get=`CUI-E-202` | 已证 |
| 删除 Leaf | verify `missing` 红 + proof 显式 | `delete_leaf_verify_red=true`；proof=`CUI-E-202` | 已证 |
| GC 控制臂（完整 CAS） | 不 abort、不误删 | `aborted=false`、`tombstoned=[]`、`swept=[]`、`marked=7` | 已证 |
| GC 注入臂（删可达 internal） | `CUI-E-226` abort、不误删 | `aborted=true`、`code=CUI-E-226`、`tombstoned=[]`、`swept=[]`；`gc_detector_discriminates=true` | 已证 |
| shallow flag 默认（环境未设） | **off**、默认 v3 HAMT | `_shallow_bucket_enabled()=false`；64 同 shard 树 `bucket=0`、`internal>0`、verify ok | 已证 |
| shallow flag 显式开 | 生效、bucket 任意 depth | `CUI_TREE_SHALLOW_BUCKET=1` → bucket=1、`depth=1`、verify ok | 已证 |
| CollisionBucket depth | 0..13 接受；14 拒绝 | depth0 accepted；depth14 → `CUI-E-220` | 已证 |

**器械自检**：tree 探针 55 项 checks 全 true；`gc_control.marked=7`、`v3_descriptor_count=56`、`v3_vector_256_leaves=true`、`pair_proof.base=1` —— 观测动作确实发生（非 0 命中/非恒真）。

---

## 6. 写面与未改核对

| 对象 | 证据 | 四值 |
|---|---|---|
| 4 个 f38 测试文件 | mtime `2026-11-04/05`（早于 WP-09 产品编辑 11-14 04:12+ / 11-15 18:01+）；f38 原文 `103 passed, 37 subtests passed in 12.98s` | **已证未由 WP-09 写** |
| 测试文件 sha256 | `test_cui_core e2b8a397…`、`test_cui_root 8c24fd15…`、`test_cui_adapters 2277a6d8…`、`test_cui_anti_disaster 6d0b64e8…` | 已记录 |
| `cui/api.py` | mtime `2026-11-13 13:18:56`（早于 WP-09）；sha256 `f8d369ab…` | **已证未由 WP-09 写** |
| HTM1 | `test_reports/f37/drift/anchor-discovery/exp3/adapters/htm1.py` mtime `2026-11-13 01:53:34`；sha256 `b933960a…` | **已证未由 WP-09 写** |
| `public/**` | 文件 mtime 最大 `2026-11-14 00:12:59`（anchor CHANGELOG）/ `00:07:12`（shard_manifest 等），**早于** WP-09 编辑（11-14 04:12+ / 11-15 18:01+）；`public/schema/anchor/CHANGELOG.md` 将 11-13/11-14 落位归因 **f37 WP-01（s0601，人类批准）** 与 WP6，不是 WP-09 | **倾向已证（mtime + CHANGELOG 归因）**；全文件内容 diff 无 git 基线 → **当前不可判定** |
| git 基线 | `git status --porcelain -- tests api.py public` → 三者均为 `??`（untracked） | **无 git 基线**（不据此判改/未改） |
| 本叶写面 | 仅 `verify/probe_independent_v3.py` + `verify/runs/20261115T102336Z_FINAL_V3/**` + 本报告 | 自证 |

产品文件 mtime（与任务给定一致）：`tree.py 2026-11-15 18:09:34`、`nodes.py 18:01:20`、`checkpoint.py 18:09:43`；L2 文件 `11-14 04:12–05:17`；`api.py 11-13 13:18:56`。sha256：`tree 8018b75d…`、`nodes b44ea086…`、`checkpoint d754355b…`。

---

## 7. 对 L3 / L1 证据的审查（不采信自述）

| 审查点 | 结果 |
|---|---|
| L3 v3b 是否把红写成绿 | **否**。`delta_f_v3` 原始 stdout `status=RED`、`median_ms=68.5952`、`failed_checks=[f_median_le_50ms]`、`machinery_ok=true`；报告未称达标 |
| L3 depth0 红是否测试 bug | **否**。`machinery_ok=true`、`error_code=null`、`no_204=true`；唯一失败 `f_median_le_50ms`；`nonzero_exit:1` 是探针 RED 设计 |
| L3 final_v3 tree 红 | **测试 bug（D-T1）**：旧断言 `hamt_depth==level_count`，depth0 后应为 `base=hamt_depth-level_count∈{0,1}`；产品 verifier 已正确；修正后 final_v3b + 本轮 A2 均 GREEN |
| L3 final_v3 legacy TIMEOUT | **探针器械成本**（legacy 每轮全树 verify ~110k 节点），不是产品红；本轮 A2 以「legacy 仅末轮 observe」独立跑出 145.28ms RED，未超墙 |
| L3 f38 原文 | `103 passed, 37 subtests passed`；本轮独立重跑同结果（12.98s） |
| L3 tree 契约（修正后） | 本轮 A2 独立跑 `wp09_tree_contract.py`：`17/17` checks true、`proof_depths compact=[2,2,2]`、`legacy=[13,13,13]`、`status=GREEN` |
| L3 是否改测试/阈值 | 未见；4 个测试 mtime 11-04/05；探针阈值仍 50ms、f38 期望 103/37；本轮未改任何产品/测试 |
| L1 microbench | 未作为本轮判据；消融由本轮独立 legacy 运行（145.28ms）建立；L1 数字未采信 |

---

## 8. WP-09 是否可关闭 / 裁决选项（不自行放宽）

**不可关闭（`can_close_wp09=false`）**。字面 Δ100 compact 独立中位 **73.5896ms**（A2）/ **68.5952ms**（L3 v3b），门槛 **50ms**；差距 **+23.59ms** / **+18.60ms**。即使只看 checkpoint 段，本轮 **42.35–56.96ms** 也不是稳定 ≤50ms（L3 v3b 41.70–59.29ms）。

可选路径（交 GL-A / GN-004 / 人类裁决；本叶不选、不放宽）：

1. **性能归因先行**：先做同机同轮 pre-depth0/v3 A/B（需临时回退或加内部 flag）与 checkpoint 分段 profile，判定「负载噪声 vs v3 vector/descriptor/merkle 开销 vs commit/fsync 瓶颈」；若瓶颈在 commit/fsync，继续减节点写的收益有限。
2. **几何/格式级**：batch node pack / 合并 shard 节点写 / 减少 shard 数 / depth-jump radix；触及 root 几何/格式/兼容，需 s0601 + 人类。
3. **契约级**：接受 checkpoint-only / 暖态口径（但本轮 checkpoint 42.35–56.96ms 仍可能 >50）；或重基线 50ms（需人类显式授权并回写变更档）。
4. **维持红**：WP-09 保持未闭合；WP-02 持久化口径闭合不受影响。

不建议：把 F 写成 P、删/放宽判据、改测试、无标定窗口、把 `nonzero_exit:1` 当测试 bug。

---

## 9. 四值汇总与残差

**已证**：depth0 阈值为产品红且器械成立；legacy 消融 RED（145.28ms）；P≤50（32.03ms）；baseline 4.24s + 读回 10000×3；崩溃恢复 0 丢失/非静默/integrity ok；tree 契约 55/55 + L3 17/17；f38 103+37；v3 descriptor/无 ShardRoot/depth0 base1/shallow 默认 off/CollisionBucket 0..13/proof base 0/1/verify/GC/entries 代码事实；篡改 vector/leaf/proof、删 node/vector/leaf 显式失败；测试/api/HTM1 未由 WP-09 写。

**证伪**：1e4 Δ100 compact ≤50ms（独立 73.5896ms；L3 v3b 68.5952ms；区间 62.61–90.12 / 51.6–59.3）；WP-09 可关闭。

**当前不可判定**：
1. `public/**` 全文件内容 diff（无 git 基线；mtime+CHANGELOG 仅支持「非 WP-09」倾向）；
2. 「v3/depth0 是否引入真实性能回退」的根因（无同机同轮 pre-depth0 对照；ingest/P/baseline 同步升高提示负载）；
3. 无噪声基准的绝对 Δ100（本轮机器负载显著高于 pre-depth0 轮）。

**BLOCKED**：无（A2/B 均 heavy lock PASS；PILOT2 轻量；首版 A 为器械缺陷自弃，不属 BLOCKED）。

**残差 / 测试缺陷（如实登记）**：
1. A 首跑 M2 把 `_written_nodes` 当累计计数器（实际每次 checkpoint 重置）→ 负值/UNDECIDABLE；已修为取 checkpoint 后计数，阈值与断言未改。
2. PILOT 首跑 tree 的 GC 控制臂误用被后续 apply 污染的 CAS、篡改错误码白名单过窄；已修为独立控制臂 CAS + 任意 `CUI-E-*` 显式码；非产品红。
3. L3 final_v3 tree 红为陈旧 oracle（`d==lc`），已由修正 probe + 本轮独立 tree 证伪。
4. 本轮语料前缀与 L3 不同（`docs/l4v3wp09` vs `docs/baseline`），written 313 vs 304；不影响阈值判定。
5. 未做旧库跨版本长期升级形态（未触达 shard 仍 v1/v2）的一次性转换验证；GROUP_CONTRACT §6 已声明不承诺一次性 compact。
6. 未重跑 vector contract（按任务约定）与 1e6（按任务约定）。

---

## 10. 证据索引

```
verify/
  VERIFY_REPORT_V3.md                         # 本报告
  probe_independent_v3.py                     # 本轮自写独立探针（公开 API + RootTree 契约 + v3/depth0/shallow 门控）
  runs/20261115T102336Z_FINAL_V3/
    PILOT/    (20261115T102336Z_7852)         # 保留：首版 tree 器械缺陷（非证据）
    PILOT2/   (20261115T102403Z_17048)        # codefacts_v3 / tree_contract_v3
    A/        (20261115T102416Z_31184)        # 保留：M2 器械缺陷（非证据）
    A2/       (20261115T102521Z_22664)        # delta_f_compact_v3 / delta_f_legacy_red_v3 / tree_contract_l3_v3
    B/        (20261115T102624Z_5808)         # persistence / crash / baseline / f38
```

关键原始字段：

- compact：`A2/delta_f_compact_v3/stdout.log` → `median_ms=73.5896`、`samples_ms=[90.1155,68.5405,78.8608,77.8573,62.6099,69.3218]`、`written_nodes=313`、`machinery` 全 true。
- legacy：`A2/delta_f_legacy_red_v3/stdout.log` → `median_ms=145.2791`、`ablation_red_established=true`、`written_nodes=1368`。
- P：`B/delta_persistence_v3/stdout.log` → `median_ms=32.0345`、`p_median_le_50ms=true`。
- crash：`B/crash_green_v3/stdout.log` → `integrity_check=ok`、`journal_events=1000`、`reopen.tree_entries=1000`、`last_seq=1`、`root_matches=true`。
- baseline：`B/baseline_1e4_v3/stdout.log` → `elapsed_s=4.2377`、`reopen` 10000/10000/10000、`tamper.attach_error=CUI-E-302`、`max_frame_bytes=360746`。
- f38：`B/f38_regression_v3/stdout.log` → `103 passed, 37 subtests passed in 12.98s`。
- tree（自写）：`PILOT2/tree_contract_v3/stdout.log` → `55/55` checks true、`pair_proof.base=1`、`v3_descriptor_count=56`、`v3_descriptor_versions=[1,2]`、`shallow_bucket_depth=1`。
- tree（L3 修正）：`A2/tree_contract_l3_v3/stdout.log` → `17/17` true、`proof_depths compact=[2,2,2]`、`legacy=[13,13,13]`。
- codefacts：`PILOT2/codefacts_v3/stdout.log` → `27/27` true、`markers={SHARD_STRUCT_VERSION_COMPACT:2, SHARD_TREE_FORMAT_VERSION_VECTOR:2, SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS:3}`。
- depth0：`evidence/runs/20261115_wp09_depth0_delta/delta_f_depth0_compact/stdout.log` → `status=RED`、`median_ms=69.0628`、`machinery_ok=true`、`written_nodes=385`。
- v3b：`evidence/runs/20261115_wp09_final_v3b/delta_f_v3/stdout.log` → `status=RED`、`median_ms=68.5952`、`written_nodes=304`。

---

## 11. 交接（三段）

- **(1) 工程过程**：读组契约/结果/收口 → 读 depth0/final_v3/final_v3b 原始证据 → 读产品代码（tree/nodes/checkpoint/runtime/storage/hash/journal）→ 自写 `probe_independent_v3.py` → F40 PILOT/PILOT2（器械自检）→ heavy lock A/A2（Δ100 compact/legacy + L3 tree）→ heavy lock B（P/crash/baseline/f38）→ 复算/对照/写面核对。
- **(2) 交接状态**：**未闭合**；Δ100 compact 独立中位 **73.5896ms > 50ms**（L3 v3b 68.5952ms 同向），`can_close_wp09=false`。唯一「当前不可判定」= `public/**` 内容 diff（无 git 基线）与 v3/depth0 性能回退归因（无同轮 A/B）。无 BLOCKED；未嵌套 subagent。
- **(3) 最终结果**：见 §0 结论表与 §8 裁决选项。下一步 = GL-A / GN-004 / 人类在 §8 四条路径中裁决；任何改门槛/几何/格式必须先授权并留痕。**本叶不宣称 WP-09 闭合。**
