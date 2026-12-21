# -*- coding: utf-8 -*-
"""B4 learner-process entry point (runs in a ``multiprocessing`` child).

The child is **event-driven**: it blocks on a cross-process wake ``Event`` (with a
bounded timeout so it can still flush on silence) and drains the shared ring in
batches.  It never busy-spins (W69 red-first: a busy learner halved decision
throughput).  On every drain it updates the policy, recomputes the q table for all
buckets, and publishes a fresh double-buffered snapshot (see :mod:`q_snapshot`).

The child also maintains a shared heartbeat counter and a shared error counter so
the decision process can detect a hung / crashed learner and restart it.

This module must be importable **by name** in the spawn child (it is a top-level
function in a real module, not a closure) — see ``process_learner.py``.

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import json
import os
import sys
import time

from .codec import BUCKET_SPACE, decode_observation, feature_for_bucket
from .q_snapshot import QSnapshot
from .shared_ring import SharedRing
from .snapshot_guard import write_checkpoint

VERSION = "f1-b4-learner-process/1.0.0"


def _atomic_json_dump(path: str, obj) -> None:
    """Write ``obj`` to ``path`` atomically (tmp + ``os.replace``).

    Kept for compatibility; checkpoints go through :func:`write_checkpoint` so
    they carry the integrity hash the decision side validates (W85 / H2).
    """

    tmp = path + ".tmp"
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=False)
    os.replace(tmp, path)


def compute_q_table(policy) -> list:
    """q[bucket_id] == ``policy.p(representative features for bucket_id)``."""

    q = [0.0] * BUCKET_SPACE
    for bucket_id in range(BUCKET_SPACE):
        q[bucket_id] = float(policy.p(feature_for_bucket(bucket_id)))
    return q


def run_learner(
    shm_buf,
    shm_head,
    shm_tail,
    q_bufs,
    q_versions,
    q_active,
    q_seq,
    q_published,
    heartbeat,
    error_count,
    wake_conn,
    stop_flag,
    snapshot: dict,
    config: dict,
) -> None:
    """Child process target: consume observations, learn, publish q snapshots.

    Wake/stop are a unidirectional :class:`multiprocessing.Pipe` (wake) plus a
    ``RawValue('b')`` stop flag — deliberately **not** a ``multiprocessing.Event``
    so a hard ``terminate()`` of the child can never leave a semaphore held and
    deadlock the parent during crash handling.
    """

    # Resolve the v2 policy inside the child (spawn re-imports by name).
    from ...policy_v2 import F1PolicyV2

    capacity = int(config["capacity"])
    batch = max(1, int(config.get("batch", 32)))
    wake_interval = max(0.005, float(config.get("wake_interval_s", 0.05)))
    snapshot_every = max(0, int(config.get("snapshot_every", 2048)))
    snapshot_out_path = config.get("snapshot_out_path") or None

    ring = SharedRing.attach(shm_buf, shm_head, shm_tail, capacity)
    snap = QSnapshot.attach(
        q_bufs, q_versions, q_active, q_seq, q_published, BUCKET_SPACE
    )

    # W85 / H2: never let a bad snapshot crash the child outside a try (that was
    # the restart-loop root).  The parent already validates+quarantines the file;
    # this is defence-in-depth: on any load failure cold-start a fresh policy.
    policy = F1PolicyV2()
    try:
        policy.load(snapshot)
    except Exception:  # noqa: BLE001 — bad snapshot: cold start, do not crash
        error_count.value = int(error_count.value) + 1
        policy = F1PolicyV2()

    scratch: list = []
    updates = 0
    last_checkpoint = 0
    heartbeat.value = int(heartbeat.value) + 1

    def _publish() -> None:
        nonlocal last_checkpoint
        try:
            q = compute_q_table(policy)
            snap.write(q, mark_published=True)
        except Exception:  # noqa: BLE001 — never crash the child on a bad publish
            error_count.value = int(error_count.value) + 1
            return
        if snapshot_out_path and snapshot_every and (updates - last_checkpoint) >= snapshot_every:
            try:
                write_checkpoint(snapshot_out_path, dict(policy.snapshot()))
                last_checkpoint = updates
            except Exception:  # noqa: BLE001
                error_count.value = int(error_count.value) + 1

    # Publish the initial (cold-start) q immediately so the decision side has a
    # learner-produced snapshot from the moment the child is warm.
    _publish()

    try:
        while not int(stop_flag.value):
            # Block on the OS pipe (no Python lock) until a push wakes us or the
            # bounded interval elapses — never a busy loop.
            try:
                woke = wake_conn.poll(wake_interval)
            except (EOFError, OSError):
                woke = False
            if woke:
                try:
                    while wake_conn.poll(0):
                        wake_conn.recv_bytes()
                except (EOFError, OSError):
                    pass
            drained = False
            while True:
                scratch.clear()
                n = ring.pop_batch(batch, scratch)
                if n <= 0:
                    break
                drained = True
                for code in scratch:
                    bucket_id, hit = decode_observation(code)
                    try:
                        policy.observe(feature_for_bucket(bucket_id), hit)
                    except Exception:  # noqa: BLE001
                        error_count.value = int(error_count.value) + 1
                updates += n
            if drained:
                _publish()
            heartbeat.value = int(heartbeat.value) + 1
        # final drain after stop so no accepted observation is lost
        while True:
            scratch.clear()
            n = ring.pop_batch(batch, scratch)
            if n <= 0:
                break
            for code in scratch:
                bucket_id, hit = decode_observation(code)
                try:
                    policy.observe(feature_for_bucket(bucket_id), hit)
                except Exception:  # noqa: BLE001
                    error_count.value = int(error_count.value) + 1
            updates += n
        _publish()
        if snapshot_out_path:
            try:
                write_checkpoint(snapshot_out_path, dict(policy.snapshot()))
            except Exception:  # noqa: BLE001
                error_count.value = int(error_count.value) + 1
    finally:
        heartbeat.value = int(heartbeat.value) + 1


__all__ = ["VERSION", "run_learner", "compute_q_table"]
