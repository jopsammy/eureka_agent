# P5 same-stack child-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

**Verdict: `BLOCKED(real_pointer_regression)`** — 3 consecutive same-cause pointer-step invalids (pointer_step_select:hit_not_in_anchor)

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

- attempts: **9**; segments: **2**; valid_n: **6**; excluded_root_stop_n: **0**; cache_fail_n: 0; cdp_dead_segments_consecutive: 0
- invalid_by_class: `{"invalid(pointer_not_real)": 3}`
- invalid_raw_by_reason: `{"pointer_step_select:hit_not_in_anchor": 3}`
- D_total (ms, valid child only, nearest-rank): n=6 p50=174.7 p95=201.7 min=126.3 max=201.7 mean=166.9
- threshold: p50<300.0ms=True / p95<300.0ms=True (evaluable=False)
- identity_ms (valid only): n=6 p50=0.0 max=0.0; scope(s)=["instrument_consistency(t_ui-t_stop)"]
- resources (own): RSS peak=54.7MB; avail min=6685.5MB (start 6850.8MB)
- total wall: 667.9s / 3600s budget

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
| 1 | 6 | 6 | segment_cap | False | True | 43684/[50432]/5144/50088 |
| 2 | 3 | 0 | pointer_regression | True | True | 50780/[19368]/5144/50088 |

## Case table

| # | seg | case_id | verdict | valid | class | target_term | D_total(ms) | id(ms) |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | P5SSV4-S1-01-20261123T221314Z | PASS | True |  | 1 | 174.7 | 0.0 |
| 2 | 1 | P5SSV4-S1-02-20261123T221428Z | PASS | True |  | 1 | 135.4 | 0.0 |
| 3 | 1 | P5SSV4-S1-03-20261123T221525Z | PASS | True |  | 1 | 126.3 | 0.0 |
| 4 | 1 | P5SSV4-S1-04-20261123T221639Z | PASS | True |  | 1 | 201.7 | 0.0 |
| 5 | 1 | P5SSV4-S1-05-20261123T221738Z | PASS | True |  | 1 | 186.2 | 0.0 |
| 6 | 1 | P5SSV4-S1-06-20261123T221852Z | PASS | True |  | 1 | 177.0 | 0.0 |
| 7 | 2 | P5SSV4-S2-01-20261123T222057Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |
| 8 | 2 | P5SSV4-S2-02-20261123T222204Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |
| 9 | 2 | P5SSV4-S2-03-20261123T222312Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |

## Residuals / boundary

- Only P5 same-stack child-stop. Root-stop is a different scope; no equality and no cross-target regression claim (CONTRACT_V4 §3/§4).
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg child-stop --script-arg --leaf-ping-n --script-arg 25 --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

