# R9 T0 V-P probes — static self-test record

- Date: 2026-10-27 (local)
- Scope: `test_reports/f27/r9/probes/**` only.
- **No dev instance was started, stopped or contacted. No kernel/bridge lifecycle action. No
  build. No npm/pnpm. No product code, test, `public/` or anchor was modified.**
- **Nothing here claims a live pass.** Every live verdict must still be produced by V-L
  (V2a / V2b / V3) under the G-T2 gate and recorded in its own evidence file.

## Assets

| File | MD5 | Bytes |
|---|---|---|
| `cdp_common.py` | `805B12CFA55117F03EA3B996812C6706` | 34954 |
| `intent_timeline.py` | `30EAEFC3DE517164393542FB38407831` | 30630 |
| `delay_injection.py` | `41E1B0509EE3B53D84814BA4F65AA2D5` | 14829 |
| `cross_turn_probe.py` | `1D1ECE69708A54E09297193BBBA854F8` | 16661 |
| `v2a_calibration.py` | `D7D7F7CF6C32436A383EBF59057A491F` | 34397 |
| `v2b_ghost_cases.py` | `5A2A8F685F39D25EF58C977BFF374963` | 91471 |
| `prelive_gate.py` | `2B4225EB24C02DD132A4923083FF8AA7` | 13916 |
| `README.md` | (see recompute) | — |
| `SELFTEST.md` | (this file) | — |

**G-T2b r2 batch (2026-10-27, P0-3/P1-14/15/16/19)** — pre-r2 hashes are preserved:
`cdp_common.py 64E1893D786B94AFA3F4C31FA2937D19` (34755 B), `intent_timeline.py
1B0BA988E64D8F753AA0D3828A6C54C5` (29527 B), `v2a_calibration.py
A0B1BAB4E7BE3A47FD80FD62EFFA307B` (29594 B), `v2b_ghost_cases.py
B5B1BDE0859BEB30810044CC4FF46C5F` (81714 B), `prelive_gate.py
475E2652B24542F9FB4E7A76377BFAFC` (13340 B).

**G-T2b batch (2026-10-27)** — the pre-batch hashes are preserved for traceability:
`cdp_common.py FEE443C93DD39AF06C80D25A019DC7E6` (28511 B), `intent_timeline.py
5F297B42B3CAAA67D15B7B0644E8A18E` (25211 B), `v2a_calibration.py
DD455656E6D2A4B445C42EFBDBC43384` (25667 B), `v2b_ghost_cases.py
9BCE05FAFBDF28E4FB687A65F991F47C` (60205 B). `delay_injection.py` / `cross_turn_probe.py`
are unchanged from the R9-P revision.

**R9-P revision (2026-10-27)** — the pre-revision hashes are preserved here for traceability:
`cdp_common.py 82B9291047A4D9BB29A950A8969D48D6` (10653 B), `intent_timeline.py
6571EE53069689FD09B50813DB55E4FB` (15898 B), `README.md
42847FA2B6362171FBFF14722D9F13AC` (9000 B). `delay_injection.py` and `cross_turn_probe.py`
are unchanged.

Runtime dependencies verified on this box: Python 3.13.5, `websockets` 16.0, `requests` 2.32.5.

## 1. Syntax compile

```
cd test_reports/f27/r9/probes
python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py
```

Result: `rc=0` (`PY_COMPILE_OK`).

## 2. Offline judgement red-first proof (two-run)

```
python intent_timeline.py --selftest-judge
python delay_injection.py --selftest-judge
python cross_turn_probe.py --selftest-judge
python v2a_calibration.py --selftest-judge
python v2b_ghost_cases.py --selftest-judge
python prelive_gate.py --selftest-judge
```

