# R9 T0 V-P probes (f27 / W1-β)

Read-only machine-driven live-test (MDLT) probe assets for R9. They observe the running dev
instance; they never start/stop dev, kernel or bridge, never build, never write product code,
tests, `public/` or any anchor.

- Instance: `dev-14` (offset 14) — **CDP 9347 / vite 5187 / api 23347**.
- Defaults: `R9_CDP_PORT=9347` (vite port derives to `5173 + (cdp - 9333)`); override with
  `R9_VITE_PORT`, `R9_PAGE_URL_SUBSTR`, `R9_KERNEL_BASE`.
- Discipline inherited from `AGENTS.md` §4.13 / §4.15 / §4.16 + craft manual
  `10_机器活测与对账手册.md` (C-2-1 instrument self-check, C-2-2 red-first, C-2-3 false-red).

## Assets

| File | Purpose | Writes |
|---|---|---|
| `cdp_common.py` | Env/ports, page discovery, minimal CDP client, bounded poll, deadline, HTTP JSON with content-type assertion, red-first helper, no-window spawn helper | nothing |
| `intent_timeline.py` | Root-phase / ghost / intent-key / real-cube DOM timeline | `probes/out/*.json` |
| `delay_injection.py` | `__R9_GHOST_REVEAL_DELAY_MS__` arm injection (0/150/500/3000 ms) + ghost/real first-seen | `probes/out/*.json` |
| `cross_turn_probe.py` | Kernel truth scan of `task` tool parts → same child resumed across parent turns; optional read-only cherry DB join | `probes/out/*.json` |
| `v2a_calibration.py` | **R9-P (2026-10-27)**: single-run root-phase calibration conductor (prompt injection + 50–100 ms sampling + timing ring) | `probes/out/*.json` |
| `v2b_ghost_cases.py` | **R9-P (2026-10-27)**: 6-case ghost conductor (replacement / start-before-reveal / timeout / restored / governance / concurrency2) | `probes/out/v2b_*.json` |
| `prelive_gate.py` | **G-T2b batch (2026-10-27)**: read-only pre-live gate — renderer bundle fingerprint + `timeOrigin` + HMR evidence | `probes/out/*.json` |

## Common invariants

- **Never product red/green.** Every payload carries `product_verdict: "not_evaluated"`.
  Instrument verdicts are `observed` / `observed_partial` / `undecidable` / `no_dev` (plus
  `hook_missing` for delay injection). `observed` means **every required criterion matched**;
  `observed_partial` means every required criterion was evaluable but at least one did **not**
  match — it is explicitly **not a pass** (`criteria_failed` lists them). Closure still belongs
  to V-A / GN-004 / human.
- **Anchor 0 ⇒ `undecidable`**, never "not rendered". A zero-hit selector is an instrument
  fault until proven otherwise (D-B5-1). `anchor_hit` requires an **R9 core anchor**
  (`data-r9-entry-chip` / `data-r9-entry-phase` / `data-r9-root-phase`); cluster nodes alone
  must not pass an old build (P1-14).
- **Instrument self-check** (`cdp_connected` / `anchor_hit` / `injection_retrievable` for CDP
  probes; `kernel_reachable` / `sessions_n` / `messages_n` for cross-turn). Any failure ⇒
  `undecidable`.
- **Baseline CDP 9333 is refused** unless `--allow-baseline` (or `R9_ALLOW_BASELINE=1`) is
  passed explicitly; the refusal exits with code 2 and never contacts the page.
- **Bounded everything**: `--deadline` hard-capped at 120 s (default 115 s) for the legacy
  probes, 300 s for V2a/V2b (240/290 s defaults), 60 s for the pre-live gate; `HARD_TICK_CAP`,
  per-call CDP/HTTP timeouts, connections always closed, child processes only via
  `spawn_py()` with `creationflags=0x08000000` (no visible window).
