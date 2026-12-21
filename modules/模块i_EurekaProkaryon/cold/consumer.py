"""cold.consumer · 冷面异步旁路消费者（消费 outbox → ``cold.db``）。

两种等价模式（都幂等，去重键 = ``outbox_id`` / ``event_id``）：

1. **pull（默认推荐）**：:class:`ColdConsumer` 以**只读**连接读热面 ``outbox`` 中
   ``status='published'`` 的行，按 ``rowid`` 升序 ingest 到 ``cold.db``；
   断点游标存 ``cold_cursor``（同一张表内、非账本）。
2. **push**：把 :class:`ColdIngestSink` 作为 ``event.outbox.OutboxPublisher(transport=...)``，
   发布器投递即写入冷面。

分片：``shard_for(aggregate_id) = crc32(aggregate_id) % shard_count``。每个 consumer 只写
自己分片的 aggregate —— **无跨分片逻辑写冲突**（同一 ``cold.db`` 的物理写入由 SQLite WAL +
``busy_timeout`` 串行化，不构成冲突）。

顺序：``rowid`` 升序 = 热面提交序 = per-aggregate ``seq`` 升序。遇到**本分片**尚未
``published`` 的行即停（不越过它），保证不丢行、不乱序；其它分片的行可直接跳过。
"""

from __future__ import annotations

import os
import sqlite3
import time
import zlib
from pathlib import Path
from typing import Any, Mapping, Optional

from ..event.outbox import row_to_outbox
from .store import ColdStore, ColdStoreError

__all__ = [
    "ColdConsumer",
    "ColdIngestSink",
    "OutboxReadSource",
    "shard_for",
    "DEFAULT_BATCH_SIZE",
]

DEFAULT_BATCH_SIZE = 100


def shard_for(aggregate_id: str, shard_count: int) -> int:
    """确定性分片函数（跨进程/跨语言可复算：``zlib.crc32``）。"""
    if not isinstance(aggregate_id, str) or not aggregate_id:
        raise ColdStoreError("COLD_BAD_EVENT", "aggregate_id must be a non-empty string")
    if not isinstance(shard_count, int) or shard_count < 1:
        raise ColdStoreError("COLD_BAD_EVENT", "shard_count must be an integer >= 1")
    return zlib.crc32(aggregate_id.encode("utf-8")) % shard_count


class OutboxReadSource:
    """热面 ``outbox`` 的**只读**源（``file:...?mode=ro`` + ``PRAGMA query_only = ON``）。"""

    def __init__(
        self,
        db_path: Optional[str] = None,
        *,
        store: Optional[Any] = None,
        busy_timeout_ms: int = 5000,
    ) -> None:
        if db_path is None and store is not None:
            db_path = getattr(store, "db_path", None)
        if not db_path:
            raise ColdStoreError("COLD_SOURCE_UNAVAILABLE", "outbox source requires a db path")
        if not os.path.exists(db_path):
            raise ColdStoreError(
                "COLD_SOURCE_UNAVAILABLE", "outbox db not found", {"db_path": db_path}
            )
        self.db_path = db_path
        self._conn = sqlite3.connect(
            Path(db_path).resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=busy_timeout_ms / 1000.0,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        self._conn.execute("PRAGMA query_only = ON")
        self._assert_ready()

    def _assert_ready(self) -> None:
        row = self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'outbox'"
        ).fetchone()
        if row is None:
            raise ColdStoreError(
                "COLD_SOURCE_UNAVAILABLE",
                "outbox table missing; hot plane is not FULL-build ready",
                {"db_path": self.db_path},
            )

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "OutboxReadSource":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def query_only(self) -> int:
        return int(self._conn.execute("PRAGMA query_only").fetchone()[0])

    def read_rows(self, after_rowid: int = 0, limit: int = DEFAULT_BATCH_SIZE) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT rowid AS row_key, * FROM outbox WHERE rowid > ? ORDER BY rowid ASC LIMIT ?",
            (int(after_rowid), int(limit)),
        ).fetchall()
        return [row_to_outbox(row) for row in rows]

    def max_rowid(self) -> int:
        row = self._conn.execute("SELECT MAX(rowid) AS mx FROM outbox").fetchone()
        value = row["mx"] if row is not None else None
        return int(value) if value is not None else 0

    def count(self, status: Optional[str] = None) -> int:
        sql = "SELECT COUNT(*) AS n FROM outbox WHERE 1 = 1"
        params: list[Any] = []
        if status is not None:
            sql += " AND status = ?"
            params.append(status)
        return int(self._conn.execute(sql, params).fetchone()["n"])


