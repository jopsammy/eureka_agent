from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from extractors.claim_record import ClaimRecord

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_REL = "public/schema/anchor/anchor.schema.json"
NOTARY_FIELDS = frozenset(
    {"basis_key", "content_hash", "created_at", "updated_at", "closed_at", "anchor_root"}
)


class ContractLoadError(ValueError):
    pass


@dataclass(frozen=True)
class AnchorContract:
    schema_path: str
    required: tuple[str, ...]
    fields: tuple[str, ...]
    enums: Mapping[str, tuple[str, ...]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_path": self.schema_path,
            "required": list(self.required),
            "fields": list(self.fields),
            "enums": {key: list(value) for key, value in self.enums.items()},
        }


@dataclass(frozen=True)
class MappingResult:
    source_layer: str
    provenance: str
    proposal_only: bool
    record_id: str | None
    claim: Mapping[str, Any]
    missing: tuple[str, ...]
    unknown_keys: tuple[str, ...]
    notary_keys: tuple[str, ...]
    enum_violations: Mapping[str, Any]
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_layer": self.source_layer,
            "provenance": self.provenance,
            "proposal_only": self.proposal_only,
            "record_id": self.record_id,
            "claim": dict(self.claim),
            "missing": list(self.missing),
            "unknown_keys": list(self.unknown_keys),
            "notary_keys": list(self.notary_keys),
            "enum_violations": dict(self.enum_violations),
            "notes": list(self.notes),
        }


def default_schema_path() -> Path:
    return REPO_ROOT / SCHEMA_REL


def load_contract(path: str | Path | None = None) -> AnchorContract:
    source = Path(path) if path is not None else default_schema_path()
    try:
        schema = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractLoadError(f"cannot load anchor/v1 draft schema: {exc}") from exc
    try:
        claim = schema["definitions"]["claim"]
        properties = claim["properties"]
        required = tuple(claim["required"])
        fields = tuple(properties.keys())
    except (KeyError, TypeError) as exc:
        raise ContractLoadError("anchor schema missing definitions.claim metadata") from exc
    enums: dict[str, tuple[str, ...]] = {}
    for name, spec in properties.items():
        if isinstance(spec, dict) and isinstance(spec.get("enum"), list):
            enums[name] = tuple(spec["enum"])
    schema_path = str(source)
    try:
        schema_path = source.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        pass
    return AnchorContract(schema_path, required, fields, enums)


def map_record(record: ClaimRecord, contract: AnchorContract) -> MappingResult:
    fields = dict(record.claim_fields)
    known: dict[str, Any] = {}
    unknown: list[str] = []
    notary: list[str] = []
    for key, value in fields.items():
        if key in contract.fields:
            known[key] = value
        elif key in NOTARY_FIELDS:
            notary.append(key)
        else:
            unknown.append(key)
    claim_provenance = known.get("provenance")
    if not isinstance(claim_provenance, str):
        known["provenance"] = record.provenance
        claim_provenance = record.provenance
    missing = tuple(name for name in contract.required if name not in known)
    enum_violations: dict[str, Any] = {}
    for name, allowed in contract.enums.items():
        if name in known and known[name] not in allowed:
            enum_violations[name] = known[name]
    notes: list[str] = [
        f"extraction_layer:{record.source_layer}",
        f"extraction_provenance:{record.provenance}",
    ]
    if claim_provenance != record.provenance:
        notes.append(f"claim_provenance_preserved:{claim_provenance}")
    if record.proposal_only:
        notes.append("proposal_only:never_supported")
    else:
        notes.append("closure_effect:eligible_pending_validation")
    if notary:
        notes.append("notary_fields_rejected:" + ",".join(sorted(notary)))
    if "scope" in unknown:
        notes.append("document_level_field_rejected:scope")
    claim = {key: known[key] for key in contract.fields if key in known}
    return MappingResult(
        source_layer=record.source_layer,
        provenance=claim_provenance,
        proposal_only=record.proposal_only,
        record_id=known.get("id") if isinstance(known.get("id"), str) else None,
        claim=claim,
        missing=missing,
        unknown_keys=tuple(sorted(unknown)),
        notary_keys=tuple(sorted(notary)),
        enum_violations=enum_violations,
        notes=tuple(notes),
    )


def map_records(
    records: Iterable[ClaimRecord], contract: AnchorContract | None = None
) -> tuple[MappingResult, ...]:
    active = contract if contract is not None else load_contract()
    return tuple(map_record(record, active) for record in records)
