# VERIFY_CAD14 · C-AD-14 补测独立核验（Leaf-V；不判 PASS/FAIL、不收口、不改产品）

- 日期：2026-11-16
- 角色：GL-C / C-AD-14 补测的**独立核验叶（Leaf-V）**，叶；**只核验**，不判 PASS/FAIL、不收口、不改产品
- 被核验对象：`impl/wp08/preempt_slice/`（Leaf-M 测量叶）
- 独立 harness：`impl/wp08/verify/independent_cad14.py`（**新写，未 import / 未复用 `probe_cad14.py` 的代码或断言**；仅消费产品 `u0_anchor_index` / `u0_injection_formatter` 作为被测对象）
- 口径来源（原文已读）：`C_AD_14_METRIC_ALIGNMENT.md`；`lifecycle-plan.md:40/479-494`；`L4_reconcile-multi.md:112-122/128-138/199-214`

---

## 0. 结论先行（仅「可复现/是否一致/UNDECIDABLE」，不判 PASS/FAIL）

1. **数字可复现且与测量叶一致（噪声内）**：preempt（green ≪ red）、slice（gate 1 片 / sensitivity 10 片）、ratio（`real_full` 在**三跑两会话**内稳定 ~2.13–2.24）、RSS（~47–48MB）均独立复现。**代码事实与测量叶自述一致，无矛盾项**。
2. **唯一实质差异在绝对量级、不在结论方向**：我 RED preempt p95=136ms、测量叶=178ms；green p95=1.28ms vs 1.50ms。差异来自**各自校准的合成每文件成本**（我整轮 ~150ms，测量叶 ~190ms），**机制判据（64 files/4MiB/1s 抢占点、预算截断）不受影响**，green↔red 仍差 ~100×。
3. **口径级 UNDECIDABLE（非测量缺陷，语义边界）**：preempt/slice/ratio/RSS 均在**参考循环（reference_loop, NOT wired product）**上测量；产品当前**无 reconcile/preempt 接线**。故「数字」可复现，但「产品 C-AD-14 是否成立」在**产品真实循环落地前仍为 `UNDECIDABLE(implementation=reference_loop)`**——本核验不改写这一边界。
4. 本文件**不含任何 PASS/FAIL 判定**；四锚门值（p95≤50ms / ratio≤2.0 / slice≤20s / RSS<1GB）的判定交 GL-C / 主线程 / 人类。

---

## 1. 代码事实核对（读 `probe_cad14.py` 原文，`file:line`）

| # | 待核事实 | 原文位置 | 核对结果 |
|---|---|---|---|
| 1 | 抢占点 = 每 64 files / 4 MiB / 1 s **先到**，并检查取消令牌 | 常量 `probe_cad14.py:44-46`（`PREEMPT_CHECK_FILES=64` / `PREEMPT_CHECK_BYTES=4*1024*1024` / `PREEMPT_CHECK_S=1.0`）；检查逻辑 `:236-246`（`files % check_files == 0 or (total_bytes-bytes_at_last)>=check_bytes or (t-last_t)>=check_s` → `if event.is_set(): stopped=True; t_stop=now(); break`） | ✅ 一致：三条件先到即查 `threading.Event`；`bytes_at_last`/`last_t` 在检查处重置（`:241-242`） |
| 2 | 触发线程在运行中置位并可记 `t_trigger` | `_trigger_thread` `:263-273`（`box["t_trigger"]=now()` → `event.set()`）；主线程 `:300-302`（`t_start` → `th.start()` → `reference_loop` 在主线跑） | ✅ 一致：触发线程并发运行、`event.set()` 后主循环在抢占点读到；`t_trigger` 单独记录 |
| 3 | RED 确为「仅 slice 结束检查」 | `:346`（`run_series(..., 10**9, 10**18, 10**9)`）；循环末尾兜底 `:250-252`（`if event is not None and not stopped and event.is_set(): stopped=True; t_stop=t_end`） | ✅ 一致：in-loop 检查永不触发（阈值 1e9），仅循环结束（=一片结束）检查 |
| 4 | slice 按 files/bytes/time 上限截断（任一先到） | 常量 `:47-49`（20000 / 64MiB / 20s）；`run_slices` `:384-393`（`files>=file_cap` / `bytes_>=byte_cap` / `wall>=wall_cap` → `break`） | ✅ 一致：逐文件边界检查三预算，先到即结束当前 slice |
| 5 | real 确实调用 `u0_injection_formatter.build_segment`（非 `range_query`） | `:537-540`（`real_bounded`/`real_full` → `fmt.build_segment(..., max_items=500, validate=False)`）；proxy `:533-536`（`index.range_query(...)`） | ✅ 一致：real 走 `build_segment`，proxy 走 `range_query`，未互替 |
| 附 | `open_index(0)` → `MemoryIndex` | probe `:154`；产品 `u0_anchor_index.py:1933-1934`（`hint<=cache_limit` → `MemoryIndex(cache_limit=limit)`，默认 `CACHE_LIMIT_DEFAULT=100_000`） | ✅ 一致：10k 行走内存后端 |
| 附 | `build_segment` 为点查、不整表扫 | 产品 `u0_injection_formatter.py:254-313`（`:283` `index.get_anchor(anchor_id)  # point lookup only; never a table scan`） | ✅ 一致：real 每 id 点查 |
| 附 | `range_query` 语义 | 产品 `u0_anchor_index.py:769-803`（`scope=None` 扫全部行 `:789-801`；带 scope 走 `_by_scope` 桶） | ✅ 一致：`proxy_bounded` 走桶，`proxy_full` 全扫 |

