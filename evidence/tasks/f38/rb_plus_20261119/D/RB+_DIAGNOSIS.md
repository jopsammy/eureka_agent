# Rb+ · D 叶 · 算法诊断（gap → 2a/2b/2c/2d → kill）

> **叶**：L-D（算法诊断叶）· f38 Rb+ 组级 lead（middle）下的 **D 叶**
> **PREREG**：`RB+PREREG-20261119-v1` + **AMENDMENT-01**（`../RB+_PREREG.md`，已冻结）
> **组级契约**：`../GROUP_CONTRACT.md` §二 L-D
> **上游输入**：`../O/RB+_ORACLE.md|json`（G1 PASS，oracle 基座）、`../H1/RB+_H1.md|json`（C1–C8 实测）
> **执行入口**：F40 `test_reports/_harness/test_entry_adapter.py`（唯一入口）
> **机读结果**：`D/RB+_DIAGNOSIS.json`（逐步结论 + 数值 + verdict + 红先证 + 自检）
> **Verdict（G3）**：**不改算法（非模型归因）**
> **声明**：本文件**不宣称 RT-H0-04 通过、不宣称 f38 闭合**；H1 ≠ H2。R1–R4 与信息/速率变体均标 `post-hoc diagnostic, not acceptance`。**本轮未改算法 → 未写变更档**。

---

## 0. 一句话

H1 的失败**不在估计器**：`q` 与已审计的 Bayes 后验均值 oracle 在同批行上的逐档差 ≤ 0.0069、低 p 带 MAE 差 ≤ 0.0038（且符号偏向 q）；**同信息集 oracle 自己同样 fail C5/C6/C8**（`must_protect_high 0.8492 < .90`、`CVaR95 0.2522 > .10`）；把 `n_obs` 从 4 提到 32、`π0` 从 .10 降到 .02、`π1_partial` 从 .55 提到 .80，recall 纹丝不动（0.84 量级）。失败由**决策层（C5/C6 是 prior 条件召回目标）**与 **severity（C8 门 0.10L 低于单次过度保护成本 C=0.25L）**共同承载。⇒ **算法不用改**，这是合法且有价值的结论。

---

## 1. 已读输入（逐条）

| # | 文件 | 读到的要点 | 状态 |
|---|---|---|---|
| 1 | `RB+_PREREG.md`（含 AMENDMENT-01） | §二 `p_refuse=τ=.20`、损失矩阵 `C=.25L`；§三 C1–C8（A1-2 后 C5=`must_protect_high≥.90 ∧ false_protect_low≤.30`、C6 同值、`hit_at_boundary` 只报告）；§四 N/5 seeds；§六 G0–G7；§七变更预算（≤1 次算法改动）；§九器械/红先证/四值；§十写面/墙 | 已读 |
| 2 | `GROUP_CONTRACT.md` | L-D 契约：依赖 O+H1；只做诊断；只有模型归因且改模型能改善才改算法；交付 `D/RB+_DIAGNOSIS.{md,json}`；不自闭合 | 已读 |
| 3 | `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` | §四诊断树（2a 信息 / 2b 模型 / 2c 决策 / 2d severity / 3 kill）；§六决策价值与最小决定性证据；§八停止规则；"算法不用改是合法结论" | 已读 |
| 4 | `O/RB+_ORACLE.md` + `O/RB+_ORACLE.json` | G1 五项审计 PASS、`max_abs_delta=1.67e-16`；4 档支撑下 `q_oracle≤.1814<τ`（§8-1）；"不是估计器缺陷"线索（§8-2/8-4） | 已读 |
| 5 | `H1/RB+_H1.md` + `RB+_H1.json` + `tables.md` | C1–C4 PASS；C5/C6 FAIL（`.8446<.90`，`.40` 档 `.724` 驱动）；C7 `.20` MAE@32>MAE@4（差 .0028）；C8 FAIL（CVaR95 `.2522`）；gap ≤.0069；G2 PASS；abstain pooled .0869 | 已读 |
| 6 | `test_reports/f38/h0_calibration_20261116/TIER_CALIBRATION.md` | 水平收缩 / 前向斜率 .499 / 滑块（D、coverage）与 p_true 不同轴；v4/v5 在 p=.80 同病（q≈.512/.514） | 已读 |
| 7 | `modules/模块14_崔判官系统/cui_calibration.py` | v3 `estimate_q`：点后验均值；`V3_REQUIRED_PARAMS`；v4/v5 变体；只有点估计、**无 p_upper** | 已读 |
| 8 | `modules/模块14_崔判官系统/cui_sigma.py` | `T*`/`exact_regret_ratio`/`coverage_probability`（决策相关面）；`T*` 标 conditional | 已读 |
| 9 | `modules/模块14_崔判官系统/cui_host.py` | 滑块 = `PRESET_D{1,4,24}h + θ(density)` → 输出复核间隔/覆盖率；`coverage=LogNormal(7.20,1.90)` | 已读 |

