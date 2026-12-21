# R13.5c closure · Gap-filling ledger

> 2026-11-14 · R13.5c follow-up (targeted gap closure; no R14 optimisation).
> Disciplines: `popper-sword` → `popper-sword-coding` → `G0-zero-mask-meta-discipline-ritual`.
> **No new live case was run in this closure.** All numeric claims below are direct re-reads of
> persisted raw evidence (R13.5 P13 / R13.5b out) or offline replays with the **same** synthesizer.

## 1. Gap -> status

| # | Gap | Status | Evidence | Confidence |
|---|---|---|---|---|
| 1 | D_DOM second commit exact trigger | **UNDECIDABLE** (instrumentation design ready; no seq/longtask/trace) | `ddom_second_commit.md` | high (gap is real) |
| 2 | O2 replay + A_main delta | **NOT_REPLAYED / UNDECIDABLE** (protected-file refactor + A/B not run) | `o2_replay.md` | high (control-flow evidence) |
| 3 | G5 bridge `/api/session/status` | **UNDECIDABLE(零观测)** + executable 3-point probe | `g5_bridge_kernel.md` | high |
| 4 | G8 truth → synth replay | **CLOSED(mechanism-level)**: truth-only replay yields start but **no finish**; live-equivalent idle yields finish | `g8_synth_replay.md`, `../closure/g8_synth_replay.json` | high (offline replay of real truth DB) |
| 5 | guard face | **CLOSED(definition)**: old guard (terminal_record) 0/21; prokaryon-native guard (truth terminal event) **21/21 PASS** | `guard_face.md`, `../closure/guard_face.json` | high |
| 6 | post_idle case20 tail | **CLOSED(mechanism-level)**: 766.5 ms = SSE `kernel_eof` reconnect 579.5 (75.6%) + reconnect→idle 185 (24.1%) + idle→stop_end 2 (0.3%); 3/4 tails = 1200 ms fallback | `post_idle_tail.md`, `../closure/post_idle_tail.json` | high |
| 7 | commit→paint max 308.5 | **CLOSED(segment-level)**: 308.5 = commit→observer 53.6 (17.4%) + observer→paint 254.9 (82.6%); exact 254.9 ms main-thread cause UNDECIDABLE | `commit_to_paint.md`, `../closure/commit_to_paint.json` | high (segment) / UNDECIDABLE (cause) |

## 2. Unclosed / UNDECIDABLE (explicit)

- D_DOM second commit: `seq=null` (env off), no chrome trace, no longtask observer, no post-commit update observer. Executable minimal observation in `ddom_second_commit.md`.
- O2: `kernelTreeDescendants` (`EurekaAgentService.ts:6595`) serial before `stopGovernanceChild` (`:6621`); O3 retained; A_main delta UNDECIDABLE.
- G5 bridge endpoint: zero observation; kernel endpoint contradictory (P10 n=1 false / R13.5b n=21 busy_pre true).
- commit→paint 254.9 ms main-thread cause: needs longtask/trace (same D_DOM instrumentation).
- post_idle 3/4 fallback tail: mechanism = 1200 ms max-age fallback; exact reason the idle event was absent in those 3 cases is UNDECIDABLE (no per-case SSE log for them in the captured frame_delta).

## 3. Time wall / resources

- R13.5c closure: **0 live case** -> no new wall. Historical R13.5b slices 377.2/386.7/389.7/445.6 s remain recorded in `../incidents/R13_5B_INCIDENTS.md`.
- Resources at reconnaissance: avail 13,856 MB (floor 6144); ports 4096/8770/8771/23336 free; 23333 Cherry untouched.
- No process was killed by name; no shared surface restarted.

## 4. Files

- `post_idle_tail.json` / `.md`
- `commit_to_paint.json` / `.md`
- `g8_synth_replay.json` / `.md`
- `guard_face.json` / `.md`
- `ddom_second_commit.md`
- `g5_bridge_kernel.md`
- `o2_replay.md`
- scripts: `../analysis/post_idle_tail.py`, `commit_to_paint.py`, `g8_synth_replay.py`, `guard_face.py`
