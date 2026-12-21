> 归属：M2-a
> 证据等级：见 M0_contract §1
> 性质：设计研究/受控实测，不构成闭合
> 上层：M2（在线校准与投机策略 lead）｜本叶不调用 question；裁决点写「待上级裁决」

---

# M2-a · 无标签在线校准（label-free online calibration）

> 问题（Q4）：灾难概率 `p` 与决策阈值 `p* = c/ΔL` 如何在**不依赖领域标签**下在线估计。
> 交付：可执行算法 ≥2（本叶给 3 个）+ 冷启动 + 漂移 + abstain + 校准评估 + 受控合成实测（红先证）。

---

## ① 结论（一句话 + 关键数字 + 等级）

**在「检测模型可审计、且有探索保证正值性」的假设下，`p` 可由带 IPW 修正的 Beta-UCB / Hedge / 分层贝叶斯在线估计，校准误差与决策质量显著优于朴素估计；但保守 UCB 的 abstain→protect 只保证 minimax 安全，不保证期望代价最优。**

关键数字（全部为 **[实证-合成]**，生成参数见 §⑤ 与 JSON）：

| 指标 | 数值 | 条件 |
|---|---|---|
| 静态 Bernoulli：末期平均绝对误差 | **0.0193** | K=5 分层、每复本 400 步 ×30 复本 |
| 静态 Bernoulli：每步期望 regret（Beta-UCB） | **0.01182** | vs 全保护 0.04790 / 全跳过 0.05955 |
| ECE / Brier（Beta-UCB） | **0.00739 / 0.08423** | 10 桶；全标签验证集 |
| 90% 区间覆盖率 | **0.9467**，Wilson95 `[0.8983, 0.9727]` | 150 个（复本×分层）区间；名义 95% |
| 删失选择偏差：naive vs IPW 偏差 | **0.04502 vs 0.00307** | 6000 步日志、仅 2943 条被观测 |
| 删失：ECE naive vs IPW | **0.06261 vs 0.01827** | 全标签验证集 |
| 决策（plug-in 均值）：IPW vs naive 准确率 | **0.9403 vs 0.9062** | 真值 oracle 决策 |
| 决策（UCB 安全规则）：IPW vs naive regret | **0.02666 vs 0.01301** | 保守 UCB 的诚实代价，见 §⑥-6.2 |
| 先验错配 10×：强先验最终绝对误差 | **0.05423（1500 步未收敛）** | n0=50，真值低 10× |
| 同场景：分层贝叶斯 / 弱先验收敛步数 | **181 / 199 步**（阈值 abs-err<0.02） | 多复本均值 |

> `p* = c/ΔL` 是本叶所有决策的**唯一阈值角色**：`PROTECT ⟺ p_upper > p*`（UCB），或 `PROTECT ⟺ p_mean > p*`（plug-in）。完整推导归 M2-c；本叶只把它当决策边界用。

---

## ② 形式化（状态 / 动作 / 特征 / 损失 / 可识别性）

### 2.1 决策元素（沿用 M0 §2 符号，不新增漂移）

| 元素 | 定义 |
|---|---|
| 动作 `a` | tool call / bash / API / 写操作；含 `type,input,target,context` |
| 特征 `x(a)` | 可观测向量 `(E,R,B,O,X,P,C,T)`（M1 定义） |
| 风险 `r` | `r(a)=clamp01(Σ w·f)`，单调分层依据；**不是关键词匹配** |
| 潜在结果 `y` | `y=1` 表示该动作导致需回滚的灾难；`y~Bernoulli(p_s)`，`s` 为 `r` 分层 |
| 损失 `L` | 灾难发生时的未保护价值；`ΔL` = 投机成功避免的损失 |
| 成本 `c` | 单次投机/保护成本 |
| 期望效用 | `U = p·ΔL − c` |
| 阈值 | `p* = c/ΔL`；投机 iff `p > p*`（等价 `U>0`） |

### 2.2 无标签观测模型（censored / partial feedback）

真实标签 `y` **不直接可得**，只得到一个带检测偏置的观测：

```
O ∈ {0,1}                         观测指示（是否看到结果）
P(O=1 | y, s, t) = π(y, s, t)     检测概率；t∈{protected, unprotected}
观测分布：P(y=1 | O=1, s, t) = π(1)·p_s / [π(1)·p_s + π(0)·(1−p_s)]
```

