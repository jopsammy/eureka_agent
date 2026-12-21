# -*- coding: utf-8 -*-
"""URSL P2b · 能力映射（redo / compact / fork / terminal / revert 双腿）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_p2b.py -q``

覆盖：
- redo：target=receipt_id、mode=branch、重复编译同键（收敛）；
- compact：重展开声明 + OBS/COST OUT_OF_SCOPE（不降级 verdict）；
- fork：abandoned（不得 delete）；
- terminal：有 tombstone 才可恢复，无 tombstone = undecidable；
- revert：session + artifact 双腿单 plan / 单 receipt，单腿失败不得伪报 complete。
"""

import dataclasses
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _path in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from _undo_semantics_test_support import (  # noqa: E402
    assert_blocked,
    change,
    compile_plan,
    cp,
    intent,
    receipt,
    view,
)
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    RECOVERY_PLAN_VERSION,
    IntentError,
    RecoveryPlan,
    UndoPlan,
)


def _single_checkpoint(covered, changes, **view_kwargs):
    return view(
        checkpoints=[cp(1, "c1", covered=list(covered))],
        changes=list(changes),
        **view_kwargs,
    )


class RedoSemanticsTests(unittest.TestCase):
    def test_redo_targets_receipt_and_uses_branch(self):
        view_obj = _single_checkpoint(
            ["msg"],
            [
                change(
                    5,
                    "x5",
                    "msg",
                    capability="part.update",
                    leg="session",
                    action_id="act1",
                    post_image="sha:v2",
                )
            ],
            receipts={"rcpt1": {"redo_ref": {"root": "c1", "seq": 1}}},
        )
        plan = compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.mode, "branch")
        self.assertEqual(plan.target["root"], "c1")
        self.assertEqual(plan.target["seq"], 1)
        self.assertEqual(plan.target["reason"], "redo_target")
        self.assertEqual(plan.reversible, ("msg",))

    def test_repeated_redo_converges_to_same_keys(self):
        view_obj = _single_checkpoint(
            ["msg"],
            [
                change(
                    5,
                    "x5",
                    "msg",
                    capability="part.update",
                    action_id="act1",
                )
            ],
            receipts={"rcpt1": {"redo_ref": {"root": "c1", "seq": 1}}},
        )
        first = compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)
        second = compile_plan(
            intent(kind="redo", ref="rcpt1", request_id="req_2"), view_obj
        )
        self.assertIsInstance(first, UndoPlan)
        self.assertIsInstance(second, UndoPlan)
        self.assertEqual(
            first.meta["request_intent_key"], second.meta["request_intent_key"]
        )
        self.assertEqual(first.meta["undo_key"], second.meta["undo_key"])
        req_a = first.to_execution_request(receipt_id="r1")
        req_b = second.to_execution_request(receipt_id="r2")
        self.assertEqual(req_a["request_intent_key"], req_b["request_intent_key"])
        self.assertEqual(req_a["undo_key"], req_b["undo_key"])

    def test_redo_missing_receipt_is_blocked(self):
        view_obj = _single_checkpoint(
            ["msg"], [], receipts={}
        )
        blocked = compile_plan(intent(kind="redo", ref="rcpt_missing"), view_obj)
        assert_blocked(self, blocked, "receipt_not_found")

    def test_redo_without_redo_ref_is_blocked(self):
        view_obj = _single_checkpoint(
            ["msg"], [], receipts={"rcpt1": {"redo_ref": None}}
        )
        blocked = compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)
        assert_blocked(self, blocked, "no_redo_target")

    def test_redo_rejects_non_action_scope(self):
        view_obj = _single_checkpoint(
            ["msg"], [], receipts={"rcpt1": {"redo_ref": {"root": "c1", "seq": 1}}}
        )
        with self.assertRaises(IntentError):
            compile_plan(
                intent(kind="redo", scope_kind="turn", ref="rcpt1"), view_obj
            )


