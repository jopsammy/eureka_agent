# -*- coding: utf-8 -*-
"""submission 账本加载鲁棒性测试（f42 7G-2，2026-11-27）。

覆盖四情形（同 seq 重复 / seq 跳号 / 终态后非终态 / 未知事件类型）+ 坏 JSON、
幂等、真账本只读副本交叉校验、桥侧 fail-soft 不终止服务。

红先证两跑：同一 fixture 下 strict=True（旧逻辑）必抛 SubmissionStoreError，
默认 tolerant 必加载成功且折叠到权威事件。
"""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from 模块3_控制面闸门.submission_store import SubmissionStore, SubmissionStoreError

REAL_LEDGER = (
    Path(__file__).resolve().parent / "data" / "submission_events.jsonl"
)


def _accepted_payload(submission_id: str) -> dict:
    return {
        "payload": {"submission_id": submission_id, "submission_type": "contract"},
        "content_hash": "fixture-hash",
        "session_id": "",
        "wait": False,
    }


def _event(submission_id: str, sequence: int, event_type: str, payload=None) -> dict:
    return {
        "event_id": "ev-%s-%s" % (submission_id, sequence),
        "submission_id": submission_id,
        "sequence": sequence,
        "occurred_at": "2026-11-27T00:00:%02d+08:00" % min(sequence, 59),
        "source": "test",
        "expected_version": sequence - 1,
        "event_type": event_type,
        "payload": payload or {},
    }


def _happy_path(submission_id: str) -> list:
    return [
        _event(submission_id, 1, "accepted", _accepted_payload(submission_id)),
        _event(submission_id, 2, "question_asked"),
        _event(submission_id, 3, "human_approved", {"decision": "allow", "rationale": "", "decision_id": "d1"}),
        _event(submission_id, 4, "dispatch_started", {"agent": "g", "child_session_id": "c1", "baseline": {}}),
        _event(submission_id, 5, "execution_started"),
    ]


class _LedgerFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.events_path = str(Path(self.temp_dir.name) / "submission_events.jsonl")
        self.repair_log_path = str(Path(self.temp_dir.name) / "submission_repairs.jsonl")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write_raw(self, lines: list) -> None:
        with open(self.events_path, "w", encoding="utf-8", newline="\n") as handle:
            for line in lines:
                if isinstance(line, dict):
                    handle.write(json.dumps(line, ensure_ascii=False) + "\n")
                else:
                    handle.write(str(line) + "\n")

    def _read_repairs(self) -> list:
        if not os.path.isfile(self.repair_log_path):
            return []
        with open(self.repair_log_path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]


class DuplicateSequenceTest(_LedgerFixture):
    def test_duplicate_sequence_terminal_wins_with_red_first(self) -> None:
        """(a) 同 seq 重复：终态优先；旧逻辑（strict）必崩，新逻辑折叠到终态。"""
        sid = "dup-terminal"
        lines = _happy_path(sid) + [
            _event(sid, 6, "recovery_required"),
            _event(sid, 6, "execution_succeeded", {"evidence": ["md5:abc"], "error": ""}),
        ]
        self._write_raw(lines)

        # RED：旧逻辑（strict）必抛「事件序列不连续」。
        with self.assertRaises(SubmissionStoreError):
            SubmissionStore(self.events_path, strict=True)

        # GREEN：容错折叠，权威事件 = 后写入的终态 execution_succeeded。
        store = SubmissionStore(self.events_path)
        snap = store.snapshot(sid)
        self.assertEqual(snap["status"], "execution_succeeded")
        self.assertEqual(snap["version"], 6)
        self.assertEqual(snap["execution"]["evidence"], ["md5:abc"])
        self.assertEqual(store.load_report["repair_kinds"].get("duplicate_sequence"), 1)

        repairs = self._read_repairs()
        self.assertEqual(len(repairs), 1)
        self.assertEqual(repairs[0]["entry_type"], "ledger_repair")
        self.assertEqual(repairs[0]["kind"], "duplicate_sequence")
        self.assertEqual(repairs[0]["line"], 6)  # 被取代的 recovery_required 物理行号
        self.assertEqual(repairs[0]["sequence"], 6)
        self.assertEqual(repairs[0]["ledger_sha256"], store.load_report["ledger_sha256"])

    def test_duplicate_sequence_non_terminal_last_write_wins(self) -> None:
        """(a) 非终态之间取最后写入。"""
        sid = "dup-nonterm"
        self._write_raw([
            _event(sid, 1, "accepted", _accepted_payload(sid)),
            _event(sid, 2, "question_asked"),
            _event(sid, 2, "question_asked"),
        ])
        store = SubmissionStore(self.events_path)
        snap = store.snapshot(sid)
        self.assertEqual(snap["status"], "awaiting_human")
        self.assertEqual(snap["version"], 2)
        self.assertEqual(store.load_report["repair_kinds"].get("duplicate_sequence"), 1)


