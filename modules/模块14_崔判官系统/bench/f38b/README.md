# f38-b W1-B · bench skeleton (`bench/f38b/`)

**器械自检用的实验台骨架，非产品结论。** This package is an *instrument*:
it loads an `rd-trace-1.0.0` JSONL trace, dispatches a discrete arm, and emits
per-decision records carrying the `GROUP_CONTRACT §4` fields. It does **not** run
any outcome ablation and produces **no** product red/green.

## Scope (what it does)

| Module | Role |
|---|---|
| `trace_loader.py` | Load `rd-trace-1.0.0` JSONL; group events into windows of steps; enforce feature-leakage guard (`features` ⊆ `POLICY_FEATURE_KEYS`, truth keys raise `LeakageError`). |
| `arms.py` | Pure decision functions: `S0` (idle), `S1` (fixed point, bench-simulated), `S2` (deterministic every-k / every-B), `oracle` (idealised full density + pre-fault safe point), `random` (seeded, density-matched negative control). Deterministic arms are `(trace, seed, fault_point) → decision sequence` pure functions (INV-P3). |
| `bench.py` | Materialise `§4` records, validate required fields, evaluate `coverage` watermark, assert `counted ⟺ persisted ∧ verified`, and assert INV-P3 two-run equality. |
| `fixture.py` | Deterministic synthetic trace fixture (2 sessions × 3 windows × 4 steps) for the self-check. |
| `selfcheck.py` | Instrument self-check runner; emits a run-scoped evidence dir labelled "器械自检，非产品结论". |

## §4 required fields emitted per record

`window_index`, `step.seq`, `decision_event`, `bytes`, `counted`, `verified`,
`emitted`, `coverage`, `trigger_id`, `propensity`, `consent_ref`, `features`.

Additive provenance keys (`arm`, `session_id`, `persisted`, `bench_simulated`,
`idealized`, `sampled`) never replace the required ones. `propensity` is always
`null` in this wave (S3 randomisation is off; forging a propensity is rejected).

## Run the instrument self-check (non-formal evidence)

```powershell
python "D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\selfcheck.py"
```

It writes `evidence/tasks/f38/f38b_w1_bench_selfcheck_<UTC>/` containing
`fixture_trace.jsonl`, `selfcheck_report.json`, `SUMMARY.md`, and `records/<arm>.jsonl`,
all labelled "器械自检，非产品结论".

- **rc ≠ product conclusion.** This is an instrument self-check; for any *formal*
  run, go through `tests/_harness/test_entry_adapter.py`.
- Time wall: in-script code-level deadline (≤60 s); bounded loops; RSS well under
  1 GB. No long sleep, no spawning of visible windows.

## What it deliberately does NOT do

- No outcome ablation (no `coverage@loss`, no `density`/cost verdict, no
  "oracle > random/S0" effect).
- No 6-class fault injection outcomes (crash / write_interrupt / storage_window /
  silent_corruption / event_loss / total_loss) — that is phase-3 execution.
- No `九成` / threshold / `覆盖率` claim: `J` is not frozen (pending H2).
- No product wiring: `cui/core/**` and the product path are untouched.

See `execution/E3/BENCH_DESIGN.md` for the full design (paired protocol, fault
framework, oracle/random construction, self-check criterion) aligned to
`GROUP_CONTRACT §4/§5/§6`.
