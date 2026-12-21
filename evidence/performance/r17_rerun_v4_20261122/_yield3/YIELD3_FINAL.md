# YIELD3 FINAL — R17-RERUN-V4 leaf YIELD3

Leaf YIELD3 scope: tree_short / cdp / injection 定点修 + smoke + n21 V15, harness-only on the
R17-owned dev-70 stack. **No product closure claimed.**

## 1. Stage-1 diagnosis (evidence-backed candidates)

Full data: `_yield3/YIELD3_DIAG.md` + `_yield3/yield3_diag.json` (read-only join of
`samples.jsonl × stop_pilot.json × truth_eureka.db × agents.db` over `R17_ROOT_N21V14`).

- **tree_short (7): model no_fanout 0/7 and child non-fanout 0/7 — REFUTED.** Every root's first
  assistant turn emitted exactly 4 `task` calls; every observed child emitted exactly 2. The
  kernel tree is built. The DOM gate saw `max_node` 1/2/5 because of **`read_layout` TimeoutError
  → `dom_error_streak` → C2 early-exit while the tree was still maturing** (6/7; `poll_stats ok=32
  dom_error=3`), plus 2/7 late/batched registration (S2-05 +116 s, S2-06 +120 s) and 1/7
  `root_k_pending` (S2-02).
- **cdp_unstable (3): crash during CDP open / early step** (`checks=null/root=null`, ~13 s wall).
- **injection (3): `precheck_stall` on read-only `cdp.eval("1")`** (`timeout_3.0s` ×2), **no submit
  dispatched** → no double-send.
- Decision: the indicated branch is **"DOM/root_k late + transient CDP read stall"** → recover the
  WS read path in-segment, **not** a prompt nudge (the model already fans out). No KPI changed.

## 2. Changes (harness-only; file:line)

- `test_reports/r17/_harness/stop_pilot_r17.py:1000-1144` — `_ReconnectingCdp` proxy yielded by
  `_cdp_session` (`:1146`): on a **read-only** `eval`/`cmd` timeout or connection-closed it reseeds
  the WS page cache (`rp.cache_page_from_json`) and reconnects (**cheap**: reseed ≤2 s, open ≤4 s,
  **max 1** per case, `R17_MAX_IN_SEGMENT_RECONNECTS`), then retries the read once. **`Input.*` is
  never retried** (single-submit preserved). No shared kernel/bridge restart, no wall extension.
  `proactive_reconnect` (`:1136`) for injection.
- `test_reports/r17/_harness/probe_r17.py:1068-1078` — bounded proactive reconnect between the two
  read-only liveness attempts (PRE-submit; submit untouched).
- `v4_common.py:397` + `run_r17_root_n21_v4.py:1088,1715` — `in_segment_reconnects` telemetry into
  the sample + SUMMARY + REPORT (informational, not part of the valid predicate).

KPI untouched: `NODE_MIN=10`, `LABEL_MIN=2`, `GATE_STABLE_POLLS=3`, `FLIP_WATCH_S=55`, identity,
`valid` predicate, `succeeded`≠stop, `completed→natural` single-listed.

**Regression caught & fixed mid-run:** the first n21 attempt (and a first case) blew the 118 s wall
because reconnect-on-*timeout* was expensive (~20 s/reconnect, doubled per poll). Fixed to cheap +
single-shot (`:1008-1009`), so a genuine renderer stall falls back to the original fast
`dom_error` early-exit. Post-fix: **zero** wall-timeouts in the final run.

## 3. Red-first (offline)

`_harness/redfirst_yield3_v4.py` → `_harness/redfirst_yield3_v4.json`: **verdict PASS**, red_ok=true,
green_ok=true (4 cases: nudge one-shot / reconnect bounded+cheap+no-shared-restart+conn-closed
recovery / inject no-double-send + precheck pre-submit / completed-valid-unchanged). `ast.parse`
OK on all modified files.

## 4. Smoke (`R17_YIELD3_SMOKE8`, 8 attempts / 2 segments)

