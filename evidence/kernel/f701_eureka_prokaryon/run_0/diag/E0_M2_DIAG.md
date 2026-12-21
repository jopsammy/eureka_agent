# E0-M2-DIAG · M2 12.9× 差异诊断报告

- **角色**：E0-M2-DIAG（诊断报告 + 图表作者）
- **写面**：`run_0/diag/**`（本报告、HTML、绘图脚本、图表；未改任何既有 JSON / DB / 脚本 / 阈值，未重跑 live，未写 `run_0/verdict.json`）
- **证据口径**：全部数字只读自既有证据；`[derived]` = 由既有证据推算，`[BLOCKED]` = 原证据不可得。**不改变原 verdict**（`verdict_untouched.result = not_met`，见 `diag/normalization.json#/verdict_untouched`）。
- **路径前缀**：下文 `R0 = D:\eureka_agent\test_reports\f701_eureka_prokaryon\run_0`；`ARMS = D:\eureka_agent\test_reports\f701_eureka_prokaryon\arms`。
- **生成**：2026-11-10（本机 +08:00）

---

## 0. 结论（三选一）

> ## **`实验语义缺陷`**
>
> 以现有证据，M2 的 12.9× 主要成因是**实验口径与器械语义**（5s 稳态窗落在注入尾流、事件粒度不同、事件源语义不同），**不是 A0 的架构容量缺陷**；也**不是「当前不可判定」**——就「12.9× 由什么造成」这一问题，证据足以判定。
>
> **但必须同时记住**：A0 的**持续负载容量**本轮**没有被测量**（无 closed-loop 持续压载）；A0 **无模型执行面**，任何「模型驱动吞吐」比较当前**不可比**。因此「A0 持续容量是否达标」这一子问题仍是 **当前不可判定**，本报告不作「A0 已达标」或「A0 容量不足」的断言。

**理由链（每条给来源）**

1. **容量没有崩**：换掉 5s 窗口分母、用整轮 case elapsed，fake 两臂 `35.43 / 27.69 = 1.28×`。
   来源：`R0/diag/normalization.json#/dimensions/8/values`、`#/decomposition/whole_run_eps_ratio_baseline_over_fixed`。
2. **raw 差距可被两个口径因子解释**：事件粒度 `8.55 / 5.0 = 1.71×` × 窗口占比 `7.13% / 1.60% = 4.46×` × 窗长比 `0.9978` ≈ `7.61`，与 run2 实测 raw 比 `12.041 / 1.576 = 7.64` 一致；run1 窗口占比 `5.95×` → `10.10`，与实测 `12.041 / 1.192 = 10.10` 一致。
   来源：`R0/diag/normalization.json#/columns/{baseline,fixed}/steady_window_rows,total_events`、`#/decomposition`、`R0/diag/fake_proxy_stats.json#/raw_eps_5s_window/fake/values`。
3. **现象可复现且非 fake 特有**：real（deepseek-v4-pro，N=20）raw 比 `9.35×`，fake `8.70×`，**fake 代理相对误差 6.95%**（比值口径）。
   来源：`R0/diag/fake_proxy_stats.json#/raw_eps_5s_window/{fake,real}/ratio_base_over_fixed`、`#/fake_proxy_quality/ratio_rel_error`。
4. **控制面 A0 不劣于基线（就终态而言更完整）**：A0 每会话恰 1 条 `session.terminal`；baseline **0 条 durable 终态**。两臂 `seq` 无空洞、重复写入均 `REJECTED`、读模型均可重建。
   来源：`R0/diag/semantic_equiv.json#/control_plane`。

---

## 1. 关键数字与来源（冲突时以文件为准）

