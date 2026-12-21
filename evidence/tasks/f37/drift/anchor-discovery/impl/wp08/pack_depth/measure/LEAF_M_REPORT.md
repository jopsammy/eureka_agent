# LEAF-M 报告：WP-09 pack 默认 6 轮 median + v3 对照 + cache-off 红先证（重测）

> 角色：GL-C / WP-09 重测叶（Leaf-M）。**只做测量**：用冻结的 WP-09 benchmark（只读）重跑三 case，
> 经 F40 唯一入口落证据。**不做独立核验、不改产品、不判产品 PASS/FAIL、不宣称闭合。**
> 下文为可复算的测量事实；probe 退出码 1（>50ms 或器械失败）按测量结果如实记录。
> 未跑 1e6 / dev / live；未写 `landing/GL_A/WP09/**`；未改 `tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。

## 0. 方法（只读 benchmark + wrapper + F40 + 重活锁）

- **冻结 benchmark（只读）**：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_delta_f.py` + `common.py`。
  判据沿用冻结值：1e4 基线 + 100 change + 单 checkpoint，**6 轮 median ≤ 50ms**；`--mode compact`。
- **Wrapper**：`measure/measure_pack_depth.py`。在 `runpy.run_path(<abs wp09_delta_f.py>)` **之前**落定 env，
  由 probe 自身输出单行 JSON（被 F40 重定向到 `stdout.log`）。wrapper 不改 probe、不改 50ms 门、不改 6 轮/器械。
- **F40 唯一入口**：`test_reports/_harness/test_entry_adapter.py`，参数
  `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP09_PACK" --cwd measure/_tmp`。
- **重活锁**：三 case 均经 `test_reports/_harness/heavy_case_lock.py run --owner GL-C-WP09-MEASURE --timeout 300 -- python ...adapter...`；
  每 case `finally` 由锁/适配器释放；锁门通过（preflight PASS），无并发重活。
- **无窗**：F40 `--no-window`（默认 `CREATE_NO_WINDOW`），`orphans=[]`（三 case 均无残留进程）。
- **ingest / checkpoint 拆分**：probe 的 `rounds_detail` 已逐轮给出 `ingest_ms`（ingest(100)）与 `checkpoint_ms`，
  **无需 side-measurement**；下表直接取 probe facts。

三 case env（wrapper 已落定，stderr `WRAPPER_CASE` 逐 case 留证）：

| case | `CUI_TREE_NODE_PACK` | `CUI_TREE_PACK_DEPTH_CACHE` | `--mode` |
|---|---|---|---|
| PACK_DEFAULT | 未设（默认 on） | 未设（默认 on） | compact |
| V3_CONTROL | `0`（v3 逐节点） | 未设（默认 on） | compact |
| CACHE_OFF_RED | 未设（默认 on） | `0`（旧 O(chain)） | compact |

## 1. 三 case median 与 6 轮逐值

单位 ms；median 为 probe 冻结口径（偶数取中间两值均值）。

| case | probe status | **median(ms)** | median_of_repeats(ms) | min | max | 是否 ≤50 |
|---|---|---:|---:|---:|---:|---|
| **PACK_DEFAULT** | `GREEN` | **49.6005** | 45.1484 | 44.376 | 623.6655 | **是（49.6005 ≤ 50）** |
| **V3_CONTROL** | `RED` | **71.0707** | 68.9721 | 61.7299 | 76.2709 | 否 |
| **CACHE_OFF_RED** | `RED` | **87.5037** | 84.7317 | 67.3493 | 96.7315 | 否（红先证复现 >50） |

6 轮逐值（round0..round5，ms）：

| case | r0 | r1 | r2 | r3 | r4 | r5 |
|---|---:|---:|---:|---:|---:|---:|
| PACK_DEFAULT | 54.0525 | 44.3760 | 44.9847 | 45.1484 | **623.6655** | 60.9331 |
| V3_CONTROL | 73.1694 | 62.5724 | 73.6332 | 61.7299 | 76.2709 | 68.9721 |
| CACHE_OFF_RED | 90.4224 | 67.6910 | 67.3493 | 84.7317 | 90.2756 | 96.7315 |

