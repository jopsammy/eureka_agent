"""Header declaration capture layer (f37 drift repair, WP2).

Read-only capture of the two document-level carriers:

``anchor-header``
    The new top-of-document carrier (``anchor-header/v1``), judged by AH-POS.
``anchor``
    The legacy carrier (``anchor/v1``), retired for active documents but still
    present in the archive and in not-yet-migrated corpora.

This module is deliberately a *capture* layer, not a judge:

* it never writes ``.anchors`` and never mutates the source document;
* it never recomputes anything except ``body_hash`` (spec 2.3 P1-P4);
* AH policy, AH codes and every semantic verdict belong to the validator;
* the legacy ``extract_l0`` API in :mod:`extractors.l0_declared` is untouched,
  so existing consumers keep the exact old behaviour.

AH-POS is implemented verbatim from spec 2.1 (five rules collapsed into the
position predicate AH-POS-2/AH-POS-3 plus block counting; AH-POS-4 is the
carrier-coexistence rule, reported as ``AH-DUAL``/``AH-MULTI`` by the
validator; AH-POS-5 is advisory and never part of the predicate).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.header_policy import policy as effective_policy

HEADER_SCHEMA = "anchor-header/v1"
HEADER_SCHEMA_V2 = "anchor-header/v2"
HEADER_SCHEMAS = (HEADER_SCHEMA, HEADER_SCHEMA_V2)
LEGACY_SCHEMA = "anchor/v1"

FENCE_HEADER_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor-header\s*$")
FENCE_ANCHOR_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")
FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")
ANY_FENCE = re.compile(r"^\s{0,3}`{3,}")
H1_LINE = re.compile(r"^# (?!#)")

MAX_BYTES = 4 * 1024 * 1024
MAX_CLAIMS = 2048

CARRIER_HEADER = "header"
CARRIER_ANCHOR = "anchor"
CARRIER_DUAL = "dual"
CARRIER_NONE = "none"


class HeaderCaptureError(ValueError):
    """Raised for unreadable/oversized input (structural errors stay in the doc)."""


@dataclass(frozen=True)
class DeclaredBlock:
    """One fenced declaration block (fence lines included in ``start``/``end``)."""

    carrier: str
    start: int
    end: int
    content: str
    payload: dict[str, Any] | None
    parse_error: str | None = None

    @property
    def start_line(self) -> int:
        """1-based line number of the opening fence."""
        return self.start + 1

    @property
    def end_line(self) -> int:
        """1-based line number of the closing fence."""
        return self.end + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "carrier": self.carrier,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "parse_error": self.parse_error,
            "schema": (self.payload or {}).get("schema")
            if isinstance(self.payload, dict)
            else None,
        }


@dataclass(frozen=True)
class DeclaredDoc:
    """Captured declaration state of one document.

    ``carrier`` is one of ``header`` / ``anchor`` / ``dual`` / ``none``.
    ``claims`` are the raw claim objects of the authoritative carrier (the
    header when present, otherwise the legacy anchor block).  ``body_hash`` is
    always recomputed from the document text with *all* declaration blocks
    removed, so it is position independent (spec 2.3 P1).
    """

    path: str
    carrier: str
    scope: str | None
    claims: tuple[dict[str, Any], ...]
    body_hash: str
    position_ok: bool
    policy: str
    header_blocks: tuple[DeclaredBlock, ...] = ()
    anchor_blocks: tuple[DeclaredBlock, ...] = ()
    position_reason: str = "no_header"
    schema_value: str | None = None
    errors: tuple[str, ...] = ()

    @property
    def has_header(self) -> bool:
        return bool(self.header_blocks)

    @property
    def has_anchor(self) -> bool:
        return bool(self.anchor_blocks)

    @property
    def is_v2(self) -> bool:
        """True when the authoritative carrier declares ``anchor-header/v2``."""
        return self.schema_value == HEADER_SCHEMA_V2

    @property
    def primary_block(self) -> DeclaredBlock | None:
        if self.header_blocks:
            return self.header_blocks[0]
        if self.anchor_blocks:
            return self.anchor_blocks[0]
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "carrier": self.carrier,
            "scope": self.scope,
            "claims": len(self.claims),
            "body_hash": self.body_hash,
            "position_ok": self.position_ok,
            "position_reason": self.position_reason,
            "policy": self.policy,
            "schema": self.schema_value,
            "header_blocks": [b.to_dict() for b in self.header_blocks],
            "anchor_blocks": [b.to_dict() for b in self.anchor_blocks],
            "errors": list(self.errors),
        }


def normalize_text(text: str) -> str:
    """LF-normalize exactly like the existing extractors/validator."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_payload(content: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        return None, f"declaration block is not valid JSON: {exc}"
    if not isinstance(payload, dict):
        return None, "declaration block JSON must be an object"
    return payload, None


