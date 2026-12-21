# -*- coding: utf-8 -*-
"""HTM1 D2 boundary (f37 anchor discovery, WP-04).

This module is the **successor** of the D2 extraction path in
``u0_hsg_signal`` (which is left untouched).  It only owns the D2 boundary:

* ≤4KB header probe (``PROBE_BYTES``) with an explicit ``oversize_blind``
  outcome instead of silently reporting "no header";
* event-bytes-first claim extraction (hot path never re-reads the file);
* a strict ``ChangeRecord`` consumer (``add|modify|delete|rename`` only,
  no guessed ``else`` upsert);
* delete before-image handling (event ``before_hash`` or a content-layer
  resolver; never a disk re-read);
* AnchorRecord-semantics candidate rows + append-only ``PendingStore``.

Hard boundaries (see the WP-04 group contract):

* extraction truth is the module13 capture layer
  (``extractors.header_declared.parse_declared_text``) — read-only reuse.
  If it cannot be imported the module fails closed with ``D2-E-CAPTURE``;
  a second header parser is deliberately **not** implemented here;
* this module **never writes ``.anchors``** (or anything under it).  It only
  produces pending candidates; Homura is the sole formalization authority;
* it does not produce ``InjectionSegment`` (that is WP-03's single formatter);
* ``content_oid`` is passed through, never invented.

Index-staleness policy on degraded observations (deliberate, documented):

* ``no_header`` for ``size <= PROBE_BYTES`` is a *confirmed absence* (the
  probe covered the whole document) -> the index row is removed;
* ``oversize_blind`` is **not** a confirmed absence -> an existing index row
  is kept (stale) and the path is registered in ``blind_spots()``;
* ``unreadable`` is an explicit failure -> an existing row is kept as-is.

``is_confirmed_empty()`` therefore never reports "no anchors" while a blind
spot exists (I-7 analogue).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable

PROBE_BYTES = 4096
EXTRACTOR_VERSION = "d2/1.0.0"
HEADER_MARK = b"```anchor-header"
PROBE_HEADER_TEXT = "```anchor-header"

# module13 = single source of truth for header capture (read-only reuse)
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
_MODULE13_ROOT = _PROJECT_ROOT / "modules" / "模块13_Homura-s-gun锚点契约"
SCHEMA_DIR = _PROJECT_ROOT / "public" / "schema" / "anchor"

D2_E_CAPTURE = "D2-E-CAPTURE"
D2_E_OP = "D2-E-OP"
D2_E_RENAME = "D2-E-RENAME"
D2_E_BEFORE = "D2-E-BEFORE"
D2_E_ANCHOR_MISMATCH = "D2-E-ANCHOR-MISMATCH"
D2_E_PATH = "D2-E-PATH"
D2_E_SCHEMA = "D2-E-SCHEMA"
D2_E_PAIR = "D2-E-PAIR"

# ------------------------------------------------- W1-C1 prokaryon tool (W1)
# Contract landed in ``public/`` (W1 收口契约 v1, 2026-11-19): ChangeRecord
# 1.1.0 carries ``source=prokaryon_tool`` and the tool event path is ON by
# default.  The only rollback switch is an explicit ``0/false/off/no`` on
# ``EUREKA_ANCHOR_D2_PROKARYON_TOOL`` (W1-C8).
PROKARYON_TOOL_ENV = "EUREKA_ANCHOR_D2_PROKARYON_TOOL"
CHANGE_RECORD_SCHEMA_ENV = "EUREKA_ANCHOR_CHANGE_RECORD_SCHEMA"
PENDING_DIR_ENV = "EUREKA_ANCHOR_PENDING_DIR"
# W1-C9 master switch: ``EUREKA_ANCHOR_PENDING=0`` disables the pending write
# surface (no store is built) and makes ``default_pending_dir()`` return ``""``.
PENDING_ENV = "EUREKA_ANCHOR_PENDING"
_PENDING_DISABLED_VALUES = frozenset({"0", "false", "off", "no"})

# W1-C7 public schema default paths (single source: this module).
PUBLIC_SCHEMA_DIR = SCHEMA_DIR  # <root>/public/schema/anchor
PUBLIC_CHANGE_RECORD_SCHEMA = PUBLIC_SCHEMA_DIR / "change_record.schema.json"
PUBLIC_HEADER_V1_SCHEMA = PUBLIC_SCHEMA_DIR / "anchor_header.schema.json"
PUBLIC_HEADER_V2_SCHEMA = PUBLIC_SCHEMA_DIR / "anchor_header_v2.schema.json"
PUBLIC_RELATIONS_SCHEMA = PUBLIC_SCHEMA_DIR / "anchor_relations.schema.json"
# Production default = public 1.1.0; tests override via CHANGE_RECORD_SCHEMA_ENV.
DEFAULT_CHANGE_RECORD_SCHEMA = PUBLIC_CHANGE_RECORD_SCHEMA
DEFAULT_MODULE0_DATA_DIR = _PROJECT_ROOT / "modules" / "模块0_核适配层" / "data"
PROKARYON_SOURCE = "prokaryon_tool"
PROKARYON_VERSION = "1.1.0"
PROKARYON_WRITE_TOOLS = frozenset({"write"})
PROKARYON_NON_WRITE_TOOLS = frozenset(
    {"read", "bash", "task", "governance_submit", "f701_echo"}
)
PROKARYON_PENDING_MAX = 512
PROKARYON_SEEN_MAX = 1024
PROKARYON_CALL_TTL_S = 300.0


STATUS_CLAIMED = "claimed"
STATUS_NO_HEADER = "no_header"
STATUS_OVERSIZE_BLIND = "oversize_blind"
STATUS_UNREADABLE = "unreadable"

OPS = ("add", "modify", "delete", "rename")

CLAIM_TYPES = ("closure", "evidence", "coverage", "counter", "craft", "custom")
STATUS_VALUES = (
    "declared", "active", "closed", "reopened", "superseded",
    "retracted", "archived", "quarantined", "unverified",
)

PENDING_REASON = "homura_unavailable"
PENDING_STATE = "pending"
HARD_TTL = timedelta(hours=24)

#: instrument counters (shared by every engine instance; ``reset_counters()``)
counters: dict[str, int] = {
    "disk_reads": 0,
    "bytes_read": 0,
    "probe_hits": 0,
    "full_parses": 0,
    "extracted": 0,
    "rejected": 0,
}


def reset_counters() -> dict[str, int]:
    """Zero every counter (test hygiene; never called implicitly)."""
    for key in counters:
        counters[key] = 0
    return dict(counters)


class D2Error(Exception):
    """Explicit D2 rejection (never a silent fallback)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass
class D2Result:
    """One D2 extraction outcome (claim view of a single path)."""

    path: str
    status: str
    anchor_id: str | None = None
    scope: str | None = None
    claim_type: str = "custom"
    status_value: str = "declared"
    body_hash: str | None = None
    content_oid: str | None = None
    generation: int = 1
    origin: str = "declared"
    source_state: str = "FRESH"
    probe_hit: bool = False
    bytes_read: int = 0
    policy: str = "probe"
    evidence: dict[str, Any] = field(default_factory=dict)
    relations: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "status": self.status,
            "anchor_id": self.anchor_id,
            "scope": self.scope,
            "claim_type": self.claim_type,
            "status_value": self.status_value,
            "body_hash": self.body_hash,
            "content_oid": self.content_oid,
            "generation": self.generation,
            "origin": self.origin,
            "source_state": self.source_state,
            "probe_hit": self.probe_hit,
            "bytes_read": self.bytes_read,
            "policy": self.policy,
            "evidence": self.evidence,
            "relations": [dict(item) for item in self.relations],
        }


# --------------------------------------------------------------------- capture

_CAPTURE: dict[str, Any] = {}