---

## 2. 方法与边界

- **只读**消费 H1 数据（`H1/data_main/*.npz`：`q,p_true,y,oracle,n,k,cap,tier_index,abstain,degraded,protect`）与 `H1/data_cap/*.npz`；**不改 H1/O 数据与结论**。
- **受控生成器变体**只走 `generator.generate_split` 的**公开形参**（`pi0/pi1_full/pi1_partial`），**不改 `generator.py`**。同一 seed 下这些形参不改变随机数消费序列（y/密度/工时逐行相同），仅改检出结果 → 行级配对对照。
- **oracle 速率变体**：进程内临时改 `rbplus_oracle_core.PI0/PI1_FULL/PI1_PARTIAL`（`finally` 复原，**不碰文件**），使 oracle 在变体真参数下仍是信息上限。
- `n_obs` 变化用 H1 预注册 C7 的固定 cap 块（`generate_autoregression(steps=1,n_per_step=cap)`，`seed=base+1000·cap`），并在 D 内重算 `q` 与 oracle（`q` 与 H1 float32 存档差 ≤ 3.0e-8）。
- **决策规则冻结口径**：`protect ⇔ q≥τ`；`degraded` 或 `|q−τ|<.02` ⇒ abstain，按 PROTECT 计。
- R1–R4 / 信息变体 = **post-hoc diagnostic, not acceptance**，不改 PREREG。

---

## 3. 第 1 步：gap 是否显著 / 有意义

`q` vs 同批 oracle 逐行差（paired，两级聚类 bootstrap：先重抽 5 seed 再 seed 内重抽行，1000 次，seed 20261128）：

| tier | n | mean q | mean oracle | Δmean | Δmean 95%CI | MAE q | MAE oracle | ΔMAE | ΔMAE 95%CI |
|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| .01 | 50000 | .1168 | .1204 | −.00365 | [−.00371, −.00358] | .1068 | .1104 | −.00365 | [−.00371, −.00358] |
| .05 | 10000 | .1596 | .1637 | −.00402 | [−.00425, −.00382] | .1102 | .1140 | −.00385 | [−.00408, −.00363] |
| .10 | 5000 | .1866 | .1909 | −.00431 | [−.00478, −.00390] | .0963 | .0988 | −.00253 | [−.00306, −.00206] |
| .20 | 2500 | .2390 | .2446 | −.00562 | [−.00648, −.00499] | .1084 | .1113 | −.00288 | [−.00385, −.00218] |
| .40 | 2500 | .3258 | .3325 | −.00663 | [−.00766, −.00568] | .1738 | .1727 | +.00107 | [+.00040, +.00177] |
| .80 | 2500 | .4957 | .5026 | −.00688 | [−.00767, −.00602] | .3043 | .2974 | +.00688 | [+.00602, +.00767] |
| **pooled 等档权** | — | — | — | **−.00518** | [−.00542, −.00493] | — | — | **−.00083** | [−.00110, −.00059] |

**判读（诚实口径）**：
- **实用意义判据**：`|ΔMAE| ≤ 0.01`。逐档最大 `|ΔMAE| = 0.00688`（`.80`，拒绝域），**低 p 带最大 `|ΔMAE| = 0.00385`（≤0.01 的 39%）**，pooled `|ΔMAE| = 0.00083`。⇒ **远在实用阈值内 → 不改估计器**。
- **统计显著性**：CI **不覆盖 0**。这是 N=72,500 的直接后果——约 0.003 的差也会被判"统计显著"。**"统计显著 ≠ 有意义"**，本叶按实用阈值裁定。
- **符号**：低 p 带 `ΔMAE < 0`（q 的 MAE **略优于** oracle），`.40/.80` 才略劣且幅度 <0.007。诚实说明：**oracle MAE 不是 MAE 的下界**——p_true 在档内为常数时，收缩估计可在 MAE 上优于后验均值。
- **结论**：`gap 不具实际意义 → 不改估计器`（`step1.verdict = gap_not_practically_meaningful_do_not_change_estimator`）。

