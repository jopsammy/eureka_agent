# R17-RERUN-V4 leaf WINDOW — run report (terminal/flip window calibration + smoke; n21 NOT run)

> Leaf: R17-RERUN-V4 WINDOW. Scope: R17 harness / R17 own dev-70 stack only.
> **No product closure claimed.** Overall leaf = **BLOCKED at the smoke gate**
> (smoke8G valid 2/8 < 6/8 ⇒ n21 V11 was NOT started, per task D). The smoke batch itself
> is four-value `UNDECIDABLE(insufficient_valid_samples)` with product_anomaly_n=0.

## A. Read-only calibration → `WINDOW_DIAG.md` + `window_diag.json`

Method: read-only join of the KEEPALIVE smoke per-case `stop_pilot.json` + the per-offset
kernel truth DB `kernel-data-70/truth_eureka.db` (`event.type='session.terminal'`,
`appended_at_ms`) + cherry `agents.db` (cherry→kernel session map). Probe:
`_harness/window_calib_v4.py` (mode=ro; n=14 root-stop attempts over smoke8E+8F).

**Terminal write delay** (`terminal_delay_rel_ui = append − t_ui`; n=11 measurable):
min −1091 ms, p50 −491 ms, **p95 = 44050 ms**, max 44050 ms.
- Normal valid roots: truth appends **before** the DOM flip (−1.09..−0.27 s) or within ~1.2 s.
- Both `selfcheck_failed` roots are `reason=completed`, `cause=run_completed`, terminal
  **≈40–46 s after the pause**; the truth-DB timeline for 8F S1-04 shows the root ignored the
  pause and ran its segmented keepalive (`ping -n 8` results at +22.1/+29.9/+38.2 s) + report
  to natural completion (terminal at +46.07 s). The 16 s wait was too short to read a late
  `completed` terminal → mislabelled selfcheck_failed instead of natural_completion.
- **Calibration:** `N_terminal = p95(rel_ui) × 1.5 = 44.05 s × 1.5 = 66.1 s → 66 s`.

**Flip watch** (t_ui-null / late cases):
- 8E S2-02 = **genuine late flip** (readable `running` through 30.2 s; reveal 32.59 s →
  cancelled/terminal).
- 8F S1-05 / S2-01 = **projection-stale** (reads null ≥2 consecutive polls; reload-only
  reveal at 41.9–43.0 s) → widening cannot help; keep UNDECIDABLE, bounded unreadable-exit.
- All live flips in valid cases were observed ≤0.77 s.
- **Calibration:** `N_flip = 32.59 s × 1.25 = 40.7 s → 41 s` + unreadable-streak early-exit.

## B. Implementation (window-only; predicate unchanged) + red-first

`test_reports/r17/_harness/stop_pilot_r17.py`:
- `:112` `TERMINAL_WAIT_S = 66` (was hard-coded `budget_s=16.0`).
- `:124` `FLIP_WATCH_S = 41` (was 30); `:125-126` `FLIP_UNREADABLE_STREAK_MAX=2` /
  `FLIP_UNREADABLE_MIN_S=6`; `:129` `POST_GATE_RESERVE_S=40` (gate budget not shrunk);
  `:131` `FLIP_END_RESERVE_S=10`.
- `:641` `_truth_terminal_wait(root_k, want=1, budget_s=None, deadline=None, read=None)`:
  event-driven early-exit on `count≥1`, clamped to `deadline−now−2 s`, records
  `terminal_wait_ms` (granted) + `terminal_delay_ms` (actual).
- `:666` `flip_read_established()` / `:673` `flip_unreadable_exit()` pure helpers.
- `:1970-2035` flip loop: early-exit on flip (unchanged) + on a sustained unreadable streak
  (projection-stale); records `flip_wait_ms`, `flip_watch_budget_ms`, `flip_early_exit_reason`,
  per-sample `read_established`.
- `:2080-2083` terminal call passes `deadline`; records `terminal_wait_ms`/`terminal_delay_ms`.
- **Not changed:** `v4_common.py` (frozen valid predicate / classification), the completed →
  `natural_completion` bucket, real-pointer gate, F1, fresh userData, KEEPALIVE, N thresholds.
  The changed paths keep the exact same reason strings, so no predicate was relaxed.

**Red-first** `_harness/redfirst_window_v4.py` → `_harness/redfirst_window_v4.json`
`verdict=PASS`, `red_ok=green_ok=true`, `ast_parse ok (2187 lines)`:
1. terminal late-in-window seen (count 1, delay 614 ms ≤ 2000 ms budget) / same delay with a
   too-short budget → count 0 (RED, non-tautology);
2. terminal never appended → count 0 for both short (0.3 s) and long (1.0 s) budgets (no
   fabricated pass);
3. flip early-exit: single transient null / null-streak before min-elapsed do NOT exit;
   sustained streak exits; a readable-but-late flip (all established) never exits; the 41 s
   window covers 32.59 s but the old 30 s did not;
4. completed bucket + frozen valid predicate unchanged (completed → invalid(natural_completion);
   interrupted valid stays valid; terminal_count=0 stays invalid).
Existing red-first re-run all PASS: `redfirst_tree_v4`, `redfirst_env_v4`, `redfirst_keepalive_v4`,
`redfirst_gate_v4`.

## C. Stack (fresh userData preserved)

