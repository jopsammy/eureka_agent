"""event.purge · 整会话**物理硬删**（受控第二删除落点）的单事务实现。

背景（人类 2026-12-14 裁决，见
``.trae/specs/session-hard-delete/`` 与
``.trae/documents/20261214_模块i_会话物理硬删.md``）::

    点删除 = 物理硬删、彻底不可逆；父会话有子会话 → 级联删除全部子会话。

边界（承重）：

* **受控第二落点**：本文件与 :mod:`event.rewind` 是 ``模块i_EurekaProkaryon`` 中仅有的
  两个允许出现 ``DELETE FROM event`` 的位置；两者都**不是通用删除能力**——
  ``rewind`` 只承载「撤回某条 user 消息及其后全部」，本文件只承载「整会话物理抹除」。
* **单事务**：本模块只执行 SQL，不开事务；由 :meth:`event.store.EventStore.purge_session`
  在一个 ``BEGIN IMMEDIATE`` 内调用；任何一步失败由调用方整体回滚（无半删）。
* **精确匹配**：一律按 ``aggregate_id`` / ``session_id`` 精确删除，禁止前缀 / 模糊匹配。
* **表存在才删**：``rm_*`` 读模型表在未初始化读模型的库中可能不存在，逐表 ``sqlite_master``
  探测后再删，不留「表不存在」硬失败。

删除顺序（与 spec §三-A 逐项一致）：记录 ``removed_events`` → ``outbox`` →
``event_run_terminal`` → ``event`` → ``event_sequence`` → ``aep_lease`` → ``rm_part`` /
``rm_message`` / ``rm_terminal`` / ``rm_terminal_quarantine``（存在才删）→ ``rm_session`` →
``rm_watermark``。
"""

from __future__ import annotations

import sqlite3
from typing import Any

__all__ = ["purge_session", "PurgeTargetError"]


class PurgeTargetError(ValueError):
    """物理删除目标非法（空 id 等）。由 :meth:`EventStore.purge_session` 转成契约错误。"""


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def purge_session(conn: sqlite3.Connection, aggregate_id: str) -> dict[str, int]:
    """删除 ``aggregate_id`` 的**全部**热真相事件与派生行（调用方已开事务）。

    返回 ``{"removed_events": int}``；``aggregate_id`` 非法 → :class:`PurgeTargetError`。
    目标不存在（0 行）→ ``removed_events = 0``（幂等，不报错）。
    """
    if not isinstance(aggregate_id, str) or not aggregate_id:
        raise PurgeTargetError("aggregate_id must be a non-empty string")

    # 1) 删除前记录被删事件数（幂等度量：第二次 purge 应为 0）。
    removed_row = conn.execute(
        "SELECT COUNT(*) AS n FROM event WHERE aggregate_id = ?", (aggregate_id,)
    ).fetchone()
    removed_events = int(removed_row["n"])

    # 2) outbox：唯一键 (aggregate_id, seq)，整会话行同删。
    conn.execute("DELETE FROM outbox WHERE aggregate_id = ?", (aggregate_id,))

    # 3) event_run_terminal：run 级终态行（PK + 唯一索引）整会话同删。
    conn.execute(
        "DELETE FROM event_run_terminal WHERE aggregate_id = ?", (aggregate_id,)
    )

    # 4) event：本文件是**受控第二落点**，整会话物理抹除（唯一 SQL 在此）。
    conn.execute("DELETE FROM event WHERE aggregate_id = ?", (aggregate_id,))

    # 5) event_sequence：驱动 seq 的聚合游标行同删。
    conn.execute("DELETE FROM event_sequence WHERE aggregate_id = ?", (aggregate_id,))

    # 6) aep_lease：租约行按 session_id 精确删除（无 active 租约由调用方 busy 门保证）。
    conn.execute("DELETE FROM aep_lease WHERE session_id = ?", (aggregate_id,))

    # 7) 读模型派生行（表存在才删；未初始化读模型的库无这些表）。
    for table in ("rm_part", "rm_message", "rm_terminal", "rm_terminal_quarantine"):
        if _has_table(conn, table):
            conn.execute(f"DELETE FROM {table} WHERE session_id = ?", (aggregate_id,))
    if _has_table(conn, "rm_session"):
        conn.execute("DELETE FROM rm_session WHERE session_id = ?", (aggregate_id,))
    if _has_table(conn, "rm_watermark"):
        conn.execute("DELETE FROM rm_watermark WHERE aggregate_id = ?", (aggregate_id,))

    return {"removed_events": removed_events}
