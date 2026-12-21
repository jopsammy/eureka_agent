# P5 same-stack child-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `FAIL`** — valid_n=21 >= 21 but p50=209.8ms / p95=2049.1ms (bar 300.0ms)

Instance `dev-70` (same offset-70 stack). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md`, recipe `r17add_dtotal_child_stop_n21` 1.0.0, approval ref `R17-RERUN-V4-N21`.

## Scope (CONTRACT_V4 §1/§3)

- P5-ss = child-stop on the SAME stack: `stop_pilot_r17.py --mode child-stop --leaf-ping-n 25`.
- target = busy CHILD session; oracle = that child's terminal + DOM flip.
- Root-stop samples are excluded by construction; `excluded_root_stop_n` is reported. R17 vs P5 is a scope comparison, never an equality.

## Method

- Segmented controlled restart of the dev-70 OWN stack only (recorded PID / own tree). Never kills by name/port; never touches shared kernel 4096/23336, shared bridge 8770, HSG 8779, Cherry 23333, dev-77.
- Pre-case CDP gate = `/json/version` twice consecutively (5s timeout, 2s interval, <=60s). Post-case = ONE read + bounded 45s recovery.
- One HTTP `/json/list` seeds the WS page cache per segment; the case itself uses the WS-only bypass. Cache path is this run's `cdp_page_cache.json`.
- Four-step real pointer (select -> terminate -> modal -> confirm) is entirely inside `stop_pilot_r17.py` via `rp.real_click`; no DOM click enters the KPI.
- Target terminal count is read from the kernel truth DB (read-only), mapping cherry -> agent_session_id via `userData-70/Data/agents.db`.

## Criteria (frozen, CONTRACT_V4 §5)

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and target_terminal_count==1 and D_total is not None and identity_ms<=2 (CONTRACT_V4 §5; max_node>=10 NOT required for child-stop)
```

Identity semantics: `identity_ms` is cross-process `|D_total-(A_main+B_render)|` when those fields exist; otherwise it is the instrument-consistency value `|D_total-(t_ui-t_stop)|` labelled `identity_scope=instrument_consistency`. It is NOT claimed as a cross-process identity. Missing identity => invalid (`other:identity_missing`).

Thresholds: `valid_n>=21` and p50/p95 < 300ms (P5 same target only). Root-stop has no <300ms gate and its samples never enter this distribution.

