# C-AD-14 补测（preempt / slice / ratio / RSS）— 测量记录

- 日期：2026-11-15
- 角色：GL-C（测量记录；**不判 PASS/FAIL、不选门、不改产品**）
- 口径依据：`C_AD_14_METRIC_ALIGNMENT.md`；定义源 `lifecycle-plan.md:40/494`、`L4_reconcile-multi.md:116-122/135-138/207-214`
- 交付性质：**补测缺失两项（preempt latency / slice budget）+ ratio 双报**；结论交主线程/人类裁。
- 测量实现：**`implementation = reference_loop (L4 mechanics; NOT wired product)`** —— 产品尚无接线的 reconcile/preempt 循环；preempt/slice 是在按 L4 机制实现的**参考循环**上测量（按 files/bytes/time 切片 + 抢占点每 64 files / 4 MiB / 1 s 先到检查取消令牌）。**不得**据此宣称产品已具备该循环。
- 语料：`open_index(0)` → `MemoryIndex`，合成 **10,000** 行；`bytes=5,370,000`（`scope` 分组 `seg000..seg099`）。
- 双测量源（并列，不挑选）：
  - 测量叶：`impl/wp08/preempt_slice/`（`probe_cad14.py`、`results*.json`、`FOUR_METRIC_TABLE.md`、`LEAF_M_REPORT.md`）
  - 独立核验叶：`impl/wp08/verify/`（`independent_cad14.py`、`independent_*.json`、`VERIFY_CAD14.md`）

---

## 1. 四项指标同一口径表

### 1.1 preempt latency（抢占触发 → 停在抢占点；ms）

| 运行 | 样本 | p50 | p95 | max | 说明 |
|---|---:|---:|---:|---:|---|
| **GREEN**（64 files / 4 MiB / 1 s 抢占点）· 测量叶 | 20 | 0.897 | **1.498** | 1.729 | 触发延迟实测 11.75–49.65ms |
| **GREEN** · 独立核验 | 24 | 0.7118 | **1.2820** | 1.4679 | 同量级、方向一致 |
| **RED**（仅 slice 末检查）· 测量叶 | 20 | 154.55 | **178.40** | 191.91 | 对照，证判据有区分力 |
| **RED** · 独立核验 | 24 | 119.6825 | **136.1651** | 137.6662 | 红/绿 ~106× |

> 两者 GREEN 均远低于参考门 `preempt p95≤50ms`，RED 对照显著高于门（用于证明**判据非恒真**）。**本文件不作 PASS/FAIL 判定。**
> 器械自检：触发确在运行中置位、`t_trigger<t_stop`、循环迭代>0、样本数一致（测量叶 20/20；独立 24/24）。

### 1.2 slice budget（对账单片预算；不是单次调用墙）

| 配置 | 测量叶 | 独立核验 | 说明 |
|---|---|---|---|
| **gate**（files≤20,000 / bytes≤64 MiB / wall 硬墙 20s） | slices=1；首片 wall **208.35ms**；files 10000；bytes 5,370,000；round 0.2084s | slices=1；首片 wall **173.20ms**；files 10000；bytes 5,370,000；round 0.1732s | 语料耗尽（非预算截断）；10k<20k、5.37MB<64MiB |
| **sensitivity**（files 上限=1,000；**门未改**） | slices=**10**；首片 19.19ms / 1000 / 537,000 | slices=**10**；首片 18.28ms / 1000 / 537,000；hit=`files` | 机制演示，非门值 |
| **RED**（file-budget，放大 25k） | ON 首片 20,000（2 片）vs OFF 25,000（1 片） | 同（`discriminates=true`） | 证明预算判据有区分力 |

> `slice≤20s` 是**对账单片硬墙**，不是测试窗（测试案墙 ≤120s）。两套 harness 均未触及 20s（一个 slice 即语料耗尽）。

### 1.3 ratio = `injection_p95_during / injection_p95_idle`（bounded / full × proxy / real）

| 注入工作负载 | 测量叶 ratio | 独立核验 ratio | 标注 |
|---|---:|---:|---|
| **proxy_bounded**（`MemoryIndex.range_query(scope=…)`，~100 行） | 1.3889 | 1.3262 | **PROXY** |
| **proxy_full**（`range_query()`，1e4 行） | 1.1115 | 0.9744 | **PROXY** |
| **real_bounded**（`build_segment(ids=100, max_items=500, validate=False)`） | 0.9841 | 0.9251 | **REAL**（真实 InjectionSegment builder） |
| **real_full**（`build_segment(ids=10000, max_items=500, validate=False)`） | 2.1346（复跑 2.2404） | 2.1676（三跑两会话稳定 2.13–2.24） | **REAL** |

