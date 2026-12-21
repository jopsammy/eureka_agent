# E3^5 instrument (panel-first) CPU profile analysis (renderer)

- verdict: **PROFILE_NO_OVERLAP**
- verdict gate: panel mounted but no >60% long-task/degradation overlap
- boot_count: 1 ; stop_reason: window_45s_complete ; observe: 45.0s / capture 45.58s of 45.0s ; capture_span: 47.52s

## UI mount + panel gate (BEFORE any instrument)

- ui_mount: ready=True elapsed=0.0s attempts=1 predicate=`madoka_present>=1 AND trigger>=1 AND shell>=1` stop=None
- ui_mount_last_markers: madoka_present=1 trigger=1 shell=2 hash=#/agents
- trigger rect: attempts=1/3 per_timeout=3.0s rect={'x': 748, 'y': 51, 'w': 43, 'h': 30} dispatched=True
- panel_open_verified=True (shell_real=1 root=1 nodes=1, assert 0.01s / budget 10.0s)
- panel_dom: total_nodes 694->886 ; panel_root 0->1 ; dom_changed=True ; post_panel_action={"attempted": true, "dispatched": true, "kind": "tab_click", "text": "归档"} ; action DOM delta=-80

## Instrument order (panel FIRST)

- rule: panel MUST open before Profiler.start/Tracing.start
- panel_opened_ts=1794796856.39 ; instrument_start_ts=1794796856.718 ; delta=0.328s ; panel_before_instrument=True
- profiler_started=True stop_ok=True ; tracing_started=True mode=ReportEvents_ReturnAsStream_false
- profile covers panel window: True ; panel window: [1794796856.39, 1794796904.239] ; panel open at capture end: True

## Trace

- trace present: False ; wait budget=20.0s elapsed=1.74s ; absent reasons=None
- **trace unavailable -> DOWNGRADED judgment: the PROFILE panel-window segment is the判定 (see trace/trace_absent.json); no trace is fabricated.**

## Metrics (cpuprofile)

| metric | value |
|---|---|
| present | True |
| busy_ratio | 0.0401 |
| long_task_count | 2 |
| long_task_total_s | 0.147 |
| long_task_max_s | 0.082 |
| **long_task_ratio_window (>0.60 required)** | **0.0031** |
| panel_window_long_task_ratio (secondary) | 0.0031 |
| trace task_event_name | - |

## Degradation window

- shared stop counter: {"limit": 3, "consec": 0, "max_consec": 0, "tripped": false, "trip_stage": null}
- eval samples: 16 {"observe_panel_open": 9, "panel_assert": 1, "panel_open_at_flush": 1, "panel_post_action_markers": 1, "panel_render_only_read": 1, "pre_click": 1, "trigger_rect": 1, "ui_mount": 1}
- eval timeouts: 0 ; max consecutive: 0
- http timeouts: 0 ; max consecutive: 0
- cpu>100 samples: 1 ; span: 1.0s
- confirmed_degradation: False ; total: 1.0s ; intervals: [[1794796856.558, 1794796857.558]]
- overlap with long tasks: 0.08s

## Top hot stacks (self time, cpuprofile)

| # | function | self_ms | self_ratio |
|---|---|---|---|
| 1 | (program) | 1648.5 | 0.8625 |
| 2 | run | 109.88 | 0.0575 |
| 3 | (garbage collector) | 43.48 | 0.0227 |
| 4 | insertBefore | 25.63 | 0.0134 |
| 5 | removeChild | 10.77 | 0.0056 |
| 6 | exports.jsx | 7.71 | 0.004 |
| 7 | prepareFreshStack | 5.96 | 0.0031 |
| 8 | exports.jsxDEV | 5.18 | 0.0027 |
| 9 | now | 3.62 | 0.0019 |
| 10 | createElementNS | 3.05 | 0.0016 |

## Long tasks (top 10)

- [1794796857.132->1794796857.214] 0.082s (cpuprofile)
- [1794796860.303->1794796860.368] 0.065s (cpuprofile)

## Verdict detail

- panel gate: panel mounted but no >60% long-task/degradation overlap
- profile-only oracle (secondary, NOT a localization): PROFILE_NO_OVERLAP
- reason: PROFILE_NO_OVERLAP: no confirmed degradation window
- profile_has_panel_segment: True ; trace_has_panel_window: None ; instrument_after_panel: True

## Limits