- `t=protected`（已投机）⇒ 回滚被触发，`π≈1`（可靠）。
- `t=unprotected` + 灾难 ⇒ 部分静默（`π(1)<1`）。
- `t=unprotected` + 无灾难 ⇒ 误报通道（`π(0)>0`，会把 `y=0` 误当"出过事"）。
- **`partial` 事件** ⇒ 结果不完整，标记为**删失**（不当作 `y=0`，I-G6）。
- **abstain 事件** ⇒ 无标签可采；只能作为探索预算信号，不能当负样本。
- **事后审计 / 人类纠正** ⇒ 金标准标签子样本，用于**估计 π**；人类回滚里可能含"试验性回滚"（M1 §一），故人类纠正作**弱正标签**（含噪），需与"灾难回滚"区分。

### 2.3 可识别性（为什么"只看到回滚"不等于知道 `p`）

把观测率写成 `q_s = π(1)·p_s + π(0)·(1−p_s)`。则：

```
若 π(1) ≠ π(0) 且两者已知：   p_s = (q_s − π(0)) / (π(1) − π(0))        (ID-1)
```

- **ID-1 需要三个假设**：
  1. **正值性/重叠**：每个分层 `s` 的 `π(1),π(0)>0`，且 `protected/unprotected` 两态都能出现（⇒ 必须有探索，否则某态永不被观测）。
  2. **检测模型已知或可审计**：`π(y,s,t)` 由设计给出，或由金标准审计估计（审计抽样与 `y` 独立给定 `s`）。
  3. **层内同质**：同一分层内 `p` 相同（层内可加细，但不可把 `r` 当 `p`）。
- **只有 `p` 的单调上界（无假设）**：若仅知 `π_min ≤ π(y) ≤ π_max`，则只能给区间
  `p_s ∈ [ (q_s−π_max)/(π_min−π_max) , (q_s−π_min)/(π_max−π_min) ]`（端点按符号取合法值）——**部分识别**，不得冒充点估计。
- **为什么朴素估计有偏**：只对被观测样本取均值 = 估 `q_s` 而非 `p_s`。当 `p` 极小时，`q_s≈π(0)`（误报主导），naive 可把 `p=0.001` 估成 `0.06`（本实测 beta 正如此，偏差 **0.045**）。
- **选择偏差来源**：保护由 `r` 决定（`r>0.55` 才保护），高 `r` 层得到可靠标签、低 `r` 层被删失 ⇒ 标签在特征空间非均匀 ⇒ `p(x)` 的样本不可直接代表总体。**修复 = IPW（已知/审计的 π）或主动探索（保证正值性）+ 分层**。

### 2.4 regret 的角色（概念性，不伪造定理）

- Beta-UCB 是**贝叶斯**方法，不承诺对抗 regret；其保证是「先验正确时后验收缩」。
- Hedge（全信息）在**有界损失 `ℓ∈[0,1]`、固定 T、oblivious 对手**下，`η=√(8 ln K / T)` 时 `Regret ≤ √(T ln K / 2)`。
- EXP3（bandit）在**有界损失、bandit 反馈、oblivious 对手**下 `E[Regret] = O(√(T K ln K))`。
- **本场景的 EXP3 反馈被删失打折**（未观测步不更新），上述 bound **不能直接套用**；实测只作经验对照（见 §⑤，EXP3 表现最差，属预期）。

---

## ③ 算法（3 个，均可执行）

### 算法 A：Beta-Binomial + UCB（贝叶斯置信上界，主算法）

**结构**：按风险分层 `s=1..K`，每层独立 Beta 后验；用有效样本量（effective sample size）吸收 IPW 权重。

**更新式**（观测到 `y` 时，权重 `w`）：

```
w = 1                    # 无删失
w = 1/π(y,s,t)           # 有删失（IPW，π 已知或审计得到）
W1[s] += w;  W2[s] += w²;  Sy[s] += w·y
p_hat[s] = Sy[s] / W1[s]
n_eff[s] = W1[s]² / W2[s]                       # 有效样本量（IPW 方差修正）
a[s] = μ0[s]·n0 + p_hat[s]·n_eff[s]
b[s] = (1−μ0[s])·n0 + (1−p_hat[s])·n_eff[s]
```

**决策**（`δ=0.05`，即中心 90% 区间）：

