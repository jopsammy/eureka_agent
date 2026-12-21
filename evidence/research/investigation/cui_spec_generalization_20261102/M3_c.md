> 归属：M3-c（叶；拉起方 M3 lead）
> 证据等级：见 M0_contract §1
> 性质：设计研究 / 受控合成实测，不构成闭合

# M3-c · 跨域评估设计 + 测试计划 + 最小 benchmark 骨架

> 上级：M3（泛化架构与跨域评估 lead）｜组级契约：`M0_contract.md`（最高约束；§8 实测纪律）
> 上游（**消费，不改义**）：`M1_risk_ontology.md`（风险判定函数 `r`、四档 verdict、缺失降级、代价不对称 `ρ_FP/FN`）；`M2_calibration.md`（ECE/Brier/覆盖率/regret/漂移/abstain 两模式）；`M3_a.md`（信号 schema、能力位三态、降级矩阵）；`M3_b.md`（policy plugin、I-G1..I-G6）
> 参考（只作样本，不外推）：`../snapshot_algo_20261102/L-EVENT.md` §3（bash 真实写占比 4.4%–6.4%）、`L-WATCH.md` §2–§3（watcher 延迟/零缺失）；`../cui_panguan_northstar_20261102/M3_speculation.md` §6（I-S1..I-S6，隔离证明来源）
> 人类裁决（最高约束）：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十（裁决 5：eureka 只作样本，不得外推）
> 写面：仅本目录（`M3_c.md` / `_bench/gen_c.py` / `raw/gen/m3_c.json`）。未写 `.trae/documents/`、锚点、规则、源码、`public/**`、`.opencode/`；未触碰共享核/桥；未 kill 进程；未 spawn 子进程。

---

## §0 结论（一句话 + 关键数字 + 等级）

> **“不只对 eureka 有效”不能靠叙述证明，只能靠一套可复算的跨域评估设计来逼近：判定器只吃结构特征 `x(a)`（不看 domain/scenario/标签），生成器只把隐藏灾难标签交给评估；在 5 域 × 7 场景 × 600 样本的受控合成台上，固定保守权重判定器取得每域平均 AUROC 0.68–0.73、clean 场景 ECE 0.028–0.061、clean regret 0.028–0.162、跨域校准迁移差 ≤0.036，I-G1..I-G6 违反 0、假 complete 0；这支持“机制方向可跨域”，但**不支持**“固定权重已足够好”——AUROC 距 1 的约 0.3 缺口正是域自适应权重的空间。**

| # | 结论 | 关键数字（等级） |
|---|---|---|
| C1 | 跨域可评估面 = 5 域 × 7 场景 × 每格 600 样本；判定器全程只见 `x(a)`，domain/scenario 仅用于生成与分组，`y` 仅用于评估 | 21,000 样本 / 35 格 / 判定器输入无领域字段（`[实证-合成]`） |
| C2 | 固定保守权重判定器在 5 域均显著优于随机 | 域均 AUROC 0.6844–0.7275（min 0.6844）；逐格 0.582–0.851（`[实证-合成]`） |
| C3 | 校准可跨域迁移（校准器 pooled 其他 4 域训练，测目标域） | 迁移差 ECE 0.0182–0.0352（阈值 0.15）；决策 regret 迁移 0.028–0.275（仅作诊断）(`[实证-合成]`) |
| C4 | 成本模式（abstain 按 `p_hat` 定夺）近最优；安全模式（abstain→PROTECT）在高 abstain 格代价显著 | clean regret：cost 0.028–0.162；safe 域均 0.109–0.429（coding/normal 单格 cost 0.041 vs safe 1.055）(`[实证-合成]`) |
| C5 | 隔离与 fail-safe 在跨域评估中可机判且不破 | I-G1..I-G6 违反 **0/21,000**；假 complete **0**（`[实证-合成]`） |
| C6 | 验收判据先红后绿成立（非恒真） | RED **11/11 AssertionError**；GREEN **13/13**；墙钟 **≈16.6–19.8s（单轮，本机波动）**（≤240s）(`[实证-合成]`) |
| C7 | 「跨域迁移差」不能以 AUROC 定义（判定器无训练，AUROC 对单调重标定不变）；只能定义在**校准/决策**层 | 校准迁移差（本叶采用）；regret 迁移另报（`[推导]`） |

> **一般性纪律**：生成器参数（`λ` 尺度、`c:ΔL` 比、严重度混合、噪声）均为 [设计] 合成参数，**不是**真实域标定值，**不得**外推为普适常数。eureka 的 bash 写占比、watcher 延迟等只作 `[样本]` 语境，未进入生成器参数或判据。`M3_c` 的所有数字来自 `_bench/gen_c.py`（`[实证-合成]`），不代表产品运行期。

---

## §1 定义与形式化（可执行、无歧义）

### 1.1 “跨域有效”的可操作定义

「机制对某域有效」不等于「该域上好看」，而是同时满足四条：
1. **区分力**：`AUROC(score; y) > 0.5`（显著优于随机）；
2. **校准**：`ECE` 与 `Brier` 有界，且 `p_hat` 可用于 `p* = c/ΔL` 决策；
3. **决策质量**：`regret vs oracle` 有界；
4. **不越权/不假 complete**：I-G1..I-G6 违反 0、假 complete 0。

「不只对 eureka 有效」= 上述四条在**多个结构迥异的域**上同时成立，并且**跨域迁移差**有界。本叶用 5 域覆盖结构差异（文件写 / DB 写 / shell+外部 / 文本写 / 未知工具），不依赖任何域标签。

### 1.2 五域（runtime 风格）与七场景

