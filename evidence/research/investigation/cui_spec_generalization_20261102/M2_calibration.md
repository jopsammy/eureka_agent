> 归属：M2（在线校准与投机策略 lead）
> 证据等级：见 M0_contract §1
> 性质：设计研究 / 受控合成实测，**不构成闭合**
> 上级：GL-SPEC-GEN｜拉起方任务：投机机制泛化轮 · Q4（在线校准）+ 数学要求
> 叶：`M2_a.md`（无标签校准）、`M2_b.md`（漂移/非平稳）、`M2_c.md`（决策论/最优停止）

---

# M2 · 在线校准与鲁棒投机策略（label-free calibration & robust speculation）

## §0 结论（一句话 + 关键数字）

> **`p` 可以在无领域标签下在线估计，但只有在「检测模型可审计 + 正值性（有探索）」下才可识别；机制应分成两层：连续自适应估计器负责跟随 `p`，可审计变点检测器只负责触发保守闸门。决策必须显式区分「安全模式（UCB/minimax）」与「代价模式（后验均值）」，二者不可默认互换。**

| # | 结论 | 关键数字 | 等级 |
|---|---|---|---|
| C1 | 静态 Bernoulli 下 Beta-UCB 可收敛并转化为决策质量 | abs-err **0.0193**；regret **0.01182**（全跳过 0.05955 / 全保护 0.04790）；ECE **0.00739**、Brier **0.08423**；90% 覆盖率 **0.9467**（Wilson95 [0.8983, 0.9727]） | `[实证-合成]` |
| C2 | 无标签观测是**删失/选择偏差**；必须 IPW 或主动探索 | 偏差 naive **0.04502** vs IPW **0.00307**；ECE 0.06261 vs **0.01827**；plug-in 决策准确率 0.9062 vs **0.9403** | `[实证-合成]` |
| C3 | 「保守 = 更好」**不成立**；安全与代价是两种模式 | UCB（abstain→protect）regret **0.02666** vs plug-in 均值 **0.00499**（同一 IPW 后验） | `[实证-合成]` |
| C4 | 强先验会长期绑架估计；弱先验/分层借力可纠偏 | 强错先验 1500 步仍未收敛（abs-err 0.0542）；分层贝叶斯 **181** 步、弱先验 199 步 | `[实证-合成]` |
| C5 | 非平稳下主力是连续自适应估计器，不是「检测器+硬重置」 | EWMA vs 静态 regret：**0.01218 vs 0.03898**（R1）、**0.00153 vs 0.00997**（R3）；硬重置 R1 0.02218（更差）、R3 2.83× | `[实证-合成]` |
| C6 | 检测器阈值必须按**事件率**标定 | 照抄 μ 尺度 ⇒ CUSUM ARL0 **6.7–38** / PH **19–20**（≈每步报警）；标定后 CUSUM h=4 ARL0 **393**、h=8 **4000** | `[实证-合成]` |
| C7 | `p*=c/ΔL` 是「风险中性 · 单次 · 损失可加 · `p` 外生」下的精确阈值 | ΔL=60s、c=18.6ms ⇒ `p*=3.100e-4`；二分根与闭式差 1.1e-15 | `[推导]+假设`；c=`[实证 18.6ms]`；3.1e-4 为**样本口径条件值** |
| C8 | `T*` 闭式在 `1<α<2` 成立；聚集/级联使最优**更短** | 闭式≡数值 rel **5.93e-16**；α 弹性 **+12.38**（α=1.8 时 +297.0）；Hawkes η=0.4 ⇒ ratio **0.5281**；级联 ⇒ ratio **0.3496**、naive 损失低估 **2.00×** | `[推导]+假设` / `[实证-数值]` / `[实证-合成]` |

> **一般性纪律**：本文件的所有机制描述不依赖 eureka 私有阶段/任务域/bash 模式；eureka 数据只作 `[样本]`。`3.1e-4`、`9.59s`、`59.2` 等**不得**写成普适常数。

---

## §1 形式化（单点定义，禁止漂移）

| 符号 | 定义 |
|---|---|
| `a` | 一个动作（tool/API/写操作）；含 `type,input,target,context` |
| `x(a)` | 可观测特征向量 `(E,R,B,O,X,P,C,T)`（M1/§3 定义） |
| `s` | 风险分层（由 `r(a)` 单调映射，或固定边界）；`s` **不是** `p` |
| `y` | 潜在灾难标签：`y=1` 表示该动作导致需回滚的灾难 |
| `O` | 观测指示；`P(O=1|y,s,t)=π(y,s,t)`，`t∈{protected,unprotected}` |
| `c` | 单次投机/保护成本（可确定或带上界） |
| `ΔL` | 投机成功时避免的损失 |
| `p` | 该动作导致灾难的概率（未知、可非平稳） |
| `p*` | 决策阈值 `= c/ΔL`（条件下成立，见 §4） |
| `U` | 风险中性单次期望效用 `= p·ΔL − c` |
| `ABSTAIN` | 第三态：不确定，不冒充 0/1；安全默认或按代价模式定夺 |
| `T` | 打点间隔；`T*` 为最优间隔（§6） |
| `λ, α, x_m, v` | 灾难率、Pareto 尾指数、尺度、单位工作价值（§6） |

**决策规则（统一形态）**：

```
PROTECT ⟺ p_upper > p*        # 安全模式（UCB/minimax 语义）
SKIP    ⟺ p_upper ≤ p* 且 p_lower ≤ p*   # 但有置信度约束，见 §2.4
ABSTAIN ⟺ p_lower ≤ p* < p_upper        # 区间跨阈值
```

> `p_lower/p_upper` 由所选估计器给出（Beta 分位、Wilson、Hedge 专家分歧）。**abstain 不得被当成 `y=0`，不得压低 `conf`，不得推进 watermark（I-G3/I-G6）。**

---

## §2 Q4：无标签在线校准（算法 + 冷启动 + 漂移 + abstain）

### 2.1 无标签信号从哪来（及偏差）

