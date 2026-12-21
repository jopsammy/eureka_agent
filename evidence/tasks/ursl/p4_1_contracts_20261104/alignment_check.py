#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL P4.1 contract-extension alignment check (read-only proof).

Projects the *actual* P0-repaired DTOs (module 3 ``undo_semantics``) and the
*actual* F38 retention tier output (module 14 ``cui.core.retention``) onto the
P4.1 contract schemas, and validates them.

This is evidence only: it writes no product code and does not touch ``public/``.

Usage:
    python alignment_check.py [--json-out alignment_check.json]
Exit: 0 = aligned; 1 = drift; 2 = environment error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONTRACT_DIR = PROJECT_ROOT / ".trae" / "specs" / "ursl-undo-semantics" / "contract"
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules"))

try:
    from jsonschema import Draft7Validator
    from referencing import Registry, Resource
except ImportError as exc:  # pragma: no cover
    print(f"FATAL: jsonschema/referencing not available: {exc}", file=sys.stderr)
    raise SystemExit(2)

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    RecoveryIntent,
    RecoveryReceipt,
    UndoIntent,
)

SCHEMA_NAMES = [
    "undo_intent",
    "undo_plan",
    "undo_receipt",
    "restore_intent",
    "restore_receipt",
    "residual",
    "blocked_outcome",
    "recovery_intent",
    "recovery_receipt",
    "retention",
]


def load_schemas() -> dict[str, dict]:
    out = {}
    for name in SCHEMA_NAMES:
        with (CONTRACT_DIR / f"{name}.schema.json").open("r", encoding="utf-8") as fh:
            out[name] = json.load(fh)
    return out


def build_samples() -> dict[str, object]:
    undo_intent = UndoIntent(
        v="eureka.undo.intent/1",
        request_id="req-1",
        actor="human",
        session_id="ses-1",
        kind="action",
        scope={"kind": "action", "ref": "act-1", "paths": None},
        policy={
            "version": "policy/1",
            "mode": "in_place",
            "priority": "preempt",
            "allow_partial": False,
            "confirmation": "none",
            "max_latency_ms": 5000,
        },
    )
    recovery_intent = RecoveryIntent(
        v="eureka.recovery.intent/1",
        request_id="rec-1",
        actor="agent",
        session_id="ses-1",
        reason="incident",
        authority="agent",
        target="last_safe",
        quarantine=True,
        policy={"version": "recovery/1", "allow_partial": False, "rto_target_ms": 30000},
    )
    recovery_receipt = RecoveryReceipt(
        v="eureka.recovery.receipt/1",
        receipt_id="rec-rcpt-1",
        request_id="rec-1",
        request_intent_key="rik-rec-1",
        recovery_key="rkey-rec-1",
        session_id="ses-1",
        target={"seq": 3, "root": "sha256:c3", "coverage": "complete"},
        applied=("src/a.txt",),
        conflict=(),
        skipped=(),
        coverage="complete",
        quarantine={"applied": False, "branch_id": "main", "checkpoints": []},
        rto_ms=1200,
        sa=1.0,
        verdict="complete",
        status="applied",
        ts="2026-11-05T00:30:00Z",
    )
    blocked = BlockedOutcome(
        v="eureka.undo.blocked/1",
        request_id="req-2",
        session_id=None,
        status="blocked",
        reason="recovery_in_progress",
        evidence={"profile": "undo", "priority": "normal"},
        ts="2026-11-05T00:30:01Z",
    )
    return {
        "undo_intent": undo_intent.to_dict(),
        "recovery_intent": recovery_intent.to_dict(),
        "recovery_receipt": recovery_receipt.to_dict(),
        "blocked_outcome": blocked.to_dict(),
    }


def retention_samples() -> list[dict]:
    from 模块14_崔判官系统.cui.core.retention import classify_git_retention

    linear = classify_git_retention(
        [
            {"root": "r1", "parents": []},
            {"root": "r2", "parents": ["r1"]},
        ]
    )
    forked = classify_git_retention(
        [
            {"root": "r1", "parents": []},
            {"root": "r2", "parents": ["r1"]},
            {"root": "r3", "parents": ["r1"]},
        ]
    )
    return [*linear["tiers"], *forked["tiers"]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="URSL P4.1 alignment check")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    schemas = load_schemas()
    registry = Registry().with_resources(
        [(schema["$id"], Resource.from_contents(schema)) for schema in schemas.values()]
    )
    validators = {
        name: Draft7Validator(schema, registry=registry)
        for name, schema in schemas.items()
    }

    results = []

    def check(label: str, schema_name: str, payload: object) -> None:
        errors = sorted(validators[schema_name].iter_errors(payload), key=lambda e: list(e.path))
        results.append(
            {
                "label": label,
                "schema": f"{schema_name}.schema.json",
                "ok": not errors,
                "errors": [
                    {"path": "/".join(str(p) for p in err.path), "message": err.message}
                    for err in errors[:5]
                ],
            }
        )

    for name, payload in build_samples().items():
        check(f"dto:{name}", name, payload)

    for index, tier in enumerate(retention_samples()):
        check(f"retention:tier[{index}]", "retention", tier)

    # Counterfactual: priority at the DTO top level must be rejected (that is
    # why the contract pins policy.priority instead of a top-level field).
    bad_intent = build_samples()["undo_intent"].copy()
    bad_intent["priority"] = "preempt"
    try:
        UndoIntent.from_mapping(bad_intent)
    except ValueError:
        dto_top_level_priority_rejected = True
    else:
        dto_top_level_priority_rejected = False

    overall = all(item["ok"] for item in results) and dto_top_level_priority_rejected
    report = {
        "tool": "alignment_check.py",
        "contract_dir": str(CONTRACT_DIR),
        "items": results,
        "dto_top_level_priority_rejected": dto_top_level_priority_rejected,
        "overall": "PASS" if overall else "FAIL",
    }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        with args.json_out.open("w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    for item in results:
        status = "PASS" if item["ok"] else "FAIL"
        print(f"  {status}  {item['label']} -> {item['schema']}")
        for err in item["errors"]:
            print(f"         {err['path']}: {err['message']}")
    print(f"  dto top-level priority rejected: {dto_top_level_priority_rejected}")
    print(f"  overall: {report['overall']}")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