def load_capture() -> Any:
    """Import the module13 capture layer (read-only) or fail closed."""
    cached = _CAPTURE.get("module")
    if cached is not None:
        return cached
    root = str(_MODULE13_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    try:
        from extractors import header_declared as header_declared_mod
    except Exception as exc:  # noqa: BLE001 - fail closed, never guess-parse
        counters["rejected"] += 1
        raise D2Error(
            D2_E_CAPTURE,
            f"module13 capture layer unavailable ({exc!r}); refusing to build a second parser",
        ) from exc
    _CAPTURE["module"] = header_declared_mod
    return header_declared_mod


def probe_bytes(data: bytes) -> tuple[bool, int]:
    """Return ``(hit, bytes_examined)`` for the ≤4KB header probe."""
    probe = data[:PROBE_BYTES]
    return HEADER_MARK in probe, len(probe)


def _reject(code: str, message: str) -> D2Error:
    counters["rejected"] += 1
    return D2Error(code, message)


def _sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _looks_sha256(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        return False
    digest = value[len("sha256:"):]
    return len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest)


def _claim_of(doc: Any) -> dict[str, Any] | None:
    claims = getattr(doc, "claims", ()) or ()
    for claim in claims:
        if isinstance(claim, dict):
            return claim
    return None


def _relations_of(
    doc: Any, claim: dict[str, Any], anchor_id: str | None
) -> tuple[dict[str, Any], ...]:
    """Capture claim-level ``relations`` (W1-C10); fail closed on any doubt.

    Only ``anchor-header/v2`` may carry ``relations``; a v1 (or legacy) header
    projecting relations is a ``D2-E-SCHEMA``.  Each item must be a dict that
    validates against the public ``anchor_relations`` schema, and a relation may
    never point at its own claim id (validator duty, not expressible in schema).
    """
    raw = claim.get("relations")
    if "relations" not in claim:
        return ()
    schema_value = getattr(doc, "schema_value", None)
    if schema_value != "anchor-header/v2":
        raise _reject(
            D2_E_SCHEMA,
            f"claim carries relations on a non-v2 header (schema={schema_value!r}); "
            "v1 must project relations=[]",
        )
    if not isinstance(raw, list) or any(not isinstance(item, dict) for item in raw):
        raise _reject(D2_E_SCHEMA, "claim.relations must be a list of objects")
    captured: list[dict[str, Any]] = []
    for item in raw:
        validate_against("anchor_relations", item)
        if anchor_id is not None and item.get("target") == anchor_id:
            raise _reject(
                D2_E_SCHEMA,
                f"relation must not self-reference its own claim id {anchor_id!r}",
            )
        captured.append(dict(item))
    return tuple(captured)


def _map_claim(doc: Any, claim: dict[str, Any], *, content_oid: str | None) -> dict[str, Any]:
    claim_type = claim.get("claim_type")
    if claim_type not in CLAIM_TYPES:
        claim_type = "custom"
    status_value = claim.get("status")
    if status_value not in STATUS_VALUES:
        status_value = "declared"
    body_hash = claim.get("body_hash")
    if not _looks_sha256(body_hash):
        body_hash = getattr(doc, "body_hash", None)
    try:
        generation = int(claim.get("generation") or 1)
    except (TypeError, ValueError):
        generation = 1
    if generation < 1:
        generation = 1
    scope = getattr(doc, "scope", None) or claim.get("scope") or "unscoped"
    anchor_id = claim.get("id")
    return {
        "anchor_id": anchor_id,
        "scope": scope,
        "claim_type": claim_type,
        "status_value": status_value,
        "body_hash": body_hash,
        "generation": generation,
        "content_oid": content_oid,
        "origin": "declared",
        "relations": _relations_of(doc, claim, anchor_id if isinstance(anchor_id, str) else None),
    }


def _extract(
    data: bytes,
    path: str,
    *,
    size: int,
    probe_hit: bool,
    bytes_read: int,
    content_oid: str | None,
    source_state: str,
    provided_anchor_id: str | None,
) -> D2Result:
    if not probe_hit:
        status = STATUS_NO_HEADER if size <= PROBE_BYTES else STATUS_OVERSIZE_BLIND
        state = "DEGRADED" if status == STATUS_OVERSIZE_BLIND else source_state
        return D2Result(
            path=path,
            status=status,
            content_oid=content_oid,
            source_state=state,
            probe_hit=False,
            bytes_read=bytes_read,
            policy="probe_miss",
            evidence={
                "size": size,
                "probe_bytes": PROBE_BYTES,
                "reason": "oversize_header_beyond_probe" if status == STATUS_OVERSIZE_BLIND else "probe_covers_whole_document",
            },
        )

    capture = load_capture()
    policy = "probe+full" if size > PROBE_BYTES else "probe"
    counters["probe_hits"] += 1
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return D2Result(
            path=path,
            status=STATUS_UNREADABLE,
            content_oid=content_oid,
            source_state="DEGRADED",
            probe_hit=True,
            bytes_read=bytes_read,
            policy=policy,
            evidence={"error_code": D2_E_CAPTURE, "error": f"not valid UTF-8: {exc}"},
        )
    counters["full_parses"] += 1
    try:
        doc = capture.parse_declared_text(text, path)
    except Exception as exc:  # noqa: BLE001 - explicit, never silent
        return D2Result(
            path=path,
            status=STATUS_UNREADABLE,
            content_oid=content_oid,
            source_state="DEGRADED",
            probe_hit=True,
            bytes_read=bytes_read,
            policy=policy,
            evidence={"error_code": D2_E_CAPTURE, "error": repr(exc)},
        )

    claim = _claim_of(doc)
    if claim is None:
        return D2Result(
            path=path,
            status=STATUS_UNREADABLE,
            content_oid=content_oid,
            source_state="DEGRADED",
            probe_hit=True,
            bytes_read=bytes_read,
            policy=policy,
            evidence={
                "error_code": D2_E_CAPTURE,
                "error": "anchor-header block present but carries no claim",
                "carrier": getattr(doc, "carrier", None),
                "position_reason": getattr(doc, "position_reason", None),
            },
        )

    mapped = _map_claim(doc, claim, content_oid=content_oid)
    if provided_anchor_id and mapped["anchor_id"] != provided_anchor_id:
        counters["rejected"] += 1
        raise D2Error(
            D2_E_ANCHOR_MISMATCH,
            f"event anchor_id={provided_anchor_id!r} != extracted anchor_id={mapped['anchor_id']!r}",
        )
    counters["extracted"] += 1
    return D2Result(
        path=path,
        status=STATUS_CLAIMED,
        anchor_id=mapped["anchor_id"],
        scope=mapped["scope"],
        claim_type=mapped["claim_type"],
        status_value=mapped["status_value"],
        body_hash=mapped["body_hash"],
        content_oid=mapped["content_oid"],
        generation=mapped["generation"],
        origin=mapped["origin"],
        source_state=source_state,
        probe_hit=True,
        bytes_read=bytes_read,
        policy=policy,
        evidence={
            "carrier": getattr(doc, "carrier", None),
            "position_ok": getattr(doc, "position_ok", None),
            "position_reason": getattr(doc, "position_reason", None),
            "claims": len(getattr(doc, "claims", ()) or ()),
            "size": size,
            "doc_body_hash": getattr(doc, "body_hash", None),
            "relations": len(mapped["relations"]),
        },
        relations=mapped["relations"],
    )


def extract_from_bytes(
    data: bytes,
    path: str,
    *,
    content_oid: str | None = None,
    source_state: str = "FRESH",
    provided_anchor_id: str | None = None,
) -> D2Result:
    """Extract a claim from event bytes.  Never touches the filesystem."""
    if isinstance(data, str):  # tolerate text payloads
        data = data.encode("utf-8")
    hit, examined = probe_bytes(data)
    return _extract(
        data,
        path,
        size=len(data),
        probe_hit=hit,
        bytes_read=examined,
        content_oid=content_oid,
        source_state=source_state,
        provided_anchor_id=provided_anchor_id,
    )


def extract_from_path(
    path: str | os.PathLike[str],
    *,
    content_oid: str | None = None,
    source_state: str = "FRESH",
    provided_anchor_id: str | None = None,
) -> D2Result:
    """Read ``path`` once: probe first 4KB, then the remainder only on a hit."""
    rel = str(path)
    counters["disk_reads"] += 1
    try:
        with open(path, "rb") as handle:
            probe = handle.read(PROBE_BYTES)
            hit = HEADER_MARK in probe
            data = probe + (handle.read() if hit else b"")
            size = os.fstat(handle.fileno()).st_size
    except OSError as exc:
        return D2Result(
            path=rel,
            status=STATUS_UNREADABLE,
            content_oid=content_oid,
            source_state="DEGRADED",
            probe_hit=False,
            bytes_read=0,
            policy="probe_miss",
            evidence={"error_code": D2_E_CAPTURE, "error": f"cannot read: {exc}"},
        )
    counters["bytes_read"] += len(data)
    return _extract(
        data,
        rel,
        size=size,
        probe_hit=hit,
        bytes_read=len(data),
        content_oid=content_oid,
        source_state=source_state,
        provided_anchor_id=provided_anchor_id,
    )


# --------------------------------------------------------------------- schemas

_VALIDATORS: dict[str, Any] = {}
SCHEMAS = {
    "anchor_record": "anchor_record.schema.json",
    "pending_candidate": "pending_candidate.schema.json",
    "change_record": "change_record.schema.json",
    "anchor_relations": "anchor_relations.schema.json",
}


def load_schema(name: str) -> dict[str, Any]:
    source = SCHEMA_DIR / SCHEMAS[name]
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise _reject(D2_E_SCHEMA, f"cannot read schema {source}: {exc}") from exc


def validator(name: str) -> Any:
    cached = _VALIDATORS.get(name)
    if cached is not None:
        return cached
    try:
        import jsonschema  # local import: module stays importable without it
    except Exception as exc:  # noqa: BLE001
        raise _reject(D2_E_SCHEMA, f"jsonschema unavailable: {exc!r}") from exc
    built = jsonschema.Draft7Validator(load_schema(name))
    _VALIDATORS[name] = built
    return built


def validate_against(name: str, row: dict[str, Any]) -> None:
    """Validate ``row`` against a real public schema; raise ``D2-E-SCHEMA``."""
    problems = sorted(
        (f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
         for err in validator(name).iter_errors(row)),
    )
    if problems:
        raise _reject(D2_E_SCHEMA, f"{name} invalid: {problems[:5]}")


# ----------------------------------------------------------------------- index

class AnchorIndex:
    """In-memory minimal anchor index (path -> AnchorRecord semantics).

    Only point lookups (``by_path`` / ``anchor_map``) are offered for the hot
    path; a whole-corpus *disk* scan is intentionally not part of this API
    (GAP-A2).  ``rows()`` exposes the index content itself (what candidate
    production needs), never a filesystem enumeration.
    """

    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}

    def upsert(self, row: dict[str, Any]) -> dict[str, Any]:
        path = row.get("path")
        if not path:
            raise _reject(D2_E_PATH, "row has no path")
        self._rows[str(path)] = dict(row)
        return self._rows[str(path)]

    def delete(self, path: str) -> dict[str, Any] | None:
        return self._rows.pop(str(path), None)

    def by_path(self, path: str) -> dict[str, Any] | None:
        row = self._rows.get(str(path))
        return dict(row) if row is not None else None

    def anchor_map(self) -> dict[str, str]:
        return {
            row["anchor_id"]: path
            for path, row in self._rows.items()
            if row.get("anchor_id")
        }

    def rows(self) -> list[dict[str, Any]]:
        return [dict(row) for _, row in sorted(self._rows.items())]

    def rename(self, old: str, new: str) -> dict[str, Any] | None:
        row = self._rows.pop(str(old), None)
        if row is None:
            return None
        row["path"] = str(new)  # path only: id / generation / body_hash untouched
        self._rows[str(new)] = row
        return dict(row)

    def __len__(self) -> int:
        return len(self._rows)