| # | 指标 | baseline | A0 fixed | 比值 | 来源 |
|---|---|---|---:|---:|---|
| 1 | raw eps（5s 稳态窗，fake） | 12.041（n=1） | 1.384（1.192 / 1.576，n=2） | **8.70×** | `R0/diag/fake_proxy_stats.json#/raw_eps_5s_window/fake` |
| 2 | raw eps（5s 稳态窗，real） | 12.884（11.909 / 13.859） | 1.378（1.377 / 1.379） | **9.35×** | 同上 `#/real`；原始 `R0/real_{baseline,treatment}/M2_real_run*/M2.*.json#/value` |
| 3 | fake 代理相对误差（比值） | — | — | **6.95%** | `#/fake_proxy_quality/ratio_rel_error` |
| 4 | M1 p50（ms，fake） | 461.0 | 58.25（53.0 / 63.5） | 0.126× | `#/m1_p50_ms/fake`；`R0/analysis/four_metric_table.json#/metrics/M1_A_main_kernel/arms` |
| 5 | M1 p50（ms，real） | 404.0（397.5 / 410.5） | 40.0（42.5 / 37.5） | 0.099× | `#/m1_p50_ms/real`；`R0/real_*/M1_real_run*/M1.*.json#/evidence/detail/p50_ms` |
| 6 | events / 会话（fake） | 8.55 | 5.00 [derived 构成] | 1.71× | `R0/diag/normalization.json#/dimensions/0` |
| 7 | events / 会话（real） | 11.625（11.3 / 11.95） | 5.00 | 2.33× | `R0/diag/fake_proxy_stats.json#/events_per_session/real`；`R0/real_baseline/M2_real_run*/events_dump.json#/events_total`（226/239 ÷ 20） |
| 8 | 整轮 events/s（fake，case elapsed） | 35.427 | 27.689 | **1.28×** | `R0/diag/normalization.json#/dimensions/8` |
| 9 | 整轮 events/s（real）[derived] | 13.732 | 7.863 | 1.75× | `events_dump.json#/events_total` ÷ `result.json#/wall_actual`（226/17.209、239/16.676；100/12.994、100/12.453） |
| 10 | 5s 窗口事件占比 | 61/855 = 7.13% | 8/500 = 1.60% | 4.46× | `R0/diag/normalization.json#/columns/*/steady_window_rows,total_events` [derived] |
| 11 | 判定缺口 | 所需 20.3711 | 实测 1.5757 | **12.93×** | `#/decomposition/gap_ratio_required_over_actual`（阈值 `m2_ratio=1.691802`） |
| 12 | 事件分类（fake 全轮） | 855 = eff 462 + inv 393 | 500 = eff 300 + inv 200 [derived] | — | `R0/diag/taxonomy_report.json#/arms/baseline/taxonomy/totals`、`#/arms/fixed`（残库）+ `#/arms/fixed/m2_snapshot` |
| 13 | 控制面 | 无 durable 终态 | 1 terminal/会话 | **NOT_EQUIVALENT** | `R0/diag/semantic_equiv.json#/control_plane` |
| 14 | 内容面 | 有（fake 或 real）模型输出 | 无模型 | **BLOCKED** | `R0/diag/semantic_equiv.json#/content_level`；`ARMS/REAL_ARM.md §4–§5` |
| 15 | 真实 API 流请求 / 429 | 87 | — | 0 | `ARMS/REAL_ARM.md §5` |

> ⚠️ 第 8 行（fake 1.28×）与第 9 行（real 1.75×）**不可直接互证**：fake N=100、real N=20，整轮分母含固定启动开销，N 与启动摊销不同。fake 可作「窗口比值」的代理，**不是整轮容量比的代理**。

---

## 2. Q1：fake 输入是否公平？

**结论：部分等价（2 面等价 / 6 面不等价 / 2 项 BLOCKED）。** 不可直接当作「同一输入」。

来源：`R0/diag/input_diff.md`、`R0/diag/input_diff.json#/conclusion`。

**等价面（2）**

- `A1` prompt 文本与模板：同一模板字面量、同一注入函数（`probe_m2.inject_sessions`）。
- `A5` 注入脚本 / N / 注入完成度：N=100，100/100 受理（两臂一致）。

**不等价面（6）**

