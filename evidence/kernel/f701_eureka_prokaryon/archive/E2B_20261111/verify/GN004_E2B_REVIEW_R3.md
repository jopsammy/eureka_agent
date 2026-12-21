# GN-004 独立复审 R3 — F701 · E2b 的 N=50/100 新增证据 + R2 SOFT 处置

> 角色：GN-004 独立审查（无知之幕）。执行者族群 = {E2B-SCALE, E2B-STATS, E2B-REPORT, E2B-CORRECTIONS}。
> 审查对象 = **新增**的 `e2b/scale/**` N=50/100 证据 + R2 下发 SOFT-1/2/3 的修复；**N=20 未重跑、不作重审**。
> 本审查**不修改任何证据**，只新增 `e2b/verify/**`。
> 结论用途：人类 **V5** 判断「E2b 限定范围证据包可否引用 N=50/100 的**探索性**容量点」。本审查**不批准 V5、不宣称 FULL**。
> 工具判定（§6.1 O1）：审查对象是 `test_reports/` 下实验证据包，**非** eureka spec 规划产物（`.eureka/specs` 四件套），故不加载 `G3-gn004-eurekaspec-review`；规划文档仅当基线读取。
> 方法：全程用只读 Python 脚本从 scale 原始 `result.json / M2LOOP.*.json / time_wall.json / cmd.json` **盲复算**，不采信执行者声明值；不直跑被测脚本（§4.13 F40 唯一入口纪律）。

---

## 1. 审查对象

- 轮次：**E2b 补跑**（N=50/100 closed-loop `M2LOOP`，post-verdict）。
- 新增/变更证据：`e2b/scale/{w1,w2}_n{50,100}_*`（10 目录，含 2 个 STALL 作废件）、`e2b/stats/{e2b_stats.json,e2b_stats.py}`、`e2b/report/{E2B_REPORT.md,E2B_REPORT.html,E2B_GATES.md,E2B_CORRECTIONS.md,e2b_selfcheck.py,make_e2b_charts.py}`、`charts/fig{1,2,4,8}*.png`。
- 判据基线：R2 复审（`e2b/verify/GN004_E2B_REVIEW.md` / `GN004_E2B_VERDICT.json`）、冻结 `e2b/verdict.json`（N=20 结论）、`prereg/E2b_prereg.json`（`time_wall.approved_overrun_s`）。
- 规则基线：根 `AGENTS.md` v47（deepseek-flash）、§4.13（时间墙 / F40）、§4.16（资源门 6144MB）。

## 2. 读取实体（独立读取，非摘要）

**N 证据（逐 arm 原始件）**

- `e2b/scale/w1_n50_base_b`、`w1_n50_fixed`、`w1_n100_base`、`w1_n100_fixed_b`、`w2_n50_base`、`w2_n50_fixed`、`w2_n100_base`、`w2_n100_fixed` 各：`case/<arm>/{result,time_wall,cmd,preflight,resources,orphans}.json`、`M2LOOP.{baseline,fixed}.json`、`case/summary.json`、`case/adapter.log`、`arm_state.json`。
- 作废件：`e2b/scale/w1_n50_base`、`w1_n100_fixed`（对照 argv 与 status）。
- 校验源：`arms/run_case.py`（`--provider` 默认值）。

**统计 / 报告 / 自检**

- `e2b/stats/e2b_stats.json`（`superseded / judged_inputs / sem_source / data_quality / metrics.N_SCALE / gates / headline`）、`e2b_stats.py`。
- `e2b/report/E2B_REPORT.md`、`E2B_REPORT.html`、`E2B_GATES.md`、`E2B_CORRECTIONS.md`、`e2b_selfcheck.py`、`make_e2b_charts.py`、`charts/fig{1,2,4,8}*.png`（存在性 + 生成代码几何）。
- `e2b/prereg/E2b_prereg.json`；`e2b/verdict.json`（mtime + `result/per_metric/n_scale`）。
- R2：`e2b/verify/GN004_E2B_REVIEW.md`、`GN004_E2B_VERDICT.json`。
- 全量 mtime 对照（N=20 冻结件 vs R2 时间 vs scale 时间）。

## 3. 核心证据（逐项，附条件编号）

### 3.1 是否把 baseline 崩塌当超越 — 成立 [SC-3][EC-3][EC-6]

