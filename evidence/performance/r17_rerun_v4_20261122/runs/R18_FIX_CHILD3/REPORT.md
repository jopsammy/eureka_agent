# P5 same-stack child-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `BLOCKED(real_pointer_regression)`** — 3 consecutive same-cause pointer-step invalids (pointer_step_select:hit_not_in_anchor)

Instance `dev-70` (same offset-70 stack). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md`, recipe `r17add_dtotal_child_stop_n21` 1.0.0, approval ref `R17-RERUN-V4-N21`.

## Scope (CONTRACT_V4 §1/§3)

- P5-ss = child-stop on the SAME stack: `stop_pilot_r17.py --mode child-stop --leaf-ping-n 25`.
- target = busy CHILD session; oracle = that child's terminal + DOM flip.
- Root-stop samples are excluded by construction; `excluded_root_stop_n` is reported. R17 vs P5 is a scope comparison, never an equality.

## Method

- Segmented controlled restart of the dev-70 OWN stack only (recorded PID / own tree). Never kills by name/port; never touches shared kernel 4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.
- Pre-case CDP gate = `/json/version` twice consecutively (5s timeout, 2s interval, <=60s). Post-case = ONE read + bounded 45s recovery.
- One HTTP `/json/list` seeds the WS page cache per segment; the case itself uses the WS-only bypass. Cache path is this run's `cdp_page_cache.json`.
- Four-step real pointer (select -> terminate -> modal -> confirm) is entirely inside `stop_pilot_r17.py` via `rp.real_click`; no DOM click enters the KPI.
- Target terminal count is read from the kernel truth DB (read-only), mapping cherry -> agent_session_id via `userData-70/Data/agents.db`.

## Criteria (frozen, CONTRACT_V4 §5)

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and target_terminal_count==1 and D_total is not None and identity_ms<=2 (CONTRACT_V4 §5; max_node>=10 NOT required for child-stop)
```

Identity semantics: `identity_ms` is cross-process `|D_total-(A_main+B_render)|` when those fields exist; otherwise it is the instrument-consistency value `|D_total-(t_ui-t_stop)|` labelled `identity_scope=instrument_consistency`. It is NOT claimed as a cross-process identity. Missing identity => invalid (`other:identity_missing`).

Thresholds: `valid_n>=21` and p50/p95 < 300ms (P5 same target only). Root-stop has no <300ms gate and its samples never enter this distribution.

Invalid classes: `invalid(pointer_not_real)` / `invalid(identity_exceeded)` / `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / `invalid(cdp_unstable)` / `invalid(gate_not_reached)` / `invalid(other:<raw>)`.

## Results

- attempts: **21**; segments: **4**; valid_n: **17**; excluded_root_stop_n: **0**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:tree_short_model)": 1, "invalid(pointer_not_real)": 3}`
- invalid_raw_by_reason: `{"tree_short_model": 1, "pointer_step_select:hit_not_in_anchor": 3}`
- D_total (ms, valid child only, nearest-rank): n=17 p50=181.4 p95=266.9 min=137.4 max=266.9 mean=188.9
- threshold: p50<300.0ms=True / p95<300.0ms=True (evaluable=False)
- identity_ms (valid only): n=17 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=55.7MB; avail min=11055.8MB (start 12907.7MB)
- total wall: 1547.5s / 3600s budget

## Stop conditions (code-level, enforced)

```json
{
 "adapter_case_wall_s": 120,
 "adapter_whole_wall_s": 300,
 "adapter_step_wall_s": 30,
 "adapter_stall_s": 30,
 "runner_wall_s": 3600,
 "max_segments": 8,
 "max_attempts": 60,
 "segment_case_cap": 6,
 "max_cache_seed_failures": 3,
 "max_consecutive_cdp_dead_segments": 3,
 "pre_case_cdp_gate": "/json/version 2 consecutive OK, 5s timeout, 2s interval, <=60s",
 "post_case_recovery_s": 45.0,
 "resource_avail_floor_mb": 6144,
 "resource_rss_limit_mb": 1024,
 "child_p50_bar_ms": 300.0,
 "child_p95_bar_ms": 300.0,
 "on_stall_or_timeout": "invalid sample (invalid(other:adapter_timeout) or cdp_unstable); run-level folded into UNDECIDABLE, never a fifth value",
 "blind_retry": "forbidden; recovery is bounded and a segment restart is controlled"
}
```

