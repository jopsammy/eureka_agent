# F40 group lead acceptance record

- **Date**: 2026-11-07
- **Role**: group lead (middle semantic layer owner), F40 test entry adapter
- **Writer task_id**: `ses_e4e38dbd2ffegchHeHSxNJjG5n` (same session; group-lead fix round = continuation, retry_count=1)
- **Status**: accepted for independent GN-004 review; R1 = CAUTION-PASS (no HARD/SOFT_BLOCK); R1 soft findings being closed before trial. **Not closed.**

## 1. Artifacts under acceptance

| Artifact | Lines | SHA256 |
|---|---:|---|
| `test_reports/_harness/test_entry_adapter.py` | 1800 total / 1679 non-empty | `E7DC5DA88DF0ED33881FE0694304EE966ADABC595F67B4A7463F7D8BD69E67C1` |
| `test_reports/_harness/README.md` | 207 total / 153 non-empty | `0BFE85055FE0BB2885A9557E64D4F585FA5703BBE5783B7B58BBE6941B53A38D` |

> GN-004 R1 reported "README 203 行"; this is not reproducible with `Get-Content` (total 147 / non-empty 114). The reviewer's own `--help`/SHA256 checks matched. Recorded as a reviewer-side line-count discrepancy, not a code defect.

## 2. Independent commands run by group lead

| Command | Result |
|---|---|
| `python -m py_compile test_reports/_harness/test_entry_adapter.py` | exit 0 |
| `python test_reports/_harness/test_entry_adapter.py --help` | all 19 required H2 params present; artifact `group_lead_acceptance/cli_help.txt` |
| param checks (arg-before-script / case-id mismatch / missing script) | all exit 2; artifact `group_lead_acceptance/param_checks.txt` |
| `--self-test` writer fix-round run `20261106T170337Z_8180` | exit 0, total 7.15s, 11/11 scenarios pass (writer-reported; artifact exists) |
| `--self-test` group-lead run `20261106T170439Z_28936` | exit 0, total 7.312s, 11/11 scenarios pass |
| `--self-test` R1b run `20261106T171712Z_30396` | exit 0, total **8.934s**, **14/14** scenarios pass (S1–S11 incl. S10a/S10b/S11) |
| `--self-test` R1c run `20261106T172321Z_28704` | exit 0, total **9.567s**, **15/15** scenarios pass (S1–S12 incl. S12 runtime RSS) |
| O5 directed check `self_test/_r1b_o5_check2` | whole=0 → `TIMEOUT`, `whole_deadline_exceeded_before_spawn`, `wall_actual=0.0`, no spawn |
| text scan `stdout=PIPE / stderr=PIPE` | 0 hits |
| text scan `subprocess.run(` | 0 hits |
| text scan `taskkill` | only `["taskkill", "/PID", str(pid), "/T", "/F"]` |
| orphan scan over all `result.json` | 0 cases with non-empty `orphans` |

> **Evidence caveat**: the writer's pre-fix self-test run `20261106T170120Z_22924` was deleted by the writer during its cleanup ("仅保留本轮最终证据"). Group lead has instructed no further evidence deletion. Surviving runs are `20261106T170337Z_8180` (writer) and `20261106T170439Z_28936` (group lead). The pre-fix `6.893s` figure is writer-reported and no longer independently re-runnable.

Latest (R1c) self-test evidence:
`test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/`
- `summary.json`: `all_passed=true`, `exit_code=0`, `wall_actual_total=9.567`, `counts={passed:15, failed:0, total:15}`, `expected_ids` = S1,S2,S3,S4,S5,S6a,S6b,S6c,S7,S8,S9,S10a,S10b,S11,S12
- `time_wall.json`: `total_wall_s=9.567`, `under_budget=true`, `aborted=false`
- 13 case results: `PASS×6 / BLOCKED×4 / FAIL×1 / TIMEOUT×1 / STALL×1`; all `orphans=[]`; UNDECIDABLE covered by S10b pure-function sample (no manufactured internal fault)
- S12: `BLOCKED(resource_rss_high)` after spawn (pid non-null), `kill_method=taskkill`, `wall_violation=true`, `orphans=[]`

Retained runs: `20261106T172244Z_30780` (writer R1c, 9.281s), `20261106T171712Z_30396` (R1b, 8.934s), `20261106T170439Z_28936` (7.312s), `20261106T170337Z_8180` (7.15s). No evidence directory was deleted in R1b/R1c.

## 3. Self-test scenario outcomes (post-fix)