| 面 | 基线 | A0 | 判定 |
|---|---|---|---|
| 事件源语义 | opencode 广播镜像（含 `session.updated` / 流式增量） | 原生 durable 账本（真相面事件） | `NOT_EQUIVALENT` |
| 模型配置 | 有 fake（real 臂为 deepseek-v4-pro） | 无模型，`step-N` 本地合成 | `NOT_EQUIVALENT` |
| chunk 时序 | 2×5ms（另 title 短流） | 3×20ms | `NOT_EQUIVALENT` |
| 权限 / 工具面 | deny 的工具面 | 无工具面 | `NOT_EQUIVALENT` |
| prompt 线形 | `parts` 数组 | `data.text` | 线形差异（语义近似） |
| case 墙钟 | 24.1s | 18.1s / 17.6s | 非同一时长剖面 |

**BLOCKED（2）**

- 处理臂 M2 逐条 prompt 文本落账核验：`treatment.db` 已被后续 case 覆盖。
- 处理臂 M2 逐类事件计数：同上（见 §3、§7）。

**因此「哪些面不可比」**：事件源语义、模型/内容面、chunk 时序、权限/工具面、prompt 线形、墙钟；其中**内容面整体不可比**（§6）。

---

## 3. Q2：基线事件是否有「有效 / 无效」之分？

**结论：有，且无效占比很高（46.0%）。**

**有效事件机判规则（原文）**（`R0/diag/taxonomy_report.md` §「有效事件」机判定义；`R0/diag/taxonomy_report.json#/definition/effective_event_definition`）：

```
effective(e) :=
  (A) class(e)='session.created' AND e 是其 aggregate 的首个 session.created；
  OR (B) class(e)='session.terminal' AND e 是其 aggregate 的首个 session.terminal；
  OR (C) class(e)='message.*' AND key=(aggregate_id, message_id) 在更早事件中未出现；
  OR (D) class(e)='part.*' AND e 是该 key=(aggregate_id, part_id) 的最后一条事件（最终状态）；
  OR (E) class(e)='tool.*' AND e 是该 key=(aggregate_id, tool_call_id) 的最后一条事件；
  OR (F) class(e)='permission.*' AND e 是该 key=(aggregate_id, request_id) 的最后一条事件；
  否则 invalid(churn)。
```

**fake baseline（实测 855 行）逐类计数**

| 类别 | total | effective | invalid | 备注 |
|---|---:|---:|---:|---|
| `session.created` | 100 | 100 | 0 | 每会话 1 次 |
| `session.terminal` | 0 | 0 | 0 | **基线无 durable 终态** |
| `message.*` | 231 | 200 | 31 | 同 message_id 重复更新 = churn |
| `part.*` | 193 | 162 | 31 | 同 part 流式增量 = churn |
| `session.status\|idle`（`session.updated`） | 331 | 0 | **331** | 状态帧，全部无效 |
| `tool.*` / `permission.*` | 0 | 0 | 0 | deny 工具面，无调用 |
| **合计** | **855** | **462（54.0%）** | **393（46.0%）** | 计数守恒 `Σtotal == all`、`eff+inv == all` 均 True |

来源：`R0/diag/taxonomy_report.md` 类别表/计数；`R0/diag/taxonomy_report.json#/arms/baseline/taxonomy`、`#/count_conservation`。

**A0 fixed（派生）**：500 行 = `message.user` 100 + `part.text.delta` 300 + `session.terminal` 100；有效 300（每会话 `1 user + 1 最终 delta + 1 terminal`），无效 churn 200（3 个 delta 中 2 个为过程增量）。**[derived]** 来源：`R0/diag/normalization.json#/columns/fixed/derived`、`R0/diag/taxonomy_report.md`「M2 逐类计数（处理臂 BLOCKED / 派生）」。

> 逐类计数为何是派生而非实测：`treatment.db` 在后续 case 启动时被同名路径重置覆盖，当前残库 1 行（fixed）/ 3 行（adaptive），判定 `STALE_OVERWRITTEN_BY_LATER_CASE`。**不填 0、不用残库冒充**。来源：`R0/diag/taxonomy_report.json#/arms/{fixed,adaptive}/snapshot`。

