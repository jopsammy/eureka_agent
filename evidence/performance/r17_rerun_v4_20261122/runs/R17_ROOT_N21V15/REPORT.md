# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — budget exhausted: valid_n=4 < 21 (attempts=29/60, segments=8/8, wall=1650s/3600s)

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

- attempts: **29**; segments: **8**; valid_n: **4**; cache_fail_n: 0; cdp_dead_segments_consecutive: 2
- invalid_by_class: `{"invalid(cdp_unstable)": 3, "invalid(other:tree_short_model)": 3, "invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent)": 11, "invalid(other:stop_pilot_json_missing)": 2, "invalid(other:preflight_failed:kernel_api_200,port_owner_consistent)": 6}`
- invalid_raw_by_reason: `{"RuntimeError:cdp_unreachable: timed out": 2, "tree_short_model": 3, "ws_unreachable_pre_case": 1, "preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent": 11, "stop_pilot_json_missing": 2, "preflight_failed:kernel_api_200,port_owner_consistent": 6}`
- natural_completion bucket (not KPI, not flip gap): **0** `[]`
- D_total (ms, valid only, nearest-rank): n=4 p50=1086.2 p95=1503.7 min=809.3 max=1503.7 mean=1145.2
- identity_ms (valid only): n=4 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=4 p50=217.8 p95=249.5 max=249.5 mean=184.4
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 29}`
- dom_succeeded_vs_interrupted (not a stop): **0** `[]`; tree_short: **3** (rate 0.103)
- mean per-case seconds (instrument wall, all attempts): 20.3 (n=26)
- in_segment_reconnects (YIELD3 WS reseed/reconnect, informational): total=3 cases_with_reconnect=3 max=1
- resources (own): RSS peak=60.7MB; avail min=7259.9MB (start 12137.0MB)
- memory gates (V13, test-side): startup>=7500MB / pre-case>=6144MB / restart>=7200MB; bounded wait 10s x<=120s; restart_skipped_low_mem=0 []; avail_wait_total=21ms; timeline=D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V15\resource-V13.jsonl
- total wall: 1650.4s / 3600s budget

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
 "resource_startup_floor_mb": 7500,
 "resource_restart_floor_mb": 7200,
 "resource_avail_wait": "10s interval x <=120s bounded (never unbounded)",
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
| 1 | 6 | 2 | segment_cap | True | True | 49692/[44388]/40928/48032 |
| 2 | 1 | 0 | pre_case_ws_unrecovered | True | True | 55220/[53692]/40928/48032 |
| 3 | 6 | 0 | segment_cap | True | True | 24688/[54144]/40928/48032 |
| 4 | 2 | 1 | post_case_cdp_unrecovered | True | True | 45796/[54592]/55552/48032 |
| 5 | 6 | 0 | segment_cap | True | True | 44980/[47828]/55552/48032 |
| 6 | 2 | 1 | post_case_cdp_unrecovered | True | True | 54380/[54680]/47276/48032 |
| 7 | 0 | 0 | cdp_unavailable_at_start | True | True | 56056/[44652]/47276/48032 |
| 8 | 6 | 0 | segment_cap | True | True | 54856/[55424]/47276/48032 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261123T050425Z | PASS | True |  | 1181.5 | 0.0 | 10 | 222.0 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261123T050518Z | UNDECIDABLE | False | invalid(cdp_unstable) | None | None | None | None | None | None |
| 3 | 1 | R17ROOTV4-S1-03-20261123T050558Z | PASS | True |  | 809.3 | 0.0 | 13 | 48.2 | False | False |
| 4 | 1 | R17ROOTV4-S1-04-20261123T050708Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 | None | None | None |
| 5 | 1 | R17ROOTV4-S1-05-20261123T050839Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 5 | None | None | None |
| 6 | 1 | R17ROOTV4-S1-06-20261123T051039Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 | None | None | None |
| 7 | 2 | R17ROOTV4-S2-01-20261123T051325Z | None | False | invalid(cdp_unstable) | None | None | None | None | None | None |
| 8 | 3 | R17ROOTV4-S3-01-20261123T051432Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 9 | 3 | R17ROOTV4-S3-02-20261123T051444Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 10 | 3 | R17ROOTV4-S3-03-20261123T051455Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 11 | 3 | R17ROOTV4-S3-04-20261123T051507Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 12 | 3 | R17ROOTV4-S3-05-20261123T051518Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 13 | 3 | R17ROOTV4-S3-06-20261123T051529Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 14 | 4 | R17ROOTV4-S4-01-20261123T051630Z | PASS | True |  | 1086.2 | 0.0 | 10 | 217.8 | False | False |
| 15 | 4 | R17ROOTV4-S4-02-20261123T051723Z | UNDECIDABLE | False | invalid(cdp_unstable) | None | None | None | None | None | None |
| 16 | 5 | R17ROOTV4-S5-01-20261123T051922Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 17 | 5 | R17ROOTV4-S5-02-20261123T052039Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 18 | 5 | R17ROOTV4-S5-03-20261123T052051Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 19 | 5 | R17ROOTV4-S5-04-20261123T052103Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 20 | 5 | R17ROOTV4-S5-05-20261123T052114Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 21 | 5 | R17ROOTV4-S5-06-20261123T052125Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent) | None | None | None | None | None | None |
| 22 | 6 | R17ROOTV4-S6-01-20261123T052230Z | PASS | True |  | 1503.7 | 0.0 | 10 | 249.5 | False | False |
| 23 | 6 | R17ROOTV4-S6-02-20261123T052322Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 24 | 8 | R17ROOTV4-S8-01-20261123T052938Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |
| 25 | 8 | R17ROOTV4-S8-02-20261123T052949Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |
| 26 | 8 | R17ROOTV4-S8-03-20261123T053001Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |
| 27 | 8 | R17ROOTV4-S8-04-20261123T053012Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |
| 28 | 8 | R17ROOTV4-S8-05-20261123T053023Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |
| 29 | 8 | R17ROOTV4-S8-06-20261123T053034Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200,port_owner_consistent) | None | None | None | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

