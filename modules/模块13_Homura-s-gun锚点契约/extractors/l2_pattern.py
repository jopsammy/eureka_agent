from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .claim_record import ClaimRecord
from .l1_structured import ANCHOR_CLAIM_FIELDS

ID_RE = re.compile(
    r"(?<![A-Za-z0-9_-])("
    r"[A-Z]{1,5}(?:-[A-Za-z0-9]+){1,4}-\d{1,5}"
    r"|[A-Z]{1,5}\d{1,5}"
    r"|[fs]\d{1,4}(?:-\d{1,4})?"
    r")(?![A-Za-z0-9_-])"
)
CN_STATUS_RE = re.compile(r"当前不可判定|已闭合|未闭合|已确认|未确认|已完成|未完成")
EN_STATUS_RE = re.compile(r"(?<![A-Za-z])(SUPPORTED|supported|closed|open)(?![A-Za-z])")
CLOSURE_WORDS = frozenset(
    {
        "当前不可判定",
        "已闭合",
        "未闭合",
        "已确认",
        "未确认",
        "已完成",
        "未完成",
        "SUPPORTED",
        "supported",
        "closed",
        "open",
    }
)


@dataclass(frozen=True)
class PatternResult:
    path: str
    records: tuple[ClaimRecord, ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "records": [r.to_dict() for r in self.records],
            "notes": list(self.notes),
        }


def _status_matches(line: str) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    for match in CN_STATUS_RE.finditer(line):
        found.append((match.start(), match.end(), match.group(0)))
    for match in EN_STATUS_RE.finditer(line):
        found.append((match.start(), match.end(), match.group(0)))
    found.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    deduped: list[tuple[int, int, str]] = []
    for item in found:
        if any(item[0] >= kept[0] and item[1] <= kept[1] for kept in deduped):
            continue
        deduped.append(item)
    return deduped


def _missing(fields: dict[str, Any]) -> list[str]:
    return [name for name in ANCHOR_CLAIM_FIELDS if name not in fields]


def scan_text(text: str, path: str | Path = "<text>") -> PatternResult:
    records: list[ClaimRecord] = []
    notes: list[str] = []
    in_fence = False
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        ids = list(ID_RE.finditer(line))
        statuses = _status_matches(line)
        if not ids or not statuses:
            continue
        for id_match in ids:
            for status_start, status_end, status in statuses:
                start = min(id_match.start(), status_start)
                end = max(id_match.end(), status_end)
                token = id_match.group(1)
                fields: dict[str, Any] = {
                    "id": token,
                    "subject": {"kind": "other", "id": token},
                    "claim_type": "closure",
                    "asserted_status": status,
                    "provenance": "heuristic",
                }
                reasons = [
                    "pattern:regex_claim_candidate",
                    "proposal_only_never_supported",
                    "requires_homura_confirmation",
                    "claim_type_inferred_heuristic",
                ]
                missing = _missing(fields)
                if missing:
                    reasons.append("missing_claim_fields:" + ",".join(missing))
                if status not in CLOSURE_WORDS:
                    reasons.append("status_word_not_closure")
                reasons.append("no_evidence_unbacked")
                records.append(
                    ClaimRecord(
                        source_layer="L2",
                        provenance="heuristic",
                        path=str(path),
                        line_or_span={
                            "kind": "line",
                            "start_line": idx,
                            "end_line": idx,
                            "start_col": start + 1,
                            "end_col": end + 1,
                            "excerpt": line.strip()[:200],
                        },
                        scope=None,
                        claim_fields=fields,
                        confidence=0.3,
                        proposal_only=True,
                        reasons=tuple(reasons),
                    )
                )
    if not records:
        notes.append("no_pattern_candidate")
    return PatternResult(str(path), tuple(records), tuple(notes))


def extract_l2(text: str, path: str | Path = "<text>") -> PatternResult:
    return scan_text(text, path)


def extract_l2_file(path: str | Path) -> PatternResult:
    source = Path(path)
    return scan_text(source.read_text(encoding="utf-8"), source)
