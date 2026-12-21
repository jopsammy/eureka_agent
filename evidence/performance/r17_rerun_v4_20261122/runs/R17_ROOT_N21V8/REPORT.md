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

- attempts: **34**; segments: **8**; valid_n: **11**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(natural_completion)": 5, "invalid(other:tree_short_model)": 6, "invalid(gate_not_reached)": 2, "invalid(pointer_not_real)": 1, "invalid(other:injection_unconfirmed_after_submit)": 1, "invalid(other:injection_not_established)": 5, "invalid(other:step_timeout:inject_prompt)": 2, "invalid(other:root_not_resolved)": 1}`
- invalid_raw_by_reason: `{"natural_completion": 5, "tree_short_model": 6, "gate_not_reached_while_busy": 2, "hit_not_in_anchor": 1, "injection_unconfirmed_after_submit": 1, "injection_not_established": 5, "step_timeout:inject_prompt": 2, "root_not_resolved": 1}`
- natural_completion bucket (not KPI, not flip gap): **5** `["R17ROOTV4-S1-01-20261122T163303Z", "R17ROOTV4-S1-03-20261122T163449Z", "R17ROOTV4-S1-05-20261122T163641Z", "R17ROOTV4-S2-01-20261122T163921Z", "R17ROOTV4-S3-03-20261122T164945Z"]`
- D_total (ms, valid only, nearest-rank): n=11 p50=1068.5 p95=2199.2 min=940.1 max=2199.2 mean=1280.3
- identity_ms (valid only): n=11 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=58.9MB; avail min=8250.9MB (start 13035.0MB)
- total wall: 3031.7s / 3600s budget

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
| 1 | 6 | 3 | segment_cap | False | True | 50036/[51984]/49504/30768 |
| 2 | 6 | 3 | segment_cap | True | True | 52416/[21128]/49504/30768 |
| 3 | 6 | 1 | segment_cap | True | True | 52560/[44836]/49504/30768 |
| 4 | 6 | 1 | segment_cap | True | True | 34292/[47420]/49504/30768 |
| 5 | 1 | 0 | post_case_cdp_unrecovered | True | True | 46332/[32520]/53224/30768 |
| 6 | 3 | 1 | post_case_cdp_unrecovered | True | True | 11952/[53656]/54044/30768 |
| 7 | 6 | 2 | segment_cap | True | True | 7188/[32812]/29444/30768 |
| 8 | 0 | 0 | wall_budget_restart_reserve | None | None | None/None/None/None |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T163303Z | PASS | False | invalid(natural_completion) | 1107.1 | 0.0 | 10 |
| 2 | 1 | R17ROOTV4-S1-02-20261122T163401Z | PASS | True |  | 940.1 | 0.0 | 11 |
| 3 | 1 | R17ROOTV4-S1-03-20261122T163449Z | PASS | False | invalid(natural_completion) | 921.7 | 0.0 | 11 |
| 4 | 1 | R17ROOTV4-S1-04-20261122T163550Z | PASS | True |  | 1068.5 | 0.0 | 10 |
| 5 | 1 | R17ROOTV4-S1-05-20261122T163641Z | PASS | False | invalid(natural_completion) | 926.2 | 0.0 | 10 |
| 6 | 1 | R17ROOTV4-S1-06-20261122T163741Z | PASS | True |  | 1478.4 | 0.0 | 10 |
| 7 | 2 | R17ROOTV4-S2-01-20261122T163921Z | UNDECIDABLE | False | invalid(natural_completion) | None | None | 10 |
| 8 | 2 | R17ROOTV4-S2-02-20261122T164047Z | PASS | True |  | 1043.6 | 0.0 | 11 |
| 9 | 2 | R17ROOTV4-S2-03-20261122T164142Z | PASS | True |  | 1076.4 | 0.0 | 12 |
| 10 | 2 | R17ROOTV4-S2-04-20261122T164238Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 11 | 2 | R17ROOTV4-S2-05-20261122T164407Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 12 | 2 | R17ROOTV4-S2-06-20261122T164534Z | PASS | True |  | 1954.0 | 0.0 | 11 |
| 13 | 3 | R17ROOTV4-S3-01-20261122T164715Z | PASS | True |  | 2199.2 | 0.0 | 11 |
| 14 | 3 | R17ROOTV4-S3-02-20261122T164815Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 |
| 15 | 3 | R17ROOTV4-S3-03-20261122T164945Z | UNDECIDABLE | False | invalid(natural_completion) | None | None | 11 |
| 16 | 3 | R17ROOTV4-S3-04-20261122T165122Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 17 | 3 | R17ROOTV4-S3-05-20261122T165250Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 18 | 3 | R17ROOTV4-S3-06-20261122T165420Z | UNDECIDABLE | False | invalid(pointer_not_real) | None | None | 13 |
| 19 | 4 | R17ROOTV4-S4-01-20261122T165619Z | UNDECIDABLE | False | invalid(other:injection_unconfirmed_after_submit) | None | None | None |
| 20 | 4 | R17ROOTV4-S4-02-20261122T165715Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |
| 21 | 4 | R17ROOTV4-S4-03-20261122T165821Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 22 | 4 | R17ROOTV4-S4-04-20261122T165925Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 23 | 4 | R17ROOTV4-S4-05-20261122T170045Z | UNDECIDABLE | False | invalid(other:root_not_resolved) | None | None | None |
| 24 | 4 | R17ROOTV4-S4-06-20261122T170233Z | PASS | True |  | 1452.5 | 0.0 | 10 |
| 25 | 5 | R17ROOTV4-S5-01-20261122T170415Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 12 |
| 26 | 6 | R17ROOTV4-S6-01-20261122T170736Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 27 | 6 | R17ROOTV4-S6-02-20261122T170937Z | PASS | True |  | 966.6 | 0.0 | 10 |
| 28 | 6 | R17ROOTV4-S6-03-20261122T171159Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |
| 29 | 7 | R17ROOTV4-S7-01-20261122T171434Z | PASS | True |  | 962.0 | 0.0 | 10 |
| 30 | 7 | R17ROOTV4-S7-02-20261122T171521Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 2 |
| 31 | 7 | R17ROOTV4-S7-03-20261122T171738Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |
| 32 | 7 | R17ROOTV4-S7-04-20261122T171842Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |
| 33 | 7 | R17ROOTV4-S7-05-20261122T172043Z | PASS | True |  | 941.7 | 0.0 | 10 |
| 34 | 7 | R17ROOTV4-S7-06-20261122T172229Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

