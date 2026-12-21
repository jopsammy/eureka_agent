# -*- coding: utf-8 -*-
"""URSL P0 修复回归（F38 侧）。

覆盖：
- P0-4 F38 只执行 P2a 编译计划（无第二编译器）；
- P0-5 同分支旧检查点 / restore 非 head 安全点 / 版本不支持 BlockedOutcome；
- P0-6 G8 residue 按本次 root/seq/session 过滤；
- P0-7 G10 marker 生产接线 + retention 生产调用；
- G1 per-checkpoint reverse delta（显式旧 target 不用最新 delta）；
- git 式保留分级；
- CUI recovery 命令 / 恢复中 Undo 阻塞 / priority=preempt 抢占。
"""

import json
import os
import sys
import unittest
from typing import Any

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
_MODULES_ROOT = os.path.dirname(_MODULE_ROOT)
for path in (_TESTS_DIR, _MODULE_ROOT, _MODULES_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    RecoveryIntent,
    UndoReceipt,
    apply_plan_result,
    compile_intent,
    execute_recovery,
    execute_undo,
)
from test_cui_ursl_p1 import (  # noqa: E402
    _Clock,
    _FakeFs,
    _memory_runtime,
    _oid,
    _plan_request,
    _write_evidence,
)
from cui.api import create_control  # noqa: E402
from cui.core.residue import OUT_OF_SCOPE, Residual  # noqa: E402
from cui.core.retention import (  # noqa: E402
    GitRetentionPolicy,
    classify_git_retention,
)


def _two_checkpoints():
    runtime = _memory_runtime({"a.txt": b"new-a"})
    runtime.ingest(
        {
            "event_type": "fs.changed",
            "source": "watcher",
            "source_seq": 1,
            "session_id": "s1",
            "action_id": "a1",
            "payload": {
                "path": "a.txt",
                "op": "change",
                "before": b"old-a",
                "before_hash": _oid(b"old-a"),
                "data": b"new-a",
                "hash": "h1",
            },
        }
    )
    c1 = runtime.checkpoint(trigger_id="t1", coverage="complete")

    runtime.fs.files["a.txt"] = b"newer-a"
    runtime.ingest(
        {
            "event_type": "fs.changed",
            "source": "watcher",
            "source_seq": 2,
            "session_id": "s1",
            "action_id": "a2",
            "payload": {
                "path": "a.txt",
                "op": "change",
                "before": b"new-a",
                "before_hash": _oid(b"new-a"),
                "data": b"newer-a",
                "hash": "h2",
            },
        }
    )
    c2 = runtime.checkpoint(trigger_id="t2", coverage="complete")
    return runtime, c1, c2


def _three_checkpoints():
    runtime = _memory_runtime({"a.txt": b"new-a"})
    runtime.ingest(
        {
            "event_type": "fs.changed",
            "source": "watcher",
            "source_seq": 1,
            "session_id": "s1",
            "action_id": "a1",
            "payload": {
                "path": "a.txt",
                "op": "change",
                "before": b"old-a",
                "before_hash": _oid(b"old-a"),
                "data": b"new-a",
                "hash": "h1",
            },
        }
    )
    c1 = runtime.checkpoint(trigger_id="t1", coverage="complete")

    runtime.fs.files["a.txt"] = b"newer-a"
    runtime.ingest(
        {
            "event_type": "fs.changed",
            "source": "watcher",
            "source_seq": 2,
            "session_id": "s1",
            "action_id": "a2",
            "payload": {
                "path": "a.txt",
                "op": "change",
                "before": b"new-a",
                "before_hash": _oid(b"new-a"),
                "data": b"newer-a",
                "hash": "h2",
            },
        }
    )
    c2 = runtime.checkpoint(trigger_id="t2", coverage="complete")

    runtime.fs.files["a.txt"] = b"newest-a"
    runtime.ingest(
        {
            "event_type": "fs.changed",
            "source": "watcher",
            "source_seq": 3,
            "session_id": "s1",
            "action_id": "a3",
            "payload": {
                "path": "a.txt",
                "op": "change",
                "before": b"newer-a",
                "before_hash": _oid(b"newer-a"),
                "data": b"newest-a",
                "hash": "h3",
            },
        }
    )
    c3 = runtime.checkpoint(trigger_id="t3", coverage="complete")
    return runtime, c1, c2, c3


