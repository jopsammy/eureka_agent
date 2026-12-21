# R17-RERUN-V4 leaf WINDOW — terminal / flip window calibration

> Leaf: R17-RERUN-V4 WINDOW (terminal/flip time-window calibration + smoke + n21).
> Scope: R17 test harness only; **no product closure claimed**. Read-only calibration first
> (no stack touched), then the window-only code change + red-first, then evidence.
> Sources (all opened `mode=ro`): the smoke batches `R17_KEEPALIVE_SMOKE8(E)` /
> `R17_KEEPALIVE_SMOKE8F` per-case `run/stop_pilot.json`; the per-offset kernel truth DB
> `test_reports/r17/arms/clean/kernel-data-70/truth_eureka.db` (`event.type='session.terminal'`,
> `appended_at_ms`); and the cherry DB `userData-70/Data/agents.db` (cherry id → kernel
> `agent_session_id`). Probe: `_harness/window_calib_v4.py` → `window_diag.json`.

## A1. Terminal write delay (truth DB append time vs pause / vs DOM flip)

`terminal_delay_rel_stop = truth.session.terminal.appended_at_ms − t_stop` (trusted pointerdown)
and `terminal_delay_rel_ui = appended_at_ms − t_ui` (DOM flip), n=14 root-stop attempts
(8E+8F), 11 with a DOM flip.

| batch | case | reason | term@now | inst count / waited | rel_stop (ms) | rel_ui (ms) |
|---|---|---|---|---|---|---|
| 8E | S1-02 | selfcheck_failed | 1 | 0 / 16147 | **40605.9** | **39852.4** |
| 8E | S1-04 | PASS | 1 | 1 / 1.8 | 596.3 | −272.8 |
| 8E | S1-05 | PASS | 1 | 1 / 1.5 | 318.5 | −827.0 |
| 8E | S1-06 | PASS | 1 | 1 / 1.6 | 245.6 | −559.0 |
| 8E | S2-01 | PASS | 1 | 1 / 1.4 | 289.6 | −1091.0 |
| 8E | S2-02 | dom_flip_missing | 1 | 1 / 1.7 | 234.2 | — (no flip) |
| 8F | S1-01 | PASS | 1 | 1 / 1.9 | 263.3 | −485.8 |
| 8F | S1-02 | PASS | 1 | 1 / 2.3 | 300.7 | −498.9 |
| 8F | S1-03 | PASS | 1 | 1 / 1.7 | 1103.8 | −596.2 |
| 8F | S1-04 | selfcheck_failed | 1 | 0 / 16048.6 | **46072.2** | **44050.0** |
| 8F | S1-05 | natural_completion | 1 | 1 / 1.8 | 33844.2 | — (no flip) |
| 8F | S2-01 | dom_flip_missing | 1 | 1 / 1.3 | 284.1 | — (no flip) |
| 8F | S2-02 | PASS | 1 | 1 / 1.5 | 230.3 | −491.2 |
| 8F | S2-03 | PASS | 1 | 1 / 1.7 | 1987.6 | −337.2 |

Distribution (nearest-rank):
- `rel_ui` (n=11): min −1091, p50 −491, **p95 = 44050**, max 44050.
- `rel_stop` (n=14): min 230, p50 301, p95 = 46072, max 46072.

Interpretation:
- **Normal valid roots**: the kernel terminal is appended BEFORE the DOM flip (−1.1s .. −0.27s)
  or within ~1.2s ⇒ the current early read already sees `count=1` (waited 1.3–2.3 ms).
- **Both `selfcheck_failed` roots are `reason=completed`, `cause=run_completed`**, and the
  terminal lands **≈40–46 s after the pause**. The truth-DB event timeline for 8F S1-04 proves
  the cause: after the pause at t=0 the root kept running its **segmented keepalive**
  (`ping -n 8` tool.results at +22.1 / +29.9 / +38.2 s), then `message.assistant` at +46.0 s
  and `session.terminal` at +46.07 s. So the 16 s terminal wait was simply **too short to read
  a late `completed` terminal** — they should have been `natural_completion`, not
  `selfcheck_failed`. (Window extension does NOT turn them into valid KPI samples; it lets the
  instrument read the true `completed` reason and bucket them honestly.)

