# E3 · CUI-Panguan（DJCT）exp3 实测 findings

- 实验组：exp3 / GL-CUI；本文件 = 叶 E3 单闭合交付（**不宣称三方整体闭合**）
- 日期：2026-11-13（**v2**）
- 被测：`modules/模块14_崔判官系统/cui/**`（**只读 import**，未改一行）
- 共享基线：`exp3/_harness/{common3,corpus3,runner3}.py`（GL 冻结；**本叶未改**）
- 写面（仅这些）：`exp3/adapters/cui.py`、`exp3/adapters/cui_sqlite.py`、`exp3/e3_cui/**`、`exp3/tmp/**`
- 全部运行经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`；无 dev/live、无网络、无 pip。
- 变更留痕：本批新增代码均为实验适配资产，受 `.trae/specs/f37-anchor-discovery/exp3-plan.md`（GL 冻结的 adapter 协议）管辖；叶写面不含 `.trae/documents/`，变更档由 GL 归集，本 findings 为其结果记录。

---

## v2（fixture 修复后，2026-11-13）

**v1 作废原因（GL 复核确认 = D-T3 装置缺陷）**：旧 `runner3.run_one` 先 `corpus3.make_changes(run_root)`、**再** `build_baseline()`，导致事件驱动系统（CUI / H-T-M-1）的 steady Δ 变成对「基线已含变更」的**幂等重放**：`root_changed=false`、`tree_written_nodes=0`。因此 **v1 的 memory/sqlite 稳态数字全部作废**（保留于 `*_v1_fixture_defect.json`，仅作对照）。

**v2 修复内容（GL 已改，本叶复核未改）**：`runner3.py:176-183` 顺序改为
`create → build_baseline（干净语料）→ make_changes → 计时 apply_changes`；并把 `baseline_info` / `apply_info` 透传到 `res.metrics`（`runner3.py:227-228`）。本叶适配层随之新增 **顺序自检**（`order_selfcheck`：基线后、变更前，add 的新锚点/路径必须不存在；modify/delete 的路径必须存在）与 red-first case `order_baseline_before_changes`。

**v2 一句话结论**：修复后 steady 是**真实增量**（root 变化、树节点写入 24–1408），O(Δ) 仍成立（memory 每变更 ≈2.8–4.3 ms，与 N 无关）；持久化后端的短板**更明显**（sqlite 稳态 ≈26–35 ms/变更，≈7–10× memory；基线 ≈15× memory），fs 基线 ≈151.6 ms/文件。1e4 sqlite 仍 **BLOCKED(cost)**（重算后单基线 ≈260s）。

### v2 vs v1 关键差异（相同 size/K）

| 项 | v1（fixture 缺陷，作废） | v2（修复后） |
|---|---|---|
| steady 语义 | 幂等重放（无真实变更） | **真变更** |
| root_changed / 树节点 | false / 0（全部） | **true / 24–1408** |
| memory Δ1（100/1k/10k） | 2.9 / 3.0 / 3.4 ms | **6.4 / 5.3 / 7.5 ms** |
| memory Δ10 | 13.7 / 15.7 / 15.1 ms | **33.8 / 42.9 / 34.6 ms** |
| memory Δ100 | 74.6 / 123.6 / 146.0 ms | **209.5 / 393.6 / 284.0 ms** |
| sqlite Δ1 / Δ10 / Δ100(60) | 11.8 / 44.6 / 284.2 ms | **52.7 / 354.2 / 1583.3 ms** |
| 顺序自检 | 无 | **12/12 case `violations=[]`** |
| 真 Δ 交叉证据（24 节点） | 有效（保留） | **仍有效**（24 节点/变更） |

---

## 0. 结论摘要（v2）

| 项 | 结果 |
|---|---|
| memory 基线（engine = ingest+checkpoint，不含枚举） | 100：0.184s · 1000：1.70s · 10000：17.06s（≈1.7–1.8 ms/文件；本批机器有并发负载，见 §8） |
| memory 稳态（**真 Δ**） | K=1：5.3–7.5 ms · K=10：33.8–42.9 ms · K=100：209.5–393.6 ms；**每变更 2.8–4.3 ms** |
| **O(Δ) 实证锚** | 1 变更 → **24 个树节点**（N=100/1k/10k 一致）；10 变更 → 164–179 节点；100 变更 → 857–1408 节点 |
| 查询 | `tree.get` 1.2–2.2 ms（本批负载下）；anchor 查询 ≈2e-7 s = **D2 附加层 dict，不是 CUI** |
| sqlite（size=100） | 基线 3.09–3.41s；稳态 Δ1 52.7ms / Δ10 354.2ms / Δ100(60) 1583.3ms；存储 5.62 MB |
| sqlite 1e3（仅基线探针） | **26.03s**（24.66/26.03/26.24，±3%）/ 17.64 MB / 513 anchors / RSS 44.6 MB |
| fs 100（仅基线探针） | **15.16s**（15.13/15.16/15.70）→ ≈**151.6 ms/文件**（最差持久化） |
| 1e4 sqlite | **BLOCKED(cost)**：单基线外推 ≈260s，单案 7 基线 ≈1822s ≫ 300s。**未跑** |
| 四值 | 12 正式 case 全 **PASS + MEETS**；无 FAIL / UNDECIDABLE；3 项 BLOCKED(cost)（§7） |
| 顺序自检 | 12/12 `order_selfcheck.violations=[]`；red-first `order_baseline_before_changes` 全红/绿通过 |
| 红先证 / 器械自检 | 全部 case `redfirst_all_non_tautological=true`、`selfcheck_all_passed=true` |

---

## 1. 实验口径与执行

### 1.1 适配层做了什么（D1/D2 边界）

- **CUI 本体不做目录扫描**：`attach` 只做 journal/reverse/residue 恢复（`cui/core/runtime.py:607-627`）；`ingest` 只写 journal + `_dirty`（`runtime.py:778-857`）；`checkpoint` 只把 `_dirty` 交 `tree.apply`（`runtime.py:858-930`）。
  - 诚实注：`cui/compat.py:266 TrackARuntime.discover_paths()` 有一个 `os.walk` 辅助（Track-A 宿主兼容层），**本实验路径不调用**；那是宿主侧 D1，不是 DJCT 内核。
- **D1 = 事件源（harness）**：`corpus3.enumerate_all_files` + 变更清单 → `fs.written` 事件；枚举单列 `enum_s`（100/1k/10k = 6.2 / 53 / 487 ms，**不计入 CUI engine**）。
- **D2 = 适配层附加内存索引**：≤4 KB 头探针（命中 ` ```anchor-header ` 才解析全文 claims[0].id），与 H-T-M-1 同口径；`anchor_map`/`query_anchor` 读这个 dict，**非 CUI 能力**。
  - CUI 事件载荷本身带全文，4 KB 探针节约的是**解析宽度**而非读盘 I/O（与 H-T-M-1 的 I/O 含义不同）；10k 探针字节 40.3 MB。