```
p_upper = Beta.ppf(1−δ, a, b)
p_lower = Beta.ppf(δ,   a, b)
if p_lower > p*:      PROTECT
elif p_upper ≤ p*:    SKIP
else:                 ABSTAIN  → 安全默认（见 §④）
等价的安全判据：p_upper > p* ⇒ 不是 SKIP
```

**复杂度**：更新 `O(1)`/次、空间 `O(K)`；决策 2 次 `Beta.ppf`。
**冷启动**：见 §④（弱先验 `n0=2` + 分层映射）。
**abstain 阈值**：区间跨过 `p*` 即 abstain；可加分离度闸门（§④）。
**失败模式**：① `δ` 太小 → 区间过宽、长期 abstain；② 忽略 IPW 权重 → 过自信（方差低估）；③ 层内非同质 → 系统性偏差；④ 灾难相关/聚集 → Beta-Binomial 低估方差（M2-c 修正方向）。实测：`δ=0.05`、`n0=2`、30 复本覆盖率 **0.9467**（Wilson95 `[0.8983,0.9727]`，含名义 0.95）。

### 算法 B：Hedge / EXP3（对抗在线凸优化）

**专家集合**（构造原则：让先验强度、先验均值、窗口/特征分层互为对照）：

```
E0 = 强先验（n0=50, μ0=先验均值）      # 先验主导
E1 = 弱先验（n0=2,  μ0=0.1）          # 数据主导
E2 = 乐观专家（μ0=0.9）              # 高估风险（偏保守）
E3 = 悲观专家（μ0=0.001）            # 低估风险
（可加 E4 = 短窗估计器 / 按特征子层专家，用于漂移）
```

**损失**：`ℓ_e = (q_e − y)²`（有界 `[0,1]`，因 `q_e,y∈[0,1]`）；仅观测到标签时更新。

**Hedge（全信息，标签全可见时）**：

```
w_e ← w_e·exp(−η·ℓ_e);  η = √(8 ln E / T);  归一化
p_agg(s) = Σ_e w_e(s)·q_e(s)          # 每分层独立权重
p_upper ≈ p_agg + 加权标准差σ_q         # 专家分歧作不确定性代理
```

**EXP3（bandit，标签被删失时）**：

```
混合概率 P_i = (1−γ)·w_i/Σw + γ/E
选专家 i ~ P；观测到标签时：
  w_i ← w_i·exp(η·ℓ_i/(E·P_i));  归一化
```

**复杂度**：Hedge `O(K·E)`/步、空间 `O(K·E)`；EXP3 `O(E)`/步、空间 `O(E)`。
**冷启动**：权重均匀；专家先验覆盖 [低, 中性, 高] 三档。
**abstain**：`p_lower(s) > p*` → protect；`p_upper(s) ≤ p*` → skip；否则 abstain。
**失败模式**：① 专家集不含真模型 → 收敛到"最好的错专家"；② 删失下 EXP3 反馈不完整、更新稀疏 → regret 保证失效（实测 EXP3 UCB 准确率 **0.5312**，最差）；③ 全信息假设被破坏时 Hedge 等价退化。
**用途定位**：Hedge 作**先验错配纠偏**（§⑤ 场景 3）；EXP3 只作**不确定先验/对抗漂移**的兜底，不作为默认。

### 算法 C：分层贝叶斯（经验贝叶斯跨层借力）

**结构**：`p_s ~ Beta(A,B)`（层间共享超参），每层后验 `Beta(A+s_s, B+f_s)`；用矩估计拟合 `A,B`。

**更新式**（每次观测后重估超参）：

```
m_s = (succ_s+1)/(n_s+2);  v_s = m_s(1−m_s)/(n_s+3)       # 每层粗估
μ  = mean_s(m_s)
τ² = max( var_s(m_s) − mean_s(v_s), ε )                    # 层间方差（去噪）
n0_eb = clip( μ(1−μ)/τ² − 1, 0.5, 200 )                    # 借力强度
A = μ·n0_eb;  B = (1−μ)·n0_eb
posterior_s = Beta(A + succ_s, B + fail_s)
```

