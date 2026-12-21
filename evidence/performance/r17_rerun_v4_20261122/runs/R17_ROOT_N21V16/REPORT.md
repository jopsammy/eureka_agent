# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `PASS`** — valid_n=21 >= 21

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

- attempts: **23**; segments: **4**; valid_n: **21**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(dom_flip_missing)": 2}`
- invalid_raw_by_reason: `{"no_terminal_dom_flip_observed": 2}`
- natural_completion bucket (not KPI, not flip gap): **0** `[]`
- D_total (ms, valid only, nearest-rank): n=21 p50=1179.6 p95=1357.7 min=841.6 max=1358.4 mean=1175.2
- identity_ms (valid only): n=21 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=23 p50=553.0 p95=55447.8 max=55487.5 mean=5207.0
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 23}`
- dom_succeeded_vs_interrupted (not a stop): **2** `["R17ROOTV4-S1-06-20261123T064144Z", "R17ROOTV4-S3-04-20261123T065319Z"]`; tree_short: **0** (rate 0.0)
- mean per-case seconds (instrument wall, all attempts): 47.7 (n=23)
- in_segment_reconnects (YIELD3 WS reseed/reconnect, informational): total=0 cases_with_reconnect=0 max=0
- resources (own): RSS peak=55.3MB; avail min=8131.5MB (start 11542.2MB)
- memory gates (V13, test-side): startup>=7500MB / pre-case>=6144MB / restart>=7200MB; bounded wait 10s x<=120s; restart_skipped_low_mem=0 []; avail_wait_total=14ms; timeline=D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V16\resource-V13.jsonl
- total wall: 1482.9s / 3600s budget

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
| 1 | 6 | 5 | segment_cap | False | True | 41660/[36744]/42844/50564 |
| 2 | 6 | 6 | segment_cap | True | True | 45156/[37332]/42844/50564 |
| 3 | 6 | 5 | segment_cap | True | True | 52888/[36512]/42844/50564 |
| 4 | 5 | 5 | target_met | True | True | 39616/[52280]/42844/50564 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261123T063731Z | PASS | True |  | 1142.2 | 0.0 | 10 | 542.0 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261123T063823Z | PASS | True |  | 1276.4 | 0.0 | 10 | 603.5 | False | False |
| 3 | 1 | R17ROOTV4-S1-03-20261123T063914Z | PASS | True |  | 841.6 | 0.0 | 10 | 533.1 | False | False |
| 4 | 1 | R17ROOTV4-S1-04-20261123T064003Z | PASS | True |  | 1179.6 | 0.0 | 10 | 588.5 | False | False |
| 5 | 1 | R17ROOTV4-S1-05-20261123T064054Z | PASS | True |  | 1358.4 | 0.0 | 10 | 575.3 | False | False |
| 6 | 1 | R17ROOTV4-S1-06-20261123T064144Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 | 55487.5 | None | True |
| 7 | 2 | R17ROOTV4-S2-01-20261123T064437Z | PASS | True |  | 1306.6 | 0.0 | 10 | 71.7 | False | False |
| 8 | 2 | R17ROOTV4-S2-02-20261123T064532Z | PASS | True |  | 1040.5 | 0.0 | 10 | 156.2 | False | False |
| 9 | 2 | R17ROOTV4-S2-03-20261123T064624Z | PASS | True |  | 1322.8 | 0.0 | 10 | 570.6 | False | False |
| 10 | 2 | R17ROOTV4-S2-04-20261123T064712Z | PASS | True |  | 1215.1 | 0.0 | 10 | 568.3 | False | False |
| 11 | 2 | R17ROOTV4-S2-05-20261123T064802Z | PASS | True |  | 1154.9 | 0.0 | 10 | 85.3 | False | False |
| 12 | 2 | R17ROOTV4-S2-06-20261123T064852Z | PASS | True |  | 1314.9 | 0.0 | 10 | 606.7 | False | False |
| 13 | 3 | R17ROOTV4-S3-01-20261123T065045Z | PASS | True |  | 1212.3 | 0.0 | 10 | 553.0 | False | False |
| 14 | 3 | R17ROOTV4-S3-02-20261123T065139Z | PASS | True |  | 923.6 | 0.0 | 10 | 543.7 | False | False |
| 15 | 3 | R17ROOTV4-S3-03-20261123T065230Z | PASS | True |  | 1297.9 | 0.0 | 10 | 216.9 | False | False |
| 16 | 3 | R17ROOTV4-S3-04-20261123T065319Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 | 55447.8 | None | True |
| 17 | 3 | R17ROOTV4-S3-05-20261123T065506Z | PASS | True |  | 1230.0 | 0.0 | 10 | 563.7 | False | False |
| 18 | 3 | R17ROOTV4-S3-06-20261123T065556Z | PASS | True |  | 1121.4 | 0.0 | 10 | 543.7 | False | False |
| 19 | 4 | R17ROOTV4-S4-01-20261123T065738Z | PASS | True |  | 1025.9 | 0.0 | 10 | 87.1 | False | False |
| 20 | 4 | R17ROOTV4-S4-02-20261123T065831Z | PASS | True |  | 1083.0 | 0.0 | 10 | 555.9 | False | False |
| 21 | 4 | R17ROOTV4-S4-03-20261123T065921Z | PASS | True |  | 1357.7 | 0.0 | 10 | 558.8 | False | False |
| 22 | 4 | R17ROOTV4-S4-04-20261123T070012Z | PASS | True |  | 1144.3 | 0.0 | 10 | 230.8 | False | False |
| 23 | 4 | R17ROOTV4-S4-05-20261123T070105Z | PASS | True |  | 1129.6 | 0.0 | 10 | 71.7 | False | False |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

