# E2 基准报告 **v2**（E2-REPORT · 修正版）

> **版本**：v2 · 2026-11-11 · 作者 **E2-REPORT**（统计与报告）· **修正执行 E2-FIX-1**。
> **同文**：`E2_REPORT.md` 与本文件同文（避免旧数字沿旧路径继续流通）；v1 原文保留于 `E2_REPORT_v1.html`（带 SUPERSEDED 横幅与 `[RETRACTED]` 内联标注）。
> **v2 相对 v1 只有三处实质变化**：① **W1:M2 判据量改为 `effective_events_per_s`，headline 由 175.5× 撤回并更正为 5.78×**（GN-004 HARD-1）；② **M2 计数单位重述为 turns 并披露预注册缺陷**（GN-004 HARD-2，见 `prereg/E2_prereg_amendment_1.json`）；③ 新增独立 verdict（`e2/verdict.json`，owner=E2-VERDICT）。
> **未变**：所有实测证据（字节）、阈值/门限、`E2_BENCHMARK_DESIGN.md`、`E2_prereg.json` 原文、全部负面/边界结论。
> **结论口径**：**整体 NOT_MET**；`G-ROUND-GO = false`。**不得**把本报告读成「超越基线」。

---

## 0. 修正摘要（先读）

| # | GN-004 发现 | v1 表述 | v2 表述 | 影响 |
|---|---|---|---|---|
| **HARD-1** | W1:M2 判据量错配 | 「M2 完成会话吞吐 0.267 → 46.8 cps（175.5×）」 | **「M2 有效事件吞吐 24.27 → 140.4 events/s（5.7857×，≈5.78×）」**；175.5× **撤回** | 方向/PASS **不变**，倍数由 ~175× 更正为 ~5.8× |
| **HARD-2** | 预注册硬断言与 closed-loop 冲突 | 「统一 completion（O3 已修复）」 | **「turns 口径重述 + 预注册缺陷 D-T1 披露」**；`per_session_cap` / `completed<=N` / `N==四分类` **对 E2 voided** | 不改任何数值；改口径诚实性 |
| SOFT-4 | 无独立 verdict | 报告自产自判 | **`e2/verdict.json`（owner=E2-VERDICT）** | 提供独立 provenance |

**整体结论不变：`NOT_MET`（W2:M1 FAIL 为决定性）。**

---

## 1. Headline（分 workload，不给单一合成倍数）

### W1 —— fake workload，**只证核架构**（不是语义 / 容量代理）

| 判据 | 结果 | 证据 |
|---|---|---|
| **M1 主核中断时延** | **551.5 ms → 26.5 ms（20.81× 更快）** | `baseline/fake_M1_v2/M1.baseline.json` → `treatment/fake_M1/M1.fixed.json` |
| **M2 有效事件吞吐**（判据量） | **24.27 → 140.4 events/s（5.7857×，≈5.78×）**；三 rep 24.2/24.2/24.4 → 144.0/154.2/123.0；95% CI **[5.041, 6.372]**；δ=**+1.0**；qmax **17 ≤ 40** | `baseline/fake_loop_v2_r{1,2,3}/M2LOOP.baseline.json` → `treatment/fake_loop_r{1,2,3}/M2LOOP.fixed.json`；`stats/e2_w1m2_recompute.json` |
| M2 辅助量（不判） | 核**处理轮次/秒** 0.2/0.2/0.4 → 48.0/51.4/41.0（closed-loop 每 turn 新建会话；**不作为吞吐倍数结论**） | 同上 `value.completed_turns_per_s` |
| **M3 每会话内存** | **全 N 在 manifest 门限内**（N=1/10/20/50/100；非改善主张，只主张不劣化） | `treatment/fake_M3a|b/M3.fixed.json` + `threshold_manifest.json` |
| **M4 崩溃恢复** | 受影响比 **1.0 (2/2) → 0.5 (2/4)**，fc/rb 均 true —— **但等分母不成立：2 ≠ 4 ⇒ `BLOCKED(seed_mismatch)`** | `baseline/fake_M4_v2/M4.baseline.json`、`treatment/fake_M4/M4.fixed.json` |

### W2 —— real `deepseek-flash` workload，**产品路径**

