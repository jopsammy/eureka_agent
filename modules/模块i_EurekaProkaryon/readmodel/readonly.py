"""readmodel.readonly · 查询连接只读边界的**机判强制**（FULL-BUILD · 组 C）。

读模型是**派生、只读、非权威**（``contracts/readmodel_contract@0.md`` §一 / §六）。
本模块把「只读」从约定升级为**结构性 + 运行期**双保险：

1. **连接层**：:func:`open_readonly` 只以 ``file:<db>?mode=ro`` 打开，并立即
   ``PRAGMA query_only = ON``；连接对象不暴露任何写入口。
2. **语句层**：:class:`ReadOnlyConnection` 包裹连接，对 ``INSERT/UPDATE/DELETE/
   REPLACE/CREATE/DROP/ALTER/ATTACH/DETACH/VACUUM/REINDEX`` 以及
   ``PRAGMA x = y``（可关闭 ``query_only``）**在 SQLite 之前**抛
   :class:`ReadOnlyViolation`——任何写尝试都必须显式失败，不得静默降级。

``ReadOnlyViolation`` 继承 :class:`sqlite3.OperationalError`，使其与「SQLite 自己
拒绝只读写」同形：调用方（含历史测试）用 ``sqlite3.OperationalError`` 捕获仍成立，
但本模块保证**是** ``ReadOnlyViolation``（可机判 ``isinstance`` / ``code``）。
"""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

__all__ = [
    "READONLY_CODE",
    "ReadOnlyConnection",
    "ReadOnlyViolation",
    "is_write_sql",
    "open_readonly",
    "wrap_readonly",
]

READONLY_CODE = "READMODEL_READONLY_VIOLATION"

#: 只读连接允许的语句头（其余一律视为写）
_READ_HEADS = frozenset({"SELECT", "PRAGMA", "EXPLAIN", "WITH"})

_WRITE_WORD_RE = re.compile(
    r"\b(?:INSERT|UPDATE|DELETE|REPLACE|CREATE|DROP|ALTER|ATTACH|DETACH|VACUUM|REINDEX|TRUNCATE)\b",
    re.IGNORECASE,
)
_PRAGMA_ASSIGN_RE = re.compile(
    r"^\s*PRAGMA\s+[A-Za-z_][A-Za-z0-9_]*\s*=", re.IGNORECASE
)
_LEADING_COMMENT_RE = re.compile(r"\A\s*(?:(?:--[^\n]*\n)|(?:/\*.*?\*/))*\s*", re.DOTALL)
_HEAD_RE = re.compile(r"([A-Za-z]+)")


class ReadOnlyViolation(sqlite3.OperationalError):
    """对只读连接发起写尝试（结构性拒绝，先于 SQLite 物理拒绝）。

    继承 ``sqlite3.OperationalError``：历史调用方的 ``pytest.raises(
    sqlite3.OperationalError)`` 仍成立；``code`` 字段供机判。
    """

    code = READONLY_CODE

    def __init__(self, sql: str, *, reason: str = "write statement") -> None:
        snippet = " ".join(str(sql).split())[:120]
        super().__init__(f"{READONLY_CODE}: {reason} rejected on read-only connection: {snippet!r}")
        self.sql = str(sql)
        self.reason = reason

    def as_dict(self) -> dict[str, str]:
        return {"code": READONLY_CODE, "reason": self.reason, "sql": self.sql[:200]}


def _head_keyword(sql: str) -> str:
    stripped = _LEADING_COMMENT_RE.sub("", str(sql), count=1)
    match = _HEAD_RE.match(stripped.lstrip())
    return match.group(1).upper() if match else ""


def is_write_sql(sql: str) -> bool:
    """判定一条 SQL 是否属于写（fail-closed：无法识别语句头也按写处理）。"""
    if not isinstance(sql, str) or not sql.strip():
        return True
    head = _head_keyword(sql)
    if head not in _READ_HEADS:
        return True
    if head == "PRAGMA" and _PRAGMA_ASSIGN_RE.match(sql):
        # PRAGMA query_only = OFF / journal_mode = WAL 等会改写连接状态 → 一律拒绝
        return True
    return _WRITE_WORD_RE.search(sql) is not None


