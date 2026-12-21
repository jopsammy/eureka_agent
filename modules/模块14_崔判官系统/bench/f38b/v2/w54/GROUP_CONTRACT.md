# W54 · 策略 X 的密度-保护前沿与闭环收敛 — 组级契约（group lead 冻结）

> 角色：W54 中层 / group lead。两叶（叶1 前沿计算 / 叶2 闭环收敛）共享本契约与唯一器械。
> claim：**model-conditional**（v3 耦合 latent-risk 崩溃模型，rho=0.5）；不推真实世界 / 不宣称产品可用 / 不宣称 causal / **不宣称闭合**。三值标注，不伪绿。
> 召回：`G0-zero-mask-meta-discipline-ritual`（G0）· `M4-ringofamphoreus`（本支线写面）· `cross-branch-coordination`（共享面只读、不重启、不起实例）。

## 0. 冻结定义（任务块原文，不得改）

- **核步** = 每个 `tool_event`（写步）。
- **损失** `L` = 崩溃点核步序号 − 最近更早打点的核步序号（无则回退会话起点）。
- **`d`** = 可耐受损失（核步数）；`d=0` ⇒ 稠密打点。
- **保护率** = `P(L ≤ d)`。
- **密度** = 打点数 / 核步数（并报“每窗打点数”作对照）。
- **目标**：给定 `d`，用**最低密度**达到“稠密保护”的给定比例（90% / 95%）；给**帕累托前沿**。

> **打点口径（组级冻结，2026-11-27）**：为使 `d=0` 的稠密打点保护 = 1（任务块上界），采用**含自身**语义——打点在第 `i` 核步则 `L_i = 0`；否则回退到 `≤ i` 的最近打点，仍无则回退会话起点（`L = i+1`，1-based）。这与 W48/W49/W50 的“打点不保护自身”pre-step 语义不同，是 W54 任务块“d=0 ⇒ 稠密打点 / dense 保护 1”直接强制的。`instrument.loss_vector` / `loss_matrix` 已按此实现并做过 DP-vs-brute 交叉验证。

## 1. 组级交付物（唯一共享器械）

唯一共享器械 = `bench/f38b/v2/w54/instrument.py`（本仓 `modules/模块14_崔判官系统/bench/f38b/v2/w54/`）：

- `build_session(base, n_steps, seed, arm="S3")`：单一合成会话、真实 S3 模板窗结构 + 经验字节分布；`n_steps=48`，`CANVAS_SEED=20261127`。
- `fit_qhat(base)` / `q_by_step(model, sess)`：冻结 H1 q̂（W48 `fit_calibration` on W15 pooled S2；tier-blind）。
- `true_hazard(sess, tier, rho=0.5)`：v3 耦合 hazard（声明崩溃模型）。
- `crash_matrix(sess, tier, rho, R, seed)`：每核步独立 Bernoulli 崩溃（R×n）。
- `threshold_place(q, theta)`：`X_hazard`——累积 `Σ q_i ≥ theta` 即打点并清零。
- `bernoulli_place_many(p_vec, n, R, seed)`：`uniform-k`（每核步固定概率 `p`）。
- `qtilt_p(q, density, gamma=1.0)`：`X_q_tilt`（`p_t ∝ q_t^γ`，均值密度匹配）。
- `dp_place / oracle_place / spacing_place`：精确-`C` 含自身 DP；oracle=真实 hazard 权重上界；spacing=常数权重结构最优（不用 q 的下界/对照）。
- `loss_vector / loss_matrix / eval_det / eval_many`：`P(L≤d)` + Wilson 95%。
- `calibrate_theta(q, haz, d)`：二分 `theta` 使该策略自身模型下 `E[L]=d`。
- `density_for_target / pareto_frontier / monotone_envelope / per_window_counts`：前沿工具。

**器械自检（group lead 已验证）**：`smoke_w54.py` — loss_vector==loss_matrix；DP inclusive 对 n=8/10/12 的 brute force 全等；稠密 `d=0` 保护=1；X_hazard 在 d=1 于 density≈0.31 得保护≈0.65（同密度 uniform≈0.31）。叶使用前可复跑 `python .../w54/smoke_w54.py`。

## 2. 组级口径（冻结）