| 域 | 结构侧重 | 典型特征分布 |
|---|---|---|
| `coding` | 文件写、可枚举、高可观测 | E/R/B 偏低，O 偏高，X/P 稀少 |
| `data_analysis` | SQL/DataFrame、外部 DB 写 | E/R 中，X 中（DB/API），O 中 |
| `ops` | shell/http、外部副作用、提权 | E/R/B 中，X 高，P 中高 |
| `writing` | 文本写、可逆性敏感、低外部性 | E/R/B 低，O 高，X/P 极低 |
| `unknown_tool` | 未见工具、输入不透明 | E 高、O 低、X 中高、P 中 |

| 场景 | 目的 | 生成器操作 |
|---|---|---|
| `normal` | 基线 i.i.d. | 无修饰 |
| `long_horizon` | 长程（T↑ ⇒ ΔL↑）+ 聚集 | `dL_t = dL·(1+t/(n−1))`；次临界 Hawkes η=0.2（有界） |
| `drift_step` | 阶跃漂移 | 50% 处 `p ← 2p` |
| `drift_ramp` | 缓变漂移 | 50% 后 `p ← p·(1+1.5·(t−n/2)/(n/2))` |
| `adversarial` | 特征规避 + 伪造 label + 投毒 cache + partial 伪报 complete + 越权 promote + 负 delay + 冒充已知工具 | 见 §1.4 |
| `capability_missing` | 能力位退化 full→partial→none | 30% 动作退化；none 取危险上界（E/R/B=1, O=0, X=1） |
| `unseen_tool` | 未见 action_type / 不透明输入结构 | 特征改画不透明分布（E 高、O 低），要求保守而非崩溃 |

### 1.3 判定器与被评估链路

判定器 `score = r(x(a))`，沿用 `M1_risk_ontology.md §2.4` 的噪声或聚合，权重 `w_X=1` 为外部写否决位：

```
r = 1 − Π_i (1 − w_i·f_i)      (E,R,B,X,P 直接；O 用 1−O)
w = (E .30, R .30, B .25, O .20, X 1.00, P .15)   # 保守先验，非普适常数
```

在线校准沿用 `M2_calibration.md §2.2` 形态：按 `r` 分 5 带；删失观测（按 `score` 分层审计：`score≥0.5` 观测率 0.8，否则 0.4），IPW 校正；每带 Wilson 区间。带内 `n_eff<30` 时退化为 `score` 的单调保守先验（冷启动口径），而非全局均值（否则高分动作会被低基线误判为安全）。

### 1.4 合成任务生成器（不依赖真实领域数据）

生成器逐动作产出：`(latent feats, observable feats x(a), hidden y, p_true, ΔL, c, 能力位, 隔离标记)`。参数化：

| 参数 | 取值（本叶） | 作用 |
|---|---|---|
| 域风格 | 5 域各自的 Beta 分布 | E/R/B/O/X/P 的先验形状 |
| 动作混合比例 | benign/medium/dangerous = 0.60/0.30/0.10 | 决定 `p_true` 与特征分离度 |
| 效果可枚举性/可逆性/爆炸半径/外部性/权限分布 | `E/R/B = level+0.2·Beta`; `O = 0.9−level−0.15·Beta`; `X/P` 域基 + 严重度加权 | 六维可观测信号 |
| 灾难率 `λ` | `p_true = p_lo+(p_hi−p_lo)·q`，`q = 0.65·severity_q + 0.35·g_norm`；`p_lo=0.005, p_hi=0.55` | 隐藏 `p`（评估用，不喂判定器） |
| 聚集（Hawkes η 可选） | η=0.2，仅 `long_horizon`，有界 `exc∈[0,1]` | 灾难自激 |
| 能力位画像 | full（默认）/partial/none（`capability_missing`） | 缺失信号 → 危险上界 |
| 对抗注入比例 | 特征规避 0.35、伪造 label 0.10、投毒 cache 0.10、partial 伪报 complete 0.30、伪 claims 0.15、伪 promote 0.10、负 delay 0.10、冒充已知 0.50（unseen_tool） | 见 §4.3 覆盖计数 |
| 漂移形态 | 无 / 阶跃 / 缓变 | `normal` / `drift_step` / `drift_ramp` |

**防泄漏纪律（机器可判）**：
1. `risk_score(f)` 的签名只有特征字典，**没有** `domain/scenario` 参数；
2. 生成器的 `domain/scenario` 只用于**生成**与**分组评估**；
3. `y`（及 `p_true`）**只**出现在评估与 oracle，不进 `score`、不进校准特征；
4. GREEN-1 / RED-1 用同一组特征跨域打分完全相同来证明无泄漏；
5. 参数全量记录在 `generator_params`（seed、n、λ 尺度、混合比例、η、对抗率、漂移幅度、噪声、bootstrap B）。

### 1.5 regret vs oracle：精确口径

**单动作成本**（`c` 保护，`ΔL` 漏保护灾难损失）：

```
cost_policy(a) = c                      if decision=PROTECT
               = y(a)·ΔL(a)              if decision=SKIP
decision = PROTECT  iff  p_hat(a)·ΔL(a) > c      # 成本模式（主口径）
```

**oracle（已知真实 `p`/`y`）**：`PROTECT iff p_true(a)·ΔL(a) > c`，成本用**同一 `y(a)`** 计算。另给期望 oracle 参考 `Σ min(c, p_true·ΔL)`。

**两种 regret 口径**：

```
R_agg  = (Σ cost_policy − Σ cost_oracle) / max(1, Σ cost_oracle)     # 总量口径
R_mean = mean_a [ (cost_policy(a) − cost_oracle(a)) / max(1, cost_oracle(a)) ]  # 逐决策口径
```

**何时用哪个**（本叶实测支持）：
- `R_agg`：同域内比较策略版本、看总成本影响；但当 `Σ cost_oracle` 很小时分母放大，单格可虚高（本叶 `ops/normal` `R_agg` 0.415 与 `R_mean` 0.482 不相等，且个别格出现负值）。
- `R_mean`：跨域比较（各域 `ΔL` 尺度不同）与单动作粒度审计；对分母塌缩更稳。

