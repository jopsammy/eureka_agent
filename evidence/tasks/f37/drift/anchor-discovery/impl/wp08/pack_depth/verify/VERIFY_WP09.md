# VERIFY-WP09：`_pack_chain_depth` O(1) 独立核验（补完叶 Leaf-V2）

> 角色：GL-C / WP-09 独立核验补完叶（Leaf-V2）。**只报测量事实与一致性，不判产品 PASS/FAIL、不宣称闭合。**
> 复用已落盘 harness 与既有证据；仅补跑缺失 case。未改产品、未改 `verify/independent_pack_depth.py`。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40，`--approved-overrun --approval-ref GL_C_WP09_VERIFY2`，case 120s / whole 300s，子进程 `CREATE_NO_WINDOW`，harness 代码级 deadline 100s）。

---

## 0. 结论先行（仅测量口径）

| 问题 | 测量结论 | 状态 |
|---|---|---|
| 数字是否可复现 | 是。PACK_DEFAULT 四次独立 median：**38.9494 / 43.6423 / 43.5048 / 41.4107 ms**，同一 harness、同一 1e4/Δ100/6 轮口径 | 一致 |
| 是否 ≤50 ms | **四次全部 ≤50**；最差 43.6423，余量 **6.3577 ms**（占 50ms 预算 12.7%） | ≤50 |
| 方差 | median 极差 **4.6929 ms**，样本标准差 2.2026 ms（均值 41.8768）；单次运行在低端，多次在 41.4–43.6 | 可复现 |
| O(1) 计数 | 缓存开：每 checkpoint `depth_calls=2`、chain 内 `_get_node_bytes`/`cbor.loads` **均 0**；200 次探针亦 0。缓存关：200 次探针 1000 次 cbor/get（head 深 5） | 成立 |
| 红先证 | `CACHE_OFF` 两个 rep median **75.2507 / 73.4947 ms**，均 **>50**；逐轮 `cbor_in_depth = 1..6` 随链深增长（真实整链走） | 复现红 |
| 正确性 | 现行 harness 下 **4/4 次 `all_ok=true`**（on/off/oracle 深度逐值相等、restart、proof、编码序列、compaction、v3 fallback） | 一致 |
| V3 对照 | pack 关闭时 median **56.925 ms > 50**，`depth_calls=0`（不经过本缓存） | **未归因**（见 §7 残差，scope 问题） |
| UNDECIDABLE | 本次补跑无 UNDECIDABLE/TIMEOUT/STALL；1 次参数门 BLOCKED（未 spawn，见 §6） | 无 |

---

## 1. 代码事实（只读复核）

文件：`D:\eureka_agent\modules\模块14_崔判官系统\cui\root\tree.py`

| 位置 | 事实 |
|---|---|
| `tree.py:163-180` | `_pack_depth_cache_enabled()`：`CUI_TREE_PACK_DEPTH_CACHE` 默认开；`0/legacy/false/off/no` 恢复历史 O(chain) 走链且不读写 memo |
| `tree.py:316` | `RootTree.__init__`：`self._pack_depths: OrderedDict[str,int]`（per-instance，LRU 上限 8192） |
| `tree.py:486-499` | `_write_pack()`：仅缓存开启时 `prev_depth = _pack_chain_depth(prev_pack)` 并登记 `+1` |
| `tree.py:501-510` | `_remember_pack_depth()`：写入 + `move_to_end`；超限 `popitem(last=False)` |
| `tree.py:512-557` | `_pack_chain_depth()`：命中 memo 即 O(1) 返回；冷走一次并回填整链 |
| `tree.py:594-605` | `_rebuild_pack()`（compaction，prev-less）：新包 depth=1 |
| `tree.py:693-725` | `_load_pack()`：递归时逐层登记 depth（restart 一次填满） |
| `tree.py:1954` | checkpoint 的 retention 闸门 `_pack_chain_depth(old_head)+1 > max_chain`；old_head 已由 `_write_pack` 登记 → 命中即 O(1) |

编码路径 `_encode_pack_bytes` 未动；depth 只活在内层内存查询路径，不进入 pack 字节 / root hash。

## 2. O(1) 计数（o1，复用既有证据）

证据：`evidence/o1_PACK_DEFAULT_30256.json`（`all_ok=true`）。