- **事件口径**：唯一 `idempotency_key`（`exp3:e3:<backend>:<seq>:<op>:<path>`），避免同 path 同 op 被去重。
- **v2 顺序**：基线（干净语料）→ harness 落变更 → Δ 只处理变更清单（modify→`change`、add→`add`、delete→`unlink`，before 图像取自**未变更的基线副本**）→ 一批 Δ 后一次 checkpoint。
- **1e4 基线分段 checkpoint**：1e4 全量 add 的**单次** checkpoint 触发 `CUI-E-204 journal frame exceeds max_frame_bytes`（`cui/adapters/memory/storage.py:26 MAX_FRAME_BYTES=1_048_576`；反向 Δ 整批一帧）。复现证据：`probe_frame_limit.json`。故按 **2000 文件/段**（1e4=5 次）；100/1000 仍是 1 次。**这是 CUI 可扩展性事实**。
- **长同步 checkpoint 心跳**：sqlite/fs 的 checkpoint 在负载下可 >30s，F40 会误判 `STALL`（v2 首跑 sqlite 1e3 实测 STALL，见 §8）；适配层加 `_Heartbeat`（每 5s 写 progress）区分「长同步 I/O」与「真卡死」，硬墙仍由 F40 case wall + runner Deadline 执行。

### 1.2 运行矩阵与墙（v2）

