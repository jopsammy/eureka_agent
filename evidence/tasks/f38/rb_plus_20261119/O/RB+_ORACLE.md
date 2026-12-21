# Rb+ · O 叶 · Oracle 审计（G1）

> **叶**：L-O（Oracle 审计叶）· 组级 lead 的 **O 叶**
> **PREREG**：`RB+PREREG-20261119-v1`（`test_reports/f38/rb_plus_20261119/RB+_PREREG.md`，已冻结）
> **组级契约**：`GROUP_CONTRACT.md` §二 L-O
> **机读结果**：`O/RB+_ORACLE.json`（逐项 check / 数值 / max_abs_delta / seeds / resource / wall）
> **执行入口**：F40 `test_reports/_harness/test_entry_adapter.py`（唯一正式入口）
> **Verdict（G1）**：**PASS**（五项审计 ∧ 独立复算 ∧ 红先证 ∧ 自检）
> **声明**：本文件**不宣称 RT-H0-04 通过、不宣称 f38 闭合**；oracle 是分析用 Bayes 后验均值，**绝不作 q**。

---

## 0. 一句话

在 PREREG 冻结的 5 个 held-out seed × 4 个低 p 档（N = 10k/2k/1k/500）上，构建并审计了一个**全特征、真参数、联合似然、正确先验**的 Bayes 最优后验均值 oracle；五项审计全部机判通过，第二独立实现 67500 行逐行复算 `max_abs_delta = 1.67e-16`，4 个反事实注入全部使审计断言 `AssertionError`。oracle 的逐档/逐 seed 数值落 npz/csv，供 H1（gap 基线）与 D（归因）消费。

---

## 1. 已读输入（动手前）

| # | 文件 | 读取要点 |
|---|---|---|
| 1 | `test_reports/f38/rb_plus_20261119/RB+_PREREG.md` | §一符号、§二 `p_refuse=.20`/损失矩阵、§三 C1–C9、§四 N/5 seeds、§六 G0–G7、§九器械/红先证/四值、§十写面/时间墙 |
| 2 | `test_reports/f38/rb_plus_20261119/GROUP_CONTRACT.md` | L-O 边界/交付物/消费者/验收/回退；组级基线（τ=.20、生成器不改参、F40 唯一入口） |
| 3 | `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` | §四 诊断树（信息/模型/决策/severity）、§六 最小证据、§十二 第一周清单 |
| 4 | `test_reports/f38/h0_calibration_20261116/generator.py` | `CONFIG`/`TIERS`/`PI1_FULL`/`PI1_PARTIAL`/`PI0`/`N_OBS_CHOICES`/`P_FULL_CAPABILITY`/`DENSITY_SIGNAL`/`D_HOURS_SIGNAL`/`config_fingerprint()`/`_context_z`/`_feature_row` 的硬编码字面量 |
| 5 | `test_reports/f38/h0_calibration_20261116/DESIGN.md` | 测量模型、真值隔离、种子表、预注册参数 |
| 6 | `modules/模块14_崔判官系统/cui_calibration.py` | v3 入口/参数面（`V3_REQUIRED_PARAMS`）、`ALGORITHM_VERSION`（只读参照，oracle 不依赖产品码） |
| 7 | `modules/模块14_崔判官系统/cui_validation.py` | `POLICY_FEATURE_KEYS` / `FORBIDDEN_POLICY_KEYS` / `calibration_error` |
| 8 | `test_reports/f38/h0_calibration_20261116/experiment/ceiling_analysis.json` | 历史信息上限：仅审计特征 Pearson 0.6197 / 含上下文 0.7082（6 档；**本轮低 p 四档另算**，见 §8/§9） |

另有只读参照：`probe_round3.py`（H0 第 3 轮的 ceiling 实现，用于交叉确认模型形式；本叶**不 import 产品估计器**，也不改任何上游文件）。

---

## 2. 模型与先验（钉死）

### 2.1 生成侧测量模型（真参数，逐字溯源）

