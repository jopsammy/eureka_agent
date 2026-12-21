#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL T2-R5 repair red-first (evidence only).

P1-1: ``status="partial"`` without ``cancelled`` must persist partial evidence
(``coverage=partial``) and must never confirm to ``complete``.

P1-2: ``preempted`` is an audit attribute (not partial evidence); a successful
preemption with every required object applied + ``accept`` may be ``complete``.
``coverage=partial|undecidable`` is partial evidence in apply/confirm/schema.

Each case runs a counterfactual assertion (must raise ``AssertionError``) and a
positive assertion (must pass).  ``overall`` is PASS only when both sides hold.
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

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from jsonschema import Draft7Validator, RefResolver

CONTRACT_DIR = ROOT / ".trae" / "specs" / "ursl-undo-semantics" / "contract"
with (CONTRACT_DIR / "undo_receipt.schema.json").open("r", encoding="utf-8") as fh:
    UNDO_RECEIPT_SCHEMA = json.load(fh)

cases: list[dict] = []


def judge(label: str, counterfactual, positive) -> None:
    red_ok = False
    red_error = ""
    try:
        counterfactual()
    except AssertionError:
        red_ok = True
    except Exception as exc:  # noqa: BLE001
        red_error = f"{type(exc).__name__}: {exc}"
    green_ok = False
    green_error = ""
    try:
        positive()
        green_ok = True
    except Exception as exc:  # noqa: BLE001
        green_error = f"{type(exc).__name__}: {exc}"
    cases.append(
        {
            "case": label,
            "red_expected": "AssertionError",
            "red_ok": red_ok,
            "red_error": red_error,
            "green_ok": green_ok,
            "green_error": green_error,
            "ok": red_ok and green_ok,
        }
    )


def _plan():
    plan = compile_plan(
        intent(),
        view(
            checkpoints=[cp(1, "c1", covered=["msg", "file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", action_id="act1"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
            ],
        ),
    )
    assert isinstance(plan, UndoPlan)
    return plan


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


plan = _plan()
pending_plan = _pending_plan()


def _partial_status_pending():
    return receipt(pending_plan, artifact_applied=("file",), status="partial")


def _partial_status_confirmed():
    return confirm_receipt(
        _partial_status_pending(),
        "accept",
        receipt_id="rcpt-red-partial-status",
        ts="t_red",
    )


def _preempted_pending():
    return receipt(pending_plan, artifact_applied=("file",), preempted=True)


def _preempted_confirmed():
    return confirm_receipt(
        _preempted_pending(),
        "accept",
        receipt_id="rcpt-red-preempted",
        ts="t_red",
    )


def _coverage_partial_confirmed():
    pending = receipt(pending_plan, artifact_applied=("file",), coverage="partial")
    return confirm_receipt(
        pending,
        "accept",
        receipt_id="rcpt-red-coverage-partial",
        ts="t_red",
    )


# 1. status=partial without cancelled must persist coverage=partial.
def _cf_partial_status_persists():
    assert _partial_status_pending().coverage is None


def _pf_partial_status_persists():
    assert _partial_status_pending().coverage == "partial"


judge("partial_status_persists_coverage", _cf_partial_status_persists, _pf_partial_status_persists)


# 2. status=partial without cancelled must not confirm to complete.
def _cf_partial_status_complete():
    assert _partial_status_confirmed().verdict == "complete"


def _pf_partial_status_stays_partial():
    confirmed = _partial_status_confirmed()
    assert confirmed.verdict == "partial"
    assert confirmed.coverage == "partial"


judge(
    "partial_status_without_cancelled_stays_partial",
    _cf_partial_status_complete,
    _pf_partial_status_stays_partial,
)


# 3. preempted alone is not partial evidence on apply.
def _cf_preempted_is_partial():
    rc = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
        preempted=True,
    )
    assert rc.verdict == "partial"


def _pf_preempted_is_complete():
    rc = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
        preempted=True,
    )
    assert rc.verdict == "complete"
    assert rc.preempted is True


judge("preempted_audit_not_partial_evidence", _cf_preempted_is_partial, _pf_preempted_is_complete)


# 4. successful preemption + accept -> complete.
def _cf_preempted_confirm_partial():
    assert _preempted_confirmed().verdict == "partial"


def _pf_preempted_confirm_complete():
    confirmed = _preempted_confirmed()
    assert confirmed.verdict == "complete"
    assert confirmed.preempted is True


judge(
    "successful_preemption_with_accept_is_complete",
    _cf_preempted_confirm_partial,
    _pf_preempted_confirm_complete,
)


# 5. coverage=partial + accept -> partial.
def _cf_coverage_partial_complete():
    assert _coverage_partial_confirmed().verdict == "complete"


def _pf_coverage_partial_stays_partial():
    confirmed = _coverage_partial_confirmed()
    assert confirmed.verdict == "partial"
    assert confirmed.coverage == "partial"


judge(
    "coverage_partial_with_accept_stays_partial",
    _cf_coverage_partial_complete,
    _pf_coverage_partial_stays_partial,
)


# 6. complete verdict with coverage=partial must be rejected by the schema.
def _cf_complete_with_partial_coverage_accepted():
    payload = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
    ).to_dict()
    payload["coverage"] = "partial"
    assert _schema_errors(payload) == []


def _pf_complete_with_partial_coverage_rejected():
    payload = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
    ).to_dict()
    payload["coverage"] = "partial"
    assert len(_schema_errors(payload)) > 0


judge(
    "complete_with_partial_coverage_rejected",
    _cf_complete_with_partial_coverage_accepted,
    _pf_complete_with_partial_coverage_rejected,
)


# 7. partial verdict justified only by coverage=partial must project.
def _cf_coverage_partial_projection_rejected():
    payload = _coverage_partial_confirmed().to_dict()
    assert _schema_errors(payload) != []


def _pf_coverage_partial_projection_clean():
    payload = _coverage_partial_confirmed().to_dict()
    assert _schema_errors(payload) == []


judge(
    "coverage_partial_partial_receipt_projects",
    _cf_coverage_partial_projection_rejected,
    _pf_coverage_partial_projection_clean,
)


report = {
    "tool": "t2r5_repair red_first.py",
    "cases": cases,
    "overall": "PASS" if all(case["ok"] for case in cases) else "FAIL",
}
out = Path(__file__).with_name("red_first.json")
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
raise SystemExit(0 if report["overall"] == "PASS" else 1)
