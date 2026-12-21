# -*- coding: utf-8 -*-
"""L-U3：submission 终态保留 / awaiting_human TTL / 增量尾读（RED→GREEN + 合成 soak）。

红先证两跑（旧行为由回退开关逐字节复现）：
- RED：`EUREKA_SUBMISSION_RETENTION=0` ⇒ 300/3000 提交全留；`EUREKA_AWAITING_HUMAN_TTL_S=0`
  ⇒ 无超时标记；`EUREKA_DURABLE_TAIL_INCREMENTAL=0` ⇒ 每次 `_durable_tail` 全量扫（读取量随账本
  行数线性增长，2k→16k 约 8×）。
- GREEN：默认（或收紧上限）⇒ 终态有界（≤MAX / ≤TTL）；awaiting 到期只标 stale（内部派生标记 +
  计数器），**不自动拒绝**；增量尾读 append 读取量不随账本增长而劣化。
"""

import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from 模块3_控制面闸门.submission_store import SubmissionStore, SubmissionStoreError

TERMINAL = {"rejected", "execution_succeeded", "execution_failed"}


# --------------------------------------------------------------------------- fixtures

def _iso(moment: datetime) -> str:
    return moment.astimezone().isoformat()


def _payload(submission_id: str, session_id: str = "", **overrides) -> dict:
    payload = {
        "submission_id": submission_id,
        "submission_type": "contract",
        "target": "sandbox/public/example.json",
        "what": "写入测试内容 %s" % submission_id,
    }
    payload.update(overrides)
    return {
        "event_id": "ev-%s-1" % submission_id,
        "submission_id": submission_id,
        "sequence": 1,
        "occurred_at": _iso(datetime.now()),
        "source": "test",
        "expected_version": 0,
        "event_type": "accepted",
        "payload": {
            "payload": payload,
            "content_hash": "hash-%s" % submission_id,
            "session_id": session_id,
            "wait": False,
        },
    }


def _terminal_events(submission_id: str, when: datetime, session_id: str = "", kind: str = "rejected") -> list:
    """accepted → question_asked → 终态；kind ∈ rejected / execution_succeeded。"""
    accepted = _payload(submission_id, session_id=session_id)
    accepted["occurred_at"] = _iso(when)
    events = [
        accepted,
        {
            "event_id": "ev-%s-2" % submission_id,
            "submission_id": submission_id,
            "sequence": 2,
            "occurred_at": _iso(when),
            "source": "madoka",
            "expected_version": 1,
            "event_type": "question_asked",
            "payload": {},
        },
    ]
    if kind == "rejected":
        events.append({
            "event_id": "ev-%s-3" % submission_id,
            "submission_id": submission_id,
            "sequence": 3,
            "occurred_at": _iso(when),
            "source": "human",
            "expected_version": 2,
            "event_type": "human_rejected",
            "payload": {"decision": "deny", "rationale": "test", "decision_id": "d-%s" % submission_id},
        })
        return events
    if kind != "execution_succeeded":
        raise ValueError("未知终态类型: %r" % kind)
    events.append({
        "event_id": "ev-%s-3" % submission_id,
        "submission_id": submission_id,
        "sequence": 3,
        "occurred_at": _iso(when),
        "source": "human",
        "expected_version": 2,
        "event_type": "human_approved",
        "payload": {"decision": "allow", "rationale": "test", "decision_id": "d-%s" % submission_id},
    })
    rest = [
        ("dispatch_started", 4, {"agent": "geass", "child_session_id": "child-%s" % submission_id, "baseline": {}}),
        ("execution_started", 5, {}),
        ("execution_succeeded", 6, {"evidence": ["md5:ok"], "error": ""}),
    ]
    for event_type, seq, payload in rest:
        events.append({
            "event_id": "ev-%s-%s" % (submission_id, seq),
            "submission_id": submission_id,
            "sequence": seq,
            "occurred_at": _iso(when),
            "source": "governance_agent",
            "expected_version": seq - 1,
            "event_type": event_type,
            "payload": payload,
        })
    return events


def _write_ledger(path: str, events: list) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def _append_line(path: str, event: dict) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        handle.flush()


def _noise_events(count: int, prefix: str = "noise", start: int = 0) -> list:
    now = datetime.now()
    return [_payload("%s-%d" % (prefix, start + index)) for index in range(count)]


def _evidence_dir():
    raw = os.environ.get("L_U3_EVIDENCE_DIR")
    return Path(raw) if raw else None


