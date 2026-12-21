# W52 risk-feature estimator — summary
status=**completed** elapsed_s=5.687 wall_ok=True | cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

## Estimator metrics (S3 held-out labels)
| est | AUC | slope | ECE | pearson(h) |
|---|---:|---:|---:|---:|
| struct_gbm@rho0 | 0.443 | -0.202 | 0.045 | -0.367 |
| struct_gbm@rho1 | 0.659 | 0.305 | 0.165 | 0.551 |
| struct_logit@rho0 | 0.465 | -0.103 | 0.034 | -0.170 |
| proxy_logit@rho0|sigma0.00 | 0.641 | 1.031 | 0.020 | 0.994 |

## Leakage guard
- guard rejects bytes feature: **True**
- canary (bytes-determined target) AUC with-bytes=0.9523809523809523 struct-only=0.3058608058608059 inflation=0.6465201465201464

## Capture (S3, tier=high, k=1) — dq_dp vs value_oracle (pp)
| rho | d | arm | Δclean | struct_est | risk_oracle | proxy(sigma0) | proxy(sigma_big) | null_p95 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0.00 | 1 | bytes | +5.32 | +6.03 | +5.32 | +5.32 | +1.06 | 7.447 |
| 0.00 | 3 | bytes | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | 0.0 |
| 0.00 | 1 | graded | +7.09 | +6.03 | +7.09 | +7.09 | +1.77 | 7.447 |
| 0.00 | 3 | graded | +4.61 | +1.77 | +4.61 | +4.61 | +2.84 | 4.61 |
| 0.50 | 1 | bytes | +2.08 | +1.39 | -0.35 | -0.35 | +0.35 | — |
| 0.50 | 3 | bytes | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | — |
| 0.50 | 1 | graded | +2.08 | +1.39 | +1.74 | +1.74 | +2.08 | — |
| 0.50 | 3 | graded | +3.47 | -2.43 | +1.04 | +1.04 | +1.04 | — |
| 1.00 | 1 | bytes | +1.34 | -3.02 | -4.70 | -4.70 | -0.34 | — |
| 1.00 | 3 | bytes | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | — |
| 1.00 | 1 | graded | +1.34 | -3.02 | -4.03 | -4.03 | +1.34 | — |
| 1.00 | 3 | graded | +6.71 | -5.71 | +0.67 | +0.67 | +1.01 | — |

## Verdict
- eat bar = 2.7pp ; real-feature RAW max dq_dp = **+6.03pp**
- struct estimator AUC@rho0=0.443018286478472 (pearson=-0.3670686853329748) ; info gate(AUC>=0.55)=False ; above random-null p95=False
- **attributable can eat = False** (raw gain only counts if it beats the random-weight null)
- risk_oracle (true risk hazard) max dq_dp = +8.51pp
- proxy r* (observable correlation needed to clear the bar) worst-case = 0.330973845423601
  - S3: r*=0.330973845423601 (crossed=True)
  - S2k3: r*=None (crossed=False)

## Red-first (two-run)
- R1 leakage guard: True (guard_red=True canary_inflation=0.6465201465201464)
- R2 oracle-observable eats: True (sigma0=+5.32pp high_noise=+1.06pp dclean=+5.32pp)
- R3 real features cannot attributably eat: True (red_raised=True real_max=+6.03pp auc=0.443018286478472)
- all_ok=**True**

## Equal-budget check
- cells=48 mismatch=0

## Honest boundary
- model-conditional (v3 declared latent-risk model); no real-world/Causal/product/closed claim.
- v3 risk_latent is a bytes-blind hash stream: unobservable from the real step fields; the proxy channel is a DIAGNOSTIC stand-in (obs = risk_latent + N(0,sigma)).
