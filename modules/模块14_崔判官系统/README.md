# 模块14 · 崔判官系统（cui-panguan-system）— WP1 实现入口

> 支线：`f38-cui-panguan-system`（S5 独立支线，L2）。
> 规格权威：`.trae/specs/f38-cui-panguan-system/`（`_contract.md` §2/§3/§4/§5/§11/§12 为冻结口径）。
> 执行期唯一产品写面：`modules/模块14_崔判官系统/**`（`_contract §12.2`）。
> **状态（2026-12-02 更新）**：本模块已远超 WP1——F1-v2（Hawkes 信号层）+ B4（独立学习进程）已默认开启并由产品栈 `start_dev` 拉起；E15 W80–W98 已收口（`execution/E15/`）。WP1 段落保留为历史实现记录；运行/运维入口见 §0。

## 0. 现状快照（运行与运维入口）

- **默认运行**：`start_dev` 默认拉起 `u0_cui_producer --arm F1-v2 --f1-arch b4`。
  - `start_dev --no-cui` 完全不拉起；`start_dev --cui-arm S0` 切回 S0；`--cui-snapshot <path>` 指定快照。
  - `EUREKA_F1_DISABLE=1` 仍拉起 producer，但 producer 自降 S0（一键关，非静默）。
  - 冷启动快照 `cui/f1/snapshots/cold_start_v2.json`（缺失/损坏/版本不符 → fail-closed S0）。
- **可观测文件**（每实例 `data_dir` = `test_reports/instances/<tag>/cui`）：
  - `f1_arm_state.json`：启动即写（arm / arch / disabled / f1_version）。
  - `f1_status.json`：W99 起每 ~10s + 退出写一次（arm / learner 健康 / dropped / restarts / snapshot_version / 最近告警）。
  - `f1_events.jsonl`：W99 起告警类 append（`f1_stale_q` / `f1_load_failed` / `f1_b4_failclosed` 等），进程被强杀也不丢。
  - `checkpoints.jsonl` / `attestations.jsonl` / `b4_learner_snapshot.json`：检查点、发布后 verified/counted 旁路、学习器快照。
  - 实例目录：`cui_producer.log`（stdout）、`cui_producer_report.json`（正常退出报告）。
- **运维手册**：`.trae/specs/f38-b-cui-strategy-search/execution/E15/RUNBOOK_F1.md`。
- **`verified/counted` 盘上为 `null` 是占位**：权威值在 `PublishResult` 与 `attestations.jsonl`（按 `trigger_id` join，见 `attestation_for`）。

## 1. 本模块做什么（WP1 截面）

WP1（T1.1–T1.6）只承载**口径判据 + 验证库 v2 + host 治理闸门 + σ/DE 判据**，不承载 Track A/B 产品实现（WP2/WP3）。

| 文件 | 作用 |
|---|---|
| `cui_contract.py` | 跨轨共享常量/契约：D 四口径常量、五时点、错误码、9.9 恒等式、`p_upper`/`p_lower`（小样本 Clopper–Pearson）、I-G7 θ 校验 |
| `cui_validation.py` | 验证库 v2：去泄漏（策略输入白名单/递归扫描）、null 闸门、A8′ 反刷、`bound` 字段、A-CAL-01 oracle |
| `cui_host.py` | HostAdapter 判据：I-G7 五时点不可减、D/density 钳位与 NaN 回退、自报字段降级、滑块只写 θ、覆盖率 |
| `cui_sigma.py` | 理论判据：H0-1 精确 regret、H0-2 方向、9.9 恒等式、`R(D)=a/D+b`、四口径 D、对数正态/Pareto 尾部、DE 校正 |
| `wp1_evidence.py` | 共享证据助手：RED/GREEN 记录器 + 器械自检证据落盘（pid/计数/哈希/mtime/run log） |
| `wp1_aggregate.py` | 汇总三套证据 → `evidence/wp1_redgreen.json` + `evidence/wp1_selfcheck.json` |
| `test_wp1_validation.py` / `test_wp1_host.py` / `test_wp1_sigma.py` | 三套 unittest + 逐判据 RED/GREEN |

## 2. 运行（Windows PowerShell；模块目录内）

```powershell
cd D:\eureka_agent\modules\模块14_崔判官系统
$env:PYTHONDONTWRITEBYTECODE="1"
python test_wp1_validation.py
python test_wp1_host.py
python test_wp1_sigma.py
python wp1_aggregate.py
```

单套 <1s，全部 <5min；仅标准库（无 scipy/numpy）。

## 3. WP1 证据索引（`evidence/`）

