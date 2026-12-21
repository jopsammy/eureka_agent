#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL P4.1 contract validator.

Scope
-----
Validates the URSL contract templates under
``.trae/specs/ursl-undo-semantics/contract/`` (core 6 + 2026-11-05 P4.1
extension 4):

  * undo_intent.schema.json
  * undo_plan.schema.json
  * undo_receipt.schema.json
  * restore_intent.schema.json
  * restore_receipt.schema.json
  * residual.schema.json
  * blocked_outcome.schema.json      (extension)
  * recovery_intent.schema.json      (extension)
  * recovery_receipt.schema.json     (extension)
  * retention.schema.json            (extension)

It performs three layers of checks:

1. schema meta checks (draft-07, $id/title, additionalProperties:false,
   version constants, enum separation, verdict three-value, etc.);
2. positive fixtures under ``fixtures/*.valid*.json`` must validate;
3. negative fixtures under ``fixtures/*.invalid*.json`` must be rejected.

Red-first discipline (AGENTS.md §4.13): the negative fixtures are the
counterfactual rejections.  In addition, the harness itself proves it can
turn red by validating a known-good fixture against a deliberately broken
schema and expecting a ValidationError.  At least four counterfactual
rejections are required.

Usage
-----
    python validate_contracts.py
    python validate_contracts.py --json-out result.json
    python validate_contracts.py --fixtures fixtures

Exit code: 0 = all green; 1 = any check failed; 2 = environment error.
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft7Validator
    from jsonschema.exceptions import ValidationError
    from referencing import Registry, Resource
except ImportError as exc:  # pragma: no cover - environment guard
    print(
        "FATAL: jsonschema/referencing not available: "
        f"{exc}. Install with: python -m pip install jsonschema referencing",
        file=sys.stderr,
    )
    sys.exit(2)


CONTRACT_DIR = Path(__file__).resolve().parent
DEFAULT_FIXTURES_DIR = CONTRACT_DIR / "fixtures"
EXPECTED_VERSION = "1.0.0"
EXPECTED_DRAFT = "http://json-schema.org/draft-07/schema#"

SCHEMA_FILES = [
    "undo_intent.schema.json",
    "undo_plan.schema.json",
    "undo_receipt.schema.json",
    "restore_intent.schema.json",
    "restore_receipt.schema.json",
    "residual.schema.json",
    "blocked_outcome.schema.json",
    "recovery_intent.schema.json",
    "recovery_receipt.schema.json",
    "retention.schema.json",
]

# fixture filename prefix -> schema filename
FIXTURE_PREFIX = {
    "undo_intent": "undo_intent.schema.json",
    "undo_plan": "undo_plan.schema.json",
    "undo_receipt": "undo_receipt.schema.json",
    "restore_intent": "restore_intent.schema.json",
    "restore_receipt": "restore_receipt.schema.json",
    "residual": "residual.schema.json",
    "blocked_outcome": "blocked_outcome.schema.json",
    "recovery_intent": "recovery_intent.schema.json",
    "recovery_receipt": "recovery_receipt.schema.json",
    "retention": "retention.schema.json",
}

EXPECTED_V = {
    "undo_intent.schema.json": "eureka.undo.intent/1",
    "undo_plan.schema.json": "eureka.undo.plan/1",
    "undo_receipt.schema.json": "eureka.undo.receipt/1",
    "restore_intent.schema.json": "eureka.restore.intent/1",
    "restore_receipt.schema.json": "eureka.restore.receipt/1",
    "blocked_outcome.schema.json": "eureka.undo.blocked/1",
    "recovery_intent.schema.json": "eureka.recovery.intent/1",
    "recovery_receipt.schema.json": "eureka.recovery.receipt/1",
}

# DTO BlockedReason (modules/模块3_控制面闸门/undo_semantics/dto.py) — single source
# for the blocked_outcome.reason enum.  ``write_locked`` was added by the
# 2026-11-05 single-writer lock batch (default blocking / later joiner read-only).
EXPECTED_BLOCKED_REASONS = [
    "no_safe_checkpoint",
    "no_scope_dominance",
    "ambiguous_target",
    "invalid_confirmation",
    "no_selection_paths",
    "no_previous_turn",
    "no_action_target",
    "receipt_not_found",
    "no_redo_target",
    "cross_branch_requires_branch",
    "no_capability",
    "capability_used",
    "control_version_unsupported",
    "recovery_in_progress",
    "write_locked",
]

EXPECTED_RECOVERY_REASONS = ["health", "invariant", "incident", "operator"]
EXPECTED_RECOVERY_AUTHORITIES = ["guard", "operator", "agent", "human"]
EXPECTED_RETENTION_TIERS = ["linear", "fork_small", "fork_medium", "fork_large"]
EXPECTED_KEEP_CLASSES = ["linear", "cold", "cold_manifest", "drop"]
# receipt 字段若出现即说明 BlockedOutcome / RecoveryReceipt 与 UndoReceipt 混同
RECEIPT_ONLY_FIELDS = [
    "verdict",
    "applied",
    "conflict",
    "skipped",
    "legs",
    "residuals",
    "out_of_scope",
    "undecidable",
    "new_ref",
    "redo_ref",
    "cognitive",
    "confirmation_of",
    "original_receipt_id",
]


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_schemas() -> dict[str, dict[str, Any]]:
    schemas: dict[str, dict[str, Any]] = {}
    for name in SCHEMA_FILES:
        path = CONTRACT_DIR / name
        if not path.is_file():
            raise FileNotFoundError(f"missing schema: {path}")
        schemas[name] = _read_json(path)
    return schemas


def build_registry(schemas: dict[str, dict[str, Any]]) -> Registry:
    resources = []
    for name, schema in schemas.items():
        schema_id = schema.get("$id")
        if not schema_id:
            raise ValueError(f"{name}: missing $id")
        resources.append((schema_id, Resource.from_contents(schema)))
    return Registry().with_resources(resources)


def _disposition_const(schema: dict[str, Any], prop: str) -> Any:
    """Extract the disposition const from an array-of-Residual property."""
    try:
        return schema["properties"][prop]["items"]["allOf"][1]["properties"][
            "disposition"
        ]["const"]
    except (KeyError, IndexError, TypeError):
        return None


def _check_closed_objects(node: Any, where: str, errors: list[str]) -> None:
    """Every object schema that declares properties must close additionalProperties."""
    if isinstance(node, dict):
        if node.get("type") == "object" and "properties" in node:
            if node.get("additionalProperties") is not False:
                errors.append(
                    f"{where}: object with properties must set additionalProperties:false"
                )
        for key, value in node.items():
            _check_closed_objects(value, f"{where}/{key}", errors)
    elif isinstance(node, list):
        for index, item in enumerate(node):
            _check_closed_objects(item, f"{where}[{index}]", errors)


def check_meta(schemas: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []

    seen_ids: dict[str, str] = {}
    for name, schema in schemas.items():
        if schema.get("$schema") != EXPECTED_DRAFT:
            errors.append(f"{name}: $schema must be {EXPECTED_DRAFT}")
        schema_id = schema.get("$id")
        if not schema_id:
            errors.append(f"{name}: missing $id")
        elif schema_id in seen_ids:
            errors.append(f"{name}: duplicate $id with {seen_ids[schema_id]}")
        else:
            seen_ids[schema_id] = name
        if not schema.get("title"):
            errors.append(f"{name}: missing title")
        if not schema.get("description"):
            errors.append(f"{name}: missing description")
        if schema.get("additionalProperties") is not False:
            errors.append(f"{name}: root additionalProperties must be false")
        comment = schema.get("$comment", "")
        if f"@version {EXPECTED_VERSION}" not in comment:
            errors.append(f"{name}: $comment must declare @version {EXPECTED_VERSION}")

        # Validate the schema itself against the draft-07 meta-schema.
        try:
            Draft7Validator.check_schema(schema)
        except Exception as exc:  # noqa: BLE001 - meta-schema diagnostics
            errors.append(f"{name}: invalid draft-07 schema: {exc}")

        _check_closed_objects(schema, name, errors)

    # --- DTO version constants -------------------------------------------------
    for name, expected_v in EXPECTED_V.items():
        v = schemas[name]["properties"].get("v", {})
        const = v.get("const")
        if const != expected_v:
            errors.append(f"{name}: v.const must be {expected_v!r} (got {const!r})")

    # --- residual --------------------------------------------------------------
    residual = schemas["residual.schema.json"]
    kind_enum = residual["properties"]["kind"].get("enum")
    if kind_enum != ["EXT", "COG", "OBS", "COST", "AUDIT"]:
        errors.append(f"residual: kind enum mismatch: {kind_enum!r}")
    disp_enum = residual["properties"]["disposition"].get("enum")
    if disp_enum != ["OUT_OF_SCOPE", "IN_SCOPE_UNRESOLVED"]:
        errors.append(f"residual: disposition enum mismatch: {disp_enum!r}")

    # --- undo intent -----------------------------------------------------------
    intent = schemas["undo_intent.schema.json"]
    scope_kind = intent["definitions"]["Scope"]["properties"]["kind"]
    if scope_kind.get("enum") != ["action", "turn", "checkpoint", "selection"]:
        errors.append("undo_intent: scope.kind enum must be action/turn/checkpoint/selection")
    if scope_kind.get("default") != "turn":
        errors.append("undo_intent: scope.kind default must be turn")
    intent_kind = intent["properties"]["kind"].get("enum", [])
    if "disaster" in intent_kind:
        errors.append("undo_intent: kind must not contain disaster")
    policy_mode = intent["definitions"]["Policy"]["properties"]["mode"].get("enum", [])
    if "restore" in policy_mode:
        errors.append("undo_intent: policy.mode must not contain restore")

    # --- undo plan -------------------------------------------------------------
    plan = schemas["undo_plan.schema.json"]
    plan_mode = plan["properties"]["mode"].get("enum", [])
    if "restore" in plan_mode:
        errors.append("undo_plan: mode must not contain restore")
    if _disposition_const(plan, "out_of_scope") != "OUT_OF_SCOPE":
        errors.append("undo_plan: out_of_scope items must require disposition=OUT_OF_SCOPE")

    # --- undo receipt ----------------------------------------------------------
    receipt = schemas["undo_receipt.schema.json"]
    verdict_enum = receipt["properties"]["verdict"].get("enum")
    if verdict_enum != ["complete", "partial", "undecidable"]:
        errors.append(f"undo_receipt: verdict enum mismatch: {verdict_enum!r}")
    if _disposition_const(receipt, "residuals") != "IN_SCOPE_UNRESOLVED":
        errors.append("undo_receipt: residuals items must require IN_SCOPE_UNRESOLVED")
    if _disposition_const(receipt, "out_of_scope") != "OUT_OF_SCOPE":
        errors.append("undo_receipt: out_of_scope items must require OUT_OF_SCOPE")
    complete_guard = json.dumps(receipt, ensure_ascii=False)
    if '"verdict": {"const": "complete"}' not in complete_guard:
        errors.append("undo_receipt: missing verdict=complete conditional")

    # P1-2: coverage ∈ {partial,undecidable} is partial evidence and must be
    # rejected by the complete branch; preempted is audit-only (never a
    # complete-branch precondition).
    complete_cond = next(
        (
            cond
            for cond in receipt.get("allOf", [])
            if cond.get("if", {}).get("properties", {}).get("verdict", {}).get("const")
            == "complete"
        ),
        None,
    )
    partial_cond = next(
        (
            cond
            for cond in receipt.get("allOf", [])
            if cond.get("if", {}).get("properties", {}).get("verdict", {}).get("const")
            == "partial"
        ),
        None,
    )
    complete_then = (complete_cond or {}).get("then", {}).get("properties", {})
    if complete_then.get("coverage", {}).get("enum") != ["complete", None]:
        errors.append(
            "undo_receipt: complete branch must constrain coverage to [complete, null] "
            "(coverage=partial|undecidable is partial evidence)"
        )
    if "preempted" in complete_then:
        errors.append(
            "undo_receipt: complete branch must not constrain preempted "
            "(audit attribute, not partial evidence)"
        )
    partial_not = (partial_cond or {}).get("then", {}).get("not", {}).get("properties", {})
    if partial_not.get("coverage", {}).get("const") != "complete":
        errors.append(
            "undo_receipt: partial branch must treat coverage=complete as a "
            "complete-condition (so coverage=partial|undecidable is partial evidence)"
        )

    # --- restore intent --------------------------------------------------------
    restore_intent = schemas["restore_intent.schema.json"]
    if restore_intent["properties"].get("actor", {}).get("const") != "system":
        errors.append("restore_intent: actor must be const system")
    if "mode" in restore_intent["properties"]:
        errors.append("restore_intent: must not define mode")

    # --- restore receipt -------------------------------------------------------
    restore_receipt = schemas["restore_receipt.schema.json"]
    for forbidden in ("verdict", "out_of_scope", "redo_ref"):
        if forbidden in restore_receipt["properties"]:
            errors.append(f"restore_receipt: must not define {forbidden}")
    if "skipped" not in restore_receipt["properties"]:
        errors.append(
            "restore_receipt: must define skipped (F38 production output includes it)"
        )

    # --- undo intent priority (P4.1 extension) ---------------------------------
    policy_props = intent["definitions"]["Policy"]["properties"]
    priority = policy_props.get("priority", {})
    if priority.get("enum") != ["normal", "preempt"]:
        errors.append(
            "undo_intent: policy.priority enum must be normal/preempt "
            f"(got {priority.get('enum')!r})"
        )
    if priority.get("default") != "normal":
        errors.append("undo_intent: policy.priority default must be normal")
    if "priority" in intent["properties"]:
        errors.append(
            "undo_intent: priority must live under policy (DTO top-level rejects it)"
        )

    # --- undo receipt cancellation fields -------------------------------------
    for field in ("cancelled", "preempted"):
        if receipt["properties"].get(field, {}).get("type") != "boolean":
            errors.append(f"undo_receipt: {field} must be boolean")
    for forbidden in ("superseded_by_recovery",):
        if forbidden in receipt["properties"]:
            errors.append(
                f"undo_receipt: must not define {forbidden} "
                "(absent from DTO UndoReceipt; keep in execution result, not receipt)"
            )

    # --- blocked outcome -------------------------------------------------------
    blocked = schemas["blocked_outcome.schema.json"]
    blocked_enum = blocked["properties"]["reason"].get("enum")
    if blocked_enum != EXPECTED_BLOCKED_REASONS:
        errors.append(
            f"blocked_outcome: reason enum mismatch: {blocked_enum!r}"
        )
    if blocked["properties"]["status"].get("const") != "blocked":
        errors.append("blocked_outcome: status must be const blocked")
    for forbidden in RECEIPT_ONLY_FIELDS:
        if forbidden in blocked["properties"]:
            errors.append(
                f"blocked_outcome: must not define receipt field {forbidden}"
            )

    # --- recovery intent -------------------------------------------------------
    recovery_intent = schemas["recovery_intent.schema.json"]
    if recovery_intent["properties"]["actor"].get("enum") != [
        "human",
        "agent",
        "system",
    ]:
        errors.append("recovery_intent: actor enum must be human/agent/system")
    if recovery_intent["properties"]["reason"].get("enum") != EXPECTED_RECOVERY_REASONS:
        errors.append("recovery_intent: reason enum mismatch")
    if (
        recovery_intent["properties"]["authority"].get("enum")
        != EXPECTED_RECOVERY_AUTHORITIES
    ):
        errors.append("recovery_intent: authority enum mismatch")
    target_spec = recovery_intent["properties"]["target"]
    target_json = json.dumps(target_spec, ensure_ascii=False)
    if '"const": "last_safe"' not in target_json:
        errors.append("recovery_intent: target must allow last_safe")
    if "#/definitions/CheckpointRef" not in target_json:
        errors.append("recovery_intent: target must allow checkpoint_ref {seq,root}")
    if "mode" in recovery_intent["properties"]:
        errors.append("recovery_intent: must not define mode")

    # --- recovery receipt ------------------------------------------------------
    recovery_receipt = schemas["recovery_receipt.schema.json"]
    if recovery_receipt["properties"]["verdict"].get("enum") != [
        "complete",
        "partial",
        "undecidable",
    ]:
        errors.append("recovery_receipt: verdict enum mismatch")
    if recovery_receipt["properties"]["coverage"].get("enum") != [
        "complete",
        "partial",
        "undecidable",
    ]:
        errors.append("recovery_receipt: coverage enum mismatch")
    if recovery_receipt["properties"]["status"].get("enum") != [
        "applied",
        "noop",
        "failed",
    ]:
        errors.append("recovery_receipt: status enum mismatch")
    for forbidden in (
        "legs",
        "residuals",
        "out_of_scope",
        "redo_ref",
        "confirmation_of",
        "original_receipt_id",
        "cognitive",
        "superseded_by_recovery",
    ):
        if forbidden in recovery_receipt["properties"]:
            errors.append(
                f"recovery_receipt: must not define {forbidden} "
                "(type separation from UndoReceipt)"
            )
    for field in ("cancelled", "preempted"):
        if recovery_receipt["properties"].get(field, {}).get("type") != "boolean":
            errors.append(f"recovery_receipt: {field} must be boolean")
    if '"verdict": {"const": "complete"}' not in json.dumps(
        recovery_receipt, ensure_ascii=False
    ):
        errors.append("recovery_receipt: missing verdict=complete conditional")
    if '"verdict": {"const": "undecidable"}' not in json.dumps(
        recovery_receipt, ensure_ascii=False
    ):
        errors.append("recovery_receipt: missing verdict=undecidable conditional")

    # --- retention -------------------------------------------------------------
    retention = schemas["retention.schema.json"]
    if retention["properties"]["tier"].get("enum") != EXPECTED_RETENTION_TIERS:
        errors.append("retention: tier enum mismatch")
    if retention["properties"]["keep_class"].get("enum") != EXPECTED_KEEP_CLASSES:
        errors.append("retention: keep_class enum mismatch")
    if "receipt_id" in retention["properties"]:
        errors.append("retention: receipt/open branch pin is a mechanism rule, not a field")

    return errors


def classify_fixture(path: Path) -> tuple[str, str] | None:
    parts = path.name.split(".")
    if len(parts) < 3:
        return None
    prefix, kind = parts[0], parts[1]
    if prefix not in FIXTURE_PREFIX:
        return None
    if kind not in ("valid", "invalid"):
        return None
    return prefix, kind


def run_fixtures(
    schemas: dict[str, dict[str, Any]],
    registry: Registry,
    fixtures_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    validators = {
        name: Draft7Validator(schema, registry=registry)
        for name, schema in schemas.items()
    }

    positives: list[dict[str, Any]] = []
    negatives: list[dict[str, Any]] = []

    fixture_paths = sorted(fixtures_dir.glob("*.json"))
    for path in fixture_paths:
        classified = classify_fixture(path)
        if classified is None:
            continue
        prefix, kind = classified
        schema_name = FIXTURE_PREFIX[prefix]
        instance = _read_json(path)
        errors = sorted(
            validators[schema_name].iter_errors(instance),
            key=lambda e: list(e.path),
        )
        record = {
            "fixture": path.name,
            "schema": schema_name,
            "error_count": len(errors),
            "errors": [
                {
                    "path": "/".join(str(p) for p in err.path),
                    "message": err.message,
                }
                for err in errors[:5]
            ],
        }
        if kind == "valid":
            record["ok"] = len(errors) == 0
            positives.append(record)
        else:
            record["ok"] = len(errors) > 0
            negatives.append(record)

    return positives, negatives


def harness_can_red(
    schemas: dict[str, dict[str, Any]],
    registry: Registry,
    fixtures_dir: Path,
) -> tuple[bool, str]:
    """Prove the validator is not vacuous: a broken schema must reject a good payload."""
    good_fixture = fixtures_dir / "undo_intent.valid.action.json"
    if not good_fixture.is_file():
        return False, f"missing harness fixture: {good_fixture.name}"

    instance = _read_json(good_fixture)

    good_schema = schemas["undo_intent.schema.json"]
    good_validator = Draft7Validator(good_schema, registry=registry)
    try:
        good_validator.validate(instance)
    except ValidationError as exc:  # pragma: no cover - should not happen
        return False, f"known-good fixture rejected by good schema: {exc.message}"

    broken_schema = copy.deepcopy(good_schema)
    broken_schema.pop("$id", None)
    broken_schema["properties"]["v"] = {"const": "eureka.undo.intent/IMPOSSIBLE"}
    broken_validator = Draft7Validator(broken_schema, registry=registry)
    try:
        broken_validator.validate(instance)
    except ValidationError:
        return True, "broken schema rejected the known-good payload as expected"
    return False, "broken schema accepted the known-good payload (validator is vacuous)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="URSL P4.1 contract validator")
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=DEFAULT_FIXTURES_DIR,
        help="fixtures directory (default: contract/fixtures)",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="write the full JSON report to this path",
    )
    args = parser.parse_args(argv)

    try:
        schemas = load_schemas()
        registry = build_registry(schemas)
    except Exception as exc:  # noqa: BLE001 - environment/load guard
        print(f"FATAL: could not load contracts: {exc}", file=sys.stderr)
        return 2

    meta_errors = check_meta(schemas)
    positives, negatives = run_fixtures(schemas, registry, args.fixtures)
    can_red, red_note = harness_can_red(schemas, registry, args.fixtures)

    positive_failures = [p for p in positives if not p["ok"]]
    negative_failures = [n for n in negatives if not n["ok"]]

    red_first_cases = [
        {
            "case": n["fixture"],
            "expected": "reject",
            "actual": "reject" if n["ok"] else "accept",
            "ok": n["ok"],
            "counterfactual": "payload deliberately violates a contract invariant",
        }
        for n in negatives
    ]
    red_first_cases.append(
        {
            "case": "harness-self-check",
            "expected": "reject",
            "actual": "reject" if can_red else "accept",
            "ok": can_red,
            "counterfactual": "known-good payload validated against a deliberately broken schema",
        }
    )
    red_first_ok = can_red and len(negatives) >= 4

    overall = (
        not meta_errors
        and not positive_failures
        and not negative_failures
        and red_first_ok
    )

    report = {
        "tool": "validate_contracts.py",
        "version": EXPECTED_VERSION,
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "contract_dir": str(CONTRACT_DIR),
        "fixtures_dir": str(args.fixtures),
        "schema_meta": {
            "ok": not meta_errors,
            "errors": meta_errors,
        },
        "positive": {
            "total": len(positives),
            "passed": len(positives) - len(positive_failures),
            "failed": positive_failures,
            "cases": positives,
            "ok": not positive_failures,
        },
        "negative": {
            "total": len(negatives),
            "passed": len(negatives) - len(negative_failures),
            "failed": negative_failures,
            "cases": negatives,
            "ok": not negative_failures,
        },
        "red_first": {
            "ok": red_first_ok,
            "required_min_cases": 4,
            "counterfactual_cases": len(negatives),
            "harness_can_red": can_red,
            "harness_note": red_note,
            "cases": red_first_cases,
        },
        "overall": "PASS" if overall else "FAIL",
    }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        with args.json_out.open("w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    print("URSL P4.1 contract validation")
    print(f"  contract dir : {CONTRACT_DIR}")
    print(f"  fixtures dir : {args.fixtures}")
    print(
        "  schema meta  : "
        f"{'PASS' if not meta_errors else 'FAIL'} ({len(meta_errors)} errors)"
    )
    print(
        "  positive     : "
        f"{len(positives) - len(positive_failures)}/{len(positives)} passed"
    )
    print(
        "  negative     : "
        f"{len(negatives) - len(negative_failures)}/{len(negatives)} rejected"
    )
    print(
        "  red-first    : "
        f"{'PASS' if red_first_ok else 'FAIL'} "
        f"(counterfactual={len(negatives)}, harness_can_red={can_red})"
    )
    print(f"  overall      : {report['overall']}")

    if meta_errors:
        print("\nMeta errors:")
        for err in meta_errors:
            print(f"  - {err}")
    if positive_failures:
        print("\nPositive fixture failures:")
        for rec in positive_failures:
            print(f"  - {rec['fixture']}: {rec['errors']}")
    if negative_failures:
        print("\nNegative fixture failures (should have been rejected):")
        for rec in negative_failures:
            print(f"  - {rec['fixture']}: accepted")

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
