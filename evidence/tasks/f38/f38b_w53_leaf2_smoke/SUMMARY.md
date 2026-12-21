# W53 leaf2 — estimator axis on scaled canvas
status=**completed** elapsed=2.845s wall_ok=True rss=163MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Estimator capture (rho=0, high, k=1, d=1, bytes)
| n | Δclean | null_p95 | risk_oracle | struct_gbm | sim(sigma=0) | sim(sigma=0.3) | sim(sigma=1.0) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | +0.00 | -0.27 | +0.00 | -2.06 | -0.14 | -0.41 | -1.65 |

## Classification
- n=100: **b_real_but_needs_risk_features** (Δclean=+0.00, null_p95=-0.27, risk_oracle=+0.00, struct=-2.06, max_sigma_beats_null=0.1, r_at=0.9193)

## Honest boundary
- model-conditional; simulated observable fields (obs=risk_latent+N(0,sigma)) stand in for real tool-type/retry/error/duration fields (which the real traces do NOT carry).