def _chain_view(c1, c2):
    return {
        "head": {"seq": c2.seq, "root": c2.root, "branch_id": "main"},
        "checkpoints": [
            {
                "seq": c1.seq,
                "root": c1.root,
                "coverage": "complete",
                "covered": ["a.txt"],
            },
            {
                "seq": c2.seq,
                "root": c2.root,
                "coverage": "complete",
                "covered": ["a.txt"],
                "parents": [c1.root],
            },
        ],
        "changes": [
            {
                "seq": c2.seq,
                "root": c2.root,
                "object_ref": "a.txt",
                "capability": "part.update",
                "leg": "artifact",
                "action_id": "a1",
                "lower_bound_seq": c1.seq,
                "post_image": _oid(b"newer-a"),
            }
        ],
        "objects": {},
        "turns": [],
    }


class P04SingleCompilerTests(unittest.TestCase):
    def test_f38_refuses_raw_intent(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.checkpoint(trigger_id="t1", coverage="complete")
        control = create_control(runtime)
        blocked = control.undo(
            {
                "v": "eureka.undo.intent/1",
                "request_id": "raw-intent",
                "actor": "human",
                "session_id": "s1",
                "kind": "action",
                "scope": {"kind": "action", "ref": "a1", "paths": ["a.txt"]},
                "policy": {"version": "p1"},
            }
        )
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["reason"], "control_version_unsupported")
        runtime.close()

    def test_f38_executes_compiled_plan_and_writes_marker(self):
        runtime, _c1, _c2, c3 = _three_checkpoints()
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="p0-4",
                receipt_id="rcpt-p0-4",
                target={
                    "seq": c3.seq,
                    "root": c3.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        self.assertEqual(execution["status"], "applied")
        self.assertEqual(execution["applied"], ["a.txt"])
        marker = runtime.publisher.node(
            execution["new_ref"]["seq"], execution["new_ref"]["root"]
        )
        self.assertEqual(marker["receipt_id"], "rcpt-p0-4")
        self.assertEqual(marker["keep_class"], "receipt")
        self.assertFalse(marker["open_branch"])
        # G10 production wiring: retention plan is computed from the live DAG.
        self.assertIsNotNone(execution["keep_set"])
        self.assertGreaterEqual(execution["keep_set"]["stats"]["pinned"], 1)
        runtime.close()

    def test_api_source_has_no_intent_fields(self):
        path = os.path.join(_MODULE_ROOT, "cui", "api.py")
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for needle in (
            'intent.get("kind")',
            'intent.get("scope")',
            'policy.get("version")',
            'scope.get("paths")',
        ):
            self.assertNotIn(needle, source)


class P05OldCheckpointAndRestoreTests(unittest.TestCase):
    def test_same_branch_old_checkpoint_is_not_cross_branch(self):
        runtime, c1, _c2, c3 = _three_checkpoints()
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="p0-5-old",
                receipt_id="rcpt-p0-5-old",
                target={
                    "seq": c1.seq,
                    "root": c1.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        self.assertNotEqual(execution.get("status"), "blocked")
        self.assertEqual(execution["status"], "applied")
        # Target c1 means "restore the c1 state": new-a, not old-a and not the
        # latest checkpoint's intermediate state.
        self.assertEqual(runtime.fs.files["a.txt"], b"new-a")
        self.assertEqual(c1.root != c3.root, True)
        runtime.close()

    def test_per_checkpoint_reverse_delta_differs(self):
        runtime, c1, c2, c3 = _three_checkpoints()
        d1 = runtime.reverse_deltas_for(c1.root, c1.seq)
        d2 = runtime.reverse_deltas_for(c2.root, c2.seq)
        d3 = runtime.reverse_deltas_for(c3.root, c3.seq)
        self.assertEqual(d1["a.txt"]["before_hash"], _oid(b"old-a"))
        self.assertEqual(d2["a.txt"]["before_hash"], _oid(b"new-a"))
        self.assertEqual(d3["a.txt"]["before_hash"], _oid(b"newer-a"))
        cumulative, post = runtime.reverse_deltas_at_target(c1.root, c1.seq)
        self.assertEqual(cumulative["a.txt"]["before_hash"], _oid(b"new-a"))
        self.assertEqual(post["a.txt"], _oid(b"newest-a"))
        runtime.close()

    def test_restore_non_head_safe_point(self):
        runtime, c1, _c2, _c3 = _three_checkpoints()
        control = create_control(runtime)
        receipt = control.restore(
            {
                "v": "eureka.restore.intent/1",
                "request_id": "dr-old",
                "actor": "system",
                "checkpoint_ref": {"seq": c1.seq, "root": c1.root},
            }
        )
        self.assertEqual(receipt["v"], "eureka.restore.receipt/1")
        self.assertEqual(receipt["status"], "applied")
        self.assertEqual(receipt["applied"], ["a.txt"])
        self.assertEqual(runtime.fs.files["a.txt"], b"new-a")
        runtime.close()

    def test_restore_unsupported_version_returns_blocked(self):
        runtime, c1, _c2, _c3 = _three_checkpoints()
        control = create_control(runtime)
        blocked = control.restore(
            {
                "v": "eureka.restore.intent/999",
                "request_id": "dr-bad",
                "checkpoint_ref": {"seq": c1.seq, "root": c1.root},
            }
        )
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["reason"], "control_version_unsupported")
        self.assertNotIn("verdict", blocked)
        runtime.close()


class P06ResidueFilterTests(unittest.TestCase):
    def test_receipt_only_contains_this_scope_residue(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        c1 = runtime.checkpoint(trigger_id="t1", coverage="complete")
        runtime.record_residual(
            Residual(
                kind="EXT",
                disposition=OUT_OF_SCOPE,
                ref="s1:api",
                description="session 1 external",
            ),
            session_id="s1",
        )
        c2 = runtime.checkpoint(trigger_id="t2", coverage="complete")
        runtime.record_residual(
            Residual(
                kind="EXT",
                disposition=OUT_OF_SCOPE,
                ref="s2:api",
                description="session 2 external",
            ),
            session_id="s2",
        )
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                [],
                request_intent_key="p0-6",
                receipt_id="rcpt-p0-6",
                session_id="s2",
                target={
                    "seq": c1.seq,
                    "root": c1.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        refs = {item["ref"] for item in execution["out_of_scope"]}
        self.assertEqual(refs, {"s2:api"})
        self.assertNotIn("s1:api", refs)
        runtime.close()

    def test_window_includes_residue_recorded_after_target_checkpoint(self):
        runtime, c1, _c2, c3 = _three_checkpoints()
        runtime.record_residual(
            Residual(
                kind="EXT",
                disposition=OUT_OF_SCOPE,
                ref="s1:late-api",
                description="recorded at c3",
            ),
            session_id="s1",
        )
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                [],
                request_intent_key="p0-6-window",
                receipt_id="rcpt-p0-6-window",
                session_id="s1",
                target={
                    "seq": c1.seq,
                    "root": c1.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        refs = {item["ref"] for item in execution["out_of_scope"]}
        self.assertIn("s1:late-api", refs)
        runtime.close()


class P2aToF38ChainTests(unittest.TestCase):
    def test_compile_execute_receipt_chain(self):
        runtime, c1, c2 = _two_checkpoints()
        view_obj = {
            "head": {"seq": c2.seq, "root": c2.root, "branch_id": "main"},
            "checkpoints": [
                {
                    "seq": c1.seq,
                    "root": c1.root,
                    "coverage": "complete",
                    "covered": ["a.txt"],
                },
                {
                    "seq": c2.seq,
                    "root": c2.root,
                    "coverage": "complete",
                    "covered": ["a.txt"],
                    "parents": [c1.root],
                },
            ],
            "changes": [
                {
                    "seq": c2.seq,
                    "root": c2.root,
                    "object_ref": "a.txt",
                    "capability": "part.update",
                    "leg": "artifact",
                    "action_id": "a1",
                    "lower_bound_seq": c1.seq,
                    "post_image": _oid(b"newer-a"),
                }
            ],
            "objects": {},
            "turns": [],
        }
        intent = {
            "v": "eureka.undo.intent/1",
            "request_id": "chain-1",
            "actor": "human",
            "session_id": "s1",
            "kind": "action",
            "scope": {"kind": "action", "ref": "a1", "paths": None},
            "policy": {"version": "p1", "confirmation": "none"},
        }
        plan = compile_intent(intent, checkpoint_view=view_obj, ts="2026-11-05T00:00:00+00:00")
        self.assertNotIsInstance(plan, dict)
        self.assertEqual(plan.target["root"], c1.root)
        request = plan.to_execution_request(receipt_id="rcpt-chain")
        execution = create_control(runtime).undo(request)
        receipt = apply_plan_result(
            plan, execution, receipt_id="rcpt-chain", ts="2026-11-05T00:00:01+00:00"
        )
        self.assertIsInstance(receipt, UndoReceipt)
        self.assertEqual(receipt.verdict, "complete")
        self.assertEqual(receipt.receipt_id, "rcpt-chain")
        self.assertEqual(receipt.request_intent_key, plan.meta["request_intent_key"])
        self.assertEqual(runtime.fs.files["a.txt"], b"new-a")
        runtime.close()


class GitRetentionTests(unittest.TestCase):
    def test_linear_keeps_everything(self):
        plan = classify_git_retention(
            [
                {"seq": 1, "root": "r1", "parents": []},
                {"seq": 2, "root": "r2", "parents": ["r1"]},
            ]
        )
        self.assertFalse(plan["has_fork"])
        self.assertEqual(plan["tiers"][0]["keep_class"], "linear")

    def test_fork_small_cold_and_large_drop(self):
        policy = GitRetentionPolicy(
            small_max_checkpoints=2,
            small_max_bytes=16,
            medium_max_checkpoints=3,
            medium_max_bytes=64,
        )
        small = classify_git_retention(
            [
                {"seq": 1, "root": "root", "parents": []},
                {"seq": 2, "root": "a1", "parents": ["root"], "total_bytes": 4},
                {"seq": 2, "root": "b1", "parents": ["root"], "total_bytes": 4},
            ],
            policy,
        )
        self.assertTrue(small["has_fork"])
        self.assertTrue(all(t["keep_class"].startswith("cold") for t in small["tiers"]))

        large = classify_git_retention(
            [
                {"seq": 1, "root": "root", "parents": []},
                {"seq": 2, "root": "a1", "parents": ["root"], "total_bytes": 100},
                {"seq": 3, "root": "a2", "parents": ["a1"], "total_bytes": 100},
                {"seq": 4, "root": "a3", "parents": ["a2"], "total_bytes": 100},
                {"seq": 5, "root": "a4", "parents": ["a3"], "total_bytes": 100},
                {"seq": 6, "root": "a5", "parents": ["a4"], "total_bytes": 100},
                {"seq": 2, "root": "b1", "parents": ["root"], "total_bytes": 4},
            ],
            policy,
        )
        dropped = [tier for tier in large["tiers"] if tier["keep_class"] == "drop"]
        self.assertTrue(dropped)
        self.assertTrue(all(tier["drop_roots"] for tier in dropped))
        self.assertTrue(all(tier["tombstones"] for tier in dropped))

    def test_receipt_and_open_branch_never_drop(self):
        plan = classify_git_retention(
            [
                {"seq": 1, "root": "root", "parents": []},
                {"seq": 2, "root": "a1", "parents": ["root"], "total_bytes": 100, "receipt_id": "r1"},
                {"seq": 3, "root": "a2", "parents": ["a1"], "total_bytes": 100, "open_branch": True},
                {"seq": 4, "root": "a3", "parents": ["a2"], "total_bytes": 100},
                {"seq": 2, "root": "b1", "parents": ["root"], "total_bytes": 4},
            ],
            GitRetentionPolicy(
                small_max_checkpoints=1,
                small_max_bytes=1,
                medium_max_checkpoints=1,
                medium_max_bytes=1,
            ),
        )
        for tier in plan["tiers"]:
            for pinned in ("a1", "a2"):
                if pinned in tier["retain_roots"]:
                    self.assertNotIn(pinned, tier["drop_roots"])
        self.assertTrue(all("a1" not in tier["drop_roots"] for tier in plan["tiers"]))
        self.assertTrue(all("a2" not in tier["drop_roots"] for tier in plan["tiers"]))

    def test_small_tier_uses_or_semantics_count_or_bytes(self):
        # Human §9.1: small = "<=8 checkpoints OR <=16MB".  A long but tiny
        # fork must still be cold-retained, not dropped.
        nodes = [{"root": "root", "parents": []}]
        previous = "root"
        for index in range(1, 9):
            root = f"a{index}"
            nodes.append(
                {"root": root, "parents": [previous], "total_bytes": 100_000}
            )
            previous = root
        nodes.append({"root": "b1", "parents": ["root"], "total_bytes": 100_000})
        plan = classify_git_retention(nodes)
        tier = next(item for item in plan["tiers"] if item["head_root"] == "a8")
        self.assertEqual(tier["keep_class"], "cold")
        self.assertEqual(tier["drop_roots"], [])

    def test_small_tier_uses_or_semantics_five_checkpoints_twenty_mb(self):
        nodes = [{"root": "root", "parents": []}]
        previous = "root"
        for index in range(1, 5):
            root = f"a{index}"
            nodes.append(
                {"root": root, "parents": [previous], "total_bytes": 5 * 1024 * 1024}
            )
            previous = root
        nodes.append({"root": "b1", "parents": ["root"], "total_bytes": 1})
        plan = classify_git_retention(nodes)
        tier = next(item for item in plan["tiers"] if item["head_root"] == "a4")
        self.assertEqual(tier["keep_class"], "cold")
        self.assertEqual(tier["drop_roots"], [])


class CuiRecoveryTests(unittest.TestCase):
    def _recovery_request(self, runtime, *, receipt_id="rec-rcpt", intent_key="rec-key"):
        head = runtime.checkpoint_ref()
        reverse = runtime.reverse_deltas
        plan = {
            "v": "eureka.recovery.plan/1",
            "request_id": "rec-1",
            "session_id": "s1",
            "legs": {"session": [], "artifact": list(reverse)},
            "target": {
                "seq": head.seq,
                "root": head.root,
                "coverage": str(head.coverage or "complete"),
                "reason": "last_safe",
            },
            "reversible": list(reverse),
            "dependencies": [],
            "out_of_scope": [],
            "expected_post_image": {
                path: value.get("post_hash")
                for path, value in reverse.items()
                if value.get("post_hash")
            },
            "capability_id": "cap:rec",
            "mode": "branch",
            "confirmation_required": False,
            "confirmation_scope": [],
            "recovery": {
                "reason": "incident",
                "authority": "guard",
                "quarantine": True,
                "target_selector": "last_safe",
                "rto_target_ms": None,
            },
        }
        return {
            "v": "cui.undo.request/1",
            "profile": "recovery",
            "plan": plan,
            "request_intent_key": intent_key,
            "undo_key": "recovery:" + intent_key,
            "receipt_id": receipt_id,
        }

    def test_recovery_command_executes_and_marks_quarantine(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": 1,
                "session_id": "s1",
                "payload": {
                    "path": "a.txt",
                    "op": "change",
                    "before": b"old-a",
                    "before_hash": _oid(b"old-a"),
                    "data": b"new-a",
                },
            }
        )
        runtime.checkpoint(trigger_id="t1", coverage="complete")
        control = create_control(runtime)
        execution = control.recovery(self._recovery_request(runtime))
        self.assertEqual(execution["profile"], "recovery")
        self.assertEqual(execution["status"], "applied")
        marker = runtime.publisher.node(
            execution["new_ref"]["seq"], execution["new_ref"]["root"]
        )
        self.assertTrue(marker["open_branch"])
        self.assertTrue(marker["quarantine"])
        runtime.close()

    def test_undo_blocked_during_recovery_and_preempt_overrides(self):
        runtime, _c1, _c2, c3 = _three_checkpoints()
        control = create_control(runtime)
        runtime.begin_recovery()
        blocked = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="during-recovery",
                receipt_id="rcpt-during",
                target={
                    "seq": c3.seq,
                    "root": c3.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["reason"], "recovery_in_progress")
        self.assertTrue(runtime.recovery_in_progress)

        preempt = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="preempt",
                receipt_id="rcpt-preempt",
                target={
                    "seq": c3.seq,
                    "root": c3.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            ),
            priority="preempt",
        )
        self.assertNotEqual(preempt["status"], "blocked")
        self.assertTrue(preempt["preempted"])
        self.assertFalse(runtime.recovery_in_progress)
        runtime.close()


class CuiCommandSurfaceTests(unittest.TestCase):
    def test_undo_and_recovery_commands_are_registered(self):
        from cui.cli import _parser

        parser = _parser()
        undo = parser.parse_args(
            ["undo", "--plan", "plan.json", "--priority", "preempt"]
        )
        self.assertEqual(undo.command, "undo")
        self.assertEqual(undo.priority, "preempt")
        recovery = parser.parse_args(["recovery", "--plan", "recovery.json"])
        self.assertEqual(recovery.command, "recovery")

    def test_bare_plan_is_wrapped_as_execution_request(self):
        import tempfile

        from cui.cli import _load_plan_request

        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as handle:
            handle.write('{"v": "eureka.undo.plan/1", "target": {"seq": 1, "root": "r"}}')
            path = handle.name
        try:
            request = _load_plan_request(path, profile="undo", receipt_id="r1")
            self.assertEqual(request["v"], "cui.undo.request/1")
            self.assertEqual(request["profile"], "undo")
            self.assertEqual(request["receipt_id"], "r1")
            self.assertEqual(request["plan"]["v"], "eureka.undo.plan/1")
        finally:
            os.unlink(path)

    def test_bare_plan_keeps_p2a_keys_in_envelope(self):
        import tempfile

        from cui.cli import _load_plan_request

        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as handle:
            handle.write(
                '{"v": "eureka.undo.plan/1", "target": {"seq": 1, "root": "r"},'
                ' "request_intent_key": "rik-1", "undo_key": "uk-1",'
                ' "priority": "preempt"}'
            )
            path = handle.name
        try:
            request = _load_plan_request(path, profile="undo", receipt_id="r1")
            self.assertEqual(request["request_intent_key"], "rik-1")
            self.assertEqual(request["undo_key"], "uk-1")
            self.assertEqual(request["priority"], "preempt")
        finally:
            os.unlink(path)


class CancellationReceiptChainTests(unittest.TestCase):
    """T2 P0-1: real F38 cancellation results must compile honest receipts."""

    def _undo_intent(self):
        return {
            "v": "eureka.undo.intent/1",
            "request_id": "cancel-und-1",
            "actor": "human",
            "session_id": "s1",
            "kind": "action",
            "scope": {"kind": "action", "ref": "a1", "paths": None},
            "policy": {"version": "p1", "confirmation": "none"},
        }

    def test_execute_undo_with_real_f38_cancel_is_partial_not_error(self):
        runtime, c1, c2 = _two_checkpoints()
        control = create_control(runtime)
        runtime.runtime._cancel_requests.add("*")
        result = execute_undo(
            self._undo_intent(),
            _chain_view(c1, c2),
            control.undo,
            ts="2026-11-05T00:00:01+00:00",
        )
        self.assertIsInstance(result, UndoReceipt)
        self.assertTrue(result.cancelled)
        self.assertEqual(result.status, "applied")
        self.assertEqual(result.verdict, "partial")
        self.assertEqual(result.coverage, "partial")
        runtime.close()

    def test_execute_recovery_with_real_f38_cancel_is_partial_not_error(self):
        runtime, c1, c2 = _two_checkpoints()
        control = create_control(runtime)
        health_intent = RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "cancel-rec-1",
                "actor": "system",
                "session_id": "s1",
                "reason": "incident",
                "authority": "guard",
                "target": {"seq": c1.seq, "root": c1.root},
                "quarantine": False,
                "policy": {"version": "p1"},
            }
        )
        runtime.runtime._cancel_requests.add("*")
        result = execute_recovery(
            health_intent,
            _chain_view(c1, c2),
            control.recovery,
            ts="2026-11-05T00:00:02+00:00",
        )
        self.assertEqual(result.v, "eureka.recovery.receipt/1")
        self.assertTrue(result.cancelled)
        self.assertEqual(result.status, "applied")
        self.assertEqual(result.coverage, "partial")
        self.assertEqual(result.verdict, "partial")
        self.assertIsNone(result.rto_ms)
        self.assertIsNone(result.sa)
        runtime.close()


