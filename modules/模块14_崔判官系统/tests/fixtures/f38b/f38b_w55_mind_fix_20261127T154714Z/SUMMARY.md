# W55 leaf1 — 最小密度表 (model-conditional)

> claim: model-conditional (v3 hazard rho=0.50); NOT real-world; NOT causal; NOT closure

- status: **completed**  wall_ok: **True**  elapsed: 40.80s  rss: 52.4 MB
- seeds: {"canvas_seeds": [20261127, 20261128, 20261129], "n_steps": 128, "R_mc": 400, "crash_seed": 20261127, "rho": 0.5, "q_tag": "W55S3", "z": 1.959963984540054, "tiers": ["low", "medium", "high"], "ds": [1, 2, 3, 5, 10], "alphas": [0.01, 0.05, 0.1]}
- command: `python run_leaf1.py --out D:\eureka_agent\test_reports\f38\f38b_w55_mind_fix_20261127T154714Z --prev-result D:\eureka_agent\test_reports\f38\f38b_w55_mind_20261127T152606Z\result.json`

符号：`*` = 达标且 density < 1/(d+1)（低于结构临界线）；`!` = 未达标/不可判定；无标记 = 达标但未低于线。

## 红先证 (two-run)

| case | raised AssertionError | detail / value |
|---|---|---|
| RED1 | True | RED1 FALSE CLAIM confirmed-false: density 0.148438 < 1/(d+1)=0.166667 but protection=0.859375 != 1.0 (stride=7). Detail: protected fraction (d+1)/s=(d1+1)/s1=6/7<1. |
| RED2 | True | RED2 FALSE CLAIM confirmed-false: no stride s with density<1/(d+1) and protection==1 at alpha=0; even-spacing min full-protection density = ceil(n/(d+1))/n = 22/128 = 0.171875 >= 1/(d+1)=0.166667. |
| GREEN | raised=False passed=True | stride d+1 protection==1; below-line stride precondition holds (medium-tier empirical below-line cell recorded separately) |
| GREEN below-line (medium d=10 a=0.10) | meets=达标 below_ref=True | density=0.0859 ref=0.0909 stride=12.0 |

## tier = low (pooled crash events per canvas=[14735, 14869, 14184])

### 最小密度表 — tier=low, alpha=0.01

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.9027 | (未达标) | 0.8646 | 0.4922* | 0.4922* | 0.5000 | 0.4950 |
| 2 | 0.3359 | 0.7890 | (未达标) | 0.7240 | 0.3281* | 0.3281* | 0.3333 | 0.3300 |
| 3 | 0.2500 | 0.6917 | 0.6845 | 0.5938 | 0.2422* | 0.2422* | 0.2500 | 0.2475 |
| 5 | 0.1719 | 0.5404 | 0.5438 | 0.2786 | 0.1641* | 0.1641* | 0.1667 | 0.1650 |
| 10 | 0.0938 | 0.3402 | 0.3491 | 0.1302 | 0.0859* | 0.0859* | 0.0909 | 0.0900 |

### 最小密度表 — tier=low, alpha=0.05

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.7803 | (未达标) | 0.7812 | 0.4688* | 0.4766* | 0.5000 | 0.4750 |
| 2 | 0.3359 | 0.6337 | 0.6315 | 0.5599 | 0.3125* | 0.3125* | 0.3333 | 0.3167 |
| 3 | 0.2500 | 0.5289 | 0.5407 | 0.3620 | 0.2344* | 0.2344* | 0.2500 | 0.2375 |
| 5 | 0.1719 | 0.3921 | 0.4039 | 0.2552 | 0.1562* | 0.1562* | 0.1667 | 0.1583 |
| 10 | 0.0938 | 0.2361 | 0.2411 | 0.1094 | 0.0859* | 0.0859* | 0.0909 | 0.0864 |

### 最小密度表 — tier=low, alpha=0.10

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.6870 | 0.6879 | 0.6380 | 0.4375* | 0.4531* | 0.5000 | 0.4500 |
| 2 | 0.3359 | 0.5375 | 0.5416 | 0.4062 | 0.2891* | 0.2969* | 0.3333 | 0.3000 |
| 3 | 0.2500 | 0.4411 | 0.4500 | 0.2786 | 0.2188* | 0.2266* | 0.2500 | 0.2250 |
| 5 | 0.1719 | 0.3179 | 0.3261 | 0.1927 | 0.1406* | 0.1484* | 0.1667 | 0.1500 |
| 10 | 0.0859* | 0.1863 | 0.1860 | 0.0833* | 0.0781* | 0.0781* | 0.0909 | 0.0818 |

## tier = medium (pooled crash events per canvas=[15274, 15294, 14731])

