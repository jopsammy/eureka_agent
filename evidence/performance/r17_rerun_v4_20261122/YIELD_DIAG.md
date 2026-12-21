# YIELD_DIAG — R17-RERUN-V4 leaf YIELD (Phase 1, read-only)

> Source: `runs/R17_ROOT_N21V8/**` (34 attempts) + kernel truth DB
> `test_reports/r17/arms/clean/kernel-data-70/truth_eureka.db` (mode=ro).
> Raw machine output: `yield_diag.json` (this dir). **All root-cause labels are
> `candidate` — this file records evidence, not conclusions.**
> No stack was started for this phase.

## 1. Timing composition (实测, per-case wall)

`wall_actual_s` per attempt (within-case, excludes segment restart):

| metric | value |
|---|---|
| n | 34 |
| mean | **57.5 s** |
| median | 47.5 s |
| min / max | 38.6 / **93.9** s |
| effective (runner 34 attempts incl. 7 restarts + gaps) | **≈89.2 s** |

Per-phase means (ms) over all attempts (phase = `stop_pilot.step_events` / poll trace):

| phase | mean | source |
|---|---|---|
| `bind_active_root` | **14 624** | `step_events[bind_active_root].elapsed_ms` |
| `inject_prompt` | 4 612 (skewed by 8 failures) | `step_events[inject_prompt]` |
| gate wait | **29 504** (skewed by full-budget tree_short/gate) | `poll_trace[-1].t_s*1000` |
| `terminal` wait | 1 610 | `terminal.waited_ms` |
| flip watch | 0.0–36.5 s (valid cases ≤1.1 s; early-exit works) | `flip_observe_elapsed_s` |

**Valid-case composition (≈44 s):** bind ~14 s + inject ~1.2 s + gate ~22–25 s +
terminal ~0 + flip ~0.1 s + overhead ~4 s.

### Compressible points (file:line)

| # | point | where | evidence | candidate manipulation |
|---|---|---|---|---|
| P1 | **bind poll loop 0.8 s × ≤25**, then kernel-map wait 0.5 s × ≤24 | `probe_r17.py:2292-2314` | ~14 s in *every* case | poll cadence is the latency; do **not** shorten the wait itself (precondition), but reuse the same read cadence |
| P2 | **gate budget 60 s** runs to budget for tree_short/gate | `stop_pilot_r17.py:1143-1361` (`GATE_BUDGET_S=60`) | tree_short wall 79–89 s | **early-exit** when the root truth is already terminal and node<tree_min (cannot gate) → C1 |
| P3 | **DOM read stall** `read_layout` eval timeout=10 s, no early stop | `build_tree_r17.py:240-245`, `stop_pilot_r17.py:806-834` | `read_layout_error:TimeoutError` ×3 over ~60 s (S6-01/S7-02/S5-01) | bounded **dom_error streak** early-exit → C2 |
| P4 | **injection focus retry** 5 s ×3 = ~14 s on a stalled CDP | `probe_r17.py:993-999, 1055-1074`, `stop_pilot_r17.py:1022-1062` | `inject_pre_focus` step_timeout ×5 cases | bounded **fail-fast precheck** + keep single submit → I1 |
| P5 | fullscreen entered only at `node≥10 AND root_busy` | `stop_pilot_r17.py:1251-1274` | labels only render in fullscreen; slow trees reach 10 after idle → labels stay 0 | earlier fullscreen entry (`FS_ENTER_MIN`) → T2 |

## 2. `tree_short` (6) + `gate_not_reached` (2) — evidence-derived sub-classes

Truth DB (`event` table, `tool.call.name='task'`) fan-out for each root, plus
DOM poll trace:

| case | reason | root_k | 1st-turn task calls | child sessions | max_node | fs | sub-class (candidate) |
|---|---|---|---|---|---|---|---|
| S2-04 | tree_short | **null** | – | – | 1 | no | **root_k_pending** (kernel map never landed in 41.8 s window) |
| S2-05 | tree_short | ses_lehi… | **0 (0 assistant msgs)** | 0 | 1 | no | **model_no_response** (root busy 7 polls, 0 output) |
| S3-04 | tree_short | ses_mxyo… | **0 (0 assistant msgs)** | 0 | 1 | no | **model_no_response** |
| S3-02 | tree_short | ses_wl7v… | **4** | **2** | 6 | no | **partial_fanout** (4 fired, 2 materialised) |
| S7-02 | tree_short | ses_3zev… | **4** | **2** | 2 | no | **partial_fanout** + DOM stall (node 1→2) |
| S6-01 | tree_short | ses_pesu… | **4** | **4** | 1 | no | **dom_projection_stall** (tree in kernel, DOM read timed out) |
| S3-05 | gate_nr | ses_ergb… | **4** | **4** | 13 | **no** | **dom_projection_stall / fs-not-entered** (node≥10 only after idle) |
| S5-01 | gate_nr | ses_ii2t… | **4** | **4** | 12 | **no** | **dom_projection_stall / fs-not-entered** |

