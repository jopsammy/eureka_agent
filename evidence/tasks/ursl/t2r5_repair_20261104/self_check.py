#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL T2-R5 instrument self-check (evidence only).

Proves the observation actions actually happened for P1-1 / P1-2:

1. ``status="partial"`` without ``cancelled`` persists ``coverage=partial`` and
   ``confirm(accept)`` stays ``partial``;
2. a successful preemption (``preempted=true``, all applied) + ``accept`` is
   ``complete`` (preempted is audit-only);
3. ``coverage=partial`` + ``accept`` stays ``partial``;
4. a clean pending receipt + ``confirm(accept)`` still becomes ``complete``
   (the fail-closed guard is not over-broad);
5. complete verdict with ``coverage=partial`` is rejected by the schema;
6. import boundary stays 0/0/0/0.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULES = ROOT / "modules"
M3 = MODULES / "模块3_控制面闸门"
M14 = MODULES / "模块14_崔判官系统"
for path in (str(ROOT), str(MODULES), str(M3), str(M14), str(M14 / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    receipt,
    view,
)
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    UndoPlan,
    confirm_receipt,
)
from cui.tools.check_imports import scan  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from jsonschema import Draft7Validator, RefResolver

CONTRACT_DIR = ROOT / ".trae" / "specs" / "ursl-undo-semantics" / "contract"
with (CONTRACT_DIR / "undo_receipt.schema.json").open("r", encoding="utf-8") as fh:
    UNDO_RECEIPT_SCHEMA = json.load(fh)


def _pending_plan():
    plan = compile_plan(
        intent(
            kind="cognitive",
            scope_kind="checkpoint",
            ref={"seq": 1, "root": "c1"},
            policy={"confirmation": "on_anchor"},
        ),
        view(
            checkpoints=[cp(1, "c1", covered=["file"])],
            changes=[
                change(
                    5,
                    "x5",
                    "file",
                    capability="part.update",
                    leg="artifact",
                    decision_refs=["d1"],
                    anchor_refs=["a1"],
                )
            ],
        ),
    )
    assert isinstance(plan, UndoPlan)
    return plan


def _schema_errors(payload: dict) -> list[str]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        resolver = RefResolver(
            base_uri=UNDO_RECEIPT_SCHEMA["$id"],
            referrer=UNDO_RECEIPT_SCHEMA,
            store={UNDO_RECEIPT_SCHEMA["$id"]: UNDO_RECEIPT_SCHEMA},
        )
    validator = Draft7Validator(UNDO_RECEIPT_SCHEMA, resolver=resolver)
    return [error.message for error in validator.iter_errors(payload)]


plan = _pending_plan()

partial_pending = receipt(plan, artifact_applied=("file",), status="partial")
partial_confirmed = confirm_receipt(
    partial_pending, "accept", receipt_id="rcpt-selfcheck-partial", ts="t_selfcheck"
)

preempted_pending = receipt(plan, artifact_applied=("file",), preempted=True)
preempted_confirmed = confirm_receipt(
    preempted_pending, "accept", receipt_id="rcpt-selfcheck-preempted", ts="t_selfcheck"
)

coverage_pending = receipt(plan, artifact_applied=("file",), coverage="partial")
coverage_confirmed = confirm_receipt(
    coverage_pending, "accept", receipt_id="rcpt-selfcheck-coverage", ts="t_selfcheck"
)

clean_pending = receipt(plan, artifact_applied=("file",))
clean_confirmed = confirm_receipt(
    clean_pending, "accept", receipt_id="rcpt-selfcheck-clean", ts="t_selfcheck"
)

complete_payload = receipt(
    compile_plan(
        intent(),
        view(
            checkpoints=[cp(1, "c1", covered=["msg", "file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", action_id="act1"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
            ],
        ),
    ),
    session_applied=("msg",),
    artifact_applied=("file",),
).to_dict()
complete_payload["coverage"] = "partial"
complete_partial_coverage_errors = _schema_errors(complete_payload)

observed = {
    "partial_status": {
        "pending_verdict": partial_pending.verdict,
        "pending_coverage": partial_pending.coverage,
        "confirmed_verdict": partial_confirmed.verdict,
        "confirmed_coverage": partial_confirmed.coverage,
        "schema_errors": _schema_errors(partial_confirmed.to_dict()),
    },
    "successful_preemption": {
        "pending_verdict": preempted_pending.verdict,
        "confirmed_verdict": preempted_confirmed.verdict,
        "preempted": preempted_confirmed.preempted,
        "schema_errors": _schema_errors(preempted_confirmed.to_dict()),
    },
    "coverage_partial": {
        "pending_verdict": coverage_pending.verdict,
        "confirmed_verdict": coverage_confirmed.verdict,
        "confirmed_coverage": coverage_confirmed.coverage,
        "schema_errors": _schema_errors(coverage_confirmed.to_dict()),
    },
    "clean": {
        "pending_verdict": clean_pending.verdict,
        "confirmed_verdict": clean_confirmed.verdict,
    },
    "complete_with_partial_coverage_errors": complete_partial_coverage_errors,
}

boundary = scan(str(M14 / "cui"))
self_check_ok = (
    partial_pending.verdict == "partial"
    and partial_pending.coverage == "partial"
    and partial_confirmed.verdict == "partial"
    and partial_confirmed.coverage == "partial"
    and _schema_errors(partial_confirmed.to_dict()) == []
    and preempted_pending.verdict == "partial"
    and preempted_confirmed.verdict == "complete"
    and preempted_confirmed.preempted is True
    and _schema_errors(preempted_confirmed.to_dict()) == []
    and coverage_pending.verdict == "partial"
    and coverage_confirmed.verdict == "partial"
    and coverage_confirmed.coverage == "partial"
    and _schema_errors(coverage_confirmed.to_dict()) == []
    and clean_pending.verdict == "partial"
    and clean_confirmed.verdict == "complete"
    and len(complete_partial_coverage_errors) > 0
)

report = {
    "tool": "t2r5_repair self_check.py",
    "observed_p1_1_p1_2": observed,
    "self_check_ok": self_check_ok,
    "import_boundary": {
        "ok": boundary["ok"],
        "counts": {
            key: boundary[key]
            for key in ("cycle", "adapter_to_core", "host_leak", "core_io")
        },
    },
}
report["overall"] = (
    "PASS" if report["self_check_ok"] and report["import_boundary"]["ok"] else "FAIL"
)
out = Path(__file__).with_name("self_check.json")
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
raise SystemExit(0 if report["overall"] == "PASS" else 1)