| 量 | 值 | 来源 |
|---|---|---|
| 本轮 tiers | `.01 / .05 / .10 / .20` | `generator.TIERS[:4]`（`generator.py:29`） |
| `n_obs` | `{4, 8, 16, 32}` 均匀 | `generator.N_OBS_CHOICES`（`generator.py:31`） |
| 能力 | `cap=4` w.p. `.75`，否则 `cap=2` | `P_FULL_CAPABILITY`（`generator.py:32`，`generator.py:131`） |
| `π1` | 完整 `.80` / 部分 `.55` | `PI1_FULL` / `PI1_PARTIAL`（`generator.py:33-34`，`generator.py:131-135`） |
| `π0` | `.10` | `PI0`（`generator.py:35`） |
| `y` | `y ~ Bernoulli(p_true)` | `generator.py:134` |
| `k` | `k ~ Binomial(n_obs, π1(cap) if y else π0)` | `generator.py:135-136` |
| `density` | `exp(0.90·z + N(0,1))` | `DENSITY_SIGNAL`（`generator.py:36`）+ `generator.py:88` |
| `d_hours` | `exp(N(3.2, 0.6) + 0.20·z)` | `D_HOURS_SIGNAL`（`generator.py:37`）+ `generator.py:89` |
| `z(p)` | `(logit(p) + 2.5) / 3.0` | `generator.py:71` |

`3.2 / 0.6 / 1.0 / 2.5 / 3.0` 是 `generator.py` 内的字面量，无模块常量可引用，故按**源码行引用 + 大样本矩审计**双重钉住（§4(b)：实测 `mean/sd` 与模型值逐档吻合，见 JSON `checks.b_true_parameters.empirical.context_moments`）。

`config_fingerprint()` = `fe1c8cd31daa8d8cddfeba2693fd61ed82c13aa5a46e9435237a9951ad703330`。

### 2.2 联合似然（y 边缘化，不是 Bernoulli 连乘）

```
P(k, log density, log d_hours | p, n, cap)
  = [ p · Bin(k; n, π1(cap)) + (1−p) · Bin(k; n, π0) ]        # y 已边缘化
    × N(log density ; 0.90·z(p), 1.00)
    × N(log d_hours ; 3.20 + 0.20·z(p), 0.60)
```

后验 `P(p | features) ∝ prior(p) · 上式`，oracle 输出后验均值 `q_oracle = Σ p·P(p|features)`。

**为什么不能是 Bernoulli 连乘**：生成过程的每一次审计成功概率是 `π1`（y=1）或 `π0`（y=0），`y` 是潜变量；把每个审计当成独立 `Bernoulli(p)` 连乘 = 既丢 `y` 的混合、又把“灾难概率”误当“检出概率”。§6 R3 用该反事实注入证明本审计能红。

### 2.3 先验（钉死：4 档等权 `1/4`，附理由）

- **钉死值**：`prior = (0.25, 0.25, 0.25, 0.25)`（JSON `model.prior_pinned`）。
- **理由（三条，机判）**：
  1. `generator.CONFIG` **没有任何 tier 权重**（审计 `generator_has_no_tier_weights`）；`generate_split` 每个 tier 生成**相同条数**（审计 `generator_tier_counts_equal`）→ 生成侧先验就是等权。
  2. 本轮把 tiers 裁到四低档（PREREG §四「梯队裁为四档低 p」），等权先验限制到该支撑仍是 `1/4`。
  3. PREREG §四的 `10000/2000/1000/500` 是**评估分配**（为每档凑 ~100 正例、控制 CI 宽度），**不是总体先验**；若拿它当先验，会让 oracle 的校准随人为采样比例漂移（审计 `prior_is_load_bearing` 证明先验确实左右结果：换 N 权重先验平均 `|Δq|=0.0471`、最大 `0.0705`）。
- **敏感性（只报告，不改钉死值）**：N 权重先验 = `(0.7407, 0.1481, 0.0741, 0.0370)`，逐行 `|Δq|` 均值 `0.0471` / 最大 `0.0705`。H1 若关心“先验选择”的归因，可引用该数。

### 2.4 全特征（sufficient statistics）

oracle 条件的特征集合 = `{k（由 r_hat×n 还原）, n_samples, capability_bits, density, d_hours}`，全部属于 `POLICY_FEATURE_KEYS`（审计 `features_subset_of_policy_keys`）。