class CompactSemanticsTests(unittest.TestCase):
    def _plan(self, effect="reversible"):
        view_obj = _single_checkpoint(
            ["proj"],
            [
                change(
                    5,
                    "x5",
                    "proj",
                    capability="compact",
                    leg="session",
                    effect=effect,
                    action_id="act_compact",
                    before_image="sha:raw",
                    post_image="sha:summary",
                )
            ],
        )
        return compile_plan(intent(ref="act_compact"), view_obj)

    def test_compact_declares_reexpand_and_obs_cost_out_of_scope(self):
        plan = self._plan()
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("proj",))
        kinds = {residual.kind for residual in plan.out_of_scope}
        self.assertEqual(kinds, {"OBS", "COST"})
        for residual in plan.out_of_scope:
            self.assertEqual(residual.disposition, "OUT_OF_SCOPE")
        reexpand = [
            op for op in plan.meta["session_ops"] if op["op"] == "reexpand"
        ]
        self.assertEqual(len(reexpand), 1)
        self.assertEqual(reexpand[0]["ref"], "proj")
        self.assertEqual(reexpand[0]["capability"], "compact")
        self.assertTrue(reexpand[0]["summary_superseded"])
        self.assertEqual(reexpand[0]["summary_ref"], "sha:summary")
        self.assertEqual(reexpand[0]["original_ref"], "sha:raw")
        self.assertEqual(
            plan.to_execution_request(receipt_id="r1")["session_ops"],
            list(plan.meta["session_ops"]),
        )

    def test_compact_out_of_scope_does_not_degrade_verdict(self):
        plan = self._plan()
        rc = receipt(plan, session_applied=("proj",))
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual({item.kind for item in rc.out_of_scope}, {"OBS", "COST"})
        self.assertEqual(rc.residuals, ())

    def test_compact_without_original_ref_declares_availability(self):
        view_obj = _single_checkpoint(
            ["proj"],
            [
                change(
                    5,
                    "x5",
                    "proj",
                    capability="compact",
                    leg="session",
                    action_id="act_compact",
                    post_image="sha:summary",
                )
            ],
        )
        plan = compile_plan(intent(ref="act_compact"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        reexpand = [
            op for op in plan.meta["session_ops"] if op["op"] == "reexpand"
        ][0]
        self.assertFalse(reexpand["original_ref_available"])
        self.assertNotIn("original_ref", reexpand)
        self.assertTrue(reexpand["summary_superseded"])

    def test_compact_as_irreversible_is_not_reexpanded(self):
        plan = self._plan(effect="irreversible")
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ())
        self.assertFalse(
            [op for op in plan.meta["session_ops"] if op["op"] == "reexpand"]
        )


class ForkSemanticsTests(unittest.TestCase):
    def _plan(self):
        view_obj = _single_checkpoint(
            ["child_ses"],
            [
                change(
                    5,
                    "x5",
                    "child_ses",
                    capability="fork",
                    leg="session",
                    action_id="act_fork",
                )
            ],
        )
        return compile_plan(intent(ref="act_fork"), view_obj)

    def test_fork_undo_is_abandoned(self):
        plan = self._plan()
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.mode, "branch")
        self.assertEqual(
            plan.meta["session_ops"],
            (
                {
                    "op": "abandon",
                    "ref": "child_ses",
                    "capability": "fork",
                    "leg": "session",
                },
            ),
        )
        self.assertNotIn(
            "delete", {op["op"] for op in plan.meta["session_ops"]}
        )

    def test_branch_undo_is_abandoned(self):
        view_obj = _single_checkpoint(
            ["branch_1"],
            [
                change(
                    5,
                    "x5",
                    "branch_1",
                    capability="branch",
                    leg="session",
                    action_id="act_branch",
                )
            ],
        )
        plan = compile_plan(intent(ref="act_branch"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.meta["session_ops"][0]["op"], "abandon")


class TerminalSemanticsTests(unittest.TestCase):
    def _plan(self, *, tombstone):
        view_obj = _single_checkpoint(
            ["msg_1"],
            [
                change(
                    5,
                    "x5",
                    "msg_1",
                    capability="message.delete",
                    leg="session",
                    action_id="act_del",
                    tombstone=tombstone,
                )
            ],
        )
        return compile_plan(intent(kind="terminal", ref="act_del"), view_obj)

    def test_terminal_with_tombstone_declares_restore(self):
        plan = self._plan(tombstone=True)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("msg_1",))
        self.assertEqual(plan.meta["session_ops"][0]["op"], "restore_tombstone")

    def test_terminal_without_tombstone_is_undecidable(self):
        plan = self._plan(tombstone=False)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ())
        self.assertIn("msg_1", plan.meta["undecidable"])
        rc = receipt(plan)
        self.assertEqual(rc.verdict, "undecidable")
        self.assertNotEqual(rc.verdict, "complete")

    def test_terminal_with_tombstone_and_irreversible_still_restores(self):
        view_obj = _single_checkpoint(
            ["msg_1"],
            [
                change(
                    5,
                    "x5",
                    "msg_1",
                    capability="message.delete",
                    leg="session",
                    effect="irreversible",
                    residual_kind="EXT",
                    action_id="act_del",
                    tombstone=True,
                )
            ],
        )
        plan = compile_plan(intent(kind="terminal", ref="act_del"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("msg_1",))
        self.assertEqual(plan.meta["session_ops"][0]["op"], "restore_tombstone")
        self.assertIn("EXT", {item.kind for item in plan.out_of_scope})
        rc = receipt(plan, session_applied=("msg_1",))
        self.assertEqual(rc.verdict, "complete")

    def test_terminal_no_tombstone_with_irreversible_effect_is_undecidable(self):
        view_obj = _single_checkpoint(
            ["msg_1"],
            [
                change(
                    5,
                    "x5",
                    "msg_1",
                    capability="message.delete",
                    leg="session",
                    effect="irreversible",
                    residual_kind="EXT",
                    action_id="act_del",
                    tombstone=False,
                )
            ],
        )
        plan = compile_plan(intent(kind="terminal", ref="act_del"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertIn("msg_1", plan.meta["undecidable"])
        self.assertEqual(receipt(plan).verdict, "undecidable")


class RevertDualLegTests(unittest.TestCase):
    def _plan(self):
        view_obj = _single_checkpoint(
            ["msg_1", "file_1"],
            [
                change(
                    5,
                    "x5",
                    "msg_1",
                    capability="revert",
                    leg="session",
                    action_id="act_revert",
                ),
                change(
                    6,
                    "x6",
                    "file_1",
                    capability="revert",
                    leg="artifact",
                    action_id="act_revert",
                ),
            ],
        )
        return compile_plan(intent(ref="act_revert"), view_obj)

    def test_revert_has_two_legs_in_one_plan(self):
        plan = self._plan()
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.legs["session"], ("msg_1",))
        self.assertEqual(plan.legs["artifact"], ("file_1",))
        self.assertEqual(plan.reversible, ("file_1", "msg_1"))

    def test_single_receipt_with_both_legs_ok_is_complete(self):
        plan = self._plan()
        rc = receipt(
            plan,
            session_applied=("msg_1",),
            artifact_applied=("file_1",),
        )
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(rc.legs["session"]["status"], "ok")
        self.assertEqual(rc.legs["artifact"]["status"], "ok")
        self.assertEqual(rc.receipt_id, rc.receipt_id)

    def test_one_failed_leg_is_never_fake_complete(self):
        plan = self._plan()
        rc = receipt(
            plan,
            session_applied=(),
            artifact_applied=("file_1",),
            session_status="partial",
            session_skipped=({"path": "msg_1", "reason": "session_leg_unwired"},),
        )
        self.assertEqual(rc.legs["artifact"]["status"], "ok")
        self.assertEqual(rc.legs["session"]["status"], "partial")
        self.assertEqual(rc.verdict, "partial")
        self.assertNotEqual(rc.verdict, "complete")

    def test_cross_leg_applied_is_not_complete(self):
        plan = self._plan()
        # Both objects applied, but the session object is reported under the
        # artifact leg.  Routing is wrong -> must not be complete.
        rc = receipt(
            plan,
            session_applied=(),
            artifact_applied=("file_1", "msg_1"),
        )
        self.assertIn("msg_1", {item.ref for item in rc.residuals})
        self.assertEqual(rc.verdict, "partial")
        self.assertNotEqual(rc.verdict, "complete")

    def test_cross_leg_duplicate_is_not_complete(self):
        plan = self._plan()
        rc = receipt(
            plan,
            session_applied=("msg_1",),
            artifact_applied=("file_1", "msg_1"),
        )
        self.assertEqual(rc.verdict, "partial")
        self.assertNotEqual(rc.verdict, "complete")

    def test_extra_applied_object_is_not_complete(self):
        plan = self._plan()
        rc = receipt(
            plan,
            session_applied=("msg_1", "ghost"),
            artifact_applied=("file_1",),
        )
        self.assertIn("ghost", {item.ref for item in rc.residuals})
        self.assertEqual(rc.verdict, "partial")

    def test_empty_plan_with_ghost_applied_is_not_complete(self):
        view_obj = _single_checkpoint(
            ["file_1"],
            [],
            receipts={"rcpt1": {"redo_ref": {"root": "c1", "seq": 1}}},
        )
        plan = compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ())
        rc = receipt(plan, session_applied=("ghost",))
        self.assertIn("ghost", {item.ref for item in rc.residuals})
        self.assertEqual(rc.verdict, "partial")

    def test_plan_rejects_legs_not_covering_required_objects(self):
        plan = self._plan()
        with self.assertRaises(ValueError):
            dataclasses.replace(plan, legs={"session": (), "artifact": ()})

    def test_plan_rejects_overlapping_legs(self):
        plan = self._plan()
        with self.assertRaises(ValueError):
            dataclasses.replace(
                plan,
                legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)},
            )


