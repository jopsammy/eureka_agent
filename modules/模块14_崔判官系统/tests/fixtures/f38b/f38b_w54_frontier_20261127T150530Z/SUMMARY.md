# W54 leaf1 — Density-Protection Frontier (model-conditional)

> claim: model-conditional (v3 hazard rho=0.50); NOT real-world; NOT closure

- status: **completed**  wall_ok: **True**  elapsed: 2.84s  rss: 47.5 MB
- seed: {"canvas_seed": 20261127, "crash_seed": 20261127, "rho": 0.5, "R_mc": 500, "bootstrap_B": 2000, "n_steps": 48, "session_id": "w54syn_48_20261127_S3"}
- session: w54syn_48_20261127_S3  n=48
- command: `python run_leaf1.py --base D:\eureka_agent\test_reports\f38 --out D:\eureka_agent\test_reports\f38\f38b_w54_frontier_20261127T150530Z`

## Red-first proof (two-run)

| case | raised AssertionError | detail |
|---|---|---|
| RED1 | True | RED1 non-dense uniform p=0.5 d=0 protection should NOT be 1.0 (got 0.5208) |
| RED2 | True | RED2 zero-density d=0 protection should be 0.0 (got 0.0000) |
| GREEN | raised=False passed=True | dense d0 prot=1.0 |

## tier = low  (crash events=6675)

### X_hazard vs uniform-k (same density, paired bootstrap 95% CI)

| d | rho(density) | X_hazard prot | uniform prot | diff | 95% CI | events |
|---|---|---|---|---|---|---|
| 1 | 0.312 | 0.6452 | 0.5437 | +0.1016 | [+0.0858, +0.1179] | 6675 |
| 2 | 0.167 | 0.5464 | 0.4419 | +0.1044 | [+0.0875, +0.1210] | 6675 |
| 3 | 0.125 | 0.5582 | 0.4494 | +0.1088 | [+0.0929, +0.1255] | 6675 |
| 5 | 0.083 | 0.5646 | 0.4688 | +0.0959 | [+0.0799, +0.1116] | 6675 |
| 10 | 0.042 | 0.5284 | 0.5149 | +0.0135 | [-0.0013, +0.0271] | 6675 |

### Density required to reach 90% / 95% of dense protection

| d | strategy | @0.90 | @0.95 |
|---|---|---|---|
| 1 | dense | 1.000 | 1.000 |
| 1 | uniform | 0.685 | 0.784 |
| 1 | x_hazard | 0.557 | 0.613 |
| 1 | x_q_tilt | 0.587 | 0.650 |
| 1 | oracle_placement | 0.431 | 0.466 |
| 1 | spacing_blind | 0.436 | 0.468 |
| 2 | dense | 1.000 | 1.000 |
| 2 | uniform | 0.542 | 0.635 |
| 2 | x_hazard | 0.356 | 0.404 |
| 2 | x_q_tilt | 0.486 | 0.557 |
| 2 | oracle_placement | 0.278 | 0.309 |
| 2 | spacing_blind | 0.281 | 0.303 |
| 3 | dense | 1.000 | 1.000 |
| 3 | uniform | 0.432 | 0.525 |
| 3 | x_hazard | 0.253 | 0.277 |
| 3 | x_q_tilt | 0.394 | 0.479 |
| 3 | oracle_placement | 0.204 | 0.226 |
| 3 | spacing_blind | 0.205 | 0.226 |
| 5 | dense | 1.000 | 1.000 |
| 5 | uniform | 0.300 | 0.385 |
| 5 | x_hazard | 0.162 | 0.176 |
| 5 | x_q_tilt | 0.283 | 0.350 |
| 5 | oracle_placement | 0.129 | 0.139 |
| 5 | spacing_blind | 0.132 | 0.140 |
| 10 | dense | 1.000 | 1.000 |
| 10 | uniform | 0.177 | 0.241 |
| 10 | x_hazard | 0.087 | 0.097 |
| 10 | x_q_tilt | 0.158 | 0.199 |
| 10 | oracle_placement | 0.082 | 0.093 |
| 10 | spacing_blind | 0.070 | 0.077 |

### Pareto frontier (density low / protection high, non-dominated)

