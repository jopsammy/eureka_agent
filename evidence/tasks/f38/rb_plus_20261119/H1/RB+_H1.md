# Rb+ · H1 叶 · 低 p 估计命中（C1–C8，AMENDMENT-01 口径）

> **叶**：L-H1（f38 Rb+ 组级 lead 下的 **H1 叶**，本会话）
> **PREREG**：`RB+PREREG-20261119-v1` + **AMENDMENT-01**（`../RB+_PREREG.md`，已冻结）
> **组级契约**：`../GROUP_CONTRACT.md` §二 L-H1（依赖 O + R；不改算法；不改 PREREG）
> **机读结果**：`RB+_H1.json`（逐档 / 逐 seed / 收敛 / regret / gap / 红先证 / 自检 / verdict）
> **机器草表**：`tables.md`（由 `h1_probe.py --stage aggregate` 生成，数值唯一来源 = JSON）
> **执行入口**：F40 `test_reports/_harness/test_entry_adapter.py`（唯一入口）
> **Verdict（H1）**：**FAIL**（C5 / C6 / C7@.20 / C8 未达预注册判据；C1–C4 全过）
> **Verdict（G2 power）**：**PASS**（CI/ESS 足以判 C1–C8；**未使用**那唯一一次 top-up）
> **声明**：本文件**不宣称 RT-H0-04 通过、不宣称 f38 闭合**；H1 ≠ H2（q 准 ≠ 系统扛灾）。

---

## 0. 一句话

在 5 个 held-out seed × 6 档支撑（N = 10k/2k/1k/500/500/500，合计 **72500 行**）上，v3-eb-posterior 的 `q` **如实**满足保守性/精度/有效样本/区间四类判据（C1–C4 全过，等档权 pooled bias `+0.0855`、逐档 MAE ≤ 0.111、CI 宽度 ≤ 0.0145），**但没有**通过阈值保护与 regret 判据：`must_protect_high = 0.8446 < 0.90`（C5/C6 FAIL）、`MAE@32 > MAE@4 @ p=.20`（C7 FAIL）、`CVaR95(regret) = 0.2522 > 0.10L`（C8 FAIL）。oracle gap 极小（逐档 `−0.0037 ~ −0.0069`），**瓶颈不在估计器的信息恢复，而在阈值/覆盖决策层**（交 D 归因，本叶不改判据、不改算法）。

---

## 1. 已读输入（动手前，逐条）

| # | 文件 | 读到的要点 |
|---|---|---|
| 1 | `../RB+_PREREG.md`（含 **AMENDMENT-01**） | §一符号、§二 `p_refuse=.20`/损失矩阵、§三 C1–C9、§四 N 与 5 seeds、§四-bis 高 p 块、§六 G0–G7、§九器械/红先证/四值、§十写面/时间墙；A1-1..A1-7 覆盖后的 C1/C5/C6/C7 |
| 2 | `../GROUP_CONTRACT.md` | L-H1 边界/交付物/消费者/验收（G2 可判 + 可独立复算）、组级基线（`τ=.20`、生成器不改参、F40 唯一入口）、§三 证据目录、§四 台账 |
| 3 | `../O/RB+_ORACLE.md` + `RB+_ORACLE.json` + `rbplus_oracle_core.py` | 五项审计与 `max_abs_delta=1.67e-16`；`build_round_dataset` 定义；**oracle 在 4 档支撑下 `q ≤ 0.1814 < τ`**（§8-1）与 C5/C6 样本缺口提示（§8-3） |
| 4 | `test_reports/f38/h0_calibration_20261116/generator.py` + `DESIGN.md` | 测量模型常量（`π1=.80/.55`、`π0=.10`、`n_obs∈{4,8,16,32}`、`density/d_hours` 通道、`z(p)`）、`config_fingerprint`、种子表；**参数不改** |
| 5 | `modules/模块14_崔判官系统/cui_calibration.py` + `cui_validation.py` | `estimate_q` 入口（`assert_no_truth_leakage` → `make_policy_inputs` → v3 后验）、`ALGORITHM_VERSION="v3-eb-posterior"`、`V3_REQUIRED_PARAMS`；`POLICY_FEATURE_KEYS` / `FORBIDDEN_POLICY_KEYS` / `calibration_error` |
| 6 | `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` | §三 H1 证据矩阵（保守正偏/阈值命中/收敛/regret/偏差界）、§六 决策价值与最小决定性证据、§七 样本量/资源现实 |