---

## 4. 2a 信息归因：同信息集 oracle 是否同病；加信息是否改善

### 4.1 同信息集 oracle（真参数 Bayes 后验均值，按同一冻结规则决策）

| 规则 | must_protect_high | false_protect_low | hit@.20 | mean regret(low) | **CVaR95(low)** |
|---|---:|---:|---:|---:|---:|
| **q（v3，H1）** | **.8446** | .1639 | .5476 | .01330 | **.2522** |
| **oracle（同信息集）** | **.8492** | .1662 | .5528 | .01340 | **.2522** |
| y-全知（protect⇔y=1，教育性上界） | .5906 | .0175 | — | — | 0.0 |
| prior-only（protect⇔p≥.4，用真值，仅示意） | 1.0 | 0.0 | — | — | .1431 |

> oracle 与 q **几乎重合**（mp .8492 vs .8446，CVaR 相同 .2522），**oracle 自己同样 fail C5/C6/C8**。⇒ 信息集本身已把"保护 p≥.4"的召回上限钉在 ~.85；**y-全知者也只能到 .5906**（因为 p≥.4 行里约 40%/20% 是真实 `y=1`，其余是真 `y=0`，校准估计器没有理由保护它们）。

### 4.2 提高 `n_obs`（C7 固定 cap 块，5 seeds 合并）

| n_obs | q must_protect_high | q false_protect_low | q CVaR95 | q MAE | oracle mp |
|---:|---:|---:|---:|---:|---:|
| 4 | .8416 | .1924 | .2556 | .1214 | .8454 |
| 8 | .8432 | .1602 | .2527 | .1147 | .8462 |
| 16 | .8410 | .1513 | .2518 | .1126 | .8458 |
| 32 | **.8406** | **.1473** | **.2511** | **.1121** | .8416 |

> 观测数 4→32：**recall 不升（.8416→.8406）**，FAR 略降（.192→.147），MAE 略降（.121→.112），**CVaR 恒在 .25**。原因：C5 条件在 **prior 档 p** 上，而校准后验条件在**已实现证据（k）**上；加观测只会让"没有灾难"的 y=0 行证据更强，**不会把它们的后验拉过 τ**。

### 4.3 降 `π0` / 提 `π1_partial`（同 seed、同档、行级配对对照；变体下重拟合 + 变体真参数 oracle）

| 变体 | 拟合比率 (π0 / π1_full / π1_partial) | q mp | q FAR | q CVaR95 | q MAE | oracle mp |
|---|---|---:|---:|---:|---:|---:|
| baseline | .1014 / .788 / .568 | .8446 | .1639 | .2522 | .1157 | .8492 |
| π0 .10→.02 | .0199 / .788 / .568 | .8416 | .1531 | .2513 | .1135 | .8442 |
| π1_partial .55→.80 | .1014 / .788 / .797 | .8438 | .1583 | .2513 | .1145 | .8462 |
| combined | .0199 / .788 / .797 | **.8412** | **.1509** | **.2511** | **.1130** | .8438 |

> `π0_low` 的 recall 增益 **−.0030**、`π1_partial_high` 增益 **−.0008**（均远低于材料阈值 .10）。**信息归因不成立**：把测量模型改好只降 FAR/MAE，**不抬 prior 条件召回，也不降 CVaR**。

---

## 5. 2b 模型归因：换模型（v4/v5 或 oracle 后验）能否改善

- **核心论证**：`oracle` = **同一特征集上的真参数 Bayes 后验均值**，平方损失下是任何模型的信息上限；`τ` 下的 Bayes 决策就是"后验均值阈值"。**oracle 自身 mp .8492 < .90、CVaR .2522 > .10** ⇒ **同信息集上没有任何模型能超过 oracle** ⇒ 换模型（v4/v5/其它先验）**不可能修好 C5/C6/C8**。`oracle` 重建与 H1 存档 `max_abs_delta = 0.0`（实现忠实）。
- **先验敏感性（诊断）**：把 oracle 先验改为偏向高档 `[1,1,1,1,4,4]/12`：

