"""readmodel · A0-READ 读模型（派生投影，**非权威**、只读、可整表重建）。

唯一依据：``contracts/readmodel_contract@0.md``（§二 表结构 / §三 投影规则 / §四 重建协议 /
§五 读接口 / §六 禁止清单）。

本包只写 ``rm_*`` 表；对真相面（``event`` / ``event_sequence`` / ``aep_lease``）只有 ``SELECT``，
且该读连接恒 ``PRAGMA query_only = ON``。读模型不得作为裁决/闭合依据（I-5）。
"""

from .projector import (
    DEFAULT_REBUILD_LOG_NAME,
    REBUILD_SOURCES,
    RM_TABLES,
    EventReadPort,
    LedgerReadConnection,
    ProjectionError,
    ReadModelProjector,
    StoreReadAdapter,
)
from .query import ReadModelNotReady, ReadModelQuery
from .readonly import (
    READONLY_CODE,
    ReadOnlyConnection,
    ReadOnlyViolation,
    is_write_sql,
    open_readonly,
    wrap_readonly,
)

__all__ = [
    "DEFAULT_REBUILD_LOG_NAME",
    "REBUILD_SOURCES",
    "RM_TABLES",
    "EventReadPort",
    "LedgerReadConnection",
    "ProjectionError",
    "ReadModelProjector",
    "StoreReadAdapter",
    "ReadModelNotReady",
    "ReadModelQuery",
    "READONLY_CODE",
    "ReadOnlyConnection",
    "ReadOnlyViolation",
    "is_write_sql",
    "open_readonly",
    "wrap_readonly",
]