**另读**：`test_reports/f38/h0_calibration_20261116/probe_round3.py`（v3 的 `fit_v3_params` 拟合口径，原样照搬，不改语义）、`metrics_common.py`（冻结指标原语）、`test_reports/_harness/README.md`（F40 审批门 / 六值 / 证据九件套）、`../GROUP_LEDGER.md`（组账口径，只读）。

---

## 2. 设计与口径（运行前钉死）

### 2.1 数据（PREREG §四 + AMENDMENT-01 A1-1/A1-6/A1-7）

| 块 | 定义 | 每 seed 行数 |
|---|---|---:|
| **main**（C1–C6, C8, gap） | `generate_split(seed, tiers=(.01,.05,.10,.20,.40,.80), n_per_tier=10000)`，每档取**前缀** `10000/2000/1000/500/500/500` | **14500**（低 4 档 13500 + 高 2 档 1000） |
| **cap**（C7 收敛） | `generate_autoregression(seed+1000×cap, tiers=6, n_per_tier=10000, steps=1, n_per_step=cap)` → 每样本恰好一批固定 `n_obs=cap` 的新鲜审计；同样取前缀 | **14500**（×4 cap） |

- 5 个 held-out seeds：`20261119 / 20261124 / 20261125 / 20261126 / 20261127`；**main 合计 72500 行**（低 4 档 67500 + 高 2 档 5000）。
- **生成器零改动**；cap 块用的是生成器**公开形参**（`steps=1` / `n_per_step=cap`），非修改测量模型（A1-7 要求「固定 `n_obs_cap` 的对照块」，这是唯一不改代码的构造路径，已在 JSON `design` 记录）。
- calib seed `20261129`（`n_per_tier=200`，6 档 1200 行，沿用 H0-CALIB DESIGN 的 split 规模）：**只拟合一次**，5 seeds 复用（`params_fingerprint` 在 5 个 main meta 与 aggregate 中逐字一致：`7158bf35…b8817`）。
- bootstrap seed `20261128`，**paired + 按 seed 聚类**（两级：先重抽 5 个 seed，再在 seed 内重抽行），1000 次。

### 2.2 估计与 oracle

- **估计**：逐行 `estimate_q(features, algorithm="v3-eb-posterior", params=<calib 拟合>)`；`features` 直接取生成器产出的策略可见字典（不改写、不注入 `p_true/y`）。
- **oracle**：**复用 O 叶已审计实现**（`rbplus_oracle_core.log_marginal_binom` / `loglik_context` / `binomial_pmf` / `marginal_binom_pmf` / 常量），把支撑由 O 的 4 档**加宽到 6 档 + 等量先验 1/6**（A1-6）。加宽是否忠实：`oracle_q_support(..., support=4档, prior=1/4)` 与 `rbplus_oracle_core.oracle_q` **逐位相等**（`abs_delta = 0.0`，JSON `instrument.oracle_identity`）；第二实现（显式 y 边缘化、直接概率算术）在 5×2400 行上 `max_abs_delta = 3.89e-16`。
- **决策规则（冻结）**：`protect ⇔ q ≥ τ(=.20)`；`degraded=True` 或 `|q−τ| < 0.02` ⇒ `abstain`，**按 PROTECT 计**；`abstain` 比例 ≤ 0.25。

### 2.3 运行前确定的口径（不因结果改动）

1. **C1 pooled 主口径 = 等档权（每档 1/4）**；行加权（按 N）只作辅助披露（A1-4）。
2. **C5/C6 用保护矩阵**：`must_protect_high = P(protect | p∈{.40,.80})`、`false_protect_low = P(protect | p∈{.01,.05})`；`hit_at_boundary = P(protect|p=.20)` **只报告不设门**（A1-2/A1-3）。
3. **C7 只在 4 个低档判**（`.01/.05/.10/.20`），按 A1-7 的固定 cap 块计算 `|bias@32−bias@16| ≤ 0.03` ∧ `MAE@32 ≤ MAE@4`；`32` 不稳（前者破）⇒ 该档记 `abstain`。
4. **C8 主口径 = 低 p 带 `p ≤ .20`**（对齐 PREREG §三「H1 estimand 在 p_band 内」）；**6 档全量只作辅助披露**。`regret = loss(q 策略) − loss(oracle 策略)`，`loss = L·1[miss] + C·1[protect ∧ ¬disaster]`，`L=1, C=.25`，`oracle 策略 = protect ⇔ p_true ≥ τ`，`y_true` 仅在评测侧使用。
5. RED/GREEN 两跑：RED = 反事实断言必 `AssertionError`，GREEN = 谓词必须能**接受**满足判据的输入（不是接受本次实测值——实测值是否满足是**结果**，不是器械有效性）。

