# -*- coding: utf-8 -*-
"""Five decision/learning architectures B0-B4 (W72-E).

Each ``run_*`` drives the *same* deterministic :class:`Workload` and returns a
metrics dict:

* ``samples_ns`` — per-step decision hot-path latency (ns), preallocated array;
* ``main_wall_s`` — wall time of the decision loop only (→ decision throughput);
* ``learning`` — learner updates, CPU seconds, wall seconds, CPU % of a core;
* ``ring`` — pushed / consumed / dropped (hand-off health);
* ``rss_delta_bytes`` — RSS delta across the run.

Decision hot path (all archs): read the cached predictive mean ``q = qtable[b]``
(identity map ``p = q`` per F1_SPEC §5.2), then hand the ``(bucket, hit)``
observation to the learner through the arch-specific channel.

B0 — baseline: decision only, no learner (observations discarded).
B1 — busy-loop learning thread (``while True: check()``), never blocks → GIL hog.
B2 — event-driven learning thread blocking on ``queue.Queue`` (releases GIL).
B3 — decoupled threads + preallocated SPSC ring + **batch** updates; hot path
     zero-lock / zero-allocation.
B4 — independent learning **process** (multiprocessing) via a shared-memory ring;
     bypasses the GIL; learner publishes a q-table the decision process refreshes.
"""

from __future__ import annotations

import multiprocessing as mp
import queue
import threading
import time
from array import array

from .int_estimator import BUCKET_SPACE, IntKeyedBetaBernoulli
from .ring import SPSCRing


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------
def _rss_bytes():
    try:
        import psutil  # type: ignore

        return int(psutil.Process().memory_info().rss)
    except Exception:
        try:
            import ctypes

            class _PMC(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.c_ulong),
                    ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = _PMC()
            pmc.cb = ctypes.sizeof(_PMC)
            ctypes.windll.psapi.GetProcessMemoryInfo(
                ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb
            )
            return int(pmc.WorkingSetSize)
        except Exception:
            return None


def _make_est() -> IntKeyedBetaBernoulli:
    return IntKeyedBetaBernoulli()


def _new_samples(n: int) -> array:
    return array("q", bytes(8 * n))


def _pack(bucket: int, hit: int) -> int:
    return bucket * 2 + hit


# ---------------------------------------------------------------------------
# B0 — baseline: decision only (no learner)
# ---------------------------------------------------------------------------
def run_b0(workload, *, n: int | None = None, record_latency: bool = True):
    n = workload.n if n is None else n
    est = _make_est()
    qtable = est.qtable()
    buckets = workload.buckets
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    acc = 0.0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += qtable[buckets[i]]
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += qtable[buckets[i]]
    t_end = time.perf_counter()
    rss1 = _rss_bytes()
    return {
        "arch": "B0",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": 0,
            "consumed": 0,
            "cpu_s": 0.0,
            "wall_s": 0.0,
            "cpu_pct": 0.0,
            "mode": "none",
        },
        "ring": {"pushed": 0, "consumed": 0, "dropped": 0},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
    }


# ---------------------------------------------------------------------------
# B1 — busy-loop learning thread (GIL hog)
# ---------------------------------------------------------------------------
def _busy_learner(est, ring, stop, stats, recompute_every=256):
    cpu0 = time.thread_time()
    wall0 = time.perf_counter()
    updates = 0
    since = 0
    try:
        while True:
            v = ring.try_pop()
            if v is None:
                if stop.is_set():
                    break  # drained the backlog after the producer finished
                continue  # BUSY: never yields voluntarily beyond GIL switching
            est.observe_int(v >> 1, v & 1)
            updates += 1
            since += 1
            if since >= recompute_every:
                est.recompute_qtable()
                since = 0
    finally:
        est.recompute_qtable()
        stats["cpu_s"] = time.thread_time() - cpu0
        stats["wall_s"] = time.perf_counter() - wall0
        stats["updates"] = updates


