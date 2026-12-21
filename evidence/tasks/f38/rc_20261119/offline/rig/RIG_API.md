# Rc turn-axis rig — API for the E leaf

> Leaf: `f38 / Rc / O-rig`. Consumer: **E leaf** (real CUI end-to-end) and
> **O-sim** (c_f inputs). Real stack only: `cui.api.create_runtime` (fs backend),
> real filesystem + CAS + journal. No mock, no memory backend, no network port.

Module: `test_reports/f38/rc_20261119/offline/rig/rc_rig_core.py`

```python
import sys
sys.path.insert(0, r"D:\eureka_agent\test_reports\f38\rc_20261119\offline\rig")
import rc_rig_core as rig
```

The module discovers the `模块14*` CUI directory by prefix (`os.listdir`, no
hardcoded name) and puts it on `sys.path` itself, so `from cui.api import ...`
works after the import above.

---

## 1. Public interface

| Function | Contract |
|---|---|
| `prepare_private_workspace(tag) -> Ctx` | Create `<rig dir>/ws_<pid>/<tag>_<nonce>/{wt,data}`, open a real CUI runtime on it, set it as the active ctx. `tag` is a short label (e.g. `"e2e"`). |
| `real_turn_replay(turns=30, fault=None, *, deadline_s=100.0, progress=None) -> dict` | Run a full real replay: one turn-boundary checkpoint before each turn, 2..5 real writes inside each turn, five timepoint checkpoints per turn. `fault` in `{"baseline","drop_event","backlog","restart","opaque_bash"}` (default `baseline`). Returns records + metrics + self-check; **calls `cleanup()` automatically**. |
| `checkpoint_turn_boundary(turn_idx) -> dict` | Take one turn-boundary checkpoint on the active ctx (no fault) and return its live measurement. |
| `checkpoint_five_point(turn_idx, family) -> dict` | Take one five-timepoint checkpoint. `family` ∈ `rig.FAMILIES`. |
| `recover_to(checkpoint_ref) -> dict` | Reopen the active runtime and report the recovered head vs the given ref (`head_matches_target`, `verify_ok`, `torn`). Does **not** roll data back; it is the process-restart recovery probe. |
| `observe(ctx=None) -> dict` | Runtime/workspace metrics: pid, base, `workspace_owner_in_ws_pid`, `network_ports`, checkpoint count/records, torn, workspace file count + MD5 map. |
| `cleanup(ctx=None) -> None` | Close runtime and remove **only** its own `ws_<pid>/...`; refuses any path outside `ws_<pid>`. |

Constants: `rig.FAMILIES`, `rig.FAULTS`, `rig.TURNS_DEFAULT (30)`,
`rig.RIG_VERSION`, `rig.SUPPORT_MATRIX`, `rig.wilson(k, n)`.

---

## 2. Ctx fields (what E can read)

```python
ctx.tag, ctx.seed, ctx.base, ctx.workspace, ctx.data_dir
ctx.bundle           # the real CuiRuntime (create_runtime return)
ctx.checkpoint_count # number of checkpoint() calls made
ctx.records          # per-injection raw rows (real_turn_replay only)
ctx.self_check       # checkpoints_created / cleanup_base_removed / errors / wall_s
```

`ctx.bundle` is the unmodified CUI runtime, so E can call any real CUI method
(`checkpoint`, `verify`, `rollback`, `issue_capability`, `checkpoint_ref`,
`storage.read_checkpoints`, `tree.entries`, ...).

---

## 3. Usage examples

### 3.1 Full 30-turn baseline (E's shared fixture)

```python
result = rig.real_turn_replay(turns=30, fault="baseline")
# result["records"]: 180 rows (30 turn + 150 five-point)
# result["metrics"], result["self_check"]; workspace already cleaned up
```

### 3.2 Manual drive (E injects its own disaster)

```python
ctx = rig.prepare_private_workspace("e2e")
try:
    # seed real writes (via CUI journal)
    for i in range(4):
        path = f"src/e{i}.txt"
        rig.write_bytes(os.path.join(ctx.workspace, path), b"v0")
        ctx.bundle.ingest(rig._event(path, b"v0", ctx.next_seq(), op="add"))
    ref = ctx.bundle.checkpoint(trigger_id="e2e-c1")
    # ... E does its own writes / crash / recovery here ...
    head = ctx.bundle.checkpoint_ref()
    ver = ctx.bundle.verify()
    metrics = rig.observe(ctx)
finally:
    rig.cleanup(ctx)
```

### 3.3 One fault probe at a single boundary

```python
res = rig.real_turn_replay(turns=1, fault="backlog")
row = res["records"][0]          # turn boundary injection
row["captured"], row["torn"], row["error"]
```

---

## 4. Raw record schema (`rig_raw.jsonl`, one line per injection)

```json
{
  "fault": "backlog",
  "boundary_kind": "turn | five_point",
  "family": "" | "geass-start" | "geass-end" | "homura-start" | "homura-end" | "gn004-start",
  "turn_idx": 0,
  "replicate": 0,
  "captured": false,
  "verify_ok": true,
  "coverage": "complete",
  "torn": true,
  "readable": true,
  "opaque_covered": null,
  "error": "journal_torn",
  "wall_ms": 123.4,
  "variant": "backlog",
  "injection": { "kind": "backlog", "before_md5": "...", "after_md5": "...", "ok": true }
}
```

`captured` semantics (safety-point definition, PREREG §1.2): a checkpoint is
captured iff **it has a readable registry record AND `verify()` passes AND the
journal is not torn AND (for `opaque_bash`) the injected dirty path is in the
checkpoint's tree entries**. `coverage` is the CUI-reported coverage string.

---

## 5. Fault definitions (all real operations)

| Fault | Real operation | Expected capture |
|---|---|---|
| `drop_event` | the boundary checkpoint is never produced | `captured=false`, `error="no_checkpoint_recorded"` |
| `backlog` | `journal.log` truncated inside its last frame (persist incomplete), reopen, read/verify | `torn=true` → `captured=false` |
| `restart` | `checkpoints.jsonl` last record torn away (restart during persist), reopen | reopen fail-closed (`CUI-E-213`) or record lost → `captured=false` |
| `opaque_bash` | direct OS write bypassing the journal, then checkpoint | dirty path absent from entries → `captured=false` |

`backlog`/`restart` apply the fault to the **live** data dir, measure recovery,
then **byte-restore** the small persisted files so the 30-turn replay can
continue. The restore is a controlled reset, not part of the measurement.

---

## 6. Invariants

- Workspace lives only under `<rig dir>/ws_<pid>/...`; `cleanup()` refuses
  anything else.
- No socket is opened; `observe()["network_ports"]` is the literal string
  `"N/A (in-process rig, no listener opened)"`.
- No shared port (4096 / 8770 / 23333 / 23336) is touched; no process is killed.
- Subprocesses are not spawned by the rig (in-process only).

---

## 7. Limitations (do not over-claim)

- Synthetic-real trajectory (real files + real CUI), not a captured production
  session → claim level **L1 replay**.
- `c_f` is measured **conditioned on a targeted injection** (the fault is aimed
  at the boundary's critical persist step). It is **not** the unconditional
  per-event rate; PREREG §3.2 incident rates `P(f)` are separate.
- `restart` uses the "persist did not complete before restart" variant (torn
  registry); a true SIGKILL exactly inside a syscall is not reproducible
  in-process.
- `opaque_bash` models a write with **no watcher/out-of-band attribution**; an
  environment with an active watcher may capture it out-of-band.
