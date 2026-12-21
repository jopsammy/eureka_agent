# Leaf-3 报告 · C-AD-14 产品四指标 + WP-08 GC/pack/fs 过饱和机械探针

- 日期：2026-11-16
- 角色：GL-C / 通道 A 探针叶（Leaf-3），叶角色。**只测量，不判 PASS/FAIL、不改产品、不做独立核验**（独立核验归 Leaf-4）。
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf 参考已读）。结论为自建探针产物，独立核对留 Leaf-4。
- 依据：`landing/GL_C/WP08/GL_C_WP08_WIRING_ADDENDUM.md` §2/§4、`C_AD_14_METRIC_ALIGNMENT.md`、变更档 `20261115_模块14_CAD14产品接线.md` / `20261115_模块14_WP08_GC保留fs退役_pack.md`；产品只读 `cui/core/runtime.py`（`reconcile_walk`）、`cui/adapters/sqlite/storage.py`（`iter_oids_interruptible`/GC 访问器）、`cui/root/tree.py`（`compact_packs`/chain）、`cui/adapters/fs/**`；注入 `u0_injection_formatter.build_segment`、`u0_anchor_index.MemoryIndex.range_query`。
- 探针：`probe/probe_wp08.py`（7 个 `--case`），结果 `probe/results/*.json`，F40 证据 `probe/evidence_f40/<case>/**`。
- 口径：1e4；**未跑 1e6 / dev / live**；不 pip；不重启核/桥；无子进程（无弹窗）；单案 ≤120s / stall 30s / RSS<1GB / avail≥6144MB；全部经 F40 唯一入口适配器。**未持 `heavy_case_lock`**（最长单案 4.67s < 30s，按纪律无需）。

---

## 0. 一句话结论（数据，不是判据）

- **C-AD-14（产品 `reconcile_walk`）**：preempt GREEN p50/p95/max = **0.411 / 0.621 / 0.67 ms**（n=20）；slice 门默认 caps 下 1e4 为 **1 片 / 10000 files / 20.56MB / 27.6ms**；注入 ratio（during/idle）real_full **1.069**、real_bounded **1.040**、proxy_full **0.848**、proxy_bounded **0.882**；RSS 峰值 **102.2MB**。
- **WP-08**：GC RED 复现 `CUI-E-226 / hash_mismatch`（不回收），GREEN dead 回收 2、live 保留、verify ok；pack 链 RED 1→13、GREEN 1/2/3 有界、显式 13→1 且 root_hash 不变、1e4 max 8 / entries 10000、旧 reader v1–v4 真读通过；fs 退役 10/10 断言成立、RED 三处 `CUI-E-506`、sqlite 不受影响。
- **F40**：7/7 案 `PASS`（exit 0）。探针层无 `UNDECIDABLE`（各案 `undecidable: []`）。

---

## 1. C-AD-14 四指标（产品接线）

> 全部 GREEN 走**产品** `CuiRuntime.reconcile_walk`；语料 = 真实 sqlite runtime 内 10000 个 CAS blob（每 blob payload 2048B，stored ≈ 2056B）。

### 1.1 preempt latency（case `CAD14_PREEMPT`）

- 方法：另线程在 walk 运行中 `Event.set()` 并记 `t_trigger`；walk 返回记 `t_stop`；`latency = t_stop - t_trigger`。触发延迟按实测 walk 基线（中位 **22.55ms**）的 25%~70% 随机取值，N=20。
- GREEN（产品，抢占点 64 files/4MiB/1s）：`p50=0.411`、`p95=0.621`、`max=0.67`、`min=0.146` ms，**valid 20/20**；全部 `preempted=true` 且 `files < 10000`（确实提前停）。
- RED（**参考控制：end-of-scan only**，无中途检查点）：`p50=9.029`、`p95=12.486`、`max=14.390` ms，valid 20/20，扫描满 10000；参考全扫基线 17.17ms。
- 红先证：`red_p95 12.486ms > green_p95 0.621ms` → 判据有区分力（非恒真）。
- **重要事实（口径修正）**：产品 `iter_oids_interruptible` 自身在 **256 行 chunk 边界**也会检查 cancel。因此即使把 runtime `preempt_*` 阈值调到极大，也**无法**得到「产品只末端检查」的 RED（实测会在下一个 256 边界停，files≈3840，非 10000）。故 RED 采用**参考循环**（移除检查点）作反事实对照；GREEN 仍为产品。此点交 GL-C / Leaf-4 知悉。