| Probe | Judgement | GREEN | RED | ok |
|---|---|---|---|---|
| intent_timeline | `classify` (no_dev / undecidable / observed, r9 anchor 0, timeOrigin change) | pass | pass | true |
| intent_timeline | `summarize` (first/last rel, ghost lifecycle, baseline diff, phase cross-check) | pass | pass | true |
| intent_timeline | `panel_closed_not_applicable` (ghost/node DOM n/a when panel closed) | pass | pass | true |
| intent_timeline | `cdp_common.pick_phase` (entry chip vs panel root) | pass | pass | true |
| intent_timeline | `cdp_common.distribution` (<2 ⇒ null + insufficient_samples) | pass | pass | true |
| intent_timeline | `cdp_common.timings_derived` (intent→start, start→DOM) | pass | pass | true |
| intent_timeline | `cdp_common.timings_missing_ring` (missing ring never green) | pass | pass | true |
| intent_timeline | `cdp_common.scope_ring_stale` (**P0-2** stale entries excluded) | pass | pass | true |
| intent_timeline | `cdp_common.scope_ring_old_intent_new_start` (old intentAt never leaks) | pass | pass | true |
| intent_timeline | `cdp_common.baseline_guard` (**P1-10** 9333 refused unless allowed) | pass | pass | true |
| intent_timeline | `anchor_core_only_undecidable` (**P1-14** cluster nodes only) | pass | pass | true |
| delay_injection | `classify_hook` + `classify_overall` (`hook_missing` never green) | pass | pass | true |
| delay_injection | `analyze_arm` + `delay_sensitivity` (first-seen, delta) | pass | pass | true |
| cross_turn_probe | `classify_kernel` (HTML fallback / 0 session / 0 message) | pass | pass | true |
| cross_turn_probe | `extract_task_id` (object vs JSON string) | pass | pass | true |
| **v2a_calibration** | `phase_transitions` + `phase_values_seen` | pass | pass | true |
| **v2a_calibration** | `summarize_dom` (ghost / real first-seen, pre-injection baseline) | pass | pass | true |
| **v2a_calibration** | `panel_closed_not_applicable` | pass | pass | true |
| **v2a_calibration** | `baseline_pre_injection` (**P1-1** pre-existing node is not "new") | pass | pass | true |
| **v2a_calibration** | `composer_ready_gate` (**P1-15** non-idle composer ⇒ undecidable) | pass | pass | true |
| **v2a_calibration** | `pre_injection_clean` (**P0-3** residual ghost/pending/panel-closed) | pass | pass | true |
| **v2a_calibration** | `classify` (no_dev / undecidable / injection not retrievable / r9 core anchor 0) | pass | pass | true |
| **v2b_ghost_cases** | `replacement_judge` (ring `childSessionId` pairing) | pass | pass | true |
| **v2b_ghost_cases** | `ring_scope_stale_entries` (**P0-2**) | pass | pass | true |
| **v2b_ghost_cases** | `stray_ghost_excluded_from_series` (**P0-3**) | pass | pass | true |
| **v2b_ghost_cases** | `idle_node_not_new` (**P0-3**) | pass | pass | true |
| **v2b_ghost_cases** | `stray_start_after_idle_not_scoped` (**P0-3**) | pass | pass | true |
| **v2b_ghost_cases** | `pre_injection_clean` (**P0-3** residual ⇒ undecidable) | pass | pass | true |
| **v2b_ghost_cases** | `anchor_core_only_undecidable` (**P1-14**) | pass | pass | true |
| **v2b_ghost_cases** | `replacement_timeout_removal_not_matched` (**P1-4**) | pass | pass | true |
| **v2b_ghost_cases** | `replacement_late_ghost_not_matched` (**P1-4**) | pass | pass | true |
| **v2b_ghost_cases** | `start_before_reveal_judge` | pass | pass | true |
| **v2b_ghost_cases** | `start_before_reveal_ghost_seen` | pass | pass | true |
| **v2b_ghost_cases** | `timeout_judge` (survival + no-start-known + no-cancel) | pass | pass | true |
| **v2b_ghost_cases** | `timeout_start_unknown_not_matched` (**P1-5**) | pass | pass | true |
| **v2b_ghost_cases** | `timeout_short_survival_not_matched` (**P1-5**) | pass | pass | true |
| **v2b_ghost_cases** | `timeout_cancel_evidence_not_matched` (**P1-5**) | pass | pass | true |
| **v2b_ghost_cases** | `restored_judge` + `restored_ghost_after_not_matched` | pass | pass | true |
| **v2b_ghost_cases** | `governance_judge` + `governance_absent_not_pass` | pass | pass | true |
| **v2b_ghost_cases** | `concurrency2_judge` | pass | pass | true |
| **v2b_ghost_cases** | `concurrency2_dom_required_ring_support_only` (**P1-3**) | pass | pass | true |
| **v2b_ghost_cases** | `pending_equals_ghost_mismatch_support` (**P1-2/P1-16**) | pass | pass | true |
| **v2b_ghost_cases** | `pending_no_dom_anchor_not_applicable` (**P1-16**) | pass | pass | true |
| **v2b_ghost_cases** | `finish_case_guards` (`observed` only when all required matched, **P1-6**) | pass | pass | true |
| **prelive_gate** | `classify_gate` (stable window vs origin/HMR/resource change) | pass | pass | true |
| **prelive_gate** | `diff_resources` (HMR URL delta) | pass | pass | true |
| **prelive_gate** | `fingerprint_empty` (empty bundle ⇒ undecidable) | pass | pass | true |

