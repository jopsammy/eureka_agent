#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL T2-R4 P0 instrument self-check (evidence only).

Proves the observation actions actually happened for the ``confirm_receipt``
fake-complete fix:

1. a cancelled pending receipt + ``confirm(accept)`` stays ``partial``;
2. the confirmed receipt projects onto ``undo_receipt.schema.json`` with 0 errors;
3. a clean pending receipt + ``confirm(accept)`` still becomes ``complete``
   (the fail-closed guard is not vacuous / over-broad);
4. a verify-failed pending receipt keeps its ``verify_all`` residual and stays
   ``partial`` after ``confirm(accept)``.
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

cancelled_pending = receipt(
    plan,
    artifact_applied=("file",),
    status="partial",
    cancelled=True,
    coverage="partial",
)
cancelled_confirmed = confirm_receipt(
    cancelled_pending, "accept", receipt_id="rcpt-selfcheck-cancel", ts="t_selfcheck"
)
cancelled_projection = cancelled_confirmed.to_dict()
cancelled_schema_errors = _schema_errors(cancelled_projection)

clean_pending = receipt(plan, artifact_applied=("file",))
clean_confirmed = confirm_receipt(
    clean_pending, "accept", receipt_id="rcpt-selfcheck-clean", ts="t_selfcheck"
)

verify_pending = receipt(plan, artifact_applied=("file",), verify_passed=False)
verify_confirmed = confirm_receipt(
    verify_pending, "accept", receipt_id="rcpt-selfcheck-verify", ts="t_selfcheck"
)

observed = {
    "cancelled_pending_verdict": cancelled_pending.verdict,
    "cancelled_confirmed": {
        "verdict": cancelled_confirmed.verdict,
        "cancelled": cancelled_confirmed.cancelled,
        "status": cancelled_confirmed.status,
        "schema_errors": cancelled_schema_errors,
    },
    "clean_confirmed": {
        "verdict": clean_confirmed.verdict,
        "cancelled": clean_confirmed.cancelled,
    },
    "verify_confirmed": {
        "verdict": verify_confirmed.verdict,
        "verify_all_residuals": [
            item.ref for item in verify_confirmed.residuals if item.ref == "verify_all"
        ],
    },
}

boundary = scan(str(M14 / "cui"))
self_check_ok = (
    cancelled_pending.verdict == "partial"
    and cancelled_confirmed.verdict == "partial"
    and cancelled_confirmed.cancelled is True
    and cancelled_confirmed.status == "confirmed"
    and cancelled_schema_errors == []
    and clean_pending.verdict == "partial"
    and clean_confirmed.verdict == "complete"
    and verify_pending.verdict == "partial"
    and verify_confirmed.verdict == "partial"
    and any(item.ref == "verify_all" for item in verify_confirmed.residuals)
)

report = {
    "tool": "t2r4_repair self_check.py",
    "observed_confirm_fake_complete": observed,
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