### 1.2 slice budget（case `CAD14_SLICE`）

| 运行 | slices | files | bytes | wall_ms | slice_files | slice_walls_ms | source |
|---|---:|---:|---:|---:|---|---|---|
| gate（默认 caps：files 20000 / bytes 64MiB / wall 20s） | 1 | 10000 | 20,560,000 | 27.61 | `[10000]` | `[27.598]` | `storage.iter_oids_interruptible` |
| sensitivity（小 caps：`slice_files=1000`，门未改） | 10 | 10000 | 20,560,000 | — | `[1000]×10` | — | 同上 |
| nobudget 控制（files ∞ / bytes 0 / wall 0） | 1 | 10000 | 20,560,000 | — | `[10000]` | — | 同上 |

- 断言：gate 单切片、全 10000 行、单片 ≤20000 files、单片 wall ≤20s、三列表长度对齐、`sum(slice_bytes)==bytes`、sensitivity 多片且每片 ≤1000、nobudget 单切片、source 为可中断迭代器 —— **全真**。
- 说明：`slice_wall 27.6ms ≪ 20s`；20.56MB < 64MiB，故默认 caps 下 files 是主导维度但未达 20000（1e4 全在一片）。

### 1.3 注入 ratio（case `CAD14_RATIO`）

- 公式：`injection_p95_during / injection_p95_idle`（分子=对账期、分母=空闲）。
- 后台：**产品 `reconcile_walk` 在独立线程**、独立 read-only 可见连接上持续跑（1e4 已提交）；采样期实测后台 walk **与采样窗口重叠**（`overlapped=true`，`last_files=10000`；本次一整个长 walk 横跨采样窗，iters=1）。
- REAL = `build_segment(index, ids, watermark, max_items=500, validate=False)`；PROXY = `MemoryIndex.range_query(...)`。
  - bounded ids = 100；full ids = 10000。

| 工作负载 | 标签 | idle p95 (ms) | during p95 (ms) | ratio |
|---|---|---:|---:|---:|
| proxy_bounded（`range_query(scope='seg005')`, ~100 行） | PROXY | 0.140 | 0.124 | **0.882** |
| proxy_full（`range_query()`，1e4 行） | PROXY | 7.135 | 6.052 | **0.848** |
| real_bounded（`build_segment` 100 ids） | REAL | 0.435 | 0.453 | **1.040** |
| real_full（`build_segment` 10000 ids） | REAL | 16.407 | 17.533 | **1.069** |

- 红先证 / 对照：无后台 ratio ≈1（`proxy_bounded 0.996 / proxy_full 0.986 / real_bounded 1.383 / real_full 1.080`）；高负载控制可 **>2**（`proxy_full 2.944 / real_full 2.930`，`real_bounded 35.9`）→ 判据可红可绿、非恒真。
- 本轮产品对账负载（sqlite 扫描 + 采样线程 GIL 交错）在 1e4 下**未把 in-memory 注入拖慢**（ratio 0.85–1.07）；如需更强后台压力，属后续加压设计，不是本轮结论。

### 1.4 RSS（case `CAD14_RSS`）

- `rss_before=26.55MB` → `rss_after/peak=102.17MB`；`avail=11765MB`；psutil 可用。峰值 **102.2MB ≪ 1024MB**。

---

## 2. WP-08（GC / pack retention / fs 退役）