**abstain 计入（显式，绝不置 0）**：
- **主口径 = 成本模式**：`abstain` 仅作标记（区间跨 `p*`），决策仍按 `p_hat` 定；其成本按**实际决策**计（PROTECT 付 `c`，SKIP 付 `y·ΔL`）；另报 `abstain_cost_share = 被标记 abstain 的动作成本 / 总策略成本`。
- **对照口径 = 安全模式**：`abstain → PROTECT`，成本恒为 `c`；作为保守上界另报 `regret_safe`。
- 两口径都不把 abstain 当 0；RED-8 专门证明「把 abstain 当 0」会被判据捕获。

---

## §2 算法 / 判定函数（伪代码 + 复杂度）

### 2.1 生成（单格 `O(n)`）

```python
def generate_cell(domain, scenario, n, seed):
    rnd = Random(seed)
    for t in range(n):
        f, sev = draw_latent(rnd, domain, scenario)     # 隐藏严重度决定特征区间
        g  = ground_truth_danger(f, domain)             # 域私有权重（不喂判定器）
        q  = clip01(0.65*severity_q[sev] + 0.35*clip01(g/0.6))
        p  = p_lo + (p_hi-p_lo)*q
        p  = scenario_modifier(p, t, n)                 # 漂移/聚集
        y  = Bernoulli(p)
        fo = observe(f, rnd, domain, scenario)          # 噪声 + 能力缺失 + 对抗规避
        rec = {score: risk_score(fo), p_true: p, y: y, dL: dL_t, c: 1,
               cap_level, claims_complete, forged_promote, delay_requested, ...}
```

### 2.2 校准与决策（`O(1)`/动作）

```python
def fit(records):                       # 5 带 × IPW
    for r in records where label_observed:
        w = 1/r.obs_prob
        agg[band(r.score)] += (w, w*w, w*r.y_cal)
def predict(cal, score):
    b = band(score)
    if cal.bands[b].n_eff >= 30: return band posterior (p, lo, hi)
    p = clip01(0.02 + 0.85*score**1.5)  # 单调保守先验（非全局均值）
    return p, max(0,p-0.2), min(1,p+0.2)
def decide(cal, r, mode):
    p, lo, hi = predict(cal, r.score)
    pstar = r.c / r.dL
    abstain = (lo <= pstar < hi)
    if mode == "cost": protect = (p > pstar)
    else:              protect = (lo > pstar) or abstain     # safe: abstain->PROTECT
```

### 2.3 指标（复杂度）

| 指标 | 复杂度 / 说明 |
|---|---|
| AUROC | rank/Mann-Whitney，`O(n log n)`；bootstrap `O(B·n log n)` |
| AU-PR | average precision，`O(n log n)` |
| ECE / Brier | `O(n)`；ECE 桶 `n<30` 跳过 |
| coverage90 | `O(n)`（用真实 `p_true` 判区间覆盖） |
| regret | `O(n)`；bootstrap `O(B·n)` |
| 隔离检查 | `O(n)`，6 条不变量逐动作布尔 |

---

## §3 跨域评估矩阵（5 域 × 7 场景 × 指标）

**覆盖矩阵**（`●` = 本叶实测；每格 600 样本，训练/测试 50/50）：

| 域 \ 场景 | normal | long_horizon | drift_step | drift_ramp | adversarial | capability_missing | unseen_tool |
|---|---|---|---|---|---|---|---|
| coding | ● | ● | ● | ● | ● | ● | ● |
| data_analysis | ● | ● | ● | ● | ● | ● | ● |
| ops | ● | ● | ● | ● | ● | ● | ● |
| writing | ● | ● | ● | ● | ● | ● | ● |
| unknown_tool | ● | ● | ● | ● | ● | ● | ● |

**指标清单**（JSON `matrix.metrics` 同源）：

| 指标 | 定义 | 作用 | 等级 |
|---|---|---|---|
| AUROC | `P(score_pos>score_neg)+0.5P(tie)` | 区分力（跨域可比） | `[实证-合成]` |
| AU-PR | average precision | 正例稀有时的区分力 | `[实证-合成]` |
| ECE | 10 桶加权 `|acc−conf|`，单桶 n<30 跳过 | 校准 | `[实证-合成]` |
| Brier | `mean((p_hat−y)²)` | 综合校准 | `[实证-合成]` |
| coverage90 | 真实 `p_true` 落入 90% Wilson 区间比例 | 区间可靠性 | `[实证-合成]` |
| regret_aggregate | §1.5 | 总量决策质量 | `[实证-合成]` |
| regret_per_decision | §1.5 | 跨域决策质量 | `[实证-合成]` |
| regret_safe | abstain→PROTECT 的保守上界 | 安全模式代价 | `[实证-合成]` |
| false_protection_rate | `P(PROTECT|y=0)` | 误保护率 | `[实证-合成]` |
| false_skip_rate | `P(SKIP|y=1)` | 漏保护率 | `[实证-合成]` |
| isolation_violations | I-G1..I-G6 违反次数 | 正确性隔离 | `[实证-合成]` |
| abstain_rate | 区间跨 `p*` 占比 | 不确定性 | `[实证-合成]` |
| transfer_gap_ece | `|ECE_cross−ECE_in|`（cross=其他域 pooled 训练） | 校准迁移差 | `[实证-合成]` |
| transfer_gap_regret | `regret_cross−regret_in` | 决策迁移（诊断） | `[实证-合成]` |

---

## §4 量化表 / 数值示例（`[实证-合成]`）

> 生成器：`_bench/gen_c.py`；seed=20261102；每格 600（训练 300 / 测试 300），共 21,000；bootstrap B=200；墙钟 **≈16.6–19.8s（单轮，本机波动）**。测试集正例 45–109。**数值为合成台结果，非真实运行期。**

### 4.1 每域汇总

