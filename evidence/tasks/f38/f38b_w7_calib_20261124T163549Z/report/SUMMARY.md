# f38-b · W7-C 真校准 fixture v4（SUMMARY；合成筛查，非产品结论，非 G3）
> 合成筛查（真校准 fixture only）：仅用于筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。

| 项 | 值 |
|---|---|
| product_conclusion | **NOT_RUN** |
| is_g3_evidence | False |
| prereg_sha256 | `fa78dd94b997ba0ada3beb1e60ed144c801e9d9895e6344180accefcba133827` |
| split | calib rounds [1, 2, 3, 4] (n=8) / holdout rounds [5, 6] (n=4) |
| calibration_insufficient | False |
| no_success calib/holdout | 0 / 0 |
| KS gen-vs-holdout (D,p) | 0.5250 / 0.1542 |
| TVD nwrite gen-vs-holdout | 0.1800 |
| P1/P2/P3/P4 | True / True / True / True |
| F-b/F-c/F-d | False / False / False |
| matches_prereg | **True** |
| overall_status | **PASS** (grids_computed_and_judgeable) |

> 关键反循环论证：W6 real trace **0/12 无成功写窗口**；V-chunk2 Δ(oracle−S0)=0（无 headroom）；V-single S0=0 系单窗会话结构伪影。故 W4/v3 的 headroom 机制不来自该真实语料，任何单一夹具只标探索性。
