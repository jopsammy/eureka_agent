"""event.outbox · 事务性 outbox（FULL-BUILD · 组 B）。

**身份**：真相热面（A0-HOT）的**事务性 outbox** 落地件。旧状态 = 仅契约文本
（``contracts/truth_hot_contract@0.md §九`` 登记为「否」）；本模块把它落为运行期表与发布器。

硬语义（build_b 验收口径）：

* **同事务**：``EventStore.append`` / ``EventStore.terminal`` 在**同一个** ``BEGIN IMMEDIATE``
  事务内写 ``event`` / ``event_sequence`` / ``outbox`` 三张表；outbox 写失败 → 整笔回滚
  （事件不落账，outbox 不落账）。terminal 走 ``append`` 同一路径，故天然同事务。
* **列（字段即列名，冻结）**：``outbox_id, event_id, aggregate_id, seq, type, payload,
  created_at_ms, status, attempts, published_at_ms``。
* **至少一次**：投递成功与 ``status='published'`` 标记是两步；两步之间崩溃 → 行仍
  ``pending`` → 重启后续发（重复投递由消费方按 ``outbox_id`` / ``event_id`` 去重）。
* **幂等标记**：``UPDATE ... WHERE status='pending'`` 是原子 compare-and-set；并发/重复
  发布者不会把同一行重复计入 ``published``。
* **按 seq 顺序**：热面写入是单写者串行事务，``outbox.rowid`` 的插入序是全局提交序的
  一个线性扩展，因而对每个 aggregate 必然 ``seq`` 升序；发布器按 ``rowid`` 升序取行。
* **断点续发**：游标 = 行状态本身（``pending`` / ``published`` / ``failed``），不依赖进程内状态。
* **有界重试 + 退避**：``attempts`` 累计到 ``max_attempts`` → ``failed``（死信，不再重试）；
  重试间隔 = 指数退避（``backoff_ms * 2**(attempts-1)``，上限 ``max_backoff_ms``）。
* **失败不阻塞写入路径**：发布器在锁外投递、锁内只做取行/标记；投递异常不进入 append
  事务，也不改变 append 的返回语义。
* **不改变既有语义**：``seq`` / ``event_id`` / ``fencing_token`` 语义、append 拒绝码、
  9 项 AEP 语义均不变；本模块只**追加**一张表与一个旁路发布器。

本模块**不** import ``event.store``（避免循环）；``EventStore`` 反向引用本模块的纯函数。
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from typing import Any, Callable, Iterable, Mapping, Optional, Protocol, runtime_checkable

__all__ = [
    "OUTBOX_TABLE",
    "OUTBOX_COLUMNS",
    "OUTBOX_STATUSES",
    "OUTBOX_DDL",
    "DEFAULT_MAX_ATTEMPTS",
    "DEFAULT_BACKOFF_MS",
    "DEFAULT_MAX_BACKOFF_MS",
    "DEFAULT_BATCH_SIZE",
    "PublisherCrash",
    "OutboxPublisher",
    "build_outbox_row",
    "canonical_json",
    "ensure_outbox_schema",
    "insert_outbox_row",
    "new_outbox_id",
    "outbox_table_present",
    "row_to_outbox",
]

OUTBOX_TABLE = "outbox"

#: 冻结列（顺序即契约文档顺序；不增删改）
OUTBOX_COLUMNS: tuple[str, ...] = (
    "outbox_id",
    "event_id",
    "aggregate_id",
    "seq",
    "type",
    "payload",
    "created_at_ms",
    "status",
    "attempts",
    "published_at_ms",
)

OUTBOX_STATUSES = ("pending", "published", "failed")

DEFAULT_MAX_ATTEMPTS = 5
DEFAULT_BACKOFF_MS = 25
DEFAULT_MAX_BACKOFF_MS = 1000
DEFAULT_BATCH_SIZE = 100

#: 与 ``event.store.ENVELOPE_FIELDS`` 同形（payload 存完整 durable 信封）
_ENVELOPE_FIELDS: tuple[str, ...] = (
    "event_id",
    "aggregate_id",
    "seq",
    "type",
    "data",
    "durable",
    "causation_id",
    "correlation_id",
    "fencing_token",
    "schema_version",
    "appended_at_ms",
)

OUTBOX_DDL = """
CREATE TABLE IF NOT EXISTS outbox (
  outbox_id       TEXT PRIMARY KEY,
  event_id        TEXT NOT NULL,
  aggregate_id    TEXT NOT NULL,
  seq             INTEGER NOT NULL CHECK (seq >= 0),
  type            TEXT NOT NULL,
  payload         TEXT NOT NULL,
  created_at_ms   INTEGER NOT NULL,
  status          TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','published','failed')),
  attempts        INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  published_at_ms INTEGER
);

