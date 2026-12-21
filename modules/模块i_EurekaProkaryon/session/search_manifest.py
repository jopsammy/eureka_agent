"""仓外可丢弃路径 manifest（懒构建 · 分片 SQLite 索引 · SQL 游标分页）。

供内核 ``glob`` / ``list --summary`` 作为结构查询快路径；**内容搜索不使用本模块**。
设计约束：
- 索引库落在仓库根之外（``LOCALAPPDATA``/等价 base 下的 ``eureka/index/<root_hash>/``）。
- **按顶层目录分片**（每片独立预算），使 >5 万文件的根不再整根 park；某片缺失/stale/
  超预算 → 该子树回退 walk（查询主链路绝不等待构建）。
- 懒构建（import 不建）、后台低优先级、单写者 lockfile、``avail`` 门、总 db 上限。
- 任何路径都不向调用方抛异常：失败一律降级为 ``source="walk"``。
- 不写仓库内任何文件（含 ``.eureka/**``）。

公开 API：``index_root_dir`` / ``query_paths`` / ``query_paths_nonblocking`` /
``glob_page`` / ``summary_rows`` / ``invalidate`` / ``_reset_failure_state``。
``glob_page`` 用**有序游标 SQL**（``WHERE path > :cursor ... ORDER BY path LIMIT``）
实现每页 ``O(局部密度)``（不再全量重走），把 glob 全量翻页从 O(n²) 降为 O(n)。
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import pathlib
import sqlite3
import stat
import tempfile
import threading
import time
from typing import Any

MANIFEST_SCHEMA_VERSION = 2
MANIFEST_BUILDER_VERSION = "3"
DEFAULT_TTL_S = 120.0
DEFAULT_SAMPLE_K = 32
DEFAULT_MAX_FILES = 50000  # 每分片预算（可用 EUREKA_SEARCH_MANIFEST_MAX_FILES 覆写）
DEFAULT_BUILD_TIMEOUT_S = 120.0
DEFAULT_MAX_DB_BYTES = 512 * 1024 * 1024
AVAIL_MIN_MB = 6144
ENV_MAX_FILES = "EUREKA_SEARCH_MANIFEST_MAX_FILES"

_REPARSE_POINT_ATTR = 0x400

_FAILURES: dict[str, int] = {}
_DISABLED_ROOTS: set[str] = set()
_LAST_ATTEMPT: dict[str, float] = {}
_BUILDING: set[str] = set()
_BUILD_LOCK = threading.Lock()
BUILD_COOLDOWN_S = 30.0
STALE_LOCK_S = 300.0


class _ManifestBusy(Exception):
    """另一个构建者持有 lockfile（受控降级，不计失败）。"""


class _BudgetExceeded(Exception):
    """文件数 / 时间 / 库体量超预算（受控降级）。"""


# --------------------------------------------------------------- public API
def _reset_failure_state() -> None:
    """重置模块级 per-root 失败/disable/构建冷却状态（供测试与显式恢复）。"""
    with _BUILD_LOCK:
        _FAILURES.clear()
        _DISABLED_ROOTS.clear()
        _LAST_ATTEMPT.clear()
        _BUILDING.clear()


def index_root_dir(root: Path | str) -> str:
    """返回该 root 的 manifest 存放目录字符串（只解析路径，不建目录）。"""
    try:
        return _index_root_dir_impl(root)
    except Exception:
        try:
            return os.path.join(tempfile.gettempdir(), "eureka", "index", "fallback")
        except Exception:
            return "eureka-index-fallback"


def _env_max_files() -> int:
    raw = (os.environ.get(ENV_MAX_FILES) or "").strip()
    if raw:
        try:
            value = int(raw)
            if value > 0:
                return value
        except (TypeError, ValueError):
            pass
    return DEFAULT_MAX_FILES


def query_paths(
    root: Path | str,
    *,
    ttl_s: float = DEFAULT_TTL_S,
    sample_k: int = DEFAULT_SAMPLE_K,
    max_files: int = DEFAULT_MAX_FILES,
    build_timeout_s: float = DEFAULT_BUILD_TIMEOUT_S,
    max_db_bytes: int = DEFAULT_MAX_DB_BYTES,
    enabled: bool = True,
    exclude: tuple = (),
) -> dict:
    """同步查询 root 的 manifest；**全部 shard 就绪**才 available，否则（可构建后）walk。"""
    if not enabled:
        return _response(False, False, None, "disabled", None, None)
    root_real = os.path.realpath(os.fspath(root))
    if root_real in _DISABLED_ROOTS:
        return _response(False, False, None, "walk", "manifest_disabled", None)
    try:
        return _query_impl(
            root, ttl_s, sample_k, max_files, build_timeout_s, max_db_bytes,
            tuple(exclude),
        )
    except Exception as exc:  # noqa: BLE001
        return _response(False, False, None, "walk",
                         f"unexpected:{type(exc).__name__}: {exc}", None)


def invalidate(root: Path | str) -> None:
    try:
        directory = index_root_dir(root)
    except Exception:
        return
    for name in ("manifest.db", "manifest.db.tmp", "manifest.db-wal",
                 "manifest.db-shm", "manifest.lock"):
        _safe_unlink(os.path.join(directory, name))


# --------------------------------------------------------- session prewarm (P2)
ENV_SEARCH_PREWARM = "EUREKA_SEARCH_PREWARM"
ENV_SEARCH_MANIFEST = "EUREKA_SEARCH_MANIFEST"


def _env_truthy_default_on(name: str) -> bool:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return True
    return str(raw).strip().lower() not in ("0", "false", "no", "off")


def _prewarm_enabled() -> bool:
    return _env_truthy_default_on(ENV_SEARCH_PREWARM)


def warm_manifest(root: Path | str, exclude=None) -> bool:
    """会话工作区根确定后**后台预热** manifest（非阻塞 / 不内联构建 / 静默）。

    - 复用 ``_schedule_build``（去重 / 冷却 / 资源门 / 后台低优先级守护线程），立即返回。
    - ``EUREKA_SEARCH_PREWARM=0`` 或 ``EUREKA_SEARCH_MANIFEST=0`` → 直接跳过。
    - 已新鲜（同 root+exclude，age<ttl）→ 跳过（避免无谓重建）。
    - 非法 / 非目录 root → 返回 False。异常一律静默（返回 False）。
    返回 True 表示已调度（或已在建），False 表示未触发。
    """
    if not _prewarm_enabled() or not _env_truthy_default_on(ENV_SEARCH_MANIFEST):
        return False
    try:
        root_real = os.path.realpath(os.fspath(root))
    except Exception:
        return False
    try:
        if not os.path.isdir(root_real):
            return False
    except Exception:
        return False
    exc = tuple(exclude or ())
    exclude_sig = "|".join(sorted(exc))
    try:
        db_path = os.path.join(index_root_dir(root_real), "manifest.db")
        if os.path.isfile(db_path):
            try:
                meta = _read_meta(db_path)
                if _meta_matches(meta, root_real, exclude_sig):
                    age = max(0.0, time.time() - _to_float(meta.get("built_at"), 0.0))
                    if age < DEFAULT_TTL_S:
                        return False  # 已新鲜
            except Exception:
                pass
    except Exception:
        pass
    try:
        _schedule_build(root_real, exc)
    except Exception:
        return False
    return True


# ------------------------------------------------------ SQL cursor pagination
def glob_page(
    root: Path | str,
    *,
    base_rel: str,
    pattern: str,
    cursor: str | None,
    page_size: int,
    exclude: tuple = (),
    ttl_s: float = DEFAULT_TTL_S,
) -> dict:
    """manifest 上的**有序游标分页** glob（每页 O(局部密度)，不再全量重走）。

    返回 ``{"available": bool, "paths": [...], "has_more": bool, "source": ...,
    "stale": bool, "generation": str|None, "paths_complete": bool, "holes": [...]}``。
    - pattern 不可安全翻译为 SQLite → available False（调用方回退 walk）；
    - base 的分片未就绪 → 调度后台构建并 available False（**绝不阻塞**）；
    - **stale 快照仍可用**（正例见证）：available True, stale True, paths_complete False，
      调用方须对正例做 stat 复核、负例不得据 stale 构造 ABSENT。
    """
    try:
        root_real = os.path.realpath(os.fspath(root))
        exclude = tuple(exclude)
        exclude_sig = "|".join(sorted(exclude))
        directory = index_root_dir(root_real)
        db_path = os.path.join(directory, "manifest.db")
        if not os.path.isfile(db_path):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "not_ready"}
        try:
            meta = _read_meta(db_path)
        except Exception:  # noqa: BLE001
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "db_unreadable"}
        if not _meta_matches(meta, root_real, exclude_sig):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "meta_mismatch"}
        generation = _generation(meta)
        age = max(0.0, time.time() - _to_float(meta.get("built_at"), 0.0))
        stale = age >= float(ttl_s)
        expected = _parse_expected(meta)
        shards = _read_shard_status(db_path)
        ready = _ready_for_base(base_rel, expected, shards)
        if not ready:
            # 分片未就绪（超预算 / 缺失）：无论新鲜与否都回退 walk（可得到完备路径）。
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "shard_not_ready",
                    "stale": bool(stale)}
        if stale:
            _schedule_build(root_real, exclude)  # 触发后台重建，但本页仍可用 stale 快照
        pred = _glob_to_sql(pattern)
        if pred is None:
            return {"available": False, "reason": "untranslatable"}
        where_sql, params = pred
        where = ["is_dir = 0", where_sql]
        args: list[Any] = list(params)
        if base_rel not in ("", "."):
            prefix = base_rel + "/"
            where.append("substr(path, 1, ?) = ?")
            args.extend([len(prefix), prefix])
        if cursor:
            where.append("path > ?")
            args.append(cursor)
        where_clause = " AND ".join(where)
        # 稀有/中密度命中先用**无序顺序扫描**取全（顺序 table scan ~ms 级；ORDER BY path 会改走
        # path PK 索引扫描，稀有命中时 O(n) 索引遍历 ~140ms+）。命中数 ≤ PROBE_CAP 即已取全 →
        # Python 排序得确定序并本地分页（has_more=len>page_size）；仅超密集(>CAP)才回退
        # ORDER BY path（密集时前 201 个命中在 path 序中早停，很快）。
        probe_cap = max(int(page_size) + 1, 5000)
        probe = ("SELECT path FROM files WHERE " + where_clause + " LIMIT ?")
        rows = _sql_fetch(db_path, probe, args + [probe_cap + 1])
        if len(rows) <= probe_cap:
            all_paths = sorted(str(row[0]) for row in rows)
            has_more = len(all_paths) > int(page_size)
            paths = all_paths[: int(page_size)]
        else:
            query = ("SELECT path FROM files WHERE " + where_clause
                     + " ORDER BY path LIMIT ?")
            rows = _sql_fetch(db_path, query, args + [int(page_size) + 1])
            paths = [str(row[0]) for row in rows]
            has_more = len(paths) > int(page_size)
            if has_more:
                paths = paths[: int(page_size)]
        return {"available": True, "paths": paths, "has_more": has_more,
                "source": "manifest", "stale": bool(stale),
                "generation": generation,
                "paths_complete": (not stale),
                "holes": []}
    except Exception as exc:  # noqa: BLE001 - 永不抛
        return {"available": False, "reason": f"error:{type(exc).__name__}"}


def summary_rows(
    root: Path | str,
    *,
    base_rel: str,
    exclude: tuple = (),
    ttl_s: float = DEFAULT_TTL_S,
) -> dict:
    """list --summary 用：返回 base 子树全部行（rel/is_dir/size）；未就绪 → available False。"""
    try:
        root_real = os.path.realpath(os.fspath(root))
        exclude = tuple(exclude)
        exclude_sig = "|".join(sorted(exclude))
        directory = index_root_dir(root_real)
        db_path = os.path.join(directory, "manifest.db")
        if not os.path.isfile(db_path):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "not_ready"}
        try:
            meta = _read_meta(db_path)
        except Exception:  # noqa: BLE001
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "db_unreadable"}
        if not _meta_matches(meta, root_real, exclude_sig):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "meta_mismatch"}
        age = max(0.0, time.time() - _to_float(meta.get("built_at"), 0.0))
        if age >= float(ttl_s):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "stale", "stale": True}
        expected = _parse_expected(meta)
        shards = _read_shard_status(db_path)
        if not _ready_for_base(base_rel, expected, shards):
            _schedule_build(root_real, exclude)
            return {"available": False, "reason": "shard_not_ready", "stale": True}
        where = []
        args: list[Any] = []
        if base_rel not in ("", "."):
            prefix = base_rel + "/"
            where.append("substr(path, 1, ?) = ?")
            args.extend([len(prefix), prefix])
        query = "SELECT path, size, is_dir FROM files"
        if where:
            query += " WHERE " + " AND ".join(where)
        query += " ORDER BY path"
        rows = _sql_fetch(db_path, query, args)
        entries = [{"rel": str(p), "size": int(s), "is_dir": bool(d)}
                   for (p, s, d) in rows]
        return {"available": True, "entries": entries, "source": "manifest"}
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": f"error:{type(exc).__name__}"}


# ---------------------------------------------------------------- internal
def _response(available: bool, stale: bool, entries: list[dict] | None,
              source: str, reason: str | None, age_s: float | None) -> dict:
    return {"available": bool(available), "stale": bool(stale), "entries": entries,
            "source": source, "reason": reason, "age_s": age_s}


def _index_root_dir_impl(root: Path | str) -> str:
    root_real = os.path.realpath(os.fspath(root))
    digest = hashlib.sha256(os.fsencode(root_real)).hexdigest()[:16]
    candidates: list[str] = []
    base = _resolve_base()
    if base:
        candidates.append(os.path.join(base, "eureka", "index", digest))
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "eureka", "index", digest))
    except Exception:
        pass
    for candidate in candidates:
        if not _is_within(candidate, root_real):
            return os.path.abspath(candidate)
    return os.path.abspath(os.path.join(tempfile.gettempdir(), "eureka", "index", digest))


def _resolve_base() -> str | None:
    override = os.environ.get("EUREKA_INDEX_DIR")
    if override:
        return override
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.abspath(os.path.expanduser(user_data))
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        return local_app_data or None
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return xdg
    home = os.path.expanduser("~")
    return os.path.join(home, ".cache") if home and home != "~" else None


def _is_within(child: str, parent: str) -> bool:
    try:
        child_real = os.path.normcase(os.path.realpath(child))
        parent_real = os.path.normcase(os.path.realpath(parent))
        return child_real == parent_real or child_real.startswith(parent_real + os.sep)
    except Exception:
        return False


def _query_impl(root: Path | str, ttl_s: float, sample_k: int, max_files: int,
                build_timeout_s: float, max_db_bytes: int,
                exclude: tuple = ()) -> dict:
    root_real = os.path.realpath(os.fspath(root))
    directory = index_root_dir(root_real)
    db_path = os.path.join(directory, "manifest.db")
    existed = os.path.isfile(db_path)
    exclude_sig = "|".join(sorted(exclude))

    def _rebuild_now(is_existed: bool, is_stale: bool) -> dict:
        return _rebuild(root_real, directory, db_path, is_existed, is_stale,
                        max_files, build_timeout_s, max_db_bytes, exclude)

    if not existed:
        return _rebuild_now(False, False)
    try:
        meta = _read_meta(db_path)
    except Exception as exc:
        return _response(False, True, None, "walk",
                         f"db_unreadable:{type(exc).__name__}", None)
    if not _meta_matches(meta, root_real, exclude_sig):
        return _rebuild_now(True, True)
    age = max(0.0, time.time() - _to_float(meta.get("built_at"), 0.0))
    if age >= float(ttl_s):
        return _rebuild_now(True, True)
    try:
        sample_ok = _sample_matches(db_path, root_real, int(sample_k))
    except Exception as exc:
        return _response(False, True, None, "walk",
                         f"db_unreadable:{type(exc).__name__}", None)
    if not sample_ok:
        return _rebuild_now(True, True)
    expected = _parse_expected(meta)
    if not _all_shards_ok(_read_shard_status(db_path), expected):
        return _rebuild_now(True, True)
    try:
        entries = _read_entries(db_path)
    except Exception as exc:
        return _response(False, True, None, "walk",
                         f"db_unreadable:{type(exc).__name__}", None)
    return _response(True, False, entries, "manifest", None, age)


def _rebuild(root_real: str, directory: str, db_path: str, existed: bool, stale: bool,
             max_files: int, build_timeout_s: float, max_db_bytes: int,
             exclude: tuple = ()) -> dict:
    try:
        result = _build_manifest(root_real, directory, db_path, int(max_files),
                                 float(build_timeout_s), int(max_db_bytes), tuple(exclude))
    except _ManifestBusy:
        return _response(False, stale, None, "walk", "manifest_locked", None)
    except _BudgetExceeded as exc:
        _record_failure(root_real)
        return _response(False, stale, None, "walk", f"budget:{exc}", None)
    except Exception as exc:
        _record_failure(root_real)
        source = "walk" if existed else "error"
        return _response(False, stale, None, source, f"{type(exc).__name__}: {exc}", None)
    if result.get("complete"):
        _record_success(root_real)
        return _response(True, stale, result.get("entries"), "manifest", None, 0.0)
    # 部分分片不可用：已持久化 ok 分片（供子 base 使用），但根级不 available。
    _record_failure(root_real)
    return _response(False, stale, None, "walk", "incomplete_shards", 0.0)


def _record_failure(root_real: str) -> None:
    with _BUILD_LOCK:
        count = _FAILURES.get(root_real, 0) + 1
        _FAILURES[root_real] = count
        if count >= 2:
            _DISABLED_ROOTS.add(root_real)


def _record_success(root_real: str) -> None:
    with _BUILD_LOCK:
        _FAILURES.pop(root_real, None)


# --------------------------------------------------------------- build path
def _reclaim_stale_lock(lock_path: str) -> bool:
    try:
        age = time.time() - os.path.getmtime(lock_path)
    except OSError:
        return False
    if age < STALE_LOCK_S:
        return False
    try:
        os.unlink(lock_path)
        return True
    except OSError:
        return False


def _expected_shards(root_real: str, exclude: tuple) -> list[str]:
    """顶层目录分片 + ``""``（根级散文件）。排除目录不作为分片（base 指向其中走 walk）。"""
    names: list[str] = []
    root_files = False
    try:
        with os.scandir(root_real) as iterator:
            for entry in iterator:
                if _is_link_like(entry):
                    continue
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                except OSError:
                    continue
                if is_dir:
                    if exclude and any(fnmatch.fnmatchcase(entry.name, p) for p in exclude):
                        continue
                    names.append(entry.name)
                else:
                    root_files = True
    except OSError:
        pass
    shards = sorted(names)
    if root_files:
        shards.append("")
    return shards


def _rel_posix(path: str, root_real: str) -> str:
    rel = os.path.relpath(path, root_real)
    rel = rel.replace(os.sep, "/")
    if os.altsep:
        rel = rel.replace(os.altsep, "/")
    return rel


def _scan_shard(root_real: str, shard: str, max_files: int, deadline: float,
                exclude: tuple) -> tuple[str, list[dict]]:
    """扫描单分片；超预算 -> ("over_budget", [])。ok -> 行（rel 相对 root）。"""
    rows: list[dict] = []
    count = 0
    if shard == "":
        # 根级散文件（顶层目录各自有分片，不在此递归）
        try:
            with os.scandir(root_real) as iterator:
                for entry in iterator:
                    if _is_link_like(entry):
                        continue
                    try:
                        is_dir = entry.is_dir(follow_symlinks=False)
                    except OSError:
                        continue
                    if is_dir:
                        continue
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    count += 1
                    if count > max_files:
                        raise _BudgetExceeded("max_files")
                    if (count & 511) == 0:
                        time.sleep(0)  # 周期性让出 GIL：后台构建不与前台 glob_page 争用
                    rows.append({"rel": _rel_posix(entry.path, root_real),
                                 "name": entry.name, "mtime_ns": _stat_mtime_ns(st),
                                 "size": int(st.st_size), "is_dir": False})
        except OSError:
            pass
        return ("ok", rows)
    base = os.path.join(root_real, shard)
    try:
        bst = os.stat(base, follow_symlinks=False)
    except OSError:
        return ("ok", rows)
    count += 1
    rows.append({"rel": shard, "name": shard, "mtime_ns": _stat_mtime_ns(bst),
                 "size": 0, "is_dir": True})
    stack: list[str] = [base]
    while stack:
        if time.monotonic() > deadline:
            raise _BudgetExceeded("timeout")
        current = stack.pop()
        try:
            iterator = os.scandir(current)
        except OSError:
            continue
        with iterator:
            for entry in iterator:
                if time.monotonic() > deadline:
                    raise _BudgetExceeded("timeout")
                if _is_link_like(entry):
                    continue
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                    st = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if is_dir and exclude and any(
                        fnmatch.fnmatchcase(entry.name, p) for p in exclude):
                    continue
                count += 1
                if count > max_files:
                    raise _BudgetExceeded("max_files")
                if (count & 511) == 0:
                    time.sleep(0)  # 周期性让出 GIL：后台构建不与前台 glob_page 争用
                rows.append({"rel": _rel_posix(entry.path, root_real),
                             "name": entry.name, "mtime_ns": _stat_mtime_ns(st),
                             "size": int(st.st_size), "is_dir": is_dir})
                if is_dir:
                    stack.append(entry.path)
    return ("ok", rows)


def _build_manifest(root_real: str, directory: str, db_path: str, max_files: int,
                    build_timeout_s: float, max_db_bytes: int,
                    exclude: tuple = ()) -> dict:
    os.makedirs(directory, exist_ok=True)
    lock_path = os.path.join(directory, "manifest.lock")
    _reclaim_stale_lock(lock_path)
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if _reclaim_stale_lock(lock_path):
            try:
                lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                raise _ManifestBusy()
        else:
            raise _ManifestBusy()
    tmp_path = db_path + ".tmp"
    try:
        _safe_unlink(tmp_path)
        expected = _expected_shards(root_real, exclude)
        deadline = time.monotonic() + max(0.0, float(build_timeout_s))
        conn = _db_init(tmp_path, root_real, exclude, expected)
        any_over = False
        timeout_hit = False
        try:
            for shard in expected:
                if time.monotonic() > deadline:
                    timeout_hit = True
                    break
                try:
                    status, rows = _scan_shard(root_real, shard, int(max_files),
                                               deadline, exclude)
                except _BudgetExceeded:
                    status, rows = "over_budget", []
                if status != "ok":
                    any_over = True
                conn.executemany(
                    "INSERT OR REPLACE INTO files"
                    "(path,name,mtime_ns,size,is_dir,shard) VALUES(?,?,?,?,?,?)",
                    [(r["rel"], r["name"], int(r["mtime_ns"]), int(r["size"]),
                      1 if r["is_dir"] else 0, shard) for r in rows])
                conn.execute(
                    "INSERT OR REPLACE INTO shards(shard,status,built_at,count)"
                    " VALUES(?,?,?,?)", (shard, status, time.time(), len(rows)))
                conn.commit()
            _db_set_meta(conn, "built_at", repr(time.time()))
            conn.commit()
        finally:
            conn.close()
        try:
            actual = os.path.getsize(tmp_path)
        except OSError:
            actual = 0
        if actual > int(max_db_bytes):
            raise _BudgetExceeded("db_bytes_actual")
        os.replace(tmp_path, db_path)
        shards = _read_shard_status(db_path)
        complete = (not any_over and not timeout_hit
                    and _all_shards_ok(shards, expected))
        entries = _read_entries(db_path) if complete else None
        return {"complete": bool(complete), "entries": entries}
    except _BudgetExceeded:
        _safe_unlink(tmp_path)
        raise
    except Exception:
        _safe_unlink(tmp_path)
        raise
    finally:
        try:
            os.close(lock_fd)
        except OSError:
            pass
        _safe_unlink(lock_path)


def _is_link_like(item: os.DirEntry) -> bool:
    try:
        if item.is_symlink():
            return True
    except OSError:
        pass
    is_junction = getattr(item, "is_junction", None)
    if callable(is_junction):
        try:
            if is_junction():
                return True
        except OSError:
            pass
    try:
        st = item.stat(follow_symlinks=False)
    except OSError:
        return True
    return bool(getattr(st, "st_file_attributes", 0) & _REPARSE_POINT_ATTR)


def _stat_mtime_ns(st: os.stat_result) -> int:
    value = getattr(st, "st_mtime_ns", None)
    if value is not None:
        return int(value)
    return int(st.st_mtime * 1_000_000_000)


# --------------------------------------------------------------- db helpers
def _db_init(db_path: str, root_real: str, exclude: tuple,
             expected: list[str]) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE shards(shard TEXT PRIMARY KEY, status TEXT,"
                 " built_at REAL, count INTEGER)")
    conn.execute("CREATE TABLE files(path TEXT PRIMARY KEY, name TEXT,"
                 " mtime_ns INTEGER, size INTEGER, is_dir INTEGER, shard TEXT)")
    conn.execute("CREATE INDEX idx_files_shard ON files(shard)")
    # name 索引：使 name GLOB '前缀*' / 精确名查询可走索引（WFTS T1：前缀页 O(log n)）。
    conn.execute("CREATE INDEX idx_files_name ON files(name)")
    meta = {
        "schema_version": str(MANIFEST_SCHEMA_VERSION),
        "root_realpath": root_real,
        "builder_version": MANIFEST_BUILDER_VERSION,
        "exclude_sig": "|".join(sorted(exclude)),
        "expected_shards": json.dumps(expected),
    }
    conn.executemany("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)",
                     list(meta.items()))
    conn.commit()
    return conn


def _db_set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (key, value))


def _connect_ro(db_path: str) -> sqlite3.Connection:
    try:
        uri = pathlib.Path(db_path).absolute().as_uri() + "?mode=ro"
        return sqlite3.connect(uri, uri=True)
    except Exception:
        return sqlite3.connect(db_path)


def _sql_fetch(db_path: str, query: str, args: list) -> list[tuple]:
    conn = _connect_ro(db_path)
    try:
        return conn.execute(query, args).fetchall()
    finally:
        conn.close()


def _read_meta(db_path: str) -> dict[str, str]:
    conn = _connect_ro(db_path)
    try:
        rows = conn.execute("SELECT key, value FROM meta").fetchall()
    finally:
        conn.close()
    return {str(key): str(value) for key, value in rows}


def _parse_expected(meta: dict[str, str]) -> list[str]:
    try:
        data = json.loads(meta.get("expected_shards") or "[]")
        return [str(x) for x in data] if isinstance(data, list) else []
    except Exception:
        return []


def _generation(meta: dict[str, str]) -> str | None:
    """不可变代际 id：schema/builder + built_at。无 built_at（未完成构建）→ None。"""
    built = meta.get("built_at")
    if not built:
        return None
    return "v%s:%s:%s" % (meta.get("schema_version", "?"),
                          meta.get("builder_version", "?"), str(built))


def _read_shard_status(db_path: str) -> dict[str, str]:
    try:
        rows = _sql_fetch(db_path, "SELECT shard, status FROM shards", [])
    except Exception:
        return {}
    return {str(shard): str(status) for shard, status in rows}


def _all_shards_ok(shards: dict[str, str], expected: list[str]) -> bool:
    if not expected:
        return True
    return all(shards.get(shard) == "ok" for shard in expected)


def _ready_for_base(base_rel: str, expected: list[str], shards: dict[str, str]) -> bool:
    if base_rel in ("", "."):
        return _all_shards_ok(shards, expected)
    shard = base_rel.split("/", 1)[0]
    return shards.get(shard) == "ok"


def _read_entries(db_path: str) -> list[dict]:
    conn = _connect_ro(db_path)
    try:
        rows = conn.execute(
            "SELECT path, mtime_ns, size, is_dir FROM files ORDER BY path").fetchall()
    finally:
        conn.close()
    return [{"rel": str(path), "mtime_ns": int(mtime_ns), "size": int(size),
             "is_dir": bool(is_dir)} for (path, mtime_ns, size, is_dir) in rows]


def _sample_matches(db_path: str, root_real: str, sample_k: int) -> bool:
    if sample_k <= 0:
        return True
    conn = _connect_ro(db_path)
    try:
        rows = conn.execute(
            "SELECT path, mtime_ns, size FROM files WHERE is_dir = 0"
            " ORDER BY path LIMIT ?", (int(sample_k),)).fetchall()
    finally:
        conn.close()
    for path, mtime_ns, size in rows:
        full = os.path.join(root_real, str(path).replace("/", os.sep))
        try:
            st = os.stat(full, follow_symlinks=False)
        except OSError:
            return False
        if stat.S_ISDIR(st.st_mode):
            return False
        if int(_stat_mtime_ns(st)) != int(mtime_ns):
            return False
        if int(st.st_size) != int(size):
            return False
    return True


def _meta_matches(meta: dict[str, str], root_real: str, exclude_sig: str = "") -> bool:
    if not meta:
        return False
    if meta.get("schema_version") != str(MANIFEST_SCHEMA_VERSION):
        return False
    if meta.get("builder_version") != MANIFEST_BUILDER_VERSION:
        return False
    if meta.get("exclude_sig", "") != exclude_sig:
        return False
    stored_root = meta.get("root_realpath")
    if stored_root is None:
        return False
    try:
        return os.path.normcase(os.path.realpath(stored_root)) == os.path.normcase(
            os.path.realpath(root_real))
    except Exception:
        return False


def _to_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_unlink(path: str) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


# ------------------------------------------------- glob → SQLite 谓词（保守）
def _glob_to_sql(pattern: str) -> tuple[str, list] | None:
    """把 glob 模式安全翻译为 SQLite 谓词；不可消除差异 -> None（调用方回退 walk）。

    仅翻译两类（在 ``name`` 基名上等价）：① 无 ``/`` 的整段模式；② 前导 ``**/`` 后的
    单段模式。其余（含单层 ``/``，SQLite ``*`` 会跨 ``/`` 与我们的 ``*`` 语义不符）回退。
    """
    p = pattern.strip()
    if p in ("", "**", "**/*", "*", "**/**"):
        return ("1 = 1", [])
    while p.startswith("**/"):
        p = p[3:]
    if p == "" or p == "*" or p == "**":
        return ("1 = 1", [])
    if "/" in p:
        return None  # 需要单层 `*` 语义，SQLite GLOB 无法表达
    sql_pat = p.replace("[!", "[^")  # 我们的取反 `[!..]` -> SQLite `[^..]`
    return ("name GLOB ?", [sql_pat])


# ------------------------------------------------ 非阻塞查询 + 后台低优先级构建
def _avail_mb() -> int | None:
    if os.name != "nt":
        return None
    try:
        import ctypes

        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        status = _MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullAvailPhys // (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None
    return None


def _set_low_priority() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetThreadPriority(kernel32.GetCurrentThread(), -1)
    except Exception:  # noqa: BLE001
        pass


def _build_key(root_real: str, exclude: tuple) -> str:
    return root_real + "\x00" + "|".join(sorted(exclude))


def _schedule_build(root_real: str, exclude: tuple = ()) -> None:
    key = _build_key(root_real, exclude)
    now = time.time()
    with _BUILD_LOCK:
        if key in _BUILDING or root_real in _DISABLED_ROOTS:
            return
        last = _LAST_ATTEMPT.get(key)
        if last is not None and (now - last) < BUILD_COOLDOWN_S:
            return
        _BUILDING.add(key)
        _LAST_ATTEMPT[key] = now
    try:
        thread = threading.Thread(target=_bg_build,
                                  args=(root_real, tuple(exclude), key),
                                  name="eureka-manifest-build", daemon=True)
        thread.start()
    except Exception:  # noqa: BLE001
        with _BUILD_LOCK:
            _BUILDING.discard(key)


def _bg_build(root_real: str, exclude: tuple = (), key: str | None = None) -> None:
    try:
        _set_low_priority()
        avail = _avail_mb()
        if avail is not None and avail < AVAIL_MIN_MB:
            return
        directory = index_root_dir(root_real)
        db_path = os.path.join(directory, "manifest.db")
        existed = os.path.isfile(db_path)
        _rebuild(root_real, directory, db_path, existed, True,
                 _env_max_files(), DEFAULT_BUILD_TIMEOUT_S, DEFAULT_MAX_DB_BYTES,
                 tuple(exclude))
    except Exception:  # noqa: BLE001
        pass
    finally:
        with _BUILD_LOCK:
            _BUILDING.discard(key if key is not None else _build_key(root_real, exclude))


def query_paths_nonblocking(
    root: Path | str,
    *,
    ttl_s: float = DEFAULT_TTL_S,
    sample_k: int = DEFAULT_SAMPLE_K,
    enabled: bool = True,
    exclude: tuple = (),
) -> dict:
    """**永不阻塞**：全部 shard 新鲜就绪 -> manifest；否则立即 walk + 调度后台构建。"""
    if not enabled:
        return _response(False, False, None, "disabled", None, None)
    try:
        root_real = os.path.realpath(os.fspath(root))
        exclude = tuple(exclude)
        exclude_sig = "|".join(sorted(exclude))
        if root_real in _DISABLED_ROOTS:
            return _response(False, False, None, "walk", "manifest_disabled", None)
        directory = index_root_dir(root_real)
        db_path = os.path.join(directory, "manifest.db")
        if not os.path.isfile(db_path):
            _schedule_build(root_real, exclude)
            return _response(False, False, None, "walk", "not_ready", None)
        try:
            meta = _read_meta(db_path)
        except Exception as exc:  # noqa: BLE001
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk",
                             f"db_unreadable:{type(exc).__name__}", None)
        if not _meta_matches(meta, root_real, exclude_sig):
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk", "meta_mismatch", None)
        age = max(0.0, time.time() - _to_float(meta.get("built_at"), 0.0))
        if age >= float(ttl_s):
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk", "stale", None)
        try:
            sample_ok = _sample_matches(db_path, root_real, int(sample_k))
        except Exception as exc:  # noqa: BLE001
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk",
                             f"db_unreadable:{type(exc).__name__}", None)
        if not sample_ok:
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk", "stale", None)
        expected = _parse_expected(meta)
        if not _all_shards_ok(_read_shard_status(db_path), expected):
            _schedule_build(root_real, exclude)
            return _response(False, True, None, "walk", "incomplete_shards", None)
        entries = _read_entries(db_path)
        return _response(True, False, entries, "manifest", None, age)
    except Exception as exc:  # noqa: BLE001
        return _response(False, False, None, "walk",
                         f"unexpected:{type(exc).__name__}: {exc}", None)
