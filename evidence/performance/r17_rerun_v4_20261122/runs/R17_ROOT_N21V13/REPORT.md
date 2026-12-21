# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `BLOCKED(resource_pressure)`** — pre-case avail=5970.1MB < 6144MB after 120012.5ms bounded wait (case R17ROOTV4-S3-04-20261122T210920Z)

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

- attempts: **15**; segments: **3**; valid_n: **5**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(natural_completion)": 2, "invalid(dom_flip_missing)": 1, "invalid(other:stop_pilot_json_missing)": 7}`
- invalid_raw_by_reason: `{"natural_completion": 2, "no_terminal_dom_flip_observed": 1, "stop_pilot_json_missing": 7}`
- natural_completion bucket (not KPI, not flip gap): **2** `["R17ROOTV4-S1-01-20261122T205252Z", "R17ROOTV4-S3-01-20261122T210545Z"]`
- D_total (ms, valid only, nearest-rank): n=5 p50=869.4 p95=1385.5 min=739.9 max=1385.5 mean=934.9
- identity_ms (valid only): n=5 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=8 p50=32.7 p95=55735.7 max=55735.7 mean=13976.2
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 15}`
- dom_succeeded_vs_interrupted (not a stop): **1** `["R17ROOTV4-S1-02-20261122T205421Z"]`; tree_short: **0** (rate 0.0)
- mean per-case seconds (instrument wall, all attempts): 64.0 (n=8)
- resources (own): RSS peak=59.2MB; avail min=5970.1MB (start 7518.2MB)
- memory gates (V13, test-side): startup>=7500MB / pre-case>=6144MB / restart>=7200MB; bounded wait 10s x<=120s; restart_skipped_low_mem=2 [2, 3]; avail_wait_total=440060ms; timeline=D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V13\resource-V13.jsonl
- total wall: 1181.0s / 3600s budget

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
| 1 | 6 | 4 | segment_cap | False | True | 51896/[31696]/1924/40972 |
| 2 | 6 | 0 | segment_cap | False | True | 51896/[31696]/1924/40972 |
| 3 | 3 | 1 | resource | False | True | 51896/[31696]/13144/40972 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T205252Z | PASS | False | invalid(natural_completion) | 840.1 | 0.0 | 11 | 30.0 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261122T205421Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 11 | 55062.9 | None | True |
| 3 | 1 | R17ROOTV4-S1-03-20261122T205606Z | PASS | True |  | 869.4 | 0.0 | 10 | 32.7 | False | False |
| 4 | 1 | R17ROOTV4-S1-04-20261122T205655Z | PASS | True |  | 1385.5 | 0.0 | 10 | 180.9 | False | False |
| 5 | 1 | R17ROOTV4-S1-05-20261122T205747Z | PASS | True |  | 892.4 | 0.0 | 10 | 32.7 | False | False |
| 6 | 1 | R17ROOTV4-S1-06-20261122T205838Z | PASS | True |  | 787.1 | 0.0 | 10 | 714.7 | False | False |
| 7 | 2 | R17ROOTV4-S2-01-20261122T210135Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 8 | 2 | R17ROOTV4-S2-02-20261122T210146Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 9 | 2 | R17ROOTV4-S2-03-20261122T210236Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 10 | 2 | R17ROOTV4-S2-04-20261122T210243Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 11 | 2 | R17ROOTV4-S2-05-20261122T210253Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 12 | 2 | R17ROOTV4-S2-06-20261122T210301Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 13 | 3 | R17ROOTV4-S3-01-20261122T210545Z | UNDECIDABLE | False | invalid(natural_completion) | None | None | 13 | 55735.7 | None | False |
| 14 | 3 | R17ROOTV4-S3-02-20261122T210745Z | PASS | True |  | 739.9 | 0.0 | 12 | 20.3 | False | False |
| 15 | 3 | R17ROOTV4-S3-03-20261122T210845Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