def open_readonly(db_path: str, *, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    """以 ``mode=ro`` 打开并 ``PRAGMA query_only = ON``（返回底层连接，仅供内部持有）。"""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"read model db not found: {db_path}")
    conn = sqlite3.connect(
        Path(db_path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=busy_timeout_ms / 1000.0,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
    conn.execute("PRAGMA query_only = ON")
    return conn


class _GuardedCursor:
    """游标代理：写语句先抛 :class:`ReadOnlyViolation`；不暴露 ``connection`` 回退口。"""

    __slots__ = ("_cursor",)

    def __init__(self, cursor: sqlite3.Cursor) -> None:
        self._cursor = cursor

    def execute(self, sql: str, params: Iterable[Any] = ()) -> "_GuardedCursor":
        if is_write_sql(sql):
            raise ReadOnlyViolation(sql)
        self._cursor.execute(sql, tuple(params) if params is not None else ())
        return self

    def executemany(self, sql: str, seq_of_params: Iterable[Iterable[Any]]) -> "_GuardedCursor":
        if is_write_sql(sql):
            raise ReadOnlyViolation(sql)
        self._cursor.executemany(sql, seq_of_params)
        return self

    def executescript(self, sql_script: str) -> "_GuardedCursor":
        raise ReadOnlyViolation(sql_script, reason="multi-statement script")

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchmany(self, size: Optional[int] = None):
        return self._cursor.fetchmany(size) if size is not None else self._cursor.fetchmany()

    def fetchall(self):
        return self._cursor.fetchall()

    def close(self) -> None:
        self._cursor.close()

    def __iter__(self):
        return iter(self._cursor)

    @property
    def description(self):
        return self._cursor.description

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    @property
    def arraysize(self) -> int:
        return self._cursor.arraysize

    @arraysize.setter
    def arraysize(self, value: int) -> None:
        self._cursor.arraysize = value

    def __enter__(self) -> "_GuardedCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class ReadOnlyConnection:
    """只读连接门面：任何写语句 → :class:`ReadOnlyViolation`；不暴露 ``raw`` 写口。

    内部持有底层连接（私有 ``_raw``）；对外只有 ``execute`` / ``executemany`` /
    ``cursor`` 与只读自检 :meth:`proof`。``executescript`` 一律拒绝（多语句无法逐条判）。
    """

    def __init__(self, conn: sqlite3.Connection, *, mode: str = "ro") -> None:
        self._raw = conn
        self.mode = mode

    # -- 只读自检 ----------------------------------------------------------
    def proof(self) -> dict[str, Any]:
        """机判证据：``mode`` + ``PRAGMA query_only`` 实测值。"""
        pragma = int(self._raw.execute("PRAGMA query_only").fetchone()[0])
        return {
            "mode": self.mode,
            "mode_is_ro": self.mode == "ro",
            "pragma_query_only": pragma,
            "enforced": pragma == 1 and self.mode == "ro",
        }

    # -- 语句 --------------------------------------------------------------
    def execute(self, sql: str, params: Iterable[Any] = ()) -> _GuardedCursor:
        if is_write_sql(sql):
            raise ReadOnlyViolation(sql)
        return _GuardedCursor(self._raw.execute(sql, tuple(params) if params is not None else ()))

    def executemany(self, sql: str, seq_of_params: Iterable[Iterable[Any]]) -> _GuardedCursor:
        if is_write_sql(sql):
            raise ReadOnlyViolation(sql)
        return _GuardedCursor(self._raw.executemany(sql, seq_of_params))

    def executescript(self, sql_script: str) -> None:
        raise ReadOnlyViolation(sql_script, reason="multi-statement script")

    def cursor(self) -> _GuardedCursor:
        return _GuardedCursor(self._raw.cursor())

    def close(self) -> None:
        self._raw.close()

    def __enter__(self) -> "ReadOnlyConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def wrap_readonly(conn: sqlite3.Connection, *, mode: str = "ro") -> ReadOnlyConnection:
    return ReadOnlyConnection(conn, mode=mode)