| 证据 | 内容 | 当前结果 |
|---|---|---|
| `wp1_validation.json` (+ `_run.log`) | 45 tests / 8 组 RED-GREEN | pass；A-CAL-01 五项全过 |
| `wp1_host.json` (+ `_run.log`) | 14 tests / 12 组 RED-GREEN | pass；I-G7/CLAMP/SELFREPORT/SLIDER 全过 |
| `wp1_sigma.json` (+ `_run.log`) | 31 tests / 9 组 RED-GREEN | pass；9.9/R(D)/p90/DE 全过 |
| `wp1_redgreen.json` | 三套汇总（90 tests / 29 RED-GREEN，逐条 RED=`AssertionError` + GREEN=pass） | `verdict=GREEN` |
| `wp1_selfcheck.json` | 器械自检：pid、tests_run、run_log 哈希/mtime、模块文件哈希、计数对账 | `verdict=PASS` |

关键 metrics：

- **FC3 / A-CAL-01**：`LIB-LEAK=0`，`NULL-AUROC=0.4999 (≤0.55)`，`recode_rejected=true`（real=.596/null=.539），`A8P=1.0 (≥0.20)`，`BOUND-FIELD=1.0` → pass。
- **FC4 / host**：`ig7_reject_rate=1.0`、`clamp_correct_rate=1.0`、`selfreport_participation=0`、`five_timepoints_count=5`、`D_default=4.0`、`D∈[0.25,168]`、`density∈[min,1]`。
- **σ/DE**：9.9 `rhs=9.912`；`R(D)` a=9.91 / b=1.57e-3 / r²=1.0 / D*=6312.10h；`b` 占比 90d=25.50%、D_exp=14.61%；`p90=4.247h`、`p95=8.470h`；`D_default=4.0h`；`coverage@4h=0.8943`；`DE corrected=0.01225 (≤0.05)`，`uncorrected=0.1292`。

## 4. 口径落点（T1.1–T1.3）

- **H0-1**：删除旧 regret 式；`exact_regret_ratio(k)=J(kT*)/J(T*)`，`k=1→1`、`k>1→>1`；`LEGACY_REGRET_K2=0.8088` 仅作历史对照。
- **H0-2**：`T*=[c/(λ·v·x_m^α)]^{1/(2-α)}`，`T*` 随 λ 严格下降；`T*≤RPO→risk`，否则 `→rpo`。
- **H0-3 / G1**：9.9 = 恒等式 `R%·D_exp=α_ret·H·100/2=9.912`（相对误差 ≤1e-3）。
- **G-RPO-4 / G6**：D 单位=小时、R=百分比、`D=D_exp=gap/2`；四口径 `four_D()`；`R(D)=a/D+b`（`r_of_d`/`fit_RD` 不对 D 做滑块范围钳位）。
- **G2 / G3**：null 新闸门 + A8′ + `bound`；策略输入白名单 + 递归真值扫描（`make_policy_inputs` / `policy_score` / `assert_policy_isolated`）。

## 5. 未闭合 / 不可判定 / 待上级裁决

1. **WP1 未闭合**：本目录只完成实现与自证据；需 GN-004 / 主线程独立审查 + 人类裁决，不得据此宣称闭合。
2. **DE 未校正 18.55% 未复现**：按指定 Wald `p_lower(z=1.96)` + `Binomial(n/DE)` 算法实测未校正 **12.92%**，不是规格注释的 18.55%（18.55% 更接近 null/score 方差变体）。**主判据不受影响**：`corrected=1.225% ≤ 5%` 成立。已在 `wp1_sigma.json.undecidable` 登记，未回拟合注释。
3. **GPD 形状 `xi` 未实装**：尾部为 Pareto/Hill 点估计（R10 允许 Pareto/GPD），未给 GPD `xi` 区间。属未闭合增强项。
4. **A8′ 文档口径张力（待主线程/规格 owner 对齐）**：`04_测试与红队.md §1.8` 字面「always-PROTECT 空策略必须被 A8′ 拒绝」，而 `02 §4 / 03 §2.4 N-3` 的机判定义为 `protect_rate ≥0.20`。当前实现按 `02/03` + 本轮任务口径：always-PROTECT→1.0 通过、never-PROTECT→0.0 拒绝。若以 `04` 字面为准需改判据，请裁决。
5. **`theta` 视图含内部标记**：钳位时保留 `density_clamped`（及 `speculative_checkpoints`），与 `06 §B.5.3` 的 `theta={density,explore_budget,risk_gain}` 形状不完全一致；仅影响视图整洁，不影响 I-G7/钳位判据。
6. **`run_validation` 未显式给 `protect_rate` 时按 1.0 计 A8**：调用方应显式传值；否则 A8 仅表示「未验证」而非通过。
7. **真实数据依赖项（转 WP2/WP4）**：真实 SSE/db 事件名与 agent 字段未在真实流核对（host `undecidable`）；真实 640 场景 null 生成器、真实工作负载 σ/DE、跨域结论仍为条件值/当前不可判定。

## 6. 写面声明

本模块只写 `modules/模块14_崔判官系统/**`；未写 `modules/模块0_核适配层/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/documents/**`、`.trae/specs/**`。未 kill 进程、未重启共享核 4096 / 桥 8770、未调用 `question`。