# --------------------------------------------------------------------- pending

def idempotency_key(
    *,
    anchor_id: str | None,
    body_hash: str | None,
    content_oid: str | None,
    claim_type: str,
    generation: int,
    scope: str | None,
) -> str:
    """Contract formula; ``path`` is deliberately absent (rename-invariant)."""
    scope_id = scope or "unscoped"
    if anchor_id:
        material = "|".join(
            [anchor_id, str(body_hash or ""), EXTRACTOR_VERSION,
             str(claim_type), str(int(generation)), scope_id]
        )
    else:
        material = "|".join(
            [str(content_oid or ""), EXTRACTOR_VERSION, str(claim_type), scope_id]
        )
    return "sha256:" + hashlib.sha256(material.encode("utf-8")).hexdigest()


def _iso(now: datetime) -> str:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def pending_row(
    *,
    path: str,
    anchor_id: str | None,
    body_hash: str | None,
    content_oid: str | None,
    claim_type: str,
    generation: int,
    scope: str | None,
    origin: str = "declared",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build one PendingCandidate (schema-valid; ``closure_relevant`` is null)."""
    now = now or datetime.now(timezone.utc)
    key = idempotency_key(
        anchor_id=anchor_id,
        body_hash=body_hash,
        content_oid=content_oid,
        claim_type=claim_type,
        generation=generation,
        scope=scope,
    )
    row = {
        "candidate_id": "PC-" + key[len("sha256:"):][:32],
        "idempotency_key": key,
        "anchor_id": anchor_id,
        "path": path,
        "claim_type": claim_type,
        "scope": scope or "unscoped",
        "body_hash": body_hash,
        "content_oid": content_oid,
        "generation": int(generation),
        "provenance": "declared",
        "origin": origin,
        "pending_reason": PENDING_REASON,
        "state": PENDING_STATE,
        "age_s": 0.0,
        "retry_count": 0,
        "next_retry_at": None,
        "closure_relevant": None,
        "supersedes": None,
        "batch_key": None,
        "hard_ttl_at": _iso(now + HARD_TTL),
    }
    return row


class PendingStore:
    """Append-only JSONL candidate store.  Never formalizes, never writes .anchors."""

    def __init__(self, directory: str | os.PathLike[str], *, validate: bool = True,
                 now: datetime | None = None) -> None:
        self.directory = pathlib.Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "pending_candidates.jsonl"
        self.validate = validate
        self.now = now
        self._keys: set[str] = set()
        self.records: list[dict[str, Any]] = []

    def append(self, row: dict[str, Any]) -> dict[str, Any]:
        if self.validate:
            validate_against("pending_candidate", row)
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
        self.records.append(row)
        self._keys.add(row["idempotency_key"])
        return row

    def append_result(self, result: D2Result) -> dict[str, Any] | None:
        if result.status != STATUS_CLAIMED or not result.anchor_id:
            return None
        row = pending_row(
            path=result.path,
            anchor_id=result.anchor_id,
            body_hash=result.body_hash,
            content_oid=result.content_oid,
            claim_type=result.claim_type,
            generation=result.generation,
            scope=result.scope,
            origin=result.origin,
            now=self.now,
        )
        return self.append(row)

    def keys(self) -> list[str]:
        return sorted(self._keys)

    def duplicate(self, row: dict[str, Any]) -> bool:
        return row.get("idempotency_key") in self._keys

    def lines(self) -> list[str]:
        if not self.path.exists():
            return []
        return self.path.read_text(encoding="utf-8").splitlines()


# ---------------------------------------------------------------------- engine

def _as_event_bytes(change: dict[str, Any], event_bytes: bytes | str | None) -> bytes | None:
    data = event_bytes if event_bytes is not None else change.get("_bytes")
    if data is None:
        return None
    if isinstance(data, str):
        return data.encode("utf-8")
    return bytes(data)


class AnchorD2:
    """D2 boundary engine: change consumption + index + candidates + blind spots."""

    def __init__(self, *, pending_dir: str | os.PathLike[str] | None = None,
                 root: str | os.PathLike[str] | None = None,
                 now: datetime | None = None,
                 index: Any = None) -> None:
        self.index = index if index is not None else AnchorIndex()
        self.pending = PendingStore(pending_dir, now=now) if pending_dir else None
        self.root = pathlib.Path(root) if root is not None else None
        self.now = now
        self.tombstones: list[dict[str, Any]] = []
        self._blind: dict[str, dict[str, Any]] = {}
        # W1-C10: anchor_id -> {"path": str, "relations": [dict, ...]}
        self._relations: dict[str, dict[str, Any]] = {}

    def _disk_path(self, path: str) -> str:
        """Resolve a repo-relative path for the explicit disk fallback only.

        ``root is None`` resolves against the project root (WP-04 wire
        contract §2.3).  This is still only the *disk* fallback: it happens
        when event bytes are missing and is marked ``DEGRADED`` by the caller.
        """
        if os.path.isabs(path):
            return path
        base = self.root if self.root is not None else _PROJECT_ROOT
        return str(base / path)

    # ---------------- extraction bookkeeping ----------------
    def _record(self, result: D2Result) -> None:
        path = result.path
        if result.status == STATUS_OVERSIZE_BLIND:
            self._blind[path] = {
                "path": path,
                "reason": "oversize_header_beyond_probe",
                "policy": "visible_degraded",
            }
            return
        self._blind.pop(path, None)
        if result.status == STATUS_CLAIMED and result.anchor_id:
            self.index.upsert({
                "anchor_id": result.anchor_id,
                "path": path,
                "scope": result.scope or "unscoped",
                "claim_type": result.claim_type,
                "status": result.status_value,
                "body_hash": result.body_hash,
                "content_oid": result.content_oid,
                "generation": result.generation,
                "origin": result.origin,
                "source_state": result.source_state,
                "_d2_status": result.status,
            })
            # W1-C10: relations stay OUT of the index row (anchor_record must stay
            # schema-valid); they are tracked per anchor_id here.
            self._relations[result.anchor_id] = {
                "path": path,
                "relations": [dict(item) for item in result.relations],
            }
            if self.pending is not None:
                self.pending.append_result(result)
        elif result.status == STATUS_NO_HEADER:
            row = self.index.delete(path)
            if row and row.get("anchor_id"):
                self._relations.pop(row["anchor_id"], None)
        # unreadable: keep the previous row (explicit failure, not an absence)

    def extract(self, data: bytes, path: str, *, content_oid: str | None = None,
                source_state: str = "FRESH",
                provided_anchor_id: str | None = None) -> D2Result:
        result = extract_from_bytes(
            data, path, content_oid=content_oid, source_state=source_state,
            provided_anchor_id=provided_anchor_id,
        )
        self._record(result)
        return result

    def extract_path(self, path: str, *, content_oid: str | None = None,
                     source_state: str = "FRESH",
                     provided_anchor_id: str | None = None) -> D2Result:
        """Explicit disk read (baseline / reconciliation only, never the hot path)."""
        result = extract_from_path(
            self._disk_path(path), content_oid=content_oid, source_state=source_state,
            provided_anchor_id=provided_anchor_id,
        )
        result.path = path
        self._record(result)
        return result

    # ---------------- change consumption ----------------
    def apply_change(
        self,
        change: dict[str, Any],
        *,
        event_bytes: bytes | str | None = None,
        before_hash_resolver: Callable[[str], str | None] | None = None,
    ) -> dict[str, Any]:
        op = change.get("op")
        if op not in OPS:
            raise _reject(D2_E_OP, f"illegal op {op!r}; vocabulary is {list(OPS)}")
        has_from = bool(change.get("from"))
        if op == "rename" and not has_from:
            raise _reject(D2_E_RENAME, "rename requires 'from'")
        if op != "rename" and "from" in change and change.get("from") is not None:
            raise _reject(D2_E_RENAME, f"{op} must not carry 'from'")
        path = change.get("path")
        if not isinstance(path, str) or not path:
            raise _reject(D2_E_PATH, "change requires a non-empty string 'path'")

        if op == "delete":
            before = change.get("before_hash")
            if not before and before_hash_resolver is not None:
                before = before_hash_resolver(path)
            if not before:
                raise _reject(D2_E_BEFORE, "delete requires before_hash or a content-layer resolver")
            row = self.index.delete(path)
            deleted_anchor = (row or {}).get("anchor_id") or change.get("anchor_id")
            if deleted_anchor:
                self._relations.pop(deleted_anchor, None)
            tombstone = {
                "op": "delete",
                "path": path,
                "before_hash": before,
                "anchor_id": (row or {}).get("anchor_id") or change.get("anchor_id"),
                "seq": change.get("seq"),
            }
            self.tombstones.append(tombstone)
            return {
                "op": op,
                "path": path,
                "processed": True,
                "status": "tombstoned",
                "anchor_id": tombstone["anchor_id"],
                "before_hash": before,
                "source_state": "FRESH",
                "reread": False,
                "disk_read": False,
            }

        content_oid = change.get("content_oid")
        data = _as_event_bytes(change, event_bytes)
        reread = data is None
        if op == "rename":
            from_path = str(change["from"])
            migrated = self.index.rename(from_path, path)
            self._blind.pop(from_path, None)
            migrated_anchor = (migrated or {}).get("anchor_id")
            if migrated_anchor:
                entry = self._relations.get(migrated_anchor)
                if entry is not None:
                    entry["path"] = path
            result = None
            if data is not None:
                result = extract_from_bytes(
                    data, path, content_oid=content_oid,
                    provided_anchor_id=None,
                )
                if (result.status == STATUS_CLAIMED and migrated
                        and migrated.get("anchor_id")
                        and result.anchor_id != migrated["anchor_id"]):
                    raise _reject(
                        D2_E_ANCHOR_MISMATCH,
                        "rename re-extraction changed anchor_id "
                        f"({migrated.get('anchor_id')!r} -> {result.anchor_id!r})",
                    )
                if result.status == STATUS_CLAIMED and result.anchor_id:
                    self._relations[result.anchor_id] = {
                        "path": path,
                        "relations": [dict(item) for item in result.relations],
                    }
                self._blind.pop(path, None)
            return {
                "op": op,
                "path": path,
                "from": from_path,
                "processed": True,
                "status": (result.status if result is not None else "renamed"),
                "anchor_id": (migrated or {}).get("anchor_id"),
                "generation": (migrated or {}).get("generation"),
                "body_hash": (migrated or {}).get("body_hash"),
                "source_state": (result.source_state if result is not None else "FRESH"),
                "reread": False,
                "migrated": migrated is not None,
            }

        # add / modify
        if data is None:
            result = extract_from_path(
                self._disk_path(path), content_oid=content_oid, source_state="DEGRADED",
                provided_anchor_id=change.get("anchor_id"),
            )
            result.path = path  # keep the repo-relative identity of the index row
        else:
            result = extract_from_bytes(
                data, path, content_oid=content_oid, source_state="FRESH",
                provided_anchor_id=change.get("anchor_id"),
            )
        self._record(result)
        return {
            "op": op,
            "path": path,
            "processed": True,
            "status": result.status,
            "anchor_id": result.anchor_id,
            "claim_type": result.claim_type,
            "generation": result.generation,
            "body_hash": result.body_hash,
            "scope": result.scope,
            "source_state": result.source_state,
            "reread": reread,
            "probe_hit": result.probe_hit,
            "bytes_read": result.bytes_read,
            "policy": result.policy,
        }

    def apply_changes(self, changes: Iterable[dict[str, Any]], **kwargs: Any) -> dict[str, Any]:
        processed = 0
        results = []
        for change in changes:
            results.append(self.apply_change(change, **kwargs))
            processed += 1
        return {"processed": processed, "results": results}

    # ---------------- read side ----------------
    def candidate_rows(self) -> list[dict[str, Any]]:
        """AnchorRecord-semantics rows (real schema-validated; no envelope)."""
        out = []
        for row in self.index.rows():
            if not row.get("anchor_id"):
                continue
            candidate = {
                "anchor_id": row["anchor_id"],
                "path": row["path"],
                "scope": row.get("scope") or "unscoped",
                "claim_type": row.get("claim_type") or "custom",
                "status": row.get("status") or "declared",
                "body_hash": row.get("body_hash"),
                "content_oid": row.get("content_oid"),
                "generation": int(row.get("generation") or 1),
                "origin": row.get("origin") or "declared",
                "source_state": row.get("source_state") or "FRESH",
            }
            validate_against("anchor_record", candidate)
            out.append(candidate)
        out.sort(key=lambda item: (item["path"], item["anchor_id"]))
        return out

    def blind_spots(self) -> list[dict[str, Any]]:
        return [dict(self._blind[key]) for key in sorted(self._blind)]

    def relation_rows(self) -> list[dict[str, Any]]:
        """Read-only captured relations (only anchors that carry ≥1 edge)."""
        out: list[dict[str, Any]] = []
        for anchor_id in sorted(self._relations):
            entry = self._relations[anchor_id]
            relations = [dict(item) for item in entry.get("relations", ())]
            if not relations:
                continue
            out.append({
                "anchor_id": anchor_id,
                "path": entry.get("path"),
                "relations": relations,
            })
        return out

    def anchor_map(self) -> dict[str, str]:
        return self.index.anchor_map()

    def view(self) -> dict[str, Any]:
        return {"rows": self.candidate_rows(), "blind_count": len(self._blind)}

    def is_confirmed_empty(self) -> bool:
        return is_confirmed_empty(self.view())


def is_confirmed_empty(view: dict[str, Any]) -> bool:
    """``rows == 0`` only means "no anchors" when nothing is blind / not ready."""
    rows = view.get("rows") or []
    blind = int(view.get("blind_count") or 0)
    not_ready = int(view.get("not_ready_count") or 0)
    timeout = int(view.get("timeout_count") or 0)
    return len(rows) == 0 and blind == 0 and not_ready == 0 and timeout == 0


# ------------------------------------------------------------ kernel event wire
# WP-04 bridge wire (2026-11-16): D2 consumes kernel events on the production
# path.  Only *recognized* file-write shapes produce a change; everything else
# returns ``None`` (not an error).  A recognized-but-illegal event raises an
# explicit ``D2-E-*`` (fail-closed), never a silent skip.

KERNEL_CHANGE_TYPES = frozenset({"eureka.change", "anchor.change", "change.record"})
FILE_EVENT_OPS = {
    "file.written": "written",
    "file.edited": "modify",
    "file.deleted": "delete",
    "file.renamed": "rename",
}
TOOL_OPS = {
    "write": "write",
    "edit": "modify",
    "multiedit": "modify",
    "multi_edit": "modify",
    "patch": "modify",
    "apply_patch": "modify",
    "delete": "delete",
    "unlink": "delete",
    "remove": "delete",
    "rename": "rename",
    "move": "rename",
}

_WIRE_LOCK = threading.Lock()


def _wire_disabled_from_env() -> bool:
    raw = str(os.environ.get("EUREKA_ANCHOR_D2", "") or "").strip().lower()
    return raw in ("0", "false", "off", "no")


_WIRE: dict[str, Any] = {
    "wired": False,
    "disabled": _wire_disabled_from_env(),
    "reason": "",
    "events_seen": 0,
    "ingested": 0,
    "failed": 0,
    "last_error": None,
}


def set_wired(wired: bool, *, reason: str = "") -> None:
    """Mark D2 as wired (or explicitly down) for the injection side."""
    with _WIRE_LOCK:
        if _WIRE["disabled"]:
            _WIRE["wired"] = False
            _WIRE["reason"] = str(reason or "disabled")
            return
        _WIRE["wired"] = bool(wired)
        _WIRE["reason"] = str(reason or ("" if wired else "unwired"))


def wire_status() -> dict[str, Any]:
    """Wire snapshot: ``{wired, disabled, events_seen, ingested, failed, rows,
    blind, last_error}`` (never raises; no schema validation / no disk)."""
    with _WIRE_LOCK:
        status = dict(_WIRE)
    engine = _DEFAULT
    status["rows"] = len(engine.index) if engine is not None else 0
    status["blind"] = len(engine.blind_spots()) if engine is not None else 0
    status["prokaryon_tool"] = prokaryon_tool_status()
    return status


def reset_wire() -> dict[str, Any]:
    """Test hygiene: zero the wire counters and re-read the disable env."""
    with _WIRE_LOCK:
        _WIRE.update({
            "wired": False,
            "disabled": _wire_disabled_from_env(),
            "reason": "",
            "events_seen": 0,
            "ingested": 0,
            "failed": 0,
            "last_error": None,
        })
        snapshot = dict(_WIRE)
    reset_prokaryon_tool()
    return snapshot


def _first_path(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value:
            return value.replace("\\", "/")
    return None


def _event_content_bytes(data: dict[str, Any]) -> bytes | None:
    for key in ("content", "text"):
        value = data.get(key)
        if isinstance(value, str):
            return value.encode("utf-8")
        if isinstance(value, (bytes, bytearray)):
            return bytes(value)
    return None


def _change_from_tool(
    tool: Any,
    tool_input: Any,
    *,
    content_oid: str | None = None,
    anchor_id: str | None = None,
    seq: Any = None,
) -> dict[str, Any] | None:
    tool_name = str(tool or "").strip().lower()
    op = TOOL_OPS.get(tool_name)
    if op is None:
        return None
    payload = tool_input if isinstance(tool_input, dict) else {}
    change: dict[str, Any] = {"op": op, "seq": seq}
    if op == "rename":
        path = _first_path(
            payload.get("newPath"), payload.get("to"), payload.get("filePath"),
            payload.get("path"),
        )
        old = _first_path(payload.get("oldPath"), payload.get("from"))
        if not path:
            raise _reject(D2_E_PATH, "rename tool event carries no 'path'")
        if not old:
            raise _reject(D2_E_RENAME, "rename tool event carries no old path")
        change.update({"path": path, "from": old})
    elif op == "delete":
        path = _first_path(payload.get("filePath"), payload.get("path"))
        if not path:
            raise _reject(D2_E_PATH, "delete tool event carries no 'path'")
        change["path"] = path
    else:
        path = _first_path(payload.get("filePath"), payload.get("path"))
        if not path:
            raise _reject(D2_E_PATH, f"{tool_name} tool event carries no 'path'")
        change["path"] = path
        if tool_name == "write":
            existing = default_engine().index.by_path(path)
            change["op"] = "modify" if existing is not None else "add"
        data = _event_content_bytes(payload)
        if data is not None:
            change["_bytes"] = data
    if content_oid:
        change["content_oid"] = content_oid
    if anchor_id:
        change["anchor_id"] = anchor_id
    return change


# ------------------------------------------- prokaryon tool.call/tool.result
# W1-C1: Prokaryon emits durable ``tool.call`` -> ``tool.result`` pairs.  D2 is
# the pairing owner: a *successful* ``write`` result produces exactly one
# ChangeRecord; everything else is an explicit DEGRADED observation (never a
# manufactured absence).  Default OFF until ``source=prokaryon_tool`` lands in
# ``public/`` (see PROKARYON_TOOL_ENV).

_PROK_LOCK = threading.Lock()
_PROK_CLOCK: Callable[[], float] = time.monotonic
_PROK_STATE: dict[str, Any] = {
    "pending": {},   # (sessionID, tool_call_id) -> entry
    "order": [],     # FIFO of pending keys (bounded)
    "seen": {},      # (sessionID, tool_call_id) -> True (ordered set, bounded)
    "counters": {
        "calls": 0,
        "results": 0,
        "paired": 0,
        "change_records": 0,
        "failed_writes": 0,
        "orphan_results": 0,
        "unsupported_tools": 0,
        "replays": 0,
        "non_write_calls": 0,
        "degraded": 0,
    },
    "last_error": None,
}

_DRAFT_VALIDATORS: dict[str, Any] = {}


def prokaryon_tool_enabled() -> bool:
    """Feature flag (``EUREKA_ANCHOR_D2_PROKARYON_TOOL``).

    W1-C8: unset == **enabled**; only an explicit ``0/false/off/no`` turns the
    tool path off (the unique rollback switch).  ``source`` stays
    ``prokaryon_tool`` only — ``a1``/``reconcile`` can never masquerade.
    """
    raw = str(os.environ.get(PROKARYON_TOOL_ENV, "") or "").strip().lower()
    return raw not in ("0", "false", "off", "no")


def _prok_now() -> float:
    return _PROK_CLOCK()


def _prok_err(code: str, message: str) -> None:
    _PROK_STATE["last_error"] = {"code": str(code), "message": str(message)[:400]}


def prokaryon_tool_status() -> dict[str, Any]:
    """``wire_status()["prokaryon_tool"]`` block (add-only observation面)."""
    with _PROK_LOCK:
        payload = dict(_PROK_STATE["counters"])
        payload["enabled"] = prokaryon_tool_enabled()
        payload["pending_calls"] = len(_PROK_STATE["pending"])
        payload["seen_results"] = len(_PROK_STATE["seen"])
        last_error = _PROK_STATE["last_error"]
        payload["last_error"] = dict(last_error) if last_error else None
    return payload


def reset_prokaryon_tool() -> dict[str, Any]:
    """Test hygiene: drop pairing tables and zero the prokaryon counters."""
    with _PROK_LOCK:
        _PROK_STATE["pending"].clear()
        _PROK_STATE["order"].clear()
        _PROK_STATE["seen"].clear()
        for key in _PROK_STATE["counters"]:
            _PROK_STATE["counters"][key] = 0
        _PROK_STATE["last_error"] = None
    return prokaryon_tool_status()


def change_record_schema_path() -> pathlib.Path:
    """ChangeRecord schema path (env override -> public 1.1.0 default)."""
    raw = str(os.environ.get(CHANGE_RECORD_SCHEMA_ENV, "") or "").strip()
    return pathlib.Path(raw) if raw else DEFAULT_CHANGE_RECORD_SCHEMA


def public_schema_paths() -> dict[str, str]:
    """Read-only map of the public anchor schemas this module consumes.

    Values are always strings (even if a file is missing); the consumer is the
    one that fails closed on an unreadable path.
    """
    return {
        "change_record": str(PUBLIC_CHANGE_RECORD_SCHEMA),
        "header_v1": str(PUBLIC_HEADER_V1_SCHEMA),
        "header_v2": str(PUBLIC_HEADER_V2_SCHEMA),
        "relations": str(PUBLIC_RELATIONS_SCHEMA),
    }


def _draft_change_validator() -> Any:
    path = change_record_schema_path()
    cache_key = str(path)
    cached = _DRAFT_VALIDATORS.get(cache_key)
    if cached is not None:
        return cached
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise _reject(D2_E_SCHEMA, f"cannot read change-record schema {path}: {exc}") from exc
    except ValueError as exc:
        raise _reject(D2_E_SCHEMA, f"change-record schema is not JSON ({path}): {exc}") from exc
    try:
        import jsonschema  # local import: module stays importable without it
    except Exception as exc:  # noqa: BLE001
        raise _reject(D2_E_SCHEMA, f"jsonschema unavailable: {exc!r}") from exc
    try:
        built = jsonschema.Draft7Validator(schema)
    except Exception as exc:  # noqa: BLE001 - fail closed on a broken schema
        raise _reject(D2_E_SCHEMA, f"change-record schema is unusable: {exc!r}") from exc
    _DRAFT_VALIDATORS[cache_key] = built
    return built


def validate_prokaryon_change(change: dict[str, Any]) -> None:
    """Validate the draft 1.1.0 ChangeRecord (internal ``_*`` keys stripped)."""
    payload = {key: value for key, value in change.items() if not str(key).startswith("_")}
    problems = sorted(
        (f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
         for err in _draft_change_validator().iter_errors(payload)),
    )
    if problems:
        raise _reject(D2_E_SCHEMA, f"prokaryon change_record invalid: {problems[:5]}")


def _prok_key(data: dict[str, Any]) -> tuple[str, str] | None:
    session = data.get("sessionID")
    call_id = data.get("tool_call_id")
    if not isinstance(session, str) or not session:
        return None
    if not isinstance(call_id, str) or not call_id:
        return None
    return (session, call_id)


def _prok_arguments(raw: Any) -> dict[str, Any] | None:
    """Tolerant parse of ``tool.call.arguments`` (JSON string; dict tolerated)."""
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = bytes(raw).decode("utf-8")
        except UnicodeDecodeError:
            return None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return {}
        try:
            parsed = json.loads(text)
        except ValueError:
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


def _prok_repo_path(value: Any) -> str | None:
    """Repo-relative posix path or ``None`` (no guessing, no absolute paths)."""
    if not isinstance(value, str):
        return None
    text = value.strip().replace("\\", "/")
    if not text or text.startswith("/") or text.endswith("/"):
        return None
    if any(part in ("", ".", "..") for part in text.split("/")):
        return None
    return text


def _prok_pending_put(key: tuple[str, str], entry: dict[str, Any]) -> None:
    pending = _PROK_STATE["pending"]
    order = _PROK_STATE["order"]
    if key in pending:
        try:
            order.remove(key)
        except ValueError:
            pass
    while order and len(pending) >= PROKARYON_PENDING_MAX:
        oldest = order.pop(0)
        pending.pop(oldest, None)
    pending[key] = entry
    order.append(key)


def _prok_pending_pop(key: tuple[str, str]) -> dict[str, Any] | None:
    pending = _PROK_STATE["pending"]
    order = _PROK_STATE["order"]
    entry = pending.pop(key, None)
    try:
        order.remove(key)
    except ValueError:
        pass
    if entry is None:
        return None
    ttl = float(PROKARYON_CALL_TTL_S)
    if ttl > 0 and _prok_now() - float(entry.get("ts") or 0.0) > ttl:
        return None  # expired call: the late result becomes an explicit orphan
    return entry


def _prok_seen_first(key: tuple[str, str]) -> bool:
    seen = _PROK_STATE["seen"]
    if key in seen:
        return False
    seen[key] = True
    while len(seen) > PROKARYON_SEEN_MAX:
        seen.pop(next(iter(seen)))
    return True


def _prok_record_call(data: dict[str, Any]) -> None:
    key = _prok_key(data)
    name = str(data.get("name") or "").strip().lower()
    with _PROK_LOCK:
        _PROK_STATE["counters"]["calls"] += 1
        if key is None:
            _PROK_STATE["counters"]["degraded"] += 1
            _prok_err(D2_E_PAIR, "tool.call carries no sessionID/tool_call_id")
            return
        if name in PROKARYON_NON_WRITE_TOOLS:
            _PROK_STATE["counters"]["non_write_calls"] += 1
            _prok_pending_put(key, {"kind": "non_write", "name": name, "ts": _prok_now()})
            return
        if name not in PROKARYON_WRITE_TOOLS:
            _PROK_STATE["counters"]["unsupported_tools"] += 1
            _PROK_STATE["counters"]["degraded"] += 1
            _prok_err(
                "D2-E-UNSUPPORTED",
                f"prokaryon tool {name!r} is not a file-write tool (no delete/rename)",
            )
            _prok_pending_put(key, {"kind": "unsupported", "name": name, "ts": _prok_now()})
            return
        entry: dict[str, Any] = {
            "kind": "write",
            "name": name,
            "ts": _prok_now(),
            "path": None,
            "content": None,
            "error": None,
        }
        args = _prok_arguments(data.get("arguments"))
        if args is None:
            entry["error"] = D2_E_PATH
        else:
            entry["path"] = _prok_repo_path(args.get("path"))
            if entry["path"] is None:
                entry["error"] = D2_E_PATH
            content = args.get("content")
            if isinstance(content, str):
                entry["content"] = content
            elif entry["error"] is None:
                entry["error"] = D2_E_PATH
        if entry["error"]:
            _PROK_STATE["counters"]["degraded"] += 1
            _prok_err(entry["error"], "tool.call write arguments unusable (no guessing)")
        _prok_pending_put(key, entry)


def _prok_record_result(data: dict[str, Any]) -> dict[str, Any] | None:
    key = _prok_key(data)
    name = str(data.get("name") or "").strip().lower()
    with _PROK_LOCK:
        _PROK_STATE["counters"]["results"] += 1
        if key is not None and not _prok_seen_first(key):
            _PROK_STATE["counters"]["replays"] += 1
            return None
        entry = _prok_pending_pop(key) if key is not None else None
        if entry is None:
            _PROK_STATE["counters"]["orphan_results"] += 1
            _PROK_STATE["counters"]["degraded"] += 1
            _prok_err(D2_E_PAIR, f"tool.result without a pending tool.call (name={name!r})")
            return None
        if entry.get("kind") != "write":
            return None  # non-write / unsupported call: paired, never a change
        _PROK_STATE["counters"]["paired"] += 1
        if data.get("ok") is not True:
            _PROK_STATE["counters"]["failed_writes"] += 1
            return None
        if entry.get("error") or not entry.get("path") or entry.get("content") is None:
            _PROK_STATE["counters"]["degraded"] += 1
            _prok_err(
                entry.get("error") or D2_E_PATH,
                "write result cannot be paired to a usable request",
            )
            return None
        path = entry["path"]
        content = entry["content"]
        seq_raw = data.get("seq")
    # Outside the lock: index lookup + schema validation (no table mutation).
    op = "add"
    before_hash = None
    row = default_engine().index.by_path(path)
    if row is not None:
        before_hash = row.get("body_hash")
        if not _looks_sha256(before_hash):
            raise _reject(
                D2_E_BEFORE,
                f"modify {path!r} has no index body_hash before-image",
            )
        op = "modify"
    seq = seq_raw if isinstance(seq_raw, int) and not isinstance(seq_raw, bool) and seq_raw >= 0 else 0
    change: dict[str, Any] = {
        "op": op,
        "path": path,
        "anchor_id": None,
        "content_oid": None,
        "version": PROKARYON_VERSION,
        "source": PROKARYON_SOURCE,
        "seq": seq,
        "ts": max(0, int(time.time() * 1000)),
    }
    if before_hash is not None:
        change["before_hash"] = before_hash
    change["_bytes"] = content.encode("utf-8")
    validate_prokaryon_change(change)
    return change


def change_from_kernel_event(event: Any) -> dict[str, Any] | None:
    """Map one kernel event to a ChangeRecord (``None`` when it is not a file write).

    Recognized shapes (WP-04 wire contract §2.1):

    * explicit ``eureka.change`` / ``anchor.change`` / ``change.record``;
    * normalized ``session.next.tool.success`` (``data.tool`` / ``data.input``);
    * raw ``message.part.updated`` whose ``part.type == "tool"`` reached
      ``state.status == "completed"``;
    * ``file.written`` / ``file.edited`` / ``file.deleted`` / ``file.renamed``;
    * Prokaryon durable ``tool.call`` / ``tool.result`` (W1-C1; only when
      ``EUREKA_ANCHOR_D2_PROKARYON_TOOL`` is enabled — otherwise ``None``).

    A recognized event without a path raises ``D2-E-PATH`` (never a silent skip).
    """
    if not isinstance(event, dict):
        return None
    event_type = str(event.get("type") or "")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}

    if event_type in KERNEL_CHANGE_TYPES:
        record = data.get("change") if isinstance(data.get("change"), dict) else data
        change = dict(record)
        op = change.get("op")
        if op not in OPS:
            raise _reject(D2_E_OP, f"illegal op {op!r}; vocabulary is {list(OPS)}")
        has_from = bool(change.get("from"))
        if op == "rename" and not has_from:
            raise _reject(D2_E_RENAME, "rename requires 'from'")
        if op != "rename" and change.get("from") is not None:
            raise _reject(D2_E_RENAME, f"{op} must not carry 'from'")
        if not isinstance(change.get("path"), str) or not change.get("path"):
            raise _reject(D2_E_PATH, "change record requires a non-empty 'path'")
        return change

    if event_type == "file.written":
        path = _first_path(data.get("path"), data.get("filePath"), data.get("file"))
        if not path:
            raise _reject(D2_E_PATH, "file.written event carries no 'path'")
        change = {
            "op": "modify" if default_engine().index.by_path(path) is not None else "add",
            "path": path,
            "content_oid": data.get("content_oid") or data.get("contentOid"),
            "anchor_id": data.get("anchor_id") or data.get("anchorId"),
            "seq": data.get("seq"),
        }
        payload = _event_content_bytes(data)
        if payload is not None:
            change["_bytes"] = payload
        return change

    if event_type in FILE_EVENT_OPS:
        op = FILE_EVENT_OPS[event_type]
        if op == "rename":
            path = _first_path(data.get("path"), data.get("newPath"), data.get("to"))
            old = _first_path(data.get("from"), data.get("oldPath"))
            if not path:
                raise _reject(D2_E_PATH, "file.renamed event carries no 'path'")
            if not old:
                raise _reject(D2_E_RENAME, "file.renamed event carries no 'from'")
            return {"op": "rename", "path": path, "from": old, "seq": data.get("seq")}
        path = _first_path(data.get("path"), data.get("filePath"), data.get("file"))
        if not path:
            raise _reject(D2_E_PATH, f"{event_type} event carries no 'path'")
        return {
            "op": op,
            "path": path,
            "content_oid": data.get("content_oid") or data.get("contentOid"),
            "anchor_id": data.get("anchor_id") or data.get("anchorId"),
            "seq": data.get("seq"),
        }

    if event_type in ("tool.call", "tool.result"):
        # W1-C1: env-gated; with the flag off the recognized set is unchanged.
        if not prokaryon_tool_enabled():
            return None
        if event_type == "tool.call":
            _prok_record_call(data)
            return None
        return _prok_record_result(data)

    tool = None
    tool_input: Any = {}
    if event_type == "session.next.tool.success":
        tool = data.get("tool")
        tool_input = data.get("input")
    elif event_type == "message.part.updated":
        part = data.get("part")
        if not isinstance(part, dict) or part.get("type") != "tool":
            return None
        state = part.get("state") if isinstance(part.get("state"), dict) else {}
        if state.get("status") != "completed":
            return None
        tool = part.get("tool")
        tool_input = state.get("input")
    else:
        return None

    return _change_from_tool(
        tool,
        tool_input,
        content_oid=data.get("content_oid") or data.get("contentOid"),
        anchor_id=data.get("anchor_id") or data.get("anchorId"),
        seq=data.get("seq"),
    )


def _resolve_before_hash(path: str) -> str | None:
    """Index lookup used as the delete before-image resolver (never a disk read)."""
    row = default_engine().index.by_path(path)
    return (row or {}).get("body_hash")


def observe_kernel_event(event: Any) -> dict[str, Any] | None:
    """Consume one kernel event; explicit rejection is re-raised (fail-closed)."""
    if not isinstance(event, dict):
        return None
    with _WIRE_LOCK:
        if _WIRE["disabled"] or not _WIRE["wired"]:
            return None
        _WIRE["events_seen"] += 1
    try:
        change = change_from_kernel_event(event)
        if change is None:
            return None
        result = default_engine().apply_change(
            change,
            event_bytes=change.get("_bytes"),
            before_hash_resolver=_resolve_before_hash,
        )
        if change.get("source") == PROKARYON_SOURCE:
            with _PROK_LOCK:
                _PROK_STATE["counters"]["change_records"] += 1
    except Exception as exc:  # noqa: BLE001 - record, then re-raise explicitly
        with _WIRE_LOCK:
            _WIRE["failed"] += 1
            _WIRE["last_error"] = {
                "code": getattr(exc, "code", type(exc).__name__),
                "message": str(exc)[:400],
            }
        raise
    with _WIRE_LOCK:
        _WIRE["ingested"] += 1
    return result


# ------------------------------------------------------------------ default api

_DEFAULT: AnchorD2 | None = None


def default_engine() -> AnchorD2:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = AnchorD2()
    return _DEFAULT


def reset_default_engine() -> None:
    """Test hygiene: drop the process-wide engine (index / blind / tombstones)."""
    global _DEFAULT
    _DEFAULT = None


def pending_disabled() -> bool:
    """W1-C9 master switch: ``EUREKA_ANCHOR_PENDING=0`` disables the surface."""
    raw = str(os.environ.get(PENDING_ENV, "") or "").strip().lower()
    return raw in _PENDING_DISABLED_VALUES


def default_pending_dir() -> str:
    """``EUREKA_ANCHOR_PENDING_DIR`` -> module0 ``data/anchor_pending``.

    Returns ``""`` when the pending surface is disabled (W1-C9) so callers that
    pass this value (e.g. the bridge) never build a ``PendingStore``.
    """
    if pending_disabled():
        return ""
    raw = str(os.environ.get(PENDING_DIR_ENV, "") or "").strip()
    if raw:
        return raw
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return str(pathlib.Path(user_data).expanduser() / "anchor_pending")
    return str(DEFAULT_MODULE0_DATA_DIR / "anchor_pending")


def pending_store_dir() -> str:
    """Actual pending directory of the default engine (``""`` when unconfigured)."""
    engine = _DEFAULT
    if engine is None or engine.pending is None:
        return ""
    return str(engine.pending.directory)


def configure_default_engine(
    *,
    pending_dir: str | os.PathLike[str] | None = None,
    root: str | os.PathLike[str] | None = None,
    index: Any = None,
) -> None:
    """Drop the cached engine and rebuild it from the given parameters.

    ``pending_dir`` activates a :class:`PendingStore`; ``index`` injects a
    persistent index object (W1-C4).  Everything omitted keeps the default
    (no store / in-memory index).
    """
    global _DEFAULT
    _DEFAULT = AnchorD2(pending_dir=pending_dir, root=root, index=index)


def pending_available() -> bool:
    """True only when the default engine has a configured pending store."""
    engine = _DEFAULT
    return bool(engine is not None and engine.pending is not None)


def pending_rows() -> list[dict[str, Any]]:
    """Read-only view of the default engine's pending JSONL.

    An unconfigured store returns ``[]`` **and** ``pending_available()`` stays
    ``False`` — "not configured" is never disguised as "no pending".
    """
    engine = _DEFAULT
    if engine is None or engine.pending is None:
        return []
    rows: list[dict[str, Any]] = []
    for line in engine.pending.lines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except ValueError as exc:
            raise _reject(D2_E_SCHEMA, f"pending row is not JSON: {exc}") from exc
        if isinstance(row, dict):
            rows.append(row)
    return rows


PENDING_ACK_FILENAME = "pending_ack.jsonl"


def _parse_iso_utc(value: Any) -> datetime:
    """Parse an ISO8601 value into an aware UTC datetime (ValueError on junk)."""
    text = str(value).strip()
    if not text:
        raise ValueError("empty ISO8601 value")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def ack_pending(
    *,
    candidate_id: str | None = None,
    idempotency_key: str | None = None,
    actor: str = "",
    reason: str = "",
    action: str = "ack",
    until: str | None = None,
) -> dict[str, Any]:
    """Append one ack record to ``<pending_dir>/pending_ack.jsonl`` (W1-C9).

    Append-only: a repeated ack is written again (idempotent *semantically* —
    blocking state stays acknowledged), never rewritten in place.  Raises
    ``ValueError`` when neither identifier is given or when no store is
    configured (never silent).
    """
    cand = str(candidate_id).strip() if candidate_id else ""
    key = str(idempotency_key).strip() if idempotency_key else ""
    if not cand and not key:
        raise ValueError("ack_pending requires candidate_id or idempotency_key")
    directory = pending_store_dir()
    if not directory:
        raise ValueError("no pending store configured; cannot ack pending rows")
    if until is not None:
        _parse_iso_utc(until)  # validate early: bad input must not be persisted
    row: dict[str, Any] = {
        "action": str(action or "ack"),
        "candidate_id": cand or None,
        "idempotency_key": key or None,
        "actor": str(actor or ""),
        "reason": str(reason or ""),
        "until": str(until) if until is not None else None,
        "ts": max(0, int(time.time() * 1000)),
    }
    path = pathlib.Path(directory) / PENDING_ACK_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return row


def pending_ack_rows() -> list[dict[str, Any]]:
    """Read-only view of the append-only ack log (``[]`` when unconfigured)."""
    directory = pending_store_dir()
    if not directory:
        return []
    path = pathlib.Path(directory) / PENDING_ACK_FILENAME
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except ValueError as exc:
            raise _reject(D2_E_SCHEMA, f"pending ack row is not JSON: {exc}") from exc
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _ack_is_active(ack: dict[str, Any], now: datetime) -> bool:
    """An ack is active until its ``until`` instant (no ``until`` == forever)."""
    until = ack.get("until")
    if not until:
        return True
    try:
        return _parse_iso_utc(until) > now
    except ValueError:
        return False


def _pending_row_expired(row: dict[str, Any], now: datetime) -> bool:
    """TTL observation only: expiry never auto-releases a blocking row."""
    ttl = row.get("hard_ttl_at")
    if not ttl:
        return False
    try:
        return _parse_iso_utc(ttl) < now
    except ValueError:
        return False


def pending_blocking_rows() -> list[dict[str, Any]]:
    """Pending rows not covered by an active ack (W1-C9).

    TTL expiry does **not** unblock: an expired row stays blocking but carries
    ``expired=True``.  Unconfigured store -> ``[]`` (``pending_available`` stays
    ``False``).
    """
    engine = _DEFAULT
    if engine is None or engine.pending is None:
        return []
    now = datetime.now(timezone.utc)
    active = [ack for ack in pending_ack_rows() if _ack_is_active(ack, now)]
    acked_candidates = {
        ack.get("candidate_id") for ack in active if ack.get("candidate_id")
    }
    acked_keys = {
        ack.get("idempotency_key") for ack in active if ack.get("idempotency_key")
    }
    blocking: list[dict[str, Any]] = []
    for row in pending_rows():
        cand = row.get("candidate_id")
        key = row.get("idempotency_key")
        if (cand and cand in acked_candidates) or (key and key in acked_keys):
            continue
        item = dict(row)
        item["expired"] = _pending_row_expired(row, now)
        blocking.append(item)
    return blocking


def pending_status() -> dict[str, Any]:
    """Observable pending state (W1-C9 §11 fields; never raises)."""
    status: dict[str, Any] = {
        "available": pending_available(),
        "disabled": pending_disabled(),
        "store_dir": pending_store_dir(),
        "ack_path": "",
        "total": 0,
        "blocking": 0,
        "acked": 0,
        "expired": 0,
        "last_error": None,
    }
    store = status["store_dir"]
    if store:
        status["ack_path"] = str(pathlib.Path(store) / PENDING_ACK_FILENAME)
    if not status["available"]:
        return status
    try:
        total = len(pending_rows())
        blocking = pending_blocking_rows()
    except D2Error as exc:
        status["last_error"] = {"code": exc.code, "message": str(exc)[:400]}
        return status
    status["total"] = total
    status["blocking"] = len(blocking)
    status["acked"] = max(0, total - len(blocking))
    status["expired"] = sum(1 for row in blocking if row.get("expired"))
    return status


def apply_change(
    change: dict[str, Any],
    *,
    event_bytes: bytes | str | None = None,
    before_hash_resolver: Callable[[str], str | None] | None = None,
) -> dict[str, Any]:
    return default_engine().apply_change(
        change, event_bytes=event_bytes, before_hash_resolver=before_hash_resolver,
    )


def candidate_rows() -> list[dict[str, Any]]:
    return default_engine().candidate_rows()


def relation_rows() -> list[dict[str, Any]]:
    """Module-level relation view (W1-C10; consumed by bridge snapshot)."""
    return default_engine().relation_rows()


def blind_spots() -> list[dict[str, Any]]:
    return default_engine().blind_spots()


__all__ = [
    "PROBE_BYTES",
    "EXTRACTOR_VERSION",
    "D2Error",
    "D2Result",
    "AnchorD2",
    "AnchorIndex",
    "PendingStore",
    "probe_bytes",
    "extract_from_bytes",
    "extract_from_path",
    "idempotency_key",
    "pending_row",
    "validate_against",
    "load_schema",
    "is_confirmed_empty",
    "apply_change",
    "candidate_rows",
    "relation_rows",
    "blind_spots",
    "default_engine",
    "reset_default_engine",
    "change_from_kernel_event",
    "observe_kernel_event",
    "set_wired",
    "wire_status",
    "reset_wire",
    "configure_default_engine",
    "default_pending_dir",
    "pending_rows",
    "pending_available",
    "PENDING_ENV",
    "pending_disabled",
    "pending_store_dir",
    "ack_pending",
    "pending_ack_rows",
    "pending_blocking_rows",
    "pending_status",
    "prokaryon_tool_enabled",
    "prokaryon_tool_status",
    "reset_prokaryon_tool",
    "change_record_schema_path",
    "public_schema_paths",
    "PUBLIC_SCHEMA_DIR",
    "PUBLIC_CHANGE_RECORD_SCHEMA",
    "PUBLIC_HEADER_V1_SCHEMA",
    "PUBLIC_HEADER_V2_SCHEMA",
    "PUBLIC_RELATIONS_SCHEMA",
    "validate_prokaryon_change",
    "counters",
    "reset_counters",
    "D2_E_CAPTURE",
    "D2_E_OP",
    "D2_E_RENAME",
    "D2_E_BEFORE",
    "D2_E_ANCHOR_MISMATCH",
    "D2_E_PATH",
    "D2_E_SCHEMA",
    "D2_E_PAIR",
    "PROKARYON_TOOL_ENV",
    "CHANGE_RECORD_SCHEMA_ENV",
    "PENDING_DIR_ENV",
    "PROKARYON_SOURCE",
    "PROKARYON_VERSION",
]
