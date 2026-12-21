# M5 · 剧本式验证库（Q9）

> 归属：GL-THEORY / M5 lead（验证库层）
> 性质：**可运行原型 + 受控合成验证**；**不构成闭合**；不调用 question、不写锚点、不改规则。
> 证据等级：本目录全部数字为 **`[实证-合成]`**（进程内合成台，**不是产品运行期**）；数字只在声明参数/seed 内可复现，不得外推为普适常数。
> 上级契约：`../M0_contract.md`（§二共享定义 / §四 M5 闭合判据 / §六红线）。
> 上游定义：`../../cui_spec_generalization_20261102/MATH_APPENDIX.md` §1/§2/§5/§7/§8、`R1_redteam.md`（R1-14/15/19/20）、`../M1_rate_distortion.md`、`../M2_interval_lambda.md`、`../M3_disaster_selfref.md`。

---

## 〇、一句话结论

> 合成台覆盖 **6 信息等价类 × 8 风险档 × 10 seeds = 480** 主场景 + **adversarial/null 对照 160** = **640 场景 / 48 万信息类实例**；策略只读 `(band, q)`、绝不读真值，`real q-AUROC=0.649` vs `null=0.504`（`real−null=0.145`）确认**无生成器耦合/验证泄漏**；四种策略给出完整混淆/ROC/PR/ECE/regret/latency/protect_rate/R(D)；硬不变量（无泄漏、`safe` 漏保护率 ≤ `cost`、空策略失败、同 seed 可复现）全过，7 条 RED 全部 `AssertionError` + 7 条 GREEN；灵敏度三组均给出"过高/过低"判据——**label-noise 下 `cost` 过敏感（5% 噪声→翻转 40%）、`safe` 稳健（0.16%）**；`ρ` 变化下 safe/cost 优劣**反转**（ρ=10 cost 更优、ρ=10⁴ safe 更优），说明默认档必须按 `ρ` 分区而非二选一。

---

## 一、可运行结果（亲自实测）

```powershell
# cwd = test_reports/investigation/cui_theory_20261102/M5_validation_lib
python -u run.py                # 全量：矩阵 + null + 不变量 + 灵敏度 + RED/GREEN -> results.json
python -u run.py --sensitivity  # 仅灵敏度 -> sensitivity.json
```

| 命令 | rc | 墙钟（实测） | 产物 |
|---|---:|---:|---|
| `python -u run.py` | **0** | **≈ 36 s**（多次 33–47 s 波动） | `results.json`（≈ 46 KB） |
| `python -u run.py --sensitivity` | **0** | **≈ 14 s** | `sensitivity.json`（≈ 15 KB） |

- 纯 **Python 3.13 标准库**，**无 numpy 依赖**（`meta.numpy_used=false`；`array` 存分数以控内存）。
- 全流程内置 `DEADLINE_S=280`、场景循环逐点检查；单轮远低于 5 min。
- 证据副本：`../raw/m5/results.json`、`../raw/m5/sensitivity.json`。

---

## 二、文件

| 文件 | 作用 |
|---|---|
| `scenarios.py` | 场景生成器（8 等价类 / 8 风险档 / 10 seeds，稳定 seed 派生；真值 `p_true` 只供评估） |
| `oracle.py` | `p*`、oracle 最优决策/最优损失/regret、Wilson、AUROC（秩）、ROC 扫描、AUPRC(AP)、ECE/Brier、泄漏闸门 |
| `policies.py` | 四种策略 `safe / cost / baseline / no_spec`（在线、因果更新：只用**过去**标签） |
| `metrics.py` | 聚合器 `PolicyAcc` / `ScoreAcc`、最终指标打包 |
| `sensitivity.py` | 三组灵敏度/噪声实验 + 过高/过低判据 |
| `run.py` | 主运行器、null 对照、硬不变量、RED/GREEN、`results.json` |
| `results.json` | 全部结果（summary/policies/controls/null_control/R_D/sensitivity/invariants/red_green/pass_fail） |
| `sensitivity.json` | `--sensitivity` 单跑产物 |

---

## 三、场景矩阵与等价类

