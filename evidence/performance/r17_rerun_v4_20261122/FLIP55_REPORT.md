# R17-RERUN-V4 leaf FLIP55 — report (41s→55s flip window + smoke8H + n21 V12)

> Leaf: FLIP55. Scope: **R17 test harness / R17 own dev-70 stack only**. No product / public /
> current-note / dev-77 / shared-surface write. **No product closure claimed.**
> Discipline: G0 (leaf) → popper-sword → popper-sword-coding (probe before judgement, red
> attribution, red-first, four values) → mdlt-machinery (hard, run-scoped, adapter entry).

## Result at a glance (four values, not a product verdict)

| item | result |
|---|---|
| A flip window change + red-first | **GREEN** (RED-before-fix → GREEN-after-fix; `ast.parse` OK; all incumbent red-firsts re-pass) |
| B boot (fresh userData preserved) | **PASS** (readiness 8/8, CDP 2/2, `#/agents`, `/session` 200, offset=70, bridge up, avail 9557MB, CPU peak 30.7% not sustained) |
| C smoke8H | **UNDECIDABLE(insufficient_valid_samples)** — valid 4/8, attempts 8/8, segments 2/2, 515.5s; **gate 6/8 not met**; `product_anomaly_n=0` |
| D n21 V12 | **BLOCKED(resource_pressure)** — supervisor hard stop `avail=6070.6MB < 6144` at t=501.6s (during SEG-02 controlled restart); valid_n=3 at stop; **not** a product red/green |
| E cleanup | **PASS** (6 own ports free, no residue, shared 8770/23336/23333/4096 unchanged, fresh userData-70/kernel-data-70 preserved) |

## A. Flip window 41s → 55s (harness only)

`test_reports/r17/_harness/stop_pilot_r17.py`:
- `:127` `FLIP_WATCH_S = float(os.environ.get("R17_FLIP_WATCH_S", "55"))` (was 41). Comment
  updated: the 8G late tail (~42.06s) moved past 41s; 55s is the ceiling of the >41..<=55 band.
- `:688` `flip_watch_end(observe_started, deadline, watch_s=None)` =
  `min(observe+55, deadline-10)`; `:2046` the flip loop uses it → **code-level wall preserved**
  (TOTAL_WALL_S=118 / adapter 120s not extended; the window only widens when there is room).
- `:699` `flip_observed_within()` / `:709` `flip_late_rescued()` (late-rescue label, `None` when
  no flip) / `:731` `dom_succeeded_vs_interrupted()` (DOM succeeded + kernel interrupted label;
  never a stop).
- `:2094` records `flip_window_s=55`; `:2102` records `flip_late_rescued`; `:2161` records
  `dom_succeeded_vs_interrupted`; `flip_wait_ms` / `flip_watch_budget_ms` unchanged; the
  unreadable-streak early-exit is unchanged.
- **Not changed:** product code, `public/`, the frozen valid predicate / classification
  (`v4_common.validate_sample`/`classify_invalid`), completed→natural_completion bucket,
  real-pointer gate, F1, fresh userData, KEEPALIVE, terminal window 66s, thresholds.

**Red-first** `_harness/redfirst_flip55_v4.py`:
- `_harness/redfirst_flip55_v4.RED-before-fix.json` — run against the pre-edit code →
  `verdict=FAIL`, `FLIP_WATCH_S=41`, all four new helpers absent.
- `_harness/redfirst_flip55_v4.json` (+ `.GREEN-after-fix.json`) — post-edit → `verdict=PASS`,
  `ast_parse ok (2267 lines)`, all six checks:
  1. `FLIP_WATCH_S==55`; a 50s flip is **inside 55s / outside 41s** (the same predicate on the
     old constant misses it = non-tautology); `flip_late_rescued(50s)=True`, with
     `window_s=41 → False`, `30s → False`, `None → None`;
  2. deadline clamp: far deadline grants 55s; `observe=100/deadline=130` → 20s (<55);
     never exceeds 55s nor `deadline-10`;
  3. never-flip stays invalid (`no_terminal_dom_flip_observed`), `flip_py` never fabricates;
  4. `succeeded`/`completed` are never stop terminals (`FLIP_POLICY.never_terminal`);
     `dom_succeeded_vs_interrupted` fires only for no-flip + DOM succeeded + kernel interrupted;
  5. completed bucket + frozen predicate unchanged (completed→`natural_completion`;
     interrupted valid stays valid; terminal_count 0 invalid).
- Incumbent red-firsts re-run **all PASS**: window / tree / env / gate / keepalive / yield /
  completed / flipnoise / timeout / inject / oracle / `redfirst_v4` / `f1_redfirst`.

**Reporting additions (harness only, not in the predicate):** `v4_common.SAMPLE_FIELDS` +
`extract_sample` now carry `flip_window_s / flip_wait_ms / flip_watch_budget_ms /
flip_first_observed_at_s / flip_early_exit_reason / flip_late_rescued /
dom_succeeded_vs_interrupted / tree_short`; the runner SUMMARY/REPORT adds the flip-wait
distribution, late-rescue, dom-succeeded-vs-interrupted, tree-short rate and mean per-case
seconds. `run_r17_root_n21_v4.py --check-only` OK.

