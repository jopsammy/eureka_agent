# -*- coding: utf-8 -*-
"""核 `ses_*` ↔ Cherry 会话 id 只读映射（f34 守卫主行动前置解析）。

数据源
------
Cherry 登记簿 `agents.db` 的 `sessions` 表：

- `id`                 Cherry 会话 id（`session_*`）
- `agent_session_id`   核会话 id（`ses_*`）
- `parent_session_id`  Cherry 父会话 id（`session_*`，根会话可为 NULL）

边界
----
- **只读**：`mode=ro` + `PRAGMA query_only=ON`，不改任何登记簿内容。
- **不猜测**：未命中 / 多行冲突 / 字段非法 / DB 不可读 一律 `ok=False`，
  返回 `mapping_missing:<reason>`，**不伪造 id、不把核 id 当 Cherry id 回填**。
- **有界**：候选库数量上限、查询超时；正缓存永久、负缓存短期 TTL 防抖。
"""

from __future__ import annotations

import glob
import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

MAPPING_SCHEMA_VERSION = "1.0.0"
MAPPING_SOURCE = "cherry_agents_db"

KERNEL_SESSION_PREFIX = "ses_"
CHERRY_SESSION_PREFIX = "session_"

DEFAULT_QUERY_TIMEOUT_S = 1.0
DEFAULT_MISS_TTL_S = 5.0
DEFAULT_MAX_CANDIDATES = 32

REASON_NO_SOURCE = "mapping_missing:no_source"
REASON_INVALID_KERNEL_ID = "mapping_missing:invalid_kernel_id"
REASON_NOT_FOUND = "mapping_missing:not_found"
REASON_AMBIGUOUS = "mapping_missing:ambiguous"
REASON_DB_ERROR = "mapping_missing:db_error"

AGENTS_DB_ENV = "EUREKA_AGENTS_DB"


def is_kernel_session_id(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text.startswith(KERNEL_SESSION_PREFIX) or len(text) <= len(
        KERNEL_SESSION_PREFIX
    ):
        return False
    return not any(char.isspace() for char in text)


def is_cherry_session_id(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text.startswith(CHERRY_SESSION_PREFIX) or len(text) <= len(
        CHERRY_SESSION_PREFIX
    ):
        return False
    if text.startswith(KERNEL_SESSION_PREFIX):
        return False
    return not any(char.isspace() for char in text)


def _dedupe_paths(paths: Iterable[str]) -> List[str]:
    seen: set[str] = set()
    out: List[str] = []
    for raw in paths:
        if not isinstance(raw, str):
            continue
        text = raw.strip().strip('"')
        if not text:
            continue
        expanded = os.path.abspath(os.path.expanduser(text))
        key = os.path.normcase(expanded)
        if key in seen:
            continue
        seen.add(key)
        out.append(expanded)
    return out


def _expand_path_candidates(path: str) -> List[str]:
    """接受显式 db 文件、实例 userData 目录或 runtime/instances/<tag> 目录。"""
    if not os.path.isdir(path):
        return [path]
    candidates = [
        os.path.join(path, "agents.db"),
        os.path.join(path, "Data", "agents.db"),
        os.path.join(path, "userData", "Data", "agents.db"),
    ]
    return [candidate for candidate in candidates if os.path.isfile(candidate)] or [
        path
    ]


def discover_agents_db_paths(
    root: Optional[str] = None,
    *,
    max_candidates: int = DEFAULT_MAX_CANDIDATES,
) -> List[str]:
    """有界发现候选登记簿（不读取内容、不猜端口）。

    顺序：`EUREKA_AGENTS_DB` → `<root>/runtime/instances/*/userData/Data/agents.db`
    （按 mtime 倒序）。真实命中仍须 `agent_session_id` 唯一匹配。
    """
    paths: List[str] = []
    env_value = os.environ.get(AGENTS_DB_ENV)
    if env_value:
        parts: List[str] = []
        for chunk in env_value.split(os.pathsep):
            parts.extend(piece for piece in chunk.split(",") if piece.strip())
        paths.extend(parts)
    base_root = root or os.getcwd()
    pattern = os.path.join(
        base_root, "runtime", "instances", "*", "userData", "Data", "agents.db"
    )
    found = [path for path in glob.glob(pattern) if os.path.isfile(path)]
    found.sort(key=lambda path: os.path.getmtime(path), reverse=True)
    paths.extend(found)
    limit = max(1, int(max_candidates))
    return _dedupe_paths(paths)[:limit]


@dataclass(frozen=True)
class KernelSessionMapping:
    kernel_session_id: str
    cherry_session_id: str
    cherry_parent_session_id: Optional[str]
    source: str
    resolved_at_ms: int
    parent_rejected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schemaVersion": MAPPING_SCHEMA_VERSION,
            "kernelSessionId": self.kernel_session_id,
            "cherrySessionId": self.cherry_session_id,
            "cherryParentSessionId": self.cherry_parent_session_id,
            "source": self.source,
            "mappingSource": MAPPING_SOURCE,
            "resolvedAtMs": self.resolved_at_ms,
            "parentRejected": self.parent_rejected,
        }


@dataclass(frozen=True)
class MappingResolution:
    ok: bool
    reason: str
    mapping: Optional[KernelSessionMapping]
    candidates_checked: int
    source_path: Optional[str]
    detail: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schemaVersion": MAPPING_SCHEMA_VERSION,
            "ok": self.ok,
            "reason": self.reason,
            "mapping": self.mapping.to_dict() if self.mapping else None,
            "candidatesChecked": self.candidates_checked,
            "sourcePath": self.source_path,
            "detail": self.detail,
            "mappingSource": MAPPING_SOURCE,
        }