**Key finding (candidate):** the v4 concurrent-fanout prompt is **working** — 6 of
8 analysed roots fired **4 task calls in the first assistant round**. The
failures are **not** primarily "model no fan-out". They split into:

1. **`dom_projection_stall` (3) + `partial_fanout` (2)** — the tree exists (or
   partly exists) in the kernel but the DOM gate does not see it: either the
   renderer `Runtime.evaluate` stalls (`read_layout_error:TimeoutError`, S6-01 /
   S7-02) or fullscreen (needed for `[data-label]`) is never entered because the
   entry condition needs `node≥10 AND root_busy` and slow trees reach 10 only
   after the root went idle (S3-05 / S5-01, `fs_entered=None`).
2. **`model_no_response` (2)** — root produces **zero** assistant messages (the
   model call did not yield within the gate window). A nudge cannot help.
3. **`root_k_pending` (1)** — root cherry renders but its kernel mapping never
   resolves inside the gate window.

`fs-entry transition` (all cases): every **valid** case enters fullscreen at
`node=10` and immediately reads `label=3..4`; the failed gate cases **never**
enter fullscreen (`fs_entered=None`) → `label_count` stays 0 → `tree_gate_ok`
(`node≥10 AND label≥2`) can never be true.

**Candidate root causes (not conclusions):**
- Prompt wording is **not** the dominant cause (roots fan out).
- Fullscreen-entry ordering **is** a plausible cause for the label=0 gate cases.
- DOM/renderer stall (`read_layout_error:TimeoutError`) is a plausible cause for
  the DOM-projection cases; reconnect does **not** fix a blocked renderer main
  thread, but a bounded early-exit bounds the time cost.
- Partial child materialisation (4 calls → 2 children) is a plausible
  concurrency/spawn cause.

## 3. Injection failures (5 + 2 + 1)

| case | invalid_reason | focus | type | read | submit | post | failed phase |
|---|---|---|---|---|---|---|---|
| S4-01 | unconfirmed_after_submit | 2.8 s | 1.27 s | 8.8 ms | **timeout 5 s** | **timeout 5 s** | submit |
| S4-02 | not_established | **5 s ×3** | – | – | – | – | pre_focus |
| S6-03 | not_established | **5 s ×3** | – | – | – | – | pre_focus |
| S7-03 | not_established | **5 s ×3** | – | – | – | – | pre_focus |
| S7-04 | not_established | **5 s ×3** | – | – | – | – | pre_focus |
| S7-06 | not_established | **5 s ×3** | – | – | – | – | pre_focus |
| S4-03 | step_timeout:inject_prompt | – | – | – | – | – | outer 26 s wall |
| S4-04 | step_timeout:inject_prompt | – | – | – | – | – | outer 26 s wall |

**Finding (candidate):** every `injection_not_established` fails at
`inject_pre_focus` with `cdp.eval(FOCUS_CLEAR_JS)` timing out at the 5 s floor
**on all 3 attempts** (~14 s). This is a **CDP/renderer stall**, not a handler
cost (healthy focus is p95 12 ms, `measure_inject_timings.json`). The stalls
cluster in later segments (S4 / S6 / S7), consistent with renderer degradation
under the heavy cluster-tree load. `cdp_common.Cdp.cmd` matches responses by id
and drops timed-out futures, so the socket is **not** poisoned; the renderer
main thread is blocked. A longer timeout would only move the failure later; a
bounded fail-fast precheck bounds the time cost, and keeping the submit single
is mandatory (double-run guard).

## 4. Effective-attempt arithmetic

- `run_r17_root_n21_v4.py`: `WALL_BUDGET_S=3600`, `RESTART_RESERVE_S=600`,
  `SEGMENT_MAX_CASES=6`, `MAX_SEGMENTS=8`, `MAX_ATTEMPTS=60` →
  case slots ≤ 8×6 = 48; effective ≈89.2 s/attempt in V8.
- Compression targets (C1+C2+I1+T2): cut tree_short/natural/gate from
  ~80–94 s toward ~40–50 s and injection stalls to fail-fast, so per attempt
  drops well under 70 s and ≥50 attempts fit (needs segment cap headroom).

## 5. What this diagnosis does NOT claim

- It does not prove the fullscreen-ordering fix will pass S3-05/S5-01 (the tree
  may genuinely fill to 10 only after idle).
- It does not prove a nudge will recover no-fanout roots (6/8 roots already fan
  out; 2 are model no-response, 1 is root_k pending).
- DOM-projection stalls are renderer-side; only their **time cost** is
  compressible from the harness, not the renderer throughput.
