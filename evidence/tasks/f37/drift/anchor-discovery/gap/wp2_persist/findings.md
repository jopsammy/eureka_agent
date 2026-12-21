# wp2_persist 叶交付：CUI 持久化缺口 + 1MB 帧/分段（L-G2）

- 日期：2026-11-13
- 角色：GL-GAP / 叶 L-G2
- 性质：刺探实验 + 最小原型 + 呈裁材料；**不写产品代码**，不越级宣称闭合
- 上游：`gap/_baseline/GROUP_CONTRACT.md`、CUI 源码（只读）、exp3 `probe_sqlite1000` / `probe_fs100` / `probe_frame_limit`
- 证据：`result.json`、`results/*.json`、`runs/{baseline,proto,frames,sqlite1e4,aggregate}/**`

> **四值状态：PASS**（四相 baseline/proto/frames/sqlite1e4 均 PASS；28 项 selfcheck 全过；11 项 red/green 全 non-tautological）。
> 目标判定：原型 `baseline_1e4=2.22s ≤30s` PASS、`delta_1e4=3.06ms ≤50ms` PASS；**现状 CUI sqlite 1e4=87.4s >30s FAIL**。
> 探测模式只产异常候选，不产产品结论；缺口供 GL-GAP 收口与人类裁决。

---

## 1. 背景与问题

`GROUP_CONTRACT §4` 已冻结两个待验缺口：

1. **CUI 持久化慢**：`cui/adapters/sqlite/storage.py:107` 设 `PRAGMA synchronous=FULL`，且
   `append_journal`（`:181-222`）与 `put`（`:326-357`）**每个对象一次 `with conn:` commit**。
   这是「persistence 层」的成本；exp3 全 runtime 1e3 sqlite 中位数 26.03s（`probe_sqlite1000` stdout）。
2. **1MB 单帧**：`cui/core/runtime.py:1069-1097` 的 `_persist_reverse_delta` 把**整批** reverse
   记录写成一条 journal record；`cui/core/journal.py:25` `DEFAULT_MAX_FRAME_BYTES=1_048_576`，
   `encode_frame`（`:71-73`）超限抛 `CUI-E-204`（`cui/errors.py:49 blob_too_large`）。
   既有 `probe_frame_limit` 已证 1e4 memory 全量单次 checkpoint → 204。

本叶回答两问：
- **A**：现状基线在 1e3/1e4 的 baseline/Δ/存储/RSS 是多少？1e4 能否达到「baseline≤30s、Δ≤50ms」？
- **B**：最小 durable 原型（WAL+NORMAL / 批提交 / 分段 reverse / 流式 reverse）能否达成目标？缺哪些工程点？
- **C**：1e4/1e5 反向 Δ 的分段 checkpoint/流式 reverse 是否消除 `CUI-E-204`？分段开销多少？

---

## 2. 方法（观测面 / 参照 / 触发 / 器械自检）

### 2.1 观测面

| 观测面 | 取法 |
|---|---|
| baseline / Δ 延迟 | `time.perf_counter()` 包住工作负载；单会话内比较（D-T4：绝对 ms 可跨会话差 ~2×） |
| 存储 | `gap_common.dir_size(tmp)`（含 DB/WAL/段文件） |
| RSS | `gap_common.RssSampler`（50ms 采样本进程） |
| 写/读正确性 | `count == N`、样本 payload `sha256` 对账、`scan_frames`/`seg_decode` CRC |
| 帧超限 | 调用 **CUI 真实** `cui.core.journal.encode_frame`，断言异常码 |
| 分段 | 段帧通过 `encode_frame`（1e4 全段）或同布局 + 抽样 CUI 对账（1e5） |

### 2.2 参照通道 / 基线来源

- 现状：直接驱动 CUI `StoragePort`（`put_blob` + `append_journal` + `publish_checkpoint`），
  与 `cui_impl.py` 的持久化路径一致；**不含** runtime ingest/tree 开销（见 §7 口径边界）。
- 原型：`gap/wp2_persist/proto.py::DurableStore`，复用 CUI 真实 `encode_frame`/`scan_frames`/`canonical_json`。
- 交叉参照：exp3 `probe_sqlite1000`（full runtime 1e3 = 26.03s）、`probe_fs100`（15.16s）、
  `probe_frame_limit`（1e4 单帧 204）。