### 最小密度表 — tier=medium, alpha=0.01

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.9044 | (未达标) | 0.8646 | 0.4922* | 0.4922* | 0.5000 | 0.4950 |
| 2 | 0.3359 | 0.7934 | (未达标) | 0.7240 | 0.3281* | 0.3281* | 0.3333 | 0.3300 |
| 3 | 0.2500 | 0.6831 | 0.6748 | 0.5599 | 0.2422* | 0.2422* | 0.2500 | 0.2475 |
| 5 | 0.1719 | 0.5325 | 0.5467 | 0.2786 | 0.1641* | 0.1641* | 0.1667 | 0.1650 |
| 10 | 0.0938 | 0.3426 | 0.3520 | 0.1302 | 0.0859* | 0.0859* | 0.0909 | 0.0900 |

### 最小密度表 — tier=medium, alpha=0.05

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.7806 | (未达标) | 0.7656 | 0.4688* | 0.4766* | 0.5000 | 0.4750 |
| 2 | 0.3359 | 0.6367 | 0.6297 | 0.4896 | 0.3125* | 0.3125* | 0.3333 | 0.3167 |
| 3 | 0.2500 | 0.5281 | 0.5350 | 0.3307 | 0.2344* | 0.2344* | 0.2500 | 0.2375 |
| 5 | 0.1719 | 0.3957 | 0.4039 | 0.2552 | 0.1562* | 0.1562* | 0.1667 | 0.1583 |
| 10 | 0.0938 | 0.2362 | 0.2372 | 0.1094 | 0.0859* | 0.0859* | 0.0909 | 0.0864 |

### 最小密度表 — tier=medium, alpha=0.10

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.6890 | 0.6793 | 0.6224 | 0.4375* | 0.4531* | 0.5000 | 0.4500 |
| 2 | 0.3359 | 0.5396 | 0.5377 | 0.3906 | 0.2891* | 0.2969* | 0.3333 | 0.3000 |
| 3 | 0.2500 | 0.4386 | 0.4455 | 0.2786 | 0.2188* | 0.2266* | 0.2500 | 0.2250 |
| 5 | 0.1719 | 0.3162 | 0.3228 | 0.1927 | 0.1406* | 0.1484* | 0.1667 | 0.1500 |
| 10 | 0.0859* | 0.1852 | 0.1885 | 0.0833* | 0.0781* | 0.0781* | 0.0909 | 0.0818 |

## tier = high (pooled crash events per canvas=[12979, 12770, 12076])

### 最小密度表 — tier=high, alpha=0.01

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.9036 | (未达标) | 0.8646 | 0.4922* | 0.5000 | 0.5000 | 0.4950 |
| 2 | 0.3359 | 0.7903 | (未达标) | 0.7240 | 0.3281* | 0.3281* | 0.3333 | 0.3300 |
| 3 | 0.2500 | 0.6907 | 0.6734 | 0.5938 | 0.2422* | 0.2500 | 0.2500 | 0.2475 |
| 5 | 0.1719 | 0.5435 | 0.5411 | 0.2786 | 0.1641* | 0.1641* | 0.1667 | 0.1650 |
| 10 | 0.0938 | 0.3447 | 0.3522 | 0.1302 | 0.0859* | 0.0859* | 0.0909 | 0.0900 |

### 最小密度表 — tier=high, alpha=0.05

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.7820 | (未达标) | 0.7552 | 0.4609* | 0.4766* | 0.5000 | 0.4750 |
| 2 | 0.3359 | 0.6367 | 0.6278 | 0.5182 | 0.3047* | 0.3125* | 0.3333 | 0.3167 |
| 3 | 0.2500 | 0.5294 | 0.5354 | 0.3307 | 0.2266* | 0.2344* | 0.2500 | 0.2375 |
| 5 | 0.1719 | 0.3954 | 0.4008 | 0.2552 | 0.1562* | 0.1562* | 0.1667 | 0.1583 |
| 10 | 0.0938 | 0.2388 | 0.2404 | 0.1094 | 0.0781* | 0.0859* | 0.0909 | 0.0864 |

### 最小密度表 — tier=high, alpha=0.10

| d | uniform_even | jitter_uniform | q_tilt | x_hazard | oracle | spacing_blind | ref_line | alpha_band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.6893 | 0.6772 | 0.6224 | 0.4297* | 0.4531* | 0.5000 | 0.4500 |
| 2 | 0.3359 | 0.5402 | 0.5362 | 0.3906 | 0.2891* | 0.2969* | 0.3333 | 0.3000 |
| 3 | 0.2500 | 0.4410 | 0.4460 | 0.2786 | 0.2109* | 0.2266* | 0.2500 | 0.2250 |
| 5 | 0.1719 | 0.3181 | 0.3209 | 0.1927 | 0.1406* | 0.1484* | 0.1667 | 0.1500 |
| 10 | 0.0859* | 0.1853 | 0.1872 | 0.0833* | 0.0781* | 0.0781* | 0.0909 | 0.0818 |

## 修复记录 (fix_record)