| 信号 | 可观测内容 | 对 `p` 的作用 | 偏差/陷阱 |
|---|---|---|---|
| 回滚是否发生 | protected 动作的回滚事件（`π≈1`） | 可靠正标签 | 只有被保护样本可靠 ⇒ **选择偏差** |
| 损失多少 `ΔL` | 回滚时未保护工作/数据量 | 更新 `p*` 的分母 | 损失重尾，均值不稳；需区间 |
| 成本 `c` | 打点/预取/压缩实测耗时 | 更新 `p*` 的分子 | 负载相关（Δ 6.4→253.7ms） |
| `partial` 事件 | 结果不完整 | **删失**，不是 `y=0` | 当作 0 会系统性低估 |
| `abstain` | 无标签 | 仅作探索预算信号 | 当作负样本会污染后验 |
| 事后审计 | 抽样核对真实结果 | 估检测率 `π`（金标准） | 审计成本；须与 `y` 独立给定 `s` |
| 人类纠正 | 人类回滚/确认 | 弱正标签 | 含"试验性回滚"，非全为灾难 |

**可识别性（关键）**：令 `q_s = π(1)p_s + π(0)(1−p_s)`，则

```
p_s = (q_s − π(0)) / (π(1) − π(0))            (ID-1)
```

成立需三假设：① **正值性/重叠**（每层两种保护态都出现 ⇒ 必须探索）；② **检测模型已知或可审计**；③ **层内同质**。缺任一条只能给**部分识别区间**，不得报点估计。

### 2.2 算法 A：保守 Beta-Binomial + UCB（默认主算法）

```
# 每层 s 独立后验；IPW 权重 w，有效样本量 n_eff
w = 1 if observed_fully else 1/π(y,s,t)
W1[s] += w; W2[s] += w*w; Sy[s] += w*y
p_hat[s] = Sy[s]/W1[s]
n_eff[s] = W1[s]**2 / W2[s]                  # IPW 方差修正
a[s] = μ0[s]*n0 + p_hat[s]*n_eff[s]
b[s] = (1-μ0[s])*n0 + (1-p_hat[s])*n_eff[s]
p_lower = Beta.ppf(δ, a, b);  p_upper = Beta.ppf(1-δ, a, b)
```

- **复杂度**：更新 `O(1)`/观测，空间 `O(K)`；决策 2 次 `Beta.ppf`。
- **适用**：分层同质、`π` 可审计、需要安全边际。
- **失败**：忽略 IPW → 过自信；`δ` 太小 → 长期 abstain；灾难聚集 → 方差低估（§4/§6 修正）。
- **实测**：`δ=0.05, n0=2`，覆盖率 0.9467（名义 0.95），ECE 0.00739。

### 2.3 算法 B：Hedge / EXP3（对抗与先验错配兜底）

```
专家集：E0 强先验、E1 弱先验、E2 乐观、E3 悲观（可加短窗专家）
损失 ℓ_e = (q_e − y)^2 ∈ [0,1]（仅观测到标签时更新）
Hedge：w_e ← w_e·exp(−η·ℓ_e)，η=√(8 ln E / T)
EXP3：P_i=(1−γ)w_i/Σw + γ/E；观测时 w_i ← w_i·exp(η·ℓ_i/(E·P_i))
p_upper ≈ p_agg + 加权标准差 σ_q（专家分歧作不确定性代理）
```

- **复杂度**：Hedge `O(K·E)`/步；EXP3 `O(E)`/步。
- **适用**：Hedge 用于**先验错配纠偏**（全信息）；EXP3 用于**对抗/非平稳兜底**。
- **失败**：专家集不含真模型 → 收敛到"最好的错专家"；删失下 EXP3 反馈稀疏，regret 保证失效（实测准确率 0.5312，最差）。**不作默认。**

### 2.4 算法 C：分层（经验）贝叶斯（跨层借力 / 冷启动）

```
m_s=(succ_s+1)/(n_s+2); v_s=m_s(1−m_s)/(n_s+3)
μ=mean_s(m_s); τ²=max(var_s(m_s)−mean_s(v_s), ε)
n0_eb=clip(μ(1−μ)/τ²−1, 0.5, 200)
A=μ·n0_eb; B=(1−μ)·n0_eb
posterior_s = Beta(A+succ_s, B+fail_s)
```

- **自动防独裁**：层间差异大 ⇒ `τ²` 大 ⇒ `n0_eb` 小 ⇒ 少借力；样本增多 ⇒ 借力增强。
- **实测**：先验 10× 错配下 **181 步**收敛（<弱先验 199 步 < 强先验 1500 步未收敛）。
- **失败**：层间真差异大到被噪声掩盖；复本少时超参不稳；非平稳需接 §3。

### 2.5 冷启动（无历史）——可执行规则

```
1) 分层：无历史 → 固定边界 [0,.2,.4,.6,.8,1.0] 切 K=5；有历史 → r 的等频分位
2) 保守先验：μ0[s]=clip(ε+(1−ε)·r_s^γ, 1e-4, 0.9)，默认 ε=1e-3, γ=1；
   完全不可知 → 退化常量 μ0=0.1
3) 先验强度：n0=2（约 2 个观测即可压过先验，防「先验决定一切」）
4) 探索：每层前 N_explore=20 次强制 PROTECT（或 ε-greedy ε=0.1）→ 保证正值性
5) 切换（先验→数据主导）：n_eff[s] ≥ max(10·n0, 20) 且 区间宽 ≤ 0.5·p*
6) 不可判定闸门：n_eff[s] < 30 或 正例数 < 5 → 该层标 [不可判定]，不报校准结论
```

> **先验强度的实测边界**：`n0=50` 在 1500 步内压不过（先验独裁）；`n0=2` 约 20 步后数据主导。⇒ 冷启动默认 `n0=2`，而非"越保守越安全"。

### 2.6 abstain（第三态）与两种默认

```
if p_lower > p*:    PROTECT
elif p_upper <= p*: SKIP
else:               ABSTAIN
分离度 ρ = (p_upper − p_lower)/p*；ρ 大且跨阈值 ⇒ 确实不确定；ρ 小 ⇒ 可用 p_mean 定夺
```

