# P5 same-stack child-stop n>=21 sampling (R17-RERUN-V4 / leaf N runner)

## 复算裁定（R17-RERUN-V4 / 器械分类器修复后复算）

- 原始 verdict（保留原文，见下方）：`UNDECIDABLE(insufficient_valid_samples)` — wall reserve exhausted before a controlled restart
- 复算 verdict：`UNDECIDABLE(insufficient_valid_samples)` — global_stop carried from SUMMARY.stop (reason=wall_budget)
- 原因：分类器缺陷 —— `_harness/v4_common.py:448 product_anomaly()` 对 root 臂只判 `terminal_count != 1`，不校验 `verdict` / 器械自检，导致 `verdict=UNDECIDABLE`、`selfcheck.ok=false`、`terminal_count=0` 的样本 （（无））被误标为 product anomaly，使 run 级 verdict 变为 `FAIL`。
- 复算依据：`CONTRACT_V4 §6`（FAIL 需器械自检成立且样本量足够判）；valid_n=0<21 且预算耗尽 → `UNDECIDABLE(insufficient_valid_samples)`。
- 留痕：`SUMMARY.recomputed.json`（完整复算）/ `SUMMARY.json` 新增 `recomputed_verdict` 字段（原 `verdict` 未改）/ `CLASSIFIER_FIX.md`。

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — wall reserve exhausted before a controlled restart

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

- attempts: **34**; segments: **8**; valid_n: **0**; excluded_root_stop_n: **0**; cache_fail_n: 0; cdp_dead_segments_consecutive: 2
- invalid_by_class: `{"invalid(gate_not_reached)": 22, "invalid(wall_artifact)": 3, "invalid(other:selfcheck_failed)": 3, "invalid(pointer_not_real)": 2, "invalid(cdp_unstable)": 1, "invalid(other:root_not_resolved)": 1, "invalid(other:preflight_failed:kernel_api_200)": 1, "invalid(other:probe_total_wall_exceeded_100.0s)": 1}`
- invalid_raw_by_reason: `{"invalid(root_idle_before_gate)": 15, "probe_total_wall_exceeded_100.0s": 4, "selfcheck_failed": 3, "gate_not_reached_while_busy": 7, "pointer_step_select:hit_not_in_anchor": 2, "cdp_not_ready_pre_case": 1, "root_not_resolved": 1, "preflight_failed:kernel_api_200": 1}`
- D_total (ms, valid child only, nearest-rank): n=0 p50=None p95=None min=None max=None mean=None
- threshold: p50<300.0ms=False / p95<300.0ms=False (evaluable=False)
- identity_ms (valid only): n=0 p50=None max=None; scope(s)=[]
- resources (own): RSS peak=56.7MB; avail min=7706.5MB (start 8012.4MB)
- total wall: 3372.5s / 3600s budget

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
| 1 | 6 | 0 | segment_cap | False | True | 44896/[10308]/43112/25888 |
| 2 | 6 | 0 | segment_cap | True | True | 39452/[43024]/34212/25888 |
| 3 | 2 | 0 | post_case_cdp_unrecovered | True | True | 43200/[43340]/32588/25888 |
| 4 | 2 | 0 | pre_case_cdp_unrecovered | True | True | 42716/[29356]/32588/25888 |
| 5 | 6 | 0 | segment_cap | True | True | 47064/[38852]/25216/25888 |
| 6 | 6 | 0 | segment_cap | True | True | 43124/[43208]/22068/25888 |
| 7 | 6 | 0 | segment_cap | True | True | 42516/[24584]/42924/25888 |
| 8 | 0 | 0 | wall_budget_restart_reserve | None | None | None/None/None/None |

## Case table

| # | seg | case_id | verdict | valid | class | target_term | D_total(ms) | id(ms) |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | P5SSV4-S1-01-20261122T075954Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 2 | 1 | P5SSV4-S1-02-20261122T080049Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 3 | 1 | P5SSV4-S1-03-20261122T080144Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 4 | 1 | P5SSV4-S1-04-20261122T080241Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 5 | 1 | P5SSV4-S1-05-20261122T080336Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 6 | 1 | P5SSV4-S1-06-20261122T080433Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 7 | 2 | P5SSV4-S2-01-20261122T080618Z | UNDECIDABLE | False | invalid(other:selfcheck_failed) | 1 | 204.8 | 0.0 |
| 8 | 2 | P5SSV4-S2-02-20261122T080749Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 9 | 2 | P5SSV4-S2-03-20261122T081002Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 10 | 2 | P5SSV4-S2-04-20261122T081305Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 11 | 2 | P5SSV4-S2-05-20261122T081402Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 12 | 2 | P5SSV4-S2-06-20261122T081523Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 13 | 3 | P5SSV4-S3-01-20261122T081709Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |
| 14 | 3 | P5SSV4-S3-02-20261122T081817Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 15 | 4 | P5SSV4-S4-01-20261122T082145Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 16 | 4 | P5SSV4-S4-02-20261122T082338Z | None | False | invalid(cdp_unstable) | None | None | None |
| 17 | 5 | P5SSV4-S5-01-20261122T082714Z | UNDECIDABLE | False | invalid(other:selfcheck_failed) | 1 | 216.8 | 0.0 |
| 18 | 5 | P5SSV4-S5-02-20261122T082929Z | UNDECIDABLE | False | invalid(other:root_not_resolved) | None | None | None |
| 19 | 5 | P5SSV4-S5-03-20261122T083155Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 20 | 5 | P5SSV4-S5-04-20261122T083251Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 21 | 5 | P5SSV4-S5-05-20261122T083346Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 22 | 5 | P5SSV4-S5-06-20261122T083517Z | BLOCKED | False | invalid(other:preflight_failed:kernel_api_200) | None | None | None |
| 23 | 6 | P5SSV4-S6-01-20261122T083619Z | UNDECIDABLE | False | invalid(pointer_not_real) | 0 | None | None |
| 24 | 6 | P5SSV4-S6-02-20261122T083727Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 25 | 6 | P5SSV4-S6-03-20261122T083941Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 26 | 6 | P5SSV4-S6-04-20261122T084251Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 27 | 6 | P5SSV4-S6-05-20261122T084347Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 28 | 6 | P5SSV4-S6-06-20261122T084524Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 29 | 7 | P5SSV4-S7-01-20261122T084710Z | UNDECIDABLE | False | invalid(other:selfcheck_failed) | 1 | 258.4 | 0.0 |
| 30 | 7 | P5SSV4-S7-02-20261122T084826Z | UNDECIDABLE | False | invalid(other:probe_total_wall_exceeded_100.0s) | None | None | None |
| 31 | 7 | P5SSV4-S7-03-20261122T085028Z | UNDECIDABLE | False | invalid(wall_artifact) | None | None | None |
| 32 | 7 | P5SSV4-S7-04-20261122T085142Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 33 | 7 | P5SSV4-S7-05-20261122T085333Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |
| 34 | 7 | P5SSV4-S7-06-20261122T085429Z | UNDECIDABLE | False | invalid(gate_not_reached) | None | None | None |

## Residuals / boundary

- Only P5 same-stack child-stop. Root-stop is a different scope; no equality and no cross-target regression claim (CONTRACT_V4 §3/§4).
- No product / F701-a / global closure claim. Independent comparison and recompute belong to the comparison leaf.
- Kernel/bridge data is never deleted; shared surfaces untouched.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg child-stop --script-arg --leaf-ping-n --script-arg 25 --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V4-N21
```

