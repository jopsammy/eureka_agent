# YIELD3_DIAG — R17-RERUN-V4 / leaf YIELD3 (stage 1, read-only)

> Batch analyzed: `R17_ROOT_N21V14` (30 attempts / valid 9 / natural 2). Method: read-only join of
> `samples.jsonl` × per-case `stop_pilot.json` × kernel truth DB (`truth_eureka.db`) × cherry
> `agents.db` (`userData-70/Data/agents.db`). Machine detail: `_yield3/yield3_diag.json`.
> **All attributions below are evidence-backed candidates, not product conclusions** (popper-sword
> probing mode). No product/public/current-note/shared surface was touched.

## 0. Headline

**The model is NOT failing to fan out.** In every tree_short case with a resolved kernel session,
the root's **first assistant message emitted exactly 4 `task` tool calls**, and **every observed
child emitted exactly 2 `task` calls**. The kernel tree is fully built (4–16 registered
descendants). The DOM gate nevertheless saw `max_node` = 1/2/5 (<10) because of **read_layout
`TimeoutError` → `dom_error_streak` → C2 early-exit while the tree was still maturing**, plus one
`root_k` mapping lag and two late/batched registrations.

So the sanctioned prompt-nudge / child-prompt-strengthening branch is **not indicated** by the
evidence; the indicated branch is the **"DOM/root_k late + transient CDP eval stall"** branch:
extend/event-drive the wait by **recovering the WS read path in-segment** rather than lowering any
KPI threshold.

## 1. tree_short (7) — per-case field evidence

Common: `tree_prompt_style=parallel_v4`, `prompt_children=4`, `root_keepalive_style=segmented`,
`root_keepalive_n=25`, `NODE_MIN=10`, `LABEL_MIN=2` (frozen).

| case | seg | root first-turn `task` calls | children `task` results (child first-turn calls) | max_node | gate stop | first child registration |
|---|---|---|---|---|---|---|
| S2-02 | 2 | n/a (kernel never mapped) | n/a (`root.kernel=null`, `kernel_pending=true`) | 2 | none (`root_k_pending`) | +70 s (batch) |
| S2-05 | 2 | **4** | 3× ok (each **2**), 1 no-result | 1 | **dom_error_streak** (last_node=1) | **+116 s** (batch) |
| S2-06 | 2 | **4** | 4× ok (each **2**) | 1 | **dom_error_streak** (last_node=1) | **+120 s** (batch) |
| S4-02 | 4 | **4** | 4× ok (each **2**) | 2 | **dom_error_streak** (last_node=2) | +19 s (in time) |
| S6-03 | 6 | **4** | 4× ok (each **2**) | 2 | **dom_error_streak** (last_node=2) | +21 s (in time) |
| S7-04 | 7 | **4** | 4× ok (each **2**) | 5 | **dom_error_streak** (last_node=5) | +20 s (in time) |
| S8-03 | 8 | **4** + 2 retries | 4 ok + **1 failed (`task_failed`)** then retries (each **2**) | 5 | **dom_error_streak** (last_node=5) | +23 s; children 3/4/retries at +89/+106/+114/+119 s |

Field detail that pins the cause:

- `poll_stats` for S8-03 = `{ok:32, dom_error:3, cdp_error:0}`; `poll_errors` =
  `read_layout_error:TimeoutError:` at t≈33.8 s / 54.2 s / 74.6 s; each eval timeout ≈10 s and the
  per-poll `ensure_panel_open` snap timeout doubles the cost → ~20 s per stalled poll.
- `poll_trace` last OK was `node=5 … dbn=6` at t≈13.4 s, i.e. the DOM was **growing** when reads
  began timing out — not a genuinely short tree.
- `R17_PANEL_REFRESH` was **not** `kernel` (`knew=None` on every poll) and `registry_ahead` only
  fires at `dbn>=NODE_MIN`, so the registered-but-unrendered / late-registration case never
  triggered a refresh (chicken-and-egg).
- `cdp_post_ok=false` and slow pre-gate (S8-03 9 attempts / 51 s; S6-03 9 / 56 s; S2-05 8 / 46 s)
  co-occur → the CDP read face was the unstable element in several of these.

### Candidate attribution (tree_short)