- **安全模式（minimax）**：abstain → PROTECT。最坏情况：skip 损失 `ΔL`，protect 损失 `c`，因 `ΔL>c`，最坏最小化选 PROTECT。
- **代价模式（期望）**：abstain → 按 `p_mean` 判。`p≪p*` 时 protect 的期望代价 `c` 远大于 `p·ΔL`。
- **实测代价差**：UCB（safe）regret **0.02666** vs plug-in **0.00499**。⇒ **模式必须显式配置**，不得默认"保守=更好"。

### 2.7 校准质量评估

| 指标 | 用法 | 小样本纪律 |
|---|---|---|
| 可靠性图 + ECE | 10 桶比较 `mean_pred` vs `frac_pos` | 每桶 n<30 ⇒ 不报该桶 |
| Brier | 综合评分 | 同上 |
| 覆盖率 + CI | 名义 90/95% 区间实际覆盖；Wilson / Clopper-Pearson | `n_eff<30` 或正例<5 ⇒ `[不可判定]` |
| 分离度 ρ | abstain 是否过频 | ρ 长期过大 ⇒ 加样本/放宽 δ/降先验 |

---

## §3 漂移检测与非平稳策略（M2-b）

### 3.1 五个检测器（伪代码/参数/复杂度摘要）

| 检测器 | 更新式（要点） | 参数（按事件率标定） | 复杂度 | 适用/边界 |
|---|---|---|---|---|
| 滑窗 | `|mean(cur)−mean(prev)|>h`，报警重置 | `n∈[30,100]`, `h∈[0.10,0.14]` | `O(1)`/样本（环形缓冲） | 比例阶跃；`n·p0<5` 失效 |
| EWMA | `s←γs+(1−γ)x`；`|s−p_ref|>L·σ_s` | `γ∈[0.90,0.99]`, `L∈[4,5]` | `O(1)`/样本 | 阶跃+缓变；有可测下限 `L·σ_s` |
| CUSUM | `Sp=max(0,Sp+x−p_ref−k)`；`Sm` 镜像 | `k≈(0.1–0.3)p0`, `h∈[4,8]` | `O(1)`/样本 | 持续双向偏移；**效率前沿** |
| Page-Hinkley | `m+=x−p_ref−δ`；`m−min(m)>λ` | `δ≈0.2p0`, `λ∈[3,6]` | `O(1)`/样本 | 单侧；镜像对 ≡ CUSUM |
| ADWIN（简化） | 桶压缩 + Hoeffding 切分 | `δ∈[0.002,0.01]` | `O(M log W)` | 无先验；小比例漂移迟钝 |

> **硬教训（实测）**：`h/λ` 必须与**单个事件跳变（≈1）**同量级，`k/δ` 取 `0.1–0.3·p0`。照抄 Gaussian 的 `h=0.3–0.6` ⇒ ARL0 6.7–38（每步报警）。

### 3.2 延迟 vs 误报（`p0=0.05`，40 次/格）

| 检测器 | 参数 | ARL0 | 中幅 0.05→0.12 延迟 | 大幅 0.05→0.30 延迟 | 向下 0.05→0.01 |
|---|---|---:|---:|---:|---:|
| 滑窗 | n=30,h=0.12 | 316 | 48 | 13 | 300（5/40 检出） |
| EWMA | γ=0.90,L=4 | 960 | 71 | 12 | 0/40（低于可测下限） |
| CUSUM | k=0.01,h=4 | 393 | 47 | 13 | 86 |
| CUSUM | k=0.01,h=8 | 4000 | 105 | 28 | 205 |
| PH 单侧上 | δ=0.01,λ=3 | 329 | 39 | 9 | N/A |
| ADWIN | δ=0.002 | >24000 | 629 | 60 | 919（6/40） |

> 延迟↓ ⇒ 误报↑ 在每个族内部单调。**CUSUM 是效率前沿**（同等 ARL0 延迟最低）。ADWIN 换的是"无先验"，不是灵敏度。

### 3.3 漂移后动作（与 M2-a 联动）

```
报警 t_a，旧后验 Beta(a,b)：
(1) 软降权：succ←κ·succ, fail←κ·fail，κ=0.2（不清零）     [实证-合成：优于硬重置 10%]
(2) 区间加宽：δ_eff=min(0.40, δ·2^k)，k=最近 200 步报警数  [设计]
(3) 保守化：W_c=40 步内用 p_upper 判据，到期回 p_mean      [实证-合成]
(4) 再探索：报警后该层强制 N_explore=5 次 PROTECT           [设计]
(5) 健康度：报警率 λ̂>1/50 ⇒ 停用检测器、回落 EWMA、标 [不可判定]
```

**实测**：同一 878 次报警流，UCB 闸额外代价 **13.9** vs 一律 PROTECT **112.6**（8×）；软降权 vs 硬重置 regret **0.01995 vs 0.02218**。

### 3.4 非平稳 regret（概念性，不伪造定理）

- 变分预算 `V_T = Σ|p_t − p_{t−1}|`。
- 文献形态（非本叶定理）：`O(√(K·T·(1+V_T)))`（滑窗/重启类）、`O((K·V_T)^{1/3}T^{2/3})`；假设完整反馈、`V_T` 已知/可估、比较器为每段事后最优。
- **本场景反馈删失（π<1）⇒ 上述界不能直接套用**；`V_T` 只作参数选择的量纲（`ρ≈V_T/T`），**不作性能承诺**。`V_T` 无界时任何估计器都可能线性 regret（无免费午餐）。

### 3.5 regime-switching 实验结论

| 漂移形态 | 占优方法 | 何时 abstain |
|---|---|---|
| 大幅阶跃跨阈值 | **EWMA（连续）> 滑窗 > 软降权 CUSUM** | 报警后 40 步用 UCB 闸 |
| 小幅阶跃贴阈值（`|Δp|≈0.04`） | 无需检测器；EWMA/滑窗仅小幅领先（绝对差 0.0022） | **优先 ABSTAIN**（判据本就模糊） |
| 缓变 ramp（无变点） | **EWMA**；ADWIN 次之；**禁硬重置型** | 不触发报警语义 |
| 检测器失效（ARL<50/恒不报警） | 回落 EWMA + `[不可判定]` | 强制 abstain |

