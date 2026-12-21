"""f38-b W1-B bench skeleton (experiment-bench contract + runnable skeleton).

This package is an *instrument* only. It can:

  * load an ``rd-trace-1.0.0`` JSONL trace,
  * dispatch a discrete arm (S0 / S1 / S2 / oracle-positive / random-negative),
  * materialise per-decision records carrying the ``GROUP_CONTRACT §4`` fields.

It does **not** run any outcome ablation and produces **no** product red/green.
All self-check artefacts are labelled "器械自检，非产品结论".

Deterministic arms are pure functions ``(trace, seed, fault_point) -> decision
sequence`` (INV-P3); the ``random`` control is a seeded RNG so it is also
reproducible given the same seed.
"""

from __future__ import annotations

__all__ = [
    "trace_loader",
    "arms",
    "bench",
    "fixture",
]