---

## 4. Q3：稀疏事件是否影响真相核（A0）真实运行？

**结论：不影响「功能是否存在」；A0 控制面不劣于基线，但**不是全面等价**——A0 的账本缺 `session.created`，因果字段也不等价。区分「粒度低」与「功能缺失」要按机判规则，不按事件条数直觉。

**控制面逐项**（`R0/diag/semantic_equiv.json#/control_plane`）

| 项 | baseline | A0 fixed | 等价 |
|---|---|---|---|
| 终态事实 | 0 条 durable `session.terminal` | 每会话恰 1 条（派生 100）[derived] | **否，方向对 A0 有利** |
| `seq` 无空洞 | 100 aggregates，`gapless=true` | 残库 1 / 3 aggregates，`gapless=true` | 是 |
| 幂等 | 重复 `event_id` / `seq` 均 `REJECTED`，行数不增 | 同左；且 `terminal_once_index_present=true`，第二条 terminal `REJECTED` | 写入约束层等价（A0 多一道终态唯一索引） |
| 因果字段 | `causation`/`correlation` 全 NULL（855 行中 0 非空） | `correlation_id` 承载 `message_id`，`causation` 仍 NULL | **否** |
| 读模型重建 | 事件数守恒、`seq` 一致 | 同左 | 是 |

**控制面总判：`NOT_EQUIVALENT`**（依据：`semantic_equiv.json#/control_plane/verdict`）——「写入约束」层等价，「终态语义 / 因果链」层不等价。

**粒度低 vs 功能缺失（机判规则原文）**（`R0/diag/semantic_equiv.json#/granularity_vs_absence/rule`）：

> 若该类在两个臂都能观测到（存在 ≥1 条可判事件）且控制面等价（终态/seq/幂等/因果字段均成立）→ 判 `granularity_difference`（可观测粒度低，不是功能缺失）；若某类只在一侧可观测（另一侧 0 条且代码路径确认不产生）→ 判 `functional_absence(<side>)`；若两侧都不可观测 → 判 `not_comparable_absent_both`。

逐类结论（`#/category_coverage`）：

- `message.*` / `part.*` → `granularity_difference`（A0 粒度更粗：1 user + 3 delta vs 基线 200 message + 162 part 最终态）。
- `session.terminal` → `functional_absence(baseline)`（基线确实没有 durable 终态）。
- `session.created` → `functional_absence(treatment)`（**A0 账本不落出生事件**；`create_session` 路径不 append 该类）。
- `tool.*` / `permission.*` → `not_comparable_absent_both`。

**所以「稀疏」的准确含义**：A0 不是「事件少导致跑不动」，而是**账本事件定义不同**——只记真相面事实（且当前缺出生事件这一条）。功能面（终态、幂等、seq、重建）成立；缺失面（出生事件、因果链）是**A0 自身的账本覆盖缺口**，与 M2 吞吐差异不是同一件事。

**real 侧的同类形态（不做逐类有效/无效分类，避免超出来源）**：real baseline M2 的 dump 类型计数为 `session.created 20`、`session.updated 68/70`、`message.updated 54/55`、`message.part.updated 84/94`，同样**无 terminal**；A0 real 为 `message.user 20`、`part.text.delta 60`、`session.terminal 20`。来源：`R0/real_baseline/M2_real_run*/events_dump.json#/counts_by_type`、`R0/real_treatment/M2_real_run*/events_dump.json#/counts_by_type`。

---

## 5. Q4：架构差异还是实验语义？（归一化表 + 12.9× 分解）

**结论：主要实验语义。** 同一批原始数据换分母后，差距从 8.70×（raw）收缩到 1.28×（整轮）。

