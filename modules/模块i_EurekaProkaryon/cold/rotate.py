"""cold.rotate · ``cold.db`` 切库（满阈值 → 整库移出 → gzip 归档 → 新库续写）。

阈值 / 配额（env 覆盖；缺省见下）：

* ``EUREKA_COLD_DB_MAX_BYTES``：活动库阈值（``cold.db`` + ``-wal`` + ``-shm`` 字节和），
  缺省 **2 GiB**；达到即切库。
* ``EUREKA_COLD_ARCHIVE_MAX_BYTES``：归档总配额（``archive/*.db.gz`` 压缩后字节和），
  缺省 **20 GiB**；超限**只告警不删除**（80% / 100% 各一条 warn）。

切库顺序（调用方必须保证**没有并发写者**；生产侧由 ``ColdPlaneService`` 在消费线程内
停批 → checkpoint → 关闭连接后调用）：

1. ``PRAGMA wal_checkpoint(TRUNCATE)`` + 读 ``cold_cursor`` / ``cold_event`` 计数；
2. 同目录 rename ``cold.db`` → ``cold-<YYYYMMDDTHHMMSS>.db``（Windows 上文件被占用即失败，
   **不改动原库**并抛 ``COLD_ROTATE_BUSY``，下一轮重试）；
3. gzip 到 ``archive/cold-<...>.db.gz``，删除未压缩库与 ``-wal`` / ``-shm``；
4. 新建空 ``cold.db``（重建 DDL）并把旧库的 ``cold_cursor`` 全量迁移（续点不丢）；
5. 计算归档配额，按 80% / 100% 记 warn 日志（不删任何归档）。

**append-only 不变**：归档是「整库移出 + 压缩」，没有任何 ``cold_event`` 删行；本模块
不提供 ``delete/update`` 入口。
"""

from __future__ import annotations

import gzip
import os
import shutil
import sqlite3
from datetime import datetime
from typing import Any, Callable, Mapping, Optional

from .archive import (
    ARCHIVE_SUFFIX,
    archive_dir,
    archive_filename,
    archive_total_bytes,
    list_archives,
    quota_status,
)
from .store import ColdStore, ColdStoreError

__all__ = [
    "DEFAULT_COLD_ARCHIVE_MAX_BYTES",
    "DEFAULT_COLD_DB_MAX_BYTES",
    "ENV_COLD_ARCHIVE_MAX_BYTES",
    "ENV_COLD_DB_MAX_BYTES",
    "cold_archive_max_bytes",
    "cold_db_max_bytes",
    "cold_db_size_bytes",
    "maybe_rotate_cold_db",
    "rotate_cold_db",
]

ENV_COLD_DB_MAX_BYTES = "EUREKA_COLD_DB_MAX_BYTES"
ENV_COLD_ARCHIVE_MAX_BYTES = "EUREKA_COLD_ARCHIVE_MAX_BYTES"

DEFAULT_COLD_DB_MAX_BYTES = 2 * 1024 ** 3
DEFAULT_COLD_ARCHIVE_MAX_BYTES = 20 * 1024 ** 3

_GZIP_LEVEL = 6
_COPY_CHUNK = 1024 * 1024


def _env_bytes(environ: Optional[Mapping[str, str]], name: str, default: int) -> int:
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None:
        return int(default)
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)
    return value if value > 0 else int(default)


def cold_db_max_bytes(environ: Optional[Mapping[str, str]] = None) -> int:
    """活动库切库阈值（env ``EUREKA_COLD_DB_MAX_BYTES``，缺省 2 GiB）。"""
    return _env_bytes(environ, ENV_COLD_DB_MAX_BYTES, DEFAULT_COLD_DB_MAX_BYTES)


def cold_archive_max_bytes(environ: Optional[Mapping[str, str]] = None) -> int:
    """归档总配额（env ``EUREKA_COLD_ARCHIVE_MAX_BYTES``，缺省 20 GiB）。"""
    return _env_bytes(environ, ENV_COLD_ARCHIVE_MAX_BYTES, DEFAULT_COLD_ARCHIVE_MAX_BYTES)


def cold_db_size_bytes(cold_db_path: str) -> int:
    """活动库占用：``cold.db`` + ``-wal`` + ``-shm`` 的字节和（不存在计 0）。"""
    base = os.path.abspath(os.fspath(cold_db_path))
    total = 0
    for path in (base, base + "-wal", base + "-shm"):
        try:
            total += os.path.getsize(path)
        except OSError:
            pass
    return total


def _checkpoint_and_inspect(cold_path: str) -> tuple[list[tuple[str, int]], int]:
    conn = sqlite3.connect(cold_path, timeout=5.0, isolation_level=None)
    try:
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        cursors = [
            (str(row[0]), int(row[1]))
            for row in conn.execute(
                "SELECT consumer_id, last_rowid FROM cold_cursor ORDER BY consumer_id"
            )
        ]
        events = int(conn.execute("SELECT COUNT(*) FROM cold_event").fetchone()[0])
        return cursors, events
    except sqlite3.DatabaseError as exc:
        raise ColdStoreError(
            "COLD_ROTATE_FAILED",
            "cannot inspect cold ledger before rotation",
            {"db_path": cold_path, "error": str(exc)},
        ) from exc
    finally:
        conn.close()


