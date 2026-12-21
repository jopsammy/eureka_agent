# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — budget exhausted: valid_n=2 < 21 (attempts=8/8, segments=2/2, wall=641s/3600s)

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

- attempts: **8**; segments: **2**; valid_n: **2**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(dom_flip_missing)": 2, "invalid(other:preflight_failed:bridge_healthy)": 1, "invalid(other:tree_short_model)": 2, "invalid(natural_completion)": 1}`
- invalid_raw_by_reason: `{"no_terminal_dom_flip_observed": 2, "preflight_failed:bridge_healthy": 1, "tree_short_model": 2, "natural_completion": 1}`
- natural_completion bucket (not KPI, not flip gap): **1** `["R17ROOTV4-S2-01-20261122T195740Z"]`
- D_total (ms, valid only, nearest-rank): n=2 p50=813.6 p95=878.6 min=813.6 max=878.6 mean=846.1
- identity_ms (valid only): n=2 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=57.4MB; avail min=6350.7MB (start 7765.8MB)
- total wall: 640.8s / 3600s budget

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
| 1 | 6 | 2 | segment_cap | False | True | 41616/[40868]/4520/46204 |
| 2 | 2 | 0 | attempts_budget | True | True | 49112/[10244]/4520/46204 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T195010Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 2 | 1 | R17ROOTV4-S1-02-20261122T195141Z | BLOCKED | False | invalid(other:preflight_failed:bridge_healthy) | None | None | None |
| 3 | 1 | R17ROOTV4-S1-03-20261122T195155Z | PASS | True |  | 878.6 | 0.0 | 10 |
| 4 | 1 | R17ROOTV4-S1-04-20261122T195245Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 6 |
| 5 | 1 | R17ROOTV4-S1-05-20261122T195411Z | PASS | True |  | 813.6 | 0.0 | 10 |
| 6 | 1 | R17ROOTV4-S1-06-20261122T195502Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 12 |
| 7 | 2 | R17ROOTV4-S2-01-20261122T195740Z | UNDECIDABLE | False | invalid(natural_completion) | None | None | 10 |
| 8 | 2 | R17ROOTV4-S2-02-20261122T195918Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 10 |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

