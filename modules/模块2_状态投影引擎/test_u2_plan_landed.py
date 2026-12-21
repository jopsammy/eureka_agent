# -*- coding: utf-8 -*-
"""U2 EV-PLAN-LANDED 检测单测（f25 K6 runtime，2026-11-04）。

覆盖：
1. 五锚齐备 → TR-T1-FULL（可触发）；
2. 普通代码写 / _template / 越界 → 不产事件；
3. 仅 spec+tasks → TR-T1-LITE；
4. 五锚齐但 C3 结构缺失 → TR-BLOCKED（不触发）；
5. C5 同指纹去重 / 内容变化再触发；
6. 红先证：同一判定器在缺 note 时不得判 FULL（判据非恒真）。
"""

import os
import shutil
import sys
import tempfile
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块2_状态投影引擎.u2_plan_landed import (  # noqa: E402
    TRIGGER_BLOCKED,
    TRIGGER_T1_FULL,
    TRIGGER_T1_LITE,
    PlanLandedDetector,
    evaluate_plan_landed,
)


_ANCHOR_TEXT = {
    "spec.md": "# spec\n三值状态：未闭合\nFC1 判据\n",
    "topology.md": "# topology\n矩阵 冲突图 独立集 调度 未闭合\n",
    "tasks.md": "# tasks\n工程过程 交接状态 最终结果 未闭合\n",
    "checklist.md": "# checklist\n判据 证据 工程过程 交接状态 最终结果 未闭合\n",
    "note.md": "# note\n工程过程 交接状态 最终结果 未闭合\n",
}


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _write_event(path: str, session_id: str = "ses_test", ev_id: str = "evt") -> dict:
    return {
        "id": ev_id,
        "type": "session.next.tool.success",
        "data": {
            "sessionID": session_id,
            "tool": "write",
            "input": {"filePath": path},
        },
    }


class PlanLandedDetectorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="u2_plan_landed_")
        self.task_dir = os.path.join(self.root, ".eureka", "specs", "task-a")
        self.detector = PlanLandedDetector(self.root)

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def _write_anchors(self, names=None) -> None:
        for name, text in _ANCHOR_TEXT.items():
            if names is None or name in names:
                _write(os.path.join(self.task_dir, name), text)

    def test_full_plan_landed_triggers(self) -> None:
        records = []
        for idx, name in enumerate(("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md")):
            self._write_anchors({name})
            record = self.detector.observe(
                _write_event(os.path.join(self.task_dir, name), ev_id="evt_%d" % idx)
            )
            if record:
                records.append(record)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["event"], "EV-PLAN-LANDED")
        self.assertEqual(record["trigger_type"], TRIGGER_T1_FULL)
        self.assertTrue(record["observation_action_occurred"])
        self.assertEqual(record["task"], "task-a")
        self.assertEqual(len(record["anchor_files"]), 5)
        self.assertTrue(record["content_fingerprint"].startswith("sha256:"))

    def test_ordinary_code_write_does_not_trigger(self) -> None:
        self._write_anchors()
        record = self.detector.observe(_write_event(os.path.join(self.root, "src", "app.py")))
        self.assertIsNone(record)

    def test_template_dir_excluded(self) -> None:
        template = os.path.join(self.root, ".eureka", "specs", "_template")
        self._write_anchors()
        record = self.detector.observe(_write_event(os.path.join(template, "spec.md")))
        self.assertIsNone(record)

    def test_out_of_root_write_ignored(self) -> None:
        outside = os.path.join(os.path.dirname(self.root), "elsewhere", "spec.md")
        record = self.detector.observe(_write_event(outside))
        self.assertIsNone(record)

    def test_spec_tasks_only_is_lite(self) -> None:
        _write(
            os.path.join(self.task_dir, "spec.md"),
            "# spec\n| 分级 | L1 |\n三值状态：未闭合\nFC1 判据\n",
        )
        _write(os.path.join(self.task_dir, "tasks.md"), _ANCHOR_TEXT["tasks.md"])
        record = self.detector.observe(_write_event(os.path.join(self.task_dir, "tasks.md")))
        self.assertIsNotNone(record)
        self.assertEqual(record["trigger_type"], TRIGGER_T1_LITE)
        self.assertEqual(record["declared_level"], "L1")

    def test_l2_partial_is_not_triggered(self) -> None:
        """L2 中间态（spec+tasks 先落）不得提前触发 LITE。"""
        _write(
            os.path.join(self.task_dir, "spec.md"),
            "# spec\n| 分级 | L2 |\n三值状态：未闭合\nFC1 判据\n",
        )
        _write(os.path.join(self.task_dir, "tasks.md"), _ANCHOR_TEXT["tasks.md"])
        record = self.detector.observe(_write_event(os.path.join(self.task_dir, "tasks.md")))
        self.assertIsNone(record)

    def test_c3_missing_is_blocked(self) -> None:
        self._write_anchors()
        _write(
            os.path.join(self.task_dir, "topology.md"),
            "# topology\n矩阵 冲突图 调度 未闭合\n",
        )
        record = self.detector.observe(_write_event(os.path.join(self.task_dir, "note.md")))
        self.assertIsNotNone(record)
        self.assertEqual(record["trigger_type"], TRIGGER_BLOCKED)
        self.assertIn("topology.md:独立集", record["c3_missing"])

    def test_dedup_same_fingerprint(self) -> None:
        self._write_anchors()
        first = self.detector.observe(_write_event(os.path.join(self.task_dir, "note.md"), ev_id="e1"))
        second = self.detector.observe(_write_event(os.path.join(self.task_dir, "note.md"), ev_id="e2"))
        self.assertIsNotNone(first)
        self.assertIsNone(second)

    def test_content_change_retriggers(self) -> None:
        self._write_anchors()
        first = self.detector.observe(_write_event(os.path.join(self.task_dir, "note.md"), ev_id="e1"))
        self.assertIsNotNone(first)
        _write(os.path.join(self.task_dir, "note.md"), _ANCHOR_TEXT["note.md"] + "追加\n")
        second = self.detector.observe(_write_event(os.path.join(self.task_dir, "note.md"), ev_id="e2"))
        self.assertIsNotNone(second)
        self.assertNotEqual(first["content_fingerprint"], second["content_fingerprint"])

    def test_redfirst_missing_note_must_not_be_full(self) -> None:
        """红先证：缺 note 时同一判定器不得判 FULL（判据有区分力）。"""
        self._write_anchors({"spec.md", "topology.md", "tasks.md", "checklist.md"})
        record = evaluate_plan_landed(self.task_dir, session_id="ses_test")
        self.assertNotEqual(record["trigger_type"], TRIGGER_T1_FULL)
        self.assertEqual(record["trigger_type"], "TR-NONE")

    def test_step_ended_clears_session_writes(self) -> None:
        self._write_anchors({"spec.md"})
        self.detector.observe(_write_event(os.path.join(self.task_dir, "spec.md")))
        self.detector.observe({"type": "session.next.step.ended", "data": {"sessionID": "ses_test"}})
        self.assertEqual(self.detector._writes, {})


if __name__ == "__main__":
    unittest.main()
