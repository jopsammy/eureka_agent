"""event.rewind · 受控回滚（撤回用户消息及其后全部）的**单事务**实现。

背景（人类 2026-12-09 裁决，见
``.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md``）::

    sqlite LLM 内容回滚 = 直接删事件行 / rm_*（不走 event-sourced rewind），
    但必须收敛为单一受控事务。

边界（承重）：

* **唯一删除入口**：本文件是整个 ``模块i_EurekaProkaryon`` 中**唯一**允许出现
  ``DELETE FROM event`` 的位置；唯一调用方 = :meth:`event.store.EventStore.rewind`。
  它不是通用删除能力，只承载「撤回某条 user 消息及其后全部」这一种受控事务。
* **单事务**：本模块只执行 SQL，不开事务；由 ``EventStore.rewind`` 在一个
  ``BEGIN IMMEDIATE`` 内调用；任何一步失败由调用方整体回滚（无半删）。
* **隐藏耦合在同一事务内收敛**：``outbox``（唯一键 ``(aggregate_id, seq)``）/
  ``event_run_terminal``（PK + 唯一索引）/ ``event_sequence``（驱动 seq）/ ``rm_*``
  （读模型 + ``rm_watermark``）一起处理，避免撤回后悬挂唯一键 / seq gap / 水印越界。
* ``aep_lease`` **不按区间删**：它无 seq，且 fencing token 单调依赖既有行；撤回前置
  门（execution 侧 busy 判定）已保证无 active 租约，保留 released 行以维持 token 单调。

约定：``before_seq`` = 目标 user 消息所在事件行的 ``seq``；删除 ``seq >= before_seq``
的全部内容，保留 ``seq < before_seq``。
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

__all__ = ["rewind_events", "RewindTargetError"]


class RewindTargetError(ValueError):
    """撤回目标非法（不存在 / 属于其它 aggregate / 未越过 session.created / 越界）。

    由 ``EventStore.rewind`` 转成契约错误 ``EUREKA_BAD_REQUEST``（写通道二次守卫）；
    面向用户的 404 / 409 分类在执行面（``ExecutionService.rewind``）完成。
    """


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def rewind_events(
    conn: sqlite3.Connection, aggregate_id: str, before_seq: int
) -> dict[str, int]:
    """删除 ``aggregate_id`` 中 ``seq >= before_seq`` 的事件行及其派生行（调用方已开事务）。

    返回 ``{removed_events, new_head_seq}``；``new_head_seq = before_seq - 1``。
    目标非法 → :class:`RewindTargetError`（不静默、不改任何行）。
    """
    if not isinstance(aggregate_id, str) or not aggregate_id:
        raise RewindTargetError("aggregate_id must be a non-empty string")
    if isinstance(before_seq, bool) or not isinstance(before_seq, int) or before_seq < 0:
        raise RewindTargetError("before_seq must be a non-negative integer")

    # a) 校验目标：会话存在、目标事件属于本 aggregate、越过 session.created。
    created = conn.execute(
        "SELECT seq FROM event WHERE aggregate_id = ? AND type = 'session.created'"
        " ORDER BY seq ASC LIMIT 1",
        (aggregate_id,),
    ).fetchone()
    if created is None:
        raise RewindTargetError("session.created not found for aggregate")
    created_seq = int(created["seq"])
    if before_seq <= created_seq:
        raise RewindTargetError(
            "before_seq must be greater than session.created.seq",
            # 携带诊断（ValueError 不强制使用）
        )
    target = conn.execute(
        "SELECT type FROM event WHERE aggregate_id = ? AND seq = ?",
        (aggregate_id, before_seq),
    ).fetchone()
    if target is None:
        raise RewindTargetError("no event at before_seq (out of range)")
    if str(target["type"]) != "message.user":
        raise RewindTargetError("before_seq must point to a message.user event")

    removed_row = conn.execute(
        "SELECT COUNT(*) AS n FROM event WHERE aggregate_id = ? AND seq >= ?",
        (aggregate_id, before_seq),
    ).fetchone()
    removed_events = int(removed_row["n"])
    new_head_seq = before_seq - 1

    # b) outbox：唯一键 (aggregate_id, seq)，截断区间的行必须同删，否则后续 append 撞键。
    conn.execute(
        "DELETE FROM outbox WHERE aggregate_id = ? AND seq >= ?",
        (aggregate_id, before_seq),
    )

    # c) event_run_terminal：落在截断区间内的 run 终态行同删（PK + 唯一索引否则残留）。
    conn.execute(
        "DELETE FROM event_run_terminal WHERE aggregate_id = ? AND terminal_seq >= ?",
        (aggregate_id, before_seq),
    )

    # d) event：本文件**唯一**的 ``DELETE FROM event``。
    conn.execute(
        "DELETE FROM event WHERE aggregate_id = ? AND seq >= ?",
        (aggregate_id, before_seq),
    )

    # e) event_sequence：显式回退驱动值，使后续 append 不与保留历史冲突；无剩余则删行。
    if new_head_seq >= 0:
        conn.execute(
            "UPDATE event_sequence SET seq = ?, updated_at_ms = ? WHERE aggregate_id = ?",
            (new_head_seq, _now_ms(), aggregate_id),
        )
    else:  # pragma: no cover - 由 before_seq > created_seq 保证不可达
        conn.execute("DELETE FROM event_sequence WHERE aggregate_id = ?", (aggregate_id,))

    # f) 读模型：截断区间行同删 + 按保留事件重算 rm_session + 回退 rm_watermark。
    _repair_readmodel(conn, aggregate_id, before_seq, new_head_seq)

    # g) 投影游标：删除尾部后旧游标 rowid 可能被新事件复用，精确重放相同锚点
    #    （同 rowid+event_id+seq+type+data）会命中 projector O(1) 短路漏投影；
    #    同事务归零/清锚点，迫使下次 catch_up 重新投影。冷库/未初始化读模型无该表 → 幂等跳过。
    _reset_projection_cursor(conn)

    return {"removed_events": removed_events, "new_head_seq": new_head_seq}


def _repair_readmodel(
    conn: sqlite3.Connection, aggregate_id: str, before_seq: int, new_head_seq: int
) -> None:
    """读模型与事件表在同一事务内收敛（读模型未初始化则跳过——空读模型无需清理）。"""
    if not _has_table(conn, "rm_message"):
        return
    conn.execute(
        "DELETE FROM rm_part WHERE session_id = ? AND seq >= ?",
        (aggregate_id, before_seq),
    )
    conn.execute(
        "DELETE FROM rm_message WHERE session_id = ? AND seq >= ?",
        (aggregate_id, before_seq),
    )
    if _has_table(conn, "rm_terminal"):
        conn.execute(
            "DELETE FROM rm_terminal WHERE session_id = ? AND terminal_seq >= ?",
            (aggregate_id, before_seq),
        )
        _recompute_rm_terminal(conn, aggregate_id)
    if _has_table(conn, "rm_session"):
        _recompute_rm_session(conn, aggregate_id)
    if _has_table(conn, "rm_watermark"):
        conn.execute(
            "UPDATE rm_watermark SET projected_seq = ? WHERE aggregate_id = ?",
            (new_head_seq, aggregate_id),
        )


def _reset_projection_cursor(conn: sqlite3.Connection) -> None:
    """同事务归零读面投影游标（表不存在 → 幂等跳过；列缺失容错）。"""
    if not _has_table(conn, "rm_projection_cursor"):
        return
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(rm_projection_cursor)")
    }
    assignments = ["last_rowid = 0"]
    for column in ("last_event_id", "last_seq", "last_type", "last_data_hash"):
        if column in columns:
            assignments.append(f"{column} = NULL")
    conn.execute("UPDATE rm_projection_cursor SET " + ", ".join(assignments))


def _recompute_rm_terminal(conn: sqlite3.Connection, aggregate_id: str) -> None:
    """rm_terminal 按 run 保存终态（复合键 ``(session_id, run_id)``）；撤回后按保留事件重derive。"""
    cols = {row[1] for row in conn.execute("PRAGMA table_info(rm_terminal)")}
    has_run_id = "run_id" in cols
    row = conn.execute(
        "SELECT seq, data, event_id FROM event WHERE aggregate_id = ?"
        " AND type = 'session.terminal' ORDER BY seq DESC LIMIT 1",
        (aggregate_id,),
    ).fetchone()
    if row is None:
        conn.execute("DELETE FROM rm_terminal WHERE session_id = ?", (aggregate_id,))
        return
    try:
        data = json.loads(row["data"])
    except Exception:  # noqa: BLE001 - 坏载荷：清掉旧终态行，不臆造
        conn.execute("DELETE FROM rm_terminal WHERE session_id = ?", (aggregate_id,))
        return
    reason = data.get("reason")
    if reason not in ("interrupted", "completed", "failed"):
        conn.execute("DELETE FROM rm_terminal WHERE session_id = ?", (aggregate_id,))
        return
    raw_terminal_seq = data.get("terminal_seq")
    if (isinstance(raw_terminal_seq, bool) or not isinstance(raw_terminal_seq, int)
            or raw_terminal_seq < 0):
        terminal_seq = int(row["seq"])
    else:
        terminal_seq = int(raw_terminal_seq)
    if not has_run_id:
        # legacy 单键库（尚未升级为复合键）：保持旧口径。
        conn.execute(
            "INSERT INTO rm_terminal (session_id, reason, terminal_seq, terminal_event_id,"
            " interrupt_id, final_message_id) VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(session_id) DO UPDATE SET"
            "   reason = excluded.reason, terminal_seq = excluded.terminal_seq,"
            "   terminal_event_id = excluded.terminal_event_id,"
            "   interrupt_id = excluded.interrupt_id,"
            "   final_message_id = excluded.final_message_id",
            (
                aggregate_id,
                reason,
                int(terminal_seq),
                str(row["event_id"]),
                data.get("interrupt_id"),
                data.get("final_message_id"),
            ),
        )
        return
    run_id = data.get("run_id")
    if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 0:
        run_id = 0  # legacy 终态事件缺 run_id → 按 run=0 归一
    conn.execute(
        "INSERT INTO rm_terminal (session_id, run_id, reason, terminal_seq, terminal_event_id,"
        " interrupt_id, final_message_id) VALUES (?, ?, ?, ?, ?, ?, ?)"
        " ON CONFLICT(session_id, run_id) DO UPDATE SET"
        "   reason = excluded.reason, terminal_seq = excluded.terminal_seq,"
        "   terminal_event_id = excluded.terminal_event_id,"
        "   interrupt_id = excluded.interrupt_id,"
        "   final_message_id = excluded.final_message_id",
        (
            aggregate_id,
            int(run_id),
            reason,
            int(terminal_seq),
            str(row["event_id"]),
            data.get("interrupt_id"),
            data.get("final_message_id"),
        ),
    )


def _derive_session_axes(rows: list) -> dict:
    """按保留事件（升序）线性推导 rm_session 六轴，语义对齐 projector reducer。

    - ``session.created``：仅原始未启动态（未锁存且 run_id=0）复位为 starting；
    - ``message.user``：锁存终态后出现 → 开新 run（``run_id+1``、解锁、回 starting）；
    - ``session.status``：锁存后忽略；busy/running → running（liveness 缺省 active，
      suspend_kind 仅 suspended 时）；idle → starting；
    - ``session.terminal``：首义胜 + run 维隔离（``data.run_id`` != 当前 run 的迟到终态
      不改 axes，仅历史行）；命中当前 run → 终态锁存（interrupted 缺省 resumable=1）。
    """
    terminal_reasons = ("interrupted", "completed", "failed")
    state = "idle"
    lifecycle = "starting"
    liveness = None
    suspend_kind = None
    run_id = 0
    run_start_seq = 0
    last_terminal_seq = None
    terminal_locked = 0
    terminal_resumable = None
    terminal_reason = None
    terminal_event_id = None
    for row in rows:
        etype = str(row["type"])
        data: dict = {}
        raw = row["data"]
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    data = parsed
            except Exception:  # noqa: BLE001 - 坏载荷按空 dict（不臆造）
                data = {}
        if etype == "session.created":
            if terminal_locked == 0 and run_id == 0:
                state, lifecycle = "idle", "starting"
                liveness = suspend_kind = None
                terminal_reason = terminal_resumable = None
                run_start_seq = 0
        elif etype == "message.user":
            if data.get("compaction"):
                continue  # 隐藏压缩 opener：不建消息、不触发新 run（与 projector 同源）
            if terminal_locked == 1:
                run_id += 1
                terminal_locked = 0
                lifecycle, state = "starting", "idle"
                terminal_reason = terminal_resumable = None
                liveness = suspend_kind = None
                run_start_seq = last_terminal_seq if last_terminal_seq is not None else 0
        elif etype == "session.status":
            if terminal_locked == 1:
                continue
            status = data.get("status")
            if status in ("busy", "running"):
                state, lifecycle = "busy", "running"
                lv = data.get("liveness")
                liveness = "active" if lv is None else lv
                sk = data.get("suspend_kind")
                suspend_kind = sk if liveness == "suspended" else None
            else:
                state, lifecycle = "idle", "starting"
                liveness = suspend_kind = None
        elif etype == "session.terminal":
            if terminal_locked == 1:
                continue  # 首义胜：已锁存
            reason = data.get("reason")
            if reason not in terminal_reasons:
                continue
            ev_run = data.get("run_id")
            if isinstance(ev_run, bool) or not isinstance(ev_run, int) or ev_run < 0:
                ev_run = 0
            if ev_run != run_id:
                continue  # run 维隔离：旧/未来 run 迟到终态不改 axes
            state, terminal_reason, lifecycle = "terminal", reason, reason
            terminal_locked = 1
            terminal_event_id = str(row["event_id"])
            raw_terminal_seq = data.get("terminal_seq")
            if (isinstance(raw_terminal_seq, bool) or not isinstance(raw_terminal_seq, int)
                    or raw_terminal_seq < 0):
                last_terminal_seq = int(row["seq"])
            else:
                last_terminal_seq = int(raw_terminal_seq)
            if reason == "interrupted":
                explicit = data.get("resumable")
                # canonical 新事件必须显式 bool；legacy 缺省/None → NULL（不可判定，不臆测）。
                if isinstance(explicit, bool):
                    terminal_resumable = 1 if explicit else 0
                else:
                    terminal_resumable = None
            else:
                terminal_resumable = None
            liveness = suspend_kind = None
    return {
        "state": state,
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "run_id": run_id,
        "run_start_seq": run_start_seq,
        "terminal_locked": terminal_locked,
        "terminal_resumable": terminal_resumable,
        "terminal_reason": terminal_reason,
        "terminal_event_id": terminal_event_id,
    }


def _recompute_rm_session(conn: sqlite3.Connection, aggregate_id: str) -> None:
    """按**保留事件**（``seq < before_seq``，此时已删截断区间）重算 rm_session。

    不删 rm_session 整行：删行后 ``_require_session`` 会让后续投影抛
    ``PROJECTION_ORPHAN_EVENT``（毒化 catch_up）。改为就地重算，保持读模型可继续投影。
    四轴（``lifecycle/liveness/suspend_kind/run_id/terminal_locked/terminal_resumable``）
    与 ``state``/``terminal_reason`` 同源于同一保留事件重放（语义对齐 reducer），
    保证 rewind 后 state 与六轴自洽。
    """
    rows = conn.execute(
        "SELECT seq, type, data, event_id, appended_at_ms FROM event"
        " WHERE aggregate_id = ? ORDER BY seq ASC",
        (aggregate_id,),
    ).fetchall()
    if not rows:
        return
    last = rows[-1]
    terminals = [row for row in rows if str(row["type"]) == "session.terminal"]
    version = sum(1 for row in rows if str(row["type"]) == "message.user") + len(terminals)
    axes = _derive_session_axes(rows)
    session_cols = {r[1] for r in conn.execute("PRAGMA table_info(rm_session)")}
    has_axes = "lifecycle" in session_cols
    has_run_start_seq = "run_start_seq" in session_cols
    if has_axes:
        if has_run_start_seq:
            cursor = conn.execute(
                "UPDATE rm_session SET state = ?, version = ?, seq = ?, updated_at_ms = ?,"
                " terminal_reason = ?, terminal_event_id = ?, lifecycle = ?, liveness = ?,"
                " suspend_kind = ?, run_id = ?, run_start_seq = ?, terminal_locked = ?,"
                " terminal_resumable = ? WHERE session_id = ?",
                (
                    axes["state"],
                    int(version),
                    int(last["seq"]),
                    int(last["appended_at_ms"]),
                    axes["terminal_reason"],
                    axes["terminal_event_id"],
                    axes["lifecycle"],
                    axes["liveness"],
                    axes["suspend_kind"],
                    int(axes["run_id"]),
                    int(axes["run_start_seq"]),
                    int(axes["terminal_locked"]),
                    axes["terminal_resumable"],
                    aggregate_id,
                ),
            )
        else:
            cursor = conn.execute(
                "UPDATE rm_session SET state = ?, version = ?, seq = ?, updated_at_ms = ?,"
                " terminal_reason = ?, terminal_event_id = ?, lifecycle = ?, liveness = ?,"
                " suspend_kind = ?, run_id = ?, terminal_locked = ?, terminal_resumable = ?"
                " WHERE session_id = ?",
                (
                    axes["state"],
                    int(version),
                    int(last["seq"]),
                    int(last["appended_at_ms"]),
                    axes["terminal_reason"],
                    axes["terminal_event_id"],
                    axes["lifecycle"],
                    axes["liveness"],
                    axes["suspend_kind"],
                    int(axes["run_id"]),
                    int(axes["terminal_locked"]),
                    axes["terminal_resumable"],
                    aggregate_id,
                ),
            )
    else:  # legacy 未升级 schema：仅重算旧列（向后兼容）
        cursor = conn.execute(
            "UPDATE rm_session SET state = ?, version = ?, seq = ?, updated_at_ms = ?,"
            " terminal_reason = ?, terminal_event_id = ? WHERE session_id = ?",
            (
                axes["state"],
                int(version),
                int(last["seq"]),
                int(last["appended_at_ms"]),
                axes["terminal_reason"],
                axes["terminal_event_id"],
                aggregate_id,
            ),
        )
    if cursor.rowcount == 0:
        # 读模型曾初始化但 rm_session 行缺失（异常态）：按保留的出生事实补一行，避免孤儿毒化。
        created = next(
            (row for row in rows if str(row["type"]) == "session.created"), None)
        if created is not None:
            agent = None
            try:
                agent = json.loads(created["data"]).get("agent")
            except Exception:  # noqa: BLE001
                agent = None
            if has_axes:
                if has_run_start_seq:
                    conn.execute(
                        "INSERT INTO rm_session (session_id, state, version, seq, agent,"
                        " created_at_ms, updated_at_ms, terminal_reason, terminal_event_id,"
                        " lifecycle, liveness, suspend_kind, run_id, run_start_seq,"
                        " terminal_locked, terminal_resumable)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            aggregate_id,
                            axes["state"],
                            int(version),
                            int(last["seq"]),
                            agent,
                            int(created["appended_at_ms"]),
                            int(last["appended_at_ms"]),
                            axes["terminal_reason"],
                            axes["terminal_event_id"],
                            axes["lifecycle"],
                            axes["liveness"],
                            axes["suspend_kind"],
                            int(axes["run_id"]),
                            int(axes["run_start_seq"]),
                            int(axes["terminal_locked"]),
                            axes["terminal_resumable"],
                        ),
                    )
                else:
                    conn.execute(
                        "INSERT INTO rm_session (session_id, state, version, seq, agent,"
                        " created_at_ms, updated_at_ms, terminal_reason, terminal_event_id,"
                        " lifecycle, liveness, suspend_kind, run_id, terminal_locked,"
                        " terminal_resumable) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            aggregate_id,
                            axes["state"],
                            int(version),
                            int(last["seq"]),
                            agent,
                            int(created["appended_at_ms"]),
                            int(last["appended_at_ms"]),
                            axes["terminal_reason"],
                            axes["terminal_event_id"],
                            axes["lifecycle"],
                            axes["liveness"],
                            axes["suspend_kind"],
                            int(axes["run_id"]),
                            int(axes["terminal_locked"]),
                            axes["terminal_resumable"],
                        ),
                    )
            else:
                conn.execute(
                    "INSERT INTO rm_session (session_id, state, version, seq, agent,"
                    " created_at_ms, updated_at_ms, terminal_reason, terminal_event_id)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        aggregate_id,
                        axes["state"],
                        int(version),
                        int(last["seq"]),
                        agent,
                        int(created["appended_at_ms"]),
                        int(last["appended_at_ms"]),
                        axes["terminal_reason"],
                        axes["terminal_event_id"],
                    ),
                )


def _now_ms() -> int:
    import time

    return int(time.time() * 1000)
