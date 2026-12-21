# F701-a · E3‴ — instrument-first CPU profile/trace (ONE boot, no retry)

> Role: **F701-a E3‴ experiment leaf** (this round's only live), reporting to **F701-a-PL**.
> Date: 2026-11-16 · offset **57** (vite 5230 / cdp 9390 / api 23390) · **single boot, no retry**.
> Write surface: `test_reports/f701a/p0/e3ppp_20261116/**` + `OFFSET_REGISTRY.md` (append).
> Triage result, **NOT** a product red/green. **F701-a not closed; R14 not run.**

---

## 0. One-liner

The E3″ instrument defect (heartbeat-less panel wait → adapter STALL kill) is **fixed and proven**:
every bounded wait now emits `PROGRESS` (`wait_beat` ≤2 s inside each evaluate, `panel_wait` per
attempt, `run_observe` per tick, `flush_beat` during flush) and `_stall_judge` aborts before the
adapter's 30 s watchdog. The single boot succeeded, the profiler started **before** any panel action
and **`profile/renderer_main.cpuprofile` (6,398,931 B) was captured and flushed**.

**But the panel gate failed**: at panel time the eureka UI was not mounted
(`madoka_present=0 / trigger=0 / shell=0`, `hash` already `#/agents`), because the readiness gate
only proved `evaluate('1+1')` (JS engine alive) — a **false-ready**. The panel block then hit
renderer evaluate timeouts and gave up after 20.15 s; no `[data-cluster-tree-trigger]` click was
ever dispatched, `[data-cluster-tree-panel]` never hit. `Tracing.start` succeeded but
`Tracing.tracingComplete` was lost (10 s) → **no trace**.

⇒ **`E3_TRIPLEPRIME = BLOCKED(panel_not_opened)`** (binding cause = instrument readiness policy,
D-T2/D-T3 + D-T4 load-sensitive). Profile-only sub-result (recorded as secondary, **not** a
localization): `PROFILE_NO_OVERLAP` — long-task ratio **0.140** (≤0.60), overlap 3.22 s with a
CPU>100 window. CPU-side signal is **not** used as localization evidence.

---

## 1. Single-boot / retry accounting

| item | value |
|---|---|
| boot count | **1** (`dev/boot.json` `boot_count=1`; one `start_dev.py --no-kill`) |
| retries | **none** — one boot, one run, one cleanup; no re-run, no second boot |
| boot | preclean PASS → boot **PASS** (`elapsed_s=28.3`, adapter 29.097; three-source match=True) |
| run | single `run` case → adapter **PASS** (natural exit 0 at 57.347 s) |
| registry | **IN USE** + **RELEASED** (append-only, offset 57, exact PIDs) |

## 2. Wall actuals (adapter `f40/summary.json`; case 110 s / whole 300 s approved-overrun)

| case | wall (s) | status |
|---|---|---|
| e3ppp_preclean | 0.566 | PASS |
| e3ppp_selftest | 0.562 | PASS |
| e3ppp_boot | 29.097 | PASS (boot.json 28.3) |
| e3ppp_run | **57.347** | PASS (natural exit 0, `wall_violation=false`) |
| e3ppp_cleanup | 1.055 | PASS |
| e3ppp_consolidate | 0.544 | PASS |
| live trio whole | **87.567** | ≤300 |

- Phase budget: ready gate 0.01 s (1 attempt), panel block **20.15 s** (≤25), capture window
  **45.3 s / 45 s**, flush 10.99 s (5 × `flush_beat`), total run 57.35 s.
- Stop rule: **not triggered** (eval consecutive = 1 < 3; http consecutive = 0; no 30 s gap).
- Case wall 110 s respected; `step_timeout_s=30`, `stall_s=30` untouched.

## 3. Profile / trace captured?

| artifact | result |
|---|---|
| `profile/renderer_main.cpuprofile` | **YES** — 6,398,931 B, 13,610 nodes, 38,493 samples |
| `trace/trace.json` | **NO** — `Tracing.start` OK (`ReturnAsStream`), `Tracing.end` accepted, `Tracing.tracingComplete` lost (TimeoutError after 10 s); `trace_stop` path=false |

`instrument_order.json` proves the ordering (written at capture start **with an empty panel log**,
then re-written after the panel block):

```
t_profiler_start_epoch        = 1794793120.572
t_trace_start_epoch           = 1794793120.666
t_capture_start_epoch         = 1794793120.572   capture_first = "profiler"
capture_start_before_action   = true
panel_action_log_at_capture_start = []          (explicitly recorded)
t_ready_gate_start/done       = 1794793120.672 / 1794793120.680
t_first_panel_action_epoch    = 1794793120.708   first_panel_action = "read_markers"
profiler_before_panel         = true             (Δ panel − profiler = +0.136 s)
profiler_before_panel_at_capture_start = true
t_capture_stop_epoch          = 1794793165.887
```

## 4. Main-thread busy / long tasks / hot stacks

`cpuprofile` window = 56.3 s (profiler start → Profiler.stop), 1 ms sampling:

| metric | value |
|---|---|
| busy_ratio | **0.2747** (idle 0.7253) |
| long_task_count (≥50 ms) | **68** |
| long_task_total | **7.9 s** |
| long_task_max | **0.644 s** |
| **long_task_ratio_window** | **0.1403** (threshold 0.60) |
| sampling median | 1543 µs (sparse_sampling=false) |

Top 10 hot stacks (self time):

| # | function | self_ms | self_ratio |
|---|---|---|---|
| 1 | (program) | 9763.51 | 0.6378 |
| 2 | http://127.0.0.1:5230/src/services/soundscape/bridge.ts | 677.89 | 0.0443 |
| 3 | insertBefore | 382.65 | 0.0250 |
| 4 | exports.createElement | 344.38 | 0.0225 |
| 5 | (garbage collector) | 340.78 | 0.0223 |
| 6 | exports.useRef | 215.22 | 0.0141 |
| 7 | checkScrollability | 152.99 | 0.0100 |
| 8 | detectMutations | 143.74 | 0.0094 |
| 9 | trackProperties | 127.90 | 0.0084 |
| 10 | logComponentEffect | 125.23 | 0.0082 |

Interpretation (descriptive only): `(program)` + React/DOM effects dominate; there is **no**
single long monopolizing task — 68 short long-tasks totalling 7.9 s over 56.3 s.

## 5. Same-window evidence (intervals)

- **Degradation confirmed** by the DUT CPU sampler (1 s cadence, 46 samples, mean 117.0 %,
  peak 499.9 %, **23 samples >100 %**, span **22.97 s**), merged degradation total **24.6 s**.
  - first CPU>100 interval start `1794793129.206`, last interval end `1794793166.308`.
  - **1 evaluate timeout**: `1794793140.832 → 1794793145.838` (5.005 s, stage observe).
  - http timeouts: **0**.
- Long-task ∩ degradation = **3.22 s**, inside `1794793156.718 … 1794793164.423`
  (list of 14 sub-intervals in `result.json.verdict_detail.overlap_intervals`).
- **ratio 0.140 ≤ 0.60** ⇒ profile-only verdict `PROFILE_NO_OVERLAP`, not `PROFILE_LOCALIZED`.
- CPU>100 % is a **DUT-side degradation signal only**; it is **not** used as localization evidence.

## 6. Conclusion (one verdict) + limitation

```
E3_TRIPLEPRIME = BLOCKED(panel_not_opened)
```

- Binding cause = **instrument/panel failure** (requirement #3): `[data-cluster-tree-trigger]`
  never existed (no click dispatched), `[data-cluster-tree-panel]` never hit
  (`panel_open_verified=false`, `panel_anchor_hits=0`).
  Evidence: `pre_click`/`post_click` = `{trigger:0, shell:0, panel_root:0, nodes:0,
  madoka_present:0, hash:"#/agents"}`; `panel_wait_segments` = read_markers 0.02 s ok /
  route_agents 0.0 s ok / trigger_present 6.07 s 12 attempts false / panel_open 14.03 s
  8 attempts false (3 × 5 s evaluate TimeoutError).
- False-ready evidence: `evaluate('1+1')` returned on the **first** attempt in **0.01 s**, while
  the React/eureka UI was still unmounted ⇒ the readiness gate is engine-liveness, not UI-mount.
- Profile-only **secondary** result (explicitly not a localization, not product red/green):
  `PROFILE_NO_OVERLAP` (ratio 0.1403, overlap 3.22 s).
- `UNDECIDABLE(no_profiler)` does **not** apply (a cpuprofile was captured).
- **BLOCKED is not written as PASS.** BLOCKED/NO_OVERLAP must not be read as product health.

## 7. Three-source / shared owners / registry / cleanup

- **Three-source**: `runtime_ports_dev-57.json` = `{vite:5230, cdp:9390, api:23390}`, tag `dev-57`,
  pid **4780**; actual LISTEN = vite 8084 (node) / cdp 4780 / api 4780 (electron) → `match=True`.
- **Ports FREE (pre)**: 5230/9390/23390 FREE.
- **Shared owners unchanged** (before = after): kernel **4096=26108**, bridge **8770=13364**,
  human Cherry **23333=27940** (read-only attach; never restarted/stopped/replaced).
- **Registry**: `E3-tripleprime IN USE` 09:38:11 → `RELEASED` 09:39:38 (exact PIDs).
- **Cleanup**: `dev/cleanup.json status=PASS`; `ports_still_listening={}`;
  `shared_owners_unchanged=true`; kill = launcher `30236 /T /F` + main `4780 /T /F`
  (self-started PIDs only, **not by name**; `bridge_pre_existed=True`); both dead after;
  post-cleanup 5230/9390/23390 FREE, shared 4096(26108)/8770(13364)/23333(27940) unchanged;
  avail 10,206 MB.
- **Boot count = 1.**

## 8. Instrument self-check + red-first (verbatim)

### 8.1 Offline red-first through the F40 adapter (`selftest/selftest.json`, **15/15 PASS**)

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
ARTIFACT_STATUS PASS
```

Required red-first items:

- **无 profile → 不判 LOCALIZED（红）**: `RED_no_profile_never_localized` PASS → `UNDECIDABLE(no_profiler)`.
- **单次 evaluate 超时 → 不判同窗（红）**: `RED_single_eval_timeout_not_localized` PASS
  (a single evaluate timeout ⇒ `confirmed_degradation=false` at that level ⇒ not localized).
- **profile 起点晚于 panel → 不合格（红）**: `RED_profiler_after_panel_not_qualified` PASS
  (`_instrument_qualified` returns False when `t_profiler_start > t_first_panel_action`).
- **合成 busy70 % + 同窗降级 → LOCALIZED（GREEN）**: `GREEN_busy70_same_window_localized` PASS.
- **新增：panel 等待 heartbeat 缺失 → 应被判 STALL（红）；有 heartbeat → 不 STALL（GREEN）**:
  `RED_panel_wait_no_heartbeat_stall` PASS (no beat ever / 31.0 s / 30.5 s since last beat ⇒ STALL)
  and `GREEN_panel_wait_heartbeat_no_stall` PASS (2.0 s and 29.5 s since last beat ⇒ OK;
  30.5 s ⇒ STALL).

### 8.2 Live instrument self-check

- **Heartbeat fix proven live**: progress.txt contains `wait_beat` (per 2 s inside evaluates),
  `panel_wait` per attempt, `run_observe` per tick, `flush_beat` ×5; the adapter reported
  **no STALL** (`stall_s=30`, max observed heartbeat gap < 5 s).
- **Ordering proven live**: profiler 1794793120.572 → panel 1794793120.708 (+136 ms);
  `instrument_order.json` written at capture start with `panel_action_log_at_capture_start=[]`.
- **Flush-first proven live**: `run_flush_start` → `run_stop_tracing_start` → 5 `flush_beat`
  → `run_stop_profiler` → `run_flush_done(profile=true)`, cpuprofile written **before** cleanup.
- **No fabrication**: with `panel_open_verified=false` the probe does **not** claim a localization;
  it reports BLOCKED(panel_not_opened) and records the profile-only result as secondary.
- **Residual instrument defects**: (a) false-ready gate (`1+1` only, no UI-mount predicate);
  (b) `Tracing.tracingComplete` not awaited long enough / lost under load → trace absent.
  Fix direction (not applied this round, single boot consumed): add a UI-mount predicate
  (`[data-madoka-switch]` or root children + `readyState=complete`) before panel actions, and
  extend the `tracingComplete` wait with heartbeat ≥30 s.

## 9. task_id chain

| role | task_id |
|---|---|
| this leaf (F701-a E3‴) | **当前不可判定** (launched by F701-a-PL; the launcher-returned `task_id` is not visible in this session) |
| subagents launched | none (no嵌套委派) |

## 10. Boundary statement

- Wrote only `test_reports/f701a/p0/e3ppp_20261116/**` and `test_reports/instances/OFFSET_REGISTRY.md` (append).
- **Did not modify** product code / contracts / `public/**` / `.eureka/.anchors/**` / `current-note.md` / main anchors.
- **Did not** restart/stop/replace shared kernel **4096(26108)**, shared bridge **8770(13364)**,
  human Cherry **23333(27940)**; **did not kill by name**.
- **Boot count = 1; no retry.** **F701-a is not closed. R14 not run.**
- `BLOCKED` is **not** written as PASS; `PROFILE_NO_OVERLAP` is a profile-only secondary result,
  not a product red/green.

## 11. Evidence index (`test_reports/f701a/p0/e3ppp_20261116/**`)

- Script: `e3ppp_arm.py`.
- Preflight: `preflight.json` / `dev/preflight.json`.
- Boot/cleanup: `dev/boot.json`, `dev/cleanup.json`.
- Run meta/result: `dev/run_meta.json`, `result.json` (+ `adapter_run_result.json`).
- Samples: `evaluate_samples.json`, `http_samples.json`, `cpu_samples.json` (+ `dev/` copies).
- Instrument order: `instrument_order.json`.
- Profile: `profile/renderer_main.cpuprofile`; trace dir **empty** (see §3).
- Adapter nine-piece: `f40/e3ppp_{boot,run,cleanup}/`, `f40/summary.json`, `adapter_summary.json`,
  `time_wall.json`, `time_wall_all.json`, `resources.json`, `orphans.json`, `cmd.json`,
  `stdout.log`, `stderr.log`, `progress.txt`.
- Selftest: `selftest/selftest.json`, `f40_selftest/`, `f40_preclean/`, `f40_consolidate/`.
- Analysis: `analysis.md`.