**决策**：同 A（UCB）。
**复杂度**：`O(K)`/次（重估超参）、空间 `O(K)`。
**冷启动**：`τ²` 大 ⇒ `n0_eb` 小 ⇒ 自动少借力（避免先验独裁）；数据增多 ⇒ `τ²` 收缩 ⇒ 借力增强。
**abstain**：同 A。
**失败模式**：① 层间真差异极大时借力有害（`τ²` 会被噪声掩盖）；② 复本少时超参不稳；③ 非平稳（层分布漂移）需滑窗/遗忘（M2-b）。
**实测**：先验 10× 错配下 181 步收敛（abs-err<0.02），略优于弱先验 199 步、强先验 1500 步未收敛。

---

## ④ 冷启动 + abstain 规则（可执行）

### 4.1 冷启动（无历史）

```
1) 分层：若无历史 r 分布 → 固定边界 [0,0.2,0.4,0.6,0.8,1.0] 切 K=5 层；
        有历史 → 按 r 的分位数切（等频）。
2) 保守先验：μ0[s] = clip( ε + (1−ε)·r_s^γ, p_min, p_max )，默认 ε=1e-3, γ=1, p_min=1e-4, p_max=0.9
        # 完全不可知时退化为常量 μ0=0.1（本实测用此，避免用真值信息）
3) 先验强度：n0 = 2（≈2 个观测即可压过先验，防"先验决定一切"）
4) 探索预算：每层前 N_explore = 20 次强制 PROTECT（ε-greedy ε=0.1 亦可）
        → 保证正值性（保护/非保护两态都出现）+ 标签流
5) 切换判据（先验主导 → 数据主导）：
        n_eff[s] ≥ max(10·n0, 20)  且  区间宽 (p_upper−p_lower) ≤ 0.5·p*
6) 不可判定闸门：若某层 n_eff[s] < 30 或正例数 < 5 → 该层标 [不可判定]，不报校准结论
```

> 本实测契合第 5 步：`n0=2` ⇒ 约 20 个有效样本后数据主导；S1 末期（每层约 80/步 ×30）绝对误差 0.0193。

### 4.2 abstain（第三态）

```
p_upper, p_lower = 后验 1−δ / δ 分位（δ=0.05 ⇒ 中心 90%）
if p_lower > p*:                     PROTECT      # 确信需要
elif p_upper ≤ p*:                   SKIP         # 确信不需要
else:                                ABSTAIN
```

**abstain 阈值由分离度决定**：

```
分离度 ρ = (p_upper − p_lower) / p*
可选收紧：仅当 ρ > ρ_max 且区间跨 p* 时才 abstain；ρ 小且跨 p* 时用 plug-in 均值定夺
```

**abstain 的代价与安全默认（重要）**：

- **minimax 安全默认 = PROTECT**：最坏情况 `skip` 损失 `ΔL`，`protect` 损失 `c`；因 `ΔL>c`，最坏情况最小化选 PROTECT。
- **期望代价默认 = 按 `p_mean` 判**：当 `p ≪ p*` 时，`protect` 的期望代价 `c` 远大于 `skip` 的 `p·ΔL`，此时 abstain→protect 是**浪费**。
- **本实测证据 [实证-合成]**：IPW + UCB（abstain→protect）每步 regret **0.02666**；同一 IPW + plug-in 均值 **0.00499**。⇒ **安全默认与期望最优是两种模式，必须显式配置，不能默认"保守=更好"**。
- **纪律**：abstain **不得被当成 `y=0`**（I-G6）；必须落审计日志，并作为探索/人工审阅信号。

---

## ⑤ 量化表 / 数值示例（生成参数显式）

所有场景：`c=0.1, ΔL=1.0 ⇒ p*=0.1`；K=5；`p_true=[0.001,0.01,0.05,0.15,0.35]`（S1 用 `[0.002,...]`）。**这些是合成常数，不是产品参数**；真实 `p*` 数值区间见 §⑧。

### 场景 1：静态 Bernoulli（全标签）——验证收敛与 regret

参数：30 复本 × 400 步；先验 `μ0=0.1, n0=2`；`δ=0.05`；seed `1000+rep`。

| 指标 | 值 | 等级 |
|---|---|---|
| 样本数 / 估计器更新次数 | 12000 / 12000 | [实证-合成] |
| 分层覆盖 | 5/5；protect 6926 / skip 5074 | [实证-合成] |
| 末期平均绝对误差 | 0.0193 | [实证-合成] |
| 每步期望 regret（Beta-UCB） | 0.011823 | [实证-合成] |
| 基线：全跳过 / 全保护 | 0.059546 / 0.047897 | [实证-合成] |
| ECE（10 桶）/ Brier | 0.00739 / 0.08423 | [实证-合成] |
| 90% 区间覆盖率 | 0.9467；Wilson95 [0.8983, 0.9727]；CP95 [0.8976, 0.9767] | [实证-合成] |