其余策略可见字段：
- `risk_mid / risk_hat / risk_upper / risk_lower` 是 `(k, n)` 的确定性函数 → 无新增信息；
- `coverage_bits / cost_hat / regret_hat / seq` 在给定 `(k, n)` 后与 `p_true` 条件独立（`coverage` 独立 Bernoulli；`cost_hat`/`regret_hat` 只依赖 `r_hat` + 新鲜高斯噪声）→ 对 p 无信息。

审计 `non_informative_features_invariant` 把这些 p-无关字段大幅扰动后，`q` **逐位不变**（证明“该用的都用了、噪声字段没被误用”）。

---

## 3. 数据集构造（可复现，共享给 H1）

```
D(seed) = concat_{tier t ∈ (.01,.05,.10,.20)} [ generate_split(
              seed, tiers=(.01,.05,.10,.20), n_per_tier=10000 ).tier_rows(t) 的前 N_t 行 ]
N = (10000, 2000, 1000, 500)      # PREREG §四
每 seed 仍为 13500 行；5 seeds 共 67500 行
```

- 每个 seed **单条 RNG 流**、生成器**零改动**、每档取前缀（有效随机子样本）；
- 5 seeds = `20261119 / 20261124 / 20261125 / 20261126 / 20261127`（PREREG §四）；
- 复现函数：`rbplus_oracle_core.build_round_dataset(seed)`；H1 直接复用同一函数即可与本表逐行对齐。

逐档行数（每 seed）：`.01=10000 / .05=2000 / .10=1000 / .20=500`（自检 `tier_counts_match_prereg`）。

---

## 4. 五项审计（逐项 + 可机判证据）

> 审计判据与阈值在 `rbplus_oracle_core.AUDIT_LIMITS`，审计函数失败即 `AssertionError`（与红先证共用同一谓词）。全部证据路径 = `O/RB+_ORACLE.json → checks.*`。

### (a) 全特征：上下文通道被真实使用 —— **PASS**
`checks.a_full_features`

| 证据 | 值 |
|---|---|
| 含上下文 vs 仅审计特征，逐行 `mean|Δq|` | **0.01901**（阈值 ≥ 0.01） |
| `max|Δq|` | **0.07487**（阈值 ≥ 0.05） |
| pooled Pearson：含上下文 / 仅审计 | **0.32704 / 0.20638**，增益 **+0.12066**（阈值 ≥ 0.03） |
| p-无关字段扰动后 `q` 是否逐位不变 | **是** |
| 特征 ⊆ `POLICY_FEATURE_KEYS` | **是** |

结论：`density` 与 `d_hours` 两条生成侧上下文通道被 oracle 真实使用，且收益显著（低 p 带内 +0.12 Pearson）。

### (b) 真参数：常量逐字可追溯 —— **PASS**
`checks.b_true_parameters`

- 命名常量**引用同一 module 对象**并双向断言：`PI1_FULL == generator.PI1_FULL == .80`、`PI1_PARTIAL == .55`、`PI0 == .10`、`P_FULL_CAPABILITY == .75`、`DENSITY_SIGNAL == .90`、`D_HOURS_SIGNAL == .20`、`N_OBS_CHOICES == (4,8,16,32)`、`TIERS[:4]` 一致（`tiers_match` / `named_constants_match`）。
- 硬编码字面量用**大样本实证**钉住（4 万行、~60 万次审计）：

| 参数 | 估计 | 真值 | 容差 |
|---|---:|---:|---:|
| `π0` | 0.10013 | 0.10 | ≤ 0.02 |
| `π1(cap=4)` | 0.79901 | 0.80 | ≤ 0.02 |
| `π1(cap=2)` | 0.54590 | 0.55 | ≤ 0.02 |
| `P(cap=4)` | 0.75175 | 0.75 | ≤ 0.02 |

- 上下文矩（逐档，示例 p=.01）：`log density` mean `−0.6355` vs 期望 `−0.6285`、sd `0.9949` vs `1.0`；`log d_hours` mean `3.0557` vs `3.0603`、sd `0.5982` vs `0.6`。四档全部在容差内。
- `config_fingerprint` 记录并逐字写盘（见 §2.1）；`generator.py` / `cui_*.py` / 本叶脚本的 sha256 + mtime 全表见 JSON `inputs.files`。