### 2.3 结构性触发（禁 sleep 撞概率）

- 单帧超限由**规模构造**触发（N 条 reverse 记录一次性 canonical_json）。
- 分段读回由**段驱动**（按 `seg_id DESC` 逐段 `fetchone`），非概率重试。
- 批提交/同步模式差异由**同一 workload、不同 PRAGMA/事务边界**确定性命中。

### 2.4 器械自检（证明观测发生）

全部落 `result.json.selfcheck`（28 项，全 passed）：`objects_written==N`、`objects_read_back`（样本 sha256）、
`reverse_readback==N`、`segment_count>0`、`max_segment<1MB`、`measurement>0`、R1/R2 `rows_written==n`、
async flush `bytes_flushed>=N*2KB`。

### 2.5 红先证（两跑制，全部 non-tautological）

`result.json.red_first` 共 11 项，`red_ok=true` 且 `green_ok=true` 全成立（含 4 项 statements 的明码反事实）。

---

## 3. 现状 vs 原型数字

### 3.1 现状 CUI StoragePort（~2KB 对象 ×N + 1 次 checkpoint）

| 后端/规模 | baseline | per-object | Δ1 | Δ10 | Δ100 | 存储 | RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| sqlite 1e3 | **4.01s** | 4.01ms | 2.92ms | 24.0ms | 200.6ms | 4.55MB | 33.89MB |
| sqlite 1e4 | **87.43s** | 8.74ms | 20.5ms | 188.7ms | **1630.2ms** | 45.30MB | 34.28MB |
| fs 1e3 | **13.85s** | 13.85ms | 3.74ms | 4.82ms | 19.0ms | 2.36MB | — |
| fs 1e4 | **BLOCKED(cost)** | 16.62ms（1204/20s） | — | — | — | — | 外推 166.2s |

> sqlite per-object 随 N 上升：4.01 @1e3 → 7.76 @7.8k → 8.74 平均 @1e4（含 `_last_seq_and_hash` / `_next_offset` 每次两条 SELECT + WAL 增长）。
> fs 1e4 未完成：1204/10000 in 20s，外推 166.2s（`extrapolations.cui_fs_1e4_baseline=blocked_cost`）。

### 3.2 原型 `DurableStore`（WAL + synchronous=NORMAL + 批提交 500/事务 + 分段 256KB + 流式 reverse）

| 规模 | baseline (add+reverse) | add | Δ1 | Δ10 | Δ100 | 存储 | RSS | 段数 | flush |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1e3 | **0.269s** | 161.3ms | 0.25ms | 0.38ms | 4.64ms | 4.40MB | 35.12MB | 2 | — |
| 1e4 | **2.217s** | 1363.8ms | 3.77ms* | 0.64ms | 3.06ms | 43.43MB | 35.85MB | 16 | 7.34ms |

\* Δ1=3.77ms > Δ100=3.06ms：n=1 单样本 + 首次调用噪声（D-T4）；以 Δ100 为主判据。

**提升**：1e3 baseline 4.01s → 0.269s（14.9×）；1e4 baseline 87.43s → 2.22s（39.4×）；1e4 Δ100 1630ms → 3.06ms（533×）。
异步刷盘微基准：tail 1.70ms（1000×2KB，间隔 10ms）。

### 3.3 R1 / R2 / R5 微基准（先红）

| 判据 | 实测 | 结论 |
|---|---|---|
| R1 FULL vs NORMAL（逐对象 commit，n=300） | 379.5 → 16260.3 rows/s | **42.8×**，NORMAL 至少 2× ⟶ PASS |
| R2 逐对象 vs 批=500（FULL，n=600） | 545.6 → 26087.2 rows/s | **47.8×** ⟶ PASS |
| R2 附加观测（NORMAL，n=2000） | 1974.2 → 3625.6 rows/s | **1.84×**（未达 2×；见 §6） |
| R5 Δ 只处理 k | processed=100（≠1e4） | PASS |

> R2 主判据用 FULL 是为**隔离 commit 次数**（避免与 R1 的 fsync 杠杆混淆）；NORMAL 下批提交单独只 1.84×，
> 说明「FULL→NORMAL」与「逐对象→批提交」**两个杠杆都需要**，不能只做其一。

---

## 4. 1e4 目标判定（逐项）

