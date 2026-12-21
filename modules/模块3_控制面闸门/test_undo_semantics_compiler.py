# -*- coding: utf-8 -*-
"""URSL P2a-1 · 编译器内核测试（τ / R / D(R) / 分层 / 八场景纯逻辑）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_compiler.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import copy
import os
import sys
import unittest
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from _undo_semantics_test_support import (  # noqa: E402
    assert_blocked,
    change,
    compile_plan,
    cp,
    intent,
    receipt,
    turn,
    view,
)
import 模块3_控制面闸门.undo_semantics.compiler as compiler_module  # noqa: E402
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    CheckpointNode,
    Residual,
    RestoreIntent,
    RestoreReceipt,
    UndoPlan,
)

RED = os.environ.get("URSL_RED") == "1"


def _msg_view(**overrides):
    base = dict(
        checkpoints=[
            cp(1, "c1", covered=["msg"]),
            cp(9, "c9", covered=["msg"]),
            cp(18, "c18", covered=["msg"]),
        ],
        changes=[
            change(
                5,
                "x5",
                "msg",
                capability="part.update",
                leg="session",
                action_id="act1",
                post_image="sha:msg:v2",
                before_image="sha:msg:v1",
            )
        ],
    )
    base.update(overrides)
    return view(**base)


class TestTargetSelection(unittest.TestCase):
    def test_action_undo_selects_pre_action_checkpoint(self):
        plan = compile_plan(intent(), _msg_view())
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c1")
        self.assertEqual(plan.target["coverage"], "complete")
        self.assertEqual(plan.reversible, ("msg",))
        self.assertEqual(plan.legs["session"], ("msg",))
        self.assertEqual(plan.legs["artifact"], ())
        self.assertEqual(plan.mode, "in_place")
        self.assertEqual(plan.expected_post_image["msg"], "sha:msg:v2")

    def test_auto_prefers_latest_safe_ancestor_not_full_snapshot(self):
        view_obj = view(
            checkpoints=[
                cp(1, "c1", covered=["msg"]),
                cp(12, "c12", covered=["msg"]),
                cp(18, "c18", covered=["msg"]),
            ],
            changes=[
                change(
                    15,
                    "x15",
                    "msg",
                    capability="part.update",
                    action_id="act2",
                )
            ],
        )
        plan = compile_plan(intent(ref="act2"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c12")
        self.assertEqual(plan.target["reason"], "auto_latest_safe_ancestor")

    def test_partial_checkpoint_needs_human_allow_partial(self):
        view_obj = view(
            checkpoints=[
                cp(1, "c1", covered=["msg"]),
                cp(12, "c12", coverage="partial", covered=["msg"]),
            ],
            changes=[
                change(15, "x15", "msg", capability="part.update", action_id="act2")
            ],
        )
        agent_plan = compile_plan(intent(ref="act2", actor="agent"), view_obj)
        self.assertIsInstance(agent_plan, UndoPlan)
        self.assertEqual(agent_plan.target["root"], "c1")

        human_plan = compile_plan(
            intent(
                ref="act2",
                actor="human",
                policy={"allow_partial": True},
            ),
            view_obj,
        )
        self.assertIsInstance(human_plan, UndoPlan)
        self.assertEqual(human_plan.target["root"], "c12")
        self.assertEqual(human_plan.target["coverage"], "partial")
        self.assertEqual(human_plan.target["reason"], "partial_accepted")

    def test_dominance_required_for_auto(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=[])],
            changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
        )
        blocked = compile_plan(intent(), view_obj)
        assert_blocked(self, blocked, "no_safe_checkpoint")

    def test_explicit_checkpoint_bypasses_safe_but_requires_dominance(self):
        view_obj = view(
            head_seq=20,
            checkpoints=[
                cp(12, "c12", coverage="partial", covered=["msg"]),
            ],
            changes=[
                change(15, "x15", "msg", capability="part.update", action_id="act2")
            ],
        )
        plan = compile_plan(
            intent(kind="action", scope_kind="checkpoint", ref={"seq": 12, "root": "c12"}),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c12")
        self.assertEqual(plan.target["coverage"], "partial")

        blocked = compile_plan(
            intent(
                kind="action",
                scope_kind="checkpoint",
                ref={"seq": 12, "root": "c12"},
            ),
            view(
                checkpoints=[cp(12, "c12", coverage="partial", covered=[])],
                changes=[
                    change(15, "x15", "msg", capability="part.update", action_id="act2")
                ],
            ),
        )
        assert_blocked(self, blocked, "no_scope_dominance")

    def test_cross_branch_requires_branch_mode(self):
        view_obj = view(
            checkpoints=[
                cp(12, "side12", coverage="complete", covered=["msg"], branch_id="side")
            ],
            changes=[
                change(15, "sx15", "msg", capability="part.update", branch_id="side")
            ],
        )
        blocked = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 12, "root": "side12"}),
            view_obj,
        )
        assert_blocked(self, blocked, "cross_branch_requires_branch")

        plan = compile_plan(
            intent(
                scope_kind="checkpoint",
                ref={"seq": 12, "root": "side12"},
                policy={"mode": "branch"},
            ),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.mode, "branch")
        self.assertEqual(plan.reversible, ("msg",))

    def test_tie_break_prefers_head_branch_then_root_order(self):
        view_obj = view(
            head_root="h20",
            checkpoints=[
                cp(20, "h20", covered=["msg"], parents=("broot", "zroot")),
                cp(12, "broot", covered=["msg"], branch_id="side"),
                cp(12, "zroot", covered=["msg"], branch_id="main"),
            ],
            changes=[
                change(15, "x15", "msg", capability="part.update", action_id="act2")
            ],
        )
        plan = compile_plan(intent(ref="act2"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "zroot")

        view_lex = view(
            head_root="h20",
            checkpoints=[
                cp(20, "h20", covered=["msg"], parents=("broot", "aroot")),
                cp(12, "broot", covered=["msg"]),
                cp(12, "aroot", covered=["msg"]),
            ],
            changes=[
                change(15, "x15", "msg", capability="part.update", action_id="act2")
            ],
        )
        lex_plan = compile_plan(intent(ref="act2"), view_lex)
        self.assertIsInstance(lex_plan, UndoPlan)
        self.assertEqual(lex_plan.target["root"], "aroot")

    def test_ambiguous_target_is_defensive_but_reachable(self):
        duplicate = (
            CheckpointNode(seq=12, root="same", coverage="complete", covered=("msg",)),
            CheckpointNode(seq=12, root="same", coverage="complete", covered=("msg",)),
        )
        view_obj = view(
            changes=[
                change(15, "x15", "msg", capability="part.update", action_id="act2")
            ]
        )
        with mock.patch.object(compiler_module, "_ancestors", return_value=duplicate):
            blocked = compile_plan(intent(ref="act2"), view_obj)
        assert_blocked(self, blocked, "ambiguous_target")

    def test_no_safe_checkpoint(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", coverage="partial", covered=["msg"])],
            changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
        )
        blocked = compile_plan(intent(actor="agent"), view_obj)
        assert_blocked(self, blocked, "no_safe_checkpoint")


class TestScopeResolution(unittest.TestCase):
    def test_default_turn_uses_last_completed_turn(self):
        view_obj = view(
            checkpoints=[
                cp(1, "c1", covered=["file"]),
                cp(9, "c9", covered=["file"]),
            ],
            changes=[
                change(14, "x14", "file", capability="part.update", leg="artifact", turn_id="t2")
            ],
            turns=[turn("t1", 3, 8, 1), turn("t2", 10, 18, 9)],
            last_completed_turn="t2",
        )
        plan = compile_plan(intent(scope_kind="turn", ref=None), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c9")
        self.assertEqual(plan.reversible, ("file",))
        self.assertEqual(plan.legs["artifact"], ("file",))

    def test_no_previous_turn(self):
        blocked = compile_plan(
            intent(scope_kind="turn", ref=None),
            view(checkpoints=[cp(1, "c1", covered=["msg"])]),
        )
        assert_blocked(self, blocked, "no_previous_turn")

    def test_action_missing_target(self):
        blocked = compile_plan(intent(ref="missing"), _msg_view())
        assert_blocked(self, blocked, "no_action_target")

    def test_selection_empty_paths(self):
        blocked = compile_plan(
            intent(kind="sparse", scope_kind="selection", ref=None, paths=[]),
            _msg_view(),
        )
        assert_blocked(self, blocked, "no_selection_paths")

    def test_checkpoint_ref_malformed_static_reject(self):
        with self.assertRaises(ValueError):
            compile_plan(intent(scope_kind="checkpoint", ref="c1"), _msg_view())

    def test_selection_ref_must_be_null(self):
        with self.assertRaises(ValueError):
            compile_plan(
                intent(kind="sparse", scope_kind="selection", ref="x", paths=["msg"]),
                _msg_view(),
            )

    def test_mode_restore_static_reject(self):
        with self.assertRaises(ValueError):
            compile_plan(intent(policy={"mode": "restore"}), _msg_view())

    def test_kind_disaster_static_reject(self):
        with self.assertRaises(ValueError):
            intent(kind="disaster")

    def test_invalid_confirmation(self):
        blocked = compile_plan(
            intent(policy={"confirmation": "none"}),
            _msg_view(
                changes=[
                    change(
                        5,
                        "x5",
                        "msg",
                        capability="part.update",
                        action_id="act1",
                        anchor_refs=["a1"],
                    )
                ]
            ),
        )
        assert_blocked(self, blocked, "invalid_confirmation")

    def test_contract_refs_require_on_public(self):
        blocked = compile_plan(
            intent(policy={"confirmation": "on_anchor"}),
            _msg_view(
                changes=[
                    change(
                        5,
                        "x5",
                        "msg",
                        capability="part.update",
                        action_id="act1",
                        contract_refs=["c1"],
                    )
                ]
            ),
        )
        assert_blocked(self, blocked, "invalid_confirmation")

    def test_allow_partial_requires_human(self):
        with self.assertRaises(ValueError):
            compile_plan(
                intent(actor="agent", policy={"allow_partial": True}), _msg_view()
            )

    def test_max_latency_must_be_nonnegative_int(self):
        with self.assertRaises(ValueError):
            compile_plan(intent(policy={"max_latency_ms": -1}), _msg_view())
        with self.assertRaises(ValueError):
            compile_plan(intent(policy={"max_latency_ms": "1000"}), _msg_view())

    def test_redo_receipt_not_found(self):
        blocked = compile_plan(
            intent(kind="redo", ref="rcpt_missing"),
            _msg_view(receipts={}),
        )
        assert_blocked(self, blocked, "receipt_not_found")

    def test_redo_no_redo_target(self):
        blocked = compile_plan(
            intent(kind="redo", ref="rcpt1"),
            _msg_view(receipts={"rcpt1": {"redo_ref": None}}),
        )
        assert_blocked(self, blocked, "no_redo_target")

    def test_redo_resolves_target(self):
        view_obj = view(
            checkpoints=[cp(12, "c12", covered=["msg"])],
            changes=[],
            receipts={"rcpt1": {"redo_ref": {"root": "c12", "seq": 12}}},
        )
        plan = compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c12")
        self.assertEqual(plan.target["reason"], "redo_target")
        self.assertEqual(plan.mode, "branch")


class TestLayeringAndProperties(unittest.TestCase):
    def test_out_of_scope_and_r_are_disjoint_with_dependency_closure(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["msg", "file", "api"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", post_image="sha:msg2"),
                change(7, "x7", "file", capability="part.update", leg="artifact", post_image="sha:file2"),
                change(8, "x8", "api", capability="revert", effect="irreversible", residual_kind="EXT"),
            ],
            objects={
                "idx": {"index_depends_on": ["msg", "file"]},
            },
        )
        plan = compile_plan(
            intent(kind="sparse", scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(set(plan.reversible), {"msg", "file"})
        self.assertTrue(set(plan.reversible).isdisjoint({r.ref for r in plan.out_of_scope}))
        self.assertEqual(plan.dependencies, ("idx",))
        self.assertEqual(plan.legs["artifact"], ("file", "idx"))
        self.assertEqual(plan.expected_post_image, {"msg": "sha:msg2", "file": "sha:file2"})

    def test_r_union_d_is_monotonic_and_idempotent(self):
        base = view(
            checkpoints=[cp(1, "c1", covered=["msg", "file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
            ],
            objects={"idx": {"index_depends_on": ["msg"]}},
        )
        more = view(
            checkpoints=[cp(1, "c1", covered=["msg", "file", "ctx"])],
            changes=[
                change(5, "x5", "msg", capability="part.update"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
                change(9, "x9", "ctx", capability="part.update"),
            ],
            objects={"idx": {"index_depends_on": ["msg"]}},
        )
        first = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), base
        )
        second = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), base
        )
        expanded = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), more
        )
        self.assertIsInstance(first, UndoPlan)
        self.assertIsInstance(second, UndoPlan)
        self.assertIsInstance(expanded, UndoPlan)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.meta["request_intent_key"], second.meta["request_intent_key"])
        self.assertEqual(first.meta["undo_key"], second.meta["undo_key"])
        self.assertTrue(set(first.reversible) | set(first.dependencies))
        self.assertTrue(
            (set(first.reversible) | set(first.dependencies)).issubset(
                set(expanded.reversible) | set(expanded.dependencies)
            )
        )

    def test_terminal_without_tombstone_is_undecidable(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["del"])],
            changes=[
                change(
                    5,
                    "x5",
                    "del",
                    capability="message.delete",
                    action_id="actd",
                    tombstone=False,
                )
            ],
        )
        plan = compile_plan(intent(ref="actd"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ())
        self.assertEqual(plan.target["coverage"], "complete")
        self.assertEqual(plan.target["reason"], "evidence_gap")
        self.assertIn("del", plan.meta["undecidable"])
        rc = receipt(plan)
        self.assertEqual(rc.verdict, "undecidable")

    def test_terminal_with_tombstone_is_reversible(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["del"])],
            changes=[
                change(
                    5,
                    "x5",
                    "del",
                    capability="message.delete",
                    action_id="actd",
                    tombstone=True,
                )
            ],
        )
        plan = compile_plan(intent(ref="actd"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("del",))
        self.assertEqual(plan.target["coverage"], "complete")

    def test_explicit_undecidable_checkpoint_is_allowed_but_auto_is_not(self):
        view_obj = view(
            checkpoints=[cp(9, "c9", coverage="undecidable", covered=["msg"])],
            changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 9, "root": "c9"}), view_obj
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["coverage"], "undecidable")
        self.assertEqual(receipt(plan).verdict, "undecidable")

        auto = compile_plan(intent(), view_obj)
        assert_blocked(self, auto, "no_safe_checkpoint")

    def test_action_with_multiple_objects_includes_all(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["a", "b"])],
            changes=[
                change(5, "x5", "a", capability="part.update", action_id="act_multi"),
                change(6, "x6", "b", capability="part.update", leg="artifact", action_id="act_multi"),
            ],
        )
        plan = compile_plan(intent(ref="act_multi"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("a", "b"))
        self.assertEqual(plan.legs["session"], ("a",))
        self.assertEqual(plan.legs["artifact"], ("b",))

    def test_mixed_creative_action_defaults_to_branch(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["child", "file"])],
            changes=[
                change(5, "x5", "child", capability="fork", action_id="act_mix"),
                change(6, "x6", "file", capability="part.update", leg="artifact", action_id="act_mix"),
            ],
        )
        plan = compile_plan(intent(ref="act_mix"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.mode, "branch")

    def test_idempotency_classes_are_exposed_per_capability(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["msg", "file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", action_id="act1"),
                change(6, "x6", "file", capability="compact", leg="artifact", action_id="act1"),
            ],
        )
        plan = compile_plan(intent(ref="act1"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.meta["idempotency_classes"]["part.update"], "natural")
        self.assertEqual(plan.meta["idempotency_classes"]["compact"], "replay")
        self.assertIn("natural", plan.meta["legs_by_idempotency"])
        self.assertIn("replay", plan.meta["legs_by_idempotency"])

    def test_unknown_effect_is_undecidable(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["msg"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", effect="unknown", action_id="act1")
            ],
        )
        plan = compile_plan(intent(), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["coverage"], "complete")
        self.assertEqual(plan.target["reason"], "evidence_gap")
        self.assertEqual(receipt(plan).verdict, "undecidable")


class TestEightScenarios(unittest.TestCase):
    def test_scenario_1_mistyped_input_complete_noop(self):
        plan = compile_plan(intent(), _msg_view())
        rc = receipt(plan, session_applied=("msg",))
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(rc.out_of_scope, ())
        self.assertEqual(rc.residuals, ())

    def test_scenario_2_regret_cognitive_partial_pending(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["file", "decision:d1"])],
            changes=[
                change(
                    5,
                    "x5",
                    "file",
                    capability="part.update",
                    leg="artifact",
                    action_id="actg",
                    decision_refs=["d1"],
                    anchor_refs=["a1"],
                ),
                change(
                    6,
                    "x6",
                    "decision:d1",
                    capability="revert",
                    effect="irreversible",
                    residual_kind="COG",
                    description="已宣布的决策不可静默抹除",
                    decision_refs=["d1"],
                ),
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
        self.assertIsInstance(plan, UndoPlan)
        self.assertTrue(plan.confirmation_required)
        self.assertEqual(plan.confirmation_scope, ("a1",))
        self.assertEqual(plan.meta["cognitive"]["confirmation"], "pending")
        self.assertEqual([r.kind for r in plan.out_of_scope], ["COG"])
        rc = receipt(plan, artifact_applied=("file",))
        self.assertEqual(rc.verdict, "partial")
        self.assertEqual(rc.residuals, ())
        self.assertEqual([r.kind for r in rc.out_of_scope], ["COG"])
        self.assertEqual(rc.cognitive["superseded_decisions"], ["d1"])

    def test_scenario_3_long_task_sparse_checkpoint(self):
        view_obj = view(
            checkpoints=[
                cp(1, "c1", covered=["msg"]),
                cp(12, "c12", covered=["msg"]),
            ],
            changes=[
                change(4, "x4", "msg", capability="part.update"),
                change(8, "x8", "msg", capability="part.update"),
                change(15, "x15", "msg", capability="part.update"),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 12, "root": "c12"}), view_obj
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.target["root"], "c12")
        self.assertEqual(plan.reversible, ("msg",))

    def test_scenario_4_fork_branch_keeps_old_branch(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["child"])],
            changes=[
                change(
                    5,
                    "x5",
                    "child",
                    capability="fork",
                    leg="session",
                    action_id="actf",
                )
            ],
        )
        snapshot = copy.deepcopy(view_obj)
        plan = compile_plan(intent(ref="actf"), view_obj)
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.mode, "branch")
        self.assertEqual(plan.reversible, ("child",))
        self.assertEqual(view_obj, snapshot)

    def test_scenario_5_compact_out_of_scope_is_not_partial(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["proj", "ctx", "cost"])],
            changes=[
                change(5, "x5", "proj", capability="compact", action_id="actc"),
                change(
                    6,
                    "x6",
                    "ctx",
                    capability="compact",
                    effect="irreversible",
                    residual_kind="OBS",
                    description="模型上下文旧值不可回",
                ),
                change(
                    7,
                    "x7",
                    "cost",
                    capability="compact",
                    effect="irreversible",
                    residual_kind="COST",
                    description="已消耗 token 成本",
                ),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), view_obj
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("proj",))
        self.assertEqual({r.kind for r in plan.out_of_scope}, {"OBS", "COST"})
        rc = receipt(plan, session_applied=("proj",))
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual(len(rc.out_of_scope), 2)
        self.assertEqual(rc.residuals, ())

    def test_scenario_6_external_side_effect_does_not_block(self):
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
                    description="外部 API 已发送",
                ),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), view_obj
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("file",))
        self.assertEqual([r.kind for r in plan.out_of_scope], ["EXT"])
        rc = receipt(plan, artifact_applied=("file",))
        self.assertEqual(rc.verdict, "complete")
        self.assertEqual([r.kind for r in rc.out_of_scope], ["EXT"])

    def test_scenario_7_sparse_selection_does_not_expand_tree(self):
        view_obj = view(
            checkpoints=[cp(1, "c1", covered=["file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
                change(8, "x8", "api", capability="revert", effect="irreversible"),
            ],
            objects={"idx": {"index_depends_on": ["file"]}},
        )
        plan = compile_plan(
            intent(kind="sparse", scope_kind="selection", ref=None, paths=["file"]),
            view_obj,
        )
        self.assertIsInstance(plan, UndoPlan)
        self.assertEqual(plan.reversible, ("file",))
        self.assertEqual(plan.dependencies, ("idx",))
        self.assertNotIn("msg", plan.reversible)
        self.assertNotIn("msg", plan.dependencies)
        self.assertEqual(plan.out_of_scope, ())
        self.assertEqual(plan.target["coverage"], "complete")

    def test_scenario_8_dr_is_a_separate_type(self):
        with self.assertRaises(ValueError):
            RestoreIntent.from_mapping(
                {
                    "v": "eureka.restore.intent/1",
                    "request_id": "r1",
                    "actor": "system",
                    "checkpoint_ref": {"root": "c1", "seq": 1},
                    "policy": {"allow_partial": False, "max_latency_ms": 1000},
                    "mode": "in_place",
                }
            )
        restore = RestoreIntent.from_mapping(
            {
                "v": "eureka.restore.intent/1",
                "request_id": "r1",
                "actor": "system",
                "checkpoint_ref": {"root": "c1", "seq": 1},
                "policy": {"allow_partial": False, "max_latency_ms": 1000},
            }
        )
        self.assertEqual(restore.checkpoint_ref, {"root": "c1", "seq": 1})
        restore_receipt = RestoreReceipt(
            v="eureka.restore.receipt/1",
            request_id="r1",
            checkpoint_ref={"root": "c1", "seq": 1},
            applied=("file",),
            conflict=(),
            coverage="partial",
            status="applied",
            ts="2026-11-05T00:00:00+00:00",
        )
        self.assertFalse(hasattr(restore_receipt, "verdict"))
        self.assertFalse(hasattr(restore_receipt, "out_of_scope"))
        self.assertFalse(hasattr(restore_receipt, "redo_ref"))


class TestRedFirst(unittest.TestCase):
    def test_red_first_out_of_scope_must_not_become_partial(self):
        if not RED:
            self.skipTest("仅红先证跑")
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
                ),
            ],
        )
        plan = compile_plan(
            intent(scope_kind="checkpoint", ref={"seq": 1, "root": "c1"}), view_obj
        )
        rc = receipt(plan, artifact_applied=("file",))
        self.assertEqual(rc.verdict, "partial")

    def test_red_first_no_safe_checkpoint_must_not_yield_plan(self):
        if not RED:
            self.skipTest("仅红先证跑")
        blocked = compile_plan(
            intent(),
            view(
                checkpoints=[cp(1, "c1", coverage="partial", covered=["msg"])],
                changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
            ),
        )
        self.assertIsInstance(blocked, UndoPlan)


if __name__ == "__main__":
    unittest.main()