CREATE UNIQUE INDEX IF NOT EXISTS outbox_event_id_uidx ON outbox(event_id);
CREATE UNIQUE INDEX IF NOT EXISTS outbox_aggregate_seq_uidx ON outbox(aggregate_id, seq);
CREATE INDEX IF NOT EXISTS outbox_status_idx ON outbox(status);
"""


class PublisherCrash(BaseException):
    """发布器「被 kill」的显式信号（BaseException：不被 ``except Exception`` 吞掉）。

    测试用 transport 在「已投递、未标记」窗口抛出本异常，模拟进程在两步之间死亡；
    行保持 ``pending``，重启发布器后应续发（消费者按 outbox_id 去重）。
    """


# ---------------------------------------------------------------------------
# 纯函数：JSON / 建表 / 插行
# ---------------------------------------------------------------------------


def canonical_json(value: Any) -> str:
    """规范化 JSON（键序固定 + 无多余空白）——payload / 去重比较的一致口径。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def new_outbox_id() -> str:
    """生成 outbox 行标识（``obx_`` + 24 位小写 hex）。契约不约束格式，仅要求稳定唯一。"""
    return "obx_" + uuid.uuid4().hex[:24]


def ensure_outbox_schema(conn: sqlite3.Connection) -> None:
    """幂等建 ``outbox`` 表与索引（``CREATE ... IF NOT EXISTS``；无 DELETE/UPDATE/DROP）。"""
    conn.executescript(OUTBOX_DDL)


def outbox_table_present(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (OUTBOX_TABLE,)
    ).fetchone()
    return row is not None


def build_outbox_row(
    envelope: Mapping[str, Any],
    *,
    outbox_id: Optional[str] = None,
    status: str = "pending",
) -> dict[str, Any]:
    """把**已解析**的 durable 信封转成 outbox 行（payload = 完整信封规范化 JSON）。"""
    missing = [name for name in _ENVELOPE_FIELDS if name not in envelope]
    if missing:
        raise ValueError(f"outbox envelope missing field(s): {missing}")
    payload = {name: envelope[name] for name in _ENVELOPE_FIELDS}
    if status not in OUTBOX_STATUSES:
        raise ValueError(f"invalid outbox status: {status!r}")
    return {
        "outbox_id": outbox_id or new_outbox_id(),
        "event_id": payload["event_id"],
        "aggregate_id": payload["aggregate_id"],
        "seq": int(payload["seq"]),
        "type": payload["type"],
        "payload": canonical_json(payload),
        "created_at_ms": int(payload["appended_at_ms"]),
        "status": status,
        "attempts": 0,
        "published_at_ms": None,
    }


