# -*- coding: utf-8 -*-
"""URSL P2a-1 · 收据 verdict 真值表 / 双腿聚合 / 幂等副本测试。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_receipt.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    receipt,
    view,
)
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    Disposition,
    ReceiptError,
    Residual,
    UndoIntent,
    UndoPlan,
    build_noop_receipt,
    confirm_receipt,
)

RED = os.environ.get("URSL_RED") == "1"


def _plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["msg", "file"])],
        changes=[
            change(5, "x5", "msg", capability="part.update", action_id="act1"),
            change(
                7,
                "x7",
                "file",
                capability="part.update",
                leg="artifact",
                action_id="act1",
            ),
        ],
    )
    plan = compile_plan(intent(), view_obj)
    assert isinstance(plan, UndoPlan)
    return plan


def _residual(disposition: str, kind: str = "EXT", ref: str = "api") -> Residual:
    return Residual(
        kind=kind,
        disposition=disposition,
        ref=ref,
        description="test residual",
        compensable=False,
    )


class TestVerdictTruthTable(unittest.TestCase):
    def test_complete(self):
        rc = receipt(_plan(), session_applied=("msg",), artifact_applied=("file",))
        self.assertEqual(rc.verdict, "complete")

    def test_conflict_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            session_conflict=({"path": "msg", "reason": "post_image_mismatch"},),
        )
        self.assertEqual(rc.verdict, "partial")

    def test_skipped_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            session_skipped=({"path": "msg", "reason": "no_delta"},),
        )
        self.assertEqual(rc.verdict, "partial")

    def test_all_skipped_is_never_complete(self):
        rc = receipt(
            _plan(),
            session_skipped=({"path": "msg", "reason": "no_delta"},),
            artifact_skipped=({"path": "file", "reason": "no_delta"},),
        )
        self.assertEqual(rc.verdict, "partial")

    def test_in_scope_residual_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            residuals=(_residual(Disposition.IN_SCOPE_UNRESOLVED.value, "COG"),),
        )
        self.assertEqual(rc.verdict, "partial")

    def test_verify_failure_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            verify_passed=False,
        )
        self.assertEqual(rc.verdict, "partial")

    def test_target_partial_degrades_to_partial(self):
        view_obj = view(
            checkpoints=[cp(12, "c12", coverage="partial", covered=[])],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 12, "root": "c12"}),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["coverage"], "partial")
        rc = receipt(plan)
        self.assertEqual(rc.verdict, "partial")

    def test_failed_leg_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            artifact_status="failed",
        )
        self.assertEqual(rc.verdict, "partial")
        self.assertEqual(rc.legs["artifact"]["status"], "failed")

    def test_confirmation_pending_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            cognitive={"confirmation": "pending"},
        )
        self.assertEqual(rc.verdict, "partial")

    def test_confirmation_rejected_degrades_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            cognitive={"confirmation": "rejected"},
        )
        self.assertEqual(rc.verdict, "partial")

    def test_undecidable_priority_over_partial(self):
        rc = receipt(
            _plan(),
            session_conflict=({"path": "msg", "reason": "post_image_mismatch"},),
            undecidable=("msg",),
        )
        self.assertEqual(rc.verdict, "undecidable")

    def test_out_of_scope_does_not_downgrade(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            out_of_scope=(_residual(Disposition.OUT_OF_SCOPE.value, "EXT"),),
        )
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(len(rc.out_of_scope), 1)
        self.assertEqual(rc.residuals, ())


class TestLegAggregation(unittest.TestCase):
    def test_applied_is_union_of_legs(self):
        rc = receipt(_plan(), session_applied=("msg",), artifact_applied=("file",))
        self.assertEqual(set(rc.applied), {"msg", "file"})
        self.assertEqual(rc.legs["session"]["applied"], ["msg"])
        self.assertEqual(rc.legs["artifact"]["applied"], ["file"])

    def test_conflict_and_skipped_are_unions(self):
        rc = receipt(
            _plan(),
            session_conflict=({"path": "msg"},),
            artifact_conflict=({"path": "file"},),
            session_skipped=({"path": "msg2"},),
            artifact_skipped=({"path": "file2"},),
        )
        self.assertEqual(len(rc.conflict), 2)
        self.assertEqual(len(rc.skipped), 2)
        self.assertIn("artifact", rc.legs)

    def test_single_leg_failure_is_not_reported_as_other_leg_success(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            session_status="ok",
            artifact_status="failed",
        )
        self.assertEqual(rc.legs["session"]["status"], "ok")
        self.assertEqual(rc.legs["artifact"]["status"], "failed")
        self.assertNotEqual(rc.verdict, "complete")


class TestSeparationAndValidation(unittest.TestCase):
    def test_out_of_scope_in_residuals_is_rejected(self):
        with self.assertRaises(ReceiptError):
            receipt(
                _plan(),
                residuals=(_residual(Disposition.OUT_OF_SCOPE.value),),
            )

    def test_in_scope_in_out_of_scope_is_rejected(self):
        with self.assertRaises(ReceiptError):
            receipt(
                _plan(),
                out_of_scope=(_residual(Disposition.IN_SCOPE_UNRESOLVED.value),),
            )

    def test_audit_out_of_scope_is_design_not_failure(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            out_of_scope=(_residual(Disposition.OUT_OF_SCOPE.value, "AUDIT"),),
        )
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(rc.out_of_scope[0].kind, "AUDIT")

    def test_blocked_outcome_is_not_a_receipt(self):
        blocked = compile_plan(
            intent(ref="missing"),
            view(
                checkpoints=[cp(1, "c1", covered=["msg"])],
                changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
            ),
        )
        self.assertIsInstance(blocked, BlockedOutcome)
        self.assertFalse(hasattr(blocked, "verdict"))


class TestIdempotencyAndConfirmation(unittest.TestCase):
    def _pending_plan(self):
        view_obj = view(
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
        )
        plan = compile_plan(
            intent(
                kind="cognitive",
                scope_kind="checkpoint",
                ref={"seq": 1, "root": "c1"},
                policy={"confirmation": "on_anchor"},
            ),
            view_obj,
        )
        assert isinstance(plan, UndoPlan)
        return plan

    def test_noop_returns_copy_with_new_identity(self):
        original = receipt(_plan(), session_applied=("msg",), artifact_applied=("file",))
        noop = build_noop_receipt(
            original,
            request_id="req_2",
            receipt_id="rcpt_noop_1",
            ts="2026-11-05T00:00:02+00:00",
        )
        self.assertEqual(noop.status, "noop")
        self.assertEqual(noop.receipt_id, "rcpt_noop_1")
        self.assertEqual(noop.request_id, "req_2")
        self.assertEqual(noop.original_receipt_id, original.receipt_id)
        self.assertEqual(noop.ts, "2026-11-05T00:00:02+00:00")
        self.assertEqual(noop.undo_key, original.undo_key)
        self.assertEqual(noop.applied, original.applied)
        self.assertEqual(noop.verdict, original.verdict)

    def test_noop_of_noop_keeps_first_applied_receipt(self):
        first = receipt(_plan(), session_applied=("msg",), artifact_applied=("file",))
        second = build_noop_receipt(
            first, request_id="req_2", receipt_id="rcpt_noop_2", ts="t2"
        )
        third = build_noop_receipt(
            second, request_id="req_3", receipt_id="rcpt_noop_3", ts="t3"
        )
        self.assertEqual(third.original_receipt_id, first.receipt_id)

    def test_confirm_accept_produces_new_confirmed_receipt(self):
        pending_plan = self._pending_plan()
        pending = receipt(pending_plan, artifact_applied=("file",))
        self.assertEqual(pending.verdict, "partial")
        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_1", ts="t_confirm"
        )
        self.assertEqual(confirmed.status, "confirmed")
        self.assertEqual(confirmed.confirmation_of, pending.receipt_id)
        self.assertEqual(confirmed.original_receipt_id, pending.receipt_id)
        self.assertEqual(confirmed.cognitive["confirmation"], "confirmed")
        self.assertEqual(confirmed.verdict, "complete")
        self.assertEqual(pending.cognitive["confirmation"], "pending")

    def test_confirm_accept_cannot_flip_cancelled_pending_to_complete(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            artifact_applied=("file",),
            status="partial",
            cancelled=True,
            coverage="partial",
        )
        self.assertEqual(pending.verdict, "partial")
        self.assertTrue(pending.cancelled)

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_cancelled", ts="t_confirm"
        )

        self.assertEqual(confirmed.status, "confirmed")
        self.assertEqual(confirmed.cognitive["confirmation"], "confirmed")
        self.assertEqual(confirmed.verdict, "partial")
        self.assertTrue(confirmed.cancelled)
        self.assertEqual(confirmed.coverage, "partial")

    def test_confirm_accept_keeps_undecidable_priority_over_cancellation(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            status="partial",
            cancelled=True,
            undecidable=("file",),
        )

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_undecidable", ts="t_confirm"
        )

        self.assertEqual(confirmed.verdict, "undecidable")

    def test_confirm_accept_cannot_flip_verify_failure_to_complete(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            artifact_applied=("file",),
            verify_passed=False,
        )
        self.assertEqual(pending.verdict, "partial")
        self.assertTrue(
            any(item.ref == "verify_all" for item in pending.residuals),
            "verify failure must be persisted as an in-scope residual",
        )

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_verify", ts="t_confirm"
        )

        self.assertEqual(confirmed.verdict, "partial")
        self.assertTrue(any(item.ref == "verify_all" for item in confirmed.residuals))

    def test_confirm_reject_is_partial(self):
        pending_plan = self._pending_plan()
        pending = receipt(pending_plan, artifact_applied=("file",))
        rejected = confirm_receipt(
            pending, "reject", receipt_id="rcpt_confirm_2", ts="t_confirm"
        )
        self.assertEqual(rejected.status, "confirmed")
        self.assertEqual(rejected.cognitive["confirmation"], "rejected")
        self.assertEqual(rejected.verdict, "partial")

    def test_confirm_requires_pending(self):
        done = receipt(_plan(), session_applied=("msg",), artifact_applied=("file",))
        with self.assertRaises(ReceiptError):
            confirm_receipt(done, "accept", ts="t")

    def test_capability_key_is_carried(self):
        plan = _plan()
        rc = receipt(plan, session_applied=("msg",), artifact_applied=("file",))
        self.assertEqual(rc.capability_key, plan.meta["capability_key"])
        self.assertEqual(rc.capability_id, plan.capability_id)


class TestCancellationReceipts(unittest.TestCase):
    """F38 cancel/preempt returns execution status=partial; receipts must stay honest."""

    def test_partial_execution_status_is_accepted_and_not_complete(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            status="partial",
            cancelled=True,
            coverage="partial",
        )
        self.assertEqual(rc.status, "applied")
        self.assertTrue(rc.cancelled)
        self.assertEqual(rc.coverage, "partial")
        self.assertEqual(rc.verdict, "partial")

    def test_cancelled_before_any_path_is_partial_with_no_fake_complete(self):
        rc = receipt(_plan(), status="partial", cancelled=True, coverage="partial")
        self.assertEqual(rc.verdict, "partial")
        self.assertEqual(rc.applied, ())
        self.assertTrue(rc.residuals)

    def test_preempted_flag_is_carried(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            status="partial",
            cancelled=True,
            preempted=True,
        )
        self.assertTrue(rc.preempted)
        self.assertEqual(rc.verdict, "partial")

    def test_cancelled_with_undecidable_keeps_undecidable_priority(self):
        rc = receipt(
            _plan(),
            status="partial",
            cancelled=True,
            undecidable=("msg",),
        )
        self.assertEqual(rc.verdict, "undecidable")


class TestT2R5PartialEvidence(unittest.TestCase):
    """P1-1 / P1-2: partial status persists evidence; preempted is audit-only."""

    def _pending_plan(self):
        view_obj = view(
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
        )
        plan = compile_plan(
            intent(
                kind="cognitive",
                scope_kind="checkpoint",
                ref={"seq": 1, "root": "c1"},
                policy={"confirmation": "on_anchor"},
            ),
            view_obj,
        )
        assert isinstance(plan, UndoPlan)
        return plan

    def test_partial_status_without_cancelled_cannot_confirm_complete(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            artifact_applied=("file",),
            status="partial",
        )
        self.assertEqual(pending.verdict, "partial")
        self.assertFalse(pending.cancelled)
        self.assertEqual(
            pending.coverage,
            "partial",
            "status=partial must persist a partial-evidence coverage",
        )

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_partial_status", ts="t_confirm"
        )

        self.assertEqual(confirmed.status, "confirmed")
        self.assertEqual(confirmed.cognitive["confirmation"], "confirmed")
        self.assertEqual(confirmed.verdict, "partial")
        self.assertEqual(confirmed.coverage, "partial")

    def test_partial_status_with_complete_coverage_is_normalized_to_partial(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            status="partial",
            coverage="complete",
        )
        self.assertEqual(rc.verdict, "partial")
        self.assertEqual(rc.coverage, "partial")

    def test_successful_preemption_with_accept_is_complete(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            artifact_applied=("file",),
            preempted=True,
        )
        self.assertEqual(pending.verdict, "partial")
        self.assertTrue(pending.preempted)

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_preempted", ts="t_confirm"
        )

        self.assertEqual(confirmed.verdict, "complete")
        self.assertTrue(confirmed.preempted)

    def test_preempted_success_without_confirmation_is_complete(self):
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            preempted=True,
        )
        self.assertEqual(rc.verdict, "complete")
        self.assertTrue(rc.preempted)

    def test_coverage_partial_with_accept_stays_partial(self):
        pending_plan = self._pending_plan()
        pending = receipt(
            pending_plan,
            artifact_applied=("file",),
            coverage="partial",
        )
        self.assertEqual(pending.verdict, "partial")

        confirmed = confirm_receipt(
            pending, "accept", receipt_id="rcpt_confirm_coverage_partial", ts="t_confirm"
        )

        self.assertEqual(confirmed.verdict, "partial")
        self.assertEqual(confirmed.coverage, "partial")


class TestNestedClosedObjects(unittest.TestCase):
    def test_unknown_scope_field_is_rejected(self):
        from _undo_semantics_test_support import intent

        raw = intent().to_dict()
        raw["scope"]["extra"] = True
        with self.assertRaises(ValueError):
            UndoIntent.from_mapping(raw)

    def test_unknown_policy_field_is_rejected(self):
        from _undo_semantics_test_support import intent

        raw = intent().to_dict()
        raw["policy"]["unknown_policy_key"] = 1
        with self.assertRaises(ValueError):
            UndoIntent.from_mapping(raw)


class TestRedFirst(unittest.TestCase):
    def test_red_first_all_skipped_must_not_be_complete(self):
        if not RED:
            self.skipTest("仅红先证跑")
        rc = receipt(
            _plan(),
            session_skipped=({"path": "msg", "reason": "no_delta"},),
            artifact_skipped=({"path": "file", "reason": "no_delta"},),
        )
        self.assertEqual(rc.verdict, "complete")

    def test_red_first_out_of_scope_must_not_be_partial(self):
        if not RED:
            self.skipTest("仅红先证跑")
        rc = receipt(
            _plan(),
            session_applied=("msg",),
            artifact_applied=("file",),
            out_of_scope=(_residual(Disposition.OUT_OF_SCOPE.value, "EXT"),),
        )
        self.assertEqual(rc.verdict, "partial")


if __name__ == "__main__":
    unittest.main()
