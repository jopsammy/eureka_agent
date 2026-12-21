"""event.lease · lease 权威存储（与 ``event`` 表同库、同一条单写连接）。

表（``execution_contract@0 §4.1``；本文件只读写该表，不新建平行契约）::

    aep_lease(session_id PK, executor_id, shard_id, fencing_token, state,
              acquired_at_ms, expires_at_ms, updated_at_ms)

语义（本轮冻结）：

* **连接归属**：不另开 ``sqlite3`` 连接。经 :meth:`event.store.EventStore._same_writer`
  借用 gateway 进程唯一写连接与同一把 ``RLock``；与 append 共用同一串行化路径。
* **fencing 单调**：``acquire`` / ``renew`` 都**自增** token（``+1``）；行被 ``release``
  后仍保留最后 token，下一次 acquire 继续 ``+1``（故 release → acquire 必严格递增）。
* **旧 token 一律 409**：``renew`` / ``release`` / ``drain`` 携带的 token 与库内不一致 →
  ``EUREKA_FENCING_STALE``（显式失败，不静默、不覆盖）。
* **持有冲突**：他人 ``active``（未过期）或 ``draining``（未过期）期间 acquire →
  ``EUREKA_LEASE_HELD``（`details` 带 holder，不自动抢锁、不静默等待）。
* **过期**：``expires_at_ms <= now`` 视同无效，允许他人 acquire（token 单调 +1）。
* **drain**：``active → draining``（token 不变）；``draining`` 期间 append 被 fencing 门
  拒绝（``truth_hot_contract@0 §四 step 3`` 要求 ``state == 'active'``），交接完成须
  ``release`` 后由新 holder ``acquire``（token +1）。
"""

from __future__ import annotations

import sqlite3
import time
from typing import Any, Callable, Optional

from .store import EventStore, EventStoreError

__all__ = ["LeaseStore", "LEASE_STATES", "DEFAULT_LEASE_TTL_MS"]

LEASE_STATES = ("active", "draining", "released")
DEFAULT_LEASE_TTL_MS = 30000


def _bad(message: str, details: Optional[dict[str, Any]] = None) -> EventStoreError:
    return EventStoreError("EUREKA_BAD_REQUEST", message, details)


def _stale(message: str, details: Optional[dict[str, Any]] = None) -> EventStoreError:
    return EventStoreError("EUREKA_FENCING_STALE", message, details)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _now_ms() -> int:
    return int(time.time() * 1000)