Result: `intent_timeline` 11/11, `v2a_calibration` 7/7, `v2b_ghost_cases` 24/24,
`prelive_gate` 3/3 — all `ok: true` (only grew, no judge removed).

`v2b_ghost_cases.py --selftest-judge` additionally emits `synthetic_payloads` — one labelled
(`synthetic_fixture: true`, `live: false`, `product_verdict: not_evaluated`) payload per case so
the JSON shape and the per-criterion `matched/evaluable/basis` fields can be inspected without a
live run. They are **not** evidence of the product.

RED is the counterfactual assertion that must raise `AssertionError`; GREEN is the positive
fixture that must pass. Both passing ⇒ the judgement is not always-true.

This is the offline red-first record for the **judgement functions**. Live load-bearing proof
(RED → GREEN → ablation back to red → restore green) remains a V-A obligation.

## 3. Static discipline audit

| Check | Command | Result |
|---|---|---|
| no-window flag present and bound to every child spawn | `Select-String -Path *.py -Pattern "subprocess\.|creationflags|CREATE_NO_WINDOW"` | only `cdp_common.py:88 subprocess.run(...)` and `cdp_common.py:95 creationflags=CREATE_NO_WINDOW`; the probes themselves spawn **no** child process |
| loop audit | `Select-String -Path *.py -Pattern "while True"` | 2 hits (both in `cdp_common.py`), accounted for below |
| deadline / cap present | `Select-String -Path *.py -Pattern "Deadline\(|HARD_TICK_CAP|remaining\(\)"` | 38 occurrences; `MAX_DEADLINE_S=120`, `LONG_DEADLINE_CAP_S=300`, `HARD_TICK_CAP=5000`, per-probe / per-case deadlines |
| P0-3 order | code review | v2b: `enable_panel → wait_for_idle → vars → pre_tick/ring → snapshot@injection → pre_injection_clean → inject → sample → readback`; v2a: `panel → wait_for_idle → pre_tick/ring → snapshot@injection → inject → sample → readback` |
| P1-14 anchor gate | code review + selftest | `anchor_hit` uses `r9CoreHits` (entry chip / entry phase / root phase ≥1); cluster-node-only ⇒ `undecidable` |
| baseline port refusal | `Select-String -Path *.py -Pattern "9333|baseline_guard"` | `cdp_common.baseline_guard` + guard in `find_page`; `--allow-baseline` on v2a / v2b / gate; refusal exits 2 |
| connection closure | code review | CDP `__aexit__` cancels reader + `ws.close()`; `requests.Session.close()` in `finally`; `sqlite3` `con.close()` in `finally` |
| no unbounded loop | code review | see below |

