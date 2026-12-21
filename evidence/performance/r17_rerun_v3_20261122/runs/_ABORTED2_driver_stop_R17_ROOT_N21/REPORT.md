# R17 root-stop n=21 sampling (R17-RERUN-V3 · WP-3)

**Verdict: `BLOCKED(real_pointer_regression)`** — batch stopped: real_pointer_regression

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

- attempted: 4 / 21 (not run: 17)
- valid_n: **0**; invalid_n: 4
- invalid_by_reason: `{"no_terminal_dom_flip_observed": 1, "RuntimeError:cdp_unreachable: timed out": 3}`
- D_total (ms, valid samples only, nearest-rank): n=0 p50=None p95=None min=None max=None mean=None
- resources: own RSS peak=30.6MB; system avail min=10750.4MB (start 10780.7MB)

| # | case_id | verdict | valid | D_total(ms) | trusted_n | hit.inAnchor | terminal_count | max_node | invalid_reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | R17ROOT-01-20261122T043028Z | UNDECIDABLE | False | None | 2 | True | 1 | 13 | no_terminal_dom_flip_observed |
| 2 | R17ROOT-02-20261122T043201Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 3 | R17ROOT-03-20261122T043214Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |
| 4 | R17ROOT-04-20261122T043227Z | UNDECIDABLE | False | None | 0 | None | None | None | RuntimeError:cdp_unreachable: timed out |

## Residuals / notes

- Root-stop ≠ P5 child-stop: different target/click/oracle; this report must not be used as a child-stop regression baseline.
- No human-live-test claim; no F701-a claim; no global-closure claim. This is WP-3 evidence only.
- Session accumulation: each case creates a new root + 13 sessions on the same dev instance; resource peaks are recorded above.
- Batch stop: `BLOCKED` (real_pointer_regression).

## Recompute

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17/_harness/stop_pilot_r17.py --script-arg --arm --script-arg clean --script-arg --mode --script-arg root-stop --script-arg --case-id --script-arg <ID> --script-arg --out-dir --script-arg <EVID>/run --case-id <ID> --evidence-dir <EVID> --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref R17-RERUN-V3-WP3
```

Distribution recompute: nearest-rank on the valid `D_total` values in `samples.jsonl` (rank = ceil(p*n), 1-indexed).

## Consistency with REAL-POINTER-P0

P0 (3/3 PASS) established that the composer pause is reachable by a trusted pointer only after exiting fullscreen to compact; the gate itself is achieved in fullscreen. This batch reuses exactly that path (`rp_v3.real_click` + `ensure_cluster_compact`) and the same manifest/entry, so P0 and WP-3 share one instrument.

