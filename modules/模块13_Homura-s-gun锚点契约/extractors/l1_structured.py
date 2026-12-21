from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .claim_record import ClaimRecord

ANCHOR_CLAIM_FIELDS = (
    "id",
    "subject",
    "claim_type",
    "asserted_status",
    "asserted_by",
    "asserted_at",
    "generation",
    "supersedes",
    "status",
    "body_hash",
    "evidence",
    "authority",
    "valid_until",
    "provenance",
)
COMPLEX_FIELDS = frozenset({"subject", "asserted_by", "evidence", "authority", "valid_until"})
DOCUMENT_LEVEL_FIELDS = frozenset({"scope"})
FIELD_ALIASES = {
    "id": "id",
    "编号": "id",
    "锚点id": "id",
    "anchor_id": "id",
    "subject": "subject",
    "主体": "subject",
    "claim_type": "claim_type",
    "类型": "claim_type",
    "断言类型": "claim_type",
    "asserted_status": "asserted_status",
    "断言状态": "asserted_status",
    "状态断言": "asserted_status",
    "asserted_by": "asserted_by",
    "断言者": "asserted_by",
    "asserted_at": "asserted_at",
    "断言时间": "asserted_at",
    "generation": "generation",
    "世代": "generation",
    "supersedes": "supersedes",
    "替代": "supersedes",
    "status": "status",
    "状态": "status",
    "body_hash": "body_hash",
    "正文哈希": "body_hash",
    "evidence": "evidence",
    "证据": "evidence",
    "authority": "authority",
    "权威": "authority",
    "valid_until": "valid_until",
    "有效期": "valid_until",
    "provenance": "provenance",
    "来源": "provenance",
    "scope": "scope",
    "范围": "scope",
}
MAX_CLAIMS = 2048
SEPARATOR_CELL = re.compile(r"^:?-{3,}:?$")
CHECKLIST_ITEM = re.compile(r"^\s*[-*+]\s+\[([ xX])\]\s+(.*\S)\s*$")
CHECKLIST_ID = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:[-_.:][A-Za-z0-9]+)+$")


class StructuredInputError(ValueError):
    code = "L1-STRUCTURED"

    def __init__(self, message: str) -> None:
        super().__init__(message)


@dataclass(frozen=True)
class StructuredResult:
    path: str
    mode: str
    records: tuple[ClaimRecord, ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "mode": self.mode,
            "records": [r.to_dict() for r in self.records],
            "notes": list(self.notes),
        }


def _normalize_header(value: str) -> str:
    text = value.strip().strip("`").lower()
    text = re.sub(r"[\s\-]+", "_", text)
    return text


def map_header(value: str) -> str | None:
    key = _normalize_header(value)
    return FIELD_ALIASES.get(key)


def split_table_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    text = text.replace(r"\|", "\x00")
    cells = text.split("|")
    return [c.replace("\x00", "|").strip().strip("`").strip() for c in cells]


def is_separator_row(line: str) -> bool:
    if "|" not in line:
        return False
    cells = [c for c in split_table_row(line) if c]
    return bool(cells) and all(SEPARATOR_CELL.match(c) for c in cells)


def find_markdown_tables(text: str) -> list[dict[str, Any]]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    tables: list[dict[str, Any]] = []
    i = 0
    while i < len(lines) - 1:
        if "|" in lines[i] and is_separator_row(lines[i + 1]):
            header_line = i + 1
            headers = split_table_row(lines[i])
            rows: list[tuple[int, list[str]]] = []
            j = i + 2
            while j < len(lines) and "|" in lines[j] and lines[j].strip():
                rows.append((j + 1, split_table_row(lines[j])))
                j += 1
            tables.append({"header_line": header_line, "headers": headers, "rows": rows})
            i = j
        else:
            i += 1
    return tables


def _mapped_headers(headers: list[str]) -> list[str | None]:
    return [map_header(h) for h in headers]


def looks_like_claim_table(headers: list[str]) -> bool:
    mapped = [m for m in _mapped_headers(headers) if m]
    if len(mapped) < 2:
        return False
    return "id" in mapped or "claim_type" in mapped


