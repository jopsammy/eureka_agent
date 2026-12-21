# GN-004 独立复审 · R2（F701 · E2 修正复核）

> **复审角色**：GN-004（独立审查，只读）。**未修改任何既有证据**；**未重跑 DUT**；只做原文读取、独立复算与只读自检（`verdict_selfcheck.py` 及其 `--negative-test`，均脚本内部 120s 墙，实际 <1s）。
> **前置**：R1 = `e2/verify/GN004_E2_REVIEW.md` / `GN004_E2_VERDICT.json`（2 HARD + 13 SOFT）。本文件为 R2，**不覆盖 R1**。
> **边界**：本审查**不批准 V5**；V5 的限定范围采纳归人类三权。

---

## 0. 结论

**警示放行（CAUTION-PASS）**。

- **HARD-1 已闭合**：`175.5×` 已撤回并保留为被撤回记录（非静默删除）；W1:M2 改用设计规定的 `effective_events_per_s` = **5.7857×**；CI/δ 由我独立复算**逐位一致**；`qmax 17 ≤ 40`，M2(W1) **PASS 仍成立**。
- **HARD-2 已闭合**：原 `E2_prereg.json` 字节未动（sha256 `5096945…fab43f` 复核一致）；amendment 明确标记「修订在数据之后 = 预注册缺陷 **D-T1**」；替代判据 `turns_closed == billable_calls` 由我独立复算 **12/12 闭合**；**未放松任何阈值**（与 manifest 逐项机比一致）。
- **verdict 已建立独立 provenance**：`e2/verdict.json` `owner=E2-VERDICT`，`result=not_met`，决定性项 `W2:M1 FAIL 4.1907×`；`G1/G2/G3 pass`（含 W1/W2 双侧证据）；`G4/G5 UNDECIDABLE`（`secondary_aep` 未派生 / `manifest_secondary_aep` 缺失，如实）；`G-ROUND-GO=false`。
- **证据未改写**：4 个旧 verdict sha + `prereg`/`e2_stats`/`manifest`/`design`/抽样 evidence sha 由我逐一重算，**全部与记录一致**；证据 mtime 均早于本轮修正（12:41–12:59 < 13:43+）。
- **残存项**（不阻断，均为已披露的观察项）：图 1/2/4 未重绘（仍 v1 cps 轴）；`e2_stats_corrected.json#cells[W2:M2].unit` 仍是旧标签；`E2_GATES.md` 头部机械来源行仍写 `e2_stats.json`；设计 §2.3 的已 void 硬断言未在原文旁注；`E2_REPORT.md` 被 v2 覆盖（v1 `.md` 未字节保留，v1 HTML 已 `[RETRACTED]` 标注）；R1 的 SOFT-1/6/7/9/11/13 仍为 open（已登记 limitation）。

---

## 1. 审查对象

| 项 | 内容 |
|---|---|
| 修正材料 | `e2/prereg/E2_prereg_amendment_1.{md,json}`；`e2/stats/e2_w1m2_recompute.{py,json}`；`e2/stats/e2_stats_corrected.json`；`e2/report/{E2_GATES.md,E2_REPORT_v2.md,E2_REPORT.md,E2_REPORT.html,E2_REPORT_v1.html,E2_CORRECTIONS.md}`；`e2/verdict.{json,md}` + `verdict_selfcheck.py`；`e2/N_SCOPE.md` |
| 被复核对象 | R1 的 HARD-1 / HARD-2；修正是否闭合；是否引入新的错量/口径漂移 |
| 结论等级 | **警示放行 / CAUTION-PASS**（无 HARD；有已披露观察项） |

## 2. 读取实体（独立读取/复算）

1. `E2_prereg_amendment_1.md`（125 行）/ `.json`（191 行）全文
2. `e2_w1m2_recompute.json`（全文）与 `e2_w1m2_recompute.py`（墙/自检/`arm()`/`partition_check()`/`boot_ratio_paired()` 逐段）
3. `e2_stats_corrected.json`（`cells[W1:M2]` / `cells[W2:M2]` / `gates` / `gate_summary` / `overall` / `corrections`）
4. `E2_GATES.md`（77 行）/ `E2_REPORT_v2.md`（322 行）/ `E2_CORRECTIONS.md`（107 行）全文
5. `verdict.json`（`result`/`gates`/`per_metric`/`limitations`/`evidence_unchanged`/`old_verdicts_untouched`/`owner_independence`）与 `verdict.md`（117 行）
6. `verdict_selfcheck.py`（只读确认：无文件写；含 120s 墙 + `--negative-test`）
7. `E2_REPORT_v1.html`（`SUPERSEDED` 横幅 + 6 处 `[RETRACTED]`）
8. `metrics/loop_lib.py` 关键段（`completed_sessions`/`completed_turns`/`billable_calls`/`in_flight_at_end` 计数点）
9. 证据抽样：`baseline/fake_loop_v2_r{1,2,3}`、`treatment/fake_loop_r{1,2,3}`、`baseline/real_loop_v2_r{1,2,3}`、`treatment/real_loop_r{1,2,3}` 的 `value.effective_per_s` / `completed_turns` / `billable_calls` / `outcomes` / `in_flight_at_end`