| 系统 | size | K（repeat=3） | F40 case/whole | 实测 wall |
|---|---|---|---|---|
| CUI memory | 100 | 1,10,100 | 120/300 + overrun-ref | 7.4s |
| CUI memory | 1000 | 1,10,100 | 120/300 + overrun-ref | 57.0s |
| CUI memory | 10000 | 1（单案） | 240/300 + overrun-ref | 181.8s |
| CUI memory | 10000 | 10（单案） | 240/300 + overrun-ref | 180.6s |
| CUI memory | 10000 | 100（单案） | 240/300 + overrun-ref | 157.9s |
| CUI sqlite | 100 | 1,10,100 | 120/300 + overrun-ref | 78.1s |
| CUI sqlite | 1000 | 仅基线 3 次（探针） | 120/300 + overrun-ref | 78.4s |
| CUI fs | 100 | 仅基线 3 次（探针） | 120/300 + overrun-ref | 49.9s |

> 全部 `--approved-overrun --approval-ref "GL-CUI exp3 E3 rerun"`；1e4 用 240s case 墙留余量（实际 158–182s，**未触 case 墙**；内部 runner deadline=220s 未触发）。1e4 memory 按单 Δ 拆 3 案。

---

## 2. 主实验：CUI memory（v2，三 size × K × repeat=3）

### 2.1 基线（O(N)；分解为 breakdowns 中位数）

| N | anchors(D2) | baseline_s 中位（runner，含 attach） | enum_s | ingest_s | checkpoint_s | engine_s | checkpoint 次数 | 树节点写入总数 | RSS 峰值 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 60 | 0.129–0.198 s | 0.0062 | 0.057 | 0.129 | 0.184 | 1 | 1 624 | 34–36 MB |
| 1 000 | 513 | 1.54–2.42 s | 0.053 | 0.591 | 1.102 | 1.696 | 1 | 12 628 | 64–65 MB |
| 10 000 | 5 013 | 15.0–24.3 s | 0.487 | 6.000 | 10.957 | 17.059 | 5（2000/段） | 119 203 | 296–310 MB |

- 线性：ingest 0.59→6.00s（10.2×）、enum 9.2×、checkpoint 9.9×；≈**1.7–1.8 ms/文件**（engine）。
- `baseline_storage_bytes = 0`（内存后端，标注）；RSS 34→64→~300 MB。

### 2.2 稳态（**真 Δ**，v2 修复后）

| N | K=1 | K=10 | K=100 | processed_files | 每变更 |
|---|---|---|---|---|---|
| 100 | 6.40 ms | 33.8 ms | 209.5 ms | 1 / 10 / **60** | 3.49 ms |
| 1 000 | 5.30 ms | 42.9 ms | 393.6 ms | 1 / 10 / 100 | 3.94 ms |
| 10 000 | 7.50 ms | 34.6 ms | 284.0 ms | 1 / 10 / 100 | 2.84 ms |

- **所有 steady 行 `root_changed=true`、`tree_written_nodes>0`**（v1 的 false/0 已消失）——真实增量落地。
- **O(Δ)**：每变更 ≈2.8–4.3 ms；K=10 与 K=100 在三个 N 上同量级（差异主要来自本批并发负载，见 §8），**看不到 N 依赖**。
- **K=100 @ N=100 退化为 60**：`corpus3.make_changes` clamp 到 anchor 文档数（N=100 只有 60）；`change_set_size=100`、`processed_files=60`（GL 需知，图表按实际值标注）。

### 2.3 树节点（v2 apply_info 实测）

| N | K=1 | K=10 | K=100 |
|---|---|---|---|
| 100 | 24 | 164 | 857 |
| 1 000 | 24 | 170 | 1 363 |
| 10 000 | 24 | 179 | 1 408 |

- 单变更 **恒为 24 节点**（与 N 无关）；K=10/100 时节点/变更降到 ~8–14（多变更共享同一分片路径）。
- 交叉证据（red-first 真 Δ，独立于 runner steady）：1 变更 checkpoint 3.9/4.8/9.3 ms、24 节点；10 变更 190–199 节点 —— 与 v1 结论一致，作为**独立复核**保留。

### 2.4 查询（v2）

