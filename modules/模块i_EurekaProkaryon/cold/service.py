"""cold.service · 冷面生产旁路服务（核进程生命周期内后台消费 outbox → ``cold.db``）。

**接线定位**：本模块是「冷面从仅在测试里被调用」变成「生产链路真的在跑」的唯一入口。
由 :mod:`session.server`（核进程入口）在启动时拉起一个后台线程，把热面事务性 ``outbox``
（生产默认 100% ``pending``）推进并消费到同目录 ``cold.db``。

**设计要点（产品级）**：

* **同生命周期**：``start()`` 起 daemon 线程；``stop()`` 置停止位 + 可中断等待 + join；
  核退出时由 ``session.server.main`` 的 ``finally`` 调用，先于 gateway 关闭。
* **不阻塞热路径**：独立后台线程 + **独立 outbox 写连接**（不借用 ``EventStore`` 的
  写连接 / RLock）；每轮 ``publish_once`` / ``consume_once`` **有界批**（默认 500 行），
  轮间让出。实测：共用 store 写锁会让 append 开销 +86%（Python RLock 串行化每次
  outbox UPDATE）；独立连接仅 +2.3%（SQLite WAL + ``busy_timeout`` 原生并发）。
* **崩溃安全**：消费游标存 ``cold_cursor``；重启后从游标续。ingest 幂等
  （``event_id`` 去重，重复投递 → ``duplicate``），游标落后只会重放不丢。
* **有界**：单轮最多 ``batch_size`` 行；空闲时按 ``poll_ms`` 睡眠；异常按指数退避，
  不静默（``errors`` / ``last_error`` / ``blocked_on`` 落 ``stats`` 与结构化日志）。
* **默认 ON**：``EUREKA_COLD_CONSUMER=0`` 关闭（回滚口）；关闭时不构造任何冷面对象，
  热面保持与现状逐字节一致（``outbox`` 仍全 ``pending``、不产生 ``cold.db``）。

**只读/写边界**：冷面侧对热面只做两类写：①推进 ``outbox.status``（投递元数据，
与 ``OutboxPublisher`` 契约一致）；②读 ``outbox`` 走 ``mode=ro`` + ``query_only``。
账本表 ``event`` / ``event_sequence`` 从不触碰（append-only 契约不变）。
"""

from __future__ import annotations

import os
import threading
import time
from typing import Any, Mapping, Optional

from ..event.outbox import OutboxPublisher
from .archive import archive_total_bytes, quota_status
from .consumer import ColdConsumer, OutboxReadSource
from .rotate import (
    cold_archive_max_bytes,
    cold_db_max_bytes,
    cold_db_size_bytes,
    rotate_cold_db,
)
from .store import ColdStore

__all__ = [
    "COLD_DB_FILENAME",
    "DEFAULT_BATCH_SIZE",
    "DEFAULT_LOG_INTERVAL_S",
    "DEFAULT_POLL_MS",
    "ENV_COLD_CONSUMER",
    "ColdPlaneService",
    "cold_consumer_enabled",
    "cold_db_path",
]

#: 开关 env：缺省 = ON；``0`` / ``false`` / ``off`` = 关闭（回滚口）。
ENV_COLD_CONSUMER = "EUREKA_COLD_CONSUMER"

#: cold.db 落点：与 truth DB **同目录**（随实例/arm 隔离）。
COLD_DB_FILENAME = "cold.db"

DEFAULT_CONSUMER_ID = "cold-main"
DEFAULT_BATCH_SIZE = 500
DEFAULT_POLL_MS = 150.0
DEFAULT_BUSY_TIMEOUT_MS = 2000
DEFAULT_LOG_INTERVAL_S = 10.0
DEFAULT_ERROR_BACKOFF_MS = 200.0
DEFAULT_MAX_ERROR_BACKOFF_MS = 5000.0
DEFAULT_ROTATION_RETRY_S = 60.0

_OFF_VALUES = frozenset({"0", "false", "no", "off", "disabled", ""})


