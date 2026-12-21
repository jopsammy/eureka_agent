# R17 root-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

## 复算裁定（R17-RERUN-V4 / 器械分类器修复后复算）

- 原始 verdict（保留原文，见下方）：`FAIL` — instrument-established product anomaly in 1 case(s)
- 复算 verdict：`UNDECIDABLE(insufficient_valid_samples)` — budget exhausted: valid_n=7 < 21 (attempts=39/60, segments=8/8, wall=3127.0s/3600s, stop_reason=None)
- 原因：分类器缺陷 —— `_harness/v4_common.py:448 product_anomaly()` 对 root 臂只判 `terminal_count != 1`，不校验 `verdict` / 器械自检，导致 `verdict=UNDECIDABLE`、`selfcheck.ok=false`、`terminal_count=0` 的样本 （R17ROOTV4-S2-02-20261122T070808Z）被误标为 product anomaly，使 run 级 verdict 变为 `FAIL`。
- 复算依据：`CONTRACT_V4 §6`（FAIL 需器械自检成立且样本量足够判）；valid_n=7<21 且预算耗尽 → `UNDECIDABLE(insufficient_valid_samples)`。
- 留痕：`SUMMARY.recomputed.json`（完整复算）/ `SUMMARY.json` 新增 `recomputed_verdict` 字段（原 `verdict` 未改）/ `CLASSIFIER_FIX.md`。

**Verdict: `FAIL`** — instrument-established product anomaly in 1 case(s)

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

- attempts: **39**; segments: **8**; valid_n: **7**; cache_fail_n: 0; cdp_dead_segments_consecutive: 1
- invalid_by_class: `{"invalid(dom_flip_missing)": 9, "invalid(gate_not_reached)": 14, "invalid(other:preflight_failed:bridge_healthy)": 1, "invalid(other:preflight_failed:kernel_api_200)": 1, "invalid(other:selfcheck_failed)": 1, "invalid(wall_artifact)": 4, "invalid(other:probe_total_wall_exceeded_100.0s)": 2}`
- invalid_raw_by_reason: `{"no_terminal_dom_flip_observed": 9, "invalid(root_idle_before_gate)": 13, "preflight_failed:bridge_healthy": 1, "preflight_failed:kernel_api_200": 1, "selfcheck_failed": 1, "gate_not_reached_while_busy": 1, "probe_total_wall_exceeded_100.0s": 6}`
- D_total (ms, valid only, nearest-rank): n=7 p50=763.4 p95=845.9 min=679.6 max=845.9 mean=762.5
- identity_ms (valid only): n=7 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=57.1MB; avail min=7832.2MB (start 11018.9MB)
- total wall: 3127.0s / 3600s budget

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
| 1 | 6 | 0 | segment_cap | False | True | 31192/[25004]/44280/25888 |
| 2 | 6 | 3 | segment_cap | True | True | 34476/[46764]/23756/25888 |
| 3 | 6 | 1 | segment_cap | True | True | 42724/[27676]/24956/25888 |
| 4 | 6 | 0 | segment_cap | True | True | 31204/[36844]/10776/25888 |
| 5 | 6 | 1 | segment_cap | True | True | 32708/[27320]/44920/25888 |
| 6 | 2 | 1 | post_case_cdp_unrecovered | True | True | 29532/[34616]/33268/25888 |
| 7 | 6 | 1 | segment_cap | True | True | 11936/[38456]/44832/25888 |
| 8 | 1 | 0 | post_case_cdp_unrecovered | True | True | 44896/[10308]/43948/25888 |

## Case table

