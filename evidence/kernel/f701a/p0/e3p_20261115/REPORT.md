# F701-a · E3′ — CPU profile / trace localization of H8/P0 freeze (ONE boot)

> Role: **F701-a E3′ experiment leaf** (this round's only live), reporting to **F701-a-PL**.
> Date: 2026-11-15/16 · offset **57** (vite 5230 / cdp 9390 / api 23390) · **single boot, no retry**.
> Write surface: `test_reports/f701a/p0/e3p_20261115/**` + `OFFSET_REGISTRY.md` (append).
> This is a **triage** result, NOT a product red/green. **F701-a not closed; R14 not run.**

---

## 0. One-liner

The single boot succeeded (HTTP ready in **30.4 s**, three-source match PASS). Immediately after,
the renderer page **did not service `Runtime.evaluate` for ~25 s** (shell-wait 8 s timeouts,
then a hard Madoka-switch evaluate timed out at 10 s), so the **Madoka preflight / panel open
never completed** and the **Profiler/Tracing were never started** → no `.cpuprofile`, no trace.

⇒ **`E3_PRIME = UNDECIDABLE(no_profiler)`** — cause = pre-profile readiness failure
(instrument readiness policy, D-T2/D-T4 class), **not** a product judgment. No retry was made
(single-boot protocol). All partial evidence preserved; instance cleanly terminated.

---

## 1. Single-boot / retry accounting

| item | value |
|---|---|
| boot count | **1** (boot.json `boot_count=1`; one `start_dev.py --no-kill`) |
| retries | **none** (run failed once → reported; no second boot) |
| boot | preclean PASS → boot PASS (`elapsed_s=30.4`, three_source `match=True`) |
| run | single `run` case; failed during **pre-profile readiness** (rc=4 → UNDECIDABLE) |
| registry | one **IN USE** + one **RELEASED** (append-only, offset 57) |

---

## 2. Wall actuals (adapter `summary.json`, `whole=300` approved)

| case | wall (s) | status |
|---|---|---|
| e3p_preclean | 0.546 | PASS |
| e3p_boot | 31.446 | PASS (boot.json elapsed 30.4) |
| e3p_run | 36.996 | nonzero exit 4 = **UNDECIDABLE** (no profiler) |
| e3p_cleanup | 1.066 | PASS |
| e3p_analyze | 0.539 | nonzero exit 4 = **UNDECIDABLE** (no artifacts) |
| whole | 70.717 | ≤300 |

- Stop rule: **not triggered** (no evaluate/http series ran; profiler never started).
- Case wall 110 s respected (run 37.0 s). No code-level wall breach.

---

## 3. Profile / trace captured?

**No.** `profile/` and `trace/` are empty. Reason chain (from `dev/run_meta.json`, progress, stdout):

1. `run` connects CDP (page target URL under vite 5230) at ~T+0.
2. Shell-ready loop: `SHELL_JS` evaluated every ~1 s for 0.0–8.1 s (all returned null / timed out);
   one call consumed 8 s → loop elapsed 17.1 s, still no shell.
3. `MARKER_JS` evaluated with 8 s timeout → no usable response.
4. `rect_of('[role="switch"][aria-label*="Madoka"]')` with 10 s timeout → **TimeoutError** →
   phase exception → `UNDECIDABLE`.
5. Profiler/Tracing start code was **never reached** ⇒ no capture.

Root cause: **renderer main thread busy / compiling right after HTTP readiness** (boot took 30.4 s
this run; E4b noted the renderer can take tens of seconds to answer evaluate after boot / panel).
The probe's readiness policy (15 s shell budget, then a hard evaluate) was too thin and did not
degrade softly. Classified **instrument (D-T2 selector/attach / D-T4 load-sensitive)**, not product.

Honest consequence: this run says **nothing** about the >60 % main-thread long-task hypothesis.

---

## 4. Same-window evidence

None collected: `evaluate_samples.json`, `http_samples.json`, `cpu_samples.json` are empty
(`{"samples": []}`), because the CPU sampler starts only after the profiler starts, which never
happened. No evaluate-timeout / HTTP-consecutive-timeout / CPU>100 % / long-task intersection exists.

---

## 5. Conclusion

```
E3_PRIME = UNDECIDABLE(no_profiler)
```
Limitation (explicit):
- No cpuprofile and no renderer-main trace ⇒ the H8/P0 question (main-thread long-task share
  >60 % co-occurring with evaluate-timeout ∧ HTTP-3-consecutive-timeout ∧ CPU>100 %) is
  **not answerable from this run**.
- The renderer's ~25 s non-response right after HTTP-ready is **observed** but **confounded** with
  cold-start compile/load; without a profile it cannot be attributed. It is *consistent with*
  (not evidence for) the freeze family.
- Not a product green/red. `UNDECIDABLE` is a legal state and is **not** written as PASS.

---

## 6. Three-source / shared owners / registry / cleanup / boot count

- **Three-source**: `runtime_ports_dev-57.json` = `{vite:5230, cdp:9390, api:23390}`, tag `dev-57`,
  offset 57, pid 24396 = derived = actual LISTEN owners ⇒ `match=True`.
- **Ports FREE (pre)**: 5230/9390/23390 all FREE before boot.
- **Shared owners unchanged** (before = after): kernel **4096=13844**, bridge **8770=13364**,
  human Cherry **23333=27940** (read-only attach; never restarted/stopped/replaced).
- **Registry**: `| 57 (F701-a E3-prime ...) IN USE` then `RELEASED` (exact PIDs, append-only).
- **Cleanup**: `cleanup.json status=PASS`, ports_still_listening `{}`, shared_owners_unchanged `true`,
  kill = `launcher 20840 /T /F`, `main 24396 /T /F` (self-started PIDs only, **not by name**;
  `bridge_pre_existed=True`). Post-cleanup: 5230/9390/23390 FREE; shared owners unchanged; avail 10723 MB.
- **Boot count = 1**.

---

## 7. Instrument self-check + red-first (verbatim)

### 7.1 Red-first (offline, through the F40 adapter; `selftest/selftest.json`, 9/9 PASS)

```
SELFTEST GREEN_busy70_same_window_localized                   PASS
SELFTEST RED_no_profile_never_localized                       PASS
SELFTEST RED_single_eval_timeout_not_localized                PASS
SELFTEST RED_high_ratio_no_degradation_no_overlap            PASS
SELFTEST GREEN_trace_only_counts_as_profile_evidence          PASS
SELFTEST GREEN_trace_metrics_30of45                           PASS
SELFTEST GREEN_interval_algebra                               PASS
SELFTEST GREEN_hot_stack_top_is_busy                         PASS
SELFTEST RED_sparse_sampling_flagged                         PASS
ARTIFACT_STATUS PASS
```

Required red-first items:
- **"无 profile 仍判 PROFILE_LOCALIZED" must be red** → `RED_no_profile_never_localized` PASS
  (no cpuprofile AND no trace ⇒ `UNDECIDABLE(no_profiler)`; never LOCALIZED).
- **"单次 evaluate 超时即判同窗" must be red** → `RED_single_eval_timeout_not_localized` PASS
  (a single evaluate timeout is not a confirmed window; `confirmed_degradation=false`).
- **"合成样本 busy 70% + 同窗降级 → PROFILES" GREEN** → `GREEN_busy70_same_window_localized` PASS
  (`PROFILE_LOCALIZED`, ratio 0.70, overlap 31.5 s).

### 7.2 Live instrument self-check

- The probe **did not fabricate** any verdict: with no profile it returned
  `UNDECIDABLE(no_profiler)` (the RED behavior held under live conditions).
- CDP target found under vite 5230; timeouts are genuine `Runtime.evaluate` non-responses
  (progress heartbeats confirm the wait actually happened).
- Partial evidence written incrementally (`run_meta.json`, empty sample files) so a failing case
  could not look like success.
- **Instrument defect found (D-T2/T4)**: shell-ready budget 15 s + a hard (non-soft) Madoka
  `rect_of` evaluate. Fix for a future (separately authorized) attempt: extend renderer readiness
  gate (≥45 s, soft evals, no hard raise) and start Profiler/Tracing *before* Madoka/panel work
  so cold-start cost is still captured. **Not applied live this round** (single boot consumed).

### 7.3 Reuse points (annotated)

Reused verbatim from `p0/e4b_20261115/e4b_arm.py`: `mem_avail_mb`, `self_rss_mb`, `port_free`,
`listeners`, `shared_snapshot`, `tcp_open`, `http_probe`, `append_registry`, `_resolve_main_pid`,
`_family_pids`, `_family_procs`, `cdp_connect` (extended with an event buffer), `rect_of`,
`mouse_click`, `MARKER_JS`, `SHELL_JS`, `ev_wait`, `ev_retry`, preclean/boot/cleanup structure.
New (self-tested): Profiler/Tracing capture, 1 s CPU sampler, `analyze_cpuprofile`,
`analyze_trace`, interval algebra, `judge_e3p`.

---

## 8. task_id chain

| role | task_id | status |
|---|---|---|
| this leaf (F701-a E3′) | **当前不可判定** (launched by PL; this session cannot see the launcher-returned `task_id`) | — |
| no subagents launched | — | — |

---

## 9. Boundary statement (verbatim)

- Wrote only `test_reports/f701a/p0/e3p_20261115/**` and `test_reports/instances/OFFSET_REGISTRY.md` (append).
- **Did not modify** product code / contracts / `public/**` / `.eureka/.anchors/**` / `current-note.md` / main anchors.
- **Did not** restart/stop/replace shared kernel **4096(13844)**, shared bridge **8770(13364)**, human Cherry **23333(27940)**; **did not kill by name**.
- Ran **one** boot, no retry. **F701-a is not closed. R14 not run.**
- `BLOCKED` / `UNDECIDABLE` is **not** written as PASS. The adapter's per-case status `FAIL` for
  `e3p_run`/`e3p_analyze` is the adapter's encoding of my **nonzero exit code 4 (= UNDECIDABLE)**,
  not a product red.

---

## 10. Evidence index

- Adapter (nine-piece per case): `f40/e3p_{preclean,boot,run,cleanup,analyze}/`
  (`result.json`, `time_wall.json`, `preflight.json`, `cmd.json`, `stdout.log`, `stderr.log`,
  `progress.txt`, `resources.json`, `orphans.json`) + `f40/summary.json`.
- Script: `e3p_arm.py`.
- Preflight: `dev/preflight.json`; boot: `dev/boot.json`; run meta: `dev/run_meta.json`.
- Samples (empty, honest): `dev/evaluate_samples.json`, `dev/http_samples.json`, `dev/cpu_samples.json`.
- Result: `dev/result.json`, top-level `result.json`, `analysis.md`.
- Selftest: `selftest/selftest.json`, `selftest/f40*/`.
- Boot/cleanup logs: `dev/dev57_stdout.log`, `dev/dev57_stderr.log`, `dev/cleanup.json`.
- `profile/` and `trace/` are empty (no capture — see §3).
