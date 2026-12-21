# R13.5c — Group Contract (middle-layer / group lead)

> 2026-11-14 · R13.5c independent group lead (does not reuse R13.5 / R13.5a / R13.5b leads).
> Disciplines loaded: `popper-sword` → `popper-sword-coding` → `G0-zero-mask-meta-discipline-ritual` (lelouch).
> **Not entering R14 optimisation. Not changing N++ default. Not writing `public/`.**

## 1. Scope

Close the remaining un-split `B_render` segments with **direct timestamps**, and complete the
semantic/time/instrumentation ledger for every `A_main` segment. Produce the merged
R13.5 + R13.5a + R13.5b + R13.5c report.

**Non-goals**: renderer optimisation; N++ default change; contract/public change; R14.

## 2. Evidence base (read-only)

| Input | Use |
|---|---|
| `test_reports/f34/r13_5b/out/p10_b_new_r135b_*/timeline.json` (21) | per-sample **renderer marks** (`stream`, `store_pre/post`, `render_start/end`, `label_*`, `iso_layout`, `commit`, `paint`), `t_ui`, `frame_emit` |
| `test_reports/f34/r13_5b/analysis/per_sample_r135b.json` (21) | per-sample **A_main sub-legs** (`decide_to_kind`, `kind/gov/truth/busy`, `preflight`, `pre_dispatch_est`, `A_main_kernel`, `first_poll_to_frame`) |
| `test_reports/f34/r13_5b/harness/dev51_r135b_stdout.log` | source of `F20 terminal frame emitted {atMs}` |
| `cherry-studio-v1.9/src/.../EurekaAgentService.ts` | instrumentation / O2 / O3 control-flow evidence |

Recompute script: `analysis/recompute_direct.py`. No new live sample was run in R13.5c;
the numbers below are a **direct re-read of the already-instrumented raw marks** (not a
residual decomposition). This is why identity closes to 0.0 ms.

## 3. Frozen segment definitions (no residual inference)

```
B_render = t_ui - t_frame_emit
  = frame→stream + stream→store_pre + store_pre→store_post + store_to_commit + commit→DOM
    frame→stream        = marks.stream     - frame_emit          # EurekaAgentService.ts:5583 -> AgentSessionMessages.tsx:390
    stream→store_pre    = marks.store_pre  - marks.stream        # clusterTerminalFactsStore.ts:286
    store_pre→post      = marks.store_post - marks.store_pre     # clusterTerminalFactsStore.ts:293
    store_to_commit     = marks.commit     - marks.store_post    # ClusterTreeTrigger.tsx:1607
    commit→DOM (t_ui)   = t_ui             - marks.commit        # probe MutationObserver flip
  sub-split of render_end→commit:
    render_end→label_end       (subtree render)
    label_end→label_layout     (label layout solve, dominant)
    label_layout→iso_layout    (iso/canvas layout)
    iso_layout→commit          (layout effects -> commit; ~0)

A_main = t_frame_emit - t_decide
  = decide→kind + preflight + pre_dispatch + A_main_kernel + post_idle
    decide→kind   = per_sample.decide_to_kind
    preflight     = per_sample.preflight   (kind / gov / truth / busy are measured sub-spans; busy ⊆ truth)
    pre_dispatch  = per_sample.pre_dispatch_est
    A_main_kernel = per_sample.A_main_kernel  (bridge interrupt→idle; sub-interval, NOT total core time)
    post_idle     = per_sample.first_poll_to_frame  (SSE idle latency + confirm tick)
```

**Rules**
1. Each segment is the difference of two direct timestamps. A missing mark → `null` + explicit
   `null_reason`; never a fabricated `0`.
2. Per-sample **endpoint consistency** is asserted. Drift > 1.5 ms raises `AssertionError` (red-first).
   Note: the 5-term sum is a **telescoping/definitional** check (identically 0); it proves
   "no missing mark / endpoints aligned", **not** semantic correctness. Semantic support =
   mark monotonicity 21/21 + non-negative segments + per-mark provenance (file:line).
3. `p50`/`p95` of a total is **not** the sum of segment `p50`/`p95`. Composition charts use the
   actual median/p95/max sample stacks and mean per-sample shares.
4. `A_main_kernel` / `pre_dispatch_est` are upstream-derived (R13.5b `per_sample_r135b.json`);
   R13.5c re-reads but does not re-derive them.

## 4. Ownership vocabulary

- `core` — prokaryon kernel semantics / kernel-side evaluation.
- `companion` — bridge / U0 adapter / governance preflight / truth-status legs.
- `renderer` — cherry renderer / React commit / layout.
- `measurement` — IPC/bootstrap/probe clock/observer/scheduling artefacts.

Per-segment owner map: `analysis/summary_r135c.json` → `brender.owner` / `amain.owner`.

## 5. Acceptance

- B_render endpoint consistency: n=21, max abs err ≤ 1.5 ms (measured 0.0; **definitional**).
  Semantic support: mark monotonicity 21/21 + non-negative segments 21/21 + provenance.
- A_main endpoint consistency: n=21, max abs err ≤ 1.5 ms (measured 1.04 raw / 1.0 rounded).
- Every reported segment carries p50/p95/min/max/n + owner + semantics + file-level provenance.
- Unobservable items (D_DOM second commit, G5 bridge endpoint, G8 synth replay, guard face) are
  reported as `UNDECIDABLE` with an explicit gap; never as 0 / green.
- Time walls (if any live case is run): single ≤120 s, slice ≤300 s, ≤3 cases/slice, stall 30 s,
  code-level watchdog; a slice projected >300 s is split.
- GN-004 independent review; no self-approval; no "fully closed" claim.

## 6. Residuals (declared, not hidden)

- No fresh randomised live slice was run in this round (see `report.md` §7); R13.5c numeric
  evidence is the direct re-read of R13.5b's 21 samples (sequential order 1→21, 4 independent
  stacks, no arm switching).
- O2 replay not applied in code (see `gaps/o2_replay.md`); impact on A_main is bounded to
  `decide_to_kind` and its delta is UNDECIDABLE.
- D_DOM second-commit trigger / G5 bridge endpoint / G8 synth replay / guard face: UNDECIDABLE
  with boundaries (see `gaps/`).
