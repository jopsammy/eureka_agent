#!/usr/bin/env python3
"""Real anchor-snapshot producer (``hsg-real-snapshot/v3``, three-lens batch).

Default = the full batch scanned across three canonical corpora. Counts are
**derived from the live scan at run time**, never frozen to a batch timestamp
(a live anchor status change must never refuse the whole run)::

    f701    .eureka/.anchors/specs/F701_eureka-prokaryon/*.md
    legacy  modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/new_standard/documents/*.md
    h14     modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents/*.md

(At the 2026-11-20 three-lens cut-over this was 5 / 86 / 44 documents; the
counts move with the anchors, the structure does not.)

Single allowed chain (frozen capture layer, no second schema truth)::

    extractors.header_declared.extract_declared
      -> core.api.AnchorLeaf
      -> core.merkle.merkle_root(sorted(leaves, key=(anchor_id, generation)))
      -> ui/data/real_snapshot.json

Semantic authority: ``evidence/tasks/f37/hsg/three_lens/CONTRACT.md`` (group
frozen contract).  This producer only *projects*; it never invents a status,
never guesses a lens, and never trims the root through an "active" subset
(``active`` / ``current`` / ``fixed`` are removed semantics).

``lens`` is derived from ``status`` alone::

    closed                -> closed     (ring r=104)
    declared, reopened    -> open       (ring r=166)
    unverified            -> unknown    (ring r=232)
    archived              -> archived   (archive band, NOT a fourth ring)

Any other ``status`` refuses the whole run (``STATUS_UNSUPPORTED``) — no
guessing, no fallback.

Refusal is whole-run (no partial output): a distinct error code is emitted as
structured JSON on stdout and the process exits ``2``.

Exit codes: ``0`` success, ``2`` refusal (structured error), ``3`` selfcheck /
red-first assertion failure.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import time
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterator, Mapping, Sequence

try:  # Windows console hardening (must never crash on exotic code pages)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # pragma: no cover - non-reconfigurable stream
    pass

UI_DIR = Path(__file__).resolve().parent
MODULE_DIR = UI_DIR.parent
REPO_ROOT = MODULE_DIR.parent.parent


def _resolve_data_dir() -> Path:
    raw = str(os.environ.get("EUREKA_HSG_DATA_DIR") or "").strip()
    return Path(raw).expanduser() if raw else UI_DIR / "data"


DATA_DIR = _resolve_data_dir()

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from core.api import AnchorLeaf  # noqa: E402
from core.merkle import leaf_hash, merkle_root  # noqa: E402
from extractors.header_declared import (  # noqa: E402
    CARRIER_ANCHOR,
    CARRIER_DUAL,
    CARRIER_HEADER,
    HEADER_SCHEMAS,
    HeaderCaptureError,
    claim_relations,
    extract_declared,
)

SNAPSHOT_SCHEMA = "hsg-real-snapshot/v3"
RELATION_SCHEMA = "anchor-relation/v2"
SOURCE = "header"
SCOPE = "f37/homura-s-gun+legacy+f701"
PRODUCER_REL = "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py"
ROOT_ORDERING = "anchor_id,generation"

DEFAULT_OUT = DATA_DIR / "real_snapshot.json"
DEFAULT_CLASSIFICATION = REPO_ROOT / "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/b/classification.json"

# --- wall (short, read-only pipeline; no network / no subprocess) -----------
WALL_SECONDS = 120.0
STEP_SECONDS = 30.0

# --- refusal codes -----------------------------------------------------------
STATUS_UNSUPPORTED = "STATUS_UNSUPPORTED"
CORPUS_EMPTY = "CORPUS_EMPTY"
DUPLICATE_IDENTITY = "DUPLICATE_IDENTITY"
ROOT_LEAF_COUNT = "ROOT_LEAF_COUNT"
COUNT_MISMATCH = "COUNT_MISMATCH"
DOC_UNREADABLE = "DOC_UNREADABLE"
LEGACY_CARRIER = "LEGACY_CARRIER"
HEADER_POSITION_INVALID = "HEADER_POSITION_INVALID"
HEADER_SCHEMA_INVALID = "HEADER_SCHEMA_INVALID"
HEADER_NO_CLAIM = "HEADER_NO_CLAIM"
HEADER_CLAIM_COUNT = "HEADER_CLAIM_COUNT"
CLASSIFICATION_MISSING = "CLASSIFICATION_MISSING"
RELATION_INVALID = "RELATION_INVALID"
WALL_EXCEEDED = "WALL_EXCEEDED"
STALL = "STALL"
REPO_ROOT_INVALID = "REPO_ROOT_INVALID"

EXPECTED_H14_S3A_RELATIONS = {
    ("h14.task.s3a-power-control", "h14.task.s1-activation", "depends_on"),
    ("h14.task.s3a-power-control", "h14.task.s2-b-delegation", "depends_on"),
    ("h14.task.s3a-power-control", "h14.task.s2-continuity", "depends_on"),
}

STATUS_LENS = {
    "closed": "closed",
    "declared": "open",
    "reopened": "open",
    "unverified": "unknown",
    "archived": "archived",
}
RING_LENSES = ("closed", "open", "unknown")

# Removed semantics (CONTRACT §一-2 / §三): these words must never survive as a
# field name / label / bucket.  A `current-note.md` inside an `asserted_status`
# string is verbatim prose, not a field, so only *names* are gated.
FORBIDDEN_LABELS = ("active", "current", "fixed")
REMOVED_TOP_LEVEL = ("state", "state_counts", "clusters", "views", "settled")
# provenance block frozen by CONTRACT §三 (the deletion is expressed by absence).
PROVENANCE_KEYS = (
    "source",
    "corpora",
    "leaf_claim_payload",
    "document_count",
    "root_source",
    "root_ordering",
    "root_covers",
)


def is_forbidden_key(key: str) -> bool:
    """True for any ``active*`` field name, and for ``current`` / ``fixed``."""
    return key in FORBIDDEN_LABELS or key.startswith("active")


class SnapshotError(Exception):
    """Distinct refusal reason (never a partial snapshot)."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        document: str | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.document = document
        self.detail: dict[str, Any] = dict(detail or {})

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SNAPSHOT_SCHEMA,
            "status": "error",
            "error": {
                "code": self.code,
                "message": self.message,
                "document": self.document,
                "detail": self.detail,
            },
        }


# ---------------------------------------------------------------------------
# corpora table (frozen by CONTRACT §二)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Corpus:
    id: str
    rel_root: str
    classification_rel: str | None = None

    @property
    def root(self) -> Path:
        return REPO_ROOT / self.rel_root


CORPORA: tuple[Corpus, ...] = (
    Corpus("f701", ".eureka/.anchors/specs/F701_eureka-prokaryon"),
    Corpus("legacy", "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/new_standard/documents"),
    Corpus("h14", "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents", "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/b/classification.json"),
)
CORPUS_IDS = tuple(corpus.id for corpus in CORPORA)
CORPUS_BY_ID = {corpus.id: corpus for corpus in CORPORA}

# Generic repo corpora (non-eureka_agent repo root): `.eureka/.anchors` + root `.anchors`.
REPO_CORPORA: tuple[Corpus, ...] = (
    Corpus("eureka", ".eureka/.anchors"),
    Corpus("anchors", ".anchors"),
)

REPO_STATUS_MAP = {
    "closed": "closed",
    "settled": "closed",
    "已闭合": "closed",
    "已关闭": "closed",
    "闭合": "closed",
    "declared": "declared",
    "reopened": "declared",
    "open": "declared",
    "未闭合": "declared",
    "进行中": "declared",
    "推进中": "declared",
    "unverified": "unverified",
    "unknown": "unverified",
    "不可判定": "unverified",
    "当前不可判定": "unverified",
    "未验证": "unverified",
    "未知": "unverified",
    "待分析": "unverified",
    "阻塞": "unverified",
    "archived": "archived",
    "archive": "archived",
    "归档": "archived",
    "已归档": "archived",
}


