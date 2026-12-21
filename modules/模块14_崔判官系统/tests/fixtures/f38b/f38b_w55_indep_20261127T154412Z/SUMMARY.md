# W55 verification leaf — independent recompute (model-conditional)

> claim: model-conditional (v3 hazard rho=0.50); NOT real-world; NOT causal; NOT closure

- status: **completed** wall_ok: **True** elapsed: 8.39s rss: 49.5 MB
- command: `python verify_indep.py `

## Item 1 — equal-spacing closed form + real-crash uniform_even
- d=1: s=d+1 frac=1.000000 ; s=d+2 frac=0.671875 (asym 0.666667, dev 0.0052)
- d=3: s=d+1 frac=1.000000 ; s=d+2 frac=0.804688 (asym 0.800000, dev 0.0047)
- d=10: s=d+1 frac=1.000000 ; s=d+2 frac=0.921875 (asym 0.916667, dev 0.0052)
- real c: d=1 s=2 recomputed pt=1.00000 lb=0.99992 | leaf1 pt=1.00000 lb=0.99991 | agree=True
- real c: d=1 s=3 recomputed pt=0.67136 lb=0.66702 | leaf1 pt=0.67136 lb=0.66702 | agree=True
- real c: d=3 s=4 recomputed pt=1.00000 lb=0.99992 | leaf1 pt=1.00000 lb=0.99991 | agree=True
- real c: d=3 s=5 recomputed pt=0.80311 lb=0.79942 | leaf1 pt=0.80311 lb=0.79942 | agree=True
- real c: d=10 s=11 recomputed pt=1.00000 lb=0.99992 | leaf1 pt=1.00000 lb=0.99991 | agree=True
- real c: d=10 s=12 recomputed pt=0.92192 lb=0.91941 | leaf1 pt=0.92192 lb=0.91941 | agree=True

## Item 2 — jitter closed form + leaf1 direction
- p=0.20 d=1 emp=0.3649 bulk=0.3600 exact=0.3650 dev_emp_exact=0.0001 agree=True
- p=0.20 d=3 emp=0.6003 bulk=0.5904 exact=0.6000 dev_emp_exact=0.0003 agree=True
- p=0.40 d=1 emp=0.6419 bulk=0.6400 exact=0.6428 dev_emp_exact=0.0009 agree=True
- p=0.40 d=3 emp=0.8730 bulk=0.8704 exact=0.8734 dev_emp_exact=0.0004 agree=True
- p=0.70 d=1 emp=0.9109 bulk=0.9100 exact=0.9107 dev_emp_exact=0.0002 agree=True
- p=0.70 d=3 emp=0.9922 bulk=0.9919 exact=0.9921 dev_emp_exact=0.0001 agree=True
- jitter dir d=1 a=0.05 min=0.7806 ref=0.5000 ratio=1.56 far_above=True
- jitter dir d=1 a=0.10 min=0.6890 ref=0.5000 ratio=1.38 far_above=True
- jitter dir d=3 a=0.05 min=0.5281 ref=0.2500 ratio=2.11 far_above=True
- jitter dir d=3 a=0.10 min=0.4386 ref=0.2500 ratio=1.75 far_above=True
- jitter dir d=10 a=0.05 min=0.2362 ref=0.0909 ratio=2.60 far_above=True
- jitter dir d=10 a=0.10 min=0.1852 ref=0.0909 ratio=2.04 far_above=True

## Item 3 — DP vs brute force + n=128 coverage vs instrument
- brute cases=72 dp_matches=72 all=True green=True
- wrong-DP RED raised=True mismatches=59
- n128 d=1,k=61: coverage-value equal instrument=True
- n128 d=3,k=30: coverage-value equal instrument=True

## Item 4 — minimal-density minimality
- uniform_even d=1 a=0.10 leaf ks=2 dens=0.5000 lb_star=0.9999 lb_lower=0.6670 minimal_ok=True agree=True
- uniform_even d=3 a=0.05 leaf ks=4 dens=0.2500 lb_star=0.9999 lb_lower=0.7994 minimal_ok=True agree=True
- oracle d=1 a=0.10 leaf k=56 dens=0.4375 lb_star=0.9115 lb_lower=0.8983 minimal_ok=True agree=True
- oracle d=3 a=0.05 leaf k=30 dens=0.2344 lb_star=0.9716 lb_lower=0.9476 minimal_ok=True agree=True
- spacing_blind(TRUE) d=1 a=0.10 leaf_dens=0.4375 true_passes=False true_lb=0.8732 true_min_k=58 true_min_dens=0.453125 agree=False
- spacing_blind(TRUE) d=3 a=0.05 leaf_dens=0.2344 true_passes=True true_lb=0.9580 true_min_k=30 true_min_dens=0.234375 agree=True
- **DIVERGENCES**:
  - spacing_blind d=1 a=0.10: leaf1 reports k=56 dens=0.4375 lb=0.9115, but TRUE q-blind DP at k=56 gives lb=0.8732 (fails); true minimal k=58 dens=0.453125. NOTE leaf1 oracle_min_k=56 == spacing_min_k=56 -> leaf1 spacing_blind column is oracle-contaminated.

## Item 5 — q-value recompute
- d=1 rho=0.4750: oracle-spacing=+1.41pp ; x_hazard-spacing=-13.89pp ; jitter-spacing=-23.47pp ; agree=True
- d=3 rho=0.2375: oracle-spacing=+1.33pp ; x_hazard-spacing=-11.35pp ; jitter-spacing=-29.39pp ; agree=True

## Item 6 — independent red-first proof
- RED1 raised=True ; RED2 raised=True ; GREEN passed=True

## Three-valued status
- 已证实 (established, model-conditional): independent recompute of the closed forms, uniform_even Wilson, DP optimality vs brute force, oracle minimal density, q-value direction/magnitude — subject to divergences listed.
- 未证实 (not established): real-world crash behaviour; causal; product use; closure.
- 当前不可判定 (undecidable here): whether leaf1's spacing_blind column is a genuine q-blind result (it is oracle-contaminated — see item 4 divergences).
- **No closure claim.**