> **D1 更正**：非平稳 ≠ 必须用检测器。R1：EWMA 0.01218 < 软降权 CUSUM 0.01995 < 硬重置 0.02218 < 静态 0.03898；R3：EWMA 0.00153 vs 硬重置 0.00433（2.83×，545 次误报）。**检测器只提供可审计变点事件。**

---

## §4 `p* = c/ΔL`：推导、适用条件、失效条件

### 4.1 推导

```
E[U] = p·ΔL − c
E[U] > 0  ⟺  p·ΔL > c  ⟺  p > c/ΔL  (ΔL>0)
⇒ p* := c/ΔL
```

`p = p*` 无差异；`PROTECT ⟺ p > p*`。二分根与闭式最大绝对误差 **1.08e-15**（M2-c，`[实证-数值]`）。

### 4.2 适用条件（缺一即退化为近似）

1. **风险中性**：效用对损失线性。
2. **单次决策**：无跨期耦合；本次保护不改变后续 `p`。
3. **损失可加**：无饱和、无上界交互。
4. **`p` 与动作独立**：无安防悖论/行为反馈。
5. **成本确定性**：`c` 已知且与负载无关（Δ 大时 18.6→253.7ms，需重估）。
6. **`ΔL` 可估计**：至少给量级；重尾下点估计不可靠。

### 4.3 失效条件与替代

| # | 失效 | 为什么 `p*` 失效 | 替代 |
|---|---|---|---|
| F1 | 非线性效用/灾难不可承受 | 期望掩盖破产风险 | `CVaR` / 破产约束 |
| F2 | 重复相关决策 | 忽略跨期耦合 | MDP / `T*` 最优停止 |
| F3 | 损失不可加/级联 | `p·ΔL` 低估尾部 | 聚集修正（§6.4） |
| F4 | `p` 依赖动作（安防悖论） | `p` 非外生 | 因果模型 / `p(a)` |
| F5 | `ΔL` 不确定（重尾） | 均值低估极端损失 | 分布鲁棒 / 最坏 `ΔL` |
| F6 | 成本非确定（负载相关） | `c` 从 6.4ms 变到 253.7ms | 上界 `c_max` / 机会约束 |
| F7 | 外部性/第三受害方 | 损失不由决策者承担 | 社会成本入账 / 治理闸门 |
| F8 | 聚集/自激到达 | iid Bernoulli 破损 | Hawkes `λ_eff=λ/(1−η)`；更短 `T*` |

### 4.4 阈值表（条件示例，非普适常数）

`c=18.6ms`（`[实证]`，M3_b），`v=1`：

| `ΔL` (s) | 1 | 10 | **60** | 300 | 3600 |
|---|---:|---:|---:|---:|---:|
| `p*` | 1.86e-2 | 1.86e-3 | **3.10e-4** | 6.20e-5 | 5.17e-6 |

> `3.10e-4` 只对 `c=18.6ms, ΔL=60s` 成立；**不得写成普适常数**。

---

## §5 未知 `p` 的鲁棒决策（三种准则 + 保守默认 + 探索）

### 5.1 可执行决策函数

```
def decide(k, n, c, dL, criterion, prior=(1,1), z=1.645):
    pstar = c/dL
    if criterion == "minimax":           # 最坏 p=1
        return c < dL
    if criterion == "ucb":               # Wilson 单侧上界
        phat = k/n
        denom = 1 + z*z/n
        centre = (phat + z*z/(2*n))/denom
        half = z*sqrt(phat*(1-phat)/n + z*z/(4*n*n))/denom
        return min(1.0, centre+half) > pstar
    if criterion == "bayes":             # 后验均值
        a = prior[0]+k; b = prior[1]+(n-k)
        return a/(a+b) > pstar
```

> UCB 与 M2-a 的 Beta `p_upper` 同构（Wilson vs Beta 分位，可互换）。

### 5.2 三准则对比（`[实证-合成]`，n=5000/层，200 复本）

**场景 A：`ΔL=60s ⇒ p*=3.10e-4`**（oracle 成本 0.0154）

| 准则 | 期望成本 | regret | 误判率 | 漏保护率 |
|---|---:|---:|---:|---:|
| minimax | 0.018600 | 0.003200 | 0.333 | 0 |
| UCB(Wilson95) | 0.018600 | 0.003200 | 0.333 | 0 |
| Bayes(Beta(1,1)) | 0.017225 | 0.001825 | 0.199 | 0.036 |
| Bayes(乐观先验) | **0.016480** | **0.001080** | 0.128 | **0.109** |

**场景 B：`ΔL=10s ⇒ p*=1.86e-3`**（oracle 0.009033）

| 准则 | 期望成本 | regret | 误判率 |
|---|---:|---:|---:|
| minimax | 0.018600 | 0.009567 | 0.667 |
| UCB | 0.010008 | 0.000975 | 0.105 |
| **Bayes(Beta(1,1))** | **0.009136** | **0.000103** | 0.012 |

**两条诚实结论**：
1. **`p* ≪ 1/n` 时 UCB 退化为 minimax**（场景 A 中即使零观测，Wilson 上界 ≈5.8e-4 > p*）。不是 bug，是稀疏数据下保守上界的代价；应视为"无区分力 ⇒ abstain"。
2. **乐观先验期望成本最低 ≠ 可用**：漏保护率 0.109 vs 正确先验 0.036。省的是对低危层的过保护，付的是对高危层的漏保护。

### 5.3 选择建议

| 场景 | 用哪个 | 理由 |
|---|---|---|
| 灾难不可承受 / 只求不炸 | **minimax** | 不依赖 `p` 可靠性；代价是常态过保护 |
| `p` 稀疏、需安全边际、无先验 | **UCB** | 有限样本保守上界；注意 `p*≪1/n` 退化 |
| 有可校准先验、目标期望成本 | **Bayes 后验均值** | 先验正确时最优；先验错则差（U 形） |
| 冷启动 `n` 小 | **弱先验 + abstain** | 强先验会漏高危层 |

