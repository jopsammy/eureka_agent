"""U1 治理事件日志——自测脚本。

覆盖闭合判据:
    1. append→replay 往返（8 字段全保留）
    2. Schema 校验生效（缺少必含字段时 append 抛 LedgerWriteError 且不写入）
    3. replay 按时间序返回
    4. 不存在的 checkpoint 抛 CheckpointNotFoundError
    5. JSONL 每行独立合法 JSON

全部测试使用临时目录（tempfile），不污染真实 data/events.jsonl。

运行方式（模块目录下）:
    python test_u1.py
"""

import json
import os
import sys
import tempfile
import unittest
import uuid

# 将模块目录加入 sys.path，便于作为脚本直接运行
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from u1_governance_ledger import (  # noqa: E402
    CheckpointNotFoundError,
    LedgerWriteError,
    ReplayError,
    _append,
    _replay,
)

_FIELDS = (
    "event_type",
    "checkpoint_ref",
    "decision",
    "rationale",
    "source",
    "closure_status",
    "id",
    "timestamp",
)


def _make_event(**overrides):
    """构造一条符合数据契约的合法治理事件（8 必含字段）。"""
    event = {
        "event_type": "permission_裁决",
        "checkpoint_ref": "ckpt-alpha",
        "decision": "批准：允许读取 workspace/config.json",
        "rationale": "该文件属公开配置，读取不涉及敏感信息",
        "source": "规则引擎",
        "closure_status": "已闭合",
        "id": str(uuid.uuid4()),
        "timestamp": "2026-08-05T12:00:00+08:00",
    }
    event.update(overrides)
    return event