> PACK_DEFAULT r4 = 623.67ms：该轮触发 pack chain 压缩（`_rebuild_pack`，prev-less 全量重写），
> checkpoint 537.32ms；属 WP-08 retention 的既有 O(n) compaction 代价（LEAF-F 残留 1）。
> 6 轮 median 因偶数取中间两值（44.98/54.05 区间变为 45.1484+54.0525 平均）为 **49.6005**，仍在 50ms 门内，但**余量仅 ~0.4ms**。

## 2. ingest / checkpoint 拆分 + written_nodes + RSS

| case | round | ingest_ms | checkpoint_ms | elapsed_ms | written_nodes | processed | journal_delta | entries | verify_ok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| PACK_DEFAULT | 0 | 23.9953 | 30.0572 | 54.0525 | 305 | 100 | 100 | 10000 | true |
| PACK_DEFAULT | 1 | 23.1721 | 21.2039 | 44.3760 | 305 | 100 | 100 | 10000 | true |
| PACK_DEFAULT | 2 | 24.7062 | 20.2785 | 44.9847 | 305 | 100 | 100 | 10000 | true |
| PACK_DEFAULT | 3 | 23.3463 | 21.8021 | 45.1484 | 305 | 100 | 100 | 10000 | true |
| PACK_DEFAULT | 4 | 86.3417 | **537.3238** | **623.6655** | 305 | 100 | 100 | 10000 | true |
| PACK_DEFAULT | 5 | 28.3108 | 32.6223 | 60.9331 | 305 | 100 | 100 | 10000 | true |
| V3_CONTROL | 0 | 29.1527 | 44.0167 | 73.1694 | 304 | 100 | 100 | 10000 | true |
| V3_CONTROL | 1 | 25.3470 | 37.2254 | 62.5724 | 304 | 100 | 100 | 10000 | true |
| V3_CONTROL | 2 | 29.6099 | 44.0233 | 73.6332 | 304 | 100 | 100 | 10000 | true |
| V3_CONTROL | 3 | 24.9150 | 36.8149 | 61.7299 | 304 | 100 | 100 | 10000 | true |
| V3_CONTROL | 4 | 30.6809 | 45.5900 | 76.2709 | 304 | 100 | 100 | 10000 | true |
| V3_CONTROL | 5 | 20.8294 | 48.1427 | 68.9721 | 304 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 0 | 21.6672 | 68.7552 | 90.4224 | 305 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 1 | 19.8070 | 47.8840 | 67.6910 | 305 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 2 | 18.0242 | 49.3251 | 67.3493 | 305 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 3 | 27.6183 | 57.1134 | 84.7317 | 305 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 4 | 25.2505 | 65.0251 | 90.2756 | 305 | 100 | 100 | 10000 | true |
| CACHE_OFF_RED | 5 | 23.4164 | 73.3151 | 96.7315 | 305 | 100 | 100 | 10000 | true |

汇总：

| case | baseline_s | baseline written_nodes | baseline entries/verify | probe RSS(MB) | adapter child RSS max(MB) | adapter avail_min(MB) |
|---|---:|---:|---|---:|---:|---:|
| PACK_DEFAULT | 3.4022 | 12585 | 10000 / true | 110.1 | 188.879 | 7550.3 |
| V3_CONTROL | 4.4767 | 12584 | 10000 / true | 106.6 | 186.828 | 7146.5 |
| CACHE_OFF_RED | 3.8924 | 12585 | 10000 / true | 109.7 | 191.871 | 7879.8 |

> 所有 case 的 probe RSS 均 <1GB；`avail` 全程 ≥6144MB；F40 `resources.blocked_reason=null`。
> `written_nodes` = 各轮 checkpoint 后真实 `RootTree._written_nodes`（每轮 304–305；基线 12585）。

## 3. 器械 M1–M4（probe 自检，先于结论）

| machinery | PACK_DEFAULT | V3_CONTROL | CACHE_OFF_RED |
|---|---|---|---|
| M1_processed_eq_100 | true | true | true |
| M1_journal_delta_eq_100 | true | true | true |
| M2_written_nodes_positive | true | true | true |
| M3_root_entries_consistent | true | true | true |
| M4_baseline_checkpoint_published | true | true | true |
| **machinery_ok** | **true** | **true** | **true** |

> 所有 case `processed=100`、`journal_event_delta=100`、`entries=10000`、`verify_ok=true`、`checkpoint_seq>0`。
> 器械成立 ⇒ 三 case 的 GREEN/RED 均为**可判定的产品测量结果**（非当前不可判定）。