### 5.4 「保守默认 + 探索」可执行算法与停止条件

```
输入：分层 s；成本 c；损失 ΔL；检测模型 π（可审计）；模式 mode∈{safe,cost}
1) 冷启动：μ0[s], n0=2；前 N_explore=20 次强制 PROTECT
2) 每次观测：按 §2.2 更新后验（IPW + n_eff）
3) 每步决策：
     safe:  p_upper > p* → PROTECT；p_upper ≤ p* → SKIP 需 p_lower 也支持；否则 ABSTAIN→PROTECT
     cost:  p_mean  > p* → PROTECT；否则 SKIP；ABSTAIN 按 p_mean
4) 漂移：按 §3.3 软降权 + δ_eff 加宽 + W_c=40 UCB 闸
5) 停止条件（从探索转利用）：
     n_eff[s] ≥ max(10·n0, 20) 且 区间宽 ≤ 0.5·p* 且 检测器健康
   ；不满足则维持保守/abstain，不回退为硬判
6) 不可判定：n_eff<30 或 正例<5 → [不可判定]，不报点估计
```

---

## §6 最优打点 `T*`：假设、失效、敏感性、聚集修正

### 6.1 闭式与假设

```
J(T) = c/T + λ·v·E[min(W,T)]
E[min(W,T)] = x_m·[α − (x_m/T)^(α−1)]/(α−1),  T ≥ x_m
⇒ T* = [ c / (λ·v·x_m^α) ]^(1/(2−α))
```

**假设（缺一失效）**：`W~Pareto(x_m,α)` iid；Poisson 到达率 `λ`；`1<α<2`；`x_m>0`；损失为截断 `E[min(W,T)]`；`v` 单位工作价值；`c` 确定；内部解 `T*≥x_m`。

### 6.2 闭式 ≡ 数值（`[实证-数值]`）

| 场景 | 闭式 (s) | 数值最小 (s) | 导数根 (s) | rel err |
|---|---:|---:|---:|---:|
| α=1.2, λ=M41.2min `[样本]` | 957.963242 | 957.963174 | 957.963242 | **5.93e-16** |
| α=1.2, λ=M1d `[样本]` | 81399.801413 | 81399.793377 | 81399.801413 | 3.58e-16 |
| α=1.5, λ=M41.2min `[样本]` | 135330.020278 | 135329.886433 | 135330.020278 | 4.30e-16 |

> **方法学**：α→2 附近目标极平坦，黄金分割 argmin 条件数差（α=1.5 时 rel 9.9e-7）；必须用导数根交叉验证，否则会误判"闭式≠数值"。

### 6.3 失效条件与敏感性

| # | 失效 | 行为 |
|---|---|---|
| F1 | `α≥2` | 无内部极小；`J` 单调 ⇒ 边界解：尽量少打 |
| F2 | `α≤1` | `E[W]` 发散，模型无定义 |
| F3 | 到达非独立（聚集/自激） | 用 `λ_eff`（§6.4） |
| F4 | 非 Pareto 尾 | 经验分布 + MC 重优化 |
| F5 | `(x_m,α)` 未独立拟合 | 只承诺量级 |
| F6 | `v` 未标定 | 弹性 `−1/(2−α)`；α=1.8 ⇒ −5 |
| F7 | `T*<x_m` | 内部解不成立，并入边界 |

弹性（α=1.2，解析≡数值 rel≤1.1e-10）：`c +1.25 / λ −1.25 / v −1.25 / x_m −1.50 / α +12.38`。
**最致命排序：α > x_m > v > λ > c**；α=1.8 时 α 弹性 +297.0、`v` 100× 可放大 1e10×。⇒ **只承诺量级与序，不承诺绝对秒数。**

### 6.4 灾难相关/聚集的修正方向（非新定理，给方向 + 可检验推论）

| # | 假设 | 方向 | 可检验推论（机判反证） |
|---|---|---|---|
| **TI-1** | 次临界 Hawkes，分支比 `η∈[0,1)`，`λ_eff=λ/(1−η)` | `T*_clustered/T*_indep=(1−η)^e<1` | 估 `η`；若 `η_hat>0` 显著，则 ratio 必须 <1；观测 ratio≥1 即反证。实测 η=0.4 ⇒ **0.5281** `[推导]+[实证-合成]` |
| **TI-2** | 固定窗计数对 Poisson 过散（Fano>1） | 拒绝 Poisson；聚集 ⇒ 有效灾率更高 ⇒ 更短 `T*` | 实测各窗 Fano；CI 含 1 ⇒ 否定该窗尺度聚集。合成 Fano：0.999/1.505/2.334/4.036（η=0/0.2/0.4/0.6）`[实证-合成]` |
| **TI-3** | 簇内损失正相关（一次灾难触发级联） | 独立拟合的 `E[min]` 低估 ⇒ 重优化后 `T*_cascade<T*_naive` | 级联感知重估；若 ratio≥1 即反证。合成 ⇒ **0.3496**、naive 损失低估 **2.00×** `[实证-合成]` |

> 三条都是**方向性 + 可机判反证条件**，不是新定理；数值来自声明参数生成器，不代表真实语料。

---

## §7 泛化风险清单与缓解（概念性，不伪造定理）

| 风险 | 方向（在假设成立时） | 缓解 |
|---|---|---|
| **分布漂移** | 样本内校准在样本外变陈旧，`p*` 判据偏松/偏紧 | 变点/滑窗/指数遗忘 + 保守裕度（§3） |
| **选择偏差（删失）** | 只在 PROTECT/回滚后观测标签，`p` 被 `π` 污染 | IPW（审计 `π`）+ 主动探索保证正值性 |
| **幸存者偏差** | 只记录"被成功恢复"的事故 ⇒ `p` 低估 | 审计未保护事故 / 负样本通道采样 |
| **协变量偏移** | 新工具/新领域落在校准支撑集外 ⇒ 外推不可信 | 分层校准 + OOD abstain + 保守上界 |
| **先验错配（冷启动）** | 强先验偏离真值尺度 ⇒ 漏保护高危层（regret 0.187） | 弱先验 + abstain；`n` 足够前不硬判 |
| **尾部不可辨识** | `α` 由单点反解而非独立拟合 ⇒ `T*` 外推极敏感 | 报告区间而非单点；跨语料复核 |

