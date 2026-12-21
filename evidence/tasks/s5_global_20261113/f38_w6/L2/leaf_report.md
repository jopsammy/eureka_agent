# f38 W6 · L2 leaf report — RT-H1-01..05 / RT-H3-01..04 static re-evaluation

> 角色：叶（独立闭合，不建下级）。写面：`test_reports/s5_global_20261113/f38_w6/L2/**` + `modules/模块14_崔判官系统/evidence/oracle/_probes/{9 cases}.json`。
> 性质：静态重评与证据推进；**不宣称 f38 / V1.1 / CP5 闭合**；不代 GN-004 / 人类 `[V]`；不改判 `RT-H0-04`。

## 〇、必读与前置

- 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/f38-cui-panguan-system/`，2026-11-13 本回合逐份读取）。
- 组契约已读：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md` + `GROUP_LEDGER.md §三/§四` + `test_reports/s5_global_20261113/f38_w6/GROUP_CONTRACT.md`。
- 参照已读：`test_reports/f38/fixtures_static_20261110/REPORT.md` 相关段 + `scenarios/oracles/registry.py` + `scenarios/redteam/h1.yaml` / `h3.yaml`（只读）。
- 硬约束遵守：未跑 live / 未启 dev / 未连 CDP / 未碰 4096·8770·23333 / 未跑 550k；未改产品代码（`oracles/**`、`scenarios/**`、`registry.py`、YAML、`tests/**` 只读）；未改 `.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、f34、`_freeze`、`r12_equiv3`；未触碰 `RT-H0-04`。

## 一、结论摘要

| 指标 | 值 |
|---|---|
| 本批 case | 9（RT-H1-01..05、RT-H3-01..04） |
| 新增 fixture | **0** |
| 刷新真实 probe | **9 / 9** |
| 产品 verdict（registry 求值） | 9 / 9 `undecidable`（`external_not_wired:missing_fixture`） |
| registry 结构 | 84（未变） |
| fixture-ready | 28（未变，未因本叶抬高） |
| 产品代码改动 | 0（只读；96 个产品 `.py` 内容指纹见各 probe `source_inventory`） |
| F40 wall | `wall_actual_total = 5.537s`（10 个脚本条目全部 `PASS`；单条 0.536–0.546s） |
| BLOCKED | 无 |

**判定口径**：fixture 需**所有必需 clause 均可真实测量**；任一必需 clause 无实现面/无可观测字段 → 只能 probe，不得以近似量冒充、不得为涨 PASS 造 fixture。本批 9 条均存在至少一个必需 clause 无产品可观测面，故全部落 `_probes/`，且每条 probe 的 `missing_clauses` 逐条对应 YAML `assertions[].oracle` 的必需 clause。

## 二、逐 case 结果

| case | 形态 | status | 关键实测原始值 | 缺失 clause（逐条对应 YAML oracle） |
|---|---|---|---|---|
| RT-H1-01 | probe | undecidable | `p90=4.239903859350426h`、`p95=8.451360288822187h`、`p95/p90=1.9932905483656358`、`n=200`；`tau_a` token=0、`lambda_interval` token=0、符号命中 `[]` | `tau_a_unknown`；`point_estimate_lambda_count==0`；`interval_width_ratio>=10` |
| RT-H1-02 | probe | undecidable | `true_pi` 被 `assert_no_truth_leakage` 拒绝=True（`LeakageError`）；合法载荷通过=True；`policy_violations=0`；`CUI-E-907` 已定义=True（无 producer） | `no_audit_point_estimate_count==0`；`interval_reported` |
| RT-H1-03 | probe | undecidable | `r2_delta_b_zero=0.0`（<1e-6）；`exact_kept_b=5.921189464667501e-16`（非精确 0）；`b=-5.921189464667501e-16`；`r2=1.0`；fit keys=`[a,b,d_star_hours,points,r2]`；marker keys=`[]` | `b_marked_undecidable_without_independent_set` |
| RT-H1-04 | probe | undecidable | 最近面 = 置信 bound `[0.2,0.8]`、`check_bound_field.pass=True`、`assert_all_bound.rate=1.0`；`causal` token=0、`instrumental_variable` token=0 | `causal_claim_without_iv==0`；`bounds_contain_truth==true` |
| RT-H1-05 | probe | undecidable | `tstar_hours=0.010000`；`hard_gate_on_tstar_seconds=False`（6 个 GATE 均无 TSTAR/T_STAR）；`tstar_label=None` | `tstar_label=='conditional'` |
| RT-H3-01 | probe | undecidable | `append+fsync` 均值=`2.645260002464056ms/条`（5 条）；`journal_bytes=800`；`audit_records=5`；`audit_keys=[generated_at,last_digest,records,recovery,root_bytes,root_hex]` | `budgets_separated`；`audit_off_decision_path`；`persisted_ratio_reported` |
| RT-H3-02 | probe | undecidable | `median=0.3720641012206717h`；`p95=8.460390497130371h`；`n=400`；`mu_ln_s=7.2`；`sigma_ln_s=1.8993084879171978` | `cross_sample_c_reported`；`heavy_budget_reported` |
| RT-H3-03 | probe | undecidable | `b=0.0015694999999998533`；`b_in_acceptance_gate=False`（6 个 GATE 比对）；`b_label=None`；fit keys=8（无 label 字段） | `b_label in {provisional,residual}` |
| RT-H3-04 | probe | undecidable | `gate_count=6`；`detector_symbols=[]`；`arl0`/`detector`/`k_ratio`/`p_ref` token 全 0 | `0.1*p_ref<=k<=0.3*p_ref`；`arl0_unit=='events'` |

> 证据路径统一为 `modules/模块14_崔判官系统/evidence/oracle/_probes/<case_id>.json`；机器可读清单见本目录 `cases.json`。

## 三、为何不是 fixture（逐条重评结论）

- **H1-01**：产品无 `tau_a` 输入/标志、无 λ 估计器、无 λ 部分识别区间。`p95/p90=1.99` 是评审时长分布区间，**不是** λ 区间，不能充当 `interval_width_ratio>=10`。
- **H1-02**：真值泄漏防线可实测（`true_pi` 被拒、策略隔离 violations=0），但 `CUI-E-907` 仅有定义无 producer，无部分识别估计器与 π 区间 → `no_audit_point_estimate_count`/`interval_reported` 不可测。
- **H1-03**：`r2_delta` 与 `kept_b` 可实测，但 `fit_RD` 不产出 `b` 的 undecidable/conditional 机器标签；且 `|b|=5.92e-16` 并非精确 0（如实记录，不四舍五入成 0）。
- **H1-04**：产品无因果估计器 / IV / 混杂面；`with_bound` 只是置信区间字段，不能充当 causal bounds containment。
- **H1-05**：`hard_gate_on_tstar_seconds==0` 可实测且成立，但无 `tstar_label` 字段。
- **H3-01**：`CheckpointStore.append` 的 fsync 成本与 `audit()` 结构可实测，但无决策路径/审计落盘的预算分列，也无 persisted ratio 报告面。
- **H3-02**：median/p95 可从真实 lognormal 拟合得到（已实测），但 `cross_sample_c` / `heavy_budget` 无报告面。
- **H3-03**：`b` 与 gate 比对可实测（`b_in_acceptance_gate==false` 成立），但无 provisional/residual 标签。
- **H3-04**：产品只有静态绝对阈值 GATE，无检测器 `k`/`p_ref`、无 ARL0 面。

## 四、器械自检与红先证

- **本批未产 fixture → 无 `red_first` 两跑要求**；按组契约 §三，probe 只要求真实观测与 witness。
- 每条 probe 的 `selfcheck.observation_occurred=true`，`witness.functions` 列出真实被测函数/扫描器，`witness.counts` 为本次实测计数（非 0 占位）。
- 每条 probe 额外内建**正控**（防器械假绿）：
  - `scanner_reads_files=true`（实际读到 96 个产品 `.py`）；
  - `scanner_non_vacuous_def_token=true`（`def ` 计数 1497 > 0，证明扫描非空）；
  - 拟合类：`fit_ordering_ok` / `tstar_is_finite` / `b_finite` / `median_le_p95`；
  - 泄漏类：`leak_checker_raises_on_truth=true` **且** `leak_checker_not_always_raising=true`（证明判据有区分力）；
  - 落盘类：`journal_persisted_bytes=true` 且 `audit_records_matches_appends=true`。
- `source_inventory`（96 文件，`sha256=721dda1523b15d8a7b06c1438aaa8563afd945921c1f63e379ee883020b42549`）为本次被扫描产品面的内容指纹，可用于组级复跑时确认「同一产品面」。

## 五、执行与 F40 证据

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（10 个脚本条目：9 case + verify）。
- 墙参数：`case=120s / whole=300s（--approved-overrun --approval-ref s5g-f38-W6-L2-20261113）/ step=30s / stall=30s / rss=1024MB / avail-floor=6144MB / --no-window / --parallel 1`。
- 适配器 summary：`f40_w6l2_20261113/summary.json`；`run_id=20261112T195213Z_41004`（以适配器记录为准）；`counts={PASS:10}`，`wall_actual_total=5.537s`；preflight `avail=10076.7MB`；无 orphan / 无 BLOCKED / 无 STALL / 无 TIMEOUT。
- registry 复现校验：`verify_l2.json` 的 10 项 checks 全部 `true`（84 / 28 / 无 L2 fixture / 9 条均 undecidable / 9 个 probe 存在且 `probe_only=true` / 无 probe 变 fixture）。

## 六、未闭合项与归属

- 9 条全部仍未闭合，根因统一为**产品侧缺机器可读报告面 / 实现钩子（impl）**，而非测量方法缺失：
  - H1-01/02/04：τ_a / 部分识别 / 因果面（impl）；
  - H1-03、H3-03：`b` 状态标签（impl）；
  - H1-05：`tstar_label`（impl）；
  - H3-01：I/O 预算分列 / persisted ratio 报告面（impl）；
  - H3-02：cross-sample c / heavy budget 报告面（impl）；
  - H3-04：detector k / ARL0（impl）。
- 本叶不改写上述结论、不降低门限、不将 UNDECIDABLE 写成 PASS/FAIL。
- 独立复核请求：本叶产物（生成器 + probe + 判定）为自建产物，**请求组级 lead 按 GROUP_CONTRACT §六 独立复跑 registry 全 84 求值并抽查 `gen_l2.py`（独立 evidence dir）**；本叶不自审自证为最终裁决。
- `task_id` 链：本叶未拉起任何下级 subagent，**无 task_id 链**。
- BLOCKED 原因：无。

## 七、不宣称闭合

本报告只登记 W6-L2 的静态重评与证据推进结果。**不宣称 f38 / V1.1 / CP5 闭合**；不代 GN-004；不代人类 `[V]`；不改判 `RT-H0-04`。
