# -*- coding: utf-8 -*-
"""URSL 组合根测试：P2a 编译 → 执行器 → P2a 收据（单一调用链）。"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for path in (_MODULE_ROOT, _PACKAGE_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

from _undo_semantics_test_support import change, cp, intent, view  # noqa: E402
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    RecoveryIntent,
    RecoveryReceipt,
    UndoReceipt,
    execute_recovery,
    execute_undo,
)

TS = "2026-11-05T00:00:00+00:00"


def _view():
    return view(
        checkpoints=[cp(1, "c1", covered=["msg", "file"])],
        changes=[
            change(5, "x5", "msg", capability="part.update", action_id="act1"),
            change(7, "x7", "file", capability="part.update", leg="artifact", action_id="act1"),
        ],
        objects={"idx": {"index_depends_on": ["msg"]}},
    )


class _FakeExecutor:
    def __init__(self, *, blocked=False):
        self.requests = []
        self.blocked = blocked

    def __call__(self, request):
        self.requests.append(dict(request))
        if self.blocked:
            return {"status": "blocked", "reason": "capability_used"}
        plan = request["plan"]
        return {
            "status": "applied",
            "session": {"applied": list(plan["legs"]["session"]), "conflict": [], "skipped": [], "status": "ok"},
            "artifact": {"applied": list(plan["legs"]["artifact"]), "conflict": [], "skipped": [], "status": "ok"},
            "coverage": "complete",
            "ts": TS,
        }


class ExecuteUndoTests(unittest.TestCase):
    def test_single_chain_compiles_executes_and_compiles_receipt(self):
        executor = _FakeExecutor()
        receipt = execute_undo(intent(ref="act1"), _view(), executor, ts=TS)
        self.assertIsInstance(receipt, UndoReceipt)
        self.assertEqual(receipt.verdict, "complete")
        self.assertEqual(len(executor.requests), 1)
        request = executor.requests[0]
        self.assertEqual(request["v"], "cui.undo.request/1")
        self.assertEqual(request["plan"]["v"], "eureka.undo.plan/1")
        self.assertEqual(request["request_intent_key"], receipt.request_intent_key)
        self.assertEqual(request["undo_key"], receipt.undo_key)

    def test_executor_blocked_becomes_blocked_outcome(self):
        result = execute_undo(
            intent(ref="act1"), _view(), _FakeExecutor(blocked=True), ts=TS
        )
        self.assertIsInstance(result, BlockedOutcome)
        self.assertEqual(result.reason, "capability_used")
        self.assertFalse(hasattr(result, "verdict"))

    def test_compiler_blocked_is_passed_through_without_execution(self):
        executor = _FakeExecutor()
        result = execute_undo(intent(ref="missing"), _view(), executor, ts=TS)
        self.assertIsInstance(result, BlockedOutcome)
        self.assertEqual(result.reason, "no_action_target")
        self.assertEqual(executor.requests, [])


class ExecuteRecoveryTests(unittest.TestCase):
    def _recovery_intent(self):
        return RecoveryIntent.from_mapping(
            {
                "v": "eureka.recovery.intent/1",
                "request_id": "rec-1",
                "actor": "system",
                "session_id": "s1",
                "reason": "incident",
                "authority": "guard",
                "target": {"seq": 1, "root": "c1"},
                "quarantine": False,
                "policy": {"version": "p1"},
            }
        )

    def test_recovery_chain_returns_recovery_receipt(self):
        executor = _FakeExecutor()
        receipt = execute_recovery(
            self._recovery_intent(), _view(), executor, ts=TS
        )
        self.assertIsInstance(receipt, RecoveryReceipt)
        self.assertEqual(receipt.v, "eureka.recovery.receipt/1")
        self.assertEqual(receipt.status, "applied")
        self.assertEqual(executor.requests[0]["profile"], "recovery")


class BoundaryTests(unittest.TestCase):
    def test_orchestrator_does_not_import_cui(self):
        path = os.path.join(
            _MODULE_ROOT, "undo_semantics", "orchestrator.py"
        )
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("import cui", source)
        self.assertNotIn("from cui", source)


if __name__ == "__main__":
    unittest.main()