`while True` inventory (line numbers after the G-T2b batch):

1. `cdp_common.py:200` — CDP websocket reader task. Terminated by `task.cancel()` in
   `Cdp.__aexit__` and by socket close; not a polling loop.
2. `cdp_common.py:249` — `bounded_poll`. Every iteration appends a bounded single-shot sample;
   loop breaks on `deadline.expired()` and on `HARD_TICK_CAP` (5000). Callers also wrap the
   whole run in `asyncio.wait_for(...)`.

All other loops are `for` loops bounded by `max_sessions`, `delays`, `cases`, `max_ticks`, or a
deadline. The new `bounded_poll_until` is a `for` loop with `max_ticks` + deadline.

Deadline caps:

- `intent_timeline`: `--deadline` default 115 s, clamped to ≤120 s, outer `wait_for(135 s)`.
- `delay_injection`: `--deadline` default 115 s, clamped to ≤120 s; per-arm window
  `min(arm_seconds, remaining-2)`; outer `wait_for(140 s)`.
- `cross_turn_probe`: `--deadline` default 115 s, ≤120 s; stops scanning when
  `remaining < 7 s`; every HTTP call has a 6–8 s timeout.
- **v2a_calibration**: `--deadline` default 240 s, hard cap 300 s; outer `wait_for(320 s)`;
  every sub-poll (panel / echo / sampling) gets its own bounded deadline.
- **v2b_ghost_cases**: per case ≤45 s, `--case all` ≤290 s, hard cap 300 s; outer
  `wait_for(320 s)`; each case's observe window is `min(--case-window, remaining-1)`.
- **prelive_gate**: `--deadline` default 20 s, cap 60 s; observation `--observe` default 5 s;
  outer `wait_for(80 s)`.

## 4. Negative-path runs (bogus endpoints, no dev touched)

To prove the probes fail closed instead of guessing, each was pointed at an unused port, and
the baseline port was refused offline:

```
$env:R9_CDP_PORT="9399"; python intent_timeline.py --deadline 3 --out out\_neg_intent_no_dev.json
$env:R9_CDP_PORT="9399"; python delay_injection.py --delays 0,150 --arm-seconds 2 --deadline 8 --out out\_neg_delay_no_dev.json
$env:R9_KERNEL_BASE="http://127.0.0.1:9"; python cross_turn_probe.py --deadline 8 --max-sessions 2 --out out\_neg_cross_no_dev.json
$env:R9_CDP_PORT="9399"; python intent_timeline.py --deadline 3 --out out\_neg_intent_no_dev_r9p2.json
$env:R9_CDP_PORT="9399"; python v2a_calibration.py --deadline 3 --no-panel --out out\_neg_v2a_no_dev_r9p2.json
$env:R9_CDP_PORT="9399"; python v2b_ghost_cases.py --case replacement --deadline 3 --out-dir out
$env:R9_CDP_PORT="9399"; python prelive_gate.py --deadline 3 --observe 1 --out out\_neg_gate_no_dev.json

# baseline refusal (no connection attempt; exit 2)
$env:R9_CDP_PORT="9333"; python intent_timeline.py --deadline 2
$env:R9_CDP_PORT="9333"; python v2a_calibration.py --deadline 2
$env:R9_CDP_PORT="9333"; python v2b_ghost_cases.py --case all --deadline 2
$env:R9_CDP_PORT="9333"; python prelive_gate.py --deadline 2
```

