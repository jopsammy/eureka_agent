# -*- coding: utf-8 -*-
"""URSL P2a-1 · DTO 投影 vs P4.1 契约模板（U2 兼容性）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_contract.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import json
import os
import sys
import unittest
import warnings

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from _undo_semantics_test_support import change, compile_plan, cp, intent, receipt, view  # noqa: E402
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    Residual,
    RestoreIntent,
    RestoreReceipt,
    UndoIntent,
    UndoPlan,
    confirm_receipt,
)

RED = os.environ.get("URSL_RED") == "1"
CONTRACT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(_MODULE_ROOT)),
    ".trae",
    "specs",
    "ursl-undo-semantics",
    "contract",
)


def _load_schemas():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        from jsonschema import Draft7Validator, RefResolver

    schemas = {}
    for name in (
        "undo_intent",
        "undo_plan",
        "undo_receipt",
        "restore_intent",
        "restore_receipt",
        "residual",
    ):
        with open(os.path.join(CONTRACT_DIR, f"{name}.schema.json"), "r", encoding="utf-8") as handle:
            schemas[name] = json.load(handle)
    store = {schema["$id"]: schema for schema in schemas.values()}
    return schemas, store, Draft7Validator, RefResolver


def _payloads():
    intent_obj = intent()
    plan = compile_plan(
        intent_obj,
        view(
            checkpoints=[cp(1, "c1", covered=["msg"])],
            changes=[
                change(
                    5,
                    "x5",
                    "msg",
                    capability="part.update",
                    action_id="act1",
                    post_image="sha256:after",
                )
            ],
        ),
    )
    assert isinstance(plan, UndoPlan)
    receipt_obj = receipt(plan, session_applied=("msg",))
    residual = Residual(
        kind="EXT",
        disposition="OUT_OF_SCOPE",
        ref="api",
        description="already sent",
        compensable=False,
    )
    restore_intent = RestoreIntent(
        v="eureka.restore.intent/1",
        request_id="r1",
        actor="system",
        checkpoint_ref={"root": "c1", "seq": 1},
        policy={"allow_partial": False, "max_latency_ms": 1000},
    )
    restore_receipt = RestoreReceipt(
        v="eureka.restore.receipt/1",
        request_id="r1",
        checkpoint_ref={"root": "c1", "seq": 1},
        applied=("msg",),
        conflict=(),
        coverage="complete",
        status="applied",
        ts="2026-11-05T00:00:01+00:00",
        skipped=({"path": "other.txt", "reason": "no_delta"},),
    )
    return {
        "undo_intent": intent_obj.to_dict(),
        "undo_plan": plan.to_dict(),
        "undo_receipt": receipt_obj.to_dict(),
        "residual": residual.to_dict(),
        "restore_intent": restore_intent.to_dict(),
        "restore_receipt": restore_receipt.to_dict(),
    }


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


def _confirmed_cancelled_receipt():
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
    pending = receipt(
        plan,
        artifact_applied=("file",),
        status="partial",
        cancelled=True,
        coverage="partial",
    )
    return confirm_receipt(
        pending, "accept", receipt_id="rcpt_confirm_cancelled_p0", ts="t_confirm"
    )


class TestContractProjection(unittest.TestCase):
    def test_all_dto_projections_validate_against_p4_1_schemas(self):
        schemas, store, Validator, Resolver = _load_schemas()
        for name, payload in _payloads().items():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                resolver = Resolver(
                    base_uri=schemas[name]["$id"],
                    referrer=schemas[name],
                    store=store,
                )
            errors = sorted(Validator(schemas[name], resolver=resolver).iter_errors(payload))
            self.assertEqual(
                errors,
                [],
                msg=f"{name} 不符合 P4.1 契约：{[e.message for e in errors[:3]]}",
            )

    def test_confirmed_cancelled_receipt_projects_without_schema_errors(self):
        schemas, store, Validator, Resolver = _load_schemas()
        confirmed = _confirmed_cancelled_receipt()
        payload = confirmed.to_dict()
        self.assertEqual(payload["verdict"], "partial")
        self.assertTrue(payload["cancelled"])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_receipt"]["$id"],
                referrer=schemas["undo_receipt"],
                store=store,
            )
        errors = sorted(
            Validator(schemas["undo_receipt"], resolver=resolver).iter_errors(payload)
        )
        self.assertEqual(
            errors,
            [],
            msg=(
                "confirm(accept) on a cancelled pending receipt must project "
                f"without schema errors: {[e.message for e in errors[:3]]}"
            ),
        )

    def test_confirmed_preempted_receipt_projects_complete_without_schema_errors(self):
        schemas, store, Validator, Resolver = _load_schemas()
        plan = _pending_plan()
        pending = receipt(plan, artifact_applied=("file",), preempted=True)
        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_preempted_p1", ts="t_confirm"
        )
        payload = confirmed.to_dict()
        self.assertEqual(payload["verdict"], "complete")
        self.assertTrue(payload["preempted"])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_receipt"]["$id"],
                referrer=schemas["undo_receipt"],
                store=store,
            )
        errors = sorted(
            Validator(schemas["undo_receipt"], resolver=resolver).iter_errors(payload)
        )
        self.assertEqual(
            errors,
            [],
            msg=(
                "preempted is an audit attribute, not partial evidence; a "
                "successful preemption + accept must project complete: "
                f"{[e.message for e in errors[:3]]}"
            ),
        )

    def test_confirmed_partial_status_receipt_projects_without_schema_errors(self):
        schemas, store, Validator, Resolver = _load_schemas()
        plan = _pending_plan()
        pending = receipt(plan, artifact_applied=("file",), status="partial")
        self.assertEqual(pending.coverage, "partial")
        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_partial_status_p1", ts="t_confirm"
        )
        payload = confirmed.to_dict()
        self.assertEqual(payload["verdict"], "partial")
        self.assertEqual(payload["coverage"], "partial")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_receipt"]["$id"],
                referrer=schemas["undo_receipt"],
                store=store,
            )
        errors = sorted(
            Validator(schemas["undo_receipt"], resolver=resolver).iter_errors(payload)
        )
        self.assertEqual(
            errors,
            [],
            msg=(
                "status=partial without cancelled must persist coverage=partial "
                f"and project without schema errors: {[e.message for e in errors[:3]]}"
            ),
        )

    def test_confirmed_coverage_partial_receipt_projects_without_schema_errors(self):
        schemas, store, Validator, Resolver = _load_schemas()
        plan = _pending_plan()
        pending = receipt(plan, artifact_applied=("file",), coverage="partial")
        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_coverage_p1", ts="t_confirm"
        )
        payload = confirmed.to_dict()
        self.assertEqual(payload["verdict"], "partial")
        self.assertEqual(payload["coverage"], "partial")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_receipt"]["$id"],
                referrer=schemas["undo_receipt"],
                store=store,
            )
        errors = sorted(
            Validator(schemas["undo_receipt"], resolver=resolver).iter_errors(payload)
        )
        self.assertEqual(
            errors,
            [],
            msg=(
                "coverage=partial is partial evidence; the partial branch must "
                f"accept it: {[e.message for e in errors[:3]]}"
            ),
        )

    def test_complete_with_partial_coverage_is_rejected_by_schema(self):
        schemas, store, Validator, Resolver = _load_schemas()
        payload = _payloads()["undo_receipt"]
        payload["coverage"] = "partial"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_receipt"]["$id"],
                referrer=schemas["undo_receipt"],
                store=store,
            )
        errors = list(
            Validator(schemas["undo_receipt"], resolver=resolver).iter_errors(payload)
        )
        self.assertGreater(
            len(errors),
            0,
            "complete verdict must not carry coverage=partial",
        )

    def test_intent_rejects_unknown_fields(self):
        payload = intent().to_dict()
        payload["refs"] = {"anchor_refs": ["a1"]}
        with self.assertRaises(ValueError):
            UndoIntent.from_mapping(payload)


class TestRedFirst(unittest.TestCase):
    def test_red_first_unknown_field_must_be_rejected(self):
        if not RED:
            self.skipTest("仅红先证跑")
        payload = intent().to_dict()
        payload["refs"] = {"anchor_refs": ["a1"]}
        UndoIntent.from_mapping(payload)

    def test_red_first_contract_projection_must_accept_unknown_field(self):
        if not RED:
            self.skipTest("仅红先证跑")
        schemas, store, Validator, Resolver = _load_schemas()
        payload = _payloads()["undo_plan"]
        payload["extra"] = True
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            resolver = Resolver(
                base_uri=schemas["undo_plan"]["$id"],
                referrer=schemas["undo_plan"],
                store=store,
            )
        errors = list(Validator(schemas["undo_plan"], resolver=resolver).iter_errors(payload))
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