- 复算：`metrics.N_SCALE.workloads.{W1,W2}.cells` 四格的 `baseline_collapsed=true`，`ratio_valid_like_for_like=false`；`comparison_policy.cross_n_curve_allowed=false`。
- `gates.G9 = MEASURED_EXPLORATORY`；`G9a/G9b = NO EXCEED CONCLUSION`（GATES.md L23–25、L30）。
- 报告 `§1.1` 明确「NOT an extensibility curve」，W1 N=100 标「1892× is a denominator artefact」，W2 N=100 标「baseline collapsed; fixed arm also depressed by 2224 turns_failed」；`§3.2/§3.3` 逐格 `same_window / baseline_collapsed / reading`；`§8 Not claimed`。
- 复算比值：W1 63.125 / 1891.96；W2 9.5417 / 78.0002；与 `stats` 一致；四格分母均 < 1.0 cps（0.533/0.0167/0.80/0.133）。
- 结论：**未把崩塌当超越**；比值只作「分母崩塌算术产物」呈现。

### 3.2 窗口不可比 — 表侧成立、图几何不成立 [SC-2][EC-3]

- 逐格窗口（原始 `M2LOOP.evidence.detail.window_s`）：
  - W1 N=50：baseline **30 s** / fixed **60 s** → `same_window=false`（正确标 mismatch）。
  - W1 N=100：baseline **60 s** / fixed **30 s** → `false`（正确标）。
  - W2 N=50：baseline **30 s** / fixed **30 s** → `true`（确实同窗，未误标，符合事实）。
  - W2 N=100：baseline **30 s** / fixed **20 s** → `false`（正确标）。
  - N=20：5 s（3 reps）。
- 跨 N 窗口差异在 `stats.N_SCALE.comparison_policy`、`GATES.md §Reading`、`报告 §3.3-1/§7-1`、fig2/fig8 footnote 均写明「cross-N 不是曲线」。
- **但（图形几何）**：`make_e2b_charts.py` fig2 `ax1/ax2.plot(xs, …, "o-"/"s-")`、fig8 `ax.plot(xs, base, "o-")` 是**跨 N=20/50/100 连线的折线**；`fig8` 还在每个刻度写上 `x63.1 / x1892 / x78`。虽然同图有 `baseline collapsed` 红叉注释与「NOT a scaling curve / no exceed claim」脚注，**图面几何仍表现为一条跨 N 曲线**。→ 见 SOFT-R3-3。
- 结论：**表格逐格窗口标注成立**；「未画扩展性曲线」在**文字层面成立、像素几何层面不成立**。

### 3.3 W2 N=50/100 失败率 — 数量如实、归因与对称性不完整 [SC-3][EC-6][EC-3]

- 原始复算：`w2_n50_fixed.turns_failed=312`（outcomes: completed 229 / error 302 / failed 10）、`w2_n100_fixed.turns_failed=2224`（completed 208 / error 2209 / failed 15）——与报告 §3.1/§7-10 的 312/2224 逐值一致。
- 报告明示「lower bound under a degraded harness, not a capacity ceiling」「W2 is real-provider-bound」「cps 不是纯容量」→ **未把 cps 当纯容量**（成立）。
- **但归因不准**：200 条 errors 的构成（复算）——
  - `w2_n50_fixed`：`EUREKA_SHARD_DOWN` **166**、`WinError 10048` 30、`EUREKA_NOT_READY` 4；
  - `w2_n100_fixed`：`EUREKA_SHARD_DOWN` **175**、`WinError 10048` 12、`EUREKA_NOT_READY` 13；
  - 而报告/HTML 写成「200 HTTP errors (WinError 10048 socket exhaustion)」「socket exhaustion」。**主导错误是 treatment 侧 shard-down，不是 socket exhaustion**。→ SOFT-R3-2。
- **对称性缺口**：baseline 臂 `turns_failed=0`，但 `outcomes.aborted` 分别为 W1 N=50 **64/80**、W1 N=100 **192/193**、W2 N=50 **51/75**；报告 `turns_failed` 列只显示 0，未披露 baseline 未完成量，读起来像「失败只在 treatment」。→ SOFT-R3-2（同条）。
- 失败率：报告未给百分比；按复算 W2 N=100 fixed 失败率 ≈ 2224/(2224+208) ≈ 91.4%，N=50 ≈ 312/(312+229) ≈ 57.7%。

### 3.4 R2 的 SOFT-1/2/3 是否修好 — 已解决（resolved） [EC-3][EC-6]