class ColdConsumer:
    """按 aggregate 分片消费 outbox 的冷面 consumer（断点续发 + 幂等）。"""

    def __init__(
        self,
        cold: Any,
        source: Any,
        *,
        shard_index: int = 0,
        shard_count: int = 1,
        consumer_id: Optional[str] = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        if not isinstance(shard_count, int) or shard_count < 1:
            raise ColdStoreError("COLD_BAD_EVENT", "shard_count must be an integer >= 1")
        if not isinstance(shard_index, int) or not (0 <= shard_index < shard_count):
            raise ColdStoreError(
                "COLD_BAD_EVENT",
                "shard_index must be in 0..shard_count-1",
                {"shard_index": shard_index, "shard_count": shard_count},
            )
        if not isinstance(batch_size, int) or batch_size < 1:
            raise ColdStoreError("COLD_BAD_EVENT", "batch_size must be an integer >= 1")

        self._owns_cold = isinstance(cold, (str, os.PathLike))
        self.cold: ColdStore = ColdStore(str(cold)) if self._owns_cold else cold
        self._owns_source = isinstance(source, (str, os.PathLike))
        self.source: OutboxReadSource = (
            OutboxReadSource(str(source)) if self._owns_source else source
        )
        self.shard_index = shard_index
        self.shard_count = shard_count
        self.batch_size = batch_size
        self.consumer_id = consumer_id or (
            f"cold-shard-{shard_index}-of-{shard_count}"
        )

    def close(self) -> None:
        if self._owns_source:
            self.source.close()
        if self._owns_cold:
            self.cold.close()

    def __enter__(self) -> "ColdConsumer":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def consume_once(self) -> dict[str, Any]:
        """消费一批（``batch_size``）；返回本轮计数与 ``blocked_on``（本分片未发布行）。"""
        cursor = self.cold.get_cursor(self.consumer_id)
        rows = self.source.read_rows(cursor, self.batch_size)
        scanned = 0
        ingested = 0
        duplicates = 0
        terminal_conflicts = 0
        conflict_aggregates: list[str] = []
        skipped_shard = 0
        last_rowid = cursor
        blocked_on: Optional[str] = None

        for row in rows:
            scanned += 1
            if shard_for(row["aggregate_id"], self.shard_count) != self.shard_index:
                skipped_shard += 1
                last_rowid = int(row["rowid"])
                continue
            if row["status"] != "published":
                blocked_on = str(row["outbox_id"])
                break
            result = self.cold.ingest(row)
            if result == "inserted":
                ingested += 1
            elif result == "skipped_terminal_conflict":
                # 不同终态的续跑终结：账本保留首条、不覆盖；计为显式冲突（不静默吞、不卡游标）。
                terminal_conflicts += 1
                if len(conflict_aggregates) < 50:
                    conflict_aggregates.append(str(row["aggregate_id"]))
            else:
                duplicates += 1
            last_rowid = int(row["rowid"])

        if last_rowid > cursor:
            self.cold.set_cursor(self.consumer_id, last_rowid)

        return {
            "consumer_id": self.consumer_id,
            "scanned": scanned,
            "ingested": ingested,
            "duplicates": duplicates,
            "terminal_conflicts": terminal_conflicts,
            "terminal_conflict_aggregates": conflict_aggregates,
            "skipped_shard": skipped_shard,
            "cursor": last_rowid,
            "blocked_on": blocked_on,
        }

    def consume_all(
        self,
        *,
        max_batches: int = 100,
        deadline_ms: Optional[float] = None,
    ) -> dict[str, Any]:
        """有界循环消费（直到无新行 / 本分片遇未发布行 / 触碰边界）。"""
        started = time.monotonic()
        total = {
            "scanned": 0,
            "ingested": 0,
            "duplicates": 0,
            "terminal_conflicts": 0,
            "skipped_shard": 0,
            "batches": 0,
        }
        stopped: Optional[str] = None
        blocked_on: Optional[str] = None
        for _ in range(max(1, int(max_batches))):
            if deadline_ms is not None and (time.monotonic() - started) * 1000.0 >= deadline_ms:
                stopped = "deadline"
                break
            result = self.consume_once()
            total["batches"] += 1
            for key in ("scanned", "ingested", "duplicates", "terminal_conflicts", "skipped_shard"):
                total[key] += result[key]
            blocked_on = result["blocked_on"]
            if blocked_on is not None:
                break
            if result["scanned"] == 0:
                break
        total["cursor"] = self.cold.get_cursor(self.consumer_id)
        total["blocked_on"] = blocked_on
        total["stopped"] = stopped
        return total


class ColdIngestSink:
    """push 模式：作为 :class:`event.outbox.OutboxPublisher` 的 ``transport``。"""

    def __init__(self, cold: Any) -> None:
        self._owns = isinstance(cold, (str, os.PathLike))
        self.cold: ColdStore = ColdStore(str(cold)) if self._owns else cold
        self.calls = 0

    def __call__(self, message: Mapping[str, Any]) -> str:
        self.calls += 1
        return self.cold.ingest(message)

    def close(self) -> None:
        if self._owns:
            self.cold.close()
