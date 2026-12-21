# f38-b W47 v2 instrument — summary

- status: **completed**
- elapsed_s: 0.314
- seeds: 40   deadline_s: 240.0
- claim cap: model-conditional / instrument-only (no product red/green, no closed G3/G4/G5)
- not frozen / does not close G3/G4/G5

## Red-first two-run self-test

| criterion | GREEN | RED-raised | pair_ok |
|---|---|---|---|
| C1_loss_magnitude_not_existence | True | True | True |
| C2_two_calibers_session_start_vs_ceiling | True | True | True |
| C3_reindex_empty_window_zero_distance | True | True | True |
| C4_risk_conditioned_hazard_monotone | True | True | True |
| C5_y_phys_non_degenerate_label | True | True | True |
| C6_old_vs_new_discriminate | True | True | True |
| C7_placement_truth_leak_guard | True | True | True |

_all_pairs_ok = True_

# W15 pooled S2 (primary)

## W15 S2

canvas: {"n_windows": 35, "n_working_windows": 20, "n_empty_windows": 15, "n_disaster_points": 94, "n_sessions": 10}

### old (existence, d in windows) vs new (P(L<=d), d in write steps)

| placement | old d1 | old d3 | old d6 | old d12 | new P(L<=1) | P(L<=3) | P(L<=6) | P(L<=12) | meanL |
|---|---|---|---|---|---|---|---|---|---|
| oracle_full | 0.8298 | 0.8936 | 0.8936 | 0.8936 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0 |
| close | 0.1064 | 0.4894 | 0.4894 | 0.4894 | 0.2128 | 0.5426 | 0.9362 | 1.0000 | 3.5745 |
| front | 0.8298 | 0.8936 | 0.8936 | 0.8936 | 0.3085 | 0.6170 | 0.9468 | 1.0000 | 3.1383 |
| uniform | 0.5638 | 0.7128 | 0.7128 | 0.7128 | 0.3085 | 0.7553 | 0.9468 | 1.0000 | 2.7021 |

### reindex: original window_index vs workload-reindexed

- close: old d1=0.1064 d2=0.2340 | reindexed d1=0.4894 d2=0.4894
- front: old d1=0.8298 d2=0.8511 | reindexed d1=0.8936 d2=0.8936

### crash placement: uniform vs danger-front (core effect)

| mode|tier | P(L<=1) uni | P(L<=1) danger | gap(d1) | meanL uni | meanL danger | meanL gap | dense meanL gap | dense gap d1 |
|---|---|---|---|---|---|---|---|---|
| uniform_crash|low | 0.3264 | 0.2720 | -0.0544 | 3.1040 | 3.2864 | -0.1824 | -0.2459 | -0.0697 |
| uniform_crash|medium | 0.3402 | 0.2673 | -0.0729 | 3.1421 | 3.2897 | -0.1477 | -0.1962 | -0.081 |
| uniform_crash|high | 0.3006 | 0.2117 | -0.089 | 3.3129 | 3.6380 | -0.3252 | -0.387 | -0.0959 |
| risk_conditioned|low | 0.3211 | 0.2947 | -0.0263 | 3.1092 | 3.2316 | -0.1224 | -0.1868 | -0.0398 |
| risk_conditioned|medium | 0.2840 | 0.3528 | 0.0688 | 3.2249 | 3.1926 | 0.0324 | -0.0188 | 0.0563 |
| risk_conditioned|high | 0.2816 | 0.3665 | 0.0848 | 3.2267 | 3.1412 | 0.0855 | 0.0379 | 0.0701 |

# W40b S2k3 (secondary)

## W40b S2k3

canvas: {"n_windows": 10, "n_working_windows": 7, "n_empty_windows": 3, "n_points": 11, "n_sessions": 2}

### old (existence, d in windows) vs new (P(L<=d), d in write steps)

| placement | old d1 | old d3 | old d6 | old d12 | new P(L<=1) | P(L<=3) | P(L<=6) | P(L<=12) | meanL |
|---|---|---|---|---|---|---|---|---|---|
| oracle_full | 0.8182 | 0.8182 | 0.8182 | 0.8182 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0 |
| close | 0.6364 | 0.6364 | 0.6364 | 0.6364 | 0.6364 | 1.0000 | 1.0000 | 1.0000 | 1.4545 |
| front | 0.8182 | 0.8182 | 0.8182 | 0.8182 | 0.6364 | 1.0000 | 1.0000 | 1.0000 | 1.4545 |
| uniform | 0.6364 | 0.6364 | 0.6364 | 0.6364 | 0.6364 | 1.0000 | 1.0000 | 1.0000 | 1.4545 |