- **Verdicts are pure functions** (`classify*`, `analyze_arm`, `summarize`, `detect_reuse`,
  `judge_*`, `classify_gate`), so the offline red-first proof exercises exactly the code that
  runs live.

## 1) `intent_timeline.py`

Purpose: measure when the root entrance phase and the ghost appear/disappear relative to an
injected `performance.now()` anchor, and whether a per-delegation real cube appears.

```
python intent_timeline.py --deadline 115 --interval 0.1
python intent_timeline.py --interval 0.05 --out out/intent.json
```

Anchors recorded (first-seen / last-seen, relative to T0):

| Anchor | Primary selector | Fallback |
|---|---|---|
| root phase | `[data-r9-root-phase]` value | readable text `准备中` / `接入中` (trigger tip / body text) |
| ghost | `[data-r9-ghost]` (key = **`data-r9-intent-key`**) | — |
| intent key | `[data-r9-intent-key]` | — |
| real cube | `[data-r9-node-id]` | `[data-cluster-node]` (node id = `data-r9-session-id` when present) |

Output also contains: `root_phase_timeline` (value changes + source), `ghost_lifecycles`
(first/last per key), `real_nodes`, `baseline_real_ids`, `new_real_ids`,
`per_delegation_cube_appeared` (baseline diff; `null` when no real node was ever visible),
`time_origin_values`, `reload_or_hmr_detected`.

Criteria:
- `status = undecidable` if CDP/page not reachable, injection readback ≠ nonce, **all anchor
  universe hits = 0**, or `performance.timeOrigin` changed mid-run (reload / HMR).
- `per_delegation_cube_appeared` is only meaningful when `real_node` was seen; a `false` with a
  zero-hit real selector means **undecidable**, not "no cube".
- `ghost_replacement_pairing` is reported as `not_determinable_from_dom` — per-key pairing
  between a disappearing ghost and a new real node needs the intent/start frames (T2/T3), not DOM.

### R9-P revision (2026-10-27) — two-mode phase + applicability

The old wording above is preserved verbatim. The following is what changed and why:

- **`anchor_hit` is now bound to r9 anchors only** (old text said "all anchor universe hits =
  0"; the universe included the always-present legacy trigger, so a zero-r9 page could look
  green). New rule: `r9Hits` (entry chip / entry phase / root phase / ghost / intent key /
  node id / pending intents / cluster node) max must be > 0.
- **Two-mode phase**: panel closed ⇒ `[data-r9-entry-phase]` (`phase_source = entry_chip`);
  panel open ⇒ `[data-r9-root-phase]` on `[data-cluster-panel-root]` (`phase_source =
  panel_root`) **and** the entry chip is read in the same payload for cross-validation
  (`phase_cross_check`). Note: `[data-r9-root-phase]` also exists on the TriggerShell, so its
  presence is **not** proof that the panel is open — only `[data-cluster-panel-root]` is.
- **Panel-closed applicability**: `panel_open`/`panel_open_any` is recorded; ghost/node DOM
  criteria collapse to `not_applicable` when the panel was never open (trap ⑦). The always
  resident `[data-r9-entry-pending]` chip is reported separately (`entry_pending_timeline`,
  `ghost_ever_seen_basis = entry_pending_chip`) but never substitutes for the DOM count.
- **Timing ring**: `window.__R9_INTENT_TIMINGS__` (host contract, FIFO ≤50, `Date.now()` ms) is
  read read-only and bounded. Output: `timings` + `intent_to_start_ms` / `start_to_dom_ms`
  P50/P95. Fewer than 2 samples ⇒ `null` + `insufficient_samples`; a missing ring ⇒ the
  timing judgements stay undecidable and are **never** green.
- **Instrument self-check** now also reports `phase_source` (`entry_chip|panel_root|none`).

### G-T2b revision (2026-10-27) — ring scope + field names

