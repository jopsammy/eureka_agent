# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=184.251s wall_ok=True rss=44MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 1600 | bytes | +1.51 | [+1.00,+2.06] | 0.17 | 0.30 | 2/2 |
| 1600 | graded | +1.64 | [+1.05,+2.25] | 0.10 | 0.27 | 2/2 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +1.51 | 0.17 | 2/2 |
| 0.00 | graded | +1.64 | 0.10 | 2/2 |
| 0.50 | bytes | +1.61 | 0.22 | 2/2 |
| 0.50 | graded | +1.80 | 0.14 | 2/2 |
| 1.00 | bytes | +2.74 | 0.41 | 2/2 |
| 1.00 | graded | +2.94 | 0.03 | 2/2 |

## Red control (hazard permuted within session, n=1600, rho=0)
- bytes: perm_mean=-0.30..-0.04 pp (p95 max=+0.31) vs true Δclean=+1.21; within-null-band & <half-true -> all_ok=**True**
- graded: perm_mean=-0.20..-0.15 pp (p95 max=+0.20) vs true Δclean=+1.19; within-null-band & <half-true -> all_ok=**True**

## Frozen-rule verdict (n=1600)
- bytes: Δclean=+1.51 pp, null_p95=0.17, null_p99=0.30 -> **undecidable_needs_n**
- graded: Δclean=+1.64 pp, null_p95=0.10, null_p99=0.27 -> **undecidable_needs_n**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
