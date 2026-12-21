"""L-D1 · 读模型增量投影 RED→GREEN 判据（D1，Wave 2a 叶 L-D1）。

缺陷（L-P 定位）：``ReadModelProjector.catch_up`` 恒经 ``iter_events`` 全量扫描账本，
并以 ``validated = [_validate_event(e) for e in events]`` **全量物化**后再单事务 apply。
后果：已全投影后再 catch_up 仍 O(全部事件)（no-op 2486ms@99k）；追加少量新事件仍
重读全部；1M 物化峰值 ≈ 1.3GB（L-P 实测 950MB 看门狗处 abort）。

修复（D1）：SQL 侧只读未投影事件（``event LEFT JOIN rm_watermark``），**流式**单事务
apply（有界内存），并以账本 ``MAX(rowid)`` 前进信号在无新增时 O(1) 短路。

两跑口径（判据两跑制）：
- RED（旧实现）：下述断言失败——
    * no-op 结果 ``skipped_out_of_order == 事件总数``（证明全扫重放）；
    * ``catch_up`` 调用 ``iter_events``（全量读）次数 > 0；
    * 增量追加后 ``skipped_out_of_order > 0``（证明连已投影事件也被重读）；
    * 流式内存用例 tracemalloc 峰值随事件总数线性增长（全量物化）。
- GREEN（新实现）：全部通过——no-op ``{applied:0, skipped_out_of_order:0}`` 且不触
    ``iter_events``；增量只 apply 新增；流式峰值与总量解耦。

代码级时间墙：本文件自带（单用例 ≤30s，触发 os._exit(97)）。
"""

from __future__ import annotations

import os
import sqlite3
import sys
import threading
import tracemalloc
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
for _path in (_REPO_ROOT, os.path.dirname(_REPO_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ReadModelProjector,
)

BASE_MS = 1_700_000_000_000
CASE_WALL_S = 30.0


@pytest.fixture(autouse=True)
def _code_wall():
    timer = threading.Timer(CASE_WALL_S, lambda: os._exit(97))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


class _CountingSource:
    """包装只读源：统计 ``iter_events``（全量扫描）与 ``iter_unprojected``（增量）的读取。"""

    def __init__(self, inner):
        self.inner = inner
        self.iter_events_calls = 0
        self.iter_events_rows = 0
        self.unprojected_calls = 0
        self.unprojected_rows = 0

    def iter_events(self):
        self.iter_events_calls += 1
        for event in self.inner.iter_events():
            self.iter_events_rows += 1
            yield event

    def iter_unprojected(self):
        self.unprojected_calls += 1
        for event in self.inner.iter_unprojected():
            self.unprojected_rows += 1
            yield event

    def max_seq(self, aggregate_id):
        return self.inner.max_seq(aggregate_id)

    def max_rowid(self):
        return self.inner.max_rowid()

    def query_only(self):
        return self.inner.query_only()

    def close(self):
        return self.inner.close()


def _new_db(tmp_path) -> str:
    path = str(tmp_path / "truth.db")
    store = EventStore(path)
    store.close()
    return path


def _insert(conn: sqlite3.Connection, agg: str, seq: int, event_type: str, data: str) -> None:
    conn.execute(
        "INSERT INTO event (event_id, aggregate_id, seq, type, data, durable,"
        " causation_id, correlation_id, fencing_token, schema_version, appended_at_ms)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (f"evt_{agg}_{seq}", agg, seq, event_type, data, 1, None, None, 1, 1,
         BASE_MS + seq),
    )


def _seed(conn: sqlite3.Connection, n_agg: int, per_agg: int,
          start_seq: int = 0) -> tuple[int, dict[str, int]]:
    """每聚合 seq 0 = session.created，其余为 unknown（仅推进水位）；返回事件数与末 seq。"""
    total = 0
    last = {}
    seq = start_seq
    for i in range(n_agg):
        agg = f"ses_ld1_{i:04d}"
        if seq == 0:
            _insert(conn, agg, 0, "session.created",
                    '{"session_id":"%s","agent":"eureka","created_at_ms":%d}'
                    % (agg, BASE_MS))
            total += 1
        for s in range(1, per_agg):
            _insert(conn, agg, s, "tool.requested", '{"tool":"read"}')
            total += 1
        last[agg] = per_agg - 1
    conn.commit()
    return total, last