- cpu_profile_target: renderer page target (electron renderer main thread). Electron MAIN process is not profiled via page CDP; main-process cost is only per-PID CPU.
- profile_presence_required: localization requires a captured cpuprofile OR trace task events; absent -> UNDECIDABLE(no_profiler).
- ui_mount_gate: real DOM predicate madoka_present>=1 AND trigger>=1 AND shell>=1 (#root childElementCount>0); evaluate('1+1') and the hash are NOT readiness predicates; <=20s.
- panel_gate: trigger rect read <=3 attempts x <=3s; panel DOM assert [data-cluster-tree-panel=shell]>=1 AND [data-cluster-panel-root=true]>=1 within <=10s.
- instrument_order: Profiler.start / Tracing.start happen ONLY after the panel opened (instrument_order.json carries both panel_opened_ts and instrument_start_ts).
- trace_wait: Tracing.tracingComplete waited >=20s with heartbeat; absent -> trace/trace_absent.json and the PROFILE panel-window segment is the downgraded判定 (no fabricated trace).
- stop_rule: ONE shared counter: 3 consecutive evaluate timeouts (any stage incl. panel) OR 3 HTTP timeouts OR STALL 30s.
- flush_first: on stop: Tracing.end (wait >=20s) + Profiler.stop land BEFORE any cleanup.
- panel_required_for_localization: no panel -> no localization: CPU>100% is a DUT-side signal only.

## Annotation (E3^5 instrument, 2026-11-16)

- **Verdict = `PROFILE_NO_OVERLAP`** (six-value result: not `PASS`, not a localization).
  Panel opened (`panel_root 0->1`, `total_nodes 694->886`), the profile covers the panel
  window (`profile_has_panel_segment=True`), but the long-task ratio is **0.0031 (<=0.60)**
  and there is **no confirmed degradation window** (0 evaluate timeouts, 0 HTTP timeouts,
  CPU>100 only 1s < 5s threshold). CPU-side signal alone is never a localization.
- **P0 freeze NOT reproduced** (`未复现`). All 9 post-instrument evaluates returned in
  1.2–1.7 ms; HTTP `/` returned in 1–24 ms for the whole 45 s window; the shared stop
  counter stayed at 0 consecutive timeouts. This is the opposite of E3^4, where the same
  UI path (instrument-first) produced 3 consecutive 5 s evaluate timeouts before the click.
- **Instrument order (the point of this run)**: `panel_opened_ts=1794796856.39`,
  `instrument_start_ts=1794796856.718`, **delta = +0.328 s** → the panel opened BEFORE
  Profiler.start/Tracing.start (`panel_before_instrument=True`). Instrumenting after the
  panel therefore does not block the panel open, and with the panel open the renderer is
  responsive for the whole observation window.
- **Trace downgrade (explicit, no fabrication)**: `Tracing.tracingComplete` DID arrive
  after 1.74 s, but carried no `value`/stream (ReportEvents mode delivers payload via
  `Tracing.dataCollected`, which this runner does not collect). The reason string in
  `trace/trace_absent.json` ("lost") is imprecise; `trace/trace_absent_annotation.json`
  supersedes it. Judgment therefore uses the **profile panel-window segment** per the run
  contract. No trace file was fabricated.
- **D-T2 instrument defect #1 (not a DUT signal)**: attempt 1 of the run phase crashed the
  rect read (`UnboundLocalError: t1` in the success path) → rect read failed 3/3, no click,
  panel never opened, verdict `BLOCKED(panel_not_opened)`. Partial preserved in
  `dev/run_attempt1_dt2/**`. Fixed (t1 assigned in the success path; `click.json` now always
  written) and the run phase was re-executed **on the SAME boot** (DUT pid 960 never
  restarted; `boot_count=1`). No oracle/threshold was changed.
- **D-T1 selftest defect**: the first selftest run was 33/34 due to a wrong counterfactual
  assertion in the new shared-stop-counter check (fed a success into the old observe
  counter). Fixed the assertion only; final selftest **34/34 PASS**
  (`selftest/selftest.json`; failed iteration kept in `f40_selftest/**`).

## Contrast (three arms, same UI path)

| aspect | E3^4 (instrument first) | E3^5 CONTROL (no instrument) | **E3^5 instrument (panel first)** |
|---|---|---|---|
| panel opened | no | yes (<1 s) | **yes (0.01 s after click)** |
| click dispatched | no | yes @769.5,66.0 | **yes @769.5,66.0** |
| instrument order | profiler before any panel action | none | **panel_opened +0.328 s -> instrument** |
| panel-window evaluate | 3 consecutive 5 s timeouts | all <15 ms | **all 1.2–1.7 ms** |
| profile | 45 long tasks, ratio 0.108 | - | **2 long tasks, ratio 0.0031** |
| verdict | BLOCKED(panel_not_opened) | panel_controls=profiler | **PROFILE_NO_OVERLAP** |

_This is an instrumented control experiment, NOT a product red/green. F701-a not closed; R14 not run._