> **代码事实与测量叶 `LEAF_M_REPORT.md` §1 一致，未发现矛盾。**

---

## 2. 独立复跑数字 vs 测量叶数字（并列，不挑选）

> 我的 harness = `verify/independent_cad14.py`，p50/p95/max 用独立 `pctl`（`ceil(q·n)-1`）；语料同为合成 1e4 行（`open_index(0)` + `upsert`），bytes=5,370,000。**未复用测量叶断言。**

### 2.1 preempt latency（trigger → 停在抢占点，ms）

| 系列 | Leaf-M（n=20）p50/p95/max | Leaf-V（n=24）p50/p95/max | 一致性 |
|---|---|---|---|
| GREEN（64 files/4MiB/1s） | 0.8970 / 1.4982 / 1.7289 | 0.7118 / **1.2820** / 1.4679 | 同量级（~1ms 级），green≪red |
| RED（end-only） | 154.5500 / 178.3953 / 191.9114 | 119.6825 / **136.1651** / 137.6662 | 同量级（~100–200ms）；green↔red ~100× |

- 器械自检（我的）：GREEN 与 RED 各 **24/24 valid rounds**；`event_set_in_run` 全 true；`t_trigger<t_stop`；`iters>0`；触发线程 join 后均非 alive。→ **观测动作确在运行中发生**。
- 绝对差来源：我 `work_rounds=150`（整轮 ~189ms），测量叶 `work_rounds=172`（整轮 ~175ms）；RED≈剩余整轮时长，故 RED 绝对值随合成成本线性变化。

### 2.2 slice budget（files≤20000 / bytes≤64MiB / wall≤20s）

| 场景 | Leaf-M | Leaf-V | 一致性 |
|---|---|---|---|
| gate：slices_total | 1 | 1 | ✅ |
| gate：首片 wall / files / bytes | 208.3472ms / 10000 / 5,370,000 | 173.1994ms / 10000 / 5,370,000 | ✅（wall 随整轮成本差） |
| gate：round_wall_s / hit | 0.2084s / null（reached_end） | 0.1732s / null（reached_end） | ✅ 未触预算 |
| sensitivity（files=1000）：slices_total | 10 | 10 | ✅ |
| sensitivity：首片 wall / files / bytes / hit | 19.1879ms / 1000 / 537,000 / `files` | 18.2755ms / 1000 / 537,000 / `files` | ✅ 按 files 截断 |
| RED file-budget（放大 25000） | on 首片 20000（2 片）/ off 25000（1 片）/ `discriminates=true` | on 20000（2 片）/ off 25000（1 片）/ `discriminates=true` | ✅ 判据可区分 |