---

## 3. C1–C4（逐档 + pooled，5 seeds pooled）

### 3.1 逐档（T1）

| tier | n | mean q | bias | MAE | ESS | C1 ∈[−.02,+.25] | C2 ≤.15 | C3 ≥200 |
|---:|---:|---:|---:|---:|---:|:--:|:--:|:--:|
| 0.01 | 50000 | 0.11677 | **+0.10677** | 0.10677 | 50000 | PASS | PASS | PASS |
| 0.05 | 10000 | 0.15963 | **+0.10963** | 0.11017 | 10000 | PASS | PASS | PASS |
| 0.10 | 5000 | 0.18663 | **+0.08663** | 0.09628 | 5000 | PASS | PASS | PASS |
| 0.20 | 2500 | 0.23898 | **+0.03898** | 0.10842 | 2500 | PASS | PASS | PASS |
| **pooled（等档权）** | — | — | **+0.08550** | 0.10541 | — | **PASS ∈[0,+.15]** | — | — |
| pooled（行加权，只披露） | 67500 | 0.15199 | +0.08302 | 0.11569 | — | — | — | — |

- **保守正偏成立**：四档 bias 全为正，最低 +0.039（`.20`），无系统性低估。
- ESS = N（等权 `w=1`，真算 `(Σw)²/Σw²`），最小 2500，远超 200。
- 行加权与等档权的差（+0.0830 vs +0.0855）来自 PREREG 的每档 N 不等（行加权把 `.01` 放大），**不是** oracle 式偏差；按 A1-4 只作披露。

### 3.2 C4 区间（T2，paired cluster bootstrap，1000 次）

| tier | CI low | CI high | width | 判据（≤0.10 ∧ 不整体 <−0.02） |
|---:|---:|---:|---:|:--:|
| 0.01 | +0.10610 | +0.10745 | 0.00135 | PASS |
| 0.05 | +0.10696 | +0.11248 | 0.00552 | PASS |
| 0.10 | +0.08210 | +0.09133 | 0.00922 | PASS |
| 0.20 | +0.03219 | +0.04672 | 0.01453 | PASS |
| pooled（等档权） | +0.08334 | +0.08788 | 0.00455 | PASS |

> 5 个 `abstain` 比例逐档：`.01 0.0727 / .05 0.1187 / .10 0.1430 / .20 0.1340 / .40 0.1324 / .80 0.0384`，pooled **0.0869** ≤ 0.25（不触发 `UNDECIDABLE`）。

---

## 4. 逐 seed 表（T7）

| seed | bias(.01) | bias(.05) | bias(.10) | bias(.20) | eq bias | eq MAE | P(protect \| p=.20) | P(protect \| p∈{.40,.80}) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261119 | +0.10619 | +0.11016 | +0.08359 | +0.03308 | +0.08325 | 0.10366 | 0.544 | 0.827 |
| 20261124 | +0.10707 | +0.11331 | +0.08108 | +0.03338 | +0.08371 | 0.10345 | 0.534 | 0.855 |
| 20261125 | +0.10658 | +0.10797 | +0.09041 | +0.04588 | +0.08771 | 0.10853 | 0.552 | 0.846 |
| 20261126 | +0.10730 | +0.10643 | +0.09085 | +0.04351 | +0.08702 | 0.10682 | 0.552 | 0.846 |
| 20261127 | +0.10670 | +0.11029 | +0.08722 | +0.03905 | +0.08581 | 0.10459 | 0.556 | 0.849 |

> 逐 seed 极稳：同档 bias 跨 seed 波动 ≤ 0.013（`.20` 档最大），`P(protect|high)` 波动 0.027。**没有**任何一个 seed 单独达标 C5/C6（最高 0.855 < 0.90）。

---

## 5. C5 / C6 阈值保护（FAIL）

