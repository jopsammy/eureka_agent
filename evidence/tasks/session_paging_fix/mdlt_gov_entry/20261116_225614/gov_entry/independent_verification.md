# Independent cross-run verification — governance-entry parent attribution

> Second evidence source (kernel sqlite `opencode-dev.db` + local `agents.db` + submission ledger).
> Purpose: separate **parent-attribution correctness** (the round's core judgement) from the
> **§5.3 concurrency-budget** launch ceiling (the actual blocker). Diagnostic/read-only.

## A. Kernel root ↔ cherry root ↔ family children

| Run (needle) | root kernel id | root cherry id | family | kernel child | local child | local `parent_session_id` | == root? | govType | ledger outcome |
|---|---|---|---|---|---|---|---|---|---|
| 225224 (run1, clean batch) | `ses_e1b27a533ffeko3V2hfwbbMLRQ` | `session_1794840744188_bh44ojvsz` | GN-004 | `ses_e1b2796afffeeAgGPCULnVtjgf` | `session_1794840750467_ebbs8bty9` | `session_1794840744188_bh44ojvsz` | ✅ | GN-004 | execution_failed (target missing) |
| 225224 | 同上 | 同上 | Geass | `ses_e1b27946affel8cz08rOl6HbLQ` | `session_1794840751064_5eavmwwcf` | `session_1794840744188_bh44ojvsz` | ✅ | Geass | execution_failed |
| 225224 | 同上 | 同上 | Homura | — (none) | — | — | — | — | **dispatch <budget-rejected> (maxParallelPerBatch=2)** |
| 225442 (run2) | `ses_e1b258867ffetFIOuUF4zvNWdc` | `session_1794840882362_bfra62gip` | GN-004 | `ses_e1b257a1affeWAYv7vXhFZGDdM` | `session_1794840888867_4zuai994v` | `session_1794840882362_bfra62gip` | ✅ | GN-004 | execution_started (no terminal yet) |
| 225442 | 同上 | 同上 | Geass | `ses_e1b2575f4ffeQXfe0aPUEor0zT` | `session_1794840889931_v2lagasgp` | `session_1794840882362_bfra62gip` | ✅ | Geass | execution_failed |
| 225442 | 同上 | 同上 | Homura | — (none) | — | — | — | — | **dispatch <budget-rejected> (active=3 >= maxParallelGlobal=3)** |
| 225615 (run3, official FAIL) | `ses_e1b241d79ffefQraI0nF4PrEN2` | `session_1794840975372_wajbchpe2` | GN-004 | `ses_e1b240ce3ffeyUA9w49I5Uvjj8` | `session_1794840982350_46msps79j` | `session_1794840975372_wajbchpe2` | ✅ | GN-004 | execution_started (no terminal yet) |
| 225615 | 同上 | 同上 | Geass | — (none) | — | — | — | — | **dispatch <budget-rejected> (active=3)** |
| 225615 | 同上 | 同上 | Homura | — (none) | — | — | — | — | **dispatch <budget-rejected> (active=3)** |

## B. Findings

1. **Parent attribution: CORRECT for every admitted family child.** All local children point to the
   current turn's root cherry id; kernel `parent_id` == current root kernel id. **Zero
   `parent_not_current_root` observations across 3 runs.** Left-panel DOM renders exactly the admitted
   families with `data-delegation-key` / `data-delegation-role` / badge (e.g. GN-004 role=reviewer).
2. **Launch ceiling: governance entry cannot admit 3 families in one batch.** Clean batch (run1) hit
   `maxParallelPerBatch=2`; under load, `maxParallelGlobal=3`. The rejected dispatch yields
   `dispatch_started child=<budget-rejected>:...` + `execution_failed`, **no child session**, hence
   never collected in the delegated area.
3. **Budget-leak / starvation risk:** advisory GN-004 sessions can stay `execution_started` for a long
   time (run2 `ses_e1b257a1...` still holding a slot), consuming the global pool and causing later
   submissions to be rejected even on a different batch.

## C. Defect classification

- `D-T2` (instrument): my first attempt hit a `cdp_eval_timeout` and a transient root-row capture; both
  were fixed in the probe (children-parent-consensus root resolution + non-fatal DOM eval + in-loop
  heartbeat). Those two iterations are **not** product reds.
- `D-T3` (fixture/environment): run3's global pool was polluted by 2 still-active GN-004 advisories from
  the exploratory runs above → run3's exact "missing=geass+homura" is inflated. The clean-batch
  determinant is `maxParallelPerBatch=2` (run1).
- Product-observable (not a test defect): the concurrency-budget ceiling itself (§ 5.3), which prevents
  all-three collection regardless of attribution correctness.