> `ratio` 公式 = 分子「对账期注入 p95」/ 分母「空闲注入 p95」；门方向 **≤2.0**（参照）。**本文件不判定。**
> **bounded ≠ full、proxy ≠ real，互不可替代**（D-T4）：bounded 段 p95 亚毫秒级，噪声占比大；`real_full` 稳定 >2，`proxy_full`/`real_bounded` ≈1。RED：无后台循环 ratio≈1（0.91–1.10）、高负载 ratio 2.10–2.17（可变，非恒真）。

### 1.4 RSS（进程常驻）

| 测量叶 | 独立核验 | 说明 |
|---|---|---|
| 48.184 MB（M1 44.594 / M3 48.180） | 47.402 MB（before 44.152；M1 43.82 / M3 48.03） | psutil 7.2.2 可用；远低于参考门 1GB |

---

## 2. proxy / real 标注（本文件唯一的「真/假」区分）

| 指标 | 本轮测量性质 |
|---|---|
| preempt p95 | **reference_loop**（L4 抢占点机制的参考实现；**非产品**）。测量的是「触发→停在抢占点」的让路延迟。 |
| slice wall/files/bytes | **reference_loop**（L4 预算切片机制的参考实现；**非产品**）。gate 与 sensitivity 分列。 |
| ratio | 分子/分母的「注入」有两种：**PROXY**=`MemoryIndex.range_query`；**REAL**=`u0_injection_formatter.build_segment`（真实 InjectionSegment、`validate=False`；另 `real_validate_true_ok=true`）。两者**分列**。 |
| RSS | 进程真实 RSS（非代理）。 |

---

## 3. UNDECIDABLE / 不可当产品证据

- 测量级：**无 UNDECIDABLE**（real `build_segment(validate=True)` 通过；psutil 可用）。
- **口径级（关键）**：产品**无 reconcile/preempt 接线** ⇒ 「产品 C-AD-14 四项是否成立」= **`UNDECIDABLE(implementation=reference_loop)`**。本文件数字可复现，但**不构成产品判定证据**，也不代表产品已实现让路机制。
- 未复跑：测量叶的 wall-demo（0.15s，仅机制演示）。
- 未跑：1e6 / 真实文件语料 / dev / live（按要求）。

---

## 4. 器械自检 / 红先证 / D-T 审计

- **器械自检**：preempt 触发在运行中置位、`t_trigger<t_stop`、迭代/样本计数一致；slice 预算截断可观测；ratio 采样重叠轮次非 0；RSS 有限。
- **红先证**：preempt RED（末检查，+100×）；slice RED（25k ON vs OFF）；ratio RED（no-bg≈1 / heavy>2）——均非恒真。
- **D-T 审计**：
  - `D-T4`（计时/GIL）：bounded ratio 亚毫秒抖动、纯 Python 争用口径；绝对量级随合成每文件成本变化（测量叶 vs 独立校准不同）。
  - `D-T3`（合成语料 / reference-loop ≠ 产品）：1e4 合成、非真实 D2/文件系统。
  - 未发现 `D-T1/D-T2/D-T5`（判据可红、器械/证据无漂移）。

---

## 5. 结论边界（不判 PASS/FAIL）

- 本文件给的是**同一口径下的可复现测量数字**（测量叶 + 独立核验并列），用于补齐 C-AD-14 缺失的 preempt / slice 两项，并双报 ratio 的 proxy/real。
- **不判 PASS/FAIL、不选门、不选代理**；`preempt/slice` 的 reference_loop 性质、注入 proxy/real 的口径选择、以及「是否要求产品接线后再判 C-AD-14」，均交**主线程/人类裁**。
- 证据路径：
  - `impl/wp08/preempt_slice/{probe_cad14.py,results.json,results_M1|M2|M3|RSS.json,FOUR_METRIC_TABLE.md,LEAF_M_REPORT.md,evidence_f40/**}`
  - `impl/wp08/verify/{independent_cad14.py,independent_*.json,VERIFY_CAD14.md,evidence_f40/**}`
