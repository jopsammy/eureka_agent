# stats_exclusion — R13.5c statistical sensitivity (excluding #6/#11)

Pure local re-analysis. No live, no raw/public writes, no chart overwrite of §0–§12.

## Contents
- `run_stats_exclusion.py` — this analysis script (idempotent re-run).
- `identification_6_11.json` — verbatim ids + CSV line numbers for #6/#11.
- `stats_setA.csv` / `stats_setB.csv` — n/mean/p50/p95/min/max/std/CV for all segments.
- `normality_tests.{csv,json}` — SW / D'Agostino K2 / Anderson-Darling / Jarque-Bera, raw + Holm.
- `outlier_tests.{csv,json}` — Grubbs / Dixon r22 / IQR / modified-z for #6/#11, raw + Holm.
- `mahalanobis.{csv,json}` — multivariate D2 (raw + log1p), reference = clean SET-B (19).
- `method_check_SET-A_vs_summary.json` — SET-A recompute vs original summary.
- `time_wall.json` — wall clock + flags.
- `charts/figS1..S8_*.{png,svg}` — SET-B distributions/box/stack/share, A-B compare, Q-Q, outlier diagnostics.

## #6 / #11
- #6 `p10_b_new_r135b_6` sample=`p10_b_new_r135b_6:0` child_kernel=`ses_z6wemcpbqcyxptiawjt5xlet` (per_sample L19, segments L19)
- #11 `p10_b_new_r135b_11` sample=`p10_b_new_r135b_11:0` child_kernel=`ses_ywh2jfgn7hlp5cxx6r2ppmgs` (per_sample L4, segments L3)

## Honesty notes
- p-values = evidence against a null, NOT probability of anomaly.
- Dixon r22 tests extremes only; interior candidates -> UNDECIDABLE.
- Mahalanobis assumes multivariate normality (small-n caveat; see condition number).
- Statistics describe relative position; causal attribution stays with the direct-timestamp decomposition in R13.5c.