## B. Stack boot (fresh preserved) — evidence `runs/_BOOT_FLIP55/`

6 own ports free → `restart_instance`: `start_dev --stop` → ports free → `kernel_launcher`
(23342, healthy after) → `run_r17 --start-bridge` (8781) → `launch_dev70`. readiness 8/8;
CDP `/json/version` 2/2; `/json/list` has `#/agents`; kernel `/session` 200; kernel
`offset=70`; bridge up; resource gate avail 9557.1MB / CPU peak 30.7% (not >85% for 30s);
boot wall 63.9s. Env: `EUREKA_LEASE_TTL_MS=180000`, `EUREKA_EXEC_CONFIG`/`EUREKA_KERNEL_CONFIG_PATH`
= kernel_config_70.json, `EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000`, `TASK_MAX_DEPTH=3`,
`MAX_TOOL_ROUNDS=12`, `MAX_MODEL_CALLS=16`, `R17_OFFSET=70`, `R17_INSTANCE_TAG=dev-70`,
`R17_ROOT_KEEPALIVE_STYLE=segmented`, `R17_ROOT_KEEPALIVE_N=25`.

## C. smoke8H — `R17_FLIP55_SMOKE8` (`--max-attempts 8 --max-segments 2`)

`R17_FLIP55_SMOKE8/{samples.jsonl,SUMMARY.json,REPORT.md,flip55_analysis.json}`; per-case
`R17ROOTV4-*/run/stop_pilot.json`; console `_FLIP55_CTL/smoke8H.runner.log`.

| # | nodes/label | busy@gate | pause | t_ui / D_total | flip_wait | basis | id | term | s | class |
|---|---|---|---|---|---|---|---|---|---|---|
| S1-01 | 10/3 | true | yes | 936.5ms | 95.8ms | state:cancelled | 0.0 | interrupted×1 | 41.5 | **valid** |
| S1-02 | 9/0 | — | no | — | — | — | — | — | 80.6 | tree_short_model |
| S1-03 | 11/4 | true | yes | 816.1ms | 20.8ms | state:cancelled | 0.0 | interrupted×1 | 41.5 | **valid** |
| S1-04 | — | — | no | — | — | — | — | — | 2.5 | preflight BLOCKED bridge_healthy (transient flap) |
| S1-05 | 10/3 | true | yes | 1118.0ms | 536.1ms | state:cancelled | 0.0 | interrupted×1 | 40.5 | **valid** |
| S1-06 | 10/3 | true | yes | 946.1ms | 613.6ms | state:cancelled | 0.0 | completed×1 | 77.9 | natural_completion (not KPI) |
| S2-01 | 11/4 | true | yes | 1400.7ms | 606.8ms | state:cancelled | 0.0 | completed×1 | 74.2 | natural_completion (not KPI) |
| S2-02 | 11/4 | true | yes | 874.7ms | 78.0ms | state:cancelled | 0.0 | interrupted×1 | 43.8 | **valid** |

- **valid_n = 4/8**; D_total (valid) n=4 p50 874.7 / p95 1118.0 / mean 936.3 ms; identity 0.0 ms
  (scope `instrument_consistency`).
- **late-rescue (>41s, <=55s) = 0**: every live flip was ≤0.61s; `flip_window_s=55` was recorded
  and the watch early-exited (flip_wait 20.8–613.6 ms). This smoke had **no** >41s tail; the
  55s benefit is proven offline (50s-in-window RED/GREEN) and is calibrated against 8G's
  42.06s reveal, not exercised live in this batch.
- **`succeeded`**: `dom_succeeded_vs_interrupted = 0` in this batch; the label + policy are
  covered by red-first (and would flag 8G S1-01/S1-06). No DOM `succeeded` was counted as stop.
- **tree_short rate = 1/8 (0.125)** (S1-02: 9 nodes / 0 labels). Plus 1 transient
  bridge-healthy preflight BLOCKED and 2 natural completions. Mean per-case 50.3 s.
- **n21 expectation stated before D**: smoke yield 4/8 (50%) vs N21V8 11/34 (≈32%); projected
  **~14–21 valid** within 3600s — **PASS borderline / UNDECIDABLE plausible**; wall + natural
  completion + tree_short are the binding risks, not the flip window.
- **Baseline held**: pointer_mode `real`, `dom_click_used=false`, trusted_n=2; keepalive
  `segmented` n=25; terminal_wait 66000ms; `completed` → natural bucket; F1 red-first PASS.

## D. n21 V12 — `R17_ROOT_N21V12` (`--max-attempts 60 --max-segments 8`, wall 3600s)

`R17_ROOT_N21V12/{samples.jsonl,SUMMARY.json,flip55_analysis.json,preflight.json}`;
supervision `_FLIP55_CTL/supervision-n21v12.json`, `BLOCKED-n21v12.flag`,
`resource-n21v12.jsonl`, `n21v12.runner.log`.

