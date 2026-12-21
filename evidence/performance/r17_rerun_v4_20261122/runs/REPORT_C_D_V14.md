# R17-RERUN-V4 leaf FRESH-RUN — C (REAL-POINTER-P0 3) / D (smoke 8) report

> Scope: R17 own dev-70 stack + `test_reports/r17_rerun_v4_20261122/**` only.
> Entry: F40 adapter `--mdlt-gate hard` + manifest `r17add_ui_normal_stop.md`
> (recipe `r17add_ui_normal_stop` 1.0.0), approval ref `R17-RERUN-V4-N21`.
> Env: `EUREKA_LEASE_TTL_MS=180000`, `EUREKA_EXEC_CONFIG`/`EUREKA_KERNEL_CONFIG_PATH` =
> `kernel-data-70/kernel_config_70.json`, `EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000`,
> `TASK_MAX_DEPTH=3`, `MAX_TOOL_ROUNDS=12`, `MAX_MODEL_CALLS=16`, `R17_OFFSET=70`,
> `R17_INSTANCE_TAG=dev-70`, `R17_ROOT_KEEPALIVE_STYLE=segmented`, `R17_FLIP_WATCH_S=55`.
> **No product closure claimed.** Four values at run level are `UNDECIDABLE(insufficient_valid_samples)`
> for the smoke batches (they are not n21 runs); the gate decisions below are harness gates.

## C. REAL-POINTER-P0 3 smoke — `runs/P0_SMOKE_V14/` (--max-attempts 3 --max-segments 1)

| # | case | verdict | valid | class | pointer | trusted_n | inAnchor | dom_click | terminal | max_node/label | D_total(ms) | identity(ms) | sec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1-01 | `…024131Z` | PASS | **True** | — | real | 2 | true | **false** | 1 / interrupted | 11/4 | 986.1 | 0.0 | 48.6 |
| S1-02 | `…024228Z` | UNDECIDABLE | False | `invalid(other:tree_short_model)` | real | 0 | — | false | none | 8/0 | — | — | 77.2 |
| S1-03 | `…024353Z` | PASS | **True** | — | real | 2 | true | **false** | 1 / interrupted | 10/3 | 696.2 | 0.0 | 45.3 |

- **Real-pointer landing = 2/3 (≥2/3 gate PASS)**: trusted_n≥2, `hit.inAnchor=true`,
  `dom_click_used=false`, kernel terminal present with reason `interrupted` (clean root-stop).
- S1-02: tree short (nodes 8 < 10, labels 0, root unresolved) -> observation not established
  (`tree_short_model`), **not** a pointer/flip defect and **not** a product red.
- `root_idle` (no click) did not occur in the accepted cases; DOM `element.click()` was **never**
  used on the KPI path.

## D. smoke 8 — `runs/R17_FRESH_SMOKE8/` (--max-attempts 8 --max-segments 2)

| # | case | verdict | valid | class | nodes/label | t_ui(D_total ms) | terminal | root_dom flip | sec |
|---|---|---|---|---|---|---|---|---|---|
| S1-01 | `…024507Z` | UNDECIDABLE | False | `invalid(other:tree_short_model)` | 1/0 | — | none | — | 77.8 |
| S1-02 | `…024633Z` | PASS | False | `invalid(natural_completion)` | 10/3 | 786.0 | 1 / **completed** | cancelled | 83.5 |
| S1-03 | `…024805Z` | PASS | **True** | — | 10/3 | 947.0 | 1 / interrupted | cancelled | 43.2 |
| S1-04 | `…024857Z` | PASS | False | `invalid(natural_completion)` | 10/3 | 1102.1 | 1 / **completed** | cancelled | 83.1 |
| S1-05 | `…025028Z` | PASS | False | `invalid(natural_completion)` | 10/3 | 957.7 | 1 / **completed** | cancelled | 96.4 |
| S1-06 | `…025212Z` | PASS | **True** | — | 11/4 | 1005.4 | 1 / interrupted | cancelled | 47.1 |
| S2-01 | `…025352Z` | PASS | **True** | — | 10/3 | 901.5 | 1 / interrupted | cancelled | 49.8 |
| S2-02 | `…025450Z` | UNDECIDABLE | False | `invalid(other:tree_short_model)` | 8/0 | — | none | — | 80.1 |

- **valid_n = 3/8** (< 6 gate). **natural_completion = 3** (S1-02/S1-04/S1-05; root truth
  terminal reason `completed` = natural completion, single column, **not** KPI, **not** a stop).
- Failure classes: `tree_short_model` 2, `natural_completion` 3 (excluded bucket), valid 3.
  `invalid(dom_flip_missing)=0`, `product_anomaly_n=0`, identity 0.0ms on every valid case.
- Segment 2 used one controlled restart (own-stack only, readiness ok).
- Per brief: **3/8 < 6/8 → report first, then proceed with the single authorized n21 run (E).**
  Expected yield at this valid rate (~37.5%) is below 21 within 60 attempts / 3600s; the run is
  still executed as authorized and reported honestly (four values, no gate relaxation).
