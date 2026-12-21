# -*- coding: utf-8 -*-
"""B4 double-buffered q snapshot (learner process -> decision process).

Protocol (seqlock-flavoured, publish-by-pointer-flip)
-----------------------------------------------------
Two pre-allocated ``RawArray('d', n)`` q tables plus:

* ``versions[2]`` — per-buffer monotonic publish version (int64);
* ``active``     — index of the buffer that is safe to read (int32);
* ``seq``        — global publish counter (int64);
* ``published``  — ``1`` once a *learner-produced* snapshot exists.

Writer (single learner process)::

    inactive = 1 - active
    fill bufs[inactive]
    versions[inactive] = ++seq            # data is now fully written
    active = inactive                     # atomic publish (pointer flip)

Reader (single decision process)::

    loop:
        a0 = active; v0 = versions[a0]; value = bufs[a0][k]
        a1 = active; v1 = versions[a0]
        if a0 == a1 and v0 == v1: return (v0, value)

A data/version/publish ordering race can only make the reader **retry**
(``a0 != a1`` or ``v0 != v1``), never return a half-written buffer.  Bounded
retries -> :class:`TornSnapshotError` (never silently return garbage).

Seeding vs publish: the decision side seeds the cold-start q into the buffer for
availability, but ``published`` stays ``0`` until the learner publishes its own
snapshot.  ``published == 0`` therefore means "no *learned* snapshot yet", which
is what the fail-closed-to-S0 check keys on (see :mod:`process_learner`).

x86 TSO caveat: the atomic pointer/version stores rely on x86-64 TSO; weak memory
models need explicit barriers (documented in ``E15/B4_ROLLOUT_W81.md`` §3).

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import multiprocessing as mp
import time

VERSION = "f1-b4-q-snapshot/1.0.0"

#: Consistency contract (W84): the decision side reads the most recently
#: **published** snapshot, so q lags the learner by at most one wake cycle
#: (``learner_process`` wake interval, default 50 ms).  Callers that require a
#: bounded-error read can poll :meth:`QSnapshot.wait_for_version` /
#: ``ProcessLearner.wait_for_publish``.  This is a documented semantic, not a
#: per-step strong consistency guarantee.
MAX_LAG_WAKE_CYCLES = 1


class TornSnapshotError(RuntimeError):
    """The reader could not obtain a consistent snapshot within its retry budget."""


class QSnapshot:
    """Double-buffered q table with a version fence + atomic active pointer."""

    __slots__ = (
        "n",
        "_bufs",
        "_versions",
        "_active",
        "_seq",
        "_published",
        "torn_retries",
    )

    def __init__(self, bufs, versions, active, seq, published, n: int) -> None:
        if len(bufs) != 2:
            raise ValueError("QSnapshot needs exactly two buffers")
        self.n = int(n)
        self._bufs = bufs
        self._versions = versions
        self._active = active
        self._seq = seq
        self._published = published
        self.torn_retries = 64

    # -- construction ----------------------------------------------------
    @classmethod
    def create(cls, q0, *, seed_only: bool = False) -> "QSnapshot":
        """Allocate shared primitives and (optionally) seed buffer 0 with ``q0``.

        ``seed_only=True`` writes ``q0`` for *availability* but leaves
        ``published == 0`` (no learner-produced snapshot yet).
        """

        n = len(q0)
        bufs = [mp.RawArray("d", n), mp.RawArray("d", n)]
        versions = mp.RawArray("q", 2)
        active = mp.RawValue("i", 0)
        seq = mp.RawValue("q", 0)
        published = mp.RawValue("b", 0)
        snap = cls(bufs, versions, active, seq, published, n)
        if q0 is not None:
            snap.write(q0, mark_published=not bool(seed_only))
        return snap

    @classmethod
    def attach(cls, bufs, versions, active, seq, published, n: int) -> "QSnapshot":
        return cls(bufs, versions, active, seq, published, n)

    # -- writer (learner process) ---------------------------------------
    def write(self, q, *, mark_published: bool = True, barrier=None) -> int:
        """Publish a full q table; returns the new version.

        ``barrier`` (optional, in-process test hook — e.g. ``threading.Barrier``)
        is awaited **after** the inactive buffer is fully written and **before**
        the version store / active-pointer flip.  It is an explicit fence point
        that lets a red-first test force the dangerous interleaving and prove the
        reader never observes a half-written buffer.  It is not a cross-process
        CPU memory barrier; on weak-memory hosts replace the primitive (see the
        module docstring).
        """

        if len(q) != self.n:
            raise ValueError("q length %d != snapshot size %d" % (len(q), self.n))
        a = int(self._active.value)
        inactive = 1 - a
        buf = self._bufs[inactive]
        for k in range(self.n):
            buf[k] = float(q[k])
        if barrier is not None:
            barrier.wait()
        new_v = int(self._seq.value) + 1
        self._versions[inactive] = new_v
        self._seq.value = new_v
        self._active.value = inactive  # atomic pointer flip / publish
        if mark_published:
            self._published.value = 1
        return new_v

    # -- reader (decision process) --------------------------------------
    def read_bucket(self, k: int):
        """Consistently read one bucket; returns ``(version, q_value)``."""

        if k < 0 or k >= self.n:
            raise IndexError("bucket %d out of range [0,%d)" % (k, self.n))
        for _ in range(self.torn_retries):
            a0 = int(self._active.value)
            v0 = int(self._versions[a0])
            value = self._bufs[a0][k]
            a1 = int(self._active.value)
            v1 = int(self._versions[a0])
            if a0 == a1 and v0 == v1:
                return v0, value
        raise TornSnapshotError(
            "q snapshot torn after %d retries (bucket=%d)" % (self.torn_retries, k)
        )

    def read(self):
        """Consistently read the full q table; returns ``(version, list)``."""

        n = self.n
        for _ in range(self.torn_retries):
            a0 = int(self._active.value)
            v0 = int(self._versions[a0])
            buf = self._bufs[a0]
            vals = [buf[i] for i in range(n)]
            a1 = int(self._active.value)
            v1 = int(self._versions[a0])
            if a0 == a1 and v0 == v1:
                return v0, vals
        raise TornSnapshotError(
            "q snapshot torn after %d retries" % (self.torn_retries,)
        )

    # -- metadata --------------------------------------------------------
    def version(self) -> int:
        # W84: a seed-only snapshot (``published == 0``) is **not** a learned
        # snapshot.  Reporting version 0 avoids the "version>=1 means published"
        # traphole; readiness must key on :meth:`published` / ``is_ready``.
        if not self.published():
            return 0
        a = int(self._active.value)
        return int(self._versions[a])

    def published(self) -> bool:
        return bool(int(self._published.value))

    def wait_for_version(self, min_version: int, *, timeout_s: float = 1.0,
                         poll_s: float = 0.001) -> int:
        """Block until the active snapshot version is ``>= min_version``.

        Provides an explicit consistency upgrade for callers that cannot accept
        the documented ``MAX_LAG_WAKE_CYCLES == 1`` lag.  Returns the observed
        version; raises :class:`TimeoutError` when the deadline elapses (never
        silently returns a stale version as if it were fresh).
        """

        target = int(min_version)
        deadline = time.monotonic() + max(0.0, float(timeout_s))
        interval = max(0.0, float(poll_s))
        while True:
            current = self.version()
            if current >= target:
                return current
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    "q snapshot version %d not reached within %.3fs (current=%d)"
                    % (target, timeout_s, current)
                )
            if interval:
                time.sleep(interval)


__all__ = ["VERSION", "MAX_LAG_WAKE_CYCLES", "QSnapshot", "TornSnapshotError"]
