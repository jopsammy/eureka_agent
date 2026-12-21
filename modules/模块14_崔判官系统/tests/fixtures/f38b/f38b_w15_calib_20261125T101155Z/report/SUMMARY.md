# f38-b · W15-A 真校准 fixture v6（SUMMARY；pure-logical；合成筛查，非产品结论，非 G3）
> 合成筛查（真校准 v6，pure-logical §4.2）：仅筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

| 项 | 值 |
|---|---|
| product_conclusion | **NOT_RUN** |
| is_g3_evidence | False |
| prereg_sha256 | `715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d` |
| pool dedupe (before/after/dropped) | 72 / 72 / 0 |
| calib / holdout | 41 / 31 |
| KS cost gen-vs-holdout (D,p) | 0.1356 / 0.6745 |
| TVD nwrite gen-vs-holdout | 0.2521 |
| median cost gen/calib/holdout | 0.0000 / 0 / 1693 |
| P1/P2/P3/P4 | True / True / False / True |
| F-d | False |
| matches_prereg | **False** |
| overall_status | **PASS** (grid_computed_and_judgeable) |

> 拟合仅用 calib；holdout 仅事后对比；空窗（拒绝写 turn）已计入分布。
