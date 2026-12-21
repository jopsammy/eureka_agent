# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=3.44s wall_ok=True rss=40MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 19 | bytes | +4.17 | [+0.75,+7.87] | 5.14 | 5.14 | 0/3 |
| 19 | graded | +5.60 | [+0.33,+10.53] | 6.38 | 6.57 | 0/3 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +4.17 | 5.14 | 0/3 |
| 0.00 | graded | +5.60 | 6.38 | 0/3 |
| 0.50 | bytes | +2.46 | 2.84 | 0/3 |
| 0.50 | graded | +3.92 | 5.44 | 0/3 |
| 1.00 | bytes | +0.33 | 1.02 | 0/3 |
| 1.00 | graded | +4.89 | 6.03 | 0/3 |

## Red control (hazard permuted within session, n=19, rho=0)
- bytes: perm_mean=-2.71..+0.00 pp (p95 max=+1.16) vs true Δclean=-1.35; within-null-band & <half-true -> all_ok=**True**
- graded: perm_mean=-3.00..+2.49 pp (p95 max=+5.80) vs true Δclean=+0.95; within-null-band & <half-true -> all_ok=**False**

## Frozen-rule verdict (n=19)
- bytes: Δclean=+4.17 pp, null_p95=5.14, null_p99=5.14 -> **noise_close_q_line**
- graded: Δclean=+5.60 pp, null_p95=6.38, null_p99=6.57 -> **noise_close_q_line**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