| 类别 | 定义 | 角色 |
|---|---|---|
| `clean` | 潜在 `p ~ pc·LogN(0,0.25)`，标签良校准 | 信息类 |
| `heavy_tail` | 3% Pareto(α=1.5) burst 乘子 | 信息类 |
| `rare_event` | 低档为主，0.2% ×100 稀有尖峰 | 信息类 |
| `clustered` | Hawkes-ish：状态衰减 0.7 + 1% 自激 | 信息类 |
| `censored` | `π1=0.70, π0=0.10` 审计删失（策略用 ID-1 校正） | 信息类 |
| `drift` | 序列中点变点（×10 或 ×0.1，按 seed 方向交替） | 信息类 |
| `adversarial` | 真值量级**随机**分配到档 + `band` 置换 + `q` 纯噪声（no-signal 对照） | 对照 |
| `null` | 特征边缘分布同 `clean`，**标签独立**（率 ≈ 0.0964） | 对照（泄漏判据） |

- 风险档（潜在 p 量级）：`[1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.05, 0.2, 0.5]`；阈值 `p*=3.1e-4` 落在第 3/4 档之间。
- 矩阵：**6 信息类 × 8 档 × 10 seeds = 480**；对照 `adversarial/null` **2 × 8 × 10 = 160**；合计 **640 场景**；信息类 **480,000 实例**，对照 160,000 实例。
- `null` 的标签率取 `mean(BANDS)=0.0964`，与 `clean` 边缘近似一致 ⇒ 只破坏 `x–y` 依赖，不改特征边缘。

---

## 四、Oracle（真值只用于评估）

记 `c=18.6 ms=0.0186 s`、`ΔL=60 s` ⇒ `p*=c/ΔL=3.1e-4`（**条件值，非普适常数**）。

```
PROTECT 期望损失 = c
SKIP    期望损失 = p·ΔL
最优动作 = PROTECT  iff  p·ΔL > c  iff  p > p*
最优损失 L* = min(c, p·ΔL)
oracle regret(a) = L(a) − L*  ≥ 0
```

- 策略侧 `L(a)` 与 `regret` 用**真值 p** 计算；策略输入 `(band_feat, q)` 与**过去**观测标签，**不含** `p_true/y`（见 §七不变量与 §八 RED/GREEN）。

---

## 五、四种策略

| 策略 | 规则 | 期望性质 |
|---|---|---|
| `safe` | `p_upper`（Wilson 上界）`> p*` | 保守；漏保护最少 |
| `cost` | `p_hat`（点估计）`> p*` | 省 checkpoint，易漏/易受噪声翻转 |
| `baseline` | 强制安全点，always `PROTECT` | 永不漏，但全量成本 |
| `no_spec` | always `SKIP` + always `abstain` | **空策略对照**（必须失败 A8′） |

- 在线估计：按 `(band, q-bucket)` 累积；层级 bucket→band→global→弱先验；证据不足 `n_eff<10` 标 `abstain`，`safe/cost` 在 abstain 时默认 `PROTECT`（保守）。
- `censored`：以审计观测率 `q_hat` 做 **ID-1** 校正 `p=(q_hat−π0)/(π1−π0)`；`safe` 用 `q_upper` 再校正（保持 `p_upper ≥ p_hat`）。
- 更新只用**过去**标签（决定后才观测），无当前实例泄漏。

---

## 六、指标关键数字（`results.json.policies`）

操作点 `c=18.6ms, ΔL=60s, p*=3.1e-4`；口径 = 信息类 480 场景（`y=1` 为正类）。

| 策略 | TP | FP | FN | TN | TPR [Wilson95] | FPR [Wilson95] | FNR [Wilson95] |
|---|---:|---:|---:|---:|---|---|---|
| `safe` | 45,347 | 433,721 | 0 | 932 | 1.0000 [0.99992,1.0] | 0.99786 [0.99771,0.99799] | **0.0** [0, 8.47e-5] |
| `cost` | 44,909 | 210,032 | 438 | 224,621 | 0.99034 [0.98940,0.99120] | 0.48322 [0.48173,0.48470] | **0.009659** [0.00880,0.01060] |
| `baseline` | 45,347 | 434,653 | 0 | 0 | 1.0 [0.99992,1.0] | 1.0 [0.99999,1.0] | 0.0 [0, 8.47e-5] |
| `no_spec` | 0 | 0 | 45,347 | 434,653 | 0.0 [0, 8.47e-5] | 0.0 [0, 8.84e-6] | 1.0 [0.99992,1.0] |

