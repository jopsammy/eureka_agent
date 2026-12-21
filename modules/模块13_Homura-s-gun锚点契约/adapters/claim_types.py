from __future__ import annotations

from typing import Any

from .anchor_v1 import AnchorContract, load_contract


def known_claim_types(contract: AnchorContract | None = None) -> tuple[str, ...]:
    active = contract if contract is not None else load_contract()
    return tuple(active.enums.get("claim_type", ()))


def describe_claim_type(value: str, contract: AnchorContract | None = None) -> dict[str, Any]:
    active = contract if contract is not None else load_contract()
    known = value in active.enums.get("claim_type", ())
    return {
        "claim_type": value,
        "known": known,
        "schema_path": active.schema_path,
        "note": (
            "known type loaded from the H-01 draft schema"
            if known
            else "unknown type: new types require schema revision + adapter/predicate registration"
        ),
    }


def unknown_claim_types(
    values: list[str], contract: AnchorContract | None = None
) -> list[dict[str, Any]]:
    active = contract if contract is not None else load_contract()
    described = [describe_claim_type(value, active) for value in values]
    return [item for item in described if not item["known"]]