def repo_cache_path(repo_root: str | Path) -> Path:
    """Per-repo cache file under ui/data/repos/<hash>.json (never the default snapshot)."""
    resolved = Path(repo_root).resolve()
    digest = hashlib.sha256(
        os.path.normcase(str(resolved)).encode("utf-8")
    ).hexdigest()[:16]
    return DATA_DIR / "repos" / f"{digest}.json"


def same_repo_root(left: str | Path, right: str | Path) -> bool:
    return os.path.normcase(str(Path(left).resolve())) == os.path.normcase(
        str(Path(right).resolve())
    )


def canonical_repo_status(raw: Any) -> str:
    """Map repo-level status tokens to the canonical status vocabulary.

    Unknown / unrecognized tokens map to ``unverified`` (lens ``unknown``);
    repo scans never refuse the whole run for an unfamiliar status token.
    """
    if isinstance(raw, str):
        token = raw.strip()
        if token:
            mapped = REPO_STATUS_MAP.get(token)
            if mapped is not None:
                return mapped
            mapped = REPO_STATUS_MAP.get(token.lower())
            if mapped is not None:
                return mapped
    return "unverified"

# Counts are NOT frozen to a batch timestamp: every count below is derived from
# the live scan of the canonical corpora. Only the *structural* invariants
# (header uniqueness, status->lens mapping, lens/root recomputation, duplicate
# identity, legacy-archived band, captured relations) are hard-gated.


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def rel_posix(path: str | Path) -> str:
    candidate = Path(path)
    try:
        return candidate.resolve().relative_to(REPO_ROOT).as_posix()
    except (ValueError, OSError):
        return candidate.resolve().as_posix()


