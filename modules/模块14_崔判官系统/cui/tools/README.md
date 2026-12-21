# CUI tools

## Import boundary

`check_imports.py` statically scans `cui/` and reports four counters:

| Counter | Meaning | Pass |
|---|---|---|
| `cycle` | import-graph strongly connected components | `0` |
| `adapter_to_core` | `cui.adapters.*` importing `cui.core.*` | `0` |
| `host_leak` | core/ports/timeline importing host or IDE code | `0` |
| `core_io` | core importing OS/IO-bound standard-library modules | `0` |

Run it standalone:

```powershell
python cui/tools/check_imports.py --json
```

Exit code is `0` only when all four counters are zero.  The scan classifies
`os`, `pathlib`, `shutil`, `tempfile`, `socket`, `subprocess`, `sqlite3`,
`zlib` and `zstandard` as IO; pure helpers already used by core
(`hashlib`, `json`, `struct`, `math`, `datetime`, `time`) are not IO-bound for
this check.

## Open-source decoupling

The core is a hexagonal port/adapter package:

- `cui.core.*` depends only on `cui.ports.*` and the standard library.
- `cui.adapters.*` may depend on their host, but never import `cui.core`.
- `cui.api`, `cui.cli` and `cui.compat` are composition roots and may import
  both sides.  Compatibility facades (`TrackARuntime`, `TrackBRuntime`) live
  there, never under `cui.adapters`.

## Protocol / semver

Each protocol has its own semantic version (`cui.core/1.0.0`,
`cui.root/1.0.0`, `cui.signals/1.0.0`, `cui.timeline/1.0.0`,
`cui.control/1.0.0`, adapter protocols).  Deleting methods or changing
semantics is MAJOR; adding optional fields/methods is MINOR.  Unknown versions
are rejected with `CUI-E-108`; there is no silent downgrade.

## Safe defaults

- No hooks/filters are executed (git is an optional read-only exporter only).
- Paths are normalized; `..`, absolute paths, drive paths, UNC, ADS and
  symlink/junction escapes are rejected with `CUI-E-1xx`.
- Capabilities are single-use, expiring and bound to a root plus paths.
- Core performs no network IO and no default deletion or privilege elevation.
- Telemetry defaults to a no-op that counts drops.

## Clusters are independent

Cluster coordination is an optional adapter, disabled by default, and never on
the write critical path.  The single-machine deployment is the default and has
no cluster dependency.

## What this directory does not do

This README documents the package boundary.  It intentionally does not restate
the project specification or the verification plan; those live in the f38 spec
and evidence directories.
