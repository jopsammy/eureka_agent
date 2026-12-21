"""SQLite ``StoragePort`` + minimal CAS metadata.

One database file (``<root>/cui.db``) carries the journal, checkpoints, the
32-byte ROOT digest and CAS metadata/blob rows.  WAL is enabled for writers;
readers open with ``mode=ro`` + ``query_only``.  A corrupt database maps to
``CUI-E-207``.

Durability modes (``CUI_DURABLE_MODE``, WP-02 §3):

* ``durable`` (default): WAL + ``synchronous=NORMAL``, one long-lived explicit
  write transaction (``isolation_level=None`` + ``BEGIN``/``COMMIT``).
  ``wal_autocheckpoint`` is disabled so batch COMMITs do not pay for a WAL
  checkpoint.  Journal appends are buffered and committed every
  ``CUI_DURABLE_BATCH`` appends (or on ``fsync_journal`` / ``close``); CAS /
  tree / checkpoint / ROOT writes share the same transaction and never commit on
  their own.  Journal ``seq``/``hash``/``offset`` are cached in-process
  (single-writer premise) instead of re-``SELECT``ed per append.
  ``truncate_journal`` reloads the cache.
* ``legacy``: byte-for-byte pre-WP-02 behaviour — ``synchronous=FULL``, every
  write wrapped in ``with conn:`` (one commit per object) and every append
  re-reads the last ``seq``/``offset`` with ``SELECT … ORDER BY seq DESC``.

Durability boundary: in ``durable`` mode, ``checkpoint()`` /
``fsync_journal()`` / ``close()`` are the commit points; buffered (uncommitted)
writes may be lost on crash and are never silently reported as FRESH.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from typing import Any, Iterator, Mapping, Optional, Sequence

from ...cbor import canonical_json
from ...compression import CompressionService
from ...errors import CuiError
from ...hash import HashService, crc32c, oid_hex
from ...types import BlobRef, BlobStat, JournalAppend
from ..memory.cas import (
    MAX_OBJECT_BYTES,
    CasPut,
    CasStat,
    Lease,
    pack_header,
    unpack_header,
)
from ..memory.storage import idempotency_fingerprint, normalize_journal_record

_ZERO_HASH = "0" * 64
_FLAG_NODE = 0x01
_DEFAULT_DURABLE_MODE = "durable"
_DEFAULT_DURABLE_BATCH = 500
_DEFAULT_BUSY_TIMEOUT_MS = 5000
_NODE_BATCH = 256
_NODE_SELECT_CHUNK = 300
_NODE_STORED_HEADER = pack_header("raw", flags=_FLAG_NODE)


def _digest_bytes(value: Any) -> Optional[bytes]:
    """Normalize a stored/known digest to its 32 raw bytes (G-7).

    Accepts raw ``bytes``/``bytearray``, bare hex or ``sha256:<hex>`` text.
    Returns ``None`` for anything that does not resolve to exactly 32 bytes,
    so an unparseable legacy digest never fabricates a matching expectation.
    """

    if value is None:
        return None
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        return raw if len(raw) == 32 else None
    text = str(value)
    if text.startswith("sha256:"):
        text = text.split(":", 1)[1]
    try:
        raw = bytes.fromhex(text)
    except ValueError:
        return None
    return raw if len(raw) == 32 else None


def _read_durable_mode() -> str:
    value = str(os.environ.get("CUI_DURABLE_MODE", _DEFAULT_DURABLE_MODE)).strip().lower()
    return value if value in ("durable", "legacy") else _DEFAULT_DURABLE_MODE


def _read_durable_batch() -> int:
    raw = os.environ.get("CUI_DURABLE_BATCH")
    if raw is None:
        return _DEFAULT_DURABLE_BATCH
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return _DEFAULT_DURABLE_BATCH
    return value if value >= 1 else 1


def _read_busy_timeout_ms() -> int:
    """SQLite ``busy_timeout`` (ms) from ``CUI_SQLITE_BUSY_TIMEOUT_MS`` (WP-07).

    Defaults to 5000ms; an unparsable / negative value falls back to the
    default instead of silently disabling the wait.
    """

    raw = os.environ.get("CUI_SQLITE_BUSY_TIMEOUT_MS")
    if raw is None:
        return _DEFAULT_BUSY_TIMEOUT_MS
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return _DEFAULT_BUSY_TIMEOUT_MS
    return value if value >= 0 else _DEFAULT_BUSY_TIMEOUT_MS


def _is_busy_error(exc: BaseException) -> bool:
    """True when a SQLite error is a lock/busy contention (WP-07)."""

    message = str(exc).lower()
    return "locked" in message or "busy" in message


def _cancel_requested(cancel: Any) -> bool:
    """C-AD-14 cancel token: ``None`` / callable / ``threading.Event``."""

    if cancel is None:
        return False
    is_set = getattr(cancel, "is_set", None)
    if callable(is_set):
        try:
            return bool(is_set())
        except Exception:
            return False
    if callable(cancel):
        try:
            return bool(cancel())
        except Exception:
            return False
    return False


class _WriterFileLock:
    """Non-blocking, crash-safe, cross-platform single-writer OS file lock.

    A writable ``open`` holds an exclusive lock on ``<db_path>.writer.lock`` for
    its whole lifetime.  The lock is a 1-byte advisory OS lock
    (``msvcrt.locking`` on Windows, ``fcntl.flock`` on POSIX) taken
    **non-blocking**: a second writer fails immediately instead of waiting or
    silently interleaving its writes.

    The OS drops the lock when the process dies, so a crashed writer can never
    wedge the directory -- no stale-PID takeover logic is needed.  The lock
    *file* is intentionally left in place (unlinking it would race a concurrent
    opener); only the byte lock carries the mutual exclusion.
    """

    def __init__(self, path: str) -> None:
        self._path = path
        handle = open(path, "a+b")
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise
        self._handle = handle

    def release(self) -> None:
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        self._handle = None
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            try:
                handle.close()
            except OSError:
                pass


_SCHEMA = """
CREATE TABLE IF NOT EXISTS journal (
    seq INTEGER PRIMARY KEY,
    offset INTEGER NOT NULL,
    crc INTEGER NOT NULL,
    payload BLOB NOT NULL,
    hash TEXT NOT NULL,
    idem TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS checkpoints (
    seq INTEGER PRIMARY KEY,
    record TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS root (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    digest BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS root_binding (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    seq INTEGER NOT NULL,
    checkpoint_root TEXT NOT NULL,
    digest BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS cas (
    oid TEXT PRIMARY KEY,
    content_oid TEXT NOT NULL,
    object_oid TEXT NOT NULL,
    stored BLOB NOT NULL,
    codec TEXT NOT NULL,
    flags INTEGER NOT NULL DEFAULT 0,
    tombstoned INTEGER NOT NULL DEFAULT 0,
    tombstone_ns INTEGER NOT NULL DEFAULT 0,
    lease_until_ns INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS cas_content ON cas (content_oid, codec, tombstoned);
CREATE INDEX IF NOT EXISTS journal_idem ON journal (idem);
"""


class SqliteStorage:
    def __init__(
        self,
        *,
        compression: Optional[CompressionService] = None,
        hash_service: Optional[HashService] = None,
        clock: Optional[object] = None,
    ) -> None:
        self._compression = compression or CompressionService()
        self._hash = hash_service or HashService()
        self._clock = clock
        self._conn: Optional[sqlite3.Connection] = None
        self._open = False
        self._read_only = False
        self._db_path: Optional[str] = None
        self._writer_lock: Optional[_WriterFileLock] = None
        self._durable_mode = _read_durable_mode()
        self._durable_batch = _read_durable_batch()
        self._busy_timeout_ms = _read_busy_timeout_ms()
        self._reset_write_state()

    @property
    def read_only(self) -> bool:
        return self._read_only

    @property
    def durable_mode(self) -> str:
        """Effective durability mode (``durable`` or ``legacy``)."""

        return self._durable_mode

    @property
    def durable_batch(self) -> int:
        """Effective batch boundary for ``durable`` mode (>= 1)."""

        return self._durable_batch

    @property
    def commit_count(self) -> int:
        """Number of COMMITs issued since the last ``open`` (diagnostic only)."""

        return self._commits

    def _reset_write_state(self) -> None:
        self._pending_writes = 0
        self._commits = 0
        self._txn = False
        self._cache_ready = False
        self._cache_seq = 0
        self._cache_hash = _ZERO_HASH
        self._cache_offset = 0
        self._node_buffer: list[tuple[Any, ...]] = []
        self._node_buffer_index: dict[str, tuple[str, str, bytes]] = {}
        self._node_content_index: dict[str, str] = {}

    # -- lifecycle -----------------------------------------------------
    def _acquire_writer_lock(self, db_path: str) -> _WriterFileLock:
        """Take the single-writer lock; a second writer gets ``CUI-E-206``."""

        lock_path = db_path + ".writer.lock"
        try:
            return _WriterFileLock(lock_path)
        except OSError as exc:
            raise CuiError(
                "CUI-E-206",
                "another writer holds the storage writer lock",
                details={"lock_path": lock_path},
            ) from exc

    def _release_writer_lock(self) -> None:
        lock = self._writer_lock
        self._writer_lock = None
        if lock is not None:
            lock.release()

    def open(self, root: str, *, read_only: bool = False) -> None:
        self.close()
        self._durable_mode = _read_durable_mode()
        self._durable_batch = _read_durable_batch()
        self._busy_timeout_ms = _read_busy_timeout_ms()
        resolved = os.path.realpath(os.path.abspath(root))
        if read_only and not os.path.isdir(resolved):
            raise CuiError("CUI-E-200", f"storage root does not exist: {root}")
        if not read_only:
            os.makedirs(resolved, exist_ok=True)
        db_path = os.path.join(resolved, "cui.db")
        if read_only and not os.path.isfile(db_path):
            raise CuiError("CUI-E-200", f"database does not exist: {db_path}")
        # WP-07: single-writer enforcement.  A writable opener holds the
        # exclusive OS file lock; a second writable opener fails with
        # ``CUI-E-206``.  Read-only openers never take the lock.
        if not read_only:
            self._writer_lock = self._acquire_writer_lock(db_path)
        try:
            connection: Optional[sqlite3.Connection] = None
            try:
                if read_only:
                    connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                    connection.execute("PRAGMA query_only=ON")
                elif self._durable_mode == "durable":
                    connection = sqlite3.connect(db_path, timeout=self._busy_timeout_ms / 1000.0)
                    connection.isolation_level = None
                    connection.execute("PRAGMA journal_mode=WAL")
                    connection.execute("PRAGMA synchronous=NORMAL")
                    # GL-A 复测（N=3000）：默认 1000 页 auto-checkpoint 会在每次
                    # 批 COMMIT 时触发 WAL checkpoint（~42ms/次）。批内不做
                    # auto-checkpoint；持久性由 COMMIT 保证，checkpoint 成本留到
                    # close/重开时的 WAL 恢复。
                    connection.execute("PRAGMA wal_autocheckpoint=0")
                    connection.execute("PRAGMA cache_size=-65536")
                    connection.execute("PRAGMA temp_store=MEMORY")
                    connection.execute("PRAGMA busy_timeout=%d" % self._busy_timeout_ms)
                else:
                    connection = sqlite3.connect(db_path, timeout=self._busy_timeout_ms / 1000.0)
                    connection.execute("PRAGMA journal_mode=WAL")
                    connection.execute("PRAGMA synchronous=FULL")
                    connection.execute("PRAGMA busy_timeout=%d" % self._busy_timeout_ms)
                connection.execute("PRAGMA schema_version").fetchone()
            except sqlite3.OperationalError as exc:
                if connection is not None:
                    connection.close()
                raise CuiError("CUI-E-200", f"sqlite open failed: {exc}") from exc
            except sqlite3.DatabaseError as exc:
                if connection is not None:
                    connection.close()
                raise CuiError("CUI-E-207", f"sqlite database is corrupt: {exc}") from exc
            try:
                if not read_only:
                    connection.executescript(_SCHEMA)
                    connection.commit()
                else:
                    connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            except sqlite3.DatabaseError as exc:
                connection.close()
                raise CuiError("CUI-E-207", f"sqlite schema is corrupt: {exc}") from exc
        except BaseException:
            # A failed writeable open must not leak the writer lock.
            self._release_writer_lock()
            raise
        self._conn = connection
        self._db_path = db_path
        self._read_only = bool(read_only)
        self._open = True
        self._reset_write_state()
        if not read_only and self._durable_mode == "durable":
            try:
                self._begin()
                self._load_cache()
            except CuiError:
                self.close()
                raise

    def close(self) -> None:
        if self._conn is not None:
            try:
                if not self._read_only:
                    if self._durable_mode == "durable":
                        self._flush_node_buffer()
                        if self._txn:
                            self._conn.execute("COMMIT")
                            self._commits += 1
                    else:
                        self._conn.commit()
            except sqlite3.DatabaseError:
                pass
            try:
                self._conn.close()
            except sqlite3.DatabaseError:
                pass
        self._conn = None
        self._open = False
        self._release_writer_lock()
        self._reset_write_state()

    def _ensure_open(self) -> sqlite3.Connection:
        if not self._open or self._conn is None:
            raise CuiError("CUI-E-200", "storage is not open")
        return self._conn

    def _write_guard(self) -> sqlite3.Connection:
        conn = self._ensure_open()
        if self._read_only:
            raise CuiError("CUI-E-400", "storage opened read-only")
        return conn

    def _now_ns(self) -> int:
        if self._clock is not None:
            return int(self._clock.monotonic_ns())
        return time.monotonic_ns()

    def _query(self, sql: str, params: Sequence[Any] = ()) -> list[Any]:
        conn = self._ensure_open()
        try:
            return conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-207", f"sqlite query failed: {exc}") from exc

    # -- durable transaction / journal cache ---------------------------
    def _begin(self) -> None:
        conn = self._conn
        if conn is None:
            return
        try:
            # WP-07: take the write lock up front (single-writer + explicit
            # busy) instead of the deferred lock a plain ``BEGIN`` takes.
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as exc:
            self._txn = False
            if _is_busy_error(exc):
                raise CuiError("CUI-E-206", f"database is busy: {exc}") from exc
            raise CuiError("CUI-E-200", f"sqlite begin failed: {exc}") from exc
        except sqlite3.DatabaseError as exc:
            self._txn = False
            raise CuiError("CUI-E-200", f"sqlite begin failed: {exc}") from exc
        self._txn = True

    def _commit_pending(self) -> None:
        """COMMIT the open durable transaction and immediately reopen it."""

        conn = self._conn
        if conn is None or not self._txn:
            return
        self._flush_node_buffer()
        try:
            conn.execute("COMMIT")
        except sqlite3.OperationalError as exc:
            self._txn = False
            try:
                conn.execute("ROLLBACK")
            except sqlite3.DatabaseError:
                pass
            if _is_busy_error(exc):
                raise CuiError("CUI-E-206", f"database is busy: {exc}") from exc
            raise CuiError("CUI-E-201", f"journal fsync failed: {exc}") from exc
        except sqlite3.DatabaseError as exc:
            self._txn = False
            try:
                conn.execute("ROLLBACK")
            except sqlite3.DatabaseError:
                pass
            raise CuiError("CUI-E-201", f"journal fsync failed: {exc}") from exc
        self._commits += 1
        self._pending_writes = 0
        self._begin()

    def _flush_node_buffer(self) -> None:
        """Insert buffered CAS node rows with one pre-SELECT + ``executemany``.

        Same oid + same bytes dedups; same oid + different bytes raises
        ``CUI-E-230`` before any INSERT is attempted.
        """

        if not self._node_buffer:
            return
        conn = self._conn
        batch = self._node_buffer
        self._node_buffer = []
        self._node_buffer_index = {}
        self._node_content_index = {}
        if conn is None:
            return
        existing: dict[str, bytes] = {}
        for start in range(0, len(batch), _NODE_SELECT_CHUNK):
            chunk = batch[start : start + _NODE_SELECT_CHUNK]
            placeholders = ",".join("?" * len(chunk))
            try:
                rows = conn.execute(
                    f"SELECT oid, stored FROM cas WHERE oid IN ({placeholders})",
                    tuple(row[0] for row in chunk),
                ).fetchall()
            except sqlite3.DatabaseError as exc:
                raise CuiError("CUI-E-200", f"CAS node read failed: {exc}") from exc
            for oid, stored in rows:
                existing[str(oid)] = bytes(stored)
        to_insert: list[tuple[Any, ...]] = []
        for row in batch:
            old = existing.get(row[0])
            if old is not None:
                if old != row[3]:
                    raise CuiError("CUI-E-230", "same node oid with different bytes")
                continue
            to_insert.append(row)
        if not to_insert:
            return
        sql = (
            "INSERT INTO cas (oid, content_oid, object_oid, stored, codec, flags) "
            "VALUES (?,?,?,?,?,?)"
        )
        try:
            conn.executemany(sql, to_insert)
        except sqlite3.IntegrityError:
            self._insert_nodes_individually(conn, sql, to_insert)
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS node write failed: {exc}") from exc

    def _insert_nodes_individually(
        self, conn: sqlite3.Connection, sql: str, rows: Sequence[tuple[Any, ...]]
    ) -> None:
        for row in rows:
            try:
                conn.execute(sql, row)
            except sqlite3.IntegrityError:
                existing = self._query("SELECT stored FROM cas WHERE oid = ?", (row[0],))
                if not existing:
                    raise CuiError(
                        "CUI-E-200", "CAS node write failed: duplicate oid without a row"
                    )
                if bytes(existing[0][0]) != row[3]:
                    raise CuiError("CUI-E-230", "same node oid with different bytes")
            except sqlite3.DatabaseError as exc:
                raise CuiError("CUI-E-200", f"CAS node write failed: {exc}") from exc

    def _note_write(self) -> None:
        """Record one non-append write.

        Durable mode: CAS/tree/checkpoint/root/tombstone/lease writes share the
        long-lived transaction and never trigger a commit on their own
        (GROUP_CONTRACT §3.1/§3.2).  Legacy mode keeps one implicit commit per
        write for diagnostics.
        """

        if self._durable_mode != "durable":
            self._commits += 1

    def _note_append(self) -> None:
        """Record one journal append; only appends count toward the batch."""

        if self._durable_mode != "durable":
            self._commits += 1
            return
        self._pending_writes += 1
        if self._pending_writes >= self._durable_batch:
            self._commit_pending()

    def _load_cache(self) -> None:
        rows = self._query(
            "SELECT seq, hash, offset, length(payload) FROM journal ORDER BY seq DESC LIMIT 1"
        )
        if not rows:
            self._cache_seq = 0
            self._cache_hash = _ZERO_HASH
            self._cache_offset = 0
        else:
            seq, hash_hex, offset, payload_len = rows[0]
            self._cache_seq = int(seq)
            self._cache_hash = str(hash_hex)
            self._cache_offset = int(offset) + 4 + int(payload_len) + 4
        self._cache_ready = True

    # -- journal -------------------------------------------------------
    def _last_seq_and_hash(self) -> tuple[int, str]:
        rows = self._query("SELECT seq, hash FROM journal ORDER BY seq DESC LIMIT 1")
        if not rows:
            return 0, _ZERO_HASH
        return int(rows[0][0]), str(rows[0][1])

    def _next_offset(self) -> int:
        rows = self._query("SELECT offset, length(payload) FROM journal ORDER BY seq DESC LIMIT 1")
        if not rows:
            return 0
        return int(rows[0][0]) + 4 + int(rows[0][1]) + 4

    def append_journal(self, record: Mapping[str, Any]) -> JournalAppend:
        conn = self._write_guard()
        durable = self._durable_mode == "durable"
        if durable:
            if not self._cache_ready:
                self._load_cache()
            last_seq = self._cache_seq
            last_hash = self._cache_hash
        else:
            last_seq, last_hash = self._last_seq_and_hash()
        requested = record.get("seq")
        seq = last_seq + 1 if requested is None else int(requested)
        if seq < 1:
            raise CuiError("CUI-E-100", "journal seq must be >= 1")
        idem_key = str(record.get("idempotency_key") or "")
        if idem_key:
            rows = self._query(
                "SELECT offset, seq, hash, payload FROM journal WHERE idem = ? LIMIT 1",
                (idem_key,),
            )
            if rows:
                existing = json.loads(bytes(rows[0][3]).decode("utf-8"))
                if idempotency_fingerprint(existing) == idempotency_fingerprint(record):
                    return JournalAppend(
                        offset=int(rows[0][0]),
                        seq=int(rows[0][1]),
                        hash=str(rows[0][2]),
                        idempotent=True,
                    )
                raise CuiError("CUI-E-303", "idempotency key reused with different payload")
        if seq <= last_seq:
            raise CuiError("CUI-E-303", "journal seq diverged")
        if seq > last_seq + 1:
            raise CuiError("CUI-E-302", "journal seq gap")
        payload, digest = normalize_journal_record(
            record, seq=seq, prev_hash=last_hash, hash_service=self._hash
        )
        body = canonical_json(payload)
        offset = self._cache_offset if durable else self._next_offset()
        try:
            if durable:
                conn.execute(
                    "INSERT INTO journal (seq, offset, crc, payload, hash, idem) VALUES (?,?,?,?,?,?)",
                    (seq, offset, crc32c(body), body, digest, idem_key),
                )
            else:
                with conn:
                    conn.execute(
                        "INSERT INTO journal (seq, offset, crc, payload, hash, idem) VALUES (?,?,?,?,?,?)",
                        (seq, offset, crc32c(body), body, digest, idem_key),
                    )
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-308", f"journal append failed: {exc}") from exc
        if durable:
            self._cache_seq = seq
            self._cache_hash = digest
            self._cache_offset = offset + 4 + len(body) + 4
        self._note_append()
        return JournalAppend(offset=offset, seq=seq, hash=digest, idempotent=False)

    def replay_journal(self, after_seq: int = 0) -> Iterator[Mapping[str, Any]]:
        rows = self._query(
            "SELECT seq, offset, crc, payload FROM journal WHERE seq > ? ORDER BY seq",
            (after_seq,),
        )
        for _seq, offset, expected_crc, payload in rows:
            body = bytes(payload)
            if int(expected_crc) != crc32c(body):
                raise CuiError(
                    "CUI-E-301",
                    "journal frame crc32c mismatch",
                    details={"valid_offset": int(offset), "truncated_bytes": len(body) + 8},
                )
            yield json.loads(body.decode("utf-8"))

    def fsync_journal(self) -> None:
        conn = self._ensure_open()
        if self._read_only:
            return
        if self._durable_mode == "durable":
            self._commit_pending()
            return
        try:
            conn.commit()
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-201", f"journal fsync failed: {exc}") from exc
        self._commits += 1

    def truncate_journal(self, valid_offset: int) -> None:
        conn = self._write_guard()
        if not isinstance(valid_offset, int) or valid_offset < 0:
            raise CuiError("CUI-E-100", "valid_offset must be a non-negative integer")
        durable = self._durable_mode == "durable"
        try:
            if durable:
                conn.execute("DELETE FROM journal WHERE offset >= ?", (valid_offset,))
            else:
                with conn:
                    conn.execute("DELETE FROM journal WHERE offset >= ?", (valid_offset,))
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"journal truncate failed: {exc}") from exc
        if durable:
            self._load_cache()
        self._note_write()

    # -- checkpoints ---------------------------------------------------
    def publish_checkpoint(self, record: Mapping[str, Any]) -> dict[str, Any]:
        conn = self._write_guard()
        payload: dict[str, Any] = dict(record)
        requested = payload.get("seq")
        rows = self._query("SELECT max(seq) FROM checkpoints")
        last = int(rows[0][0]) if rows and rows[0][0] is not None else 0
        seq = int(requested) if requested is not None else last + 1
        payload["seq"] = seq
        digest = self._hash.sha256_hex(
            canonical_json({key: value for key, value in payload.items() if key != "digest"})
        )
        payload["digest"] = digest
        existing = self._query("SELECT record, digest FROM checkpoints WHERE seq = ?", (seq,))
        if existing:
            if str(existing[0][1]) == digest:
                return json.loads(str(existing[0][0]))
            raise CuiError("CUI-E-303", "checkpoint seq diverged")
        record_text = canonical_json(payload).decode("utf-8")
        durable = self._durable_mode == "durable"
        try:
            if durable:
                conn.execute(
                    "INSERT INTO checkpoints (seq, record, digest) VALUES (?,?,?)",
                    (seq, record_text, digest),
                )
            else:
                with conn:
                    conn.execute(
                        "INSERT INTO checkpoints (seq, record, digest) VALUES (?,?,?)",
                        (seq, record_text, digest),
                    )
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-201", f"checkpoint write failed: {exc}") from exc
        self._note_write()
        return dict(payload)

    def read_checkpoints(self, from_seq: int = 1, to_seq: Optional[int] = None) -> Sequence[Mapping[str, Any]]:
        if to_seq is None:
            rows = self._query(
                "SELECT record FROM checkpoints WHERE seq >= ? ORDER BY seq", (from_seq,)
            )
        else:
            rows = self._query(
                "SELECT record FROM checkpoints WHERE seq >= ? AND seq <= ? ORDER BY seq",
                (from_seq, to_seq),
            )
        return [json.loads(str(row[0])) for row in rows]

    # -- ROOT ----------------------------------------------------------
    def read_root(self) -> Optional[bytes]:
        rows = self._query("SELECT digest FROM root WHERE id = 1")
        if not rows:
            return None
        raw = bytes(rows[0][0])
        if len(raw) != 32:
            raise CuiError("CUI-E-306", "ROOT digest is not 32 bytes")
        self._cross_check_root(raw)
        return raw

    def _root_binding_digest(self) -> Optional[bytes]:
        """Return the G-7 ``root_binding`` digest, or ``None`` if absent.

        A legacy database opened read-only has no ``root_binding`` table yet;
        treat that as "no binding" instead of surfacing a schema error.
        """

        try:
            rows = self._query("SELECT digest FROM root_binding WHERE id = 1")
        except CuiError:
            return None
        if not rows:
            return None
        return _digest_bytes(rows[0][0])

    def _cross_check_root(self, raw: bytes) -> None:
        """G-7: ROOT <-> binding cross-check, scoped to registry loss only.

        The real G-7 scenario is *registry (``checkpoints``) missing + ROOT
        tampered*.  While the registry still exists, ROOT <-> checkpoint
        tamper detection is the runtime layer's job
        (``cui/api.py::_check_root_pointer``, PRE-F1); the storage adapter
        must not change the pre-existing ``StoragePort`` ``write_root`` /
        ``read_root`` round-trip contract.  So the cross-check only runs when
        there is no registry row at all and a ``root_binding`` exists:

        * registry non-empty            -> return (api layer owns PRE-F1; G-1
                                           older-generation fallback untouched)
        * registry empty + no binding   -> return (legacy/fresh; existing
                                           G-2/UNKNOWN path decides readiness)
        * registry empty + binding match-> return
        * registry empty + binding diff -> ``CUI-E-213`` (fail-closed; the
                                           runtime ``_health_gates_ok`` turns
                                           the raised error into not-ready)
        """

        if self._query("SELECT 1 FROM checkpoints LIMIT 1"):
            return
        binding = self._root_binding_digest()
        if binding is None:
            return
        if binding == raw:
            return
        raise CuiError(
            "CUI-E-213",
            "ROOT pointer does not match any checkpoint/journal digest",
            field="root",
            details={"root_hex": raw.hex()[:16]},
        )

    def _latest_checkpoint_digest(self) -> tuple[int, Optional[bytes]]:
        """Latest ``checkpoints`` row as ``(seq, digest_bytes)`` (G-7 binding)."""

        try:
            rows = self._query(
                "SELECT seq, digest FROM checkpoints ORDER BY seq DESC LIMIT 1"
            )
        except CuiError:
            return 0, None
        if not rows:
            return 0, None
        return int(rows[0][0]), _digest_bytes(rows[0][1])

    def write_root(self, digest32: bytes) -> None:
        conn = self._write_guard()
        raw = bytes(digest32)
        if len(raw) != 32:
            raise CuiError("CUI-E-108", "ROOT must be exactly 32 bytes")
        durable = self._durable_mode == "durable"
        # G-7: only persist a binding when ROOT is the latest checkpoint's
        # record digest.  A mismatching pointer (e.g. a simulated older-
        # generation ROOT.prev) must not fabricate a binding.
        binding_seq, latest_digest = self._latest_checkpoint_digest()
        bind = latest_digest is not None and latest_digest == raw
        root_sql = (
            "INSERT INTO root (id, digest) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET digest = excluded.digest"
        )
        binding_sql = (
            "INSERT INTO root_binding (id, seq, checkpoint_root, digest) "
            "VALUES (1, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET seq = excluded.seq, "
            "checkpoint_root = excluded.checkpoint_root, digest = excluded.digest"
        )
        try:
            if durable:
                conn.execute(root_sql, (raw,))
                if bind:
                    conn.execute(binding_sql, (binding_seq, raw.hex(), raw))
            else:
                with conn:
                    conn.execute(root_sql, (raw,))
                    if bind:
                        conn.execute(binding_sql, (binding_seq, raw.hex(), raw))
                    conn.commit()
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-201", f"ROOT write failed: {exc}") from exc
        self._note_write()

    # -- CAS -----------------------------------------------------------
    def put(self, data: bytes, *, codec: str = "raw") -> CasPut:
        conn = self._write_guard()
        raw = bytes(data)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "blob exceeds MAX_OBJECT_BYTES")
        if codec not in ("raw", "zstd-9", "zstd-19"):
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}")
        content_oid = self._hash.content_oid(raw)
        if codec == "raw":
            buffered_oid = self._node_content_index.get(content_oid)
            if buffered_oid is not None:
                stored = self._node_buffer_index[buffered_oid][2]
                return CasPut(buffered_oid, content_oid, len(stored), True)
        rows = self._query(
            "SELECT oid, stored FROM cas WHERE content_oid = ? AND codec = ? AND tombstoned = 0 LIMIT 1",
            (content_oid, codec),
        )
        if rows:
            return CasPut(str(rows[0][0]), content_oid, len(bytes(rows[0][1])), True)
        payload = self._compression.compress(raw, codec)
        stored = pack_header(codec) + payload
        object_oid = self._hash.object_oid(stored)
        existing = self._query("SELECT stored FROM cas WHERE oid = ?", (object_oid,))
        if existing:
            if bytes(existing[0][0]) != stored:
                raise CuiError("CUI-E-230", "immutable overwrite of existing object oid")
            return CasPut(object_oid, content_oid, len(stored), True)
        try:
            if self._durable_mode == "durable":
                conn.execute(
                    "INSERT INTO cas (oid, content_oid, object_oid, stored, codec, flags) "
                    "VALUES (?,?,?,?,?,0)",
                    (object_oid, content_oid, object_oid, stored, codec),
                )
            else:
                with conn:
                    conn.execute(
                        "INSERT INTO cas (oid, content_oid, object_oid, stored, codec, flags) "
                        "VALUES (?,?,?,?,?,0)",
                        (object_oid, content_oid, object_oid, stored, codec),
                    )
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS write failed: {exc}") from exc
        self._note_write()
        return CasPut(object_oid, content_oid, len(stored), False)

    def put_node(self, oid: str, canonical_bytes: bytes) -> CasPut:
        conn = self._write_guard()
        raw = bytes(canonical_bytes)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "node exceeds MAX_OBJECT_BYTES")
        key_oid = "sha256:" + oid_hex(oid)
        content_oid = self._hash.content_oid(raw)
        stored = _NODE_STORED_HEADER + raw
        object_oid = key_oid
        if self._durable_mode == "durable":
            buffered = self._node_buffer_index.get(key_oid)
            if buffered is not None:
                if buffered[2] != stored:
                    raise CuiError("CUI-E-230", "same node oid with different bytes")
                return CasPut(key_oid, content_oid, len(stored), True)
            self._node_buffer.append(
                (key_oid, content_oid, object_oid, stored, "raw", _FLAG_NODE)
            )
            self._node_buffer_index[key_oid] = (content_oid, object_oid, stored)
            self._node_content_index[content_oid] = key_oid
            self._note_write()
            if len(self._node_buffer) >= _NODE_BATCH:
                self._flush_node_buffer()
            return CasPut(key_oid, content_oid, len(stored), False)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO cas (oid, content_oid, object_oid, stored, codec, flags) "
                    "VALUES (?,?,?,?,?,?)",
                    (key_oid, content_oid, object_oid, stored, "raw", _FLAG_NODE),
                )
        except sqlite3.IntegrityError:
            rows = self._query("SELECT stored, codec FROM cas WHERE oid = ?", (key_oid,))
            if not rows:
                raise CuiError(
                    "CUI-E-200", "CAS node write failed: duplicate oid without a row"
                )
            existing = bytes(rows[0][0])
            codec = str(rows[0][1])
            _codec, _flags, payload = unpack_header(existing)
            if self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES) != raw:
                raise CuiError("CUI-E-230", "same node oid with different bytes")
            return CasPut(key_oid, content_oid, len(existing), True)
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS node write failed: {exc}") from exc
        self._note_write()
        return CasPut(key_oid, content_oid, len(stored), False)

    def get(self, oid: str) -> bytes:
        key_oid = "sha256:" + oid_hex(oid)
        buffered = self._node_buffer_index.get(key_oid)
        if buffered is not None:
            stored = buffered[2]
            flags = _FLAG_NODE
            expected_content = buffered[0]
        else:
            rows = self._query(
                "SELECT stored, flags, content_oid FROM cas WHERE oid = ?", (key_oid,)
            )
            if not rows:
                raise CuiError("CUI-E-202", f"cas miss: {oid}")
            stored = bytes(rows[0][0])
            flags = int(rows[0][1])
            expected_content = str(rows[0][2])
        codec, _flags, payload = unpack_header(stored)
        if not flags & _FLAG_NODE:
            if self._hash.object_oid(stored) != key_oid:
                raise CuiError("CUI-E-203", "object_oid does not match stored bytes")
        raw = self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES)
        if self._hash.content_oid(raw) != expected_content:
            raise CuiError("CUI-E-203", "content_oid does not match decompressed bytes")
        return raw

    def stat(self, oid: str) -> CasStat:
        key_oid = "sha256:" + oid_hex(oid)
        buffered = self._node_buffer_index.get(key_oid)
        if buffered is not None:
            return CasStat(
                oid=key_oid,
                content_oid=buffered[0],
                size_stored=len(buffered[2]),
                codec="raw",
                tombstoned=False,
            )
        rows = self._query(
            "SELECT content_oid, length(stored), codec, tombstoned FROM cas WHERE oid = ?",
            (key_oid,),
        )
        if not rows:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        return CasStat(
            oid=key_oid,
            content_oid=str(rows[0][0]),
            size_stored=int(rows[0][1]),
            codec=str(rows[0][2]),
            tombstoned=bool(rows[0][3]),
        )

    def tombstone(self, oid: str) -> None:
        conn = self._write_guard()
        self._flush_node_buffer()
        key_oid = "sha256:" + oid_hex(oid)
        try:
            if self._durable_mode == "durable":
                cursor = conn.execute(
                    "UPDATE cas SET tombstoned = 1, tombstone_ns = ? WHERE oid = ?",
                    (self._now_ns(), key_oid),
                )
            else:
                with conn:
                    cursor = conn.execute(
                        "UPDATE cas SET tombstoned = 1, tombstone_ns = ? WHERE oid = ?",
                        (self._now_ns(), key_oid),
                    )
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS tombstone failed: {exc}") from exc
        self._note_write()
        if cursor.rowcount == 0:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")

    def sweep(self, oid: str) -> None:
        conn = self._write_guard()
        self._flush_node_buffer()
        key_oid = "sha256:" + oid_hex(oid)
        rows = self._query(
            "SELECT tombstoned, lease_until_ns FROM cas WHERE oid = ?", (key_oid,)
        )
        if not rows:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        if not int(rows[0][0]):
            raise CuiError("CUI-E-226", "refusing to sweep a live object")
        if int(rows[0][1]) > self._now_ns():
            raise CuiError("CUI-E-508", "object is under an active lease; GC paused")
        try:
            if self._durable_mode == "durable":
                conn.execute("DELETE FROM cas WHERE oid = ?", (key_oid,))
            else:
                with conn:
                    conn.execute("DELETE FROM cas WHERE oid = ?", (key_oid,))
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS sweep failed: {exc}") from exc
        self._note_write()

    def lease(self, oid: str, ttl_ms: int) -> Lease:
        conn = self._write_guard()
        self._flush_node_buffer()
        if not isinstance(ttl_ms, int) or ttl_ms < 0:
            raise CuiError("CUI-E-100", "ttl_ms must be a non-negative integer")
        key_oid = "sha256:" + oid_hex(oid)
        until = self._now_ns() + ttl_ms * 1_000_000
        try:
            if self._durable_mode == "durable":
                cursor = conn.execute(
                    "UPDATE cas SET lease_until_ns = ? WHERE oid = ?", (until, key_oid)
                )
            else:
                with conn:
                    cursor = conn.execute(
                        "UPDATE cas SET lease_until_ns = ? WHERE oid = ?", (until, key_oid)
                    )
        except sqlite3.DatabaseError as exc:
            raise CuiError("CUI-E-200", f"CAS lease failed: {exc}") from exc
        self._note_write()
        if cursor.rowcount == 0:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        return Lease(key_oid, until)

    def tombstone_ts(self, oid: str) -> Optional[float]:
        """GC grace accessor: tombstone time as epoch seconds (``None`` if live).

        ``tombstone_ns`` is stored on the monotonic clock; ``gc_mark_sweep``
        compares against wall-clock ``now`` so convert with the process
        monotonic->wall offset (stable within one boot).
        """

        key_oid = "sha256:" + oid_hex(oid)
        rows = self._query("SELECT tombstone_ns FROM cas WHERE oid = ?", (key_oid,))
        if not rows or rows[0][0] is None:
            return None
        ns = int(rows[0][0])
        if ns <= 0:
            return None
        return ns / 1_000_000_000.0 + (time.time() - time.monotonic())

    def lease_until(self, oid: str) -> float:
        """GC lease accessor as epoch seconds (``0.0`` when not leased).

        Read-only; mirrors ``MemoryCas``/``FsCas`` so ``tree._lease_until``
        can honour an active lease instead of sweeping under it.
        """

        key_oid = "sha256:" + oid_hex(oid)
        rows = self._query("SELECT lease_until_ns FROM cas WHERE oid = ?", (key_oid,))
        if not rows or rows[0][0] is None:
            return 0.0
        ns = int(rows[0][0])
        if ns <= 0:
            return 0.0
        return ns / 1_000_000_000.0 + (time.time() - time.monotonic())

    def all_oids(self) -> Iterator[str]:
        self._flush_node_buffer()
        for row in self._query("SELECT oid FROM cas ORDER BY oid"):
            yield str(row[0])

    def object_for_content(self, content_oid: str) -> Optional[str]:
        self._flush_node_buffer()
        try:
            key = "sha256:" + oid_hex(content_oid)
        except CuiError:
            return None
        rows = self._query(
            "SELECT oid FROM cas WHERE content_oid = ? AND tombstoned = 0 "
            "ORDER BY CASE codec WHEN 'raw' THEN 0 WHEN 'zstd-9' THEN 1 "
            "WHEN 'zstd-19' THEN 2 ELSE 3 END, oid LIMIT 1",
            (key,),
        )
        return str(rows[0][0]) if rows else None

    # -- blob facade ---------------------------------------------------
    def put_blob(self, data: bytes, *, codec: str = "raw") -> BlobRef:
        result = self.put(data, codec=codec)
        return BlobRef(result.oid, result.content_oid, result.size_stored)

    def get_blob(self, oid: str) -> bytes:
        return self.get(oid)

    def has_blob(self, oid: str) -> bool:
        try:
            self.stat(oid)
        except CuiError as exc:
            if exc.code == "CUI-E-202":
                return False
            raise
        return True

    def stat_blob(self, oid: str) -> BlobStat:
        stat = self.stat(oid)
        return BlobStat(stat.oid, stat.content_oid, stat.size_stored, stat.codec, stat.tombstoned)

    def iter_oids(self, prefix: str = "") -> Iterator[str]:
        for oid in self.all_oids():
            if oid.startswith(prefix):
                yield oid

    # --------------------------------------------------- C-AD-14 reconcile
    def iter_oids_interruptible(
        self, *, cancel: Any = None, chunk: int = 256
    ) -> Iterator[tuple[str, int]]:
        """Yield ``(oid, stored_size)`` in oid order, cancellable per chunk.

        ``cancel`` is checked at every chunk boundary (and before the first
        chunk).  It may be ``None``, a callable returning truthy, or an object
        with ``is_set()`` (``threading.Event``).  Read-only: it does not touch
        ``all_oids`` / the write paths / WAL / locks.
        """

        step = max(1, int(chunk))
        self._flush_node_buffer()
        cursor = self._ensure_open().execute(
            "SELECT oid, length(stored) FROM cas ORDER BY oid"
        )
        while not _cancel_requested(cancel):
            rows = cursor.fetchmany(step)
            if not rows:
                break
            for row in rows:
                yield str(row[0]), int(row[1] or 0)
