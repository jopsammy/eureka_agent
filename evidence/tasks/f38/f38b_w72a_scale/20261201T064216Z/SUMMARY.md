# W72-A · SCALE LAW (synthetic screening · NOT product · NOT closure)

- status=**PASS** reason=apparatus_and_redfirst_ok claim=model-conditional

## §2 three objectives x six scales (MC, streaming online)

| N | strategy | O_cov | O_exp | O_cvar | density |
|---|---|---|---|---|---|
| 100 | S-stride | 1.0000 | 4.448 | 7.950 | 0.1000 |
| 100 | S-DP | 1.0000 | 4.448 | 7.950 | 0.1000 |
| 100 | qhat-DP | 1.0000 | 4.448 | 7.950 | 0.1000 |
| 100 | oracle | 1.0000 | 4.448 | 7.950 | 0.1000 |
| 1000 | S-stride | 1.0000 | 7.310 | 14.103 | 0.0640 |
| 1000 | S-DP | 1.0000 | 7.310 | 14.103 | 0.0640 |
| 1000 | qhat-DP | 1.0000 | 7.136 | 13.951 | 0.0640 |
| 1000 | oracle | 1.0000 | 6.023 | 12.622 | 0.0951 |
| 10000 | S-stride | 1.0000 | 9.311 | 18.322 | 0.0512 |
| 10000 | S-DP | 1.0000 | 9.311 | 18.322 | 0.0512 |
| 10000 | qhat-DP | 0.9861 | 7.628 | 17.093 | 0.0475 |
| 10000 | oracle | 0.9737 | 7.507 | 21.749 | 0.0442 |
| 100000 | S-stride | 1.0000 | 9.472 | 18.485 | 0.0506 |
| 100000 | S-DP | 1.0000 | 9.472 | 18.485 | 0.0506 |
| 100000 | qhat-DP | 0.9779 | 7.628 | 20.127 | 0.0423 |
| 100000 | oracle | 0.9734 | 7.585 | 22.020 | 0.0420 |
| 1e+06 | S-stride | 1.0000 | 9.496 | 18.499 | 0.0500 |
| 1e+06 | S-DP | 1.0000 | 9.496 | 18.499 | 0.0500 |
| 1e+06 | qhat-DP | 0.9752 | 7.682 | 21.436 | 0.0428 |
| 1e+06 | oracle | 0.9748 | 7.536 | 21.521 | 0.0428 |
| 1e+07 | S-stride | 1.0000 | 9.500 | 18.500 | 0.0500 |
| 1e+07 | S-DP | 1.0000 | 9.500 | 18.500 | 0.0500 |
| 1e+07 | qhat-DP | 0.9748 | 7.599 | 21.567 | 0.0428 |
| 1e+07 | oracle | 0.9748 | 7.537 | 21.513 | 0.0428 |

## §3 crossover & monotonicity

- **O_exp**: N*=2.7e+03 (exists=True, tau=0.05)
- **O_cov**: N*=恒不存在 (exists=False, tau=0.05)
- **O_cvar**: N*=3.57e+03 (exists=True, tau=0.02)
- O_exp advantage Spearman(log10 N, rel_adv) = 0.9429 -> monotone_increasing

## §4 attribution (floor / learning / overdispersion)

| N | ceiling_abs(3) | ceiling_realized(1) | learn_gap(2) | adv_abs | adv_rel | region/spacing |
|---|---|---|---|---|---|---|
| 100 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.50 |
| 1000 | 1.286 | 0.655 | 1.113 | 0.174 | 0.024 | 0.78 |
| 10000 | 1.804 | 0.919 | 0.121 | 1.684 | 0.181 | 7.81 |
| 100000 | 1.887 | 0.961 | 0.043 | 1.844 | 0.195 | 78.12 |
| 1e+06 | 1.961 | 0.999 | 0.146 | 1.815 | 0.191 | 781.25 |
| 1e+07 | 1.963 | 1.000 | 0.062 | 1.901 | 0.200 | 7812.50 |
- learning-gap log-log exponent (vs N): -0.559
- 10^8 extrapolation: rel_adv~0.2060 (EXTRAPOLATION (analytic; not simulated))

## §5 red-first proofs

- [OK] R1_O_cov_q_never_beats_struct@1e7  (RED raised=True, GREEN passed=True)
- [OK] R2_O_exp_no_advantage_at_floor  (RED raised=True, GREEN passed=True)
- [OK] R3_O_exp_advantage_grows_with_N  (RED raised=True, GREEN passed=True)
- [OK] R4_O_cvar_q_never_beats_struct@1e7  (RED raised=True, GREEN passed=True)
- [OK] R5_overdispersion_drives_ceiling  (RED raised=True, GREEN passed=True)
- [OK] R6_floor_suppresses_ceiling  (RED raised=True, GREEN passed=True)

## apparatus self-check

- rate target 0.068 within0.02=True ; Fano target 2.05 any-within0.25=2.05 ; fano_values=[2.287, 1.988, 2.182, 2.096]

_disclaimer: W72-A scale law · synthetic screening, NOT product, NOT closure_
