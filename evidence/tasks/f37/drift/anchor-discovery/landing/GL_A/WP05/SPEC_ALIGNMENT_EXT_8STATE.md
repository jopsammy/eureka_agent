# WP-05 extension · spec/topology/checklist/tasks alignment (read-only)

- Date: 2026-11-15
- Boundary: `.trae/specs/**` is **forbidden** by this round's write boundary. This file is an alignment record only; no spec/topology/checklist/tasks file was edited.
- Product: `cui/core/freshness.py`; contract: `GROUP_CONTRACT_EXT_8STATE.md`; results: `RESULTS_EXT_8STATE.md`.

| Upstream | Requirement | Product/evidence |
|---|---|---|
| spec §13.3.1 | 8 states: INITIALIZING/FRESH/STALE/DEGRADED/UNKNOWN/REBUILDING/QUARANTINED/DRAINING | `freshness.STATES` (8); snapshot state |
| spec §13.3.2 | 40 legal transitions table | `freshness.LEGAL_TRANSITIONS` (40); `impl/wp05/artifacts/transition_56.json` |
| spec §13.3.3 | 16 explicit illegal transitions | `freshness.ILLEGAL_TRANSITIONS` (16); independent `verify/table.json` |
| spec §13.3.4 | `classify(snapshot)` candidate only; all writes via `transition()` whitelist; table-out blocked + audit | `classify()` pure; `FreshnessTracker.transition()`; `blocked_transitions`; independent single-write-entry check |
| spec §13.4 D1-D8 | detection -> isolate/rebuild -> four-value state | `impl/wp05/verify/cad12.json` (8/8 state-layer); real recovery WP-08 residual |
| topology §10.3 | WP-05 outputs: overflow/reconcile/four-value/8-state `transition()`/STALE-DEGRADED stop window | `transition()`, `on_homura_stop`, `on_overflow`, `on_reconcile`; C-AD-8/9/11/12 evidence |
| checklist C-AD-8 | Homura stop: A2/A3 still discover (coverage degraded not zero), state DEGRADED | independent `cad8.json`: DEGRADED, candidates=3>0, resume FRESH; caller supplies coverage; no product fabrication |
| checklist C-AD-9 | 8 states + 40 legal / 16 illegal; table-out reject and no state write | independent: 40/40 landed, 16/16 blocked, 5/5 table-out blocked, same-state no-op; `transition_56.json` |
| checklist C-AD-12 | D1-D8 each closure; PRE-F1..F4 | state-layer 8/8 (`verify/cad12.json`); real D1-D8 recovery is WP-08; PRE evidence remains in prebatch |
| tasks WP-05 | change-source four-value + 8-state/40 extension; 1e4; f38; GN-004 pending | 1e4 10000/10000; f38 103/37; independent PASS 2/0/0; not closed |

## Semantic deltas from the earlier four-value evidence

- `STALE -> FRESH` and `STALE -> DEGRADED` are now **illegal**; recovery must go through `REBUILDING` (or another legal route). The old L4 four-value matrix's direct `lag 7 -> 0 => FRESH` path is superseded by this extension.
- `QUARANTINED` can only leave via `REBUILDING` / `INITIALIZING` / `DRAINING`; `on_integrity("ok")` does not release isolation.
- `DEGRADED -> FRESH` has an evidence gate (persistent + shards complete + reconcile covered + lag 0 + non-watcher/read-only/blind); table-driven no-evidence calls remain whitelist-legal for C-AD-9.
- Old four-value constants and signal names remain for compatibility; `signal("draining")` is the new DRAINING entry, `signal("drain")` remains the legacy close/UNKNOWN alias.
