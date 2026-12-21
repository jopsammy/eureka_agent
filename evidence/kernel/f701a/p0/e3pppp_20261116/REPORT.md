# F701-a · E3⁗ — instrument-first CPU profile/trace, REAL UI-mount gate (ONE boot, NO retry)

> Role: **F701-a E3⁗ experiment leaf** (this round's only live), reporting to **F701-a-PL**.
> Date: 2026-11-16 · offset **57** (vite 5230 / cdp 9390 / api 23390) · **single boot, zero retry**.
> Write surface: `test_reports/f701a/p0/e3pppp_20261116/**` + `OFFSET_REGISTRY.md` (append).
> Triage result, **NOT** a product red/green. **F701-a not closed; R14 not run.**

---

## 0. One-liner

The E3‴ false-ready is **fixed and proven**: the readiness gate is now the real DOM predicate
`madoka_present=1 && trigger=1 && shell=2` (app shell `#root.childElementCount`), observed at
**7.49 s** (13 attempts, ≤20 s budget, every attempt emitting `PROGRESS`). The profiler **and**
tracing started **before** the mount/panel phase and a **9,830,060 B cpuprofile** (21,008 nodes /
55,007 samples) was captured and flushed. `Tracing.tracingComplete` was waited **20.01 s** with a
heartbeat — still lost → `trace_absent(tracingComplete_lost_after_20.0s)`.

**But the panel gate again failed, now for a different, instrument-level cause**: right after the
mount the trigger existed (`madoka_state=eureka`, `hash=#/agents`, tip = active session with 19
delegated nodes) yet **three consecutive 5 s `Runtime.evaluate` calls returned `None`**
(`seed_rect` → `pre_click` → `trigger_rect`). The trigger rect was never obtained, so
`mouse_click` was **never dispatched** (`click.dispatched=false`) and
`[data-cluster-tree-panel="shell"]` / `[data-cluster-panel-root="true"]` stayed `0` across 10
`panel_open` attempts. DOM was unchanged (721 → 721 nodes).

⇒ machine verdict **`BLOCKED(panel_not_opened)`**; contract-faithful annotation
**`BLOCKED(eval_3_consecutive_timeouts_panel)`** (the §二-6 stop condition was met but the
3-consecutive counter — scoped to `wait_markers` — did not count the singleton rect/marker
evaluates: self-reported **instrument defect**). Profile-only secondary result (explicitly **not**
a localization): **`PROFILE_NO_OVERLAP`** (long-task ratio **0.1079** ≤ 0.60). CPU>100 % is a
DUT-side degradation signal, **not** localization evidence.

---

## 1. Boot / retry accounting

| item | value |
|---|---|
| boot count | **1** (`dev/boot.json` `boot_count=1`) |
| retries | **none** — one boot, one run, one cleanup, no second boot, no re-run |
| boot | PASS (`elapsed_s=28.43`, adapter 28.819; three-source match=True) |
| run | one case → adapter **PASS** (natural exit 0, 69.417 s) |
| cleanup | PASS (1.042 s) |
| registry | **IN USE** 09:56:32 → **RELEASED** 09:58:11 (append-only, exact PIDs) |

## 2. REAL UI-mount gate (requirement #1 / #2)

- Predicate (as required): `madoka_present>=1 && trigger>=1 && shell>=1`, where `shell` =
  `document.getElementById('root').childElementCount > 0` (app shell). **Forbidden predicates
  recorded and not used**: `evaluate('1+1')`, the route hash alone, HTTP 200.
- Live trace (13 attempts, `ui_mount.json`):

```
n  1  +0.04s madoka=0 trigger=0 shell=0 hash=""      ready=false
...
n 12  +5.46s madoka=0 trigger=0 shell=0 hash=""      ready=false
n 13  +7.49s madoka=1 trigger=1 shell=2 hash="#/agents" ready=TRUE
```

- `ui_mount`: `ready=true elapsed=7.49s attempts=13 stop_reason=null`, **inside the 20 s budget**.
- Real UI action used: **none needed** — eureka was already engaged (persisted
  `madokaEnabled=true`; the product boot-landing navigated to `/agents`). `madoka_clicks=0`,
  `route_actions=[]`. **No localStorage/store write.**
- Unmounted branch never had to fire; it is implemented (real pointer click on
  `[data-madoka-switch]`, else product route hash) and unit-red-tested.

## 3. Panel open + DOM change (requirement #3 / #5)

- `read_markers` OK at +2.08 s: `trigger=1`, `madoka_state=eureka`, `hash=#/agents`, tip =
  “集群树 · 当前会话 19 个委派节点 …” (an active session exists).
- Then **3 consecutive 5 s evaluate timeouts** (cadence from `progress.txt`):
  `seed_rect` beats +2/+4 → ~5 s `None`; `pre_click` beats +2/+4 → ~5 s `None`;
  `trigger_rect` beats +2/+4 → ~5 s `None`.
- `click = {rect: null, dispatched: false}` → **no real trigger click**.
- `panel_open` 10 marker attempts (7.67 s): `panel_shell_real=0`, `panel_root=0`, `nodes=0`.
- **DOM before/after**: total_nodes **721 → 721**, `panel_root` **0 → 0**, `panel_shell_real`
  **0 → 0** ⇒ `dom_changed=false`.
- **Requirement #5 (“at least one real post-panel action + DOM change”) is NOT satisfied** —
  the panel never opened, so there was no post-panel action.

## 4. Profile / trace (requirement #4)

| artifact | result |
|---|---|
| `profile/renderer_main.cpuprofile` | **YES** — 9,830,060 B, 21,008 nodes, 55,007 samples |
| `trace/trace.json` | **NO** — `Tracing.start` OK (`ReturnAsStream`), `Tracing.end` accepted, `Tracing.tracingComplete` lost after **20.01 s** (budget 20.0 s) |

`instrument_order.json` (assertion):

```
t_profiler_start_epoch   = 1794794221.382
t_trace_start_epoch      = 1794794221.489
t_capture_start_epoch    = 1794794221.382  capture_first = "profiler"
panel_action_log_at_capture_start = []
t_ui_mount_gate_start    = 1794794221.493
t_ui_mount_gate_done     = 1794794228.981
t_first_panel_action     = 1794794231.067  first_panel_action = "read_markers"
profiler_before_panel    = true            (Δ = +9.685 s)
```

## 5. Main-thread busy / long tasks / hot stacks (descriptive only)

`cpuprofile` window = 68.7 s (profiler start → Profiler.stop), 1 ms sampling:

| metric | value |
|---|---|
| busy_ratio | **0.2764** (idle 0.7236) |
| long_task_count (≥50 ms) | **45** |
| long_task_total | **7.411 s** |
| long_task_max | **0.666 s** |
| **long_task_ratio_window** | **0.1079** (threshold 0.60) |
| sampling median | 1519 µs (sparse_sampling=false) |

Top hot stacks (self time):

| # | function | self_ms | self_ratio |
|---|---|---|---|
| 1 | (program) | 13684.83 | 0.7307 |
| 2 | j | 515.62 | 0.0275 |
| 3 | insertBefore | 376.37 | 0.0201 |
| 4 | exports.createElement | 282.91 | 0.0151 |
| 5 | (garbage collector) | 254.44 | 0.0136 |
| 6 | exports.useRef | 219.55 | 0.0117 |
| 7 | logComponentEffect | 210.21 | 0.0112 |
| 8 | detectMutations | 147.48 | 0.0079 |
| 9 | exports.jsxDEV | 143.03 | 0.0076 |
| 10 | trackProperties | 130.01 | 0.0069 |

Same-window degradation: CPU>100 % for **26 samples spanning 25.92 s**
(`confirmed_degradation=true`, CPU-only); long-task ∩ degradation = **7.39 s**
(mostly `1794794226.4–1794794237.8` and `1794794249.0–1794794250.7`). Panel window
`[1794794231.067, 1794794253.774]` is inside the profile (`profile_has_panel_segment=true`).
`trace_has_panel_window=null` (no trace).

## 6. Verdict (six-value, not mixed)

```
machine verdict      : BLOCKED(panel_not_opened)
annotated verdict    : BLOCKED(eval_3_consecutive_timeouts_panel)
profile-only (2ndary): PROFILE_NO_OVERLAP   (ratio 0.1079; NOT a localization)
```

- **`PANEL_MOUNTED` NOT reached** (panel not opened; `dom_changed=false`).
- **`PROFILE_LOCALIZED` NOT claimed** — the panel never mounted; per contract, no panel ⇒ no
  localization, and CPU-side signals are not localization evidence.
- **P0 freeze reproduction: `未复现`** — HTTP `/` 200 on every sample (0 http timeouts), observe
  evaluate 0 timeouts, CPU>100 % 25.92 s then recovery. **Caveat**: the panel-open condition was
  never exercised, so this run neither reproduces nor excludes the panel-open 2-minute freeze.
  What *was* observed is a ~15 s renderer non-response window around the panel phase that then
  recovered.

## 7. Wall actuals

| segment | wall |
|---|---|
| boot | 28.819 s (boot.json 28.43) |
| UI mount gate | **7.49 s** (≤20) |
| panel block | 24.79 s (≤25; segments: read_markers 2.08 / seed 5 / pre_click 5 / trigger_rect 5 / panel_open 7.67) |
| capture span (profiler start → stop) | 68.71 s |
| observe loop | 15.0 s (capture window anchored at profiler start) |
| flush | ~21.3 s (tracing wait 20.01 + profiler stop ~1.1) |
| cleanup | 1.042 s |
| **case (run)** | **69.417 s** (≤110) |
| **whole** | **99.321 s** (≤300, `--approved-overrun`) |

- Stop rule: **NOT triggered by the script** — but the 3-consecutive evaluate-timeout condition
  **was met** in the panel phase (see §8). The run completed naturally and flushed capture first.
- No wall violation; no approved overrun at case level.

## 8. Instrument self-check + instrument defects (self-reported)

**Self-check (observation actually happened):**

- UI-mount: anchor hit counts changed `0/0/0 → 1/1/2`; readiness flipped only on the triple ⇒ the
  predicate is discriminating, not constant-true.
- Trace wait: `budget=20.0s`, `elapsed=20.01s`, `trace_absent_reasons=[tracingComplete_lost_after_20.0s]`
  ⇒ the wait happened and the loss is real (not written as empty/False).
- Panel: `trigger=1`, `panel_shell_real=0`, `panel_root=0`, `click.dispatched=false`,
  DOM 721→721 ⇒ the panel gate is observation-backed.
- Order: profiler start (…221.382) < first panel action (…231.067) with an empty panel log at
  capture start.
- No fabrication: with the panel not mounted the verdict is BLOCKED, never a localization.

**Instrument defects exposed this round (D-T2 / D-T5), NOT product findings:**

1. **Stop-rule scoping (D-T2)**: the 3-consecutive-evaluate-timeout counter lives only inside
   `wait_markers`; the singleton rect/marker evaluates (`seed_rect`, `pre_click`, `trigger_rect`)
   are outside it. Three consecutive 5 s timeouts therefore did **not** trigger the §二-6 stop.
2. **Single-shot rect read (D-T2)**: one transient evaluate timeout aborts the trigger click with
   no retry, so the panel gate never gets its real action.
3. **Evidence gap (D-T5)**: those three evaluate errors were discarded (`_`) and the panel-phase
   evaluates were not written to `evaluate_samples.json`; the timeouts are proven only by the
   `PROGRESS` beat cadence (2 beats @2 s → ~5 s latency). Consequently
   `degradation.eval_timeouts=0` under-counts the panel phase.

## 9. Three-source / shared owners / registry / cleanup / boot count

- **Three-source match=True**: `runtime_ports_dev-57.json` = `{vite:5230, cdp:9390, api:23390}`,
  tag `dev-57`, pid **6420**; actual LISTEN = vite node / cdp 6420 / api 6420.
- **Shared owners unchanged** (before = after): kernel **4096=26108**, bridge **8770=13364**,
  human Cherry **23333=27940** — read-only attach, never restarted/stopped/replaced.
- **Registry**: `E3-quadrupleprime IN USE` 09:56:32 → `RELEASED` 09:58:11 (append-only, exact PIDs).
- **Cleanup**: `status=PASS`, `ports_still_listening={}`, `shared_owners_unchanged=true`;
  kill = self-started launcher **31316** `/T /F` + main **6420** `/T /F` (**not by name**);
  `bridge_pre_existed=true`; post-cleanup 5230/9390/23390 FREE; avail 9,409 MB.
- **Boot count = 1; zero retry.**

## 10. Red-first / oracle selftest (verbatim, 24/24 PASS)

```
SELFTEST GREEN_busy70_same_window_localized                   PASS
SELFTEST RED_no_profile_never_localized                       PASS
SELFTEST RED_single_eval_timeout_not_localized                PASS
SELFTEST RED_high_ratio_no_degradation_no_overlap             PASS
SELFTEST GREEN_trace_only_counts_as_profile_evidence          PASS
SELFTEST GREEN_trace_metrics_30of45                           PASS
SELFTEST GREEN_interval_algebra                               PASS
SELFTEST GREEN_hot_stack_top_is_busy                          PASS
SELFTEST RED_sparse_sampling_flagged                          PASS
SELFTEST RED_profiler_after_panel_not_qualified               PASS
SELFTEST GREEN_profiler_before_panel_qualified                PASS
SELFTEST GREEN_no_panel_action_trivially_qualified            PASS
SELFTEST RED_no_profiler_start_not_qualified                  PASS
SELFTEST RED_panel_wait_no_heartbeat_stall                    PASS
SELFTEST GREEN_panel_wait_heartbeat_no_stall                  PASS
SELFTEST RED_ui_mount_false_when_unmounted                    PASS
SELFTEST GREEN_ui_mount_true_on_triple                        PASS
SELFTEST RED_eval_ok_and_hash_is_not_ui_mount                 PASS
SELFTEST RED_panel_not_open_never_profiled                    PASS
SELFTEST RED_mount_3_timeouts_blocked                         PASS
SELFTEST RED_old_10s_trace_wait_loses_15s_event               PASS
SELFTEST GREEN_new_20s_trace_wait_catches_15s_event           PASS
SELFTEST GREEN_busy70_same_window_panel_localized             PASS
SELFTEST RED_panel_mounted_no_profiler_undecidable            PASS
ARTIFACT_STATUS PASS
```

Mapping to the six required red-first items:

- **UI 未挂载却判 mounted → 红**: `RED_ui_mount_false_when_unmounted` (all three partial triples are False).
- **`1+1` 成功即判就绪 → 红**: `RED_eval_ok_and_hash_is_not_ui_mount` (mount_ready=False ⇒
  `BLOCKED(ui_mount_not_ready)`, never `PROFILE_*`).
- **trace wait <20 s（旧）vs ≥20 s（新）→ 红/绿**:
  `RED_old_10s_trace_wait_loses_15s_event` (10 s budget loses a 15 s event) +
  `GREEN_new_20s_trace_wait_catches_15s_event` (20 s budget catches it).
- **panel 未开却报 PROFILED → 红**: `RED_panel_not_open_never_profiled`
  (`BLOCKED(panel_not_opened)` / `BLOCKED(panel_dom_unchanged)`, never `PROFILE_*`).
- **合成 busy70 % + 同窗降级 → LOCALIZED（绿）**: `GREEN_busy70_same_window_panel_localized`.

## 11. task_id chain

| role | task_id |
|---|---|
| this leaf (F701-a E3⁗) | **当前不可判定** (launched by F701-a-PL; the launcher-returned `task_id` is not visible in this session) |
| subagents launched | none (no nested delegation) |

## 12. Boundary statement (verbatim)

- Wrote only `test_reports/f701a/p0/e3pppp_20261116/**` and
  `test_reports/instances/OFFSET_REGISTRY.md` (append).
- **Did not modify** product code / contracts / `public/**` / `.eureka/.anchors/**` /
  `current-note.md` / main anchors.
- **Did not** restart/stop/replace shared kernel **4096(26108)**, shared bridge **8770(13364)**,
  human Cherry **23333(27940)**; **did not kill by name**.
- **Boot count = 1; no retry.** **F701-a is not closed. R14 not run.**
- `BLOCKED` is **not** written as PASS; `PROFILE_NO_OVERLAP` is a profile-only secondary result,
  not a product red/green.

## 13. Evidence index (`test_reports/f701a/p0/e3pppp_20261116/**`)

- Script: `e3pppp_arm.py`.
- Preflight / boot / cleanup: `preflight.json`, `dev/boot.json`, `dev/cleanup.json`.
- Run meta/result: `dev/run_meta.json`, `result.json`, `result_annotated.json` (+ `adapter_run_result.json`).
- UI mount: `ui_mount.json` (+ `dev/ui_mount.json`).
- Panel DOM: `panel_dom_before_after.json` (+ `dev/`).
- Samples: `evaluate_samples.json`, `http_samples.json`, `cpu_samples.json`.
- Instrument order: `instrument_order.json` (+ `dev/`).
- Profile: `profile/renderer_main.cpuprofile` (9,830,060 B); `trace/trace.json` **absent** —
  `trace/trace_absent.json` records the absence (§4), no synthetic trace was written.
- Adapter nine-piece: `f40/e3pppp_{boot,run,cleanup}/`, `f40/summary.json`, `adapter_summary.json`,
  `time_wall.json`, `time_wall_all.json`, `resources.json`, `orphans.json`, `cmd.json`,
  `stdout.log`, `stderr.log`, `progress.txt`.
- Selftest: `selftest/selftest.json`, `f40_selftest/`, `f40_preclean/`, `f40_consolidate/`.
- Analysis: `analysis.md`.

_This is triage, NOT a product red/green. F701-a not closed; R14 not run._