- **P0-2 ring scope**: the ring is snapshotted **before** sampling (`ring_snapshot`:
  `count` + existing `intentKey` / `childKernelSessionId` sets + `t0`). All ring judgements
  consume only entries that are new for this run or whose `intentAt`/`startAt` is ≥ t0
  (`scope_ring`). A merged old-intent/new-start entry keeps only its in-scope timestamp, so an
  old `intentAt` can never enter an `intent→start` delta. Output: `ring_scope` +
  `timings.excluded_stale`.
- **Field names**: ghost key = `data-r9-intent-key` (`data-r9-ghost` is the constant `"1"`);
  node id = `data-r9-session-id` when present else `data-cluster-node`; state is read from
  `data-state` first, `data-cluster-state` second (`nodeAttrProbe` records what was seen).
- **Ring `intentAt` is optional**: a start without a prior intent is recorded start-only; the
  probe never uses it as an `intent→start` sample.
- **Pairing**: `start` frames carry `childSessionId`; the probe pairs a new node by
  `childSessionId` first (`basis = ring_child_session_id`), then node kernel attr, then the
  read-only cherry DB.

## 2) `delay_injection.py`

Purpose: prove/deny that P-1's reveal-delay hook is actually read, by injecting four delay arms.

```
python delay_injection.py --delays 0,150,500,3000 --arm-seconds 18 --deadline 115
```

Per arm: set `window.__R9_GHOST_REVEAL_DELAY_MS__ = <delay>`, read back (injection self-check),
then sample. The probe **does not send a prompt**; the live conductor drives one delegation
while arms run. The original value is restored at the end.

`hook_status`:
- `hook_present` — `window.__R9_GHOST_HOOK__` / `data-r9-ghost-hook` exists, or the delay var was
  already defined before the probe touched it.
- `hook_dom_present_var_absent` — r9 DOM anchors exist but no readable hook ⇒ **undecidable**
  (the var may be ignored).
- `hook_missing` — no r9 DOM anchors at all ⇒ **`hook_missing`**, never green.
- `undecidable` — set/readback mismatch.

`delay_sensitivity` reports raw `delta_ms` between the fastest and slowest arm and
`effect_consistent_with_delay` (≥30 ms gap = "consistent"); this is an **observation**, not a
product pass. If fewer than two arms see a ghost, it is `null` / `unknown`.

## 3) `cross_turn_probe.py`

Purpose: find the same child session being resumed by `task_id` across parent turns.

```
python cross_turn_probe.py --deadline 115 --max-sessions 60
$env:R9_KERNEL_BASE="http://127.0.0.1:4096"; python cross_turn_probe.py
```

Read-only sources: `GET /session`, `GET /session/{id}/message`, and (if readable)
`%APPDATA%/EurekaAgentDev/Data/agents.db` `sessions` table via `mode=ro`.

Extraction accepts both historical input forms: object `{"task_id": "ses_..."}` and a JSON
string. Reported per reuse group: `child`, `uses`, `parents`, `first_ms`, `again_ms`,
`first_parent`, `again_parent`, `multi_turn_same_parent`, `cross_parent`, occurrences.
`visibility[]` reports `visible_in_current_turn` against the parent's latest user message
(`basis = kernel_turn_boundary`; `unknown` if no user message).

Criteria:
- Kernel unreachable ⇒ `no_dev`; SPA HTML fallback (`content-type: text/html`) ⇒ `undecidable`
  (manual §二 trap: undefined kernel paths return a fake 200 HTML page).
- `sessions_n == 0` or `messages_n == 0` ⇒ `undecidable` (instrument never observed).
- Cherry DB missing/locked/schema-less ⇒ `cherry_db_unavailable` + error, **never guessed**.

## 4) `v2a_calibration.py`

Purpose: calibrate the root entrance phase end-to-end before V2b, on the real delegation path.