- **SOFT-1（superseded 两棵分列）**：`E2B_REPORT.md §0.1` 将 `e2b/treatment/*`（pre-AR1，real_loop 170/169/158）与 `e2/treatment/*`（E2 旧轮）**分表、不合并**；`e2b_stats.json → superseded[0..1]` 同步；复算 `e2b/treatment` real_loop `turns_failed=170/169/158`、`e2/treatment` real_loop `=0/0/0` — 与登记一致。`e2b_selfcheck.py` L129–146 有对应 6 条断言。
- **SOFT-2（E2b baseline SEM BLOCKED 说明）**：`§0.4` + `stats.sem_source` 明示 `e2b/baseline/sem_r1..3 = BLOCKED(resource)`（avail 6133.0/6110.1/6114.0 < 6144，无数据），SEM 基线复用 `e2/baseline/sem_r1..3`；selfcheck L148–158 直读原始 `result.status=BLOCKED` 3/3。
- **SOFT-3（M4 selfcheck D-T2 标注）**：`§2.4` + `stats.data_quality[D-T2]` 明示 `instance_not_shared_kernel` 字段名/明细矛盾、`ok=true` 含义、隔离由 `killed_pid_not_shared_kernel` + owner 校验承载、`shared_pids` **仅供参考不作门禁输入**；selfcheck L160–174 保留原始矛盾明细。
- 结论：**三项均按要求修好**，且证据自洽。

### 3.5 时间墙 / 审批 — 成立 [SC-2][EC-3]

- 逐 arm `time_wall.json`：N=50 `case_timeout_s=480`、N=100 `case_timeout_s=900`；`approval.human_approved=true`、`approval_ref=E2b-human-preauthorized-20261111`；`wall_violation=false`，`wall_trigger=natural_exit`。
- `cmd.json` 与 `case/summary.json.args_effective` 同源显示 `human_approved=true / approval_ref` 一致。
- 实际墙值（复算 max）：N=50 最大 71.6 s、N=100 最大 83.3 s → **无任何 >5min 实际运行**，也无未授权超墙。
- `prereg.time_wall = {case:120, whole:300, step:30, stall:30, approved_overrun_s:{N50:480, N100:900}}` → 审批在**预注册期**即已登记，非事后补。
- 注：这是「永久特批」的**标准授权**而非单轮点名授权（§4.13 要求「该特定轮次」显式授权）；因为实际未超 5min，未构成违规，但 V5 引用时应把该授权性质讲清。

### 3.6 N=20 结论未被改动 — 成立 [HC-3][EC-3]

- 全量 mtime：`verdict.json` 16:40:06、全部 N=20 `M2LOOP/M1/M3/M4` 冻结件 ≤16:40:06，均早于 R2 复审 16:52:28，更早于 scale 运行 17:13–17:22。
- `verdict.result="met"`；`n_scale.N_measured=[20]`，`N_50/N_100 = BLOCKED(resource)`、`evidence_status=unverified_declaration`（**未被改写**）。
- `stats.headline` N=20 值（3.9791 / 5.2184 / 38.8824 / 1.7511 / 4.4162 / 12.8889）与 R2 记录一致。
- 报告 `§3 Status` 明示 N=50/100 在 verdict 快照**之后**执行、冻结 verdict 未被修改。

### 3.7 宣称边界 — 成立 [SC-1][EC-6]

- `E2B_REPORT.md §8` / HTML 同文：Not world-class/SOTA、Not replace old core、Not FULL、Not cross-workload composite、Not N=50/100 extensibility、Not unbounded、Not adaptive perf gain、Not W1 semantic。
- 关键词扫描：`world-class/SOTA/FULL/infinite/unbounded` 仅出现在该否定段（及 STALL 替换句）；stats 与 gates 无过度宣称。
- 报告与 HTML 的 N 表一致，均带「capacity points / denominator artefact」限定。

### 3.8 新发现：「same-parameter rerun」与事实不符 [EC-3][EC-6]

- `E2B_REPORT.md §0.2/§0.3/§5`、`E2B_GATES.md G9a`、`stats.superseded`/`superseded_cells`、`E2B_CORRECTIONS.md` 均称两个 STALL 件由「**same-parameter** rerun」替换。
- 复算两个作废件与替换件的 `argv`：
  - `w1_n50_base`：`--steady-ms 60000 --poll-ms 100` → `w1_n50_base_b`：`--steady-ms 30000 --poll-ms 200`；
  - `w1_n100_fixed`：`--steady-ms 60000 --poll-ms 100` → `w1_n100_fixed_b`：`--steady-ms 30000 --poll-ms 200`。