| | must_protect_high | false_protect_low | 等档权 bias | ECE10 | Brier |
|---|---:|---:|---:|---:|---:|
| oracle（正确均衡先验） | .8492 | .1662 | (≈0) | — | — |
| 高档偏置先验 | **.9696** | **.5305** | **+.0901** | **.1993** | **.0635** |

> 偏置先验能"买"到召回（.9696，过 C6），但 **FAR 炸到 .53、bias 系统性上偏 +.09、ECE .199（q 为 .125）**。这说明"提高 recall"是**先验/决策偏好**，不是模型改进——会把 C1（保守性）与 FAR 一起毁掉。
- **v4/v5 同病（上游引用，非本叶重测）**：`TIER_CALIBRATION.md §三` 实测 p=.80 处 mean q = .5124/.5145（v3 .5118）、MAE .288/.286/.288 ⇒ 换版本不解决水平收缩。
- **结论**：`模型归因不成立 → 不得改算法`。

---

## 6. 2c 决策归因（`post-hoc diagnostic, not acceptance`）

同批 72,500 行上比较候选决策规则（主口径：低 p 带 `p≤.20` 的 regret；C5/C6 用 `p≥.40` 与 `p≤.05` 组）：

| 规则 | must_protect_high | false_protect_low | hit@.20 | mean regret(low) | CVaR95(low) |
|---|---:|---:|---:|---:|---:|
| **R0 冻结** `q≥.20`（含 abstain） | **.8446** | **.1639** | **.5476** | **.01330** | **.2522** |
| **R1** `p_upper≥.20` | **GAP** | — | — | — | — |
| R1′ 诊断：v3 后验 90% 上界≥τ | .9958 | .8380 | — | — | .2502 |
| R2 解析无差 τ=C/(C+L) | .20 | — | — | — | — |
| R2 经验损失最优 τ（等档权 / 行权） | **.30 / .32** | — | — | — | — |
| R3′ abstain±.05（+升级） | .9026 | .2672 | .6720 | — | .2511 |
| R3′ abstain±.10 | .9728 | .5517 | .8900 | — | .2502 |
| R3′ + 后验高档质量≥.2 升级 | .8658 | .1945 | .5812 | — | .2527 |

**R1 缺口（如实）**：v3 只输出**点后验均值**，**没有 `p_upper` / 可信上界**；策略可见的 `risk_upper=(k+1)/(n+1)` 是**检出率 UCB**，不是灾难概率上界。故 R1 字面规则**无法用产品输出构造，不编造**。R1′ 是用同一 v3 参数重算的后验 90% 上界（诊断用）——它能把召回抬到 .9958，但 **FAR 崩到 .838、CVaR 仍 .2502**。

**R2**：`q=E[p|features]=P(y=1|features)`，损失最优阈值解析上恒为 `C/(C+L)=.20`（**R2=R0**）。但 q 在低档**系统性上偏**，故 q 上的**经验**损失最优阈值升到 .30（等档权）/.32（行权）——这是**校准感知的阈值修正**，属决策层，不是改 q。

**ROC / 联合可行性（关键）**：
- **C5 单独可由阈值满足**：τ=.17（abstain 后有效阈值 .15）→ mp **.9026**、FAR **.2672**。（也等于 R3′ δ=.05。）⇒ C5/C6 的失败是**决策阈值选择**问题。
- **C5+C8 联合不可行**：C8 达标需 τ∈[**.32,.40**]（有效阈值 ≥.30）；C6 达标需有效阈值 ≤.16 附近。**两个阈值窗不相交**（`joint_C5_C8_by_threshold_feasible=false`）。

**R4 severity/成本敏感（C 从 .05 到 .50；C8 门固定 .10L）**：

