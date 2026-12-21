# -*- coding: utf-8 -*-
"""B7 日志轮转 helper（f37 W5-03，2026-10-29）。

定位：为 B7（对账重构）提供**有界轮转 + 归档不删**的日志写入件，供桥（W3B）
与有界观测面（trips/telemetry）接线；W5 只出 helper 与契约，不接桥（桥 = W3B
单写者，见 f37 `topology.md §三` 与 `test_reports/f37/w5/w3b_requirements.md`）。

口径（`test_reports/f37/w5/trips.md` §2 同源）：
- **maxBytes / backupCount**：活动文件达到 `max_bytes` 即轮转；
  `path` → `path.1` → … → `path.{backup_count}` 依次让位；活动 + 备份共
  `1 + backup_count` 个有界文件。
- **归档不删**：让位出的最旧一代**不删除**，移入同目录 `archive/`（唯一名 =
  原名 + UTC 时间戳 + 纳秒 + 递增序号）；归档区只由人类/运维显式清理。
- **B7 独立日志**：B7 的日志文件（`b7.log` / `b7_guard.log` / `b7_worker.log`）
  与桥的 `bridge.log` 物理分离；`get_b7_logger()` 返回 `propagate=False` 的
  独立 logger，避免回流根 logger（桥日志）造成双写。
- **无可见窗**：本模块纯文件/日志 IO，不 spawn 任何进程（测试静态钉住）。

变更/需求单：`test_reports/f37/w5/w3b_requirements.md`（接线需求）、
`test_reports/f37/w5/trips.md`（有界轮转与保留契约）。
"""
from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass
from typing import Optional

DEFAULT_MAX_BYTES = 8 * 1024 * 1024
DEFAULT_BACKUP_COUNT = 5
ARCHIVE_DIRNAME = "archive"

# F4（2026-11-23）归档配额：archive/ 保留最近 N 份（按名/时间），超出删最旧。
# 缺省 10；env `EUREKA_BRIDGE_ARCHIVE_MAX_FILES` 覆盖。只删 archive/ 内文件，
# 绝不触碰活动 log 与 `.1..N` 备份（`prune_archive` 判据）。
DEFAULT_ARCHIVE_MAX_FILES = 10
ARCHIVE_MAX_FILES_ENV = "EUREKA_BRIDGE_ARCHIVE_MAX_FILES"

B7_LOG_NAME = "b7.log"
B7_GUARD_LOG_NAME = "b7_guard.log"
B7_WORKER_LOG_NAME = "b7_worker.log"

# 单条日志上限（防单行巨物绕过轮转；超长截断并显式标记）。
MAX_LINE_BYTES = 256 * 1024

_LOCKS: dict = {}
_LOCKS_GUARD = threading.Lock()


@dataclass(frozen=True)
class RotationPolicy:
    """轮转策略（不可变；显式构造时校验边界）。"""

    max_bytes: int = DEFAULT_MAX_BYTES
    backup_count: int = DEFAULT_BACKUP_COUNT

    def __post_init__(self) -> None:
        if not isinstance(self.max_bytes, int) or isinstance(self.max_bytes, bool):
            raise ValueError("max_bytes 须为整数")
        if not isinstance(self.backup_count, int) or isinstance(self.backup_count, bool):
            raise ValueError("backup_count 须为整数")
        if self.max_bytes <= 0:
            raise ValueError("max_bytes 须 > 0")
        if self.backup_count < 0:
            raise ValueError("backup_count 须 >= 0")


DEFAULT_POLICY = RotationPolicy()


def resolve_policy(
    max_bytes: Optional[int] = None,
    backup_count: Optional[int] = None,
) -> RotationPolicy:
    """从可空入参解析策略（None = 缺省值）。"""
    return RotationPolicy(
        max_bytes=DEFAULT_MAX_BYTES if max_bytes is None else int(max_bytes),
        backup_count=DEFAULT_BACKUP_COUNT if backup_count is None else int(backup_count),
    )