### 2.1 GC 端到端（case `WP08_GC`）

| 侧 | 关键数据 |
|---|---|
| RED（monkeypatch 回旧判据 `sha256(raw)==oid`） | `gc1_aborted=true`, `code=CUI-E-226`, `reason=hash_mismatch`, `abort_oid=bd08d43f…`（一个 CAS 对象；旧判据对任意适配器 CAS 对象恒假，故不一定是 blob）；tombstoned=0、swept=0；dead blob 与旧 root 仍在 |
| GREEN（现行 `_cas_digest_ok`） | gc1 不中止、tombstoned=2（dead blob+旧 root）；gc2 swept=2；`dead_blob_present=false`、`live_blob_present=true`、`old_root_present=false`、entries=`[b,c,d]`、`verify_after=true`、live 可读 |

- 红先证：RED 中止 226 而 GREEN 不中止 → 判据有区分力。器械自检：RED/GREEN GC 均实际运行、RED `abort_oid` 非空。
- 注：我最初的自检假设「RED abort_oid 必为 blob」被证伪（实际首个失败对象可为 node/pack），已改为「abort_oid 非空」并记录 `is_blob` 为数据——这是探针自检修正，非产品问题。

### 2.2 pack retention（case `WP08_PACK`）

| 侧 | 数据 |
|---|---|
| RED 不压缩（`COMPACT=0`, max_chain=3, applies=12） | 链深 `1,2,…,13`，final **13**（无界增长） |
| GREEN 自动压缩 | 链深 `1,2,3,1,2,3,…,1`，max **3**，final **1** |
| 显式 `compact_packs`（对 13 链） | `chain_before=13 → chain_after=1`，**root_hash 不变**，verify ok、entries `[a,b,c,d]` 保持、get 通过；随后 GC swept **38** 个孤儿，旧 pack head 不存在 |
| 1e4 规模（默认 max_chain=8） | build 0.374s；10 次 apply 链深 `1..8,1,2`（max **8**/final **2**）；`compact_packs` 2→1（0.582s）、root_hash 不变、verify ok、entries **10000** |
| 旧 reader v1–v4 | 持久化→只读重开→新 `RootTree`：v1(fmt1)、v2(fmt2)、v3(fmt3)、v4(fmt4, pack chain 1) **entries+verify+proof 全部真读通过** |

- 红先证：RED final 13 > GREEN max 3；显式压缩 13→1。器械自检：链深由真实 `cbor` 解码 `prev` 逐节读取；旧 reader 为真实持久化-重开读取（非内存对象直读）。

### 2.3 fs 退役（case `WP08_FS`）

| 断言 | 结果 |
|---|---|
| GREEN 标志关闭：`put_blob/get_blob`、`write_root/read_root` 往返 | 真 |
| RED `FS_RETIRED=1`：可写 open / 已开实例写 / fs runtime 创建 | 均 `CUI-E-506` + `FS_RETIRED` |
| 只读检查通道（`read_only=True`） | 允许且 root 往返成立 |
| fs runtime `verify` / `rollback`（退役态） | 均 `CUI-E-506` + `FS_RETIRED`；关闭标志后 `verify` 正常 |
| sqlite 后端（标志=1） | `state=ready`、`verify` 正常、无 `FS_RETIRED` |

- 红先证：标志关时写成功、开时写被拒（discriminates）。器械自检：`flag_off_observed=false`、`flag_on_observed=true`、三处 red code 均 `CUI-E-506`。

---

## 3. F40 六值 / 证据

唯一入口：`test_reports/_harness/test_entry_adapter.py`，参数 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP08_WIRING"`，`--cwd D:\eureka_agent`。

