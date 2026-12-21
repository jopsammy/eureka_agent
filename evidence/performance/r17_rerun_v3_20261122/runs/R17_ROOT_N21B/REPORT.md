# R17 root-stop n=21 sampling (R17-RERUN-V3 · WP-3 continuation, run B)

**Verdict: `BLOCKED(cdp_unstable)`** — batch stopped: cdp_unstable

Instance `dev-70` (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342), controlled-restarted by WP-2 before this run (`env/10-13*`: CDP `/json/version` 0/3 before, 3/3 after; new owner electron 16548 / vite 40432 / kernel 33796 / bridge 26704). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md`, recipe `r17add_ui_normal_stop` 1.0.0.

## Method

- Bounded batch: `for i in range(21)`; one adapter case per iteration; run-scoped case dir `runs/R17_ROOT_N21B/<case_id>/`; single CDP retry goes to `<case_id>/retry1/`.
- Per-case adapter subprocess wall `<=330s` (adapter case 120s / whole 300s / step 30s / stall 30s), `CREATE_NO_WINDOW`.
- **Pre-case CDP gate** (`/json/version`, 5s timeout, 2s interval): 2 consecutive OK required, max 60s; failure -> `invalid(cdp_not_ready_pre_case)`; 3 consecutive -> `BLOCKED(cdp_unstable)`.
- **Post-case CDP watch**: one read, `sleep(5)`, and if that read failed a bounded recovery wait `<=45s`.
- **Single per-case CDP retry** when the outer reason contains `cdp_unreachable` / a CDP connection-class error; `attempts` records it and the retry is never hidden.
- Root-stop action = composer pause (`svg.lucide-circle-pause`) via CDP trusted pointer (mouseMoved -> mousePressed -> mouseReleased). No `element.click()` on the KPI path.
- Own RSS and system avail recorded around each case; `avail<6144MB` or own `RSS>1GB` => `BLOCKED(resource)`; batch deadline `17700s`.

## Criteria (frozen before judging)

A case is a valid root-stop sample iff:

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and terminal_count==1 and D_total is not None and max_node>=10
```

`t_stop_from_trusted` = `t_stop is not None and 'pointerdown' in trusted_types`. No `<300ms` threshold is applied (root-stop reports the D_total distribution only; the <300ms bar belongs to the P5 child-stop arm).

Four values: valid_n>=21 -> PASS; valid_n>=21 with an instrument-established product anomaly -> FAIL; valid_n<21 -> UNDECIDABLE(insufficient_valid_samples); precondition/resource/instance unmet -> BLOCKED(<reason>). The adapter rc/status is never used as the four-value.

## Results

- attempted: 20 / 21 (not run: 1)
- valid_n: **7**; invalid_n: 13
- invalid_by_reason: `{"no_terminal_dom_flip_observed": 2, "invalid(root_idle_before_gate)": 4, "RuntimeError:cdp_unreachable: timed out": 1, "probe_total_wall_exceeded_100.0s": 3, "cdp_not_ready_pre_case": 3}`
- attempts: cases_retried=3, retry_successes=0, retry_still_failed=3, retry_skipped_existing_dir=0
- D_total (ms, valid samples only, nearest-rank): n=7 p50=1055.0 p95=1695.7 min=648.3 max=1695.7 mean=1011.8
- pre-case CDP: ready_first_probe=16, gated_waited=1, not_ready_cases=3, max_waited_ms=66105.4; probe latency {"n": 66, "p50": 1188.7, "p95": 5023.2, "max": 5028.1, "min": 1.1, "mean": 2517.8}
- post-case CDP: ok_n=12, fail_n=5, recover_fail_n=1; latency {"n": 17, "p50": 144.7, "p95": 5025.4, "max": 5025.4, "min": 2.1, "mean": 1598.6}; recover_ms {"n": 4, "p50": 13484.0, "p95": 31138.3, "max": 31138.3, "min": 2682.5, "mean": 19397.8}
- resources: own RSS peak=31.4MB; system avail min=8243.4MB (start 10246.4MB)

