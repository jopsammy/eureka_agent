"""event · A0-HOT 真相热面（append-only 事件账本 + 写通道网关）。

对外入口：

* :class:`~event.store.EventStore` — 单写者 SQLite append-only 账本
* :class:`~event.store.EventStoreError` — 契约错误码（``EUREKA_*``）
* :class:`~event.lease.LeaseStore` — ``aep_lease`` 权威（同库同连接，fencing 单调）
* :class:`~event.gateway.WriteGateway` — ``/internal/*`` 写通道网关（127.0.0.1 + token）
* :class:`~event.port.EventWritePort` — 下游协议；``LocalEventStorePort`` / ``HttpEventWritePort``
* :class:`~event.outbox.OutboxPublisher` — 事务性 outbox 发布器（FULL-BUILD 组 B）
"""

from .gateway import WriteGateway
from .lease import LeaseStore
from .outbox import (
    OUTBOX_COLUMNS,
    OUTBOX_STATUSES,
    OUTBOX_TABLE,
    OutboxPublisher,
    PublisherCrash,
    new_outbox_id,
)
from .port import (
    APPEND_PATH,
    AUTH_HEADER,
    LEASE_ACQUIRE_PATH,
    LEASE_RELEASE_PATH,
    LEASE_RENEW_PATH,
    TERMINAL_PATH,
    AppendResult,
    EventWritePort,
    HttpEventWritePort,
    LeaseResult,
    LocalEventStorePort,
    open_write_channel_port,
)
from .store import (
    ERROR_CODES,
    FORBIDDEN_API_NAMES,
    TERMINAL_TYPE,
    EventStore,
    EventStoreError,
    new_event_id,
)

__all__ = [
    "OUTBOX_COLUMNS",
    "OUTBOX_STATUSES",
    "OUTBOX_TABLE",
    "OutboxPublisher",
    "PublisherCrash",
    "new_outbox_id",
    "AUTH_HEADER",
    "APPEND_PATH",
    "TERMINAL_PATH",
    "LEASE_ACQUIRE_PATH",
    "LEASE_RENEW_PATH",
    "LEASE_RELEASE_PATH",
    "AppendResult",
    "LeaseResult",
    "EventWritePort",
    "LocalEventStorePort",
    "HttpEventWritePort",
    "open_write_channel_port",
    "WriteGateway",
    "LeaseStore",
    "EventStore",
    "EventStoreError",
    "ERROR_CODES",
    "FORBIDDEN_API_NAMES",
    "TERMINAL_TYPE",
    "new_event_id",
]