## 3. 独立复算（非采信执行者输出）

| 项 | 我的独立结果 | 与修正材料一致？ |
|---|---|---|
| W1:M2 判据量 | `effective_per_s` base 24.2/24.2/24.4（mean 24.2667）；treat 144.0/154.2/123.0（mean 140.4） | ✅ |
| W1:M2 ratio | **5.785714285714**（Decimal 路径 5.785714285714285714…） | ✅ |
| W1:M2 bootstrap CI | **`[5.040983606557378, 6.37190082644628]`**（paired rep-block，10,000，seed 20261111；我按同算法独立实现，逐位一致） | ✅ |
| 平均差 CI | `[98.6, 130.0]` events/s | ✅ |
| Cliff's δ | **+1.0**（9 对全胜） | ✅ |
| 队列 | treat `queue_depth_max = 17/15/17`，max **17 ≤ 40** | ✅ |
| HARD-2 分区 | **12/12**：`turns_closed = completed_turns + aborted + failed + in_flight_at_end == billable_calls`，`errors==0`；W1 base 20/20/20，W1 fix 240/257/205，W2 base 20/20/20，W2 fix 132/122/128 | ✅ |
| 字段恒等根因 | `loop_lib.py:384-385` 中 `completed_sessions += 1` 与 `completed_turns += 1` **同一分支同时自增** ⇒ 两字段结构性恒等（不是偶合） | ✅（比 amendment 的"逐 rep 恒等"更强） |
| 阈值未动 | amendment `thresholds_unchanged` 与 `threshold_manifest.json` **逐项机比一致**：`m2_ratio=1.1`、`queue_bound=40`、`m1_ratio=0.882049`、`mem_threshold` 5 值、`N_sweep`、`N_declared`、bootstrap 10k/seed、`min_n=6`、Holm family、`m4_total_sessions_equal` | ✅ |
| 旧 verdict 4 sha | `run_0 d75b7917…` / `run_e0b 19293563…` / `run_e0c dbab1130…` / `run_e1 4c263920…`，逐一重算一致 | ✅ |
| 证据 sha | `prereg 5096945…`、`e2_stats 9430844…`、`manifest b7e73eb5…`、`design 69ba0a4d…`、抽样 baseline/treatment 证据、R1 审查件，全部一致 | ✅ |
| verdict 自检 | `verdict_selfcheck.py` → **10/10 checks PASS，exit 0**；`--negative-test` → **10/10 RED（red_false=0），RESULT PASS** | ✅ |

## 4. HARD-1 复核（已闭合）

| 检查 | 结论 | 证据 |
|---|---|---|
| `175.5×` 是否撤回并标注（不得静默删除） | **PASS** | `E2_GATES.md §3 R-1/R-2`、`E2_REPORT_v2.md §4.1 撤回记录 + §9 撤回表`、`E2_CORRECTIONS.md §1`、`e2_stats_corrected.json#cells[W1:M2].retracted`（保留 `value=175.5`、`ci=[102.5,257.0]`、`retained_as_record=true`）；`E2_REPORT_v1.html` 有 `SUPERSEDED` + 6 处 `[RETRACTED]` |
| 5.78× 是否用设计规定的量 | **PASS** | `effective_events_per_s`（design §3.1/§3.3/H2）；`e2_stats_corrected.json#cells[W1:M2].unit = effective_events_per_s` |
| CI/δ 是否可复算 | **PASS** | 我用同算法独立复算，CI 与 δ **逐位一致**（见 §3） |
| PASS 是否仍成立 | **PASS** | `5.7857 ≥ 1.1` 且 `qmax 17 ≤ 40`；`e2_w1m2_recompute.json#W1_M2.gate_pass=true` |
| 是否仍把 175.5 当结论 | **未发现** | grep 全量：`175.5/46.8/0.267/102.5` 仅出现在撤回/对照/禁止语境；`verdict_selfcheck.py` 的 `report_175_5_annotated` 机判通过 |
| 辅助量是否被误当判据 | **PASS** | `completed_turns_per_s` 在 W1 明标"辅助、不判"（report §1/§5、gates R-3、verdict `auxiliary`） |