> 读法：`p*` 极小 ⇒ 最优动作几乎总是 PROTECT，故 `safe` 的 `FPR` 高是**该操作点下的保守最优**，不是错误；真正区分策略的是 **FNR（漏保护）** 与 **regret**。`cost` 的 `FNR≈0.97%` 集中在中档（q-bucket 过稀 ⇒ 点估计为 0 ⇒ 误 SKIP）。

| 策略 | AUROC | ROC扫描AUROC(自洽) | AUPRC(AP) | ECE(10桶,小桶不报) | Brier |
|---|---:|---:|---:|---:|---:|
| `safe` | 0.92712 | 0.92712 | 0.59643 | 0.004528 | 0.054437 |
| `cost` | 0.92712 | 0.92712 | 0.59643 | 0.004528 | 0.054437 |
| `baseline` | 0.50000（常分数） | 0.50000 | 0.09447 | 0.905527 | 0.905527 |
| `no_spec` | 0.50000（常分数） | 0.50000 | 0.09447 | 0.094472 | 0.094472 |

> `AUROC`（秩/Mann-Whitney）与 `auroc_roc_sweep`（阈值扫描梯形）一致到 ~1e-15，互为器械自检。`safe/cost` 分数同为 `p_hat`，AUROC/AUPRC/ECE 相同；差异在决策（阈值用 `p_upper` vs `p_hat`）。

| 策略 | regret（均值 s/动作） | protect_rate | abstain_rate | latency（均值 ms） | A8′ |
|---|---:|---:|---:|---:|---|
| `safe` | **0.006166** | 0.99806 | 0.02871 | 18.684 | **pass** |
| `cost` | 0.050106 | 0.53113 | 0.02871 | 9.999 | **fail**（protect+abstain=0.560<0.80） |
| `baseline` | 0.006197 | 1.00000 | 0.0 | 18.720 | pass |
| `no_spec` | **5.66973** | 0.00000 | 1.0 | 0.120 | **fail**（protect=0<0.20） |

- **latency 声明参数**（M4 未就绪）：判定固定开销 `120 µs` + PROTECT 追加 `18.6 ms`（`c`）。故 `baseline` 最高、`no_spec` 最低。
- **`cost` 的 A8′ 也失败**：它做了大量**无 abstain 的自信 SKIP**，未满足 §2.3 SKIP 资格门——这是诚实的发现（A8′ 不只拦空策略），非本台缺陷；本轮 `cost` 按题意只做 plug-in、不加资格门。

**regret 按风险档（s/动作）：**

| 档 p 量级 | 1e-6 | 1e-5 | 1e-4 | 1e-3 | 1e-2 | 0.05 | 0.2 | 0.5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `safe` | .0183 | .0178 | .0127 | .00054 | 1.1e-5 | 0 | 0 | 0 |
| `cost` | .00184 | .00182 | .00312 | .0312 | .128 | .189 | .0406 | .00477 |

> `safe` 的 regret 来自低档**过保护**（`c`）；`cost` 的 regret 来自中/高档 **q-bucket 过稀导致的误 SKIP**（`p·ΔL≫c` 时代价大）。

**R(D) 点（M1 `R=a/D+b`，`a=9.91085`、`b=1.57e-3`，R% × h）：** `D*=a/b≈6312.6 h`；示例 `D=1h→R=9.912%`、`R·D=9.912`；`D=2082.3h→R=0.00633%`、`R·D=13.18`（大 D 端常数失效，与 M1 §3.4 一致）。完整点见 `results.json.R_D.points`。

---

## 七、null 对照（强制）与硬不变量

### 7.1 null / adversarial 对照

| 量 | 值 |
|---|---:|
| `real q-AUROC`（信息类） | **0.64881** |
| `null q-AUROC`（标签独立） | **0.50349** |
| `null` 各策略 AUROC | safe/cost 0.50004、baseline/no_spec 0.50000 |
| `max null AUROC` | **0.50349** ≤ 0.55 ✅ |
| `real − null`（q 特征） | **+0.14532** |
| `adversarial`（no-signal） | q 0.4999；safe/cost 0.5015 |
| 判定 | **无泄漏 / 无生成器耦合**（`leak_or_generator_coupling=false`） |

