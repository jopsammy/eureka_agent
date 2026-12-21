# -*- coding: utf-8 -*-
"""B4 — independent-process learning hand-off for the signal-layer-v2 F1 policy.

Human ruling (f38-b W81): the product architecture is **B4** — decision and
learning live in separate processes; the decision hot path pushes a single-int
feature event into a shared-memory ring and reads q through a version-fenced
double-buffered snapshot.  This package is the productised implementation of the
W72-E benchmark architecture (``cui/f1/concurrency/architectures.py::run_b4``).

Modules
-------
* :mod:`.shared_ring`     — cross-process SPSC lock-free ring (payload then head).
* :mod:`.q_snapshot`      — double-buffered q table + monotonic version fence.
* :mod:`.codec`           — integer bucket/hit encoding shared by both sides.
* :mod:`.learner_process` — the child target (event-driven, batched, no busy spin).
* :mod:`.process_learner` — decision-side lifecycle/guard + ``B4PolicyView``.

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from .codec import (
    BUCKET_SPACE,
    bucket_id_from_features,
    decode_observation,
    encode_observation,
    feature_for_bucket,
)
from .process_learner import (
    B4_ARM_VERSION,
    DEFAULT_STALE_MAX_S,
    STALE_MAX_ENV,
    STALE_MAX_DERIVED_MARGIN,
    B4PolicyView,
    LearnerError,
    LearnerUnavailable,
    ProcessLearner,
)
from .q_snapshot import MAX_LAG_WAKE_CYCLES, QSnapshot, TornSnapshotError
from .shared_ring import SharedRing, SharedRingError
from .snapshot_guard import (
    CONTENT_HASH_KEY,
    CONTENT_HASH_PREFIX,
    InvalidSnapshot,
    compute_content_hash,
    load_checkpoint,
    quarantine_checkpoint,
    validate_snapshot,
    with_content_hash,
    write_checkpoint,
)

__all__ = [
    "BUCKET_SPACE",
    "bucket_id_from_features",
    "decode_observation",
    "encode_observation",
    "feature_for_bucket",
    "QSnapshot",
    "TornSnapshotError",
    "MAX_LAG_WAKE_CYCLES",
    "SharedRing",
    "SharedRingError",
    "ProcessLearner",
    "B4PolicyView",
    "B4_ARM_VERSION",
    "LearnerError",
    "LearnerUnavailable",
    "DEFAULT_STALE_MAX_S",
    "STALE_MAX_ENV",
    "STALE_MAX_DERIVED_MARGIN",
    "CONTENT_HASH_KEY",
    "CONTENT_HASH_PREFIX",
    "InvalidSnapshot",
    "compute_content_hash",
    "with_content_hash",
    "validate_snapshot",
    "load_checkpoint",
    "write_checkpoint",
    "quarantine_checkpoint",
]