## 5. HARD-2 复核（已闭合）

| 检查 | 结论 | 证据 |
|---|---|---|
| amendment 是否不动原 prereg | **PASS** | `E2_prereg.json` mtime 仍 `12:12:33`、sha `5096945…`、字节 32,517；amendment `original_untouched=true` |
| 是否明确"修订在数据之后 = 预注册缺陷 D-T1" | **PASS** | amendment `defect_class.primary=D-T1`、`data_precedes_amendment=true`、`secondary=预注册设计缺陷（prereg-after-data 修订）`；`E2_CORRECTIONS.md §1` 同 |
| 替代判据是否可机判 | **PASS** | `turns_closed == billable_calls` + `errors==[]` + `completed_turns==outcomes.completed`；我独立复算 **12/12**；`verdict_selfcheck.py` 的 `hard2_partition` 变异可红 |
| 是否未放松任何阈值 | **PASS** | 见 §3 阈值逐项机比；amendment `non_relaxation_declaration` 明列 |
| 是否把 voided 断言当"数据违规" | **未发现** | amendment 明确"不是数据违规"；报告 §3/§8.7 与 gates D9 一致；`verdict` L2 同 |
| 是否仍宣称"O3 统一 completion 已完成" | **未发现** | report §0/§3/§8.7/§9、gates R-5/D9、verdict L2 均改写为"turns 口径 + D-T1 披露" |
| 残余（低） | 见 §7 | 设计 §2.3 原文仍保留被 void 的硬断言；替代分区为**数据后**定义（无 pre-data falsifier，但代码级负测可红） |

## 6. verdict / 证据完整性复核

| 检查 | 结论 | 证据 |
|---|---|---|
| `result=not_met` 与 W2:M1 FAIL 一致 | **PASS** | `verdict.json#result_decisive = {cell: W2:M1, status: FAIL, ratio 4.1907, threshold 0.882049}` |
| G1 是否有证据 | **PASS** | `verdict.json#gates.G1.evidence.W1/W2`：`04:12:33 < 04:41:01 / 04:45:32`，`pass=true` |
| G4/G5 UNDECIDABLE 是否如实 | **PASS** | reason = `secondary_aep 未派生（aep_scale_events undecidable）；manifest_secondary_aep 不存在`；`pass=null` |
| 旧 verdict 4 sha 未变 | **PASS** | 见 §3；4 文件 mtime 均早于本轮（11-10 18:00 / 11-10 23:19 / 11-11 00:27 / 11-11 08:31） |
| 证据未被改写 | **PASS** | 见 §3；`e2_stats.json` 原样保留（sha `9430844…`），纠正走覆盖层 |
| 独立 owner | **PASS** | `owner=E2-VERDICT`、`owner_independence.satisfied=true`（∉ {A1.x, E2-ANALYSIS, E2-METER}） |
| 自检/红先证 | **PASS** | 10/10 checks PASS；10/10 mutations RED；均 exit 0 |

## 7. HARD / SOFT / 残存项

### HARD（本轮）
- **无**。

### 已闭合
- **HARD-1**（W1:M2 判据量 + 175.5 撤回）→ 闭合。
- **HARD-2**（预注册硬断言与 closed-loop 冲突）→ 闭合（append-only、D-T1、12/12、未放松阈值）。

### SOFT / 残存项（均不阻断；多数已披露）

