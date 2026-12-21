# -*- coding: utf-8 -*-
"""f37 W5-04 trips / telemetry 有界轮转与保留契约套件（通道 A；红先证）。

契约：`test_reports/f37/w5/trips.md`。语料：`test_reports/f37/w5/fixtures/trips_*.json`。
W5 **不写** `b7_worker.py`（owner = W3A）；本套件钉的是**可机判契约**，W3A 实现后
同一语料可直接用于投影测试。

钉住的判据：
- T1 trips 行形状：`{ts,durMs,deltaBytes,dirtyRefs,emitted,coalesced,queueDepth,pid}`；
  ts ISO-8601；计量 int≥0；`queueDepth ∈ {0,1}`；`pid>0`。
- T2 trips 有界轮转：与 `u0_log_rotation` 同一策略（maxBytes/backupCount、归档不删、
  行数守恒）。
- T3 telemetry 保留策略：只裁 `telemetry`（永不动 `ref_fold/reconcile/integrity/
  anchor/annotation_span`）；`oldest_first`；失败 ⇒ 关 telemetry 但 reconcile 继续。
- 红先证：每条判据先证明能红再判绿。

运行：python -m pytest modules/模块0_核适配层/test_u0_b7_guard_telemetry.py -q
"""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_log_rotation as rotation  # noqa: E402

_W5_DIR = os.path.abspath(os.path.join(_MODULE_ROOT, "..", "..",
                                       "tests", "fixtures", "f37", "w5"))
_FIXTURE_DIR = os.path.join(_W5_DIR, "fixtures")
_CONTRACT = os.path.join(_W5_DIR, "trips.md")

TRIPS_FIELDS = ("ts", "durMs", "deltaBytes", "dirtyRefs", "emitted",
                "coalesced", "queueDepth", "pid")
_ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?$")

TELEMETRY_POLICY = {
    "maxRows": 20000,
    "maxBytes": 64 * 1024 * 1024,
    "maxAgeDays": 30,
    "pruneOrder": "oldest_first",
    "pruneTables": ["telemetry"],
    "onFailure": "disable_telemetry_keep_reconcile",
    "tripsMaxBytes": 4 * 1024 * 1024,
    "tripsBackupCount": 5,
    "tripsArchive": rotation.ARCHIVE_DIRNAME,
    "tripsNeverDelete": True,
}

PROTECTED_TABLES = {"ref_fold", "reconcile", "integrity", "anchor",
                    "annotation_span", "meta"}


def _is_iso8601(value) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not _ISO_RE.match(text):
        return False
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return True