6 own ports free (5243/9403/23403/23404/8781/23342) → audited `restart_instance`
(kernel_launcher → run_r17 --start-bridge → launch_dev70). Resource gate: avail 9443 MB
(≥6144), CPU peak 24 % (not >85 % for 30 s) ⇒ not blocked. Readiness OK (CDP 2/2, `#/agents`
present, kernel /session 200, offset=70, bridge up). Boot wall 63.7 s.
Evidence: `runs/_BOOT_WINDOW/{boot.json,readiness.json,ready_probes.json,resource_gate.json}`.

## D. smoke8G — `R17_WINDOW_SMOKE8` (segmented keepalive, new windows) — gate NOT met

`--batch-name R17_WINDOW_SMOKE8 --max-attempts 8 --max-segments 2`, env
`R17_ROOT_KEEPALIVE_STYLE=segmented`. Wall 641 s.

| # | nodes/lbl | busy@gate | pause | t_ui (D_total) | term | term_wait/delay | flip_wait | s | class |
|---|---|---|---|---|---|---|---|---|---|
| S1-01 | 10/3 | true | yes | null | interrupted×1 | 33973/1.9 ms | 41159 ms | 83.0 | **dom_flip_missing** (late flip; reveal@42.06 s = cancelled) |
| S1-02 | — | — | no | — | — | — | — | 2.4 | **BLOCKED preflight bridge_healthy** (transient bridge flap; bridge up now) |
| S1-03 | 10/3 | true | yes | 878.6 | interrupted×1 | 66000/1.9 ms | 29 ms | 42.2 | PASS |
| S1-04 | 6/0 | — | no | — | — | — | — | 77.8 | tree_short_model |
| S1-05 | 10/3 | true | yes | 813.6 | interrupted×1 | 66000/1.5 ms | 78 ms | 42.3 | PASS |
| S1-06 | 12/4 | true | yes | null | interrupted×1 | 13049/2.2 ms | 41299 ms | 105.2 | **dom_flip_missing** (DOM ends `succeeded` ≠ terminal policy) |
| S2-01 | 10/3 | true | yes | null | completed×1 | 28364/1.7 ms | 41880 ms | 90.0 | natural_completion (not KPI) |
| S2-02 | 10/0 | — | no | — | — | — | — | 82.0 | tree_short_model |

**valid_n = 2/8**; invalid_by_class = {dom_flip_missing:2, preflight_failed:bridge_healthy:1,
tree_short_model:2, natural_completion:1}; natural_completion=1; product_anomaly_n=0.
D_total valid: p50 813.6 / p95 878.6 ms; identity 0.0 ms.

**Window-fix beats (evidence):** the terminal window fix worked — **no `selfcheck_failed`**;
every case read its terminal in ~2 ms with a 66000 ms granted budget (early-exit), including
the `completed` case that is now correctly bucketed as natural_completion. The flip window
41 s did NOT convert the two `dom_flip_missing` cases: S1-01 stayed readable `running` the
whole 41 s and flipped only at ~42 s (reveal), and S1-06's DOM ended `succeeded` (never a
terminal state by `FLIP_POLICY`). So neither is a projection-stale early-exit regression
(`flip_early_exit_reason=None`, streak_final=0 for all) — the late-flip tail is simply ≥42 s
here, and one case is a DOM/kernel disagreement (`interrupted` vs `succeeded`).

**Gate decision: 2/8 < 6/8 ⇒ STOP; n21 V11 NOT run** (task D: one round only, no new variant).

## E. n21 V11 — NOT RUN (smoke gate failed)

## F. Cleanup (own PID only) — PASS

Step 1 (`_harness/cleanup_window.py`) killed the recorded `start_dev` tree → 5243/9403/23403/
23404 free; then the own kernel (23342) was killed. The bridge guardian (50304 →
`u0_http_bridge` 46204) needed the guardian-tree kill; finish step killed the verified
guardian tree → **all 6 own ports free**, residue empty, shared 8770/23336/23333/4096 unchanged,
fresh userData-70 / kernel-data-70 preserved, avail back to 9712 MB.
Evidence: `runs/_CLEANUP_WINDOW/{cleanup.json (step1, pre-finish), cleanup_finish.json (PASS)}`.

## Evidence paths

- Calibration: `WINDOW_DIAG.md`, `window_diag.json`, `_harness/window_calib_v4.py`
- Change + red-first: `test_reports/r17/_harness/stop_pilot_r17.py` (:112,:124-131,:641,:666-673,
  :1970-2035,:2080-2083); `_harness/redfirst_window_v4.py` → `redfirst_window_v4.json`
- Boot: `runs/_BOOT_WINDOW/`
- Smoke: `runs/R17_WINDOW_SMOKE8/` (`samples.jsonl`, `SUMMARY.json`, per-case `run/stop_pilot.json`),
  console `_harness/_smoke8G_console.log`
- Cleanup: `runs/_CLEANUP_WINDOW/`

## Recommendation for the next round (NOT executed here; no product closure)

The 41 s flip window is marginally short: a new late flip appeared at ~42 s, and one
`interrupted` root's DOM ends `succeeded` (a kernel↔DOM disagreement the window cannot fix).
If the next leaf widens `N_flip` it must re-calibrate from this new tail (e.g. ≥44 s × factor)
and keep the bounded unreadable-exit; the `succeeded`-vs-`interrupted` disagreement should be
triaged as a projection/policy question, not a window question. Terminal window (66 s) is
behaviourally correct (no selfcheck_failed; completed→natural_completion works).
