# W53 leaf2 — estimator axis on scaled canvas
status=**completed** elapsed=18.195s wall_ok=True rss=163MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Estimator capture (rho=0, high, k=1, d=1, bytes)
| n | Δclean | null_p95 | risk_oracle | struct_gbm | sim(sigma=0) | sim(sigma=0.3) | sim(sigma=1.0) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 400 | +1.17 | 0.43 | +1.17 | +0.17 | +1.17 | +0.07 | -1.33 |
| 1600 | +1.67 | 0.28 | +1.67 | +0.38 | +1.58 | +0.37 | -0.79 |

## Classification
- n=400: **b_real_but_needs_risk_features** (Δclean=+1.17, null_p95=0.43, risk_oracle=+1.17, struct=+0.17, max_sigma_beats_null=0.1, r_at=0.8898)
- n=1600: **c_real_and_current_axis_enough** (Δclean=+1.67, null_p95=0.28, risk_oracle=+1.67, struct=+0.38, max_sigma_beats_null=0.3, r_at=0.5614)

## Honest boundary
- model-conditional; simulated observable fields (obs=risk_latent+N(0,sigma)) stand in for real tool-type/retry/error/duration fields (which the real traces do NOT carry).