- 即**稳态窗口 60 s→30 s、轮询 100 ms→200 ms 被改动**，不是同参数重跑；这恰好也是 W1 N=50/100「30 s vs 60 s 窗口不可比」的直接成因。报告只把它呈现为「窗口不同」，未披露是重跑改参所致。→ SOFT-R3-1。

### 3.9 新发现：产物生成顺序（provenance）倒置 [EC-3][SC-2]

- mtime：`E2B_REPORT.md 17:38:13` → `e2b_selfcheck.py 17:39:50` → `charts/fig2,fig8 17:40` → **`stats/e2b_stats.json 17:41:33`**。
- 报告 `§9` 声称「所有数值读自 `e2b/stats/e2b_stats.json`」，但最终 stats 写入晚于报告与图；值经复算一致，说明大概率是「stats 重跑幂等」，但**无法从时间戳证明报告/图消费的是最终统计件**（D-T5 stale 风险）。→ OBS-R3-4。

### 3.10 新发现：STALL 与适配器终态命名不一致 [EC-3]

- `w1_n50_base` / `w1_n100_fixed` 的内层 `M2LOOP.status=STALL, judgement=undecidable`（报告采用此口径）；
- 但外层 `case/<arm>/result.json.status=FAIL, reason=nonzero_exit:2`，`case/summary.json.counts.STALL=0`，`adapter.log` 记 `natural exit rc=2 status=FAIL`。
- 三值/六值口径未对齐（内层 STALL ↔ 适配器 FAIL）；不影响「作废、不判」这一实际处置。→ OBS-R3-5。

### 3.11 新发现：统计列的两个「事件速率」未并标明 [EC-3]

- `§3.1` 列 `events/s (window)` = `events_per_s_window`（含 invalid 事件，如 W2 N=50 baseline 748/30=24.93）；
- `§3.2` 列 `effective ratio` = `effective_per_s`（剔除 invalid，如 W2 N=50 baseline 14.9）。
- 两列分子不同（W2 N=50 baseline 相差 40%；in-window invalid 345/748），报告未在列层面并标；N=20 处 `§2.2` 有双口径说明，N 表未沿用。→ OBS-R3-6。

## 4. 结论等级

**警示放行（CAUTION-PASS）** — 硬红线未违反；R2 的 3 项 SOFT 已解决；新增 N=50/100 数值经盲复算全部对得上、无 N=20 改写、无门禁越报、无过度宣称。但存在若干**必须送达人类（V5）**的 SOFT/观察项。

- **HARD：无。** 未发现假闭合（文件缺失/空/输出与声明矛盾）、未用 superseded 数值污染判定、未把 N=50/100 写成 gate PASS、未改写 N=20 verdict、未宣称 FULL/世界级/可替代旧核。
- **SOFT / 观察项（不改写数值结论，但引用前应处置）：**

| # | 级别 | 发现 | 条件 | 影响 |
|---|------|------|------|------|
| SOFT-R3-1 | SOFT | 两处「same-parameter rerun」不实：`_b` 替换件把 `--steady-ms` 60000→30000、`--poll-ms` 100→200；这正是 W1 窗口 30 vs 60 s 的直接成因，报告未披露改参。 | EC-3/EC-6 | 不影响数值真伪；但追溯/方法披露错误，引用 N=50/100 与「作废理由」前应更正。 |
| SOFT-R3-2 | SOFT | W2 fixed 降级的**主导错误是 `EUREKA_SHARD_DOWN`（166/200、175/200），非报告所写 `WinError 10048 socket exhaustion`**；且 baseline 的 `outcomes.aborted`（64/192/51）未披露，`turns_failed=0` 易读成「失败只在 treatment」。 | EC-3/EC-6 | 归因偏差会把「treatment shard 层不稳」说成「环境套接字问题」；结论仍须按 lower bound 处理，且应补失败率与 baseline 未完成量。 |
| SOFT-R3-3 | SOFT（图面） | fig2/fig8 以 `"o-"/"s-"` **连线跨 N=20/50/100**，fig8 刻度还标 `x63.1/x1892/x78`；虽有 collapsed 红叉与「NOT a scaling curve」脚注，几何仍是曲线。 | SC-2/EC-3/EC-6 | 「未画扩展性曲线」在文字成立、图形不成立；V5 若把图当作证据截图传播，可能被读成扩展曲线。建议改 scatter/断线并显式标 guide-only。 |
| OBS-R3-4 | 观察 | 产物顺序倒置：report/charts/selfcheck 均早于最终 `e2b_stats.json`（17:38–17:40 vs 17:41:33）。 | EC-3/SC-2 | D-T5 stale 风险；建议按 stats→charts→report→selfcheck 重跑一次留痕。 |
| OBS-R3-5 | 观察 | 「STALL」是内层 `M2LOOP.status`；适配器外层为 `FAIL(nonzero_exit:2)`，`counts.STALL=0`。 | EC-3 | 命名口径不一致；处置（排除、不判）本身正确。 |
| OBS-R3-6 | 观察 | `§3.1 events/s(window)` 与 `§3.2 effective ratio` 为两个不同量（含/不含 invalid）；W2 N=50 baseline in-window invalid 345/748。 | EC-3 | 不影响既有结论；跨列引用易混，建议并标。 |

