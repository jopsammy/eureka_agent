# -*- coding: utf-8 -*-
"""B4 shared-memory SPSC ring (decision process -> learner process).

This is the cross-process analogue of :class:`cui.f1.concurrency.ring.SPSCRing`.
The backing store is a :class:`multiprocessing.RawArray` (no Python-level lock);
the head/tail indices are :class:`multiprocessing.RawValue` ``q`` (int64).

Publish order (identical to the in-process ring)
------------------------------------------------
* producer: **store payload first**, then publish the new ``head``;
* consumer: read ``head``, read payload at ``tail``, then advance ``tail``.

x86 TSO caveat (non-portable)
-----------------------------
On x86/x86-64 the aligned 4-byte array store to the payload slot is not reordered
after the aligned 8-byte ``head`` store *at the hardware level in the observed
program order for this single-producer/single-consumer pattern* (TSO preserves
store-store order).  This is **not** portable to weaker memory models (ARM/POWER),
which would need explicit release/acquire barriers or ``multiprocessing.Queue``.
Any port to a non-x86 host **must** replace this primitive.  See
``E15/B4_ROLLOUT_W81.md`` §3.

``RawValue`` reads/writes of naturally aligned ctypes are atomic at the system
level on the supported CPython/x86-64 runtime; the version fence in
:mod:`q_snapshot` additionally rejects any torn multi-slot reads.

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import multiprocessing as mp

VERSION = "f1-b4-shared-ring/1.0.0"


class SharedRingError(RuntimeError):
    """Invalid ring construction / use."""


class SharedRing:
    """Cross-process bounded SPSC ring built on ``RawArray`` + ``RawValue``."""

    __slots__ = ("capacity", "mask", "buf", "head", "tail", "_dropped")

    def __init__(self, buf, head, tail, capacity: int) -> None:
        if capacity <= 0 or (capacity & (capacity - 1)) != 0:
            raise SharedRingError("capacity must be a positive power of two")
        if len(buf) != capacity:
            raise SharedRingError(
                "buffer length %d != capacity %d" % (len(buf), capacity)
            )
        self.capacity = int(capacity)
        self.mask = self.capacity - 1
        self.buf = buf
        self.head = head
        self.tail = tail
        self._dropped = 0

    # -- construction ----------------------------------------------------
    @classmethod
    def create(cls, capacity: int = 8192) -> "SharedRing":
        """Allocate fresh shared primitives (call only before ``Process.start``)."""

        if capacity <= 0 or (capacity & (capacity - 1)) != 0:
            raise SharedRingError("capacity must be a positive power of two")
        buf = mp.RawArray("i", capacity)
        head = mp.RawValue("q", 0)
        tail = mp.RawValue("q", 0)
        return cls(buf, head, tail, capacity)

    @classmethod
    def attach(cls, buf, head, tail, capacity: int) -> "SharedRing":
        """Wrap already-shared primitives (used inside the child process)."""

        return cls(buf, head, tail, capacity)

    # -- producer (decision process) ------------------------------------
    def try_push(self, value: int) -> bool:
        """Non-blocking push; ``False`` = full (dropped, counted).  No lock."""

        h = int(self.head.value)
        if h - int(self.tail.value) >= self.capacity:
            self._dropped += 1
            return False
        self.buf[h & self.mask] = int(value)
        self.head.value = h + 1  # publish
        return True

    # -- consumer (learner process) -------------------------------------
    def pop_batch(self, max_n: int, out: list) -> int:
        """Drain up to ``max_n`` items into ``out``; returns how many were read."""

        t = int(self.tail.value)
        h = int(self.head.value)
        avail = h - t
        if avail <= 0:
            return 0
        m = avail if avail < max_n else max_n
        buf = self.buf
        mask = self.mask
        for k in range(m):
            out.append(buf[(t + k) & mask])
        self.tail.value = t + m  # release
        return m

    # -- introspection ---------------------------------------------------
    def available(self) -> int:
        return int(self.head.value) - int(self.tail.value)

    @property
    def dropped(self) -> int:
        return int(self._dropped)


__all__ = ["VERSION", "SharedRing", "SharedRingError"]