def insert_outbox_row(
    conn: sqlite3.Connection,
    envelope: Mapping[str, Any],
    *,
    outbox_id: Optional[str] = None,
) -> dict[str, Any]:
    """**调用方必须已开启事务**（``append`` 的 ``BEGIN IMMEDIATE``）；本函数只 INSERT。"""
    record = build_outbox_row(envelope, outbox_id=outbox_id)
    conn.execute(
        "INSERT INTO outbox (outbox_id, event_id, aggregate_id, seq, type, payload,"
        " created_at_ms, status, attempts, published_at_ms)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            record["outbox_id"],
            record["event_id"],
            record["aggregate_id"],
            record["seq"],
            record["type"],
            record["payload"],
            record["created_at_ms"],
            record["status"],
            record["attempts"],
            record["published_at_ms"],
        ),
    )
    return record


def row_to_outbox(row: sqlite3.Row) -> dict[str, Any]:
    """SQLite 行 → outbox 记录（``payload`` 解析为信封 dict；附 ``rowid`` 游标）。"""
    keys = set(row.keys())
    record = {
        "outbox_id": row["outbox_id"],
        "event_id": row["event_id"],
        "aggregate_id": row["aggregate_id"],
        "seq": int(row["seq"]),
        "type": row["type"],
        "payload": json.loads(row["payload"]),
        "created_at_ms": int(row["created_at_ms"]),
        "status": row["status"],
        "attempts": int(row["attempts"]),
        "published_at_ms": (
            int(row["published_at_ms"]) if row["published_at_ms"] is not None else None
        ),
    }
    if "rowid" in keys:
        record["rowid"] = int(row["rowid"])
    if "row_key" in keys:
        record["rowid"] = int(row["row_key"])
    return record


# ---------------------------------------------------------------------------
# 发布器
# ---------------------------------------------------------------------------


@runtime_checkable
class OutboxTransport(Protocol):
    """投递通道：收到投递消息，正常返回 = 已投递；抛异常 = 未投递（进入重试）。"""

    def __call__(self, message: Mapping[str, Any]) -> Any: ...