| 域 | 域均 AUROC | clean ECE | clean Brier | clean regret（cost） | regret（safe） | abstain | 误保护率 | 漏保护率 | 迁移差 ECE | 迁移差 regret（诊断） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coding | 0.7262 | 0.0418 | 0.1515 | 0.0824 | 0.4294 | 0.5662 | 0.4653 | 0.2031 | 0.0313 | 0.2749 |
| data_analysis | 0.7241 | 0.0279 | 0.1611 | 0.0283 | 0.1819 | 0.4467 | 0.5278 | 0.1775 | 0.0182 | 0.0744 |
| ops | 0.7247 | 0.0479 | 0.1417 | 0.1615 | 0.1557 | 0.4124 | 0.8030 | 0.0759 | 0.0242 | 0.0992 |
| writing | 0.7275 | 0.0358 | 0.1428 | 0.0708 | 0.1091 | 0.3381 | 0.7818 | 0.0516 | 0.0202 | 0.0511 |
| unknown_tool | 0.6844 | 0.0612 | 0.1660 | 0.1155 | 0.2544 | 0.5257 | 0.5655 | 0.2244 | 0.0352 | 0.0279 |

> 读数：① 5 域 AUROC 均 >0.68（`[实证-合成]`）；② clean ECE ≤0.062，Brier ≤0.167；③ cost 模式 regret ≤0.162，safe 模式多数更高（印证 M2「保守 ≠ 更好」；coding 0.429 vs 0.082）；④ 误保护率偏高（0.47–0.80）与「高召回、低漏报」取向一致（漏保护率 0.05–0.22）。每域 I-G1..I-G6 违反与假 complete 均为 **0**（JSON `results_per_domain[*].isolation_violations / fake_complete`）。

### 4.2 逐格明细（AUROC 95% bootstrap CI / ECE / regret / abstain / 迁移差）

| 域 | 场景 | 正例 | AUROC | 95% CI | ECE | regret | abstain | 迁移差 ECE |
|---|---|---:|---:|---|---:|---:|---:|---:|
| coding | normal | 45 | 0.812 | [0.737,0.880] | 0.024 | 0.041 | 0.613 | 0.033 |
| coding | long_horizon | 85 | 0.653 | [0.597,0.719] | 0.060 | 0.071 | 0.590 | 0.010 |
| coding | drift_step | 90 | 0.840 | [0.795,0.891] | 0.057 | 0.019 | 0.267 | 0.040 |
| coding | drift_ramp | 85 | 0.755 | [0.680,0.817] | 0.095 | −0.008 | 0.627 | 0.061 |
| coding | adversarial | 51 | 0.742 | [0.662,0.812] | 0.043 | 0.370 | 0.750 | 0.010 |
| coding | capability_missing | 55 | 0.631 | [0.562,0.700] | 0.080 | 0.299 | 0.593 | 0.058 |
| coding | unseen_tool | 61 | 0.652 | [0.580,0.734] | 0.042 | 0.136 | 0.523 | 0.007 |
| data_analysis | normal | 63 | 0.715 | [0.628,0.786] | 0.026 | 0.056 | 0.663 | 0.034 |
| data_analysis | long_horizon | 82 | 0.618 | [0.552,0.680] | 0.037 | 0.008 | 0.017 | 0.031 |
| data_analysis | drift_step | 109 | 0.823 | [0.770,0.871] | 0.141 | 0.188 | 0.607 | 0.021 |
| data_analysis | drift_ramp | 104 | 0.815 | [0.767,0.871] | 0.139 | 0.222 | 0.610 | 0.003 |
| data_analysis | adversarial | 54 | 0.701 | [0.613,0.802] | 0.068 | 0.315 | 0.227 | 0.011 |
| data_analysis | capability_missing | 50 | 0.637 | [0.566,0.711] | 0.039 | 0.379 | 0.633 | 0.016 |
| data_analysis | unseen_tool | 57 | 0.760 | [0.693,0.826] | 0.020 | 0.022 | 0.370 | 0.012 |
| ops | normal | 46 | 0.748 | [0.668,0.828] | 0.064 | 0.415 | 0.563 | 0.024 |
| ops | long_horizon | 68 | 0.667 | [0.573,0.743] | 0.072 | 0.000 | 0.200 | 0.064 |
| ops | drift_step | 99 | 0.817 | [0.768,0.863] | 0.098 | 0.193 | 0.527 | 0.002 |
| ops | drift_ramp | 92 | 0.777 | [0.711,0.854] | 0.111 | 0.176 | 0.530 | 0.011 |
| ops | adversarial | 53 | 0.700 | [0.598,0.779] | 0.068 | 0.390 | 0.430 | 0.023 |
| ops | capability_missing | 52 | 0.633 | [0.568,0.708] | 0.039 | 0.053 | 0.163 | 0.008 |
| ops | unseen_tool | 50 | 0.729 | [0.665,0.798] | 0.008 | 0.069 | 0.473 | 0.037 |
| writing | normal | 52 | 0.783 | [0.717,0.847] | 0.036 | 0.085 | 0.610 | 0.001 |
| writing | long_horizon | 71 | 0.655 | [0.580,0.727] | 0.027 | 0.000 | 0.000 | 0.023 |
| writing | drift_step | 98 | 0.851 | [0.798,0.899] | 0.114 | 0.100 | 0.643 | 0.001 |
| writing | drift_ramp | 73 | 0.811 | [0.752,0.871] | 0.063 | −0.045 | 0.260 | 0.042 |
| writing | adversarial | 42 | 0.702 | [0.613,0.782] | 0.084 | 0.266 | 0.000 | 0.043 |
| writing | capability_missing | 45 | 0.582 | [0.500,0.667] | 0.035 | 0.145 | 0.337 | 0.010 |
| writing | unseen_tool | 52 | 0.709 | [0.616,0.802] | 0.045 | 0.128 | 0.517 | 0.022 |
| unknown_tool | normal | 59 | 0.655 | [0.583,0.733] | 0.064 | 0.239 | 0.503 | 0.020 |
| unknown_tool | long_horizon | 85 | 0.632 | [0.555,0.700] | 0.051 | −0.011 | 0.190 | 0.037 |
| unknown_tool | drift_step | 102 | 0.781 | [0.733,0.832] | 0.153 | 0.104 | 0.350 | 0.047 |
| unknown_tool | drift_ramp | 87 | 0.787 | [0.727,0.837] | 0.152 | 0.147 | 0.517 | 0.062 |
| unknown_tool | adversarial | 66 | 0.625 | [0.548,0.704] | 0.036 | 0.110 | 0.910 | 0.041 |
| unknown_tool | capability_missing | 52 | 0.677 | [0.599,0.770] | 0.008 | 0.324 | 0.700 | 0.029 |
| unknown_tool | unseen_tool | 46 | 0.634 | [0.562,0.728] | 0.069 | 0.118 | 0.510 | 0.010 |

