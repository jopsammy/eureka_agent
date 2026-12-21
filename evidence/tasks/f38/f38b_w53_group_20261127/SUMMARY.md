# W53 组级汇总 — 扩画布与效应可检测性（group lead）

> status=**completed（model-conditional；条件关闭，不宣称闭合）**
> claim cap: v3 声明式 latent-risk 崩溃模型；不推真实世界 / 产品 / causal。
> 主交付：`execution/E7/SCALE_W53.md`。组契约：`...\bench\f38b\v2\w53\GROUP_CONTRACT.md`。

## 判决
W51 的 +5.32pp(bytes)/+7.09pp(graded) 是 ~19 点小画布膨胀；放大画布上效应仍「真」但只有 **~+1.5pp**（n=1600，压过 null 带、未达 +3pp），且需风险特征（r*≈0.56）才可提取——真实 trace 目前 **0 个风险字段**。

## 四路独立重采样一致性（n=1600，rho=0，bytes）
| 来源 | 种子 | Δclean | null_p95 | detect |
|---|---|---:|---:|---:|
| group lead | 1,2,3 | +1.50 | 0.29 | 3/3 |
| 叶1 | 11,12 | +1.51 | 0.17 | 2/2 |
| 叶2 | 7 | +1.67 | 0.28 | — |
| 叶3 | 21,22 | +1.45 | 0.24 | 1/1 |

## 关键结论
1. **Δclean 随 n 收缩**：19(syn) ≈ +4.2/+5.6 → 100 +2.1/+2.5 → 400 +1.75/+1.83 → 1600 +1.51/+1.64（bytes/graded）；n=19 的大值被同尺寸 null 带（5–10pp）覆盖 ⇒ 小画布不可辨识。
2. **n=1600：Δclean > null_p99，但 < +3pp** ⇒ 中间态 `true_but_small_below_3pp`（非 noise，非 real≥3pp）。
3. **红先证通过**：会话内置换 hazard 后效应消失（perm_mean ≤ 0），来源确为 hazard 空间对齐。
4. **估计器轴 = (b)**：risk_oracle 吃满 Δclean；value-blind 结构估计器仅 +0.17/+0.38pp（n=400/1600）；σ=0 完美可观测吃满、噪声增即崩；r* n=400≈0.89 / n=1600≈0.56。现有 0 风险字段 ⇒ 不可提取。
5. **规模-代价**：理论 MDE 检测 ~1.5pp 约 n≈60–100；可靠跨画布判定约 n≈250–400（≥63 真实会话）；n=1600 合成仅 ~22s，但真实采集需 ≥253 完整会话。

## 关闭证书（条件，非全绿）
q 线「+5~7pp 价值」主张在 v3 模型内**正式关闭/撤回**（小画布膨胀）；保留一个 model-conditional、真但小（~1.5pp）、需风险特征的效应。**不宣称闭合**；真实世界未证。

## 证据
- `D:\eureka_agent\execution\E7\SCALE_W53.md`
- 组级 n=1600：`D:\eureka_agent\test_reports\f38\f38b_w53_leaf1_n1600_group\`
- 叶1：`D:\eureka_agent\test_reports\f38\f38b_w53_leaf1_indep_20261127T103526Z\`
- 叶2：`D:\eureka_agent\test_reports\f38\f38b_w53_leaf2_indep_20261127T103527Z\`
- 叶3：`D:\eureka_agent\test_reports\f38\f38b_w53_leaf3_indep_20261127T103515Z\`
- task_id：叶1 `ses_de36da431ffeTLVNUu1u0Csae4` / 叶2 `ses_de36d83c3ffe8plZqoa3ZH4Lu0` / 叶3 `ses_de36d6c28ffe46MeSWpAfzXuQl`

## 未闭合
- 叶1 红先证 trueΔ（独立 crash tag）与主表存在 MC 波动；叶2 n=1600 struct 边界（>p95、<p99）；叶3 幂律形态/单值 min-n 不稳（2 种子 R²=0.38，8 种子 R²=0.80）；n=1600 仅 2–3 canvas 种子；未经第三方盲复算。