| C | τ=C/(1+C) | must_protect_high | false_protect_low | mean regret(low) | **CVaR95(low)** | C8(≤.10) |
|---:|---:|---:|---:|---:|---:|:--:|
| .05 | .0476 | 1.000 | .9968 | +.0290 | **.0500** | PASS（但 FAR 报废） |
| .10 | .0909 | .9928 | .7726 | +.0509 | **.1005** | ≈门/FAIL |
| **.25（冻结）** | .2000 | .8446 | .1639 | +.0133 | **.2522** | FAIL |
| .50 | .3333 | .6150 | .0238 | −.0159 | **.1479** | FAIL |

> CVaR95 几乎恒等于 `C`（.25 口径下 .2522≈C）：**尾部全是"保护了但 y=0"的 `+C` 行**。C 越小 CVaR 越小（C=.05 才过门），但 FAR→.997。⇒ **C8 门与 C 是同一把尺子的两端，不是估计器能调的东西**。

---

## 7. 2d severity 归因：二值 q 不能表达期望损失

- **`q=P(event)` vs `E[loss]`**：在**常数损失** `{L=1, C=.25}` 下，`q` 足以决定期望损失（`E[loss|¬protect]=L·q`，`E[loss|protect]=C·(1−q)`），阈值 `C/(C+L)` 即最优——**这正说明 C8 的失败不是 q 的问题，而是损失矩阵设定问题**。
- **C8 结构性冲突（证据）**：H1 已示 `CVaR95=.2522≈C=.25L`。本叶 C8 扫描（原始阈值规则）：

| τ | 过度保护占比(低带) | CVaR95 | must_protect_high |
|---:|---:|---:|---:|
| .10 | .5533 | .2509 | .9728 |
| .15 | .2730 | .2511 | .9026 |
| .20 | .1176 | .2536 | .8032 |
| .25 | .0472 | .2360 | .7060 |
| **.30** | **.0187** | **.0934** | .6300 |
| .40 | .0038 | .0191 | .5306 |

> 推导：regret∈{0, C, L}；当过度保护占比 `p_op≤5%` 时，最差 5% 的条件均值 = `C·p_op/0.05`。要 `CVaR95≤.10L`（C=.25L）需 **`p_op ≤ .02`**（`D/RB+_DIAGNOSIS.json → c8_structure.max_overprotect_share_for_cvar=0.02`）。而 C6（mp≥.90）需要低阈值 → `p_op` 数量级 .05–.27。⇒ **冻结 C 下 C6 与 C8 结构性互斥**。
- **建议（不改 q，不改 PREREG，仅建议）**：① C8 门必须 `≥ C`（或按 severity 分布重设）；② 引入 severity/`E[loss]` 输入或保守上界，不把 `q=P(event)` 偷换成 `E[loss]`；③ 若要保留 C8，需把 C 降到 ~.05（但 FAR 代价需另行约束）。

---

## 8. 第 3 步：Kill / 是否改算法

| 归因 | 结论 | 关键证据 |
|---|---|---|
| 1 gap | 不具实际意义 | `|ΔMAE|≤.0069`（低带 ≤.0038）；CI 因 N 大而排除 0，非"有意义" |
| 2a 信息 | **不成立** | oracle 同病（mp .8492）；n_obs 4→32 recall .8416→.8406；π0↓/π1_partial↑ 增益 <0.004 |
| 2b 模型 | **不成立** | oracle = 同特征 Bayes 上限且 fail；偏置先验买召回但 FAR .53 / ECE .199 |
| 2c 决策 | **成立（不是 q 的问题）** | C5 可由阈值满足（τ=.17→mp .9026/FAR .267）；但 C5+C8 阈值窗不相交 |
| 2d severity | **成立（损失结构问题）** | CVaR95≈C；C8 门 .10L < 单次 C=.25L；需 p_op≤.02 才能过 C8，与 recall≥.90 冲突 |

**G3 Verdict = 不改算法（非模型归因）**（`change_algorithm=false`）。
- 不满足"改算法"的授权条件（模型归因成立 **且** 改模型能改善低 p 阈值/regret）；2b 明确否定，2a 也否定。
- **算法不用改是合法且有价值的结论**：技术报告可写"我们测过，瓶颈不在估计器，在决策/severity 层"。
- **它改变哪个决策**：
  1. **决策层建议**：把 C5/C6 从"prior 档召回 ≥.90"改为 Bayes 一致口径，或采用 `p_upper`/abstain/升级规则（R1′/R3′）；**任何改动都是新 PREREG，不由本叶改**。
  2. **信息层观测预算**：不要为修 C5/C6 去买更多审计（n_obs↑ 无效）；观测预算应投给**分离度/成本**而非召回。
  3. **severity 上界**：C8 门须 ≥C，或引入 severity；二值 q 不足以承载 severity 损失。
