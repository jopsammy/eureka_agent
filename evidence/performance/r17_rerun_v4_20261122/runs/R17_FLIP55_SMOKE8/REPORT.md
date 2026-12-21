# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — budget exhausted: valid_n=4 < 21 (attempts=8/8, segments=2/2, wall=515s/3600s)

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

- attempts: **8**; segments: **2**; valid_n: **4**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:tree_short_model)": 1, "invalid(other:preflight_failed:bridge_healthy)": 1, "invalid(natural_completion)": 2}`
- invalid_raw_by_reason: `{"tree_short_model": 1, "preflight_failed:bridge_healthy": 1, "natural_completion": 2}`
- natural_completion bucket (not KPI, not flip gap): **2** `["R17ROOTV4-S1-06-20261122T201953Z", "R17ROOTV4-S2-01-20261122T202204Z"]`
- D_total (ms, valid only, nearest-rank): n=4 p50=874.7 p95=1118.0 min=816.1 max=1118.0 mean=936.3
- identity_ms (valid only): n=4 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- flip window (leaf FLIP55): [55.0] s; flip_wait_ms(dist, all attempts): n=6 p50=95.8 p95=613.6 max=613.6 mean=325.2
- flip_late_rescued (41s<t<=55s): **0** `[]`; early-exit reasons: `{"none": 8}`
- dom_succeeded_vs_interrupted (not a stop): **0** `[]`; tree_short: **1** (rate 0.125)
- mean per-case seconds (instrument wall, all attempts): 50.3 (n=8)
- resources (own): RSS peak=56.8MB; avail min=6706.5MB (start 7066.1MB)
- total wall: 515.5s / 3600s budget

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
| 1 | 6 | 3 | segment_cap | False | True | 31888/[23876]/14932/51804 |
| 2 | 2 | 1 | attempts_budget | True | True | 3908/[50488]/14932/51804 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node | flip_wait(ms) | late_rescued | dom_succ_vs_int |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T201545Z | PASS | True |  | 936.5 | 0.0 | 10 | 95.8 | False | False |
| 2 | 1 | R17ROOTV4-S1-02-20261122T201635Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | 9 | None | None | None |
| 3 | 1 | R17ROOTV4-S1-03-20261122T201803Z | PASS | True |  | 816.1 | 0.0 | 11 | 20.8 | False | False |
| 4 | 1 | R17ROOTV4-S1-04-20261122T201853Z | BLOCKED | False | invalid(other:preflight_failed:bridge_healthy) | None | None | None | None | None | None |
| 5 | 1 | R17ROOTV4-S1-05-20261122T201904Z | PASS | True |  | 1118.0 | 0.0 | 10 | 536.1 | False | False |
| 6 | 1 | R17ROOTV4-S1-06-20261122T201953Z | PASS | False | invalid(natural_completion) | 946.1 | 0.0 | 10 | 613.6 | False | False |
| 7 | 2 | R17ROOTV4-S2-01-20261122T202204Z | PASS | False | invalid(natural_completion) | 1400.7 | 0.0 | 11 | 606.8 | False | False |
| 8 | 2 | R17ROOTV4-S2-02-20261122T202326Z | PASS | True |  | 874.7 | 0.0 | 11 | 78.0 | False | False |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