可靠性分桶（`mean_pred → frac_pos`）：
`0.0217→0.0210 (n=17800)`、`0.1484→0.1460 (n=6000)`、`0.2720→0.3319 (n=1600)`、`0.3373→0.3517 (n=4200)`、`0.4423→0.3450 (n=400)`。
⇒ 低端校准良好；高端（p≈0.44）轻微高估（样本少，n=400）。

### 场景 2：删失 / 选择偏差——验证保守先验与探索的必要性

参数：T_log=6000；检测模型 `π(protected)=0.98, π(unprotected,y=1)=0.85, π(unprotected,y=0)=0.06`；logging 策略 `protect iff r>0.55 或 10% 随机探索`；审计 20000 步；在线 10 复本 × 400 步；seed `20261102/99/7000+rep`。

观测规模：被观测 **2943**、被删失 **3057**、受保护 **2725**；审计 20000。
审计估计 `π̂`：protected **0.9793**（真 0.98）、unprotected,y=1 **0.9061**（真 0.85）、unprotected,y=0 **0.0595**（真 0.06）⇒ 审计可恢复检测模型 [实证-合成]。

离线估计（同一份日志）：

| 层 | p_true | p̂_naive | p̂_IPW |
|---|---|---|---|
| s0 | 0.001 | **0.0210** | 0.0050 |
| s1 | 0.010 | **0.0505** | 0.0107 |
| s2 | 0.050 | **0.2100** | 0.0440 |
| s3 | 0.150 | 0.1518 | 0.1518 |
| s4 | 0.350 | 0.3528 | 0.3528 |

| 指标 | naive | IPW | 等级 |
|---|---|---|---|
| 平均绝对偏差 | 0.04502 | **0.00307** | [实证-合成] |
| ECE | 0.06261 | **0.01827** | [实证-合成] |
| Brier | 0.08252 | **0.07604** | [实证-合成] |

在线决策（10 复本均值）：

| 策略 | regret/步 | abstain 总数 | oracle 决策准确率 |
|---|---|---|---|
| naive + UCB | 0.013014 ± 0.003695 | 155.6 | 0.7995 |
| naive + 均值 | 0.006847 ± 0.001923 | 0 | 0.9062 |
| **IPW + UCB** | 0.026659 ± 0.003207 | 217.9 | 0.6438 |
| **IPW + 均值** | **0.004987 ± 0.002644** | 0 | **0.9403** |
| IPW+探索 + UCB | 0.027440 ± 0.002649 | **115.8** | 0.6342 |
| EXP3 + UCB | 0.037507 ± 0.002197 | 0 | 0.5312 |

**读法**：
1. **估计质量**：IPW 全面优于 naive（偏差 15×↓、ECE 3.4×↓）。
2. **决策质量**：plug-in 均值下 IPW 准确率 0.9403 > naive 0.9062、regret 更低 ⇒ **校准质量转化为决策质量**。
3. **保守 UCB 的代价**：IPW 的 `n_eff` 小 ⇒ 区间宽 ⇒ 更多 abstain（217.9）与过度保护 ⇒ UCB 模式 regret 反而高于 naive。**这是"安全 ≠ 期望最优"的直接证据**，不是实现缺陷。
4. **探索必要性**：IPW+探索把 abstain 从 217.9 压到 **115.8**，但早期强制保护抬高短期 cost；探索的收益体现在不确定性收缩，不在本短窗（400 步）regret。
5. **EXP3 在删失下最差**（0.5312）——与"删失打折 bandit 反馈、regret 保证失效"一致。

### 场景 3：先验错配 10×（可选）——验证 Hedge / 分层先验纠偏

参数：5 复本 × 1500 步；先验均值 `[0.02,0.10,0.50,0.90,0.95]`（前 3 层约 10× 高）；强先验 `n0=50`、弱先验 `n0=2`；seed `12000+rep`。

| 方法 | 最终绝对误差 | 收敛步数(abs-err<0.02) | regret/步 |
|---|---|---|---|
| 强错先验 Beta-UCB | 0.05423 | **1500（未收敛）** | 0.012824 |
| 弱错先验 Beta-UCB | 0.00859 | 199.4 | 0.003471 |
| **分层贝叶斯** | **0.00793** | **181.0** | 0.005343 |
| Hedge 聚合 | 0.00870 | 413.6 | 0.006837 |

