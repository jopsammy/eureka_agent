"""f38-b v2 instrument (W47) — parallel, non-frozen rebuild of the three
defective measurement axes identified by the W45 audit.

This package does **not** touch the frozen artefacts (``execution/E2/J_FROZEN.md``,
``PREREG_*``, ``GROUP_CONTRACT``). It is an *instrument only*: it re-derives the
measurement machinery and produces comparison artefacts under
``modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w47_v2/``. It runs no live instance, never touches the
shared kernel / bridge / Cherry, and makes no product red/green claim.

Modules
-------
* :mod:`loss_metric`  — defect #1: existence -> *loss magnitude* ``L``.
* :mod:`reindex`      — defect #2: window-index gaps from filtered empty windows.
* :mod:`crash_model`  — defect #3: degenerate disaster label -> risk-conditioned
  crash generator with ``Y_phys`` (true disaster) vs ``Y_proxy`` (audit signal).
* :mod:`trace_source` — loaders that turn real f38-b traces into one session model.
* :mod:`compare`      — old-vs-new comparison on the same real windows.

All claims are capped at ``model-conditional`` / instrument-only. Nothing here is
"frozen" or product evidence.
"""

from __future__ import annotations

__all__ = [
    "loss_metric",
    "reindex",
    "crash_model",
    "trace_source",
    "compare",
]