| Scenario | Result | Key evidence |
|---|---|---|
| S1 fast PASS | pass | `PASS` |
| S2 TIMEOUT | pass | `TIMEOUT`, `wall_actual=1.9`, `wall_violation=true`, reason `case_deadline_exceeded:1.5s` |
| S3 STALL | pass | `STALL`, `wall_actual=1.386`, `wall_violation=true` |
| S4 parallel 3 | pass | 3×`PASS`, 3 dirs, `requested=3 / effective=3 / degraded=false` |
| S5 >120s no approval | pass | exit 2, `BLOCKED`, pid=null, stdout empty, `marker_absent`, `wall_actual=0.0` |
| S6a 121s overrun | pass | exit 0, `PASS`, approval recorded (overrun + ref) |
| S6b 301s human | pass | exit 0, `PASS`, approval recorded (human + ref) |
| S6c 301s missing human | pass | exit 2, `BLOCKED`, `human_approval_required` |
| S7 no orphan | pass | token hits `[]`, per-case orphans `[]` |
| S8 resource + cap | pass | avail low / high / RSS; `cap=3/1/1/3`, `est_case_mb=2048` |
| S9 schema | pass | 0 problems; TIMEOUT/STALL `wall_violation=true`; S5 reason semantics |
| S10a FAIL e2e | pass | `FAIL`, `exit_code=7`, `wall_violation=false`, adapter rc=1, reason non-empty |
| S10b UNDECIDABLE pure | pass | internal (trigger) → exit 3; internal (reason) → 3; non-internal → 1; schema `[]` |
| S11 BLOCKED(resource) e2e | pass | exit 2, `BLOCKED`, `blocked_reason=preflight_reason=resource_avail_low`, `pid=null`, stdout empty, `wall_violation=false` |
| S12 runtime RSS e2e | pass | exit 1, `BLOCKED(resource_rss_high)`, spawned then killed (`taskkill`), `wall_violation=true`, `orphans=[]` |
| O5 pre-spawn whole | pass | `TIMEOUT`, `whole_deadline_exceeded_before_spawn`, `wall_actual=0.0`, no spawn |

> R1 soft G-S3 (FAIL/UNDECIDABLE) and G-S6 (`BLOCKED(resource)` end-to-end) are now closed by S10a/S10b/S11. O5 is closed by the pre-spawn whole-deadline check (directed evidence `_r1b_o5_check2`).

## 4. Code-level inspection (by group lead)

- `Popen` used for child launch; watchdog is a `threading.Thread`; wall decisions use `time.monotonic`.
- `stdout`/`stderr` are opened as files; no `PIPE`.
- `taskkill /PID <pid> /T /F` only for the adapter's own recorded PID; psutil fallback also rooted at that PID.
- Preflight blocks approval/resource/script-not-found **before spawn**.
- Case wall starts at spawn (FIX-1): `_start_mono` set in `_spawn`, preflight-blocked `wall_actual=0.0`.
- Dynamic concurrency degradation (FIX-2): `EST_CASE_MB=2048`, `cap_concurrency()` applied in `main`; summary records `requested_concurrency` / `effective_concurrency` / `degraded_by_resource`.
- `_wait_done` safety net bounded by whole-remaining + ≤5s (FIX-3).
- Exit-code mapping matches updated spec §5.5 (FIX-4).
- Six-value statuses + required `result.json` / `summary.json` fields are emitted.

## 5. Deviations found by group lead and fixed before GN-004

| ID | Finding | Fix / verification |
|---|---|---|
| FIX-1 | Case wall included preflight time (spec says excludes) | timer moved to `_spawn`; S5 `wall_actual=0.0`, S2 `started_at` at spawn |
| FIX-2 | H10 dynamic concurrency degradation missing | `cap_concurrency` + `EST_CASE_MB=2048`; S8 assertions + S4 effective concurrency |
| FIX-3 | `_wait_done` safety net could exceed whole wall by >step | bounded to whole-remaining + ≤5s |
| FIX-4 | Exit-code mapping ambiguous vs spec | spec §5.5 updated by group lead + README aligned by writer |
| FIX-5 | Self-test lacked concurrency-cap assertions | S8 extended; S4 end-to-end concurrency check |

## 6. GN-004 R1 result (task_id `ses_e4e2d66e5ffeKFWstXFgHq0mkh`)

- **Verdict**: **CAUTION-PASS (警示放行)**.
- **HARD_BLOCK**: none. **SOFT_BLOCK**: none. Spec §九 red lines: 0 hits.
- **C1–C9**: 成立 (with noted evidence gaps); **C10**: `当前不可判定（待 W3）`; C11 only for R1; C12 成立 (O8 attribution open).
- **8 soft findings** (closed by group lead docs / writer code before R1b): G-S1 stale cross-anchor status; G-S2 missing `cli_help.txt`/param evidence; G-S3 only 4/6 statuses exercised; G-S4 spec §5.5 change without revision trace; G-S5 H11 referenced a non-existent §6.2; G-S6 no end-to-end `BLOCKED(resource)`; G-S7 ACCEPTANCE line-count/artifact issues; G-S8 missing assumptions-vs-inferred + reopen conditions.
- **O5**: whole wall exhausted while queued cases still spawn → pre-spawn whole-deadline check (writer).
- **O8**: `.eureka/skills/**` mtimes 2026-11-07 01:04:16-17, 0 F40 references; F40 write surface excludes `.eureka/**`; attribution `当前不可判定`, escalated to R2/main thread.
- **O13**: cleanup time is included in `wall_actual`; cleanup cap is `step_timeout_s` (≤30s). Accepted/documented; it explains S2 `wall_actual=1.9 > 1.5`.
- **R1 soft closure (group lead + writer)**: G-S1/G-S2/G-S4/G-S5/G-S7/G-S8 docs fixed; G-S3 → S10a/S10b; G-S6 → S11; O5 → pre-spawn whole-deadline check.
- **GN-004 R1b result (task_id `ses_e4e21ca2bffePuwLh9puOtSxrG`)**: **CAUTION-PASS**, no HARD/SOFT_BLOCK; all 8 soft + O5 verified closed; C1–C9/C11/C12 pass; C10 pending W3.
- **R1b low-priority N-1~N-4** (closed by R1c): N-1 topology B6 doc lag; N-2 `--help`/README S1–S9 text; N-3 dual-run traceability; N-4 runtime RSS `BLOCKED(resource)` end-to-end → S12.
- Review records: `test_reports/f40_test_adapter/gn004/R1_review.md`, `.../R1b_review.md`.

