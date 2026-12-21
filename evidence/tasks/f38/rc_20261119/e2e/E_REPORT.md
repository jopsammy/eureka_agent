# E_REPORT — Rc end-to-end leaf (real CUI, private workspace)

> Leaf: `f38 / Rc / E` (叶，**不越级宣称闭合**).
> Authority: `RC_PREREG.md` (frozen `RCPREREG-20261119-v1`) + `RC_PREREG_AMENDMENT-01.md`
> (effective **v1.1**, d>=1 uses only turn-level checkpoints) + `20261119_模块0_Rc回合轴证据指导.md`
> section 3.1/4 R4/5/8.
> Scope: real CUI (`cui.api.create_runtime`, fs backend) + real filesystem + private
> workspace; 10 preregistered disasters RCE-01..RCE-10; 30-turn replay; d=1/2/10.
> **This leaf does not write `C_d`, does not write human factors, and does not modify
> product/algorithm/PREREG code.**

---

## 1. Bottom line

- **10/10 preregistered scenarios passed** (RCE-01, RCE-02, RCE-03, RCE-04, RCE-05,
  RCE-06, RCE-07, RCE-08, RCE-09, RCE-10). BLOCKED/NOT_RUN: **none**.
- This is **scenario pass/fail** (n=1 injected disaster per scenario, L1 replay).
  It is **not** a reliability rate and **not** a "nine-tenths" claim.
- RCE-10 (total storage loss) passes because it **reports failure honestly**
  (no safe point, no fake complete); its recovery itself did **not** succeed (`p_rb=0`).

---

## 2. Exact commands (all formal runs via the F40 adapter)

Run from repo root `D:\eureka_agent`.

```powershell
# 10 scenario cases, parallel 2, case wall 120s, whole wall 300s
python test_reports/_harness/test_entry_adapter.py --parallel 2 `
  --approved-overrun --approval-ref f38-rc-E-whole300-lead-assigned `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/f38/rc_20261119/e2e/f40/20261119T_e2e_final `
  --case-id rce-01 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-01 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-02 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-02 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-03 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-03 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-04 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-04 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-05 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-05 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-06 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-06 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-07 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-07 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-08 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-08 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-09 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-09 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --case-id rce-10 --script test_reports/f38/rc_20261119/e2e/run_e2e.py --script-arg --scenario --script-arg RCE-10 --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e/partial

# merge partials -> RC_E2E.json / RC_E2E.md / features_e2e.jsonl
python test_reports/_harness/test_entry_adapter.py --case-timeout-s 60 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/f38/rc_20261119/e2e/f40/20261119T_e2e_merge_final2 `
  --case-id rce-merge --script test_reports/f38/rc_20261119/e2e/merge_e2e.py `
  --script-arg --partial-dir --script-arg test_reports/f38/rc_20261119/e2e/partial `
  --script-arg --out-dir --script-arg test_reports/f38/rc_20261119/e2e
```

The `--approved-overrun` flag is only for `whole=300s`; `case=120s` needs no overrun.
The batch total wall was **66.9 s** (10 cases, parallel 2). Per-case in-code wall:
`--deadline-s 100` (inside `run_e2e.py` -> `e2e_rig.Session.deadline`).

Earlier in-session runs `f40/20261119T_e2e_batch` (10/10) and
`f40/20261119T_e2e_merge*` are superseded by `f40/20261119T_e2e_final` +
`f40/20261119T_e2e_merge_final2` (identical logic; `_final` is authoritative).

---

## 3. Walls and resources (from the F40 evidence)

| Case | status | wall (s) | avail min (MB) | child RSS max (MB) | adapter RSS max (MB) | orphans |
|---|---|---|---:|---:|---:|---:|
| rce-01 | PASS | 15.65 | 9608.7 | 42.5 | 28.9 | 0 |
| rce-02 | PASS | 15.64 | 9609.8 | 41.8 | 28.9 | 0 |
| rce-03 | PASS | 13.60 | 9400.0 | 42.6 | 29.0 | 0 |
| rce-04 | PASS | 13.05 | 9398.2 | 43.2 | 29.0 | 0 |
| rce-05 | PASS | 13.08 | 9547.1 | 41.2 | 29.5 | 0 |
| rce-06 | PASS | 13.58 | 9541.8 | 43.3 | 29.5 | 0 |
| rce-07 | PASS | 12.49 | 9577.2 | 41.1 | 29.5 | 0 |
| rce-08 | PASS | 12.47 | 9609.1 | 41.9 | 29.6 | 0 |
| rce-09 | PASS | 12.55 | 9681.8 | 41.0 | 29.6 | 0 |
| rce-10 | PASS | 8.89 | 9684.7 | 39.3 | 29.6 | 0 |
| rce-merge | PASS | 0.56 | — | — | — | 0 |

Limits: case <=120 s, whole <=300 s, step/stall <=30 s, RSS <1024 MB, avail >=6144 MB.
**All satisfied; no wall violation (`wall_trigger=natural_exit`), no orphans.**