**读法**：强先验在 1500 步内**无法纠正**（先验权重 50 需 >50 观测才被压过）；分层贝叶斯最快收敛（借力 + 自动降借力）；Hedge 最终也纠正但更慢（每层 ~300 次更新、`η` 保守）。⇒ **先验强度必须弱（n0 小）或用分层借力，否则先验错配 = 长期系统性误判**。

---

## ⑥ 失败模式 / 边界 / 降级

### 6.1 失败模式总表

| # | 失败模式 | 触发条件 | 症状 | 缓解 |
|---|---|---|---|---|
| F1 | 删失偏差未校正 | 只有受保护样本可靠 | `p` 系统性高/低估（本实测 0.045） | IPW + 审计估 π |
| F2 | 无正值性 | 某层从未被保护 / 从未被观测 | 该层不可识别 | 强制探索 N_explore |
| F3 | 先验独裁 | `n0` 过大 | 长时间不收敛（本实测 1500 步） | `n0≤2` 或分层借力 |
| F4 | 过度保守 | `δ` 小 + IPW 方差大 | 长期 abstain/过度保护（regret 0.0267） | 双模式：安全用 UCB、代价用 plug-in |
| F5 | 方差低估 | 忽略 IPW 权重 | 过自信、假绿 | 有效样本量 + 覆盖审计 |
| F6 | 灾难聚集 | 灾难相关/成簇 | Beta-Binomial 低估尾风险 | M2-c 的 overdispersion/簇修正 |
| F7 | 非平稳漂移 | 分布变化 | 旧数据拖累 | M2-b：滑窗/指数遗忘/changepoint |
| F8 | EXP3 退化 | 删失 bandit 反馈稀疏 | regret 最差（0.5312） | 不作默认；仅兜底 |

### 6.2 边界与「降级」

- **未识别**（缺 π、无审计、无探索）⇒ 只能给**部分识别区间**，回落为**保守默认**（高风险即 protect），并标 `[不可判定]`；不得报点估计。
- **层内非同质** ⇒ 加细分层或改用连续特征模型；加细导致样本稀释 ⇒ 回落到粗层 + 保守先验。
- **漏检偏置（MNAR 且 π 不可审计）** ⇒ 不声称可校准；只做敏感性分析（π 区间 → p 区间）。
- **投机层失效** ⇒ 退化为基线（I-G1）：校准器只出建议，不参与正确性；abstain 不得冒充 0/1。

### 6.3 与安全不变量的对接

- 本叶算法**只输出 `suggest_density/abstain` 类建议**，不持有 `promote/set_conf/advance_watermark`（M0 §5）。
- abstain 与被删失样本**不得压低** `conf`、不得推进 watermark（I-G3）。
- 任何 `p` 估计只作用于性能旋钮（是否预打点），不改变正确性输出（I-G2）。

---

## ⑦ 未判定（显式）

| # | 未判定项 | 原因 | 影响 |
|---|---|---|---|
| U1 | 真实 runtime 的检测概率 `π` | 只有合成值；无真实审计 | 可识别性依赖假设 A2 |
| U2 | abstain 默认（minimax vs 期望代价） | 属**价值取舍**，非可由数据裁定 | **待上级裁决** |
| U3 | 非平稳漂移 / changepoint 效果 | 归 M2-b，本叶未测 | 长期 `p` 跟踪未知 |
| U4 | 灾难相关/聚集 | 未建模 overdispersion | 尾风险可能低估 |
| U5 | 跨 runtime 分层贝叶斯迁移 | 仅合成分层 | 借力强度未验证 |
| U6 | `δ` / `ρ_max` 的最优取值 | 未调参 | 影响 abstain 率 |
| U7 | 人类纠正的标签噪声率 | 未测 | 弱正标签权重未定 |

---

## ⑧ 与基线 / 上一轮的冲突或更正

