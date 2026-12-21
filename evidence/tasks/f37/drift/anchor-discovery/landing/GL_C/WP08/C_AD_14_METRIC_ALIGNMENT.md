# C-AD-14 指标口径对齐（只读分析；不判 PASS/FAIL、不选代理）

- 日期：2026-11-15
- 角色：GL-C（只做口径对齐；交主线程/人类裁）
- 性质：**描述性对齐**，不改阈值、不改产品、不跑重活；**不产生 PASS/FAIL**，**不裁定代理**。
- 读取来源（原文，未采信摘要）：
  - `.trae/specs/f37-anchor-discovery/checklist.md:45`
  - `.trae/specs/f37-anchor-discovery/spec.md:482`
  - `.trae/specs/f37-anchor-discovery/topology.md:501/507`
  - `.trae/specs/f37-anchor-discovery/lifecycle-plan.md:40/494`
  - `test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L4_reconcile-multi.md:116-122/135-138/207-214`
  - WP-08 证据：`landing/GL_C/WP08/WM_CAD14_ROUND.md`、`impl/wm/LEAF3_REPORT.md`、`impl/wm/verify/{VERIFY_WM.md,independent_result.json}`

---

## 1. 四锚 C-AD-14 原文（逐字）

**checklist.md:45**
> `| **C-AD-14** | 让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 四指标探针 | 四项同时成立才可声明 | 未测 |`

**spec.md:482**
> `| **C-AD-14** | 对账让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 | 探针四指标 | PASS/FAIL/UNDECIDABLE |`

**topology.md:501（WP-08 验收判据）**
> `C-AD-14（preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB **四项同时**成立）`

**topology.md:507（WP-08 时间墙）**
> `对账 slice ≤20s、四项指标探针单案 ≤120s；1e6 性能回归 whole ≤300s；…；stall 30s；RSS<1GB；avail≥6144MB`

> **结论（口径方向）**：四锚与 `lifecycle-plan.md:40/494` 对 ratio 与 slice **均为 `≤`**（`ratio≤2.0`、`slice≤20s`），**不是 `≥`**。任务描述中的「`ratio≥2.0`、`slice≥20s`」与原文不符；**无需改阈值 / 改方向**。

---

## 2. 规范定义（来自 lifecycle-design 源）

> 四锚只给阈值；逐项语义以 `lifecycle-plan.md:494` 与 `lifecycle/drafts/L4_reconcile-multi.md` 为准（同一 WP-08 的四项判据）。

| 指标 | 规范定义（分子/分母/单位） | 门方向 | 原文依据 |
|---|---|---|---|
| **preempt p95** | `preempt_latency_ms.p95`：从**抢占触发**（注入/prompt 在飞、checkpoint 发布在飞、距人类输入<2s、avail<6144MB 或 RSS>1GB）到对账**停在抢占点**（每 64 files / 4 MiB / 1 s，三者先到）的**让路延迟**；单位 ms。次级：max≤200ms | **≤50ms** | L4:135-137、207、214 |
| **注入 ratio** | `injection_p95_during / injection_p95_idle`：**分子 = 对账期注入 p95**，**分母 = 空闲注入 p95**；单位比值（无量纲）。即「对账把注入拖慢的倍数」 | **≤2.0** | L4:209（列表）/ **214（机器判据，权威：during/idle）**；lifecycle-plan:40/494 |
| **slice** | 后台对账**单片预算**：files ≤20,000/片、bytes ≤64 MiB/片、time 软墙 15s / **硬墙 20s**；整轮 ≤300s；**任一维度先到即 slice 结束**。门量 = `slice_wall`；单位 s | **≤20s** | L4:116-122、210、214；topology:507 |
| **RSS** | 本进程常驻内存；单位 MB/GB | **<1GB** | L4:135（触发）、214 |

> **slice 不是「20s 测试窗」**：`slice≤20s` 是**对账单片的硬墙**；测试执行的时间墙是另一条——「四项指标探针单案 ≤120s」（topology:507）。两者不得混用。

---

## 3. 两套代理在同一口径下的数值表

> 证据中「preempt p95」「slice」两个**标签与规范语义不一致**（见 §4），故下表同时列出「证据里测的量」与「规范对应量（是否已测）」。

| 代理（粒度） | 证据 `preempt_p95_ms`（实为**对账期查询 p95**） | 证据 `idle_p95_ms`（空闲查询 p95） | 证据 ratio = during/idle（**符合规范公式**） | 证据 `slice_s`（实为**单次 reconcile 调用墙**） | RSS (MB) | 规范四大项是否已按语义测到 |
|---|---:|---:|---:|---:|---:|---|
| 有界段 ~100 行（独立 GATE；`bounded_segment`） | 0.0791 | 0.1260 | **0.628** | 4.43e-05 s（44.3 µs） | 56.3 | ratio 公式对（代理 workload）；**preempt 语义未测**；**slice 预算语义未测**；RSS 对 |
| ~1000 行（独立 CROSSCHECK / Leaf-3 近似） | 1.9016（Leaf-3：1.8116） | 1.5168（Leaf-3：2.0565） | **1.254**（Leaf-3：0.8809） | 2.89e-05 s（28.9 µs）（Leaf-3：30.7 µs） | 56.4（Leaf-3：42.1） | 同上 |
| 满扫 1e4 行（独立 STRESS；`full_scan_1e4`） | 24.69 | 8.79 | **2.811** | 2.95e-05 s（29.5 µs） | 60.2 | 同上 |

