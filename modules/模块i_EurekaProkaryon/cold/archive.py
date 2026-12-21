"""cold.archive · ``cold.db`` 归档（gzip 文件命名 / 列表 / 配额 / 只读打开）。

切库产物形态（人类裁决「① 切库 + 压缩归档」）：

```
<truth_db_dir>/
  cold.db                                  # 当前活动库（空库重建后继续写）
  archive/
    cold-YYYYMMDDTHHMMSS.db.gz             # 历史归档（gzip；整库移出，不删行）
```

**只读语义**：归档库经 :class:`ColdArchive` 打开——``.gz`` 先解压到临时文件再以
``mode=ro`` + ``PRAGMA query_only = ON`` 打开（``ColdQuery``）；退出时删除临时文件。
非 ``.gz`` 的归档（若人工保留未压缩库）直接只读打开、不删除。

**配额语义**：只统计 ``archive/*.db.gz`` 的**压缩后字节**；超限**只告警不删除**
（人类未授权删归档）。80% 记 ``warn``、100% 记 ``exceeded`` 告警。
"""

from __future__ import annotations

import gzip
import os
import shutil
import tempfile
from datetime import datetime
from typing import Any, Optional

from .store import ColdQuery, ColdStoreError

__all__ = [
    "ARCHIVE_DIRNAME",
    "ARCHIVE_SUFFIX",
    "QUOTA_WARN_RATIO",
    "ColdArchive",
    "archive_dir",
    "archive_filename",
    "archive_total_bytes",
    "list_archives",
    "open_archive",
    "quota_status",
]

ARCHIVE_DIRNAME = "archive"
ARCHIVE_SUFFIX = ".db.gz"
QUOTA_WARN_RATIO = 0.8


def archive_dir(cold_db_path: str) -> str:
    """``<cold.db 同目录>/archive``（绝对路径）。"""
    return os.path.join(
        os.path.dirname(os.path.abspath(os.fspath(cold_db_path))), ARCHIVE_DIRNAME
    )


def archive_filename(now: Optional[datetime] = None, *, suffix: str = "") -> str:
    """``cold-YYYYMMDDTHHMMSS.db.gz``（``suffix`` 用于同秒撞名去重）。"""
    stamp = (now or datetime.now()).strftime("%Y%m%dT%H%M%S")
    return f"cold-{stamp}{suffix}{ARCHIVE_SUFFIX}"


def list_archives(cold_db_path: str) -> list[dict[str, Any]]:
    """归档目录内 ``*.db.gz``（按文件名升序）；目录不存在 → 空列表。"""
    directory = archive_dir(cold_db_path)
    if not os.path.isdir(directory):
        return []
    out: list[dict[str, Any]] = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(ARCHIVE_SUFFIX):
            continue
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        out.append({"name": name, "path": path, "bytes": os.path.getsize(path)})
    return out


def archive_total_bytes(cold_db_path: str) -> int:
    """归档总占用（压缩后字节和）。"""
    return sum(int(item["bytes"]) for item in list_archives(cold_db_path))


def quota_status(cold_db_path: str, quota_bytes: int) -> dict[str, Any]:
    """配额状态：``level`` ∈ ``ok`` / ``warn``（≥80%）/ ``exceeded``（≥100%）。"""
    total = archive_total_bytes(cold_db_path)
    quota = int(quota_bytes)
    if quota <= 0:
        ratio = float("inf") if total > 0 else 0.0
        level = "exceeded" if total > 0 else "ok"
    else:
        ratio = total / quota
        if total >= quota:
            level = "exceeded"
        elif ratio >= QUOTA_WARN_RATIO:
            level = "warn"
        else:
            level = "ok"
    return {
        "level": level,
        "total_bytes": total,
        "quota_bytes": quota,
        "ratio": ratio,
    }


class ColdArchive:
    """历史归档库的**只读**视图（上下文管理器；``.gz`` 自动解压到临时文件）。

    ``with ColdStore.open_archive(path) as arc: arc.count_events()``
    """

    def __init__(self, path: str, *, workdir: Optional[str] = None) -> None:
        self.source_path = os.path.abspath(os.fspath(path))
        if not os.path.exists(self.source_path):
            raise ColdStoreError(
                "COLD_NOT_READY", "cold archive not found", {"path": self.source_path}
            )
        self._workdir = workdir
        self._tmp_path: Optional[str] = None
        self._query: Optional[ColdQuery] = None

    def __enter__(self) -> "ColdArchive":
        if self._query is not None:
            return self
        path = self.source_path
        if path.endswith(ARCHIVE_SUFFIX):
            fd, tmp_path = tempfile.mkstemp(
                prefix="eureka-cold-archive-", suffix=".db", dir=self._workdir
            )
            os.close(fd)
            try:
                with gzip.open(path, "rb") as src, open(tmp_path, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
            except BaseException:
                os.unlink(tmp_path)
                raise ColdStoreError(
                    "COLD_ARCHIVE_CORRUPT", "failed to decompress cold archive", {"path": path}
                )
            self._tmp_path = tmp_path
            path = tmp_path
        self._query = ColdQuery(path)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def query(self) -> ColdQuery:
        if self._query is None:
            raise ColdStoreError("COLD_NOT_READY", "ColdArchive is not opened")
        return self._query

    @property
    def db_path(self) -> str:
        """实际被打开的路径（``.gz`` 时为解压后的临时文件）。"""
        return self._tmp_path or self.source_path

    def count_events(self, aggregate_id: Optional[str] = None) -> int:
        return self.query.count_events(aggregate_id)

    def list_events(self, aggregate_id: str) -> list[dict[str, Any]]:
        return self.query.list_events(aggregate_id)

    def cursor(self, consumer_id: str) -> int:
        return self.query.cursor(consumer_id)

    def query_only(self) -> int:
        return self.query.query_only()

    def close(self) -> None:
        if self._query is not None:
            self._query.close()
            self._query = None
        if self._tmp_path is not None:
            try:
                os.unlink(self._tmp_path)
            except OSError:
                pass
            self._tmp_path = None


def open_archive(path: str, *, workdir: Optional[str] = None) -> ColdArchive:
    """显式打开历史归档（重放 / 对账用；只读）。"""
    return ColdArchive(path, workdir=workdir)
