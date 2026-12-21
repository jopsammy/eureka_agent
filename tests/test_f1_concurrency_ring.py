# -*- coding: utf-8 -*-
"""W72-E: SPSC lock-free ring must deliver every item exactly once, in order,
under a concurrent producer/consumer (CPython GIL atomic-index discipline)."""

from __future__ import annotations

import os
import sys
import threading
import time

_MODULE_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "modules", "模块14_崔判官系统")
)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.concurrency.ring import SPSCRing  # noqa: E402


def test_ring_rejects_non_power_of_two():
    for bad in (0, 3, 100, 1000):
        try:
            SPSCRing(bad)
        except ValueError:
            continue
        raise AssertionError("capacity %d should be rejected" % bad)


def test_ring_basic_fifo():
    r = SPSCRing(8)
    for i in (1, 2, 3):
        assert r.try_push(i)
    assert r.try_pop() == 1
    assert r.try_pop() == 2
    assert r.try_push(4)
    assert r.try_pop() == 3
    assert r.try_pop() == 4
    assert r.try_pop() is None


def test_ring_overflow_drops_and_counts():
    r = SPSCRing(4)
    ok = [r.try_push(i) for i in range(6)]
    assert ok == [True, True, True, True, False, False]
    assert r.dropped == 2
    assert r.available() == 4


def test_ring_concurrent_exactly_once_in_order():
    cap = 256
    n = 200_000
    ring = SPSCRing(cap)
    produced = list(range(n))
    consumed = []
    done = threading.Event()

    def producer():
        for v in produced:
            while not ring.try_push(v):
                time.sleep(0)  # backpressure: retry when full
        done.set()

    def consumer():
        got = 0
        deadline = time.time() + 20.0
        while got < n and time.time() < deadline:
            v = ring.try_pop()
            if v is None:
                time.sleep(0)
                continue
            consumed.append(v)
            got += 1
        return got

    t = threading.Thread(target=producer)
    t.start()
    got = consumer()
    t.join(timeout=10)
    assert not t.is_alive()
    assert got == n, "lost items: got %d / %d" % (got, n)
    assert consumed == produced  # exactly once, in order


if __name__ == "__main__":
    test_ring_rejects_non_power_of_two()
    test_ring_basic_fifo()
    test_ring_overflow_drops_and_counts()
    test_ring_concurrent_exactly_once_in_order()
    print("ring tests OK")