1. **不强推翻 M3**：M3 §2 的 `NB>0` 不等式与本叶 `p*=c/ΔL` 一致；M3 的 `p*=3.1e-4@ΔL=60s`、`S4 p*=59.2>1` 等是 **[样本]**，本叶**不引用为普适常数**（遵 M0 §2）。S4 的 `p*>1` 只是 `c≫ΔL` 的样本特例。
2. **修正「保守总是更好」的隐含倾向**：本实测显示 abstain→protect（minimax）在 `p≪p*` 时**期望代价更高**（0.0267 vs 0.0050）。⇒ 保守是**安全语义**，不是**代价最优语义**；二者须显式配置。这是对 M3 §4.6「只要概率 > 阈值就打点」的一个补充：**阈值比较应作用于 UCB 还是点估计，取决于风险态度**。
3. **修正「只用受保护样本」的朴素做法**：naive 偏差 0.045、ECE 0.063；必须 IPW 或探索 + 审计。
4. **未改 M0 / 数学基础**：本叶不修改任何证据等级或既有锚点；数学基础 §6 的 `U=p·ΔL−c` 被直接沿用。
5. **不与 M1 冲突**：本叶把 `r` 当**分层依据**，不把 `r` 当 `p`（M1 已声明 `r` 是单调风险分）。

---

## ⑨ 证据索引

| 内容 | 路径 / JSON key |
|---|---|
| 本文件 | `test_reports/investigation/cui_spec_generalization_20261102/M2_a.md` |
| 实测脚本 | `.../cui_spec_generalization_20261102/_bench/cal_a.py` |
| 原始 JSON | `.../cui_spec_generalization_20261102/raw/m2_cal/a_bench.json` |
| 场景 1 全部指标 | `a_bench.json → scenario1_static_beta_ucb` |
| 场景 1 可靠性分桶 | `... → scenario1_static_beta_ucb.reliability_bins` |
| 场景 2 离线/在线 | `... → scenario2_censored.offline` / `.online` |
| 场景 2 π 审计 | `... → scenario2_censored.pi_hat_from_audit` |
| 场景 3 方法对比 | `... → scenario3_prior_misspec.methods` |
| 红先证 | `... → red_first.records` |
| 器械自检 | `... → instrument_self_check.checks` |
| 运行元信息 | `... → meta`（status/wall_clock_s/iterations） |

复算命令（PowerShell）：

```powershell
cd D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102\_bench
python cal_a.py
# 关键断言复算
python -c "import json;d=json.load(open('../raw/m2_cal/a_bench.json',encoding='utf-8'));print(d['red_first']['all_red_raised'],d['red_first']['all_green_passed'],d['instrument_self_check']['all_passed'])"
```

---

## ⑩ 独立闭合判据（可机判 checklist）

> 注意：以下为**本叶交付的完整性判据**，通过 ≠ 系统闭合；闭合需 M2 lead / GN-004 / 人类裁决。

```python
import json, os
base = r"D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102"
md   = os.path.join(base, "M2_a.md")
py   = os.path.join(base, "_bench", "cal_a.py")
js   = os.path.join(base, "raw", "m2_cal", "a_bench.json")
d    = json.load(open(js, encoding="utf-8"))

checks = {
  # 1) 三个交付文件存在且 JSON 可解析
  "files_exist": all(os.path.exists(p) for p in (md, py, js)),
  # 2) 算法 ≥2 且正文含伪代码/更新式/复杂度/冷启动/abstain 标记
  "algorithms_ge_2":
      all(k in open(md, encoding="utf-8").read() for k in
          ["算法 A", "算法 B", "算法 C", "复杂度", "冷启动", "abstain"]),
  # 3) 三场景 + 样本>0 + 参数非空
  "three_scenarios": all(k in d for k in
      ["scenario1_static_beta_ucb", "scenario2_censored", "scenario3_prior_misspec"]),
  "samples_positive":
      d["scenario1_static_beta_ucb"]["samples"] > 0 and
      d["scenario2_censored"]["samples"]["logged_observed"] > 0 and
      d["scenario3_prior_misspec"]["samples"] > 0,
  "params_present": all(
      len(d[s]["params"]) > 0 for s in
      ["scenario1_static_beta_ucb", "scenario2_censored", "scenario3_prior_misspec"]),
  # 4) 校准数字齐全
  "calibration_numbers":
      isinstance(d["scenario1_static_beta_ucb"]["ece"], float) and
      isinstance(d["scenario1_static_beta_ucb"]["brier"], float) and
      isinstance(d["scenario1_static_beta_ucb"]["coverage"], float),
  # 5) 覆盖区间
  "coverage_ci":
      len(d["scenario1_static_beta_ucb"]["coverage_wilson95"]) == 2,
  # 6) 红先证 RED>=3 全 AssertionError，GREEN>=3 全通过
  "red_ge_3": d["red_first"]["red_count"] >= 3 and d["red_first"]["all_red_raised"],
  "green_ge_3": d["red_first"]["green_count"] >= 3 and d["red_first"]["all_green_passed"],
  # 7) 器械自检全通过
  "instrument_self_check": d["instrument_self_check"]["all_passed"],
  # 8) 运行完整且 <=240s
  "ran_ok": d["meta"]["status"] == "ok" and d["meta"]["wall_clock_s"] <= 240.0,
  # 9) 写面未越界（见下方白名单核验）
}
assert all(checks.values()), checks
print("M2-a deliverable checks PASS:", checks)
```