class PriorityEnvelopeTests(unittest.TestCase):
    def test_envelope_priority_drives_preempt(self):
        import threading
        import time

        runtime, _c1, _c2, c3 = _three_checkpoints()
        control = create_control(runtime)
        runtime.begin_recovery("recovery-active")

        def reach_safe_point() -> None:
            time.sleep(0.15)
            runtime.end_recovery()

        thread = threading.Thread(target=reach_safe_point)
        thread.start()
        request = _plan_request(
            runtime,
            ["a.txt"],
            request_intent_key="envelope-preempt",
            receipt_id="rcpt-envelope-preempt",
            target={
                "seq": c3.seq,
                "root": c3.root,
                "coverage": "complete",
                "reason": "explicit",
            },
        )
        request["priority"] = "preempt"
        result = control.undo(request)
        thread.join(timeout=5)
        self.assertNotEqual(result["status"], "blocked")
        self.assertTrue(result["preempted"])
        self.assertFalse(runtime.recovery_in_progress)
        runtime.close()


class RestoreReceiptContractTests(unittest.TestCase):
    def test_restore_production_output_matches_restore_receipt_schema(self):
        import json
        import warnings

        from 模块3_控制面闸门.undo_semantics import RestoreReceipt

        runtime, c1, _c2, _c3 = _three_checkpoints()
        control = create_control(runtime)
        raw = control.restore(
            {
                "v": "eureka.restore.intent/1",
                "request_id": "dr-schema",
                "actor": "system",
                "checkpoint_ref": {"seq": c1.seq, "root": c1.root},
            }
        )
        self.assertIn("skipped", raw)
        dto = RestoreReceipt(
            v=raw["v"],
            request_id=raw["request_id"],
            checkpoint_ref=raw["checkpoint_ref"],
            applied=tuple(raw["applied"]),
            conflict=tuple(raw["conflict"]),
            skipped=tuple(raw.get("skipped") or ()),
            coverage=raw["coverage"],
            status=raw["status"],
            ts=raw["ts"],
        )
        self.assertTrue(dto.skipped == tuple(raw["skipped"]))
        contract_dir = os.path.join(
            os.path.dirname(_MODULES_ROOT),
            ".trae",
            "specs",
            "ursl-undo-semantics",
            "contract",
        )
        with open(
            os.path.join(contract_dir, "restore_receipt.schema.json"),
            "r",
            encoding="utf-8",
        ) as handle:
            schema = json.load(handle)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            from jsonschema import Draft7Validator

        errors = list(Draft7Validator(schema).iter_errors(dto.to_dict()))
        self.assertEqual(errors, [])
        runtime.close()