- 基线 checkpoint：`depth_calls=1`（首包，depth 0），`cbor_in_depth=0`、`get_in_depth=0`、`write_pack_calls=1`。
- 12 个 checkpoint（缓存开）：每轮 `depth_calls=2`、`depth_returns=[k,k]`、`get_in_depth=0`、`cbor_in_depth=0`；链深逐轮 1→2→…→8，第 7 轮 compaction（`rebuild_calls=1`、`depth_calls=1`、`depth_returns=[8]`，该轮 checkpoint 801.47 ms 为 compaction O(n) 既有成本），第 8 轮起重新 1→2→3。
- 同实例微探针（200 次 `pack_chain_depth(head)`，head 深 5）：
  - cache on：`cbor_in_depth=0`、`get_in_depth=0`，`0.000438 s`；
  - cache off：`cbor_in_depth=1000`、`get_in_depth=1000`，`6.322382 s`（200×5）。
- **计数确挂在 `_pack_chain_depth` 内**：`Instrument._depth` 用 `_active` 包裹真实 `_pack_chain_depth`；`_get_node_bytes`/`cbor.loads` 仅在 `_active>0` 时计 in-depth（harness Instrument；产品读路径 `tree.py:543-544`）。同一器械在 cache off 下能报非零 → **计数非恒零（区分力成立，防器械假绿）**。
- median 轮次独立印证：缓存开每轮 `depth_calls=2`、`cbor_in_depth=0`（见 `evidence_f40/wp09_median_default_r3/raw/median_PACK_DEFAULT_15388.json`）。

## 3. median（1e4 / Δ100 / 6 轮；阈值 50 ms）

| 来源 | rep | median_ms | min | max | baseline_s | RSS MB | machinery |
|---|---|---|---|---|---|---|---|
| 既有 `median_PACK_DEFAULT_17956.json` | 0 | **38.9494** | 36.0544 | 73.9995 | 3.253 | 110.9 | M1–M4 全过 |
| 新 `wp09_median_default_r3` | 0 | **43.6423** | 37.6717 | 83.8014 | 3.481 | 111.2 | M1–M4 全过 |
| 同上 | 1 | **43.5048** | 40.4005 | 80.5382 | 3.9706 | 133.9 | M1–M4 全过 |
| 同上 | 2 | **41.4107** | 38.7155 | 73.2459 | 3.7412 | 122.7 | M1–M4 全过 |

- 汇总：均值 41.8768，median-of-medians 42.4578，极差 4.6929，样本标准差 2.2026，最差余量 6.3577 ms；`all_machinery_ok=true`（M1 processed/journal Δ=100、M2 entries=10000、M3 verify.ok、M4 baseline seq>0）。
- 逐轮 `elapsed/ingest/checkpoint/chain_depth/cbor_in_depth` 全量见 raw JSON（上表来源文件）；新 3 rep 的逐轮 `cbor_in_depth` 均为 0，chain 1→6，`depth_calls=2`。

## 4. 正确性（现行 harness）

现行 harness 下共 4 次为有效样本：既有 `evidence/correctness_PACK_DEFAULT_30148.json` + 新补 `evidence_f40/wp09_correctness_r3/raw/correctness_PACK_DEFAULT_{22720,2568,4716}.json`。

**4/4 `all_ok=true`**，逐项：

- `depth_on_off_oracle_equal=true`：10 轮 depth 序列 `2,3,4,5,6,7,8,1,2,3`，每轮 **cache-on = cache-off = 独立 CAS 走链 oracle**（不走 tree memo）。
- `final_depth_oracle.equal=true`；`restart.equal=true`（新实例 `entries()` 后 memo 3 项，head depth=3=oracle）；`proof.ok=true`。
- `encoding_sequence_equal=true`：cache on/off 两次 fresh run 的 `pack_oids / root_oid / root_hash / entries` 逐项相同。
- `compaction`：`chain_before=3 → chain_after=1`，独立 oracle=1，entries 前后相等，前后 verify.ok；`ok=true`。
- `v3_fallback`：`node_pack_oids` 空、entries=1000、verify.ok=true、`pack_chain_depth(None)=0`；`ok=true`。

## 5. V3 对照（pack 关闭）

`--case V3`（`CUI_TREE_NODE_PACK=0`）：median **56.925 ms**（min 52.608 / max 62.0648），`all_le_50=false`，machinery 全过，RSS 108.7 MB；每轮 `depth_calls=0`、`cbor_in_depth=0`、`chain_depth=0`。

**事实**：V3 布局不经过 `_pack_chain_depth`，但整体 checkpoint elapsed 已 >50 ms。本叶不据此判产品红/绿；50ms 预算是否覆盖 v3 布局属 scope 问题（见 §7）。

## 6. 红先证（CACHE_OFF）

`--case CACHE_OFF`（`CUI_TREE_PACK_DEPTH_CACHE=0`）2 rep：