class SessionMapper:
    """核 `ses_*` → Cherry 会话 id / Cherry 父会话 id（只读）。"""

    def __init__(
        self,
        paths: Optional[Sequence[str]] = None,
        *,
        query_timeout_s: float = DEFAULT_QUERY_TIMEOUT_S,
        miss_ttl_s: float = DEFAULT_MISS_TTL_S,
        max_candidates: int = DEFAULT_MAX_CANDIDATES,
        clock: Optional[Callable[[], float]] = None,
        warn: Optional[Callable[[str], None]] = None,
    ) -> None:
        expanded: List[str] = []
        for path in paths or ():
            expanded.extend(_expand_path_candidates(path))
        self.paths: List[str] = _dedupe_paths(expanded)[
            : max(1, int(max_candidates))
        ]
        self.query_timeout_s = max(0.1, float(query_timeout_s))
        self.miss_ttl_s = max(0.0, float(miss_ttl_s))
        self._clock = clock or time.monotonic
        self._warn = warn or (lambda message: None)
        self._warned: set[str] = set()
        self._cache: Dict[str, Tuple[float, Optional[float], MappingResolution]] = {}
        self.last_resolution: Optional[MappingResolution] = None

    def _warn_once(self, key: str, message: str) -> None:
        if key in self._warned:
            return
        self._warned.add(key)
        self._warn("[WARN] " + message)

    def clear_cache(self) -> None:
        self._cache.clear()

    def resolve(
        self,
        kernel_session_id: Any,
        *,
        now_ms: Optional[int] = None,
    ) -> MappingResolution:
        if not is_kernel_session_id(kernel_session_id):
            resolution = MappingResolution(
                ok=False,
                reason=REASON_INVALID_KERNEL_ID,
                mapping=None,
                candidates_checked=0,
                source_path=None,
                detail="not a kernel ses_* id",
            )
            self.last_resolution = resolution
            return resolution

        session_id = str(kernel_session_id).strip()
        cached = self._cache.get(session_id)
        now = self._clock()
        if cached is not None:
            cached_at, expires_at, cached_resolution = cached
            if expires_at is None or now < expires_at:
                self.last_resolution = cached_resolution
                return cached_resolution

        resolution = self._run_lookup(session_id, now_ms=now_ms)
        expires_at: Optional[float]
        if resolution.ok:
            expires_at = None
        elif self.miss_ttl_s <= 0:
            expires_at = now
        else:
            expires_at = now + self.miss_ttl_s
        self._cache[session_id] = (now, expires_at, resolution)
        self.last_resolution = resolution
        return resolution

    def _run_lookup(
        self, kernel_session_id: str, *, now_ms: Optional[int]
    ) -> MappingResolution:
        if not self.paths:
            return MappingResolution(
                ok=False,
                reason=REASON_NO_SOURCE,
                mapping=None,
                candidates_checked=0,
                source_path=None,
                detail="no agents.db configured/discovered",
            )

        checked = 0
        saw_readable = False
        saw_ambiguous = False
        saw_error = False
        last_detail: Optional[str] = None
        last_error_path: Optional[str] = None
        hits: List[Tuple[str, Mapping[str, Any]]] = []

        for path in self.paths:
            if not os.path.isfile(path):
                continue
            checked += 1
            status, payload, detail = self._lookup_in_db(path, kernel_session_id)
            if status == "hit":
                saw_readable = True
                hits.append((path, payload))
                continue
            if status == "ambiguous":
                saw_ambiguous = True
                last_detail = detail
                continue
            if status == "unavailable":
                saw_error = True
                last_error_path = path
                last_detail = detail
                continue
            saw_readable = True
            last_detail = detail

        distinct: Dict[Tuple[str, Optional[str]], str] = {}
        for path, row in hits:
            key = (
                str(row["cherry_session_id"]),
                row["cherry_parent_session_id"],
            )
            distinct.setdefault(key, path)
        if len(distinct) > 1:
            return MappingResolution(
                ok=False,
                reason=REASON_AMBIGUOUS,
                mapping=None,
                candidates_checked=checked,
                source_path=None,
                detail="multiple cherry sessions across agents.db candidates: %s"
                % ", ".join(
                    "%s@%s" % (cherry_id, path)
                    for (cherry_id, _parent), path in sorted(distinct.items())
                )[:400],
            )
        if len(distinct) == 1:
            (cherry_id, parent_id), path = next(iter(distinct.items()))
            row = next(
                item
                for hit_path, item in hits
                if hit_path == path
                and str(item["cherry_session_id"]) == cherry_id
                and item["cherry_parent_session_id"] == parent_id
            )
            return MappingResolution(
                ok=True,
                reason="",
                mapping=KernelSessionMapping(
                    kernel_session_id=kernel_session_id,
                    cherry_session_id=cherry_id,
                    cherry_parent_session_id=parent_id,
                    source=path,
                    resolved_at_ms=int(
                        now_ms if now_ms is not None else time.time() * 1000
                    ),
                    parent_rejected=bool(row["parent_rejected"]),
                ),
                candidates_checked=checked,
                source_path=path,
            )

        if saw_ambiguous:
            return MappingResolution(
                ok=False,
                reason=REASON_AMBIGUOUS,
                mapping=None,
                candidates_checked=checked,
                source_path=None,
                detail=last_detail,
            )
        if saw_readable:
            return MappingResolution(
                ok=False,
                reason=REASON_NOT_FOUND,
                mapping=None,
                candidates_checked=checked,
                source_path=None,
                detail=last_detail,
            )
        if saw_error:
            return MappingResolution(
                ok=False,
                reason=REASON_DB_ERROR,
                mapping=None,
                candidates_checked=checked,
                source_path=last_error_path,
                detail=last_detail,
            )
        return MappingResolution(
            ok=False,
            reason=REASON_NO_SOURCE,
            mapping=None,
            candidates_checked=checked,
            source_path=None,
            detail="no readable agents.db candidate",
        )

    def _lookup_in_db(
        self, path: str, kernel_session_id: str
    ) -> Tuple[str, Optional[Mapping[str, Any]], Optional[str]]:
        uri = "file:%s?mode=ro" % path.replace("\\", "/")
        try:
            con = sqlite3.connect(uri, uri=True, timeout=self.query_timeout_s)
        except sqlite3.Error as exc:
            self._warn_once(
                "open:" + path, "agents.db read-only open failed (%s): %s" % (path, exc)
            )
            return "unavailable", None, "open_error: %s" % exc
        try:
            con.execute("PRAGMA query_only=ON")
            rows = con.execute(
                "SELECT id, parent_session_id FROM sessions "
                "WHERE agent_session_id = ? "
                "ORDER BY COALESCE(updated_at, '') DESC",
                (kernel_session_id,),
            ).fetchall()
        except sqlite3.Error as exc:
            self._warn_once(
                "query:" + path,
                "agents.db sessions query failed (%s): %s" % (path, exc),
            )
            return "unavailable", None, "query_error: %s" % exc
        finally:
            con.close()

        valid: List[Mapping[str, Any]] = []
        rejected_parent = False
        for row in rows:
            cherry_id = row[0] if row else None
            parent_id = row[1] if row and len(row) > 1 else None
            if not is_cherry_session_id(cherry_id):
                continue
            if cherry_id == kernel_session_id:
                continue
            if parent_id is None or parent_id == "":
                normalized_parent = None
            elif is_cherry_session_id(parent_id):
                normalized_parent = str(parent_id)
            else:
                normalized_parent = None
                rejected_parent = True
            valid.append(
                {
                    "cherry_session_id": str(cherry_id),
                    "cherry_parent_session_id": normalized_parent,
                    "parent_rejected": rejected_parent,
                }
            )

        distinct = {item["cherry_session_id"] for item in valid}
        if len(distinct) > 1:
            return (
                "ambiguous",
                None,
                "multiple cherry sessions for kernel id: %s"
                % ", ".join(sorted(distinct)[:4]),
            )
        if not valid:
            return "miss", None, "agent_session_id not found"
        return "hit", valid[0], None
