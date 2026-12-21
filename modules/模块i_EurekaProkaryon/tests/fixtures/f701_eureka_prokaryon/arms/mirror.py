"""F701 E0-ARM-HARNESS · opencode event → sidecar 兼容 event 表镜像器。

为什么需要：opencode 1.19.0 的 ``event`` 表列 = ``id, aggregate_id, seq, type, data``
（**无** event_id / durable / appended_at_ms）。探针只读 canonical 形状，故本镜像在
**sidecar** ``arm.db`` 中重建兼容 ``event`` 表：

    event(event_id TEXT PK, aggregate_id, seq, type, data, durable,
          causation_id, correlation_id, fencing_token, schema_version,
          appended_at_ms INTEGER)

纪律：
  - **只读源库**（``mode=ro``，WAL 可读）；从不写 opencode DB。
  - **单调 / 可续 / 幂等**：按源表 ``rowid`` 递增游标；``last_rowid`` 持久化；
    ``event_id`` 已存在则跳过（PK 冲突忽略）；``(aggregate_id, seq)`` 冲突时
    回退到 sidecar 内该 aggregate 的下一个空 seq（保持 seq 连续）。
  - DB busy / 锁冲突：捕获 sqlite3.Error，下个周期重试，**不崩**。
  - ``stop()`` 前做最后一次 flush 并落游标。

**已知偏置（必须写入 README）**：``appended_at_ms`` = 镜像**观察到**该行的时刻，
不是核侧原始写入时刻 ⇒ M1 静止判定存在 **≤ 轮询间隔（5ms）** 的偏置（外加 SQLite
读提交延迟）。这是**观测时钟**，不是伪造：sidecar 仅承载可观测证据。

另：本模块同时提供 ``append_audit()`` 供基线臂适配器落**自身动作**审计行
（``type`` 以 ``arm.`` 前缀命名，绝不冒充核侧语义；绝不伪造 ``session.terminal``）。
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
import urllib.parse
import uuid
from typing import Any

DEFAULT_POLL_MS = 5.0

EVENT_DDL = """
CREATE TABLE IF NOT EXISTS event (
  event_id       TEXT PRIMARY KEY,
  aggregate_id   TEXT NOT NULL,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  type           TEXT NOT NULL,
  data           TEXT NOT NULL,
  durable        INTEGER NOT NULL CHECK (durable IN (0,1)),
  causation_id   TEXT,
  correlation_id TEXT,
  fencing_token  INTEGER NOT NULL CHECK (fencing_token >= 1),
  schema_version INTEGER NOT NULL CHECK (schema_version >= 1),
  appended_at_ms INTEGER NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS event_aggregate_seq_uidx ON event(aggregate_id, seq);
CREATE INDEX IF NOT EXISTS event_aggregate_type_seq_idx ON event(aggregate_id, type, seq);
CREATE INDEX IF NOT EXISTS event_appended_idx ON event(appended_at_ms);
CREATE TABLE IF NOT EXISTS mirror_state (k TEXT PRIMARY KEY, v TEXT NOT NULL);
"""


def _uri(path: str) -> str:
    return "file:" + urllib.parse.quote(os.path.abspath(path).replace("\\", "/")) + "?mode=ro"


class Mirror:
    """后台 5ms 轮询 opencode ``event`` 表 → sidecar 兼容表。"""

    def __init__(self, source_db: str, sidecar_db: str, poll_ms: float = DEFAULT_POLL_MS) -> None:
        self.source_db = os.path.abspath(source_db)
        self.sidecar_db = os.path.abspath(sidecar_db)
        self.poll_ms = float(poll_ms)
        self._lock = threading.RLock()
        self._conn: sqlite3.Connection | None = None
        self._src: sqlite3.Connection | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._last_rowid = 0
        self._started_at_ms = 0
        self._synced_rows = 0
        self._sync_cycles = 0
        self._errors: list[str] = []
        self._max_cycle_ms = 0.0
        self._last_observed_at_ms = 0
        self._audit_seq = 0
        # opencode aggregate_id → canonical session_id（探针按 canonical 查询，必须重映射）
        self.resolver: Any = None
        self._pending: dict[str, int] = {}
        self._pending_timeout_ms = 2000

    # ------------------------------------------------------------------ life
    def start(self) -> "Mirror":
        parent = os.path.dirname(self.sidecar_db)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._conn = sqlite3.connect(self.sidecar_db, timeout=10.0, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(EVENT_DDL)
        self._last_rowid = int(self._meta_get("last_rowid") or 0)
        self._started_at_ms = int(time.time() * 1000)
        self._thread = threading.Thread(target=self._loop, name="f701-mirror", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.join(timeout=5.0)
        # 最后一次 flush：确保已提交到源库的行都被镜像
        try:
            self.sync_once()
        except Exception as exc:  # noqa: BLE001 - stop 不抛
            self._errors.append(f"final_sync:{type(exc).__name__}:{exc}")
        with self._lock:
            if self._conn is not None:
                try:
                    self._meta_set("last_rowid", str(self._last_rowid))
                    self._conn.commit()
                    self._conn.close()
                except sqlite3.Error:
                    pass
                self._conn = None
            if self._src is not None:
                try:
                    self._src.close()
                except sqlite3.Error:
                    pass
                self._src = None

    # ------------------------------------------------------------------ loop
    def _loop(self) -> None:
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                self.sync_once()
            except Exception as exc:  # noqa: BLE001 - 轮询不得崩
                with self._lock:
                    if len(self._errors) < 50:
                        self._errors.append(f"loop:{type(exc).__name__}:{exc}")
            cycle_ms = (time.monotonic() - started) * 1000.0
            with self._lock:
                self._sync_cycles += 1
                if cycle_ms > self._max_cycle_ms:
                    self._max_cycle_ms = cycle_ms
            left = self.poll_ms / 1000.0 - (time.monotonic() - started)
            if left > 0:
                time.sleep(left)

    def sync_once(self) -> int:
        with self._lock:
            conn = self._conn
            if conn is None:
                return 0
            if self._src is None:
                try:
                    self._src = sqlite3.connect(_uri(self.source_db), uri=True, timeout=2.0)
                except sqlite3.Error as exc:
                    if len(self._errors) < 50:
                        self._errors.append(f"source_open:{exc}")
                    return 0
            try:
                rows = self._src.execute(
                    "SELECT rowid, id, aggregate_id, seq, type, data FROM event "
                    "WHERE rowid > ? ORDER BY rowid ASC",
                    (self._last_rowid,),
                ).fetchall()
            except sqlite3.Error as exc:
                # busy / 源库重建 → 关闭源连接，下周期重开
                try:
                    self._src.close()
                except sqlite3.Error:
                    pass
                self._src = None
                if len(self._errors) < 50:
                    self._errors.append(f"source_read:{exc}")
                return 0

            written = 0
            for rowid, event_id, aggregate_id, seq, type_, data in rows:
                try:
                    raw_aggregate = str(aggregate_id)
                    aggregate = self._resolve_aggregate(raw_aggregate)
                    if aggregate is None:
                        # 映射尚未建立（适配器 create → opencode 返回 id 之间的窗口）：
                        # 短暂挂起，避免把 opencode id 写成 aggregate 导致探针查不到。
                        now = int(time.time() * 1000)
                        first = self._pending.setdefault(raw_aggregate, now)
                        if (now - first) < self._pending_timeout_ms and raw_aggregate.startswith("ses_"):
                            break
                        aggregate = raw_aggregate
                    self._pending.pop(raw_aggregate, None)
                    self._insert_mirrored(
                        str(event_id), aggregate, int(seq), str(type_),
                        data if isinstance(data, str) else str(data),
                    )
                except sqlite3.Error as exc:
                    if len(self._errors) < 50:
                        self._errors.append(f"insert_rowid={rowid}:{exc}")
                    break  # 不推进游标，下周期重试
                self._last_rowid = max(self._last_rowid, int(rowid))
                written += 1
                self._synced_rows += 1
            if written:
                self._last_observed_at_ms = int(time.time() * 1000)
                self._meta_set("last_rowid", str(self._last_rowid))
            conn.commit()
            return written

    def _insert_mirrored(self, event_id: str, aggregate_id: str, seq: int, type_: str, data: str) -> None:
        """幂等插入；event_id 已存在 → 跳过；seq 冲突 → 回退到下一个空 seq。"""
        conn = self._conn
        assert conn is not None
        if conn.execute("SELECT 1 FROM event WHERE event_id = ?", (event_id,)).fetchone():
            return
        ts = int(time.time() * 1000)
        candidate = int(seq)
        for _ in range(64):
            try:
                conn.execute(
                    "INSERT INTO event(event_id, aggregate_id, seq, type, data, durable, "
                    "causation_id, correlation_id, fencing_token, schema_version, appended_at_ms) "
                    "VALUES(?,?,?,?,?,1,NULL,NULL,1,1,?)",
                    (event_id, aggregate_id, candidate, type_, data, ts),
                )
                return
            except sqlite3.IntegrityError:
                candidate = self._next_seq(aggregate_id)
        raise sqlite3.IntegrityError(f"seq_collision_unresolved aggregate={aggregate_id} seq={seq}")

    # ------------------------------------------------------------- adapter 审计
    def append_audit(
        self,
        aggregate_id: str,
        type_: str,
        data: dict[str, Any],
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """落**适配器自身**动作审计行（type 必须以 ``arm.`` 开头；不冒充核侧事件）。"""
        if not str(type_).startswith("arm."):
            raise ValueError("append_audit requires type_ prefix 'arm.' (adapter-authored only)")
        import json

        with self._lock:
            conn = self._conn
            if conn is None:
                raise RuntimeError("mirror_not_started")
            self._audit_seq += 1
            seq = self._next_seq(aggregate_id)
            event_id = "evtarm_" + uuid.uuid4().hex
            ts = int(time.time() * 1000)
            conn.execute(
                "INSERT INTO event(event_id, aggregate_id, seq, type, data, durable, "
                "causation_id, correlation_id, fencing_token, schema_version, appended_at_ms) "
                "VALUES(?,?,?,?,?,1,NULL,?,1,1,?)",
                (event_id, aggregate_id, seq, str(type_),
                 json.dumps(data, ensure_ascii=False, sort_keys=True), correlation_id, ts),
            )
            conn.commit()
            return {
                "event_id": event_id,
                "aggregate_id": aggregate_id,
                "seq": seq,
                "type": type_,
                "appended_at_ms": ts,
            }

    # ------------------------------------------------------------------ reads
    def count_events(self) -> int:
        with self._lock:
            conn = self._conn
            if conn is None:
                return 0
            try:
                return int(conn.execute("SELECT count(*) FROM event").fetchone()[0])
            except sqlite3.Error:
                return 0

    def count_terminal(self) -> int:
        with self._lock:
            conn = self._conn
            if conn is None:
                return 0
            try:
                return int(conn.execute(
                    "SELECT count(*) FROM event WHERE type = 'session.terminal'"
                ).fetchone()[0])
            except sqlite3.Error:
                return 0

    def counter_snapshot(self) -> dict[str, int]:
        """**单条 SQL / 单次快照**同时取 events 与 terminal（与探针 --db 同一文件同一表）。

        适配器 /healthz 的 ``counters.events_appended_total`` 与 ``terminal_total`` 一律由
        本方法给出，避免两个计数器来自不同语句 / 不同源的边界差。
        """
        with self._lock:
            conn = self._conn
            if conn is None:
                return {"events_appended_total": 0, "terminal_total": 0}
            try:
                row = conn.execute(
                    "SELECT count(*) AS n, "
                    "coalesce(sum(CASE WHEN type = 'session.terminal' THEN 1 ELSE 0 END), 0) AS t "
                    "FROM event"
                ).fetchone()
                return {"events_appended_total": int(row[0] or 0), "terminal_total": int(row[1] or 0)}
            except sqlite3.Error:
                return {"events_appended_total": 0, "terminal_total": 0}

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "source_db": self.source_db,
                "sidecar_db": self.sidecar_db,
                "poll_ms": self.poll_ms,
                "sync_cycles": self._sync_cycles,
                "synced_rows": self._synced_rows,
                "max_cycle_ms": round(self._max_cycle_ms, 3),
                "last_rowid": self._last_rowid,
                "last_observed_at_ms": self._last_observed_at_ms,
                "started_at_ms": self._started_at_ms,
                "errors": list(self._errors[-20:]),
                "count_events": self.count_events(),
            }

    # ---------------------------------------------------------------- helpers
    def _resolve_aggregate(self, aggregate_id: str) -> str | None:
        """canonical 映射：探针用 canonical session_id 查询 sidecar，故镜像时必须重映射。

        返回 None = 映射尚未建立（由调用方短暂挂起该行）。
        """
        resolver = self.resolver
        if resolver is None:
            return aggregate_id
        try:
            mapped = resolver(aggregate_id)
        except Exception:  # noqa: BLE001 - 解析失败保留原 id，不丢行
            return aggregate_id
        return str(mapped) if mapped else None

    def _next_seq(self, aggregate_id: str) -> int:
        conn = self._conn
        assert conn is not None
        row = conn.execute(
            "SELECT coalesce(max(seq), -1) + 1 FROM event WHERE aggregate_id = ?",
            (aggregate_id,),
        ).fetchone()
        return int(row[0])

    def _meta_get(self, key: str) -> str | None:
        assert self._conn is not None
        row = self._conn.execute("SELECT v FROM mirror_state WHERE k = ?", (key,)).fetchone()
        return None if row is None else str(row[0])

    def _meta_set(self, key: str, value: str) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT INTO mirror_state(k, v) VALUES(?, ?) "
            "ON CONFLICT(k) DO UPDATE SET v = excluded.v",
            (key, value),
        )
