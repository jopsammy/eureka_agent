# f38-b · W8-C 校准/检验分布对比（合成筛查，非产品结论，非 G3）
> 合成筛查（真校准 v5）：仅筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

## 样本量与无成功写窗口
| 集 | n | 无成功写窗口 |
|---|---:|---:|
| calibration (stratified mod3) | 29 | 1 |
| holdout (stratified mod3) | 11 | 0 |
| 合成 v5 (bootstrap) | 200 | 0 (按校准率) |

## 窗字节 KS
| 比较 | KS D | KS p |
|---|---:|---:|
| gen vs holdout | 0.2327 | 0.5649 |
| gen vs calib | 0.1062 | 0.9233 |
| calib vs holdout | 0.2038 | 0.8538 |

## 中位窗字节
| | gen | calib | holdout |
|---|---:|---:|---:|
| 全 pool | 8028.0000 | 8015 | 8032 |
| W6 (logical) | — | 15882.0000 | 15973.0000 |
| W8-A (disk) | — | 7959.0000 | 7909.0000 |

## n_writes 分布（TVD）
| 值 | gen | calib | holdout |
|---|---:|---:|---:|
| 0 | 0.0100 | 0.0345 | 0.0000 |
| 6 | 0.9050 | 0.8966 | 1.0000 |
| 8 | 0.0850 | 0.0690 | 0.0000 |

| TVD | 值 |
|---|---:|
| gen vs holdout | 0.0950 |
| gen vs calib | 0.0245 |

## 预注册判定
| 项 | 值 |
|---|---|
| P1 holdout≥5 | True (n=11) |
| P2 calibration 充足 | True |
| P3 gen 泛化到 holdout | True |
| P4 网格可判读 | True |
| F-d holdout_mismatch | False |
| matches_prereg | **True** |