| 目标 | 阈值 | 原型实测 | 结论 |
|---|---:|---:|---|
| prototype baseline @1e4 | ≤30s | **2.22s** | **PASS** |
| prototype Δ @1e4 | ≤50ms | **3.06ms**（Δ100） | **PASS** |
| 现状 CUI sqlite baseline @1e4 | ≤30s | **87.43s** | **FAIL** |

**明确回答：1e4 能达到可用目标，但前提是采用 WAL+NORMAL + 批提交 + 分段 reverse（外部原型已证）。**
现状 CUI sqlite/fs **不能**（87.4s / 166.2s 外推）。

**缺的工程点**（详见 §6 缺口与 `result.json.notes.missing_engineering_points`）：
1. P0：core 内把 reverse Δ 拆段 + 段清单原子发布（原型只在外部模拟）；
2. P0：`SqliteStorage` 改 WAL+synchronous=NORMAL + 批量 append API（缓存 last_seq/offset）；
3. P1：分段 journal 的跨进程 replay/truncate/watermark 语义；
4. P1：反向 Δ 流式 undo（按段迭代）；
5. P2：CRC 加速或段大小-成本权衡。

---

## 5. 1MB 帧 / 分段（RED→GREEN）

### 5.1 R3 单帧必超 1MB（RED 断言「单帧成功」必失败；GREEN 断言抛 CUI-E-204）

| 单帧 payload | 字节 | MiB | 结果 |
|---|---:|---:|---|
| CUI 真实 reverse_delta shape 1e4 | 4,130,387 | 3.94 | **CUI-E-204** |
| CUI 真实 reverse_delta shape 1e5 | 41,300,388 | 39.39 | **CUI-E-204** |
| ~2KB/条变体 1e4 | 20,240,013 | 19.30 | **CUI-E-204** |
| ~2KB/条变体 1e5 | 202,400,013 | 193.02 | **CUI-E-204** |

4 项 RED 均 throws（判据可红），GREEN 均命中 204；非恒真。

### 5.2 R4 分段写出/读回（GREEN：无 204、count==N）

| 规模 | 编码 | 段数 | 输入字节 | framed 字节 | frame 开销 | wrapper | 最大段 | 写 | 读 | 存储 | 读 RSS Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1e4 | CUI 真实 `encode_frame/scan_frames` | 79 | 20.39MB | 20.404MB | 632B | 13,308B | 261,162B | 4.24s | 3.69s | 20.51MB | +0.02MB |
| 1e5 | 同布局 zlib + CUI 抽样对账 | 782 | 203.90MB | 204.041MB | 6,256B | 134,298B | 261,164B | 6.02s | 0.94s | 204.86MB | -0.26MB |

- **无 204**：所有段 <1MB（最大 ~261KB），1e4 全段走 CUI 真实编码，1e5 抽样段走 CUI `encode_frame` 对账。
- **读回 count**：10000/10000、100000/100000。
- **分段开销**：framed 相对输入 +0.068%（1e4/1e5 同量级）；落到 sqlite 后总存储相对输入 +0.60%（1e4）/ +0.47%（1e5）。
- **流式 reverse**：1e5 读取 RSS 增量 -0.26MB（未随 204MB 输入增长）⟶ 未在内存拼全量。

### 5.3 读速差异说明（诚实边界）

1e5 读（0.94s）快于 1e4 读（3.69s），因 1e4 用 CUI 纯 Python `crc32c`（~6.3MB/s），1e5 用 zlib（C 实现）。
这不是规模红利，而是编码实现差异，已登记为 GAP-WP2-05。

---

## 6. 缺口清单（P0/P1/P2）