### (c) 联合似然：与等价形式对照 —— **PASS**
`checks.c_joint_likelihood`

| 对照 | 结果 | 容差 |
|---|---|---|
| 模型 pmf vs **生成律蒙特卡洛**（4 组 `(n,cap,p)`，每组 8 万次抽样） | max 偏差 **0.00166 / 0.00297 / 0.00172 / 0.00165** | ≤ 0.015 |
| pmf 归一化 `Σ_k P(k)=1` | 偏差 ≤ 4e-16 | ≤ 1e-12 |
| 实现 #1（log 空间）vs pmf 定义 | **3.75e-15** | ≤ 1e-12 |
| 实现 #1 vs **显式 y 边缘化参考实现**（1500 行） | **8.33e-17** | ≤ 1e-12 |

结论：`P(k|p,n,cap)` 就是生成律的边缘分布（不是恒等式自证：用真实生成律 MC 反推），且 y 边缘化形式与主实现一致。

### (d) 正确先验：与生成侧一致 —— **PASS**
`checks.d_correct_prior`

- `prior_pinned == [0.25,0.25,0.25,0.25]`（容差 1e-12）、和为 1；
- `generator_has_no_tier_weights = true`、`generator_tier_counts_equal = true`（生成侧等权）；
- `prior_is_load_bearing = true`（换 N 权重先验会改变 `q`，故先验不是可忽略的装饰）——敏感性见 §2.3。

### (e) 独立复算：第二实现 —— **PASS**
`checks.e_independent_recompute`

| 项 | 值 |
|---|---|
| 实现 #1 | log 空间、4 档后验、max-subtraction 归一（`oracle_q`） |
| 实现 #2 | 直接概率算术、**显式 y∈{0,1} 枚举**、无 log-sum-exp、手写二项系数（`oracle_q_reference`） |
| 对比行数 | **67500**（5 seeds × 13500，逐行） |
| **`max_abs_delta`** | **1.665e-16**（阈值 ≤ 1e-9） |
| 最差行 | seed `20261127`, `n=4, k=2` |

`UNDECIDABLE` 门槛（差值超 1e-9 且无法辩护容差）**未触发**；实际差值是浮点舍入级，判 PASS 有充分余量。

**附加结构审计（辅助，非五项之一）**：`aux_sanity`——对 `k`、`log density`、`log d_hours` **单调非降**，全部严格落在 `(0,1)`。

---

## 5. 红先证（两跑制：RED 必红 / GREEN 必绿）

> 同一审计谓词，只换反事实组件。RED 期望 `AssertionError`；GREEN = 主审计（正确组件）通过。两者同时成立才判判据有效。证据：`O/RB+_ORACLE.json → red_first`。

| 案 | 反事实注入 | RED（必须 `AssertionError`） | GREEN |
|---|---|---|---|
| **R1 错误先验** | `prior=(0.70,0.10,0.10,0.10)` 喂给 `audit_prior` | **RED ✓** `prior_equals_generation_law=False` → 断言失败 | 正确先验 `pass=True` |
| **R2 漏上下文特征** | oracle 恒 `use_context=False` 喂给 `audit_full_features` | **RED ✓** `context_channel_used=False`、`context_max_delta_ok=False` | 全特征 `pass=True` |
| **R3 Bernoulli 连乘冒充联合** | `pmf = p^k (1−p)^(n−k)`（忽略 `π0/π1` 与二项系数）喂给 `audit_joint_likelihood` | **RED ✓** `pmf_normalised=False`、`pmf_matches_generator_mc=False` | 正确联合 `pass=True` |
| **R4 篡改独立实现** | 第二实现 `+1e-6` 喂给 `audit_independent_recompute` | **RED ✓** `max_abs_delta=1.000e-06 > 1e-9` → 断言失败 | 正确第二实现 `1.67e-16` |

`red_all_triggered = true`、`green_correct_audits_passed = true`。

---

## 6. 器械自检（观测发生性 + 确定性）

`O/RB+_ORACLE.json → selfcheck`（全部 `true`）：