- **未改算法 → 未写 `.trae/documents/20261119_模块14_Rb+算法诊断改动.md`**（按本叶指令：不改则不写变更档）。

---

## 9. 红先证（两跑制：RED 必炸 / GREEN 必过）

| 案 | 反事实断言（RED 期望 `AssertionError`） | RED | GREEN（正确方向断言通过） |
|---|---|:--:|---|
| R1 | `max|ΔMAE| > 0.05` 应成立 | **炸 ✓**（实测 .0069） | `max|ΔMAE| ≤ .01` 通过 |
| R2 | `q.must_protect_high ≥ .90`（C6 门） | **炸 ✓**（实测 .8446） | `q.mp < .90`（C6 未达）通过 |
| R3 | `oracle.must_protect_high ≥ .90`（模型归因成立） | **炸 ✓**（实测 .8492） | `oracle.mp < .90`（同病）通过 |
| R4 | `π0↓ 后 recall 增益 ≥ .10`（信息归因成立） | **炸 ✓**（实测 −.0030） | 增益 `< .10`（无材料增益）通过 |

`red_first.all_valid = true`（JSON `red_first.cases[*]`）。RED 均为"为了绿而故意断言错方向"的反事实；GREEN 为结论方向的正向断言。

---

## 10. 器械自检 / 复算

| 项 | 值 | 状态 |
|---|---|---|
| `n_total_rows` | 72,500（= 5 × 14,500） | ✓ |
| 逐档行数 | `.01 50000 / .05 10000 / .10 5000 / .20 2500 / .40 2500 / .80 2500` | ✓（= 5×PREREG N） |
| `q`/`oracle` ∈ [0,1] | 是 | ✓ |
| v3 后验重算 vs H1 存档 `q` | `max_abs_delta = 4.44e-16` | ✓（≤1e-6，float32 存档） |
| oracle 重建 vs H1 存档 `oracle` | `max_abs_delta = 0.0` | ✓ |
| cap 块 `q` 重算 vs H1 存档（float32） | 最大 3.0e-8 | ✓（≤1e-6） |
| baseline 速率变体复现 H1 main `q` | `max_abs_delta = 0.0` | ✓（行级配对对照有效性） |
| `params_fingerprint` 重算 vs H1 | `7158bf35…b8817` 逐字一致 | ✓ |
| **确定性复算（recheck）** | gap/decision 重算与存档 `same_hash=true`、`max_abs_delta=0.0` | ✓（≤1e-9） |
| 观测发生性 | 本叶确实读取 72,500 行 + 重建 5 seeds（后验/cap/rate 变体） | ✓ |

`selfcheck.ok = true`（JSON `selfcheck`）。

---

## 11. 执行 / 时间墙 / 资源 / 证据

| run（F40） | 状态 | cases | `wall_total` | child RSS 峰 | adapter RSS 峰 | avail before/min | orphans |
|---|---|---|---:|---:|---:|---|---|
| `f40_core_final` | **PASS** | 3/3 | 18.3 s | 140.4 MB | 28.4 MB | 11047 / 10866 MB | [] |
| `f40_cap` | **PASS** | 4/4 | 54.2 s | 126.9 MB | 28.5 MB | 11078 / 10823 MB | [] |
| `f40_rate` | **PASS** | 4/4 | 53.4 s | 162.6 MB | 29.0 MB | 10488 / 10294 MB | [] |
| `f40_final3` | **PASS** | 2/2 | 8.9 s | 126.1 MB | 28.4 MB | 10375 / 10163 MB | [] |

- 命令（唯一入口；`whole=300s>120s` 故带 `--approved-overrun --approval-ref f38-Rbplus-D-20261119`，未超 300s，未用 `--human-approved`）：
  ```
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f38/rb_plus_20261119/D/d_diag_probe.py --script-arg --stage --script-arg <gap|decision|oracle|recheck|aggregate> \
    [--script ... --script-arg --stage --script-arg info_cap --script-arg --cap --script-arg 4|8|16|32] \
    [--script ... --script-arg --stage --script-arg info_rate --script-arg --name --script-arg baseline|pi0_low|pi1_partial_high|combined] \
    --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref f38-Rbplus-D-20261119 \
    --evidence-dir test_reports/f38/rb_plus_20261119/D/f40_<run>
  ```