| 口径 | baseline | A0 fixed | 比值 | 来源 / basis |
|---|---:|---:|---:|---|
| raw eps（5s 窗） | 12.041 | 1.576（run2）/ 1.384（均值） | 7.64× / 8.70× | `R0/diag/normalization.json#/dimensions/9` [measured] |
| events / 会话 | 8.55 | 5.00 | 1.71× | `#/dimensions/0`（fixed 为 window-end 实测） |
| events / turn | 8.55 | 5.00 | 1.71× | `#/dimensions/1` |
| events / 有效事件 | 1.851 | 1.667 | 1.11× | `#/dimensions/4`（fixed `[derived]`） |
| 有效事件 / 会话 | 4.62 | 3.00 | 1.54× | `#/dimensions/5`（fixed `[derived]`） |
| 完成会话 / s | 0.0（无 durable 终态） | 5.538 [derived] | 不可比 | `#/dimensions/6` |
| 整轮 events / s（case elapsed） | 35.427 | 27.689 | **1.28×** | `#/dimensions/8` [measured] |
| bytes / event | 462.82 | `[BLOCKED]`（M2 快照丢失） | — | `#/dimensions/7` |
| per-token | `[NOT_AVAILABLE]`（两臂均无 token 记账） | 同左 | — | `#/dimensions/2` |
| per-tool-call | `[NOT_APPLICABLE]`（tool.* 两臂均 0） | 同左 | — | `#/dimensions/3` |

### 12.9× 分解

- **12.9× 的定义**：判定所需 eps `20.3711` ÷ 实测 fixed eps `1.5757` = **12.928**（所需 eps = baseline 12.041 × `m2_ratio` 1.691802）。来源：`R0/diag/normalization.json#/decomposition`、`R0/threshold_manifest.json`（`m2_ratio`）。
- **分解**（同 run 内精确恒等）：
  - run2：粒度 `1.71×` × 窗口占比 `4.46×` × 窗长比 `0.9978` = **`7.61`** ≈ 实测 raw 比 `12.041 / 1.5757 = 7.64`。
  - run1：粒度 `1.71×` × 窗口占比 `5.95×` × 窗长比 `0.9978` = **`10.15`** ≈ 实测 raw 比 `12.041 / 1.1917 = 10.10`。
  - 固定臂两次读数均值 `1.3837` → raw 比 **`8.70`**（即 7.64 与 10.10 的比值型混合，不是两者算术平均）。
- **窗口占比**：基线 61 行 / 855 = 7.13%；A0 run2 8 行 / 500 = 1.60%；run1 ≈ 6 行 / 500 = 1.20%（由 `1.1917 × 5.077s` 反推，`[derived]`）。
- **主导项**：`事件落在 5s 窗口内的比例`（4.46× 或 5.95×）与`事件粒度`（1.71×），**不是单位时间容量**；换整轮分母后仅 1.28×。
- **real 复核（[derived]）**：整轮 `13.732 / 7.863 = 1.75×`；raw `9.35×`。real 整轮比高于 fake 1.28×，主要因 N=20 vs N=100 的启动摊销不同，**不能用 fake 的 1.28× 代替 real 的整轮比**。来源：`R0/real_*/M2_real_run*/{result.json#/wall_actual,events_dump.json#/events_total}`。

**判读**：12.9× 的分母是「**判定阈值所需** ÷ **5s 窗口实测**」，其中同时夹带阈值语义（1.69×）、窗口覆盖（4.5–6×）与事件粒度（1.71×）。把它读成「A0 单位时间只能产 1/12.9 的事件」不成立。

---

## 6. Q5：两架构输出是否等价？

**结论：控制面 `NOT_EQUIVALENT`（方向对 A0 有利，但 A0 也有自身缺口）；内容面 `BLOCKED`（不可比，非不等价）。**

**控制面**（`R0/diag/semantic_equiv.json#/control_plane`）