| 项 | 值 |
|---|---|
| `n_total` | **67500**（期望 67500） |
| 每 seed 行数 | **13500**（5/5） |
| `len(q) == len(p_true)` | 全部 seed 成立 |
| tier 唯一值 | 恰 4 个 = `{.01,.05,.10,.20}` |
| 逐档计数 == PREREG | 全部成立（10000/2000/1000/500） |
| `r_hat×n` 为整数（`k` 还原） | 全部成立 |
| `config_fingerprint` 在场 | `fe1c8cd3…703330` |
| 同输入重复调用逐位一致 | 5/5（前 256 行重算，float 位级相等 + 每 seed `q` 数组 sha256） |
| 文件 sha256 + mtime | 8 个输入文件全表落 JSON `inputs.files` |
| 耗时 | 内部 **10.998 s**（硬墙 100 s） |

---

## 7. 数值表（oracle，供 H1/D gap 基线）

> 逐档 `Pearson/Spearman` 在**档内无定义**（`p_true` 为常数 → 方差为 0），表内标 `null` 并给原因；**Pearson/Spearman 只在 pooled（四档合并）给**，另附逐档 `corr(q, y)` 作辅助披露。完整数据：`O/oracle_tier_stats.csv`、`O/oracle_seed_summary.csv`、`O/oracle_data_seed<seed>.npz`。

### 7.1 逐档（5 seeds）

| seed | tier | n | mean q | bias | MAE | sd | protect@τ=.20 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 20261119 | 0.01 | 10000 | 0.0736 | +0.0636 | 0.0636 | 0.0219 | 0.000 |
| 20261119 | 0.05 | 2000 | 0.0871 | +0.0371 | 0.0378 | 0.0245 | 0.000 |
| 20261119 | 0.10 | 1000 | 0.0934 | −0.0066 | 0.0214 | 0.0259 | 0.000 |
| 20261119 | 0.20 | 500 | 0.1041 | −0.0959 | 0.0959 | 0.0281 | 0.000 |
| 20261124 | 0.01 | 10000 | 0.0739 | +0.0639 | 0.0639 | 0.0221 | 0.000 |
| 20261124 | 0.05 | 2000 | 0.0881 | +0.0381 | 0.0389 | 0.0250 | 0.000 |
| 20261124 | 0.10 | 1000 | 0.0929 | −0.0071 | 0.0212 | 0.0252 | 0.000 |
| 20261124 | 0.20 | 500 | 0.1043 | −0.0957 | 0.0957 | 0.0273 | 0.000 |
| 20261125 | 0.01 | 10000 | 0.0738 | +0.0638 | 0.0638 | 0.0221 | 0.000 |
| 20261125 | 0.05 | 2000 | 0.0868 | +0.0368 | 0.0377 | 0.0243 | 0.000 |
| 20261125 | 0.10 | 1000 | 0.0949 | −0.0051 | 0.0212 | 0.0264 | 0.000 |
| 20261125 | 0.20 | 500 | 0.1058 | −0.0942 | 0.0942 | 0.0308 | 0.000 |
| 20261126 | 0.01 | 10000 | 0.0740 | +0.0640 | 0.0640 | 0.0222 | 0.000 |
| 20261126 | 0.05 | 2000 | 0.0861 | +0.0361 | 0.0370 | 0.0247 | 0.000 |
| 20261126 | 0.10 | 1000 | 0.0948 | −0.0052 | 0.0216 | 0.0266 | 0.000 |
| 20261126 | 0.20 | 500 | 0.1055 | −0.0945 | 0.0945 | 0.0290 | 0.000 |
| 20261127 | 0.01 | 10000 | 0.0737 | +0.0637 | 0.0637 | 0.0222 | 0.000 |
| 20261127 | 0.05 | 2000 | 0.0873 | +0.0373 | 0.0381 | 0.0249 | 0.000 |
| 20261127 | 0.10 | 1000 | 0.0935 | −0.0065 | 0.0227 | 0.0271 | 0.000 |
| 20261127 | 0.20 | 500 | 0.1057 | −0.0943 | 0.0943 | 0.0272 | 0.000 |

（5 seeds 之间极稳：同一档 `mean q` 波动 ≤ 0.002。）

### 7.2 pooled（每 seed，13500 行）

