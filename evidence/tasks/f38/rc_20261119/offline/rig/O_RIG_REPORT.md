# O-rig report — Rc turn-axis real-CUI capture evidence

> Leaf: `f38 / Rc / O-rig` (叶，不越级宣称闭合).
> Scope: build the 30-turn real-CUI replay fixture, inject four real boundary
> faults at the turn boundary and the five timepoints, measure the conditional
> capture-failure rate `c_f`. **No simulation conclusion, no `C_d`, no product
> or algorithm change.**
> PREREG: `RCPREREG-20261119-v1` (frozen; not modified by this leaf).

---

## 1. Bottom line

- **The rig really ran** on the real CUI module (discovered as `模块14*` by
  directory prefix), on the real filesystem, in a private workspace under
  `.../offline/rig/ws_<pid>/...`. All 6 F40 cases `PASS`, no wall violation.
- **Baseline capture = 180/180 = 1.000** (Wilson 95% lower bound 0.886 for
  turn-only n=30; 0.975 for five-point n=150), `coverage=complete`, `verify_ok`
  on every checkpoint.
- **Conditional capture-failure rate `c_f` (targeted injection) = 1.000 for all
  four faults**, both at the turn boundary and at the five-point boundaries
  (n=30 each, Wilson 95% `[0.886, 1.000]`). All five families are 6/6. See §6
  for why `c_f=1.0` is a *targeted-injection conditional*, not the per-event
  rate.
- **Five-family difference: none observable** under targeted injection
  (`geass-start / geass-end / homura-start / homura-end / gn004-start` all
  6/6). The PREREG §3.2 family multipliers are declared *incidence* multipliers
  and are **not** re-derived here.

---

## 2. Exact commands (all via the F40 adapter)

Run from repo root `D:\eureka_agent`.

```powershell
# baseline (180 checkpoints: 30 turn + 150 five-point)
python test_reports/_harness/test_entry_adapter.py --parallel 1 `
  --script test_reports/f38/rc_20261119/offline/rig/run_rig.py `
  --script-arg --fault --script-arg baseline --script-arg --turns --script-arg 30 `
  --script-arg --deadline-s --script-arg 100 `
  --script-arg --out --script-arg test_reports/f38/rc_20261119/offline/rig/measure_baseline.json `
  --case-id rc-baseline30 `
  --evidence-dir test_reports/f38/rc_20261119/offline/rig/f40/20261119T100929Z_baseline30 `
  --case-timeout-s 120 --whole-timeout-s 120

# drop_event / backlog / restart / opaque_bash: same shape, --fault <name>,
# --case-id rc-<name>30, own --evidence-dir f40/<utc>_<name>30
# (drop: 20261119T100957Z_drop30, backlog: 20261119T101013Z_backlog30,
#  restart: 20261119T101118Z_restart30, opaque: 20261119T101204Z_opaque30)

# merge per-fault results into rig_measurements.json + rig_raw.jsonl
python test_reports/_harness/test_entry_adapter.py --parallel 1 `
  --script test_reports/f38/rc_20261119/offline/rig/merge_rig.py `
  --case-id rc-merge `
  --evidence-dir test_reports/f38/rc_20261119/offline/rig/f40/20261119T101253Z_merge `
  --case-timeout-s 120 --whole-timeout-s 120
