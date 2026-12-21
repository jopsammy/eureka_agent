# E3^5 CONTROL (no profiler / no tracing) -- panel controls test

- verdict: **BLOCKED(panel_not_opened)**
- instrument_enabled: **False** (NO Profiler.start / NO Tracing.start)
- boot_count: 1 ; stop_reason: None
- case_active_elapsed_s: 11.9
- ui_mount: ready=True elapsed=0.0s attempts=1
- ui_mount_last_markers: madoka_present=1 trigger=1 shell=2 hash=#/agents
- trigger rect: attempts=0 dispatched=False rect=None
- panel: opened=False dom_changed=None (total_nodes None->None, panel_root None->None)
- evaluate max consecutive timeouts: 0 ; http: 0
- cpu: samples=1 gt_100_count=0 (DUT signal only, NOT localization)

## Verdict rule
- panel opens (DOM change) + NO instrument -> `panel_controls=profiler` (instrument interference vs E3^4)
- panel unopened + 3 consecutive evaluate timeouts -> `panel_controls=renderer_hang` (P0 renderer hang)
- BLOCKED(ui_mount_not_ready) / BLOCKED(<other>) are NEVER localizations

## Limits
- case<=110.0s; mount<=20.0s; rect<=3 attempts x 3.0s; panel<=10.0s; evaluate every 5.0s @ 5.0s timeout; stall 30.0s
- evaluate('1+1') success is NOT a readiness predicate; only real DOM.

_This is a controlled experiment, NOT a product red/green. F701-a not closed; R14 not run._
