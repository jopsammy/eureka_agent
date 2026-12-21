# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)
status=**completed** elapsed=65.586s wall_ok=True rss=42MB | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Instrument check (real n=19, W51 legacy seeds)
- delta_clean bytes/graded = 5.319 / 7.092 pp (ref 5.319 / 7.092) ok=**True**

## Delta_clean vs null_p95 by n (rho=0, high, k=1, d=1)
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 400 | bytes | +1.75 | [+0.69,+2.80] | 0.94 | 1.25 | 3/3 |
| 400 | graded | +1.83 | [+0.84,+2.89] | 0.68 | 0.99 | 3/3 |

## rho sweep at max n
| rho | arm | Δclean | null_p95 | detect |
|---:|---|---:|---:|---:|
| 0.00 | bytes | +1.75 | 0.94 | 3/3 |
| 0.00 | graded | +1.83 | 0.68 | 3/3 |
| 0.50 | bytes | +1.75 | 0.54 | 3/3 |
| 0.50 | graded | +1.34 | 0.06 | 3/3 |
| 1.00 | bytes | +2.30 | 0.42 | 3/3 |
| 1.00 | graded | +2.87 | 0.05 | 3/3 |

## Red control (hazard permuted within session, n=400, rho=0)
- bytes: perm_mean=-0.37..+0.65 pp (p95 max=+1.27) vs true Δclean=+1.56; within-null-band & <half-true -> all_ok=**True**
- graded: perm_mean=-0.31..+0.45 pp (p95 max=+1.32) vs true Δclean=+1.76; within-null-band & <half-true -> all_ok=**True**

## Frozen-rule verdict (n=400)
- bytes: Δclean=+1.75 pp, null_p95=0.94, null_p99=1.25 -> **undecidable_needs_n**
- graded: Δclean=+1.83 pp, null_p95=0.68, null_p99=0.99 -> **undecidable_needs_n**

## Honest boundary
- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.
- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); n=19 real canvas is the W51 anchor only.
