# MDLT-0 concurrency retest (new-core capability fixed) — 20261117_110418

## Craft reads (this round, before injection)
- craft_read_3: `10_机器活测与对账手册.md` L1582–1752 (B-85..B-94) re-read
- craft_read_4: `10_机器活测与对账手册.md` L1894–1968 (B-101..B-108) re-read
- `AGENTS.md` §4.13 (MDLT v2 / F40 / v46 walls / four values) + §4.16
- Recorded in each case `mdlt_run.json.craft_reads`.

## Premise check
- New core kernel **24320 @23336** (prokaryon); bridge **4660 @8770**, `/healthz` 200, `kernelChannel=up`.
- Tool registry now: `ALLOWED_TOOL_NAMES=(f701_echo, task, bash, read, write, governance_submit)`, `TASK_ALLOWED_SUBAGENTS=(general, GN-004, Geass, Homura)`.
- 0/0 contract remains in place.

## Results (F40 adapter, real UI injection)
| case | final verdict | stability | kernel children | local children (parent=new root) | left panel families | budget-rejected | AEP 409 | elapsed |
|---|---|---|---|---|---|---|---|---|
| A task → 3 families | **PASS** | 1/1 | 3 (gn004/geass/homura) | 3 ✓ | 3 ✓ | 0 | false | 9.0s |
| B governance → 3 families | **PASS** | FLAKY (1/3) | 3 (gn004/geass/homura) | 3 ✓ | 3 ✓ | 0 | false | 7.2s |
| C task → 6×GN-004 | **PASS** | 1/2 | 6 (gn004) | 6 ✓ | 6 ✓ | 0 | false | 19.2s |

- All final runs: preflight PASS, instrument self-check PASS, red-first distinguishable, adapter `orphans=[]`, wall < 120s, no overrun.
- `budget-rejected` = 0 (dev-58 ledger whole file + per-case checks). No AEP capacity 409.

### B residuals (failed attempts kept)
1. `B/` — Homura spawn failed with **HTTP 503 `EUREKA_NOT_READY`** (write channel `/internal/lease/acquire`, `WinError 10048 transient_exhausted`); consumer degraded to direct anchor write; ledger stays `human_approved`; only 2/3 families. Evidence: `B/bridge_homura_spawn_failure.txt`.
2. `B_attempt2/` — kernel had **3/3** governance children, but local rows were `mirror=true` with `parent_session_id=null` (only `parentKernelId`) and the left panel stayed empty: `subagent-start` SSE was dropped because the parent turn had already terminated. Evidence: `B_attempt2/local_registration_evidence.json`, `B_attempt2/bridge_sse_drop_evidence.txt`.

### C residual (harness, not product)
- `C/` — attempt1 settle window was 10s; local registration finished at 11:05:10.97 and UI rendered after the final snapshot → false zero. D-T4 instrument timing defect; fixed to 25s settle. Late read shows 6 `gn004` rows: `C/dom_late_observation.json`.

## Environment (unchanged)
kernel 24320@23336, bridge 4660@8770, dev-58 vite 5231/26288, api 23391 & cdp 9391/29228 retained; shared 4096 not listening; human Cherry 23333 untouched; ledger still `test_reports/instances/dev-58/submission_events.jsonl` (last write 11:08:42). No bridge/core restart this round.

## Evidence
Root: `test_reports/session_paging_fix/mdlt_0_concurrency/20261117_110418/`
- `SUMMARY.json` (machine summary)
- `A/`, `B_attempt3/`, `C_attempt2/` — PASS case dirs with adapter evidence (`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`) + `script_result.json`, `mdlt_run.json`, `red_first.json`, `selfcheck.json`
- `B/`, `B_attempt2/`, `C/` — failed-attempt evidence + residuals
- `budget_aep_scan.json` — budget-rejected 0 / AEP capacity 0
