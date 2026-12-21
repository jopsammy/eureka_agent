# W53 leaf3 — scale / cost curve (null band vs canvas size)
status=**completed** elapsed=6.384s wall_ok=True rss=40MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## null_p95 vs n (rho=0, high, k=1, d=1, bytes)
| n | Δclean | null_p95 | null_p99 | detect | real sessions needed | gen wall (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 19 | +0.27 | 3.107 | 3.434 | 0.00 | 3 | 0.21 |
| 40 | +0.27 | 2.000 | 2.185 | 0.00 | 7 | 0.36 |
| 100 | +1.45 | 1.259 | 1.713 | 1.00 | 16 | 0.99 |
| 400 | +1.06 | 0.471 | 0.754 | 1.00 | 64 | 4.79 |

## Power-law fit: null_p95(n) = a * n^(-b)
- a=19.56  b=0.6147  R2=0.9945848856489515  (points=4)
- min n to detect: 1.5pp -> 65.2 ; 3.0pp -> 21.1 ; 5.0pp -> 9.2

## Honest boundary
- model-conditional; synthetic expansion cost is not a real-collection cost estimate (real sessions are far more expensive than n/6.33 log lines).