def run_b1(workload, *, n: int | None = None, record_latency: bool = True,
           ring_capacity: int = 8192, recompute_every: int = 256):
    n = workload.n if n is None else n
    est = _make_est()
    qtable = est.qtable()
    buckets = workload.buckets
    hits = workload.hits
    ring = SPSCRing(ring_capacity)
    stop = threading.Event()
    stats = {}
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    th = threading.Thread(
        target=_busy_learner, args=(est, ring, stop, stats, recompute_every), daemon=True
    )
    th.start()
    acc = 0.0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += qtable[buckets[i]]
            ring.try_push(_pack(buckets[i], hits[i]))
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += qtable[buckets[i]]
            ring.try_push(_pack(buckets[i], hits[i]))
    t_end = time.perf_counter()
    stop.set()
    th.join(timeout=10.0)
    # drain remaining so the learner's update count reflects all pushes
    while ring.try_pop() is not None:
        pass
    rss1 = _rss_bytes()
    return {
        "arch": "B1",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": stats.get("updates", 0),
            "consumed": stats.get("updates", 0),
            "cpu_s": round(stats.get("cpu_s", 0.0), 4),
            "wall_s": round(stats.get("wall_s", 0.0), 4),
            "cpu_pct": round(
                100.0 * stats.get("cpu_s", 0.0) / max(stats.get("wall_s", 1e-9), 1e-9), 1
            ),
            "mode": "busy",
        },
        "ring": {"pushed": n, "consumed": ring.available() + stats.get("updates", 0),
                 "dropped": ring.dropped},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
        "thread_alive_after_join": th.is_alive(),
    }


# ---------------------------------------------------------------------------
# B2 — event-driven learning thread (blocking queue, releases GIL)
# ---------------------------------------------------------------------------
def _event_learner(est, q, stop, stats, recompute_every=256):
    cpu0 = time.thread_time()
    wall0 = time.perf_counter()
    updates = 0
    since = 0
    try:
        while True:
            if stop.is_set():
                try:
                    v = q.get_nowait()  # drain backlog, then exit
                except queue.Empty:
                    break
            else:
                try:
                    v = q.get(timeout=0.05)  # BLOCKS -> GIL released while waiting
                except queue.Empty:
                    continue
            est.observe_int(v >> 1, v & 1)
            updates += 1
            since += 1
            if since >= recompute_every:
                est.recompute_qtable()
                since = 0
    finally:
        est.recompute_qtable()
        stats["cpu_s"] = time.thread_time() - cpu0
        stats["wall_s"] = time.perf_counter() - wall0
        stats["updates"] = updates


def run_b2(workload, *, n: int | None = None, record_latency: bool = True,
           queue_maxsize: int = 8192, recompute_every: int = 256):
    n = workload.n if n is None else n
    est = _make_est()
    qtable = est.qtable()
    buckets = workload.buckets
    hits = workload.hits
    qbuf = queue.Queue(maxsize=queue_maxsize)
    stop = threading.Event()
    stats = {}
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    th = threading.Thread(
        target=_event_learner, args=(est, qbuf, stop, stats, recompute_every), daemon=True
    )
    th.start()
    acc = 0.0
    dropped = 0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += qtable[buckets[i]]
            try:
                qbuf.put_nowait(_pack(buckets[i], hits[i]))
            except queue.Full:
                dropped += 1
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += qtable[buckets[i]]
            try:
                qbuf.put_nowait(_pack(buckets[i], hits[i]))
            except queue.Full:
                dropped += 1
    t_end = time.perf_counter()
    stop.set()
    # nudge the blocking get() so the thread observes the stop flag promptly
    try:
        qbuf.put_nowait(-1)
    except queue.Full:
        pass
    th.join(timeout=10.0)
    rss1 = _rss_bytes()
    return {
        "arch": "B2",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": stats.get("updates", 0),
            "consumed": stats.get("updates", 0),
            "cpu_s": round(stats.get("cpu_s", 0.0), 4),
            "wall_s": round(stats.get("wall_s", 0.0), 4),
            "cpu_pct": round(
                100.0 * stats.get("cpu_s", 0.0) / max(stats.get("wall_s", 1e-9), 1e-9), 1
            ),
            "mode": "event",
        },
        "ring": {"pushed": n, "consumed": stats.get("updates", 0) + 1,
                 "dropped": dropped},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
        "thread_alive_after_join": th.is_alive(),
    }


