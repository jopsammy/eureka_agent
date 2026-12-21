# Rb+ R-leaf replay rig

> Leaf: f38 / Rb+ / **R** (minimal realistic replay + rig owner).
> Consumer: **H2 leaf** reuses this rig directly; group Report consumes the
> L0→L1 evidence chain.
> Real stack only: `cui.api.create_runtime` / `create_control`, `backend="fs"`,
> real filesystem + CAS + journal. **No memory backend, no mock.**

---

## 1. What it is / is not

- **Is**: a minimal *realistic replay* driver that records a real write
  trajectory in CUI, takes five-timepoint checkpoints, keeps writing, then
  performs a **real rollback/recovery** and evaluates must-protect assertions.
- **Is not**: the `track_a` harness, an in-memory rig, an H2 7-case claim, or a
  mock-only L0 demo. The 7 hooks here are **real, triggerable injections**; the
  G5 7/7 claim is the H2 leaf's job.

---

## 2. Public interface (`replay_rig.py`)

| Function | Contract |
|---|---|
| `prepare(case_id, seed=SEED_DEFAULT, root_dir=None) -> Ctx` | Create a private `R/ws_<pid>/<case>_<seed>_<nonce>/` workspace + real runtime + base fixture (seed → `tp1` checkpoint → `v1` write → `tp2` checkpoint). |
| `inject(case_id, ctx=None) -> dict` | Perform the case's real fault injection and return `fault_info`. |
| `run(case_id, ctx=None, deadline_seconds=110) -> dict` | Real recovery / rollback + must-protect assertions. Returns the machine result. |
| `observe(ctx) -> dict` | Journal frames, seq/hash chain, checkpoint records, head root/coverage, workspace MD5 map, PID/workspace owner, `network_ports="N/A"`. |
| `cleanup(ctx)` | Close runtime; remove **only** its own `R/ws_<pid>/...` (refuses anything else). No process/port is killed by name. |
| `run_case(case_id, seed, keep=False) -> dict` | High-level `prepare → inject → run → observe → cleanup`. |
| `structural(result) -> dict` | Timing-free projection for same-seed reproducibility comparison. |
| `SUPPORT_MATRIX` | Machine-readable description of each hook. |

### Result fields (required set)

`case_id, pass, rto_ms, data_loss_bytes, event_fidelity, fail_closed,
false_complete, neighbor_diff, coverage, evidence` — plus `assertions[]`,
`metrics`, `fault`, `seed`.

- `pass` = **all** individual `assertions[]` pass (each assertion is a real
  boolean over real state, never a constant).
- `data_loss_bytes` = committed (protected) bytes lost on the recovered path.
- `event_fidelity` = committed journal frames preserved / expected.
- `fail_closed` = recovery/guard rejected corrupt or out-of-scope input instead
  of silently accepting it.
- `false_complete` = checkpoints that claim `coverage=complete` while an expected
  dirty path is absent (must be 0).
- `neighbor_diff` = 1 if a neighbor file changed when it should not (must be 0).

---

## 3. Running

From the repo root:

```powershell
# one case (H2 leaf entry)
python test_reports/f38/rb_plus_20261119/R/rig/run_case.py --case DR-01 --seed 20261119

# all 7 must-protect cases
python test_reports/f38/rb_plus_20261119/R/rig/run_case.py --all --seed 20261119 --out R/all.json
```

`run_case.py` writes `PROGRESS` lines to `TEST_WALL_PROGRESS_FILE` (F40
heartbeat) and exits `0` only if every selected case passes.

G4 smoke (this leaf's acceptance; run through the F40 adapter only):

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f38/rb_plus_20261119/R/rig/run_smoke.py `
  --case-id RBP-G4-smoke `
  --evidence-dir test_reports/f38/rb_plus_20261119/R/f40/<utc>_<pid> `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --json-out test_reports/f38/rb_plus_20261119/R/f40/<utc>_<pid>/summary.json
```

`run_smoke.py` performs: real replay ×2 (same seed) → structural equality →
self-check (injection retrievable / target changed then restored / PID-workspace
owner / journal chain / no port) → red-first (2 counterfactuals must FAIL) →
7-hook liveness → writes `R/RB+_REPLAY.json`.

---

## 4. 7-case support matrix (all real triggers)

| Case | Injection (real) | Must-protect | Real trigger path |
|---|---|---|---|
| **DR-01** | crash after `tp2`, before write | head == checkpoint; target == checkpoint image; no loss | `close()` + `create_runtime` on same `data_dir` |
| **DR-02** | torn journal tail (truncate mid uncommitted frame) | torn detected; committed frames+targets intact; fidelity ≥ .999 | `journal.log` byte truncation + `Journal.recover` (`CUI-E-306`) |
| **DR-03** | bad patch (wrong post-image on targets) | target restored; neighbor diff = 0; excluded intact | real `rollback` over `tp2` reverse deltas |
| **DR-04** | delete workspace file + delete head CAS object | restore from CAS; unreachable object detected; partial (not fake complete) | `rollback` from CAS + `verify` `missing_content` |
| **DR-05** | protected rollback + traversal/absolute/drive + junction + host scope | fail-closed; `out_of_scope_writes=0`; `false_accept=0` | `CUI-E-404` / `CUI-E-101` / `CUI-E-102` + `OpenCodeHost.check_scope` |
| **DR-07** | duplicate ingest + illegal-seq append + dropped uncommitted frame | dedup; seq-gap rejected; torn detected; committed intact | real dedup + storage seq guard + truncation recovery |
| **DR-08** | interrupted rollback (cancel after first path) | partial coverage; resume rollback; all restored; recoverable | `rollback(cancel_check=...)` + second `rollback` |

**DR-06 (optional)**: the rig already produces `coverage=partial` on DR-04 and
DR-08; full DR-06 (`coverage=partial` as its own case) is left to H2.

---

## 5. Evidence, cleanup, resources

- Private workspace: `R/ws_<pid>/<case>_<seed>_<nonce>/{wt,data}`; removed by
  `cleanup()` which refuses any path outside `R/ws_<pid>`.
- No network listener is opened by the rig → `network_ports = "N/A"` (in the
  self-check, **not** left blank).
- F40 nine-piece evidence is produced by the adapter under `R/f40/<run>/`.
- Rig runs in-process (≈32 MB RSS observed); `avail ≥ 6144 MB` gate is enforced
  by the F40 adapter preflight. In-code `Deadline` (default 100 s) is a second,
  in-code wall.

---

## 6. Limits / honesty

- The trajectory is a **synthetic-real** one (real files + real CUI), not a
  captured production session. Claim level is **L1 replay**, not field/L2.
- `DR-04` intentionally destroys a **canary** CAS object to exercise the
  unrecoverable→`partial` path; the protected restore path has
  `protected_data_loss_bytes = 0`. This is a designed degrade probe, not a
  protected-data loss.
- `DR-07` "reorder" is probed at the **storage seq guard** (`append_journal`
  rejects `CUI-E-302` gap / `CUI-E-303` dup); it demonstrates the guard is
  fail-closed, not a runtime-level reorder injection.
- `DR-05` junction is best-effort (`mklink /J`); if the OS refuses, the attempt
  is recorded as `created=false` (N/A) and fail-closed is still proven by
  protected rollback + traversal/absolute/drive + host scope.
- This rig does **not** claim RT-H0-04 or f38 closure; G5 (7/7 must-protect) is
  the H2 leaf's call.