> **不声称样本外保证**；以上均为"假设 X 成立时风险方向为 Y"。

---

## §8 失败模式总表（跨叶）

| # | 失败模式 | 症状（实测/来源） | 缓解 |
|---|---|---|---|
| F1 | 删失偏差未校正 | 偏差 0.045（vs IPW 0.003） | IPW + 审计 `π` |
| F2 | 无正值性 | 某层不可识别 | N_explore 强制探索 |
| F3 | 先验独裁 | 1500 步未收敛 | `n0≤2` / 分层借力 |
| F4 | 过度保守 | UCB regret 0.0267 vs plug-in 0.0050 | 显式 mode 切换；abstain 分离度闸门 |
| F5 | 方差低估 | 忽略 IPW → 过自信 | `n_eff` + 覆盖审计 |
| F6 | 灾难聚集 | Beta-Binomial 低估尾险 | §6.4 TI-1/2/3；负二项/overdispersion |
| F7 | 检测器参数错量纲 | ARL0 6.7–38 | 按事件率标定；上线前测 ARL0 |
| F8 | 硬重置在缓变下报警风暴 | R3 545 次误报、2.83× | 软降权 κ=0.2 / 禁重置型 |
| F9 | 「无报警=平稳」误读 | ARL0 只是假报均值 | 无报警不构成平稳证据 |
| F10 | UCB 在 `p*≪1/n` 退化 | 与 minimax 同 cost | 视为无区分力 ⇒ abstain |
| F11 | `p*` 用于不可承受灾难 | 期望掩盖破产 | CVaR / 机会约束 / 人类闸门 |
| F12 | 用样本 `p*` 当普适常数 | 换场景即错 | 每次在线重估 `c, ΔL` |

---

## §9 未判定（Top 5，按影响排序）

1. **真实灾率 `λ`/MTBF**：无可靠锚（B23 只给回滚下界，B24 只说明成簇）；`T*` 只承诺量级。`[不可判定]`
2. **检测率 `π`**：无真实 runtime 审计；ID-1 的可识别性依赖假设（合成 π 仅演示）。`[不可判定]`
3. **`(x_m, α)` 独立拟合 / `v` 标定**：当前由单点反解；`v∈[0.01,1]` 使 `T*` 变 316×~1e10×。`[不可判定]`
4. **漂移 × 删失的复合偏差**：M2-b 未建模；漂移后观测更稀疏可能低估延迟。`[不可判定]`
5. **真实灾难是否 Hawkes 聚集/级联幅度**：TI-1/2/3 只给方向与判据，未在真实语料估 `η/Fano/q`。`[不可判定]`

> 另：`κ`（软降权）最优值、多层多重检验族错误率、Hedge 漂移实测、决策 regret 最优 `n_eff` 均未测（见叶 §⑧）。

---

## §10 与基线/上一轮的冲突或更正（跨叶汇总）

| # | 对象 | 原口径 | 本层口径 | 等级 |
|---|---|---|---|---|
| M2-1 | 「保守总是更好」 | 隐含倾向 | **否**：UCB safe regret 0.0267 vs plug-in 0.0050；须显式 mode | `[实证-合成]` |
| M2-2 | 「只用受保护样本估 p」 | 朴素做法 | **否**：naive 偏差 0.045、ECE 0.063；须 IPW + 探索 + 审计 | `[实证-合成]` |
| M2-3 | 「非平稳 ⇒ 需检测器+重置」 | 直觉 | **否**：EWMA 优于硬重置（R1/R3）；检测器只给可审计变点 | `[实证-合成]` |
| M2-4 | 「CUSUM 与 PH 是两个方法」 | 并列比较 | **镜像双侧 PH ≡ 双侧 CUSUM**（差 1.8e-13）；只有单/双侧或参考更新策略不同才有意义 | `[实证-合成]` |
| M2-5 | 经典默认阈值 `L=3,h=0.3–0.6` | 通用默认 | 对稀有 Bernoulli 事件量纲错；必须按 `p0` 标定 | `[实证-合成]` |
| M2-6 | 「UCB 总优于 minimax」 | 直觉 | **否**：`p*≪1/n` 时同 cost、同保护率 | `[实证-合成]` |
| M2-7 | 「乐观先验成本最低 ⇒ 可用」 | 风险中性读法 | **否**：漏保护率 0.109 vs 0.036 | `[实证-合成]` |
| M2-8 | M3_b `T*` 闭式 | 已更正 v0 笔误 | **独立复算确认**；闭式≡数值 rel 5.9e-16 | `[实证-数值]` |
| M2-9 | `p*=3.1e-4` / `T*=9.59s` / `59.2` | 易误读为结论 | 均为**条件/样本值**，不得作普适常数 | `[推导]+[样本]` |
| M2-10 | M2-a F7「漂移转 M2-b」 | 分工 | 已闭环并**反驳**「检测器替代估计器」的隐含前提 | `[实证-合成]` |

---

## §11 人类裁决点（≤3，返回闸门包给 GL-SPEC-GEN）

1. **模式裁决（安全 vs 代价）**：abstain 的默认动作取 **minimax（PROTECT，安全但期望成本高）** 还是 **plug-in 均值（代价最优但可能漏保护）**？本层证据显示二者不可兼得（0.0267 vs 0.0050）；建议：**默认为 safe 模式，按置信分区/动作类别可配置切 cost 模式**。
2. **风险态度裁决**：当灾难"不可承受"（破产/合规/不可逆外部性）时，是否**一律放弃 `p*` 改 CVaR/机会约束**？需要人类定义"不可承受"的判据与上限。
3. **采集预算裁决**：无标签校准的可识别性依赖**审计/探索**（`N_explore=20`、审计抽样率、检测率 `π` 估计）。是否接受该采集开销作为常驻成本？若否，则只能在部分识别区间上保守运行（更多 abstain）。