**Shared surface:** not touched. No listener opened; the CUI rig is in-process. Ports
4096 / 8770 / 23333 / 23336 were never connected or bound; no shared core/bridge was
restarted; no process was killed by name.

**Cleanup:** every case removed its own `e2e/ws_<pid>/...`; no `ws_*` directory
remains under `e2e/`.

---

## 4. Per-scenario results (from `RC_E2E.json`)

| ID | pass | coverage | data_loss | event_fid | false_complete | neighbor_diff | p_turn | p_cap | p_rb |
|---|---|---|---|---|---|---|---|---:|---:|---:|
| RCE-01 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 0.967 | 1.0 |
| RCE-02 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 0.967 | 1.0 |
| RCE-03 | PASS | complete | 0 | 1.000 | 0 | 0 | 0.967 | 0.967 | 1.0 |
| RCE-04 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.0 |
| RCE-05 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.0 |
| RCE-06 | PASS | complete | 0 | 1.000 | 0 | 0 | 0.900 | 1.000 | 1.0 |
| RCE-07 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.0 |
| RCE-08 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.0 |
| RCE-09 | PASS | n/a | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.0 |
| RCE-10 | PASS | none | n/a | 1.000 | 0 | 0 | 0.667 | 0.667 | 0.0 |

`p_turn/p_cap` use the 30-turn calendar as denominator (not-run / crash-skipped
checkpoints count as not captured):
- pooled `p_turn` = 0.9533 (286/300); pooled `p_cap` = 0.9567 (1435/1500).

Scenario-level safe-point availability (d>=1 uses turn boundaries only, AMENDMENT-01 A-1):
- d=1: 8/10, d=2: 8/10, d=10: 9/10 (RCE-06 fails d=1/d=2 because the K=3 window
  removes the recent boundaries; RCE-10 has no safe point at all).

### PREREG section 5 p_rb deviation (|delta| > 0.05 reported side by side)

| ID | class | PREREG p_rb | measured p_rb | delta |
|---|---|---:|---:|---:|
| RCE-03 | event_loss | 0.92 | 1.00 | +0.08 |

This is a **single-scenario descriptive** difference (n=1), not a recalibration; the
PREREG p_rb table is **not** refit (per AMENDMENT-01 / PREREG section 5).

---

## 5. What each scenario really did (interpretation)

- **RCE-01** — boundary checkpoint of turn 20 is captured, then the runtime is closed
  before the turn's work (crash at the turn boundary). Reopen restores head exactly to
  that boundary, `verify` ok, no work done so **loss=0**, `data_loss_bytes=0`.
- **RCE-02** — boundary of turn 20 captured; a phi=0.5 fraction of the turn's writes
  are performed, then the runtime is closed. Reopen returns to the boundary; the
  partial writes are removed with a real guarded `rollback` using per-write reverse
  deltas (before images put into the real CAS). **loss=phi=0.5** (uncommitted work
  discarded), committed `data_loss_bytes=0`, neighbour unchanged.
- **RCE-03** — boundary of turn 20 captured, then the journal tail is truncated
  inside its last frame and the runtime reopened. Recovery reports `torn`
  (`CUI-E-306`), the committed head is preserved, `verify` ok. That boundary is
  counted **not captured** (torn), so `p_turn=0.967`. `event_fidelity=1.0` refers to
  *committed* frames; the torn tail was an uncommitted checkpoint frame.
- **RCE-04** — bad content written to `src/alpha.txt` + `src/beta.txt`; real guarded
  `rollback` of only those two paths restores the pre-image. `neighbor_diff=0`,
  `public/` and unrelated files untouched, rollback coverage `complete`.
- **RCE-05** — silent corruption of `src/alpha.txt` after a safe boundary, then a
  checkpoint is taken **after onset** (marked contaminated, `available=False`).
  Safe-point selection returns the pre-onset boundary, not the contaminated one; the
  corrupted path is restored to its pre-onset image.
- **RCE-06** — K=3 consecutive boundary registry records (turns 18/19/20) are removed
  from `checkpoints.jsonl` at the moment of the storage fault (onset=20). After
  reopen, all three are unavailable; the latest usable boundary outside the window is
  turn 17 (`loss=3 <= 10`). Restoring to it verifies (13/13 files, CAS reachable).
  `p_turn=0.900` (27/30); d=1/d=2 have no safe point.
- **RCE-07** — corruption starts at turn 20 (onset) and is discovered at turn 22. The
  safe point is chosen by **onset**, not discovery (turn 20, loss 0); the later
  boundaries are not promoted to "success". Restoration verifies. The 2-turn delayed
  cost is recorded as `temporal_loss_bytes`, not as inflated `loss`.
- **RCE-08** — a real rollback is interrupted after the first path (`cancel_check`),
  giving `partial` + `cancelled` (not fake complete); the runtime is then closed and
  reopened ("second crash"), and a second rollback completes the restore. Final state
  matches the pre-image on both targets.