```

In-code wall: `--deadline-s 100` (second, in-process wall). Adapter walls:
case 120 s, whole 120 s, step/stall 30 s.

---

## 3. Walls and resources (from the F40 evidence)

| Case | status | wall (s) | avail before / min (MB) | adapter RSS / child RSS max (MB) | violation |
|---|---|---:|---|---|---|
| baseline | PASS | 9.93 | 11247.6 / 11149.3 | 28.4 / 40.4 | False |
| drop_event | PASS | 7.81 | 11091.4 / 10952.9 | 28.2 / 40.9 | False |
| backlog | PASS | 56.38 | 11126.7 / 10829.9 | 28.5 / 42.6 | False |
| restart | PASS | 37.05 | 11009.5 / 10674.5 | 28.5 / 41.6 | False |
| opaque_bash | PASS | 10.45 | 11033.8 / 10923.6 | 28.3 / 41.1 | False |
| merge | PASS | 0.54 | 10937.8 / 10891.4 | 28.3 / 9.3 | False |

Limits: case ≤120 s, whole ≤300 s, step/stall ≤30 s, RSS <1024 MB,
avail ≥6144 MB. **All satisfied.** No orphans (`orphans.json` = `[]`).

**Shared surface:** not touched. No listener opened (`network_ports` =
`"N/A (in-process rig, no listener opened)"`); 4096 / 8770 / 23333 / 23336 were
never connected or bound; no shared core/bridge was restarted.

**Cleanup:** every run removed its own `ws_<pid>/...`; no `ws_*` directory
remains under `.../offline/rig/`.

---

## 4. Results

### 4.1 Baseline (one full 30-turn trace)

| Boundary | n | captured | capture rate | Wilson 95% | coverage |
|---|---:|---:|---:|---|---|
| turn | 30 | 30 | 1.000 | [0.886, 1.000] | complete ×30 |
| five_point | 150 | 150 | 1.000 | [0.975, 1.000] | complete ×150 |

`all_verify_ok = true`; `checkpoint_records = 180` (created == read);
`readable = 180/180`.

### 4.2 Conditional capture-failure rate `c_f`

| Fault | boundary | n | failures | `c_f` | Wilson 95% | failure mode |
|---|---|---:|---:|---:|---|---|
| drop_event | turn | 30 | 30 | 1.000 | [0.886, 1.000] | no checkpoint record |
| drop_event | five_point | 30 | 30 | 1.000 | [0.886, 1.000] | no checkpoint record |
| backlog | turn | 30 | 30 | 1.000 | [0.886, 1.000] | journal torn (verify still ok) |
| backlog | five_point | 30 | 30 | 1.000 | [0.886, 1.000] | journal torn |
| restart | turn | 30 | 30 | 1.000 | [0.886, 1.000] | registry record lost / reopen `CUI-E-213` |
| restart | five_point | 30 | 30 | 1.000 | [0.886, 1.000] | reopen `CUI-E-213` |
| opaque_bash | turn | 30 | 30 | 1.000 | [0.886, 1.000] | dirty path missed (partial) |
| opaque_bash | five_point | 30 | 30 | 1.000 | [0.886, 1.000] | dirty path missed (partial) |

Counts: 30 turn-boundary injections per fault (4 × 30 = 120) and 30 five-point
injections per fault (4 × 5 families × 6 turns = 120), **240 real injections**,
plus **180 baseline checkpoints** → **420 raw rows**.

### 4.3 Five-family breakdown (five-point injections)

| Family | drop_event | backlog | restart | opaque_bash |
|---|---|---|---|---|
| geass-start | 6/6 | 6/6 | 6/6 | 6/6 |
| geass-end | 6/6 | 6/6 | 6/6 | 6/6 |
| homura-start | 6/6 | 6/6 | 6/6 | 6/6 |
| homura-end | 6/6 | 6/6 | 6/6 | 6/6 |
| gn004-start | 6/6 | 6/6 | 6/6 | 6/6 |

(failures / n; all `c_f = 1.000`, Wilson `[0.610, 1.000]` for n=6.)

---

## 5. Self-check and red-first

**Instrument self-check (per case, all true):**
checkpoints actually created (`checkpoint_records` 120–180) > 0; the injection
changed on-disk state (journal / registry `before_md5 != after_md5`, or the
opaque path is absent from checkpoint entries); `workspace_owner_in_ws_pid=true`;
`network_ports` is the `N/A` sentinel; `cleanup_base_removed=true`;
`internal_errors=0`.

**Red-first (per case, all `valid=true`):** ≥2 counterfactual assertions were
proven to fail first, then the positive assertion passed:

- `checkpoint_created_counterfactual`: RED `records == 0` → `AssertionError`;
  GREEN `records > 0`.
- `fault_capture_counterfactual` (`drop/backlog/restart/opaque`): RED
  `all captured` → `AssertionError`; GREEN `any failure`.
- `failed_row_not_captured_counterfactual`: RED `failed row captured is True`
  → `AssertionError`; GREEN `captured is False`.
- `baseline_capture_counterfactual` (baseline): RED `any failure` →
  `AssertionError`; GREEN `all captured`.

---

## 6. Honest limits / how `c_f` must be read

1. **`c_f` is conditioned on a targeted injection.** The fault is aimed at the
   boundary's critical persist step, so a successful capture after the fault is
   not expected. It is **not** the unconditional per-event failure rate. The
   offline model must combine it with the declared incident rates `P(f)`
   (PREREG §3.2): `p_turn = 1 − Σ_f P(f)·c_f`. This leaf does not compute
   `p_turn / p_cap / C_d`.
2. **`backlog`** truncates the journal tail (reverse-delta frame) → the
   checkpoint registry row survives and `verify()` still passes, but the journal
   is torn. `captured=false` uses the durability-completeness definition
   (torn = not fully persisted). This is conservative and stated explicitly.
3. **`restart`** measures the "persist did not complete before restart" variant
   (torn `checkpoints.jsonl`). Turn 0 (registry had a single record) recovered
   from the journal, so `readable=false` but no reopen error; later turns failed
   closed with `CUI-E-213` (ROOT ahead of registry). A true SIGKILL exactly
   inside a write syscall is not reproducible in-process and is **not claimed**.
4. **`opaque_bash`** models a direct OS write with **no watcher / no out-of-band
   attribution**. In an environment with an active watcher the write could be
   attributed out-of-band; this rig does not exercise that path.
5. Synthetic-real trajectory (real files + real CUI), not a captured production
   session → claim level **L1 replay**.
6. **Repair** after `backlog`/`restart` byte-restores the small persisted files
   (`journal.log` / `checkpoints.jsonl`) so the 30-turn replay can continue; it
   is a controlled reset, not part of the measured recovery.

---

## 7. Evidence paths

Core / API / this report:

- `test_reports/f38/rc_20261119/offline/rig/rc_rig_core.py`
- `test_reports/f38/rc_20261119/offline/rig/run_rig.py`
- `test_reports/f38/rc_20261119/offline/rig/merge_rig.py`
- `test_reports/f38/rc_20261119/offline/rig/RIG_API.md`
- `test_reports/f38/rc_20261119/offline/rig/O_RIG_REPORT.md`

Machine evidence:

- `test_reports/f38/rc_20261119/offline/rig/rig_measurements.json` (aggregate:
  baseline + `c_f` + Wilson + per-family + self-check + red-first + limits)
- `test_reports/f38/rc_20261119/offline/rig/rig_raw.jsonl` (420 raw rows)
- `measure_{baseline,drop_event,backlog,restart,opaque_bash}.json` +
  `raw_{...}.jsonl` (per-fault)

F40 nine-piece evidence (`result / time_wall / preflight / cmd / stdout /
stderr / progress / resources / orphans`) + `summary.json`:

- `.../offline/rig/f40/20261119T100929Z_baseline30/summary.json` (+ `rc-baseline30/`)
- `.../offline/rig/f40/20261119T100957Z_drop30/summary.json` (+ `rc-drop30/`)
- `.../offline/rig/f40/20261119T101013Z_backlog30/summary.json` (+ `rc-backlog30/`)
- `.../offline/rig/f40/20261119T101118Z_restart30/summary.json` (+ `rc-restart30/`)
- `.../offline/rig/f40/20261119T101204Z_opaque30/summary.json` (+ `rc-opaque30/`)
- `.../offline/rig/f40/20261119T101253Z_merge/summary.json` (+ `rc-merge/`)

(Smoke runs under `f40/*_smoke*` and `f40/20261119T100723Z_22752` are 3-turn
development probes, superseded by the full 30-turn evidence above.)

---

## 8. Handoff

- **O-sim**: use `c_f` from `rig_measurements.json["c_f"]` and the raw rows in
  `rig_raw.jsonl`; combine with PREREG §3.2 `P(f)`. Do not treat these as
  `C_d`.
- **E**: import `rc_rig_core` (see `RIG_API.md`) for the real CUI replay
  fixture, manual checkpoints, `recover_to`, `observe`, `cleanup`.

---

## 9. Not closed / undecidable (not glossed over)

- **No family-specific conditional difference** was observed; family multipliers
  remain declared-only, not measured.
- **True mid-syscall `SIGKILL` restart** was not reproduced; the `restart` fault
  uses the torn-registry variant (documented above).
- **Watcher-attributed opaque write** was not exercised (no watcher in the
  private rig).
- `c_f=1.0` is the targeted-injection conditional; the unconditional per-event
  rate is **out of this leaf's scope** (O-sim + PREREG `P(f)`).
- This leaf does **not** claim `p_turn / p_cap / C_d`, G2/G3, or any global
  closure — those belong to GL and the main thread.
