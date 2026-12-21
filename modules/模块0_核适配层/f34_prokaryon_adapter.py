# -*- coding: utf-8 -*-
"""F34 WP-B prokaryon compatibility adapter.

Pure helpers (no I/O) used by ``f34_hang_guard.KernelHTTPClient`` when the
target kernel speaks the prokaryon HTTP contract instead of the legacy
opencode contract.  Kept in a separate module so the guard core stays small.

Contract notes (see ``test_reports/f34_product_wiring/DESIGN_RECON.md`` §1.3):
- ``GET /session`` -> ``{sessions:[...], next_cursor}``; row key ``session_id``.
  Parent tree is built locally from ``parentID`` (no ``/children`` endpoint).
- ``GET /session/{id}/message`` -> ``{session_id, messages:[...]}``.
- ``/permission`` / ``/question`` / ``/children`` do not exist -> empty set.
- ``POST /session/{id}/terminate`` needs the durable V2 payload; 202 means
  *accepted* (not finished), 409 means an idempotent/terminal replay.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

PROKARYON = "prokaryon"
OPENCODE = "opencode"
AUTO = "auto"
PROTOCOLS = (AUTO, OPENCODE, PROKARYON)

TERMINATE_SCHEMA_VERSION = "1.0.0"
# f34 guard acts as a system arbiter; `system` requester = whole-tree authority
# (router `_actor_scope`). Missing requester is rejected with TX_INVALID_SCOPE.
TERMINATE_REQUESTER = {"kind": "system", "actor_id": "f34e"}

# scope=subtree + all_in_scope requires ordering=children_first; on_missing is
# fail_closed only (D2=A).  Kept as the narrowest valid durable payload.
TERMINATE_CASCADE = {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm",
}


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def is_prokaryon_inventory(value: Any) -> bool:
    """True for the prokaryon ``{sessions:[...]}`` inventory shape."""
    return isinstance(value, dict) and isinstance(value.get("sessions"), list)


def normalize_session_row(row: Mapping[str, Any]) -> Dict[str, Any]:
    """Project a prokaryon session row into the opencode-ish ``id`` shape."""
    out: Dict[str, Any] = dict(row)
    session_id = out.get("id")
    if not (isinstance(session_id, str) and session_id):
        raw = out.get("session_id")
        if isinstance(raw, str) and raw:
            out["id"] = raw
    return out


def extract_session_rows(value: Any) -> List[Dict[str, Any]]:
    """Unwrap ``{sessions:[...]}`` / ``{data:[...]}`` / ``[...]`` inventories."""
    items: Any = value
    if isinstance(value, dict):
        if isinstance(value.get("sessions"), list):
            items = value["sessions"]
        elif isinstance(value.get("data"), list):
            items = value["data"]
    if not isinstance(items, list):
        return []
    return [
        normalize_session_row(item)
        for item in items
        if isinstance(item, Mapping)
    ]


def _normalize_part(part: Mapping[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = dict(part)
    part_type = str(out.get("type") or "")
    if part_type in ("part.tool", "tool"):
        out["type"] = "tool"

    state = out.get("state")
    state_dict = dict(state) if isinstance(state, Mapping) else {}
    input_data = state_dict.get("input")
    input_dict = dict(input_data) if isinstance(input_data, Mapping) else {}

    # Hoist a part-level hangWindow into state.input so the guard's N7 reader
    # (``state.input.hangWindow``) sees it regardless of prokaryon part shape.
    if "hangWindow" not in input_dict:
        candidate = out.get("hangWindow")
        if candidate is None and isinstance(out.get("metadata"), Mapping):
            candidate = out["metadata"].get("hangWindow")
        if candidate is not None:
            input_dict["hangWindow"] = candidate
    if input_dict:
        state_dict["input"] = input_dict
    if state_dict:
        out["state"] = state_dict
    return out


def normalize_message(message: Mapping[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = dict(message)
    parts = out.get("parts")
    if isinstance(parts, list):
        out["parts"] = [
            _normalize_part(part) for part in parts if isinstance(part, Mapping)
        ]
    return out


def extract_messages(value: Any) -> List[Dict[str, Any]]:
    """Unwrap prokaryon ``{messages:[...]}`` (or legacy array) into messages."""
    items: Any = value
    if isinstance(value, dict):
        if isinstance(value.get("messages"), list):
            items = value["messages"]
        elif isinstance(value.get("data"), list):
            items = value["data"]
        elif "parts" in value:
            items = [value]
    if not isinstance(items, list):
        return []
    return [
        normalize_message(item)
        for item in items
        if isinstance(item, Mapping)
    ]


def build_terminate_request(session_id: str, request_id: str) -> Dict[str, Any]:
    """Durable V2 TerminationRequest for a session subtree.

    Includes the contract-required ``requester`` (system arbiter) and a
    ``session_id`` matching the path (router rejects mismatched values).
    """
    return {
        "schema_version": TERMINATE_SCHEMA_VERSION,
        "request_id": request_id,
        "session_id": session_id,
        "requester": dict(TERMINATE_REQUESTER),
        "scope": {"kind": "subtree", "root_id": session_id},
        "cascade": dict(TERMINATE_CASCADE),
        "reason": "system",
    }