> 若 `null AUROC>0.55` 即判"生成器耦合/验证泄漏"，不得报通过。本台 0.5035，通过。
> `adversarial` 同样落在 chance：证明"高 AUROC 来自真实可学结构，而非特征×标签的构造耦合"。

### 7.2 硬不变量（可机判）

| # | 不变量 | 结果 | 证据 |
|---|---|---|---|
| ① | 无真值泄漏 | **pass** | 策略仅收 `(band_feat,q)`；每场景 `assert obs_is_clean`；RED R6/G6 证明注入 `p_true` 会被拒 |
| ② | `safe` 漏保护率 ≤ `cost` | **pass** | `FNR: 0.0000 ≤ 0.009659`（构造保证 `p_upper≥p_hat` ⇒ safe 跳过集是 cost 子集） |
| ③ | 空策略必须失败 A8′ | **pass** | `no_spec`: protect_rate=0<0.20 ⇒ A8′ fail |
| ④ | 隔离/正确性字段未接决策路径 | **标"本台不可验证"** | `invariants.isolation_fields.status="bench_not_verifiable"`；**不报恒真 A6=0**（回避 R1-20） |
| ⑤ | 同一 seed 可复现 | **pass** | `gen_scenario` 二次调用 `p_true/q/y` 逐位相等、`safe` 决策逐位相等；不同 seed 不同 |

`pass_fail.overall=true`（10 项全过，含 `deadline_respected`）。

---

## 八、RED / GREEN 与器械自检（`results.json.red_green`）

**7 条 RED**（故意断言错期望，必须抛 `AssertionError`）：

| RED | 错断言 | 结果 |
|---|---|---|
| R1 | `real_q_auroc ≤ 0.5` | `AssertionError` ✅ |
| R2 | `null_q_auroc > 0.55` | `AssertionError` ✅ |
| R3 | `safe_FNR > cost_FNR` | `AssertionError` ✅ |
| R4 | 空策略通过 A8′ | `AssertionError` ✅ |
| R5 | 同 seed 不可复现 | `AssertionError` ✅ |
| R6 | 含 `p_true` 的 obs 是干净的 | `AssertionError` ✅ |
| R7 | `baseline_ECE == 0` | `AssertionError` ✅ |

**7 条 GREEN**：R1–R7 的正向断言全部通过。

**器械自检**（证明观测动作确实发生，非恒真）：

| 项 | 值 |
|---|---|
| 场景数 > 0 | 640 ✅ |
| AUROC 计算确实执行 | `auroc_calls_delta>0` ✅ |
| null 生成器确实抽样 | `null_instances=160000>0` ✅ |
| seed 多样 | 10 seeds ✅ |
| real/null AUROC 有限且 ∈[0,1] | ✅ |

`red_green.all_green=true`。

---

## 九、灵敏度 / 噪声控制（三组）

子集：信息类 6×8×2 seeds×600=57,600 实例（π 实验用 `censored` 16 场景×600）。数字仅示意方向。

**判据（显式）：**
- **过敏感** = 微小扰动下 `决策翻转率>0.10` 或 `regret > 2×ref + 1e-3 s`。
- **过迟钝** = 应变化的指标 range < 阈值（AUROC 0.02 / ECE 0.01 / protect_rate 0.02）**且** `翻转率<0.01` ⇒ 判据恒真/无区分力。
- **信息论下界是约束不是目标**：不要求达到下界，只要求**不违反**；验证目标 = **不假绿、可区分**。

### (a) 标签噪声 0–30%

| 指标 | ε=0 | 0.05 | 0.10 | 0.20 | 0.30 |
|---|---:|---:|---:|---:|---:|
| `safe` AUROC | .9187 | .9081 | .9016 | .8780 | .8313 |
| `safe` 翻转率 | 0 | .0015 | .0016 | .0016 | .0016 |
| `cost` AUROC | .9187 | .9099 | .8990 | .8783 | .8153 |
| `cost` 翻转率 | 0 | **.401** | .440 | .455 | .460 |
| `cost` protect_rate | .540 | .940 | .979 | .994 | .999 |