# ---------------------------------------------------------------------------
# B3 — decoupled threads + SPSC ring + batch updates (zero-lock/zero-alloc hot path)
# ---------------------------------------------------------------------------
def _batch_learner(est, ring, stop, stats, batch, recompute_every):
    cpu0 = time.thread_time()
    wall0 = time.perf_counter()
    updates = 0
    since = 0
    scratch = []
    try:
        while True:
            scratch.clear()
            got = ring.pop_batch(batch, scratch)
            if got == 0:
                if stop.is_set():
                    break  # drained the backlog after the producer finished
                # empty: yield the GIL briefly so the producer runs; not a busy spin
                time.sleep(0)
                continue
            for v in scratch:
                est.observe_int(v >> 1, v & 1)
            updates += got
            since += got
            if since >= recompute_every:
                est.recompute_qtable()
                since = 0
    finally:
        est.recompute_qtable()
        stats["cpu_s"] = time.thread_time() - cpu0
        stats["wall_s"] = time.perf_counter() - wall0
        stats["updates"] = updates


def run_b3(workload, *, n: int | None = None, record_latency: bool = True,
           ring_capacity: int = 8192, batch: int = 32, recompute_every: int = 256):
    n = workload.n if n is None else n
    est = _make_est()
    qtable = est.qtable()
    buckets = workload.buckets
    hits = workload.hits
    ring = SPSCRing(ring_capacity)
    stop = threading.Event()
    stats = {}
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    th = threading.Thread(
        target=_batch_learner,
        args=(est, ring, stop, stats, batch, recompute_every),
        daemon=True,
    )
    th.start()
    acc = 0.0
    pushed = 0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += qtable[buckets[i]]
            if ring.try_push(_pack(buckets[i], hits[i])):
                pushed += 1
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += qtable[buckets[i]]
            if ring.try_push(_pack(buckets[i], hits[i])):
                pushed += 1
    t_end = time.perf_counter()
    stop.set()
    th.join(timeout=10.0)
    rss1 = _rss_bytes()
    return {
        "arch": "B3",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": stats.get("updates", 0),
            "consumed": stats.get("updates", 0),
            "cpu_s": round(stats.get("cpu_s", 0.0), 4),
            "wall_s": round(stats.get("wall_s", 0.0), 4),
            "cpu_pct": round(
                100.0 * stats.get("cpu_s", 0.0) / max(stats.get("wall_s", 1e-9), 1e-9), 1
            ),
            "mode": "batch/%d" % batch,
        },
        "ring": {"pushed": pushed, "consumed": stats.get("updates", 0),
                 "dropped": ring.dropped},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
        "thread_alive_after_join": th.is_alive(),
    }


# ---------------------------------------------------------------------------
# B4 — independent learning PROCESS (multiprocessing, bypasses GIL)
# ---------------------------------------------------------------------------
def _process_learner(shm_buf, shm_head, shm_tail, shm_qtable, shm_update_count,
                     shm_stop, shm_ready, capacity, mask, batch, recompute_every):
    """Child process: drain the shared ring, learn, publish q-table."""
    est = _make_est()
    scratch = []
    shm_ready.value = 1  # signal the parent that the learner is warm
    since = 0
    updates = 0
    while True:
        if shm_stop.value:
            h = shm_head.value
            t = shm_tail.value
            if h - t <= 0:
                break
        t = shm_tail.value
        h = shm_head.value
        avail = h - t
        if avail <= 0:
            time.sleep(0)  # not a busy spin: brief yield
            continue
        m = avail if avail < batch else batch
        scratch.clear()
        for k in range(m):
            scratch.append(shm_buf[(t + k) & mask])
        shm_tail.value = t + m
        for v in scratch:
            est.observe_int(v >> 1, v & 1)
        updates += m
        since += m
        if since >= recompute_every:
            est.recompute_qtable()
            qt = est.qtable()
            for k in range(BUCKET_SPACE):
                shm_qtable[k] = qt[k]
            since = 0
    est.recompute_qtable()
    qt = est.qtable()
    for k in range(BUCKET_SPACE):
        shm_qtable[k] = qt[k]
    shm_update_count.value = updates


def _next_pow2(x: int) -> int:
    p = 1
    while p < x:
        p <<= 1
    return p