def _coerce_scalar(field: str, value: str) -> Any:
    text = value.strip()
    if field == "generation" and text.isdigit():
        return int(text)
    if field == "supersedes" and text.lower() in ("null", "none", ""):
        return None
    return text


def _parse_complex(field: str, value: str, reasons: list[str]) -> Any:
    text = value.strip()
    if not text:
        return None
    if text.startswith(("{", "[")):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            reasons.append(f"complex_field_parse_error:{field}")
            return text
    reasons.append(f"complex_field_not_object:{field}")
    return text


def _missing(fields: dict[str, Any]) -> list[str]:
    return [name for name in ANCHOR_CLAIM_FIELDS if name not in fields]


def _finish_fields(fields: dict[str, Any], reasons: list[str]) -> dict[str, Any]:
    original = fields.get("provenance")
    if original is not None and original != "structured":
        reasons.append(f"claim_provenance_mismatch:{original}")
    fields["provenance"] = "structured"
    missing = _missing(fields)
    if missing:
        reasons.append("missing_claim_fields:" + ",".join(missing))
    if not fields.get("evidence"):
        reasons.append("no_evidence_unbacked")
    return fields


def extract_table(
    text: str, path: str | Path, default_scope: str | None = None
) -> StructuredResult:
    records: list[ClaimRecord] = []
    notes: list[str] = []
    tables = [t for t in find_markdown_tables(text) if looks_like_claim_table(t["headers"])]
    if not tables:
        return StructuredResult(str(path), "table", (), ("no_claim_table_found",))
    for table in tables:
        mapped = _mapped_headers(table["headers"])
        for line_no, cells in table["rows"]:
            reasons = ["adapter:markdown_table", "table_row"]
            fields: dict[str, Any] = {}
            scope = default_scope
            if len(cells) < len(mapped):
                reasons.append("short_table_row")
            for idx, field in enumerate(mapped):
                if field is None or idx >= len(cells):
                    continue
                value = cells[idx]
                if field in DOCUMENT_LEVEL_FIELDS:
                    scope = value or default_scope
                    continue
                if field in COMPLEX_FIELDS:
                    fields[field] = _parse_complex(field, value, reasons)
                else:
                    fields[field] = _coerce_scalar(field, value)
            if not fields.get("id") and not fields.get("claim_type"):
                notes.append(f"table_row_skipped:{line_no}")
                continue
            fields = _finish_fields(fields, reasons)
            if not scope:
                reasons.append("no_scope_no_closure_effect")
            records.append(
                ClaimRecord(
                    source_layer="L1",
                    provenance="structured",
                    path=str(path),
                    line_or_span={"kind": "table_row", "start_line": line_no, "end_line": line_no},
                    scope=scope,
                    claim_fields=fields,
                    confidence=0.85,
                    proposal_only=False,
                    reasons=tuple(reasons),
                )
            )
            if len(records) > MAX_CLAIMS:
                raise StructuredInputError(f"table rows exceed {MAX_CLAIMS}")
    return StructuredResult(str(path), "table", tuple(records), tuple(notes))


def _json_spans(lines: list[str], claim: dict[str, Any], fallback_end: int) -> dict[str, Any]:
    claim_id = claim.get("id")
    if isinstance(claim_id, str) and claim_id:
        needle = json.dumps(claim_id, ensure_ascii=False)
        for idx, line in enumerate(lines, start=1):
            if '"id"' in line and needle in line:
                return {"kind": "json_item", "start_line": idx, "end_line": idx}
    return {"kind": "json_document", "start_line": 1, "end_line": fallback_end}