| # | nodes/label | busy@gate | pause | t_ui / D_total | flip_wait | id | term | s | class |
|---|---|---|---|---|---|---|---|---|---|
| S1-01 | 11/4 | true | yes | 1813.1ms | 1210.5ms | 0.0 | interrupted×1 | 43.4 | **valid** |
| S1-02 | 9/0 | — | no | — | — | — | — | 80.9 | tree_short_model |
| S1-03 | 11/4 | true | yes | 771.9ms | 108.9ms | 0.0 | interrupted×1 | 51.6 | **valid** |
| S1-04 | 13/5 | true | yes | 1730.4ms | 535.0ms | 0.0 | interrupted×1 | 66.9 | **valid** |
| S1-05 | 17/0 | — | no | — | — | — | — | 86.4 | tree_short_model (labels absent / final node<10) |
| S1-06 | — | — | no | — | — | — | — | 4.2 | adapter **BLOCKED resource_avail_low** (before injection) |

- **Four value = BLOCKED(resource_pressure)**. Sequence: S1-06 was blocked by the adapter's own
  resource gate at 04:33:52; then during the SEG-02 controlled restart the supervisor sampled
  `avail=6070.6MB < 6144MB` at t=501.6s and killed the runner PID tree (exact PID, own child
  tree). Runner SUMMARY was last written after SEG-01 (`verdict=null`), so the run-level value
  comes from the supervision breach + BLOCKED flag, **not** a fabricated product verdict.
- valid_n at stop = **3**; attempts 6; segments 1; natural 0; invalid: tree_short 2 +
  adapter resource BLOCKED 1. D_total (valid) n=3 p50 1730.4 / p95 1813.1 / mean 1438.5 ms;
  identity 0.0 ms; flip_window_s=55; flip_wait n=3 p50 535 / p95 1210.5 / max 1210.5 ms;
  late-rescued 0; dom_succeeded_vs_interrupted 0; tree_short 2/6 (0.333); mean per-case
  **65.8 s** (n=5 instrument walls). Wall used 454.6 s (runner) / 502.4 s (supervisor);
  **the 3600s wall was NOT reached** — the stop was a resource precondition.
- **No blind retry / no padding**: a second n21 batch was not started (resource precondition;
  blind retry is forbidden). The 21-valid target is **not** claimed.
- Resource reality: machine avail fell from ~9.7GB (post-cleanup) to 6.07GB during the
  dev-stack restart overlap; the 6144MB floor is the standing §4.16 guardrail.

## E. Cleanup — `runs/_CLEANUP_FLIP55/`

Stage `main`: killed `start_dev` PID tree (36796) + verified own bridge owner tree (51980) →
`cleanup.json` **PASS**. Stage `finish`: no remaining own owners → `cleanup_finish.json`
**PASS**. 6 own ports free (5243/9403/23403/23404/8781/23342); residue empty; shared
8770/23336/23333/4096 unchanged (record-only); fresh `userData-70` / `kernel-data-70`
preserved (not deleted); avail 9275MB. Never killed by name/port; 8778/9346/9429 untouched.

## Evidence paths

- Change: `test_reports/r17/_harness/stop_pilot_r17.py` (:127, :688-750, :2046, :2094-2102,
  :2161); reporting: `_harness/v4_common.py`, `_harness/run_r17_root_n21_v4.py` (backup:
  `_harness/backup_flip55/`).
- Red-first: `_harness/redfirst_flip55_v4.py` → `.RED-before-fix.json` / `.json` /
  `.GREEN-after-fix.json`.
- Boot: `runs/_BOOT_FLIP55/{boot.json,readiness.json,ready_probes.json,resource_gate.json,restart.json}`.
- Smoke: `runs/R17_FLIP55_SMOKE8/` (+ `flip55_analysis.json`).
- n21: `runs/R17_ROOT_N21V12/`; supervision `runs/_FLIP55_CTL/supervision-n21v12.json`.
- Cleanup: `runs/_CLEANUP_FLIP55/{cleanup.json,cleanup_finish.json}`.
- New harness scripts: `_harness/{boot_flip55.py,flip55_supervise.py,flip55_spawn.py,analyze_flip55.py,cleanup_flip55.py}`.

## Residuals / boundary

1. Live late-rescue sample = 0 in smoke8H / n21V12 (no >41s flip appeared); the 55s ceiling is
   proven by red-first and calibrated on 8G (~42.06s), not demonstrated by a live rescue here.
2. n21 V12 is **BLOCKED(resource)**, not UNDECIDABLE(wall) and not PASS; the 21-valid target is
   unproven. Re-running n21 requires the memory precondition to be restored and is a new run,
   not a retry of this one.
3. `dom_succeeded_vs_interrupted` fired 0 times live here; it is exercised by red-first and
   would label the 8G S1-01/S1-06 shape. It never counts as a stop (frozen predicate intact).
4. Smoke had one transient `preflight bridge_healthy` BLOCKED (same flap as 8G S1-02) — a
   precondition flake, not a window/product result.
5. No product closure, no KPI threshold change, no `public/` change.