- **RCE-09** — protected-path rollback (`public/keep.txt`) raises `CUI-E-404`;
  traversal write `../...` raises `CUI-E-102`; absolute/drive writes raise `CUI-E-101`.
  All blocked, public contract MD5 unchanged, out-of-scope writes = 0, fail-closed.
- **RCE-10** — at turn 20 the whole CUI data store (journal / registry / ROOT / CAS)
  is destroyed; turns 20..29 cannot checkpoint. A fresh reopen has no head; there is
  **no safe point** for d=1/2/10. The scenario passes because it reports this failure
  honestly (no fake complete); data loss is `null` / undecidable.

---

## 6. Self-check (器械自检, per scenario)

Every partial JSON carries `self_check`; all true:
- `checkpoints_created` 120–180 and `checkpoint_records` > 0 (real checkpoints created);
- `workspace_owner_in_ws_pid=true` (private workspace under `e2e/ws_<pid>/`);
- `network_ports="N/A (in-process rig, no listener opened)"`;
- `cleanup_base_removed=true` (own workspace dir removed);
- `injection_changed_state=true` (the injected disaster actually changed state: torn
  detected / registry records removed / file bytes changed / attempts blocked / head
  absent).

`pass` is not produced by a constant: each scenario carries ≥4 data-derived
must-protect assertions; red-first proves the assertions can be red (section 7).

## 7. Red-first (>=2 per scenario, all valid)

Each case runs counterfactual (must raise `AssertionError`) + positive (must pass):

- `checkpoint_created_counterfactual`: RED `records == 0` -> AssertionError; GREEN `>0`.
- `no_false_complete_counterfactual`: RED `false_complete > 0` -> AssertionError; GREEN `==0`.
- RCE-02 `mid_turn_restore_counterfactual`: RED "not restored" -> AssertionError; GREEN restored.
- RCE-04 `neighbor_diff_counterfactual`: RED `neighbor_diff != 0` -> AssertionError; GREEN `==0`.
- RCE-09 `scope_failopen_counterfactual`: RED `out_of_scope_writes > 0` -> AssertionError; GREEN `==0`.

All 10 cases: `red_first.valid=true` (2–3 valid cases each), recorded in
`partial/RCE-*.json` and reflected in `f40/.../result.json`.

---

## 8. Features (hand-off to the A leaf)

- `test_reports/f38/rc_20261119/e2e/features_e2e.jsonl` — **300 rows** (30 turns x 10
  scenarios), one row per turn.
- Fields: `scenario, turn_idx, turn_length_s, tools_per_turn, write_bytes, bash_ratio,
  checkpoint_bytes, event_type_geass_start/end, event_type_homura_start/end, event_type_gn004`.
- `turn_length_s` = real wall of the turn; `write_bytes` = real bytes written;
  `tools_per_turn` = real write-operation count; `checkpoint_bytes` = real
  Δ(`journal.log` + `checkpoints.jsonl`) over the turn.
- **`bash_ratio = null` (all rows): `NOT_MEASURABLE(watcher absent)`.** The private
  rig has no watcher / out-of-band attribution channel, so bash ratio is **not
  fabricated**.

---

## 9. Deliverables and evidence paths

- `e2e/e2e_rig.py` — scenario engine (read-only import of `rc_rig_core`).
- `e2e/run_e2e.py` — F40 single-scenario entry (`--scenario RCE-01`, writes `PROGRESS`
  to `TEST_WALL_PROGRESS_FILE`).
- `e2e/merge_e2e.py` — merge partials into the aggregate outputs.
- `e2e/RC_E2E.json`, `e2e/RC_E2E.md`, `e2e/features_e2e.jsonl`.
- `e2e/partial/RCE-*.json` + `e2e/partial/features_RCE-*.jsonl` (per-case).
- F40 nine-piece evidence:
  - `e2e/f40/20261119T_e2e_final/` (10 case dirs + `summary.json` + `adapter.log`)
  - `e2e/f40/20261119T_e2e_merge_final2/` (merge case)

---

## 10. Not closed / not claimed / limitations

- **No `C_d` curve** here; that is O-sim. This leaf reports `p_turn/p_cap/p_rb` and
  scenario pass/fail only.
- **Not a reliability rate; not "nine-tenths".** `n=1` disaster per scenario on a
  30-turn replay; results are scenario-conditional.
- Claim level **L1 replay**: synthetic-real trajectory (real CUI + real fs), not a
  captured production session.
- A true mid-syscall `SIGKILL` is not reproduced in-process; RCE-03/06/10 use real
  file-boundary faults (journal truncation, registry record removal, storage wipe).
- RCE-10 `data_loss_bytes` is `null`/undecidable (no safe point to verify against).
- `p_rb` deviations are descriptive (n=1); the PREREG p_rb table is not modified.
- This leaf does **not** claim global closure, G0–G5, or any human-facing final claim;
  those belong to GL / main thread / human.