class TestU1Ledger(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data_file = os.path.join(self._tmp.name, "data", "events.jsonl")

    def tearDown(self):
        self._tmp.cleanup()

    def test_append_replay_roundtrip(self):
        """闭合判据1：append→replay 往返，8 字段全保留。"""
        event = _make_event()
        _append(event, self.data_file)

        events = _replay("ckpt-alpha", self.data_file)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0], event)
        for field in _FIELDS:
            self.assertIn(field, events[0])

    def test_append_replay_roundtrip_multiple(self):
        """往返 + 多 checkpoint 隔离：不同 checkpoint 事件互不串扰。"""
        _append(_make_event(checkpoint_ref="ckpt-a"), self.data_file)
        # 2026-11-16：public schema 已删除 `审查_结论`；用允许的 permission_裁决 做往返样本。
        _append(_make_event(checkpoint_ref="ckpt-b", event_type="permission_裁决"), self.data_file)
        _append(_make_event(checkpoint_ref="ckpt-a", event_type="状态_标注"), self.data_file)

        a = _replay("ckpt-a", self.data_file)
        b = _replay("ckpt-b", self.data_file)
        self.assertEqual(len(a), 2)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["event_type"], "permission_裁决")

    def test_schema_validation_missing_field(self):
        """闭合判据2：缺少必含字段（event_type）时 append 抛 LedgerWriteError 且不写入。"""
        event = _make_event()
        del event["event_type"]
        with self.assertRaises(LedgerWriteError):
            _append(event, self.data_file)
        # 校验失败 = 未执行写入
        self.assertFalse(os.path.exists(self.data_file))

    def test_schema_validation_bad_enum(self):
        """非法枚举值（event_type/source/closure_status）被 Schema 拒绝。"""
        for bad in (
            {"event_type": "非法_类型"},
            {"source": "未知来源"},
            {"closure_status": "二值状态"},
        ):
            with self.assertRaises(LedgerWriteError):
                _append(_make_event(**bad), self.data_file)

    def test_schema_validation_bad_uuid_and_timestamp(self):
        """加固校验：非 UUID 的 id 与不可解析的 timestamp 被拒绝。"""
        with self.assertRaises(LedgerWriteError):
            _append(_make_event(id="not-a-uuid"), self.data_file)
        with self.assertRaises(LedgerWriteError):
            _append(_make_event(timestamp="2026-13-99 25:99:99"), self.data_file)

    def test_replay_sorted_by_timestamp(self):
        """闭合判据3：replay 按时间升序返回（乱序写入→有序回放）。"""
        for ts in (
            "2026-08-05T10:00:00+08:00",
            "2026-08-04T09:00:00+08:00",
            "2026-08-05T08:00:00+08:00",
        ):
            _append(_make_event(checkpoint_ref="ckpt-time", timestamp=ts), self.data_file)

        events = _replay("ckpt-time", self.data_file)
        stamps = [e["timestamp"] for e in events]
        self.assertEqual(
            stamps,
            [
                "2026-08-04T09:00:00+08:00",
                "2026-08-05T08:00:00+08:00",
                "2026-08-05T10:00:00+08:00",
            ],
        )

    def test_replay_cross_timezone_sort(self):
        """跨时区时间戳按绝对时刻排序（+08:00 与 UTC 混排）。"""
        _append(
            _make_event(checkpoint_ref="ckpt-tz", timestamp="2026-08-05T04:00:00+00:00"),
            self.data_file,
        )
        _append(
            _make_event(checkpoint_ref="ckpt-tz", timestamp="2026-08-05T09:00:00+08:00"),
            self.data_file,
        )
        _append(
            _make_event(checkpoint_ref="ckpt-tz", timestamp="2026-08-05T08:00:00+08:00"),
            self.data_file,
        )
        events = _replay("ckpt-tz", self.data_file)
        # 按绝对时刻升序：08:00(+08)=UTC 00:00 < 09:00(+08)=UTC 01:00 < 04:00(UTC)
        # 注意字符串序（04:00 < 08:00 < 09:00）与绝对时刻序不同，此处证明实现
        # 不是按字符串排序，而是按绝对时刻排序。
        self.assertEqual(
            [e["timestamp"] for e in events],
            [
                "2026-08-05T08:00:00+08:00",
                "2026-08-05T09:00:00+08:00",
                "2026-08-05T04:00:00+00:00",
            ],
        )

    def test_checkpoint_not_found(self):
        """闭合判据4：不存在的 checkpoint 抛 CheckpointNotFoundError。"""
        _append(_make_event(), self.data_file)
        with self.assertRaises(CheckpointNotFoundError):
            _replay("ckpt-不存在", self.data_file)

    def test_checkpoint_not_found_empty_log(self):
        """日志文件不存在同样视为 checkpoint 无记录。"""
        with self.assertRaises(CheckpointNotFoundError):
            _replay("ckpt-x", os.path.join(self._tmp.name, "no_such.jsonl"))

    def test_checkpoint_ref_empty_string(self):
        """checkpoint_ref 为空字符串合法（事件不指向任何 checkpoint）。"""
        _append(_make_event(checkpoint_ref=""), self.data_file)
        events = _replay("", self.data_file)
        self.assertEqual(len(events), 1)

    def test_jsonl_format(self):
        """闭合判据5：JSONL 每行独立合法 JSON，可逐行读取。"""
        _append(_make_event(), self.data_file)
        _append(_make_event(event_type="契约_违规", decision="违反契约"), self.data_file)

        with open(self.data_file, "r", encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]

        self.assertEqual(len(lines), 2)
        for line in lines:
            obj = json.loads(line)  # 每行必须是独立合法 JSON
            self.assertIsInstance(obj, dict)
            self.assertEqual(set(obj.keys()), set(_FIELDS))

    def test_replay_corrupted_line_raises(self):
        """日志损坏（非法 JSON 行）抛 ReplayError。"""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, "w", encoding="utf-8") as f:
            f.write('{"checkpoint_ref": "broken"\n')
        with self.assertRaises(ReplayError):
            _replay("ckpt-alpha", self.data_file)

    def test_append_is_append_only(self):
        """append-only 语义：追加两条后旧条目不被覆盖。"""
        first = _make_event(decision="第一次决策")
        second = _make_event(decision="第二次决策")
        _append(first, self.data_file)
        _append(second, self.data_file)

        events = _replay("ckpt-alpha", self.data_file)
        self.assertEqual([e["decision"] for e in events], ["第一次决策", "第二次决策"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