| N | query_path（`tree.get`） | query_anchor（D2 dict） |
|---|---|---|
| 100 | 1.18–2.23 ms | ≈2e-7 s（**D2 附加层**） |
| 1 000 | 1.50–2.19 ms | 同上 |
| 10 000 | 1.45–1.73 ms | 同上 |

本批查询计时受并发负载影响（v1 为 ~1 ms）；趋势与 N 弱相关不变。

---

## 3. 持久化对照（v2）

### 3.1 sqlite（size=100 全量 K；1e3 仅基线探针）

| 项 | 数值 |
|---|---|
| 基线（100） | 3.09 / 3.41 / 3.16 s（≈31–34 ms/文件；负载下比 v1 的 2.7s 慢） |
| 基线（1 000，探针） | **26.03 s**（24.66 / 26.03 / 26.24，±3%），ingest 2.29s + checkpoint **23.67s** |
| 稳态（100，**真 Δ**） | Δ1 **52.7 ms** / Δ10 **354.2 ms** / Δ100(60) **1583.3 ms** → ≈26–35 ms/变更 |
| 存储 | 100：5 623 336 B（5.62 MB）；1 000：17 637 000 B（17.64 MB，≈17.6 KB/文件） |
| 树节点 | Δ1 24 / Δ10 167 / Δ100 840（与 memory 同构） |
| 查询 | query_path 1.79–2.26 ms |
| 正确性 | 所有 case `missing=0 extra=0 path_mismatch=0`；1e3 探针 `entries=513=expected` |

**为什么慢**：`PRAGMA synchronous=FULL` + 每次 `put/put_node/commit` 同步落盘（`cui/adapters/sqlite/storage.py:103-120,239-246,326-359`）。1k 基线 checkpoint 写 **12 628** 对象 → 23.67s ≈ **1.87 ms/对象**。真 Δ 时每个变更要写 24 节点 + 反向 Δ，Δ1 即 52.7ms；Δ100（60 文件）1583ms。**v2 的真实增量把持久化短板放大**（v1 的 Δ 是重放，只体现 journal）。

### 3.2 fs（size=100，仅基线 3 次）

| 项 | 数值 |
|---|---|
| 基线中位 | **15.16 s**（15.126 / 15.158 / 15.701，抖动 <4%） |
| 分解 | ingest 0.195s + checkpoint **14.95s**（1 624 节点 → ≈9.2 ms/节点） |
| 存储 | 843 254 B（≈8.4 KB/文件） |
| 每文件 | **≈151.6 ms/文件** → 1e3 单基线 ≈152s |

**为什么最慢**：逐对象 `tmp 写 → fsync → rename → 目录 fsync`（`cui/adapters/fs/cas.py:11-12,154-163,182-187`）。fs 1e3 单基线 ≈152s，单案 7× ≈1063s → **不跑 1e3/1e4（BLOCKED(cost)）**。

### 3.3 三方对比（v2，同批负载）

| 后端 | 基线/文件 | 相对 memory | 稳态/变更（真 Δ） | 存储/文件 | 备注 |
|---|---|---|---|---|---|
| memory | ≈1.70–1.84 ms | 1× | **≈2.8–4.3 ms** | 0（RSS 64/300 MB @1k/10k） | 主实验 |
| sqlite | ≈26.0 ms（1k） | **≈15×** | **≈26–35 ms**（Δ1 含固定 ≈45 ms） | ≈17.6 KB（1k） | `synchronous=FULL` 逐对象提交 |
| fs | ≈151.6 ms（100） | **≈83×** | 未测（更高） | ≈8.4 KB（100） | 逐对象 fsync + dir fsync |

> 与 v1 的「22× / 135×」差异来自**同批负载 + 分母不同**（v2 memory 基线因并发负载从 1.02→1.70ms/文件；sqlite 从 22.9→26.0ms/文件）。**结论不变**：持久化后端是逐对象同步落盘的瓶颈，sqlite ~15×、fs ~80× 基线，稳态 sqlite ~7–10× memory。

---

## 4. 1e4/1e5 外推与 BLOCKED（v2 重算）