def run_b4(workload, *, n: int | None = None, record_latency: bool = True,
           ring_capacity: int | None = None, batch: int = 32, recompute_every: int = 256,
           refresh_period: int = 1024, head_publish_every: int = 64, child_cpu_idx=None):
    n = workload.n if n is None else n
    est = _make_est()
    local_q = list(est.qtable())  # decision thread's zero-alloc local copy
    buckets = workload.buckets
    hits = workload.hits
    if ring_capacity is None:
        ring_capacity = _next_pow2(max(16, min(n, 1 << 20)))
    if ring_capacity <= 0 or (ring_capacity & (ring_capacity - 1)) != 0:
        raise ValueError("b4 ring_capacity must be a positive power of two")
    no_full = ring_capacity >= n  # then the producer never needs to read tail
    mask = ring_capacity - 1
    shm_buf = mp.RawArray("i", ring_capacity)
    shm_head = mp.RawValue("q", 0)
    shm_tail = mp.RawValue("q", 0)
    shm_qtable = mp.RawArray("d", BUCKET_SPACE)
    shm_update_count = mp.RawValue("q", 0)
    shm_stop = mp.RawValue("b", 0)
    shm_ready = mp.RawValue("b", 0)
    for k in range(BUCKET_SPACE):
        shm_qtable[k] = local_q[k]
    proc = mp.Process(
        target=_process_learner,
        args=(shm_buf, shm_head, shm_tail, shm_qtable, shm_update_count, shm_stop,
              shm_ready, ring_capacity, mask, batch, recompute_every),
        daemon=True,
    )
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    proc.start()
    # Wait for the child to become warm so spawn latency does not masquerade as
    # drops/backlog (fair concurrency measurement).
    _wait0 = time.perf_counter()
    while not shm_ready.value and (time.perf_counter() - _wait0) < 5.0:
        time.sleep(0.001)
    try:
        import psutil  # type: ignore

        pchild = psutil.Process(proc.pid)
    except Exception:
        pchild = None

    head = 0
    pushed = 0
    acc = 0.0
    t_start = time.perf_counter()
    if no_full:
        # Fast path: ring holds all observations, so no per-step tail read and
        # the head index is published in batches (amortised shared-memory cost).
        pub_counter = 0
        if record_latency:
            for i in range(n):
                t0 = pc()
                acc += local_q[buckets[i]]
                shm_buf[head & mask] = _pack(buckets[i], hits[i])
                head += 1
                pub_counter += 1
                if pub_counter >= head_publish_every:
                    shm_head.value = head
                    pub_counter = 0
                if (i + 1) % refresh_period == 0:
                    for k in range(BUCKET_SPACE):
                        local_q[k] = shm_qtable[k]
                samples[i] = pc() - t0
        else:
            for i in range(n):
                acc += local_q[buckets[i]]
                shm_buf[head & mask] = _pack(buckets[i], hits[i])
                head += 1
                pub_counter += 1
                if pub_counter >= head_publish_every:
                    shm_head.value = head
                    pub_counter = 0
                if (i + 1) % refresh_period == 0:
                    for k in range(BUCKET_SPACE):
                        local_q[k] = shm_qtable[k]
        pushed = n
    else:
        for i in range(n):
            t0 = pc() if record_latency else 0
            acc += local_q[buckets[i]]
            tail = shm_tail.value
            if head - tail < ring_capacity:
                shm_buf[head & mask] = _pack(buckets[i], hits[i])
                head += 1
                shm_head.value = head
                pushed += 1
            if (i + 1) % refresh_period == 0:
                for k in range(BUCKET_SPACE):
                    local_q[k] = shm_qtable[k]
            if record_latency:
                samples[i] = pc() - t0
    t_end = time.perf_counter()
    shm_head.value = head  # final publish so the child drains everything
    shm_stop.value = 1
    child_cpu0 = None
    child_cpu1 = None
    if pchild is not None:
        try:
            child_cpu1 = pchild.cpu_times()
        except Exception:
            child_cpu1 = None
    proc.join(timeout=10.0)
    if pchild is not None:
        try:
            child_rss = pchild.memory_info().rss
        except Exception:
            child_rss = None
    else:
        child_rss = None
    # final q refresh after join
    for k in range(BUCKET_SPACE):
        local_q[k] = shm_qtable[k]
    rss1 = _rss_bytes()
    child_cpu_s = None
    if child_cpu1 is not None:
        child_cpu_s = round(child_cpu1.user + child_cpu1.system, 4)
    return {
        "arch": "B4",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": int(shm_update_count.value),
            "consumed": int(shm_update_count.value),
            "cpu_s": child_cpu_s,
            "wall_s": round(t_end - t_start, 4),
            "cpu_pct": None,
            "child_rss_bytes": child_rss,
            "mode": "process/b%d/%s/pub%d" % (batch, "fast" if no_full else "tail", head_publish_every),
            "child_alive_after_join": proc.is_alive(),
            "child_exitcode": proc.exitcode,
            "refresh_period": refresh_period,
        },
        "ring": {"pushed": pushed, "consumed": int(shm_update_count.value),
                 "dropped": n - pushed},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
    }