## 6.1 W3 trial result (task_id `ses_e4e1c01d4ffewPa7Jd4qZ4a47g`)

| Run | Command (summary) | Result |
|---|---|---|
| T1 | `--script python --script-arg -c --script-arg "print('ok')"` | `PASS`, exit 0, `resolved_kind=exe`, stdout `ok`, `orphans=[]`, outer wall 0.688s |
| T2 | `--script test_reports/f39/graph/check_independent_set.py --script-arg --check-order` | `PASS`, exit 0, `resolved_kind=python`, stdout `COVERAGE: PASS / STRICT_ORDER: 19 edges / RESULT: PASS`, `orphans=[]`, outer wall 0.676s |
| T3 | `--parallel 2` + T1/T2 as two cases | 2×`PASS`, independent dirs `01_python/` and `02_check_independent_set.py/`, `requested=2 / effective=2 / degraded=false`, `orphans=[]`, outer wall 0.716s |

- All cases: `wall_violation=false`; approvals `allowed` (60s/120s ≤120s); no script modification; no dev/kernel/bridge/Cherry.
- Evidence: `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**`.
- **C10 = 成立**.

## 6.2 GN-004 R2 final result (task_id `ses_e4e1a9f3effeFVNa8Nd6xtjbs0`)

- **Verdict**: **CAUTION-PASS (警示放行)**; HARD_BLOCK none; SOFT_BLOCK none; §九 red lines 0 hits; overall not closed.
- **C1–C12**: all 成立, including **C10** via trial T1/T2/T3.
- **H1–H12**: all 成立.
- **Special adjudications**: T2 did not modify the existing script (mtime predates trial; read-only `edges.json`); S12 is a post-spawn runtime resource assertion; `_r1b_o5_check2` is a pre-spawn whole-wall block; O8 judged non-F40 external write (writer unidentified, non-blocking); O1/O2/O3/O4/O6/O9/O11/O12 accepted as observations/residuals.
- **R2-N1/N2**: closed by group lead — `cli_help.txt` regenerated with S1-S12; change doc status/§5 filled.
- **Final wording**: **可进入主线程 AGENTS 强化**.
- Review record: `test_reports/f40_test_adapter/gn004/R2_review.md`.

## 7. Residual risks (accepted into review, not waived)

1. Detached / cross-user grandchild processes may escape PID-tree termination.
2. PID reuse can cause orphan false positives (mitigated by create_time ±2s).
3. Silent long CPU work without output/progress may be judged `STALL`.
4. Windows-only (`CREATE_NO_WINDOW` / `taskkill` / `GlobalMemoryStatusEx`).
5. Without `psutil`, orphan token scanning is unavailable (must not be treated as green).
6. Adapter is not an oracle: A/B/RT judgments remain with scripts/humans.
7. Existing test scripts were not migrated; CI enforcement is not in this batch.
8. `wall_actual` includes cleanup/kill/reap overhead (O13); not a pure child runtime.
9. Reviewer line-count discrepancy for README (203 vs measured 147 total / 114 non-empty) recorded; no code impact.
10. O4: recorded descendants surviving a natural exit are not swept (only non-natural decisions kill the tree); documented residual.
11. O6: resource reading unknown (`avail=None`) is fail-open at the concurrency cap (per-case preflight still checks when readable); documented residual.
12. O8: `.eureka/skills/**` mtime falls in the F40 window but content has 0 F40 references and F40 write surface excludes `.eureka/**`; R2 judged non-F40; writer unidentified (`当前不可判定`).

## 8. Acceptance conclusion

**GN-004 R2 passed (CAUTION-PASS); 可进入主线程 AGENTS 强化.** No self-test failure, no orphan, no PIPE, no sole-external-timeout design, no fuzzy kill. R1 + R1b + R2 all CAUTION-PASS with no HARD/SOFT_BLOCK; 8 soft + O5 + N-1~N-4 closed; S12 adds runtime RSS end-to-end; W3 trial T1/T2/T3 all PASS (4 cases, no orphan); C1–C12 成立. The group lead does **not** claim closure: F40 remains not globally closed, `AGENTS.md` / `current-note.md` were not written, and main-thread AGENTS strengthening + human sign-off are still pending.
