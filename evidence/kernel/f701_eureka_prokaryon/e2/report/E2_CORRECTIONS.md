# E2 修正记录（E2-CORRECTIONS · E2-FIX-1）

> **角色**：E2-FIX-1（E2 口径修正 owner，独立于 E2-DESIGN / E2-REPORT / E2-ANALYSIS / E2-METER）。
> **输入**：`e2/verify/GN004_E2_REVIEW.md`（2 HARD + 13 SOFT）+ `e2/verify/GN004_E2_VERDICT.json`。
> **纪律**：**不重跑 DUT、不改实测证据、不改原预注册原文、不改设计原文、不放宽任何阈值**；只做口径重述 / 预注册追加修订 / 报告重发 / 独立 verdict。
> **本文件即本次变更的留痕正本**（证据域测试报告修正，写面 = `e2/**`；不落 `.trae/documents/`，理由见 §6）。

## 0. 一句话结论

GN-004 的 2 个 HARD 均为**表述/口径类缺陷**，不是测量值错误：修正后 **W1:M2 = 5.7857×（≈5.78×，`effective_events_per_s`）**，**整体 `result = not_met` 不变**，全部实测证据字节未变。

---

## 1. HARD 处置

### HARD-1 · W1:M2 判据量错配（`completed_sessions_per_s` → `effective_events_per_s`）

| 项 | 内容 |
|---|---|
| GN-004 判定 | 阻断（报告级事实错误） |
| 事实 | 设计 §3.1/§3.3/H2 规定 W1:M2 判据量 = `total/effective_events_per_s`（+队列）；`completed_sessions_per_s` 在 W1「fake 下无产品意义 / 仅 W2 判」。但 `e2/stats/e2_stats.json#cells[W1:M2].unit = completed_sessions_per_s`，报告与 GATES 据此给 `175.5×`（**已撤回**，见下行撤回登记）并列入「允许结论」。 |
| 处置 | **按设计口径用既有证据重算**，不新增测量、不重跑：`e2/stats/e2_w1m2_recompute.py` → `e2/stats/e2_w1m2_recompute.json`；纠正覆盖层 → `e2/stats/e2_stats_corrected.json`（原 `e2_stats.json` **原样保留**，sha256 见 §5）。 |
| 重算值 | baseline `effective_per_s` = **24.2 / 24.2 / 24.4**（mean **24.2667**，sd 0.1155）；treatment = **144.0 / 154.2 / 123.0**（mean **140.4**，sd 15.9085）。**ratio = 5.7857142857142865**（Decimal 精确值 `5.785714285714285714285714285`；float 与 Decimal 分歧 < 1e-12）。 |
| CI / 效应量 | bootstrap 95% CI（paired rep-block，10,000 resamples，seed 20261111）= **[5.040983606557378, 6.37190082644628]**；Cliff's δ = **+1.0**（9/9 对全胜，higher_is_better）；平均差 95% CI = [98.6, 130.0] events/s。 |
| 队列 | `queue_depth_max_treat = 17 ≤ queue_bound = 40` ⇒ 门仍 **PASS**（方向与 PASS 结论不变，仅数值由 `175.5×`（**已撤回**）更正为 5.78×）。 |
| **撤回登记** | **`175.5×`（W1 吞吐）正式撤回。**撤回原因：判据量错配（用 `completed_sessions_per_s` 判 W1）。原数字**保留为被撤回记录**（本行 + `E2_GATES.md §3 R-2` + `e2_stats_corrected.json#cells[W1:M2].retracted`），不静默删除。撤回后 W1 的吞吐 headine = **5.78×（`effective_events_per_s`，去 churn）**。 |
| 复算入口 | `python e2/stats/e2_w1m2_recompute.py` → `RESULT: PASS`，exit 0 |

### HARD-2 · 预注册硬断言与 closed-loop 语义冲突（voided，不是数据违规）