| 组 | n | P(protect)* | P(q≥τ)（不含 abstain） | P(abstain) | 判据 |
|---|---:|---:|---:|---:|---|
| `p∈{.40,.80}` → **must_protect_high** | 5000 | **0.8446** | 0.8032 | 0.0854 | **要求 ≥ 0.90 → FAIL**（差 0.055） |
| `p∈{.01,.05}` → **false_protect_low** | 60000 | 0.1639 | 0.1171 | 0.0804 | 要求 ≤ 0.30 → PASS |
| `p=.20` → `hit_at_boundary`（只报告） | 2500 | 0.5476 | 0.4784 | 0.1340 | 不设门 |

\* `protect = (q ≥ τ) OR abstain`（abstain 按 PROTECT 计，冻结）。

逐档保护率：`.40 → 0.724`（raw 0.656）、`.80 → 0.930`（raw 0.910）。⇒ **C5 FAIL 完全由 `.40` 档驱动**（`.80` 已 0.93）。原因在口径之内：`π0=.10` 的误报地板 + 潜变量 `y` 使 `p=.40` 的样本里约 60% 是 `y=0`（此时 `k~Bin(n,.10)`），后验均值被拉低到 0.326（见 T6），部分样本落到 `τ` 以下。

- **C6**（拒绝域独立门 `must_protect_high ≥ 0.90`）= 同一数值 → **FAIL**。
- 未触发 `UNDECIDABLE`（abstain ≠ 超限）。

---

## 6. C7 收敛（FAIL @ `.20`）

固定 `n_obs_cap` 对照块（每档 N 同 §四；`seed = base_seed + 1000×cap`；5 base seeds 合并）：

| tier | bias@4 | bias@8 | bias@16 | bias@32 | MAE@4 | MAE@16 | MAE@32 | \|b32−b16\| ≤.03 | MAE@32 ≤ MAE@4 | C7 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|:--:|:--:|
| 0.01 | +0.1129 | +0.1060 | +0.1038 | +0.1035 | 0.1129 | 0.1038 | 0.1035 | 0.0003 ✓ | ✓ | **PASS** |
| 0.05 | +0.1165 | +0.1081 | +0.1058 | +0.1045 | 0.1169 | 0.1063 | 0.1050 | 0.0013 ✓ | ✓ | **PASS** |
| 0.10 | +0.0931 | +0.0877 | +0.0865 | +0.0846 | 0.1015 | 0.0964 | 0.0946 | 0.0018 ✓ | ✓ | **PASS** |
| 0.20 | +0.0364 | +0.0381 | +0.0341 | +0.0347 | 0.1030 | 0.1064 | **0.1058** | 0.0005 ✓ | ✗（0.1058 > 0.1030） | **FAIL** |

- **收敛本身是成立的**（`|bias@32−bias@16| ≤ 0.0018`，四档全过；`.01` 的 bias 随 n 单调下降 0.1129→0.1035）。
- `.20` 的失败项是 **`MAE@32 ≤ MAE@4`**，差 **0.0028**。诚实边界：三个 cap 块用的是**不同 seed**（`base+1000×cap`），而 main 逐 seed `MAE(.20)` 实测 **0.1023–0.1192（跨 seed 极差 0.017，sd ≈ 0.007）**，故 0.0028 落在块间噪声量级（≈0.4 sd）；但**判据是冻结的合取式，仍判 FAIL**，不做事后重读。
- `32` 仍"不稳"的定义（`|bias32−bias16| > 0.03`）**未触发** ⇒ 不记 `abstain`。

---

## 7. C8 Regret（FAIL）

`loss = 1·1[miss] + .25·1[protect ∧ ¬disaster]`，`miss = y_true=1 ∧ ¬protect`；`regret = loss_q − loss_oracle`。

| 口径 | n | mean regret | **CVaR95** | mean loss q | mean loss oracle | protect q / oracle |
|---|---:|---:|---:|---:|---:|---:|
| **低 p 带（主口径）** | 67500 | **+0.01330**（≤0.02 ✓） | **+0.25222**（要求 ≤0.10 → **FAIL**） | 0.04339 | 0.03009 | 0.195 / 0.037 |
| 6 档全量（辅助） | 72500 | +0.01024 | +0.25848 | 0.04531 | 0.03508 | 0.240 / 0.103 |

