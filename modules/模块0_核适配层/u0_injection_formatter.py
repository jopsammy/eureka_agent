# -*- coding: utf-8 -*-
"""HTM1 InjectionSegment formatter (f37 anchor discovery, WP-03).

Single producer of ``injection_segment.schema.json`` payloads.  The formatter
is deliberately dumb and cheap: it consumes an ``AnchorIndex`` (the WP-03
index, or any object exposing the frozen read surface) and the frozen
contract, and it **never** reads CUI checkpoints / journals / shards itself
(§3.3 of the group contract — the index must not assume CUI is already
optimised).

Frozen baseline: ``test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/
GL_B_WP03_GROUP_CONTRACT.md`` §3.

Complexity and shape (frozen semantics):

1. ``anchor_ids`` are de-duplicated with a ``set`` first, then each id is a
   **point lookup** (``index.get_anchor``) — an O(k) hot path that can never
   degrade to an O(N) table scan (GAP-A2).  Missing ids are simply skipped;
   the count is *not* smuggled into the segment (the contract is
   ``additionalProperties: false`` — the caller / probe records it).
2. Each item carries exactly the six contract fields
   (``anchor_id / path / claim_type / status / source_state / body_hash``);
   ``content_oid / generation / origin / seq`` never leak into the payload.
3. Items are sorted by ``path`` and de-duplicated by ``anchor_id`` (the
   ordering duty belongs to this formatter, not to the schema).
4. ``k > max_items`` truncates to ``max_items`` and states it explicitly via
   ``coverage.k_truncated`` plus ``k_total`` / ``k_included`` — silent
   truncation is not expressible (anti-explosion E2).
5. ``coverage`` is derived from ``index.shard_states()`` with the frozen
   mapping: ``failed`` / ``corrupt`` ⇒ ``missing_shards``;
   ``pending`` / ``building`` / ``partial`` ⇒ ``not_ready_count``;
   ``timeout`` ⇒ ``timeout_count``.  Any non-``complete`` shard makes the
   segment ``partial`` **with at least one explicit cause** (schema
   ``anyOf``).
6. ``watermark`` is passed through verbatim (``q_event / q_write /
   q_effect`` — monotonic opaque integers; cross-watermark consistency is
   the reconciliation layer's duty).
7. Two validation grades (R1 adjudication):
   ``validate=True`` (default) validates the payload against the real
   ``injection_segment.schema.json`` (per-item enum/pattern included) -- the
   correctness path.  ``validate=False`` is the hot path: it **skips the
   per-item jsonschema** but still enforces the whole envelope
   (``version`` / ``generated_at`` / ``watermark`` / ``coverage`` structure,
   the complete/partial invariants and the truncation counters) via
   ``validate_envelope`` -- the envelope can never lie about coverage or
   truncation on either path.  No envelope is invented beyond the contract's
   five top-level fields.
8. ``is_confirmed_empty`` is only true for ``items == 0`` **and** a fully
   complete shard set: "empty" and "not ready / timed out" never share a
   shape (I-7).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Iterable

try:  # probe / standalone import (module directory on sys.path)
    from u0_anchor_index import (  # type: ignore[no-redef]
        AnchorIndexError,
        IDX_E_SCHEMA,
        IDX_E_SHARD,
        validate_against,
    )
except ImportError:  # package import (``modules.模块0_核适配层``)
    from .u0_anchor_index import (  # type: ignore[no-redef]
        AnchorIndexError,
        IDX_E_SCHEMA,
        IDX_E_SHARD,
        validate_against,
    )

FORMATTER_VERSION = "1.0.0"
SEGMENT_MAX_ITEMS = 500

#: exactly the six contract fields carried by one item.
ITEM_FIELDS = (
    "anchor_id",
    "path",
    "claim_type",
    "status",
    "source_state",
    "body_hash",
)

_NOT_READY_STATES = ("pending", "building", "partial")
_MISSING_STATES = ("failed", "corrupt")
_COMPLETE = "complete"
_TIMEOUT = "timeout"

#: envelope shape (checked on the hot path as well)
_ENVELOPE_KEYS = frozenset({"version", "generated_at", "watermark", "coverage", "items"})
_ITEM_KEYS = frozenset(ITEM_FIELDS)
_COVERAGE_REQUIRED = ("state", "missing_shards", "not_ready_count", "timeout_count")
_COVERAGE_ALLOWED = frozenset(_COVERAGE_REQUIRED) | {
    "complete_shard_count",
    "k_truncated",
    "k_total",
    "k_included",
}
_SEGMENT_SCHEMA_MAX_ITEMS = 4096
_SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
_DATETIME_RE = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})$"
)


def _reject(code: str, message: str) -> AnchorIndexError:
    return AnchorIndexError(code, message)


def _iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _watermark(value: Any) -> dict[str, int]:
    if not isinstance(value, dict):
        raise _reject(IDX_E_SCHEMA, f"watermark must be a dict, got {type(value).__name__}")
    out: dict[str, int] = {}
    for key in ("q_event", "q_write", "q_effect"):
        if key not in value:
            raise _reject(IDX_E_SCHEMA, f"watermark.{key} is required")
        raw = value[key]
        if isinstance(raw, bool) or not isinstance(raw, int):
            raise _reject(IDX_E_SCHEMA, f"watermark.{key} must be an int, got {raw!r}")
        if raw < 0:
            raise _reject(IDX_E_SCHEMA, f"watermark.{key} must be >= 0, got {raw}")
        out[key] = raw
    extra = sorted(set(value) - set(out))
    if extra:
        raise _reject(IDX_E_SCHEMA, f"watermark has unknown keys: {extra}")
    return out


def _coverage(shard_states: Any) -> dict[str, Any]:
    """Frozen shard-state → coverage projection (fail closed on unknown states)."""
    if not isinstance(shard_states, dict):
        raise _reject(IDX_E_SHARD, "index.shard_states() must return a dict")
    missing: list[str] = []
    not_ready = 0
    timeout = 0
    complete = 0
    for shard_id in sorted(shard_states):
        state = shard_states[shard_id]
        if state == _COMPLETE:
            complete += 1
        elif state in _MISSING_STATES:
            missing.append(str(shard_id))
        elif state in _NOT_READY_STATES:
            not_ready += 1
        elif state == _TIMEOUT:
            timeout += 1
        else:
            raise _reject(IDX_E_SHARD, f"unknown shard state {state!r} on {shard_id!r}")
    partial = bool(missing) or not_ready > 0 or timeout > 0 or complete != len(shard_states)
    return {
        "state": "partial" if partial else "complete",
        "missing_shards": missing,
        "not_ready_count": not_ready,
        "timeout_count": timeout,
        "complete_shard_count": complete,
    }


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise _reject(IDX_E_SCHEMA, f"envelope invalid: {message}")


def validate_envelope(segment: dict[str, Any]) -> None:
    """Envelope-level structural check (the ``validate=False`` hot path).

    Guarantees the parts a consumer must be able to trust without paying for
    per-item jsonschema: the five top-level fields, ``generated_at`` shape,
    ``watermark`` shape, the complete/partial invariants, the truncation
    counters, the item-count bound and the exact item field whitelist.
    Item values (enum / sha256 pattern / path form) are only checked by the
    ``validate=True`` path -- this function never pretends to replace it.
    """
    _require(isinstance(segment, dict), "segment must be a dict")
    _require(set(segment) == set(_ENVELOPE_KEYS), f"top-level keys {sorted(segment)}")
    version = segment["version"]
    _require(isinstance(version, str) and bool(_SEMVER_RE.match(version)), "version")
    generated_at = segment["generated_at"]
    _require(
        isinstance(generated_at, str) and bool(_DATETIME_RE.match(generated_at)),
        "generated_at",
    )
    watermark = _watermark(segment["watermark"])  # raises on missing / non-int / extra
    _require(bool(watermark) or True, "watermark")
    coverage = segment["coverage"]
    _require(isinstance(coverage, dict), "coverage must be a dict")
    _require(set(coverage) <= _COVERAGE_ALLOWED, f"coverage keys {sorted(coverage)}")
    for name in _COVERAGE_REQUIRED:
        _require(name in coverage, f"coverage.{name} missing")
    state = coverage["state"]
    _require(state in ("complete", "partial"), f"coverage.state {state!r}")
    missing = coverage["missing_shards"]
    _require(
        isinstance(missing, list) and all(isinstance(item, str) for item in missing),
        "coverage.missing_shards",
    )
    counts = {}
    for name in ("not_ready_count", "timeout_count"):
        value = coverage[name]
        _require(
            isinstance(value, int) and not isinstance(value, bool) and value >= 0,
            f"coverage.{name}",
        )
        counts[name] = value
    for name in ("complete_shard_count", "k_total", "k_included"):
        if name in coverage:
            value = coverage[name]
            _require(
                isinstance(value, int) and not isinstance(value, bool) and value >= 0,
                f"coverage.{name}",
            )
    if "k_truncated" in coverage:
        _require(isinstance(coverage["k_truncated"], bool), "coverage.k_truncated")
    items = segment["items"]
    _require(isinstance(items, list), "items must be a list")
    _require(len(items) <= _SEGMENT_SCHEMA_MAX_ITEMS, f"items={len(items)} > 4096")
    if state == "complete":
        _require(not missing, "complete coverage must not list missing shards")
        _require(counts["not_ready_count"] == 0, "complete coverage has not_ready_count > 0")
        _require(counts["timeout_count"] == 0, "complete coverage has timeout_count > 0")
    else:
        _require(
            bool(missing) or counts["not_ready_count"] > 0 or counts["timeout_count"] > 0,
            "partial coverage without any explicit cause",
        )
    truncated = bool(coverage.get("k_truncated"))
    if truncated:
        _require("k_total" in coverage and "k_included" in coverage, "truncated without counts")
    if len(items) > SEGMENT_MAX_ITEMS:
        _require(truncated, f"{len(items)} items without k_truncated")
        _require(
            coverage.get("k_included") == len(items),
            "k_included must equal the emitted item count",
        )
    if "k_included" in coverage:
        _require(
            coverage["k_included"] == len(items),
            "k_included must equal the emitted item count",
        )
    for item in items:
        _require(isinstance(item, dict), "item must be a dict")
        _require(
            len(item) == len(_ITEM_KEYS) and all(key in item for key in _ITEM_KEYS),
            f"item fields {sorted(item)}",
        )


def build_segment(
    index: Any,
    anchor_ids: Iterable[str],
    *,
    watermark: dict[str, int],
    generated_at: str | None = None,
    max_items: int = SEGMENT_MAX_ITEMS,
    validate: bool = True,
) -> dict[str, Any]:
    """Build one schema-valid ``InjectionSegment`` in O(k log k) time.

    ``validate=True`` (default) runs the real ``injection_segment`` schema;
    ``validate=False`` is the hot path and runs ``validate_envelope`` instead
    (per-item enum/pattern validation skipped, envelope invariants kept).
    """
    stamp = _watermark(watermark)
    limit = int(max_items)
    if limit < 0:
        raise _reject(IDX_E_SCHEMA, f"max_items must be >= 0, got {limit}")
    ordered: list[str] = []
    seen: set[str] = set()
    for raw in anchor_ids:
        anchor_id = str(raw)
        if anchor_id in seen:
            continue
        seen.add(anchor_id)
        ordered.append(anchor_id)
    items: list[dict[str, Any]] = []
    for anchor_id in ordered:
        row = index.get_anchor(anchor_id)  # point lookup only; never a table scan
        if row is None:
            continue
        items.append({name: row.get(name) for name in ITEM_FIELDS})
    items.sort(key=lambda item: (item.get("path") or "", item["anchor_id"]))
    deduped: list[dict[str, Any]] = []
    kept: set[str] = set()
    for item in items:
        anchor_id = item["anchor_id"]
        if anchor_id in kept:
            continue
        kept.add(anchor_id)
        deduped.append(item)
    k_total = len(deduped)
    included = deduped[:limit] if limit < k_total else deduped
    coverage = _coverage(index.shard_states())
    coverage["k_truncated"] = k_total > limit
    coverage["k_total"] = k_total
    coverage["k_included"] = len(included)
    segment = {
        "version": FORMATTER_VERSION,
        "generated_at": generated_at or _iso_now(),
        "watermark": stamp,
        "coverage": coverage,
        "items": included,
    }
    if validate:
        validate_against("injection_segment", segment)
    else:
        validate_envelope(segment)
    return segment


def is_confirmed_empty(segment: dict[str, Any]) -> bool:
    """``items == 0`` means "no anchors" only on a fully complete shard set."""
    if not isinstance(segment, dict):
        raise _reject(IDX_E_SCHEMA, "segment must be a dict")
    items = segment.get("items")
    coverage = segment.get("coverage")
    if not isinstance(items, list) or not isinstance(coverage, dict):
        raise _reject(IDX_E_SCHEMA, "segment must carry 'items' and 'coverage'")
    try:
        not_ready = int(coverage.get("not_ready_count") or 0)
        timeout = int(coverage.get("timeout_count") or 0)
    except (TypeError, ValueError) as exc:
        raise _reject(IDX_E_SCHEMA, f"coverage counts must be integers: {exc}") from exc
    missing = coverage.get("missing_shards") or []
    return (
        len(items) == 0
        and coverage.get("state") == "complete"
        and not_ready == 0
        and timeout == 0
        and not missing
    )


def segment_items(segment: dict[str, Any]) -> list[dict[str, Any]]:
    """Shallow copy of the item list (callers never mutate the payload)."""
    if not isinstance(segment, dict):
        raise _reject(IDX_E_SCHEMA, "segment must be a dict")
    items = segment.get("items") or []
    return [dict(item) for item in items]


__all__ = [
    "FORMATTER_VERSION",
    "SEGMENT_MAX_ITEMS",
    "ITEM_FIELDS",
    "build_segment",
    "is_confirmed_empty",
    "segment_items",
    "validate_envelope",
]
