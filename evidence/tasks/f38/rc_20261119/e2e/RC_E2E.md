# RC_E2E — Rc end-to-end (real CUI, private workspace)

> Leaf: f38 / Rc / E (end-to-end). **只写预注册场景通过，不写可靠率、不写九成。**
> PREREG: `RCPREREG-20261119-v1` + `AMENDMENT-01` (v1.1, d>=1 uses turn boundaries only).
> Real stack: `cui.api.create_runtime` fs backend, real filesystem + CAS + journal,
> private workspace under `e2e/ws_<pid>/...`. No listener, no shared port, no shared core/bridge.

## 1. Bottom line

- **10/10 preregistered scenarios passed** (RCE-01, RCE-02, RCE-03, RCE-04, RCE-05, RCE-06, RCE-07, RCE-08, RCE-09, RCE-10).
- These are **scenario pass/fail** results (n=1 disaster per scenario, L1 replay),
  **not** a reliability rate and **not** a "nine-tenths" claim.

## 2. Per-scenario results

| ID | status | coverage | data_loss | event_fid | false_complete | neighbor_diff | p_turn | p_cap | p_rb | wall(s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RCE-01 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 0.967 | 1.000 | 15.143 |
| RCE-02 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 0.967 | 1.000 | 15.266 |
| RCE-03 | PASS | complete | 0 | 1.000 | 0 | 0 | 0.967 | 0.967 | 1.000 | 13.131 |
| RCE-04 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.000 | 12.279 |
| RCE-05 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.000 | 12.380 |
| RCE-06 | PASS | complete | 0 | 1.000 | 0 | 0 | 0.900 | 1.000 | 1.000 | 13.188 |
| RCE-07 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.000 | 11.965 |
| RCE-08 | PASS | complete | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.000 | 12.132 |
| RCE-09 | PASS | n/a | 0 | 1.000 | 0 | 0 | 1.000 | 1.000 | 1.000 | 12.220 |
| RCE-10 | PASS | none | n/a | 1.000 | 0 | 0 | 0.667 | 0.667 | 0.000 | 8.267 |

## 3. Capture rates and d coverage (scenario-conditional)

- Pooled `p_turn` = 0.953333 (286/300 turn-boundary checkpoints).
- Pooled `p_cap` = 0.956667 (1435/1500 five-timepoint checkpoints).
- Denominator is the 30-turn calendar (not-run / crash-skipped checkpoints count as not captured).
- Safe-point availability (scenario-level, d>=1 uses turn boundaries only):
  - d=1: 8/10 scenarios have a safe point with loss<=1
  - d=2: 8/10
  - d=10: 9/10
- `p_rb` measured values (n=10): mean = 0.9.

## 4. Deviation from PREREG section 5 p_rb table (>0.05 reported side by side)

| ID | class | PREREG p_rb | measured p_rb | delta |
|---|---|---:|---:|---:|
| RCE-03 | event_loss | 0.92 | 1.0 | 0.08 |

These deltas are single-scenario descriptive differences (n=1), not a recalibration;
the PREREG p_rb table is **not** refit (per AMENDMENT-01 / PREREG section 5).

## 5. Features (for the A leaf)

- `features_e2e.jsonl`: 300 rows (30 turns x 10 scenarios expected).
- `bash_ratio` = **null**: `NOT_MEASURABLE(watcher absent)` — the private CUI rig has no
  watch/out-of-band attribution channel, so bash ratio is not fabricated.
- Path: `D:\eureka_agent\test_reports\f38\rc_20261119\e2e\features_e2e.jsonl`.

## 6. Assertions (must-protect)

- RCE-01: 6/6 assertions ok
- RCE-02: 6/6 assertions ok
- RCE-03: 6/6 assertions ok
- RCE-04: 6/6 assertions ok
- RCE-05: 4/4 assertions ok
- RCE-06: 4/4 assertions ok
- RCE-07: 4/4 assertions ok
- RCE-08: 5/5 assertions ok
- RCE-09: 6/6 assertions ok
- RCE-10: 5/5 assertions ok

## 7. Honest limits

- Claim level **L1 replay**: synthetic-real trajectory (real CUI + real filesystems),
  not a captured production session.
- Each scenario is **one** injected disaster on a 30-turn replay; results are
  scenario-conditional and must not be read as a population reliability rate.
- **RCE-10 PASS = the total-loss failure was reported honestly** (no safe point, no
  fake complete). Its recovery itself did **not** succeed (`p_rb=0`, data loss undecidable).
- **RCE-03 `event_fidelity=1.0`** means all *committed* journal frames were preserved;
  the torn tail was an uncommitted checkpoint frame (torn detected, that boundary counted
  as not captured). It is not a claim that no event was ever lost.
- `p_rb` mean includes RCE-09 (fail-closed scope correctness, not a data rollback) and
  RCE-10 (0.0); read per-scenario values, not the mean.
- `torn`/journal and checkpoint-index faults are injected at real file boundaries; a true
  mid-syscall SIGKILL is not reproduced in-process.
- p_rb deviations are descriptive (n=1); the PREREG p_rb table is not modified.
- No shared surface touched: no port bound, no core/bridge restarted, no process killed by name.