**写面白名单核验**（本叶只写 3 条路径）：

```powershell
$allowed = @(
  "test_reports\investigation\cui_spec_generalization_20261102\M2_a.md",
  "test_reports\investigation\cui_spec_generalization_20261102\_bench\cal_a.py",
  "test_reports\investigation\cui_spec_generalization_20261102\raw\m2_cal\a_bench.json"
)
# 人工核对：本叶未写源码/锚点/规则/.trae/documents/public/opencode/.eureka
```

---

## ⑪ 红先证记录（RED / GREEN 逐条）

规则：RED = **反事实断言（故意错，必须 `AssertionError`）**；GREEN = **正向断言（必须通过）**。两跑均落 JSON（`a_bench.json → red_first.records`）。

| # | 名称 | RED 断言（期望 AssertionError） | RED 结果 | GREEN 断言（期望通过） | GREEN 结果 |
|---|---|---|---|---|---|
| P1 | UCB 均匀先验 | `UCB(1,1,0.05) < 0.6`（错：实际≈0.95） | **AssertionError ✅** | `UCB(1,1,0.05) > 0.9` | **通过 ✅** |
| P2 | 200/200 正例后验 | `posterior_mean < 0.9`（错：≈0.995） | **AssertionError ✅** | `posterior_mean > 0.98` | **通过 ✅** |
| P3 | IPW vs naive 偏差 | `bias_naive ≤ bias_ipw`（错：0.045 ≫ 0.003） | **AssertionError ✅** | `bias_ipw < 0.5·bias_naive` | **通过 ✅** |
| P4 | 决策方向 | `dec_high == "skip"`（错：p_upper>p* ⇒ protect） | **AssertionError ✅** | `dec_high == "protect"` | **通过 ✅** |
| P5 | 完美校准 ECE | `ECE(y,y) > 0.01`（错：恒为 0） | **AssertionError ✅** | `ECE(y,y) < 1e-9` | **通过 ✅** |

汇总（机读）：`red_count=5 / green_count=5 / total_pairs=5 / all_red_raised=true / all_green_passed=true`。

**器械自检**（`instrument_self_check.all_passed=true`）逐项：

| 自检项 | 结果 |
|---|---|
| 场景 1 样本数 > 0 | ✅（12000） |
| 场景 1 估计器被调用 > 0 | ✅（12000 次更新） |
| 场景 1 全部分层被触达 | ✅（5/5） |
| 场景 1 两种决策都出现 | ✅（protect 6926 / skip 5074） |
| 场景 2 观测样本 > 0 | ✅（2943） |
| 场景 2 确实发生删失 | ✅（3057 条） |
| 场景 2 审计 > 0 | ✅（20000） |
| 场景 2 全分层被观测 | ✅（5/5） |
| 场景 2 在线各策略均已运行 | ✅ |
| 场景 3 样本 > 0 | ✅（7500） |
| 场景 3 各方法均更新 | ✅（各 7500） |
| 迭代数 > 0 / 未超 deadline | ✅（92000 / 12.864s） |

> 器械自检成立 ⇒ 本次红/绿结论可采信；若任一不成立应判 `当前不可判定`（本文件无此情形）。

---

## ⑫ task_id 回填位（由拉起方 M2 lead 捕获）

| 项 | 值 |
|---|---|
| 叶 ID | M2-a |
| `task_id`（逐字） | **待 M2 lead 从 `task` 工具结果捕获回填**（本叶自身不能看到/写入） |
| 第二落点 | 本文件 `M2_a.md` + `a_bench.json` |
| 状态 | 待回填 |