| 档位 | 结论 | 依据（可复算） |
|---|---|---|
| **sqlite 1e4** | **未跑 · BLOCKED(cost)** | v2 1e3 实测 26.03s → 26.0 ms/文件 → 1e4 单基线 ≈**260.3s**；单案 7 基线 ≈**1822s** ≫ F40 whole 300s；存储 ≈168 MB |
| **sqlite 1e5** | **未跑 · BLOCKED(cost)** | 同上 → 单基线 ≈2603s；存储 ≈1.68 GB |
| **fs ≥1e3** | **未跑 · BLOCKED(cost)** | 100 实测 15.16s → 151.6 ms/文件 → 1e3 单基线 ≈152s，单案 7× ≈1063s |
| **memory 1e5** | **未跑 · BLOCKED(cost+resource)** | 1e4 单基线 15.0–24.3s → 1e5 单基线 ≈150–243s，单案 7× ≈1050–1700s；RSS 1e4≈300 MB → 1e5 外推 ≈3.0 GB，超 F40 默认 1024 MB |

> 1e4 sqlite **没有跑**——上述为 per-file 外推，不是实测。机器可读：`summary.json#sqlite_extrapolation`、`summary.json#fs_extrapolation`、`four_values.json#blocked`。

---

## 5. CUI 的 O(Δ) / O(1) 到底「凭什么」（v2 证据）

1. **ingest 只登记脏路径**：journal（载荷只存 `sha256+len`）+ `_dirty.add(path)`（`runtime.py:778-857`）。
2. **checkpoint 只应用脏集合**：`_checkpoint_locked` 组 delta → `tree.apply(base, deltas)`（`runtime.py:858-930`）。
3. **分片 HAMT + 分片 Merkle 增量**：`apply` 只重写被变更的 HAMT 路径 + 分片 leaf + 分片 Merkle 路径 + 根（`root/tree.py:776-916`）。v2 实测：Δ1 **24 节点**（N=100/1k/10k 一致）；Δ10 164–179；Δ100 857–1408。
4. **查询**：`tree.get` = 根 + 分片 leaf + 5-bit fanout HAMT（`root/tree.py:918-923`），1.2–2.2 ms（本批负载）。
5. **代价边界（v2 更清楚）**：真 Δ 的成本 = 树增量（O(Δ log N)）+ **反向 Δ/CAS 写入**；memory 下每变更 2.8–4.3 ms、与 N 无关；持久化后端把同样的 24 节点/变更放大到 sqlite ≈26–35 ms、fs 更高。**O(Δ) 在算法层成立，在持久化层由同步 I/O 定常数**。

---

## 6. 红先证与器械自检（v2）

| 判据 | 内容 | 结果 |
|---|---|---|
| 通用 oracle | 期望 anchor 映射非恒真（删一个期望项后断言必失败） | 全部 red/green=true |
| (a) 根变化 | 真 Δ 后 `root_before == root_after` 必失败；`!=` 通过 | 全部通过；`tree_written_nodes=24` |
| (a2) 树写入 | 真 Δ×10 后 `tree_written_nodes == 0` 必失败；`>0` 通过 | 全部通过（190–199） |
| (b) 漏一个 Δ | 只 ingest `changes[:-1]`（漏一个 add），`missing==0` 必失败；`>0` 通过 | 全部通过（`AD-RED-MISS-B`） |
| **(c) 顺序自检（v2 新增）** | 基线后、变更前新增锚点必须**不存在**；`"AD-RED-MISS-A" in baseline` 必红 | 全部 red/green=true（`baseline_anchors=12`） |
| 运行期顺序自检 | 每个 case 的 `apply_info.order_selfcheck`：`violations=[]`，`checked_add/modify/delete` 与变更集一致 | **12/12 通过** |
| 器械自检 | baseline 至少 1 样本、Δ 正确性 oracle 非空 | 全部 true |
| 帧限制复现 | 单次 checkpoint 1e4 → `code==CUI-E-204` | PASS（`probe_frame_limit.json`，v1 版本仍有效；机制未变） |
| CUI 树覆盖（v2 重跑） | `len(tree.entries)==枚举文件数`（1k 1000/1000；10k 10000/10000），抽查 `tree.get` 非空 | PASS（`probe_tree_coverage.json`） |

> (b) 用 12 anchor 的 mini 语料（与 E2 同法）。(c) 与 (b) 共用该 mini 实例：`build_baseline` 后立即检查新锚点不在 map，再写入/ingest add。

---

## 7. 四值总表（v2）