**regret 分解（低 p 带）**：

| regret 值 | 行数 | 占比 | 含义 |
|---|---:|---:|---|
| `+1.00` | 10 | 0.0001 | `y=1` 且 q 未保护（真漏保护） |
| `+0.25` | 10372 | 0.1537 | q 保护但 `y=0`（过度保护成本） |
| `0.00` | 54572 | 0.8085 | 两策略损失相同 |
| `−1.00` | 1425 | 0.0211 | q 保护且 `y=1`（oracle 不保护，q 更优） |

- `CVaR95` 的「最差 5%」= 那批 `+0.25` 的过度保护行（3375 行中 3365 行为 +0.25），故 `CVaR95 ≈ C = 0.25L`。
- 结论：**C8 失败不是估计误差造成的**（gap 见 §8），而是**决策层成本结构**：低 p 档 `q` 的保护（含 `|q−τ|<0.02` 的 abstain 强制 PROTECT，占低带 8.7%）在 `y=0` 占多数的行上产生 `0.25L`，而预注册门限 `0.10L` 低于单次过度保护成本本身 ⇒ 该门在「abstain→PROTECT」口径下几乎不可达。**本叶记录该事实，交 D 归因（决策层 2c），不改判据、不改算法。**

---

## 8. Gap vs 6 档 oracle（同批样本）

| tier | n | mean q | mean oracle | gap | MAE q | MAE oracle |
|---:|---:|---:|---:|---:|---:|---:|
| 0.01 | 50000 | 0.11677 | 0.12042 | **−0.00365** | 0.10677 | 0.11042 |
| 0.05 | 10000 | 0.15963 | 0.16365 | **−0.00402** | 0.11017 | 0.11401 |
| 0.10 | 5000 | 0.18663 | 0.19094 | **−0.00431** | 0.09628 | 0.09881 |
| 0.20 | 2500 | 0.23898 | 0.24460 | **−0.00562** | 0.10842 | 0.11130 |
| 0.40 | 2500 | 0.32584 | 0.33247 | −0.00663 | 0.17379 | 0.17272 |
| 0.80 | 2500 | 0.49572 | 0.50260 | −0.00688 | 0.30428 | 0.29740 |

- **估计器与 oracle 的差 ≤ 0.0069（逐档）、MAE 差 ≤ 0.0069**：v3 已接近本测量模型下的信息上限，`gap` 不是瓶颈（D 树 1：低 p 带「差距不显著」）。
- 6 档 oracle 的 `q` 全域上界 = **0.7517**，逐档均值 `.01/.05/.10` = **0.120 / 0.164 / 0.191**（三档 < τ），`.20` = **0.2446**（略高于 τ），`.40/.80` = 0.332 / 0.503。⇒ 与 O 叶 §8-1 同构但**不完全相同**：4 档支撑下 oracle 全域 < τ；加宽到 6 档后 `.20` 档 posterior mean 刚过 τ，`.40` 档仍只有 0.332。这条事实是 C5/C6 失败的**信息/决策层解释**（`.40` 档的样本里约 60% 是 `y=0`），不是估计器缺陷。

---

## 9. 辅助披露（不设门，T8）

| 指标 | 值 |
|---|---|
| ECE(10-bin) | **0.12529** |
| Brier | **0.03859** |
| 分档 `mean(q)` 单调 | **True**（0.1168 / 0.1596 / 0.1866 / 0.2390 / 0.3258 / 0.4957） |
| 前向斜率（`mean(q)` 对 `p`） | **0.46173 / p**（截距 0.1339） |
| `p=.70` 插值（无实测档） | **0.45325**（`.40`/`.80` 线性插值，仅披露） |
| 偏差 vs 代理 `π0(1−p)` | measured `+0.1068/+0.1096/+0.0866/+0.0390`；proxy `+0.1004/+0.0964/+0.0913/+0.0812`；`max|diff| = 0.0422` |

> 代理偏差在 `.01/.05` 解释力很强（差 ≤ 0.013），到 `.20` 明显失真（0.042）——与「`π0` 地板主导极低 p、到边界由测量似然主导」一致，只作披露。

---

## 10. 红先证（两跑制，T9）