| 判据 | 结果 | 证据 |
|---|---|---|
| **M2 完成轮次吞吐** | **1.2 → 25.4667 完成轮次/秒（21.22×）**；三 rep 1.2/1.2/1.2 → 26.4/24.4/25.6；95% CI **[20.33, 22.00]** | `baseline/real_loop_v2_r{1,2,3}` → `treatment/real_loop_r{1,2,3}` |
| **SEM 语义等价** | **3/3 pass（无未登记偏离）**；6 维中仅 `seq_gapless_equal` 真实相等，其余 5 维按 registered deviation 登记 | `sem_compare_r{1,2,3}.json` |
| **M1 主核中断时延** | **485.0 ms → 2032.5 ms（4.19× 劣化）⇒ H1 在 W2 被证伪** | `baseline/real_M1_v2` → `treatment/real_M1` |
| **M3 / M4** | `[UNMEASURED]`（W2 不测） | `E2_prereg.json` `metrics_by_workload.unmeasured_declared` |

> **一句话**：W1 的核架构在中断时延与有效事件吞吐上大幅改善、内存不劣化，但崩溃恢复因等分母缺陷**不可判定**；W2 的轮次吞吐与语义等价通过，但**真实中断时延劣化 4.19×**。因此 E2 整体 `NOT_MET`。

---

## 2. 判定门摘要

| 门 | 状态 | 判据 / 观测 |
|---|---|---|
| M1（W1） | **PASS** | p50 比 26.5/551.5 = 0.0481 ≤ 0.882049；`terminal_ok=true`、`post_terminal_events=0` |
| M1（W2） | **FAIL** | 2032.5/485.0 = 4.1907 > 0.882049 |
| M2（W1） | **PASS** | `effective_events_per_s`：140.4/24.2667 = **5.7857** ≥ 1.1；`queue_depth_max=17 ≤ 40` |
| M2（W2） | **PASS** | `completed_turns_per_s`：25.4667/1.2 = 21.22 ≥ 1.1；`queue_depth_max=20 ≤ 40` |
| M3（W1） | **PASS** | 5/5 N 均 ≤ manifest `mem_threshold`（N=50/100 另有解锁门偏离，不作闭合主张） |
| M4（W1） | **BLOCKED(seed_mismatch)** | `total_sessions` base=2 vs treat=4，违反等分母规则 |
| SEM | **PASS** | 3/3 rep `owner_conclusion.sem=pass`（= 无未登记偏离） |
| AEP | **UNDECIDABLE** | `aep_scale_events=UNDECIDABLE`（两臂同因 `thrash_threshold_absent_manifest`）；其余 8 项 PASS |
| 时序 G1–G3 | **PASS** | prereg 04:12:33 < baseline 04:41:01；baseline 结束 04:53:09 < manifest 04:53:23；manifest < fixed 04:53:44 |
| 时序 G4–G5 | **UNDECIDABLE** | `manifest_secondary_aep` 文件不在证据树中，无法机判 |
| N=50 / N=100 | **NOT_RUN** | 未跑；不推算比值 |

**整体 = NOT_MET**（W2:M1 FAIL 为决定性；另有 M4 BLOCKED、AEP UNDECIDABLE、G4/G5 UNDECIDABLE、N=50/100 NOT_RUN）。
**G-ROUND-GO = false**（`go_no_go.rule` 要求 verdict met ∧ SEM pass ∧ AEP pass）。
独立 verdict：`e2/verdict.json`（`result = "not_met"`，owner = E2-VERDICT；机械计算 + `e2/verdict_selfcheck.py` 复算）。

> ⚠️ **口径偏差登记**：任务简报的验证门摘要写「M4 pass」。以预注册公式复核，M4 的等分母合取项
> `total_sessions_base == total_sessions_treat` **不成立**（2 vs 4），预注册 `m4.total_sessions_rule`
> 明确规定「两臂不等 → BLOCKED(seed_mismatch)」。因此本报告判 **BLOCKED**，而非 pass；不改证据，
> 也不把该缺陷写成绿。

---

## 3. 方法（可复核）

