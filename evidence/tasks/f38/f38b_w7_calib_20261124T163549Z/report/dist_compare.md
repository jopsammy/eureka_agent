# f38-b · W7-C 校准/检验分布对比（合成筛查，非产品结论，非 G3）
> 合成筛查（真校准 fixture only）：仅用于筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

## 样本量与无成功写窗口
| 集 | n | 无成功写窗口 |
|---|---:|---:|
| calibration (rounds 1-4) | 8 | 0 |
| holdout (rounds 5-6) | 4 | 0 |
| 合成 v4 (bootstrap) | 200 | 0 (按校准 0/8) |

## 窗字节（KS）/ 中位
| 比较 | KS D | KS p |
|---|---:|---:|
| gen vs holdout | 0.5250 | 0.1542 |
| gen vs calib | 0.1250 | 0.9993 |
| calib vs holdout | 0.5000 | 0.3788 |

| 中位窗字节 | 值 |
|---|---:|
| gen | 15720.0000 |
| calibration | 15801.0000 |
| holdout | 16047.0000 |

## n_writes 分布（TVD）
| 值 | gen | calib | holdout |
|---|---:|---:|---:|
| 6 | 0.9300 | 0.8750 | 0.7500 |
| 8 | 0.0700 | 0.1250 | 0.2500 |

| TVD | 值 |
|---|---:|
| gen vs holdout | 0.1800 |
| gen vs calib | 0.0550 |

## 预注册判定
| 项 | 值 |
|---|---|
| P1 无无成功写窗口 | True |
| P2 V-single S0=0 & oracle=1 | True |
| P3 V-chunk2 S0=oracle=1（无 headroom） | True |
| P4 生成器泛化到 holdout | True |
| F-b / F-c / F-d | False / False / False |
| matches_prereg | **True** |