## Four-value merge (frozen, no fifth value)

| value | condition |
|---|---|
| `PASS` | valid_n>=21 and p50/p95<300ms |
| `FAIL` | valid_n>=21 with p50 or p95>=300ms, or instrument-established product anomaly |
| `BLOCKED` | precondition/resource/restart/cache/persistent CDP failure |
| `UNDECIDABLE` | valid_n<21 with budget exhausted; STALL/TIMEOUT folded here |

`STALL` / `TIMEOUT` are process states: they become an invalid sample (`invalid(other:adapter_timeout)` or `invalid(cdp_unstable)`) and are folded into the four values at run level. Adapter `rc` is diagnostic only, never a product conclusion.

## Segments

| seg | cases | valid | stop_reason | restart | readiness | pids(e/v/k/b) |
|---|---|---|---|---|---|---|
| 1 | 6 | 6 | segment_cap | False | True | 13400/[14036]/20956/35332 |
| 2 | 6 | 6 | segment_cap | True | True | 37136/[40692]/20956/35332 |
| 3 | 6 | 5 | segment_cap | True | True | 43628/[49568]/20956/35332 |
| 4 | 3 | 0 | pointer_regression | True | True | 18476/[51848]/20956/35332 |

## Case table

| # | seg | case_id | verdict | valid | class | target_term | D_total(ms) | id(ms) |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | P5SSV4-S1-01-20261123T223948Z | PASS | True |  | 1 | 175.8 | 0.0 |
| 2 | 1 | P5SSV4-S1-02-20261123T224102Z | PASS | True |  | 1 | 160.7 | 0.0 |
| 3 | 1 | P5SSV4-S1-03-20261123T224216Z | PASS | True |  | 1 | 161.9 | 0.0 |
| 4 | 1 | P5SSV4-S1-04-20261123T224330Z | PASS | True |  | 1 | 255.8 | 0.0 |
| 5 | 1 | P5SSV4-S1-05-20261123T224444Z | PASS | True |  | 1 | 137.4 | 0.0 |
| 6 | 1 | P5SSV4-S1-06-20261123T224543Z | PASS | True |  | 1 | 187.6 | 0.0 |
| 7 | 2 | P5SSV4-S2-01-20261123T224746Z | PASS | True |  | 1 | 147.1 | 0.0 |
| 8 | 2 | P5SSV4-S2-02-20261123T224845Z | PASS | True |  | 1 | 181.4 | 0.0 |
| 9 | 2 | P5SSV4-S2-03-20261123T224945Z | PASS | True |  | 1 | 192.0 | 0.0 |
| 10 | 2 | P5SSV4-S2-04-20261123T225042Z | PASS | True |  | 1 | 180.9 | 0.0 |
| 11 | 2 | P5SSV4-S2-05-20261123T225141Z | PASS | True |  | 1 | 240.5 | 0.0 |
| 12 | 2 | P5SSV4-S2-06-20261123T225242Z | PASS | True |  | 1 | 193.3 | 0.0 |
| 13 | 3 | P5SSV4-S3-01-20261123T225451Z | PASS | True |  | 1 | 189.2 | 0.0 |
| 14 | 3 | P5SSV4-S3-02-20261123T225551Z | PASS | True |  | 1 | 197.4 | 0.0 |
| 15 | 3 | P5SSV4-S3-03-20261123T225705Z | PASS | True |  | 1 | 266.9 | 0.0 |
| 16 | 3 | P5SSV4-S3-04-20261123T225804Z | PASS | True |  | 1 | 170.2 | 0.0 |
| 17 | 3 | P5SSV4-S3-05-20261123T225919Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | None |
| 18 | 3 | P5SSV4-S3-06-20261123T225959Z | PASS | True |  | 1 | 173.8 | 0.0 |
| 19 | 4 | P5SSV4-S4-01-20261123T230202Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |
| 20 | 4 | P5SSV4-S4-02-20261123T230307Z | UNDECIDABLE | False | invalid(pointer_not_real) | 1 | None | None |
| 21 | 4 | P5SSV4-S4-03-20261123T230426Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |

## Residuals / boundary

- Only P5 same-stack child-stop. Root-stop is a different scope; no equality and no cross-target regression claim (CONTRACT_V4 §3/§4).
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg child-stop --script-arg --leaf-ping-n --script-arg 25 --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