def scan_blocks(text: str) -> tuple[tuple[DeclaredBlock, ...], tuple[DeclaredBlock, ...], tuple[str, ...]]:
    """Return (header_blocks, anchor_blocks, errors) for one document text.

    A block runs from its opening fence to the next closing fence.  An
    unterminated fence is reported as an error block that extends to EOF;
    scanning stops there (bounded, no retry loop).
    """
    lines = normalize_text(text).splitlines(keepends=True)
    headers: list[DeclaredBlock] = []
    anchors: list[DeclaredBlock] = []
    errors: list[str] = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i].rstrip("\n")
        carrier: str | None = None
        if FENCE_HEADER_OPEN.match(raw):
            carrier = CARRIER_HEADER
        elif FENCE_ANCHOR_OPEN.match(raw):
            carrier = CARRIER_ANCHOR
        if carrier is None:
            i += 1
            continue
        start = i
        j = i + 1
        while j < n and not FENCE_CLOSE.match(lines[j].rstrip("\n")):
            j += 1
        if j >= n:
            message = f"unterminated ```{('anchor-header' if carrier == CARRIER_HEADER else 'anchor')} fence starting at line {start + 1}"
            errors.append(message)
            block = DeclaredBlock(
                carrier=carrier,
                start=start,
                end=n - 1 if n else start,
                content="".join(lines[start + 1 : n]),
                payload=None,
                parse_error=message,
            )
            (headers if carrier == CARRIER_HEADER else anchors).append(block)
            break
        content = "".join(lines[start + 1 : j])
        payload, parse_error = _parse_payload(content)
        block = DeclaredBlock(
            carrier=carrier,
            start=start,
            end=j,
            content=content,
            payload=payload,
            parse_error=parse_error,
        )
        (headers if carrier == CARRIER_HEADER else anchors).append(block)
        i = j + 1
    return tuple(headers), tuple(anchors), tuple(errors)


def compute_body_hash(text: str, blocks: tuple[DeclaredBlock, ...] = ()) -> str:
    """sha256 of LF-normalized text with every declaration block removed.

    Fence lines are removed together with the block (spec 2.3 P1).  This keeps
    the legacy single-block result byte-identical to
    ``validators.anchor_validate.body_hash_of`` while generalizing to a dual
    carrier document (all declaration blocks removed).
    """
    lines = normalize_text(text).splitlines(keepends=True)
    dropped: set[int] = set()
    for block in blocks:
        dropped.update(range(block.start, block.end + 1))
    body = "".join(line for idx, line in enumerate(lines) if idx not in dropped)
    return sha256_text(body)


def _position(
    lines: list[str], header_blocks: tuple[DeclaredBlock, ...]
) -> tuple[bool, str]:
    """AH-POS-1/2/3 predicate (spec 2.1, verbatim algorithm)."""
    if len(header_blocks) == 0:
        return False, "no_header"
    if len(header_blocks) > 1:
        return False, f"AH-POS-1: {len(header_blocks)} anchor-header blocks (exactly one required)"
    block = header_blocks[0]
    start = block.start
    n = len(lines)
    i = 0
    if i < n and lines[i].strip() == "---":
        close = None
        for j in range(1, n):
            if lines[j].strip() == "---":
                close = j
                break
        if close is None:
            return False, "AH-POS-3: YAML front matter is not closed by '---'"
        i = close + 1
    while i < n and lines[i].strip() == "":
        i += 1
    if i < n and H1_LINE.match(lines[i]):
        i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    for k in range(0, start):
        if ANY_FENCE.match(lines[k].rstrip("\n")):
            return False, (
                "AH-POS-2: an earlier fenced block starts at line "
                f"{k + 1}; the anchor-header block must be the first fence"
            )
    if i >= n:
        return False, "AH-POS-3: document ends before the anchor-header fence"
    if i != start:
        return False, (
            "AH-POS-3: only optional front matter, at most one H1 and blank "
            f"lines may precede the fence (fence expected at line {i + 1}, "
            f"found at line {start + 1})"
        )
    return True, "ok"