class OutboxPublisher:
    """事务性 outbox 发布器（至少一次、幂等标记、按 seq 顺序、断点续发、有界重试）。

    参数
    ----
    target
        :class:`event.store.EventStore`（借用其唯一写连接 + 锁，保持单写者纪律）
        或 SQLite 路径（自建一条仅用于 outbox 状态读写的连接）。
    transport
        投递函数；在**锁外**调用（慢投递不阻塞 append）。``None`` = 只做状态推进（测试/演练）。
    batch_size / max_attempts / backoff_ms / max_backoff_ms
        单轮取行上限 / 重试上限 / 指数退避基数与上限。
    clock_ms
        时钟注入（测试），默认 ``time.time()*1000``。
    """

    def __init__(
        self,
        target: Any,
        *,
        transport: Optional[Callable[[Mapping[str, Any]], Any]] = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_ms: float = DEFAULT_BACKOFF_MS,
        max_backoff_ms: float = DEFAULT_MAX_BACKOFF_MS,
        clock_ms: Optional[Callable[[], int]] = None,
        label: str = "outbox-publisher",
    ) -> None:
        if not isinstance(target, (str, os.PathLike)) and not hasattr(target, "_same_writer"):
            raise TypeError("target must be a db path or an EventStore-like object")
        if not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError("batch_size must be an integer >= 1")
        if not isinstance(max_attempts, int) or max_attempts < 1:
            raise ValueError("max_attempts must be an integer >= 1")
        if backoff_ms < 0 or max_backoff_ms < 0:
            raise ValueError("backoff values must be >= 0")

        self.label = label
        self.batch_size = int(batch_size)
        self.max_attempts = int(max_attempts)
        self.backoff_ms = float(backoff_ms)
        self.max_backoff_ms = float(max_backoff_ms)
        self._transport = transport
        self._clock = clock_ms or (lambda: int(time.time() * 1000))

        self._lock = threading.RLock()
        self._store = None
        self._owns_conn = False
        self._conn: Optional[sqlite3.Connection] = None
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._closed = False

        if isinstance(target, (str, os.PathLike)):
            self.db_path = str(target)
            conn = sqlite3.connect(
                self.db_path, timeout=5.0, check_same_thread=False, isolation_level=None
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA busy_timeout = 5000")
            self._conn = conn
            self._owns_conn = True
        else:
            self._store = target
            self.db_path = getattr(target, "db_path", "")
            self._conn, self._lock = target._same_writer()  # type: ignore[attr-defined]

        self.stats: dict[str, Any] = {
            "delivered": 0,
            "published": 0,
            "failed": 0,
            "retried": 0,
            "attempts": 0,
            "duplicates": 0,
            "rounds": 0,
            "last_error": None,
        }

    # -- 生命周期 ----------------------------------------------------------

    def close(self) -> None:
        self.stop()
        with self._lock:
            if self._closed:
                return
            if self._owns_conn and self._conn is not None:
                self._conn.close()
            self._closed = True

    def __enter__(self) -> "OutboxPublisher":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def start(self, poll_ms: float = 50.0) -> "OutboxPublisher":
        """后台线程循环发布（``stop()`` 结束；异常记 ``stats['last_error']`` 不杀线程）。"""
        if self._thread is not None:
            return self
        self._stop.clear()

        def _loop() -> None:
            while not self._stop.is_set():
                try:
                    result = self.publish_once()
                    self.stats["last_error"] = None
                    if result["remaining"] == 0:
                        self._stop.wait(max(0.0, poll_ms / 1000.0))
                except BaseException as exc:  # noqa: BLE001 - 后台线程不得静默死亡
                    self.stats["last_error"] = f"{type(exc).__name__}: {exc}"
                    self._stop.wait(max(0.0, poll_ms / 1000.0))

        self._thread = threading.Thread(target=_loop, name=self.label, daemon=True)
        self._thread.start()
        return self

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)

    # -- 发布 --------------------------------------------------------------

    def publish_once(
        self,
        *,
        deadline_ms: Optional[float] = None,
        max_rows: Optional[int] = None,
    ) -> dict[str, Any]:
        """发布一轮 pending 行（按 ``rowid`` 升序 = 提交序 = per-aggregate seq 升序）。

        返回本轮的增量计数 + ``remaining``（仍 pending 的行数）+ ``stopped``
        （``None`` / ``stop`` / ``deadline``）。
        """
        started = time.monotonic()
        delta = {
            "delivered": 0,
            "published": 0,
            "failed": 0,
            "retried": 0,
            "attempts": 0,
            "duplicates": 0,
        }
        limit = self.batch_size if max_rows is None else min(self.batch_size, int(max_rows))
        rows = self._fetch_pending(limit)
        stopped: Optional[str] = None

        for row in rows:
            if self._stop.is_set():
                stopped = "stop"
                break
            if deadline_ms is not None and (time.monotonic() - started) * 1000.0 >= deadline_ms:
                stopped = "deadline"
                break

            message = _delivery_message(row)
            while True:
                if self._stop.is_set():
                    stopped = "stop"
                    break
                if (
                    deadline_ms is not None
                    and (time.monotonic() - started) * 1000.0 >= deadline_ms
                ):
                    stopped = "deadline"
                    break

                delta["attempts"] += 1
                self.stats["attempts"] += 1
                try:
                    if self._transport is not None:
                        self._transport(message)
                    delta["delivered"] += 1
                    self.stats["delivered"] += 1
                except PublisherCrash:
                    # 已投递 / 未标记窗口的「被 kill」：保持 pending，不吞、不标记
                    raise
                except Exception as exc:  # noqa: BLE001 - 单行失败不得拖垮写路径
                    self.stats["last_error"] = f"{type(exc).__name__}: {exc}"
                    status = self._record_failure(row["outbox_id"])
                    if status == "failed":
                        delta["failed"] += 1
                        self.stats["failed"] += 1
                        break
                    delta["retried"] += 1
                    self.stats["retried"] += 1
                    delay = self._backoff_delay(row["attempts"] + 1)
                    if not self._sleep_ms(delay):
                        stopped = "stop"
                        break
                    continue

                if self._mark_published(row["outbox_id"], self._clock()):
                    delta["published"] += 1
                    self.stats["published"] += 1
                else:
                    # 另一发布者已标记（幂等 CAS 失败）→ 计重复，不重复计数
                    delta["duplicates"] += 1
                    self.stats["duplicates"] += 1
                break

            if stopped is not None:
                break

        self.stats["rounds"] += 1
        delta["remaining"] = self.count_pending()
        delta["stopped"] = stopped
        return delta

    def publish_until_empty(
        self,
        *,
        max_rounds: int = 100,
        deadline_ms: Optional[float] = None,
    ) -> dict[str, Any]:
        """有界循环调用 :meth:`publish_once`（直到无 pending / 无进展 / 触碰边界）。"""
        started = time.monotonic()
        total = {
            "delivered": 0,
            "published": 0,
            "failed": 0,
            "retried": 0,
            "attempts": 0,
            "duplicates": 0,
            "rounds": 0,
        }
        stopped: Optional[str] = None
        for _ in range(max(1, int(max_rounds))):
            if deadline_ms is not None and (time.monotonic() - started) * 1000.0 >= deadline_ms:
                stopped = "deadline"
                break
            result = self.publish_once(deadline_ms=deadline_ms)
            total["rounds"] += 1
            for key in ("delivered", "published", "failed", "retried", "attempts", "duplicates"):
                total[key] += result[key]
            if result["stopped"] is not None:
                stopped = result["stopped"]
                break
            if result["published"] == 0 and result["failed"] == 0:
                # 无进展：要么已空，要么全部 pending 行本轮都未成功（有界重试已到上限）
                break
        total["remaining"] = self.count_pending()
        total["stopped"] = stopped
        return total

    # -- 读/写内部 ---------------------------------------------------------

    def count_pending(self) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) AS n FROM outbox WHERE status = 'pending'"
            ).fetchone()
        return int(row["n"])

    def _fetch_pending(self, limit: int) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT rowid AS row_key, * FROM outbox WHERE status = 'pending'"
                " ORDER BY rowid ASC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [row_to_outbox(row) for row in rows]

    def _mark_published(self, outbox_id: str, published_at_ms: int) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE outbox SET status = 'published', published_at_ms = ?"
                " WHERE outbox_id = ? AND status = 'pending'",
                (int(published_at_ms), outbox_id),
            )
            return cursor.rowcount == 1

    def _record_failure(self, outbox_id: str) -> str:
        """``attempts += 1``；达到上限 → ``failed``（死信）。返回新状态。"""
        with self._lock:
            self._conn.execute(
                "UPDATE outbox SET attempts = attempts + 1,"
                " status = CASE WHEN attempts + 1 >= ? THEN 'failed' ELSE 'pending' END"
                " WHERE outbox_id = ?",
                (self.max_attempts, outbox_id),
            )
            row = self._conn.execute(
                "SELECT status FROM outbox WHERE outbox_id = ?", (outbox_id,)
            ).fetchone()
        return str(row["status"]) if row is not None else "missing"

    def _backoff_delay(self, attempts: int) -> float:
        exponent = max(0, int(attempts) - 1)
        delay = self.backoff_ms * (2**exponent)
        return min(delay, self.max_backoff_ms)

    def _sleep_ms(self, delay_ms: float) -> bool:
        """可中断等待；返回 ``False`` = 收到 stop。"""
        if delay_ms <= 0:
            return not self._stop.is_set()
        return not self._stop.wait(delay_ms / 1000.0)


def _delivery_message(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "outbox_id": row["outbox_id"],
        "event_id": row["event_id"],
        "aggregate_id": row["aggregate_id"],
        "seq": int(row["seq"]),
        "type": row["type"],
        "payload": row["payload"],
    }
