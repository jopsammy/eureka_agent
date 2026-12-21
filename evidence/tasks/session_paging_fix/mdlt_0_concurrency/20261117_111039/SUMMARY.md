# B governance three-family stability rerun — 20261117_111039

## Craft reads
- craft_read_5: `10_机器活测与对账手册.md` L1582–1621 (B-85..B-89) + L1894–1968 (B-101..B-108) re-read
- `AGENTS.md` §4.13 (MDLT v2 / F40 / v46 / four values) + §4.16
- Recorded in each run `mdlt_run.json.craft_reads.craft_read_5`.

## Runs (real UI, advisory bind GN-004/Geass/Homura, skip_human_review=true)
| run | verdict | kernel children | local child (parent=new root) | left panel families | budget-rejected | AEP 409 | spawn 503 | SSE drop | mirror rows | elapsed |
|---|---|---|---|---|---|---|---|---|---|---|
| B_run1 | **FAIL** | 3 (gn004/geass/homura) | 0 (3 mirror rows, parent=null) | none | 0 | false | false | true | 3 | 32.8s |
| B_run2 | **PASS** | 3 | 3 ✓ | 3 ✓ | 0 | false | false | true | 0 | 7.1s |
| B_run3 | **PASS** | 3 | 3 ✓ | 3 ✓ | 0 | false | false | false | 0 | 7.4s |

**Stability = 2/3 PASS.**

- run1 has no spawn 503. The 503s in the window are child-state `GET /api/session/{child}/state` polls (11:11:02 / 11:11:11). All three submissions have `dispatch_started` + child_session_id. Failure is the registration race: 3 `subagent-start` SSE drops at 11:10:48 (parent terminal, no subscriber) → local rows are `mirror=true` with `parent_session_id=null` → left panel empty. Corrected attribution in `B_run1/adjudication.json`.
- run2 shows SSE drop lines while still passing (canonical rows existed); the harmful combination is drop + mirror-only registration.
- run3 fully clean.

## Gate package (not self-fixed)
- Evidence: `B_run1/adjudication.json`, `B_run1/script_result.json` (`rings.bridge_scan.samples`, `rings.ledger.submissions`), `B_run2/`, `B_run3/`.
- Root cause: parent turn can terminate before async governance children publish `subagent-start`; with no active SSE subscriber the event is dropped, and local registration falls back to mirror rows with `parent_session_id=null`, so no family badges and no local child under the root.
- Suggested fix: on publish with terminal/no-subscriber, resolve `parentKernelId` → canonical root cherry row and `registerChildSession` with `parent_session_id=root`; make mirror rows parent-anchored (or make the panel fall back to `configuration.parentKernelId`); optionally queue/replay dropped start events.

## Environment / walls
- kernel 24320@23336, bridge 4660@8770, vite 5231, api 23391/cdp 9391 unchanged; 4096/23333 untouched; no restart/cleanup.
- Each run ≤120s (max 32.8s), no overrun, no TIMEOUT/STALL, adapter `orphans=[]`.
- `budget_rejected=0` (whole dev-58 ledger), AEP capacity hits 0.

## Evidence root
`test_reports/session_paging_fix/mdlt_0_concurrency/20261117_111039/`
`SUMMARY.json`, `B_run1/` (FAIL + adjudication), `B_run2/`, `B_run3/` (PASS).