- 器械自检：每片 `files>0`、`bytes>0`、`wall≥0`；`files_total=10000`（gate/sensitivity）；`hit` 与 `reached_end` 逐片记录。
- 明确的非门值项：sensitivity 的 files=1000 仅为**多片演示**；测量叶另有 wall demo(0.15s) 亦为**机制演示**，门仍 20s（我未复跑 wall demo，不纳入对比）。

### 2.3 ratio = during p95 / idle p95（bounded/full × proxy/real）

| workload | 标签 | Leaf-M run1 | Leaf-M run2 | Leaf-V（本次） | 一致性 |
|---|---|---|---|---|---|
| proxy_bounded | PROXY | 1.3889 | 1.2004 | **1.3262** | ~1（亚毫秒噪声） |
| proxy_full | PROXY | 1.1115 | 1.2836 | **0.9744** | ~1–1.3 |
| real_bounded | REAL | 0.9841 | 1.4997 | **0.9251** | ~1（亚毫秒噪声） |
| real_full | REAL | 2.1346 | 2.2404 | **2.1676** | **稳定 ~2.1–2.2（三跑）** |

- 读法（只描述）：bounded 段 ratio 在 ~1 附近但**绝对值亚毫秒、噪声大**；`real_full` 三跑稳定 ≥2.1；`proxy_full` ~0.97–1.28 → **proxy 与 real 不可互替**（与对齐文档 I-4 一致）。
- RED：no-bg（real_full）Leaf-M 1.0259 / run2 0.9552 / Leaf-V 1.0499（≈1）；heavy（real_full）Leaf-M 2.1725 / run2 2.0963 / Leaf-V 2.9271（>2）。→ ratio 判据**非恒真**。

### 2.4 RSS

| 项 | Leaf-M | Leaf-V |
|---|---|---|
| RSS case（workloads+slice 后） | 48.184 MB | 47.402 MB（before 44.152） |
| M1 进程峰值 | 44.594 MB | 43.820 MB |
| M3 进程峰值 | 48.180 MB | 48.031 MB |
| psutil | 7.2.2 可用 | 7.2.2 可用 |

- 均远低于 `<1GB`；psutil 可用，**非降级**。

---

## 3. RED / 器械自检汇总（我的）

| 指标 | GREEN | RED | 区分力 |
|---|---|---|---|
| preempt p95 | 1.282 ms | 136.165 ms | ~106×（非恒真） |
| slice（放大 25000） | 预算 ON 首片 20000 / 2 片 | 预算 OFF 首片 25000 / 1 片 | 可区分 |
| ratio（real_full） | during/idle 2.168 | no-bg 1.050 / heavy 2.927 | 可变化（非恒真） |

- 器械自检（观测动作发生性）：preempt 触发均在运行中置位（24/24）；slice 逐片 `files/bytes>0`、`files_total` 守恒；ratio 四 workload 各 25 样本、`real_validate_true_ok=true`、后台线程实际运行（bg 2.30s / heavy 2.24s）。

---

## 4. 反 D-T 审计

