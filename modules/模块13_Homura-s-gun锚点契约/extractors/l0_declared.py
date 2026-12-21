from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .claim_record import ClaimRecord

MAX_BYTES = 4 * 1024 * 1024
MAX_CLAIMS = 2048
FENCE_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")
FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")
ANCHOR_SCHEMA = "anchor/v1"


class DocUniqueError(ValueError):
    code = "DOC-UNIQUE"

    def __init__(self, message: str, pointer: str = "/blocks") -> None:
        super().__init__(message)
        self.pointer = pointer


class AnchorBlockError(ValueError):
    code = "ANCHOR-BLOCK"

    def __init__(self, message: str, pointer: str = "/") -> None:
        super().__init__(message)
        self.pointer = pointer


@dataclass(frozen=True)
class L0Result:
    path: str
    blocks_found: int
    block_span: dict[str, Any]
    scope: str | None
    records: tuple[ClaimRecord, ...]
    reasons: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "blocks_found": self.blocks_found,
            "block_span": dict(self.block_span),
            "scope": self.scope,
            "claims": len(self.records),
            "reasons": list(self.reasons),
            "records": [r.to_dict() for r in self.records],
        }


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def extract_blocks(text: str) -> tuple[list[dict[str, Any]], list[str]]:
    lines = normalize_text(text).splitlines(keepends=True)
    blocks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)
    while i < n:
        if FENCE_OPEN.match(lines[i].rstrip("\n")):
            start = i
            j = i + 1
            while j < n and not FENCE_CLOSE.match(lines[j].rstrip("\n")):
                j += 1
            if j >= n:
                raise DocUniqueError(
                    f"unterminated ```anchor fence starting at line {start + 1}",
                    pointer="/blocks",
                )
            blocks.append(
                {"start": start, "end": j, "content": "".join(lines[start + 1 : j])}
            )
            i = j + 1
        else:
            i += 1
    return blocks, lines


def count_anchor_blocks(text: str) -> int:
    blocks, _ = extract_blocks(text)
    return len(blocks)


def _span(block: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "block", "start_line": block["start"] + 1, "end_line": block["end"] + 1}


def _base_reasons(claim: dict[str, Any], scope: str | None) -> list[str]:
    reasons = ["declared_block", "explicit_anchor_block"]
    if claim.get("provenance") != "declared":
        reasons.append(f"claim_provenance_mismatch:{claim.get('provenance')}")
    if not claim.get("evidence"):
        reasons.append("no_evidence_unbacked")
    if not scope:
        reasons.append("no_scope_no_closure_effect")
    return reasons


def parse_block(text: str, path: str | Path) -> L0Result:
    raw = text
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise AnchorBlockError(f"document exceeds {MAX_BYTES} bytes", pointer="/")
    blocks, _ = extract_blocks(raw)
    if not blocks:
        raise DocUniqueError("no ```anchor block found", pointer="/blocks")
    if len(blocks) > 1:
        raise DocUniqueError(
            "more than one ```anchor block in one document", pointer="/blocks/1"
        )
    block = blocks[0]
    try:
        payload = json.loads(block["content"])
    except json.JSONDecodeError as exc:
        raise AnchorBlockError(f"anchor block is not valid JSON: {exc}", pointer="/") from exc
    if not isinstance(payload, dict):
        raise AnchorBlockError("anchor block JSON must be an object", pointer="/")
    if payload.get("schema") != ANCHOR_SCHEMA:
        raise AnchorBlockError(
            f"anchor block must declare schema={ANCHOR_SCHEMA!r}", pointer="/schema"
        )
    claims = payload.get("claims")
    if not isinstance(claims, list) or not claims:
        raise AnchorBlockError("anchor block claims must be a non-empty array", pointer="/claims")
    if len(claims) > MAX_CLAIMS:
        raise AnchorBlockError(
            f"anchor block has {len(claims)} claims (> {MAX_CLAIMS})", pointer="/claims"
        )
    scope = payload.get("scope") if isinstance(payload.get("scope"), str) else None
    span = _span(block)
    records: list[ClaimRecord] = []
    for idx, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise AnchorBlockError(f"claim #{idx} is not an object", pointer=f"/claims/{idx}")
        records.append(
            ClaimRecord(
                source_layer="L0",
                provenance="declared",
                path=str(path),
                line_or_span=span,
                scope=scope,
                claim_fields=dict(claim),
                confidence=1.0,
                proposal_only=False,
                reasons=tuple(_base_reasons(claim, scope)),
            )
        )
    return L0Result(
        path=str(path),
        blocks_found=len(blocks),
        block_span=span,
        scope=scope,
        records=tuple(records),
        reasons=("doc_unique_ok",),
    )


def extract_l0(path: str | Path) -> L0Result:
    source = Path(path)
    return parse_block(source.read_text(encoding="utf-8"), source)


def extract_l0_text(text: str, path: str | Path = "<text>") -> L0Result:
    return parse_block(text, path)