**PASS（12 正式 case，`PASS + MEETS`）**：memory 100/1000/10000 × K∈{1,10,100}，sqlite 100 × K∈{1,10,100}。
全部：`missing=0 / extra=0 / path_mismatch=0`；`redfirst_all_non_tautological=true`；`selfcheck_all_passed=true`；`order_selfcheck.violations=[]`；`root_changed=true`；`tree_written_nodes>0`。

**BLOCKED（cost，未跑）**：sqlite 1e4/1e5；fs ≥1e3；memory 1e5（另含 RSS 资源约束）。见 §4 / `four_values.json`。

**FAIL**：无。**UNDECIDABLE**：无。**STALL**：仅 v2 首跑 sqlite 1e3 探针出现 1 次（30s 无心跳，器械 D-T2；加心跳后 PASS，证据保留于 `runs/probe_sqlite1000_stall_instrument`）。

> F40 把非零退出映射为 FAIL（`test_entry_adapter.py:654-656`）；本批正式 case 均 rc=0；BLOCKED 项**未 spawn**，不存在「BLOCKED 伪装 PASS」。

---

## 8. 诚实边界 / I/O 噪声 / 与共享基线的差异

1. **v1 数字作废**：v1 steady 为幂等重放（root 不变、0 节点）；v1 文件已复制为 `*_v1_fixture_defect.json`，仅供对照，不参与 v2 结论。
2. **本批机器有并发负载**：f34/r12_equiv3 的 chromium 测试同时在跑（CPU ~28–100%、磁盘 I/O 竞争）。因此 v2 基线比 v1 慢 ~1.5–1.8×（memory 1k engine 1.02→1.70s；sqlite 1k 22.9→26.0s；fs 100 13.75→15.16s），且同批内 K=1 与 K=10 的 base 中位也会跳动（1.54–2.42s @1k）。**结论用同批相对值/每变更值，不跨批比绝对值**。
3. **sqlite 1e3 首跑 STALL（D-T2 器械）**：checkpoint 同步落盘 >30s、无 progress → F40 `stall_no_heartbeat`。已加 `_Heartbeat`（5s 写 progress）并重跑 PASS；**这是器械假红，不是产品失败**。该补丁在 100/1k/sqlite100/1e4 正式跑之后加入，仅影响 progress 写盘（ms 级以下），不影响测得的 ms 级数字；sqlite 1e3 探针与 tree 覆盖探针为补丁后跑。
4. **1e4 基线分段 checkpoint**：CUI `MAX_FRAME_BYTES=1MB` 反向 Δ 帧上限逼出（`probe_frame_limit.json` 复现 CUI-E-204）；100/1000 未分段。
5. **delete before 图像**：harness 先删文件，before 取自未变更基线副本（`exp3/tmp/cui/corpus_<size>`）；本批无 `no_before_image`。
6. **D2 探针**：CUI 事件载荷带全文，4 KB 探针只限解析宽度；`query_anchor` 是 D2 dict（≈2e-7s），不是 CUI 查询。runner correctness 只断言 D2 map；CUI 树覆盖由 `probe_tree_coverage.json` 独立钉住。
7. **K=100 @ N=100 退化为 60**（只有 60 个 anchor 文档）。
8. **RSS**：memory 含 CUI CAS/journal/树 + 适配层 D2；1e4≈300–310 MB。sqlite/fs RSS 小（44/32 MB），对象在盘上。
9. **存储字节**：memory=0 是口径（不是不占空间）；sqlite 1k 17.64 MB 含 journal 与页开销。
10. **未覆盖**：多实例/并发写、跨进程恢复（attach 重放）、>4KB 头外盲区、真实 watcher 事件（USN/RDCW）。

---

## 9. 共享基线风险（更新）

| # | 状态 | 说明 |
|---|---|---|
| S1（顺序） | **已修复（GL）** | `runner3` 改为「干净基线 → make_changes → apply_changes」；v2 steady 真增量，order_selfcheck 全绿 |
| S2（K clamp） | **仍存在** | `corpus3.make_changes` 把 K clamp 到 anchor 数（N=100 K=100 → 60）；图表按实际 processed 标注 |
| S3（info 透传） | **已修复（GL）** | `baseline_info` / `apply_info` 已进 metrics；本叶 breakdowns 仍保留逐次分解 |
| S4（7×基线） | **仍存在** | `--repeat 3` 对事件驱动系统实跑 7 次基线（3+3+1）；1e4 memory 单案 158–182s，墙按 7× 计 |