| 项 | 内容 | 来源 |
|---|---|---|
| baseline | **pristine opencode 1.19.0** 预编译二进制；`binary_sha256 = bb731f311416df16691fa16763eb87657c4a5f5f3bcff5202718c416e8f7ab1a`；dev 树 dirty=39 仅 provenance、`excluded_from_ab=true` | `clean_baseline/fingerprint.json`、`threshold_manifest.json` |
| treatment | eureka prokaryon（AEP 执行面 + 四平面），`fixed` 主臂 / `adaptive` 消融臂 | `E2_prereg.json` |
| 模型 | `deepseek` / **`deepseek-flash`**（固定；未使用 v4-pro） | `threshold_manifest.json.model_policy` |
| **M2 计数口径（v2 重述）** | **closed-loop（`closed_loop=true`）每完成一个 turn 即新建会话** ⇒ `completed_sessions` 字段实测承载的是 **completed turns**。判据量固定为 **`completed_turns_per_s`**；W1 另用 **`effective_events_per_s`**（去 churn）。`per_session_cap=1` / `completed<=N` / `N==四分类` 与 closed-loop **互斥 ⇒ 对 E2 voided**（不是数据违规）。 | `prereg/E2_prereg_amendment_1.{md,json}`；`stats/e2_w1m2_recompute.json#HARD2_partition` |
| 随机化 | **blocked randomization**，block = `(workload, N, rep_index)`，seed=20261111，planned/realized 需一致（实测无 `arm_order.json`，见 §8.11） | `E2_prereg.json.randomization` |
| 统计 | bootstrap 10,000，seed=20261111，按 rep 块分层；效应量 ratio + Cliff's delta；配对检验 n≥6 才报 p；Holm family = 4 指标 × workload（实测 6） | `E2_prereg.json.samples`、`E2_BENCHMARK_DESIGN.md §6.3` |
| N sweep / 解锁门 | `N_sweep=[1,10,20,50,100]`，`N_declared=100`；**N=20 全门通过才解锁 N=50/100**；N=50 墙 480 s、N=100 墙 900 s 且须 `--human-approved --approval-ref` | `E2_BENCHMARK_DESIGN.md §6.1` |
| 本轮审批 | 本轮**未发生 >300 s 单轮**（N=50/100 未跑）；F40 适配器证据中 M4 记 `approval_ref="e2-clean"`，`human_approved=false` | `baseline/fake_M4_v2/case/summary.json` |

---

## 4. 结果

### 4.1 W1（fake，核架构）

- **M1**：p50 551.5 → 26.5 ms；p95 681.6 → 78.05 ms。披露样本 5/20（每臂）；
  均值（披露子集）584.6 ± 72.0 → 39.6 ± 27.9 ms。
  比值 0.0481，bootstrap 95% CI **[0.0325, 0.1078]**，Cliff's δ = **+1.0**（25 对全胜）。
  - base ms：673, 559, 649, 521, 521；fixed ms：13, 27, 79, 58, 21
- **M2（判据量 = `effective_events_per_s`，去 churn）**：
  baseline **24.2 / 24.2 / 24.4**（mean **24.2667**，sd 0.1155）→ treatment **144.0 / 154.2 / 123.0**（mean **140.4**，sd 15.9085）。
  比值 **5.7857142857**（≈**5.78×**），bootstrap 95% CI **[5.0410, 6.3719]**，Cliff's δ = **+1.0**（9 对全胜），平均差 95% CI [98.6, 130.0] events/s。
  队列峰值 **17 ≤ 40**。
  - **辅助量（不判）**：核处理轮次/秒 0.2/0.2/0.4 → 48.0/51.4/41.0（closed-loop 下 1 turn = 1 个新建会话）。
- **M3**：见 §4.4。
- **M4**：见 §4.5。

> **撤回记录（HARD-1）**：v1 在本节写「M2 完成会话/s 0.2/0.2/0.4 → 48.0/51.4/41.0，比值 175.5，CI [102.5, 257.0]」。该数字**已撤回**——原因是用 `completed_sessions_per_s`（closed-loop 下即 turn 率）代替了设计规定的 `effective_events_per_s`。撤回后 W1:M2 = **5.7857×**；**175.5 仅作为被撤回记录保留**（本段 + `E2_GATES.md §3 R-2` + `stats/e2_stats_corrected.json#cells[W1:M2].retracted`），不再作为任何结论。

### 4.2 W2（real `deepseek-flash`，产品路径）

- **M1**：p50 485.0 → **2032.5 ms（4.19× 劣化）**；p95 613.75 → 2055.85。
  均值（披露子集）490.6 ± 27.1 → 2041.4 ± 14.7 ms。
  比值 4.1907，95% CI **[3.9855, 4.3496]**，δ = **−1.0**（25 对全负）。
  - base：511, 491, 523, 459, 469 ms；fixed：2023, 2042, 2031, 2059, 2052 ms
