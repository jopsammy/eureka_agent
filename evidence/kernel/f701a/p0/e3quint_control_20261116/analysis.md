# E3^5 CONTROL (no profiler / no tracing) -- panel controls test

- verdict: **panel_controls=profiler**
- instrument_enabled: **False** (NO Profiler.start / NO Tracing.start)
- boot_count: 1 ; stop_reason: completed_no_stop
- case_active_elapsed_s: 0.77
- ui_mount: ready=True elapsed=0.0s attempts=1
- ui_mount_last_markers: madoka_present=1 trigger=1 shell=2 hash=#/agents
- trigger rect: attempts=1 dispatched=True rect={'x': 748, 'y': 51, 'w': 43, 'h': 30}
- panel: opened=True dom_changed=True (total_nodes 694->886, panel_root 0->1)
- evaluate max consecutive timeouts: 0 ; http: 0
- cpu: samples=1 gt_100_count=0 (DUT signal only, NOT localization)

## Verdict rule
- panel opens (DOM change) + NO instrument -> `panel_controls=profiler` (instrument interference vs E3^4)
- panel unopened + 3 consecutive evaluate timeouts -> `panel_controls=renderer_hang` (P0 renderer hang)
- BLOCKED(ui_mount_not_ready) / BLOCKED(<other>) are NEVER localizations

## Limits
- case<=110.0s; mount<=20.0s; rect<=3 attempts x 3.0s; panel<=10.0s; evaluate every 5.0s @ 5.0s timeout; stall 30.0s
- evaluate('1+1') success is NOT a readiness predicate; only real DOM.

## Contrast with E3^4 (with profiler/tracing)

| aspect | E3^4 (instrument ON) | E3^5 control (instrument OFF) |
|---|---|---|
| UI mount | 1/1/2 ready +7.49s | 1/1/2 ready (pre-mounted) |
| panel-before evaluate | 3 consecutive 5s timeouts | 0 timeouts |
| trigger rect | unread (abort) | read on attempt 1 {x748,y51,w43,h30} |
| click.dispatched | false | true @ (769.5, 66.0) |
| panel DOM | not opened | opened (panel_root 0->1, total_nodes 694->886) |
| verdict | BLOCKED(panel_not_opened) | **panel_controls=profiler** |

Interpretation: the SAME UI path opens the panel in <1s and stays responsive with NO
instrument, while WITH profiler/tracing it was unresponsive for >=15s and never opened.
=> The controlling factor is the instrument (Profiler.start / Tracing.start), i.e.
`panel_controls=profiler` (instrument interference), NOT a renderer hang.

## Instrument-defect incident (D-T2, not a DUT signal)

- Attempt 1 aborted at 11.9s BEFORE any panel action: `progress()` keyword collision
  (`stage=stage` vs positional `stage`) crashed the logger. Fixed (no oracle / no
  threshold change). Partial preserved in `dev/run_attempt1_dt2/**`.
- Same fix unified the sampler + sync evaluate samples into ONE shared list under ONE
  lock (prevents last-writer-wins evidence loss across the two CDP connections).
- Re-ran the run phase on the SAME boot (DUT pid 10168 never restarted; boot_count=1).
  See `instrument_defect_log.json` and `selftest/selftest.json` (14/14 red-first).

_This is a controlled experiment, NOT a product red/green. F701-a not closed; R14 not run._