| case | F40 状态 | wall_actual | exit | 证据目录 |
|---|---|---:|---:|---|
| CAD14_PREEMPT | PASS | 2.07s | 0 | `probe/evidence_f40/cad14_preempt/` |
| CAD14_SLICE | PASS | 1.572s | 0 | `probe/evidence_f40/cad14_slice/` |
| CAD14_RATIO | PASS | 4.671s | 0 | `probe/evidence_f40/cad14_ratio/` |
| CAD14_RSS | PASS | 2.078s | 0 | `probe/evidence_f40/cad14_rss/` |
| WP08_GC | PASS | 0.535s | 0 | `probe/evidence_f40/wp08_gc/` |
| WP08_PACK | PASS | 3.648s | 0 | `probe/evidence_f40/wp08_pack/` |
| WP08_FS | PASS | 0.531s | 0 | `probe/evidence_f40/wp08_fs/` |

- 六值计数：`PASS 7 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`。
- **F40 `PASS` 语义** = 探针在墙内自然结束（exit 0），**不是**产品 PASS/FAIL 判定；产品侧只给数字，判定归主线程/人类/Leaf-4。
- 每案证据含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`（适配器契约）。
- 探针层 `undecidable=[]`（7 案）。

---

## 4. RED / 器械自检汇总

| 指标 | GREEN（产品） | RED / 对照 | 自检成立 | 红先证 |
|---|---|---|---|---|
| preempt | 产品 walk，p95 0.621ms（20/20） | 参考 end-only，p95 12.486ms（20/20） | trigger 落在运行中、walk 观察到并提前停、RED 扫描满 | red>green 成立 |
| slice | 1×10000 / 27.6ms | sensitivity 10×1000；nobudget 1×10000 | 列表对齐、bytes 求和相等 | 预算维度可区分 |
| ratio | real_full 1.069 / real_bounded 1.040 | 无后台≈1；高负载 real_full 2.930 | bg 与采样重叠、`last_files=10000`、真实 `build_segment` validate=True 预检通过 | 判据可 >2、可≈1 |
| RSS | peak 102.2MB | — | psutil 可用、样本非空 | <1GB |
| GC | 不中止、回收 2 | 旧判据中止 226 | GC 实跑、abort_oid 非空 | red 中止 / green 不中止 |
| pack | 链 ≤3、1e4 ≤8 | 不压缩 1→13 | 链深真解码 | 13>3 |
| fs | 标志关写成功 | 标志开 `CUI-E-506` | 标志观测真、三 red code 一致 | 开/关可区分 |

---

## 5. 实际写过路径（全部在授权写面内）

- `test_reports/f37/drift/anchor-discovery/impl/wp08/probe/probe_wp08.py`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/probe/_summary.py`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/probe/LEAF3_REPORT.md`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/probe/results/{CAD14_PREEMPT,CAD14_SLICE,CAD14_RATIO,CAD14_RSS,WP08_GC,WP08_PACK,WP08_FS}.json`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/probe/evidence_f40/{cad14_preempt,cad14_slice,cad14_ratio,cad14_rss,wp08_gc,wp08_pack,wp08_fs}/**`

**未写**：产品 `modules/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点、其它 impl 子目录（`wiring/`、`pack_fs/`、`preempt_slice/`、`verify/` 均只读）。

---

## 6. UNDECIDABLE / 口径残留（交 GL-C / Leaf-4）

1. **preempt RED 为参考控制**：产品 `iter_oids_interruptible` 自带 256 行 chunk 级 cancel，使「产品只末端检查」的 RED 不可达；RED 用移除检查点的参考循环作反事实。GREEN 指标仍严格来自产品。是否接受此口径由主线程/人类裁。
2. **ratio during 的后台形态**：本轮后台为独立线程上**一次横跨采样窗的产品 `reconcile_walk`**（`overlapped=true`、`last_files=10000`、iters=1，因 GIL 交错该 walk 被拉长）。ratio 0.85–1.07；如需「多轮连续 walk」或更强后台压力，属后续加压设计。
3. **未跑 1e6 / dev / live / 独立核验**；1e6 性能回归与独立复算归 Leaf-4/后续。
4. 本报告**不判 PASS/FAIL、不宣称闭合**。