| 项 | 内容 |
|---|---|
| GN-004 判定 | 阻断（缺失强制结构 + 预定义闭合信号未执行） |
| 事实 | `per_session_cap=1` / `assert_completed_sessions_le_N=true` / `partition_rule = N == completed+aborted+failed+incomplete` 与 `closed_loop=true` 互斥：closed-loop 每完成一轮即新建会话，`completed` 必然 > n（实测 240/257/205、132/122/128 对 n=20）。字段 `completed_sessions` 与 `completed_turns` **逐 rep 恒等（12/12）** ⇒ 该字段在 closed-loop 下承载的是 **turns**。 |
| 处置 | **不改原预注册原文**；新增 **append-only 修订** `e2/prereg/E2_prereg_amendment_1.{md,json}`（原文件 sha256 `5096945…fab43f`，`original_untouched=true`）。修订**只界定断言适用范围与计数单位**，**未放松任何阈值**（阈值表原样抄录并标注 unchanged）。 |
| 修订要点（3 条） | ① **缺陷记录**：closed-loop 下 `completed_sessions` 实为 **completed turns（新会话数）**；`per_session_cap` 断言与 `closed_loop=true` 互斥 ⇒ **该断言对 E2 不适用（voided）**，**不是数据违规**。② **替代判据（可机判）**：主量 `completed_turns_per_s`；`completed_sessions_le_N` **仅对同会话多轮场景适用**（E2 不适用）；分区 `turns_closed = completed_turns + aborted + failed + incomplete == billable_calls`，`incomplete := in_flight_at_end` 且**入错误率**。③ **D-T1 纪律**：修订发生在数据之后 = 预注册缺陷，**不得据此放松任何阈值**。 |
| 机判覆盖 | 12/12 rep 分区闭合（`all_closed=true`，`n_failed=0`）；`turns_closed == billable_calls` 提供**独立于 completed 字段的交叉核对**。artifact = `e2/stats/e2_w1m2_recompute.json#HARD2_partition`。 |
| 报告义务 | 凡引用 M2 数字须把 `completed_sessions` 数量标注为 **turns**；须披露本预注册缺陷；**不得**再称「O3 统一 completion 已达成」。已在 `E2_GATES.md §3 R-5` / `E2_REPORT_v2.md §3` 落实。 |

---

## 2. 关键 SOFT 处置（择要；未处置项如实留为 open）

| # | 项 | 处置 | 证据 / 落点 |
|---|---|---|---|
| **SOFT-4** | 独立 verdict owner 缺失（结果由 E2-REPORT 自产自判） | **已修**：新增 `e2/verdict.json` + `e2/verdict.md`，`owner = E2-VERDICT`，机械计算，含 `gates.G1.pass=true`；由 `e2/verdict_selfcheck.py` 独立复核（Decimal 重算 + 4 旧 verdict sha + gates 断言） | `e2/verdict.json`、`e2/verdict.md`、`e2/verdict_selfcheck.py` |
| **SOFT-2** | 样本下限未执行（`samples_n=20 < samples_n_min=40`，real M1 n=10） | **如实保留为 limitation，不放宽**：verdict `limitations` 明列 `n=3 reps / samples_n < n_min`，且**不作为闭合依据**（overall 已 not_met，无需靠小样本判绿） | `e2/verdict.json#limitations` |
| **SOFT-1** | `workload_scoped_thresholds` 未实现（单一 primary manifest 混用两 workload） | **未改**（`threshold_manifest.json` 属禁改写面）→ 登记为 limitation。W2:M1 的 FAIL 方向不受影响（4.19× ≫ 0.882049，换 W1 的 m1_ratio 也 FAIL） | `e2/verdict.json#limitations` |
| **SOFT-3** | G4/G5 未过门仍跑 adaptive 臂 | **未改证据**；verdict 把 **G4/G5 判 `UNDECIDABLE`**，AEP 整体 `UNDECIDABLE`，**不把 adaptive 结果计入闭合** | `e2/verdict.json#gates.G4/G5` |
| **SOFT-5** | M3 证据内判据为占位 1024 MB（近恒真，D-T1） | **未改证据**；verdict 的 M3 判定以 **`threshold_manifest.json` 真门限**为准并标注「证据内判据非真门」 | `e2/verdict.json#per_metric.W1.M3` |
| **SOFT-6** | M2/M4 red-first 未实现 | **未补**（属测量侧实现，超出本轮口径修正写面）；`red_first` 残余缺口登记为 open item，**不得当作已红先证的判据** | `e2/verdict.json#limitations` |
| **SOFT-7** | 随机化记录缺失（无 `arm_order.json`；`evidence.root=run_e2` 不存在） | **未改**；登记为 limitation（实际顺序 baseline→manifest→fixed→adaptive 可复算） | `e2/verdict.json#limitations` |
| **SOFT-8** | M4 baseline 分母违反预注册（1 shard×2=2 vs 4），preflight 未拦 | **保持 BLOCKED(seed_mismatch)**（不放宽、不重算比值） | `E2_GATES.md §1` 第 6 行 |
| **SOFT-10** | W1 两臂 fake provider 标识不同（已披露） | **保持披露**，作为 W1 比值混杂项 | `E2_REPORT_v2.md §8` |
| **SOFT-12** | SEM 3/3 强度有限（5/6 维为登记偏离） | **保持披露**，headline 改述为「无未登记偏离」 | `E2_REPORT_v2.md §4.3` |
| SOFT-9 / SOFT-11 / SOFT-13 | build fingerprint 未测 / clean baseline 文档数字不一致 / 1536 MB 例外未入运行证据 | **未改**（不属本轮写面；13 项测定值未越阈）→ limitation / open item | `e2/verdict.json#limitations` |

