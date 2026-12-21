# f38-b W4 · smoke outcome 合成筛查（非产品结论，非 G3）

> **合成筛查，非产品结论，非 G3**  
> 合成筛查（fixture only）：只能用于筛查实验台/指标是否可跑，不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；任何结论词（有效/达标/九成）均不出现为结论。

## 总体（仅筛查）

| 项 | 值 |
|---|---|
| overall_status | **PASS** |
| overall_reason | screening_grid_computed_and_judgeable |
| product_conclusion | **NOT_RUN** |
| claim_level | instrument-screening |
| oracle vs random/S0 | **STRICT_OVER_SOME** |
| 四值分布 | {"PASS": 120} |

## 器械自检（注入/观测确实发生）

| 判据 | 值 |
|---|---|
| rows_loaded | 32 |
| windows / steps | 8 / 32 |
| decisions_per_arm | {"S0": 8, "S2@k=1": 32, "S2@k=3": 8, "S3": 8, "oracle": 33, "random": 8} |
| injection hits (by class) | {"crash": 580, "write_interrupt": 126, "storage_window": 286, "silent_corruption": 126, "event_loss": 126} |
| injections_occurred | True |
| grid complete | True (120/120) |
| instrument_ok | **True** |

> 注：`injection hits (by class)` 是该灾类在全部臂×全部试验上的累计命中数（>0 即证明注入确实发生）。

## 红先证（判据能红）

| 判据 | red(反事实) | ok |
|---|---|---|
| cell_invariant_rejects_C_gt_A | True | True |
| no_safe_point_implies_coverage_0 | True | True |
| injection_miss_detected_hits_0 | True | True |
| wilson_lower_le_point_estimate | True | True |
| discriminator_new_s0_coverage_matches_analytic_0 | True | True |

## 区分力判别器（RED/GREEN 数值：跨会话泄漏）

> 案例：会话 A 有 counted window-close，灾点落在会话 B 首个窗口的内部步（B 无更早同会话窗口）。解析答案 S0 coverage = 0.0。

| 项 | 值 |
|---|---|
| inject_seq | 18 |
| 灾类 / d | crash / 1 |
| 解析答案 new S0 coverage | 0.0 |
| NEW（§4.1）S0 coverage | **0** |
| LEGACY（全局序号）S0 coverage | **1** |
| GREEN（new == 0.0） | True |
| RED（legacy != 0.0 ⇒ 旧断言 `legacy==0.0` 会 AssertionError） | True |

> 说明：RED 指旧实现给出 1.0（跨会话/前窗泄漏），故「断言 legacy == 0.0」必然失败 = 判据能红；GREEN 指新实现给出 0.0，判据能绿。可复算测试 = `tests/test_f38b_smoke_discriminator.py`。

## random vs S3（决策逐字相同）

> random and S3 are DECISION-IDENTICAL by construction: arms.arm_random and arms.arm_s3 both draw the same seeded rng.sample of the same target count (= len(S2@k=3)), so they differ ONLY by the propensity label (S3 records a propensity, random is null). random is therefore a same-density negative-control ALIAS of S3, NOT an independent strategy; 'oracle > random' is NOT an independent control over S3.

## 取代关系（SUPERSEDED）

> marker = **SUPERSEDED-BY-W4**；被取代的旧 run（保留不改）：test_reports/f38/f38b_w3_smoke_20261124T142500Z, test_reports/f38/f38b_w3_smoke_20261124T141618Z
> W3 smoke numbers (S0 coverage == 1.0 everywhere; S2 == 0; random decision-identical to S3) used the legacy global-ordinal distance with no same-session constraint and are superseded by this W4 run. The W3 evidence dirs are preserved UNMODIFIED as history; this W4 report is the current reading.


## 网格（臂 × d × 灾）