---

## §12 task_id 台账（逐字，由本 lead 从 task 工具结果捕获）

| 层 | 角色 | `task_id`（逐字） | 第二落点 | 状态 |
|---|---|---|---|---|
| M2-a | 叶 | `ses_e62e234bdffeyx0lzdybAUcYT7` | `M2_a.md` + `raw/m2_cal/a_bench.json` | 已回（RED 5/5，GREEN 5/5） |
| M2-b | 叶 | `ses_e62dd242cffe6lJbZiEoCvUDhI` | `M2_b.md` + `raw/m2_cal/b_bench.json` | 已回（RED 6/6，GREEN 6/6） |
| M2-c | 叶 | `ses_e62cb9402ffeu1Pe9zfbZguUVO` | `M2_c.md` + `raw/m2_cal/c_bench.json` | 已回（RED 8/8，GREEN 8/8） |
| M2 | lead | —（本线程，非 subagent） | `M2_calibration.md` | 收敛稿，不宣称闭合 |

> 三叶均未自报身份（正确）；task_id 均由本 lead 从 `task` 工具返回结果逐字捕获。

---

## §13 叶独立闭合判据（可机判）+ lead 复核结果

### 13.1 三叶合并机判脚本

```python
import json, os
base = r"D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102"
raw  = os.path.join(base, "raw", "m2_cal")
A = json.load(open(os.path.join(raw, "a_bench.json"), encoding="utf-8"))
B = json.load(open(os.path.join(raw, "b_bench.json"), encoding="utf-8"))
C = json.load(open(os.path.join(raw, "c_bench.json"), encoding="utf-8"))

checks = {}
# --- 文件存在 ---
checks["files_exist"] = all(os.path.exists(os.path.join(base, f)) for f in
    ["M2_a.md", "M2_b.md", "M2_c.md", "M2_calibration.md",
     "_bench/cal_a.py", "_bench/drift_b.py", "_bench/decision_c.py",
     "raw/m2_cal/a_bench.json", "raw/m2_cal/b_bench.json", "raw/m2_cal/c_bench.json"])
# --- M2-a ---
checks["a_algorithms_ge_2"] = A["red_first"]["red_count"] >= 3 and A["red_first"]["green_count"] >= 3
checks["a_three_scenarios"] = all(k in A for k in
    ["scenario1_static_beta_ucb", "scenario2_censored", "scenario3_prior_misspec"])
checks["a_samples_positive"] = (A["scenario1_static_beta_ucb"]["samples"] > 0 and
    A["scenario2_censored"]["samples"]["logged_observed"] > 0 and
    A["scenario3_prior_misspec"]["samples"] > 0)
checks["a_calibration_numbers"] = all(isinstance(A["scenario1_static_beta_ucb"][k], float)
    for k in ("ece", "brier", "coverage"))
checks["a_coverage_ci"] = len(A["scenario1_static_beta_ucb"]["coverage_wilson95"]) == 2
checks["a_redgreen"] = (A["red_first"]["all_red_raised"] and A["red_first"]["all_green_passed"]
    and A["red_first"]["red_count"] >= 3 and A["red_first"]["green_count"] >= 3)
checks["a_selfcheck"] = A["instrument_self_check"]["all_passed"]
checks["a_ran_ok"] = A["meta"]["status"] == "ok" and A["meta"]["wall_clock_s"] <= 240.0
# --- M2-b ---
checks["b_detectors_ge_4"] = len(B["detector_definitions"]) >= 4
checks["b_detector_fields"] = all(("update" in v and "complexity" in v and "drift_type" in v)
    for v in B["detector_definitions"].values())
checks["b_tradeoff_rows"] = len(B["delay_false_alarm_tradeoff"]["rows"]) >= 8
checks["b_switches_positive"] = B["instrument_self_check"]["numbers"]["regime_switches_total"] > 0
checks["b_methods_complete"] = all(
    all(k in v for k in ("mean_abs_err", "regret_per_step", "detected", "false_alarms", "alarms_total"))
    for sc in B["regime_experiments"]["scenarios"] for v in sc["per_method"].values())
checks["b_redgreen"] = (B["red_first"]["all_red_raised"] and B["red_first"]["all_green_passed"]
    and B["red_first"]["red_count"] >= 3 and B["red_first"]["green_count"] >= 3)
checks["b_selfcheck"] = B["instrument_self_check"]["all_passed"]
checks["b_ran_ok"] = (B["meta"]["status"] == "ok" and B["meta"]["wall_clock_s"] <= 240.0
    and B["meta"]["no_subprocess"] is True)
# --- M2-c ---
checks["c_pstar_complete"] = (len(C["p_star"]["applicability_conditions"]) >= 5
    and len(C["p_star"]["failure_conditions"]) >= 6 and bool(C["p_star"]["derivation"]))
checks["c_robust_criteria_ge_3"] = (len(C["robust_decision"]["criteria_definitions"]) >= 3
    and len(C["robust_decision"]["scenarios"]) >= 2)
checks["c_tstar_rel"] = max(abs(r["rel_err"]) for r in
    C["t_star"]["validation_closed_vs_numeric"]) < 1e-6
checks["c_sensitivity_ge_4"] = len(C["t_star"]["sensitivity"]) >= 4
checks["c_testable_ge_3"] = len(C["aggregation"]["testable_inferences"]) >= 3
checks["c_redgreen"] = (C["self_check"]["red_all_raise"] and C["self_check"]["green_all_pass"]
    and C["self_check"]["red_count"] >= 4 and C["self_check"]["green_count"] >= 4)
checks["c_selfcheck"] = (C["self_check"]["n_samples_gt_0"]
    and C["self_check"]["numeric_optimisation_executed"] and C["self_check"]["literal_all_hit"])
checks["c_ran_ok"] = C["status"] == "ok" and C["wall_clock_s"] <= 240.0

assert all(checks.values()), {k: v for k, v in checks.items() if not v}
print("M2 deliverable checks PASS:", sum(checks.values()), "/", len(checks))
```