class ExecutionReplayTests(unittest.TestCase):
    def test_load_executions_replays_cancelled_partial(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        control = create_control(runtime)
        control._persist_execution(
            {
                "v": "cui.undo.execution/1",
                "profile": "undo",
                "request_id": "replay-1",
                "session_id": "s1",
                "target": {"seq": 1, "root": "r1", "coverage": "complete"},
                "applied": [],
                "conflict": [],
                "skipped": [],
                "legs": {},
                "coverage": "partial",
                "request_intent_key": "replay-key",
                "status": "partial",
                "cancelled": True,
                "receipt_id": "rcpt-replay",
                "ts": "2026-11-05T00:00:03Z",
            }
        )
        replay = create_control(runtime)
        replay._load_executions()
        self.assertIn("replay-key", replay._executions)
        self.assertEqual(replay._executions["replay-key"]["status"], "partial")
        runtime.close()


class RedFirstAndSelfCheckTests(unittest.TestCase):
    def test_red_first(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.checkpoint(trigger_id="t1", coverage="complete")
        control = create_control(runtime)
        # RED: raw intent must be refused; GREEN: compiled plan is accepted.
        blocked = control.undo({"v": "eureka.undo.intent/1", "request_id": "raw"})
        with self.assertRaises(AssertionError):
            self.assertNotEqual(blocked.get("reason"), "control_version_unsupported")
        with self.assertRaises(AssertionError):
            self.assertEqual(blocked["status"], "applied")
        runtime.close()

    def test_instrument_self_check(self):
        runtime, c1, _c2, c3 = _three_checkpoints()
        control = create_control(runtime)
        before = len(list(runtime.journal.records))
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="selfcheck",
                receipt_id="rcpt-selfcheck",
                target={
                    "seq": c1.seq,
                    "root": c1.root,
                    "coverage": "complete",
                    "reason": "explicit",
                },
            )
        )
        after = len(list(runtime.journal.records))
        observed = {
            "head_before": c3.root,
            "target_before": c1.root,
            "journal_grew": after > before,
            "applied": execution.get("applied"),
            "file_restored": runtime.fs.files["a.txt"].decode("utf-8"),
            "marker_present": runtime.publisher.node(
                execution["new_ref"]["seq"], execution["new_ref"]["root"]
            )
            is not None,
        }
        self.assertTrue(observed["journal_grew"])
        self.assertTrue(observed["marker_present"])
        self.assertEqual(observed["file_restored"], "new-a")
        _write_evidence(
            "p0_selfcheck.json",
            {"case": "URSL-P0-repair instrument self-check", "observations": observed},
        )
        runtime.close()


if __name__ == "__main__":
    unittest.main()
