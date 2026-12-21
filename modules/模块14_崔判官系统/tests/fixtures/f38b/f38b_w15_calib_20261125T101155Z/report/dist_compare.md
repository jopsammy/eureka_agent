# f38-b · W15-A 校准/检验分布对比（pure-logical v6）
> 合成筛查（真校准 v6，pure-logical §4.2）：仅筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

## 样本量与空窗
| 集 | n | 空窗 |
|---|---:|---:|
| calibration (hash<60) | 41 | 21 |
| holdout (hash>=60) | 31 | 13 |
| 合成 v6 (bootstrap) | 200 | — |

## logical_cost KS
| 比较 | KS D | KS p |
|---|---:|---:|
| gen vs holdout | 0.1356 | 0.6745 |
| gen vs calib | 0.0637 | 0.9987 |
| calib vs holdout | 0.0928 | 0.9968 |

## 中位 logical_cost
| gen | calib | holdout |
|---:|---:|---:|
| 0.0000 | 0 | 1693 |

## n_writes 分布（TVD）
| 值 | gen | calib | holdout |
|---|---:|---:|---:|
| 0 | 0.5550 | 0.5122 | 0.4194 |
| 1 | 0.1150 | 0.1463 | 0.2581 |
| 2 | 0.1100 | 0.1220 | 0.0968 |
| 3 | 0.0000 | 0.0000 | 0.0323 |
| 4 | 0.0200 | 0.0244 | 0.0323 |
| 5 | 0.0000 | 0.0000 | 0.0323 |
| 6 | 0.2000 | 0.1951 | 0.0968 |
| 12 | 0.0000 | 0.0000 | 0.0323 |

| TVD | 值 |
|---|---:|
| gen vs holdout | 0.2521 |

## 预注册判定
| 项 | 值 |
|---|---|
| P1 holdout≥15 | True (n=31) |
| P2 calibration 充足 | True |
| P3 gen 泛化到 holdout | False |
| P4 网格可判读 | True |
| F-d holdout_mismatch | False |
| matches_prereg | **False** |
