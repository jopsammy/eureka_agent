# R17-RERUN-V4 leaf KEEPALIVE — report (root keepalive + smoke; n21 NOT run)

> Leaf: R17-RERUN-V4 KEEPALIVE. Scope: R17 test harness / prompt / R17 own dev-70 stack only.
> **No product closure claimed.** Four-value of the smoke batches = `UNDECIDABLE(insufficient_valid_samples)`.

## A. Root keepalive fix (file:line + calibration)

File: `test_reports/r17/_harness/stop_pilot_r17.py`

- `:127-165` KEEPALIVE config block: `DEFAULT_ROOT_KEEPALIVE_N = 25`,
  `ROOT_KEEPALIVE_MIN/MAX = 2/120`, `ROOT_KEEPALIVE_SEGMENTS = 3`,
  helpers `_resolve_root_keepalive_n()` (env `R17_ROOT_KEEPALIVE_N`) /
  `_resolve_root_keepalive_style()` (env `R17_ROOT_KEEPALIVE_STYLE=single|segmented`).
- `:420` `tree_prompt_parallel_v4(... root_keepalive_n=None, root_keepalive_style="single")`.
- `:486-509` post-fanout keepalive replaces the old `ping -n 1`:
  - `single` (default): one `bash ping -n {root_keepalive_n} 127.0.0.1` (~24s for n=25).
  - `segmented` (alt): `ROOT_KEEPALIVE_SEGMENTS=3` bounded `ping -n {n//3}` (=8) calls.
  - Both bounded (no unbounded loop); root stays busy/streaming and the pause stays available.
- `:1157-1185` `run()` resolves N/style, passes to the v4 builder, records `root_keepalive_n` /
  `root_keepalive_style`.
- `:1545` tracks `pause_present_first_seen_ms`; `:1573` / `:1648-1653` record
  `root_busy_at_gate`, `root_keepalive_n`, `pause_present_first_seen_ms` (even when no gate).

**Calibration** (`N = gate-needed minimum streaming window (measured) × safety factor`):
- measured root→10 nodes 22-31s (GATE_ANALYSIS §3.5, n=19); fullscreen enter (≤8s budget) + label fill (~1 poll);
- 3 stable polls @ POLL_S=0.4 (~1.2s) + per-poll pause probe (~0.4s) ⇒ **minimum post-fanout streaming ~12-15s**;
- Windows `ping -n N` sends N echoes @ ~1s ⇒ `ping -n 25` ≈ 24s busy ≈ 1.6-2.0× the minimum ⇒ default **25**.

**Not changed:** valid criteria/thresholds, real-pointer gate, F1, fresh userData (no re-provision/archive),
YIELD changes (one-shot nudge, CDP liveness precheck, C1/C2 early-exit). v3 (child-stop / explicit
fallback) untouched.

## Red-first (offline) — PASS

`_harness/redfirst_keepalive_v4.json` + `_harness/redfirst_keepalive_v4.py`: `verdict=PASS`,
`red_ok=true`, `green_ok=true`, `ast_parse_ok=true`, `calibrated_default_n=25`.
Cases (RED=counterfactual fails, GREEN=new passes):
1. post-fanout keepalive duration ≥ default (RED: `ping -n 1` fails) ✔
2. keepalive removal is detected ✔
3. keepalive is bounded (single=1 ping, segmented=3 pings; no `while`/`sleep`) ✔
4. env override + clamp (40→40, garbage→default, 0→2, 999999→120) ✔

Regression: `redfirst_tree_v4.py` PASS; `redfirst_env_v4.py` all_ok=true (no passthrough-key drift).

## B. Stack (fresh userData preserved)

All of 5243/9403/23403/23404/8781/23342 free → boot via audited `restart_instance`
(kernel_launcher → run_r17 --start-bridge → launch_dev70) → readiness OK:
CDP 2/2, `#/agents` present, kernel `/session` 200, kernel offset=70, bridge up, avail≥6144.
Evidence: `runs/_BOOT_KEEPALIVE/boot.json` (wall 63.8s; electron/kernel/bridge PIDs recorded).

## C. smoke8E (single, ping -n 25) / smoke8F (segmented) — gate NOT met

`R17_KEEPALIVE_SMOKE8` `--max-attempts 8 --max-segments 2`: **valid 4/8**, wall 526s.
`R17_KEEPALIVE_SMOKE8F` (segmented variant, tried once): **valid 5/8**, natural 1, wall 662s.

Per-case (nodes/label · root_busy_at_gate · pause_first_ms · t_ui(D_total) · terminal · s · class):