def _unique_archive_paths(cold_dir: str, directory: str, now: datetime) -> tuple[str, str]:
    for attempt in range(0, 100):
        suffix = "" if attempt == 0 else f"-{attempt}"
        name = archive_filename(now, suffix=suffix)
        target_db = os.path.join(cold_dir, name[: -len(ARCHIVE_SUFFIX)] + ".db")
        target_gz = os.path.join(directory, name)
        if not os.path.exists(target_db) and not os.path.exists(target_gz):
            return target_db, target_gz
    raise ColdStoreError(
        "COLD_ROTATE_FAILED", "cannot allocate unique archive name", {"dir": directory}
    )


def _unlink_quiet(path: str) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


def _emit_quota(
    status: Mapping[str, Any], log: Callable[[str], None], cold_db_path: str
) -> None:
    level = status["level"]
    if level == "ok":
        return
    log(
        "[cold] warn event=archive-quota level="
        f"{level} total_bytes={status['total_bytes']} quota_bytes={status['quota_bytes']}"
        f" ratio={status['ratio']:.3f} cold_db={cold_db_path} (archive not deleted: "
        "no human authorization)"
    )


def rotate_cold_db(
    cold_db_path: str,
    *,
    now: Optional[datetime] = None,
    archive_max_bytes: Optional[int] = None,
    log: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """把 ``cold.db`` 整库归档并新建空库（调用方须保证无并发写者）。

    返回 ``{"rotated": bool, ...}``；空库（0 事件）返回 ``rotated=False, reason="empty"``
    且不做任何文件操作（避免阈值极小时产生空归档风暴）。
    """
    logger = log or print
    cold_path = os.path.abspath(os.fspath(cold_db_path))
    if not os.path.exists(cold_path):
        raise ColdStoreError(
            "COLD_NOT_READY", "cold db not found", {"db_path": cold_path}
        )
    cold_dir = os.path.dirname(cold_path)

    cursors, events = _checkpoint_and_inspect(cold_path)
    if events == 0:
        return {
            "rotated": False,
            "reason": "empty",
            "cold_db": cold_path,
            "events": 0,
            "cursors": dict(cursors),
        }

    directory = archive_dir(cold_path)
    os.makedirs(directory, exist_ok=True)
    target_db, target_gz = _unique_archive_paths(cold_dir, directory, now or datetime.now())

    try:
        os.rename(cold_path, target_db)
    except OSError as exc:
        raise ColdStoreError(
            "COLD_ROTATE_BUSY",
            "cannot rename cold.db (file held by another reader/writer); left untouched",
            {"db_path": cold_path, "error": str(exc)},
        ) from exc

    try:
        with open(target_db, "rb") as src, gzip.open(
            target_gz, "wb", compresslevel=_GZIP_LEVEL
        ) as dst:
            shutil.copyfileobj(src, dst, _COPY_CHUNK)
    except BaseException as exc:
        _unlink_quiet(target_gz)
        if not os.path.exists(cold_path):
            try:
                os.rename(target_db, cold_path)
            except OSError:
                pass
        raise ColdStoreError(
            "COLD_ROTATE_FAILED",
            "gzip archive failed; rolled back (cold.db restored)",
            {"db_path": cold_path, "target": target_gz, "error": str(exc)},
        ) from exc

    # 归档成功后：删除未压缩归档库 + 活动库 sidecar（checkpoint TRUNCATE 后已空）。
    _unlink_quiet(target_db)
    for suffix in ("-wal", "-shm"):
        _unlink_quiet(target_db + suffix)
        _unlink_quiet(cold_path + suffix)

    store = ColdStore(cold_path)
    try:
        for consumer_id, last_rowid in cursors:
            store.set_cursor(consumer_id, last_rowid)
    finally:
        store.close()

    quota = quota_status(
        cold_path,
        archive_max_bytes if archive_max_bytes is not None else cold_archive_max_bytes(),
    )
    _emit_quota(quota, logger, cold_path)
    return {
        "rotated": True,
        "cold_db": cold_path,
        "archive": target_gz,
        "events": events,
        "cursors": dict(cursors),
        "archive_total_bytes": quota["total_bytes"],
        "quota": quota,
        "archives": len(list_archives(cold_path)),
    }


def maybe_rotate_cold_db(
    cold_db_path: str,
    *,
    max_bytes: Optional[int] = None,
    archive_max_bytes: Optional[int] = None,
    now: Optional[datetime] = None,
    log: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """阈值判定 + 切库（``max_bytes`` 缺省取 env / 2 GiB）。"""
    cold_path = os.path.abspath(os.fspath(cold_db_path))
    threshold = int(max_bytes) if max_bytes is not None else cold_db_max_bytes()
    size = cold_db_size_bytes(cold_path)
    if size < threshold:
        return {
            "rotated": False,
            "reason": "below-threshold",
            "cold_db": cold_path,
            "size_bytes": size,
            "max_bytes": threshold,
        }
    info = rotate_cold_db(
        cold_path, now=now, archive_max_bytes=archive_max_bytes, log=log
    )
    info["size_bytes"] = size
    info["max_bytes"] = threshold
    return info