def archive_dir(path: str) -> str:
    """归档目录（与活动文件同目录的 `archive/`；不跨盘，保证 os.replace 原子）。"""
    return os.path.join(os.path.dirname(os.path.abspath(path)), ARCHIVE_DIRNAME)


def list_archives(path: str) -> list:
    """列出归档清单（绝对路径，稳定排序）；目录缺席返回空列表（不伪造）。"""
    directory = archive_dir(path)
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    out = []
    for name in names:
        full = os.path.join(directory, name)
        if os.path.isfile(full):
            out.append(full)
    return sorted(out)


def resolve_archive_max_files(max_files: Optional[int] = None) -> int:
    """归档配额解析：显式入参优先，其次 env，最后缺省值（负数收缩为 0）。"""
    if max_files is None:
        raw = os.environ.get(ARCHIVE_MAX_FILES_ENV)
        if raw is None or str(raw).strip() == "":
            max_files = DEFAULT_ARCHIVE_MAX_FILES
        else:
            try:
                max_files = int(str(raw).strip())
            except (TypeError, ValueError):
                max_files = DEFAULT_ARCHIVE_MAX_FILES
    return max(0, int(max_files))


def prune_archive(path: str, max_files: Optional[int] = None) -> list:
    """F4 归档配额：保留最近 `max_files` 份（按稳定名序 = 时间戳序），删最旧。

    - 只删除 `archive/` 内文件；**绝不触碰**活动 log 与 `.1..N` 备份。
    - 返回被删除的归档绝对路径列表（稳定序，空表示未删）。
    """
    limit = resolve_archive_max_files(max_files)
    archives = list_archives(path)  # 已按名稳定排序（名含 UTC 时间戳/纳秒/序号）
    overflow = len(archives) - limit
    if overflow <= 0:
        return []
    removed = []
    for old in archives[:overflow]:
        try:
            os.remove(old)
            removed.append(old)
        except OSError:
            pass
    return removed


def _lock_for(path: str) -> threading.Lock:
    key = os.path.abspath(path)
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _LOCKS[key] = lock
        return lock


def _unique_archive_path(overflow_path: str, *, now_ns: Optional[int]) -> str:
    directory = archive_dir(overflow_path)
    base = os.path.basename(overflow_path)
    ns = time.time_ns() if now_ns is None else int(now_ns)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime(ns / 1e9))
    suffix = "%09d" % (ns % 1_000_000_000)
    candidate = os.path.join(directory, "%s.%s.%s" % (base, stamp, suffix))
    serial = 0
    while os.path.exists(candidate):
        serial += 1
        candidate = os.path.join(directory, "%s.%s.%s.%d" % (base, stamp, suffix, serial))
    return candidate


def rotate_if_needed(
    path: str,
    policy: RotationPolicy = DEFAULT_POLICY,
    *,
    now_ns: Optional[int] = None,
    force: bool = False,
) -> Optional[str]:
    """按策略轮转（调用方持锁或单写者）；返回被归档的路径，未轮转返回 None。

    顺序：先归档当前 `path.n`（最旧一代，**不删除**），再 `path.{n-1}` → `path.n` …
    `path` → `path.1`。`backup_count == 0` 时活动文件直接归档。
    `force=True` 供 append_line 在「size + 待写行 > maxBytes」时强制轮转
    （此时文件本身可能尚未达到 maxBytes）。
    """
    if not os.path.isfile(path):
        return None
    if not force and os.path.getsize(path) < policy.max_bytes:
        return None
    n = policy.backup_count

    def _archive(source: str) -> Optional[str]:
        if not os.path.exists(source):
            return None
        directory = archive_dir(path)
        os.makedirs(directory, exist_ok=True)
        target = _unique_archive_path(source, now_ns=now_ns)
        os.replace(source, target)
        # F4：归档后即时执行配额（有界；只删 archive/ 内最旧，不碰活动/备份）。
        try:
            prune_archive(path)
        except OSError:  # pragma: no cover —— 配额失败不得打断轮转主路径
            pass
        return target

    if n <= 0:
        archived = _archive(path + ".1")  # 先归档旧 .1（绝不覆盖/删除）
        os.replace(path, path + ".1")
        return archived

    archived = _archive("%s.%d" % (path, n))
    for i in range(n - 1, 0, -1):
        src = "%s.%d" % (path, i)
        dst = "%s.%d" % (path, i + 1)
        if os.path.exists(src):
            os.replace(src, dst)
    if os.path.exists(path):
        os.replace(path, "%s.1" % path)
    return archived


