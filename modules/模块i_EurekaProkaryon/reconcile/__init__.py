"""reconcile · A0-COLD 对账面（FULL-BUILD 组 B：三方对账 + 读模型逐字段对账）。

* :func:`~reconcile.reconcile.reconcile` — 热面 / outbox / 冷面三方对账（机判 JSON）
* :func:`~reconcile.reconcile.snapshot_diff` — 两份 ``rm_*`` 快照逐字段比较

历史 `N/A` 声明原件保留于 ``COLD_NA_DECLARATION.md``（状态已标记为 ``IMPLEMENTED``，
原文未删改）；`cold_na_check.py` 在实现态校验 ``IMPLEMENTED`` + 零执行路径依赖。
"""

from .reconcile import (
    READMODEL_PRIMARY_KEYS,
    READMODEL_TABLES,
    ReconcileError,
    reconcile,
    snapshot_diff,
)

__all__ = [
    "READMODEL_PRIMARY_KEYS",
    "READMODEL_TABLES",
    "ReconcileError",
    "reconcile",
    "snapshot_diff",
]
