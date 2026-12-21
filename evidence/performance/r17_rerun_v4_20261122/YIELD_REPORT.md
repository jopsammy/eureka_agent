# YIELD REPORT — R17-RERUN-V4 leaf YIELD

> Four-value verdict: **BLOCKED(smoke gate not met + sustained CDP instability)**.
> n21 **NOT RUN** (brief: valid <6/8 → stop, report BLOCKED, do not blind-run n21).
> No product closure claimed. No product red/green claimed.

## A. Phase 1 (read-only) — timing + tree + injection

See `YIELD_DIAG.md` + `_harness/yield_diag.json`. Headlines over V8 (n=34):

- Within-case wall **mean 57.5 s / median 47.5 s**; effective **≈89.2 s/attempt**
  (segment restarts + gaps). Valid case ≈44 s = bind 14 s + inject 1.2 s + gate
  22-25 s + flip ~0.1 s.
- `tree_short` (6) + `gate_not_reached` (2) sub-classes (truth DB `tool.call`):
  roots **did fan out 4 task calls** in round 1 for 6/8 analysable cases →
  **partial_fanout 2**, **dom_projection_stall / fs-not-entered 3**,
  **model_no_response 2**, **root_k_pending 1**. Prompt wording is **not** the
  dominant cause.
- Injection failures (5+2+1): every `injection_not_established` fails at
  `inject_pre_focus` with `cdp.eval` timeout at the 5 s floor ×3 (~14 s) → CDP /
  renderer stall, not handler cost.

## B. Phase 2 — changes (only R17 harness/prompt) + red-first

- `test_reports/r17/_harness/stop_pilot_r17.py`
  - :101 YIELD constants (`NUDGE_AT_S`, `NUDGE_MAX`, `DOM_ERROR_STREAK_MAX`,
    `GATE_TERMINAL_EARLY_EXIT`; `FS_ENTER_MIN` kept but unused after revert).
  - :460 `tree_prompt_nudge` — short one-shot fan-out nudge prompt (pure).
  - :584/:602/:610 pure gate primitives (`gate_early_exit_eligible`,
    `gate_dom_error_early_exit_eligible`, `nudge_eligible`).
  - :1260 **C2** dom-error-streak early-exit (bounded; only when node<tree_min).
  - :1350 **C1** root-terminal-but-short early-exit (bounded; classification
    unchanged → falls through to the same `not gate` branch).
  - :1369 **T3** bounded one-shot fan-out nudge via the REAL pointer (single
    submit; resets busy-anchor + extends gate window; `fanout_nudge_used`).
  - :1423 **T2 REVERTED**: fullscreen entry restored to the V8 condition
    (`node>=NODE_MIN AND root_busy`). The earlier-entry attempt (node>=4) was a
    self-inflicted regression (labels render at node 5-8 then drop to 0 at
    node>=10 → gate never held; SMOKE8 0/8) and was rolled back.
- `test_reports/r17/_harness/probe_r17.py`
  - :1005/:1061 **I1** bounded CDP liveness precheck (`inject_pre_liveness`,
    3 s ×2, pre-submit only) → fail fast on a stalled renderer instead of burning
    ~14 s; single-submit / no-resend untouched.
- New/updated: `_harness/redfirst_yield_v4.py` (+ `.json`), `boot_yield.py`,
  `cleanup_yield.py`, `yield_diag_v4.py`.

**Red-first (offline, `_harness/redfirst_yield_v4.json`): PASS** — RED+GREEN all 4:
① nudge once & no-resubmit; ② early-exit not premature (never cuts node>=tree_min
/ busy / non-terminal); ③ phased retry no double-run; ④ completed bucket
unchanged. `ast.parse` OK for both edited files. All prior red-first suites
(gate/inject/tree/timeout/completed/flipnoise) still PASS → no regression.

## C. Phase 3 — smoke (gate: valid >=6/8)

See `SMOKE_SUMMARY_YIELD.md`. Best reading **4/8** (`R17_YIELD_SMOKE8B`, warm stack,
post-revert): valid S1-02/S1-03/S1-04/S1-06 (45-64 s); invalid =
`selfcheck_failed` (terminal write lag), `dom_flip_missing`×2 (pause accepted,
truth terminal `interrupted`, but root DOM flip registered ~3 s AFTER the 30 s
window — renderer/observer latency under load; `reveal_probe` saw `cancelled`),
`tree_short`. A later fresh-restart smoke (`R17_YIELD_SMOKE8C`) scored 1/4 and hit
**sustained CDP instability** (pre-case gate 31.7 s, `post_case_cdp_unrecovered`,
`pre_case_ws_unrecovered`).

**Per-case means:** SMOKE8B 63.5 s, SMOKE8C 72.0 s.

My new gate features did **not** misfire in 8B: `nudge_used=0` (no root needed it),
`gate_early_exit` fired only for the genuinely-hopeless S2-01 (class unchanged),
`dom_error=0` (C2 not triggered). The pause/flip path is byte-identical to V8
(backup diff: only the fullscreen branch line was rewritten).

## D. Phase 4 — n21: NOT RUN

Gate not met (4/8 < 6/8) and the machine degraded during the session (avail
11.4 GB → 7.3 GB, load_pct ~74 %, sustained CDP unrecoverable). Running n21 would
violate "不盲跑 n21". Four-value = **BLOCKED**.

## E. Phase 5 — cleanup

`_harness/cleanup_yield.py` → `runs/_CLEANUP_YIELD/cleanup.json` **verdict PASS**:
own ports 5243/9403/23403/23404/8781/23342 all free; shared 8770/23336/Cherry
23333/4096 unchanged (record-only); fresh userData-70 + kernel-data-70 preserved
(no delete); residue 0. The dev-70 own bridge-standalone (8781) was stopped by its
exact PID tree after the start_dev tree kill. Unrelated 2026-11-21 node procs left
untouched. avail after cleanup 9.97 GB.

## F. Evidence paths

- `YIELD_DIAG.md`, `_harness/yield_diag.json`, `_harness/yield_diag_v4.py`
- `SMOKE_SUMMARY_YIELD.md`
- `_harness/redfirst_yield_v4.py` / `.json`
- `_harness/boot_yield.py`; `runs/_BOOT_YIELD/`, `runs/_BOOT_YIELD_A/`
- `runs/R17_YIELD_SMOKE8/` (reverted-bug, 0/8), `runs/R17_YIELD_SMOKE8B/` (4/8), `runs/R17_YIELD_SMOKE8C/` (1/4, CDP death)
- `runs/_CLEANUP_YIELD/cleanup.json`
- `_harness/backup_yield/` (pre-edit backups of the 3 touched files)

## G. Why BLOCKED (candidates, from evidence — not conclusions)

- `dom_flip_missing` under load: pause accepted (trusted), truth terminal
  `interrupted`; DOM root flip observed ~3 s past the 30 s window (S1-05
  `reveal_probe`). Renderer/observer timing under machine load — **candidate**, not
  proven environmental vs observer-timing; **not** a product red.
- `selfcheck_failed`: kernel `session.terminal` write lag (terminal_count=0 within
  the 16 s truth wait) — known lag class.
- `tree_short`: root never went busy / node stayed 1.
- Sustained CDP instability in the loaded-machine smoke → `BLOCKED`.
- The YIELD edits are neutral on these (features did not misfire; pause/flip path
  unchanged); the dominant limiter is the current environment (renderer/CDP under
  load), not the harness prompt/injection edits.

## H. task_id

主线程（叶 YIELD）内联执行；本叶未拉起 subagent，无 `task_id`（子代理台账 N/A）。
