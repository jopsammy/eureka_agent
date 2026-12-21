# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=261.557s wall_ok=True rss=46MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 1600 | bytes | +1.50 | [+0.99,+1.97] | 0.29 | 0.44 | 3/3 |
| 1600 | graded | +1.58 | [+1.08,+2.10] | 0.06 | 0.22 | 3/3 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +1.50 | 0.29 | 3/3 |
| 0.00 | graded | +1.58 | 0.06 | 3/3 |
| 0.50 | bytes | +1.62 | 0.28 | 3/3 |
| 0.50 | graded | +2.10 | 0.15 | 3/3 |
| 1.00 | bytes | +2.67 | 0.50 | 3/3 |
| 1.00 | graded | +3.35 | 0.18 | 3/3 |

## Red control (hazard permuted within session, n=1600, rho=0)
- bytes: perm_mean=-0.13..+0.27 pp <= null_p95? all_ok=**False**
- graded: perm_mean=-0.55..+0.23 pp <= null_p95? all_ok=**False**

## Frozen-rule verdict (n=1600)
- bytes: Δclean=+1.50 pp, null_p95=0.29, null_p99=0.44 -> **undecidable_needs_n**
- graded: Δclean=+1.58 pp, null_p95=0.06, null_p99=0.22 -> **undecidable_needs_n**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