class SequenceGapTest(_LedgerFixture):
    def test_sequence_gap_absorbed_and_logged(self) -> None:
        """(b) seq 跳号：不伪造缺失事件，按账本自报 seq 吸收并留痕。"""
        sid = "gap"
        self._write_raw([
            _event(sid, 1, "accepted", _accepted_payload(sid)),
            _event(sid, 2, "question_asked"),
            _event(sid, 4, "human_approved", {"decision": "allow"}),
            _event(sid, 5, "dispatch_started", {"agent": "g", "child_session_id": "c1"}),
        ])
        with self.assertRaises(SubmissionStoreError):
            SubmissionStore(self.events_path, strict=True)
        store = SubmissionStore(self.events_path)
        snap = store.snapshot(sid)
        self.assertEqual(snap["status"], "dispatching")
        self.assertEqual(snap["version"], 5)
        self.assertEqual(store.load_report["repair_kinds"].get("sequence_gap"), 1)


class TerminalRegressionTest(_LedgerFixture):
    def test_terminal_then_non_terminal_dropped(self) -> None:
        """(c) 终态后再出现非终态：终态权威、不可逆 → 丢弃并留痕。"""
        sid = "term-regress"
        self._write_raw([
            _event(sid, 1, "accepted", _accepted_payload(sid)),
            _event(sid, 2, "question_asked"),
            _event(sid, 3, "human_rejected", {"decision": "deny"}),
            _event(sid, 4, "question_asked"),
        ])
        store = SubmissionStore(self.events_path)
        snap = store.snapshot(sid)
        self.assertEqual(snap["status"], "rejected")
        self.assertEqual(snap["version"], 3)
        self.assertEqual(store.load_report["repair_kinds"].get("terminal_regression"), 1)


class UnknownEventTypeTest(_LedgerFixture):
    def test_unknown_event_type_absorbed(self) -> None:
        """(d) 未知事件类型：不解释语义、不改变状态，仅吸收 seq。"""
        sid = "unknown-type"
        self._write_raw([
            _event(sid, 1, "accepted", _accepted_payload(sid)),
            _event(sid, 2, "future_event_v9"),
            _event(sid, 3, "question_asked"),
        ])
        with self.assertRaises(SubmissionStoreError):
            SubmissionStore(self.events_path, strict=True)
        store = SubmissionStore(self.events_path)
        snap = store.snapshot(sid)
        self.assertEqual(snap["status"], "awaiting_human")
        self.assertEqual(snap["version"], 3)
        self.assertEqual(store.load_report["repair_kinds"].get("unknown_event_type"), 1)


class CorruptJsonTest(_LedgerFixture):
    def test_corrupt_json_skipped_and_logged(self) -> None:
        """(e) 坏 JSON：跳过该行，后续事件继续回放。"""
        sid = "bad-json"
        self._write_raw([
            _event(sid, 1, "accepted", _accepted_payload(sid)),
            "{not valid json",
            _event(sid, 2, "question_asked"),
        ])
        store = SubmissionStore(self.events_path)
        self.assertEqual(store.snapshot(sid)["status"], "awaiting_human")
        self.assertEqual(store.load_report["repair_kinds"].get("corrupt_json"), 1)


class IdempotencyTest(_LedgerFixture):
    def test_repeated_load_same_projection_and_no_duplicate_repairs(self) -> None:
        sid = "idem"
        self._write_raw(_happy_path(sid) + [
            _event(sid, 6, "recovery_required"),
            _event(sid, 6, "execution_succeeded", {"evidence": [], "error": ""}),
        ])
        first = SubmissionStore(self.events_path)
        repairs_after_first = len(self._read_repairs())
        second = SubmissionStore(self.events_path)
        self.assertEqual(first._projection, second._projection)
        self.assertEqual(len(self._read_repairs()), repairs_after_first)
        self.assertEqual(second.load_report["repairs"], 1)