- **终态**：baseline `0`；A0 `1/会话`（派生 100）→ 不等价，**方向对 A0 有利**（A0 有 durable 终态，基线没有）。
- **seq**：两臂均无空洞 → 等价。
- **幂等**：两臂重复 `event_id` / `seq` 均 `REJECTED` 且行数不增 → 等价；A0 另有 `terminal_once_index_present=true`、第二条 terminal 被 `REJECTED`。
- **因果**：baseline 全 NULL；A0 `correlation_id` 承载 `message_id`（`causation` 仍 NULL）→ 不等价。
- **读模型重建**：两臂均事件数守恒、seq 一致 → 等价。
- **类别覆盖**：`message.*`/`part.*` 粒度差异；`session.terminal` 基线功能缺失；`session.created` **A0 功能缺失**；`tool.*`/`permission.*` 两侧都无。

**内容面**（`#/content_level`）

- baseline：有模型输出（fake `162` 条文本 part；real 臂为 deepseek-v4-pro 真模型）。
- A0：**无模型**，assistant 文本由 `execution.py` 本地合成 `step-N`。
- **判定 `BLOCKED`**：一侧有模型、一侧无模型，任何「内容等价」结论都不可判；**不得记为等价或通过**。

**有效事件 / 无效 churn 对比**：baseline `462 / 393`（无效 46.0%，其中 `session.updated` 331 条全为 churn）；A0 `300 / 200`（无效 40.0%）[derived]。→ 两臂都有大量过程事件；A0 的 `part.text.delta` 3 条中 2 条也是过程增量。

---

## 7. 器械缺陷清单（不改，只登记）

| # | 缺陷 | 证据 | 影响 | 状态 |
|---|---|---|---|---|
| D-T3-1 | M2 窗口在注入**之后**开启，测到的是**尾流 churn** 而非持续负载 | `R0/diag/normalization.json#/decomposition/decomposition_conclusion`；`#/columns/*/steady_window_rows` | 直接造成 7.1% vs 1.6% 窗口占比 | `probe_m2` 已做边界对齐（v2），**窗口位置未改** |
| D-T3-2 | real M1 实际中断的是 `agent=title` 短流，不是长任务主 turn | `ARMS/REAL_ARM.md §7.1`；`R0/diag/fake_proxy_stats.json#/m1_p50_ms/real_caveat` | real M1 p50 不能当作主 turn 时延结论 | 未修（需人类裁定夹具，`REAL_ARM.md §8.2`） |
| D-T1-1 | 处理臂 M2 逐类计数不可得（DB 被后续 case 覆盖） | `R0/diag/taxonomy_report.json#/arms/{fixed,adaptive}/snapshot` | 分类构成只能 `[derived]` | 已标注，未用残库冒充 |
| D-T4-1 | n 很小（fake baseline n=1，其余 n=2），无 CI | `R0/diag/fake_proxy_stats.json#/note` | 不给伪 CI；只报 min/max 与比值 | 已声明 |
| D-T2-1 | real 整轮 elapsed 含适配器/启动开销，N 与 fake 不同 | `R0/real_*/M2_real_run*/result.json#/wall_actual` | real 整轮 1.75× 与 fake 1.28× 不可互证 | 已声明 |
| D-T3-3 | `small_model` 未生效（title 仍走 pro） | `ARMS/REAL_ARM.md §7.2` | real 费用/时延口径 | 未改内核，仅登记 |
| D-T3-4 | opencode 启动 RSS ≈1.05GB，超默认 1024MB | `ARMS/REAL_ARM.md §2–§3、§8.1` | 需 `--rss-limit-mb 1536`「重载运行器例外」 | 本轮已用 1536；**例外尚未经人类显式签认** |

**密钥纪律（real 臂）**：只读 `~/.local/share/opencode/auth.json` → 内存 env，隔离 root 内 `auth.json` 副本数 = 0；`secret_check.json#/ok=true`；真实 provider 流请求 87 次，429 = 0。来源：`ARMS/REAL_ARM.md §2、§5`；`R0/real_baseline/M2_real_run*/secret_check.json`。

---

## 8. 反证检查与未测面（防「给想要的答案」）

