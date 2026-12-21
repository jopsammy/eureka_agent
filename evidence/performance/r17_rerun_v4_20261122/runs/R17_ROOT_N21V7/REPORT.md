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

- attempts: **30**; segments: **6**; valid_n: **6**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(dom_flip_missing)": 11, "invalid(other:tree_short_model)": 4, "invalid(other:injection_not_established)": 2, "invalid(other:step_timeout:inject_prompt)": 1, "invalid(gate_not_reached)": 5, "invalid(other:preflight_failed:port_owner_consistent)": 1}`
- invalid_raw_by_reason: `{"no_terminal_dom_flip_observed": 11, "tree_short_model": 4, "injection_not_established": 2, "step_timeout:inject_prompt": 1, "gate_not_reached_while_busy": 4, "preflight_failed:port_owner_consistent": 1, "invalid(root_idle_before_gate)": 1}`
- D_total (ms, valid only, nearest-rank): n=6 p50=1072.2 p95=1228.4 min=709.9 max=1228.4 mean=1061.5
- identity_ms (valid only): n=6 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=58.3MB; avail min=7063.0MB (start 8175.5MB)
- total wall: 3175.6s / 3600s budget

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
| 1 | 6 | 1 | segment_cap | False | True | 51192/[53952]/45836/50988 |
| 2 | 6 | 2 | segment_cap | True | True | 51728/[9716]/31020/50988 |
| 3 | 6 | 2 | segment_cap | True | True | 52828/[50316]/44924/50988 |
| 4 | 6 | 1 | segment_cap | True | True | 49124/[47888]/53728/50988 |
| 5 | 6 | 0 | segment_cap | True | True | 8940/[20676]/54012/50988 |
| 6 | 0 | 0 | wall_budget_restart_reserve | None | None | None/None/None/None |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T140916Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 2 | 1 | R17ROOTV4-S1-02-20261122T141033Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 3 | 1 | R17ROOTV4-S1-03-20261122T141202Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 4 | 1 | R17ROOTV4-S1-04-20261122T141321Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 5 | 1 | R17ROOTV4-S1-05-20261122T141450Z | PASS | True |  | 1200.1 | 0.0 | 10 |
| 6 | 1 | R17ROOTV4-S1-06-20261122T141538Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |
| 7 | 2 | R17ROOTV4-S2-01-20261122T141719Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 8 | 2 | R17ROOTV4-S2-02-20261122T141859Z | PASS | True |  | 1017.4 | 0.0 | 11 |
| 9 | 2 | R17ROOTV4-S2-03-20261122T142042Z | UNDECIDABLE | False | invalid(other:step_timeout:inject_prompt) | None | None | None |
| 10 | 2 | R17ROOTV4-S2-04-20261122T142154Z | PASS | True |  | 1228.4 | 0.0 | 11 |
| 11 | 2 | R17ROOTV4-S2-05-20261122T142357Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 12 | 2 | R17ROOTV4-S2-06-20261122T142605Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 13 | 3 | R17ROOTV4-S3-01-20261122T142823Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 14 | 3 | R17ROOTV4-S3-02-20261122T143026Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 15 | 3 | R17ROOTV4-S3-03-20261122T143255Z | PASS | True |  | 1140.9 | 0.0 | 10 |
| 16 | 3 | R17ROOTV4-S3-04-20261122T143431Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 17 | 3 | R17ROOTV4-S3-05-20261122T143628Z | BLOCKED | False | invalid(other:preflight_failed:port_owner_consistent) | None | None | None |
| 18 | 3 | R17ROOTV4-S3-06-20261122T143640Z | PASS | True |  | 709.9 | 0.0 | 10 |
| 19 | 4 | R17ROOTV4-S4-01-20261122T143823Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 20 | 4 | R17ROOTV4-S4-02-20261122T144028Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 21 | 4 | R17ROOTV4-S4-03-20261122T144253Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 22 | 4 | R17ROOTV4-S4-04-20261122T144543Z | PASS | True |  | 1072.2 | 0.0 | 10 |
| 23 | 4 | R17ROOTV4-S4-05-20261122T144633Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 1 |
| 24 | 4 | R17ROOTV4-S4-06-20261122T144848Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 25 | 5 | R17ROOTV4-S5-01-20261122T145124Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 11 |
| 26 | 5 | R17ROOTV4-S5-02-20261122T145309Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 27 | 5 | R17ROOTV4-S5-03-20261122T145547Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 13 |
| 28 | 5 | R17ROOTV4-S5-04-20261122T145754Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 29 | 5 | R17ROOTV4-S5-05-20261122T145946Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 10 |
| 30 | 5 | R17ROOTV4-S5-06-20261122T150114Z | UNDECIDABLE | False | invalid(other:injection_not_established) | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