## 4. 结论口径（只报测量，不判产品 PASS/FAIL）

1. **PACK_DEFAULT 是否 ≤50ms**：**是**，median = **49.6005ms** ≤ 50ms（probe status=`GREEN`）。
   注意：余量仅 ~0.4ms，且第 5 轮（r4）的 compaction 单轮 623.67ms 未进入 median 中间两值；median 稳定性对轮序/压缩触发位置敏感。
2. **CACHE_OFF 红先证是否复现 >50ms**：**是**，median = **87.5037ms** > 50ms（probe status=`RED`）。
   即 `CUI_TREE_PACK_DEPTH_CACHE=0` 回到旧 O(chain) 行为时复现劣化，红先证成立。
3. **V3 对照**：median = **71.0707ms**（`CUI_TREE_NODE_PACK=0`，probe status=`RED`），显著高于 PACK_DEFAULT 的 49.6005ms。
4. **器械 M1–M4**：三 case 全 true，测量结论建立在器械成立之上。
5. 本报告**不判产品 PASS/FAIL、不宣称闭合**；是否需要独立复核 / 是否满足最终验收，归上级与独立核验。

## 5. F40 六值状态与证据路径

| case | F40 case status（六值） | exit_code | wall_actual(s) / limit | wall_violation | counts |
|---|---|---:|---|---|---|
| PACK_DEFAULT | **PASS** | 0 | 15.627 / 120 | false | PASS=1，其余 0 |
| V3_CONTROL | **FAIL**（probe 退出码 1 = RED 测量结果，非适配器故障） | 1 | 14.936 / 120 | false | FAIL=1，其余 0 |
| CACHE_OFF_RED | **FAIL**（同上，RED 测量结果） | 1 | 11.308 / 120 | false | FAIL=1，其余 0 |

> 六值口径：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`/`STALL`/`TIMEOUT`。两 case 的 `FAIL` 来自**被测 probe 自身 >50ms 的 RED 退出码**，
> 属测量结果（wrapper 原样透传 probe 退出码），不是 F40 时间墙/器械失败；`wall_violation=false`、`orphans=[]`。
> 三道重活锁 run 均 `status=PASS`（`test_reports/_harness/heavy_case_last_run.json` 逐次覆盖，最后一条 elapsed_s=16.302）。

证据目录（每 case 完整证据契约：`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json` + 聚合 `summary.json`/`adapter.log`）：

- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\pack_depth\measure\evidence_f40\PACK_DEFAULT\`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\pack_depth\measure\evidence_f40\V3_CONTROL\`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\pack_depth\measure\evidence_f40\CACHE_OFF_RED\`

## 6. 实际写过路径（叶子写面内）

- `impl\wp08\pack_depth\measure\measure_pack_depth.py`（wrapper，新增）
- `impl\wp08\pack_depth\measure\_tmp\`（F40 `--cwd` 空目录）
- `impl\wp08\pack_depth\measure\evidence_f40\{PACK_DEFAULT,V3_CONTROL,CACHE_OFF_RED}\**`（F40 证据）
- `impl\wp08\pack_depth\measure\LEAF_M_REPORT.md`（本报告）

未写：产品代码、`landing/GL_A/WP09/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、`current-note.md`、根 `AGENTS.md`。

## 7. 残留 / 边界（不在本叶范围）

1. 每 case 仅**跑一次**（6 轮是 probe 内部轮次，不是重复实验）；跨 run 方差未评估。
2. PACK_DEFAULT median 距门仅 ~0.4ms；单次 623.67ms 的 compaction 尖峰未进入 median 中间两值。是否在更严/更多重复口径下稳定 ≤50ms，属独立核验问题。
3. `_rebuild_pack` / `compact_packs` 仍为 O(n)（r4 checkpoint 537ms），LEAF-F 残留 1 未消；本叶不处理。
4. probe facts 的 `baseline_s`：PACK_DEFAULT 3.4022s / V3_CONTROL 4.4767s / CACHE_OFF_RED 3.8924s（三 case 基线各含 1e4 add + 1 checkpoint，不计入 Δ 判据）。
5. 本报告为**自跑自记**，未经独立复核；不构成闭合结论，不替代 GN-004 / 独立核验。