def _make(db_path: str) -> ReadModelProjector:
    return ReadModelProjector(db_path, rebuild_log_path=os.path.join(
        os.path.dirname(db_path), "rebuild.jsonl"))


# ---------------------------------------------------------------------------
# 1. 同一 projector：已全投影后再次 catch_up 必须 0 行（O(1) no-op）
# ---------------------------------------------------------------------------


def test_ld1_second_catch_up_is_zero_row_noop(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, _ = _seed(conn, n_agg=50, per_agg=21)
    conn.close()

    projector = _make(db)
    try:
        counting = _CountingSource(projector._source)
        projector._source = counting

        first = projector.catch_up()
        assert first["applied"] == total, first
        assert counting.iter_events_calls == 0, "增量路径不得调用 iter_events 全量扫描"

        rows_before = counting.unprojected_rows

        second = projector.catch_up()
        # 铁证：no-op 不处理任何事件（applied+skipped=0 ⇒ 0 行进入 apply）
        assert second == {"applied": 0, "skipped_out_of_order": 0}, second
        assert sum(second.values()) == 0
        # 无新增 ⇒ 不再从读侧读取任何未投影事件（MAX(rowid) 前进信号短路）
        assert counting.unprojected_rows == rows_before
        assert counting.iter_events_calls == 0
    finally:
        projector.close()


# ---------------------------------------------------------------------------
# 2. 新 projector（模拟进程重启）：rm_* 已追平 ⇒ catch_up 返回 0 行，不重放
# ---------------------------------------------------------------------------


def test_ld1_fresh_projector_already_projected_returns_zero(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, _ = _seed(conn, n_agg=40, per_agg=25)
    conn.close()

    p1 = _make(db)
    try:
        assert p1.catch_up()["applied"] == total
    finally:
        p1.close()

    p2 = _make(db)  # 新进程等价：内存前进信号为空
    try:
        counting = _CountingSource(p2._source)
        p2._source = counting
        result = p2.catch_up()
        assert result == {"applied": 0, "skipped_out_of_order": 0}, result
        assert counting.iter_events_calls == 0, "不得全量扫描（SQL 侧返回 0 行）"
    finally:
        p2.close()


# ---------------------------------------------------------------------------
# 3. 增量：100k 形态全投影后追加 1k → 只 apply 1k（不重读已投影）
# ---------------------------------------------------------------------------


def test_ld1_incremental_only_applies_new_events(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, last = _seed(conn, n_agg=50, per_agg=21)
    conn.close()

    projector = _make(db)
    try:
        assert projector.catch_up()["applied"] == total

        # 追加 1000 条新事件（跨聚合，seq 续接各聚合）
        conn = sqlite3.connect(db)
        added = 0
        for i in range(1000):
            agg = f"ses_ld1_{i % 50:04d}"
            last[agg] += 1
            _insert(conn, agg, last[agg], "tool.requested", '{"tool":"new"}')
            added += 1
        conn.commit()
        conn.close()

        inc = projector.catch_up()
        # 只 apply 新增；skipped==0 证明连一条已投影事件都未被重读/重判
        assert inc == {"applied": added, "skipped_out_of_order": 0}, inc

        # 水位推进到各聚合新末 seq
        snap = projector.snapshot()["rm_watermark"]
        wm = {row["aggregate_id"]: row["projected_seq"] for row in snap}
        for agg, seq in last.items():
            assert wm[agg] == seq, (agg, wm.get(agg), seq)
    finally:
        projector.close()


# ---------------------------------------------------------------------------
# 4. 连打两次幂等（增量后 no-op；快照不变）
# ---------------------------------------------------------------------------


def test_ld1_incremental_then_idempotent(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, last = _seed(conn, n_agg=20, per_agg=11)
    conn.close()

    projector = _make(db)
    try:
        assert projector.catch_up()["applied"] == total
        conn = sqlite3.connect(db)
        for i in range(200):
            agg = f"ses_ld1_{i % 20:04d}"
            last[agg] += 1
            _insert(conn, agg, last[agg], "tool.requested", "{}")
        conn.commit()
        conn.close()

        assert projector.catch_up() == {"applied": 200, "skipped_out_of_order": 0}
        snap = projector.snapshot()
        # 连打两次：均 no-op，投影不变
        assert projector.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        assert projector.catch_up() == {"applied": 0, "skipped_out_of_order": 0}
        assert projector.snapshot() == snap
    finally:
        projector.close()


# ---------------------------------------------------------------------------
# 4b. 崩溃恢复（单事务原子性）：apply 中途异常 → 整批回滚，重启从水位重做，不丢不重
# ---------------------------------------------------------------------------


def test_ld1_crash_mid_batch_rolls_back_atomic(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, _ = _seed(conn, n_agg=20, per_agg=11)
    conn.close()

    projector = _make(db)
    try:
        original = projector._apply_locked
        state = {"n": 0}

        def boom(self, event):
            state["n"] += 1
            if state["n"] == 50:
                raise RuntimeError("simulated crash mid-batch")
            return original(event)

        projector._apply_locked = types.MethodType(boom, projector)
        with pytest.raises(RuntimeError):
            projector.catch_up()
        # 单事务原子性：崩溃后无任何行被提交（水位保持空），不存在半成品
        assert projector.snapshot()["rm_watermark"] == []
        assert projector.snapshot()["rm_session"] == []

        # 恢复：撤销注入后重跑，从水位（此处仍为空）完整重做，不丢不重
        projector._apply_locked = original
        result = projector.catch_up()
        assert result == {"applied": total, "skipped_out_of_order": 0}, result
        assert len(projector.snapshot()["rm_watermark"]) == 20
    finally:
        projector.close()


# ---------------------------------------------------------------------------
# 5. 流式内存有界：apply 只流式保留少量事件（与总量解耦）
# ---------------------------------------------------------------------------


def test_ld1_streaming_memory_is_bounded(tmp_path):
    db = _new_db(tmp_path)
    projector = _make(db)
    try:
        # apply 逻辑替换为纯计数（不写库），隔离"是否全量物化"这一内存变量
        projector._apply_locked = types.MethodType(lambda self, event: "applied", projector)

        total = 120_000
        payload = "x" * 256

        def gen():
            for i in range(total):
                yield {
                    "event_id": f"evt_{i}",
                    "aggregate_id": "ses_mem_0000",
                    "seq": i,
                    "type": "tool.requested",
                    "data": {"text": payload},
                }

        tracemalloc.start()
        try:
            result = projector._apply_batch(gen())
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        assert result["applied"] == total
        # 全量物化 120k×~0.5KB ≈ 60MB+；流式应显著低于此门。
        assert peak < 20 * 1024 * 1024, f"峰值内存 {peak/1024/1024:.1f}MB ≥ 20MB（疑似全量物化）"
    finally:
        projector.close()


# ---------------------------------------------------------------------------
# 6. 乱序防护在增量路径上仍成立（水位不回退）
# ---------------------------------------------------------------------------


def test_ld1_out_of_order_watermark_never_regresses(tmp_path):
    db = _new_db(tmp_path)
    conn = sqlite3.connect(db)
    total, last = _seed(conn, n_agg=1, per_agg=11)
    conn.close()

    projector = _make(db)
    try:
        assert projector.catch_up()["applied"] == total
        agg = "ses_ld1_0000"
        before_wm = projector.snapshot()["rm_watermark"][0]["projected_seq"]
        # 重放一条早于水位的旧事件 → 跳过，水位不变
        projector.apply({
            "event_id": f"evt_{agg}_0",
            "aggregate_id": agg,
            "seq": 0,
            "type": "session.created",
            "data": {"session_id": agg, "created_at_ms": BASE_MS},
        })
        assert projector.snapshot()["rm_watermark"][0]["projected_seq"] == before_wm
        assert projector.stats["skipped_out_of_order"] >= 1
    finally:
        projector.close()
