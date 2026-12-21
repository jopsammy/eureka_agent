# R17 root-stop n=21 sampling (R17-RERUN-V3 · WP-3)

**Verdict: `UNDECIDABLE(insufficient_valid_samples)`** — valid_n=1 < 21

Instance `dev-70` (vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342). Entry = F40 adapter, `--mdlt-gate hard`, manifest `.opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md`, recipe `r17add_ui_normal_stop` 1.0.0.

## Method

- Bounded batch: `for i in range(21)`; one adapter case per iteration; run-scoped evidence dir `runs/R17_ROOT_N21/<case_id>/`.
- Per-case adapter subprocess wall `<=330s` (adapter case 120s / whole 300s), `CREATE_NO_WINDOW`; inter-case `sleep(3)`.
- Root-stop action = composer pause (`svg.lucide-circle-pause`) via CDP trusted pointer (mouseMoved -> mousePressed -> mouseReleased). No `element.click()` on the KPI path; fullscreen is exited with one non-KPI view toggle so the pause is hittable.
- Own RSS and system avail recorded around each case; `avail<6144MB` or own `RSS>1GB` => `BLOCKED(resource)`; batch deadline `21*330+900s`.

## Criteria (frozen before judging)

A case is a valid root-stop sample iff:

```text
verdict=="PASS" and pointer_mode=="real" and dom_click_used is False and trusted_n>=2 and hit.inAnchor is True and t_stop_from_trusted is True and terminal_count==1 and D_total is not None and max_node>=10
```

`t_stop_from_trusted` = `t_stop is not None and 'pointerdown' in trusted_types`. No `<300ms` threshold is applied (root-stop reports the D_total distribution only; the <300ms bar belongs to the P5 child-stop arm).

Four values: valid_n>=21 -> PASS; valid_n>=21 with an instrument-established product anomaly -> FAIL; valid_n<21 -> UNDECIDABLE(insufficient_valid_samples); precondition/resource/instance unmet -> BLOCKED(<reason>). The adapter rc/status is never used as the four-value.

## Results

- attempted: 21 / 21 (not run: 0)
- valid_n: **1**; invalid_n: 20
- invalid_by_reason: `{"probe_total_wall_exceeded_100.0s": 2, "RuntimeError:cdp_unreachable: timed out": 15, "invalid(root_idle_before_gate)": 1, "preflight_failed:bridge_healthy": 1, "gate_not_reached_while_busy": 1}`
- D_total (ms, valid samples only, nearest-rank): n=1 p50=1379.5 p95=1379.5 min=1379.5 max=1379.5 mean=1379.5
- resources: own RSS peak=30.7MB; system avail min=9570.6MB (start 10454.3MB)

| # | case_id | verdict | valid | D_total(ms) | trusted_n | hit.inAnchor | terminal_count | max_node | invalid_reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | R17ROOT-01-20261122T043548Z | PASS | True | 1379.5 | 2 | True | 1 | 11 |  |
| 2 | R17ROOT-02-20261122T043700Z | UNDECIDABLE | False | None | 0 | None | None | None | probe_total_wall_exceeded_100.0s |
| 3 | R17ROOT-03-20261122T043720Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 4 | R17ROOT-04-20261122T043732Z | UNDECIDABLE | False | None | 0 | None | None | 8 | invalid(root_idle_before_gate) |
| 5 | R17ROOT-05-20261122T043900Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 6 | R17ROOT-06-20261122T043913Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 7 | R17ROOT-07-20261122T043925Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 8 | R17ROOT-08-20261122T043938Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 9 | R17ROOT-09-20261122T043951Z | UNDECIDABLE | False | None | 0 | None | None | None | probe_total_wall_exceeded_100.0s |
| 10 | R17ROOT-10-20261122T044007Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 11 | R17ROOT-11-20261122T044020Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 12 | R17ROOT-12-20261122T044033Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 13 | R17ROOT-13-20261122T044046Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 14 | R17ROOT-14-20261122T044058Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 15 | R17ROOT-15-20261122T044111Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 16 | R17ROOT-16-20261122T044123Z | BLOCKED | False | None | 0 | None | None | None | preflight_failed:bridge_healthy |
| 17 | R17ROOT-17-20261122T044130Z | UNDECIDABLE | False | None | 0 | None | None | 1 | gate_not_reached_while_busy |
| 18 | R17ROOT-18-20261122T044305Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 19 | R17ROOT-19-20261122T044317Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 20 | R17ROOT-20-20261122T044329Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 21 | R17ROOT-21-20261122T044342Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |

## Residuals / notes

