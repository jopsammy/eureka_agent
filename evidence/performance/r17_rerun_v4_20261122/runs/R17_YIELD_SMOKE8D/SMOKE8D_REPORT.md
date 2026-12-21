# R17-RERUN-V4 / leaf YIELD2 -- smoke8D (low-load) result + gate decision

**Batch:** `R17_YIELD_SMOKE8D` | **Args:** `--max-attempts 8 --max-segments 2` | **Entry:** F40 adapter (`--mdlt-gate hard`, manifest `r17add_ui_normal_stop`, approval `R17-RERUN-V4-N21`)

**Instance:** dev-70 (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342); fresh userData-70 + kernel-data-70 reused, not re-provisioned/archived.

**Boot readiness:** OK -- CDP /json/version 2/2, #/agents tab, kernel /session 200, kernel offset=70, bridge->kernel up, avail 6622.4 MB.

## Headline

- **valid_n = 2 / 8 attempts** (segments 2/2).
- **natural_completion (single bucket, NOT KPI): 2** -> `["R17ROOTV4-S1-06-20261122T185151Z", "R17ROOTV4-S2-01-20261122T185343Z"]`
- **GATE (valid >= 6/8): FAILED -> downstream `n21 V9` NOT RUN** (leaf stop rule).
- Load guardrail: supervisor `NOT_TRIGGERED` (min avail 6782.3 MB, max CPU 58.4%); runner avail_min 7153.6 MB. Both >= 6144 MB.

## Per-case (samples.jsonl + stop_pilot.json; verbatim instrument values)

| # | seg | case_id | valid | class | gate | db_nodes(node/max) | label(max) | busy@stop/max | pause ok/trusted/anchor | pointer real/domclick | t_ui_basis | D_total ms | identity ms (scope) | terminal cnt/reason | natural | fs_exit | seconds(stop_pilot/adapter) | adapter |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T184548Z | False | invalid(other:tree_short_model) | gate_tree/tree_short_model | None/7 | 0 | None/4 | None/None/None | real/False |  |  | None (unavailable) | None/None | False |  | 77.532/78.284 | FAIL |
| 2 | 1 | R17ROOTV4-S1-02-20261122T184714Z | True | VALID | tui/root_dom_terminal_flip | 11/11 | 4 | 5/7 | True/2/True | real/False | state:cancelled | 734.0 | 0.0 (instrument_consistency(t_ui-t_stop)) | 1/interrupted | False | compacted | 41.259/42.176 | PASS |
| 3 | 1 | R17ROOTV4-S1-03-20261122T184803Z | False | invalid(gate_not_reached) | root_completed/completed | None/14 | 4 | None/8 | None/None/None | real/False |  |  | None (unavailable) | None/None | False |  | 78.002/79.191 | FAIL |
| 4 | 1 | R17ROOTV4-S1-04-20261122T184929Z | False | invalid(other:tree_short_model) | root_k_pending/gate_tree | None/6 | 0 | None/4 | None/None/None | real/False |  |  | None (unavailable) | None/None | False |  | 80.689/81.851 | FAIL |
| 5 | 1 | R17ROOTV4-S1-05-20261122T185058Z | True | VALID | tui/root_dom_terminal_flip | 12/12 | 4 | 2/4 | True/2/True | real/False | state:cancelled | 677.1 | 0.0 (instrument_consistency(t_ui-t_stop)) | 1/interrupted | False | compacted | 43.803/44.909 | PASS |
| 6 | 1 | R17ROOTV4-S1-06-20261122T185151Z | False | invalid(natural_completion) | tui/root_dom_terminal_flip | 10/10 | 3 | 3/6 | True/2/True | real/False | state:cancelled | 1166.9 | 0.0 (instrument_consistency(t_ui-t_stop)) | 1/completed | True | compacted | 58.639/59.693 | PASS |
| 7 | 2 | R17ROOTV4-S2-01-20261122T185343Z | False | invalid(natural_completion) | tui/root_dom_terminal_flip | 10/10 | 3 | 3/4 | True/2/True | real/False | state:cancelled | 1452.3 | 0.0 (instrument_consistency(t_ui-t_stop)) | 1/completed | True | compacted | 54.416/55.548 | PASS |
| 8 | 2 | R17ROOTV4-S2-02-20261122T185447Z | False | invalid(dom_flip_missing) | dom/root_dom_no_flip | 11/11 | 4 | 3/5 | True/2/True | real/False |  |  | None (unavailable) | 1/interrupted | False | compacted | 75.24/76.278 | FAIL |

Notes: `D_total = t_ui - t_stop` on one renderer clock; `identity` is `instrument_consistency(t_ui-t_stop)` (NOT a cross-process identity claim). `t_ui_basis=state:cancelled` on valid rows. `natural=completed` rows are the completed bucket (separate from the root-stop KPI).

## Frozen invalid classification tally (SUMMARY.json)

```json
{
 "invalid(other:tree_short_model)": 2,
 "invalid(gate_not_reached)": 1,
 "invalid(natural_completion)": 2,
 "invalid(dom_flip_missing)": 1
}
```

- Raw reasons: `{"tree_short_model": 2, "gate_not_reached_while_busy": 1, "natural_completion": 2, "no_terminal_dom_flip_observed": 1}`
- Invalid classes are the frozen CONTRACT_V4 classifier output (not a causal diagnosis).
- KPI note (completed bucket single-listed): if the 2 `completed` natural completions are set aside, KPI-relevant attempts = 6 with valid_n = 2 -- still below the 6/8 gate.

## D_total (valid only)

```json
{"n": 2, "p50": 677.1, "p95": 734.0, "max": 734.0, "min": 677.1, "mean": 705.5}
```

## Load observations

```json
{
 "supervisor": {
  "min_avail_mb": 6782.3,
  "max_cpu_pct": 58.4
 },
 "guard": {
  "avail_floor_mb": 6144,
  "cpu_ceil_pct": 85.0,
  "cpu_sustain_s": 30.0,
  "poll_s": 5.0
 },
 "supervision_verdict": "NOT_TRIGGERED",
 "runner_resources": {
  "rss_peak_mb": 57.6,
  "avail_min_mb": 7153.6,
  "avail_start_mb": 7787.6,
  "rss_start_mb": 34.1
 },
 "wall_s": 624.2
}
```

## Segments

```json
[{"segment": 1, "valid_n": 2, "stop_reason": "segment_cap", "wall_s": 431.7}, {"segment": 2, "valid_n": 0, "stop_reason": "attempts_budget", "wall_s": 192.3}]
```

## Gate decision

valid_n=2 < 6/8 -> STOP. `n21 V9` (`R17_ROOT_N21V9`) was NOT executed. No product closure claimed; no thresholds relaxed; no samples fabricated.