| arm | d | disaster | n | coverage | Wilson95_LB | A/B/C | recovery | false_prot | density | cost | fidelity | 四值 |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| S0 | 1 | crash | 21 | 0.2857 | 0.1381 | 6/6/6 | 1.0000 | 0.3571 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 1 | write_interrupt | 21 | 0.2857 | 0.1381 | 6/6/6 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 1 | storage_window | 21 | 0.2857 | 0.1381 | 6/6/6 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 1 | silent_corruption | 21 | 0.2857 | 0.1381 | 6/6/6 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 1 | event_loss | 21 | 0.2857 | 0.1381 | 6/6/6 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 2 | crash | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.3571 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 2 | write_interrupt | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 2 | storage_window | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 2 | silent_corruption | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 2 | event_loss | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 5 | crash | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.3571 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 5 | write_interrupt | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 5 | storage_window | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 5 | silent_corruption | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 5 | event_loss | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 10 | crash | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.3571 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 10 | write_interrupt | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S0 | 10 | storage_window | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 10 | silent_corruption | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.1429 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S0 | 10 | event_loss | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 0.0000 | 24.0000 | 0.8571 | PASS |
| S2@k=1 | 1 | crash | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.2857 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 1 | write_interrupt | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 1 | storage_window | 21 | 0.2857 | 0.1381 | 15/6/6 | 0.4000 | 0.1429 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 1 | silent_corruption | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0714 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 1 | event_loss | 21 | 0.7143 | 0.5004 | 15/15/15 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 2 | crash | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.2857 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 2 | write_interrupt | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 2 | storage_window | 21 | 0.7143 | 0.5004 | 18/15/15 | 0.8333 | 0.1429 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 2 | silent_corruption | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0714 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 2 | event_loss | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 5 | crash | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.2857 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 5 | write_interrupt | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 5 | storage_window | 21 | 0.7143 | 0.5004 | 18/15/15 | 0.8333 | 0.1429 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 5 | silent_corruption | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0714 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 5 | event_loss | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 10 | crash | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.2857 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 10 | write_interrupt | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=1 | 10 | storage_window | 21 | 0.7143 | 0.5004 | 18/15/15 | 0.8333 | 0.1429 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 10 | silent_corruption | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0714 | 3.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=1 | 10 | event_loss | 21 | 0.8571 | 0.6536 | 18/18/18 | 1.0000 | 0.0000 | 3.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 1 | crash | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.5000 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 1 | write_interrupt | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 1 | storage_window | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 1 | silent_corruption | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 1 | event_loss | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 2 | crash | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.5000 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 2 | write_interrupt | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 2 | storage_window | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 2 | silent_corruption | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 2 | event_loss | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 5 | crash | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.5000 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 5 | write_interrupt | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 5 | storage_window | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 5 | silent_corruption | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 5 | event_loss | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 10 | crash | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.5000 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 10 | write_interrupt | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S2@k=3 | 10 | storage_window | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 10 | silent_corruption | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0714 | 0.0000 | 24.0000 | 1.0000 | PASS |
| S2@k=3 | 10 | event_loss | 21 | 0.0000 | 0.0000 | 0/0/0 | — | 0.0000 | 0.0000 | 24.0000 | 0.9286 | PASS |
| S3 | 1 | crash | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 1 | write_interrupt | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 1 | storage_window | 21 | 0.3333 | 0.1719 | 8/7/7 | 0.8750 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 1 | silent_corruption | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 1 | event_loss | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 2 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 2 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 2 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 2 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 2 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 5 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 5 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 5 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 5 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 5 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 10 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 10 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| S3 | 10 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 10 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| S3 | 10 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| oracle | 1 | crash | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.2684 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 1 | write_interrupt | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 1 | storage_window | 21 | 0.7143 | 0.5004 | 21/15/15 | 0.7143 | 0.1472 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 1 | silent_corruption | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0303 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 1 | event_loss | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 2 | crash | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.2684 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 2 | write_interrupt | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 2 | storage_window | 21 | 0.7143 | 0.5004 | 21/15/15 | 0.7143 | 0.1472 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 2 | silent_corruption | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0303 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 2 | event_loss | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 5 | crash | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.2684 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 5 | write_interrupt | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 5 | storage_window | 21 | 0.7143 | 0.5004 | 21/15/15 | 0.7143 | 0.1472 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 5 | silent_corruption | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0303 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 5 | event_loss | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 10 | crash | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.2684 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 10 | write_interrupt | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| oracle | 10 | storage_window | 21 | 0.7143 | 0.5004 | 21/15/15 | 0.7143 | 0.1472 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 10 | silent_corruption | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0303 | 3.1250 | 24.0000 | 1.0000 | PASS |
| oracle | 10 | event_loss | 21 | 1.0000 | 0.8454 | 21/21/21 | 1.0000 | 0.0000 | 3.1250 | 24.0000 | 0.9697 | PASS |
| random | 1 | crash | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 1 | write_interrupt | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 1 | storage_window | 21 | 0.3333 | 0.1719 | 8/7/7 | 0.8750 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 1 | silent_corruption | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 1 | event_loss | 21 | 0.3810 | 0.2075 | 8/8/8 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 2 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 2 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 2 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 2 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 2 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 5 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 5 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 5 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 5 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 5 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 10 | crash | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.3254 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 10 | write_interrupt | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |
| random | 10 | storage_window | 21 | 0.3810 | 0.2075 | 9/8/8 | 0.8889 | 0.1825 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 10 | silent_corruption | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.1587 | 0.0000 | 20.0000 | 1.0000 | PASS |
| random | 10 | event_loss | 21 | 0.4286 | 0.2447 | 9/9/9 | 1.0000 | 0.0000 | 0.0000 | 20.0000 | 0.8413 | PASS |

