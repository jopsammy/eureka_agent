"""TX-2 终止事务（**草案实现**；契约未冻结，见 `test_reports/f701a/tx/contract/`）。

定位
----
本模块实现 F701-a TX 契约族 1.0.0 的**五态事务**（accepted / terminal_pending / confirmed /
aborted / failed），作为**控制面记录**（`terminal_txn` 表，与控制面 aggregate 同构），
并只在提交时调用真相热面的 **唯一写路径** `EventStore.terminal()`（经 fence 门）。

硬边界
------
* **不写第二真相**：终止事实只由 `session.terminal` 承载；本模块只维护控制记录。
* **不绕过 fence**：terminal 提交必须带当前 fencing token；旧 token / 过期租约由 store 显式拒绝。
* **不二次写**：`commit` 在发现既有 terminal 时 **adopt**（复用既有 id），不新增第二条。
* **崩溃恢复幂等**：`recover()` 重复执行 N 次，`terminal_count` 恒为 1。
* **状态单调**：终态（confirmed/aborted/failed）无出边；非法转移 → `TX_INVALID_TRANSITION`。

时间语义（草案口径）
--------------------
`accepted_at` / `pending_at` / `terminal_at` / `committed_at` / `confirmed_at` 均为 RFC3339 UTC(ms)。
本实现把 `terminal_at` 取为事件 `appended_at_ms`（逻辑决定时间由调用方 `terminal_at` 传入时可覆盖），
`committed_at` 与之同源，`confirmed_at` 取提交后读取时刻；顺序不变量由 `assert_time_order()` 校验。
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
import uuid
from typing import Any, Callable, Iterable, Mapping, Optional

from .store import TERMINAL_TYPE, EventStore, EventStoreError

STATES = ("accepted", "terminal_pending", "confirmed", "aborted", "failed")
TERMINAL_STATES = frozenset({"confirmed", "aborted", "failed"})
ALLOWED_TRANSITIONS = {
    "accepted": frozenset({"terminal_pending", "confirmed", "aborted", "failed"}),
    "terminal_pending": frozenset({"confirmed", "failed"}),
    "confirmed": frozenset(),
    "aborted": frozenset(),
    "failed": frozenset(),
}

CASCADE_POLICIES = ("none", "all_in_scope")
CASCADE_ORDERINGS = ("independent", "children_first")
ON_MISSING = ("fail_closed",)  # D2=A：best_effort 关闭
ON_LATE_CHILD = ("report_only", "inherit_and_block_parent_confirm")

SET_MAX_TARGETS = 256            # D1
DEADLINE_MAX_MS = 600000         # D3

_TXN_DDL = """
CREATE TABLE IF NOT EXISTS terminal_txn (
    transaction_id          TEXT PRIMARY KEY,
    session_id              TEXT NOT NULL,
    idempotency_key         TEXT NOT NULL,
    request_id              TEXT NOT NULL,
    payload_hash            TEXT NOT NULL,
    scope_json              TEXT NOT NULL,
    cascade_json            TEXT NOT NULL,
    state                   TEXT NOT NULL,
    cause                   TEXT,
    accepted_at             TEXT NOT NULL,
    pending_at              TEXT,
    terminal_at             TEXT,
    committed_at            TEXT,
    confirmed_at            TEXT,
    finished_at             TEXT,
    terminal_id             TEXT UNIQUE,
    terminal_event_id       TEXT UNIQUE,
    fencing_token_at_accept INTEGER,
    lease_id                TEXT,
    deadline_at             TEXT,
    attempts                INTEGER NOT NULL DEFAULT 0,
    last_error_json         TEXT,
    cascade_report_json     TEXT,
    fast_path               INTEGER NOT NULL DEFAULT 0,
    resolved_targets_json   TEXT,
    scope_digest            TEXT,
    tree_version            INTEGER,
    created_at              TEXT NOT NULL,
    updated_at              TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS terminal_txn_session_key
    ON terminal_txn(session_id, idempotency_key);
CREATE INDEX IF NOT EXISTS terminal_txn_state ON terminal_txn(state);
"""

# TX-4 接线（内部 sqlite additive migration；不改 public schema）。
# 旧库 / 旧行缺列 → 逐列 ALTER TABLE ADD COLUMN；旧行值保持 NULL（兼容读在 `_view`）。
_ADDITIVE_TXN_COLUMNS = (
    ("resolved_targets_json", "TEXT"),
    ("scope_digest", "TEXT"),
    ("tree_version", "INTEGER"),
    # TX4-EXEC（execution slice 1）：执行预算与迟到子落库（内部列，非 public 契约）。
    ("deadline_ms", "INTEGER"),
    ("late_targets_json", "TEXT"),
)

# TX4-EXEC：逐目标执行结果（内部 sqlite；`state/cause/cascade_report` 仍单源在 terminal_txn）。
_TARGET_DDL = """
CREATE TABLE IF NOT EXISTS terminal_txn_target (
    transaction_id    TEXT NOT NULL,
    session_id        TEXT NOT NULL,
    outcome           TEXT NOT NULL,
    terminal_ref_json TEXT,
    cause             TEXT,
    updated_at        TEXT NOT NULL,
    PRIMARY KEY (transaction_id, session_id)
)
"""

TARGET_OUTCOMES = ("confirmed", "failed", "missing")


def _ensure_additive_txn_columns(conn: sqlite3.Connection) -> None:
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(terminal_txn)")}
    for name, decl in _ADDITIVE_TXN_COLUMNS:
        if name not in existing:
            conn.execute(f"ALTER TABLE terminal_txn ADD COLUMN {name} {decl}")
    # 幂等建表（旧库补表；不改既有列语义）。
    conn.execute(_TARGET_DDL)


class TxnError(Exception):
    """终止事务结构化错误（`TX_*`）。"""

    def __init__(self, code: str, message: str, details: Optional[Mapping[str, Any]] = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details = dict(details or {})

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": self.details}


def _now_ms() -> int:
    return int(time.time() * 1000)


def _iso(ms: Optional[int]) -> Optional[str]:
    if ms is None:
        return None
    secs, millis = divmod(int(ms), 1000)
    base = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(secs))
    return f"{base}.{millis:03d}Z"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def validate_request_fields(
    session_id: str,
    request_id: str,
    scope: Mapping[str, Any],
    cascade: Mapping[str, Any],
    deadline_ms: Optional[int],
) -> None:
    """TerminationRequest 结构/组合校验（fail-closed，`TX_INVALID_SCOPE`）。

    纯函数（无 DB / 无时钟）；`TerminalTxnStore` 与 `TerminalTxnControlStore` 共用，
    避免两条受理路径的校验口径漂移。
    """
    if not isinstance(session_id, str) or not session_id:
        raise TxnError("TX_INVALID_SCOPE", "session_id must be a non-empty string")
    if not isinstance(request_id, str) or not request_id:
        raise TxnError("TX_INVALID_SCOPE", "request_id must be a non-empty string")
    if not isinstance(scope, Mapping):
        raise TxnError("TX_INVALID_SCOPE", "scope must be an object")
    kind = scope.get("kind")
    if kind == "node":
        if "root_id" in scope or "ids" in scope:
            raise TxnError("TX_INVALID_SCOPE", "scope=node must not carry root_id/ids", {"scope": dict(scope)})
    elif kind == "subtree":
        if not isinstance(scope.get("root_id"), str) or not scope["root_id"]:
            raise TxnError("TX_INVALID_SCOPE", "scope=subtree requires root_id")
        if "ids" in scope:
            raise TxnError("TX_INVALID_SCOPE", "scope=subtree must not carry ids")
    elif kind == "set":
        ids = scope.get("ids")
        if not isinstance(ids, list) or not ids:
            raise TxnError("TX_INVALID_SCOPE", "scope=set requires non-empty ids")
        if len(ids) > SET_MAX_TARGETS:
            raise TxnError(
                "TX_INVALID_SCOPE",
                f"scope=set ids exceeds limit {SET_MAX_TARGETS}",
                {"ids_count": len(ids), "limit": SET_MAX_TARGETS},
            )
        if len(set(ids)) != len(ids) or any(not isinstance(i, str) or not i for i in ids):
            raise TxnError("TX_INVALID_SCOPE", "scope=set ids must be unique non-empty strings")
        if "root_id" in scope:
            raise TxnError("TX_INVALID_SCOPE", "scope=set must not carry root_id")
    else:
        raise TxnError("TX_INVALID_SCOPE", f"unknown scope kind {kind!r}")

    if not isinstance(cascade, Mapping):
        raise TxnError("TX_INVALID_SCOPE", "cascade must be an object")
    policy = cascade.get("policy")
    ordering = cascade.get("ordering")
    on_missing = cascade.get("on_missing")
    on_late = cascade.get("on_late_child")
    if policy not in CASCADE_POLICIES or ordering not in CASCADE_ORDERINGS:
        raise TxnError("TX_INVALID_SCOPE", "invalid cascade policy/ordering", {"cascade": dict(cascade)})
    if on_missing not in ON_MISSING:
        raise TxnError(
            "TX_INVALID_SCOPE",
            "on_missing=best_effort is disabled (D2=A); only fail_closed is accepted",
            {"on_missing": on_missing},
        )
    if on_late not in ON_LATE_CHILD:
        raise TxnError("TX_INVALID_SCOPE", "invalid on_late_child", {"on_late_child": on_late})
    if kind == "node" and policy != "none":
        raise TxnError("TX_INVALID_SCOPE", "scope=node requires policy=none")
    if kind == "set" and on_late != "report_only":
        raise TxnError("TX_INVALID_SCOPE", "scope=set requires on_late_child=report_only")
    if kind == "subtree" and policy == "all_in_scope" and ordering != "children_first":
        raise TxnError("TX_INVALID_SCOPE", "subtree+all_in_scope requires children_first")
    if kind == "subtree" and on_late == "report_only" and policy != "none":
        raise TxnError("TX_INVALID_SCOPE", "subtree+report_only requires policy=none")

    if deadline_ms is not None:
        if not isinstance(deadline_ms, int) or isinstance(deadline_ms, bool):
            raise TxnError("TX_INVALID_SCOPE", "deadline_ms must be an integer")
        if deadline_ms < 1 or deadline_ms > DEADLINE_MAX_MS:
            raise TxnError(
                "TX_INVALID_SCOPE",
                f"deadline_ms out of range (1..{DEADLINE_MAX_MS})",
                {"deadline_ms": deadline_ms},
            )


class TerminalTxnStore:
    """终止事务控制记录（与 `EventStore` 同库同写者，单锁串行）。"""

    def __init__(self, store: EventStore, *, clock_ms: Optional[Callable[[], int]] = None) -> None:
        self._store = store
        self._conn, self._lock = store._same_writer()
        self._clock = clock_ms or _now_ms
        self._ensure_schema()

    # ------------------------------------------------------------------ schema
    def _ensure_schema(self) -> None:
        with self._lock:
            conn = self._conn
            # 快路径：表 + **必需唯一索引**都在才跳过（只读检查，不取写锁）。
            # 注意：只判"表存在"会让缺失索引的旧库被静默放过（旧路径会修复）——必须连索引一起判。
            table_ok = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='terminal_txn'"
            ).fetchone()
            index_ok = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' AND name='terminal_txn_session_key'"
            ).fetchone()
            index2_ok = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' AND name='terminal_txn_state'"
            ).fetchone()
            if table_ok and index_ok and index2_ok:
                _ensure_additive_txn_columns(conn)
                return
            # 注意：`executescript` 会隐式 COMMIT，破坏显式事务语义 ⇒ 逐条 execute。
            conn.execute("BEGIN IMMEDIATE")
            try:
                for statement in _TXN_DDL.split(";"):
                    text = statement.strip()
                    if text:
                        conn.execute(text)
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            _ensure_additive_txn_columns(conn)

    # ------------------------------------------------------------------ helpers
    def _row(self, conn: sqlite3.Connection, transaction_id: str) -> Optional[sqlite3.Row]:
        return conn.execute(
            "SELECT * FROM terminal_txn WHERE transaction_id = ?", (transaction_id,)
        ).fetchone()

    def _txn(self, transaction_id: str) -> dict[str, Any]:
        return self._view(self._row(self._conn, transaction_id))

    @staticmethod
    def _view(row: Optional[sqlite3.Row]) -> dict[str, Any]:
        if row is None:
            return {}
        out = dict(row)
        out["scope"] = json.loads(out.pop("scope_json"))
        out["cascade"] = json.loads(out.pop("cascade_json"))
        out["last_error"] = json.loads(out["last_error_json"]) if out["last_error_json"] else None
        out.pop("last_error_json", None)
        out["cascade_report"] = (
            json.loads(out["cascade_report_json"]) if out["cascade_report_json"] else None
        )
        out.pop("cascade_report_json", None)
        out["fast_path"] = bool(out["fast_path"])
        # TX-4 接线：resolved targets 从落库读；旧行缺列 → 兼容（仅 node 回退 [session_id]）。
        raw_targets = out.pop("resolved_targets_json", None)
        if raw_targets:
            out["resolved_targets"] = json.loads(raw_targets)
            out["resolved_targets_present"] = True
        else:
            scope = out.get("scope") or {}
            out["resolved_targets"] = (
                [out.get("session_id")] if scope.get("kind") == "node" else None
            )
            out["resolved_targets_present"] = False
        out.setdefault("scope_digest", None)
        out.setdefault("tree_version", None)
        # TX4-EXEC：执行预算 / 迟到子 / 逐目标结果（旧行缺列 → 安全默认，不伪造）。
        out.setdefault("deadline_ms", None)
        raw_late = out.pop("late_targets_json", None)
        out["late_targets"] = json.loads(raw_late) if raw_late else []
        out.setdefault("target_outcomes", {})
        return out

    @staticmethod
    def _guard(current: str, target: str) -> None:
        if current not in STATES:
            raise TxnError("TX_INVALID_TRANSITION", f"unknown state {current!r}")
        if target not in ALLOWED_TRANSITIONS[current]:
            raise TxnError(
                "TX_INVALID_TRANSITION",
                f"illegal transition {current} -> {target}",
                {"from": current, "to": target, "allowed": sorted(ALLOWED_TRANSITIONS[current])},
            )

    @staticmethod
    def _validate_request(
        session_id: str,
        request_id: str,
        scope: Mapping[str, Any],
        cascade: Mapping[str, Any],
        deadline_ms: Optional[int],
    ) -> None:
        validate_request_fields(session_id, request_id, scope, cascade, deadline_ms)

    # ------------------------------------------------------------------ commands
    def request(
        self,
        *,
        session_id: str,
        request_id: str,
        scope: Mapping[str, Any],
        cascade: Mapping[str, Any],
        reason: str = "user_cancel",
        deadline_ms: Optional[int] = None,
        expected_fencing_token: Optional[int] = None,
        lease_id: Optional[str] = None,
        resolver: Optional[Callable[[Mapping[str, Any]], list[str]]] = None,
    ) -> dict[str, Any]:
        """受理终止请求（durable 控制记录）。同 key 同载荷 → 幂等回放；同 key 异载荷 → 冲突。"""
        self._validate_request(session_id, request_id, scope, cascade, deadline_ms)
        scope_copy = dict(scope)
        cascade_copy = dict(cascade)
        payload_hash = _digest(
            {
                "session_id": session_id,
                "scope": scope_copy,
                "cascade": cascade_copy,
                "reason": reason,
                "deadline_ms": deadline_ms,
            }
        )

        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                existing = conn.execute(
                    "SELECT * FROM terminal_txn WHERE session_id = ? AND idempotency_key = ?",
                    (session_id, request_id),
                ).fetchone()
                if existing is not None:
                    conn.rollback()
                    if existing["payload_hash"] != payload_hash:
                        raise TxnError(
                            "TX_IDEMPOTENCY_MISMATCH",
                            "same idempotency key with a different payload",
                            {"transaction_id": existing["transaction_id"]},
                        )
                    view = self._view(existing)
                    view.update({"code": "TX_IDEMPOTENT_REPLAY", "replayed": True})
                    return view

                terminal = self._store.terminal_event(session_id)
                if terminal is not None:
                    conn.rollback()
                    raise TxnError(
                        "TX_CONFLICT_TERMINAL_CONFIRMED",
                        "session already has a terminal event",
                        {
                            "session_id": session_id,
                            "terminal_ref": {
                                "terminal_id": (terminal.get("data") or {}).get("terminal_id"),
                                "terminal_event_id": terminal.get("event_id"),
                                "session_id": session_id,
                            },
                        },
                    )

                now = int(self._clock())
                now_iso = _iso(now)
                txn_id = "txn_" + uuid.uuid4().hex[:20]
                deadline_at = _iso(now + deadline_ms) if deadline_ms else None
                conn.execute(
                    "INSERT INTO terminal_txn (transaction_id, session_id, idempotency_key,"
                    " request_id, payload_hash, scope_json, cascade_json, state, cause,"
                    " accepted_at, pending_at, terminal_at, committed_at, confirmed_at, finished_at,"
                    " terminal_id, terminal_event_id, fencing_token_at_accept, lease_id, deadline_at,"
                    " attempts, last_error_json, cascade_report_json, fast_path, created_at, updated_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        txn_id,
                        session_id,
                        request_id,
                        request_id,
                        payload_hash,
                        _canonical(scope_copy),
                        _canonical(cascade_copy),
                        "accepted",
                        None,
                        now_iso,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        expected_fencing_token,
                        lease_id,
                        deadline_at,
                        0,
                        None,
                        None,
                        0,
                        now_iso,
                        now_iso,
                    ),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

        resolved = list(resolver(scope_copy)) if resolver else [session_id]
        return {**self._txn(txn_id), "resolved_targets": resolved, "code": "TX_ACCEPTED", "replayed": False}

    def mark_pending(
        self,
        transaction_id: str,
        *,
        quiesce_evidence: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        """accepted → terminal_pending（执行静止证据成立）。"""
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                self._guard(row["state"], "terminal_pending")
                now_iso = _iso(int(self._clock()))
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, pending_at = ?, updated_at = ?"
                    " WHERE transaction_id = ?",
                    ("terminal_pending", now_iso, now_iso, transaction_id),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
        view = self._txn(transaction_id)
        view["quiesce_evidence"] = dict(quiesce_evidence or {})
        return view

    def commit(
        self,
        transaction_id: str,
        *,
        fencing_token: int,
        reason: str = "interrupted",
        cause: Optional[str] = None,
        interrupt_id: Optional[str] = None,
        final_message_id: Optional[str] = None,
        error_code: Optional[str] = None,
        terminal_at_ms: Optional[int] = None,
        cascade_report: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        """提交 terminal（唯一写路径 = `EventStore.terminal`，受 fence 门约束）。

        * accepted → 记录 pending_at（fast path）后提交；
        * 已有 terminal → **adopt**（不二次写）；
        * fence/租约失败 → `failed` + 显式 `TxnError`。
        """
        with self._lock:
            row = self._row(self._conn, transaction_id)
        if row is None:
            raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
        state = row["state"]
        if state == "confirmed":
            view = self._txn(transaction_id)
            terminal = self._store.terminal_event(row["session_id"])
            recorded = ((terminal or {}).get("data") or {}).get("fencing_token")
            if recorded is not None and int(recorded) != int(fencing_token):
                # 已确认事务的 "回放" 也必须区分合法 holder 与被 fence 淘汰的旧 holder
                # （真相面已不可变；这里只做 ack 语义的 fail-explicit）
                raise TxnError(
                    "TX_FENCED",
                    "stale fencing token on an already confirmed transaction",
                    {
                        "transaction_id": transaction_id,
                        "expected_token": int(recorded),
                        "actual_token": int(fencing_token),
                    },
                )
            view.update({"adopted": False, "replayed": True})
            return view
        if state in ("aborted", "failed"):
            raise TxnError(
                "TX_INVALID_TRANSITION",
                f"cannot commit from {state}",
                {"from": state, "allowed": sorted(ALLOWED_TRANSITIONS[state])},
            )

        # 0) **先查 terminal**（契约 §4.7：adopt 优先，绝不在已有真相时因 fence 失败污染控制面）。
        #    该步不需要 fencing token——已存在的 terminal 是既成事实，只能 adopt。
        existing = self._store.terminal_event(row["session_id"])
        if existing is not None:
            adopted_id = (existing.get("data") or {}).get("terminal_id") or "term_adopted"
            self._adopt(transaction_id, existing["event_id"], adopted_id, int(existing["appended_at_ms"]))
            view = self._txn(transaction_id)
            view.update({"adopted": True, "replayed": False})
            return view

        now_ms = int(self._clock())
        now_iso = _iso(now_ms)
        fast_path = state == "accepted"
        # 1) 记录 pending（accepted → 快路径时同批记录）
        if fast_path:
            with self._lock:
                conn = self._conn
                conn.execute("BEGIN IMMEDIATE")
                try:
                    live = self._row(conn, transaction_id)
                    if live is None:
                        conn.rollback()
                        raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                    if live["state"] == "accepted":
                        conn.execute(
                            "UPDATE terminal_txn SET state = ?, pending_at = ?, fast_path = 1,"
                            " attempts = attempts + 1, updated_at = ? WHERE transaction_id = ?",
                            ("terminal_pending", now_iso, now_iso, transaction_id),
                        )
                        conn.commit()
                    elif live["state"] == "terminal_pending":
                        # 并发下已被其它提交者推进：继续走提交（不再记 fast_path）
                        conn.rollback()
                        fast_path = False
                    elif live["state"] == "confirmed":
                        conn.rollback()
                        view = self._txn(transaction_id)
                        view.update({"adopted": False, "replayed": True})
                        return view
                    else:
                        conn.rollback()
                        raise TxnError(
                            "TX_INVALID_TRANSITION",
                            f"cannot commit from {live['state']}",
                            {"from": live["state"]},
                        )
                except BaseException:
                    if conn.in_transaction:
                        conn.rollback()
                    raise

        # 2) 真相热面写入（fence 门在 store 内；绝不在本站事务中调用，避免嵌套 BEGIN）
        terminal_id = "term_" + uuid.uuid4().hex[:20]
        try:
            stored = self._store.terminal(
                row["session_id"],
                reason=reason,
                fencing_token=fencing_token,
                interrupt_id=interrupt_id,
                final_message_id=final_message_id,
                error_code=error_code,
                causation_id=interrupt_id,
                terminal_id=terminal_id,
            )
            adopted = False
        except EventStoreError as exc:
            if exc.code == "EUREKA_SESSION_TERMINAL":
                existing = self._store.terminal_event(row["session_id"])
                if existing is None:  # 极端竞态：拒绝但读不到 → fail-closed
                    self._finish_failed(transaction_id, cause="commit_error", code="TX_COMMIT_FAILED")
                    raise TxnError("TX_COMMIT_FAILED", "terminal reported but unreadable") from exc
                stored = existing
                terminal_id = (existing.get("data") or {}).get("terminal_id") or terminal_id
                adopted = True
            elif exc.code == "EUREKA_FENCING_STALE":
                lease_state = (exc.details or {}).get("lease_state")
                code = "TX_LEASE_EXPIRED" if lease_state == "expired" else "TX_FENCED"
                self._finish_failed(transaction_id, cause="lease_lost", code=code)
                raise TxnError(
                    code,
                    "fencing/lease rejected terminal commit",
                    {"lease_state": lease_state, "details": exc.details},
                ) from exc
            else:
                self._finish_failed(transaction_id, cause="commit_error", code="TX_COMMIT_FAILED")
                raise TxnError(
                    "TX_COMMIT_FAILED", "terminal commit failed", {"store_code": exc.code}
                ) from exc

        appended_ms = int(stored["appended_at_ms"])
        terminal_at = terminal_at_ms if terminal_at_ms is not None else appended_ms
        # 提交后重新取时钟：保证 committed_at/confirmed_at >= terminal_at（四时间单调）
        after_iso = _iso(max(int(self._clock()), appended_ms))
        # 3) 事务记录 → confirmed（幂等；adopt 时不改 terminal）
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                live = self._row(conn, transaction_id)
                if live is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                if live["state"] == "confirmed":
                    conn.rollback()
                    view = self._txn(transaction_id)
                    view.update({"adopted": adopted, "replayed": True})
                    return view
                self._guard(live["state"], "confirmed")
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, cause = NULL, terminal_at = ?,"
                    " committed_at = ?, confirmed_at = ?, finished_at = ?, terminal_id = ?,"
                    " terminal_event_id = ?, cascade_report_json = ?, last_error_json = NULL,"
                    " updated_at = ? WHERE transaction_id = ?",
                    (
                        "confirmed",
                        _iso(terminal_at),
                        after_iso,
                        after_iso,
                        after_iso,
                        terminal_id,
                        stored["event_id"],
                        _canonical(dict(cascade_report)) if cascade_report else None,
                        after_iso,
                        transaction_id,
                    ),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
        view = self._txn(transaction_id)
        view.update({"adopted": adopted, "replayed": False})
        return view

    def abort(self, transaction_id: str, *, cause: str = "cancelled") -> dict[str, Any]:
        """accepted → aborted（不产生 terminal）。"""
        return self._finish(transaction_id, "aborted", cause=cause)

    def fail(self, transaction_id: str, *, cause: str = "commit_error", code: str = "TX_UNAVAILABLE") -> dict[str, Any]:
        """accepted/terminal_pending → failed（fail-closed；不伪装成功）。"""
        self._finish_failed(transaction_id, cause=cause, code=code)
        return self._txn(transaction_id)

    def _finish(self, transaction_id: str, target: str, *, cause: str) -> dict[str, Any]:
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                self._guard(row["state"], target)
                now_iso = _iso(int(self._clock()))
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, cause = ?, finished_at = ?, updated_at = ?"
                    " WHERE transaction_id = ?",
                    (target, cause, now_iso, now_iso, transaction_id),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
        return self._txn(transaction_id)

    def _finish_failed(self, transaction_id: str, *, cause: str, code: str) -> None:
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                state = row["state"]
                if state in ("confirmed", "aborted", "failed"):
                    conn.rollback()
                    return
                self._guard(state, "failed")
                now_iso = _iso(int(self._clock()))
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, cause = ?, last_error_json = ?,"
                    " finished_at = ?, updated_at = ? WHERE transaction_id = ?",
                    (
                        "failed",
                        cause,
                        _canonical({"code": code, "message": cause, "retryable": False}),
                        now_iso,
                        now_iso,
                        transaction_id,
                    ),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    # ------------------------------------------------------------------ recovery
    def recover(
        self,
        *,
        limit: int = 100,
        token_resolver: Optional[Callable[[dict[str, Any]], Optional[int]]] = None,
    ) -> dict[str, Any]:
        """崩溃恢复（幂等）：先查 terminal → adopt；否则有 token 则重试提交；无 token 记 `needs_token`。"""
        with self._lock:
            rows = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT * FROM terminal_txn WHERE state IN ('accepted','terminal_pending')"
                    " ORDER BY created_at LIMIT ?",
                    (int(limit),),
                ).fetchall()
            ]
        adopted = failed = committed = needs_token = 0
        for row in rows:
            txn_id = row["transaction_id"]
            existing = self._store.terminal_event(row["session_id"])
            if existing is not None:
                terminal_id = (existing.get("data") or {}).get("terminal_id") or "term_adopted"
                self._adopt(txn_id, existing["event_id"], terminal_id, int(existing["appended_at_ms"]))
                adopted += 1
                continue
            token = token_resolver(row) if token_resolver else None
            if token is None:
                needs_token += 1
                continue
            try:
                self.commit(txn_id, fencing_token=int(token))
                committed += 1
            except TxnError:
                failed += 1
        return {
            "scanned": len(rows),
            "adopted": adopted,
            "committed": committed,
            "failed": failed,
            "needs_token": needs_token,
            "terminal_counts": {
                sid: self.terminal_count(sid) for sid in sorted({row["session_id"] for row in rows})
            },
        }

    def _adopt(self, transaction_id: str, event_id: str, terminal_id: str, appended_ms: int) -> None:
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    return
                if row["state"] == "confirmed":
                    conn.rollback()
                    return
                if row["state"] in ("aborted", "failed"):
                    conn.rollback()
                    return
                now_iso = _iso(int(self._clock()))
                after_iso = _iso(max(int(self._clock()), int(appended_ms)))
                conn.execute(
                    "UPDATE terminal_txn SET state = 'confirmed', cause = NULL,"
                    " pending_at = COALESCE(pending_at, ?), terminal_at = ?, committed_at = ?,"
                    " confirmed_at = ?, finished_at = ?, terminal_id = ?, terminal_event_id = ?,"
                    " updated_at = ? WHERE transaction_id = ?",
                    (
                        now_iso,
                        _iso(appended_ms),
                        after_iso,
                        after_iso,
                        after_iso,
                        terminal_id,
                        event_id,
                        after_iso,
                        transaction_id,
                    ),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

    # ------------------------------------------------------------------ queries
    def get(self, transaction_id: str) -> dict[str, Any]:
        view = self._txn(transaction_id)
        if not view:
            raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
        return view

    def list_open(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM terminal_txn WHERE state IN ('accepted','terminal_pending')"
                " ORDER BY created_at LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [self._view(row) for row in rows]

    def terminal_count(self, session_id: str) -> int:
        return self._store.count_events(session_id, type=TERMINAL_TYPE)

    def assert_time_order(self, transaction_id: str) -> None:
        """四时间顺序不变量（违反 → TX_VERIFY_FAILED 等价错误）。"""
        row = self._txn(transaction_id)
        keys = ["accepted_at", "pending_at", "terminal_at", "committed_at", "confirmed_at"]
        vals = [row.get(k) for k in keys if row.get(k) is not None]
        if vals != sorted(vals):
            raise TxnError(
                "TX_VERIFY_FAILED",
                "time order invariant violated",
                {"order": keys, "values": [row.get(k) for k in keys]},
            )


# ===========================================================================
# TX-4A：durable 受理控制面存储（**独立单写者**，不复用 EventStore 连接）
#
# 背景：exec router 进程不持有真相面 `EventStore`（单写连接在 gateway 进程内）；
# 而 V2 终止受理需要 **durable 控制记录**（`terminal_txn`，spec §3.1 控制面 aggregate）。
# 因此本类以**自己的 sqlite 文件**（默认 `EUREKA_TERMINAL_TXN_DB`）承载受理记录：
#   * 只负责 accepted / 幂等回放 / 冲突探测（terminal 提交仍归真相热面，TX-2/TX-3）；
#   * 单写者：本进程一条连接 + 一把锁；不与 EventStore 共享连接（避免双写者语义）；
#   * `terminal_probe` 由调用方注入（只读查终止事件），探测失败必须上抛，不得当成"无终止"。
# ===========================================================================


def _open_control_db(db_path: str, *, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    conn = sqlite3.connect(
        db_path,
        timeout=busy_timeout_ms / 1000.0,
        check_same_thread=False,
        isolation_level=None,  # 显式 BEGIN IMMEDIATE
    )
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.DatabaseError:
        pass
    return conn


class TerminalTxnControlStore:
    """durable 终止受理控制面存储（router 侧单写者；`request` 语义与 `TerminalTxnStore.request` 对齐）。"""

    def __init__(
        self,
        db_path: str,
        *,
        clock_ms: Optional[Callable[[], int]] = None,
        terminal_probe: Optional[Callable[[str], Optional[Mapping[str, Any]]]] = None,
    ) -> None:
        self.db_path = db_path
        self._clock = clock_ms or _now_ms
        self._terminal_probe = terminal_probe
        self._lock = threading.RLock()
        self._closed = False
        self._conn = _open_control_db(db_path)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with self._lock:
            conn = self._conn
            names = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table','index')"
                )
            }
            if (
                "terminal_txn" in names
                and "terminal_txn_session_key" in names
                and "terminal_txn_state" in names
            ):
                _ensure_additive_txn_columns(conn)
                return
            conn.execute("BEGIN IMMEDIATE")
            try:
                for statement in _TXN_DDL.split(";"):
                    text = statement.strip()
                    if text:
                        conn.execute(text)
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            _ensure_additive_txn_columns(conn)

    @staticmethod
    def _view(row: Optional[sqlite3.Row]) -> dict[str, Any]:
        return TerminalTxnStore._view(row)

    def _row(self, conn: sqlite3.Connection, transaction_id: str) -> Optional[sqlite3.Row]:
        return conn.execute(
            "SELECT * FROM terminal_txn WHERE transaction_id = ?", (transaction_id,)
        ).fetchone()

    def _probe_terminal(self, session_id: str) -> Optional[Mapping[str, Any]]:
        if self._terminal_probe is None:
            return None
        return self._terminal_probe(session_id)

    # ------------------------------------------------------- exec (TX4-EXEC)
    def _target_outcomes(self, conn: sqlite3.Connection, transaction_id: str) -> dict[str, Any]:
        rows = conn.execute(
            "SELECT session_id, outcome, terminal_ref_json, cause FROM terminal_txn_target"
            " WHERE transaction_id = ? ORDER BY session_id",
            (transaction_id,),
        ).fetchall()
        out: dict[str, Any] = {}
        for row in rows:
            raw_ref = row["terminal_ref_json"]
            out[str(row["session_id"])] = {
                "outcome": row["outcome"],
                "terminal_ref": json.loads(raw_ref) if raw_ref else None,
                "cause": row["cause"],
            }
        return out

    def _hydrate(self, conn: sqlite3.Connection, view: dict[str, Any],
                 transaction_id: str) -> dict[str, Any]:
        view["target_outcomes"] = self._target_outcomes(conn, transaction_id)
        return view

    def claim(self, transaction_id: str) -> dict[str, Any]:
        """`accepted → terminal_pending`（单 worker；重复 claim 显式拒绝）。"""
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                if row["state"] != "accepted":
                    conn.rollback()
                    raise TxnError(
                        "TX_INVALID_TRANSITION",
                        "terminal transaction already claimed or finished",
                        {"transaction_id": transaction_id, "state": row["state"]},
                    )
                TerminalTxnStore._guard(row["state"], "terminal_pending")
                now_iso = _iso(int(self._clock()))
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, pending_at = ?, updated_at = ?"
                    " WHERE transaction_id = ?",
                    ("terminal_pending", now_iso, now_iso, transaction_id),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            row = self._row(self._conn, transaction_id)
            return self._hydrate(self._conn, self._view(row), transaction_id)

    def record_target_outcome(
        self,
        transaction_id: str,
        session_id: str,
        outcome: str,
        *,
        terminal_ref: Optional[Mapping[str, Any]] = None,
        cause: Optional[str] = None,
    ) -> dict[str, Any]:
        """逐目标结果 upsert（幂等；不改变 txn 终态，终态由 `finish` 单点写）。"""
        if outcome not in TARGET_OUTCOMES:
            raise TxnError(
                "TX_INVALID_SCOPE",
                f"unknown target outcome {outcome!r}",
                {"session_id": session_id, "outcome": outcome},
            )
        if not isinstance(session_id, str) or not session_id:
            raise TxnError("TX_INVALID_SCOPE", "session_id must be a non-empty string")
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                now_iso = _iso(int(self._clock()))
                ref_json = _canonical(dict(terminal_ref)) if terminal_ref else None
                conn.execute(
                    "INSERT INTO terminal_txn_target (transaction_id, session_id, outcome,"
                    " terminal_ref_json, cause, updated_at) VALUES (?,?,?,?,?,?)"
                    " ON CONFLICT(transaction_id, session_id) DO UPDATE SET"
                    " outcome = excluded.outcome, terminal_ref_json = excluded.terminal_ref_json,"
                    " cause = excluded.cause, updated_at = excluded.updated_at",
                    (transaction_id, session_id, outcome, ref_json, cause, now_iso),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            return {
                "transaction_id": transaction_id,
                "session_id": session_id,
                "outcome": outcome,
                "terminal_ref": dict(terminal_ref) if terminal_ref else None,
                "cause": cause,
            }

    def finish(
        self,
        transaction_id: str,
        state: str,
        cause: Optional[str] = None,
        report: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        """`terminal_pending → confirmed|failed`；写 `cascade_report` 与 `finished_at`（单源）。"""
        if state not in ("confirmed", "failed"):
            raise TxnError(
                "TX_INVALID_TRANSITION",
                f"finish state must be confirmed|failed, got {state!r}",
                {"transaction_id": transaction_id, "state": state},
            )
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                TerminalTxnStore._guard(row["state"], state)
                now_iso = _iso(int(self._clock()))
                report_json = (
                    _canonical(dict(report)) if report is not None else row["cascade_report_json"]
                )
                confirmed_at = now_iso if state == "confirmed" else row["confirmed_at"]
                conn.execute(
                    "UPDATE terminal_txn SET state = ?, cause = ?, finished_at = ?,"
                    " confirmed_at = ?, cascade_report_json = ?, updated_at = ?"
                    " WHERE transaction_id = ?",
                    (state, cause, now_iso, confirmed_at, report_json, now_iso, transaction_id),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            row = self._row(self._conn, transaction_id)
            return self._hydrate(self._conn, self._view(row), transaction_id)

    def add_late_targets(self, transaction_id: str, ids: Iterable[str]) -> list[str]:
        """并集追加迟到子（幂等；不重写父/既有目标结果）。"""
        add = sorted({str(item) for item in ids if isinstance(item, str) and item})
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._row(conn, transaction_id)
                if row is None:
                    conn.rollback()
                    raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
                existing = json.loads(row["late_targets_json"]) if row["late_targets_json"] else []
                merged = sorted(set(existing) | set(add))
                now_iso = _iso(int(self._clock()))
                conn.execute(
                    "UPDATE terminal_txn SET late_targets_json = ?, updated_at = ?"
                    " WHERE transaction_id = ?",
                    (_canonical(merged), now_iso, transaction_id),
                )
                conn.commit()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
        return merged

    def target_outcomes(self, transaction_id: str) -> dict[str, Any]:
        with self._lock:
            return self._target_outcomes(self._conn, transaction_id)

    def find_existing(self, session_id: str, request_id: str) -> Optional[dict[str, Any]]:
        """只读按 `(session_id, idempotency_key)` 查既有事务（F1：回放先于发现）。

        不写、不探测 terminal、不校验载荷——调用方命中后走 `request(tree=None)` 让它
        正常回放或报 `TX_IDEMPOTENCY_MISMATCH`。无记录返回 `None`。
        """
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM terminal_txn WHERE session_id = ? AND idempotency_key = ?",
                (session_id, request_id),
            ).fetchone()
        return (
            self._hydrate(self._conn, self._view(row), row["transaction_id"])
            if row is not None
            else None
        )

    def request(
        self,
        *,
        session_id: str,
        request_id: str,
        scope: Mapping[str, Any],
        cascade: Mapping[str, Any],
        reason: str = "user_cancel",
        deadline_ms: Optional[int] = None,
        expected_fencing_token: Optional[int] = None,
        lease_id: Optional[str] = None,
        tree: Optional[Mapping[str, Any]] = None,
        actor_scope: Optional[Iterable[str]] = None,
        expected_state_seq: Optional[int] = None,
    ) -> dict[str, Any]:
        """受理终止请求（durable）；同 key 同载荷 → 幂等回放；同 key 异载荷 → 冲突。

        **顺序**：先查 idempotency（回放既有落库 targets，不因树变化重新解析），再 resolve。
        `tree=None` 时仅允许 `scope.kind=node`（旧调用兼容）；subtree/set 显式拒绝，
        不得以空树静默窄化成单节点。
        `expected_*` 纳入 payload hash（同 key 同 expected 才回放；异 expected → mismatch）。
        """
        validate_request_fields(session_id, request_id, scope, cascade, deadline_ms)
        scope_copy = dict(scope)
        cascade_copy = dict(cascade)
        payload: dict[str, Any] = {
            "session_id": session_id,
            "scope": scope_copy,
            "cascade": cascade_copy,
            "reason": reason,
            "deadline_ms": deadline_ms,
        }
        # 向后兼容：旧行 hash 不含 expected_*；仅在实际提供时才纳入，避免旧事务
        # 因新增键被误判为 TX_IDEMPOTENCY_MISMATCH。
        if expected_fencing_token is not None:
            payload["expected_fencing_token"] = expected_fencing_token
        if expected_state_seq is not None:
            payload["expected_state_seq"] = expected_state_seq
        payload_hash = _digest(payload)

        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                existing = conn.execute(
                    "SELECT * FROM terminal_txn WHERE session_id = ? AND idempotency_key = ?",
                    (session_id, request_id),
                ).fetchone()
                if existing is not None:
                    conn.rollback()
                    if existing["payload_hash"] != payload_hash:
                        raise TxnError(
                            "TX_IDEMPOTENCY_MISMATCH",
                            "same idempotency key with a different payload",
                            {"transaction_id": existing["transaction_id"]},
                        )
                    view = self._view(existing)
                    view.update(
                        {"code": "TX_IDEMPOTENT_REPLAY", "replayed": True, "durable": True}
                    )
                    return self._hydrate(self._conn, view, existing["transaction_id"])

                resolution = self._resolve_targets(
                    session_id=session_id,
                    scope=scope_copy,
                    cascade=cascade_copy,
                    tree=tree,
                    actor_scope=actor_scope,
                )

                # 先查终止（只读探测）：已 confirmed 的 session 不得新建事务。
                # 探测失败由 probe 自己抛错（fail-closed），不得当成"无终止"。
                terminal = self._probe_terminal(session_id)
                if terminal is not None:
                    conn.rollback()
                    data = terminal.get("data") if isinstance(terminal, Mapping) else None
                    data = data if isinstance(data, Mapping) else {}
                    raise TxnError(
                        "TX_CONFLICT_TERMINAL_CONFIRMED",
                        "session already has a terminal event",
                        {
                            "session_id": session_id,
                            "terminal_ref": {
                                "terminal_id": data.get("terminal_id"),
                                "terminal_event_id": terminal.get("event_id"),
                                "session_id": session_id,
                            },
                        },
                    )

                now = int(self._clock())
                now_iso = _iso(now)
                txn_id = "txn_" + uuid.uuid4().hex[:20]
                deadline_at = _iso(now + deadline_ms) if deadline_ms else None
                conn.execute(
                    "INSERT INTO terminal_txn (transaction_id, session_id, idempotency_key,"
                    " request_id, payload_hash, scope_json, cascade_json, state, cause,"
                    " accepted_at, pending_at, terminal_at, committed_at, confirmed_at, finished_at,"
                    " terminal_id, terminal_event_id, fencing_token_at_accept, lease_id, deadline_at,"
                    " attempts, last_error_json, cascade_report_json, fast_path, created_at, updated_at,"
                    " resolved_targets_json, scope_digest, tree_version, deadline_ms)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        txn_id,
                        session_id,
                        request_id,
                        request_id,
                        payload_hash,
                        _canonical(scope_copy),
                        _canonical(cascade_copy),
                        "accepted",
                        None,
                        now_iso,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        expected_fencing_token,
                        lease_id,
                        deadline_at,
                        0,
                        None,
                        None,
                        0,
                        now_iso,
                        now_iso,
                        _canonical(resolution["resolved_targets"]),
                        resolution["digest"],
                        resolution.get("tree_version"),
                        deadline_ms,
                    ),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT * FROM terminal_txn WHERE transaction_id = ?", (txn_id,)
                ).fetchone()
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise

        view = self._view(row)
        view.update(
            {
                "resolved_targets": resolution["resolved_targets"],
                "targets_total": resolution["targets_total"],
                "resolved_targets_present": True,
                "code": "TX_ACCEPTED",
                "replayed": False,
                "durable": True,
            }
        )
        return self._hydrate(self._conn, view, txn_id)

    @staticmethod
    def _resolve_targets(
        *,
        session_id: str,
        scope: Mapping[str, Any],
        cascade: Mapping[str, Any],
        tree: Optional[Mapping[str, Any]],
        actor_scope: Optional[Iterable[str]],
    ) -> dict[str, Any]:
        kind = scope.get("kind")
        if tree is None:
            if kind != "node":
                raise TxnError(
                    "TX_INVALID_SCOPE",
                    f"session tree required for scope.kind={kind!r}（拒绝静默窄化为 node）",
                    {"kind": kind},
                )
            payload = {
                "kind": "node",
                "root_id": None,
                "ids": None,
                "tree_version": None,
                "resolved_targets": [session_id],
            }
            return {
                "kind": "node",
                "root_id": None,
                "ids": None,
                "tree_version": None,
                "resolved_targets": [session_id],
                "targets_total": 1,
                "digest": _scope_digest(payload),
            }
        return resolve_scope(
            session_id=session_id,
            scope=scope,
            tree=tree,
            actor_scope=actor_scope,
            cascade=cascade,
        )

    def get(self, transaction_id: str) -> dict[str, Any]:
        with self._lock:
            row = self._row(self._conn, transaction_id)
            if row is None:
                raise TxnError("TX_NOT_FOUND", f"transaction {transaction_id} not found")
            return self._hydrate(self._conn, self._view(row), transaction_id)

    def list_open(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM terminal_txn WHERE state IN ('accepted','terminal_pending')"
                " ORDER BY created_at LIMIT ?",
                (int(limit),),
            ).fetchall()
            return [
                self._hydrate(self._conn, self._view(row), row["transaction_id"])
                for row in rows
            ]

    def latest_for_session(self, session_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM terminal_txn WHERE session_id = ?"
                " ORDER BY created_at DESC, updated_at DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            return (
                self._hydrate(self._conn, self._view(row), row["transaction_id"])
                if row is not None
                else None
            )

    def purge_session(self, session_id: str) -> dict[str, Any]:
        """删除某会话的终止事务控制记录（``terminal_txn`` + ``terminal_txn_target``）。

        人类裁决 2026-12-14（会话物理硬删）：整会话删除须连带抹除控制面记录。
        **保守 409**：存在 ``accepted`` / ``terminal_pending`` 的 in-flight 事务 → 抛
        ``TX_PURGE_INFLIGHT``（不擅杀进行中事务），由调用方映射为 HTTP 409。

        返回 ``{"removed_transactions": int, "removed_targets": int}``；幂等（无行 → 0）。
        """
        if not isinstance(session_id, str) or not session_id:
            raise TxnError("TX_INVALID_SCOPE", "session_id must be a non-empty string")
        with self._lock:
            conn = self._conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                in_flight = conn.execute(
                    "SELECT 1 FROM terminal_txn WHERE session_id = ?"
                    " AND state IN ('accepted','terminal_pending') LIMIT 1",
                    (session_id,),
                ).fetchone()
                if in_flight is not None:
                    conn.rollback()
                    raise TxnError(
                        "TX_PURGE_INFLIGHT",
                        "session has an in-flight terminal transaction; purge refused",
                        {"session_id": session_id},
                    )
                removed_txn = conn.execute(
                    "SELECT COUNT(*) AS n FROM terminal_txn WHERE session_id = ?",
                    (session_id,),
                ).fetchone()["n"]
                removed_targets = conn.execute(
                    "SELECT COUNT(*) AS n FROM terminal_txn_target WHERE session_id = ?",
                    (session_id,),
                ).fetchone()["n"]
                conn.execute(
                    "DELETE FROM terminal_txn_target WHERE session_id = ?", (session_id,)
                )
                conn.execute(
                    "DELETE FROM terminal_txn WHERE session_id = ?", (session_id,)
                )
                conn.commit()
            except TxnError:
                if conn.in_transaction:
                    conn.rollback()
                raise
            except BaseException:
                if conn.in_transaction:
                    conn.rollback()
                raise
            return {
                "removed_transactions": int(removed_txn),
                "removed_targets": int(removed_targets),
            }

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._conn.close()
                self._closed = True


# ===========================================================================
# TX-4（纯函数部分）：scope 解析 / 快照 / cascade 计划与报告 / 越界漏停判据
# 不依赖 DB / 时钟 / 网络；输入为只读 session 树 fixture；输出可稳定复算。
# 注意：本轮**不接线 `/state`**，也不改 store/gateway 语义。
# ===========================================================================

SCOPE_KINDS = ("node", "subtree", "set")


def _tree_nodes(tree: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    nodes = tree.get("nodes") or {}
    out: dict[str, dict[str, Any]] = {}
    for sid, meta in nodes.items():
        if isinstance(meta, Mapping):
            parent = meta.get("parent")
            out[str(sid)] = {
                "parent": (str(parent) if parent is not None else None),
                "tree_id": meta.get("tree_id"),
            }
        else:
            out[str(sid)] = {"parent": (str(meta) if meta is not None else None), "tree_id": None}
    return out


def _scope_digest(payload: Mapping[str, Any]) -> str:
    """稳定序列化摘要：canonical json（键排序/无空白）→ sha256。"""
    return "sha256:" + _digest(payload)


def validate_scope_shape(session_id: str, scope: Mapping[str, Any]) -> str:
    """结构校验（不含树查询）：返回 kind；非法 → TX_INVALID_SCOPE（fail-closed）。"""
    if not isinstance(scope, Mapping):
        raise TxnError("TX_INVALID_SCOPE", "scope must be an object")
    kind = scope.get("kind")
    if kind not in SCOPE_KINDS:
        raise TxnError("TX_INVALID_SCOPE", f"unknown scope kind {kind!r}", {"scope": dict(scope)})
    if kind == "node":
        if "root_id" in scope or "ids" in scope:
            raise TxnError(
                "TX_INVALID_SCOPE", "scope=node must not carry root_id/ids", {"scope": dict(scope)}
            )
    elif kind == "subtree":
        if not isinstance(scope.get("root_id"), str) or not scope["root_id"]:
            raise TxnError("TX_INVALID_SCOPE", "scope=subtree requires root_id")
        if "ids" in scope:
            raise TxnError("TX_INVALID_SCOPE", "scope=subtree must not carry ids")
    else:
        ids = scope.get("ids")
        if not isinstance(ids, (list, tuple)) or not ids:
            raise TxnError("TX_INVALID_SCOPE", "scope=set requires non-empty ids")
        if len(ids) > SET_MAX_TARGETS:
            raise TxnError(
                "TX_INVALID_SCOPE",
                f"scope=set exceeds {SET_MAX_TARGETS} targets",
                {"ids_count": len(ids), "limit": SET_MAX_TARGETS},
            )
        if any(not isinstance(i, str) or not i for i in ids):
            raise TxnError("TX_INVALID_SCOPE", "scope=set ids must be non-empty strings")
        if "root_id" in scope:
            raise TxnError("TX_INVALID_SCOPE", "scope=set must not carry root_id")
    return kind


def validate_cascade(kind: str, cascade: Mapping[str, Any]) -> dict[str, Any]:
    """cascade 四字段 + 非法组合校验；返回规范化副本。`best_effort` 传即拒（D2=A）。"""
    policy = cascade.get("policy")
    ordering = cascade.get("ordering")
    on_missing = cascade.get("on_missing")
    on_late = cascade.get("on_late_child")
    if policy not in CASCADE_POLICIES:
        raise TxnError("TX_INVALID_SCOPE", f"invalid cascade policy {policy!r}", {"policy": policy})
    if ordering not in CASCADE_ORDERINGS:
        raise TxnError("TX_INVALID_SCOPE", f"invalid cascade ordering {ordering!r}", {"ordering": ordering})
    if on_missing not in ON_MISSING:
        raise TxnError(
            "TX_INVALID_SCOPE",
            "on_missing=best_effort is disabled (D2=A); only fail_closed is accepted",
            {"on_missing": on_missing},
        )
    if on_late not in ON_LATE_CHILD:
        raise TxnError("TX_INVALID_SCOPE", f"invalid on_late_child {on_late!r}", {"on_late_child": on_late})
    if kind == "node" and policy != "none":
        raise TxnError("TX_INVALID_SCOPE", "scope=node requires policy=none", {"policy": policy})
    if kind == "set" and on_late != "report_only":
        raise TxnError(
            "TX_INVALID_SCOPE", "scope=set requires on_late_child=report_only", {"on_late_child": on_late}
        )
    if kind == "subtree" and policy == "all_in_scope" and ordering != "children_first":
        raise TxnError(
            "TX_INVALID_SCOPE",
            "subtree+all_in_scope requires ordering=children_first",
            {"ordering": ordering},
        )
    if kind == "subtree" and on_late == "report_only" and policy != "none":
        raise TxnError(
            "TX_INVALID_SCOPE", "subtree+report_only requires policy=none", {"policy": policy}
        )
    return {
        "policy": policy,
        "ordering": ordering,
        "on_missing": on_missing,
        "on_late_child": on_late,
    }


def _descendants_of(root: str, nodes: Mapping[str, Mapping[str, Any]]) -> list[str]:
    children: dict[str, list[str]] = {}
    for sid, meta in nodes.items():
        parent = meta.get("parent")
        if parent is not None:
            children.setdefault(str(parent), []).append(sid)
    seen = {root}
    out = [root]
    stack = [root]
    while stack:
        current = stack.pop()
        for child in sorted(children.get(current, [])):
            if child in seen:
                raise TxnError("TX_INVALID_SCOPE", "session tree contains a cycle", {"at": child})
            seen.add(child)
            out.append(child)
            stack.append(child)
    return sorted(out)


def resolve_scope(
    *,
    session_id: str,
    scope: Mapping[str, Any],
    tree: Mapping[str, Any],
    actor_scope: Optional[Iterable[str]] = None,
    limit: Optional[int] = None,
    cascade: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """解析目标集（fail-closed）。

    返回：``{kind, root_id, ids, tree_version, resolved_targets(sorted,deduped), targets_total, digest}``。

    **上限口径（D1 = set-only）**：`scope=set` 恒受 `SET_MAX_TARGETS(=256)` 限制（结构层已判）；
    `node`/`subtree` **默认不设上限**（spec §5.2 未给上限），仅在调用方显式传 `limit=` 时才额外限制。
    """
    kind = validate_scope_shape(session_id, scope)
    if cascade is not None:
        validate_cascade(kind, cascade)
    nodes = _tree_nodes(tree)
    tree_version = tree.get("version")
    if not isinstance(tree_version, int):
        raise TxnError("TX_INVALID_SCOPE", "tree.version must be an integer")
    root_tree_id = tree.get("tree_id")
    allowed = set(actor_scope) if actor_scope is not None else None

    def _check_one(sid: str) -> None:
        if sid not in nodes:
            raise TxnError("TX_NOT_FOUND", f"session {sid} not found", {"session_id": sid})
        node_tree = nodes[sid].get("tree_id") or root_tree_id
        if root_tree_id is not None and node_tree is not None and node_tree != root_tree_id:
            raise TxnError(
                "TX_INVALID_SCOPE", "target belongs to another tree", {"session_id": sid}
            )
        if allowed is not None and sid not in allowed:
            raise TxnError(
                "TX_PERMISSION_DENIED", f"no governance permission on {sid}", {"session_id": sid}
            )

    root_id: Optional[str] = None
    ids: Optional[list[str]] = None
    if kind == "node":
        targets = [session_id]
        _check_one(session_id)
    elif kind == "subtree":
        root_id = str(scope["root_id"])
        _check_one(root_id)  # 先判根：错误信息更准确
        targets = _descendants_of(root_id, nodes)
        for sid in targets:
            _check_one(sid)
    else:
        ids = sorted({str(i) for i in scope["ids"]})
        targets = list(ids)
        for sid in targets:
            _check_one(sid)

    unique_targets = sorted(set(targets))
    if kind == "set" and len(unique_targets) > SET_MAX_TARGETS:
        raise TxnError(
            "TX_INVALID_SCOPE",
            f"scope=set exceeds {SET_MAX_TARGETS} resolved targets",
            {"targets_total": len(unique_targets), "limit": SET_MAX_TARGETS},
        )
    if limit is not None and len(unique_targets) > int(limit):
        raise TxnError(
            "TX_INVALID_SCOPE",
            f"resolved targets exceed caller limit {limit}",
            {"targets_total": len(unique_targets), "limit": int(limit)},
        )
    payload = {
        "kind": kind,
        "root_id": root_id,
        "ids": ids,
        "tree_version": tree_version,
        "resolved_targets": unique_targets,
    }
    return {
        "kind": kind,
        "root_id": root_id,
        "ids": ids,
        "tree_version": tree_version,
        "resolved_targets": unique_targets,
        "targets_total": len(unique_targets),
        "digest": _scope_digest(payload),
    }


def build_cascade_report(
    resolution: Mapping[str, Any],
    outcomes: Mapping[str, str],
    *,
    late_targets: Optional[Iterable[str]] = None,
) -> dict[str, Any]:
    """生成 partial report：`{targets_total, confirmed[], failed[], missing[], late_targets[]}`。

    `outcomes[sid] ∈ {confirmed, failed, missing, pending}`；缺省视为 `missing`（fail-closed）。
    """
    resolved = list(resolution["resolved_targets"])
    confirmed: list[str] = []
    failed: list[str] = []
    missing: list[str] = []
    for sid in resolved:
        state = (outcomes or {}).get(sid, "missing")
        if state == "confirmed":
            confirmed.append(sid)
        elif state == "failed":
            failed.append(sid)
        elif state in ("missing", "pending"):
            missing.append(sid)
        else:
            raise TxnError("TX_INVALID_SCOPE", f"unknown outcome {state!r}", {"session_id": sid, "outcome": state})
    return {
        "targets_total": len(resolved),
        "confirmed": sorted(confirmed),
        "failed": sorted(failed),
        "missing": sorted(missing),
        "late_targets": sorted({str(t) for t in (late_targets or [])}),
    }


def children_first_blocked(
    resolution: Mapping[str, Any], outcomes: Mapping[str, str]
) -> list[str]:
    """`children_first` 下尚未 confirmed 的子目标（不含根）。"""
    root = resolution.get("root_id")
    children = [sid for sid in resolution["resolved_targets"] if sid != root]
    return sorted(sid for sid in children if (outcomes or {}).get(sid) != "confirmed")


def assert_parent_confirmable(
    resolution: Mapping[str, Any],
    outcomes: Mapping[str, str],
    *,
    ordering: str = "children_first",
) -> None:
    """`children_first`：父 terminal 提交前置 = 子全部 confirmed（否则显式失败）。"""
    if ordering != "children_first":
        return
    if resolution.get("kind") != "subtree" or not resolution.get("root_id"):
        return
    blocked = children_first_blocked(resolution, outcomes)
    if blocked:
        raise TxnError(
            "TX_CASCADE_CHILD_FAILED",
            "children_first: parent cannot be confirmed before all children are confirmed",
            {"blocked_children": blocked, "resolved_targets": list(resolution["resolved_targets"])},
        )


def check_scope_violations(
    resolved: Iterable[str],
    terminal_targets: Iterable[str],
    *,
    policy: str = "none",
    report: Optional[Mapping[str, Any]] = None,
    late_targets: Optional[Iterable[str]] = None,
) -> dict[str, Any]:
    """返回 `{overreach, missed, policy}`。

    * 越界 = 写了 terminal 但不在 `resolved ∪ late_targets`；
    * 漏停（仅 `all_in_scope`）= 目标既未 confirmed、也未在 report 的 failed/missing 中归因。
    """
    resolved_set = {str(s) for s in resolved}
    terminal_set = {str(s) for s in terminal_targets}
    allowed = resolved_set | {str(s) for s in (late_targets or [])}
    overreach = sorted(terminal_set - allowed)
    missed: list[str] = []
    if policy == "all_in_scope":
        attributed: set[str] = set()
        if report:
            attributed |= {str(s) for s in report.get("failed", [])}
            attributed |= {str(s) for s in report.get("missing", [])}
        missed = sorted(sid for sid in resolved_set if sid not in terminal_set and sid not in attributed)
    return {"overreach": overreach, "missed": missed, "policy": policy}


def assert_no_scope_violation(
    resolved: Iterable[str],
    terminal_targets: Iterable[str],
    *,
    policy: str = "none",
    report: Optional[Mapping[str, Any]] = None,
    late_targets: Optional[Iterable[str]] = None,
) -> dict[str, Any]:
    """越界/漏停必须显式失败（overreach → TX_INVALID_SCOPE；missed → TX_CASCADE_CHILD_FAILED）。"""
    violations = check_scope_violations(
        resolved, terminal_targets, policy=policy, report=report, late_targets=late_targets
    )
    if violations["overreach"]:
        raise TxnError(
            "TX_INVALID_SCOPE",
            "terminal written outside the resolved scope",
            dict(violations),
        )
    if violations["missed"]:
        raise TxnError(
            "TX_CASCADE_CHILD_FAILED",
            "all_in_scope requires every target to be confirmed or explicitly attributed",
            dict(violations),
        )
    return violations
