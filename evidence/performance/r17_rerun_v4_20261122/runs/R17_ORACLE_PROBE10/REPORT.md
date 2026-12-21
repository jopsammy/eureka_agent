# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — budget exhausted: valid_n=2 < 21 (attempts=9/10, segments=2/2, wall=952s/3600s)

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

- attempts: **9**; segments: **2**; valid_n: **2**; cache_fail_n: 0; cdp_dead_segments_consecutive: 1
- invalid_by_class: `{"invalid(other:preflight_failed:port_owner_consistent)": 1, "invalid(other:inner_timeout_mislabel)": 5, "invalid(other:tree_short_model)": 1}`
- invalid_raw_by_reason: `{"preflight_failed:port_owner_consistent": 1, "inner_timeout_mislabel": 5, "tree_short_model": 1}`
- D_total (ms, valid only, nearest-rank): n=2 p50=601.8 p95=673.1 min=601.8 max=673.1 mean=637.5
- identity_ms (valid only): n=2 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=56.2MB; avail min=6697.1MB (start 7292.3MB)
- total wall: 951.9s / 3600s budget

## Stop conditions (code-level, enforced)

```json
{
 "adapter_case_wall_s": 120,
 "adapter_whole_wall_s": 300,
 "adapter_step_wall_s": 30,
 "adapter_stall_s": 30,
 "runner_wall_s": 3600,
 "max_segments": 2,
 "max_attempts": 10,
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
| 1 | 5 | 1 | post_case_cdp_unrecovered | False | True | 42380/[40840]/44728/35408 |
| 2 | 4 | 1 | post_case_cdp_unrecovered | True | True | 43664/[22540]/23548/35408 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T113515Z | BLOCKED | False | invalid(other:preflight_failed:port_owner_consistent) | None | None | None |
| 2 | 1 | R17ROOTV4-S1-02-20261122T113526Z | UNDECIDABLE | False | invalid(other:inner_timeout_mislabel) | None | None | None |
| 3 | 1 | R17ROOTV4-S1-03-20261122T113710Z | UNDECIDABLE | False | invalid(other:inner_timeout_mislabel) | None | None | None |
| 4 | 1 | R17ROOTV4-S1-04-20261122T113813Z | PASS | True |  | 673.1 | 0.0 | 10 |
| 5 | 1 | R17ROOTV4-S1-05-20261122T113955Z | UNDECIDABLE | False | invalid(other:inner_timeout_mislabel) | None | None | None |
| 6 | 2 | R17ROOTV4-S2-01-20261122T114235Z | PASS | True |  | 601.8 | 0.0 | 10 |
| 7 | 2 | R17ROOTV4-S2-02-20261122T114326Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 2 |
| 8 | 2 | R17ROOTV4-S2-03-20261122T114551Z | UNDECIDABLE | False | invalid(other:inner_timeout_mislabel) | None | None | None |
| 9 | 2 | R17ROOTV4-S2-04-20261122T114657Z | UNDECIDABLE | False | invalid(other:inner_timeout_mislabel) | None | None | None |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