class LeaseStore:
    """``aep_lease`` 的权威读写（同库单连接，gateway 进程内唯一写者）。"""

    def __init__(
        self,
        store: EventStore,
        *,
        ttl_ms: int = DEFAULT_LEASE_TTL_MS,
        clock_ms: Optional[Callable[[], int]] = None,
    ) -> None:
        if not _is_int(ttl_ms) or ttl_ms <= 0:
            raise ValueError("ttl_ms must be a positive integer")
        self._store = store
        self._conn, self._lock = store._same_writer()
        self.ttl_ms = int(ttl_ms)
        self._clock = clock_ms or _now_ms

    # -- 写 ---------------------------------------------------------------

    def acquire(self, session_id: str, executor_id: str, shard_id: str) -> dict[str, Any]:
        """取 lease。返回 ``{fencing_token, state, expires_at_ms}``。

        同 holder 重复 acquire = 续租（token +1）；他人持有 → ``EUREKA_LEASE_HELD``。
        """
        self._require_ids(session_id, executor_id, shard_id)
        now = int(self._clock())
        expires = now + self.ttl_ms

        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._fetch(conn, session_id)
                expired = row is not None and int(row["expires_at_ms"]) <= now
                if row is not None and not expired:
                    if row["state"] == "active" and (
                        row["executor_id"] != executor_id or row["shard_id"] != shard_id
                    ):
                        raise self._held(row)
                    if row["state"] == "draining":
                        raise self._held(row)
                    if row["state"] == "active":
                        # 同 holder 再 acquire：按续租处理，token 单调 +1
                        new_token = int(row["fencing_token"]) + 1
                        self._write(
                            conn,
                            session_id,
                            executor_id,
                            shard_id,
                            new_token,
                            "active",
                            int(row["acquired_at_ms"]),
                            expires,
                            now,
                        )
                        conn.commit()
                        return self._result(new_token, "active", expires)
                new_token = int(row["fencing_token"]) + 1 if row is not None else 1
                self._write(
                    conn, session_id, executor_id, shard_id, new_token, "active", now, expires, now
                )
                conn.commit()
                return self._result(new_token, "active", expires)
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    def renew(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> dict[str, Any]:
        """续租：token 必须等于库内当前值 → **新 token = 旧 token + 1**（旧 token 立即失效）。"""
        self._require_ids(session_id, executor_id, shard_id)
        self._require_token(fencing_token)
        now = int(self._clock())
        expires = now + self.ttl_ms

        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._fetch(conn, session_id)
                self._assert_holder_token(row, session_id, executor_id, shard_id, fencing_token, now)
                new_token = fencing_token + 1
                conn.execute(
                    "UPDATE aep_lease SET fencing_token = ?, state = 'active',"
                    " expires_at_ms = ?, updated_at_ms = ? WHERE session_id = ?",
                    (new_token, expires, now, session_id),
                )
                conn.commit()
                return self._result(new_token, "active", expires)
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    def release(
        self, session_id: str, executor_id: str, shard_id: str, fencing_token: int
    ) -> dict[str, Any]:
        """释放：token 必须匹配；重复 release（同 token）幂等。返回 ``state="released"``。"""
        self._require_ids(session_id, executor_id, shard_id)
        self._require_token(fencing_token)
        now = int(self._clock())

        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._fetch(conn, session_id)
                if row is not None and row["state"] == "released":
                    if int(row["fencing_token"]) != fencing_token:
                        raise self._stale_row(row, fencing_token, session_id)
                    conn.commit()
                    return self._result(
                        int(row["fencing_token"]), "released", int(row["expires_at_ms"])
                    )
                self._assert_holder_token(
                    row, session_id, executor_id, shard_id, fencing_token, now, allow_draining=True
                )
                conn.execute(
                    "UPDATE aep_lease SET state = 'released', updated_at_ms = ? WHERE session_id = ?",
                    (now, session_id),
                )
                conn.commit()
                return self._result(fencing_token, "released", int(row["expires_at_ms"]))
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    def drain(self, session_id: str, fencing_token: int) -> dict[str, Any]:
        """``active → draining``（token 不变；该 holder 不再接受新 prompt）。"""
        self._require_token(fencing_token)
        now = int(self._clock())
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._fetch(conn, session_id)
                if row is None:
                    raise _stale(
                        "lease does not exist", {"session_id": session_id, "lease_state": "missing"}
                    )
                if int(row["fencing_token"]) != fencing_token:
                    raise self._stale_row(row, fencing_token, session_id)
                if row["state"] == "released":
                    raise _stale(
                        "lease already released",
                        {"session_id": session_id, "lease_state": "released"},
                    )
                if int(row["expires_at_ms"]) <= now:
                    raise _stale(
                        "lease expired", {"session_id": session_id, "lease_state": "expired"}
                    )
                conn.execute(
                    "UPDATE aep_lease SET state = 'draining', updated_at_ms = ? WHERE session_id = ?",
                    (now, session_id),
                )
                conn.commit()
                return self._result(int(row["fencing_token"]), "draining", int(row["expires_at_ms"]))
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    # -- 读 ---------------------------------------------------------------

    def get_lease(self, session_id: str) -> Optional[dict[str, Any]]:
        if not isinstance(session_id, str) or not session_id:
            raise _bad("session_id must be a non-empty string", {"session_id": session_id})
        with self._lock:
            row = self._fetch(self._conn, session_id)
        return self._row_to_lease(row) if row is not None else None

    def list_leases(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM aep_lease ORDER BY session_id ASC"
            ).fetchall()
        return [self._row_to_lease(row) for row in rows]

    def is_holder(self, session_id: str, fencing_token: int) -> bool:
        lease = self.get_lease(session_id)
        return (
            lease is not None
            and lease["state"] == "active"
            and lease["fencing_token"] == fencing_token
        )

    # -- 内部 -------------------------------------------------------------

    def _assert_holder_token(
        self,
        row: Optional[sqlite3.Row],
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: int,
        now: int,
        *,
        allow_draining: bool = False,
    ) -> None:
        if row is None:
            raise _stale(
                "lease does not exist", {"session_id": session_id, "lease_state": "missing"}
            )
        if int(row["fencing_token"]) != fencing_token:
            raise self._stale_row(row, fencing_token, session_id)
        if row["state"] != "active" and not (allow_draining and row["state"] == "draining"):
            raise _stale(
                "lease is not active",
                {
                    "session_id": session_id,
                    "lease_state": row["state"],
                    "actual_token": int(row["fencing_token"]),
                },
            )
        if int(row["expires_at_ms"]) <= now:
            raise _stale(
                "lease expired", {"session_id": session_id, "lease_state": "expired"}
            )
        if row["executor_id"] != executor_id or row["shard_id"] != shard_id:
            raise _stale(
                "lease is held by a different executor/shard",
                {
                    "session_id": session_id,
                    "expected_executor_id": executor_id,
                    "expected_shard_id": shard_id,
                    "holder_executor_id": row["executor_id"],
                    "holder_shard_id": row["shard_id"],
                },
            )

    def _stale_row(
        self, row: sqlite3.Row, expected_token: int, session_id: str
    ) -> EventStoreError:
        return _stale(
            "fencing_token is stale",
            {
                "session_id": session_id,
                "expected_token": expected_token,
                "actual_token": int(row["fencing_token"]),
                "lease_state": row["state"],
            },
        )

    def _held(self, row: sqlite3.Row) -> EventStoreError:
        return EventStoreError(
            "EUREKA_LEASE_HELD",
            "session is held by another active executor",
            {
                "holder_executor_id": row["executor_id"],
                "holder_shard_id": row["shard_id"],
                "expires_at_ms": int(row["expires_at_ms"]),
                "lease_state": row["state"],
            },
        )

    @staticmethod
    def _fetch(conn: sqlite3.Connection, session_id: str) -> Optional[sqlite3.Row]:
        return conn.execute("SELECT * FROM aep_lease WHERE session_id = ?", (session_id,)).fetchone()

    @staticmethod
    def _write(
        conn: sqlite3.Connection,
        session_id: str,
        executor_id: str,
        shard_id: str,
        fencing_token: int,
        state: str,
        acquired_at_ms: int,
        expires_at_ms: int,
        updated_at_ms: int,
    ) -> None:
        conn.execute(
            "INSERT INTO aep_lease (session_id, executor_id, shard_id, fencing_token, state,"
            " acquired_at_ms, expires_at_ms, updated_at_ms) VALUES (?,?,?,?,?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   executor_id = excluded.executor_id,"
            "   shard_id = excluded.shard_id,"
            "   fencing_token = excluded.fencing_token,"
            "   state = excluded.state,"
            "   acquired_at_ms = excluded.acquired_at_ms,"
            "   expires_at_ms = excluded.expires_at_ms,"
            "   updated_at_ms = excluded.updated_at_ms",
            (
                session_id,
                executor_id,
                shard_id,
                fencing_token,
                state,
                acquired_at_ms,
                expires_at_ms,
                updated_at_ms,
            ),
        )

    @staticmethod
    def _result(fencing_token: int, state: str, expires_at_ms: int) -> dict[str, Any]:
        return {"fencing_token": int(fencing_token), "state": state, "expires_at_ms": int(expires_at_ms)}

    @staticmethod
    def _row_to_lease(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "session_id": row["session_id"],
            "executor_id": row["executor_id"],
            "shard_id": row["shard_id"],
            "fencing_token": int(row["fencing_token"]),
            "state": row["state"],
            "acquired_at_ms": int(row["acquired_at_ms"]),
            "expires_at_ms": int(row["expires_at_ms"]),
            "updated_at_ms": int(row["updated_at_ms"]),
        }

    @staticmethod
    def _require_ids(session_id: Any, executor_id: Any, shard_id: Any) -> None:
        for name, value in (
            ("session_id", session_id),
            ("executor_id", executor_id),
            ("shard_id", shard_id),
        ):
            if not isinstance(value, str) or not value:
                raise _bad(f"{name} must be a non-empty string", {name: value})

    @staticmethod
    def _require_token(fencing_token: Any) -> None:
        if not _is_int(fencing_token) or fencing_token < 1:
            raise _bad(
                "fencing_token must be an integer >= 1", {"fencing_token": fencing_token}
            )