- **M2（=`completed_turns_per_s`，完成轮次/秒）**：1.2 / 1.2 / 1.2 → 26.4 / 24.4 / 25.6（mean **25.4667**, sd 1.007）。
  比值 **21.22**，95% CI **[20.33, 22.00]**，δ = **+1.0**。队列峰值 20（门 40）。
  实际完成轮次：baseline 6/rep（n=20，14 aborted）；fixed 132/122/128（n=20，0 aborted）。
  - **单位重述**：closed-loop 每 turn 新建会话 ⇒ 该量是「**完成轮次/秒**」，**不是**「完成会话/秒」。数值与比值不变。
- **SEM**：3/3 pass；4 个 prompt × 3 rep。维度结果见 §4.3。

### 4.3 语义等价与事件类别覆盖

| 维度 | rep1 | rep2 | rep3 | 处置 |
|---|---|---|---|---|
| text_equal | false | false | false | registered（非 tool prompt 文本相等） |
| text_normalized_equal | false | false | false | registered |
| tool_sequence_equal | false | false | false | registered（baseline 无 `f701_echo`） |
| terminal_equal | false | false | false | registered（baseline 无 durable terminal） |
| event_types_equal | false | false | false | registered（词表封装差异） |
| seq_gapless_equal | **true** | **true** | **true** | 等价 |

⇒ `SEM = pass` 的准确读法是「**无未登记偏离**」，**不是**「六维语义全部相等」（仅 `seq_gapless` 真实相等）。

### 4.4 M3（每会话内存；只主张不劣化）

| N | baseline (MB/session) | fixed (MB/session) | manifest 门限 (MB) | 判定 |
|---|---|---|---|---|
| 1 | 0.009766 | 2.9140625 | 8.0864 | PASS |
| 10 | 0.3109375 | 0.56796875 | 1.3109 | PASS |
| 20 | 0.22978515625 | 0.28046875 | 1.2298 | PASS |
| 50 | 0.140390625 | 0.112890625 | 1.1404 | PASS |
| 100 | −0.81251953125 | 0.058046875 | 1.0 | PASS |

- 来源：`baseline/M3.baseline.merged.json`、`treatment/fake_M3a|fake_M3b/M3.fixed.json`、`threshold_manifest.json`。
- **偏离**：N=50/100 的实测值存在（`M3_b`），但 N=20 解锁门要求 AEP pass；本轮 AEP UNDECIDABLE，故 N=50/100 **不进入闭合主张**。
  N=1 的绝对值 fixed 更高（2.914 vs 0.010），仍在门限 8.0864 内；**不得**把 M3 写成「改善」。
- **证据内判据说明（SOFT-5）**：M3 证据文件内的 `mem_threshold = 1024.0` 为 plumbing 占位值（近恒真，D-T1），
  **不作为闭合信号**；本表判定一律以 `threshold_manifest.json` 基真门限为准。

### 4.5 M4（崩溃恢复；等分母失效）

| 项 | baseline | fixed |
|---|---|---|
| affected_sessions | 2 | 2 |
| total_sessions | **2** | **4** |
| affected_ratio | 1.0 | 0.5 |
| fail_closed | true | true |
| recovery_bounded | true | true |
| seeded sessions | 2（单 shard × 2） | 4（2 shard × 2） |
| recovery elapsed | 6099 ms | 43 ms |

预注册 `M4_pass` 含合取项 `total_sessions_base == total_sessions_treat`；本轮 2 ≠ 4 ⇒ **BLOCKED(seed_mismatch)**。
`0.5 vs 1.0` 分母不同，按设计 §9.2「等分母后才有意义」，**不得**据此宣称受影响会话减少。

---

## 5. 统计表（6 个可测单元）