- d=1: uniform(0.020,0.059), oracle_placement(0.021,0.072), oracle_placement(0.042,0.121), x_q_tilt(0.099,0.208), uniform(0.103,0.218), oracle_placement(0.104,0.266), oracle_placement(0.146,0.355), x_hazard(0.188,0.395), oracle_placement(0.208,0.484), oracle_placement(0.292,0.654), oracle_placement(0.396,0.848), oracle_placement(0.500,1.000), spacing_blind(0.500,1.000)
- d=3: uniform(0.020,0.138), oracle_placement(0.021,0.162), spacing_blind(0.021,0.162), oracle_placement(0.042,0.254), x_q_tilt(0.099,0.387), uniform(0.103,0.396), oracle_placement(0.104,0.524), x_hazard(0.125,0.558), oracle_placement(0.146,0.698), x_hazard(0.188,0.764), oracle_placement(0.208,0.915), oracle_placement(0.250,1.000), spacing_blind(0.250,1.000)
- d=10: uniform(0.020,0.389), spacing_blind(0.021,0.471), oracle_placement(0.042,0.712), spacing_blind(0.083,1.000)

### Checkpoint-count verification

- DP cells: 52/120 passed (realised == C); failed=68, fail_by_d={1: 8, 2: 12, 3: 14, 5: 15, 10: 19}, fail_cells_all_full_protection=True
- DP note: Frozen DP (instrument._dp_inclusive) returns <= C points: it is < C only when full coverage (protection=1.0) is reached with fewer checkpoints. Verified that forcing to exact C leaves protection unchanged (coverage saturated). Hence realised==C holds in the sub-unity protection region; density=realised/n is the minimal full-protection density there. NOT silently changed; flagged for group lead adjudication.
- qtilt saturation (expected p-clip, informational): [{'target': 0.8, 'realised': 0.6484583333333334}, {'target': 0.9, 'realised': 0.675875}, {'target': 1.0, 'realised': 0.685375}]
- X_hazard calibration per-window counts:
  - d=1 theta=0.88092 density=0.312 ckpts=15 prot=0.6452 EL_hat=1.024 per_window=[0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 2, 2, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1]
  - d=2 theta=1.60645 density=0.167 ckpts=8 prot=0.5464 EL_hat=2.063 per_window=[0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0]
  - d=3 theta=2.35585 density=0.125 ckpts=6 prot=0.5582 EL_hat=3.011 per_window=[0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
  - d=5 theta=3.85780 density=0.083 ckpts=4 prot=0.5646 EL_hat=5.054 per_window=[0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0]
  - d=10 theta=7.83878 density=0.042 ckpts=2 prot=0.5284 EL_hat=10.339 per_window=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]

## tier = medium  (crash events=7154)

### X_hazard vs uniform-k (same density, paired bootstrap 95% CI)

| d | rho(density) | X_hazard prot | uniform prot | diff | 95% CI | events |
|---|---|---|---|---|---|---|
| 1 | 0.312 | 0.6431 | 0.5384 | +0.1047 | [+0.0888, +0.1211] | 7154 |
| 2 | 0.167 | 0.5429 | 0.4412 | +0.1018 | [+0.0867, +0.1173] | 7154 |
| 3 | 0.125 | 0.5440 | 0.4526 | +0.0914 | [+0.0751, +0.1071] | 7154 |
| 5 | 0.083 | 0.5732 | 0.4684 | +0.1048 | [+0.0896, +0.1202] | 7154 |
| 10 | 0.042 | 0.5164 | 0.5116 | +0.0048 | [-0.0091, +0.0175] | 7154 |

### Density required to reach 90% / 95% of dense protection

| d | strategy | @0.90 | @0.95 |
|---|---|---|---|
| 1 | dense | 1.000 | 1.000 |
| 1 | uniform | 0.698 | 0.782 |
| 1 | x_hazard | 0.554 | 0.610 |
| 1 | x_q_tilt | 0.583 | 0.638 |
| 1 | oracle_placement | 0.419 | 0.460 |
| 1 | spacing_blind | 0.438 | 0.469 |
| 2 | dense | 1.000 | 1.000 |
| 2 | uniform | 0.534 | 0.638 |
| 2 | x_hazard | 0.354 | 0.400 |
| 2 | x_q_tilt | 0.487 | 0.558 |
| 2 | oracle_placement | 0.275 | 0.305 |
| 2 | spacing_blind | 0.280 | 0.298 |
| 3 | dense | 1.000 | 1.000 |
| 3 | uniform | 0.427 | 0.525 |
| 3 | x_hazard | 0.256 | 0.278 |
| 3 | x_q_tilt | 0.393 | 0.476 |
| 3 | oracle_placement | 0.200 | 0.234 |
| 3 | spacing_blind | 0.205 | 0.225 |
| 5 | dense | 1.000 | 1.000 |
| 5 | uniform | 0.305 | 0.383 |
| 5 | x_hazard | 0.161 | 0.175 |
| 5 | x_q_tilt | 0.278 | 0.343 |
| 5 | oracle_placement | 0.128 | 0.139 |
| 5 | spacing_blind | 0.132 | 0.141 |
| 10 | dense | 1.000 | 1.000 |
| 10 | uniform | 0.176 | 0.233 |
| 10 | x_hazard | 0.086 | 0.096 |
| 10 | x_q_tilt | 0.158 | 0.195 |
| 10 | oracle_placement | 0.082 | 0.093 |
| 10 | spacing_blind | 0.071 | 0.077 |