def _recovery_plan(**overrides):
    data = {
        "v": RECOVERY_PLAN_VERSION,
        "request_id": "rec-t2r6",
        "session_id": "s1",
        "legs": {"session": ("msg_1",), "artifact": ("file_1",)},
        "target": {"seq": 1, "root": "c1", "coverage": "complete"},
        "reversible": ("msg_1",),
        "dependencies": ("file_1",),
        "out_of_scope": (),
        "expected_post_image": {},
        "capability_id": "cap:rec",
        "mode": "in_place",
        "confirmation_required": False,
        "confirmation_scope": (),
        "recovery": {"reason": "incident", "authority": "guard", "quarantine": False},
    }
    data.update(overrides)
    return RecoveryPlan(**data)


class RecoveryPlanLegInvariantTests(unittest.TestCase):
    """T2-R6: RecoveryPlan mirrors UndoPlan leg invariants (no bypass)."""

    def test_valid_recovery_plan_covers_required_union(self):
        plan = _recovery_plan()
        self.assertEqual(plan.legs["session"], ("msg_1",))
        self.assertEqual(plan.legs["artifact"], ("file_1",))

    def test_recovery_plan_rejects_missing_leg(self):
        with self.assertRaises(ValueError):
            _recovery_plan(legs={"session": ("msg_1",), "artifact": ()})

    def test_recovery_plan_rejects_overlapping_legs(self):
        with self.assertRaises(ValueError):
            _recovery_plan(
                legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)}
            )

    def test_recovery_plan_rejects_extra_leg_object(self):
        with self.assertRaises(ValueError):
            _recovery_plan(
                legs={"session": ("msg_1", "ghost"), "artifact": ("file_1",)}
            )


if __name__ == "__main__":
    unittest.main()