| ID | 优先级 | 缺口 | 关键证据 | 修复方向 | 验证方式 |
|---|---|---|---|---|---|
| GAP-WP2-01 | P0 | sqlite 慢 = `synchronous=FULL` + 每对象 commit | `adapters/sqlite/storage.py:107,181-222,326-357`；实测 1e3=4.01s、1e4=87.43s | WAL+NORMAL；批事务；缓存 last_seq/offset | R1/R2 + DurableStore 1e4（2.22s） |
| GAP-WP2-02 | P0 | 反向 Δ 单帧 >1MB → `CUI-E-204` | `core/runtime.py:1069-1097`、`core/journal.py:25,71-73`、`errors.py:49`；单帧 1e4=3.94MiB、1e5=39.4MiB、2KB 变体 19.3/193MiB | core 内拆段（<1MB，建议 256KB）+ 段清单原子发布 + 流式 replay | R4：1e4/1e5 count==N、无 204、max_segment<1MB、读 RSS 不增长 |
| GAP-WP2-03 | P1 | fs 逐 append flush + CAS fsync，1e4 不可用 | `adapters/fs/storage.py:126-160,327-331`；fs 1e3=13.85s vs sqlite 4.01s；fs 1e4 外推 166.2s | append 缓冲 + 按批/时间 fsync；或统一 sqlite WAL | DurableStore / 统一后端复测 |
| GAP-WP2-04 | P1 | sqlite 每对象 seq/offset SELECT + commit → ms/obj 随 N 上升 | `adapters/sqlite/storage.py:169-179,181-222`；4.01→7.76→8.74ms | 内存缓存 last_seq/last_offset；批量事务 | DurableStore 1.36s add |
| GAP-WP2-05 | P2 | 纯 Python crc32c ~6.3MB/s 限制大段编解码 | `core/journal.py:43-49`、`cui/hash.py:43-49`；1MB≈0.16s | C 加速 CRC-32C，或保持 256KB 段 | CRC MB/s 基线 + 真实 CUI 帧复测 |

> R2 的 NORMAL 附加观测（1.84×）提示：**只做批提交、不做 NORMAL** 仍达不到 2×；两杠杆需同时落地。

---

## 7. 口径边界与未闭合项（诚实登记）

1. **baseline 用 StoragePort 直接驱动，不是 full runtime**：不含 ingest/tree/host 事件。exp3 full runtime
   sqlite 1e3 中位数 26.03s（`probe_sqlite1000`），而本叶 StoragePort 1e3=4.01s；故 1e4 full runtime
   **不会优于**本叶 87.4s。两者不可混用为同一口径。
2. **1e5 分段用 fast CRC**：同帧布局 + `zlib.crc32`，抽样段走 CUI `encode_frame` 对账；真实 CUI 纯 Python CRC
   在 1e5 会额外 ~32s 写 / ~32s 读（GAP-WP2-05）。GREEN 的「无 204」由 <1MB 构造 + 抽样真实编码共同保证。
3. **单样本噪声**：Δ1/Δ10/Δ100 为 n=1（同会话），绝对毫秒跨会话可差 ~2×（D-T4）；以 Δ100 为主判据。
4. **原型不是产品**：`proto.py` 只证明工程方向（批提交/分段/流式/PRAGMA），未实现段清单版本化、崩溃恢复、
   跨进程 replay/truncate、CUI core 集成；这些是 §4「缺的工程点」。
5. **未跑 full runtime 1e4**：按契约不越权改 `modules/**`，full runtime 1e4 预计 ≥87.4s，且需 core 分段修复后才有意义。

---

## 8. 复现命令（全部经 F40 唯一入口）

```text
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/drift/anchor-discovery/gap/wp2_persist/probe.py --script-arg --phase --script-arg baseline --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp2_persist/runs/baseline
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/drift/anchor-discovery/gap/wp2_persist/probe.py --script-arg --only --script-arg sqlite1e4 --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp2_persist/runs/sqlite1e4
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/drift/anchor-discovery/gap/wp2_persist/probe.py --script-arg --phase --script-arg proto --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp2_persist/runs/proto
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/drift/anchor-discovery/gap/wp2_persist/probe.py --script-arg --phase --script-arg frames --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp2_persist/runs/frames
python test_reports/_harness/test_entry_adapter.py --script test_reports/f37/drift/anchor-discovery/gap/wp2_persist/probe.py --script-arg --phase --script-arg aggregate --cwd D:\eureka_agent --case-timeout-s 60 --whole-timeout-s 60 --stall-s 30 --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp2_persist/runs/aggregate
```

## 9. 写面自证

- `gap/wp2_persist/probe.py`、`proto.py`、`result.json`、`findings.md`
- `gap/wp2_persist/results/{baseline,sqlite1e4,proto,frames}.json`
- `gap/wp2_persist/runs/{baseline,sqlite1e4,proto,frames,aggregate}/**`（F40 证据，9 件套齐全）
- 只读：`gap/_harness/gap_common.py`、`modules/模块14_崔判官系统/**`、exp3 既有证据；未写任何产品写面。
