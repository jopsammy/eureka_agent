# W53 leaf3 — scale / cost curve (null band vs canvas size)
status=**completed** elapsed=59.919s wall_ok=True rss=43MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## null_p95 vs n (rho=0, high, k=1, d=1, bytes)
| n | Δclean | null_p95 | null_p99 | detect | real sessions needed | gen wall (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 19 | +2.45 | 3.584 | 3.584 | 0.00 | 3 | 0.25 |
| 40 | +3.02 | 3.953 | 4.608 | 0.00 | 7 | 0.39 |
| 60 | -0.66 | 0.117 | 0.683 | 0.00 | 10 | 0.71 |
| 100 | +1.64 | 0.970 | 1.584 | 1.00 | 16 | 1.07 |
| 160 | +1.96 | 1.398 | 1.850 | 0.50 | 26 | 2.50 |
| 250 | +1.16 | 0.637 | 0.858 | 1.00 | 40 | 3.38 |
| 400 | +1.11 | 0.320 | 0.556 | 1.00 | 64 | 5.92 |
| 640 | +0.84 | 0.003 | 0.333 | 1.00 | 102 | 9.16 |
| 1000 | +1.38 | 0.134 | 0.377 | 1.00 | 158 | 14.55 |
| 1600 | +1.45 | 0.242 | 0.444 | 1.00 | 253 | 21.93 |

## Power-law fit: null_p95(n) = a * n^(-b)
- a=40.05  b=0.8908  R2=0.3797175973456236  (points=10)
- min n to detect: 1.5pp -> 39.9 ; 3.0pp -> 18.3 ; 5.0pp -> 10.3

## Honest boundary
- model-conditional; synthetic expansion cost is not a real-collection cost estimate (real sessions are far more expensive than n/6.33 log lines).
