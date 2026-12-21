# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — wall reserve exhausted before a controlled restart

Instance `dev-70` (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md`, recipe `r17add_ui_normal_stop` 1.0.0, approval ref `R17-RERUN-V4-N21`.

## Method

- Segmented controlled restart of the dev-70 OWN stack only (recorded PID / own tree). Never kills by name/port; never touches shared kernel 4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.
- Pre-case CDP gate = `/json/version` twice consecutively (5s timeout, 2s interval, <=60s). Post-case = ONE read + bounded 45s recovery.
- One HTTP `/json/list` seeds the WS page cache per segment; the case itself uses the WS-only bypass (`rp_v3.open_cdp`). Cache path is this run's `cdp_page_cache.json` (R17_CDP_CACHE), not the V3 dir.
- Segment cap 6 cases; global caps 8 segments / 60 attempts / 3600s (code-level). One adapter retry is NOT automatic (blind retry is forbidden); recovery is bounded and segment-scoped.
- Root-stop action = composer pause via CDP trusted pointer; no `element.click()` on the KPI path. DOM click never enters the KPI.

## Criteria (frozen, CONTRACT_V4 §5)

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and terminal_count==1 and D_total is not None and max_node>=10 and identity_ms<=2 (CONTRACT_V4 §5)
```

Identity semantics: `identity_ms` is cross-process `|D_total-(A_main+B_render)|` when those fields exist; otherwise it is the instrument-consistency value `|D_total-(t_ui-t_stop)|` and is labelled `identity_scope=instrument_consistency`. It is NOT claimed as a cross-process identity. Samples with no identity value are invalid (`other:identity_missing`).

Invalid classes: `invalid(pointer_not_real)` / `invalid(identity_exceeded)` / `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / `invalid(cdp_unstable)` / `invalid(gate_not_reached)` / `invalid(other:<raw>)`. No `<300ms` threshold for root-stop.

## Results

- attempts: **32**; segments: **8**; valid_n: **13**; cache_fail_n: 1; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:tree_short_model)": 7, "invalid(other:selfcheck_failed)": 1, "invalid(dom_flip_missing)": 3, "invalid(gate_not_reached)": 2, "invalid(other:step_timeout:inject_prompt)": 6}`
- invalid_raw_by_reason: `{"tree_short_model": 7, "selfcheck_failed": 1, "no_terminal_dom_flip_observed": 3, "gate_not_reached_while_busy": 2, "step_timeout:inject_prompt": 6}`
- D_total (ms, valid only, nearest-rank): n=13 p50=1093.6 p95=2355.3 min=781.3 max=2355.3 mean=1241.3
- identity_ms (valid only): n=13 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=58.4MB; avail min=6801.3MB (start 8390.5MB)
- total wall: 3060.7s / 3600s budget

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
 "on_stall_or_timeout": "invalid sample (invalid(other:adapter_timeout) or cdp_unstable); run-level folded into UNDECIDABLE, never a fifth value",
 "blind_retry": "forbidden; recovery is bounded and a segment restart is controlled"
}
```

## Four-value merge (frozen, no fifth value)

| value | condition |
|---|---|
| `PASS` | valid_n>=21 |
| `FAIL` | instrument-established product anomaly (or, for P5, valid_n>=21 with p50/p95>=300ms) |
| `BLOCKED` | precondition/resource/restart/cache/persistent CDP failure |
| `UNDECIDABLE` | valid_n<21 with budget exhausted; STALL/TIMEOUT folded here |

`STALL` / `TIMEOUT` are process states: they become an invalid sample (`invalid(other:adapter_timeout)` or `invalid(cdp_unstable)`) and are folded into the four values at run level. Adapter `rc` is diagnostic only, never a product conclusion.

## Segments

| seg | cases | valid | stop_reason | restart | readiness | pids(e/v/k/b) |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | cache_unavailable | False | True | 11436/[34544]/28556/29064 |
| 2 | 6 | 3 | segment_cap | True | True | 29084/[18604]/28556/29064 |
| 3 | 6 | 4 | segment_cap | True | True | 47140/[48084]/28556/29064 |
| 4 | 6 | 2 | segment_cap | True | True | 49512/[28756]/41268/29064 |
| 5 | 4 | 1 | post_case_cdp_unrecovered | True | True | 51260/[48316]/41268/29064 |
| 6 | 4 | 1 | post_case_cdp_unrecovered | True | True | 53008/[54012]/51448/29064 |
| 7 | 6 | 2 | segment_cap | True | True | 11436/[23672]/52892/29064 |
| 8 | 0 | 0 | wall_budget_restart_reserve | None | None | None/None/None/None |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | R17ROOTV4-S2-01-20261122T123518Z | PASS | True |  | 1137.1 | 0.0 | 10 |
| 2 | 2 | R17ROOTV4-S2-02-20261122T123606Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 3 | 2 | R17ROOTV4-S2-03-20261122T123734Z | PASS | True |  | 1288.8 | 0.0 | 10 |
| 4 | 2 | R17ROOTV4-S2-04-20261122T123823Z | PASS | True |  | 921.2 | 0.0 | 10 |
| 5 | 2 | R17ROOTV4-S2-05-20261122T123912Z | UNDECIDABLE | False | invalid(other:selfcheck_failed) | 1132.2 | 0.0 | 10 |
| 6 | 2 | R17ROOTV4-S2-06-20261122T124017Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 7 | 3 | R17ROOTV4-S3-01-20261122T124227Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 8 | 3 | R17ROOTV4-S3-02-20261122T124357Z | PASS | True |  | 1093.6 | 0.0 | 10 |
| 9 | 3 | R17ROOTV4-S3-03-20261122T124445Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 10 | 3 | R17ROOTV4-S3-04-20261122T124608Z | PASS | True |  | 944.8 | 0.0 | 10 |
| 11 | 3 | R17ROOTV4-S3-05-20261122T124701Z | PASS | True |  | 1752.0 | 0.0 | 10 |
| 12 | 3 | R17ROOTV4-S3-06-20261122T124802Z | PASS | True |  | 1119.6 | 0.0 | 10 |
| 13 | 4 | R17ROOTV4-S4-01-20261122T124946Z | PASS | True |  | 1999.7 | 0.0 | 13 |
| 14 | 4 | R17ROOTV4-S4-02-20261122T125045Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 |
| 15 | 4 | R17ROOTV4-S4-03-20261122T125216Z | PASS | True |  | 781.3 | 0.0 | 13 |
| 16 | 4 | R17ROOTV4-S4-04-20261122T125319Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 17 | 4 | R17ROOTV4-S4-05-20261122T125449Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 18 | 4 | R17ROOTV4-S4-06-20261122T125547Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 19 | 5 | R17ROOTV4-S5-01-20261122T125841Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 20 | 5 | R17ROOTV4-S5-02-20261122T125956Z | PASS | True |  | 1077.9 | 0.0 | 10 |
| 21 | 5 | R17ROOTV4-S5-03-20261122T130058Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 22 | 5 | R17ROOTV4-S5-04-20261122T130204Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 |
| 23 | 6 | R17ROOTV4-S6-01-20261122T130607Z | PASS | True |  | 2355.3 | 0.0 | 13 |
| 24 | 6 | R17ROOTV4-S6-02-20261122T130706Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 25 | 6 | R17ROOTV4-S6-03-20261122T130807Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 8 |
| 26 | 6 | R17ROOTV4-S6-04-20261122T131109Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 27 | 7 | R17ROOTV4-S7-01-20261122T131612Z | PASS | True |  | 857.8 | 0.0 | 10 |
| 28 | 7 | R17ROOTV4-S7-02-20261122T131657Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 29 | 7 | R17ROOTV4-S7-03-20261122T131751Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 5 |
| 30 | 7 | R17ROOTV4-S7-04-20261122T132058Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 31 | 7 | R17ROOTV4-S7-05-20261122T132152Z | PASS | True |  | 808.4 | 0.0 | 10 |
| 32 | 7 | R17ROOTV4-S7-06-20261122T132314Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 2 |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