| 单元 | baseline | fixed | ratio (t/b) | bootstrap 95% CI | Cliff's δ | 配对 n | p | Holm |
|---|---|---|---|---|---|---|---|---|
| W1:M1 | p50 551.5 ms；mean 584.6±72.0 | p50 26.5 ms；mean 39.6±27.9 | 0.0481 | [0.0325, 0.1078] | +1.00 | 1 | 不报（n<6） | n/a |
| **W1:M2**（`effective_events_per_s`） | 24.2/24.2/24.4（mean 24.2667，sd 0.1155） | 144.0/154.2/123.0（mean 140.4，sd 15.9085） | **5.7857** | **[5.0410, 6.3719]** | +1.00 | 3 | 不报（n<6） | n/a |
| W1:M2 辅助（`completed_turns_per_s`，不判） | 0.2/0.2/0.4 | 48.0/51.4/41.0 | —（不判） | —（不判） | — | 3 | 不报 | n/a |
| W1:M3 | 5 个 N 的点值（跨 N 均值 −0.0243，仅描述） | 5 个 N 的点值（跨 N 均值 0.7867，仅描述） | —（门） | —（单点无方差） | — | — | 不报 | n/a |
| W1:M4 | ratio 1.0（2/2） | ratio 0.5（2/4） | 0.5 | —（等分母失效） | — | — | 不报 | n/a |
| W2:M1 | p50 485.0 ms；mean 490.6±27.1 | p50 2032.5 ms；mean 2041.4±14.7 | 4.1907 | [3.9855, 4.3496] | −1.00 | 1 | 不报（n<6） | n/a |
| **W2:M2**（`completed_turns_per_s`） | 1.2 完成轮次/秒（sd 0） | 25.4667 完成轮次/秒（sd 1.007） | 21.222 | [20.333, 22.000] | +1.00 | 3 | 不报（n<6） | n/a |

- 方向：M1「更低更好」（比值 <1 = 改善）；M2「更高更好」（比值 >1 = 改善）；M3/M4 为门。
- **Holm**：family 声明 6 单元；本轮**无可报 p**（M1 paired reps=1、M2 paired reps=3，均 <6；
  M3/M4 非比值检验），故 Holm 无校正项。推断以 **CI + 效应量** 为准，**不声称统计显著性**。
- 原始观测披露度：M1 每臂 5/N_total（20 或 10）；M2 3 reps（每 rep 12 turn 子样本）。**不是全量**。

---

## 6. 消融（`e2/stats/e2_ablation.json`）

### 6.1 AEP 贡献（A0 fixed vs adaptive）

| 状态差 | fixed | adaptive | 判定 |
|---|---|---|---|
| min/max shards | 2 / 2 | 1 / 2 | 按设计 |
| scaling_range | 1 | 2 | 按设计 |
| headroom | 0 | 1 | 按设计 |
| directional events | 0 | 1（1→2） | 按设计 |
| migrations | 0 | 0 | — |
| **Δ吞吐 / Δp95** | **UNMEASURED** | **UNMEASURED** | AEP bundle 不含吞吐/时延探针 |
| thrash | UNDECIDABLE | UNDECIDABLE | 缺 thrash 阈值 |

**归因边界**：该对比只隔离**扩缩策略**，不是四平面架构。因无吞吐观测，本轮只能得出
「扩缩状态差异按设计成立」，**不得**外推为「AEP 无收益」或「架构无收益」。

### 6.2 readmodel / cold（只报等价性与开销）

| 面 | 状态 | 测什么 | **不测什么** |
|---|---|---|---|
| readmodel | **UNMEASURED**（e2 证据树无文件） | 等价性、重建（`rebuild_hash` 两次一致、seq 无洞）、开销（投影 p50/p95、CPU/RSS 份额） | **不测**吞吐贡献；不测「读模型让系统更快」；不把读模型当权威 |
| cold | **UNMEASURED**（e2 证据树无文件） | 异步消费不阻塞（阻塞断言=0）、可重放（两次逐字节一致） | **不测**冷面加速比 |

---

## 7. 图（`e2/report/charts/`，由 `make_e2_charts.py` 从真实值生成）

| 图 | 文件 | 内容 | 与 v2 的关系 |
|---|---|---|---|
| 图1 | `fig1_four_metrics_two_workloads.png` | 四指标 × 双 workload（不合并）；W2 的 M3/M4 灰 `UNMEASURED` | ⚠️ 图内 W1:M2 仍为 v1 的 cps 轴（未重绘）；**读数以 §4.1/§5 为准** |
| 图2 | `fig2_n_sweep.png` | 吞吐 vs N（仅 N=20 实测，其余 `NOT_RUN`）+ M3 内存 vs N | 同上（吞吐轴为 cps） |
| 图3 | `fig3_latency_distributions.png` | M1 中断时延分布 + M2 turn p50/p95 | 不受影响 |
| 图4 | `fig4_forest_ci.png` | ratio + bootstrap 95% CI 森林图 | ⚠️ W1:M2 点仍为 v1 值；v2 正确值见 §5 |
| 图5 | `fig5_equivalence_matrix.png` | 6 维 × 3 rep 等价性 | 不受影响 |
| 图6 | `fig6_queue_resources.png` | 队列峰值 vs 门限 + 子进程 RSS 峰值 | 不受影响 |