| 案 | 反事实注入 | RED（必须 `AssertionError`） | GREEN（必须通过） | 有效 |
|---|---|---|---|---|
| **R1** C1 期望写成 `bias < −0.03` | 对实测 `bias(.20)=+0.03898` 断言 `<−0.03` | **RED ✓** `R1: counterfactual C1 (bias<-0.03) expected to fail` | `assert_c1(+0.03898)` 通过 | ✓ |
| **R2** C5 门写成 `≥ 1.01` | 对实测 `must_protect_high=0.8446` 断言 `≥1.01` | **RED ✓** | `assert_c5(0.95, 0.10)` 通过（证明谓词能接受满足输入） | ✓ |
| **R3** CI 写成恒真 | 喂假 CI `[0.10, 0.60]`（宽 0.50） | **RED ✓** `C4 violated: ci width=0.500000 > 0.1000` | 真 CI `[0.03219, 0.04672]` 通过 | ✓ |
| **R4** pooled C1 期望写成 `≤ −0.05` | 对实测 `+0.08550` 断言 `≤−0.05` | **RED ✓** | `assert_c1_pooled(+0.08550)` 通过 | ✓ |

`red_all_triggered = true`、`green_all_passed = true`、`all_valid = true`（JSON `red_first`）。

> R2 的 GREEN 特意用**满足门限的合成输入**而不是本次实测值：实测值是否满足是**结果**（C5 FAIL），不是器械有效性；把两者混在一起会让「结果失败」淹没「器械有效」。
> 溯源：本次运行前，两次聚合曾因**器械代码缺陷**（`.2` key 拼写、`%` 格式串、`c1_per_tier` 缺 `mean_q`、把普通 `y` 当禁词）失败，证据保留在 `f40_aggregate_fail1/`、`f40_aggregate_fail2/`、`f40_aggregate_fail3/`、`f40_aggregate_v1/`、`f40_aggregate_v2/`；修复后以同一冻结判据重跑，**未改任何 PREREG 阈值/档位/权重口径**。

---

## 11. 器械自检（T10，全绿）

| 项 | 值 |
|---|---|
| `n_total_rows` | **72500**（期望 72500 = 5 × 14500）✓ |
| 逐档行数 | `.01 50000 / .05 10000 / .10 5000 / .20 2500 / .40 2500 / .80 2500` ✓（= 5 × N_t） |
| `len(q) == len(p_true)` | True（5/5 seed） |
| tier 唯一值 | **6** |
| `q ∈ [0,1]` | True（`min 0.0199 / max 0.7771`） |
| 同输入重复 `q` 逐位一致 | True（每 seed 前 256 行 + 每 seed `q` 数组 sha256，见 JSON `selfcheck.q_sha256_per_seed`） |
| oracle 第二实现复算 | `max_abs_delta = 3.89e-16`（5×2400 行，阈值 1e-9） |
| oracle 加宽忠实性 | `oracle_q_support(4档)` vs `rbplus_oracle_core.oracle_q`：`abs_delta = 0.0` |
| `config_fingerprint` | `fe1c8cd3…703330` |
| `params_fingerprint` | `7158bf35…b8817`（5 main meta + aggregate 逐字一致） |
| 文件 sha256 + mtime | 7 个输入/脚本全表落 JSON `selfcheck.files` |
| cap 块 | **20/20** 齐（4 cap × 5 base seed），每块自检通过 |
| 逐 seed main 自检 | 5/5 `checks_ok = true` |
| 泄漏反证 | `p_true / y_true / pi1 / label` 注入全部被 `assert_no_truth_leakage` 拒绝；`estimate_q` 对 `p_true` 抛 `AssertionError`；干净特征被接受 |
| 阶段耗时 | main 每 seed 内部 **2.5–2.9 s**（case wall 3.1–3.7 s）；cap 每块 **2.0–2.6 s**；aggregate **1.2 s** |

---

## 12. G2（H1 power）判定

| 项 | 值 | 结论 |
|---|---|---|
| 逐档 95% CI 最大宽度 | **0.01453**（`.20`） | ≤ 0.10 ✓ |
| pooled CI 宽度 | 0.00455 | ✓ |
| 逐档 ESS 最小 | **2500** | ≥ 200 ✓ |
| **top-up 使用** | **否（0 次）** | 未触发 G2 的「CI 太宽」条件；预算未消耗 |

⇒ **G2 = PASS**：ESS/CI 足以判 C1–C8，判据全部可判（无 `UNDECIDABLE`）。**H1 的 FAIL 是结论，不是功效不足。**