### Pareto frontier (density low / protection high, non-dominated)

- d=1: x_q_tilt(0.018,0.055), oracle_placement(0.021,0.075), oracle_placement(0.042,0.131), x_q_tilt(0.099,0.206), uniform(0.102,0.211), oracle_placement(0.104,0.281), oracle_placement(0.146,0.376), x_hazard(0.188,0.399), oracle_placement(0.208,0.514), oracle_placement(0.292,0.691), oracle_placement(0.396,0.871), oracle_placement(0.500,1.000), spacing_blind(0.500,1.000)
- d=3: x_q_tilt(0.018,0.132), uniform(0.020,0.133), oracle_placement(0.021,0.166), oracle_placement(0.042,0.267), x_q_tilt(0.099,0.393), uniform(0.102,0.397), oracle_placement(0.104,0.548), oracle_placement(0.146,0.718), x_hazard(0.188,0.745), oracle_placement(0.208,0.927), spacing_blind(0.250,1.000)
- d=10: x_q_tilt(0.018,0.371), uniform(0.020,0.380), oracle_placement(0.021,0.481), oracle_placement(0.042,0.716), spacing_blind(0.083,1.000)

### Checkpoint-count verification

- DP cells: 53/120 passed (realised == C); failed=67, fail_by_d={1: 8, 2: 12, 3: 13, 5: 15, 10: 19}, fail_cells_all_full_protection=True
- DP note: Frozen DP (instrument._dp_inclusive) returns <= C points: it is < C only when full coverage (protection=1.0) is reached with fewer checkpoints. Verified that forcing to exact C leaves protection unchanged (coverage saturated). Hence realised==C holds in the sub-unity protection region; density=realised/n is the minimal full-protection density there. NOT silently changed; flagged for group lead adjudication.
- qtilt saturation (expected p-clip, informational): [{'target': 0.8, 'realised': 0.6466666666666666}, {'target': 0.9, 'realised': 0.6723333333333333}, {'target': 1.0, 'realised': 0.6865416666666667}]
- X_hazard calibration per-window counts:
  - d=1 theta=0.88092 density=0.312 ckpts=15 prot=0.6431 EL_hat=1.024 per_window=[0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 2, 2, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1]
  - d=2 theta=1.60645 density=0.167 ckpts=8 prot=0.5429 EL_hat=2.063 per_window=[0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0]
  - d=3 theta=2.35585 density=0.125 ckpts=6 prot=0.5440 EL_hat=3.011 per_window=[0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
  - d=5 theta=3.85780 density=0.083 ckpts=4 prot=0.5732 EL_hat=5.054 per_window=[0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0]
  - d=10 theta=7.83878 density=0.042 ckpts=2 prot=0.5164 EL_hat=10.339 per_window=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]

## tier = high  (crash events=5990)

### X_hazard vs uniform-k (same density, paired bootstrap 95% CI)

| d | rho(density) | X_hazard prot | uniform prot | diff | 95% CI | events |
|---|---|---|---|---|---|---|
| 1 | 0.312 | 0.6429 | 0.5336 | +0.1093 | [+0.0918, +0.1257] | 5990 |
| 2 | 0.167 | 0.5486 | 0.4427 | +0.1058 | [+0.0881, +0.1229] | 5990 |
| 3 | 0.125 | 0.5472 | 0.4501 | +0.0972 | [+0.0801, +0.1147] | 5990 |
| 5 | 0.083 | 0.5566 | 0.4715 | +0.0851 | [+0.0678, +0.1017] | 5990 |
| 10 | 0.042 | 0.5037 | 0.4920 | +0.0117 | [-0.0030, +0.0265] | 5990 |

### Density required to reach 90% / 95% of dense protection