> **诚实披露**：本轮**未重绘图 1/图 2/图 4**（重绘会改动图像产物且不改变任何结论）。这三张图中 W1:M2 的坐标轴/点仍承载 v1 的 `completed_sessions_per_s` 口径；**任何引用请以本报告 §5 表与 `stats/e2_w1m2_recompute.json` 为准**。

---

## 8. 反例与威胁（逐条）

1. **W2:M1 劣化 4.19×**（485 → 2032.5 ms）：本次**最强反例**，直接证伪 H1 在 W2 的方向。机制解释（流式取消缺陷）**未独立证**，数据只证现象。
2. **`aep_scale_events` = UNDECIDABLE**（两臂）：manifest 缺 thrash 阈值；不写成绿，也不写成产品红。
3. **N=50/100 吞吐/负载未跑**（NOT_RUN）：超墙需该轮 `human-approved`，预算不足；**不推算比值**。
4. **M4 等分母失效**：`total_sessions` 2 vs 4 ⇒ `BLOCKED(seed_mismatch)`；`0.5 vs 1.0` 不可解释。
5. **fake 非语义代理**：W1 只证核架构，不是语义 / 容量 / 产品路径代理。
6. **W2 工作负载不等价（R6）**：per-turn `prompt_tokens` baseline 2886/206/214/201 vs fixed 35/43/741/38（r1）；
   21.22× 只作**时延/吞吐观测**，**不作容量解读**。
7. **completion 口径差异（O3）+ 预注册缺陷（HARD-2/D-T1）**：baseline 20 会话 14 aborted / 6 completed；
   fixed 132/132 completed。`closed_loop=true` 下 `completed_sessions` 实为 **turns**；`per_session_cap`/
   `completed<=N`/`N==四分类` **对 E2 voided**（非数据违规）。**不得**再称「O3 统一 completion 已达成」。
8. **W1 fake provider 标识不同**：baseline `f701-fake/fake-1` vs treatment `legacy-loop`；W1 比值含该装置差异。
9. **小样本**：M1 reps=1、M2 reps=3；turn 分布仅 12 条/rep 披露；`samples_n=20 < samples_n_min=40`（real M1 n=10）；
   不报 p、不称显著性，且**不以小样本判绿**。
10. **treatment `build_fingerprint` 未实测**（prereg 为 null，`TO_BE_MEASURED_AT_PREFLIGHT`）。
11. **G4/G5 不可判定**：`manifest_secondary_aep` 缺失；另 AEP fixed 子臂启动早于多数 W1 fixed 主臂，
    时序链与设计声明存在结构性张力。随机化 `arm_order.json` 缺失（实际顺序可复算但不可机判「块内随机」）。
12. **M3 绝对量在 N=1 更高**：fixed 2.914 vs base 0.0098 MB/session（仍在门限内）；只主张不劣化。
13. **primary manifest 未按 workload 分置（SOFT-1）**：`m1_ratio` 由 W1 fake 派生却用于 W2:M1。
    W2:M1 的 FAIL 方向不受影响（4.1907 ≫ 0.882049）。

---

## 9. 撤回记录（不静默删除）

| 被撤回项 | 原值（v1） | 撤回原因 | 更正后 |
|---|---|---|---|
| **W1:M2 吞吐倍数** | **`175.5×`（已撤回）**，46.8/0.2667 cps | 判据量错配：W1:M2 应为 `effective_events_per_s`（design §3.1/§3.3/H2）；用 `completed_sessions_per_s` 属错量（GN-004 **HARD-1**） | **5.7857×（≈5.78×）**，CI [5.041, 6.372]，δ=+1.0 |
| **W1:M2 的「完成会话/s」表述** | 「0.267 → 46.8 cps」 | 同上；closed-loop 下该量实为「完成轮次/s」 | 作**辅助量**列出（核处理轮次/秒），**不判** |
| **W2:M2 的「完成会话/s」表述** | 「1.2 → 25.47 cps（21.22×）」 | closed-loop 每 turn 新建会话（GN-004 **HARD-2**） | 「**完成轮次/秒**（21.22×）」，数值不变 |
| **「统一 completion」表述** | 章节标题「统一 completion（O3 已修复）」 | `per_session_cap`/`completed<=N`/`N==四分类` 与 `closed_loop=true` 互斥，**voided** | 「turns 口径重述 + 预注册缺陷披露」（`prereg/E2_prereg_amendment_1.json`） |

