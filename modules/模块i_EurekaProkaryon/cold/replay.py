"""cold.replay · 冷面重放与「由冷面重建读模型」。

* **重放**：从 outbox（只读源）按 ``rowid`` 升序重新 ingest 到 ``cold.db``，可按
  ``from_seq`` 从任意 per-aggregate ``seq`` 起（``seq >= from_seq``）。重放**不改游标**、
  **不删除**任何行；重复重放 = 幂等（``duplicate`` 计数，账本快照不变）。
* **读模型重建**：把冷面适配成 ``EventReadPort``（:class:`~cold.store.ColdReadPort`），
  交给组 C 的 ``ReadModelProjector`` 重建到**独立的 rm DB**；与在线（热面）投影逐字段比较
  由 ``reconcile.reconcile`` 完成（本模块只产快照，不改 ``readmodel/**``）。
"""

from __future__ import annotations

import os
from typing import Any, Mapping, Optional

from .store import ColdReadPort, ColdStore, ColdStoreError

__all__ = [
    "ColdReplayer",
    "rebuild_readmodel_from_cold",
    "rebuild_readmodel_from_hot",
]

REPLAY_BATCH_SIZE = 500
REPLAY_MAX_ROWS = 1_000_000


class ColdReplayer:
    """从 outbox 只读源重放到冷面（按 ``from_seq`` 过滤；幂等、无删改）。"""

    def __init__(
        self,
        cold: Any,
        source: Any,
        *,
        include_unpublished: bool = False,
        batch_size: int = REPLAY_BATCH_SIZE,
    ) -> None:
        self._owns_cold = isinstance(cold, (str, os.PathLike))
        self.cold: ColdStore = ColdStore(str(cold)) if self._owns_cold else cold
        self.source = source
        self.include_unpublished = bool(include_unpublished)
        self.batch_size = int(batch_size)

    def close(self) -> None:
        if self._owns_cold:
            self.cold.close()

    def __enter__(self) -> "ColdReplayer":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def replay_from_seq(self, from_seq: int = 0, *, max_rows: int = REPLAY_MAX_ROWS) -> dict[str, Any]:
        """从任意 ``seq`` 起重放（``seq >= from_seq``）；返回计数，**不移动 consumer 游标**。"""
        if not isinstance(from_seq, int) or isinstance(from_seq, bool) or from_seq < 0:
            raise ColdStoreError("COLD_BAD_EVENT", "from_seq must be an integer >= 0")
        scanned = 0
        ingested = 0
        duplicates = 0
        skipped = 0
        skipped_unpublished = 0
        skipped_terminal_conflict = 0
        cursor = 0
        for _ in range(max(1, max_rows // self.batch_size + 1)):
            rows = self.source.read_rows(cursor, self.batch_size)
            if not rows:
                break
            for row in rows:
                scanned += 1
                cursor = int(row["rowid"])
                if scanned > max_rows:
                    raise ColdStoreError(
                        "COLD_BAD_EVENT",
                        "replay exceeds safety bound",
                        {"rows": scanned, "bound": max_rows},
                    )
                if row["status"] != "published" and not self.include_unpublished:
                    skipped_unpublished += 1
                    continue
                envelope = row["payload"]
                if int(envelope.get("seq", -1)) < from_seq:
                    skipped += 1
                    continue
                result = self.cold.ingest(row)
                if result == "inserted":
                    ingested += 1
                elif result == "skipped_terminal_conflict":
                    skipped_terminal_conflict += 1
                else:
                    duplicates += 1
            if len(rows) < self.batch_size:
                break
        return {
            "from_seq": int(from_seq),
            "scanned": scanned,
            "ingested": ingested,
            "duplicates": duplicates,
            "skipped_terminal_conflict": skipped_terminal_conflict,
            "skipped_below_from_seq": skipped,
            "skipped_unpublished": skipped_unpublished,
            "cold_events": self.cold.count_events(),
        }

    def replay_all(self, *, max_rows: int = REPLAY_MAX_ROWS) -> dict[str, Any]:
        return self.replay_from_seq(0, max_rows=max_rows)


def rebuild_readmodel_from_cold(
    cold: Any,
    rm_db_path: str,
    *,
    rebuild_log_path: Optional[str] = None,
) -> dict[str, Any]:
    """由**冷面**重建 ``rm_*`` 到独立 DB；返回重建记录 + 逐字段快照。"""
    from ..readmodel.projector import ReadModelProjector

    owns = isinstance(cold, (str, os.PathLike))
    cold_store: ColdStore = ColdStore(str(cold)) if owns else cold
    projector = None
    try:
        projector = ReadModelProjector(
            rm_db_path,
            event_source=ColdReadPort(cold_store),
            rebuild_log_path=rebuild_log_path,
        )
        # 先增量投影到「在线态」，再整表重建：equal == (重建前后哈希一致)
        projector.catch_up()
        record = projector.rebuild_all()
        return {
            "record": record,
            "snapshot": projector.snapshot(),
            "rebuild_hash": projector.rebuild_hash(),
            "events": cold_store.count_events(),
        }
    finally:
        if projector is not None:
            projector.close()
        if owns:
            cold_store.close()


def rebuild_readmodel_from_hot(
    hot_db_path: str,
    rm_db_path: str,
    *,
    rebuild_log_path: Optional[str] = None,
) -> dict[str, Any]:
    """由**热面**重建 ``rm_*`` 到独立 DB（在线投影的对照臂）。"""
    from ..readmodel.projector import LedgerReadConnection, ReadModelProjector

    source = LedgerReadConnection(hot_db_path)
    projector = None
    try:
        projector = ReadModelProjector(
            rm_db_path,
            event_source=source,
            rebuild_log_path=rebuild_log_path,
        )
        projector.catch_up()
        record = projector.rebuild_all()
        return {
            "record": record,
            "snapshot": projector.snapshot(),
            "rebuild_hash": projector.rebuild_hash(),
        }
    finally:
        if projector is not None:
            projector.close()  # 会 close 注入的 LedgerReadConnection
        else:
            source.close()


def snapshot_diff(
    left: Mapping[str, list[dict[str, Any]]],
    right: Mapping[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """逐表逐主键比较两份 ``rm_*`` 快照（供对账/测试复用）。"""
    mismatches: list[dict[str, Any]] = []
    for table in sorted(set(left) | set(right)):
        left_rows = {_pk(table, row): row for row in left.get(table, [])}
        right_rows = {_pk(table, row): row for row in right.get(table, [])}
        missing = sorted(set(left_rows) - set(right_rows))
        extra = sorted(set(right_rows) - set(left_rows))
        field_mismatch = []
        for key in sorted(set(left_rows) & set(right_rows)):
            diff_fields = sorted(
                name
                for name in set(left_rows[key]) | set(right_rows[key])
                if left_rows[key].get(name) != right_rows[key].get(name)
            )
            if diff_fields:
                field_mismatch.append({"pk": key, "fields": diff_fields})
        if missing or extra or field_mismatch:
            mismatches.append(
                {
                    "table": table,
                    "missing_in_right": missing,
                    "extra_in_right": extra,
                    "field_mismatch": field_mismatch,
                }
            )
    return mismatches


def _pk(table: str, row: Mapping[str, Any]) -> str:
    # rm_terminal 复合键 (session_id, run_id)：多 run 不得折叠为同一键（否则 snapshot_diff 漏行）。
    if table == "rm_terminal" and "session_id" in row:
        return f'{row["session_id"]}:{row.get("run_id", 0)}'
    for key in ("session_id", "message_id", "part_id", "aggregate_id"):
        if key in row:
            return str(row[key])
    return repr(sorted(row.items()))
