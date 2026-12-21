# R17 root-stop n=21 sampling (R17-RERUN-V3 · WP-3 continuation, segmented run C)

**Verdict: `BLOCKED(instance_cdp_unstable)`** — segmented controlled restart falsified: 3/3 completed segments yielded 0 valid samples (11 attempts); the DevTools-HTTP wedge returns within the first case of every segment (readiness passes, then /json/version times out). Renderer CPU stayed ~17-53% with no sampling load; post-batch /json/version 1/10. Instance condition, not a criteria failure; further restarts are blind repetition.

Instance `dev-70` (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md`, recipe `r17add_ui_normal_stop` 1.0.0. Each case: case 120 / whole 300 / step 30 / stall 30, `--approved-overrun` `--approval-ref R17-RERUN-V3-WP3c-n21`.

## Method

- Segmented controlled restart + cumulative append-only samples (`runs/R17_ROOT_N21C/samples.jsonl`, each with `segment`).
- Per segment: at most 7 cases, or early end on 3 consecutive pre-case CDP gate failures / a post-case CDP read unrecovered within 45s; then a controlled restart of the dev-70 own stack.
- Global caps (code-level): segments 8, attempts 60, wall 4500s.
- Restart (restricted authorization, dev-70 own stack only, recorded PID / own tree): `start_dev.py --stop --json` -> instance ports FREE -> kernel/bridge ensure only if unhealthy (recorded-PID guards, data not deleted) -> `launch_dev70_r17.py --arm clean` -> readiness. Never touches shared kernel 23336 / shared bridge 8770 / HSG 8779 / Cherry 23333 / dev-77 / dev-59.
- Pre-case CDP gate: `/json/version` 5s timeout, 2s interval, 2 consecutive OK, max 60s. Post-case: one read, `sleep(5)`, bounded 45s recovery wait. One per-case CDP retry into `<case>/retry1/`.
- Root-stop action = composer pause (`svg.lucide-circle-pause`) via CDP trusted pointer; no `element.click()` on the KPI path.

## Criteria (frozen before judging)

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and terminal_count==1 and D_total is not None and max_node>=10
```

No `<300ms` threshold (root-stop reports the D_total distribution only). Invalid classes: `invalid(wall_artifact)` / `invalid(dom_flip_missing)` / `invalid(cdp_unstable)` / `invalid(gate_not_reached)` / `invalid(other:<raw>)`.

Four values: valid_n>=21 -> PASS; valid_n<21 with budget exhausted -> UNDECIDABLE(insufficient_valid_samples); precondition/resource/restart failure -> BLOCKED. The adapter rc is never used.

## Results

- attempts: **11**; segments: **3**; valid_n: **0**
- invalid_by_reason (classified): `{"invalid(cdp_unstable)": 9, "invalid(wall_artifact)": 2}`
- invalid_raw_by_reason: `{"cdp_not_ready_pre_case": 3, "RuntimeError:cdp_unreachable: timed out": 6, "probe_total_wall_exceeded_100.0s": 2}`
- attempts: cases_retried=6, retry_successes=0, retry_still_failed=6
- D_total (ms, valid only, nearest-rank): n=0 p50=None p95=None min=None max=None mean=None
- resources (own process): RSS peak=43.5MB; system avail min=8050.0MB (start 8634.9MB)
- total wall: 1038.6s / 4500s budget

## Segments (restart facts + readiness)

| seg | cases | valid | stop_reason | restart_used | restart wall(s) | readiness_ok | electron/vite/kernel/bridge pids |
|---|---|---|---|---|---|---|---|
| 1 | 3 | 0 | pre_gate_x3 | True | 48.0 | True | 33960/[41368]/33796/26704 |
| 2 | 7 | 0 | segment_cap | True | 49.7 | True | 30800/[32728]/33796/26704 |
| 3 | 1 | 0 | post_case_unrecovered | True | 48.5 | True | 23756/[45484]/33796/26704 |

### Restart evidence per segment

- **seg 1**: trigger=`segment_start`, restart_used=True, evidence=`D:\eureka_agent\test_reports\r17_rerun_v3_20261122\runs\R17_ROOT_N21C\_segments\seg-01\restart.json`, stop_verdict={"action": "stop", "status": "stopped", "tag": "dev-70", "ports_released": true, "killed": [["start_dev child", 11748], ["dev(owned)", 10288]]}, launch_verdict={"rc": 0, "value": null, "dev_pid": null, "post_ports": null}
- **seg 2**: trigger=`wedge:pre_gate_x3`, restart_used=True, evidence=`D:\eureka_agent\test_reports\r17_rerun_v3_20261122\runs\R17_ROOT_N21C\_segments\seg-02\restart.json`, stop_verdict={"action": "stop", "status": "stopped", "tag": "dev-70", "ports_released": true, "killed": [["start_dev child", 25256], ["dev(owned)", 41368]]}, launch_verdict={"rc": 0, "value": null, "dev_pid": null, "post_ports": null}
- **seg 3**: trigger=`segment_boundary:segment_cap`, restart_used=True, evidence=`D:\eureka_agent\test_reports\r17_rerun_v3_20261122\runs\R17_ROOT_N21C\_segments\seg-03\restart.json`, stop_verdict={"action": "stop", "status": "stopped", "tag": "dev-70", "ports_released": true, "killed": [["start_dev child", 28744], ["dev(owned)", 32728]]}, launch_verdict={"rc": 0, "value": null, "dev_pid": null, "post_ports": null}

## Case table

| # | segment | case_id | verdict | valid | class | attempts | D_total(ms) | max_node | wall(s) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | R17ROOT-S1-01-20261122T054119Z | None | False |  | 0 | None | None | None |
| 2 | 1 | R17ROOT-S1-02-20261122T054207Z | None | False |  | 0 | None | None | None |
| 3 | 1 | R17ROOT-S1-03-20261122T054308Z | None | False |  | 0 | None | None | None |
| 4 | 2 | R17ROOT-S2-01-20261122T054506Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 8.362 |
| 5 | 2 | R17ROOT-S2-02-20261122T054620Z | UNDECIDABLE | False | invalid(wall_artifact) | 0 | None | None | 21.108 |
| 6 | 2 | R17ROOT-S2-03-20261122T054708Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 8.278 |
| 7 | 2 | R17ROOT-S2-04-20261122T054825Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 8.161 |
| 8 | 2 | R17ROOT-S2-05-20261122T054910Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 8.124 |
| 9 | 2 | R17ROOT-S2-06-20261122T054953Z | UNDECIDABLE | False | invalid(wall_artifact) | 0 | None | None | 10.553 |
| 10 | 2 | R17ROOT-S2-07-20261122T055025Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 8.13 |
| 11 | 3 | R17ROOT-S3-01-20261122T055210Z | UNDECIDABLE | False | invalid(cdp_unstable) | 1 | None | None | 9.007 |

## Residuals / notes

- Root-stop != P5 child-stop (different target/click/oracle); not a child-stop baseline.
- No F701-a claim; no global-closure claim; no human-live-test claim. Independent recompute belongs to WP-5.
- `wall_artifact` = the instrument's `probe_total_wall_exceeded_100.0s` label on a case whose real wall is far below 100s; the actual wall is in the case row and `samples.jsonl`.
- `dom_flip_missing` = terminal.count==1 and full pointer evidence, but no DOM flip observed: observation gap, not a product red.
- Kernel/bridge data is never deleted; only the dev-70 own processes are restarted through recorded-PID / own-tree guards.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V3-WP3c-n21
```

Distribution recompute: nearest-rank on the valid D_total values in `samples.jsonl` (rank = ceil(p*n), 1-indexed).


---

## Early stop (group gate): `BLOCKED(instance_cdp_unstable)`

The segmented controlled restart did **not** restore a usable CDP endpoint on this instance state. The batch was stopped after **3 completed segments** (11 committed attempts, **0 valid**) instead of burning the remaining segment budget on a falsified hypothesis (rules §4.16: stop and report; no blind retry).

| measurement | value |
|---|---|
| completed segments | 3 (seg1 `pre_gate_x3` 3 cases; seg2 `segment_cap` 7 cases; seg3 `post_case_unrecovered` 1 case) |
| valid / attempts | **0 / 11** |
| invalid classes | `invalid(cdp_unstable)` **9**, `invalid(wall_artifact)` **2** (the 3 pre-gate samples carry `invalid_class=null` in the raw line — an early-run field defect; aggregation classifies them as `invalid(cdp_unstable)` via the documented fallback) |
| controlled restarts | 1 validation (`--restart-only`) + 4 segment starts (seg-04 restart completed; 0 cases committed) |
| readiness | PASS on every segment (CDP `/json/version` 2x OK) |
| first-case failure delay | <=48s after readiness (seg1) |
| renderer load (no sampling) | two renderers ~48-53% and ~25-43% CPU |
| post-batch idle CDP | `/json/version` **1/10** (≈5.0s timeouts) |
| own process resources | RSS peak 43.5MB; avail min 8050MB |
| total wall | 1039s / 4500s budget |

### Restart facts (every restart used the restricted dev-70 own-stack path)

- Path: `start_dev.py --stop --json` -> instance ports FREE -> kernel/bridge recorded-PID guards -> `launch_dev70_r17.py --arm clean` -> readiness (runtime_ports / kernel ready / bridge up->23342 / session 200 / CDP owner==dev pid / `/json/version` 2x / avail>=6144).
- Kernel/bridge launchers deemed the dedicated infra healthy and reused it (pids did not change: kernel 33796 / bridge 26704); the dev (electron/vite) restarted each segment.
- Evidence per restart: `_segments/restart_selftest_*/restart.json` and `_segments/seg-01..04/restart.json` (plus stop/launch stdout/stderr).

### Why this is not a criteria or harness failure

- Classification and the extractor were red-first self-checked in this batch (`invalid(wall_artifact)`, `invalid(dom_flip_missing)`, `invalid(cdp_unstable)`, `invalid(gate_not_reached)`, `invalid(other:*)`; P0 `s1r8/s2r1/s3r1` valid, `s1r5` invalid).
- The pre-case gate is proven able to go red (closed-port test) and is satisfied only by two live `/json/version` successes.
- Every adapter call used the F40 entry + `--mdlt-gate hard` + the registered manifest; the adapter rc is never used as the four-value.
- `invalid(wall_artifact)` keeps the raw instrument label and records the real wall (11.6s).

### Probe-level attribution (anomaly candidate, not a conclusion)

With the driver dead and the dev left running, `/json/version` was **1/10 OK** while kernel `/healthz` and `/session` and the bridge `kernelChannel=up` stayed healthy, and two renderers remained busy (17-23% CPU / 557MB at that moment). The wedge is therefore specific to the DevTools HTTP handler. A restart clears it only momentarily now (unlike run B's 12 clean cases), which points to the accumulated app/session state as a candidate trigger; **no root cause is claimed**.

### Requested group decision

1. Product-side fix of the DevTools-HTTP stall under accumulated state, then a clean re-run; or
2. A clean-room instance with a **fresh userData profile** — this needs explicit human authorization because it sidelines the accumulated history; the old profile must be **archived, never deleted**.

No F701-a claim; no global-closure claim; independent recompute belongs to WP-5.


### Post-case CDP health + attempts (from cdp_health.jsonl / samples.jsonl)

| metric | value |
|---|---|
| per-case retries | attempted=6, success=0, still failed=6 |
| post-case first read | OK=1, FAIL=10 (unrecovered after 45s=1) |
| post-case first-read latency (ms) | {"n": 8, "p50": 5015.3, "p95": 5038.7, "max": 5038.7, "min": 2802.1, "mean": 4744.7} |
| post-case recovery (ms) | {"n": 6, "p50": 10050.7, "p95": 40070.8, "max": 40070.8, "min": 4518.9, "mean": 15668.5} |

### Read-only discipline verification (post-batch owner snapshot)

dev-70 own: vite 10128 / cdp 15008 / api 15008 / bridge 26704 / kernel 33796. HSG 8779=37800, Cherry 23333=28632, dev-77 (9410=34184, 5250=17304, 8788=29824, 23349=37760) unchanged vs env/10_restart_before.json; shared 23336/8770 not listening; kernel/bridge data not deleted. Snapshot: env_blocker_postbatch.json.

