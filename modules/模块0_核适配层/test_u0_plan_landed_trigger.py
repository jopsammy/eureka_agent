# -*- coding: utf-8 -*-
"""U0 f25 EV-PLAN-LANDED → GN-004 条件加载自动触发单测（2026-11-04）。

覆盖：
1. 计划落盘（.eureka/specs/<task>/ 五锚）→ 自动触发既有 GN-004 上交通道；
2. 普通代码写 / 非计划对象 → 不触发；
3. 治理子会话（GN-004/Homura/Geass）写入 → 不触发（防自触发）；
4. kill-switch / TR-BLOCKED / 红先证（缺锚不触发）。
"""

import os
import shutil
import sys
import tempfile
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块2_状态投影引擎.u2_checkpoint_detection as u2_detection  # noqa: E402


_ANCHOR_TEXT = {
    "spec.md": "# spec\n三值状态：未闭合\nFC1 判据\n",
    "topology.md": "# topology\n矩阵 冲突图 独立集 调度 未闭合\n",
    "tasks.md": "# tasks\n工程过程 交接状态 最终结果 未闭合\n",
    "checklist.md": "# checklist\n判据 证据 工程过程 交接状态 最终结果 未闭合\n",
    "note.md": "# note\n工程过程 交接状态 最终结果 未闭合\n",
}


class _MemoryLedger:
    def __init__(self) -> None:
        self.events = []

    def replay(self, checkpoint_ref: str):
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        self.events.append(event)


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _tool_event(path: str, session_id: str = "ses_test", ev_id: str = "evt") -> dict:
    return {
        "id": ev_id,
        "type": "session.next.tool.success",
        "data": {
            "sessionID": session_id,
            "tool": "write",
            "input": {"filePath": path},
        },
    }


class PlanLandedTriggerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="u0_plan_landed_")
        self.task_dir = os.path.join(self.root, ".eureka", "specs", "task-a")
        self.ledger = _MemoryLedger()
        self.calls = []
        gov.configure(
            stage_id="S2",
            anchors_dir=os.path.join(self.root, "anchors"),
            homura_mode="direct",
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()
        gov.configure_plan_landed(
            enabled=True,
            project_root=self.root,
            dispatch_fn=self._dispatch,
        )
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功")

    def tearDown(self) -> None:
        gov._SPAWN_TOKEN_BY_CHILD.pop("ses_gn", None)
        gov.configure_plan_landed(
            enabled=None,
            project_root=gov._PROJECT_ROOT,
            dispatch_fn=None,
            detector=None,
        )
        gov._STATE["plan_landed_dispatch_fn"] = None
        gov._STATE["ledger"] = None
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()
        shutil.rmtree(self.root, ignore_errors=True)

    def _dispatch(self, record, session_id) -> None:
        self.calls.append((record, session_id))

    def _write_anchors(self, names=None) -> None:
        for name, text in _ANCHOR_TEXT.items():
            if names is None or name in names:
                _write(os.path.join(self.task_dir, name), text)

    def test_plan_landed_triggers_gn004_channel(self) -> None:
        self._write_anchors()
        gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "note.md")))
        self.assertEqual(len(self.calls), 1)
        record, session_id = self.calls[0]
        self.assertEqual(session_id, "ses_test")
        self.assertEqual(record["trigger_type"], "TR-T1-FULL")
        self.assertEqual(record["task"], "task-a")
        self.assertEqual(record["event"], "EV-PLAN-LANDED")
        self.assertTrue(any(
            e.get("checkpoint_ref") == "f25-plan-landed:task-a"
            and e.get("source") == "系统自动"
            for e in self.ledger.events
        ))

    def test_ordinary_code_write_does_not_trigger(self) -> None:
        self._write_anchors()
        gov.feed_kernel_event(_tool_event(os.path.join(self.root, "src", "app.py")))
        self.assertEqual(self.calls, [])

    def test_governance_child_session_does_not_trigger(self) -> None:
        self._write_anchors()
        gov._SPAWN_TOKEN_BY_CHILD["ses_gn"] = "tok"
        gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "note.md"), session_id="ses_gn"))
        self.assertEqual(self.calls, [])

    def test_kill_switch_disables_trigger(self) -> None:
        self._write_anchors()
        gov.configure_plan_landed(enabled=False)
        gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "note.md")))
        self.assertEqual(self.calls, [])

    def test_blocked_does_not_dispatch(self) -> None:
        self._write_anchors()
        _write(
            os.path.join(self.task_dir, "topology.md"),
            "# topology\n矩阵 冲突图 调度 未闭合\n",
        )
        gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "note.md")))
        self.assertEqual(self.calls, [])
        self.assertTrue(any(
            "TR-BLOCKED" in str(e.get("decision")) for e in self.ledger.events
        ))

    def test_redfirst_missing_anchor_not_triggered(self) -> None:
        self._write_anchors({"spec.md"})
        gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "spec.md")))
        self.assertEqual(self.calls, [])

    def test_default_thread_path_calls_submit_governance(self) -> None:
        """生产缺省路径：dispatch_fn=None → 后台线程调用既有 submit_governance。"""
        import time

        from 模块3_控制面闸门 import madoka_orchestrator as mo

        submitted = []
        original = gov.submit_governance
        gov.submit_governance = lambda payload, sid: submitted.append((payload, sid)) or {"ok": True}
        try:
            gov._STATE["plan_landed_dispatch_fn"] = None
            self._write_anchors()
            gov.feed_kernel_event(_tool_event(os.path.join(self.task_dir, "note.md")))
            for _ in range(40):
                if submitted:
                    break
                time.sleep(0.05)
        finally:
            gov.submit_governance = original
        self.assertEqual(len(submitted), 1)
        payload, sid = submitted[0]
        self.assertEqual(sid, "ses_test")
        self.assertEqual(payload["submission_type"], "GN-004")
        self.assertEqual(mo.validate_submission(payload), [])

    def test_payload_uses_existing_gn004_channel(self) -> None:
        self._write_anchors()
        record = {
            "event": "EV-PLAN-LANDED",
            "task": "task-a",
            "task_dir": self.task_dir,
            "trigger_type": "TR-T1-FULL",
            "content_fingerprint": "sha256:abc",
            "anchor_files": ["spec.md", "topology.md", "tasks.md", "checklist.md", "note.md"],
        }
        payload = gov._build_plan_landed_payload(record, "ses_test")
        self.assertEqual(payload["submission_type"], "GN-004")
        self.assertTrue(payload["skip_human_review"])
        self.assertIn("审查对象", payload["what"])
        self.assertTrue(payload["target"].endswith(os.path.join("specs", "task-a")))
        self.assertEqual(len(payload["evidence_refs"]), 5)


if __name__ == "__main__":
    unittest.main()