def validate_trips_row(row) -> dict:
    """校验单行 trips 记录；非法抛 ValueError（不静默丢弃）。"""
    if not isinstance(row, dict):
        raise ValueError("trips 行须为 object")
    for name in TRIPS_FIELDS:
        if name not in row:
            raise ValueError("trips 行缺字段: %s" % name)
    if not _is_iso8601(row["ts"]):
        raise ValueError("ts 非 ISO-8601")
    for name in ("durMs", "deltaBytes", "dirtyRefs", "emitted", "coalesced"):
        value = row[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError("%s 须为 int >= 0" % name)
    depth = row["queueDepth"]
    if isinstance(depth, bool) or not isinstance(depth, int) or depth not in (0, 1):
        raise ValueError("queueDepth 须 ∈ {0,1}")
    pid = row["pid"]
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        raise ValueError("pid 须为 int > 0")
    return {name: row[name] for name in TRIPS_FIELDS}


def validate_telemetry_policy(policy) -> dict:
    """校验 telemetry/trips 保留策略（可机判）；非法抛 ValueError。"""
    if not isinstance(policy, dict):
        raise ValueError("policy 须为 object")
    for name in ("maxRows", "maxBytes", "maxAgeDays", "tripsMaxBytes", "tripsBackupCount"):
        if name not in policy:
            raise ValueError("policy 缺字段: %s" % name)
    if not (1 <= int(policy["maxRows"]) <= 1_000_000):
        raise ValueError("maxRows 越界")
    if int(policy["maxBytes"]) < 1024 * 1024:
        raise ValueError("maxBytes 过小")
    if not (1 <= int(policy["maxAgeDays"]) <= 365):
        raise ValueError("maxAgeDays 越界")
    if int(policy["tripsMaxBytes"]) < 1024:
        raise ValueError("tripsMaxBytes 过小")
    if not (0 <= int(policy["tripsBackupCount"]) <= 50):
        raise ValueError("tripsBackupCount 越界")
    if policy.get("pruneOrder") != "oldest_first":
        raise ValueError("pruneOrder 须为 oldest_first")
    tables = policy.get("pruneTables")
    if not isinstance(tables, list) or not tables:
        raise ValueError("pruneTables 须为非空列表")
    illegal = set(tables) - {"telemetry"}
    if illegal:
        raise ValueError("pruneTables 越界（禁止裁业务表）: %s" % sorted(illegal))
    if policy.get("onFailure") != "disable_telemetry_keep_reconcile":
        raise ValueError("onFailure 须为 disable_telemetry_keep_reconcile")
    if policy.get("tripsArchive") != rotation.ARCHIVE_DIRNAME:
        raise ValueError("tripsArchive 须为 archive")
    if policy.get("tripsNeverDelete") is not True:
        raise ValueError("tripsNeverDelete 必须为 True（归档不删）")
    return dict(policy)


def _load(name: str) -> dict:
    with open(os.path.join(_FIXTURE_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


def _accepts(row) -> bool:
    try:
        validate_trips_row(row)
    except ValueError:
        return False
    return True


class TestT1TripsShape(unittest.TestCase):
    def test_t1_double_pass(self) -> None:
        for name in ("trips_valid_row.json", "trips_valid_row_idle.json"):
            with self.subTest(fixture=name):
                self.assertTrue(_accepts(_load(name)), "T1：合法 trips 行应通过: %s" % name)

    def test_t1_double_reject(self) -> None:
        for name in ("trips_invalid_ts.json", "trips_invalid_dur.json",
                     "trips_invalid_queue_depth.json", "trips_invalid_missing_pid.json"):
            with self.subTest(fixture=name):
                self.assertFalse(_accepts(_load(name)), "T1：非法 trips 行应拒绝: %s" % name)

    def test_t1_red_first_discriminates(self) -> None:
        valid = _accepts(_load("trips_valid_row.json"))
        invalid = _accepts(_load("trips_invalid_dur.json"))
        with self.assertRaises(AssertionError):  # RED：反事实断言
            self.assertFalse(valid)
        self.assertTrue(valid)                  # GREEN
        self.assertFalse(invalid)


class TestT2BoundedRotation(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w5_trips_")
        self.path = os.path.join(self.tmp, "trips.jsonl")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_t2_rotation_preserves_rows(self) -> None:
        policy = rotation.resolve_policy(
            max_bytes=int(TELEMETRY_POLICY["tripsMaxBytes"]),
            backup_count=int(TELEMETRY_POLICY["tripsBackupCount"]))
        # 用极小策略等价投影（同一实现、同一不变量）
        small = rotation.RotationPolicy(max_bytes=64, backup_count=2)
        rows = []
        for i in range(20):
            row = _load("trips_valid_row.json")
            row["durMs"] = i
            rows.append(row)
            rotation.append_line(self.path, json.dumps(row, ensure_ascii=False), small)
        files = [self.path, self.path + ".1", self.path + ".2"]
        seen = []
        for path in files:
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    seen.extend(l for l in fh.read().splitlines() if l)
        for path in rotation.list_archives(self.path):
            with open(path, "r", encoding="utf-8") as fh:
                seen.extend(l for l in fh.read().splitlines() if l)
        self.assertEqual(len(seen), len(rows), "T2：行数守恒（归档不删）")
        self.assertGreaterEqual(len(rotation.list_archives(self.path)), 1,
                                "T2：应产生归档")
        self.assertEqual(policy.backup_count, TELEMETRY_POLICY["tripsBackupCount"])
        # RED：断言归档为空（即删除）必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(rotation.list_archives(self.path), [])

    def test_t2_contract_doc_defines_bounds(self) -> None:
        with open(_CONTRACT, "r", encoding="utf-8") as fh:
            doc = fh.read()
        for token in ("maxBytes", "backupCount", "归档不删", "trips.jsonl", "telemetry",
                      "oldest_first"):
            self.assertIn(token, doc, "T2：契约须定义: %s" % token)
        self.assertIn("disable_telemetry_keep_reconcile", doc,
                      "T3：失败降级口径须写入契约")


class TestT3TelemetryPolicy(unittest.TestCase):
    def test_t3_policy_valid(self) -> None:
        self.assertEqual(validate_telemetry_policy(TELEMETRY_POLICY), TELEMETRY_POLICY)

    def test_t3_policy_rejects_business_table_prune(self) -> None:
        bad = dict(TELEMETRY_POLICY, pruneTables=["telemetry", "reconcile"])
        with self.assertRaises(ValueError):
            validate_telemetry_policy(bad)
        self.assertTrue(PROTECTED_TABLES & {"reconcile"})
        legal = True
        try:
            validate_telemetry_policy(dict(TELEMETRY_POLICY, pruneTables=["reconcile"]))
        except ValueError:
            legal = False
        # RED：把越界剪裁当作合法 —— 期望 AssertionError（判据非恒真）
        with self.assertRaises(AssertionError):
            self.assertTrue(legal)
        self.assertFalse(legal)

    def test_t3_policy_rejects_delete_order_and_failure_mode(self) -> None:
        with self.assertRaises(ValueError):
            validate_telemetry_policy(dict(TELEMETRY_POLICY, pruneOrder="newest_first"))
        with self.assertRaises(ValueError):
            validate_telemetry_policy(dict(TELEMETRY_POLICY, onFailure="stop_reconcile"))
        with self.assertRaises(ValueError):
            validate_telemetry_policy(dict(TELEMETRY_POLICY, tripsNeverDelete=False))

    def test_self_check_fixture_corpus_present(self) -> None:
        names = [n for n in os.listdir(_FIXTURE_DIR) if n.startswith("trips_")]
        self.assertGreaterEqual(len(names), 4, "自检：trips 语料缺失")
        self.assertTrue(os.path.isfile(_CONTRACT), "自检：trips 契约缺席")


class TestT4ProtocolProjection(unittest.TestCase):
    """W5-05 接线核验：W3A `b7_protocol` 的 trips 实现与 W5 契约同形（生产 → 消费方）。"""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w5_trips_proto_")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_t4_protocol_trip_roundtrip_validates(self) -> None:
        import 模块0_核适配层.b7_protocol as proto

        trip = proto.Trip(
            ts="2026-10-29T10:00:00+00:00",
            dur_ms=42,
            delta_bytes=2048,
            dirty_refs=3,
            emitted=1,
            coalesced=2,
            queue_depth=0,
            pid=4321,
        )
        path = proto.append_trip(self.tmp, trip)
        self.assertTrue(os.path.isfile(path), "自检：trips 文件应写入")
        trips, invalid = proto.read_trips(self.tmp)
        self.assertEqual(invalid, 0)
        self.assertEqual(len(trips), 1)
        row = trips[0].to_dict()
        projected = validate_trips_row(row)
        self.assertEqual(projected["pid"], 4321)
        self.assertEqual(projected["durMs"], 42)
        # RED：把协议产出的 durMs 期望成负值必须失败（判据非恒真）
        with self.assertRaises(AssertionError):
            self.assertEqual(projected["durMs"], -42)

    def test_t4_rotation_params_single_source(self) -> None:
        import 模块0_核适配层.b7_protocol as proto

        self.assertEqual(proto.TRIPS_MAX_BYTES, TELEMETRY_POLICY["tripsMaxBytes"],
                         "T4：trips 轮转上限必须与 W5 契约同一数值")
        self.assertEqual(proto.TRIPS_BACKUP_COUNT, TELEMETRY_POLICY["tripsBackupCount"],
                         "T4：trips 备份代数必须与 W5 契约同一数值")
        # RED：把 backupCount 期望成 0 必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(proto.TRIPS_BACKUP_COUNT, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