**Calibration:** `N_terminal = p95(rel_ui) × safety = 44.05 s × 1.5 = 66.1 s → 66 s`
(early-exit on `count>=1`, clamped to `deadline−now−2 s`). Source: this `window_diag.json`
`calibration.terminal_wait`.

## A2. Flip watch — late flip vs projection-stale

Each `t_ui`-null / late case, from its `root_dom_timeline` + `reveal_probe`:

| batch | case | term | flip window | readable / null samples | max null streak | reveal (t_rel, state/activity) | class |
|---|---|---|---|---|---|---|---|
| 8E | S2-02 | interrupted | 30 s (elapsed 30.7) | 44 / 0 | 0 | 32.59 s, cancelled/terminal | **late flip** (readable `running` through 30.2 s, flipped by 32.59 s) |
| 8F | S1-05 | completed | 30 s (elapsed 33.2) | 1 / 5 | 5 | 43.04 s, cancelled/waiting_children | **projection-stale** (eval-null after 6.6 s; reload-only reveal) — and natural_completion |
| 8F | S2-01 | interrupted | 30 s (elapsed 34.4) | 3 / 4 | 2 | 41.92 s, cancelled/waiting_children | **projection-stale** (eval-null bursts; reload-only reveal) |

All live flips in the 11 valid cases were observed at **≤0.77 s** after the pause. The only
genuine late flip arrived at **≈32.6 s**, i.e. just past the old 30 s window.

**Classification (conclusion, not a probe candidate):**
- 8E S2-02 = **flip 晚到** → a widened window catches it. 
- 8F S1-05 / S2-01 = **投影不更新（读不到）**, NOT late → widening cannot help; a reload is the
  only reveal. They must stay `UNDECIDABLE(root_dom_no_flip)`; the window must stay bounded.

**Calibration:** `N_flip = 32.59 s × 1.25 = 40.7 s → 41 s`, plus an **unreadable-streak
early-exit** (`≥2 consecutive unestablished reads after ≥6 s` ⇒ projection-stale, stop).
Source: this `window_diag.json` `calibration.flip_watch`.

## What changed (window-only; predicate unchanged)

`test_reports/r17/_harness/stop_pilot_r17.py`:
- `TERMINAL_WAIT_S = 66` (was a hard-coded `budget_s=16.0`); `_truth_terminal_wait` now takes
  `deadline`, early-exits on `count>=1`, clamps to `deadline−now−2 s`, and records
  `terminal_wait_ms` (budget granted) + `terminal_delay_ms` (actual).
- `FLIP_WATCH_S = 41` (was 30); `FLIP_END_RESERVE_S = 10`; `POST_GATE_RESERVE_S = 40` kept
  (gate budget not shrunk). New pure helpers `flip_read_established()` /
  `flip_unreadable_exit()`; the loop early-exits on flip (unchanged) and on a sustained
  unreadable streak (new). Records `flip_wait_ms`, `flip_watch_budget_ms`,
  `flip_early_exit_reason`, and per-sample `read_established`.
- **Not changed:** the frozen valid predicate / classification (`v4_common.py`), the completed
  → `natural_completion` bucket, the real-pointer gate, F1, fresh userData, KEEPALIVE.
  Both changed paths keep the exact same reason strings (`no_terminal_dom_flip_observed`,
  and `completed` → `natural_completion`), so no predicate/threshold was relaxed.

Red-first: `_harness/redfirst_window_v4.py` → `_harness/redfirst_window_v4.json`
(`verdict=PASS`; terminal late-in-window passes / too-short misses / never-appended stays 0 /
flip early-exit no-false-positive / completed bucket unchanged; `ast.parse` OK).
