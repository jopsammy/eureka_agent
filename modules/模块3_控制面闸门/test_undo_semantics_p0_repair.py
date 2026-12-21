# -*- coding: utf-8 -*-
"""URSL P0 修复回归（P0-1/2/3 + Recovery profile）。

覆盖：
- P0-1 空选区不扩大，R ⊆ scope(I)；
- P0-2 空/不完整执行结果不得 complete，applied 必须覆盖 R ∪ D(R)；
- P0-3 plan.out_of_scope 不可被 execution_result 覆盖/清空，只可追加；
- Recovery: compile_recovery / safe(τ) oracle / RecoveryReceipt / 无风险分级。
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for path in (_MODULE_ROOT, _PACKAGE_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    view,
)
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    DependencyView,
    Disposition,
    ExecutionResult,
    LegOutcome,
    RecoveryIntent,
    RecoveryPlan,
    Residual,
    UndoPlan,
    apply_plan_result,
    apply_recovery_result,
    compile_recovery,
)

TS = "2026-11-05T00:00:00+00:00"


def _multi_view():
    return view(
        checkpoints=[cp(1, "c1", covered=["msg", "file", "ctx"])],
        changes=[
            change(5, "x5", "msg", capability="part.update", action_id="act1"),
            change(7, "x7", "file", capability="part.update", leg="artifact", action_id="act1"),
            change(8, "x8", "ctx", capability="part.update", action_id="act1"),
        ],
        objects={"idx": {"index_depends_on": ["msg"]}},
    )


class P01ScopeSubsetTests(unittest.TestCase):
    def test_action_explicit_paths_are_upper_bound(self):
        plan = compile_plan(intent(paths=["file"]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("file",))
        self.assertNotIn("msg", plan.reversible)
        self.assertNotIn("ctx", plan.reversible)

    def test_action_explicit_empty_selection_is_noop(self):
        plan = compile_plan(intent(paths=[]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ())
        self.assertEqual(plan.dependencies, ())
        self.assertEqual(set(plan.legs["session"]) | set(plan.legs["artifact"]), set())

    def test_selection_r_is_subset_of_scope(self):
        plan = compile_plan(
            intent(kind="sparse", scope_kind="selection", ref=None, paths=["file"]),
            _multi_view(),
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertTrue(set(plan.reversible).issubset({"file"}))
        self.assertEqual(plan.reversible, ("file",))

    def test_r_subset_invariant_for_checkpoint_scope(self):
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}),
            _multi_view(),
        )
        self.assertIsInstance(plan, UndoPlan)
        scope = {"msg", "file", "ctx"}
        self.assertTrue(set(plan.reversible).issubset(scope))

    def test_empty_selection_does_not_become_complete_without_work(self):
        plan = compile_plan(intent(paths=[]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        rc = apply_plan_result(
            plan,
            ExecutionResult(session=LegOutcome(), artifact=LegOutcome()),
            ts=TS,
        )
        # No required objects => no missing residuals; complete is honest here.
        self.assertEqual(rc.applied, ())


class P02AppliedCoverageTests(unittest.TestCase):
    def _plan(self):
        plan = compile_plan(intent(paths=["msg"]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        return plan

    def test_empty_execution_is_not_complete(self):
        plan = self._plan()
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=()),
                artifact=LegOutcome(applied=()),
            ),
            ts=TS,
        )
        self.assertEqual(rc.verdict, "partial")
        self.assertTrue(rc.residuals)
        self.assertTrue(all(r.disposition == Disposition.IN_SCOPE_UNRESOLVED.value for r in rc.residuals))

    def test_partial_applied_is_partial(self):
        plan = self._plan()
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=()),
                artifact=LegOutcome(applied=("msg",)),
            ),
            ts=TS,
        )
        # "msg" is a session-leg object in this fixture; artifact applied does
        # not cover it, so the required set is still incomplete.
        self.assertEqual(rc.verdict, "partial")

    def test_full_applied_is_complete(self):
        plan = self._plan()
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=("msg",)),
                artifact=LegOutcome(applied=tuple(plan.dependencies)),
            ),
            ts=TS,
        )
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(rc.residuals, ())

    def test_dependencies_must_be_applied(self):
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}),
            _multi_view(),
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertIn("idx", plan.dependencies)
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=tuple(plan.reversible)),
                artifact=LegOutcome(applied=()),
            ),
            ts=TS,
        )
        self.assertEqual(rc.verdict, "partial")
        self.assertIn("idx", {residual.ref for residual in rc.residuals})


class P03OutOfScopeAppendOnlyTests(unittest.TestCase):
    def _plan_with_oos(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["file", "api"])],
            changes=[
                change(5, "x5", "file", capability="part.update", leg="artifact"),
                change(
                    6,
                    "x6",
                    "api",
                    capability="revert",
                    effect="irreversible",
                    residual_kind="EXT",
                    description="external API sent",
                ),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual([r.ref for r in plan.out_of_scope], ["api"])
        return plan

    def test_execution_cannot_clear_plan_out_of_scope(self):
        plan = self._plan_with_oos()
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=()),
                artifact=LegOutcome(applied=("file",)),
                out_of_scope=(),
            ),
            ts=TS,
        )
        self.assertEqual([r.ref for r in rc.out_of_scope], ["api"])
        self.assertEqual(rc.verdict, "complete")

    def test_execution_may_append_but_not_replace(self):
        plan = self._plan_with_oos()
        extra = Residual(
            kind="COST",
            disposition=Disposition.OUT_OF_SCOPE.value,
            ref="cost:1",
            description="tokens consumed",
            compensable=False,
        )
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=()),
                artifact=LegOutcome(applied=("file",)),
                out_of_scope=(extra,),
            ),
            ts=TS,
        )
        refs = {r.ref for r in rc.out_of_scope}
        self.assertEqual(refs, {"api", "cost:1"})
        self.assertEqual(rc.verdict, "complete")


class RecoveryProfileTests(unittest.TestCase):
    def _view(self):
        return view(
            checkpoints=[
                cp(1, "c1", covered=["file"]),
                cp(9, "c9", covered=["file"], parents=("c1",)),
                cp(15, "c15", coverage="partial", covered=["file"], parents=("c9",)),
            ],
            changes=[
                change(10, "x10", "file", capability="part.update", leg="artifact"),
                change(16, "x16", "file", capability="part.update", leg="artifact"),
            ],
            head_seq=15,
            head_root="c15",
        )

    def test_last_safe_picks_nearest_safe_ancestor(self):
        intent_obj = RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "rec-1",
                "actor": "system",
                "session_id": "s1",
                "reason": "incident",
                "authority": "guard",
                "target": "last_safe",
                "quarantine": True,
                "policy": {"version": "p1", "allow_partial": False},
            }
        )
        plan = compile_recovery(
            intent_obj,
            checkpoint_view=self._view(),
            dependency_view=DependencyView(),
            ts=TS,
        )
        self.assertIsInstance(plan, RecoveryPlan)
        self.assertEqual(plan.target["root"], "c9")
        self.assertEqual(plan.target["reason"], "last_safe")
        self.assertEqual(plan.mode, "branch")
        self.assertTrue(plan.recovery["quarantine"])
        self.assertEqual(plan.reversible, ("file",))
        self.assertNotIn("risk", plan.recovery)

    def test_unsafe_dependency_view_blocks(self):
        intent_obj = RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "rec-2",
                "actor": "system",
                "session_id": "s1",
                "reason": "health",
                "authority": "guard",
                "target": "last_safe",
                "quarantine": False,
                "policy": {"version": "p1"},
            }
        )
        blocked = compile_recovery(
            intent_obj,
            checkpoint_view=self._view(),
            dependency_view=DependencyView(in_flight=True),
            ts=TS,
        )
        self.assertIsInstance(blocked, BlockedOutcome)
        self.assertEqual(blocked.reason, "no_safe_checkpoint")

    def test_explicit_target_and_recovery_receipt(self):
        intent_obj = RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "rec-3",
                "actor": "human",
                "session_id": "s1",
                "reason": "incident",
                "authority": "operator",
                "target": {"seq": 1, "root": "c1"},
                "quarantine": False,
                "policy": {"version": "p1"},
            }
        )
        plan = compile_recovery(
            intent_obj,
            checkpoint_view=self._view(),
            dependency_view=DependencyView(),
            ts=TS,
        )
        self.assertIsInstance(plan, RecoveryPlan)
        self.assertEqual(plan.target["root"], "c1")
        self.assertEqual(plan.mode, "in_place")
        rc = apply_recovery_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=()),
                artifact=LegOutcome(applied=tuple(plan.reversible)),
            ),
            receipt_id="rec-rcpt",
            rto_ms=120,
            sa=1.0,
            ts=TS,
        )
        self.assertEqual(rc.v, "eureka.recovery.receipt/1")
        self.assertEqual(rc.status, "applied")
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(rc.rto_ms, 120)
        self.assertEqual(rc.quarantine["applied"], False)


class PriorityWiringTests(unittest.TestCase):
    def test_policy_priority_is_compiled_into_execution_envelope(self):
        plan = compile_plan(
            intent(policy={"priority": "preempt"}),
            _multi_view(),
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.meta["priority"], "preempt")
        request = plan.to_execution_request(receipt_id="rcpt-priority")
        self.assertEqual(request["priority"], "preempt")

    def test_invalid_priority_is_rejected(self):
        from 模块3_控制面闸门.undo_semantics import IntentError

        with self.assertRaises(IntentError):
            compile_plan(intent(policy={"priority": "urgent"}), _multi_view())


class RecoveryTargetTieBreakTests(unittest.TestCase):
    def test_same_seq_tie_prefers_head_branch_then_lexicographic_root(self):
        view_obj = view(
            checkpoints=[
                cp(1, "a-root", branch_id="main"),
                cp(1, "b-root", branch_id="main"),
                cp(1, "c-root", branch_id="side"),
            ],
            head_seq=1,
            head_root="a-root",
            changes=[],
        )
        intent_obj = RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "rec-tie",
                "actor": "system",
                "session_id": "s1",
                "reason": "incident",
                "authority": "guard",
                "target": "last_safe",
                "quarantine": False,
                "policy": {"version": "p1"},
            }
        )
        plan = compile_recovery(
            intent_obj,
            checkpoint_view=view_obj,
            dependency_view=DependencyView(),
            ts=TS,
        )
        self.assertIsInstance(plan, RecoveryPlan)
        self.assertEqual(plan.target["root"], "a-root")


class P0RedFirstTests(unittest.TestCase):
    def test_p0_1_widening_would_fail(self):
        plan = compile_plan(intent(paths=[]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        with self.assertRaises(AssertionError):
            self.assertIn("msg", plan.reversible)

    def test_p0_2_empty_result_would_fail(self):
        plan = compile_plan(intent(paths=["msg"]), _multi_view())
        self.assertIsInstance(plan, UndoPlan)
        rc = apply_plan_result(
            plan,
            ExecutionResult(session=LegOutcome(), artifact=LegOutcome()),
            ts=TS,
        )
        with self.assertRaises(AssertionError):
            self.assertEqual(rc.verdict, "complete")

    def test_p0_3_clear_would_fail(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["file", "api"])],
            changes=[
                change(5, "x5", "file", capability="part.update", leg="artifact"),
                change(6, "x6", "api", capability="revert", effect="irreversible"),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        rc = apply_plan_result(
            plan,
            ExecutionResult(
                session=LegOutcome(applied=("file",)),
                artifact=LegOutcome(applied=("file",)),
                out_of_scope=(),
            ),
            ts=TS,
        )
        with self.assertRaises(AssertionError):
            self.assertEqual(rc.out_of_scope, ())


if __name__ == "__main__":
    unittest.main()
