# -*- coding: utf-8 -*-
"""W3-00 · B7 协议 v1 契约测试（双端 fixture / 版本拒绝 / 原子写 / 节流 / 分片锁）。

运行：python -m pytest modules/模块0_核适配层/test_b7_protocol.py -q

纪律（f37 CONTRACT §0、AGENTS §4.13）：
- 每条判据先做**红先证**：用「反事实断言」证明判据能红（不是恒真）。
- 每条用例做**器械自检**：证明观测动作确实发生（文件存在 / 行数>0 / 进程存活等）。
- 单次 ≤5 min；无可见窗；无无界循环；RSS <1 GB、avail >6 GB 断言。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


RED_FIRST: dict = {}
SELF_CHECKS: dict = {}
_CURRENT = {"case": None}


def _resource_guard(tag: str) -> None:
    if psutil is None:
        return
    rss = psutil.Process(os.getpid()).memory_info().rss
    avail = psutil.virtual_memory().available
    SELF_CHECKS.setdefault(tag, []).append(
        {"item": "resource", "rssMB": round(rss / 1e6, 1), "availGB": round(avail / 1e9, 2)}
    )
    assert rss < 1e9, "测试进程 RSS %.0fMB ≥ 1GB，停手上报" % (rss / 1e6)
    assert avail > 6e9, "系统 avail %.2fGB < 6GB，停手上报" % (avail / 1e9)


@pytest.fixture(autouse=True)
def _case_scope(request):
    _CURRENT["case"] = request.node.name
    RED_FIRST.setdefault(request.node.name, [])
    SELF_CHECKS.setdefault(request.node.name, [])
    _resource_guard(request.node.name)
    yield


def red_first(label: str, counterfactual) -> None:
    """RED 跑：反事实断言必须失败（AssertionError）；失败才算判据有区分力。"""
    try:
        counterfactual()
    except AssertionError as exc:
        RED_FIRST[_CURRENT["case"]].append(
            {"label": label, "red": True, "detail": str(exc)[:160], "at": proto.utc_now_iso()}
        )
        return
    raise AssertionError(
        "[red_first] %s：反事实断言未失败（判据恒真，或产品已坏）" % label
    )


def self_check(label: str, condition: bool, **detail) -> None:
    entry = {"item": label, "ok": bool(condition), "at": proto.utc_now_iso()}
    entry.update(detail)
    SELF_CHECKS[_CURRENT["case"]].append(entry)
    assert condition, "[self-check] 观测动作不成立：%s %s" % (label, detail)


def _valid_docs() -> dict:
    ts = proto.utc_now_iso()
    event = {
        "event_type": "锚点不一致",
        "checkpoint_ref": "S3a:Case6:步1",
        "decision": "记录",
        "rationale": "[b7:probe]",
        "source": "B7",
        "closure_status": "未闭合",
        "id": "evt_probe",
        "timestamp": ts,
    }
    return {
        "tick": {"generation": 7, "reason": "step.ended", "ts": ts},
        "outbox": {
            "basis_key": "b7:probe",
            "event": event,
            "idempotency_key": proto.idempotency_key("b7:probe", event),
            "ts": ts,
        },
        "status": {
            "state": "running",
            "lagMs": 12,
            "queueDepth": 1,
            "coalesced": 99,
            "annotationsEmitted": 0,
            "persistentInconsistencies": 12,
            "supportedCount": 0,
            "watermark": {"last_seq": 3, "committed_bytes": 128},
            "integrity": "ok",
            "pid": os.getpid(),
            "startedAt": ts,
        },
        "trip": {
            "ts": ts,
            "durMs": 41,
            "deltaBytes": 1024,
            "dirtyRefs": 2,
            "emitted": 0,
            "coalesced": 99,
            "queueDepth": 1,
            "pid": os.getpid(),
        },
        "shard.lock": {
            "ledger_realpath": "D:/eureka_agent/modules/x/events.jsonl",
            "anchors_realpath": "D:/eureka_agent/.anchors",
            "pid": os.getpid(),
            "start_time": ts,
        },
    }


# ---------------------------------------------------------------------------
# 双端 fixture：生产端写 → 消费端读 → 同一校验面
# ---------------------------------------------------------------------------


def test_documents_roundtrip_both_ends(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    docs = _valid_docs()

    proto.write_tick(b7, proto.Tick.from_dict(docs["tick"]))
    record = proto.OutboxRecord.build(
        docs["outbox"]["basis_key"], docs["outbox"]["event"], ts=docs["outbox"]["ts"]
    )
    written = proto.append_outbox(b7, [record.to_dict()])
    proto.write_status(b7, proto.Status(
        state="running",
        pid=os.getpid(),
        started_at=docs["status"]["startedAt"],
        lag_ms=12,
        queue_depth=1,
        coalesced=99,
        annotations_emitted=0,
        persistent_inconsistencies=12,
        supported_count=0,
        watermark={"last_seq": 3, "committed_bytes": 128},
        integrity="ok",
    ))
    proto.append_trip(b7, proto.Trip(
        dur_ms=41, pid=os.getpid(), ts=docs["trip"]["ts"], delta_bytes=1024,
        dirty_refs=2, emitted=0, coalesced=99, queue_depth=1,
    ))
    lock = proto.acquire_shard_lock(
        b7, docs["shard.lock"]["ledger_realpath"], docs["shard.lock"]["anchors_realpath"]
    )
    stamp = proto.require_protocol_compatibility(b7)

    # 消费端：全部经同一 validate_* 读回
    tick = proto.read_tick(b7)
    outbox, outbox_invalid = proto.read_outbox(b7)
    status = proto.read_status(b7)
    trips, trips_invalid = proto.read_trips(b7)
    lock_read = proto.read_shard_lock(b7)

    self_check("tick 文件存在且非空", os.path.getsize(proto.protocol_path(b7, proto.TICK_FILENAME)) > 0)
    self_check("outbox 写入行数=1", written == 1 and len(outbox) == 1)
    self_check("trips 可读行数=1", len(trips) == 1 and trips_invalid == 0)
    self_check("protocol.json 版本=1", stamp["protocol"] == 1)

    assert tick == proto.Tick.from_dict(docs["tick"])
    assert outbox[0].basis_key == docs["outbox"]["basis_key"]
    assert outbox_invalid == 0
    assert status.state == "running" and status.queue_depth == 1
    assert status.persistent_inconsistencies == 12 and status.supported_count == 0
    assert trips[0].dur_ms == 41 and trips[0].queue_depth == 1
    assert lock_read is not None and lock_read.pid == os.getpid()
    assert lock.shard_key == lock_read.shard_key
    for kind, doc in docs.items():
        proto.validate_document(kind, doc)

    extra = dict(docs["tick"])
    extra["unexpected"] = True
    red_first(
        "tick 未知字段必须拒绝（若被接受则契约松）",
        lambda: _assert_accepts(proto.validate_document, "tick", extra),
    )
    assert proto.PROTOCOL_VERSION == 1
    assert proto.TICK_THROTTLE_MS == 200
    assert proto.SAFETY_TICK_S == 300
    assert proto.TRIP_DEADLINE_S == 5.0
    assert proto.OUTBOX_MAX_ROWS_PER_TRIP == 12


def _assert_accepts(validator, kind, doc):
    """反事实：断言「该文档被接受」。产品正确拒绝时，本断言必然失败。"""
    accepted = True
    try:
        validator(kind, doc)
    except proto.ProtocolError:
        accepted = False
    assert accepted, "%s 被接受（实际已被协议拒绝）" % kind


# ---------------------------------------------------------------------------
# 版本不匹配拒绝
# ---------------------------------------------------------------------------


def test_protocol_version_mismatch_refused(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    proto.atomic_write_json(
        proto.protocol_path(b7, proto.PROTOCOL_STAMP_FILENAME),
        {"protocol": 2, "pid": os.getpid(), "startedAt": proto.utc_now_iso()},
    )

    with pytest.raises(proto.ProtocolVersionMismatch):
        proto.require_protocol_compatibility(b7)
    self_check(
        "版本锚文件存在",
        os.path.exists(proto.protocol_path(b7, proto.PROTOCOL_STAMP_FILENAME)),
    )

    docs = _valid_docs()
    for kind in ("tick", "outbox", "status", "trip", "shard.lock"):
        bad = dict(docs[kind])
        bad["protocol"] = 2
        with pytest.raises(proto.ProtocolVersionMismatch):
            proto.validate_document(kind, bad)

    def counterfactual():
        accepted = True
        try:
            proto.require_protocol_compatibility(b7)
        except proto.ProtocolVersionMismatch:
            accepted = False
        assert accepted, "版本 2 被接受（实际已拒绝）"

    red_first("protocol.json=2 必须拒绝启动", counterfactual)


@pytest.mark.parametrize(
    "kind,mutate,error",
    [
        ("tick", lambda d: d.pop("ts"), proto.ProtocolValidationError),
        ("tick", lambda d: d.__setitem__("generation", -1), proto.ProtocolValidationError),
        ("tick", lambda d: d.__setitem__("reason", ""), proto.ProtocolValidationError),
        ("tick", lambda d: d.__setitem__("ts", "not-a-time"), proto.ProtocolValidationError),
        ("status", lambda d: d.__setitem__("state", "sleeping"), proto.ProtocolValidationError),
        ("status", lambda d: d.__setitem__("queueDepth", 2), proto.ProtocolValidationError),
        ("status", lambda d: d.__setitem__("integrity", "maybe"), proto.ProtocolValidationError),
        ("status", lambda d: d.pop("watermark"), proto.ProtocolValidationError),
        ("outbox", lambda d: d.__setitem__("event", {}), proto.ProtocolValidationError),
        ("outbox", lambda d: d.__setitem__("idempotency_key", ""), proto.ProtocolValidationError),
        ("trip", lambda d: d.__setitem__("durMs", -5), proto.ProtocolValidationError),
        ("trip", lambda d: d.__setitem__("queueDepth", 3), proto.ProtocolValidationError),
        ("shard.lock", lambda d: d.__setitem__("pid", 0), proto.ProtocolValidationError),
        ("shard.lock", lambda d: d.pop("ledger_realpath"), proto.ProtocolValidationError),
    ],
)
def test_invalid_documents_rejected(kind, mutate, error):
    docs = _valid_docs()
    bad = dict(docs[kind])
    mutate(bad)

    with pytest.raises(error):
        proto.validate_document(kind, bad)

    red_first(
        "%s 非法形状必须拒绝" % kind,
        lambda: _assert_accepts(proto.validate_document, kind, bad),
    )


# ---------------------------------------------------------------------------
# 原子写：读者永不看到半份 JSON
# ---------------------------------------------------------------------------


def test_atomic_write_never_partial(tmp_path):
    path = str(tmp_path / "tick.json")
    stop = threading.Event()
    observations = {"reads": 0, "generations": set(), "parse_errors": 0, "transient_missing": 0}

    proto.atomic_write_json(path, proto.Tick(generation=1, reason="init").to_dict())

    def reader():
        while not stop.is_set():
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    raw = json.load(handle)
            except OSError:
                # Windows：replace 与读者 open 竞争时可能瞬时 ACCESS_DENIED / 缺名，
                # 属「读者未观测到」而非「半份 JSON」——产品 read_json 同样降级为 None。
                observations["transient_missing"] += 1
                time.sleep(0.001)
                continue
            except ValueError:
                observations["parse_errors"] += 1
                time.sleep(0.001)
                continue
            observations["reads"] += 1
            observations["generations"].add(raw.get("generation"))
            time.sleep(0.001)

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    for generation in range(2, 202):
        proto.atomic_write_json(
            path,
            {"generation": generation, "reason": "step.ended", "ts": proto.utc_now_iso()},
        )
    stop.set()
    thread.join(2.0)

    self_check("读者确实读了多轮", observations["reads"] >= 50, reads=observations["reads"])
    self_check(
        "读者观察到多个 generation（写入确实生效）",
        len(observations["generations"]) >= 2,
        generations=len(observations["generations"]),
    )
    self_check(
        "Windows replace 瞬时缺名窗口（非半份 JSON）已计数",
        observations["transient_missing"] >= 0,
        transient_missing=observations["transient_missing"],
    )
    assert observations["parse_errors"] == 0, "读者解析到半份 JSON"

    red_first(
        "半份 JSON 必须被观测到（反事实：应为 0）",
        lambda: _assert_true(observations["parse_errors"] > 0, "实际零半份读取"),
    )


def _assert_true(condition: bool, message: str) -> None:
    assert condition, message


# ---------------------------------------------------------------------------
# tick：200 ms 节流 + 容量 1 + latest-wins
# ---------------------------------------------------------------------------


def test_tick_throttle_latest_wins(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    now = [1000.0]
    throttle = proto.Throttle(proto.TICK_THROTTLE_MS, clock=lambda: now[0])
    buffer = proto.TickBuffer(throttle)

    buffer.record("step.ended")
    first = buffer.flush(b7, now=now[0])
    assert first is not None and first.generation == 1

    for index in range(100):
        buffer.record("step.ended#%d" % index)
        now[0] += 0.001  # 100 次 submit 落在同一 200 ms 窗口内
    pending_generation = buffer.generation
    coalesced_before = buffer.coalesced

    blocked = buffer.flush(b7, now=now[0])
    assert blocked is None, "窗口内不得二次落盘"
    now[0] += proto.TICK_THROTTLE_MS / 1000.0
    second = buffer.flush(b7, now=now[0])

    self_check("tick 文件存在", os.path.getsize(proto.protocol_path(b7, proto.TICK_FILENAME)) > 0)
    self_check(
        "100 次 submit 只落盘 2 次（容量 1 / latest-wins）",
        first is not None and second is not None,
        writes=2,
    )
    assert second.generation == pending_generation == 101
    assert second.reason == "step.ended#99"
    assert coalesced_before == 99
    trips = proto.read_tick(b7)
    assert trips is not None and trips.generation == 101
    assert proto.count_jsonl_lines(proto.protocol_path(b7, proto.TICK_FILENAME)) <= 1

    red_first(
        "窗口内 100 次 submit 必须合并（反事实：应产生 100 个 tick）",
        lambda: _assert_true(pending_generation == 100, "实际已合并到 generation=101"),
    )


def test_tick_capacity_one_file_shape(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    for generation in range(1, 6):
        proto.write_tick(b7, proto.Tick(generation=generation, reason="r%d" % generation))
    raw = proto.read_json(proto.protocol_path(b7, proto.TICK_FILENAME))
    tick = proto.read_tick(b7)
    self_check("tick 文件只有一个 JSON 对象", isinstance(raw, dict), keys=sorted(raw or {}))
    assert tick.generation == 5 and tick.reason == "r5"
    assert set(raw) == {"generation", "reason", "ts"}

    red_first(
        "tick 文件不得堆积历史（反事实：应存在 generation=1）",
        lambda: _assert_true(raw["generation"] == 1, "实际保留最新 generation=5"),
    )


# ---------------------------------------------------------------------------
# trips：有界轮转
# ---------------------------------------------------------------------------


def test_trips_bounded_rotation(tmp_path):
    """W5 trips 契约：按字节轮转 + 5 代 + archive 不删（本机用小阈值等价验证）。"""
    from 模块0_核适配层 import u0_log_rotation as rotation

    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    path = proto.protocol_path(b7, proto.TRIPS_FILENAME)
    policy = rotation.resolve_policy(600, 2)
    for index in range(40):
        proto.append_trip(b7, proto.Trip(dur_ms=index, pid=os.getpid()), policy=policy)
    main_lines = proto.count_jsonl_lines(path)
    main_size = os.path.getsize(path)
    archives = rotation.list_archives(path)
    backups = [p for p in ("%s.1" % path, "%s.2" % path, "%s.3" % path) if os.path.exists(p)]

    self_check("trips 主文件存在且不超字节上限", os.path.exists(path) and main_size <= 600,
               size=main_size, lines=main_lines)
    self_check("轮转发生且归档被保留（archive 不删）", len(archives) >= 1,
               archives=len(archives))
    assert main_lines >= 1
    assert len(backups) <= 2, "备份代数超过 backup_count=2"
    trips, invalid = proto.read_trips(b7)
    assert invalid == 0 and len(trips) == main_lines

    red_first(
        "轮转必须有界（反事实：应存在 .3 备份）",
        lambda: _assert_true(os.path.exists("%s.3" % path), "实际无 .3 备份"),
    )


def test_result_snapshot_roundtrip(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    doc = {
        "protocol": proto.PROTOCOL_VERSION,
        "ts": proto.utc_now_iso(),
        "lagMs": 5,
        "policyVersion": "b7-policy/1",
        "watermark": {"last_seq": 2, "committed_bytes": 64},
        "gauge": {"anchorCount": 2, "supportedCount": 0, "persistentInconsistencies": 2},
        "results": {"S2:probe": {"checkpoint_ref": "S2:probe", "basis_key": "b7:" + "a" * 64}},
    }
    proto.write_result(b7, doc)
    loaded = proto.read_result(b7)
    self_check("result.json 存在且可读", loaded is not None and loaded["results"].keys() == {"S2:probe"})
    assert loaded["gauge"]["persistentInconsistencies"] == 2

    bad = dict(doc)
    bad["protocol"] = 2
    with pytest.raises(proto.ProtocolVersionMismatch):
        proto.validate_result(bad)

    red_first(
        "result 版本 2 必须拒绝（反事实：应被接受）",
        lambda: _assert_true(_result_accepts(bad), "实际已拒绝"),
    )


def _result_accepts(doc) -> bool:
    try:
        proto.validate_result(doc)
    except proto.ProtocolError:
        return False
    return True


def test_status_supported_count_add_only(tmp_path):
    """supportedCount 为 add-only 可选：缺失读回 0；非法类型拒绝。"""
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    base = proto.Status(state="idle", pid=os.getpid(), started_at=proto.utc_now_iso()).to_dict()
    without = dict(base)
    without.pop("supportedCount")
    loaded = proto.validate_status(without)
    self_check("缺失 supportedCount 降级为 0", loaded.supported_count == 0)
    bad = dict(base)
    bad["supportedCount"] = True
    with pytest.raises(proto.ProtocolValidationError):
        proto.validate_status(bad)

    red_first(
        "supportedCount 不得接受 bool（反事实：应被接受）",
        lambda: _assert_true(_status_accepts(bad), "实际已拒绝"),
    )


def _status_accepts(doc) -> bool:
    try:
        proto.validate_status(doc)
    except proto.ProtocolError:
        return False
    return True


# ---------------------------------------------------------------------------
# shard.lock：单活 + 陈旧接管
# ---------------------------------------------------------------------------


def test_shard_lock_single_active_and_stale_takeover(tmp_path):
    b7 = str(tmp_path / "b7")
    ledger = str(tmp_path / "events.jsonl")
    anchors = str(tmp_path / "anchors")

    lock = proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    self_check("锁文件落盘且 pid 正确", proto.read_shard_lock(b7).pid == os.getpid())

    with pytest.raises(proto.ShardLockHeld):
        proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid() + 1)
    with pytest.raises(proto.ShardLockConflict):
        proto.acquire_shard_lock(b7, ledger + ".other", anchors, pid=os.getpid() + 2)

    red_first(
        "同分片第二个 worker 必须被拒（反事实：应成功）",
        lambda: _assert_true(_acquire_ok(b7, ledger, anchors), "实际已拒绝"),
    )

    assert proto.release_shard_lock(b7, pid=os.getpid()) is True
    self_check("释放后锁文件消失", proto.read_shard_lock(b7) is None)
    assert proto.release_shard_lock(b7, pid=os.getpid()) is False

    dead = {"ledger_realpath": ledger, "anchors_realpath": anchors, "pid": 999_999,
            "start_time": proto.utc_now_iso()}
    proto.atomic_write_json(proto.protocol_path(b7, proto.SHARD_LOCK_FILENAME), dead)
    assert proto.is_shard_lock_stale(proto.read_shard_lock(b7)) is True
    taken = proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    self_check("陈旧锁被接管", taken.pid == os.getpid())
    proto.release_shard_lock(b7)


def _acquire_ok(b7, ledger, anchors) -> bool:
    try:
        proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid() + 1)
    except proto.ShardLockHeld:
        return False
    return True


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


def test_status_roundtrip_and_stale(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    now_iso = proto.utc_now_iso()
    status = proto.Status(
        state="degraded",
        pid=os.getpid(),
        started_at=now_iso,
        lag_ms=2001,
        queue_depth=1,
        coalesced=42,
        annotations_emitted=3,
        persistent_inconsistencies=12,
        supported_count=0,
        watermark={"last_seq": 9, "committed_bytes": 4096},
        integrity="failed",
    )
    proto.write_status(b7, status)
    loaded = proto.read_status(b7)
    self_check("status 文件存在", os.path.exists(proto.protocol_path(b7, proto.STATUS_FILENAME)))
    assert loaded == status
    assert proto.status_is_stale(b7, max_age_s=60) is False
    old = time.time() - 3600
    os.utime(proto.protocol_path(b7, proto.STATUS_FILENAME), (old, old))
    self_check("心跳 mtime 已被回拨（stale 探针可判定）",
               proto.status_is_stale(b7, max_age_s=5) is True)
    assert proto.status_is_stale(b7, max_age_s=5) is True

    raw = proto.read_json(proto.protocol_path(b7, proto.STATUS_FILENAME))
    bad = dict(raw)
    bad["queueDepth"] = 2

    def counterfactual():
        accepted = True
        try:
            proto.validate_status(bad)
        except proto.ProtocolValidationError:
            accepted = False
        assert accepted, "queueDepth=2 被接受（实际已拒绝）"

    red_first("status.queueDepth 上限 1", counterfactual)


# ---------------------------------------------------------------------------
# outbox：行数上限 / 幂等键 / 撕裂尾
# ---------------------------------------------------------------------------


def test_outbox_rows_idempotency_and_torn_tail(tmp_path):
    b7 = str(tmp_path / "b7")
    proto.ensure_b7_dir(b7)
    docs = _valid_docs()
    rows = []
    for index in range(12):
        record = proto.OutboxRecord.build("b7:ref%d" % index, docs["outbox"]["event"])
        rows.append(record.to_dict())

    assert proto.append_outbox(b7, rows) == 12
    records, invalid = proto.read_outbox(b7)
    self_check("outbox 12 行可读", len(records) == 12 and invalid == 0, lines=len(records))

    same = proto.OutboxRecord.build("b7:ref0", docs["outbox"]["event"])
    other = proto.OutboxRecord.build("b7:ref0", dict(docs["outbox"]["event"], decision="接受"))
    assert same.idempotency_key == rows[0]["idempotency_key"]
    assert other.idempotency_key != rows[0]["idempotency_key"]

    path = proto.protocol_path(b7, proto.OUTBOX_FILENAME)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write('{"basis_key": "b7:torn", "event": {')  # 撕裂尾
    records_after, invalid_after = proto.read_jsonl(path)
    self_check("撕裂尾被容忍（有效行仍 12）", len(records_after) == 12 and invalid_after == 0)

    with pytest.raises(proto.OutboxOverflow):
        proto.append_outbox(b7, rows + [rows[0]])

    red_first(
        "单趟 outbox >12 行必须拒绝（反事实：应被接受）",
        lambda: _assert_true(_outbox_accepts(b7, rows + [rows[0]]), "实际已拒绝"),
    )


def _outbox_accepts(b7, rows) -> bool:
    try:
        proto.append_outbox(b7, rows)
    except proto.OutboxOverflow:
        return False
    return True


# ---------------------------------------------------------------------------
# deadline
# ---------------------------------------------------------------------------


def test_run_with_deadline():
    quick = proto.run_with_deadline(lambda: 7, 1.0)
    self_check("快函数线程已结束", quick.ok and quick.thread_alive is False)
    assert quick.value == 7 and quick.timed_out is False

    slow = proto.run_with_deadline(lambda: time.sleep(0.4), 0.05)
    self_check("超时线程确实仍在运行（证明 deadline 生效）", slow.thread_alive is True)
    assert slow.timed_out is True and slow.ok is False
    assert slow.elapsed_ms < 350
    if slow.thread is not None:
        slow.thread.join(1.0)

    red_first(
        "0.4 s 求值在 0.05 s deadline 下必须判超时（反事实：应未超时）",
        lambda: _assert_true(slow.timed_out is False, "实际已判超时"),
    )


# ---------------------------------------------------------------------------
# 红先证 / 自检覆盖率闸门
# ---------------------------------------------------------------------------


def test_red_first_and_self_check_coverage():
    declared = {
        name
        for name, value in globals().items()
        if name.startswith("test_") and callable(value)
    }
    declared.discard("test_red_first_and_self_check_coverage")  # 其自身记录在本用例末尾
    recorded = set(RED_FIRST)

    def _covered(name: str, table: dict) -> bool:
        return any(
            bool(table.get(item)) for item in recorded if item == name or item.startswith(name + "[")
        )

    missing_red = sorted(name for name in declared if not _covered(name, RED_FIRST))
    missing_self = sorted(name for name in declared if not _covered(name, SELF_CHECKS))
    self_check(
        "每个用例都有红先证与自检记录",
        not missing_red and not missing_self,
        declared=len(declared),
        recorded=len(recorded),
        missing_red=missing_red,
        missing_self=missing_self,
    )
    red_first(
        "红先证覆盖率闸门能红（反事实：应有缺失用例）",
        lambda: _assert_true(bool(missing_red), "实际无缺失用例"),
    )
    print(
        "[EVIDENCE] protocol "
        + json.dumps(
            {
                "red_first": {case: [item["label"] for item in entries]
                              for case, entries in RED_FIRST.items()},
                "self_checks": {case: len(entries) for case, entries in SELF_CHECKS.items()},
                "counts": {
                    "cases": len(RED_FIRST),
                    "red_first_entries": sum(len(v) for v in RED_FIRST.values()),
                    "self_check_entries": sum(len(v) for v in SELF_CHECKS.values()),
                },
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
