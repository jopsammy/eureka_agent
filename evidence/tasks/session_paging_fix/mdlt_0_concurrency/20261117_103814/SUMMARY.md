# MDLT-0 concurrency (dev-58 new prokaryon kernel) — 20261117_103814

## Craft reads (mandatory, twice)
- craft_read_1: `10_机器活测与对账手册.md` L1575–1968 (B-85..B-108) + `AGENTS.md` §4.13 / §4.16
- craft_read_2: `10_机器活测与对账手册.md` §B-90..B-94 / §B-101..B-108 (re-read) + `AGENTS.md` §4.13 / §4.16
- Every case script records both in `mdlt_run.json.craft_reads`; no injection happened before both reads.

## 1. Bridge restart (exact PID only; supervisor respawn)
- Old PID **29648** (started 10:17:37, predates contract mtime 10:30:17 ⇒ it had loaded old 2/3 defaults).
- Killed exact PID only (`psutil.Process.kill`, no `/T`, no name match, no manual fallback).
- Supervisor `start_dev` (PID 27368) respawned: **new bridge PID 4660**, generation 4, reason `watch`, wait **33.4s**.
- `/healthz` 200; `kernelBaseUrl=http://127.0.0.1:23336`; `kernelChannel=up`; kernel backend `prokaryon` (deepseek:deepseek-flash).
- Sidecar `test_reports/instances/dev-58/logs/bridge_instance.json` → pid 4660, kernelBaseUrl 23336.
- Budget loaded by fresh same-env import: `maxParallelPerBatch=0`, `maxParallelGlobal=0` (contract `@version 2.0.0`).
- Adapter (F40): PASS, 36.6s, no overrun. Evidence: `bridge_restart/`.

## 2. MDLT cases (real UI injection, dev-58)
| case | verdict | kernel children | local children (parent=new root) | left-panel families | budget-rejected | AEP 409 |
|---|---|---|---|---|---|---|
| A task → 3 families | **FAIL** | 0 | 0 | `[]` | 0 | false |
| B governance → 3 families | **FAIL** | 0 | 0 | `[]` | 0 | false |
| C task → 6×GN-004 | **FAIL** | 6 (agent=`eureka`) | 6 (parent ok, governanceType=null) | `[]` (DOM 2 rows, badges empty) | 0 | false |

- All cases: preflight PASS, instrument self-check PASS, red-first distinguishable, wall ≤17.6s (no TIMEOUT/STALL in final runs), adapter `orphans=[]`.
- `budget-rejected` = **0** everywhere: dev-58 ledger whole file, bridge logs, kernel events, kernel log. (The 0/0 layer was never reached because the family spawn path is unavailable.)
- No AEP 409 / capacity / place_wait signal.

## 3. Root cause — new-core capability gap (gate package; not self-fixed)
New prokaryon core (23336) tool surface:
- `ALLOWED_TOOL_NAMES = (f701_echo, task, bash, read, write)` — **no `governance_submit`**
- `TASK_ALLOWED_SUBAGENTS = ("general",)`

Observed:
- A attempt1: real `task` calls with GN-004/Geass/Homura → `tool.result.error_code=task_subagent_not_allowed` ("仅支持 subagent_type=general"). Later attempt: model refused (schema only general).
- B: model answered `done` with **zero tool calls** — `governance_submit` does not exist in the new core; no submissions, ledger unchanged.
- C: model substituted `subagent_type=general` 6× → 6 kernel children `agent=eureka`, local rows `governanceType=null`; left panel shows only 2 rows with `data-delegation-family` absent (badges empty).

Gate package: fix in new core (governance task subagent allowlist + governance_submit tool) **or** retarget this MDLT to a core that supports these entry points. Do not treat the 0/0 contract or bridge as the cause — both are verified healthy.

## 4. Environment preserved
kernel 27004@23336, bridge 4660@8770, dev-58 vite 5231/26288, api 23391 & cdp 9391/29228 all retained; shared 4096 not listening (untouched); human Cherry 23333 untouched; modules submission ledger untouched (07:44:41); dev-58 ledger path preserved (`test_reports/instances/dev-58/submission_events.jsonl`).

## 5. Artifacts
- `SUMMARY.json` (machine summary incl. gate package)
- `bridge_restart/` — preflight, kill, post, budget_probe, time_wall, result
- `A/`, `B/`, `C/` — each has adapter case dir (`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`), `script_result.json`, `mdlt_run.json`, `red_first.json`, `selfcheck.json`
- A extra: `attempt1_kernel_session_evidence.json` (task_subagent_not_allowed), `attempt4_kernel_session_evidence.json` (refusal); first harness stall attempt kept in `A_attempt1_stall_v1/`; earlier variants in `B_attempt1_v1/`, `C_attempt1_nameheur/`
- Scripts: `scripts/bridge_restart_dev58.py`, `scripts/mdlt_concurrency_cases.py`