| 项 | 判定 | 说明 / 影响 |
|---|---|---|
| **GIL / 计时抖动** | **D-T4（是）** | during 分子来自纯 Python 参考循环与纯 Python 注入路径**争 GIL**；ratio 反映双 Python 线程争用，**非产品多核并发语义**。两会话同构 → 可复现，但不等于产品 CPU 行为。 |
| **合成语料** | **D-T3（部分）** | body_hash 由 path 派生、无真实文件、仅 1e4 行（未跑 1e6/dev/live）。测量叶同口径 → 一致性成立；但**外推到真实语料/1e6 不成立**。 |
| **reference-loop vs product** | **D-T3（部分，关键）** | 两会话均测 reference_loop；产品**无 reconcile 接线**。数字是**机制语义**证据，**非产品 C-AD-14 证据**（见 §0-3）。 |
| **触发延迟是否真在运行中** | **通过（无 D-T）** | GREEN/RED 各 24/24 `event_set_in_run=true`、`t_trigger<t_stop`、`iters>0`；触发线程 join 后非 alive。 |
| **RED 是否恒真** | **非恒真（通过）** | green↔red ~106×；slice on/off 首片 20000 vs 25000；ratio no-bg≈1 vs heavy>2。三者均可变。 |
| **代理/real 是否互替** | **不可互替（符合 I-4）** | `real_full` 2.17 vs `proxy_full` 0.97；`real` 走 `build_segment` 点查+排序，`proxy` 走 `range_query` 桶/全扫，语义不同，三行不能替代。 |
| **`>100×` 差异是否合理** | **合理** | green ~1.28ms ≈ 一个 64-file 检查间隔（我 `work_rounds=150` → 64 files ≈ 1.2ms）；red ~136ms ≈ 一整轮 10k 通过时长（~150ms）。物理自洽。 |
| **D-T1（oracle 恒真/恒假）** | **未见** | 三 RED 均有区分力。 |
| **D-T2（器械缺陷）** | **未见** | 证据 9 件齐、无 orphan、machinery 全 valid、`real_validate_true_ok=true`。 |
| **D-T5（stale/契约漂移）** | **未见** | 产品 `u0_anchor_index` / `u0_injection_formatter` 现读即存在且签名匹配。 |

- **对数字解释的影响**：preempt/slice 的**机制判据方向**可靠；**绝对量级**随合成每文件成本变化，不可当产品吞吐。bounded 段 ratio 因亚毫秒噪声不宜精确引用；`real_full` 的 ~2.1–2.2 信号稳定可引用（但受 GIL 口径约束）。

---

## 5. 残差与 UNDECIDABLE

- **无测量级 UNDECIDABLE**：我的 `independent_result.json.undecidable=[]`；real `validate=True` 通过、psutil 可用。
- **口径级 UNDECIDABLE（继承，非本核验可消除）**：产品无 reconcile/preempt 循环 → 「产品 C-AD-14 四项是否成立」在真实循环落地前不可判定（`UNDECIDABLE(implementation=reference_loop)`）。preempt 的 `≤50ms`、slice 的 `≤20s` 均为**参考循环**上的可复现量，不能直接当产品判定证据。
- **未复跑项**：测量叶 slice 的 wall-budget(0.15s) 机制演示我未单独重跑（只复跑了 file-budget RED）；不影响 gate/sensitivity 与预算截断结论。
- **失效条件**：产品接入真实 reconcile 循环，或 `u0_anchor_index.MemoryIndex` / `u0_injection_formatter.build_segment` 读面/schema 变化，则本核验需重测。

---

## 6. F40 六值 / 证据路径

- 入口：`test_reports/_harness/test_entry_adapter.py`（唯一入口）
- run：`run_id=20261115T235714Z_27572`，`counts={PASS:5, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`，`wall_actual_total=17.184s`
  - 各 case wall：M1=5.711s / M2=2.597s / M3=6.752s / RSS=1.565s / MERGE=0.524s
- 证据根：`impl/wp08/verify/evidence_f40/`（`summary.json` + `01..05_independent_cad14.py/<result.json,time_wall.json,preflight.json,cmd.json,stdout.log,stderr.log,progress.txt,resources.json,orphans.json>`；`orphans=[]`）
- >30s 重活锁：**未使用**（各 case <7s，无 1e6/1e7、无 >30s 磁盘重活）。
- 说明：F40 `PASS` 仅表示「探针在墙内自然结束、exit 0」，**不代表 C-AD-14 判定**。

---

## 7. 实际写过的路径

仅写本叶授权写面 `test_reports/f37/drift/anchor-discovery/impl/wp08/verify/`：

- `independent_cad14.py`（独立 harness）
- `independent_M1.json` / `independent_M2.json` / `independent_M3.json` / `independent_RSS.json` / `independent_result.json`
- `evidence_f40/**`（本轮 F40 证据）
- `VERIFY_CAD14.md`（本文件）

**未写**：产品代码、测量叶 `preempt_slice/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 AGENTS.md / current-note.md、工作区根 `landing/`。
