# E3' CPU profile / trace analysis (renderer)

- verdict: **UNDECIDABLE(no_profiler)**
- boot_count: 1 ; stop_reason: None ; observe: Nones / window Nones
- panel_open_verified: None (root=None shell=None nodes=None old_testid=None)

## Metrics

| metric | cpuprofile | trace |
|---|---|---|
| present | False | False |
| busy_ratio | None | None |
| long_task_count | None | None |
| long_task_total_s | None | None |
| long_task_max_s | None | None |
| long_task_ratio_window | None | None |
| task_event_name | - | None |

## Degradation window

- eval timeouts: 0 ; max consecutive: 0
- http timeouts: 0 ; max consecutive: 0
- cpu>100 samples: 0 ; span: 0s
- confirmed_degradation: False ; total: 0s
- overlap with long tasks: 0s ; triple(eval+cpu+http3) window: 0s

## Top hot stacks (self time, cpuprofile)

_no hot stacks (profile absent)_

## Long tasks (top 10)

_none >=50ms_

## Verdict detail

- UNDECIDABLE(no_profiler): neither cpuprofile nor trace task events captured

## Limits


_This is triage, NOT a product red/green. F701-a not closed; R14 not run._