| rep | median_ms | min | max | baseline_s | RSS MB | 逐轮 cbor_in_depth |
|---|---|---|---|---|---|---|
| 0 | **75.2507** | 68.4013 | 121.1223 | 3.5045 | 110.5 | 1,2,3,4,5,6 |
| 1 | **73.4947** | 71.2437 | 114.032 | 3.7637 | 134.0 | 1,2,3,4,5,6 |

两 rep 均 **>50**（复现红），相对缓存开均值 **+32.4959 ms**。逐轮 `cbor_in_depth` 随链深 1→6 增长，证明关闭态确实整链回源（`depth_calls=1`/轮，即仅 checkpoint 闸门那一次；`_write_pack` 的登记被关闭态跳过）。

## 7. 回归（未重跑，只读引用）

本叶**未重跑**回归套件（不在写面/任务范围）。来源 = `..\fix\LEAF_F_REPORT.md` §5（前序修复叶自测，非本叶独立复核）：

- `tests/test_cui_root.py` rc=0（0.861s）
- `tests/test_cui_storage_native.py` rc=0（0.556s）
- f38 定向 pytest：`test_cui_core.py` + `test_cui_root.py` + `test_cui_adapters.py` + `test_cui_anti_disaster.py` rc=0（4.47s），**103 passed, 37 subtests passed**

## 8. 测试缺陷 / D-T

| 类别 | 事实 | 处理 |
|---|---|---|
| **D-T2（器械/stale）** | `evidence/correctness_PACK_DEFAULT_12184.json` `all_ok=false`（compaction `chain_after_oracle=3` 恰等于 `chain_before`，v3 ok=false）；harness mtime `10:09:10` **晚于**该 JSON `10:08:37` | 判为旧版器械证据；现行 harness 4/4 通过。保留原文件不删；存储库无 git commit，无法复核旧版内容 |
| **D-T4（暖机）** | 每 rep 第 0 轮偏高（PACK_DEFAULT 73–84 ms；CACHE_OFF 114–121 ms） | 仅取 6 轮中位数；不用单轮判红/绿 |
| **D-T4（单次 vs 多次）** | 单次 38.9494 落在低端，3 次 41.41–43.64；极差 4.69 ms | 方差已量化；不改变 ≤50 结论 |
| **D-T3（对照语义）** | V3 57 ms >50 且 `depth_calls=0` | 记为 scope 未归因，不写成产品红 |
| **D-T1（oracle 活性）** | o1 计数在 cache off 下非零（1000/200 calls） | 证明缓存开 0 是真 0，非死计数器 |
| **D-T5（证据管理）** | 首次参数门 BLOCKED 的 summary 被同目录后续 PASS 覆盖 | 仅保留过程记录于 `independent_result.json`，不作产品证据 |
| **F40 参数门** | 首次未带 `--approved-overrun`：`whole_timeout_s=300>120` → `BLOCKED(approval_required)`，exit 2，未 spawn | 带审批引用复跑；审批门行为符合 F40 |

## 9. 残差

1. **V3 >50 未归因**：v3 布局 checkpoint ~57 ms，与本缓存无关；50ms 判据是否覆盖 v3 需主线程/产品侧裁定（本叶不裁）。
2. **compaction O(n)**：o1 第 7 轮 checkpoint 801 ms（既有 WP-08 retention 成本）；median 口径 max_chain=6 不触发 compaction，不影响 1e4 median。
3. **correctness 旧 JSON**：`12184` 保留为 D-T 证据，未删除、未改写。
4. **回归未重跑**：仅引用 LEAF_F_REPORT，属二手证据。
5. **范围**：1e4；未跑 1e6 / dev / live / 模型；不主张 L5、不主张产品闭合。
6. **case 名映射**：任务别名 `V3_CONTROL`→harness `--case V3`；`CACHE_OFF_RED`→harness `--case CACHE_OFF`；未改 harness。

## 10. 本次实际写入路径

- `verify\evidence_f40\wp09_median_default_r3\**`（adapter 六件套 + `raw\median_PACK_DEFAULT_15388.json`）
- `verify\evidence_f40\wp09_v3_control_r1\**`（+ `raw\median_V3_6200.json`）
- `verify\evidence_f40\wp09_cache_off_red_r2\**`（+ `raw\median_CACHE_OFF_30620.json`）
- `verify\evidence_f40\wp09_correctness_r3\**`（3 case 六件套 + 3 raw correctness JSON）
- `verify\independent_result.json`
- `verify\VERIFY_WP09.md`

未写：产品、harness、`landing/GL_A/WP09/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点。
