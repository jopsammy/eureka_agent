# R1-b · 三轴扫描与 q 曲面 — 交付报告

## 0. 元纪律显式召回（本节点 = 叶 R1-b）

- **① 翁法罗斯之环 `M4-ringofamphoreus`**：角色=叶（单支线只读）；节点=执行/收口；无共享面，未触发跨线；本节点产物=本报告 + surface.json + SURFACE.md；证据落点=`r1b/`。
- **② 石心十人 `cross-branch-coordination`（TSL）**：卡 1/卡 4 均不适用（无跨支线协同，只读 h0 与 modules/模块14）；未起实例/端口/核/桥/Cherry，未触碰他线写面。
- **③ lelouch `G0-zero-mask-meta-discipline-ritual`**：已加载并按 `references/leaf.md` 自查——闭合=单一可验收单元（曲面+报告）；规模虽多 cell 但为同一闭合内批量计算，不拆叶；自建指标已按任务要求做独立器械自检 + 红先证；不越级宣称闭合。

## 1. 范围与写面

- 只写 `test_reports/f38/f38b_w46_qceiling/r1b/**`；只读 `h0_calibration_20261116/**` 与 `modules/模块14_崔判官系统/**`。
- 未改任何原件、未起实例/端口/核/桥/Cherry。`scan.py` 内建代码级 deadline（110s）+ 迭代上限。

## 2. 冻结口径（原样采用）

每 cell 各自 `q = estimate_q(row, algorithm="v3-eb-posterior", params=fit_v3_params(<该 cell calib split>)[0])["q"]`；calib seed=20261119、heldout seed=20261118、n_per_tier=200；**指标在 heldout split 评估**（q 由 calib fit 参数给 heldout 打分，样本外）；`pi1_full = pi1_partial = π1`；tiers=7 档（含 0.70，bias@0.70 直接值）。AUC=跨档 pooled Mann-Whitney；slope=各档 heldout `mean(q)` 对 `p_true` 等权 OLS；ECE=`calibration_error(q,y,10)`；Brier=`mean((q-y)^2)`。

## 3. 器械自检（独立复现，PASS）

- 原始 6 档 / seed=20261119 / 原始 `N_OBS_CHOICES` / π0=0.10 / π1f=0.80 / π1p=0.55：逐档 calib `mean(q)` 最大 |Δ| = **0**（<1e-9）；ΔECE=**0**，ΔBrier=**0**；verdict = **PASS**（`baseline_selfcheck.json`）。
- 基线 heldout 6 档 slope 实测 = **0.500603**（任务预期 ≈0.499，偏差 0.0016，在 0.02 内）。

## 4. 红先证（两跑制）

- **RED**：断言 `abs(baseline_slope-1.0)<1e-12` → **抛出 AssertionError**（完整 traceback 在 `RED.log`）。
- **GREEN**：`abs(baseline_slope-0.499)<0.02` → **通过**（`GREEN.log`，slope=0.500603）。

## 5. 扫描覆盖

- 满格 5×3×3=**45 cell**；实际完成 **45/45**（done=45, failed=0, skipped=0）。**未跑 cell = 无**。
- 批次耗时：core(27)=16.03s，full(45)=27.60s，baseline 自检=0.40s；单批 <120s，整轮 <300s。
- 注：n_obs=64 九格几乎完全相同（tier mean 两两差 <5e-6）——这是「检出饱和后 tier 后验 ∝ tier·ctx 或 (1−tier)·ctx、与 π0/π1 量级无关」的结构性质，**该列不可当作 π 轴独立证据**。

## 6. 结论

**① 可实现观测档（n_obs≤32、π0≥0.05、π1≤0.70）slope 上界 = 0.5166**，取到该值的格 = **n_obs=16, π0=0.05, π1=0.70**（`n16_pi0_050_pi1_700`）；区间实测 0.3941–0.5166，n_obs≥16 后进入平台 0.513–0.517。

**② 单轴提到 0.8 = 不可能。** n_obs→64 反而 0.4995（检出饱和、上下文主导）；π1→0.85（n≤16）最高 ≈0.516；π0→0.02（n≤16）最高 ≈0.516。全 45 格最高 = **0.5233**（n_obs=8, π0=0.02, π1=0.85）。**须多轴联合，但全格最省组合也仅 0.5233，距 0.8 差 0.277；slope=0.8 在本 q 曲面上不可达（结构上界≈0.52），要达 0.8 须改测量模型/估计器或改 slope 定义。**

**③ 外推边界**：本曲面是「生成器 + v3-eb-posterior」内部曲面上界，**不等于真实世界**。可外推：方向性（低 n_obs 抬 π1/降 π0 提升 slope；n_obs≈16 后饱和进平台）。不可外推：绝对 slope/ECE/Brier、7 档离散支撑与「单样本单次 Bernoulli(y)」测量模型、π0/π1 真实量级、以及饱和后 π 轴不敏感特性。

## 7. 未闭合 / 不可判定

- 45/45 cell 已跑，无「未跑 = 当前不可判定」cell。
- 不可判定项（显式标注，非 PASS）：真实世界绝对斜率与绝对 ECE/Brier —— 本报告只给生成器内曲面上界。
- 结构性观察（已证实，非推断）：大 n_obs 下 π 轴失效；slope 上界由「y=1 与 y=0 后验均值间距（实测≈0.39）+ 上下文通道斜率」共同决定。

## 8. 产物与 task_id

`scan.py`（deadline+参数化 cell 列表）、`render_surface.py`（数据驱动渲染）、`surface.json`（45 cell 全字段+run_id+duration）、`SURFACE.md`（表+结论+未跑清单）、`RED.log`、`GREEN.log`、`baseline_selfcheck.json`、`R1B_REPORT.md`。**task_id = N/A-叶**（本节点由上层拉起，未回传显式 `task_id`）。
