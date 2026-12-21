# -*- coding: utf-8 -*-
"""F1 decision/learning concurrency laboratory (W72-E).

This package isolates the *decision thread* from the *learning thread* and
compares five architectures (B0-B4) under a controlled mock replay, so the
"busy-loop halves decision throughput" phenomenon can be measured and the
right decoupling strategy chosen.

Public surface
--------------
* :mod:`cui.f1.concurrency.int_estimator` -- int-keyed Beta-Bernoulli *performance
  mirror* of :class:`cui.f1.beta_bernoulli.LayeredBetaBernoulli` identical in
  math (proven by ``tests/test_f1_concurrency_mirror.py``), but keyed by a packed
  integer bucket so the hot path can avoid dict/string work.
* :mod:`cui.f1.concurrency.workload` -- deterministic mock replay (packed bucket
  ints + hit bits + faithful feature dicts) for reproducible measurement.
* :mod:`cui.f1.concurrency.ring` -- preallocated single-producer/single-consumer
  lock-free ring buffer (atomic index discipline under the CPython GIL).
* :mod:`cui.f1.concurrency.architectures` -- B0-B4 drivers.
* :mod:`cui.f1.concurrency.bench` -- the CLI orchestrator that writes run-scoped
  evidence (throughput/latency/CPU/RSS/allocation/sweeps/GIL probe).

No real kernel / bridge / Cherry is started here; this is a model-level replay
(``product_conclusion=NOT_RUN``, ``real_stack=False``), never a product verdict.
"""

from __future__ import annotations

import os
import sys

_MODULE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from .int_estimator import (  # noqa: E402
    BUCKET_SPACE,
    IntKeyedBetaBernoulli,
    bucket_index,
)
from .ring import SPSCRing  # noqa: E402
from .workload import Workload, make_workload  # noqa: E402

__all__ = [
    "BUCKET_SPACE",
    "IntKeyedBetaBernoulli",
    "bucket_index",
    "SPSCRing",
    "Workload",
    "make_workload",
]