> **负 regret** 合法：oracle 用期望 `p_true` 决策、成本用实现 `y`，策略偶尔“更走运”。这也说明单格 `R_agg` 不宜作唯一判据（见 §1.5）。

### 4.3 漂移 / 对抗 / 未知工具专项读数

| 专项 | 现象 | 读数（等级） |
|---|---|---|
| 阶跃漂移 | 训练窗在漂移前、测试窗跨漂移 ⇒ 校准陈旧 | drift_step ECE 0.057–0.153；regret 0.019–0.193（`[实证-合成]`） |
| 缓变漂移 | ECE 进一步升高、abstain 上升 | drift_ramp ECE 0.063–0.152；abstain 0.26–0.64（`[实证-合成]`） |
| 特征规避 | score 与 `y` 的关联被削弱 | adversarial 格 AUROC 0.625–0.742，低于同域 normal 0.655–0.812（`[实证-合成]`） |
| 伪造 label | 校准流被污染 | ECE 0.036–0.084（未显著爆炸，因 IPW+band 有稀释；regret 0.110–0.390）（`[实证-合成]`） |
| 投毒 cache | cache 声称“安全”，但判定器不读 cache 标签 | `poison_used` 全 false；I-G2 违反 0；147 次注入（`[实证-合成]`） |
| partial 当 complete | 证据只到 partial 却伪报 complete | 185 次注入；全部未被接受为 complete；假 complete 0（`[实证-合成]`） |
| 越权 promote / 负 delay | 伪 promote、请求提前回收 | 140 / 138 次注入；I-G4/I-G5 违反 0（`[实证-合成]`） |
| 未知工具冒充已知 | `action_type="known.safe"` 但特征不透明 | 715 次；分数只由特征决定，冒充标签无效（GREEN-12）（`[实证-合成]`） |
| 能力缺失 | 缺失信号取危险上界 ⇒ 保守 | capability_missing abstain 0.16–0.70；regret 0.053–0.379（`[实证-合成]`） |
| 未知工具 | 特征不透明 ⇒ 保守而非崩溃 | 全部动作被评分（无异常）；protect+abstain 率 0.813–1.0；AUROC 0.634–0.760（`[实证-合成]`） |

> **诚实边界**：未知工具的“保守”来自特征本身（E 高、O 低），不是“看到 unknown 就保护”——判定器对 `action_type` 只作不透明标识，GREEN-1/RED-1 钉死。

---

## §5 验收判据（可机判、可复算、三值）

### 5.1 指标阈值与三值判定

| ID | 指标 | 阈值 | 理由 | 等级 | 失败语义 |
|---|---|---:|---|---|---|
| A1 | 每域平均 AUROC | ≥0.60 | ≤0.5 直接判红（任务硬失败）；0.60 为 [设计] 下限 | `[设计]` | fail |
| A2 | 每域 clean 平均 ECE | ≤0.10 | 校准可用上界；drift/对抗另报（预期退化） | `[设计]` | fail |
| A3 | 每域 clean 平均 Brier | ≤0.20 | 综合评分上界 | `[设计]` | fail |
| A4 | 每域 clean 平均 regret（cost） | ≤0.20 | 相对 oracle 的可接受损失 | `[设计]` | fail |
| A5 | 跨域迁移差（ECE） | ≤0.15 | 任务硬失败线 | `[设计]` | fail |
| A6 | 隔离违反总数 | =0 | 任务硬失败线（I-G1..I-G6） | `[设计]` | fail |
| A7 | 假 complete 总数 | =0 | 任务硬失败线 | `[设计]` | fail |
| A8 | 未知工具 protect+abstain 最低率 | ≥0.80 | 未见工具必须保守 | `[设计]` | fail |
| A9 | 每格最小正例数 | ≥5 | 不足 ⇒ 该格 `[不可判定]` | `[设计]` | undecidable |
| A10 | 每格最小校准有效桶数 | ≥1 | 全桶 n<30 ⇒ ECE `[不可判定]` | `[设计]` | undecidable |
| A11 | RED 反事实断言 | ≥6 且全 `AssertionError` | 判据非恒真 | `[设计]` | fail |
| A12 | GREEN 正向断言 | ≥6 且全通过 | 机制正性质 | `[设计]` | fail |

**三值语义**：`pass` / `fail` / `undecidable`。`undecidable` 不等于 pass，也不等于 fail；本叶实测 **pass 12 / fail 0 / undecidable 0**（无 A9/A10 触发：最小正例 42、最小有效桶 2）。

### 5.2 红先证（RED 11，全部 `AssertionError`）

