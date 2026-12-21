# -*- coding: utf-8 -*-
"""模块17 测试共用：public schema 校验器（Draft-07 + terminal-view 1.2.0 resolver）与帧构造器。"""

from __future__ import annotations

import json
import os
from typing import Any, Mapping, Optional

from jsonschema import Draft7Validator, RefResolver

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
_ENVELOPE_SCHEMA = os.path.join(
    _ROOT, "public", "schema", "module17", "state_envelope.schema.json"
)
_TERMINAL_VIEW_SCHEMA = os.path.join(
    _ROOT, "public", "schema", "terminal", "terminal_view.schema.json"
)
_STATE_VIEW_SCHEMA = os.path.join(
    _ROOT, "public", "schema", "terminal", "session_state_view.schema.json"
)

_STORE: dict[str, Any] = {}


def _load(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def envelope_schema() -> dict:
    return _load(_ENVELOPE_SCHEMA)


def _resolver(root: dict) -> RefResolver:
    if not _STORE:
        tv = _load(_TERMINAL_VIEW_SCHEMA)
        _STORE[tv["$id"]] = tv
        _STORE[tv.get("id", tv["$id"])] = tv
    return RefResolver.from_schema(root, store=_STORE)


def validate_envelope(envelope: Mapping[str, Any]) -> None:
    schema = envelope_schema()
    validator = Draft7Validator(schema, resolver=_resolver(schema))
    validator.validate(dict(envelope))


def validate_invalid_envelope(envelope: Mapping[str, Any]) -> None:
    from jsonschema import ValidationError

    schema = envelope_schema()
    validator = Draft7Validator(schema, resolver=_resolver(schema))
    try:
        validator.validate(dict(envelope))
    except ValidationError:
        return
    raise AssertionError("expected schema validation error, payload passed")


def validate_axes(axes: Mapping[str, Any]) -> None:
    schema = _load(_STATE_VIEW_SCHEMA)
    axes_schema = schema["properties"]["axes"]
    validator = Draft7Validator(axes_schema, resolver=_resolver(schema))
    validator.validate(dict(axes))


def validate_delta(delta: Mapping[str, Any]) -> None:
    root = envelope_schema()
    definition = root["definitions"]["state_delta"]
    validator = Draft7Validator(definition, resolver=_resolver(root))
    validator.validate(dict(delta))


def validate_child_outcome(outcome: Mapping[str, Any]) -> None:
    root = envelope_schema()
    definition = root["definitions"]["child_outcome"]
    validator = Draft7Validator(definition, resolver=_resolver(root))
    validator.validate(dict(outcome))


def make_frame(**over: Any) -> dict:
    frame: dict[str, Any] = {
        "session_id": "ses_x",
        "state": "busy",
        "lifecycle": "running",
        "liveness": "active",
        "suspend_kind": None,
        "terminal_resumable": None,
        "terminal_reason": None,
        "fencing_token": 5,
        "run_id": "rs3",
        "resumable": True,
        "terminal_pending": False,
        "terminal": None,
        "observer": {
            "health": "healthy",
            "fault_domain": "kernel_execution",
            "source": "kernel.session.frame",
        },
        "coverage": {
            "status": "complete",
            "observed": ["lifecycle", "liveness", "suspend_kind", "progress"],
            "expected": None,
            "reason": None,
        },
        "progress": {"epoch": 3, "age_ms": 1200, "observed_at_ms": 123},
        "isolation": "attached",
        "last_action": {
            "action": "run",
            "actor": "kernel",
            "reason": None,
            "generation": 5,
        },
        "reason_code": None,
    }
    frame.update(over)
    return frame


def make_observation(observer_health: str = "healthy",
                     coverage_status: str = "complete",
                     transport: str = "normal",
                     lifecycle: str = "running",
                     liveness: Optional[str] = "active",
                     suspend_kind: Optional[str] = None,
                     terminal_resumable: Optional[bool] = None) -> dict:
    return {
        "observer_health": observer_health,
        "coverage_status": coverage_status,
        "transport": transport,
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "terminal_resumable": terminal_resumable,
    }
