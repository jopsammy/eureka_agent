"""cold 切库 / gzip 归档 / 配额 契约测试。

覆盖（人类裁决：cold.db 满阈值 → 整库移出 + gzip 归档 + 新库续写）：

* 红先证（外部探针）：阈值压到极小 → 旧实现不切库（无 ``cold-*.db.gz``）；
* 切库：出现 ``archive/cold-YYYYMMDDTHHMMSS.db.gz``、未压缩库已删、新 ``cold.db`` 存在；
* 游标：``cold_cursor`` 全量迁移（续点不丢，新库从旧库最后游标继续）；
* 归档只读：``ColdStore.open_archive(path)`` → ``query_only=1`` + 行数可读；
* 数据无损：切库前后 ``cold_event`` 总行数（新库 + 归档解压后）= 切库前已消费总数；
* 配额：80% / 100% 只告警不删除（``quota_status`` 分级 + 归档文件保留）；
* append-only：切库不提供删行入口（归档是整库移出）。

时间墙（代码级）：每用例 ≤30s；整轮 ≤120s。
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.cold.archive import (  # noqa: E402
    archive_dir,
    archive_total_bytes,
    list_archives,
    quota_status,
)
from modules.模块i_EurekaProkaryon.cold.consumer import (  # noqa: E402
    ColdConsumer,
    OutboxReadSource,
)
from modules.模块i_EurekaProkaryon.cold.rotate import (  # noqa: E402
    DEFAULT_COLD_ARCHIVE_MAX_BYTES,
    DEFAULT_COLD_DB_MAX_BYTES,
    ENV_COLD_ARCHIVE_MAX_BYTES,
    ENV_COLD_DB_MAX_BYTES,
    cold_archive_max_bytes,
    cold_db_max_bytes,
    maybe_rotate_cold_db,
    rotate_cold_db,
)
from modules.模块i_EurekaProkaryon.cold.service import ColdPlaneService  # noqa: E402
from modules.模块i_EurekaProkaryon.cold.store import ColdStore, ColdStoreError  # noqa: E402
from modules.模块i_EurekaProkaryon.event.outbox import OutboxPublisher  # noqa: E402
from modules.模块i_EurekaProkaryon.event.store import EventStore  # noqa: E402

CASE_WALL_S = 30.0
ROUND_WALL_S = 120.0
BASE_MS = 1_700_000_000_000


class WallTimeout(BaseException):
    pass


def _raise_in_thread(thread_id: int, exc_type: type) -> bool:
    setter = ctypes.pythonapi.PyThreadState_SetAsyncExc
    setter.argtypes = [ctypes.c_ulong, ctypes.py_object]
    setter.restype = ctypes.c_int
    result = setter(ctypes.c_ulong(thread_id), ctypes.py_object(exc_type))
    if result > 1:
        setter(ctypes.c_ulong(thread_id), ctypes.py_object(SystemExit))
        return False
    return result == 1


@contextlib.contextmanager
def time_wall(label: str, seconds: float = CASE_WALL_S):
    main_thread = threading.get_ident()
    fired = threading.Event()

    def _watch() -> None:
        if fired.wait(seconds):
            return
        _raise_in_thread(main_thread, WallTimeout)

    watchdog = threading.Thread(target=_watch, name=f"wall-{label}", daemon=True)
    started = time.monotonic()
    watchdog.start()
    try:
        yield
    finally:
        fired.set()
        watchdog.join(timeout=1.0)
        elapsed = time.monotonic() - started
        assert elapsed <= seconds, f"WALL[{label}] elapsed {elapsed:.2f}s > {seconds:.1f}s"


@pytest.fixture(scope="module", autouse=True)
def _round_wall():
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= ROUND_WALL_S, f"ROUND WALL exceeded: {elapsed:.2f}s > {ROUND_WALL_S:.1f}s"


@pytest.fixture()
def env():
    root = tempfile.mkdtemp(prefix="cold_rotate_")
    hot = EventStore(os.path.join(root, "prokaryon.db"))
    try:
        yield hot, root
    finally:
        with contextlib.suppress(Exception):
            hot.close()
        shutil.rmtree(root, ignore_errors=True)


def _agg() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _eid() -> str:
    return "evt_" + uuid.uuid4().hex[:20]


def _grant_lease(store: EventStore, session_id: str, token: int = 1) -> None:
    conn = sqlite3.connect(store.db_path, timeout=5)
    try:
        now = int(time.time() * 1000)
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   fencing_token = excluded.fencing_token, state = excluded.state,"
            "   updated_at_ms = excluded.updated_at_ms",
            (session_id, "exec-test", "shard-1", token, "active", now, now + 30000, now),
        )
        conn.commit()
    finally:
        conn.close()


def _seed(store: EventStore, count: int) -> str:
    aggregate_id = _agg()
    _grant_lease(store, aggregate_id)
    for i in range(count):
        store.append(
            {
                "event_id": _eid(),
                "aggregate_id": aggregate_id,
                "seq": None,
                "type": "part.text",
                "data": {"part_id": f"prt_{i}", "type": "text", "text": "x" * 128},
                "durable": True,
                "causation_id": None,
                "correlation_id": None,
                "fencing_token": 1,
                "schema_version": 1,
                "appended_at_ms": BASE_MS + i,
            }
        )
    return aggregate_id


def _consume(cold: ColdStore, hot: EventStore) -> dict:
    publisher = OutboxPublisher(hot, backoff_ms=0, max_backoff_ms=0, batch_size=50)
    try:
        published = publisher.publish_until_empty()
        assert published["remaining"] == 0 and published["failed"] == 0, published
    finally:
        publisher.close()
    consumer = ColdConsumer(cold, OutboxReadSource(store=hot), consumer_id="cold-main", batch_size=50)
    return consumer.consume_all()


def _count_uncompressed(path: str) -> int:
    conn = sqlite3.connect(path, timeout=5)
    try:
        return int(conn.execute("SELECT COUNT(*) FROM cold_event").fetchone()[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. 切库 + gzip 归档 + 游标迁移 + 新库
# ---------------------------------------------------------------------------


def test_rotate_archives_gzip_and_migrates_cursor(env):
    hot, root = env
    with time_wall("rotate-basic"):
        cold_path = os.path.join(root, "cold.db")
        cold = ColdStore(cold_path)
        try:
            _seed(hot, 12)
            consumed = _consume(cold, hot)
            assert consumed["ingested"] == 12, consumed
            before = cold.count_events()
            cursor_before = cold.get_cursor("cold-main")
            assert cursor_before == hot.outbox_latest_rowid()
        finally:
            cold.close()

        fixed = datetime(2026, 1, 23, 4, 5, 6)
        info = rotate_cold_db(cold_path, now=fixed)
        assert info["rotated"] is True, info
        assert info["events"] == before == 12
        assert info["cursors"] == {"cold-main": cursor_before}

        expected = os.path.join(archive_dir(cold_path), "cold-20260123T040506.db.gz")
        assert info["archive"] == expected
        assert os.path.exists(expected)
        assert not os.path.exists(os.path.join(root, "cold-20260123T040506.db"))
        assert not os.path.exists(cold_path + "-wal")
        assert os.path.exists(cold_path)

        new_store = ColdStore(cold_path)
        try:
            assert new_store.count_events() == 0
            assert new_store.get_cursor("cold-main") == cursor_before
        finally:
            new_store.close()

        with ColdStore.open_archive(expected) as arc:
            assert arc.query_only() == 1
            assert arc.count_events() == before
            assert len(arc.list_events(_agg())) == 0
            unpacked = arc.db_path
        # 归档解压临时文件已清理
        assert unpacked != expected
        assert not os.path.exists(unpacked)


# ---------------------------------------------------------------------------
# 2. 阈值判定 / 空库不切
# ---------------------------------------------------------------------------


def test_maybe_rotate_threshold_and_empty_guard(env):
    hot, root = env
    with time_wall("rotate-threshold"):
        cold_path = os.path.join(root, "cold.db")
        cold = ColdStore(cold_path)
        try:
            _seed(hot, 5)
            _consume(cold, hot)
        finally:
            cold.close()

        below = maybe_rotate_cold_db(cold_path, max_bytes=1 << 40)
        assert below["rotated"] is False and below["reason"] == "below-threshold"
        assert list_archives(cold_path) == []

        above = maybe_rotate_cold_db(cold_path, max_bytes=1)
        assert above["rotated"] is True and above["events"] == 5
        assert len(list_archives(cold_path)) == 1

        # 新库为空：阈值继续极小也不产生空归档
        empty = maybe_rotate_cold_db(cold_path, max_bytes=1)
        assert empty["rotated"] is False and empty["reason"] == "empty"
        assert len(list_archives(cold_path)) == 1


# ---------------------------------------------------------------------------
# 3. 数据无损：多次切库后 新库 + 全部归档 = 总消费数
# ---------------------------------------------------------------------------


def test_rotation_is_lossless_across_multiple_archives(env):
    hot, root = env
    with time_wall("rotate-lossless"):
        cold_path = os.path.join(root, "cold.db")
        cold = ColdStore(cold_path)
        total = 0
        try:
            _seed(hot, 7)
            _consume(cold, hot)
            total += 7
        finally:
            cold.close()
        rotate_cold_db(cold_path, now=datetime(2026, 1, 23, 4, 5, 6))

        cold = ColdStore(cold_path)
        try:
            _seed(hot, 9)
            _consume(cold, hot)
            total += 9
        finally:
            cold.close()
        rotate_cold_db(cold_path, now=datetime(2026, 1, 23, 4, 5, 7))

        archives = list_archives(cold_path)
        assert len(archives) == 2
        archived_rows = 0
        for item in archives:
            with ColdStore.open_archive(item["path"]) as arc:
                archived_rows += arc.count_events()
        current_rows = _count_uncompressed(cold_path)
        assert archived_rows + current_rows == total == 16
        assert archived_rows == 16 and current_rows == 0


# ---------------------------------------------------------------------------
# 4. 归档配额：只告警不删除
# ---------------------------------------------------------------------------


def test_archive_quota_levels_never_delete(env):
    _hot, root = env
    with time_wall("rotate-quota"):
        directory = os.path.join(root, "archive")
        os.makedirs(directory, exist_ok=True)
        blob = b"x" * 1000
        for name in ("cold-20260101T000000.db.gz", "cold-20260102T000000.db.gz"):
            with open(os.path.join(directory, name), "wb") as fh:
                fh.write(blob)

        total = archive_total_bytes(os.path.join(root, "cold.db"))
        assert total == 2000

        ok = quota_status(os.path.join(root, "cold.db"), quota_bytes=100_000)
        assert ok["level"] == "ok"

        warn = quota_status(os.path.join(root, "cold.db"), quota_bytes=int(total / 0.9))
        assert warn["level"] == "warn"

        exceeded = quota_status(os.path.join(root, "cold.db"), quota_bytes=total)
        assert exceeded["level"] == "exceeded"

        # 超限不删除（配额只读，不做清理动作）
        assert len(os.listdir(directory)) == 2


def test_rotate_emits_quota_warn_without_deleting(env):
    hot, root = env
    with time_wall("rotate-quota-warn"):
        cold_path = os.path.join(root, "cold.db")
        cold = ColdStore(cold_path)
        try:
            _seed(hot, 3)
            _consume(cold, hot)
        finally:
            cold.close()

        lines: list[str] = []
        rotate_cold_db(cold_path, archive_max_bytes=1, log=lines.append)
        assert any("event=archive-quota" in line for line in lines), lines
        assert any("level=exceeded" in line for line in lines), lines
        assert len(list_archives(cold_path)) == 1


# ---------------------------------------------------------------------------
# 5. env 解析
# ---------------------------------------------------------------------------


def test_env_thresholds_and_defaults(monkeypatch):
    with time_wall("rotate-env"):
        assert cold_db_max_bytes({}) == DEFAULT_COLD_DB_MAX_BYTES
        assert cold_archive_max_bytes({}) == DEFAULT_COLD_ARCHIVE_MAX_BYTES
        assert cold_db_max_bytes({ENV_COLD_DB_MAX_BYTES: "12345"}) == 12345
        assert cold_archive_max_bytes({ENV_COLD_ARCHIVE_MAX_BYTES: "999"}) == 999
        # 非法 / 非正值回退默认
        assert cold_db_max_bytes({ENV_COLD_DB_MAX_BYTES: "nope"}) == DEFAULT_COLD_DB_MAX_BYTES
        assert cold_archive_max_bytes({ENV_COLD_ARCHIVE_MAX_BYTES: "0"}) == (
            DEFAULT_COLD_ARCHIVE_MAX_BYTES
        )

        monkeypatch.setenv(ENV_COLD_DB_MAX_BYTES, "2048")
        assert cold_db_max_bytes() == 2048


# ---------------------------------------------------------------------------
# 6. 生产旁路自动切库（服务线程内停批 → 切库 → 续写）
# ---------------------------------------------------------------------------


def _wait_for(predicate, timeout_s: float, label: str) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    raise AssertionError(f"timeout waiting for {label}")


def test_service_auto_rotates_and_keeps_consuming(env):
    hot, root = env
    with time_wall("rotate-service"):
        _seed(hot, 20)
        cold_path = os.path.join(root, "cold.db")
        service = ColdPlaneService(
            hot.db_path,
            poll_ms=20,
            batch_size=50,
            cold_max_bytes=1,
            archive_max_bytes=10 * 1024 * 1024,
        ).start()
        try:
            _wait_for(lambda: service.stats["rotations"] >= 1, 20.0, "rotation")
            published_before = hot.outbox_latest_rowid()
            _wait_for(
                lambda: service.stats["cursor"] == published_before, 10.0, "cursor catch-up"
            )
            _seed(hot, 5)
            _wait_for(lambda: service.stats["ingested"] >= 25, 10.0, "post-rotation ingest")
        finally:
            service.stop()

        archives = list_archives(cold_path)
        assert archives, "expected at least one archive"
        archived = 0
        for item in archives:
            with ColdStore.open_archive(item["path"]) as arc:
                archived += arc.count_events()
        current = _count_uncompressed(cold_path)
        assert archived + current == 25, (archived, current)
        assert service.stats["rotations"] >= 1
        assert service.stats["last_archive"] in {item["path"] for item in archives}

        store = ColdStore(cold_path)
        try:
            assert store.get_cursor("cold-main") == hot.outbox_latest_rowid()
        finally:
            store.close()


# ---------------------------------------------------------------------------
# 7. 归档不存在 → 显式失败（不静默）
# ---------------------------------------------------------------------------


def test_open_missing_archive_raises(env):
    _hot, root = env
    with time_wall("rotate-missing"):
        with pytest.raises(ColdStoreError) as exc:
            ColdStore.open_archive(os.path.join(root, "archive", "nope.db.gz"))
        assert exc.value.code == "COLD_NOT_READY"

