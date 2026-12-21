# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=0.466s wall_ok=True rss=40MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 19 | bytes | +2.78 | [-4.20,+8.33] | 8.68 | 8.68 | 0/2 |
| 19 | graded | +2.78 | [-2.78,+8.33] | 5.90 | 6.23 | 0/2 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +2.78 | 8.68 | 0/2 |
| 0.00 | graded | +2.78 | 5.90 | 0/2 |
| 0.50 | bytes | +2.70 | 3.74 | 0/2 |
| 0.50 | graded | +2.70 | 2.70 | 0/2 |
| 1.00 | bytes | +14.00 | 9.00 | 1/2 |
| 1.00 | graded | +4.00 | -1.42 | 1/2 |

## Red control (hazard permuted within session, n=19, rho=0)
- bytes: perm_mean=+0.57..+0.68 pp <= null_p95? all_ok=**True**
- graded: perm_mean=+0.57..+3.38 pp <= null_p95? all_ok=**True**

## Frozen-rule verdict (n=19)
- bytes: Δclean=+2.78 pp, null_p95=8.68, null_p99=8.68 -> **noise_close_q_line**
- graded: Δclean=+2.78 pp, null_p95=5.90, null_p99=6.23 -> **noise_close_q_line**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