| candidate | count | evidence |
|---|---|---|
| model no_fanout | **0/7** | root first-turn task calls = 4 in all resolved cases |
| partial (child did not fan out) | **0/7** | every observed child first-turn task calls = 2 |
| child failed → late root retry | 1/7 | S8-03 `task_failed`, retries at +89…+119 s |
| **DOM render late / eval stall → C2 early-exit** | **6/7** | `gate_stop=dom_error_streak`; `poll_errors` TimeoutError ×3; tree still growing |
| registration batched late (≥60 s) | 2/7 | S2-05 (+116 s) / S2-06 (+120 s) |
| root_k mapping lag | 1/7 | S2-02 `kernel_pending=true` through the gate |

## 2. cdp_unstable (3)

| case | seg | wall | checks/root present | reason |
|---|---|---|---|---|
| S4-03 | 4 | 12.8 s | none / none | `RuntimeError:cdp_unreachable: timed out` |
| S6-04 | 6 | 13.4 s | none / none | same |
| S7-05 | 7 | 13.0 s | none / none | same |

All three crash **during CDP open / early step** (`checks=null`, `root=null`, ~13 s wall), i.e.
before any injection/gate — a WS/HTTP DevTools face wedge. Pre-gate attempt counts vary (5/3/2).
**Candidate:** the per-case cached-page WS connect cannot recover a transiently unreachable
target; an in-segment cache **reseed + reconnect (bounded)** before declaring the segment dead is
indicated (the cache-reseed path already exists in `rp_v3.cache_page_from_json` but is not called
mid-case).

## 3. injection (3)

All three are `inject.phase=precheck_stall`, `submitted=false`, `attempts=2`:

```
steps = [inject_pre_liveness: step_timeout timeout_3.0s,
         inject_pre_liveness_retry: step_timeout timeout_3.0s]   reason=cdp_liveness_stall
```

`inject_pre_liveness` is a read-only `cdp.eval("1")`. The stall is the CDP/renderer read path, not
a focus/type/submit defect, and **no submit was ever dispatched** (no double-send risk observed).
**Candidate:** a bounded WS reseed + reconnect before the liveness retry would let injection
establish; submit must remain single (already enforced by `inject_retry_allowed`).

## 4. gate_not_reached (3) — context only

- S2-04: node=11/label=4/label≥2 seen, pause present, but `gate_stable_polls=2` (needed 3) — one
  poll short (near-miss).
- S2-03: tree reached node=11 only at t≈71 s (after `root_busy` fell); windows too tight vs the
  slow read face (`max_label=0`, fullscreen never entered).
- S7-06: node=10 only once, `max_label=0`, fullscreen never entered.
These are the same read-stall / late-tree family; recovering the read path may also lift some.

## 5. Other classes (not in fix scope, recorded for SUMMARY)

- `natural_completion` 2 (S1-04/S1-05): reported separately, **not KPI** (completed→natural),
  `max_node` 11/10 — the pause was not the stopping action.
- `preflight_failed:bridge_healthy` 2 (S1-02/S7-03): preflight `bridge_healthy=false`
  (`kernelChannel` not `up`) with kernel API 200 — bridge liveness flake at case start.
- `dom_flip_missing` 1 (S4-01): injected ok, tree ≥10, but no terminal DOM flip in the flip window.

## 6. Fix decision (stage-2 input)

Indicated branch = **DOM/root_k late + transient CDP eval stall**, implemented **harness-only**:

1. **ReconnectingCdp** wrapper in `stop_pilot_r17._cdp_session`: on a **read-only** `eval`/safe
   `cmd` `TimeoutError` / connection-closed, perform a **bounded** WS cache reseed
   (`rp.cache_page_from_json`) + reconnect (N≤`R17_MAX_IN_SEGMENT_RECONNECTS`, default 2), then
   retry **once**. **Never** retry `Input.*` (submit/insert) → no double-send. Records
   `in_segment_reconnects`.
2. This single mechanism also covers injection liveness (read-only eval) and the mid-case CDP
   stalls behind tree_short/gate_not_reached.
3. **No KPI change**: `NODE_MIN=10`, `LABEL_MIN=2`, `GATE_STABLE_POLLS=3`, `FLIP_WATCH_S=55`,
   identity, D-total distribution and the `valid` predicate are unchanged. `succeeded` is not a
   stop; `completed→natural` stays single-listed.

Red-first (offline) must prove: nudge once (no resubmit), reconnect bounded & no shared restart,
inject not double-sent, completed/valid unchanged.