---

## 3. 未做（明确边界）

- **未重跑任何 DUT 用例**、未发任何 API、未产生任何新测量值。
- **未修改**：`e2/baseline/**`、`e2/treatment/**`、`e2/threshold_manifest.json`、`e2/E2_BENCHMARK_DESIGN.md`、`e2/prereg/E2_prereg.json`（原文字节不变）、`e2/stats/e2_stats.json`（原文保留，纠正走覆盖层）。
- **未修改** `e2/verify/GN004_E2_REVIEW.md` / `GN004_E2_VERDICT.json`（审查方原文，只读引用）。
- 未把任何 `BLOCKED` / `UNDECIDABLE` / `NOT_RUN` 改写成绿或空。

---

## 4. 文件清单（本轮新增/修改）

| 文件 | 类型 | 说明 |
|---|---|---|
| `e2/stats/e2_w1m2_recompute.py` | 新增 | 重算脚本（Decimal + bootstrap + 分区机判；代码级时间墙 120 s） |
| `e2/stats/e2_w1m2_recompute.json` | 新增（脚本产出） | 重算明细、CI、δ、分区机判、撤回记录 |
| `e2/stats/e2_stats_corrected.json` | 新增（脚本产出） | `e2_stats.json` 的纠正覆盖层（W1:M2 换量 + M2 门单位重述 + `corrections` 块） |
| `e2/prereg/E2_prereg_amendment_1.md` | 新增 | 预注册 append-only 修订（人读） |
| `e2/prereg/E2_prereg_amendment_1.json` | 新增 | 同上（机读，权威） |
| `e2/report/E2_GATES.md` | 修改 | W1:M2 换量 5.78×；W2:M2 标注「完成轮次/秒」；M4 BLOCKED；AEP UNDECIDABLE；N=50/100 NOT_RUN；整体 NOT_MET；新增 §3 修订登记 |
| `e2/report/E2_REPORT_v2.md` | 新增 | 修正版报告（headline = W1 M2 5.78× effective events/s） |
| `e2/report/E2_REPORT.md` | 覆盖为 v2 同文 | 保持该路径读者拿到的是**修正版**（避免旧数字继续流通） |
| `e2/report/E2_REPORT_v1.html` | 新增（原版保真 + 撤回标注） | 原 HTML 原文保留，顶部 SUPERSEDED 横幅 + 每处 175.5 行 `[RETRACTED]` 内联标注 |
| `e2/report/E2_REPORT.html` | 修改 | 与 v2 同步的 HTML 版（KPI/门表/统计表/新增撤回节） |
| `e2/report/E2_CORRECTIONS.md` | 新增 | 本文件 |
| `e2/verdict.json` | 新增 | **独立 verdict（owner=E2-VERDICT）**，机械计算 |
| `e2/verdict.md` | 新增 | verdict 人读版 |
| `e2/verdict_selfcheck.py` | 新增 | verdict 自检（Decimal 重算 + 4 旧 verdict sha + gates 断言 + 报告检索：被撤回数字仅出现在撤回段；含红先证） |

---

## 5. 证据不变声明（可复核）

| 对象 | sha256 / 状态 |
|---|---|
| `e2/stats/e2_stats.json`（被纠正对象，**原样保留**） | `94308441207f04b235cc500399589ff2a2304fc06218c018373ab459a827c64c`（101,417 B） |
| `e2/prereg/E2_prereg.json`（**原样保留**） | `5096945042eb41efd0c732a574c41477a6cd136d4f129e35d1287075ccfab43f`（32,517 B） |
| `e2/threshold_manifest.json`（**未改**） | 见 `e2/verdict.json#evidence_unchanged` |
| `e2/E2_BENCHMARK_DESIGN.md`（**未改**） | 见 `e2/verdict.json#evidence_unchanged` |
| `e2/baseline/**`、`e2/treatment/**` | 未写入（本轮零写操作） |
| 旧 verdict（`run_0` / `run_e0b` / `run_e0c` / `run_e1`） | 4 个 sha256 见 `e2/verdict.json#old_verdicts_untouched`，自检逐一复核 |

---

## 6. 为什么本变更不落 `.trae/documents/`

本轮为**测试证据域（`test_reports/f701_eureka_prokaryon/e2/**`）的报告/口径修正**，不涉及 `modules/` 产品代码、不触 `public/` 契约、不改规则正本。任务给定的写面为
`e2/prereg/**`（只新增 amendment）、`e2/stats/**`、`e2/report/**`、`e2/verdict.*`、`e2/verify/**`（只新增），并**明确禁止**改 baseline/treatment/manifest/design。
故以本文件作为本次变更的过程与结果留痕正本；如需并入工程级变更档，应另起授权流程（不在本轮写面内）。