- Root-stop ≠ P5 child-stop: different target/click/oracle; this report must not be used as a child-stop regression baseline.
- No human-live-test claim; no F701-a claim; no global-closure claim. This is WP-3 evidence only.
- Session accumulation: each case creates a new root + 13 sessions on the same dev instance; resource peaks are recorded above.

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref R17-RERUN-V3-WP3
```

Distribution recompute: nearest-rank on the valid `D_total` values in `samples.jsonl` (rank = ceil(p*n), 1-indexed).

## Consistency with REAL-POINTER-P0

P0 (3/3 PASS) established that the composer pause is reachable by a trusted pointer only after exiting fullscreen to compact; the gate itself is achieved in fullscreen. This batch reuses exactly that path (`rp_v3.real_click` + `ensure_cluster_compact`) and the same manifest/entry, so P0 and WP-3 share one instrument.

---

## Environment blocker (dominant invalid cause) — escalate to group / WP-2

**This run did NOT satisfy the required `valid_n >= 21`.** The dominant cause is a
**dev-70 CDP endpoint that becomes intermittently unreachable while the instance is
otherwise healthy** (kernel, bridge, vite, api all up; kernel had 0 busy sessions).

### Evidence

| evidence | value |
|---|---|
| Valid sample #1 (case 01) | PASS, D_total 1379.5ms, trusted_n=2, hit.inAnchor=true, terminal_count=1, max_node=11 |
| `RuntimeError:cdp_unreachable: timed out` | 15 cases — `cdp_common.find_page()` GET `http://127.0.0.1:9403/json` times out (~5–6s) **before any pointer action** |
| `probe_total_wall_exceeded_100.0s` | 2 cases — see mislabel note below; observed walls 16.4s / 12.8s |
| `preflight_failed:bridge_healthy` | 1 case — script preflight saw `kernelChannel != up` at that instant (transient) |
| `invalid(root_idle_before_gate)` / `gate_not_reached_while_busy` | 1 + 1 — tree/model-side variance, no pointer action |
| Post-batch idle CDP liveness (no sampling load) | `/json` 3/10 OK (5s timeout each), then 8/12 OK in a second probe; renderer CPU 48%, GPU 28%, browser 6.6%; renderer RSS ~862MB |
| Post-batch netstat :9403 | LISTENING pid 2212 + only TIME_WAIT (12) — no stuck ESTABLISHED sockets |

Raw post-batch measurement: `runs/R17_ROOT_N21/env_blocker_postbatch.json`.

### Why this is an instance condition, not a criterion problem

- The frozen criteria were validated **red-first offline** against P0 records: the
  extractor marks P0 `s1r8/s2r1/s3r1` valid and P0 `s1r5` invalid
  (`pointer_trusted_evidence_missing`); see `--extract-check` in the driver.
- Failures happen **before** the pointer step or **inside** the CDP connect; no case
  shows a relaxed criterion, no DOM-click fallback is used, and the criteria were not
  changed after seeing results.
- The one valid sample is consistent with P0 (D_total 1379.5ms inside P0's
  1088.9–2169.1ms range; trusted pointer evidence identical in shape).
- CDP stays flaky **after** the batch with zero sampling load, so this is not merely
  probe-induced churn.

### Mislabel in the existing instrument (reported, not fixed)

`stop_pilot_r17.main()` catches `asyncio.TimeoutError` from **any** nested
`asyncio.wait_for` (e.g. `STEP_WALL_S` / `ensure_*` budgets) and labels it
`probe_total_wall_exceeded_100.0s`. The two affected cases ended at 16.4s / 12.8s wall,
so the label is an instrument wording defect, not a real 100s whole-wall breach. No
harness file was modified (only `test_reports/r17_rerun_v3_20261122/**` is my write
surface).

### Requested action (cannot be done by this leaf)

- Per group contract / read-only discipline I **must not restart** dev-70, the shared
  kernel or the shared bridge. A **clean restart of the dev-70 stack (WP-2)** followed
  by a **re-run of this same bounded driver** is required to obtain n≥21 valid samples.
- For the group's decision: if the group judges the instance condition as the primary
  outcome, label this WP-3 attempt `BLOCKED(instance_cdp_unstable)`; the frozen
  `valid_n` rule as written yields `UNDECIDABLE(insufficient_valid_samples)`.

## Sample-set provenance (do not merge)

- **This run (authoritative):** `runs/R17_ROOT_N21/samples.jsonl` — exactly 21 lines,
  append-only, one per attempted case.
- `runs/_PROBE_WP3_pilot/**` — 4 extra exploratory cases (1 smoke + 3 pilots) used
  only to check the extractor/device; **not** part of the 21 and must not be merged.
- `runs/_ABORTED_driverbug_R17_ROOT_N21/**` — first launch, adapter refused non-empty
  evidence dirs (driver bug: logs were pre-created inside the case dir). 3 invalid
  entries; **not** part of the 21.
- `runs/_ABORTED2_driver_stop_R17_ROOT_N21/**` — second launch stopped by an
  over-broad real-pointer-regression rule on `cdp_unreachable`; 4 entries; **not**
  part of the 21. The rule was narrowed to pointer-step reasons only before the
  authoritative run.

## Independent review / recall

- Self-built driver + self-computed stats: **not self-declared closed**. Independent
  recompute belongs to **WP-5** from `samples.jsonl` + `SUMMARY.json`.
- Per-node recall: G0 (probe-first; independent verification externalized to WP-5),
  popper-sword / popper-sword-coding (observations first; `cdp_unreachable` is an
  environment observation and is NOT written as a product conclusion; red-first done
  for the extractor), MDLT (adapter-only entry, four values, code-level per-case wall,
  no rc-as-verdict).
- No F701-a claim; no global-closure claim; no human-live-test claim.