```
python v2a_calibration.py                       # 240 s deadline (hard cap 300 s)
python v2a_calibration.py --deadline 120 --interval 0.075
python v2a_calibration.py --prompt "..." --no-panel
python v2a_calibration.py --allow-baseline      # refuse CDP 9333 unless explicitly allowed
python v2a_calibration.py --selftest-judge
```

Steps: CDP connect → instrument self-check (R9 core anchor hits > 0, `timeOrigin` recorded) →
open the panel (ghost/node DOM lives there; recorded as `opened_by_probe`) → **bounded idle wait
(P1-15)** → **capture the baseline + ring snapshot after idle and at the injection instant**
(`baseline.basis = pre_injection`; residual ghost/pending or a non-idle composer ⇒ `undecidable`
before injection) → inject one Chinese prompt via **native setter + `input` + `Enter`** (fallback:
send button; the path is recorded) → sample every 50–100 ms → **read the prompt echo / kernel
nonce AFTER the sampling window** (P1-19) → read the scoped timing ring.

Output: phase transition sequence with probe-T0 ms, whether `preparing/working/idle` each
appeared, ghost first-visible ms and real-node first appearance **relative to the injection T0**
(`t0.injection.metric_t0_basis = injection`), `intent→start` and `start→DOM` P50/P95,
`ring_scope`, the four-part instrument self-check, `reload_or_hmr_detected`,
`injection_retrievable` (DOM echo **or** kernel-side retrieval of the nonce).

`product_verdict` is always `not_evaluated`; `status` is `observed|undecidable|no_dev`.
A CDP-9333 run without `--allow-baseline` is **refused** (`refused=true`, exit code 2).

## 5) `v2b_ghost_cases.py`

Purpose: six per-case conductors for the ghost protocol. Each case is independently runnable
and independently machine-judged.

```
python v2b_ghost_cases.py --case replacement
python v2b_ghost_cases.py --case all              # serial, <= 290 s, allot <= 45 s each
python v2b_ghost_cases.py --case concurrency2 --delay-ms 800 --case-window 30
python v2b_ghost_cases.py --selftest-judge        # RED+GREEN for every case's criteria
```

| Case | Injection / trigger | Required machine criteria (support in italics) |
|---|---|---|
| `replacement` | reveal delay **800 ms**, one delegation | intent observed (scoped); ghost visible; `ghost=0` + pending=0 **and** not a timeout removal **and** last ghost ≤ startAt + tol; real ≥ 1 vs pre-injection baseline; node id == start `childSessionId` |
| `start_before_reveal` | reveal delay **3000 ms**, one delegation | intent observed (scoped); start earlier than 3000 ms; ghost never in DOM **and** pending=0 **and** no removal evidence |
| `timeout` | default 150 ms reveal + `GHOST_TIMEOUT_MS=1200` | timeout injected; ghost revealed; final `ghost=0`/pending=0; attribution: start **known-absent** (ring present, 0 new starts) + survival ≥ timeout−tol + no cancel evidence |
| `restored` | natural `restored=true` start | new restored start in ring; no ghost at/after the restored start, pending 0, no timeout removal |
| `governance` | governance-family prompt | governance evidence (gov DOM or ledger growth); ghost always 0; *zero new intent frames* |
| `concurrency2` | one prompt asking for **2 parallel** subagents | **DOM `[data-r9-ghost]` ≥ 2**; ≥2 new starts + final 0 + no timeout removal; *ring ≥2 intents*; *chip-vs-DOM pending (support, n/a when the DOM does not mount the ghost)* |

Every case: opens/verifies the panel → **waits (bounded) for an idle entrance chip** →
captures the **pre-injection baseline + ring snapshot at the injection instant** (P0-3) →
asserts **no residual ghost/pending** (else `undecidable`, nothing injected) → sets the
`__R9_GHOST_*` variables with readback → injects the prompt → samples immediately → **does the
echo/kernel readback after the sampling window** (P1-19) → reads the ring **scoped to this case**
(`ring_scope`) → restores the injected variables → writes `probes/out/v2b_<case>_<ts>.json`.
The series also excludes any ghost key that already existed before injection.