## 5. 未独立验证项（仅基于声明/源码，未亲自重跑——不得伪装已证伪）

1. `e2b_selfcheck.py` 的「红先证 4/4（改 stats 后 exit 1）」**未重跑**；仅核源码：对证据**只读**（无 `open(...,'w')`/写盘）、无网络/等待循环、无显式代码级时间墙（纯静态复算，秒级）。其断言覆盖 superseded/sem_source/D-T2/N 单元，但**不覆盖 baseline `outcomes.aborted` 对称性**。
2. **PNG 像素级**未目视；fig2/fig8「跨 N 连线」由 `make_e2b_charts.py` 源码几何判定（`plot(...,"o-"/"s-")`）。
3. **provider 限流 vs 本地/器械**的切分：error 串只给出 `WinError 10048/10061`、`EUREKA_SHARD_DOWN`、`EUREKA_NOT_READY`；无 provider 侧限流日志，无法把「provider 限流」与「本地端口耗尽 / shard down」彻底分离（已给出可观测构成比）。
4. 报告/图是否消费**最终** `e2b_stats.json`：时间戳倒置，值经复算一致但**顺序不可证**。
5. N=50/100 `warmup_ready_all=false`（全部格）仅按声明采信；未复查 warmup 判定内部逻辑。
6. 继承自 R2 的未验证项仍成立（M1 全 n 逐样本、SEM baseline 复用 E2、Cliff's δ n=3 方向性）。

## 6. 后续动作

1. **可继续（送 V5）**：N=50/100 数值（0.533/33.67/0.0167/31.53；0.80/7.63/0.133/10.4；turns_failed 312/2224）经盲复算成立，**只能作 MEASURED_EXPLORATORY 容量点**，四格 `baseline_collapsed`，不得作扩展性/超越结论。
2. **须修正（软项，建议 V5 引用前完成）**：
   - 把「same-parameter rerun」改为据实：「同 n/同 provider/同 offset，但**稳态窗 60→30 s、poll 100→200 ms**」；并说明 W1 窗口不可比由此产生。
   - W2 N=50/100 fixed 归因改为「以 `EUREKA_SHARD_DOWN` 为主（166/200、175/200）的器械/架构降级；socket 错误为次」，并补 baseline `outcomes.aborted`（64/192/51）与失败率（≈57.7% / ≈91.4%）。
   - fig2/fig8 改散点或断线，避免跨 N 连线被读成曲线；保留 collapsed 标记与脚注。
   - 按 stats→charts→report→selfcheck 顺序重跑留痕（消 OBS-R3-4）。
   - 统一 STALL/FAIL 命名口径（内层 STALL 与外层 FAIL 的关系写清）。
3. **须人类裁定（V5）**：本审查**不批准 V5、不宣告 FULL**。是否以「限定范围 + 上述软项处置」采信 N=50/100 作**探索性容量点**，由人类 V5 决定；SOFT-R3-1/2 须先送达人类知悉。

---

*本审查仅新增 `e2b/verify/GN004_E2B_REVIEW_R3.md` 与 `GN004_E2B_VERDICT_R3.json`；未改动任何 baseline/treatment/scale/verdict/stats/report 证据文件。*