| d | strategy | @0.90 | @0.95 |
|---|---|---|---|
| 1 | dense | 1.000 | 1.000 |
| 1 | uniform | 0.691 | 0.781 |
| 1 | x_hazard | 0.550 | 0.605 |
| 1 | x_q_tilt | 0.578 | 0.633 |
| 1 | oracle_placement | 0.409 | 0.455 |
| 1 | spacing_blind | 0.440 | 0.470 |
| 2 | dense | 1.000 | 1.000 |
| 2 | uniform | 0.531 | 0.634 |
| 2 | x_hazard | 0.350 | 0.395 |
| 2 | x_q_tilt | 0.478 | 0.554 |
| 2 | oracle_placement | 0.269 | 0.291 |
| 2 | spacing_blind | 0.280 | 0.297 |
| 3 | dense | 1.000 | 1.000 |
| 3 | uniform | 0.435 | 0.531 |
| 3 | x_hazard | 0.255 | 0.277 |
| 3 | x_q_tilt | 0.394 | 0.468 |
| 3 | oracle_placement | 0.198 | 0.219 |
| 3 | spacing_blind | 0.204 | 0.224 |
| 5 | dense | 1.000 | 1.000 |
| 5 | uniform | 0.307 | 0.386 |
| 5 | x_hazard | 0.161 | 0.175 |
| 5 | x_q_tilt | 0.282 | 0.351 |
| 5 | oracle_placement | 0.127 | 0.138 |
| 5 | spacing_blind | 0.133 | 0.141 |
| 10 | dense | 1.000 | 1.000 |
| 10 | uniform | 0.173 | 0.231 |
| 10 | x_hazard | 0.085 | 0.096 |
| 10 | x_q_tilt | 0.157 | 0.198 |
| 10 | oracle_placement | 0.068 | 0.076 |
| 10 | spacing_blind | 0.071 | 0.077 |

### Pareto frontier (density low / protection high, non-dominated)

- d=1: x_q_tilt(0.019,0.055), oracle_placement(0.021,0.078), oracle_placement(0.042,0.136), uniform(0.100,0.204), x_q_tilt(0.102,0.219), oracle_placement(0.104,0.295), oracle_placement(0.146,0.402), x_hazard(0.188,0.410), oracle_placement(0.208,0.543), oracle_placement(0.292,0.715), oracle_placement(0.396,0.885), oracle_placement(0.500,1.000), spacing_blind(0.500,1.000)
- d=3: x_q_tilt(0.019,0.131), oracle_placement(0.021,0.161), oracle_placement(0.042,0.263), uniform(0.100,0.389), x_q_tilt(0.102,0.398), oracle_placement(0.104,0.552), oracle_placement(0.146,0.733), x_hazard(0.188,0.750), oracle_placement(0.208,0.933), oracle_placement(0.250,1.000), spacing_blind(0.250,1.000)
- d=10: x_q_tilt(0.019,0.381), oracle_placement(0.021,0.495), oracle_placement(0.042,0.732), oracle_placement(0.083,1.000), spacing_blind(0.083,1.000)

### Checkpoint-count verification

- DP cells: 52/120 passed (realised == C); failed=68, fail_by_d={1: 8, 2: 12, 3: 14, 5: 15, 10: 19}, fail_cells_all_full_protection=True
- DP note: Frozen DP (instrument._dp_inclusive) returns <= C points: it is < C only when full coverage (protection=1.0) is reached with fewer checkpoints. Verified that forcing to exact C leaves protection unchanged (coverage saturated). Hence realised==C holds in the sub-unity protection region; density=realised/n is the minimal full-protection density there. NOT silently changed; flagged for group lead adjudication.
- qtilt saturation (expected p-clip, informational): [{'target': 0.8, 'realised': 0.6475416666666667}, {'target': 0.9, 'realised': 0.6725416666666667}, {'target': 1.0, 'realised': 0.6879583333333333}]
- X_hazard calibration per-window counts:
  - d=1 theta=0.88092 density=0.312 ckpts=15 prot=0.6429 EL_hat=1.024 per_window=[0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 2, 2, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1]
  - d=2 theta=1.60645 density=0.167 ckpts=8 prot=0.5486 EL_hat=2.063 per_window=[0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0]
  - d=3 theta=2.35585 density=0.125 ckpts=6 prot=0.5472 EL_hat=3.011 per_window=[0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
  - d=5 theta=3.85780 density=0.083 ckpts=4 prot=0.5566 EL_hat=5.054 per_window=[0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0]
  - d=10 theta=7.83878 density=0.042 ckpts=2 prot=0.5037 EL_hat=10.339 per_window=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]

## Anomalies

- DP invariant (realised==C): low 68/120 cells differ; all_full_protection=True — benign saturation (see verification.dp_invariant)
- qtilt low: density saturation at 3 grids (expected p-clip)
- DP invariant (realised==C): medium 67/120 cells differ; all_full_protection=True — benign saturation (see verification.dp_invariant)
- qtilt medium: density saturation at 3 grids (expected p-clip)
- DP invariant (realised==C): high 68/120 cells differ; all_full_protection=True — benign saturation (see verification.dp_invariant)
- qtilt high: density saturation at 3 grids (expected p-clip)

## Three-valued status

- established (已证实): the frontier points, target-density tables, Pareto sets and paired-bootstrap CIs reported here, under the declared v3 crash model (model-conditional).
- not established (未证实): extrapolation to real-world crash behaviour; causal claims; any product-availability claim.
- undecidable here (当前不可判定): closed-loop convergence (leaf2 scope).
- **No closure claim.**