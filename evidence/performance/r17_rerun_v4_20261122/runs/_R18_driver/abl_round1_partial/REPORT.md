# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `BLOCKED(resource_pressure)`** — pre-case avail=5770.0MB < 6144MB after 120008.9ms bounded wait (case R17ROOTV4-S4-02-20261123T180828Z)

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

- attempts: **19**; segments: **4**; valid_n: **11**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:stop_pilot_json_missing)": 4, "invalid(other:preflight_failed:avail_floor)": 4}`
- invalid_raw_by_reason: `{"stop_pilot_json_missing": 4, "preflight_failed:avail_floor": 4}`
- natural_completion bucket (not KPI, not flip gap): **0** `[]`
- D_total (ms, valid only, nearest-rank): n=11 p50=745.2 p95=863.1 min=651.2 max=863.1 mean=757.8
- identity_ms (valid only): n=11 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=11 p50=62.9 p95=562.8 max=562.8 mean=245.7
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 19}`
- dom_succeeded_vs_interrupted (not a stop): **0** `[]`; tree_short: **0** (rate 0.0)
- mean per-case seconds (instrument wall, all attempts): 28.0 (n=15)
- in_segment_reconnects (YIELD3 WS reseed/reconnect, informational): total=0 cases_with_reconnect=0 max=0
- resources (own): RSS peak=53.4MB; avail min=5770.0MB (start 6862.1MB)
- memory gates (V13, test-side): startup>=6144MB / pre-case>=6144MB / restart>=7200MB; bounded wait 10s x<=120s; restart_skipped_low_mem=3 [2, 3, 4]; avail_wait_total=480047ms; timeline=D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R18_ABL_SYNC0\resource-V13.jsonl
- total wall: 1112.8s / 3600s budget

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
 "resource_startup_floor_mb": 6144,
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
| 1 | 6 | 5 | segment_cap | False | True | 37284/[40068]/53728/52780 |
| 2 | 6 | 6 | segment_cap | False | True | 37284/[40068]/53728/52780 |
| 3 | 6 | 0 | segment_cap | False | True | 37284/[40068]/41012/52780 |
| 4 | 1 | 0 | resource | False | True | 37284/[40068]/57104/52780 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261123T175210Z | PASS | True |  | 766.1 | 0.0 | 10 | 526.8 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261123T175254Z | PASS | True |  | 735.2 | 0.0 | 10 | 38.6 | False | False |
| 3 | 1 | R17ROOTV4-S1-03-20261123T175339Z | PASS | True |  | 768.6 | 0.0 | 10 | 37.9 | False | False |
| 4 | 1 | R17ROOTV4-S1-04-20261123T175425Z | PASS | True |  | 651.2 | 0.0 | 10 | 539.7 | False | False |
| 5 | 1 | R17ROOTV4-S1-05-20261123T175512Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 6 | 1 | R17ROOTV4-S1-06-20261123T175542Z | PASS | True |  | 719.5 | 0.0 | 10 | 238.3 | False | False |
| 7 | 2 | R17ROOTV4-S2-01-20261123T175837Z | PASS | True |  | 678.7 | 0.0 | 10 | 56.6 | False | False |
| 8 | 2 | R17ROOTV4-S2-02-20261123T175921Z | PASS | True |  | 744.0 | 0.0 | 10 | 547.0 | False | False |
| 9 | 2 | R17ROOTV4-S2-03-20261123T180007Z | PASS | True |  | 745.2 | 0.0 | 10 | 51.9 | False | False |
| 10 | 2 | R17ROOTV4-S2-04-20261123T180053Z | PASS | True |  | 863.1 | 0.0 | 10 | 562.8 | False | False |
| 11 | 2 | R17ROOTV4-S2-05-20261123T180142Z | PASS | True |  | 806.8 | 0.0 | 10 | 39.8 | False | False |
| 12 | 2 | R17ROOTV4-S2-06-20261123T180231Z | PASS | True |  | 857.2 | 0.0 | 10 | 62.9 | False | False |
| 13 | 3 | R17ROOTV4-S3-01-20261123T180524Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 14 | 3 | R17ROOTV4-S3-02-20261123T180531Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |
| 15 | 3 | R17ROOTV4-S3-03-20261123T180538Z | BLOCKED | False | invalid(other:preflight_failed:avail_floor) | None | None | None | None | None | None |
| 16 | 3 | R17ROOTV4-S3-04-20261123T180547Z | BLOCKED | False | invalid(other:preflight_failed:avail_floor) | None | None | None | None | None | None |
| 17 | 3 | R17ROOTV4-S3-05-20261123T180555Z | BLOCKED | False | invalid(other:preflight_failed:avail_floor) | None | None | None | None | None | None |
| 18 | 3 | R17ROOTV4-S3-06-20261123T180604Z | BLOCKED | False | invalid(other:preflight_failed:avail_floor) | None | None | None | None | None | None |
| 19 | 4 | R17ROOTV4-S4-01-20261123T180821Z | None | False | invalid(other:stop_pilot_json_missing) | None | None | None | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