| seed | mean q | mean p | bias(rows) | MAE(rows) | Pearson | Spearman | ECE10 | Brier | eq-tier bias | eq-tier MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261119 | 0.0782 | 0.0296 | +0.0486 | 0.0578 | 0.3270 | 0.3064 | 0.0648 | 0.0282 | −0.0004 | 0.0547 |
| 20261124 | 0.0785 | 0.0296 | +0.0489 | 0.0582 | 0.3227 | 0.3090 | 0.0610 | 0.0275 | −0.0002 | 0.0549 |
| 20261125 | 0.0785 | 0.0296 | +0.0488 | 0.0579 | 0.3365 | 0.3071 | 0.0630 | 0.0288 | +0.0003 | 0.0542 |
| 20261126 | 0.0785 | 0.0296 | +0.0489 | 0.0580 | 0.3296 | 0.2976 | 0.0631 | 0.0293 | +0.0001 | 0.0543 |
| 20261127 | 0.0783 | 0.0296 | +0.0487 | 0.0580 | 0.3314 | 0.3066 | 0.0625 | 0.0277 | +0.0000 | 0.0547 |

**读数要点**：`bias(rows)` 与 `eq-tier bias` 的差异**全部来自 PREREG 的每档 N 不等**（行加权把 .01 档放大）；oracle 在“每档等权”意义上**无系统偏差**。H1 计算 gap 时必须声明用哪种加权，否则会把自己的采样分配误读成 oracle 偏差。

### 7.3 手算示例（可人工复核）

行 `n=8, k=7, cap=4, log density=−1.0, log d_hours=3.2`，等权先验：

| p | `P(k=7|p,n,cap)` | 上下文密度 | `0.25 × 联合` |
|---|---:|---:|---:|
| .01 | 0.003356 | 0.240956 | 2.0217e-04 |
| .05 | 0.016778 | 0.181986 | 7.6333e-04 |
| .10 | 0.033555 | 0.146230 | 1.2267e-03 |
| .20 | 0.067109 | 0.108107 | 1.8137e-03 |

后验均值 = **0.1312068010**；实现 #1 / #2 逐位一致（`0.131206800967`）。

---

## 8. 下游说明（给 H1 / D，不改变 PREREG）

1. **oracle 在低 p 带的支撑上界 < τ**：5 seeds 全 67500 行的 `q_oracle ∈ [0.01689, 0.18139]`，**从未达到 τ=0.20**。原因是 `π0=0.10` 误报地板 + `y` 潜变量，使 `p_true=.20` 的单样本后验均值只有 ~0.10–0.18。⇒ **校准良好的 q 在低 p 带不会触发 protect**；这是信息/决策归因（D 树 2a/2c），不是估计器缺陷，也**不是**用“把 q 抬到 0.2 以上”能解决的校准问题（C1 允许正偏，但那属于决策层选择，不是信息恢复）。
2. **`.01` 档的正偏是设计下限**：逐档 bias ≈ `+0.063/ +0.037/ −0.007/ −0.096`，与“`π0` 地板下 p=1% 不可辨识”一致。任何“估计器低估/高估低 p”的结论都必须与本 oracle 对照，不能以 0 偏差为参照。
3. **PREREG C5/C6 的样本缺口**（**轨道外提示，不改 PREREG**）：C5/C6 定义在 `p_true ≥ .40`，但 PREREG §四的样本表只有 `.01/.05/.10/.20` 四档；本 oracle 的支撑也按 PREREG 裁为四档。⇒ H1 在冻结样本上**无法**评估 `miss = P(q<τ | p≥.40)`；若 G6 需要该指标，需组级决定“补高 p 档样本（新 PREREG）或显式记 `UNDECIDABLE`”。O 不改 PREREG。
4. **oracle 不是决策最优器**：oracle 是平方损失下的后验均值，供 gap 基线；`τ=.20` 下的决策最优应由后验**决策损失**导出（PREREG 已把 abstain→PROTECT 的保守规则写死）。不要把“oracle q < τ”直接读成“oracle 决策错”。

---

## 9. 执行、时间墙、资源、证据