| # | case_id | verdict | valid | attempts | D_total(ms) | trusted_n | hit.inAnchor | terminal_count | max_node | invalid_reason |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | R17ROOT-01-20261122T045859Z | PASS | True | 0 | 800.0 | 2 | True | 1 | 10 |  |
| 2 | R17ROOT-02-20261122T050000Z | PASS | True | 0 | 648.3 | 2 | True | 1 | 10 |  |
| 3 | R17ROOT-03-20261122T050058Z | PASS | True | 0 | 1078.6 | 2 | True | 1 | 10 |  |
| 4 | R17ROOT-04-20261122T050204Z | PASS | True | 0 | 1055.0 | 2 | True | 1 | 10 |  |
| 5 | R17ROOT-05-20261122T050301Z | PASS | True | 0 | 1107.1 | 2 | True | 1 | 10 |  |
| 6 | R17ROOT-06-20261122T050402Z | UNDECIDABLE | False | 0 | None | 2 | True | 1 | 10 | no_terminal_dom_flip_observed |
| 7 | R17ROOT-07-20261122T050518Z | PASS | True | 0 | 697.8 | 2 | True | 1 | 10 |  |
| 8 | R17ROOT-08-20261122T050618Z | UNDECIDABLE | False | 0 | None | 2 | True | 1 | 10 | no_terminal_dom_flip_observed |
| 9 | R17ROOT-09-20261122T050730Z | UNDECIDABLE | False | 0 | None | 0 | None | None | 9 | invalid(root_idle_before_gate) |
| 10 | R17ROOT-10-20261122T050846Z | UNDECIDABLE | False | 0 | None | 0 | None | None | 8 | invalid(root_idle_before_gate) |
| 11 | R17ROOT-11-20261122T051012Z | PASS | True | 0 | 1695.7 | 2 | True | 1 | 13 |  |
| 12 | R17ROOT-12-20261122T051130Z | UNDECIDABLE | False | 0 | None | 0 | None | None | 5 | invalid(root_idle_before_gate) |
| 13 | R17ROOT-13-20261122T051308Z | UNDECIDABLE | False | 1 | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 14 | R17ROOT-14-20261122T051355Z | UNDECIDABLE | False | 1 | None | 0 | None | None | None | probe_total_wall_exceeded_100.0s |
| 15 | R17ROOT-15-20261122T051540Z | UNDECIDABLE | False | 0 | None | 0 | None | None | 1 | invalid(root_idle_before_gate) |
| 16 | R17ROOT-16-20261122T051637Z | UNDECIDABLE | False | 0 | None | 0 | None | None | None | probe_total_wall_exceeded_100.0s |
| 17 | R17ROOT-17-20261122T051813Z | UNDECIDABLE | False | 1 | None | 0 | None | None | None | probe_total_wall_exceeded_100.0s |
| 18 | R17ROOT-18-20261122T052027Z | None | False | 0 | None | None | None | None | None | cdp_not_ready_pre_case |
| 19 | R17ROOT-19-20261122T052227Z | None | False | 0 | None | None | None | None | None | cdp_not_ready_pre_case |
| 20 | R17ROOT-20-20261122T052432Z | None | False | 0 | None | None | None | None | None | cdp_not_ready_pre_case |

## Residuals / notes