| # | seg | case_id | verdict | valid | class | D_total(ms) | id(ms) | max_node |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOTV4-S1-01-20261122T070233Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 2 | 1 | R17ROOTV4-S1-02-20261122T070332Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 5 |
| 3 | 1 | R17ROOTV4-S1-03-20261122T070434Z | BLOCKED | False | invalid(other:preflight_failed:bridge_healthy) | None | None | None |
| 4 | 1 | R17ROOTV4-S1-04-20261122T070444Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 4 |
| 5 | 1 | R17ROOTV4-S1-05-20261122T070541Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 1 |
| 6 | 1 | R17ROOTV4-S1-06-20261122T070613Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200) | None | None | None |
| 7 | 2 | R17ROOTV4-S2-01-20261122T070718Z | PASS | True |  | 815.2 | 0.0 | 10 |
| 8 | 2 | R17ROOTV4-S2-02-20261122T070808Z | UNDECIDABLE | False | invalid(other:selfcheck_failed) | None | None | 10 |
| 9 | 2 | R17ROOTV4-S2-03-20261122T070927Z | PASS | True |  | 818.6 | 0.0 | 10 |
| 10 | 2 | R17ROOTV4-S2-04-20261122T071020Z | PASS | True |  | 688.1 | 0.0 | 10 |
| 11 | 2 | R17ROOTV4-S2-05-20261122T071112Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 7 |
| 12 | 2 | R17ROOTV4-S2-06-20261122T071210Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 13 |
| 13 | 3 | R17ROOTV4-S3-01-20261122T071430Z | PASS | True |  | 763.4 | 0.0 | 10 |
| 14 | 3 | R17ROOTV4-S3-02-20261122T071523Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 1 |
| 15 | 3 | R17ROOTV4-S3-03-20261122T071636Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 16 | 3 | R17ROOTV4-S3-04-20261122T071742Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 8 |
| 17 | 3 | R17ROOTV4-S3-05-20261122T071912Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 8 |
| 18 | 3 | R17ROOTV4-S3-06-20261122T072105Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 2 |
| 19 | 4 | R17ROOTV4-S4-01-20261122T072308Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 2 |
| 20 | 4 | R17ROOTV4-S4-02-20261122T072424Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 8 |
| 21 | 4 | R17ROOTV4-S4-03-20261122T072536Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 4 |
| 22 | 4 | R17ROOTV4-S4-04-20261122T072714Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 23 | 4 | R17ROOTV4-S4-05-20261122T072857Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 1 |
| 24 | 4 | R17ROOTV4-S4-06-20261122T073007Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 1 |
| 25 | 5 | R17ROOTV4-S5-01-20261122T073144Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 26 | 5 | R17ROOTV4-S5-02-20261122T073244Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | 1 |
| 27 | 5 | R17ROOTV4-S5-03-20261122T073441Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 28 | 5 | R17ROOTV4-S5-04-20261122T073544Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 29 | 5 | R17ROOTV4-S5-05-20261122T073626Z | PASS | True |  | 845.9 | 0.0 | 12 |
| 30 | 5 | R17ROOTV4-S5-06-20261122T073726Z | UNDECIDABLE | False | invalid(other:probe_total_wall_exceeded_100.0s) | None | None | None |
| 31 | 6 | R17ROOTV4-S6-01-20261122T074028Z | PASS | True |  | 726.6 | 0.0 | 10 |
| 32 | 6 | R17ROOTV4-S6-02-20261122T074119Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 33 | 7 | R17ROOTV4-S7-01-20261122T074354Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 34 | 7 | R17ROOTV4-S7-02-20261122T074457Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 35 | 7 | R17ROOTV4-S7-03-20261122T074607Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |
| 36 | 7 | R17ROOTV4-S7-04-20261122T074752Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 37 | 7 | R17ROOTV4-S7-05-20261122T074845Z | PASS | True |  | 679.6 | 0.0 | 10 |
| 38 | 7 | R17ROOTV4-S7-06-20261122T074940Z | UNDECIDABLE | False | invalid(other:probe_total_wall_exceeded_100.0s) | None | None | None |
| 39 | 8 | R17ROOTV4-S8-01-20261122T075241Z | UNDECIDABLE | False | invalid(dom_flip_missing) | None | None | 10 |

## Residuals / boundary

- Root-stop != P5 child-stop; not a child-stop baseline, and root-stop samples never enter the P5 denominator (CONTRACT_V4 §3).
- Only reports the D_total distribution; no `<300ms` gate for root-stop.
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

