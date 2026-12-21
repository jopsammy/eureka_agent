# -*- coding: utf-8 -*-
"""B4 learner-checkpoint guard (W85 / GN-004 H2 fix).

Before W85 the decision side passed any JSON dict found at
``b4_learner_snapshot.json`` straight into the learner child; a syntactically
valid but *structurally wrong* checkpoint (bad version / missing schema / partial
write) then crashed ``F1PolicyV2.load`` inside the child, producing a restart
loop (≤ ``max_restarts``) that re-read the same bad file every incarnation.

This module makes a checkpoint **verifiable before it is trusted**:

* **version**   — ``snapshot["version"]`` must match the expected policy version;
* **schema**    — ``bucket_spec`` + ``estimator`` with the required numeric keys;
* **content hash** — ``_content_hash`` (``sha256:...``) over a canonical rendering
  of the snapshot body must match what we recompute.

A bad checkpoint is **quarantined** (renamed ``<path>.bad``) exactly once, so it
is never re-loaded; the caller falls back to the cold-start **S0 baseline**
snapshot.  Claim ceiling ``model-conditional`` (f38-b W85).
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Mapping, Optional

VERSION = "f1-b4-snapshot-guard/1.0.0"

#: Reserved key carrying the integrity digest.  ``F1PolicyV2.load`` ignores extra
#: keys, so embedding it does not affect policy loading.
CONTENT_HASH_KEY = "_content_hash"
CONTENT_HASH_PREFIX = "sha256:"

_REQUIRED_ESTIMATOR_KEYS = (
    "kappa",
    "lam",
    "global_prior",
    "global_counts",
    "bucket_counts",
)


class InvalidSnapshot(ValueError):
    """A learner checkpoint failed version / schema / content-hash validation."""


def compute_content_hash(snap: Mapping[str, Any]) -> str:
    """Return ``sha256:<hex>`` over the canonical snapshot body (hash key excluded)."""

    body = {k: v for k, v in snap.items() if k != CONTENT_HASH_KEY}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return CONTENT_HASH_PREFIX + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def with_content_hash(snap: Mapping[str, Any]) -> dict:
    """Return a copy of ``snap`` with a freshly computed ``_content_hash``."""

    body = dict(snap)
    body.pop(CONTENT_HASH_KEY, None)
    body[CONTENT_HASH_KEY] = compute_content_hash(body)
    return body


def validate_snapshot(
    snap: Any,
    *,
    expected_version: Optional[str] = None,
    expected_bucket_spec: Optional[str] = None,
) -> None:
    """Raise :class:`InvalidSnapshot` unless ``snap`` is a well-formed checkpoint.

    Checks, in order: object type -> version -> bucket spec -> estimator schema ->
    content hash.  The hash check requires ``CONTENT_HASH_KEY`` to be present, so
    legacy / hand-written checkpoints without a digest are rejected (and thus
    quarantined) rather than trusted.
    """

    if not isinstance(snap, Mapping):
        raise InvalidSnapshot("checkpoint is not an object: %r" % (type(snap).__name__,))

    version = snap.get("version")
    if expected_version is not None and version != expected_version:
        raise InvalidSnapshot(
            "version mismatch: %r (expected %r)" % (version, expected_version)
        )
    if not (isinstance(version, str) and version.startswith("f1-policy-v2/")):
        raise InvalidSnapshot("unrecognised policy version: %r" % (version,))

    if expected_bucket_spec is not None and snap.get("bucket_spec") != expected_bucket_spec:
        raise InvalidSnapshot(
            "bucket_spec mismatch: %r (expected %r)"
            % (snap.get("bucket_spec"), expected_bucket_spec)
        )

    estimator = snap.get("estimator")
    if not isinstance(estimator, Mapping):
        raise InvalidSnapshot("missing/invalid 'estimator' object")
    missing = [key for key in _REQUIRED_ESTIMATOR_KEYS if key not in estimator]
    if missing:
        raise InvalidSnapshot("estimator missing required keys: %s" % (", ".join(missing),))
    for key in ("kappa", "lam"):
        try:
            float(estimator[key])
        except (TypeError, ValueError):
            raise InvalidSnapshot("estimator.%s is not numeric: %r" % (key, estimator[key]))
    for key in ("global_prior", "global_counts"):
        value = estimator[key]
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise InvalidSnapshot("estimator.%s must be a 2-item pair: %r" % (key, value))
    if not isinstance(estimator.get("bucket_counts"), Mapping):
        raise InvalidSnapshot("estimator.bucket_counts must be an object")

    hawkes = snap.get("hawkes_calibration")
    if hawkes is not None and not isinstance(hawkes, Mapping):
        raise InvalidSnapshot("hawkes_calibration must be an object when present")

    stored = snap.get(CONTENT_HASH_KEY)
    if not (isinstance(stored, str) and stored.startswith(CONTENT_HASH_PREFIX)):
        raise InvalidSnapshot("missing content hash (%s)" % CONTENT_HASH_KEY)
    actual = compute_content_hash(snap)
    if stored != actual:
        raise InvalidSnapshot(
            "content hash mismatch: stored=%r actual=%r" % (stored, actual)
        )


def load_checkpoint(
    path: str,
    *,
    expected_version: Optional[str] = None,
    expected_bucket_spec: Optional[str] = None,
) -> dict:
    """Read + validate a checkpoint file; raises on any defect (never returns bad)."""

    with open(path, "r", encoding="utf-8") as handle:
        loaded = json.load(handle)
    validate_snapshot(
        loaded,
        expected_version=expected_version,
        expected_bucket_spec=expected_bucket_spec,
    )
    return dict(loaded)


def write_checkpoint(path: str, snap: Mapping[str, Any]) -> None:
    """Atomically write ``snap`` with an embedded content hash (tmp + replace)."""

    payload = with_content_hash(snap)
    tmp = path + ".tmp"
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    os.replace(tmp, path)


def quarantine_checkpoint(path: str) -> str:
    """Rename a bad checkpoint to ``<path>.bad`` (unique if occupied); return it.

    After this the original path no longer exists, so the bad file cannot be
    re-loaded on the next spawn ("不重试加载").
    """

    target = path + ".bad"
    if os.path.exists(target):
        stamp = 0
        while os.path.exists("%s.%d" % (target, stamp)):
            stamp += 1
        target = "%s.%d" % (target, stamp)
    os.replace(path, target)
    return target


__all__ = [
    "VERSION",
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
