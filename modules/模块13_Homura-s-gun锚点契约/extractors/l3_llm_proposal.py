from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .claim_record import ClaimRecord
from .l1_structured import ANCHOR_CLAIM_FIELDS

MAX_CLAIMS = 2048
STUB_MARKER = re.compile(r"\[\[claim:([^|\]]+)\|([^\]]+)\]\]")


class LLMProposalInputError(ValueError):
    code = "L3-PROPOSAL"

    def __init__(self, message: str) -> None:
        super().__init__(message)


@dataclass(frozen=True)
class LLMProposalResult:
    path: str
    records: tuple[ClaimRecord, ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "records": [r.to_dict() for r in self.records],
            "notes": list(self.notes),
        }


def _wants_supported(candidate: dict[str, Any]) -> bool:
    if candidate.get("supported") is True:
        return True
    verdict = candidate.get("verdict")
    return isinstance(verdict, str) and verdict.upper() == "SUPPORTED"


def _clamp(value: Any, default: float = 0.4) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(1.0, float(value)))


def _span(candidate: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    span = candidate.get("span")
    if isinstance(span, dict):
        start = span.get("start_line")
        end = span.get("end_line", start)
        if isinstance(start, int) and isinstance(end, int) and start >= 1 and end >= start:
            result = {"kind": "llm_span", "start_line": start, "end_line": end}
            for key in ("start_col", "end_col", "excerpt"):
                if key in span:
                    result[key] = span[key]
            return result, True
    return {"kind": "llm_span", "start_line": 0, "end_line": 0}, False


def _finish_fields(fields: dict[str, Any], reasons: list[str]) -> dict[str, Any]:
    fields["provenance"] = "llm"
    missing = [name for name in ANCHOR_CLAIM_FIELDS if name not in fields]
    if missing:
        reasons.append("missing_claim_fields:" + ",".join(missing))
    if not fields.get("evidence"):
        reasons.append("no_evidence_unbacked")
    return fields


def extract_llm_proposals(
    payload: Any, path: str | Path = "<injected>", default_scope: str | None = None
) -> LLMProposalResult:
    if isinstance(payload, dict) and isinstance(payload.get("candidates"), list):
        items = payload["candidates"]
    elif isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = [payload]
    else:
        raise LLMProposalInputError("injected candidates must be an object or a list")
    if len(items) > MAX_CLAIMS:
        raise LLMProposalInputError(f"injected candidates exceed {MAX_CLAIMS}")
    records: list[ClaimRecord] = []
    for idx, candidate in enumerate(items):
        if not isinstance(candidate, dict):
            raise LLMProposalInputError(f"candidate[{idx}] is not an object")
        reasons = [
            "injected_llm_candidate",
            "proposal_only_never_supported",
            "requires_homura_confirmation",
            "requires_gn004_confirmation",
        ]
        if _wants_supported(candidate):
            reasons.append("candidate_supported_rejected")
        candidate_provenance = candidate.get("provenance")
        if isinstance(candidate_provenance, str) and candidate_provenance != "llm":
            reasons.append(f"claim_provenance_mismatch:{candidate_provenance}")
        fields = {
            key: value for key, value in candidate.items() if key in ANCHOR_CLAIM_FIELDS
        }
        fields = _finish_fields(fields, reasons)
        scope = candidate.get("scope") if isinstance(candidate.get("scope"), str) else default_scope
        span, span_ok = _span(candidate)
        if not span_ok:
            reasons.append("missing_span_from_candidate")
        note = candidate.get("note")
        if isinstance(note, str) and note:
            reasons.append("candidate_note:" + note[:160])
        if not scope:
            reasons.append("no_scope_no_closure_effect")
        records.append(
            ClaimRecord(
                source_layer="L3",
                provenance="llm",
                path=str(path),
                line_or_span=span,
                scope=scope,
                claim_fields=fields,
                confidence=_clamp(candidate.get("confidence")),
                proposal_only=True,
                reasons=tuple(reasons),
                supported=False,
            )
        )
    return LLMProposalResult(str(path), tuple(records), ())


def extract_llm_proposals_file(
    path: str | Path, default_scope: str | None = None
) -> LLMProposalResult:
    source = Path(path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    return extract_llm_proposals(payload, source, default_scope)


def deterministic_stub_candidates(text: str) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for idx, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").splitlines(), start=1):
        for match in STUB_MARKER.finditer(line):
            token, status = match.group(1).strip(), match.group(2).strip()
            candidates.append(
                {
                    "id": token,
                    "subject": {"kind": "other", "id": token},
                    "claim_type": "closure",
                    "asserted_status": status,
                    "confidence": 0.35,
                    "span": {
                        "start_line": idx,
                        "end_line": idx,
                        "start_col": match.start() + 1,
                        "end_col": match.end() + 1,
                        "excerpt": line.strip()[:200],
                    },
                    "note": "deterministic_stub_no_llm",
                }
            )
    return candidates


def extract_llm_stub(
    text: str, path: str | Path = "<stub>", default_scope: str | None = None
) -> LLMProposalResult:
    return extract_llm_proposals(
        {"candidates": deterministic_stub_candidates(text)}, path, default_scope
    )