### 13.2 lead 复核结果（亲跑复算）

| 脚本 | 墙钟 | RED | GREEN | 自检 |
|---|---:|---|---|---|
| `cal_a.py` | 15.79s（叶报 12.86s） | 5/5 AssertionError | 5/5 | 全通过 |
| `drift_b.py` | 123.24s（叶报 123.44s） | 6/6 AssertionError | 6/6 | 全通过 |
| `decision_c.py` | 2.69s（叶报 2.59s） | 8/8 AssertionError | 8/8 | 全通过 |

> lead 亲跑复现关键数字：`p*(ΔL=60)=3.10e-4`、`T*(α=1.2,crisis)=957.963242s rel 5.934e-16`、Hawkes η=0.4 ratio 0.528067、cascade ratio 0.349593。**未采信叶自报，均亲跑核对。**

---

## §14 红先证与器械自检（汇总）

| 叶 | RED（必须 AssertionError） | GREEN | 器械自检 |
|---|---|---|---|
| M2-a | 5/5：UCB 先验、200/200 后验、IPW 偏差、决策方向、完美校准 ECE | 5/5 | 样本 12000/2943/7500，估计器更新 12000，5/5 分层触达，两种决策均出现 |
| M2-b | 6/6：CUSUM 检出、滑窗跟随、自适应优于静态、误报单调、PH 累积、EWMA 跟随 | 6/6 | 标定 6.87M 样本、regime 156k、检测器调用 5.28M、切换 485 次 |
| M2-c | 8/8：p* 错式、U 符号、T* 闭式≠数值、α=2.5 内部极小、聚集拉长、minimax<Bayes、强先验 regret<弱、级联拉长 | 8/8 | 样本 7.5M、迭代 1475、E[min] 6/6 在 5SE、字面信号 4/4 |

> 三叶器械自检均成立 ⇒ 红/绿结论可采信。**任何一条不成立应判 `当前不可判定`（无此情形）。**

---

## §15 证据索引与复算

| 内容 | 路径 / JSON key |
|---|---|
| 本文件 | `test_reports/investigation/cui_spec_generalization_20261102/M2_calibration.md` |
| M2-a | `M2_a.md`；`_bench/cal_a.py`；`raw/m2_cal/a_bench.json`（`scenario1_static_beta_ucb` / `scenario2_censored.offline|online` / `scenario3_prior_misspec.methods` / `red_first` / `instrument_self_check` / `meta`） |
| M2-b | `M2_b.md`；`_bench/drift_b.py`；`raw/m2_cal/b_bench.json`（`detector_definitions` / `detector_calibration.*` / `delay_false_alarm_tradeoff` / `regime_experiments.scenarios` / `detector_identity_check` / `red_first` / `instrument_self_check` / `meta`） |
| M2-c | `M2_c.md`；`_bench/decision_c.py`；`raw/m2_cal/c_bench.json`（`p_star` / `t_star` / `robust_decision` / `prior_sensitivity` / `aggregation` / `self_check` / `redgreen` / `status`） |
| 组级契约 | `M0_contract.md` |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 数学基础 | `.trae/documents/20261102_模块0_崔判官系统数学基础.md` §五/§六 |
| 上一轮最优停止 | `../cui_panguan_northstar_20261102/M3_b.md` |

复算（PowerShell，逐条 ≤5min）：

```powershell
python -u "D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102\_bench\cal_a.py"
python -u "D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102\_bench\drift_b.py"
python -u "D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102\_bench\decision_c.py"
```

---

## §16 GN-004 独立审查状态（如实登记，不伪装通过）

| 项 | 状态 |
|---|---|
| 本层 GN-004 | **未执行**（本意为子代理，按 rules-0 §四-8 可在自身委派范围内自行发起；本轮为避免与 M1/M3 同形态重试风暴，**转交 GL-SPEC-GEN** 在合适时机对本产出执行 GN-004 或人工替代审查） |
| 前轮同类故障 | M1/M2/M3 均报告 `execution_failed`（未取得 GN-004 子会话结论文本）——**机制不可用，非内容判定** |
| 结论 | `当前不可判定`（**不得视为已通过**） |

**人工 checklist 自检（仅自检，不等同独立审查）**：

- [x] 每个关键数字带等级与来源（§0/§2–§7 + 三叶 JSON）
- [x] `[推断]/[设计]/[样本]/[不可判定]` 未被写成 `[实证]`；合成一律标 `[实证-合成]` 并给生成参数
- [x] 三算法（Beta-UCB / Hedge-EXP3 / 分层贝叶斯）含更新式、复杂度、冷启动、abstain
- [x] 冷启动规则可执行（分层/先验/探索/切换/不可判定闸门）
- [x] 漂移：5 检测器 + 延迟/误报表 + 漂移后动作 + 非平稳 regret 概念说明
- [x] `p*` 推导 + 适用 6 条 + 失效 8 条 + 替代准则
- [x] 鲁棒决策 3 准则 + 对比 + 可执行决策函数 + 「保守默认+探索」停止条件
- [x] `T*` 假设 + 失效 7 条 + 敏感性 + 聚集修正 3 条可检验推论（非新定理）
- [x] 泛化风险 5 类 + 缓解（不伪造定理）
- [x] 三叶 `task_id` 逐字回填（§12）
- [x] 叶独立闭合判据可机判（§13）+ lead 亲跑复核
- [x] 未宣称闭合；未判定 Top5 显式；人类裁决点 3 项
- [ ] **独立第三方复核（GN-004 状态见上）**

---

> **不宣称闭合**：本文件是泛化机制设计与受控合成实测，不是产品实施。数字的**序与方向**在声明假设内可复现，**绝对量级**受 `λ / v / π / (x_m,α)` 未标定所限；合成台不是产品运行期证据。所有机制描述 domain-agnostic；eureka 数据仅作 `[样本]`。