---

## 13. 执行 / 时间墙 / 资源 / 证据

### 13.1 命令（唯一入口 F40）

```text
# 1) main：5 个 case（每 seed 一 case）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f38/rb_plus_20261119/H1/h1_probe.py \
  --script-arg --stage --script-arg main --script-arg --seed --script-arg 20261119 \
  ... (20261124/20261125/20261126/20261127 各一 case) \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref f38-Rbplus-H1-20261119 \
  --evidence-dir test_reports/f38/rb_plus_20261119/H1/f40_main_v2

# 2) cap：caps {4,8} 与 {16,32} 各 10 个 case（两个 run，避免顶到 whole 墙）
python ... --script-arg --stage --script-arg cap --script-arg --base-seed --script-arg <seed> --script-arg --cap --script-arg <cap> ...
  --evidence-dir .../f40_cap_a_v2 / .../f40_cap_b_v2

# 3) aggregate：单 case（C1–C8 + bootstrap + 红先证 + 自检 + verdict）
python ... --script-arg --stage --script-arg aggregate
  --evidence-dir .../f40_aggregate_final
```

- 审批说明：`whole=300s > 120s`，故带 `--approved-overrun --approval-ref f38-Rbplus-H1-20261119`（未超 300s，未用 `--human-approved`，未超 5min）。
- 子进程无窗（适配器默认 `CREATE_NO_WINDOW`）。

### 13.2 结果

| run | 状态 | counts | `wall_actual_total` | child RSS 峰 | adapter RSS 峰 | avail before/min | orphans |
|---|---|---|---:|---:|---:|---:|---|
| `f40_main_v2` | **PASS** | 5/5 | **16.28 s** | 76.9 MB | 28.9 MB | 12326 / 11911 MB | `[]` |
| `f40_cap_a_v2` | **PASS** | 10/10 | **26.42 s** | 83.0 MB | 29.1 MB | 12016 / 11405 MB | `[]` |
| `f40_cap_b_v2` | **PASS** | 10/10 | **28.43 s** | 82.2 MB | 29.2 MB | 11276 / 10668 MB | `[]` |
| `f40_aggregate_final` | **PASS** | 1/1 | **2.12 s** | 67.0 MB | 28.2 MB | 11004 / 10978 MB | `[]` |

- 代码级墙：每 stage 内建 `Deadline`（main/cap 110s、aggregate 110s）+ 10 段进度心跳；实际最长 case **4.2 s**，**远未触墙**；整轮最长 **28.4 s** < 300 s。
- 资源门：child RSS ≤ **83 MB** < 1024 MB；`avail` 最低 **10668 MB** ≥ 6144 MB；无 orphan，按适配器自身 PID 树清理。

### 13.3 产物清单（本叶写面，仅 `H1/`）

```
test_reports/f38/rb_plus_20261119/H1/
├── RB+_H1.md                     # 本文件
├── RB+_H1.json                   # 机读：params/逐档/逐 seed/收敛/regret/gap/红先证/自检/verdict
├── tables.md                     # 机器草表（T1–T10）
├── h1_core.py                    # 数据构造 + 估计 + oracle 加宽 + 指标 + 判据谓词 + 红先证
├── h1_probe.py                   # stage runner（main / cap / aggregate）
├── data_main/                    # data_main_seed<seed>.npz + meta_main_seed<seed>.json（5+5）
├── data_cap/                     # data_cap<cap>_seed<base>.npz + meta_*.json（20+20）
├── f40_main_v2/**                # 正式 main 证据九件套
├── f40_cap_a_v2/**               # 正式 cap{4,8} 证据
├── f40_cap_b_v2/**               # 正式 cap{16,32} 证据
├── f40_aggregate_final/**        # 正式 aggregate 证据
├── f40_aggregate/**              # 同判据同结果的额外重跑（保留）
├── probe_error_aggregate.json    # 第三次聚合失败的内部错误快照（器械缺陷溯源）
└── f40_aggregate_{fail1,fail2,fail3,v1,v2}/**   # 被取代的运行（保留，见 §10 溯源）
```

> 早期 `f40_main` / `f40_cap_a` / `f40_cap_b`（首轮，代码与最终版仅差器械修复）保留为历史；正式证据为 `*_v2` / `*_final`（全部 artifact 的 `h1_core.py sha256 = 01417486…`、`h1_probe.py sha256 = dc0d8ece…` 一致）。