> **P0-3**: all ring/DOM evidence must be scoped to the window that starts at the injection
> instant. A snapshot taken before `wait_for_idle` lets the previous turn's intent/start/ghost
> leak into this case (false green in 4/6/1, false red in 3).

> **Injection values must be positive.** The product hook reads `positive(...)` only
> (`useClusterIntentBridge.ts` L191-200), so `0` is ignored. `--delay-ms 0` therefore means
> "do not inject; use the product default (150 ms)". The timeout case injects
> `__R9_GHOST_TIMEOUT_MS__ = 1200`; `restored` / `governance` inject no delay at all.

Verdict semantics (P1-6): `observed` only when **every required criterion matched**;
`observed_partial` when all required were evaluable but some did not match (explicitly not a
pass, `criteria_failed` lists them); `undecidable` when a required criterion is not evaluable,
a scenario precondition was not produced, or an instrument self-check failed; `no_dev` when
nothing was observed. Each criterion carries `matched/evaluable/precondition/basis`.
`product_verdict` is always `not_evaluated`.

## 6) `prelive_gate.py` (G-T2b P1-13)

Purpose: read-only gate before any live round — prove the renderer bundle and the run window.

```
python prelive_gate.py --observe 10
python prelive_gate.py --allow-baseline
python prelive_gate.py --selftest-judge
```

Records `performance.timeOrigin` / nav type, a deterministic **bundle fingerprint**
(`performance.getEntriesByType('resource')` JS entries: path + query shape with `?t=<ts>`
normalised + encoded/decoded sizes, plus `document.scripts`; sha256 over canonical JSON), and a
second sample after `--observe` (default 5 s, cap 60 s). `undecidable` if the fingerprint is
empty, `timeOrigin` changed, HMR URLs appeared (`?t=`, `hot-update`, `@vite/client`), or the
resource set changed inside the window. This probe sends no prompt and writes only its JSON.

> **P2 caveat**: `?t=` is normalised, so the fingerprint cannot prove **past** HMR — the gate
> only proves the window is quiet **now**. The payload therefore sets
> `hmr_history_not_self_proving: true`; run a controlled reload before the gate.

## Red-first requirement

Every new or modified judgement must be proven able to go red before it is used to pass
(`AGENTS` §4.13, craft C-2-2 two-run):

```
python intent_timeline.py --selftest-judge
python delay_injection.py --selftest-judge
python cross_turn_probe.py --selftest-judge
python v2a_calibration.py --selftest-judge
python v2b_ghost_cases.py --selftest-judge
python prelive_gate.py --selftest-judge
```

GREEN = synthetic positive fixture must pass the judgement; RED = counterfactual expectation
must raise `AssertionError`. Both must print `pass` (`"ok": true`). Live runs without a stored
red-first record must not be used to claim green. Live closure additionally requires the
4-step load-bearing proof (RED → GREEN → ablation back to red → restore green) at V-A.

## Recompute / verification commands

```
python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py prelive_gate.py
python intent_timeline.py --selftest-judge
python delay_injection.py --selftest-judge
python cross_turn_probe.py --selftest-judge
python v2a_calibration.py --selftest-judge
python v2b_ghost_cases.py --selftest-judge
python prelive_gate.py --selftest-judge

# baseline refusal (offline, no connection attempted)
$env:R9_CDP_PORT="9333"; python v2a_calibration.py --deadline 2   # refused=true, exit 2

# static discipline checks
Select-String -Path *.py -Pattern "CREATE_NO_WINDOW|0x08000000"
Select-String -Path *.py -Pattern "while True"
Select-String -Path *.py -Pattern "Deadline|HARD_TICK_CAP|remaining\(\)"
Select-String -Path *.py -Pattern "9333|baseline_guard"
```

