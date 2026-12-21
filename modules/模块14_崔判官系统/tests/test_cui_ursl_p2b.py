# -*- coding: utf-8 -*-
"""URSL P2b-1/2/3/4 · F38 双腿接线测试。

运行：
    ``python -m pytest modules/模块14_崔判官系统/tests/test_cui_ursl_p2b.py -q``

覆盖：
- revert 双腿：artifact 腿走 rollback，session 腿走注入执行器；单腿失败不得伪报 success；
- 未接 session 腿时诚实报 partial（session_leg_unwired）；
- fork/branch → abandon；terminal → restore_tombstone；compact → reexpand；
- 注入执行器异常 → fail-closed；
- artifact-only 计划行为不回归。
"""

import os
import sys
import unittest

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
_MODULES_ROOT = os.path.dirname(_MODULE_ROOT)
for _path in (_TESTS_DIR, _MODULE_ROOT, _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from test_cui_ursl_p1 import _plan_request  # noqa: E402
from test_cui_ursl_p0_repair import _two_checkpoints  # noqa: E402
from cui.api import create_control  # noqa: E402


class RecordingSessionLeg:
    def __init__(self, status="ok"):
        self.status = status
        self.calls = []

    def apply(self, *, ops, paths, plan, meta):
        self.calls.append(
            {
                "ops": [dict(op) for op in ops],
                "paths": list(paths),
                "mode": plan.get("mode"),
                "profile": meta.get("profile"),
            }
        )
        if self.status == "raise":
            raise RuntimeError("session leg boom")
        applied = list(paths) if self.status == "ok" else []
        skipped = (
            []
            if self.status == "ok"
            else [{"path": str(path), "reason": "fake_session_partial"} for path in paths]
        )
        return {
            "applied": applied,
            "conflict": [],
            "skipped": skipped,
            "status": self.status,
        }


def _dual_leg_request(runtime):
    request = _plan_request(
        runtime,
        ["a.txt"],
        request_intent_key="p2b-dual-leg",
        receipt_id="rcpt-p2b-dual",
    )
    request["plan"]["legs"] = {"session": ["msg_1"], "artifact": ["a.txt"]}
    request["plan"]["reversible"] = ["a.txt", "msg_1"]
    request["session_ops"] = [
        {
            "op": "restore_message",
            "ref": "msg_1",
            "capability": "revert",
            "leg": "session",
        }
    ]
    return request


def _op_request(runtime, *, key, op, ref, capability, mode="in_place"):
    request = _plan_request(
        runtime,
        [],
        request_intent_key=key,
        receipt_id="rcpt-" + key,
        mode=mode,
    )
    request["plan"]["legs"] = {"session": [ref], "artifact": []}
    request["plan"]["reversible"] = [ref]
    request["plan"]["expected_post_image"] = {}
    request["session_ops"] = [
        {"op": op, "ref": ref, "capability": capability, "leg": "session"}
    ]
    return request


class RevertDualLegRoutingTests(unittest.TestCase):
    def test_both_legs_ok_single_execution(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("ok")
        control = create_control(runtime, session_executor=session)
        result = control.undo(_dual_leg_request(runtime))
        self.assertEqual(result["legs"]["session"]["status"], "ok")
        self.assertEqual(result["legs"]["artifact"]["status"], "ok")
        self.assertIn("msg_1", result["applied"])
        self.assertIn("a.txt", result["applied"])
        self.assertEqual(result["status"], "applied")
        self.assertEqual(session.calls[0]["paths"], ["msg_1"])
        self.assertEqual(session.calls[0]["ops"][0]["op"], "restore_message")

    def test_unwired_session_leg_is_honest_partial(self):
        runtime, _c1, _c2 = _two_checkpoints()
        control = create_control(runtime)
        result = control.undo(_dual_leg_request(runtime))
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["legs"]["artifact"]["status"], "ok")
        self.assertEqual(result["status"], "partial")
        reasons = [item.get("reason") for item in result["legs"]["session"]["skipped"]]
        self.assertIn("session_leg_unwired", reasons)
        self.assertNotEqual(result["status"], "applied")

    def test_failed_session_leg_never_fake_success(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("partial")
        control = create_control(runtime, session_executor=session)
        result = control.undo(_dual_leg_request(runtime))
        self.assertEqual(result["legs"]["artifact"]["status"], "ok")
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["status"], "partial")

    def test_session_leg_exception_is_fail_closed(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("raise")
        control = create_control(runtime, session_executor=session)
        result = control.undo(_dual_leg_request(runtime))
        self.assertEqual(result["legs"]["session"]["status"], "failed")
        self.assertEqual(result["status"], "partial")


class CapabilitySessionOpTests(unittest.TestCase):
    def test_fork_undo_reaches_abandon_not_artifact(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("ok")
        control = create_control(runtime, session_executor=session)
        result = control.undo(
            _op_request(
                runtime,
                key="p2b-fork",
                op="abandon",
                ref="child_ses",
                capability="fork",
                mode="branch",
            )
        )
        self.assertEqual(session.calls[0]["ops"][0]["op"], "abandon")
        self.assertEqual(result["legs"]["artifact"]["applied"], [])
        self.assertIn("child_ses", result["applied"])
        self.assertEqual(result["status"], "applied")

    def test_terminal_tombstone_restore(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("ok")
        control = create_control(runtime, session_executor=session)
        result = control.undo(
            _op_request(
                runtime,
                key="p2b-terminal",
                op="restore_tombstone",
                ref="msg_1",
                capability="message.delete",
            )
        )
        self.assertEqual(session.calls[0]["ops"][0]["op"], "restore_tombstone")
        self.assertEqual(result["legs"]["session"]["status"], "ok")

    def test_terminal_without_tombstone_is_not_complete(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("partial")
        control = create_control(runtime, session_executor=session)
        result = control.undo(
            _op_request(
                runtime,
                key="p2b-terminal-missing",
                op="restore_tombstone",
                ref="msg_missing",
                capability="message.delete",
            )
        )
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["status"], "partial")

    def test_compact_reexpand(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("ok")
        control = create_control(runtime, session_executor=session)
        result = control.undo(
            _op_request(
                runtime,
                key="p2b-compact",
                op="reexpand",
                ref="proj",
                capability="compact",
            )
        )
        self.assertEqual(session.calls[0]["ops"][0]["op"], "reexpand")
        self.assertEqual(result["legs"]["session"]["applied"], ["proj"])


class RawSessionLeg:
    """Returns a caller-supplied raw result (adversarial fake executor)."""

    def __init__(self, result):
        self.result = result
        self.calls = 0

    def apply(self, *, ops, paths, plan, meta):
        self.calls += 1
        return dict(self.result)


class SessionLegDowngradeTests(unittest.TestCase):
    def _run(self, raw):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RawSessionLeg(raw)
        control = create_control(runtime, session_executor=session)
        return control.undo(
            _op_request(
                runtime,
                key="p2b-raw",
                op="restore_message",
                ref="msg_1",
                capability="revert",
            )
        )

    def test_ok_with_skipped_is_downgraded(self):
        result = self._run(
            {
                "applied": ["msg_1"],
                "conflict": [],
                "skipped": [{"path": "msg_1", "reason": "still skipped"}],
                "status": "ok",
            }
        )
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["status"], "partial")

    def test_duplicate_applied_does_not_mask_missing_path(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RawSessionLeg(
            {
                "applied": ["msg_1", "msg_1"],
                "conflict": [],
                "skipped": [],
                "status": "ok",
            }
        )
        control = create_control(runtime, session_executor=session)
        request = _op_request(
            runtime,
            key="p2b-dup",
            op="restore_message",
            ref="msg_1",
            capability="revert",
        )
        request["plan"]["legs"] = {"session": ["msg_1", "msg_2"], "artifact": []}
        request["plan"]["reversible"] = ["msg_1", "msg_2"]
        request["session_ops"] = [
            {"op": "restore_message", "ref": "msg_1", "capability": "revert", "leg": "session"},
            {"op": "restore_message", "ref": "msg_2", "capability": "revert", "leg": "session"},
        ]
        result = control.undo(request)
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["status"], "partial")

    def test_ops_only_applied_must_cover_all_refs(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RawSessionLeg(
            {"applied": [], "conflict": [], "skipped": [], "status": "ok"}
        )
        control = create_control(runtime, session_executor=session)
        request = _op_request(
            runtime,
            key="p2b-ops-only",
            op="abandon",
            ref="child_ses",
            capability="fork",
            mode="branch",
        )
        request["plan"]["legs"] = {"session": [], "artifact": []}
        request["plan"]["reversible"] = []
        result = control.undo(request)
        self.assertEqual(result["legs"]["session"]["status"], "partial")
        self.assertEqual(result["status"], "partial")

    def test_invalid_status_is_failed(self):
        result = self._run(
            {"applied": [], "conflict": [], "skipped": [], "status": "complete"}
        )
        self.assertEqual(result["legs"]["session"]["status"], "failed")
        self.assertEqual(result["status"], "partial")


class RawPlanLegBypassTests(unittest.TestCase):
    """T2-R6 P1: undeclared R/D(R) must never fall back to the artifact leg."""

    def _request(self, runtime, c1, *, key, paths=("a.txt",), dependencies=()):
        return _plan_request(
            runtime,
            list(paths),
            request_intent_key=key,
            receipt_id="rcpt-" + key,
            target={
                "seq": c1.seq,
                "root": c1.root,
                "coverage": "complete",
                "reason": "explicit",
            },
            dependencies=dependencies,
        )

    def test_required_object_missing_from_legs_is_blocked(self):
        runtime, c1, _c2 = _two_checkpoints()
        control = create_control(runtime)
        request = self._request(runtime, c1, key="p2b-raw-missing")
        request["plan"]["legs"] = {"session": [], "artifact": []}
        result = control.undo(request)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "control_version_unsupported")
        self.assertEqual(result["evidence"]["reason"], "plan_legs_invalid")
        self.assertEqual(result["evidence"]["missing"], ["a.txt"])
        self.assertEqual(runtime.fs.files["a.txt"], b"newer-a")
        runtime.close()

    def test_dependency_missing_from_legs_is_blocked(self):
        runtime, c1, _c2 = _two_checkpoints()
        control = create_control(runtime)
        request = self._request(
            runtime, c1, key="p2b-raw-dep", paths=(), dependencies=("dep_1",)
        )
        request["plan"]["legs"] = {"session": [], "artifact": []}
        result = control.undo(request)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["evidence"]["missing"], ["dep_1"])
        runtime.close()

    def test_overlapping_legs_are_blocked(self):
        runtime, c1, _c2 = _two_checkpoints()
        control = create_control(runtime)
        request = self._request(runtime, c1, key="p2b-raw-overlap")
        request["plan"]["legs"] = {"session": ["a.txt"], "artifact": ["a.txt"]}
        result = control.undo(request)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["evidence"]["overlap"], ["a.txt"])
        self.assertEqual(runtime.fs.files["a.txt"], b"newer-a")
        runtime.close()

    def test_recovery_raw_plan_missing_legs_is_blocked_before_begin(self):
        runtime, c1, _c2 = _two_checkpoints()
        control = create_control(runtime)
        request = self._request(runtime, c1, key="p2b-raw-recovery")
        request["profile"] = "recovery"
        request["plan"]["v"] = "eureka.recovery.plan/1"
        request["plan"]["recovery"] = {
            "reason": "incident",
            "authority": "guard",
            "quarantine": False,
        }
        request["plan"]["legs"] = {"session": [], "artifact": []}
        result = control.recovery(request)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["evidence"]["reason"], "plan_legs_invalid")
        self.assertFalse(getattr(runtime, "recovery_in_progress", False))
        self.assertEqual(runtime.fs.files["a.txt"], b"newer-a")
        runtime.close()


class ArtifactOnlyRegressionTests(unittest.TestCase):
    def test_artifact_only_plan_does_not_touch_session_executor(self):
        runtime, _c1, _c2 = _two_checkpoints()
        session = RecordingSessionLeg("ok")
        control = create_control(runtime, session_executor=session)
        request = _plan_request(
            runtime,
            ["a.txt"],
            request_intent_key="p2b-artifact-only",
            receipt_id="rcpt-artifact-only",
        )
        result = control.undo(request)
        self.assertEqual(session.calls, [])
        self.assertEqual(result["legs"]["session"]["status"], "ok")
        self.assertEqual(result["legs"]["artifact"]["status"], "ok")
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["applied"], ["a.txt"])


if __name__ == "__main__":
    unittest.main()