- bug: dp_cache keyed by k only, shared across oracle & spacing_blind
- root_cause: _curve_dp read dp_cache[k] written by oracle before spacing_blind ran (same (tier,d) cache dict)
- fix: key changed to (which, k) so each strategy computes independently
- min_density_equal: **False** (cells_compared=45, diff_count=20)
- same_density_protection_equal: **False** (density_points_matched=96, diff_count=81)
- oracle_unchanged_sanity (bug only polluted spacing_blind): **True**
- medium alpha=0.10 spacing_blind old(buggy=oracle) vs new(真):
  | d | old(buggy=oracle) | new(真) | oracle(unchanged) | changed |
  |---|---|---|---|---|
  | 1 | 0.4375 | 0.453125 | 0.4375 | True |
  | 2 | 0.2890625 | 0.296875 | 0.2890625 | True |
  | 3 | 0.21875 | 0.2265625 | 0.21875 | True |
  | 5 | 0.140625 | 0.1484375 | 0.140625 | True |
  | 10 | 0.078125 | 0.078125 | 0.078125 | False |
- min-density diffs (first 20): [{"tier": "low", "d": 1, "alpha": 0.05, "oracle_density": 0.46875, "spacing_density": 0.4765625, "diff": -0.0078125}, {"tier": "low", "d": 1, "alpha": 0.1, "oracle_density": 0.4375, "spacing_density": 0.453125, "diff": -0.015625}, {"tier": "low", "d": 2, "alpha": 0.1, "oracle_density": 0.2890625, "spacing_density": 0.296875, "diff": -0.0078125}, {"tier": "low", "d": 3, "alpha": 0.1, "oracle_density": 0.21875, "spacing_density": 0.2265625, "diff": -0.0078125}, {"tier": "low", "d": 5, "alpha": 0.1, "oracle_density": 0.140625, "spacing_density": 0.1484375, "diff": -0.0078125}, {"tier": "medium", "d": 1, "alpha": 0.05, "oracle_density": 0.46875, "spacing_density": 0.4765625, "diff": -0.0078125}, {"tier": "medium", "d": 1, "alpha": 0.1, "oracle_density": 0.4375, "spacing_density": 0.453125, "diff": -0.015625}, {"tier": "medium", "d": 2, "alpha": 0.1, "oracle_density": 0.2890625, "spacing_density": 0.296875, "diff": -0.0078125}, {"tier": "medium", "d": 3, "alpha": 0.1, "oracle_density": 0.21875, "spacing_density": 0.2265625, "diff": -0.0078125}, {"tier": "medium", "d": 5, "alpha": 0.1, "oracle_density": 0.140625, "spacing_density": 0.1484375, "diff": -0.0078125}, {"tier": "high", "d": 1, "alpha": 0.01, "oracle_density": 0.4921875, "spacing_density": 0.5, "diff": -0.0078125}, {"tier": "high", "d": 1, "alpha": 0.05, "oracle_density": 0.4609375, "spacing_density": 0.4765625, "diff": -0.015625}, {"tier": "high", "d": 1, "alpha": 0.1, "oracle_density": 0.4296875, "spacing_density": 0.453125, "diff": -0.0234375}, {"tier": "high", "d": 2, "alpha": 0.05, "oracle_density": 0.3046875, "spacing_density": 0.3125, "diff": -0.0078125}, {"tier": "high", "d": 2, "alpha": 0.1, "oracle_density": 0.2890625, "spacing_density": 0.296875, "diff": -0.0078125}, {"tier": "high", "d": 3, "alpha": 0.01, "oracle_density": 0.2421875, "spacing_density": 0.25, "diff": -0.0078125}, {"tier": "high", "d": 3, "alpha": 0.05, "oracle_density": 0.2265625, "spacing_density": 0.234375, "diff": -0.0078125}, {"tier": "high", "d": 3, "alpha": 0.1, "oracle_density": 0.2109375, "spacing_density": 0.2265625, "diff": -0.015625}, {"tier": "high", "d": 5, "alpha": 0.1, "oracle_density": 0.140625, "spacing_density": 0.1484375, "diff": -0.0078125}, {"tier": "high", "d": 10, "alpha": 0.05, "oracle_density": 0.078125, "spacing_density": 0.0859375, "diff": -0.0078125}]

## 逐格核对打点数

- count_check failures: **0** (each cell asserts per-canvas `sum(per_window_counts)==ckpts` and `density==ckpts/n`; random uses `ckpts_total/(R*n)`).

## Anomalies

- none

## Three-valued status

- 已证实 (established, model-conditional): the minimal densities, Wilson intervals and below/above-line flags in `result.json`, under the declared v3 crash model (rho=0.50) and frozen group baseline.
- 未证实 (not established): real-world crash behaviour; causal claims; any product-availability claim; closure.
- 当前不可判定 (undecidable here): closed-loop / q-value lift (leaf2 scope); heterogeneous-rho sweep (leaf2 scope).
- **No closure claim.**