`while True` appears only inside `bounded_poll` / the CDP read loop, both guarded by
`HARD_TICK_CAP` / cancellation + socket close. The V2a/V2b conductors add **no** new
`while True`; they use `bounded_poll` / `bounded_poll_until` with deadlines (V2a default
240 s / cap 300 s, V2b 45 s per case / 290 s total / cap 300 s, gate default 20 s / cap 60 s).

## Known traps (do not relearn the hard way)

1. **DOM text has no separator** — adjacent `span`s concatenate (`#0`+`18:19:18` → `#018`).
   Counts/equality are trustworthy; regex parsing of concatenated text is not.
2. **rAF is throttled when the window is unfocused/minimized (~1 Hz)**. Movement/animation
   judgements are instrument-false-red. For pure DOM presence this probe is unaffected, but
   do not derive frame timing from it. (Manual §二 trap ⑰.)
3. **HMR pollution** — a hot update can reset module state mid-run. `timeOrigin` is checked
   every tick; a change forces `undecidable` and the live window must be frozen before V1/V2.
4. **Anchor hit 0 is never a product red.** The probe emits `undecidable`; check the selector
   against the current DOM first.
5. **Natural ghost window is 40–200 ms** — it is not a stable observation window. Only injected
   delays may be used to judge reveal behaviour (HD3 / D-B5-1 lesson).
6. **`performance.now()` is per-page.** After reload it restarts; T0-relative numbers are only
   valid while `timeOrigin` is unchanged.
7. **A closed cluster panel** still leaves `[data-cluster-tree-trigger]`; only the panel/node
   selectors go to 0. Do not treat "panel closed" as "page broken".
8. **Shared kernel/bridge** (4096 / 8770) are machine-wide: this probe only reads them, does not
   restart them; a concurrent branch may change `/session` contents between ticks.
9. **`[data-r9-root-phase]` is not a panel-open signal** (R9-P): P-4 also puts it on the
   TriggerShell. Panel presence is `[data-cluster-panel-root]` only.
10. **`[data-cluster-node]` is the node element; do not assume its state attribute.** Read
    `data-state` first and `data-cluster-state` second; node id is `data-r9-session-id` when the
    V leaf has landed, else `data-cluster-node` (`nodeAttrProbe` records what was measured).
11. **The timing ring may be absent or unscoped** (G-T2b): `window.__R9_INTENT_TIMINGS__` is a
    host contract, and a run shares the same page ring with earlier cases. Always snapshot and
    scope it; stale entries must never satisfy a case. Ring `intentAt` is optional (start-only
    frames) — never use them as `intent→start` samples.
12. **Ghost/node DOM only exists inside the panel** — a panel-closed sample is
    `not_applicable`, not "ghost absent".
13. **`data-r9-ghost` is the constant `"1"`** (G-T2b) — the ghost key is `data-r9-intent-key`.
    Using `data-r9-ghost` as a key collapses every ghost into one lifecycle.
14. **The baseline CDP port (9333) is refused** unless `--allow-baseline`; the offset instance
    (default 9347) is the only target. The payload records `cdp_port` so a mis-targeted run is
    visible after the fact.
15. **A ghost removal may be a timeout/cancel, not a replacement.** `data-r9-ghost-removal`
    ∈ `replaced|restored|cancelled|timeout` (replaced/restored vanish same-frame and may be
    unobservable); "final ghost=0" alone is not evidence of replacement.
16. **Evidence must start at the injection instant, not at panel open** (P0-3). A snapshot taken
    before `wait_for_idle` makes the previous turn's frames satisfy this case (false green in
    restored/concurrency/replacement, false red in timeout). Snapshot + node/ghost baseline after
    idle; assert no residual ghost; inject; then sample.
17. **A slow kernel must not eat the observation window** (P1-19). Prompt echo / kernel nonce
    retrieval runs AFTER sampling; `injection_retrievable` is still a required self-check.
