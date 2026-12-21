# -*- coding: utf-8 -*-
"""W72-E: each of B0-B4 runs, produces decision throughput and (for the learning
architectures) actually consumes observations; B4 (process) achieves full
coverage.  Small n to stay fast; not a performance benchmark.
"""

from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "modules", "模块14_崔判官系统")
)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.concurrency import architectures as A  # noqa: E402
from cui.f1.concurrency.workload import make_workload  # noqa: E402

N = 30000


def _wl():
    return make_workload(N, seed=7)


def test_b0_baseline_throughput():
    r = A.run_b0(_wl())
    assert r["n"] == N
    assert sum(r["samples_ns"]) > 0
    assert r["main_wall_s"] > 0


def test_b1_busy_learning_consumes_some():
    r = A.run_b1(_wl())
    assert r["learning"]["updates"] > 0


def test_b2_event_learning_consumes_some():
    r = A.run_b2(_wl())
    assert r["learning"]["updates"] > 0


def test_b3_ring_batch_consumes_some():
    r = A.run_b3(_wl(), ring_capacity=65536, batch=32)
    assert r["learning"]["updates"] > 0


def test_b4_process_full_coverage():
    r = A.run_b4(_wl())  # auto ring >= n -> no drops -> full coverage
    assert r["learning"]["updates"] == N
    assert r["ring"]["dropped"] == 0
    assert r["main_wall_s"] > 0


if __name__ == "__main__":
    test_b0_baseline_throughput()
    test_b1_busy_learning_consumes_some()
    test_b2_event_learning_consumes_some()
    test_b3_ring_batch_consumes_some()
    test_b4_process_full_coverage()
    print("arch tests OK")
