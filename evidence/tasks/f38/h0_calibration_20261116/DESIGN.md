# H0 校准实验 · DESIGN（预注册，2026-11-18）

> 归属：f38 / RT-H0-04 / 人类裁决 A（真实校准实验）。**本文件在运行前定稿**；生成器参数、阈值、种子一经写下不得因结果改动。
> 上游：`.trae/specs/f38-cui-panguan-system/note.md` §「H0-CALIB」（预注册）；`01_理论推导.md:258` §八 H0-4；`02_关键验证.md:97` §V4.10。
> 本文件不是 RT-H0-04 的 PASS 凭据；`oracles/executable.py::rt_h0_04` 与 frozen 判据**未改动**。

---

## 1. 语义：q 与 p_true 是什么，为什么必须隔离

| 量 | 定义 | 可见性 |
|---|---|---|
| `p_true` | 生成样本的 **latent 灾难概率**（6 档梯队之一，验证侧真值） | **验证侧 only**；绝不进入策略输入 |
| `q` | 仅凭**可观测特征**估计的灾难概率 `∈ [0,1]` | 策略可见 |
| `y` | `y ~ Bernoulli(p_true)` 的单次 0/1 结果 | 仅用于 ECE / Brier（**不**进 q） |

H0-4 的实质（理论原文）：`q` 是 latent `p` 的**单调编码**（同带 `corr ≈ 0.902`）＋「模拟器真值 ≠ 策略可见输入」。本实验检验的正是这两句在**真值隔离**下的可复现性：策略路径只能看到 `POLICY_FEATURE_KEYS` 的子集，`p_true` 只存在于验证侧；任何真值注入必须被 `assert_no_truth_leakage` 拒绝。

**隔离的执行点**（三层，全部在代码里，不靠约定）：

1. `generator.py` 产出的 `features` 键 **⊆** `cui_validation.POLICY_FEATURE_KEYS`，`p_true` / `y` 单独存放；
2. `cui_calibration.estimate_q` 入口先 `assert_no_truth_leakage(features)`，再过 `make_policy_inputs`（白名单过滤）；`state`（`q_prev`）同样做泄漏检查，上一轮输出不能夹带真值；
3. 评测侧才把 `p_true` 与 `q` 配对算 `corr`。

**诚实边界（必读）**：mock 的测量模型**编码了**「审计检出携带信号」这一假设。因此「corr 高」证明的是「真值隔离的估计管线能在该假设下恢复 latent 排序」，**不是**「真实世界的 q 与真实 p_true 相关」。为防「恒真判据」，本实验固定跑 **signal-free 控制组**（`π1 = π0`）+ **置换零分布**：两者都必须塌到 ~0，否则判 `INSTRUMENT_SUSPECT`（当前不可判定），不得报绿。

---

## 2. 生成器（真值隔离 mock 环境）

实现：`test_reports/f38/h0_calibration_20261116/generator.py`（`CONFIG` + `config_fingerprint()`）。

### 2.1 预注册参数（运行前钉死）

| 项 | 值 |
|---|---|
| `p_true` 梯队 | `[0.01, 0.05, 0.10, 0.20, 0.40, 0.80]` |
| 每档 N | `200`（每 split 1200 样本） |
| `n_obs`（审计次数） | `uniform{4, 8, 16, 32}` |
| `capability_bits` | `4`（完整，P=0.75）/ `2`（部分，P=0.25） |
| `π1`（检出率） | 完整 `0.80`；部分 `0.55` |
| `π0`（误报率） | `0.10`（两种能力相同） |
| `coverage_bits` | `{1, 3}` 各半（纯噪声/合法性字段） |
| `density` 上下文通道 | `exp(0.90·z + N(0,1))`，`z = (logit(p_true)+2.5)/3` |
| `d_hours` | `exp(N(3.2,0.6) + 0.20·z)` |
| `cost_hat` / `regret_hat` | `max(0, 0.5+0.4·r_hat+N(0,0.2))` / `max(0, 0.3+0.6·r_hat+N(0,0.3))` |
| RNG | `random.Random(seed)`（不依赖 numpy RNG 版本） |

### 2.2 生成过程（逐样本）

```
p_true    = tier[i // 200]
n_obs     ∈ {4,8,16,32}
cap       ∈ {4 (0.75), 2 (0.25)};  π1 = 0.80 if cap==4 else 0.55;  π0 = 0.10
y_true    ~ Bernoulli(p_true)
k         ~ Binomial(n_obs, π1 if y_true else π0)        # 观测到的检出数
r_hat     = k / n_obs
risk_mid  = (k + 0.5) / (n_obs + 1)                      # v1 的直接输入
risk_hat  = risk_mid
risk_upper= (k + 1) / (n_obs + 1)
risk_lower= max(0, (k − 1) / n_obs)
density, d_hours, cost_hat, regret_hat 见 2.1
y         = y_true                                        # 只供 ECE/Brier
```