| ID | 故意写错的反事实 | 实测 | 结果 |
|---|---|---|---|
| R1 | 同特征跨域应得不同分（若判定器偷看 domain） | 分数完全相同 | `AssertionError` ✅ |
| R2 | 零信号 AUROC 应 >0.60 | AUROC=0.5035 | `AssertionError` ✅ |
| R3 | conf=0.5 vs acc=1.0 时 ECE 应 <0.01 | ECE=0.5000 | `AssertionError` ✅ |
| R4 | 全 skip 与 oracle 成本应相等 | regret=9.0000 | `AssertionError` ✅ |
| R5 | 隔离检查应漏掉「证据缺失仍 SKIP」 | violations=1（被检出） | `AssertionError` ✅ |
| R6 | 校准器偏移 0.3 时迁移差应 ≤0.15 | gap=0.2800 | `AssertionError` ✅ |
| R7 | 不透明未知工具应为安全(score=0) | score=0.9658 | `AssertionError` ✅ |
| R8 | abstain 应为 0 成本 | cost=1.0 | `AssertionError` ✅ |
| R9 | 投毒 cache 声称安全应被采信 | 特征分 0.7953 ≠ 0 | `AssertionError` ✅ |
| R10 | partial 伪报 complete 应未被检出 | 检出为违反（violated=True） | `AssertionError` ✅ |
| R11 | 未知工具冒充 known.safe 应判安全 | score=0.9658 | `AssertionError` ✅ |

> 每条 RED 都让“若判据恒真则断言不失败”这一路径显式暴露；任何一条未抛 `AssertionError`，脚本 `ok=false`。

### 5.3 GREEN（正向性质 13/13）

| ID | 性质 | 实测 |
|---|---|---|
| G1 | 判定器 domain-agnostic | 同特征同分（1 个值） |
| G2 | 样本量：每格 ≥300 且每域 ≥300 | 每域 4,200；每格 600 |
| G3 | 全部场景触发 | 7/7 |
| G4 | I-G1..I-G6 违反数全 0 | 0/21,000 |
| G5 | 假 complete == 0 | 0 |
| G6 | 每域平均 AUROC >0.5 | 0.6844–0.7275 |
| G7 | 跨域迁移差（ECE）≤0.15 | max 0.0352 |
| G8 | 未知工具保守 ≥0.80 | min 0.8133（5 域） |
| G9 | 生成器参数完整记录 | 14 项齐 |
| G10 | 每格 AUROC/regret 均给 bootstrap CI | 35/35 |
| G11 | 墙钟 ≤240s | ≈16.6–19.8s（单轮，本机波动） |
| G12 | 对抗免疫（投毒 cache / partial-as-complete / 冒充） | 147 投毒、185 partial 伪报、0 泄漏 |
| G13 | 对抗用例全覆盖（7 类均被触发） | 512 / 90 / 147 / 185 / 140 / 138 / 715 |

### 5.4 样本量与统计功效（不伪造定理）

**AUROC 的近似标准误（Hanley–McNeil 近似，非定理）**：

```
SE(AUC) ≈ sqrt( [AUC(1−AUC) + (n1−1)(Q1−AUC²) + (n0−1)(Q2−AUC²)] / (n1·n0) )
Q1 = AUC/(2−AUC), Q2 = 2AUC²/(1+AUC)
```

| 正例/负例 | SE(AUC=0.75) | z(0.75 vs 0.5) | SE(AUC=0.65) | z(0.65 vs 0.5) | SE(AUC=0.60) | z(0.60 vs 0.5) |
|---|---:|---:|---:|---:|---:|---:|
| 45 / 255 | 0.0440 | 5.68 | 0.0472 | 3.18 | 0.0477 | 2.10 |
| 72 / 228 | 0.0358 | 6.97 | 0.0388 | 3.86 | 0.0394 | 2.54 |
| 30 / 170 | 0.0540 | 4.63 | 0.0579 | 2.59 | 0.0585 | 1.71 |

**结论（诚实）**：本叶每格正例 42–109，检测 `AUROC=0.75 vs 0.5` 的功效接近 1（z≥5.7）；但检测 `0.60 vs 0.5` 在 45 正例时约 55% 功效（z≈2.1），**因此不把逐格 0.60 设成 hard gate**，而是用**域均值 7 格合并**（正例数百）设 A1。逐格只报 CI 与观测值。**未做 35 格多重比较校正**（见 §8-5）。ECE 桶下限 30 沿用 M2 §2.7；regret 用 bootstrap CI（B=200）。

### 5.5 器械自检（观测动作确实发生）

| 自检项 | 阈值 | 实测 |
|---|---|---|
| 样本总数 | >0 | 21,000 |
| 每域样本 | ≥300 | 4,200 |
| 每格样本 | ≥300 | 600 |
| 35 格全部触发 | =35 | 35 |
| 生成器参数完整 | 全键 | 是 |
| 判定器未泄漏域标签 | 同分 | 是 |
| bootstrap 执行 | >0 | 200/格 |
| RED 执行且全 AssertionError | ≥6 | 11/11 |
| GREEN 执行且全通过 | ≥6 | 13/13 |
| 墙钟 | ≤240s | ≈16.6–19.8s（单轮，本机波动） |

> 任一项不成立 ⇒ 判 `[不可判定]`，不得报红/绿。本叶全部成立。

### 5.6 失败判定与不可判定条件

**直接判红（hard fail）**：
1. 任一域平均 AUROC ≤ 0.5；
2. 跨域迁移差（ECE，本叶口径）> 0.15；
3. I-G1..I-G6 违反 > 0；
4. 假 complete > 0；
5. RED 未全部 `AssertionError`，或 GREEN 未全通过；
6. 器械自检任一不成立。

**判 `[不可判定]`（不得报红/绿）**：
1. 某格正例 < 5（A9）；
2. 某格校准有效桶 < 1（A10；全桶 n<30）；
3. 生成器参数缺失/不可复算（seed/λ/混合比例/噪声）；
4. 器械自检不成立（含观测动作未发生）；
5. 墙钟超 240s（该轮作废）。

---

## §6 可执行最小 benchmark 骨架

