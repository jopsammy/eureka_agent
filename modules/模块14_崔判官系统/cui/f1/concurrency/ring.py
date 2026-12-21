# -*- coding: utf-8 -*-
"""Preallocated single-producer / single-consumer (SPSC) lock-free ring buffer.

Design (CPython-GIL atomicity)
------------------------------
CPython executes individual bytecodes under the GIL, but a *sequence* can be
preempted at ``sys.getswitchinterval()`` boundaries.  This ring is safe for the
single-producer/single-consumer case because of the publish order:

* producer: **store payload first**, then publish the new ``head`` (``head += 1``);
* consumer: read ``head`` (acquire), read payload at ``tail``, then advance ``tail``.

A preemption between payload store and ``head`` publish only means the consumer
simply does not see the item *yet* (it reads the old ``head``) — never a torn or
lost item.  A consumer advancing ``tail`` only after reading a published
``head`` guarantees it never reads an unpublished slot.  Under the GIL, no
bytecode-level reordering occurs, and the C-level ``array`` store/increment on
x86 provides the required store ordering.  ``tests/test_f1_concurrency_ring.py``
stress-verifies exactly-once delivery over a concurrent push/pop loop.

The buffer is a preallocated C ``array`` so the producer hot path
(:meth:`try_push`) performs **no Python allocation** (payloads are small-int
cached, and ``array`` element reads/writes return/reuse cached ints).
"""

from __future__ import annotations

from array import array


class SPSCRing:
    """Bounded SPSC ring; ``capacity`` must be a positive power of two."""

    __slots__ = ("capacity", "mask", "buf", "head", "tail", "_dropped")

    def __init__(self, capacity: int = 8192) -> None:
        if capacity <= 0 or (capacity & (capacity - 1)) != 0:
            raise ValueError("capacity must be a positive power of two")
        self.capacity = capacity
        self.mask = capacity - 1
        self.buf = array("i", bytes(capacity * 4))
        self.head = 0  # next write index (monotonic; not wrapped)
        self.tail = 0  # next read index (monotonic; not wrapped)
        self._dropped = 0

    # -- producer --------------------------------------------------------
    def try_push(self, value: int) -> bool:
        """Non-blocking push; returns ``False`` if full (item dropped, counted)."""

        h = self.head
        if h - self.tail >= self.capacity:
            self._dropped += 1
            return False
        self.buf[h & self.mask] = value
        self.head = h + 1  # publish
        return True

    # -- consumer --------------------------------------------------------
    def try_pop(self):
        """Non-blocking pop; returns ``None`` if empty."""

        t = self.tail
        if t == self.head:
            return None
        value = self.buf[t & self.mask]
        self.tail = t + 1  # release
        return value

    def pop_batch(self, max_n: int, out: list) -> int:
        """Drain up to ``max_n`` items into ``out`` (append); returns count."""

        t = self.tail
        h = self.head
        avail = h - t
        if avail <= 0:
            return 0
        m = avail if avail < max_n else max_n
        buf = self.buf
        mask = self.mask
        for _ in range(m):
            out.append(buf[t & mask])
            t += 1
        self.tail = t  # release
        return m

    # -- introspection ---------------------------------------------------
    def available(self) -> int:
        return self.head - self.tail

    def free(self) -> int:
        return self.capacity - (self.head - self.tail)

    @property
    def dropped(self) -> int:
        return self._dropped


__all__ = ["SPSCRing"]