- 三行**共同点**：`slice_s` 均为一次 `reconcile_manifests` 调用的墙（~29–44 µs），远低于 20s；`RSS` 均远低于 1GB。
- 三行**差异点**：仅 `ratio`（during/idle）随代理粒度变化（0.628 → 1.254 → 2.811）；`preempt_p95_ms` 也随之变化（0.079 → 1.90 → 24.69），但它是**查询延迟**，不是规范 preempt 让路延迟。

---

## 4. 「四锚与证据」哪里不一致（仅口径/标签）

| # | 不一致 | 说明 |
|---|---|---|
| **I-1** | **阈值方向误记** | 任务/部分转述写 `ratio≥2.0`、`slice≥20s`；四锚与 lifecycle-plan **原文均为 `≤`**。方向应以 `≤` 为准；**阈值不变**。 |
| **I-2** | **`preempt p95` 标签错位** | 证据的 `preempt_p95_ms` 测的是「对账期**查询/注入代理** p95」，而规范 `preempt p95` = **抢占触发→停在抢占点**的让路延迟。二者语义不同，**证据数字不能直接对 `≤50ms` 的 preempt 门**；应改标签或在真实抢占点测量。 |
| **I-3** | **`slice` 标签错位** | 证据的 `slice_s` = 单次 `reconcile_manifests` 调用墙（µs 级），而规范 `slice` = **带 files/bytes/time 预算的后台对账单片**（≤20,000 files / ≤64 MiB / 硬墙 20s）。证据未覆盖预算/抢占点/游标机制，**不能作为 `slice≤20s` 的语义证据**；也**不是**20s 测试窗（测试墙是 120s）。 |
| **I-4** | **注入 workload 是代理** | 证据 ratio 的公式（during/idle）**符合规范**，但分子/分母的「注入」用的是 `u0_anchor_index.MemoryIndex.range_query`（`injection_proxy_label=PROXY`），**不是真实 `InjectionSegment` builder**；有界段（~100 行）接近 WP-01 注入段上界，满扫 1e4 是非保真上界。故 ratio 值**代理敏感**（D-T4），三行不能互相替代。 |
| **I-5** | **结论标签为「条件性」而非锚判定** | 现有证据 `unconditional=false` / `conditional PASS` 是**代理口径下的结论**；四锚的 PASS/FAIL/UNDECIDABLE 需在 I-2/I-3/I-4 对齐后才能判，当前不应写「无条件绿」也不应写「产品红」。 |

---

## 5. 修正建议（**不改阈值**；仅口径/标签/补测）

> 全部为「使证据与四锚对齐」的建议；**不选代理、不判 PASS/FAIL**，由主线程/人类裁定。

1. **保留阈值与方向**：`preempt p95≤50ms`、`ratio≤2.0`、`slice≤20s`、`RSS<1GB`；把任何 `≥` 转述更正为 `≤`。
2. **ratio 明示分子/分母**：`injection_p95_during / injection_p95_idle`（分子=对账期、分母=空闲），并在证据里以该字段名落盘（`injection_p95_idle_ms` / `injection_p95_during_ms` + `ratio`）。
3. **preempt 改名并补测**：现有「对账期查询 p95」改标签为 `injection_query_p95_during_ms`（探针量）；另加 `preempt_latency_ms{p50,p95,max}` 探针（在抢占点 64 files/4MiB/1s 检查取消令牌，测触发→停的延迟），据此对 `≤50ms`（max≤200ms）。
4. **slice 按预算语义测**：报告 `slice_wall_ms / slice_files / slice_bytes`，按 `≤20,000 files / ≤64MiB / 硬墙 20s`（任一先到即 slice 结束）；明确 `slice≤20s` 是**对账单片硬墙**，不是测试窗（测试案墙 ≤120s）。
5. **注入代理显式声明 + 待裁**：在证据中固定 `injection_proxy_label`，并把「用 `range_query` 代理 / 用真实 `InjectionSegment`」作为**口径选择**交主线程/人类；在裁定前，C-AD-14 只能记 `UNDECIDABLE(proxy_scope)`，不得记无条件 PASS/FAIL。
6. **RSS 保持不变**：`<1GB`；现有 ~42–60MB 远低于门。
7. **证据命名对齐四锚**：`reconcile_watermark.json` / 四指标探针（preempt/ratio/slice/rss）分文件落盘；保留 `verdict=UNDECIDABLE` 直至口径裁定。

---

## 6. 交付状态

- 本文件**不判 PASS/FAIL、不选代理**；为口径对齐与修正建议。
- 交主线程/人类裁决：①注入是否可用 `range_query` 代理；②preempt/slice 是否补真实抢占点/预算探针；③是否将 C-AD-14 记为 `UNDECIDABLE(proxy_scope)` 直至对齐。
