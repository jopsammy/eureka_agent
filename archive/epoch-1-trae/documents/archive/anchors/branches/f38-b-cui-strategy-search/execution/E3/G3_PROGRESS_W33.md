# G3 进度 W33（四维 fresh + CB-4 嵌套阶梯；**进度，非终判**）

> g3_status_progress=**UNDECIDABLE**；快照 sha=7287838395292af6
> 证据：test_reports/f38/f38b_w33_g3_20261126T142136Z/w33_g3_progress.json

## ① 同臂（CB-4：S2 臂 holdout n≥82）

- holdout S2 臂窗 **n=11/82（差 71）⇒ UNDECIDABLE(n_limited: 11/82)**
- n_writes 3-bin TVD=0.0853（gen 3-bin {'0': 0.5692, '1-2': 0.0615, '3+': 0.3692} vs holdout {'0': 0.5455, '1-2': 0.0, '3+': 0.4545}）
- **SPLIT_V9 阻塞**：W33 +31 新窗无冻结归属（哈希规则不复现 41/79）⇒ 需人类裁 SPLIT_V9 才能纳入 holdout。

## ③ 效应（fresh holdout-limited；CB-2）

- **S3 holdout n=54**：cov=0.6667 vs v6.11 0.6878453038674033 ⇒ |Δ|=0.021145 ⇒ **PASS**
- **S2k3**：holdout_real=0 ⇒ **UNDECIDABLE(holdout_real=0)**（dense NOT_APPLICABLE）

## validity CB-4（嵌套阶梯 k=1⊂k=2⊂…⊂full）

| k | 密度比 | coverage d1 | Wilson |
|---|---|---|---|
| 1 | 0.083 | 0.383 | 0.2911-0.484 |
| 2 | 0.167 | 0.6596 | 0.5592-0.7474 |
| 3 | 0.25 | 0.7128 | 0.6144-0.7945 |
| 4 | 0.333 | 0.7553 | 0.6595-0.8311 |
| 5 | 0.417 | 0.7979 | 0.7057-0.8666 |
| 6 | 0.5 | 0.8298 | 0.7413-0.8924 |
| 7 | 0.583 | 0.8298 | 0.7413-0.8924 |
| 8 | 0.667 | 0.8298 | 0.7413-0.8924 |
| 9 | 0.75 | 0.8298 | 0.7413-0.8924 |
| 10 | 0.833 | 0.8298 | 0.7413-0.8924 |
| 11 | 0.917 | 0.8298 | 0.7413-0.8924 |
| 12 | 1.0 | 0.8298 | 0.7413-0.8924 |

- S0 0.1064 Wilson[0.0588,0.1849] vs full 0.8298 Wilson[0.7413,0.8924] ⇒ S0 分离=True
- 回归斜率=0.027041；bootstrap 95%CI=[0.019938, 0.034556]；斜率>0 且 CI下界>0 = True
- **CB-4 validity = PASS**

## 四维四值（fresh）

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **UNDECIDABLE(n_limited: 11/82)** | 同臂 n=11/82 (n_limited)；n_writes 3-bin TVD=0.0853；9% 命中 unknown_split=31 需 SPLIT_V9 |
| ranking | **UNDECIDABLE(S2k3 holdout_real=0)** | S2k1 holdout=0.8810; S3 holdout=0.6667; S2k3 holdout_real=0; S0=0.1064 |
| effect | **UNDECIDABLE** | S3 holdout n=54 |Δ|=0.0211 PASS；S2k3 UNDECIDABLE(holdout_real=0)；dense NOT_APPLICABLE |
| failure_mode | **PASS** | 6/6 fail-closed (v6.11) |

## n 表

| 维 | real_n | target | 值 |
|---|---|---|---|
| ① 同臂 | 11 | 82 | UNDECIDABLE(n_limited: 11/82) |
| ② ranking | 54 | 30 | UNDECIDABLE(S2k3 holdout_real=0) |
| ③ S3 | 54 | 30 | PASS |
| ③ S2k3 | 0 | 30 | UNDECIDABLE(holdout_real=0) |
| ④ failure | 30 | 30 | PASS |
| validity(CB-4) | 94 | 30 | PASS |

## 进度结论

- **G3 未终判（进度）**：① n=11/82 n_limited（差 71）+ SPLIT_V9 阻塞（+31 窗未知）；③ S2k3 holdout_real=0。
- **需续派**：SPLIT_V9 人类裁决（纳入新窗）+ S2 holdout 补采至 ≥82（差 71 灾点，≈2~3 批 real S2 dense）。
- 不宣称产品/九成/causal；claim model-conditional。