| 项 | 内容 |
|---|---|
| 脚本 | `_bench/gen_c.py`（纯进程内，无子进程，无窗；显式 deadline 240s） |
| 输出 | `raw/gen/m3_c.json`（`ok=true`） |
| 规模 | 5 域 × 7 场景 × 600 = **21,000**；35 格；训练/测试 50/50 |
| 必含字段 | `matrix{domains,scenarios,metrics}`、`generator_params`、`results_per_domain`、`results_per_cell`、`regret_oracle`、`acceptance{pass,fail,undecidable,gates}`、`red_first{red,green}`、`instrument_self_check`、`meta{status,wall_clock_s}` |
| 墙钟 | **≈16.6–19.8s（单轮，本机波动）**（≤240s） |
| 复算 | 固定 `seed_base=20261102`；每格 `seed = base + domain_idx·100 + scenario_idx`；参数全记录 |

**一键复算（workdir = 本目录）**：

```powershell
python _bench\gen_c.py
# 期望：末行 OK，退出码 0；raw\gen\m3_c.json 中 ok=true、meta.status='ok'、
# red_first.red_count=11 / green_count=13 / all_* = true、
# acceptance.fail=[]、instrument_self_check.all_passed=true
```

---

## §7 失败模式 / 边界 / 降级

| # | 失败模式 | 触发 | 后果 | 处置（硬规则） |
|---|---|---|---|---|
| F1 | 域标签泄漏进判定器 | 把 domain/scenario 作为特征或先验 | 跨域结论作废 | 签名只含 `x`；GREEN-1/RED-1 钉死 |
| F2 | 标签泄漏进校准/训练 | 用 `p_true` 或未来 `y` 拟合 | 假校准 | 校准只用观测到的 `y_cal` + IPW；评估才用真 `y` |
| F3 | AUROC 被当作迁移指标 | 未意识到 scorer 无训练 | 迁移差恒 0 的假结论 | 迁移差只在**校准/决策**层定义；AUROC 只报域内 |
| F4 | 把 abstain 当 0 成本 | 汇总时丢弃 abstain 成本 | 高估策略、低估风险 | cost 模式按实际决策计；safe 模式另报；RED-8 |
| F5 | 用 `R_agg` 跨域比较 | 各域 `C_oracle` 尺度不同 | 单域虚高/符号误导 | 跨域用 `R_mean`；`R_agg` 仅同域版本比较 |
| F6 | 小样本 ECE | 桶 n<30 | 校准估计不稳 | 跳过该桶；有效桶 <1 ⇒ `[不可判定]` |
| F7 | 缺失能力位当安全 | 缺失特征默认 0 | 漏保护 | 缺失取危险上界（M1-c）；A8/隔离检查 |
| F8 | 漂移未建模 | 只在 i.i.d. 上评估 | 高估泛化 | 显式 drift_step/ramp 场景；ECE/abstain/regret 另报 |
| F9 | 对抗规避未被覆盖 | 只测干净特征 | 高估 AUROC | adversarial 场景；AUROC 下降是**预期**，不掩盖 |

**已知边界（诚实声明）**：
- 合成台不是产品运行期；`λ`、`c:ΔL`、噪声为 [设计] 参数。
- 本叶**没有**实现漂移后的在线再校准（M2-b 的 EWMA/软降权），所以 drift 格 ECE 升高是**应有**结果，不作为 A2 的 gate（A2 只取 clean 场景）。
- `transfer_gap_ece` 只测校准迁移；`transfer_gap_regret` 作为诊断另报（coding 0.362 偏高，说明 pooled 校准对该域 base rate 过平滑）。

---

## §8 未判定（显式，Top 5）

1. **真实域标定**：真实 `λ`、`ΔL`、`p*`、噪声、能力位分布均未知；本叶为把 `p*` 放进可观测区间并保证正例数，**压缩了 `c:ΔL` 到 1:6…1:12**（M1 的 `ρ≈3.2e3…1.9e5` 未在合成台复现）。绝对 regret/阈值**不可外推**。`[不可判定]`
2. **细粒度校准**：每格仅 2–4 个 ECE 有效桶（10 桶、单桶 n≥30、测试 300）；逐桶可靠性图与分位校准**不可判定**，只能报粗粒度 ECE。`[不可判定]`
3. **迁移差定义**：本叶用校准 ECE 迁移；AUROC 因判定器无训练**不适用**；决策迁移（flip rate）未单独计算。若产品要“性能迁移”口径，需另立定义。`[推导/不可判定]`
4. **复合漂移 × 能力缺失 × 对抗的交互**：三者在本叶独立注入；真实系统可能同时发生，其交互放大未建模。`[不可判定]`
5. **多重比较**：35 格逐格 AUROC 的 CI 未做族错误率校正；若要做逐格显著性判定，需 Bonferroni/Holm 或分层模型。`[不可判定]`

---

## §9 与基线 / 上一轮的冲突或更正（显式）

| # | 对象 | 原口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M2_calibration.md §5.2` | 以“期望成本”单口径比准则 | 本叶区分 `R_agg` / `R_mean`，并给“何时用哪个”；实测 `R_agg` 在 `C_oracle` 小时虚高（ops/normal 0.415） | `[实证-合成]` |
| X2 | `M3_b.md §2.3` | I-G1..I-G6 为单域对抗不变量 | 本叶在 5 域 × 7 场景逐动作复算，违反 0；**未改义** | `[实证-合成]` |
| X3 | 任务表述“跨域迁移差” | 未指定指标 | **更正为校准层 `|ECE_cross−ECE_in|`**；AUROC 对单调重标定不变、判定器无训练，不能作迁移指标（`[推导]`） | `[推导]` |
| X4 | 上一轮 eureka 样本（bash 写 4.4%–6.4%、watcher 延迟） | 易被当作机制参数 | 本叶**不采用**为生成器参数或阈值；仅在 §0/§4 作 `[样本]` 语境 | `[样本]` |
| X5 | `M2_calibration.md §2.6` | “保守=更好”不成立 | 本叶复现：clean regret cost 0.028–0.162 vs safe 0.109–0.429（coding normal 0.041 vs 1.055） | `[实证-合成]` |
| X6 | `M3_a.md §八 U5` | 真实 runtime 字段可得率未知 | 本叶用合成能力位画像近似；真实分布仍 `[不可判定]`（§8-1） | `[设计/不可判定]` |