### 9.1 命令（唯一入口，代码级墙 + 证据九件套）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f38/rb_plus_20261119/O/probe_oracle_audit.py \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref f38-Rbplus-O-20261119 \
  --evidence-dir test_reports/f38/rb_plus_20261119/O/f40_oracle_run
```

- **审批说明**：`whole=300s > 120s`，适配器要求 `--approved-overrun + --approval-ref`（首次未带被 preflight 拒绝，`O/f40_oracle/` 保留该 BLOCKED 证据：`exit 2 / approval_required / 未 spawn`；第二次带 `f38-Rbplus-O-20261119` 通过）。
- 无窗：适配器默认 `CREATE_NO_WINDOW`（`args_effective.no_window=true`）。

### 9.2 结果

| 项 | 值 |
|---|---|
| 适配器状态 | **PASS**，`exit_code=0`，`wall_actual=11.513s`（case 墙 120s / whole 墙 300s） |
| 探测内部墙 | 硬截止 **100s**，实测 **10.998s**（未超） |
| 子进程 RSS 峰值 | **234.0 MB**（限 1024 MB） |
| 适配器 RSS | 28.2 MB |
| 系统 avail | 启动 6851.9 MB（下限 6144）、最低 6517.1 MB（未破门） |
| orphans | `[]`（按自身 PID 树清理） |
| 正式证据 | `O/f40_oracle_run/`（`summary.json` + 每 case 九件：`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans.json`） |
| 首次 preflight 拒绝 | `O/f40_oracle/`（append-only，保留） |

### 9.3 产物清单（本叶写面）

```
test_reports/f38/rb_plus_20261119/O/
├── RB+_ORACLE.md                 # 本文件
├── RB+_ORACLE.json               # 机读：checks/red_first/selfcheck/numbers/resource/wall/verdict
├── rbplus_oracle_core.py         # oracle 主实现 + 第二实现 + 全部审计谓词
├── probe_oracle_audit.py         # 探测脚本（5 seeds / 数值 / 自检 / 落盘）
├── probe_run_meta.json           # verdict / elapsed / python / numpy
├── oracle_data_seed20261119.npz  # 逐行：p_true,y,tier,n,k,cap,log density,log d_hours,q_oracle,q_audit_only
├── oracle_data_seed20261124.npz
├── oracle_data_seed20261125.npz
├── oracle_data_seed20261126.npz
├── oracle_data_seed20261127.npz
├── oracle_tier_stats.csv         # 逐档（20 行）
├── oracle_seed_summary.csv       # pooled（5 行）
├── f40_oracle_run/**             # 正式证据九件套
└── f40_oracle/**                 # 首次 preflight 拒绝证据（BLOCKED）
```

---

## 10. 结论与边界

- **G1 Verdict = PASS**：五项审计（全特征 / 真参数 / 联合似然 / 正确先验 / 独立复算）全部机判通过；`max_abs_delta = 1.665e-16`；4/4 反事实注入 RED 触发、GREEN 通过；自检成立；资源与时间墙未破。
- **数值可靠性**：`q_oracle` 对 H1/D 可直接作为 gap 基线，逐行 npz 可复算；5 seeds 稳定。
- **诚实边界**：oracle 仅在本轮四档低 p 支撑上有效（`q ≤ 0.1814`）；`p ≥ .40` 的拒绝域评测在冻结样本上不可判（§8-3）；不声称真实数据相关性。
- **未完成 / 停手项**：**无**本叶未完成项（G1 不需返修）。轨道外提示：PREREG C6 的样本缺口（§8-3）与“oracle 决策最优 ≠ 后验均值”（§8-4）交组级/H1/D 处理；本叶**未**改任何 PREREG、产品码、共享面。
- **不宣称**：RT-H0-04 通过、f38 闭合。

---

## 11. 复算入口

```text
# 正式（唯一入口）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f38/rb_plus_20261119/O/probe_oracle_audit.py \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref f38-Rbplus-O-20261119 \
  --evidence-dir test_reports/f38/rb_plus_20261119/O/f40_oracle_run

# 读取数值
python -c "import numpy as np; z=np.load('test_reports/f38/rb_plus_20261119/O/oracle_data_seed20261119.npz'); print(z['q_oracle'][:5])"
```