- Root-stop ≠ P5 child-stop: different target/click/oracle; this report must not be used as a child-stop regression baseline.
- No human-live-test claim; no F701-a claim; no global-closure claim. This is WP-3 evidence only.
- Session accumulation: each case creates a new root + 13 sessions on the same dev instance; resource peaks are recorded above.
- Retry evidence is kept under `<case_id>/retry1/`; the `attempts` column exposes it. `cdp_health.jsonl` holds the per-case pre/post CDP observation.
- Batch stop: `BLOCKED` (cdp_unstable).

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref R17-RERUN-V3-WP3-n21
```

Distribution recompute: nearest-rank on the valid `D_total` values in `samples.jsonl` (rank = ceil(p*n), 1-indexed).

## Consistency with REAL-POINTER-P0

P0 (3/3 PASS) established that the composer pause is reachable by a trusted pointer only after exiting fullscreen to compact; the gate itself is achieved in fullscreen. This batch reuses exactly that path (`rp_v3.real_click` + `ensure_cluster_compact`) and the same manifest/entry, so P0 and WP-3 share one instrument.

---

## Outcome vs requirement, and the recurring instance wedge

**This run did NOT reach `valid_n >= 21`.** It stopped early under the continuation
stop rule: 20 of 21 cases were attempted, 7 were valid, and `BLOCKED(cdp_unstable)`
fired after 3 consecutive `cdp_not_ready_pre_case` cases.

### What the run produced

| field | value |
|---|---|
| attempted / planned | 20 / 21 (case 21 not run; batch stopped) |
| valid_n | **7** |
| invalid_by_reason | `invalid(root_idle_before_gate)`×4, `probe_total_wall_exceeded_100.0s`×3, `cdp_not_ready_pre_case`×3, `no_terminal_dom_flip_observed`×2, `RuntimeError:cdp_unreachable: timed out`×1 |
| per-case retries | 3 cases retried once (13/14/17), **0 retry successes**, 3 still failed |
| D_total ms (7 valid, nearest-rank) | p50 **1055.0**, p95 **1695.7**, min **648.3**, max **1695.7**, mean **1011.8** |
| pre-case CDP gate | 16 ready on first probe, 1 gated wait (case 15: 24.3s), 3 not-ready (18/19/20); max wait 66.1s |
| post-case CDP watch | 12 OK / 5 fail; recovery median 13.5s (n=4), max 31.1s; 1 did not recover within 45s |
| post-batch idle probe | `/json/version` **1/8 OK** (`env_blocker_postbatch.json`) |
| own process resources | RSS peak 31.4MB; system avail min 8243.4MB (start 10246.4MB) |

### Timeline: the wedge recurs under sustained sampling

- WP-2's controlled restart cleared the **initial** wedge (`env/10-13*`: `/json/version`
  0/3 before, 3/3 after). This run started clean: cases 01–12 completed with the CDP
  pre-gate ready on the first probe every time.
- From **case 13** (the 13th root on the fresh instance) the CDP-HTTP wedge re-appeared:
  case 13 `cdp_unreachable` on both attempts, cases 14/16/17 step timeouts, and cases
  18/19/20 `cdp_not_ready_pre_case` (60s gate exhausted each time) → `BLOCKED(cdp_unstable)`.
- After the batch, with zero sampling load, `/json/version` was **1/8 OK** (4.9–5.0s
  timeouts). The instance is wedged again, not merely busy.
- Direct TCP-level re-check right after the batch: **TCP connect OK 3/3, request
  sent, 0 bytes returned, 3.0s read timeout** (`env_blocker_postbatch.json.tcp_detail`).
  At the same moment the bridge (`pid 26704`, `kernelChannel=up`) and kernel
  (`GET /session` 200) were healthy — the wedge is specific to the DevTools HTTP
  handler, not the whole app.

**Observation class (not a root-cause conclusion):** the measured symptom class is the
same one WP-2 recorded (`10b_cdp_tcp_before.json`: TCP accept OK, request sent, read
timeout, 0 bytes) — the port listens but the HTTP handler does not answer. A restart
clears it; sustained root-stop sampling (~13 roots / ~100–150 sessions) brings it back.
Whether the trigger is session/UI accumulation or something else is **not** concluded
here; it is an anomaly candidate for the group / product side.

### Why this is not a criteria or harness problem

- The valid definition and statistics are unchanged from run A; the extractor was
  re-checked red-first against P0 records in the same batch (P0 `s1r8/s2r1/s3r1`
  valid, `s1r5` invalid).
- The new instrument was red-first checked: the pre-case gate returns `ok` on the live
  endpoint and **can go red** on a closed port; the retry predicate matches
  `cdp_unreachable` / CDP-connect strings and rejects the non-CDP reasons.
- Every adapter call used the F40 entry with `--mdlt-gate hard` + the registered
  manifest; the adapter rc/status is never used as the four-value.
- The 3 retries are preserved under `<case_id>/retry1/` and counted in `attempts`;
  none succeeded.

### Recurrence of the instrument's wording defect

`stop_pilot_r17.main()` labels any nested `asyncio.TimeoutError` as
`probe_total_wall_exceeded_100.0s`. The affected cases (14-retry / 16 / 17-retry) ended
well under 100s (50.9–62.8s wall), so the label is a wording defect, not a real
100s-wall breach. No harness file other than this driver was modified.

### Requested action (leaf cannot restart the instance)

To obtain n≥21 valid samples the group needs either:

1. **Interleaved controlled restarts by WP-2** (e.g. sample ~10–12 roots per instance
   lifetime, then a controlled restart of dev-70 and resume in a new run segment), or
2. a **product-side fix** for the DevTools-HTTP wedge under accumulated cluster load,
   then a clean re-run.

Root-stop D_total from the 7 valid samples (648.3–1695.7ms) is consistent with P0
(1088.9–2169.1ms), but it is **not** a substitute for the required n≥21 distribution.

## Provenance

- This run (authoritative): `runs/R17_ROOT_N21B/samples.jsonl` (20 lines, append-only),
  `SUMMARY.json`, `cdp_health.jsonl`, `env_blocker_postbatch.json`.
- Run A (`runs/R17_ROOT_N21/**`, verdict `UNDECIDABLE(insufficient_valid_samples)`) is
  the pre-restart attempt and is **not** merged with this run.
- No F701-a claim; no global-closure claim; no human-live-test claim. Independent
  recompute belongs to WP-5.
- Per-node recall: G0 (probe-first; independent verification externalized to WP-5),
  popper-sword / popper-sword-coding (observed first; the wedge is recorded as an
  anomaly candidate, not a product conclusion; red-first for the new gate and retry
  predicate), MDLT (adapter-only entry, four values, code-level walls, no rc-as-verdict).


