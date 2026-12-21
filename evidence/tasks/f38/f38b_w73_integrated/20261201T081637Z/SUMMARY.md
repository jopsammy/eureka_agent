# W73 integrated config (synthetic · NOT product · NOT closure)

- status=**PASS** reason=apparatus_redfirst_selfcheck_ok claim=model-conditional

## §1 advantage qhat vs S-DP (%)

| L | q-rate O5% | q-rate O-exp% | hawkes O5% | hawkes O-exp% | v1 O5% | anom O5% |
|---|---|---|---|---|---|---|
| 1000 | 0.0 | 2.0 | 0.0 | 6.6 | 0.0 | 0.0 |
| 10000 | 34.7 | 18.8 | 30.6 | 17.2 | -3.3 | 49.8 |
| 100000 | 59.8 | 19.1 | 56.9 | 13.5 | -23.9 | 65.6 |
| 1e+06 | 64.7 | 19.1 | 60.9 | 12.9 | -38.2 | 67.4 |
| 1e+07 | 82.0 | 20.0 | 61.3 | 12.7 | -40.9 | 67.4 |

## §2 crossover / saturation

- q-rate O5 crossover: N*=1942.568 (log10=3.29, tau=0.10)
- q-rate O-exp crossover: N*=1512.035 (log10=3.18)
- saturation (mean L>=1e4): q-rate O5=60.3%, O-exp=19.2% ; hawkes O-exp=14.1%
- 1e8 (analytic, flagged): O-exp rel_adv~0.205 (ceiling_rel=0.206)

## §3 E[p] & fixed-point density (L=1e+07)

| variant | E[p] | |E[p]-mu| | fp_spacing | fp_density | measured_density |
|---|---|---|---|---|---|
| qhat-rate-v2 | 0.0704 | 0.0024 | 19.66 | 0.0509 | 0.0433 |
| qhat-hawkes-v2 | 0.0638 | 0.0042 | 20.64 | 0.0484 | 0.0437 |
| qhat-v1 | 0.2203 | 0.1523 | 11.11 | 0.0900 | 0.0888 |
| qhat-v2-anom | 0.0870 | 0.0190 | 17.68 | 0.0566 | 0.0499 |

## §4 Δ(X^) decomposition (O5 d=5 + E[L])

| L | O5(q) | O5(SDP) | O5(oracle) | feas | approx | frac_of_SDP | E[L] ceiling | E[L] learn_gap | E[L] adv%% |
|---|---|---|---|---|---|---|---|---|---|
| 1000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.00000 | 0.000 | 1.340 | 1.199 | 2.0 |
| 10000 | 0.01352 | 0.02070 | 0.00152 | 0.00152 | 0.01200 | 0.653 | 1.750 | 0.012 | 18.8 |
| 100000 | 0.00770 | 0.01914 | 0.00167 | 0.00167 | 0.00603 | 0.402 | 1.857 | 0.050 | 19.1 |
| 1e+06 | 0.00670 | 0.01898 | 0.00000 | 0.00000 | 0.00670 | 0.353 | 1.964 | 0.148 | 19.1 |
| 1e+07 | 0.00347 | 0.01922 | 0.00000 | 0.00000 | 0.00347 | 0.180 | 1.957 | 0.058 | 20.0 |

## §5 sensitivity

- hawkes beta: 0.025:O_exp 16.4% E_p 0.0654, 0.050:O_exp 13.7% E_p 0.0631, 0.100:O_exp 10.9% E_p 0.0608
- hawkes alpha: 0.000:O_exp 13.7% E_p 0.0631, 0.400:O_exp 23.9% E_p 0.0807, 0.800:O_exp 31.2% E_p 0.0983
- signal sets: v2(rate): O5 0.00770 (adv 59.8%) E[L]adv 19.1% den 0.0444 E_p 0.0683; v1(+S3/S4/S5): O5 0.02371 (adv -23.9%) E[L]adv 51.0% den 0.0862 E_p 0.2159; v2+anom: O5 0.00659 (adv 65.6%) E[L]adv 26.6% den 0.0509 E_p 0.0842

## §6 red-first proofs

- [OK] R1_O5_q_not_better_than_struct (RED raised=True, GREEN passed=True)
- [OK] R2_struct_cov5_optimal (RED raised=True, GREEN passed=True)
- [OK] R3_v1_contam_better_O5_than_v2 (RED raised=True, GREEN passed=True)
- [OK] R4_struct_cov19_not_optimal (RED raised=True, GREEN passed=True)
- [OK] R5_Eexp_no_advantage_at_Lhi (RED raised=True, GREEN passed=True)

## §7 apparatus self-check

- mean_rate=0.068 (target 0.068, within0.02=True) ; fano=2.182
- reproduce W72-A ~20% O-exp adv=True (vals ['0.191', '0.191', '0.200'])
- oracle O5 regret max=0.0017 frontier_consistent=True

_disclaimer: W73 integrated config · synthetic simulation · NOT product · NOT closure_
