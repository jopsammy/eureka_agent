# -*- coding: utf-8 -*-
"""Live-learning hand-off for the signal-layer-v2 ``F1(q)`` policy (W75).

Form chosen: **B3** — a pre-allocated SPSC lock-free ring + an **event-driven**
batch consumer thread (W72-E table B / §4.1: "若要求单核 / 最低复杂度 / 零分配
热路径，B3 是最佳线程解").  Two hard rules from W69:

* the learner must be **event-driven** (``Event.wait``), never a busy loop
  (busy-spin halved decision throughput and blew p999 up to 14.6 ms);
* the decision hot path only does an O(1) ``try_push(int)`` into the ring —
  no lock, no per-step Python allocation beyond the ring's small-int code.

Wire encoding
-------------
An observation is ``(features, hit)``.  Because :class:`cui.f1.policy_v2.F1PolicyV2`
only needs the **bucket key** (``kept_fail_rate / dur_anom_recent / hawkes_lambda``)
plus the raw ``hawkes_lambda`` for its calibrator, we encode an observation as a
single int::

    code = bucket_id * 2 + hit_bit

The learner reconstructs a bucket-representative feature dict from a
pre-computed table (shared, read-only, zero allocation per update).  The bucket
key reconstructed from the representative is **identical** to the original
(verified by :func:`bucket_key_v2`), so the Beta update is exact.  The Hawkes
calibrator sees the bin-representative lambda (a documented quantisation).

Claim ceiling ``model-conditional``.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Mapping, Optional

from .concurrency.ring import SPSCRing
from .features_v2 import (
    DUR_ANOM_EDGES,
    HAWKES_SQUASH_EDGES,
    KEPT_FAIL_RATE_EDGES,
    bucket_key_v2,
    squash_lambda,
)

_N_RATE = len(KEPT_FAIL_RATE_EDGES) + 1
_N_DUR = len(DUR_ANOM_EDGES) + 1
_N_HAWKES = len(HAWKES_SQUASH_EDGES) + 1


def _bin_mid(edges: tuple, idx: int) -> float:
    """Representative value inside bin ``idx`` for monotone edges tuple."""

    lo = 0.0 if idx == 0 else float(edges[idx - 1])
    hi = 1.0 if idx >= len(edges) else float(edges[idx])
    return (lo + hi) / 2.0


def _bucket_id(i: int, j: int, k: int) -> int:
    return (int(i) * _N_DUR + int(j)) * _N_HAWKES + int(k)


def _build_feature_table() -> list:
    """Pre-compute one read-only feature dict per bucket id (zero-alloc observe)."""

    table: list = [None] * (_N_RATE * _N_DUR * _N_HAWKES)
    for i in range(_N_RATE):
        rate = _bin_mid(KEPT_FAIL_RATE_EDGES, i)
        for j in range(_N_DUR):
            dur = float(j)  # dur bins are integral 0 / 1 / >=2
            for k in range(_N_HAWKES):
                s = _bin_mid(HAWKES_SQUASH_EDGES, k)
                s = min(max(s, 0.0), 0.999)
                lam = s / (1.0 - s)  # inverse of squash_lambda
                feats = {
                    "kept_fail_rate": float(rate),
                    "dur_anom_recent": float(dur),
                    "hawkes_lambda": float(lam),
                }
                # self-check: representative must map back to the same bucket
                if bucket_key_v2(feats) != (i, j, k):
                    raise AssertionError(
                        "bucket table mismatch at (%d,%d,%d): %r"
                        % (i, j, k, bucket_key_v2(feats))
                    )
                table[_bucket_id(i, j, k)] = feats
    return table


_FEATURE_TABLE = _build_feature_table()


class LiveLearner:
    """Event-driven B3 consumer: drains the ring, calls ``arm.observe`` in batches."""

    def __init__(
        self,
        arm: Any,
        *,
        capacity: int = 8192,
        batch: int = 32,
        wake_interval_s: float = 0.05,
    ) -> None:
        self._arm = arm
        self._ring = SPSCRing(capacity)
        self._batch = max(1, int(batch))
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._wake_interval_s = max(0.005, float(wake_interval_s))
        self._lock = threading.Lock()
        self._thread = threading.Thread(
            target=self._run, name="f1-v2-learner", daemon=True
        )
        # metrics
        self._observed = 0
        self._batches = 0
        self._snapshots = 0
        self._cpu_s = 0.0
        self._last_snapshot: Optional[dict] = None
        self._error: Optional[str] = None
        self._started = False
        self._done = False

    # -- lifecycle -------------------------------------------------------
    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._thread.start()

    def close(self, timeout: float = 5.0) -> dict:
        """Stop the thread, drain the ring once more, return final stats."""

        if self._started and not self._done:
            self._stop.set()
            self._wake.set()
            self._thread.join(timeout=max(0.1, float(timeout)))
            self._done = True
        return self.stats()

    # -- producer hot path (O(1), no lock, no allocation) ----------------
    def submit(self, features: Mapping[str, Any], hit: bool) -> bool:
        i, j, k = bucket_key_v2(features)
        code = _bucket_id(i, j, k) * 2 + (1 if hit else 0)
        ok = self._ring.try_push(code)
        if ok:
            self._wake.set()
        return ok

    # -- consumer --------------------------------------------------------
    def _drain_once(self, out: list) -> int:
        n_total = 0
        while True:
            out.clear()
            n = self._ring.pop_batch(self._batch, out)
            if n <= 0:
                break
            arm = self._arm
            try:
                for code in out:
                    arm.observe(_FEATURE_TABLE[code >> 1], bool(code & 1))
                n_total += n
            except Exception as exc:  # noqa: BLE001 — never kill the producer
                self._error = "%s: %s" % (type(exc).__name__, exc)
        return n_total

    def _run(self) -> None:
        out: list = []
        cpu0 = time.process_time()
        while not self._stop.is_set():
            # Block (releases the GIL) until woken or the bounded interval
            # elapses — never a busy spin (W69 red-first: busy loop halves tput).
            self._wake.wait(self._wake_interval_s)
            self._wake.clear()
            n = self._drain_once(out)
            if n:
                self._observed += n
                self._batches += 1
                try:
                    self._last_snapshot = dict(self._arm.snapshot())
                    self._snapshots += 1
                except Exception as exc:  # noqa: BLE001
                    self._error = "%s: %s" % (type(exc).__name__, exc)
        # final drain after stop
        n = self._drain_once(out)
        if n:
            self._observed += n
            self._batches += 1
        try:
            self._last_snapshot = dict(self._arm.snapshot())
            self._snapshots += 1
        except Exception as exc:  # noqa: BLE001
            self._error = "%s: %s" % (type(exc).__name__, exc)
        self._cpu_s = time.process_time() - cpu0

    # -- introspection ---------------------------------------------------
    def stats(self) -> dict:
        with self._lock:
            return {
                "form": "B3-ring-event-driven",
                "observed": int(self._observed),
                "batches": int(self._batches),
                "snapshots": int(self._snapshots),
                "dropped": int(self._ring.dropped),
                "capacity": int(self._ring.capacity),
                "batch": int(self._batch),
                "cpu_s": round(float(self._cpu_s), 6),
                "error": self._error,
                "alive": bool(self._thread.is_alive()) if self._started else False,
            }

    def snapshot(self) -> Optional[dict]:
        return dict(self._last_snapshot) if self._last_snapshot is not None else None


__all__ = ["LiveLearner", "_FEATURE_TABLE"]
