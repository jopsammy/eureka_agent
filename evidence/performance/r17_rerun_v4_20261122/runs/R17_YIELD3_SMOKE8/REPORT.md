# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — budget exhausted: valid_n=3 < 21 (attempts=8/8, segments=2/2, wall=702s/3600s)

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

- attempts: **8**; segments: **2**; valid_n: **3**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:tree_short_model)": 2, "invalid(dom_flip_missing)": 1, "invalid(natural_completion)": 1, "invalid(other:preflight_failed:bridge_healthy)": 1}`
- invalid_raw_by_reason: `{"tree_short_model": 2, "no_terminal_dom_flip_observed": 1, "natural_completion": 1, "preflight_failed:bridge_healthy": 1}`
- natural_completion bucket (not KPI, not flip gap): **1** `["R17ROOTV4-S1-05-20261123T043637Z"]`
- D_total (ms, valid only, nearest-rank): n=3 p50=1250.6 p95=1678.9 min=957.2 max=1678.9 mean=1295.6
- identity_ms (valid only): n=3 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=5 p50=550.9 p95=55056.0 max=55056.0 mean=22140.1
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 8}`
- dom_succeeded_vs_interrupted (not a stop): **1** `["R17ROOTV4-S1-03-20261123T043355Z"]`; tree_short: **2** (rate 0.25)
- mean per-case seconds (instrument wall, all attempts): 62.6 (n=8)
- in_segment_reconnects (YIELD3 WS reseed/reconnect, informational): total=0 cases_with_reconnect=0 max=0
- resources (own): RSS peak=57.4MB; avail min=7663.6MB (start 11778.2MB)
- memory gates (V13, test-side): startup>=7500MB / pre-case>=6144MB / restart>=7200MB; bounded wait 10s x<=120s; restart_skipped_low_mem=0 []; avail_wait_total=13ms; timeline=D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_YIELD3_SMOKE8\resource-V13.jsonl
- total wall: 702.2s / 3600s budget

## Stop conditions (code-level, enforced)

```json
{
 "adapter_case_wall_s": 120,
 "adapter_whole_wall_s": 300,
 "adapter_step_wall_s": 30,
 "adapter_stall_s": 30,
 "runner_wall_s": 3600,
 "max_segments": 2,
 "max_attempts": 8,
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
| 1 | 6 | 3 | segment_cap | True | True | 31828/[6480]/44732/48032 |
| 2 | 2 | 0 | attempts_budget | True | True | 55004/[57080]/44732/48032 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261123T043136Z | PASS | True |  | 957.2 | 0.0 | 10 | 50.1 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261123T043228Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 2 | None | None | None |
| 3 | 1 | R17ROOTV4-S1-03-20261123T043355Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 | 55005.5 | None | True |
| 4 | 1 | R17ROOTV4-S1-04-20261123T043543Z | PASS | True |  | 1250.6 | 0.0 | 10 | 38.2 | False | False |
| 5 | 1 | R17ROOTV4-S1-05-20261123T043637Z | UNDECIDABLE | False | invalid(natural_completion) | None | None | 10 | 55056.0 | None | False |
| 6 | 1 | R17ROOTV4-S1-06-20261123T043828Z | PASS | True |  | 1678.9 | 0.0 | 10 | 550.9 | False | False |
| 7 | 2 | R17ROOTV4-S2-01-20261123T044010Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 | None | None | None |
| 8 | 2 | R17ROOTV4-S2-02-20261123T044140Z | BLOCKED | False | invalid(other:preflight_failed:bridge_healthy) | None | None | None | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