| 反证 / 未测面 | 现状 | 对结论的作用 |
|---|---|---|
| **A0 持续负载容量** | 本轮**无 closed-loop 持续压载**；M2 是 N 次注入 + 5s 尾窗 | 「A0 容量是否达标」→ **当前不可判定**；但「12.9× 的主因是容量缺陷」→ 否 |
| **A0 无模型执行面** | A0 `provider=none`，文本为 `step-N` | 任何「模型驱动吞吐」比较**不可比**；不能据此判 A0 内容能力 |
| **fake 代理边界** | 比值相对误差 6.95%（raw）；整轮 fake 1.28× vs real [derived] 1.75× | fake 是**窗口比值**代理，不是**绝对容量 / 整轮比**代理 |
| **A0 账本缺口** | `session.created` 在 A0 侧 `functional_absence` | 控制面并非「A0 全面更完整」；方向有利仅限终态 |
| **窗口位置** | 已对齐边界，但仍在注入后开启 | 结论限定为「本轮口径下的 12.9×」；不能外推持续容量 |
| **real M1 口径** | title 流偏置（D-T3-2） | M1 时延结论需重测后才可用 |
| **样本量** | n=1–2，无 CI | 只报点值与 min/max，不报显著性 |

**什么会推翻本结论**（预注册式反证条件）：

1. 若 closed-loop 持续压载下 A0 的稳态 eps 仍显著低于基线（例如同 N、同持续时长下 `> 1.69×` 缺口），则「非容量缺陷」不成立，应改判 `架构缺陷`；
2. 若 A0 在持续压载下出现丢事件 / `seq` 空洞 / 幂等失控，则控制面「功能成立」也不成立；
3. 若 real 整轮比在控制 N、控制启动开销后仍接近 raw 比（~9×），则 fake 代理失效，需重做 real 整轮测量。

在此之前，12.9× 的**可判定部分**是实验语义；**不可判定部分**是 A0 持续容量与模型驱动吞吐。

---

## 9. 图表（matplotlib，Microsoft YaHei，只画真实值）

| 图 | 文件 | 内容 |
|---|---|---|
| 1 | `charts/diag_eps.png` | fake/real × baseline/A0 的 raw eps 柱状 + 误差棒 + 比值（8.70× / 9.35×）+ 6.95% 代理误差 |
| 2 | `charts/diag_decompose.png` | 12.93× 分解：判定缺口 / raw 8.70× / 窗口占比 4.46× / 粒度 1.71× / 整轮 1.28×（含 run1 5.95× 注记） |
| 3 | `charts/diag_events.png` | 事件分类堆叠：baseline（462/393）vs A0（300/200 `[derived]`），绝对量与每会话两视图 |
| 4 | `charts/diag_normalized.png` | 多口径归一化：每会话 1.71× / 每有效事件 1.11× / 整轮 eps 1.28× |
| 5 | `charts/diag_m1.png` | M1 p50 fake vs real（含 title 流口径缺陷注记） |

图表数据与来源：`charts_diag.json`。生成脚本：`make_diag_charts.py`（只读源 JSON，输出仅限 `diag/charts/**` 与 `diag/charts_diag.json`）。

---

## 10. 复算与一致性自检

```powershell
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon
python run_0\diag\make_diag_charts.py       # 重新生成 5 张图 + charts_diag.json
python run_0\diag\report_consistency.py     # 校验报告数字 vs 源 JSON、HTML 图片引用、红侧区分力
```

`report_consistency.py` 覆盖：6 组关键数字（8.70× / 9.35× / 6.95% / 8.55 vs 5.00 / 1.28× / 855=462+393）与 4 组次生数字（12.93×、M1、分解恒等式、real 整轮 [derived]），以及控制面/内容面/输入等价结论、HTML 的 ≥4 张图存在性、MD 的关键数字与 `[derived]`/`[BLOCKED]` 标记、源码引用完整性，并含**红侧探针**（故意注入 +0.5 必须被拒绝）。输出 `PASS/FAIL` 与退出码：`0 = PASS`，`1 = FAIL`。

> 未写 `run_0/verdict.json`；未改任何既有 JSON/DB/脚本/阈值；未重跑 live。