**valid 3/8** (<6/8 gate → ran the authorized single n21 anyway). vs V14: **cdp_unstable 0**,
**injection 0**, **gate_not_reached 0**. `in_segment_reconnects`=0, `dom_error`=0 all cases. The 2
tree_short were **slow kernel child-spawn** (root 4 `task` calls but only 1–2 child sessions created
in 60 s; dbn==node → not registration-lag). Details: `_yield3/YIELD3_SMOKE8.md`.

## 5. n21 V15 (`R17_ROOT_N21V15`)

`UNDECIDABLE(insufficient_valid_samples)` — **valid_n=4, attempts=29, segments=8/8, wall=1650 s/3600 s,
natural=0, cache_fail=0, cdp_dead_consecutive=2.**

`invalid_by_class`:
- **`preflight_failed:kernel_api_200,...` = 17** (11 with bridge_healthy + 6 without) — **the kernel
  died ~2 s after each segment readiness** (readiness ok → first case `kernel_api_200` fails). This
  is **59 % of attempts** (17/29). Outside the harness tree/cdp/injection scope.
- `cdp_unstable` 3; `tree_short_model` 3; `stop_pilot_json_missing` 2.

Valid-sample metrics (n=4):
- `D_total_ms` p50=1086.2 / min=809.3 / max=1503.7 / mean=1145.2
- `identity_ms` 0 (instrument_consistency); `max_node` 10–13; `flip_wait_ms` p50=217.8 / max=249.5
- `in_segment_reconnects` total=3 (S1-04/05/06, each 1) — **fired but did not rescue** those
  slow-growth tree_short (not stale-WS), matching the diagnosis.
- `case_seconds` n=26 p50=3.7 / p95=83.7 / mean=20.3 (fast BLOCKED cases pull the mean down).

Four-value: `UNDECIDABLE` (valid<21 with budget/segments exhausted; no fifth value). STALL/TIMEOUT
folded here (none this run). `rc` never used as a conclusion. Artifacts:
`runs/R17_ROOT_N21V15/{SUMMARY.json,REPORT.md,samples.jsonl}`. Two earlier aborted launches are
archived: `_BLOCKED_N21V15_resourcepressure_*` (startup mem gate) and `_ABORTED_N21V15_*` (the
regression the fix removed); they are **not** part of this result.

## 6. Arithmetic + single next step

- Overall valid rate = 4/29 = **13.8 %**; among non-kernel-dead attempts = 4/12 = **33.3 %**.
- Effective attempt ceiling = 8 segments × 6 = **48** (the 60-attempt cap is unreachable). Even at
  0 % kernel-death, 48 × ~33 % ≈ **16 < 21**. So **two** levers are needed, but the binding one is:
- **Single next step: stabilize the kernel / subagent runtime across segment restart** (single
  guardian owns 23342; `launch_dev` attach-only, never spawn/contend a second kernel; verify kernel
  identity/lease — not just `/healthz` — before reuse). This single runtime-degradation symptom
  explains **both** the 59 % `kernel_api_200` deaths **and** the slow/no child-spawn behind the
  residual tree_short. Fix it, then re-baseline; if live yield is still ~33 %, the follow-on is the
  tree_short child-spawn latency (same runtime). **Not re-run here (no blind rerun).**

## 7. Cleanup

dev-70 own stack stopped precisely (`start_dev --stop`: dev + hsg killed; kernel 23342 already
down). Ports 5243/9403/23403/23342/8779 **FREE**; avail 13.1 GB. No runner/probe processes left. The
offset-70 standalone bridge supervisor on 8781 is **left as designed** (persistent, low-footprint;
not the shared bridge 8770). Shared kernel 23336 / shared bridge 8770 / Cherry 23333 / dev-77 /
other branches **untouched**. Fresh userData / kernel data / archives **not deleted**.

## 8. Identity

Leaf YIELD3 (R17-RERUN-V4), harness-only. **task_id: not exposed in-session** (launched as a leaf;
no Task-tool id available to this process to report). Evidence root:
`test_reports/r17_rerun_v4_20261122/_yield3/` and `.../runs/R17_ROOT_N21V15/`.