def _sample(record: dict) -> None:
    target = _evidence_dir()
    if target is None:
        return
    target.mkdir(parents=True, exist_ok=True)
    with open(target / "samples.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------- bench

def bench_incremental(incremental: bool, seed_lines: int, iterations: int) -> dict:
    """测量增量尾读：每次 `_durable_tail` 读取字节数 / 耗时，账本由 seed_lines 增长。"""
    tmp = tempfile.TemporaryDirectory()
    try:
        path = str(Path(tmp.name) / "submission_events.jsonl")
        _write_ledger(path, _noise_events(seed_lines))
        env = {
            "EUREKA_SUBMISSION_RETENTION": "0",
            "EUREKA_AWAITING_HUMAN_TTL_S": "0",
            "EUREKA_DURABLE_TAIL_INCREMENTAL": "1" if incremental else "0",
        }
        with mock.patch.dict(os.environ, env):
            store = SubmissionStore(path)
            store._durable_tail("target")  # prime（演练一次）
            before = store.retention_metrics()["durable_bytes_read"]
            durations = []
            for index in range(iterations):
                _append_line(path, _payload("noise-%d" % (seed_lines + index)))
                started = time.perf_counter()
                store._durable_tail("target")
                durations.append(time.perf_counter() - started)
            after = store.retention_metrics()["durable_bytes_read"]
        return {
            "incremental": incremental,
            "seed_lines": seed_lines,
            "iterations": iterations,
            "bytes_per_call": (after - before) / float(iterations),
            "avg_ms": (sum(durations) / len(durations)) * 1000.0,
        }
    finally:
        tmp.cleanup()


# --------------------------------------------------------------------------- tests

class TerminalRetentionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "submission_events.jsonl")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _seed_terminals(self, count: int, when: datetime, prefix: str = "sub") -> None:
        events = []
        for index in range(count):
            events.extend(_terminal_events("%s-%d" % (prefix, index), when, kind="rejected"))
        _write_ledger(self.path, events)

    def test_red_retention_off_keeps_everything(self) -> None:
        """RED：关闭保留 ⇒ 300 / 3000 终态全部驻留投影（旧行为）。"""
        for count in (300, 3000):
            self._seed_terminals(count, datetime.now())
            with mock.patch.dict(os.environ, {
                "EUREKA_SUBMISSION_RETENTION": "0",
                "EUREKA_DURABLE_TAIL_INCREMENTAL": "0",
            }):
                store = SubmissionStore(self.path)
            metrics = store.retention_metrics()
            self.assertEqual(metrics["projection_size"], count)
            self.assertEqual(metrics["terminal_count"], count)
            self.assertEqual(metrics["evictions"], 0)
            _sample({"phase": "RED", "case": "retention_off", "count": count,
                     "projection_size": metrics["projection_size"]})

    def test_green_terminal_count_bounded(self) -> None:
        """GREEN：终态数量上限生效（3000 默认 2000；300 收紧到 100）。"""
        self._seed_terminals(3000, datetime.now())
        with mock.patch.dict(os.environ, {
            "EUREKA_SUBMISSION_TERMINAL_MAX": "2000",
            "EUREKA_SUBMISSION_TERMINAL_TTL_S": str(604800),
        }):
            store = SubmissionStore(self.path)
        metrics = store.retention_metrics()
        self.assertLessEqual(metrics["terminal_count"], 2000)
        self.assertGreaterEqual(metrics["evictions"], 1000)
        _sample({"phase": "GREEN", "case": "terminal_max_default", "seeded": 3000,
                 "terminal_count": metrics["terminal_count"], "evictions": metrics["evictions"]})

        self._seed_terminals(300, datetime.now(), prefix="small")
        with mock.patch.dict(os.environ, {
            "EUREKA_SUBMISSION_TERMINAL_MAX": "100",
            "EUREKA_SUBMISSION_TERMINAL_TTL_S": str(604800),
        }):
            small = SubmissionStore(self.path)
        small_metrics = small.retention_metrics()
        self.assertLessEqual(small_metrics["terminal_count"], 100)
        self.assertEqual(small_metrics["terminal_count"], 100)
        _sample({"phase": "GREEN", "case": "terminal_max_small", "seeded": 300,
                 "terminal_count": small_metrics["terminal_count"], "evictions": small_metrics["evictions"]})

    def test_green_terminal_ttl_bounded(self) -> None:
        """GREEN：终态时间上限（7d）生效；旧终态淘汰、新终态保留。"""
        now = datetime.now()
        events = []
        for index in range(50):
            events.extend(_terminal_events("old-%d" % index, now - timedelta(days=30), kind="rejected"))
        for index in range(50):
            events.extend(_terminal_events("new-%d" % index, now, kind="rejected"))
        _write_ledger(self.path, events)
        with mock.patch.dict(os.environ, {
            "EUREKA_SUBMISSION_TERMINAL_MAX": "2000",
            "EUREKA_SUBMISSION_TERMINAL_TTL_S": str(604800),
        }):
            store = SubmissionStore(self.path)
        metrics = store.retention_metrics()
        self.assertEqual(metrics["terminal_count"], 50)
        self.assertTrue(all("old-%d" % index not in store._projection for index in range(50)))
        self.assertTrue(all("new-%d" % index in store._projection for index in range(50)))
        # 淘汰后仍可从 durable 读到真实终态（非伪造）。
        recovered = store.get("old-0")
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered["status"], "rejected")
        _sample({"phase": "GREEN", "case": "terminal_ttl", "terminal_count": metrics["terminal_count"],
                 "recovered_status": recovered["status"]})


class AwaitingHumanTtlTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "submission_events.jsonl")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _awaiting_store(self, ttl: str) -> SubmissionStore:
        with mock.patch.dict(os.environ, {"EUREKA_AWAITING_HUMAN_TTL_S": ttl}):
            store = SubmissionStore(self.path)
            store.submit(_payload_dict("aw-1"), session_id="ses-1")
            store.ask_question("aw-1")
        return store

    def test_red_ttl_off_no_marking(self) -> None:
        """RED：关闭 awaiting TTL ⇒ 无超时标记。"""
        store = self._awaiting_store("0")
        store.sweep_retention(now=datetime.now() + timedelta(days=1))
        self.assertEqual(store.retention_metrics()["awaiting_expired"], 0)
        self.assertEqual(store.snapshot("aw-1")["status"], "awaiting_human")
        _sample({"phase": "RED", "case": "awaiting_ttl_off",
                 "awaiting_expired": store.retention_metrics()["awaiting_expired"]})

    def test_green_ttl_marks_stale_without_auto_reject(self) -> None:
        """GREEN：到期标 stale（派生标记 + 计数器），仍 awaiting_human，人类裁决入口不关闭。"""
        store = self._awaiting_store("86400")
        # 到期前不标记
        self.assertEqual(store.sweep_retention()["awaiting_expired"], 0)
        # 到期后标记（内部派生）
        result = store.sweep_retention(now=datetime.now() + timedelta(days=2))
        self.assertEqual(result["awaiting_expired"], 1)
        self.assertEqual(store.retention_metrics()["awaiting_expired"], 1)
        self.assertIn("aw-1", store.retention_metrics()["awaiting_expired_ids"])
        # 不自动拒绝：状态仍 awaiting_human
        self.assertEqual(store.snapshot("aw-1")["status"], "awaiting_human")
        # 人类仍可裁决（批准）
        self.assertEqual(store.decide("aw-1", "allow")["status"], "decision_approved")
        _sample({"phase": "GREEN", "case": "awaiting_ttl_marked",
                 "awaiting_expired": store.retention_metrics()["awaiting_expired"],
                 "post_decide_status": store.snapshot("aw-1")["status"]})


class EvictedDurableReadTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "submission_events.jsonl")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_evicted_id_falls_back_to_durable_not_fabricated(self) -> None:
        events = _terminal_events("done-1", datetime.now(), session_id="ses-x", kind="execution_succeeded")
        events.extend(_terminal_events("done-2", datetime.now(), session_id="ses-x", kind="rejected"))
        _write_ledger(self.path, events)
        before = Path(self.path).read_bytes()

        with mock.patch.dict(os.environ, {"EUREKA_SUBMISSION_TERMINAL_MAX": "0"}):
            store = SubmissionStore(self.path)
        # 全部终态被淘汰、索引登记
        self.assertEqual(store._projection, {})
        self.assertIn("done-1", store._evicted_index)
        self.assertGreaterEqual(store.retention_metrics()["evictions"], 2)

        got = store.get("done-1")
        self.assertIsNotNone(got)
        self.assertEqual(got["status"], "execution_succeeded")
        self.assertEqual(got["execution"]["evidence"], ["md5:ok"])
        self.assertEqual(got["dispatch"]["child_session_id"], "child-done-1")

        # find_by_session_id 不因淘汰而缺口
        listed = store.find_by_session_id("ses-x")
        self.assertEqual(sorted(item["submission_id"] for item in listed), ["done-1", "done-2"])

        # snapshot 也对已淘汰 id 回退（不抛）
        self.assertEqual(store.snapshot("done-2")["status"], "rejected")

        # durable 无该 id ⇒ None（不伪造）
        self.assertIsNone(store.get("does-not-exist"))
        # durable 账本本体未被改写
        self.assertEqual(Path(self.path).read_bytes(), before)
        _sample({"phase": "GREEN", "case": "evicted_durable_read", "status": got["status"],
                 "listed": 2, "fabricated_missing": store.get("does-not-exist") is None})

    def test_concurrent_read_no_half_state_during_eviction(self) -> None:
        """淘汰边界的读侧不返回半态：每条返回记录字段完整、状态合法。"""
        self._path_events = []
        for index in range(300):
            self._path_events.extend(_terminal_events("c-%d" % index, datetime.now(), kind="rejected"))
        _write_ledger(self.path, self._path_events)
        with mock.patch.dict(os.environ, {"EUREKA_SUBMISSION_TERMINAL_MAX": "20"}):
            store = SubmissionStore(self.path)

        problems = []
        deadline = time.time() + 5.0

        def reader():
            while time.time() < deadline:
                for index in range(0, 300, 17):
                    record = store.get("c-%d" % index)
                    if record is None:
                        continue
                    if not {"submission_id", "status", "version"} <= set(record):
                        problems.append(("missing_fields", record))
                    elif record["status"] not in TERMINAL:
                        problems.append(("bad_status", record))

        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        # 主线程持续追加/淘汰，制造淘汰边界
        with mock.patch.dict(os.environ, {"EUREKA_SUBMISSION_TERMINAL_MAX": "20"}):
            for index in range(300, 400):
                store.submit(_payload_dict("c-%d" % index))
                store.ask_question("c-%d" % index)
                store.decide("c-%d" % index, "deny")
        thread.join(timeout=10)
        self.assertFalse(thread.is_alive(), "读线程未在时限内结束")
        self.assertEqual(problems, [])
        _sample({"phase": "GREEN", "case": "concurrent_no_half_state", "problems": len(problems)})


class IncrementalTailTest(unittest.TestCase):
    def test_red_full_scan_scales_with_ledger(self) -> None:
        """RED：关闭增量 ⇒ 每次 `_durable_tail` 全量扫，2k→16k 读取量约 8×。"""
        small = bench_incremental(False, 2000, 40)
        large = bench_incremental(False, 16000, 40)
        ratio = large["bytes_per_call"] / max(small["bytes_per_call"], 1.0)
        _sample({"phase": "RED", "case": "incremental_off", "bytes_2k": small["bytes_per_call"],
                 "bytes_16k": large["bytes_per_call"], "ratio": ratio,
                 "ms_2k": small["avg_ms"], "ms_16k": large["avg_ms"]})
        self.assertGreater(ratio, 3.0, "关闭增量时读取量应随账本增长而增长（RED）")
        self.assertGreater(large["avg_ms"], small["avg_ms"])

    def test_green_incremental_does_not_degrade(self) -> None:
        """GREEN：增量尾读只读新增，2k/16k 读取量基本持平（not degrade）。"""
        small = bench_incremental(True, 2000, 40)
        large = bench_incremental(True, 16000, 40)
        ratio = large["bytes_per_call"] / max(small["bytes_per_call"], 1.0)
        _sample({"phase": "GREEN", "case": "incremental_on", "bytes_2k": small["bytes_per_call"],
                 "bytes_16k": large["bytes_per_call"], "ratio": ratio,
                 "ms_2k": small["avg_ms"], "ms_16k": large["avg_ms"]})
        self.assertLess(ratio, 2.0, "增量尾读不应随账本增长而显著劣化（GREEN）")


def _payload_dict(submission_id: str, **overrides) -> dict:
    payload = {
        "submission_id": submission_id,
        "submission_type": "contract",
        "target": "sandbox/public/example.json",
        "what": "写入测试内容 %s" % submission_id,
    }
    payload.update(overrides)
    return payload


if __name__ == "__main__":
    unittest.main()