def _claims_of(payload: dict[str, Any] | None) -> tuple[dict[str, Any], ...]:
    if not isinstance(payload, dict):
        return ()
    claims = payload.get("claims")
    if not isinstance(claims, list):
        return ()
    return tuple(claim for claim in claims if isinstance(claim, dict))


def claim_relations(claim: Any, schema_value: Any) -> tuple[dict[str, Any], ...]:
    """Capture-level view of one claim's ``relations`` (v2 only, verbatim).

    v1 projects ``()`` and never guesses or fills defaults.  For v2 a non-list
    value projects ``()``; list items are returned exactly as declared (no
    copying, normalization, truncation or default filling).  This is a capture
    helper only: schema judgement stays in the validator.
    """
    if schema_value != HEADER_SCHEMA_V2:
        return ()
    if not isinstance(claim, dict):
        return ()
    relations = claim.get("relations")
    if not isinstance(relations, list):
        return ()
    return tuple(item for item in relations if isinstance(item, dict))


def parse_declared_text(
    text: str,
    path: str | Path = "<text>",
    *,
    policy: str | None = None,
) -> DeclaredDoc:
    """Capture one document from ``text`` (no filesystem writes)."""
    normalized = normalize_text(text)
    if len(normalized.encode("utf-8")) > MAX_BYTES:
        raise HeaderCaptureError(f"document exceeds {MAX_BYTES} bytes")
    headers, anchors, errors = scan_blocks(normalized)
    blocks = headers + anchors
    body_hash = compute_body_hash(normalized, blocks)
    lines = normalized.split("\n")

    if headers and anchors:
        carrier = CARRIER_DUAL
    elif headers:
        carrier = CARRIER_HEADER
    elif anchors:
        carrier = CARRIER_ANCHOR
    else:
        carrier = CARRIER_NONE

    authoritative = headers[0] if headers else (anchors[0] if anchors else None)
    payload = authoritative.payload if authoritative is not None else None
    scope = payload.get("scope") if isinstance(payload, dict) else None
    scope = scope if isinstance(scope, str) else None
    schema_value = payload.get("schema") if isinstance(payload, dict) else None
    schema_value = schema_value if isinstance(schema_value, str) else None
    claims = _claims_of(payload)

    if len(claims) > MAX_CLAIMS:
        errors = errors + (f"declaration block has {len(claims)} claims (> {MAX_CLAIMS})",)
        claims = claims[:MAX_CLAIMS]

    position_ok, position_reason = _position(lines, headers)

    return DeclaredDoc(
        path=str(path),
        carrier=carrier,
        scope=scope,
        claims=claims,
        body_hash=body_hash,
        position_ok=position_ok,
        policy=policy if policy is not None else effective_policy(),
        header_blocks=headers,
        anchor_blocks=anchors,
        position_reason=position_reason,
        schema_value=schema_value,
        errors=errors,
    )


def extract_declared(path: str | Path, *, policy: str | None = None) -> DeclaredDoc:
    """Read ``path`` (UTF-8) and capture its declaration state.

    Read-only: nothing is written, no ``.anchors`` access, no semantic
    recomputation other than ``body_hash``.
    """
    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:  # pragma: no cover - caller maps to a violation
        raise HeaderCaptureError(f"cannot read document: {exc}") from exc
    if len(raw) > MAX_BYTES:
        raise HeaderCaptureError(f"document exceeds {MAX_BYTES} bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HeaderCaptureError(f"document is not valid UTF-8: {exc}") from exc
    return parse_declared_text(text, source, policy=policy)


__all__ = [
    "HEADER_SCHEMA",
    "HEADER_SCHEMA_V2",
    "HEADER_SCHEMAS",
    "LEGACY_SCHEMA",
    "MAX_BYTES",
    "MAX_CLAIMS",
    "CARRIER_HEADER",
    "CARRIER_ANCHOR",
    "CARRIER_DUAL",
    "CARRIER_NONE",
    "DeclaredBlock",
    "DeclaredDoc",
    "HeaderCaptureError",
    "normalize_text",
    "sha256_text",
    "scan_blocks",
    "compute_body_hash",
    "claim_relations",
    "parse_declared_text",
    "extract_declared",
]