smoke8E:
| case | nodes/lbl | busy@gate | pause_ms | t_ui(D) | term | s | class |
|---|---|---|---|---|---|---|---|
| S1-01 | 9/0 | — (no gate) | — | — | — | 77.5 | tree_short_model |
| S1-02 | 10/3 | true | 19736 | cancelled(753.5) | none | 57.3 | selfcheck_failed |
| S1-03 | 1/0 | — (no gate) | — | — | — | 27.7 | tree_short_model |
| S1-04 | 10/3 | true | 18652 | 869.1 | interrupted | 39.0 | PASS |
| S1-05 | 10/3 | true | 22403 | 1145.5 | interrupted | 43.6 | PASS |
| S1-06 | 10/3 | true | 20542 | 804.6 | interrupted | 41.7 | PASS |
| S2-01 | 10/3 | true | 21930 | 1380.6 | interrupted | 45.2 | PASS |
| S2-02 | 11/4 | true | 22032 | null | interrupted | 76.3 | dom_flip_missing |

smoke8F:
| case | nodes/lbl | busy@gate | pause_ms | t_ui(D) | term | s | class |
|---|---|---|---|---|---|---|---|
| S1-01 | 11/4 | true | 21227 | 749.1 | interrupted | 43.2 | PASS |
| S1-02 | 11/4 | true | 21439 | 799.6 | interrupted | 46.1 | PASS |
| S1-03 | 10/3 | true | 21244 | 1700.0 | interrupted | 49.2 | PASS |
| S1-04 | 11/4 | true | 28087 | cancelled(2022.2) | none | 72.3 | selfcheck_failed |
| S1-05 | 12/4 | true | 25279 | — | completed | 91.3 | natural_completion (not KPI) |
| S1-06 | 11/4 | true | 24205 | 721.5 | interrupted | 54.8 | PASS |
| S2-01 | 11/4 | true | 44803 | null | interrupted | 115.0 | dom_flip_missing |
| S2-02 | 13/4 | true | 32011 | 2324.8 | interrupted | 62.5 | PASS |

**Gate decision: 4/8 then 5/8, both < 6/8 ⇒ STOP; n21 V10 NOT run** (per task C).

## Root cause / max bottleneck

- **Keepalive fix works**: `root_busy_at_gate=true` in **14/14 gateable cases** (all E/F gate fires;
  `gate_stable=3`, pause present 3/3). The prior `R17_YIELD_SMOKE8D S1-03` failure class
  `gate_not_reached` (root_busy=false/busy_n=0) is **eliminated** (SMOKE8 baseline was 0/8 with
  5×`gate_not_reached`; now 0 `gate_not_reached`).
- **Residual (baseline) classes now dominate** (16 attempts): tree_short_model ×2, selfcheck_failed ×2,
  dom_flip_missing ×2, natural_completion ×1 (natural is single-column, not KPI).
  - `tree_short_model`: tree/rendering didn't reach NODE_MIN=10 (nodes 9 and 1); stochastic fan-out.
  - `selfcheck_failed`: DOM flipped to `cancelled` (t_ui measured) but **kernel terminal ingress absent**
    within the 16s wait (terminal `waited_ms≈16s, count=0`). Candidate (NOT conclusion): stop landing
    during the long keepalive bash may delay kernel terminal beyond the 16s window — needs a targeted probe;
    note `selfcheck_failed` also appeared pre-keepalive (SMOKE8B), so it is **not** uniquely keepalive-induced.
  - `dom_flip_missing`: kernel `interrupted` present but DOM flip not observed (t_ui null).
- **Max bottleneck group = terminal/DOM instrument divergence** (selfcheck_failed + dom_flip_missing = 4/16),
  then tree_short_model 2/16. Keepalive is no longer the bottleneck.
- Timing: valid mean wall E 42.4s / F 51.2s; slow invalids: dom_flip 76-115s, tree_short up to 77s.

## E. Cleanup (own PID only)

Own start_dev tree torn down (vite/electron/api/cdp 5243/9403/23403/23404 free).
Own kernel (PID 49616, offset=70) + own bridge guardian tree (root 50756 → bridge 46488 / b7_worker 47736)
killed by exact recorded PID/tree. **All own ports free** (5243/9403/23403/23404/8781/23342),
shared 8770/23336/23333/4096 untouched (record-only), fresh userData-70 / kernel-data-70 preserved.
Evidence: `runs/_CLEANUP_KEEPALIVE/cleanup.json`, `runs/_CLEANUP_KEEPALIVE/cleanup_finish.json`; avail back to ~9.5GB.

## Evidence paths

- Fix: `test_reports/r17/_harness/stop_pilot_r17.py` (:127-165, :420, :486-509, :1157-1185, :1545/1573/1648-1653)
- Red-first: `_harness/redfirst_keepalive_v4.py` → `_harness/redfirst_keepalive_v4.json`
- Boot: `runs/_BOOT_KEEPALIVE/`
- Smoke: `runs/R17_KEEPALIVE_SMOKE8/` and `runs/R17_KEEPALIVE_SMOKE8F/` (samples.jsonl, SUMMARY.json, per-case `run/stop_pilot.json`)
- Roll-up: `_harness/analyze_keepalive_smoke.py`, `_harness/rollup_keepalive_smoke.py`
- Cleanup: `runs/_CLEANUP_KEEPALIVE/`