def sha256_bytes(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sorted_counts(counter: Mapping[str, int]) -> dict[str, int]:
    return {key: int(counter[key]) for key in sorted(counter)}


@dataclass(frozen=True)
class DocumentRecord:
    """One scanned document plus its projected classification."""

    path: Path
    rel: str
    declared: Any
    claim: Mapping[str, Any]
    leaf: AnchorLeaf
    family: str
    doc_kind: str
    corpus: str
    content_hash: str


# ---------------------------------------------------------------------------
# scan / classify
# ---------------------------------------------------------------------------


def load_classification(path: str | Path) -> dict[str, dict[str, str]]:
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SnapshotError(
            DOC_UNREADABLE,
            f"cannot read classification: {exc}",
            document=rel_posix(source),
        ) from exc
    documents = data.get("documents") if isinstance(data, Mapping) else None
    if not isinstance(documents, list):
        raise SnapshotError(
            DOC_UNREADABLE,
            "classification has no documents[] list",
            document=rel_posix(source),
        )
    table: dict[str, dict[str, str]] = {}
    for entry in documents:
        if not isinstance(entry, Mapping):
            continue
        slug = entry.get("slug")
        if not isinstance(slug, str) or not slug:
            continue
        table[slug] = {
            "family": str(entry.get("family") or ""),
            "kind": str(entry.get("kind") or ""),
        }
    return table


def list_documents(directory: str | Path, *, corpus_id: str) -> list[Path]:
    root = Path(directory)
    if not root.is_dir():
        raise SnapshotError(
            DOC_UNREADABLE,
            "corpus directory does not exist or is not a directory",
            document=rel_posix(root),
            detail={"corpus": corpus_id},
        )
    files = sorted(
        (item for item in root.iterdir() if item.is_file() and item.suffix.lower() == ".md"),
        key=lambda item: item.name,
    )
    if not files:
        raise SnapshotError(
            CORPUS_EMPTY,
            "corpus has no .md documents",
            document=rel_posix(root),
            detail={"corpus": corpus_id},
        )
    return files


def _check_claim(claim: Mapping[str, Any], rel: str) -> None:
    missing: list[str] = []
    for key in ("id", "subject", "claim_type", "asserted_status", "status"):
        if key not in claim:
            missing.append(key)
    subject = claim.get("subject")
    if not isinstance(subject, Mapping):
        missing.append("subject{kind,id}")
    else:
        if not isinstance(subject.get("kind"), str) or not subject.get("kind"):
            missing.append("subject.kind")
        if not isinstance(subject.get("id"), str) or not subject.get("id"):
            missing.append("subject.id")
    if not isinstance(claim.get("id"), str) or not claim.get("id"):
        if "id" not in missing:
            missing.append("id")
    if missing:
        raise SnapshotError(
            HEADER_SCHEMA_INVALID,
            "header claim is missing required fields",
            document=rel,
            detail={"missing": missing},
        )


def make_leaf(declared: Any, claim: Mapping[str, Any], content_hash: str) -> AnchorLeaf:
    """AnchorLeaf carrying the full claim (frozen capture layer contract)."""
    subject = claim.get("subject") or {}
    return AnchorLeaf(
        anchor_id=claim["id"],
        generation=claim.get("generation", 0),
        scope=declared.scope,
        subject_kind=subject["kind"],
        subject_id=subject["id"],
        claim_type=claim["claim_type"],
        asserted_status=claim["asserted_status"],
        status=claim["status"],
        content_hash=content_hash,
        body_hash=declared.body_hash,
        provenance=claim.get("provenance", "declared"),
        asserted_at=claim.get("asserted_at", ""),
        claim=dict(claim),
        evidence=tuple(claim.get("evidence") or ()),
        authority=dict(claim.get("authority") or {}),
        valid_until=dict(claim.get("valid_until") or {}),
    )


def _single_claim(declared: Any, rel: str) -> Mapping[str, Any]:
    claims = list(declared.claims or ())
    if not claims:
        raise SnapshotError(
            HEADER_NO_CLAIM,
            "anchor-header block declares no claims",
            document=rel,
        )
    if len(claims) > 1:
        raise SnapshotError(
            HEADER_CLAIM_COUNT,
            "anchor-header block declares more than one claim",
            document=rel,
            detail={
                "claims": len(claims),
                "anchor_ids": [
                    claim.get("id") if isinstance(claim, Mapping) else None for claim in claims
                ],
            },
        )
    return claims[0]


def _refuse_if_invalid(declared: Any, rel: str) -> Mapping[str, Any]:
    if declared.carrier in (CARRIER_ANCHOR, CARRIER_DUAL):
        raise SnapshotError(
            LEGACY_CARRIER,
            f"carrier is '{declared.carrier}'; only 'header' is accepted",
            document=rel,
            detail={"carrier": declared.carrier, "anchor_blocks": len(declared.anchor_blocks)},
        )
    if declared.carrier != CARRIER_HEADER or not declared.position_ok:
        raise SnapshotError(
            HEADER_POSITION_INVALID,
            "anchor-header block is missing or not the first fenced block",
            document=rel,
            detail={"carrier": declared.carrier, "position_reason": declared.position_reason},
        )
    if declared.schema_value not in HEADER_SCHEMAS:
        raise SnapshotError(
            HEADER_SCHEMA_INVALID,
            f"schema is {declared.schema_value!r}; expected one of {HEADER_SCHEMAS!r}",
            document=rel,
            detail={"schema": declared.schema_value},
        )
    return _single_claim(declared, rel)


def lens_for_status(status: Any, *, document: str | None = None) -> str:
    """Single mechanical mapping ``status -> lens``; anything else refuses."""
    if isinstance(status, str):
        lens = STATUS_LENS.get(status)
        if lens is not None:
            return lens
    raise SnapshotError(
        STATUS_UNSUPPORTED,
        f"status {status!r} has no mechanical lens mapping "
        f"(supported: {sorted(STATUS_LENS)})",
        document=document,
        detail={"status": status},
    )


def _mechanical_family(claim_type: Any) -> str:
    value = claim_type if isinstance(claim_type, str) else ""
    if value == "closure":
        return "state"
    if value == "craft":
        return "craft"
    return "other"


def collect_records(
    corpora: Sequence[Corpus],
    classifications: Mapping[str, Mapping[str, Mapping[str, str]]],
) -> list[DocumentRecord]:
    records: list[DocumentRecord] = []
    for corpus in corpora:
        table = classifications.get(corpus.id, {})
        for path in list_documents(corpus.root, corpus_id=corpus.id):
            rel = rel_posix(path)
            try:
                raw = path.read_bytes()
            except OSError as exc:
                raise SnapshotError(DOC_UNREADABLE, f"cannot read document: {exc}", document=rel) from exc
            try:
                declared = extract_declared(path)
            except HeaderCaptureError as exc:
                raise SnapshotError(DOC_UNREADABLE, str(exc), document=rel) from exc

            claim = _refuse_if_invalid(declared, rel)
            _check_claim(claim, rel)

            if corpus.classification_rel is not None:
                info = table.get(path.stem)
                if not info or not info.get("family") or not info.get("kind"):
                    raise SnapshotError(
                        CLASSIFICATION_MISSING,
                        "document is missing from classification.json (family/kind)",
                        document=rel,
                        detail={"slug": path.stem, "entry": dict(info) if info else None},
                    )
                family, doc_kind = info["family"], info["kind"]
            else:
                family = _mechanical_family(claim.get("claim_type"))
                doc_kind = str(claim.get("claim_type") or "")

            content_hash = sha256_bytes(raw)
            records.append(
                DocumentRecord(
                    path=path,
                    rel=rel,
                    declared=declared,
                    claim=claim,
                    leaf=make_leaf(declared, claim, content_hash),
                    family=family,
                    doc_kind=doc_kind,
                    corpus=corpus.id,
                    content_hash=content_hash,
                )
            )
    _refuse_duplicate_identity([record.leaf for record in records])
    return records


def _refuse_duplicate_identity(leaves: Sequence[AnchorLeaf]) -> None:
    seen: dict[tuple[str, int], str] = {}
    for leaf in leaves:
        key = (str(leaf.anchor_id), int(leaf.generation))
        if key in seen:
            raise SnapshotError(
                DUPLICATE_IDENTITY,
                "duplicate (anchor_id, generation) identity in the batch",
                detail={"anchor_id": key[0], "generation": key[1], "first": seen[key]},
            )
        seen[key] = str(leaf.anchor_id)


# ---------------------------------------------------------------------------
# projection
# ---------------------------------------------------------------------------


def _member(record: DocumentRecord) -> dict[str, Any]:
    leaf = record.leaf
    authority = leaf.authority if isinstance(leaf.authority, Mapping) else {}
    kind = authority.get("kind")
    return {
        "id": leaf.anchor_id,
        "anchor_id": leaf.anchor_id,
        "generation": leaf.generation,
        "subject": {"kind": leaf.subject_kind, "id": leaf.subject_id},
        "claim_type": leaf.claim_type,
        "scope": leaf.scope,
        "family": record.family,
        "doc_kind": record.doc_kind,
        "status": leaf.status,
        "asserted_status": leaf.asserted_status,
        "authority": {
            "kind": kind if kind in ("human", "gn004") else "none",
            "actor": authority.get("actor"),
        },
        "evidence": [dict(item) for item in leaf.evidence],
        "asserted_at": leaf.asserted_at,
        "document_ref": record.rel,
        "corpus": record.corpus,
        "lens": lens_for_status(leaf.status, document=record.rel),
        "carrier": CARRIER_HEADER,
        "position_ok": True,
    }


def _root_leaves(records: Sequence[DocumentRecord]) -> list[AnchorLeaf]:
    return sorted((record.leaf for record in records), key=lambda leaf: (leaf.anchor_id, leaf.generation))


def _lens_block(members: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    lens_counter = Counter(member["lens"] for member in members)
    rings = {ring: int(lens_counter.get(ring, 0)) for ring in RING_LENSES}
    archive_band = int(lens_counter.get("archived", 0))
    return {
        "global": len(members),
        "unclosed": rings["open"] + rings["unknown"],
        "archive": rings["closed"] + archive_band,
        "rings": rings,
        "archive_band": archive_band,
    }


def build_relations(
    records: Sequence[DocumentRecord],
    members: Sequence[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Project declared ``relations`` (v2 headers) into a v3 top-level block.

    The block keeps the frozen ``anchor-relation/v2`` shape (items carry
    ``relations[]``) and additively exposes the flat endpoint fields required by
    the UI (``source`` / ``target`` / ``type`` / generations / ``unresolved``).
    A target outside the current batch is marked ``unresolved`` — never invented.
    """
    by_anchor: dict[str, Mapping[str, Any]] = {}
    for member in members:
        anchor_id = member.get("anchor_id") or member.get("id")
        if isinstance(anchor_id, str) and anchor_id:
            by_anchor.setdefault(anchor_id, member)

    items: list[dict[str, Any]] = []
    totals = Counter()
    by_type: Counter[str] = Counter()
    for record in sorted(records, key=lambda item: (item.leaf.anchor_id, item.leaf.generation)):
        claim = record.claim
        declared = claim_relations(claim, record.declared.schema_value)
        if not declared:
            continue
        source = claim.get("id")
        source_generation = claim.get("generation", 0)
        entry_relations: list[dict[str, Any]] = []
        for relation in declared:
            kind = relation.get("type")
            target = relation.get("target")
            if not isinstance(kind, str) or not kind or not isinstance(target, str) or not target:
                raise SnapshotError(
                    RELATION_INVALID,
                    "relation is missing a string type/target",
                    document=record.rel,
                    detail={"source": source, "relation": dict(relation)},
                )
            target_member = by_anchor.get(target)
            target_generation = relation.get("target_generation")
            if target_generation is None and target_member is not None:
                target_generation = target_member.get("generation")
            unresolved = relation.get("unresolved") is True or target_member is None
            entry_relations.append(
                {
                    "source": source,
                    "source_generation": source_generation,
                    "target": target,
                    "target_generation": target_generation,
                    "type": kind,
                    "unresolved": bool(unresolved),
                }
            )
            totals["total"] += 1
            by_type[kind] += 1
            totals["unresolved" if unresolved else "resolved"] += 1
        items.append(
            {
                "anchor_id": source,
                "claim_id": source,
                "generation": source_generation,
                "corpus": record.corpus,
                "document_ref": record.rel,
                "relations": entry_relations,
            }
        )

    total = int(totals["total"])
    if total == 0:
        return None
    return {
        "schema": RELATION_SCHEMA,
        "state": "captured",
        "items": items,
        "counts": {
            "total": total,
            "resolved": int(totals["resolved"]),
            "unresolved": int(totals["unresolved"]),
            "by_type": _sorted_counts(by_type),
        },
    }


def build_snapshot(
    records: Sequence[DocumentRecord],
    *,
    corpora: Sequence[Corpus],
    document_root: str,
    generated_at: str | None = None,
    scope: str | None = None,
    source: str | None = None,
    provenance_source: str = "anchor-header",
) -> dict[str, Any]:
    """Pure assembly from scanned records (no writes)."""
    ordered = sorted(records, key=lambda item: (item.leaf.anchor_id, item.leaf.generation))
    members = [_member(record) for record in ordered]

    status_counter = Counter(member["status"] for member in members)
    corpus_counter = Counter(member["corpus"] for member in members)
    lens = _lens_block(members)

    leaves = _root_leaves(ordered)
    root = merkle_root(leaves)
    relations = build_relations(ordered, members)

    payload: dict[str, Any] = {
        "schema": SNAPSHOT_SCHEMA,
        "source": source or SOURCE,
        "generated_at": generated_at or utc_now(),
        "scope": scope if scope is not None else SCOPE,
        "document_root": document_root,
        "corpora": [
            {"id": corpus.id, "root": corpus.rel_root, "documents": int(corpus_counter.get(corpus.id, 0))}
            for corpus in corpora
        ],
        "producer": PRODUCER_REL,
        "counts": {
            "documents": len(members),
            "claims": len(members),
            "by_status": _sorted_counts(status_counter),
            "by_corpus": {corpus.id: int(corpus_counter.get(corpus.id, 0)) for corpus in corpora},
        },
        "lens": lens,
        "root": root,
        "root_leaf_count": len(leaves),
        "members": members,
        "provenance": {
            "source": provenance_source,
            "corpora": [corpus.id for corpus in corpora],
            "leaf_claim_payload": "full",
            "document_count": len(members),
            "root_source": "core.merkle.merkle_root",
            "root_ordering": ROOT_ORDERING,
            "root_covers": len(leaves),
        },
    }
    if relations is not None:
        payload["relations"] = relations
    validate_snapshot(payload, ordered, corpora=corpora)
    return payload


# ---------------------------------------------------------------------------
# whole-snapshot validation (selfcheck + invariant gates)
# ---------------------------------------------------------------------------


def _walk_keys(obj: Any) -> Iterator[str]:
    if isinstance(obj, Mapping):
        for key, value in obj.items():
            if isinstance(key, str):
                yield key
            yield from _walk_keys(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk_keys(item)


def recount_from_members(
    members: Sequence[Mapping[str, Any]],
    corpora: Sequence[Corpus] | None = None,
) -> dict[str, Any]:
    """Independent re-grouping of ``members`` (the producer's second count)."""
    status_counter = Counter(str(member.get("status")) for member in members)
    lens_counter = Counter(str(member.get("lens")) for member in members)
    corpus_counter = Counter(str(member.get("corpus")) for member in members)
    if corpora is not None:
        by_corpus = {corpus.id: int(corpus_counter.get(corpus.id, 0)) for corpus in corpora}
    else:
        by_corpus = _sorted_counts(corpus_counter)
    return {
        "documents": len(members),
        "claims": len(members),
        "by_status": _sorted_counts(status_counter),
        "by_corpus": by_corpus,
        "lens": {
            "global": len(members),
            "unclosed": int(lens_counter.get("open", 0)) + int(lens_counter.get("unknown", 0)),
            "archive": int(lens_counter.get("closed", 0)) + int(lens_counter.get("archived", 0)),
            "rings": {ring: int(lens_counter.get(ring, 0)) for ring in RING_LENSES},
            "archive_band": int(lens_counter.get("archived", 0)),
        },
    }


def validate_snapshot(
    snapshot: Mapping[str, Any],
    records: Sequence[DocumentRecord],
    *,
    corpora: Sequence[Corpus],
) -> None:
    """Hard invariant gate; raises ``SnapshotError`` / ``AssertionError``."""
    members = snapshot.get("members")
    if not isinstance(members, list):
        raise SnapshotError(COUNT_MISMATCH, "members[] must be a list")
    expected_leaf_count = len(records)

    # 1. schema / ordering / identity
    if snapshot.get("schema") != SNAPSHOT_SCHEMA:
        raise SnapshotError(COUNT_MISMATCH, f"schema must be {SNAPSHOT_SCHEMA!r}")
    ordering = [(member.get("anchor_id"), member.get("generation")) for member in members]
    if ordering != sorted(ordering, key=lambda item: (item[0], item[1])):
        raise SnapshotError(COUNT_MISMATCH, "members are not ordered by (anchor_id, generation)")
    if len(set(ordering)) != len(ordering):
        raise SnapshotError(DUPLICATE_IDENTITY, "members contain a duplicate (anchor_id, generation)")

    # 2. counts <-> independent recount from members
    recomputed = recount_from_members(members, corpora)
    counts = snapshot.get("counts") or {}
    for field in ("documents", "claims"):
        if counts.get(field) != recomputed[field]:
            raise SnapshotError(
                COUNT_MISMATCH,
                f"counts.{field} != recount({recomputed[field]})",
                detail={"counts": counts.get(field), "recount": recomputed[field]},
            )
    if counts.get("by_status") != recomputed["by_status"]:
        raise SnapshotError(
            COUNT_MISMATCH,
            "counts.by_status != recount",
            detail={"counts": counts.get("by_status"), "recount": recomputed["by_status"]},
        )
    if counts.get("by_corpus") != recomputed["by_corpus"]:
        raise SnapshotError(
            COUNT_MISMATCH,
            "counts.by_corpus != recount",
            detail={"counts": counts.get("by_corpus"), "recount": recomputed["by_corpus"]},
        )

    # 3. lens <-> recount, and archive band / unclosed arithmetic
    if snapshot.get("lens") != recomputed["lens"]:
        raise SnapshotError(
            COUNT_MISMATCH,
            "lens block != recount",
            detail={"lens": snapshot.get("lens"), "recount": recomputed["lens"]},
        )

    # 4. member status <-> lens (no asserted_status participation, no guessing)
    for member in members:
        expected_lens = lens_for_status(member.get("status"), document=member.get("document_ref"))
        if member.get("lens") != expected_lens:
            raise SnapshotError(
                COUNT_MISMATCH,
                "member.lens is not the mechanical projection of member.status",
                document=member.get("document_ref"),
                detail={"status": member.get("status"), "lens": member.get("lens")},
            )

    # 5. root coverage / count / recomputation from the raw leaves
    if snapshot.get("root_leaf_count") != expected_leaf_count:
        raise SnapshotError(
            ROOT_LEAF_COUNT,
            f"root_leaf_count={snapshot.get('root_leaf_count')} != scanned leaves={expected_leaf_count}",
            detail={"root_leaf_count": snapshot.get("root_leaf_count"), "expected": expected_leaf_count},
        )
    if len(members) != expected_leaf_count:
        raise SnapshotError(
            ROOT_LEAF_COUNT,
            f"members={len(members)} != scanned leaves={expected_leaf_count}",
        )
    recomputed_root = merkle_root(_root_leaves(records))
    if snapshot.get("root") != recomputed_root:
        raise SnapshotError(
            COUNT_MISMATCH,
            "root != merkle_root(sorted(all leaves, key=(anchor_id, generation)))",
            detail={"root": snapshot.get("root"), "recomputed": recomputed_root},
        )
    provenance = snapshot.get("provenance") or {}
    if provenance.get("root_covers") != expected_leaf_count:
        raise SnapshotError(ROOT_LEAF_COUNT, "provenance.root_covers != scanned leaves")
    if provenance.get("root_ordering") != ROOT_ORDERING:
        raise SnapshotError(COUNT_MISMATCH, "provenance.root_ordering drifted")
    if set(provenance) != set(PROVENANCE_KEYS):
        raise SnapshotError(
            COUNT_MISMATCH,
            "provenance key set drifted from the frozen CONTRACT §三 block",
            detail={"actual": sorted(provenance), "expected": sorted(PROVENANCE_KEYS)},
        )

    # 5b. relations block (add-only, CONTRACT §三) <-> recomputed header claims
    expected_relations = build_relations(records, members)
    actual_relations = snapshot.get("relations")
    if expected_relations is None:
        if actual_relations is not None:
            raise SnapshotError(
                COUNT_MISMATCH,
                "relations block present but no header relation was captured",
            )
    else:
        if actual_relations != expected_relations:
            raise SnapshotError(
                COUNT_MISMATCH,
                "relations block != recomputed from header claims",
                detail={
                    "declared": actual_relations,
                    "recomputed": expected_relations,
                },
            )
        for item in actual_relations["items"]:
            for relation in item["relations"]:
                for field in ("source", "target", "type"):
                    if not isinstance(relation.get(field), str) or not relation.get(field):
                        raise SnapshotError(
                            RELATION_INVALID,
                            f"relation.{field} must be a non-empty string",
                            document=item.get("document_ref"),
                            detail={"relation": relation},
                        )
                if not isinstance(relation.get("unresolved"), bool):
                    raise SnapshotError(
                        RELATION_INVALID,
                        "relation.unresolved must be a boolean",
                        document=item.get("document_ref"),
                        detail={"relation": relation},
                    )

    # 6. corpora block
    declared_corpora = snapshot.get("corpora") or []
    if [entry.get("id") for entry in declared_corpora] != [corpus.id for corpus in corpora]:
        raise SnapshotError(COUNT_MISMATCH, "corpora[] does not match the selected corpora")
    for entry in declared_corpora:
        cid = entry.get("id")
        if entry.get("documents") != recomputed["by_corpus"].get(cid, 0):
            raise SnapshotError(
                COUNT_MISMATCH,
                f"corpora[{cid}].documents != recount",
                detail={"declared": entry.get("documents"), "recount": recomputed["by_corpus"].get(cid, 0)},
            )

    # 7. removed semantics (A7): no `active*` / `current` / `fixed` **field name**
    #    anywhere (provenance / top-level / members).  Text layers are untouched:
    #    `asserted_status` prose (e.g. a `current-note.md` file name) is verbatim
    #    data, not a field / label / bucket.
    forbidden_keys = sorted({key for key in _walk_keys(snapshot) if is_forbidden_key(key)})
    if forbidden_keys:
        raise SnapshotError(
            COUNT_MISMATCH,
            "forbidden active*/current/fixed field name(s) present",
            detail={"keys": forbidden_keys},
        )
    for member in members:
        for field in ("lens", "status", "family", "corpus", "doc_kind"):
            if str(member.get(field)) in FORBIDDEN_LABELS:
                raise SnapshotError(
                    COUNT_MISMATCH,
                    f"forbidden label in member.{field}",
                    document=member.get("document_ref"),
                    detail={"field": field, "value": member.get(field)},
                )
    present_removed = [key for key in REMOVED_TOP_LEVEL if key in snapshot]
    if present_removed:
        raise SnapshotError(
            COUNT_MISMATCH,
            "v3 must not emit legacy v2 projection blocks",
            detail={"present": present_removed},
        )

    # 8. cross-field structural arithmetic. Counts are derived from the live
    #    scan; there is deliberately NO frozen EXPECTED_* table gating a batch
    #    timestamp (a live anchor status change must not refuse the whole run).
    by_status = recomputed["by_status"]
    if sum(int(value) for value in by_status.values()) != recomputed["documents"]:
        raise SnapshotError(
            COUNT_MISMATCH,
            "sum(counts.by_status) != counts.documents",
            detail={"by_status": by_status, "documents": recomputed["documents"]},
        )
    if sum(int(value) for value in recomputed["by_corpus"].values()) != recomputed["documents"]:
        raise SnapshotError(
            COUNT_MISMATCH,
            "sum(counts.by_corpus) != counts.documents",
            detail={"by_corpus": recomputed["by_corpus"], "documents": recomputed["documents"]},
        )
    if set(recomputed["by_corpus"]) != {corpus.id for corpus in corpora}:
        raise SnapshotError(
            COUNT_MISMATCH,
            "counts.by_corpus keys do not match the selected corpora",
            detail={"by_corpus": sorted(recomputed["by_corpus"]), "corpora": [c.id for c in corpora]},
        )
    lens_recount = recomputed["lens"]
    ring_sum = sum(int(lens_recount["rings"][ring]) for ring in RING_LENSES)
    if ring_sum + int(lens_recount["archive_band"]) != int(lens_recount["global"]):
        raise SnapshotError(
            COUNT_MISMATCH,
            "rings + archive_band != global",
            detail={"lens": lens_recount},
        )
    # legacy corpus is archived-only and never enters the three rings.
    assert_legacy_archived_not_in_rings(snapshot)

    # relations block: required for the full batch, captured from header claims.
    if len(corpora) == len(CORPORA):
        relations = snapshot.get("relations")
        if not isinstance(relations, Mapping):
            raise SnapshotError(COUNT_MISMATCH, "full batch must carry the captured relations block")
        if not relations.get("counts", {}).get("total"):
            raise SnapshotError(COUNT_MISMATCH, "full batch relations block is empty")
        captured_s3a = {
            (relation["source"], relation["target"], relation["type"])
            for item in relations["items"]
            for relation in item["relations"]
            if relation["source"] == "h14.task.s3a-power-control"
        }
        if captured_s3a != EXPECTED_H14_S3A_RELATIONS:
            raise SnapshotError(
                COUNT_MISMATCH,
                "h14 s3a-power-control depends_on relations drifted",
                detail={"captured": sorted(captured_s3a), "expected": sorted(EXPECTED_H14_S3A_RELATIONS)},
            )
        for item in relations["items"]:
            for relation in item["relations"]:
                if relation["source"] in {
                    source for source, _, _ in EXPECTED_H14_S3A_RELATIONS
                } and relation["unresolved"]:
                    raise SnapshotError(
                        COUNT_MISMATCH,
                        "h14 s3a depends_on relation must resolve inside the scanned batch",
                        detail={"relation": relation},
                    )


def assert_legacy_archived_not_in_rings(snapshot: Mapping[str, Any]) -> None:
    """A5: every ``legacy`` member is in the archive band, never in a ring."""
    for member in snapshot.get("members") or []:
        if member.get("corpus") == "legacy":
            if member.get("lens") != "archived" or member.get("status") != "archived":
                raise SnapshotError(
                    COUNT_MISMATCH,
                    "legacy member left the archive band",
                    document=member.get("document_ref"),
                    detail={"status": member.get("status"), "lens": member.get("lens")},
                )


# ---------------------------------------------------------------------------
# generic repo scan (HSG follows the current project repo)
# ---------------------------------------------------------------------------


def _repo_rel(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root).as_posix()
    except (ValueError, OSError):
        return path.as_posix()


def _iter_eureka_anchor_files(base: Path) -> Iterator[tuple[str, Path]]:
    """Walk `.eureka/.anchors/`: all `.md` (skip `.anchor-drafts`) + `state/*.json`."""
    if not base.is_dir():
        return
    state_dir = (base / "state").resolve()
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(
            name for name in dirnames if name not in (".anchor-drafts", ".git")
        )
        current = Path(dirpath)
        try:
            current.resolve().relative_to(state_dir)
            in_state = True
        except (ValueError, OSError):
            in_state = False
        for name in sorted(filenames):
            path = current / name
            lower = name.lower()
            if lower.endswith(".md"):
                yield ("md", path)
            elif in_state and lower.endswith(".json"):
                yield ("json", path)


def _iter_root_anchor_files(base: Path) -> Iterator[tuple[str, Path]]:
    """Walk repo-root `.anchors/`: `.md` mechanical headers + legacy `.json` handovers."""
    if not base.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(
            name for name in dirnames if name not in (".anchor-drafts", "_history", ".git")
        )
        current = Path(dirpath)
        for name in sorted(filenames):
            path = current / name
            lower = name.lower()
            if lower.endswith(".md"):
                yield ("md", path)
            elif lower.endswith(".json"):
                yield ("json", path)


def _make_repo_record(
    *,
    path: Path,
    rel: str,
    corpus_id: str,
    claim: Mapping[str, Any],
    declared: Any,
    content_hash: str,
    claim_id: str,
    subject_kind: str,
    subject_id: str,
    claim_type: str,
    status_raw: Any,
    asserted_status: str,
    asserted_at: str,
    generation: int,
    evidence: Sequence[Mapping[str, Any]],
    authority: Mapping[str, Any],
    scope: str,
    family: str,
    body_hash: str | None,
    seen: set[tuple[str, int]],
) -> DocumentRecord:
    status = canonical_repo_status(status_raw if status_raw is not None else asserted_status)
    anchor_id = claim_id.strip() if isinstance(claim_id, str) and claim_id.strip() else rel
    key = (anchor_id, generation)
    if key in seen:
        anchor_id = f"{anchor_id}#{rel}"
        key = (anchor_id, generation)
    if key in seen:
        suffix = 1
        while (f"{anchor_id}#{suffix}", generation) in seen:
            suffix += 1
        anchor_id = f"{anchor_id}#{suffix}"
        key = (anchor_id, generation)
    seen.add(key)
    normalized_type = claim_type or "custom"
    claim_payload = dict(claim)
    claim_payload.update(
        {
            "id": anchor_id,
            "generation": generation,
            "subject": {"kind": subject_kind or "document", "id": subject_id or rel},
            "claim_type": normalized_type,
            "asserted_status": asserted_status or status,
            "status": status,
        }
    )
    valid_until = claim.get("valid_until")
    leaf = AnchorLeaf(
        anchor_id=anchor_id,
        generation=generation,
        scope=scope or "repo",
        subject_kind=subject_kind or "document",
        subject_id=subject_id or rel,
        claim_type=normalized_type,
        asserted_status=asserted_status or status,
        status=status,
        content_hash=content_hash,
        body_hash=body_hash or content_hash,
        provenance=str(claim.get("provenance") or "declared"),
        asserted_at=asserted_at,
        claim=claim_payload,
        evidence=tuple(evidence),
        authority=dict(authority) if isinstance(authority, Mapping) else {},
        valid_until=dict(valid_until) if isinstance(valid_until, Mapping) else {},
    )
    return DocumentRecord(
        path=path,
        rel=rel,
        declared=declared,
        claim=claim_payload,
        leaf=leaf,
        family=family or "state",
        doc_kind=normalized_type,
        corpus=corpus_id,
        content_hash=content_hash,
    )


def _scan_repo_markdown(
    path: Path,
    rel: str,
    corpus_id: str,
    records: list[DocumentRecord],
    seen: set[tuple[str, int]],
) -> None:
    try:
        raw = path.read_bytes()
        declared = extract_declared(path)
    except (OSError, HeaderCaptureError):
        return
    if not declared.header_blocks:
        return
    if declared.schema_value not in HEADER_SCHEMAS:
        return
    claims = list(declared.claims or ())
    if not claims:
        return
    content_hash = sha256_bytes(raw)
    scope = declared.scope if isinstance(declared.scope, str) and declared.scope else "repo"
    for claim in claims:
        if not isinstance(claim, Mapping):
            continue
        subject = claim.get("subject") if isinstance(claim.get("subject"), Mapping) else {}
        claim_type = str(claim.get("claim_type") or "custom")
        status_raw = claim.get("status")
        if not isinstance(status_raw, str) or not status_raw:
            status_raw = claim.get("asserted_status")
        asserted_status = str(claim.get("asserted_status") or status_raw or "")
        generation = claim.get("generation")
        if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
            generation = 0
        raw_evidence = (
            claim.get("evidence") if isinstance(claim.get("evidence"), (list, tuple)) else ()
        )
        evidence = tuple(
            dict(item) for item in raw_evidence if isinstance(item, Mapping)
        )
        authority = (
            claim.get("authority") if isinstance(claim.get("authority"), Mapping) else {}
        )
        claim_id = claim.get("id") if isinstance(claim.get("id"), str) else ""
        records.append(
            _make_repo_record(
                path=path,
                rel=rel,
                corpus_id=corpus_id,
                claim=claim,
                declared=declared,
                content_hash=content_hash,
                claim_id=claim_id,
                subject_kind=str(subject.get("kind") or "document"),
                subject_id=str(subject.get("id") or rel),
                claim_type=claim_type,
                status_raw=status_raw,
                asserted_status=asserted_status,
                asserted_at=str(claim.get("asserted_at") or ""),
                generation=generation,
                evidence=evidence,
                authority=authority,
                scope=scope,
                family=_mechanical_family(claim_type),
                body_hash=declared.body_hash,
                seen=seen,
            )
        )


def _scan_repo_json(
    path: Path,
    rel: str,
    corpus_id: str,
    records: list[DocumentRecord],
    seen: set[tuple[str, int]],
) -> None:
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return
    if not isinstance(data, Mapping):
        return
    if not any(key in data for key in ("status", "handover_sections", "id")):
        return
    handover = (
        data.get("handover_sections")
        if isinstance(data.get("handover_sections"), Mapping)
        else {}
    )
    handover_status = handover.get("handover_status")
    top_handover_status = data.get("handover_status")
    status_raw: Any = (
        handover_status
        if isinstance(handover_status, str) and handover_status.strip()
        else top_handover_status
        if isinstance(top_handover_status, str) and top_handover_status.strip()
        else data.get("status")
    )
    if not isinstance(status_raw, str) or not status_raw.strip():
        status_raw = "unknown"
    claim_type = (
        data.get("claim_type")
        if isinstance(data.get("claim_type"), str) and data.get("claim_type")
        else "closure"
    )
    generation = data.get("generation")
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        generation = 0
    raw_id = data.get("id") if isinstance(data.get("id"), str) and data.get("id") else data.get("anchor_id")
    claim_id = raw_id if isinstance(raw_id, str) and raw_id else Path(rel).stem
    scope = data.get("scope") if isinstance(data.get("scope"), str) and data.get("scope") else "repo"
    plain = {"id": claim_id, "status": status_raw, "claim_type": claim_type}
    if "relations" in data and isinstance(data.get("relations"), (list, tuple)):
        plain["relations"] = list(data["relations"])
    records.append(
        _make_repo_record(
            path=path,
            rel=rel,
            corpus_id=corpus_id,
            claim=plain,
            declared=SimpleNamespace(schema_value=None),
            content_hash=sha256_bytes(raw),
            claim_id=claim_id,
            subject_kind="document",
            subject_id=rel,
            claim_type=claim_type,
            status_raw=status_raw,
            asserted_status=str(status_raw),
            asserted_at="",
            generation=generation,
            evidence=(),
            authority={},
            scope=scope,
            family=_mechanical_family(claim_type),
            body_hash=None,
            seen=seen,
        )
    )


def collect_repo_records(repo_root: str | Path) -> list[DocumentRecord]:
    resolved = Path(repo_root).resolve()
    records: list[DocumentRecord] = []
    seen: set[tuple[str, int]] = set()
    for kind, path in _iter_eureka_anchor_files(resolved / ".eureka" / ".anchors"):
        rel = _repo_rel(path, resolved)
        if kind == "md":
            _scan_repo_markdown(path, rel, "eureka", records, seen)
        else:
            _scan_repo_json(path, rel, "eureka", records, seen)
    for kind, path in _iter_root_anchor_files(resolved / ".anchors"):
        rel = _repo_rel(path, resolved)
        if kind == "md":
            _scan_repo_markdown(path, rel, "anchors", records, seen)
        else:
            _scan_repo_json(path, rel, "anchors", records, seen)
    _refuse_duplicate_identity([record.leaf for record in records])
    return records


def build_repo_snapshot(repo_root: str | Path) -> dict[str, Any]:
    resolved = Path(repo_root).resolve()
    records = collect_repo_records(resolved)
    return build_snapshot(
        records,
        corpora=REPO_CORPORA,
        document_root="repo",
        scope=f"repo:{resolved.name or 'repo'}",
        source="repo",
        provenance_source="repo-anchors",
    )


# ---------------------------------------------------------------------------
# red-first proofs
# ---------------------------------------------------------------------------


def _with_claim_overrides(record: DocumentRecord, **fields: Any) -> DocumentRecord:
    """Rebuild a record with claim overrides (leaf included, never half-mutated)."""
    claim = {**dict(record.claim), **fields}
    return replace(record, claim=claim, leaf=make_leaf(record.declared, claim, record.content_hash))


def _expect_error(callable_: Any, code: str) -> dict[str, Any]:
    try:
        callable_()
    except SnapshotError as exc:
        return {"raised": exc.code, "ok": exc.code == code, "type": "SnapshotError"}
    except AssertionError as exc:
        return {"raised": f"AssertionError: {exc}", "ok": False, "type": "AssertionError"}
    return {"raised": None, "ok": False, "type": "none"}


def run_red_first(
    snapshot: Mapping[str, Any],
    records: Sequence[DocumentRecord],
    *,
    corpora: Sequence[Corpus],
    document_root: str,
) -> dict[str, Any]:
    """Proof that the new gates can go red before they are trusted green."""
    if not records:
        raise SnapshotError(COUNT_MISMATCH, "red-first needs at least one record")
    target = records[0]
    cases: list[dict[str, Any]] = []

    def _case(case_id: str, expected: Any, actual: Any, passed: bool) -> None:
        cases.append({"id": case_id, "expected": expected, "actual": actual, "passed": bool(passed)})

    # R1: status 'active' -> whole-run STATUS_UNSUPPORTED
    mutated = [_with_claim_overrides(target, status="active")] + list(records[1:])
    red = _expect_error(
        lambda: build_snapshot(mutated, corpora=corpora, document_root=document_root),
        STATUS_UNSUPPORTED,
    )
    _case("status_active_refused", STATUS_UNSUPPORTED, red["raised"], red["ok"])

    # R2: unknown status token -> STATUS_UNSUPPORTED (no guessing)
    mutated = [_with_claim_overrides(target, status="pending-ish")] + list(records[1:])
    red = _expect_error(
        lambda: build_snapshot(mutated, corpora=corpora, document_root=document_root),
        STATUS_UNSUPPORTED,
    )
    _case("status_unknown_refused", STATUS_UNSUPPORTED, red["raised"], red["ok"])

    # R3: root_leaf_count off by one -> ROOT_LEAF_COUNT
    broken = copy.deepcopy(dict(snapshot))
    broken["root_leaf_count"] = int(snapshot["root_leaf_count"]) - 1
    red = _expect_error(
        lambda: validate_snapshot(broken, records, corpora=corpora), ROOT_LEAF_COUNT
    )
    _case(
        f"root_leaf_count_{broken['root_leaf_count']}_refused",
        ROOT_LEAF_COUNT,
        red["raised"],
        red["ok"],
    )

    # R4: an archived member forced into the closed ring -> COUNT_MISMATCH
    broken = copy.deepcopy(dict(snapshot))
    archived_member = next(
        (member for member in broken["members"] if member.get("lens") == "archived"), None
    )
    if archived_member is None:
        archived_member = next(
            (member for member in broken["members"] if member.get("lens") != "closed"), None
        )
    if archived_member is None:
        _case("archived_in_rings_refused", COUNT_MISMATCH, None, False)
    else:
        archived_member["lens"] = "closed"
        red = _expect_error(
            lambda: validate_snapshot(broken, records, corpora=corpora), COUNT_MISMATCH
        )
        _case("archived_in_rings_refused", COUNT_MISMATCH, red["raised"], red["ok"])

    # R5: duplicate identity -> DUPLICATE_IDENTITY
    red = _expect_error(
        lambda: _refuse_duplicate_identity([target.leaf, target.leaf]), DUPLICATE_IDENTITY
    )
    _case("duplicate_identity_refused", DUPLICATE_IDENTITY, red["raised"], red["ok"])

    # R6 (A8 counterfactual): asserted_status never drives classification
    counterfactual = [
        _with_claim_overrides(target, asserted_status="closed-forever-claimed")
    ] + list(records[1:])
    cf_snapshot = build_snapshot(
        counterfactual, corpora=corpora, document_root=document_root, generated_at=snapshot["generated_at"]
    )
    original_lens = [(m["anchor_id"], m["lens"]) for m in snapshot["members"]]
    counter_lens = [(m["anchor_id"], m["lens"]) for m in cf_snapshot["members"]]
    data_changed = any(
        m.get("anchor_id") == target.leaf.anchor_id
        and m.get("asserted_status") == "closed-forever-claimed"
        for m in cf_snapshot["members"]
    )
    _case(
        "asserted_status_not_classifying",
        "lens_unchanged + asserted_status_projected",
        f"lens_equal={original_lens == counter_lens} asserted_projected={data_changed}",
        original_lens == counter_lens and data_changed,
    )

    # R7 (A7 revised): any `active*` field name is refused — including a
    # resurrected tombstone-style key.  Adversarial injection ONLY: the producer
    # never emits this field (deletion is expressed by absence).
    broken = copy.deepcopy(dict(snapshot))
    broken["provenance"]["active_semantics"] = "removed"
    red = _expect_error(
        lambda: validate_snapshot(broken, records, corpora=corpora), COUNT_MISMATCH
    )
    _case("active_field_name_refused", COUNT_MISMATCH, red["raised"], red["ok"])

    # R8: dropping one captured real relation -> COUNT_MISMATCH
    relations = snapshot.get("relations")
    if isinstance(relations, Mapping) and relations.get("items"):
        broken = copy.deepcopy(dict(snapshot))
        broken["relations"]["items"] = broken["relations"]["items"][1:]
        red = _expect_error(
            lambda: validate_snapshot(broken, records, corpora=corpora), COUNT_MISMATCH
        )
        _case("relation_dropped_refused", COUNT_MISMATCH, red["raised"], red["ok"])

        # R9: a resolved target rewritten to a missing one (still marked resolved)
        broken = copy.deepcopy(dict(snapshot))
        first_edge = broken["relations"]["items"][0]["relations"][0]
        first_edge["target"] = "h14.task.does-not-exist"
        first_edge["unresolved"] = False
        red = _expect_error(
            lambda: validate_snapshot(broken, records, corpora=corpora), COUNT_MISMATCH
        )
        _case("relation_target_tampered_refused", COUNT_MISMATCH, red["raised"], red["ok"])
    else:
        _case("relation_dropped_refused", "skipped_no_relations", "skipped_no_relations", True)
        _case("relation_target_tampered_refused", "skipped_no_relations", "skipped_no_relations", True)

    green = _expect_error(lambda: validate_snapshot(snapshot, records, corpora=corpora), "")
    green_passed = green["raised"] is None
    assert_legacy_archived_not_in_rings(snapshot)
    return {
        "cases": cases,
        "green": {"passed": green_passed, "detail": green},
        "passed": green_passed and all(case["passed"] for case in cases),
    }


# ---------------------------------------------------------------------------
# artefacts (counts.json / root.json) + emit
# ---------------------------------------------------------------------------


def counts_report(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    lens = snapshot["lens"]
    counts = snapshot["counts"]
    relations = snapshot.get("relations")
    return {
        "schema": "hsg-three-lens-counts/v1",
        "snapshot_schema": snapshot["schema"],
        "generated_at": snapshot["generated_at"],
        "global": lens["global"],
        "archive": lens["archive"],
        "unclosed": lens["unclosed"],
        "rings": dict(lens["rings"]),
        "archive_band": lens["archive_band"],
        "corpus": dict(counts["by_corpus"]),
        "by_status": dict(counts["by_status"]),
        "documents": counts["documents"],
        "claims": counts["claims"],
        "relations": None if not isinstance(relations, Mapping) else dict(relations.get("counts") or {}),
        "root": snapshot["root"],
        "root_leaf_count": snapshot["root_leaf_count"],
        "root_ordering": ROOT_ORDERING,
    }


def root_report(snapshot: Mapping[str, Any], records: Sequence[DocumentRecord]) -> dict[str, Any]:
    ordered = sorted(records, key=lambda item: (item.leaf.anchor_id, item.leaf.generation))
    return {
        "root": snapshot["root"],
        "leaf_count": snapshot["root_leaf_count"],
        "ordering": ROOT_ORDERING,
        "corpora": [corpus["id"] for corpus in snapshot["corpora"]],
        "members": [
            {
                "anchor_id": record.leaf.anchor_id,
                "generation": record.leaf.generation,
                "leaf_hash": leaf_hash(record.leaf),
            }
            for record in ordered
        ],
    }


def _atomic_write_json(path: str | Path, payload: Mapping[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path = target.with_name(target.name + ".tmp")
    try:
        tmp_path.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp_path, target)
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
    return target


def emit_error(error: SnapshotError) -> None:
    print(json.dumps(error.to_dict(), ensure_ascii=True, sort_keys=True))
    print(f"REFUSED {error.code}: {error.message}", file=sys.stderr)


def _check_wall(started: float, *, stage: str) -> None:
    elapsed = time.monotonic() - started
    if elapsed > WALL_SECONDS:
        raise SnapshotError(
            WALL_EXCEEDED,
            f"producer wall exceeded at {stage}: {elapsed:.1f}s > {WALL_SECONDS:.0f}s",
        )
    if elapsed > STEP_SECONDS:
        raise SnapshotError(
            STALL,
            f"stage {stage} exceeded step budget: {elapsed:.1f}s > {STEP_SECONDS:.0f}s",
        )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def selected_corpora(args: argparse.Namespace) -> list[Corpus]:
    if args.corpus:
        corpus = CORPUS_BY_ID[args.corpus]
        if args.corpus == "legacy" and args.documents_dir:
            corpus = Corpus(corpus.id, rel_posix(Path(args.documents_dir)))
        return [corpus]
    if args.documents_dir:
        raise SystemExit(
            "--documents-dir is an explicit legacy escape hatch and requires --corpus legacy"
        )
    return list(CORPORA)


def document_root_label(corpora: Sequence[Corpus]) -> str:
    if len(corpora) == 1:
        return corpora[0].rel_root
    return "multi-root:" + "|".join(corpus.id for corpus in corpora)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Produce hsg-real-snapshot/v3 across f701 + legacy + h14 (default 135)."
    )
    parser.add_argument(
        "--corpus",
        choices=CORPUS_IDS,
        default=None,
        help="scan a single corpus (default: all three = 135)",
    )
    parser.add_argument(
        "--documents-dir",
        default=None,
        help="explicit legacy escape hatch (requires --corpus legacy)",
    )
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument(
        "--repo-root",
        default=None,
        help="scan this project repo (non-eureka_agent): .eureka/.anchors + root .anchors",
    )
    parser.add_argument("--reports-dir", default=None, help="write counts.json + root.json here")
    parser.add_argument("--selfcheck", action="store_true", help="build + assert + red-first; never writes")
    parser.add_argument("--red", action="store_true", help="red-first proofs only")
    parser.add_argument("--no-write", action="store_true", help="build and verify, do not write")
    parser.add_argument("--quiet", action="store_true", help="only the final summary JSON")
    return parser.parse_args(argv)


def _requested_repo_root(args: argparse.Namespace) -> Path | None:
    if not args.repo_root:
        return None
    candidate = Path(str(args.repo_root)).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise SnapshotError(
            REPO_ROOT_INVALID,
            f"repo root does not exist or cannot be resolved: {exc}",
            detail={"repo_root": str(args.repo_root)},
        ) from exc
    if not resolved.is_dir():
        raise SnapshotError(
            REPO_ROOT_INVALID,
            "repo root is not a directory",
            detail={"repo_root": resolved.as_posix()},
        )
    return resolved


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    started = time.monotonic()
    try:
        requested_repo = _requested_repo_root(args)
    except SnapshotError as exc:
        emit_error(exc)
        return 2
    repo_mode = requested_repo is not None and not same_repo_root(requested_repo, REPO_ROOT)
    if repo_mode:
        corpora = list(REPO_CORPORA)
        document_root = "repo"
        try:
            records = collect_repo_records(requested_repo)
            _check_wall(started, stage="scan")
            snapshot = build_snapshot(
                records,
                corpora=corpora,
                document_root=document_root,
                scope=f"repo:{requested_repo.name or 'repo'}",
                source="repo",
                provenance_source="repo-anchors",
            )
            _check_wall(started, stage="build")
        except SnapshotError as exc:
            emit_error(exc)
            return 2
    else:
        corpora = selected_corpora(args)
        classifications: dict[str, Mapping[str, Mapping[str, str]]] = {}
        try:
            for corpus in corpora:
                if corpus.classification_rel is not None:
                    classifications[corpus.id] = load_classification(
                        REPO_ROOT / corpus.classification_rel
                    )

            records = collect_records(corpora, classifications)
            _check_wall(started, stage="scan")

            snapshot = build_snapshot(
                records,
                corpora=corpora,
                document_root=document_root_label(corpora),
            )
            _check_wall(started, stage="build")
        except SnapshotError as exc:
            emit_error(exc)
            return 2

    red: dict[str, Any] | None = None
    if (args.red or args.selfcheck) and records:
        try:
            red = run_red_first(
                snapshot,
                records,
                corpora=corpora,
                document_root=document_root_label(corpora) if not repo_mode else "repo",
            )
            _check_wall(started, stage="red")
        except SnapshotError as exc:
            emit_error(exc)
            return 2
        except AssertionError as exc:
            print(f"RED_FIRST_GREEN_FAILED {exc}", file=sys.stderr)
            return 3
        if not red["passed"]:
            for case in red["cases"]:
                if not case["passed"]:
                    print(
                        f"RED_FIRST_FAILED {case['id']} expected={case['expected']} actual={case['actual']}",
                        file=sys.stderr,
                    )
            return 3

    written: str | None = None
    if not (args.selfcheck or args.red or args.no_write):
        out_path = Path(args.out)
        if repo_mode and str(out_path.resolve()) == str(DEFAULT_OUT.resolve()):
            out_path = repo_cache_path(requested_repo)
        written = rel_posix(_atomic_write_json(out_path, snapshot))
        if args.reports_dir:
            reports = Path(args.reports_dir)
            _atomic_write_json(reports / "counts.json", counts_report(snapshot))
            _atomic_write_json(reports / "root.json", root_report(snapshot, records))

    if not args.quiet:
        print(f"documents={snapshot['counts']['documents']} root={snapshot['root']}")
        print(f"lens={json.dumps(snapshot['lens'], ensure_ascii=True, sort_keys=True)}")
        print(f"by_status={json.dumps(snapshot['counts']['by_status'], ensure_ascii=True, sort_keys=True)}")
        if red is not None:
            print(
                f"red_first green={red['green']['passed']} cases={len(red['cases'])} "
                f"passed={sum(1 for case in red['cases'] if case['passed'])}"
            )
            for case in red["cases"]:
                print(
                    f"red {case['id']}: expected={case['expected']} actual={case['actual']} "
                    f"passed={case['passed']}"
                )

    summary = {
        "schema": SNAPSHOT_SCHEMA,
        "status": "ok",
        "documents": snapshot["counts"]["documents"],
        "claims": snapshot["counts"]["claims"],
        "lens": snapshot["lens"],
        "by_status": snapshot["counts"]["by_status"],
        "by_corpus": snapshot["counts"]["by_corpus"],
        "root": snapshot["root"],
        "root_leaf_count": snapshot["root_leaf_count"],
        "generated_at": snapshot["generated_at"],
        "relations": (
            None
            if not isinstance(snapshot.get("relations"), Mapping)
            else dict(snapshot["relations"]["counts"])
        ),
        "written": written,
        "red_first": (
            None
            if red is None
            else {
                "passed": red["passed"],
                "green": red["green"]["passed"],
                "cases": red["cases"],
            }
        ),
    }
    print(json.dumps(summary, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