def _encode_line(line: str) -> bytes:
    if not isinstance(line, str):
        line = str(line)
    if not line.endswith("\n"):
        line += "\n"
    data = line.encode("utf-8")
    if len(data) > MAX_LINE_BYTES:
        head = data[:MAX_LINE_BYTES].decode("utf-8", "ignore")
        data = (head + "…[truncated]\n").encode("utf-8")
    return data


def append_line(
    path: str,
    line: str,
    policy: Optional[RotationPolicy] = None,
    *,
    now_ns: Optional[int] = None,
) -> dict:
    """追加单行（必要时先轮转）；返回写入结果（含是否轮转/归档路径）。

    失败显式抛 OSError（调用方决定降级），不静默吞掉磁盘错误。
    """
    policy = policy or DEFAULT_POLICY
    data = _encode_line(line)
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    with _lock_for(path):
        archived = None
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        rotated = False
        if size > 0 and size + len(data) > policy.max_bytes:
            archived = rotate_if_needed(path, policy, now_ns=now_ns, force=True)
            rotated = True
        with open(path, "ab") as fh:
            fh.write(data)
        return {
            "path": path,
            "bytes": len(data),
            "size": os.path.getsize(path),
            "rotated": rotated,
            "archived": archived,
        }


def open_rotated_append(path: str, policy: Optional[RotationPolicy] = None):
    """打开追加句柄（写前按当前大小轮转）；用于子进程 stdout/stderr 重定向。"""
    policy = policy or DEFAULT_POLICY
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if os.path.isfile(path) and os.path.getsize(path) >= policy.max_bytes:
        rotate_if_needed(path, policy)
    return open(path, "ab")


def b7_log_path(log_dir: str) -> str:
    return os.path.join(log_dir, B7_LOG_NAME)


def b7_guard_log_path(log_dir: str) -> str:
    return os.path.join(log_dir, B7_GUARD_LOG_NAME)


def b7_worker_log_path(log_dir: str) -> str:
    return os.path.join(log_dir, B7_WORKER_LOG_NAME)


class _RotatingLineHandler(logging.Handler):
    """单行追加 + 轮转的 logging handler（B7 独立日志用；不做后台线程）。"""

    def __init__(self, path: str, policy: RotationPolicy) -> None:
        super().__init__()
        self.path = os.path.abspath(path)
        self.policy = policy
        self._eureka_b7_log = self.path
        self.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.append_line("%s" % self.format(record))
        except Exception:  # noqa: BLE001 —— 日志路径故障不得上抛打断业务
            self.handleError(record)

    def append_line(self, line: str) -> dict:
        return append_line(self.path, line, self.policy)


def get_b7_logger(
    log_dir: str,
    *,
    name: str = "eureka.b7",
    policy: Optional[RotationPolicy] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """取 B7 独立 logger（幂等：同一落点只挂一个 handler；`propagate=False`）。"""
    path = os.path.abspath(b7_log_path(log_dir))
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False
    for handler in list(logger.handlers):
        if getattr(handler, "_eureka_b7_log", None) == path:
            return logger
    logger.addHandler(_RotatingLineHandler(path, policy or DEFAULT_POLICY))
    return logger