def extract_json(
    text: str, path: str | Path, default_scope: str | None = None
) -> StructuredResult:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StructuredInputError(f"structured JSON is invalid: {exc}") from exc
    scope = default_scope
    items: list[Any]
    if isinstance(payload, dict) and isinstance(payload.get("claims"), list):
        items = payload["claims"]
        if isinstance(payload.get("scope"), str):
            scope = payload["scope"]
    elif isinstance(payload, dict):
        items = [payload]
    elif isinstance(payload, list):
        items = payload
    else:
        raise StructuredInputError("structured JSON must be a claim object, an object with claims[], or a list")
    if len(items) > MAX_CLAIMS:
        raise StructuredInputError(f"structured input has {len(items)} claims (> {MAX_CLAIMS})")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    fallback_end = max(1, len(lines))
    records: list[ClaimRecord] = []
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise StructuredInputError(f"claims[{idx}] is not an object")
        reasons = ["adapter:json_structured", "json_item"]
        fields = dict(item)
        item_scope = scope
        if isinstance(fields.get("scope"), str):
            item_scope = fields.pop("scope")
            reasons.append("scope_is_document_level")
        fields = _finish_fields(fields, reasons)
        if not item_scope:
            reasons.append("no_scope_no_closure_effect")
        records.append(
            ClaimRecord(
                source_layer="L1",
                provenance="structured",
                path=str(path),
                line_or_span=_json_spans(lines, fields, fallback_end),
                scope=item_scope,
                claim_fields=fields,
                confidence=0.9,
                proposal_only=False,
                reasons=tuple(reasons),
            )
        )
    return StructuredResult(str(path), "json", tuple(records), ())


def _infer_checklist_id(text: str) -> str:
    token = re.split(r"[\s:：,，;；]+", text.strip(), maxsplit=1)[0]
    if CHECKLIST_ID.match(token) and any(ch.isdigit() for ch in token):
        return token
    return "checklist:" + re.sub(r"[^0-9A-Za-z]+", "-", text)[:48].strip("-").lower()


def extract_checklist(
    text: str, path: str | Path, default_scope: str | None = None
) -> StructuredResult:
    records: list[ClaimRecord] = []
    for idx, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").splitlines(), start=1):
        match = CHECKLIST_ITEM.match(line)
        if not match:
            continue
        marker, body = match.group(1), match.group(2)
        checked = marker.lower() == "x"
        item_id = _infer_checklist_id(body)
        reasons = [
            "adapter:checklist",
            "checklist_checked" if checked else "checklist_unchecked",
        ]
        fields: dict[str, Any] = {
            "id": f"checklist.{item_id}",
            "subject": {"kind": "other", "id": item_id},
            "claim_type": "custom",
            "asserted_status": "已闭合" if checked else "未闭合",
            "status": "declared",
        }
        fields = _finish_fields(fields, reasons)
        if not default_scope:
            reasons.append("no_scope_no_closure_effect")
        records.append(
            ClaimRecord(
                source_layer="L1",
                provenance="structured",
                path=str(path),
                line_or_span={"kind": "checklist_item", "start_line": idx, "end_line": idx},
                scope=default_scope,
                claim_fields=fields,
                confidence=0.8,
                proposal_only=False,
                reasons=tuple(reasons),
            )
        )
        if len(records) > MAX_CLAIMS:
            raise StructuredInputError(f"checklist items exceed {MAX_CLAIMS}")
    return StructuredResult(str(path), "checklist", tuple(records), ())


def extract_structured(
    text: str,
    path: str | Path = "<text>",
    mode: str = "auto",
    default_scope: str | None = None,
) -> StructuredResult:
    if mode not in {"auto", "table", "json", "checklist"}:
        raise ValueError(f"unknown structured mode: {mode!r}")
    if mode == "json":
        return extract_json(text, path, default_scope)
    if mode == "table":
        return extract_table(text, path, default_scope)
    if mode == "checklist":
        return extract_checklist(text, path, default_scope)
    stripped = text.lstrip()
    if stripped.startswith(("{", "[")):
        try:
            return extract_json(text, path, default_scope)
        except StructuredInputError:
            pass
    if any(looks_like_claim_table(t["headers"]) for t in find_markdown_tables(text)):
        return extract_table(text, path, default_scope)
    if any(CHECKLIST_ITEM.match(line) for line in text.splitlines()):
        return extract_checklist(text, path, default_scope)
    return StructuredResult(str(path), "none", (), ("no_structured_input",))


def extract_structured_file(
    path: str | Path, mode: str = "auto", default_scope: str | None = None
) -> StructuredResult:
    source = Path(path)
    return extract_structured(source.read_text(encoding="utf-8"), source, mode, default_scope)