Invalid classes: `invalid(pointer_not_real)` / `invalid(identity_exceeded)` / `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / `invalid(cdp_unstable)` / `invalid(gate_not_reached)` / `invalid(other:<raw>)`.

## Results

- attempts: **23**; segments: **4**; valid_n: **21**; excluded_root_stop_n: **0**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(other:tree_short_model)": 1, "invalid(pointer_not_real)": 1}`
- invalid_raw_by_reason: `{"tree_short_model": 1, "pointer_step_action:pointer_trusted_evidence_missing": 1}`
- D_total (ms, valid child only, nearest-rank): n=21 p50=209.8 p95=2049.1 min=180.2 max=2814.1 mean=430.2
- threshold: p50<300.0ms=True / p95<300.0ms=False (evaluable=True)
- identity_ms (valid only): n=21 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=57.1MB; avail min=7332.7MB (start 7716.4MB)
- total wall: 1588.2s / 3600s budget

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
 "child_p50_bar_ms": 300.0,
 "child_p95_bar_ms": 300.0,
 "on_stall_or_timeout": "invalid sample (invalid(other:adapter_timeout) or cdp_unstable); run-level folded into UNDECIDABLE, never a fifth value",
 "blind_retry": "forbidden; recovery is bounded and a segment restart is controlled"
}
```

## Four-value merge (frozen, no fifth value)

| value | condition |
|---|---|
| `PASS` | valid_n>=21 and p50/p95<300ms |
| `FAIL` | valid_n>=21 with p50 or p95>=300ms, or instrument-established product anomaly |
| `BLOCKED` | precondition/resource/restart/cache/persistent CDP failure |
| `UNDECIDABLE` | valid_n<21 with budget exhausted; STALL/TIMEOUT folded here |

`STALL` / `TIMEOUT` are process states: they become an invalid sample (`invalid(other:adapter_timeout)` or `invalid(cdp_unstable)`) and are folded into the four values at run level. Adapter `rc` is diagnostic only, never a product conclusion.

## Segments

| seg | cases | valid | stop_reason | restart | readiness | pids(e/v/k/b) |
|---|---|---|---|---|---|---|
| 1 | 6 | 6 | segment_cap | False | True | 41308/[44256]/300/31168 |
| 2 | 6 | 6 | segment_cap | True | True | 22300/[22828]/300/31168 |
| 3 | 6 | 5 | segment_cap | True | True | 41528/[52240]/300/31168 |
| 4 | 5 | 4 | target_met | True | True | 47260/[37172]/300/31168 |

## Case table

| # | seg | case_id | verdict | valid | class | target_term | D_total(ms) | id(ms) |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | P5SSV4-S1-01-20261123T202218Z | PASS | True |  | 1 | 189.2 | 0.0 |
| 2 | 1 | P5SSV4-S1-02-20261123T202333Z | PASS | True |  | 1 | 193.6 | 0.0 |
| 3 | 1 | P5SSV4-S1-03-20261123T202432Z | PASS | True |  | 1 | 180.2 | 0.0 |
| 4 | 1 | P5SSV4-S1-04-20261123T202532Z | PASS | True |  | 1 | 184.4 | 0.0 |
| 5 | 1 | P5SSV4-S1-05-20261123T202647Z | PASS | True |  | 1 | 185.7 | 0.0 |
| 6 | 1 | P5SSV4-S1-06-20261123T202746Z | PASS | True |  | 1 | 184.7 | 0.0 |
| 7 | 2 | P5SSV4-S2-01-20261123T202939Z | PASS | True |  | 1 | 203.8 | 0.0 |
| 8 | 2 | P5SSV4-S2-02-20261123T203040Z | PASS | True |  | 1 | 198.7 | 0.0 |
| 9 | 2 | P5SSV4-S2-03-20261123T203139Z | PASS | True |  | 1 | 180.8 | 0.0 |
| 10 | 2 | P5SSV4-S2-04-20261123T203239Z | PASS | True |  | 1 | 215.4 | 0.0 |
| 11 | 2 | P5SSV4-S2-05-20261123T203339Z | PASS | True |  | 1 | 262.1 | 0.0 |
| 12 | 2 | P5SSV4-S2-06-20261123T203440Z | PASS | True |  | 1 | 275.2 | 0.0 |
| 13 | 3 | P5SSV4-S3-01-20261123T203631Z | PASS | True |  | 1 | 209.8 | 0.0 |
| 14 | 3 | P5SSV4-S3-02-20261123T203731Z | PASS | True |  | 1 | 194.5 | 0.0 |
| 15 | 3 | P5SSV4-S3-03-20261123T203838Z | PASS | True |  | 1 | 392.3 | 0.0 |
| 16 | 3 | P5SSV4-S3-04-20261123T203939Z | PASS | True |  | 1 | 2049.1 | 0.0 |
| 17 | 3 | P5SSV4-S3-05-20261123T204041Z | UNDECIDABLE | False | invalid(other:tree_short_model) | None | None | None |
| 18 | 3 | P5SSV4-S3-06-20261123T204124Z | PASS | True |  | 1 | 213.5 | 0.0 |
| 19 | 4 | P5SSV4-S4-01-20261123T204325Z | PASS | True |  | 1 | 225.6 | 0.0 |
| 20 | 4 | P5SSV4-S4-02-20261123T204425Z | PASS | True |  | 1 | 270.3 | 0.0 |
| 21 | 4 | P5SSV4-S4-03-20261123T204526Z | UNDECIDABLE | False | invalid(pointer_not_real) | 1 | None | None |
| 22 | 4 | P5SSV4-S4-04-20261123T204638Z | PASS | True |  | 1 | 2814.1 | 0.0 |
| 23 | 4 | P5SSV4-S4-05-20261123T204739Z | PASS | True |  | 1 | 211.3 | 0.0 |

## Residuals / boundary

- Only P5 same-stack child-stop. Root-stop is a different scope; no equality and no cross-target regression claim (CONTRACT_V4 §3/§4).
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg child-stop --script-arg --leaf-ping-n --script-arg 25 --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

