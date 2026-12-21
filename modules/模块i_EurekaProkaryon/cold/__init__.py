"""cold · A0-COLD 真相冷面（FULL-BUILD 组 B 落地；异步旁路 / 只读副本 / 可并行 / 可重放）。

对外入口：

* :class:`~cold.store.ColdStore` — ``cold.db`` append-only 副本（写面只 INSERT；无删改入口）
* :class:`~cold.store.ColdQuery` — 只读连接（``PRAGMA query_only = ON`` 运行期校验）
* :class:`~cold.store.ColdReadPort` — 把冷面适配成读模型的 ``EventReadPort``（重建用）
* :class:`~cold.consumer.ColdConsumer` — 按 aggregate 分片消费 outbox（断点游标）
* :class:`~cold.consumer.OutboxReadSource` — outbox 只读源（``mode=ro`` + ``query_only``）
* :class:`~cold.replay.ColdReplayer` — 从任意 ``seq`` 起重放（幂等）
* :func:`~cold.replay.rebuild_readmodel_from_cold` — 由冷面重建 ``rm_*``（逐字段对账用）
* :class:`~cold.service.ColdPlaneService` — **生产接线**：核进程内后台线程，把 outbox
  推进并消费到 ``<truth_db_dir>/cold.db``（默认 ON；``EUREKA_COLD_CONSUMER=0`` 关闭）

**接线边界（2026-11-23 人类裁决：冷面必须端到端落地）**：

* ``session/server.py`` 是**唯一被授权的核入口接线点**（``_start_cold_plane``），
  与核同生命周期拉起 / 停止冷面旁路；
* ``aep/**``（执行分片）与 ``event/store.py``（append-only 热面账本）**不依赖**冷面；
* 冷面**关闭**时热面写路径行为不变（``cold/test_cold.py`` 有静态扫描 + 运行期对照）。
"""

from .archive import (
    ColdArchive,
    archive_dir,
    archive_total_bytes,
    list_archives,
    open_archive,
    quota_status,
)
from .consumer import ColdConsumer, ColdIngestSink, OutboxReadSource, shard_for
from .replay import ColdReplayer, rebuild_readmodel_from_cold, rebuild_readmodel_from_hot
from .rotate import (
    DEFAULT_COLD_ARCHIVE_MAX_BYTES,
    DEFAULT_COLD_DB_MAX_BYTES,
    ENV_COLD_ARCHIVE_MAX_BYTES,
    ENV_COLD_DB_MAX_BYTES,
    cold_archive_max_bytes,
    cold_db_max_bytes,
    cold_db_size_bytes,
    maybe_rotate_cold_db,
    rotate_cold_db,
)
from .store import (
    COLD_STATUS_IMPLEMENTED,
    COLD_TABLES,
    ColdQuery,
    ColdReadPort,
    ColdStore,
    ColdStoreError,
)

__all__ = [
    "COLD_STATUS_IMPLEMENTED",
    "COLD_TABLES",
    "ColdArchive",
    "ColdConsumer",
    "ColdIngestSink",
    "ColdQuery",
    "ColdReadPort",
    "ColdReplayer",
    "ColdStore",
    "ColdStoreError",
    "DEFAULT_COLD_ARCHIVE_MAX_BYTES",
    "DEFAULT_COLD_DB_MAX_BYTES",
    "ENV_COLD_ARCHIVE_MAX_BYTES",
    "ENV_COLD_DB_MAX_BYTES",
    "OutboxReadSource",
    "archive_dir",
    "archive_total_bytes",
    "cold_archive_max_bytes",
    "cold_db_max_bytes",
    "cold_db_size_bytes",
    "list_archives",
    "maybe_rotate_cold_db",
    "open_archive",
    "quota_status",
    "rebuild_readmodel_from_cold",
    "rebuild_readmodel_from_hot",
    "rotate_cold_db",
    "shard_for",
]