## oracle vs random / S0（逐档，配对 bootstrap 95% CI）

| d | disaster | oracle | random | S0 | Δ(o-r) | CI(o-r) | Δ(o-s0) | CI(o-s0) | >both |
|---|---|---:|---:|---:|---:|---|---:|---|---|
| 1 | crash | 1.0000 | 0.3810 | 0.2857 | 0.6190 | [0.428571, 0.809524] | 0.7143 | [0.52381, 0.904762] | True |
| 1 | write_interrupt | 1.0000 | 0.3810 | 0.2857 | 0.6190 | [0.428571, 0.809524] | 0.7143 | [0.52381, 0.904762] | True |
| 1 | storage_window | 0.7143 | 0.3333 | 0.2857 | 0.3810 | [0.142857, 0.619048] | 0.4286 | [0.238095, 0.619048] | True |
| 1 | silent_corruption | 1.0000 | 0.3810 | 0.2857 | 0.6190 | [0.428571, 0.809524] | 0.7143 | [0.52381, 0.904762] | True |
| 1 | event_loss | 1.0000 | 0.3810 | 0.2857 | 0.6190 | [0.428571, 0.809524] | 0.7143 | [0.52381, 0.904762] | True |
| 2 | crash | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 2 | write_interrupt | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 2 | storage_window | 0.7143 | 0.3810 | 0.7143 | 0.3333 | [0.095238, 0.571429] | 0.0000 | [0.0, 0.0] | False |
| 2 | silent_corruption | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 2 | event_loss | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 5 | crash | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 5 | write_interrupt | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 5 | storage_window | 0.7143 | 0.3810 | 0.7143 | 0.3333 | [0.095238, 0.571429] | 0.0000 | [0.0, 0.0] | False |
| 5 | silent_corruption | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 5 | event_loss | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 10 | crash | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 10 | write_interrupt | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 10 | storage_window | 0.7143 | 0.3810 | 0.7143 | 0.3333 | [0.095238, 0.571429] | 0.0000 | [0.0, 0.0] | False |
| 10 | silent_corruption | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |
| 10 | event_loss | 1.0000 | 0.4286 | 0.7143 | 0.5714 | [0.333333, 0.761905] | 0.2857 | [0.095238, 0.47619] | True |

## 明确未跑 / 边界（不得当产品结论）

- real kernel / bridge / Cherry / any port
- the 1495 batch (5 must-protect x 299)
- any G3 / G2-G7 gate
- any causal / propensity-based effect claim
- product-path wiring (cui/** untouched)

## 注意事项（口径）

- Synthetic fixture only — screening, not G3 pass, not coverage 达标.
- W4 fixture adds no-success-write windows and varied per-window success phases (step 1/2/3) so S0 coverage is strictly < 1 on this fixture (headroom restored); the W3 ceiling saturation (S0 == oracle == 1.0) is fixed by the §4.1 distance metric, not by changing any threshold.
- S2@k=1 and S2@k=3 are reported separately. k=1 decides at every step so its counted points are abundant; k=3 decides every 3rd step and now hits a success step only in windows whose success phase aligns to step 3 -> its counted count is engine/fixture-dependent, not a strategy verdict.
- random == S3 decision-for-decision (same seeded sample); random is a same-density negative-control alias of S3, not an independent strategy.
- cost is a fixture proxy (per-window max cumulative logical bytes); the fixture carries no per-checkpoint metadata bytes.
- n=21 per cell is 7 inject seqs x 3 seeds over ONE deterministic fixture; paired CIs are within-trace variance, not cross-trace statistical inference.

## 残差

- The J-faithful metric now produces headroom (S0 coverage strictly < 1 on this fixture). Whether oracle is STRICTLY better on every (d, disaster) cell under the §5 CI rule is reported honestly per cell; any tie/fail is a bench/metric limitation on that cell, not a strategy verdict.
- fault injection is a deterministic *model* on records; it does not tear real journal/blob/ROOT/checkpoint files.
- cost/fidelity are fixture proxies, not measured production quantities.
- N=21 per cell on a single deterministic fixture: paired CIs are within-trace variance; no cross-trace statistical inference is made.

---
**合成筛查，非产品结论，非 G3**
