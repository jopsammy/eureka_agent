# YIELD smoke summary — R17-RERUN-V4 leaf YIELD (Phase 3)

Stack: dev-70 own stack (kernel 52344 / bridge 21652 / electron 52212 warm, fresh
userData preserved). Env per brief (lease 180000 / kernel_config_70 / write_lag 120000
/ depth 3 / rounds 12 / calls 16 / offset 70 / tag dev-70). Runner
`run_r17_root_n21_v4.py`; MDLT hard; run-scoped evidence.

Three smokes were run; the first (`R17_YIELD_SMOKE8`, 0/8) exposed a self-inflicted
regression that was immediately reverted:

- **Root cause of the 0/8:** T2 (early fullscreen at node>=\`FS_ENTER_MIN\`=4) made
  `[data-label]` render transiently at node 5-8 then **drop to 0 once node>=10**, so
  `tree_gate_ok(node>=10 AND label>=2)` never held. V8 enters fullscreen at node>=10
  (mature tree) and reads label=3-4 stably. → **T2 reverted** to the V8 condition
  (`node>=NODE_MIN AND root_busy`). See `stop_pilot_r17.py` fullscreen branch.

## R17_YIELD_SMOKE8B (after revert) — valid 4/8

| case | valid | class | wall_s |
|---|---|---|---|
| S1-01 | ✗ | invalid(other:selfcheck_failed) — truth terminal_count=0 (write lag), D=839, DOM flip ok | 62.5 |
| S1-02 | ✓ | — | 46.2 |
| S1-03 | ✓ | — | 45.2 |
| S1-04 | ✓ | — | 50.8 |
| S1-05 | ✗ | invalid(dom_flip_missing) — pause ok (trusted), truth terminal interrupted, reveal_probe @33.7s=**cancelled** | 84.3 |
| S1-06 | ✓ | — | 64.2 |
| S2-01 | ✗ | invalid(other:tree_short_model) — root never busy / node=1 | 60.6 |
| S2-02 | ✗ | invalid(dom_flip_missing) — reveal_probe refresh_error TimeoutError (renderer stall) | 94.0 |

per-case mean 63.5 s / median 61.5 s. **valid 4/8 < 6/8.**

## R17_YIELD_SMOKE8C (fresh restart, later, machine under load) — valid 1/3 (aborted)

| case | valid | class | wall_s |
|---|---|---|---|
| S1-01 | ✗ | invalid(dom_flip_missing) | 83.8 |
| S1-02 | ✗ | invalid(other:tree_short_model); **pre-case CDP gate 31.7s**; post_cdp=False | 91.5 |
| S2-01 | ✓ | — | 40.8 |

Seg1 stopped `post_case_cdp_unrecovered` (cdp_dead=1); Seg2 stopped
`pre_case_ws_unrecovered` (cdp_dead=1) after 2 attempts. per-case mean 72.0 s.

## Gate decision

**valid < 6/8** (8B=4/8, 8C=1/4-with-CDP-death). Per the brief the smoke gate is not
met → **STOP, report BLOCKED, do NOT run n21.**

Failure attribution (candidates, from evidence — not conclusions):

- `selfcheck_failed`: kernel `session.terminal` write lag (terminal_count=0 within the
  16s truth wait) while the DOM flip was observed. Known lag class (write_lag env=120s).
- `dom_flip_missing` (x3): pause was accepted (trusted pointer, truth terminal
  `interrupted`), but the root DOM node did not register a terminal flip inside the 30s
  window; `reveal_probe` saw `state=cancelled` ~3s **after** the window (S1-05). This is
  flip latency/observation under current machine load (load_pct ~74%, avail ~7.3GB,
  6 unrelated node procs from 2026-11-21 still resident) — a renderer/observer-timing
  candidate, **not** a product red and **not** caused by the YIELD edits (pause/flip
  path is byte-identical to V8 per backup diff).
- `tree_short_model`: root never went busy / node stayed 1.
- Sustained CDP instability: pre-case gate 31.7s, `post_case_cdp_unrecovered`,
  `pre_case_ws_unrecovered` → maps to `BLOCKED`.

No product red/green is claimed. n21 NOT RUN.