---

## 10. 「CUI 复用 vs 抽原型」工程判断（v2 更新）

**结论不变：短期复用 CUI（只读 import + 薄适配层），不抽原型。**

1. v2 真增量进一步坐实结构正确：Δ1 恒为 **24 节点**、每变更 2.8–4.3 ms、与 N 无关；外部原型最短路径也只是重写这三步。
2. 真实短板**更清楚**：sqlite 稳态 ≈26–35 ms/变更（≈7–10× memory）、基线 ≈15×；fs 基线 ≈152 ms/文件——全部来自**逐对象同步落盘**，与 HAMT/checkpoint 算法无关。
3. 工程化方向 = 批量事务/分段 checkpoint/异步刷盘（适配层），不是抽掉内核；v1→v2 的修复也证明「装置/适配层」比「内核」更值得改。
4. 1e4 单 checkpoint 撞 1MB 反向 Δ 帧上限，是**协议级可扩展性事实**；若要生产化需改协议（流式 reverse/分片 journal），属人类裁决的奠基性问题，不是本次实验能裁。

---

## 11. v2 复算与证据清单

**一键复算**：`python .../exp3/e3_cui/summarize.py` → `summary.json` + `four_values.json`（含 `v1_fixture_defect` 对照段）。

| 证据 | 路径 |
|---|---|
| v2 主结果（memory） | `result_cui_100.json` / `result_cui_1000.json` / `result_cui_10000_d{1,10,100}.json` |
| v2 主结果（sqlite） | `result_cui_sqlite_100.json` |
| **v1 作废对照** | `result_cui_*_v1_fixture_defect.json` |
| 探针（v2） | `probe_sqlite_1000.json`、`probe_fs_100.json`、`probe_tree_coverage.json`、`probe_memory_10000.json`（v1 基线量级，机制未变） |
| 探针（v1 对照） | `probe_sqlite_1000_v1_fixture_defect.json`、`probe_frame_limit_v1_fixture_defect.json`、`probe_tree_coverage_v1_fixture_defect.json`；v1 fs 原始分解 = `breakdowns_v1_fixture_defect/cui_probe_fs_100.jsonl`（engine 13.73–13.75s；v1 probe JSON 已被 v2 覆盖） |
| 汇总 / 四值 | `summary.json`、`four_values.json` |
| 内部分解（v2） | `breakdowns/cui_{100,1000,10000,sqlite_100}.jsonl`（每行 baseline/delta，含 order/节点） |
| v1 内部分解 | `breakdowns_v1_fixture_defect/**` |
| F40 证据（v2） | `runs/{size100,size1000,size10000_d1,size10000_d10,size10000_d100,sqlite_size100,probe_*}/**` |
| F40 证据（v1） | `runs/*_v1_fixture_defect/**`；STALL 器械证据 `runs/probe_sqlite1000_stall_instrument/**` |
| 代码 | `adapters/cui.py`、`adapters/cui_sqlite.py`、`e3_cui/{cui_impl,run_case,probe_*,summarize}.py` |
| 临时语料 | `exp3/tmp/**`（F40 finally 清理） |

---

## 12. 返回 GL 的要点（v2）

- task_id：**未看到**（本叶由 GL 续接拉起，未收到 `task_id`；不自造）。
- v1 已按要求复制为 `*_v1_fixture_defect.json`，并保留 v1 runs/breakdowns 目录；v2 主数字已重跑。
- 新数字表：见 §2（memory）/§3（sqlite/fs）；v1 vs v2：见顶部对照表。
- 四值：12 正式 case 全 PASS+MEETS；无 FAIL/UNDECIDABLE；BLOCKED = sqlite 1e4/1e5、fs≥1e3、memory 1e5（§4/§7）。
- red-first/selfcheck：全绿；新增顺序自检 12/12 `violations=[]`。
- 共享基线：S1 **已由 GL 修复**、S3 已修复；S2/S4 仍存在（§9）。
- 工程判断：复用 CUI、不抽原型（§10）。
