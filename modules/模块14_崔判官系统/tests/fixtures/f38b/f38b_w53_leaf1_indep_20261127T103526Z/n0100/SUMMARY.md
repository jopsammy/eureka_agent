# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=16.98s wall_ok=True rss=41MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 100 | bytes | +2.14 | [+0.20,+4.12] | 1.64 | 2.11 | 3/3 |
| 100 | graded | +2.53 | [+0.43,+4.58] | 2.10 | 2.53 | 2/3 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +2.14 | 1.64 | 3/3 |
| 0.00 | graded | +2.53 | 2.10 | 2/3 |
| 0.50 | bytes | +1.67 | 1.42 | 2/3 |
| 0.50 | graded | +1.47 | 0.89 | 3/3 |
| 1.00 | bytes | +2.22 | 1.14 | 3/3 |
| 1.00 | graded | +2.54 | 0.55 | 3/3 |

## Red control (hazard permuted within session, n=100, rho=0)
- bytes: perm_mean=-0.17..+0.60 pp (p95 max=+1.89) vs true Δclean=+1.75; within-null-band & <half-true -> all_ok=**True**
- graded: perm_mean=+0.60..+1.09 pp (p95 max=+2.54) vs true Δclean=+2.78; within-null-band & <half-true -> all_ok=**True**

## Frozen-rule verdict (n=100)
- bytes: Δclean=+2.14 pp, null_p95=1.64, null_p99=2.11 -> **undecidable_needs_n**
- graded: Δclean=+2.53 pp, null_p95=2.10, null_p99=2.53 -> **undecidable_needs_n**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