| # | 项 | 性质 | 建议 |
|---|---|---|---|
| S1 | **图 1/2/4 未按 v2 重绘**，仍承载 v1 的 `completed_sessions_per_s` 轴/点 | 已披露（report §7、verdict L8）；但图可被单独截图引用 | 发布前重绘，或在图上叠加 `[RETRACTED: 175.5x]` 水印；至少 HTML 图注同屏 |
| S2 | `e2_stats_corrected.json#cells[W2:M2].unit` 仍为 `completed_sessions_per_s`（同文件 `corrections.unit_registry` 已更正为 `completed_turns_per_s`） | 机读字段陈旧；文字报告正确 | 覆盖该 cell 的 `unit`/加 `unit_note`，避免只读 cell 的消费者拿到旧标签 |
| S3 | `E2_GATES.md` 头部仍写"机械来源 `e2/stats/e2_stats.json`"，而 W1:M2 行来自 `e2_w1m2_recompute.json` | provenance 指针陈旧（不改变数值） | 头部改为"`e2_stats.json` + `e2_w1m2_recompute.json`（W1:M2 覆盖层）" |
| S4 | `E2_BENCHMARK_DESIGN.md §2.3` 仍保留"`completed_sessions ≤ N` 是硬断言"（已被 amendment void） | 原文保留、修正件已声明；单独读设计者会看到旧断言 | 新增 `e2/verify/DESIGN_CLARIFICATION.md` 或在设计旁注一行指针（不改原意） |
| S5 | `E2_REPORT.md` 被 v2 覆盖；v1 `.md` 未字节保留（v1 HTML 已保留并标注） | 已披露（corrections §4、v2 头部），非静默 | 如需审计级保真，补存 v1 `.md` 原件（或声明 HTML 为 v1 保真正本） |
| S6 | **R1 的 open SOFT 仍开放**：SOFT-1 workload-scoped manifest / SOFT-6 M2/M4 red-first 未实现 / SOFT-7 无 `arm_order.json` / SOFT-9 build fingerprint / SOFT-11 clean baseline 文档数字 / SOFT-13 1536MB 例外 | 已登记 `verdict.json#limitations` L7；未改证据 | 与 V5 决策无阻断关系；若 W2 容量结论将来外推，SOFT-1/6 必须先补 |
| S7 | 替代分区判据是**数据后**定义（post-hoc） | 无 pre-data falsifier；但 `verdict_selfcheck.py` 的 `hard2_partition` 变异可红（有区分力），且 `loop_lib.py:384-385` 证明字段结构性恒等 | 认知上按 D-T1 处理；若要作为强证据，后续轮次应在**开跑前**预注册 turns 口径 |

## 8. 未独立验证项

1. **W2:M1 2032.5 ms 的产品机制**（流式取消缺陷等）：仍只证现象；R1 已列，本轮未新增机制证据。
2. **M1 的 CI/δ 全量复算**：本轮只逐位复算了 W1:M2 的 ratio/CI/δ；M1 的 CI 采信原 `e2_stats.json`（未重跑 `e2_stats.py`，避免覆写）。
3. **图 1/2/4 的像素内容**：只核了文本披露，未看图；其仍为 v1 口径（S1）。
4. **实测本身可重复性**：未重跑 DUT；本复审只核"既有证据 + 修正件 + verdict"的一致性。
5. **`billable_calls` 全分支审计**：我核了 `loop_lib.py` 的计数点（`billable_calls += 1` 在 turn 发起处；`completed_*` 在完成分支；`in_flight_at_end` 在 drain 结束），未逐行审计所有异常路径。
6. **HTML 渲染观感**：只核字符串（`SUPERSEDED`/`[RETRACTED]`），未浏览器渲染。

## 9. V5 限定范围建议（供人类裁决，非本审查批准）

**可作为限定范围证据**（在报告 v2/verdict 的 caveat 内）：

- **W1 核架构**：M1 20.81× 更快；M2 `effective_events_per_s` **5.78×**（CI [5.041, 6.372]，δ +1.0，qmax 17≤40）；M3 五 N 不劣化（按 manifest 真门限）；**M4 = BLOCKED(seed_mismatch)**（不得称改善）。
- **W2 吞吐**：M2 **21.22× 完成轮次/秒**（CI [20.33, 22.00]，qmax 20≤40）；SEM = 无未登记偏离（5/6 维登记偏离）。
- **W2 M1 缺陷**：485.0 → 2032.5 ms，**4.19× 劣化**，H1 在 W2 被证伪；机制未独立证。
- **整体**：`not_met`；`G-ROUND-GO=false`；AEP `UNDECIDABLE`；G4/G5 `UNDECIDABLE`；N=50/100 `NOT_RUN`。

**不得据此宣称**：世界级 / 可替代旧核 / FULL 就绪；W1+W2 合成倍数；W1 的 `175.5×`；W2 的"完成会话/秒"；M4 受影响会话减少；N=50/100 达标；容量结论（R6 工作负载不等价）。

**限定建议**：若技术报告只引用"W1 核架构 + W2 吞吐（turns/s）+ 明确 W2 M1 缺陷"，本修正包**已满足**；若报告要引用图表，请先处理 S1（图 1/2/4 的旧口径）。

---

## 10. 复算入口（只读）

```powershell
python e2\stats\e2_w1m2_recompute.py     # 期望 RESULT: PASS, exit 0
python e2\verdict_selfcheck.py           # 期望 10/10 PASS, exit 0
python e2\verdict_selfcheck.py --negative-test   # 期望 10/10 RED, exit 0
```

> 本复审自身可被复核：上述文件 + 相同实体，应得相同结论；未独立验证项已在 §8 明列。