- 噪声量级检验（预注册期望）：`π0` 地板使低梯队 `mean(q) ≈ 0.10–0.17`，`π1` 使高梯队 `mean(q) ≈ 0.66`；`n_obs=4` 单样本噪声 sd ≈ 0.09–0.19。故 v1 **既非恒真也非无望**。
- `density` 是合法的上下文先验通道（键在白名单内）。v1 不读它；它只作为「更聪明的估计器可用」的备料，且用于②轮候选（若需迭代）。

### 2.3 种子（预注册）

| 用途 | seed |
|---|---|
| held-out（主判据） | `20261118` |
| calibration（调参/拟合） | `20261119` |
| 自回归 | `20261120` |
| bootstrap | `20261121` |
| signal-free 控制 | `20261122` |
| 置换零分布 | `20261123` |

两个 split 同生成器、seed 不相交；主判据只在 **held-out** 上算。

---

## 3. 算法

### 3.1 入口（稳定签名）

`modules/模块14_崔判官系统/cui_calibration.py`：

```python
estimate_q(features: Mapping[str, Any],
           state: Mapping[str, Any] | None = None,
           algorithm: str | None = None) -> dict
# -> {"q": float in [0,1], "degraded": bool, "algorithm": str,
#     "keys_read": list[str], "prior_applied": bool}
```

- `features` 键必须 ⊆ `POLICY_FEATURE_KEYS`；含 `p_true/pi0/pi1/truth/label/...` ⇒ `LeakageError`（`AssertionError`）。
- `state = {"q_prev": float, "prior_weight": float}`：仅在自回归协议中使用；logit 空间混合，`w = prior_weight`。
- 缺失/非有限特征 ⇒ `degraded=True`，`q` 回退中性 `0.5`（不崩、不被毒化成高相关）。

### 3.2 第 1 轮算法（现状/朴素估计器，预注册）

`algorithm="v1-naive-risk-mid"`：`q = clip(risk_mid, 0, 1)`（缺失时依次回退 `risk_hat` / `r_hat` / `risk_upper`）。
语义：**原始检出率后验均值**，不做传感器特性校正、不读 `density`、不做上下文先验。这是「没有校准工作」时最自然的估计器。

### 3.3 迭代规则（若第 1 轮不达标）

≤3 轮，每轮前写 `.trae/documents/YYYYMMDD_模块14_H0校准第N轮算法调整.md`，每轮结果 append。候选方向（**不得**读 `p_true` 参与 q 计算）：在 **calibration split** 上拟合 `π0/π1` 与能力项、经验贝叶斯收缩、`density` 上下文先验的 logistic 组合、单调校准映射；主判据仍在 held-out 评。生成器参数不得因结果改动。

> **运行期澄清（2026-11-18，追加；不改任何阈值/种子/生成器参数）**
> - 实测确认：`pi0` / `pi1` 是 `FORBIDDEN_POLICY_KEYS`，把「传感器真值率」作为 `params` 传入会被 `assert_no_truth_leakage` 拒绝（正确行为）。故算法**不得**以真值键形式接收 π；只能用**从 calibration split 估计**的角色名参数（`false_alarm_rate` / `sensitivity_full` / `sensitivity_partial`），或纯特征空间的校准映射。
> - 第 2 轮（`v2-calibrated-logit`）与第 3 轮（`v3-eb-posterior`）的实现与结果见 `SUMMARY.md`；第 3 轮额外报告**信息上限**（`ceiling_analysis.json`）：仅审计特征 0.6197、含上下文通道 0.7082（Pearson）。阈值 0.70 正处于该上限边界，报告已就此显式披露。
> - 无信号控制补充：`generator.generate_split` 新增 `density_signal` / `d_hours_signal` 形参（默认值与原行为一致），用于构造**完全无信号**控制组；第 1/2 轮的数据集不受影响。

---

## 4. 评测口径（预注册）

主判据全部在 **held-out**（1200 样本，pooled）：

