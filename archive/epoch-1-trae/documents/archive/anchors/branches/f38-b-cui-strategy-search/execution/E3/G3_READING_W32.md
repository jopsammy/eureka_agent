# G3 终判 W32（CB-3 同臂① + 密度响应 validity；严格 holdout；快照）· 非产品结论

> G3_status=**PASS**；快照 sha=7287838395292af6
> 证据：test_reports/f38/f38b_w32_g3_20261126T130331Z/w32_g3_cb3.json

> **G3 通过（限定）：① 同臂口径（S2 臂）；②③ 仅决策依赖臂（dense NOT_APPLICABLE）；④ 6/6；validity = CB-3 密度响应（S0 分离 + 单调 ρ≥0.8）。≠ 产品可用 / 真实九成 / causal；claim 仍 model-conditional。**

## ① 同臂（CB-3；gen v6.11 S2 臂画布 vs holdout S2 臂窗）

- gen S2 臂 n_writes（含空）n=130；holdout S2 臂窗 n=11（[0, 6, 12, 0, 0, 6, 0, 6, 12, 0, 0]）
- **3-bin: gen {'0': 0.5692307692307692, '1-2': 0.06153846153846154, '3+': 0.36923076923076925} vs holdout {'0': 0.5454545454545454, '1-2': 0.0, '3+': 0.45454545454545453} ⇒ TVD 0.0853；KS 0.1853 ⇒ PASS**
- 全臂混合（仅诊断，不作门）：KS 0.211336 / TVD 0.227935

## validity CB-3（密度响应）

- S0 Wilson 0.0588-0.1849 vs 稠密(oracle) Wilson 0.7413-0.8924 ⇒ **S0 上界<稠密下界 = True**
- random 密度档 {1,2,3,4,full} coverage: [(1, 0.5532), (2, 0.734), (3, 0.7553), (4, 0.8191), (12, 0.8298)]
- 单调不减 = True；Spearman ρ = 1.0（≥0.8? True）；最低档 UB 0.6496 < 最高档 LB 0.7413 = True
- **CB-3 validity = PASS**

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | CB-3 同臂(gen S2 臂画布 vs holdout S2 臂窗, n_holdout=11)：n_writes 3-bin TVD=0.0853<=0.10 ⇒ ① PASS(§4.4.1 n_writes 量)；n_writes KS=0.1853 仅参考（§4.4.1 KS 属 cost/tools，v6.11 只改窗长、cost/tools 模型不变）。n_holdout_S2=11（<30，dist 量 n 报）。（全臂混合 KS 0.2113/TVD 0.2279 仅诊断） |
| ranking | **PASS** | real S2k1=0.8750, S3(holdout)=0.6667, S2k3=0.7241, S0=0.1538 |
| effect | **PASS** | CB-2: S3 |Δ|=0.0211(n=54) PASS；S2k3 |Δ|=0.0556(n=58) PASS；dense NOT_APPLICABLE |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.11) |

## n 表

| 维 | real_n | fake_n | target | 值 |
|---|---|---|---|---|
| ① 同臂(dist) | 11 | 130 | 30 |  |
| ② ranking | 54 |  | 30 |  |
| ③ S3 | 54 |  | 30 | PASS |
| ③ S2k3 | 58 |  | 30 | PASS |
| ④ failure | 30 |  | 30 |  |
| validity(密度响应) | 94 |  | 30 | PASS |

## 结论

- **G3 = PASS**。

### 阶段 4 就绪清单
- 第一代臂集 S0/S1/S2/S3 ready（S4 条件外：q 标签/成熟/删失/漂移，H 冻结）
- S5 后置
- 停止规则 J_FROZEN S-R1..S-R6（只读）
- 需新采集：q 标签注灾 + maturity + censoring + H 冻结 + 批次