def cold_consumer_enabled(environ: Optional[Mapping[str, str]] = None) -> bool:
    """开关判定：缺省 ON；显式 ``0``/``false``/``no``/``off``/空串 = 关闭。"""
    env = os.environ if environ is None else environ
    raw = env.get(ENV_COLD_CONSUMER)
    if raw is None:
        return True
    return str(raw).strip().lower() not in _OFF_VALUES


def cold_db_path(truth_db_path: str) -> str:
    """``<truth_db_dir>/cold.db``（绝对化；与 truth DB 同目录）。"""
    truth = os.path.abspath(os.fspath(truth_db_path))
    return os.path.join(os.path.dirname(truth) or ".", COLD_DB_FILENAME)


class ColdPlaneService:
    """冷面后台旁路（publish → consume，断点游标 + 有界批 + 退避 + 结构化日志）。

    参数
    ----
    truth_db_path
        真相热面 DB 路径（``EventStore.db_path`` / ``--db`` / ``EUREKA_TRUTH_DB``）。
    batch_size
        单轮 publish / consume 的行上限（默认 500）。
    poll_ms
        空闲轮询间隔（毫秒）。
    consumer_id
        ``cold_cursor`` 的 consumer 标识（默认 ``cold-main``）。

    **连接归属（性能关键）**：``OutboxPublisher`` 使用**自己的写连接**（``db_path``
    形态），不借用 ``EventStore._same_writer()`` 的连接 / RLock——共享锁会让每次 outbox
    ``UPDATE`` 串行阻塞 append（实测 +86%）；独立连接走 SQLite WAL + ``busy_timeout``，
    实测仅 +2.3%。账本表仍只由 gateway 写，本服务的写仅限 ``outbox.status``（投递元数据）。
    """

    def __init__(
        self,
        truth_db_path: str,
        *,
        batch_size: int = DEFAULT_BATCH_SIZE,
        poll_ms: float = DEFAULT_POLL_MS,
        consumer_id: str = DEFAULT_CONSUMER_ID,
        busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
        log_interval_s: float = DEFAULT_LOG_INTERVAL_S,
        error_backoff_ms: float = DEFAULT_ERROR_BACKOFF_MS,
        max_error_backoff_ms: float = DEFAULT_MAX_ERROR_BACKOFF_MS,
        cold_max_bytes: Optional[int] = None,
        archive_max_bytes: Optional[int] = None,
    ) -> None:
        if not truth_db_path:
            raise ValueError("truth_db_path is required")
        if not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError("batch_size must be an integer >= 1")
        if poll_ms < 0:
            raise ValueError("poll_ms must be >= 0")
        self.truth_db_path = os.path.abspath(os.fspath(truth_db_path))
        self.cold_db_path = cold_db_path(self.truth_db_path)
        self.batch_size = int(batch_size)
        self.poll_ms = float(poll_ms)
        self.consumer_id = consumer_id
        self._busy_timeout_ms = int(busy_timeout_ms)
        self._log_interval_s = float(log_interval_s)
        self._error_backoff_ms = float(error_backoff_ms)
        self._max_error_backoff_ms = float(max_error_backoff_ms)
        self._cold_max_bytes = (
            int(cold_max_bytes) if cold_max_bytes is not None else cold_db_max_bytes()
        )
        self._archive_max_bytes = (
            int(archive_max_bytes)
            if archive_max_bytes is not None
            else cold_archive_max_bytes()
        )

        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        # 整会话物理硬删与切库互斥（人类裁决 2026-12-14：冷面 purge 不可与 rotate 并发）。
        # RLock：允许同一线程内重入，避免 _rotate_now / purge_session 嵌套自锁。
        self._purge_lock = threading.RLock()
        self._next_rotation_attempt = 0.0
        self._cold: Optional[ColdStore] = None
        self._source: Optional[OutboxReadSource] = None
        self._publisher: Optional[OutboxPublisher] = None
        self._consumer: Optional[ColdConsumer] = None
        self._started_monotonic: Optional[float] = None

        self.stats: dict[str, Any] = {
            "published": 0,
            "ingested": 0,
            "duplicates": 0,
            "terminal_conflicts": 0,
            "scanned": 0,
            "rounds": 0,
            "errors": 0,
            "cursor": 0,
            "blocked_on": None,
            "last_error": None,
            "last_round_ms": 0.0,
            "rotations": 0,
            "last_archive": None,
            "archive_total_bytes": 0,
            "rotation_error": None,
        }

    # -- 生命周期 ----------------------------------------------------------

    def start(self) -> "ColdPlaneService":
        if self._thread is not None:
            return self
        if not os.path.exists(self.truth_db_path):
            raise FileNotFoundError(f"truth db not found: {self.truth_db_path}")
        try:
            self._cold = ColdStore(self.cold_db_path, busy_timeout_ms=self._busy_timeout_ms)
            self._source = OutboxReadSource(
                db_path=self.truth_db_path, busy_timeout_ms=self._busy_timeout_ms
            )
            self._publisher = OutboxPublisher(
                self.truth_db_path, batch_size=self.batch_size, label="cold-outbox"
            )
            self._consumer = ColdConsumer(
                self._cold,
                self._source,
                consumer_id=self.consumer_id,
                batch_size=self.batch_size,
            )
        except BaseException:
            self._close_resources()
            raise

        self.stats["cursor"] = self._cold.get_cursor(self.consumer_id)
        self._check_archive_quota("start")
        self._started_monotonic = time.monotonic()
        self._emit(
            "start",
            truth_db=self.truth_db_path,
            cold_db=self.cold_db_path,
            consumer=self.consumer_id,
            batch=self.batch_size,
            poll_ms=self.poll_ms,
            writer="dedicated",
        )
        self._thread = threading.Thread(
            target=self._run, name="eureka-cold-plane", daemon=True
        )
        self._thread.start()
        return self

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        alive = False
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)
            alive = thread.is_alive()
        if alive:
            # 线程仍在写：不关闭其连接（避免并发关闭导致损坏）；daemon 随进程退出回收。
            self._emit("stop-degraded", reason="worker still running after join timeout")
            return
        # 关闭连接与 purge/rotate 互斥（先 join 释放线程，再取锁关闭，避免持锁无限 join）。
        with self._purge_lock:
            self._close_resources()
        self._emit(
            "stop",
            published=self.stats["published"],
            ingested=self.stats["ingested"],
            duplicates=self.stats["duplicates"],
            terminal_conflicts=self.stats["terminal_conflicts"],
            errors=self.stats["errors"],
            cursor=self.stats["cursor"],
        )

    def _close_resources(self) -> None:
        for resource in (self._publisher, self._source, self._cold):
            if resource is None:
                continue
            try:
                resource.close()
            except Exception:  # noqa: BLE001 - 收尾失败不掩盖主流程
                pass
        self._publisher = None
        self._source = None
        self._cold = None
        self._consumer = None

    def snapshot(self) -> dict[str, Any]:
        """观测快照（healthz / 取证用）：累计计数 + 运行态 + 切库状态。"""
        data = dict(self.stats)
        data["running"] = self._thread is not None and self._thread.is_alive()
        data["truth_db"] = self.truth_db_path
        data["cold_db"] = self.cold_db_path
        data["consumer_id"] = self.consumer_id
        data["cold_max_bytes"] = self._cold_max_bytes
        data["archive_max_bytes"] = self._archive_max_bytes
        try:
            data["cold_db_bytes"] = cold_db_size_bytes(self.cold_db_path)
            data["archive_total_bytes"] = archive_total_bytes(self.cold_db_path)
        except OSError:
            pass
        return data

    # -- 切库（满阈值 → 整库 gzip 归档 → 新库续写） -----------------------

    def _check_archive_quota(self, stage: str) -> dict[str, Any]:
        status = quota_status(self.cold_db_path, self._archive_max_bytes)
        self.stats["archive_total_bytes"] = status["total_bytes"]
        if status["level"] != "ok":
            self._emit(
                "archive-quota-warn",
                stage=stage,
                level=status["level"],
                total_bytes=status["total_bytes"],
                quota_bytes=status["quota_bytes"],
                ratio=status["ratio"],
                action="warn-only",
            )
        return status

    def rotate_now(self) -> dict[str, Any]:
        """手动切库（仅限已停批 / 单线程调用方；服务线程内由 :meth:`_maybe_rotate` 调）。"""
        return self._rotate_now()

    def purge_session(self, aggregate_id: str) -> dict[str, Any]:
        """整会话物理硬删（冷面）：删除 ``cold_event`` 并写墓碑（人类裁决 2026-12-14）。

        - 与 :meth:`_rotate_now` **互斥**（同一 ``_purge_lock``；RLock 可重入，勿死锁）；
        - 冷面未启动（``_cold is None``）→ ``{"removed_events": 0, "skipped":
          "cold_plane_not_started"}``（不虚构删除成功）；
        - 否则委托 :meth:`cold.store.ColdStore.purge_aggregate`（单事务 + 墓碑）。
        """
        with self._purge_lock:
            cold = self._cold
            if cold is None:
                return {"removed_events": 0, "skipped": "cold_plane_not_started"}
            return cold.purge_aggregate(aggregate_id)

    def _maybe_rotate(self) -> None:
        if self._cold is None:
            return
        now = time.monotonic()
        if now < self._next_rotation_attempt:
            return
        size = cold_db_size_bytes(self.cold_db_path)
        if size < self._cold_max_bytes:
            return
        self._rotate_now(size_bytes=size)

    def _rotate_now(self, *, size_bytes: Optional[int] = None) -> dict[str, Any]:
        # 与整会话物理硬删互斥（purge_session 持同一 RLock）。
        with self._purge_lock:
            return self._rotate_now_locked(size_bytes=size_bytes)

    def _rotate_now_locked(self, *, size_bytes: Optional[int] = None) -> dict[str, Any]:
        if self._cold is None:
            return {"rotated": False, "reason": "not-started"}
        try:
            self._cold.checkpoint()
        except Exception:  # noqa: BLE001 - checkpoint 失败仍可尝试关闭后切库
            pass
        self._cold.close()
        self._cold = None
        self._consumer = None
        size = cold_db_size_bytes(self.cold_db_path) if size_bytes is None else size_bytes
        try:
            info = rotate_cold_db(self.cold_db_path, archive_max_bytes=self._archive_max_bytes)
        except Exception as exc:  # noqa: BLE001 - 切库失败不得静默杀死消费线程
            self.stats["rotation_error"] = f"{type(exc).__name__}: {exc}"
            self._next_rotation_attempt = time.monotonic() + DEFAULT_ROTATION_RETRY_S
            self._emit("rotate-failed", size_bytes=size, error=repr(exc))
            self._reopen_cold()
            return {
                "rotated": False,
                "reason": "error",
                "error": self.stats["rotation_error"],
            }
        self._reopen_cold()
        if info.get("rotated"):
            self.stats["rotations"] += 1
            self.stats["last_archive"] = info["archive"]
            self.stats["archive_total_bytes"] = info["archive_total_bytes"]
            self.stats["rotation_error"] = None
            self.stats["cursor"] = self._cold.get_cursor(self.consumer_id) if self._cold else 0
            self._emit(
                "rotate",
                archive=info["archive"],
                events=info["events"],
                cursors=len(info["cursors"]),
                archive_total_bytes=info["archive_total_bytes"],
                quota=info["quota"]["level"],
                size_bytes=size,
            )
        return info

    def _reopen_cold(self) -> None:
        # 重开连接与 purge/rotate/stop 互斥（RLock 可重入：_rotate_now_locked 已持锁时安全）。
        with self._purge_lock:
            self._cold = ColdStore(self.cold_db_path, busy_timeout_ms=self._busy_timeout_ms)
            self._consumer = ColdConsumer(
                self._cold,
                self._source,
                consumer_id=self.consumer_id,
                batch_size=self.batch_size,
            )

    # -- 消费循环 ----------------------------------------------------------

    def _run(self) -> None:
        assert self._publisher is not None
        publisher = self._publisher
        consecutive_errors = 0
        last_log = time.monotonic()

        while not self._stop.is_set():
            started = time.monotonic()
            try:
                if self._cold is None or self._consumer is None:
                    self._reopen_cold()
                assert self._consumer is not None
                published = publisher.publish_once()
                consumed = self._consumer.consume_once()
                self._maybe_rotate()
            except Exception as exc:  # noqa: BLE001 - 后台线程不得静默死亡
                consecutive_errors += 1
                self.stats["errors"] += 1
                self.stats["last_error"] = f"{type(exc).__name__}: {exc}"
                delay_ms = self._error_backoff(consecutive_errors)
                self._emit(
                    "error",
                    count=consecutive_errors,
                    error=repr(exc),
                    backoff_ms=int(delay_ms),
                )
                self._stop.wait(delay_ms / 1000.0)
                continue

            consecutive_errors = 0
            self.stats["last_error"] = None
            self.stats["rounds"] += 1
            self.stats["published"] += published["published"]
            self.stats["ingested"] += consumed["ingested"]
            self.stats["duplicates"] += consumed["duplicates"]
            self.stats["scanned"] += consumed["scanned"]
            self.stats["cursor"] = consumed["cursor"]
            self.stats["blocked_on"] = consumed["blocked_on"]
            batch_conflicts = consumed.get("terminal_conflicts", 0)
            self.stats["terminal_conflicts"] += batch_conflicts
            if batch_conflicts:
                # 不同终态的续跑终结：账本保留首条、不覆盖；显式告警（不静默吞掉冲突）。
                self._emit(
                    "terminal-conflict-skipped",
                    count=batch_conflicts,
                    total=self.stats["terminal_conflicts"],
                    aggregates=",".join(consumed.get("terminal_conflict_aggregates", [])) or "-",
                )
            elapsed_ms = (time.monotonic() - started) * 1000.0
            self.stats["last_round_ms"] = round(elapsed_ms, 1)

            progress = (
                published["published"]
                + consumed["ingested"]
                + consumed["duplicates"]
                + batch_conflicts
            )
            now = time.monotonic()
            if progress or (now - last_log) >= self._log_interval_s:
                self._emit(
                    "round",
                    published=published["published"],
                    ingested=consumed["ingested"],
                    duplicates=consumed["duplicates"],
                    terminal_conflicts=batch_conflicts,
                    scanned=consumed["scanned"],
                    cursor=consumed["cursor"],
                    blocked=consumed["blocked_on"],
                    elapsed_ms=round(elapsed_ms, 1),
                )
                last_log = now

            if progress == 0:
                # 无进展：让出 CPU 并等待（可被 stop 立即打断）。
                self._stop.wait(self.poll_ms / 1000.0)

    def _error_backoff(self, consecutive: int) -> float:
        exponent = max(0, int(consecutive) - 1)
        # F702 事故修复（2026-11-26，人类裁决 A）：2**exponent 在 exponent 极大时是
        # 超出 float 表示范围的大整数，`float * int` 抛 OverflowError（int too large to
        # convert to float），且 min 在乘法之后已无效 ⇒ 触发器 crash-loop。先封顶
        # exponent（cap 30 已远超任何合理 max backoff 所需），再做乘法。
        exponent = min(exponent, 30)
        return min(self._error_backoff_ms * (2 ** exponent), self._max_error_backoff_ms)

    # -- 结构化日志 --------------------------------------------------------

    @staticmethod
    def _emit(event: str, **fields: Any) -> None:
        """单行结构化日志（``event=... key=value``），与 ``[exec]`` 前缀风格一致。"""
        parts = [f"event={event}"]
        for key, value in fields.items():
            if value is None:
                rendered = "-"
            elif isinstance(value, str):
                rendered = value if value and " " not in value else repr(value)
            else:
                rendered = str(value)
            parts.append(f"{key}={rendered}")
        print("[cold] " + " ".join(parts), flush=True)