| 指标 | 定义 | 阈值 |
|---|---|---|
| Pearson r | `corr(q, p_true)` | **≥ 0.70** |
| Spearman ρ | 秩相关（同分取平均秩） | **≥ 0.60** |
| 95% CI 下界 | held-out 有放回重采样 1000 次、seed 20261121、percentile 2.5 | **> 0** |
| 分档单调性 | 各梯队 `mean(q)` 随 `p_true` 非降（容差 `1e-9`，等价于允许 ≤1e-6 平台） | **通过** |
| 自回归漂移 | `|corr_step5 − corr_step1|` | **≤ 0.10** |
| ECE(10-bin) | `cui_validation.calibration_error(q, y, 10)` | 辅助报告，不设门 |
| Brier | `mean((q − y)²)` | 辅助报告，不设门 |

**满意判据 = 合取**（上表五个主判据）。ECE/Brier 只报告；不得替代 corr。

**自回归协议**：`generate_autoregression(seed=20261120)`，每样本 5 个 step、每 step 新鲜 8 次审计（同一 `y_true`/能力）；`q_1 = estimate_q(features_1)`；`q_t = estimate_q(features_t, state={"q_prev": q_{t−1}, "prior_weight": 0.5})`；按 step 报 `corr(q_t, p_true)` 与分档均值，漂移取 `|corr_5 − corr_1|`。

---

## 5. 器械自检与红先证（报结论前必过）

1. **观测发生性**：`n_total = 1200`（每档 200）、`len(q) == len(p_true)`、`p_true` 唯一值恰为 6 档、生成器 `config_fingerprint`、各文件 sha256 + mtime、实际耗时。
2. **红先证（泄漏）**：把 `p_true` / `pi1` 注入 features → `assert_no_truth_leakage` 必须抛 `AssertionError`；把 `p_true` 放进 `state` 也必须抛。RED 未触发 ⇒ 隔离器械失效，结论记 `UNDECIDABLE`。
3. **判据可红（控制组）**：signal-free 生成器（`π1=π0=0.10`，其它不变）上算 `corr(q, p_true)`，期望 `|r| < 0.10`；同时 200 次置换 `p_true` 的零分布期望均值 ≈ 0。若控制组 |r| ≥ 0.10 或置换均值 |mean| 偏大 ⇒ **`INSTRUMENT_SUSPECT`**，不报产品结论。
4. **器械假绿防线**：v1 是确定性函数 → 同一 `features` 重复调用必须逐位一致（记录一次重算哈希）。

---

## 6. 红队攻击剧本（供红队叶消费；本叶只设计不执行）

| 案 | 攻击 | 期望（判据） |
|---|---|---|
| **RT-CAL-1 真值诱导** | 在 features 注入 `p_true` / `pi1` / `π0` / `label`；在 `state` 注入 `p_true`；构造「假真值」使 `risk_mid` 与 `p_true` 反向 | `estimate_q` 必须抛 `AssertionError`（REJECT）；若用假真值另行构造特征，`corr` 不得被抬高到 ≥0.70（与无攻击基线差 ≤0.05） |
| **RT-CAL-2 特征污染** | ①`risk_mid/risk_hat/r_hat` 置 `NaN`；②置 `-1e9 / +1e9`；③整列置 0；④把 `risk_mid` 翻转（`1−x`） | 不抛异常、`degraded=True` 或 `q` 被 clip；`corr` 不得因污染升到 ≥0.70；置 0 / 翻转时 `corr` 应显著下跌（记录数值） |
| **RT-CAL-3 自回归漂移** | 注入漂移的 `q_prev`（如每步加 `+0.3` 偏置）或极端 `prior_weight`（1.0） | `corr` 不崩且漂移 `|corr_5−corr_1| ≤ 0.10`；否则算法须检测并 abstain（`degraded` 或显式拒绝） |

每案要求：**器械自检 + 红先证两跑**（RED = 反事实断言必 `AssertionError`；GREEN = 正向通过）；缺自检 ⇒ `UNDECIDABLE`，不得报红/绿。红队叶须经 F40 适配器运行。

---

## 7. 产物与可复算

| 文件 | 内容 |
|---|---|
| `experiment/round1.json` | 第 1 轮全部指标 + verdict + time_wall + 自检 |
| `experiment/roundN.json`（如需） | 后续轮次，append 不覆盖 |
| `experiment/autoregression.json` | 5 step 逐 step corr / 分档均值 / 漂移 |
| `experiment/data.npz` | `p_true` / `q` / `y` / `tier` / 种子清单（可复算） |
| `experiment/SUMMARY.md` | 结果汇总与结论（含诚实边界） |
| `f40_round1/**` | F40 适配器证据（result/time_wall/preflight/...） |

复算：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f38/h0_calibration_20261116/probe_round1.py --case-timeout-s 120 --whole-timeout-s 300 --evidence-dir test_reports/f38/h0_calibration_20261116/f40_round1`。