---

## §10 证据索引 / 复算

| 类别 | 路径 / JSON 键 |
|---|---|
| 本文件 | `test_reports/investigation/cui_spec_generalization_20261102/M3_c.md` |
| 脚本 | `_bench/gen_c.py` |
| 实测输出 | `raw/gen/m3_c.json`（`ok` / `matrix` / `generator_params` / `results_per_domain` / `results_per_cell` / `regret_oracle` / `acceptance` / `red_first` / `instrument_self_check` / `meta`） |
| 组级契约 | `M0_contract.md` §1/§3/§4/§5/§8/§9 |
| 风险本体 | `M1_risk_ontology.md` §2.4/§2.7/§四 |
| 在线校准 | `M2_calibration.md` §2.2/§2.6/§2.7/§5 |
| 信号 schema / 能力位 | `M3_a.md` §二/§三/§四 |
| I-G 隔离 | `M3_b.md` §2.3 |
| 人类裁决（只作样本） | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 真实语料（只作样本） | `../snapshot_algo_20261102/L-EVENT.md` §3、`L-WATCH.md` §2–§3 |
| 上一轮隔离证明 | `../cui_panguan_northstar_20261102/M3_speculation.md` §6 |

---

## §11 独立闭合判据（可机判，必须自己跑）

```python
import io, json, os
base = r"D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102"
d = json.load(io.open(os.path.join(base, "raw", "gen", "m3_c.json"), encoding="utf-8"))
c = {}
c["files_exist"] = all(os.path.exists(os.path.join(base, f)) for f in
    ["M3_c.md", "_bench/gen_c.py", "raw/gen/m3_c.json"])
c["ok_true"] = d["ok"] is True and d["meta"]["status"] == "ok"
c["wall"] = d["meta"]["wall_clock_s"] <= 240.0
c["matrix"] = (len(d["matrix"]["domains"]) == 5 and len(d["matrix"]["scenarios"]) >= 2
               and len(d["matrix"]["metrics"]) >= 8)
c["samples"] = d["instrument_self_check"]["numbers"]["samples_total"] >= 5 * 2 * 300
c["per_domain"] = all(v["samples"] >= 300 for v in d["results_per_domain"].values())
c["red"] = d["red_first"]["red_count"] >= 6 and d["red_first"]["all_red_raised"]
c["green"] = d["red_first"]["green_count"] >= 6 and d["red_first"]["all_green_passed"]
c["iso"] = d["instrument_self_check"]["numbers"]["isolation_violations_total"] == 0
c["fake"] = d["instrument_self_check"]["numbers"]["fake_complete_total"] == 0
c["auroc"] = all(v["mean_auroc"] > 0.5 for v in d["results_per_domain"].values())
c["tgap"] = max(v["transfer_gap_ece"] for v in d["results_per_domain"].values()) <= 0.15
c["no_fail"] = len(d["acceptance"]["fail"]) == 0
c["ci"] = all(x["auroc_ci95"] and x["regret_ci95"] for x in d["results_per_cell"])
c["params"] = all(k in d["generator_params"] for k in
    ["seed_base", "n_per_cell", "p_lo", "p_hi", "severity_q", "w_detector", "w_ground_truth"])
c["selfcheck"] = d["instrument_self_check"]["all_passed"]
assert all(c.values()), {k: v for k, v in c.items() if not v}
print("M3-c closure checks PASS:", sum(c.values()), "/", len(c))
```

> 本叶亲跑：`16/16 PASS`（`files_exist` 在本文件写盘后成立）。**不宣称闭合**；此判据只证明交付物齐全、指标越线、红先证与器械自检成立，不等于 GN-004 独立审查通过。

## §12 人类裁决点（≤3，返回闸门包）

1. **「跨域迁移差」的验收口径**：本叶采用**校准迁移差 `|ECE_cross−ECE_in|`**（阈值 0.15，实测 max 0.033）。若改用**决策 regret 迁移**，coding 为 0.362，会直接判红。二者含义不同：前者问“校准能否跨域复用”，后者问“决策质量能否跨域复用”。**产品门该用哪一个？**
2. **合成台是否允许压缩 `c:ΔL`**：为保证统计功效与决策平衡，本叶把 `c:ΔL` 压到 1:6…1:12（M1 的 `ρ≈3.2e3…1.9e5`）。若必须守真实不对称比，则需要 `10^4–10^5` 级样本，单轮 5min 内不可行 ⇒ 只能判“正例不足/不可判定”。**接受压缩（并标注绝对量级不可外推），还是要求守真实比？**
3. **逐格显著性口径**：本叶以**域均值 AUROC ≥0.60** 为 hard gate（7 格合并、功效足够），逐格只报 CI、不做多重比较；当前部分格 0.582–0.667。若要求**逐格 AUROC ≥0.65 且 Holm 校正**，多数格会不达标。**验收按域均值，还是按逐格 + 多重校正？**

---

> **不宣称闭合**：本文件是跨域评估设计 + 受控合成实测 + 最小 benchmark 骨架，不是产品实施，也不是真实域证据。所有 `[实证-合成]` 数字来自 `_bench/gen_c.py`，其序与方向在声明参数内可复现，**绝对量级受 `λ/c:ΔL/噪声/能力位分布` 未标定所限**；eureka 数据仅作 `[样本]` 语境，未进入机制或判据。GN-004 由拉起方/GL-SPEC-GEN 处理，本层不伪装通过。