| Probe | Result | Evidence |
|---|---|---|
| intent_timeline | `status=no_dev`, `cdp_unreachable` | `out/_neg_intent_no_dev_r9p2.json` |
| v2a_calibration | `status=no_dev`, `cdp_unreachable` | `out/_neg_v2a_no_dev_r9p2.json` |
| v2b_ghost_cases | per-case `verdict=no_dev`, `cdp_unreachable` | `out/v2b_replacement_*.json` + `out/v2b_summary_*.json` |
| prelive_gate | `verdict=no_dev`, `cdp_unreachable` | `out/_neg_gate_no_dev.json` |
| all four | CDP 9333 ⇒ `refused=true`, `refusal_reason=baseline_port_forbidden`, exit **2** | stdout / per-case JSON |

None of these emitted `observed` or any product red/green, and none contacted a real page.

## 5. What these probes still owe (not claimed here)

1. **G-T2b correction (2026-10-27)**: the host timing ring `window.__R9_INTENT_TIMINGS__`
   **exists** now (`useClusterIntentBridge.ts`: `intentKey / parentKernelSessionId /
   childKernelSessionId? / childSessionId? / intentAt? / startAt? / revealedAt? / restored?`).
   `intentAt` is optional (start-only frames) and must never be used as an `intent→start`
   sample. Node `data-r9-session-id` is still **pending from the V leaf**; probes read it when
   present and fall back to `data-cluster-node`. State is read from `data-state` first.
   (The earlier R9-P note "still missing … `window.__R9_INTENT_TIMINGS__` (0 hits)" is preserved
   as history.)
2. **Intent-key selector is not a contract.** `[data-r9-intent-key]` is the ghost key; if the
   product renames it the probe must be updated, not the product.
3. **Ghost → real pairing is only as good as the mapping.** `v2b` pairs by the ring start
   `childSessionId` first, then node kernel attr, then the read-only cherry DB
   (`sessions.id → agent_session_id`). With none, `real_matches_start_child` is
   `evaluable=false` ⇒ `undecidable`.
4. **Cross-turn "current turn" is kernel-side.** Visibility is derived from the parent's latest
   user message (`kernel_turn_boundary`). Renderer `buildTurnArchive` behaviour is out of scope
   for this read-only probe.
5. **Cherry DB unreadable ⇒ no guess.** `cherry_db_unavailable` is the only allowed outcome.
6. **Live windows remain V-L's.** Offset 14, G-T2 gate, frozen frontend write surface, bundle
   fingerprint + HMR assertion, ≤5 min per round (`AGENTS` §4.13 / §4.15 / §4.16).
7. **No live run was performed by this leaf.** V2a / V2b remain `not_evaluated` at the product
   level; `verdict` is instrument status only (`observed` requires every required criterion to
   match; `observed_partial` is **not** a pass).
8. **G-T2b r2 (P0-3/P1-14/15/16/19)**: the evidence window now starts **after** `wait_for_idle`
   and at the **injection instant** (ring snapshot + node/ghost baseline); a residual ghost or a
   non-idle composer makes the case `undecidable` before injection; series excludes pre-existing
   ghost keys; echo/kernel readback runs **after** the sampling window; `pending_equals_ghost`
   is support-only and `not_applicable` when the chip counts a ghost the DOM does not mount;
   `anchor_hit` requires an R9 core anchor. `prelive_gate` carries
   `hmr_history_not_self_proving: true` (`?t=` normalisation hides past HMR; do a controlled
   reload before the gate).

## 6. Recompute everything above

```
cd test_reports/f27/r9/probes
python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py prelive_gate.py
python intent_timeline.py --selftest-judge
python delay_injection.py --selftest-judge
python cross_turn_probe.py --selftest-judge
python v2a_calibration.py --selftest-judge
python v2b_ghost_cases.py --selftest-judge
python prelive_gate.py --selftest-judge

# baseline refusal (exit 2, no page contact)
$env:R9_CDP_PORT="9333"; python v2a_calibration.py --deadline 2
Get-ChildItem *.py,*.md | ForEach-Object { (Get-FileHash $_.FullName -Algorithm MD5).Hash + "  " + $_.Name }
```