class RealLedgerCrossCheckTest(unittest.TestCase):
    TARGET = "gn004-prokaryon-lease-heartbeat-20261127-01"

    def _pre_repair_source(self):
        """优先用 7G-1 手工修复前的真账本备份；否则从当前账本重建重复行。"""
        backup = Path(str(REAL_LEDGER) + ".bak_20261127_pre_repair")
        if backup.is_file():
            return backup
        if not REAL_LEDGER.is_file():
            return None
        target = self.TARGET
        lines = REAL_LEDGER.read_text(encoding="utf-8").splitlines()
        seen_terminal = False
        for line in lines:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("submission_id") == target and event.get("event_type") == "execution_succeeded":
                seen_terminal = True
                break
        if not seen_terminal:
            return None
        rebuilt = []
        inserted = False
        for line in lines:
            rebuilt.append(line)
            if inserted or not line.strip():
                continue
            event = json.loads(line)
            if (
                event.get("submission_id") == target
                and event.get("sequence") == 5
                and event.get("event_type") == "execution_started"
            ):
                rebuilt.append(json.dumps(_event(target, 6, "recovery_required"), ensure_ascii=False))
                inserted = True
        if not inserted:
            return None
        tmp = tempfile.NamedTemporaryFile(
            "w", delete=False, suffix=".jsonl", encoding="utf-8", newline="\n"
        )
        try:
            tmp.write("\n".join(rebuilt) + "\n")
        finally:
            tmp.close()
        self.addCleanup(lambda: os.path.isfile(tmp.name) and os.remove(tmp.name))
        return Path(tmp.name)

    def _manual_delete_source(self, pre_repair: Path) -> Path:
        """与 pre_repair 配对的「7G-1 手工删除被取代行」账本。

        优先冻结的 post_repair 备份（独立手工修复产物）；若 pre_repair 是由当前账本
        重建的临时副本，或 post 备份缺失，则退回当前活账本——此时两侧同源，比较粒度
        为折叠侧出现的 submission，不受活账本后续合法追加影响。
        """
        pre_backup = Path(str(REAL_LEDGER) + ".bak_20261127_pre_repair")
        post_backup = Path(str(REAL_LEDGER) + ".bak_20261127_post_repair")
        if Path(pre_repair) == pre_backup and post_backup.is_file():
            return post_backup
        return Path(REAL_LEDGER)

    def test_copy_fold_equals_manual_delete_of_duplicate(self) -> None:
        """真账本副本交叉校验：容错折叠结果 == 7G-1 手工删除被取代行的结果。

        比较粒度 = 折叠侧出现的 submission：活账本在快照之后合法追加的新提交
        不属于本不变量，不得让全投影相等断言随之分叉（原口径脆弱点）。
        """
        pre_repair = self._pre_repair_source()
        if pre_repair is None or not REAL_LEDGER.is_file():
            self.skipTest("缺少可用的真账本 / 修复前副本")
        manual_source = self._manual_delete_source(pre_repair)
        with tempfile.TemporaryDirectory() as tmp:
            path_fold = os.path.join(tmp, "fold.jsonl")
            path_manual = os.path.join(tmp, "manual.jsonl")
            shutil.copyfile(str(pre_repair), path_fold)
            shutil.copyfile(str(manual_source), path_manual)

            folded = SubmissionStore(path_fold)
            manual = SubmissionStore(path_manual, strict=True)
            fold_ids = set(folded._projection)
            self.assertTrue(fold_ids <= set(manual._projection))
            for submission_id in fold_ids:
                self.assertEqual(
                    folded._projection[submission_id],
                    manual._projection[submission_id],
                    "折叠投影与手工删除结果不一致：%s" % submission_id,
                )
            snap = folded.snapshot(self.TARGET)
            self.assertEqual(snap["status"], "execution_succeeded")
            self.assertEqual(snap["version"], 6)
            self.assertGreaterEqual(
                folded.load_report["repair_kinds"].get("duplicate_sequence", 0), 1
            )

        # 活账本仍须严格可加载：手工修复已生效且后续无新增序列损坏。
        SubmissionStore(str(REAL_LEDGER), strict=True)


class ConsumerFailSoftTest(_LedgerFixture):
    def test_ledger_load_failure_degrades_without_killing_service(self) -> None:
        """账本加载失败 ⇒ 治理面降级可见，调用方收到显式错误，进程存活。"""
        import 模块0_核适配层.u0_governance_consumer as gov

        try:
            gov._SUBMISSION_STORE = None
            gov._SUBMISSION_STORE_ERROR = None
            with mock.patch(
                "模块3_控制面闸门.submission_store.SubmissionStore",
                side_effect=RuntimeError("ledger boom"),
            ):
                with self.assertRaises(Exception):
                    gov._submission_store()
            health = gov.submission_ledger_health()
            self.assertTrue(health["degraded"])
            self.assertIn("ledger boom", health["reason"])
            # 失败结果被缓存：再次调用仍显式失败，不重复加载、不破坏进程
            with self.assertRaises(Exception):
                gov._submission_store()
        finally:
            gov.reset_submission_store(self.events_path)
        self.assertFalse(gov.submission_ledger_health()["degraded"])


if __name__ == "__main__":
    unittest.main()
