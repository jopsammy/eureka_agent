# f38-b · W8-C 真校准 fixture v5（SUMMARY；合成筛查，非产品结论，非 G3）
> 合成筛查（真校准 v5）：仅筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

| 项 | 值 |
|---|---|
| product_conclusion | **NOT_RUN** |
| is_g3_evidence | False |
| prereg_sha256 | `000cb00d6f8b38ff8c9dbac050f5e7a834d8b79a445204ddb676d597653fd6e7` |
| pool total | 40 |
| pool by group | {"W6/S0": 13, "W8-A/S0": 3, "W8-A/S2k1": 8, "W8-A/S2k3": 8, "W8-A/S3": 8} |
| no_success total | 1 |
| calib / holdout (n) | 29 / 11 |
| calibration_insufficient | False |
| KS gen-vs-holdout (D,p) | 0.2327 / 0.5649 |
| TVD nwrite gen-vs-holdout | 0.0950 |
| median gen/calib/holdout | 8028.0000 / 8015 / 8032 |
| P1/P2/P3/P4 | True / True / True / True |
| F-d | False |
| matches_prereg | **True** |
| overall_status | **PASS** (grid_computed_and_judgeable) |

> 反循环：拟合仅用 calibration（29 窗）；holdout（11 窗）仅事后对比；真实 pool 无成功写窗 1/40。