### reindex: original window_index vs workload-reindexed

- close: old d1=0.6364 d2=0.6364 | reindexed d1=0.6364 d2=0.6364
- front: old d1=0.8182 d2=0.8182 | reindexed d1=0.8182 d2=0.8182

### crash placement: uniform vs danger-front (core effect)

| mode|tier | P(L<=1) uni | P(L<=1) danger | gap(d1) | meanL uni | meanL danger | meanL gap | dense meanL gap | dense gap d1 |
|---|---|---|---|---|---|---|---|---|
| uniform_crash|low | 0.7432 | 0.7027 | -0.0405 | 1.3919 | 1.4054 | -0.0135 | -0.0909 | -0.0909 |
| uniform_crash|medium | 0.7656 | 0.7031 | -0.0625 | 1.3594 | 1.3750 | -0.0156 | 0.0 | -0.0526 |
| uniform_crash|high | 0.7632 | 0.6842 | -0.0789 | 1.3684 | 1.4211 | -0.0526 | -0.0714 | -0.0714 |
| risk_conditioned|low | 0.7353 | 0.7059 | -0.0294 | 1.3824 | 1.3922 | -0.0098 | -0.0333 | -0.0333 |
| risk_conditioned|medium | 0.6601 | 0.6601 | 0.0 | 1.4837 | 1.4575 | 0.0261 | 0.0444 | 0.0222 |
| risk_conditioned|high | 0.6331 | 0.6686 | 0.0355 | 1.5148 | 1.4379 | 0.0769 | 0.1852 | 0.1111 |

# W40b S3 (secondary)

## W40b S3

canvas: {"n_windows": 13, "n_working_windows": 10, "n_empty_windows": 3, "n_points": 19, "n_sessions": 3}

### old (existence, d in windows) vs new (P(L<=d), d in write steps)

| placement | old d1 | old d3 | old d6 | old d12 | new P(L<=1) | P(L<=3) | P(L<=6) | P(L<=12) | meanL |
|---|---|---|---|---|---|---|---|---|---|
| oracle_full | 0.8421 | 0.8421 | 0.8421 | 0.8421 | 0.8421 | 1.0000 | 1.0000 | 1.0000 | 1.1579 |
| close | 0.6316 | 0.6316 | 0.6316 | 0.6316 | 0.2632 | 0.7368 | 0.9474 | 1.0000 | 2.7368 |
| front | 0.8421 | 0.8421 | 0.8421 | 0.8421 | 0.4211 | 0.7895 | 1.0000 | 1.0000 | 2.3684 |
| uniform | 0.6842 | 0.6842 | 0.6842 | 0.6842 | 0.3684 | 0.8947 | 1.0000 | 1.0000 | 2.1053 |

### reindex: original window_index vs workload-reindexed

- close: old d1=0.6316 d2=0.6316 | reindexed d1=0.6316 d2=0.6316
- front: old d1=0.8421 d2=0.8421 | reindexed d1=0.8421 d2=0.8421

### crash placement: uniform vs danger-front (core effect)

| mode|tier | P(L<=1) uni | P(L<=1) danger | gap(d1) | meanL uni | meanL danger | meanL gap | dense meanL gap | dense gap d1 |
|---|---|---|---|---|---|---|---|---|
| uniform_crash|low | 0.4400 | 0.4240 | -0.016 | 2.2640 | 2.5120 | -0.2480 | -0.4167 | -0.0833 |
| uniform_crash|medium | 0.4537 | 0.3889 | -0.0648 | 2.2315 | 2.5185 | -0.2870 | -0.4194 | -0.1452 |
| uniform_crash|high | 0.3968 | 0.3492 | -0.0476 | 2.3333 | 2.5873 | -0.2540 | -0.2895 | -0.1053 |
| risk_conditioned|low | 0.4313 | 0.4750 | 0.0437 | 2.3000 | 2.3375 | -0.0375 | -0.0833 | 0.0119 |
| risk_conditioned|medium | 0.4271 | 0.5578 | 0.1307 | 2.3116 | 2.0553 | 0.2563 | 0.3763 | 0.1398 |
| risk_conditioned|high | 0.4486 | 0.6270 | 0.1784 | 2.1892 | 1.8432 | 0.3459 | 0.6216 | 0.2432 |