---

## 14. 结论

| # | 判据（AMENDMENT-01） | 结果 | 数值 |
|---|---|:--:|---|
| **C1** | 逐档 bias ∈ [−0.02,+0.25] | **PASS** | +0.1068 / +0.1096 / +0.0866 / +0.0390 |
| **C1** | 等档权 pooled bias ∈ [0,+0.15] | **PASS** | **+0.08550**（行加权 +0.08302 只披露） |
| **C2** | 逐档 MAE ≤ 0.15 | **PASS** | 0.1068 / 0.1102 / 0.0963 / 0.1084 |
| **C3** | 逐档 ESS ≥ 200 | **PASS** | 50000 / 10000 / 5000 / 2500 |
| **C4** | CI 宽 ≤ 0.10 且不整体 < −0.02 | **PASS** | 宽 0.0014–0.0145 |
| **C5** | `must_protect_high ≥ 0.90` ∧ `false_protect_low ≤ 0.30` | **FAIL** | **0.8446** / 0.1639 |
| **C6** | `must_protect_high ≥ 0.90` | **FAIL** | **0.8446** |
| **C7** | `|b32−b16| ≤ .03` ∧ `MAE@32 ≤ MAE@4`（逐档） | **FAIL** | `.20`：0.0005 ✓ / 0.1058 > 0.1030 ✗ |
| **C8** | `CVaR95 ≤ .10L` ∧ `mean ≤ .02L` | **FAIL** | **0.2522** / 0.0133 ✓ |
| — | abstain ≤ 0.25 | **PASS** | pooled 0.0869，逐档最大 0.1430 |

**H1 verdict = FAIL**（C5/C6/C7@.20/C8 未达）。失败集中在**决策/成本层**，不是信息层（gap ≤ 0.0069，oracle 自身在低 p 带也 < τ）。

---

## 15. 诚实边界 / 未完成项

1. **H1 ≠ H2**：本叶只测 `q`，不测系统抗灾；不宣称 must-protect、不宣称 RT-H0-04 通过、不宣称 f38 闭合。
2. **`q` 的适用面 = 预注册 mock 测量模型**：`v3` 是校准设计离散支撑的生成式解码器（产品码 docstring 已声明），不是通用可部署估计器；本轮结论不外推到真实数据。
3. **C8 门限的结构性张力**：`CVaR95 ≤ 0.10L` 与单次过度保护成本 `C = 0.25L` 在「abstain→PROTECT」口径下几乎互斥（尾部全是 0.25L 行）。本叶只记录事实与分解，**未改判据**；是否调整属 D 的决策归因（2c）与组级/人类裁决。
4. **C7 `.20` 的 0.0028 差**落在 cap 块 seed 间噪声量级，但判据冻结，仍判 FAIL——不作事后重读。
5. **cap 块的构造方式**：A1-7 只规定「固定 `n_obs_cap` 的对照块 + `seed=base+1000×cap`」，未规定生成通道；本叶用生成器公开形参 `generate_autoregression(steps=1, n_per_step=cap)`（不改代码、不改测量模型），已在 JSON `design` 与本文 §2.1 显式声明。若组级认为应改为「同 seed 过滤 `n_samples==cap`」，那是**新口径**，需新 PREREG。
6. **未使用**：算法改动（0 次，D 才可动）、样本 top-up（0 次）。
7. **任务链**：本叶**无子叶**（未向下委派）。

---

## 16. 复算入口

```text
# 正式（唯一入口）——与 §13.1 同；最简复算 = 重跑 aggregate（读既有 npz/meta）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f38/rb_plus_20261119/H1/h1_probe.py \
  --script-arg --stage --script-arg aggregate \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref f38-Rbplus-H1-20261119 \
  --evidence-dir test_reports/f38/rb_plus_20261119/H1/f40_aggregate_final

# 数值直读
python -c "import json; d=json.load(open('test_reports/f38/rb_plus_20261119/H1/RB+_H1.json',encoding='utf-8')); print(d['verdict'])"
python -c "import numpy as np; z=np.load('test_reports/f38/rb_plus_20261119/H1/data_main/data_main_seed20261119.npz'); print(z['q'][:5], z['oracle'][:5])"
```