⇒ **`cost` 过敏感**（5% 噪声→40% 翻转，超出 10% 阈值）；**`safe` 稳健**（0.16%）。`cost` regret 从 0.0717 降到 0.0069（噪声使其更保守、反而少漏）——**翻转≠变差**，说明只看 accuracy 会误判。

### (b) 校准误差（π 误估 / 特征缺失）

| 实验 | 结果 | 判定 |
|---|---|---|
| `π1` 缩放 0.5–2.0（censored） | ECE 0.164→0.021→0.043（range **0.143**）；决策翻转≈0 | `too_sensitive=false`；**校准受损但决策稳**（p* 远低于饱和区） |
| 特征缺失 0→100%（`q→0.5`） | `safe` AUROC range **0.0028**、翻转 0.0028 ⇒ **`safe` too_insensitive**；`cost` 翻转 0.116 | **诚实发现：AUROC 主要由 `band` 支撑，`q` 近冗余**；对 `safe` 该消融无区分力，已标出 |

### (c) 成本/损失比 ρ=ΔL/c（p*=1/ρ）

| ρ | 10 | 31.6 | 100 | 316 | 1000 | 3162 | **3225.8(参考)** | 10000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `safe` protect | .499 | .766 | .976 | .998 | .998 | .998 | **.998** | .998 |
| `safe` regret | .00396 | .00691 | .00904 | .00855 | .00718 | .00658 | **.00657** | .00600 |
| `cost` protect | .273 | .399 | .470 | .533 | .539 | .540 | **.540** | .540 |
| `cost` regret | **.00091** | .00153 | .00275 | .00720 | .02152 | .07030 | **.07175** | **.22596** |

⇒ **优劣随 ρ 反转**：小 ρ（p* 大）`cost` 更优（`safe` 过保护）；大 ρ（p* 小）`safe` 远优于 `cost`（`cost` 漏保护代价爆炸）。**默认档不能二选一，须按 ρ 分区**（对应裁决点 1 的量化依据）。
**自检**：`AUROC` 对阈值不变（`auroc_stability_range=0.0`），证明 score 不依赖 `p*`，AUROC 未被阈值污染；`protect_rate`/`regret`/翻转率随 ρ 显著变化 ⇒ 实验非恒真。

---

## 十、诚实边界 / 未判定项

1. **合成台非产品运行期**：全部数字 `[实证-合成]`；`c=18.6ms` 为引用值，M4 成本模型未就绪，latency 用声明参数。**未在真实 runtime 复跑** `[不可判定]`。
2. **操作点依赖**：`p*=3.1e-4` 是条件值；`safe≈近最优` 只在该高 ρ 下成立，小 ρ 下 `cost` 更优（§九(c)）。
3. **q 特征近冗余**：`band` 主导 AUROC；若要检验"细粒度特征是否有用"，需构造**同档内强信号**场景（本台 `q` 仅 0.649 单独 AUROC）`[未判定]`。
4. **`cost` A8′ 失败**是刻意的（只做 plug-in、未加 §2.3 SKIP 资格门）；生产 `cost` 是否应加资格门=裁决问题，本台不裁。
5. **隔离/正确性字段**：本台未接决策路径，标 `bench_not_verifiable`，**不是**"恒真通过"。
6. **罕见事件**：低档（1e-6/1e-5）正例极少，`FNR`/AUROC 在该段统计噪声大；已给 Wilson CI，未做族错误率校正 `[不可判定]`。
7. **未执行 GN-004 独立审查**（超出本层职权，交 GL-THEORY/R1）。

---

## 十一、复算命令

```powershell
# cwd = test_reports/investigation/cui_theory_20261102/M5_validation_lib
python -u run.py                          # rc=0, ~36s -> results.json
python -u run.py --sensitivity            # rc=0, ~14s -> sensitivity.json
python -u scenarios.py                    # 生成器自检
# 关键字段抽查
python -u -c "import json;d=json.load(open('results.json',encoding='utf-8'));print(d['null_control']);print(d['pass_fail']['overall'],d['red_green']['all_green'])"
```

> **不宣称闭合**：本库是 Q9 的验证原型与受控合成证据；所有数字限声明参数与 seed；不作为产品运行期结论，不替代 GN-004。
