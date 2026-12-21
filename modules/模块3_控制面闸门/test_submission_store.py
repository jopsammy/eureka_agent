# -*- coding: utf-8 -*-
"""Madoka 私有 submission 事务账本测试。"""

import tempfile
import unittest
from pathlib import Path

from 模块3_控制面闸门.submission_store import SubmissionStore, SubmissionStoreError


def _payload(submission_id: str = "sub_1", **overrides: str) -> dict:
    payload = {
        "submission_id": submission_id,
        "submission_type": "contract",
        "target": "sandbox/public/example.json",
        "what": "写入测试内容",
    }
    payload.update(overrides)
    return payload


class SubmissionStoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.events_path = str(Path(self.temp_dir.name) / "submission_events.jsonl")
        self.store = SubmissionStore(self.events_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_find_by_session_id_filters_and_replays(self) -> None:
        """缺口②（2026-08-24）：按发起会话列出投影，旧账本回放兼容（无 session_id 不匹配）。"""
        self.store.submit(_payload(), session_id="ses_a")
        self.store.submit(_payload("sub_2"), session_id="ses_b")
        self.store.submit(_payload("sub_3"))  # 旧式无 session_id

        items = self.store.find_by_session_id("ses_a")
        self.assertEqual([i["submission_id"] for i in items], ["sub_1"])
        self.assertEqual(self.store.find_by_session_id("ses_nope"), [])

        # 回放后仍可查（事件源重建投影）
        restored = SubmissionStore(self.events_path)
        self.assertEqual(
            [i["submission_id"] for i in restored.find_by_session_id("ses_b")], ["sub_2"]
        )

    def test_rebuilds_projection_and_preserves_terminal_result(self) -> None:
        self.store.submit(_payload())
        self.store.ask_question("sub_1")
        self.store.decide("sub_1", "allow", "批准")
        self.store.dispatch_started("sub_1", "geass", "child_1")
        self.store.execution_started("sub_1")
        completed = self.store.report_execution("sub_1", True, ["md5:abc"])

        restored = SubmissionStore(self.events_path).snapshot("sub_1")
        self.assertEqual(completed["status"], "execution_succeeded")
        self.assertEqual(restored["dispatch"]["agent"], "geass")
        self.assertEqual(restored["execution"]["evidence"], ["md5:abc"])

    def test_same_id_same_content_is_idempotent_and_different_content_rejected(self) -> None:
        first = self.store.submit(_payload())
        second = self.store.submit(_payload())
        self.assertEqual(first["version"], second["version"])
        with self.assertRaises(SubmissionStoreError):
            self.store.submit(_payload(what="不同内容"))

    def test_recovery_does_not_redispatch(self) -> None:
        self.store.submit(_payload())
        self.store.ask_question("sub_1")
        self.store.decide("sub_1", "allow")
        self.store.dispatch_started("sub_1", "geass", "child_1")
        self.store.recover_unconfirmed()
        self.assertEqual(self.store.snapshot("sub_1")["status"], "recovery_required")

    def test_success_requires_execution_started(self) -> None:
        self.store.submit(_payload())
        self.store.ask_question("sub_1")
        self.store.decide("sub_1", "allow")
        self.store.dispatch_started("sub_1", "geass", "child_1")
        with self.assertRaises(SubmissionStoreError):
            self.store.report_execution("sub_1", True)

    def test_recovery_required_settles_execution_failed_only(self) -> None:
        """recovery_required 唯一出口是按事实结算 execution_failed，不允许直接成功。"""
        self.store.submit(_payload())
        self.store.ask_question("sub_1")
        self.store.decide("sub_1", "allow")
        self.store.dispatch_started("sub_1", "geass", "child_1")
        self.store.execution_started("sub_1")
        self.store.recover_unconfirmed()
        self.assertEqual(self.store.snapshot("sub_1")["status"], "recovery_required")

        with self.assertRaises(SubmissionStoreError):
            self.store.report_execution("sub_1", True)

        settled = self.store.report_execution("sub_1", False, error="子会话静默终止，目标未写入")
        self.assertEqual(settled["status"], "execution_failed")
        self.assertEqual(settled["execution"]["error"], "子会话静默终止，目标未写入")


if __name__ == "__main__":
    unittest.main()