> 以上原值均**逐字保留**于本表（及 `E2_GATES.md §3`、`prereg/E2_prereg_amendment_1.*`、`stats/e2_stats_corrected.json`），供审计回溯；不再作为任何结论使用。

---

## 10. 不可宣称项（硬）

- ❌ 不得称「世界级」（单机 / 单 provider / 小样本）。
- ❌ 不得称「可替代旧核 / 新核已可用 / 旧核已废弃」。
- ❌ 不得称「FULL 就绪」。
- ❌ 不得把 W1 与 W2 拼成一个数字，或跨 workload 乘除。
- ❌ 不得把 fake 结果当产品路径 / 语义结论（`not_semantic_proxy=true`）。
- ❌ 不得称「N=50 / N=100 达标」。
- ❌ 不得称「M3 改善」（仅「不劣化」）。
- ❌ 不得称「M4 受影响会话减少」（等分母未成立）。
- ❌ 不得称「流式已带来时延收益」（机制未测）。
- ❌ 不得称「多 tool 并发已改善」。
- ❌ 不得称「产品可见对话已闭合」（读模型可见性由 F0/AR1-5 承接）。
- ❌ 不得把 `BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT` 写成绿或空。
- ❌ 不得引用 v4-pro 的任何结果（本轮固定 `deepseek-flash`）。
- ❌ **不得引用 W1 的 `175.5×`（已撤回）**；不得把 `completed_sessions` 写作「完成会话数」而隐瞒 turns 口径。

---

## 11. 复算

```powershell
# 1) 主统计 + 消融（只读源 JSON；产出 e2_stats.json / e2_ablation.json）
python e2\stats\e2_stats.py

# 2) W1:M2 判据量重算 + HARD-2 分区机判（只读既有证据；产出两个纠正件）
python e2\stats\e2_w1m2_recompute.py
#    -> e2/stats/e2_w1m2_recompute.json, e2/stats/e2_stats_corrected.json

# 3) 独立 verdict 自检（Decimal 重算 + 4 旧 verdict sha + gates 断言 + 报告检索：被撤回数字仅出现在撤回段）
python e2\verdict_selfcheck.py
python e2\verdict_selfcheck.py --negative-test   # 红先证：每个变异必须 AssertionError

# 4) 图（本轮未重绘；见 §7 披露）
python e2\report\make_e2_charts.py
```

---

## 12. 来源索引

| 用途 | 路径（相对 `e2/`） |
|---|---|
| 设计 | `E2_BENCHMARK_DESIGN.md` |
| 预注册（原文未改） | `prereg/E2_prereg.json` |
| 预注册修订 1（append-only） | `prereg/E2_prereg_amendment_1.md` / `.json` |
| 独立盲核 | `verify/E2_INDEP_CHECK.md` |
| **GN-004 复审** | `verify/GN004_E2_REVIEW.md` / `GN004_E2_VERDICT.json` |
| 阈值 | `threshold_manifest.json`、`baseline_reference.json` |
| M1 base/fixed（W1/W2） | `baseline/{fake,real}_M1_v2/`、`treatment/{fake,real}_M1/` |
| M2 base/fixed（W1/W2） | `baseline/{fake,real}_loop_v2_r{1,2,3}/`、`treatment/{fake,real}_loop_r{1,2,3}/` |
| **W1:M2 重算** | `stats/e2_w1m2_recompute.json`、`stats/e2_stats_corrected.json` |
| M3 | `baseline/M3_a|M3_b/`、`baseline/M3.baseline.merged.json`、`treatment/fake_M3a|M3b/` |
| M4 | `baseline/fake_M4_v2/`、`treatment/fake_M4/` + 两臂 `m4_seed_sessions.json` |
| AEP | `treatment/aep_{fixed,adaptive}/` |
| SEM | `sem_compare_r{1,2,3}.json` |
| 统计产物（v1，保留） | `stats/e2_stats.json`、`stats/e2_ablation.json` |
| 门摘要 | `report/E2_GATES.md` |
| **独立 verdict** | `verdict.json`、`verdict.md` |
| 修正记录 | `report/E2_CORRECTIONS.md` |
