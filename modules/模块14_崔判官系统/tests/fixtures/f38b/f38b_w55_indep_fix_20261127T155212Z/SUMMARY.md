# W55 verification leaf — FIXED leaf1 re-check (model-conditional)

> claim: model-conditional (v3 hazard rho=0.50); NOT real-world; NOT causal; NOT closure

- status: **completed** wall_ok: **True** elapsed: 41.47s rss: 49.0 MB
- command: `python verify_indep_fix.py `

## Item 1 — oracle vs TRUE spacing_blind minimal density (full 45-cell grid)
- tally (my independent DP): strict_lower=20, equal=25, oracle_worse=0, total=45
- oracle never worse: **True** ; claim '20 strict / 25 equal / 0 worse' holds: **True**
- agreement with leaf1 fix: oracle density 45/45 cells, spacing density 45/45 cells

| tier | d | alpha | oracle k/dens | spacing k/dens | relation |
|---|---|---|---|---|---|
| low | 1 | 0.01 | 63 / 0.4922 | 63 / 0.4922 | equal |
| low | 1 | 0.05 | 60 / 0.4688 | 61 / 0.4766 | strict_lower |
| low | 1 | 0.10 | 56 / 0.4375 | 58 / 0.4531 | strict_lower |
| low | 2 | 0.01 | 42 / 0.3281 | 42 / 0.3281 | equal |
| low | 2 | 0.05 | 40 / 0.3125 | 40 / 0.3125 | equal |
| low | 2 | 0.10 | 37 / 0.2891 | 38 / 0.2969 | strict_lower |
| low | 3 | 0.01 | 31 / 0.2422 | 31 / 0.2422 | equal |
| low | 3 | 0.05 | 30 / 0.2344 | 30 / 0.2344 | equal |
| low | 3 | 0.10 | 28 / 0.2188 | 29 / 0.2266 | strict_lower |
| low | 5 | 0.01 | 21 / 0.1641 | 21 / 0.1641 | equal |
| low | 5 | 0.05 | 20 / 0.1562 | 20 / 0.1562 | equal |
| low | 5 | 0.10 | 18 / 0.1406 | 19 / 0.1484 | strict_lower |
| low | 10 | 0.01 | 11 / 0.0859 | 11 / 0.0859 | equal |
| low | 10 | 0.05 | 11 / 0.0859 | 11 / 0.0859 | equal |
| low | 10 | 0.10 | 10 / 0.0781 | 10 / 0.0781 | equal |
| medium | 1 | 0.01 | 63 / 0.4922 | 63 / 0.4922 | equal |
| medium | 1 | 0.05 | 60 / 0.4688 | 61 / 0.4766 | strict_lower |
| medium | 1 | 0.10 | 56 / 0.4375 | 58 / 0.4531 | strict_lower |
| medium | 2 | 0.01 | 42 / 0.3281 | 42 / 0.3281 | equal |
| medium | 2 | 0.05 | 40 / 0.3125 | 40 / 0.3125 | equal |
| medium | 2 | 0.10 | 37 / 0.2891 | 38 / 0.2969 | strict_lower |
| medium | 3 | 0.01 | 31 / 0.2422 | 31 / 0.2422 | equal |
| medium | 3 | 0.05 | 30 / 0.2344 | 30 / 0.2344 | equal |
| medium | 3 | 0.10 | 28 / 0.2188 | 29 / 0.2266 | strict_lower |
| medium | 5 | 0.01 | 21 / 0.1641 | 21 / 0.1641 | equal |
| medium | 5 | 0.05 | 20 / 0.1562 | 20 / 0.1562 | equal |
| medium | 5 | 0.10 | 18 / 0.1406 | 19 / 0.1484 | strict_lower |
| medium | 10 | 0.01 | 11 / 0.0859 | 11 / 0.0859 | equal |
| medium | 10 | 0.05 | 11 / 0.0859 | 11 / 0.0859 | equal |
| medium | 10 | 0.10 | 10 / 0.0781 | 10 / 0.0781 | equal |
| high | 1 | 0.01 | 63 / 0.4922 | 64 / 0.5000 | strict_lower |
| high | 1 | 0.05 | 59 / 0.4609 | 61 / 0.4766 | strict_lower |
| high | 1 | 0.10 | 55 / 0.4297 | 58 / 0.4531 | strict_lower |
| high | 2 | 0.01 | 42 / 0.3281 | 42 / 0.3281 | equal |
| high | 2 | 0.05 | 39 / 0.3047 | 40 / 0.3125 | strict_lower |
| high | 2 | 0.10 | 37 / 0.2891 | 38 / 0.2969 | strict_lower |
| high | 3 | 0.01 | 31 / 0.2422 | 32 / 0.2500 | strict_lower |
| high | 3 | 0.05 | 29 / 0.2266 | 30 / 0.2344 | strict_lower |
| high | 3 | 0.10 | 27 / 0.2109 | 29 / 0.2266 | strict_lower |
| high | 5 | 0.01 | 21 / 0.1641 | 21 / 0.1641 | equal |
| high | 5 | 0.05 | 20 / 0.1562 | 20 / 0.1562 | equal |
| high | 5 | 0.10 | 18 / 0.1406 | 19 / 0.1484 | strict_lower |
| high | 10 | 0.01 | 11 / 0.0859 | 11 / 0.0859 | equal |
| high | 10 | 0.05 | 10 / 0.0781 | 11 / 0.0859 | strict_lower |
| high | 10 | 0.10 | 10 / 0.0781 | 10 / 0.0781 | equal |

## Item 2 — (medium, d=1, alpha=0.10) specifics
- spacing_blind: recomputed k=58 dens=0.453125 lb=0.909095 (leaf1 fix k=58 dens=0.453125) agree=True
- oracle: recomputed k=56 dens=0.437500 lb=0.911533 (leaf1 fix k=56 dens=0.437500) agree=True
- vs previous independent values (spacing 0.453125 / oracle 0.4375): agree=True / True

## Item 3 — q-class (x_hazard / q_tilt) worse than TRUE spacing (medium, alpha=0.10)
- all q-class worse than true spacing: **True**
| d | true spacing | x_hazard (recomp / leaf1) | q_tilt (recomp / leaf1) |
|---|---|---|---|
| 1 | 0.4531 | 0.6406 / 0.6224 | 0.6788 / 0.6793 |
| 3 | 0.2266 | 0.2708 / 0.2786 | 0.4452 / 0.4455 |
| 10 | 0.0781 | 0.0938 / 0.0833 | 0.1874 / 0.1885 |

## Three-valued status
- 已证实 (model-conditional): the recomputed oracle/spacing minimal densities, the 20/25/0 relation and q-class ordering — subject to any divergences above.
- 未证实: real-world behaviour; causal; product use; closure.
- 当前不可判定 (undecidable here): none newly identified beyond prior round.
- **No closure claim.**