- 单 case 最大 14.6 s < 120 s；整轮最大 54.2 s < 300 s；**未超墙**。子进程无窗（适配器默认 `CREATE_NO_WINDOW`）。代码级墙：每 stage 内建 `Deadline(110s)` + 进度心跳。
- 资源：child RSS ≤ **162.6 MB** < 1024 MB；`avail` 最低 **10162.6 MB** ≥ 6144 MB；15 个 case 目录 `orphans=[]`。
- 早期被取代的运行（`f40_core` / `f40_final` / `f40_final2`）保留为历史（append-only）；**正式证据 = `f40_core_final` + `f40_cap` + `f40_rate` + `f40_final3`**。

### 产物清单（本叶写面，仅 `D/`）

```
test_reports/f38/rb_plus_20261119/D/
├── RB+_DIAGNOSIS.md          # 本文件
├── RB+_DIAGNOSIS.json        # 机读：逐步结论 + 数值 + verdict + 红先证 + 自检
├── d_diag_core.py            # 分析内核（gap/决策/信息/severity/红先证）
├── d_diag_probe.py           # stage runner（F40 子进程）
├── parts/                    # 各 stage 中间结果（gap/decision/oracle/info_cap_*/info_rate_*/recheck）
├── f40_core_final/**         # 正式：gap + decision + oracle
├── f40_cap/**                # 正式：info_cap 4/8/16/32
├── f40_rate/**               # 正式：info_rate baseline/pi0_low/pi1_partial_high/combined
├── f40_final3/**             # 正式：recheck + aggregate
├── f40_core/ f40_final/ f40_final2/   # 被取代的历史运行（保留）
```

---

## 12. 限制 / 未完成 / 诚实边界

1. **R1 字面规则不可计算**：v3 无 `p_upper`；`risk_upper` 是检出率 UCB。本文件只给诊断性后验上界（R1′），**不冒充产品能力**。
2. **信息/速率变体 = 诊断，非验收**：只改 `pi0/pi1_partial`/`n_obs`，不改 PREREG；结论不外推到其它生成器或真实数据。
3. **R3 的"p≥.40 必升级"不可直接实现**（p 隐藏）；用后验高档质量作可见代理，明确标 diagnostic。
4. **`n_obs` cap 块用 `seed=base+1000·cap`**（H1 A1-7 口径），非与 main 行级配对；趋势判读以此为准。
5. **C7 `.20` 的 .0028 差**不改判、不重读；本叶不触碰 H1 结论（仍 FAIL）。
6. **不宣称** RT-H0-04 通过、f38 闭合；H1≠H2；q 准≠系统扛灾。
7. **无子叶**（本叶未向下委派）。
8. **未改算法**，故未写 `.trae/documents/20261119_模块14_Rb+算法诊断改动.md`。

---

## 13. 结论速览

| 步骤 | 结论 | 数值锚点 |
|---|---|---|
| 1 gap | 不具实际意义 → 不改估计器 | `max|ΔMAE|=.0069`（低带 .0038）；CI 因 N 排除 0 但不代表有意义 |
| 2a 信息 | 不成立（oracle 同病；加信息无效） | oracle mp .8492；n_obs 4→32 recall .8416→.8406；π0↓/π1↑ 增益 <0.004 |
| 2b 模型 | 不成立（Bayes 上限同病） | oracle mp .8492 < .90、CVaR .2522 > .10 |
| 2c 决策 | 成立（阈值选择，不是 q） | C5 可满足（τ=.17→mp .9026）；C5+C8 窗不相交 |
| 2d severity | 成立（C8 门 vs C=.25L 结构冲突） | CVaR95≈C=.2522；C8 需 p_op≤.02，C6 需 p_op≫.02 |
| **3 kill / G3** | **不改算法（非模型归因）** | `change_algorithm=false` |

> 本叶交付到此；最终汇合与 claim 归组级 Report / 人类。**不宣称 RT-H0-04 通过、不宣称 f38 闭合。**