# ---------------------------------------------------------------------------
# Native-policy reference runners (faithful "busy loop halves" reproduction)
# ---------------------------------------------------------------------------
# These use the REAL ``F1Policy.p`` / ``F1Policy.observe`` (the incumbent hot
# path, which allocates via validate_features' dict copy + bucket_key_str), so a
# busy learning thread contends with a *comparable-cost* decision exactly as in
# the real system.  This is the anchor for "why the busy loop halves throughput".
def _make_policy():
    from cui.f1.policy import F1Policy

    return F1Policy()


def run_b0_native(workload, *, n: int | None = None, record_latency: bool = True):
    n = workload.n if n is None else n
    policy = _make_policy()
    canon = workload.canonical_features
    buckets = workload.buckets
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    acc = 0.0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += policy.p(canon[buckets[i]])
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += policy.p(canon[buckets[i]])
    t_end = time.perf_counter()
    rss1 = _rss_bytes()
    return {
        "arch": "B0-native",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {"updates": 0, "consumed": 0, "cpu_s": 0.0, "wall_s": 0.0,
                     "cpu_pct": 0.0, "mode": "none"},
        "ring": {"pushed": 0, "consumed": 0, "dropped": 0},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
    }


def _busy_native_learner(policy, ring, canon, stop, stats, recompute_every=None):
    cpu0 = time.thread_time()
    wall0 = time.perf_counter()
    updates = 0
    try:
        while True:
            v = ring.try_pop()
            if v is None:
                if stop.is_set():
                    break
                continue
            policy.observe(canon[v >> 1], bool(v & 1))
            updates += 1
    finally:
        stats["cpu_s"] = time.thread_time() - cpu0
        stats["wall_s"] = time.perf_counter() - wall0
        stats["updates"] = updates


def run_b1_native(workload, *, n: int | None = None, record_latency: bool = True,
                  ring_capacity: int = 8192):
    n = workload.n if n is None else n
    policy = _make_policy()
    canon = workload.canonical_features
    buckets = workload.buckets
    hits = workload.hits
    ring = SPSCRing(ring_capacity)
    stop = threading.Event()
    stats = {}
    samples = _new_samples(n) if record_latency else None
    pc = time.perf_counter_ns
    rss0 = _rss_bytes()
    th = threading.Thread(
        target=_busy_native_learner, args=(policy, ring, canon, stop, stats), daemon=True
    )
    th.start()
    acc = 0.0
    t_start = time.perf_counter()
    if record_latency:
        for i in range(n):
            t0 = pc()
            acc += policy.p(canon[buckets[i]])
            ring.try_push(_pack(buckets[i], hits[i]))
            samples[i] = pc() - t0
    else:
        for i in range(n):
            acc += policy.p(canon[buckets[i]])
            ring.try_push(_pack(buckets[i], hits[i]))
    t_end = time.perf_counter()
    stop.set()
    th.join(timeout=10.0)
    rss1 = _rss_bytes()
    return {
        "arch": "B1-native",
        "samples_ns": samples,
        "main_wall_s": t_end - t_start,
        "n": n,
        "acc": acc,
        "learning": {
            "updates": stats.get("updates", 0),
            "consumed": stats.get("updates", 0),
            "cpu_s": round(stats.get("cpu_s", 0.0), 4),
            "wall_s": round(stats.get("wall_s", 0.0), 4),
            "cpu_pct": round(
                100.0 * stats.get("cpu_s", 0.0) / max(stats.get("wall_s", 1e-9), 1e-9), 1
            ),
            "mode": "busy-native",
        },
        "ring": {"pushed": n, "consumed": stats.get("updates", 0),
                 "dropped": ring.dropped},
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
        "thread_alive_after_join": th.is_alive(),
    }


ARCH_RUNNERS = {
    "B0": run_b0,
    "B1": run_b1,
    "B2": run_b2,
    "B3": run_b3,
    "B4": run_b4,
}

NATIVE_RUNNERS = {
    "B0-native": run_b0_native,
    "B1-native": run_b1_native,
}


__all__ = ["ARCH_RUNNERS", "NATIVE_RUNNERS"] + [
    "run_b0", "run_b1", "run_b2", "run_b3", "run_b4",
    "run_b0_native", "run_b1_native",
]