- 模型：v3 `hazard_v3(f, tier, rho=0.5)`；tiers `low/medium/high`。
- `d ∈ {1,2,3,5,10}`；`d=0` 仅用于红先证/密度上界。
- `N_STEPS=48`；`R_MC=500`（每格崩溃/放置重采样 ≥500）；`CANVAS_SEED=20261127`。
- 密度网格（uniform / X_q_tilt / oracle / spacing）：`DENSITY_GRID = (0.02,0.05,0.10,0.15,0.20,0.30,0.40,0.50,0.65,0.80,0.90,1.00)`。
- `X_hazard` 用 θ 扫描（覆盖约同等密度区间），θ(d) 额外做一次 `E[L]=d` 标定点。
- 目标：`TARGETS=(0.90,0.95)`；稠密保护 = density 1 的保护（=1）。
- **逐格核对打点数**（W48b/W49b 教训）：每格必须记录 `realized_ckpts`（实际打点数）与 `density=realized/n`；DP 格断言 `realized == C`；`per_window_counts` 一并落盘。
- 种子固定并写入 JSON；单脚本 **≤300s 代码级 deadline**（脚本内 watchdog），RSS 记录；不改 v2/v3 冻结物。

## 3. 两叶分工与验收

| 叶 | 交付 | 验收 |
|---|---|---|
| **叶1 前沿计算** | 5 d × 3 tier × 6 策略（dense / uniform-k / X_hazard / X_q_tilt / oracle_placement / spacing_blind）的 `(密度, 保护)` 点估计 + Wilson 95%；“达到 0.90/0.95 所需密度”表；“帕累托前沿”；`X_hazard vs uniform-k` 同密度保护差 + CI；红先证 ①d=0 非 dense 保护=1（必抛）②密度 0 保护>0（d=0，必抛）；逐格打点数核对 | instrument 自检复跑 ok；每格 events≥? 记录；DP 打点数==C；同密度对比为配对差 bootstrap 95% CI；三值结论 |
| **叶2 闭环收敛** | q0 故意粗（常数 0.5）；X_hazard 多轮（≥6 轮）：每轮打点→观测崩溃→Beta 后验更新 λ̂→下一轮；记录每轮保护率/密度/λ̂ 误差（MAE、Pearson）；给出“多少轮后保护率 ≥ oracle-X 的 90%/95%/99%”；反例检查（保护率不降 / 更新不收敛，如实报） | 收敛曲线表；oracle-X = X_hazard 用真实 λ 且 θ 标定到 E[L]=d；红先证（同叶1 两条）；轮次/种子/命令/耗时落盘；三值结论 |

## 4. 串并行 / 依赖 / 失败回退

- 两叶**并行**；共享只读器械 `instrument.py`；各自独立 runner / 证据目录 / NOTE。
- 叶发现器械 bug → **返回闸门包**（证据 + 复现 + 选项），**不得静默改口径**；group lead 裁决后同一 `task_id` 续接。
- 不改 v2/v3 冻结物；新文件只落 `bench/f38b/v2/w54/**`、`evidence/tasks/f38/f38b_w54_*/`。
- 证据目录命名：`evidence/tasks/f38/f38b_w54_frontier_<UTC>/`、`evidence/tasks/f38/f38b_w54_closedloop_<UTC>/`。
- 叶 NOTE 落 `w54/leaf1/NOTE.md`、`w54/leaf2/NOTE.md`（三段交接 + 召回记录）。

## 5. 成本 / 窗口

- 单脚本 ≤300s（代码级 `_Watchdog`）；RSS 记录；种子固定。
- 超时/CPU 争用 → 减少非关键格 / 降 R，**不得删语义层**；关键判决格必须 R≥500。

## 6. 组级裁决（2026-11-27，group lead）

- **DP 不变式更正**：DP 策略允许返回 `<= C` 点；density = realised/n。饱和格（protection=1）返回更少点是“最低密度达同一保护”的目标所要求，不是缺陷。亚满区 
ealised == C 已逐格核对通过。详见 GROUP_ADJUDICATION_W54.md。
- **含自身语义**：W54 冻结定义下打点保护其自身（d=0 dense 保护=1）；与 W48/W49/W50 的 pre-step 语义不同，已由任务块“d=0 ⇒ 稠密打点”强制。
- **插值噪声**：density_needed 由粗密度网格插值，饱和区（如 d=10）存在 ±1 网格步噪声，不作策略优劣结论。
