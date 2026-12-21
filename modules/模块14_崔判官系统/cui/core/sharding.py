"""Sharded cold-start baseline for ``cui.core`` (f37 WP-06).

Per-shard SQLite shards plus a strict per-shard ``ShardManifest``, background
build, break-point resume and a read-side gate with five distinct values
(``ok`` / ``not_ready`` / ``timeout`` / ``failed`` / ``corrupt``).

Publication discipline (one shard): ``shard_NN.db.tmp`` -> flush + fsync ->
``os.replace`` -> ``manifest_NN.json.tmp`` -> fsync -> ``os.replace``; the
global ``manifest.json`` is published afterwards, and the previous generation
is kept read-only (``manifest.prev.json`` + ``shard_NN.prev.db``).

Standard library only; the core must never import an adapter.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Iterable, Mapping

SHARDING_VERSION = "1.0.0"
DEFAULT_SHARDS = 10
DEFAULT_BATCH = 5000
MANIFEST_E_FAILED = "CUI-E-920"
MANIFEST_E_TIMEOUT = "CUI-E-921"
MANIFEST_E_CORRUPT = "CUI-E-922"

MANIFEST_NAME = "manifest.json"
MANIFEST_PREV_NAME = "manifest.prev.json"

SHARD_STATUSES = ("pending", "building", "partial", "complete", "failed")
NOT_READY_REASONS = ("partial", "pending", "building", "missing_manifest", "no_checkpoint")

_ANCHOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
_SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_ERROR_RE = re.compile(r"^CUI-E-[0-9]{3}$")
_EMPTY_SHA256 = "sha256:" + hashlib.sha256(b"").hexdigest()

_DDL = (
    "CREATE TABLE IF NOT EXISTS rows ("
    "anchor_id TEXT PRIMARY KEY, path TEXT, body_hash TEXT, payload TEXT)"
)
_UPSERT = "INSERT OR REPLACE INTO rows(anchor_id, path, body_hash, payload) VALUES(?,?,?,?)"


class ShardingError(Exception):
    """Typed sharding failure carrying a ``CUI-E-9xx`` code."""

    def __init__(
        self,
        code: str,
        message: str = "",
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message or str(code))
        self.code = str(code)
        self.details = dict(details or {})

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"code": self.code, "message": str(self)}
        if self.details:
            out["details"] = dict(self.details)
        return out


class _Cancelled(Exception):
    def __init__(self, payload: Mapping[str, Any]) -> None:
        super().__init__("cancelled")
        self.payload = dict(payload)


def shard_id_for(anchor_id: str, shards: int = DEFAULT_SHARDS) -> str:
    """Deterministic shard key: first 32 bits of sha256(anchor_id) modulo S."""

    digest = hashlib.sha256(str(anchor_id).encode("utf-8")).hexdigest()
    return "hs:%02d" % (int(digest[:8], 16) % int(shards))


def _sid_index(shard_id: str) -> str:
    text = str(shard_id)
    if not text.startswith("hs:"):
        raise ShardingError("CUI-E-100", "invalid shard_id", {"shard_id": text})
    index = text[3:]
    if not index.isdigit():
        raise ShardingError("CUI-E-100", "invalid shard_id", {"shard_id": text})
    return index.zfill(2)


def _fsync_file(path: Path) -> None:
    with open(path, "r+b") as handle:
        os.fsync(handle.fileno())


def _file_sha256(path: Path, deadline: float | None = None) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("hash_deadline")
    return "sha256:" + digest.hexdigest()


def _sharing_violation(exc: OSError) -> bool:
    if getattr(exc, "winerror", None) in (5, 32):
        return True
    return exc.errno in (errno.EACCES, errno.EPERM, errno.EBUSY)


def _replace_with_retry(
    source: Path, target: Path, *, timeout_s: float = 10.0
) -> None:
    """Atomically replace ``target``; Windows readers may share-deny briefly."""

    deadline = time.monotonic() + max(0.0, float(timeout_s))
    delay = 0.001
    while True:
        try:
            os.replace(source, target)
            return
        except OSError as exc:
            if not _sharing_violation(exc) or time.monotonic() >= deadline:
                raise
            time.sleep(min(delay, max(0.0, deadline - time.monotonic())))
            delay = min(delay * 2.0, 0.05)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    _replace_with_retry(tmp, path)


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    _atomic_write_bytes(path, text.encode("utf-8"))


def _copy_atomic(source: Path, target: Path) -> None:
    _atomic_write_bytes(target, source.read_bytes())


def _deadline(timeout_s: float | None) -> float | None:
    if timeout_s is None:
        return None
    return time.monotonic() + max(0.0, float(timeout_s))


def _expired(deadline: float | None) -> bool:
    return deadline is not None and time.monotonic() >= deadline


def _normalize_watermark(value: Any) -> dict[str, int]:
    if not isinstance(value, Mapping):
        raise ShardingError("CUI-E-100", "input_watermark must be an object")
    try:
        q_event = int(value.get("q_event", 0))
        q_write = int(value.get("q_write", 0))
    except (TypeError, ValueError) as exc:
        raise ShardingError("CUI-E-100", "input_watermark must hold integers") from exc
    if q_event < 0 or q_write < 0:
        raise ShardingError("CUI-E-100", "input_watermark must be >= 0")
    return {"q_event": q_event, "q_write": q_write}


def _entry_problems(entry: Any) -> list[str]:
    if not isinstance(entry, Mapping):
        return ["shard entry is not an object"]
    problems: list[str] = []
    for key in (
        "shard_id",
        "generation",
        "rows",
        "max_anchor",
        "status",
        "root_hash",
        "input_watermark",
    ):
        if key not in entry:
            problems.append("missing field: %s" % key)
    if problems:
        return problems
    shard_id = entry.get("shard_id")
    if not isinstance(shard_id, str) or not shard_id or len(shard_id) > 200:
        problems.append("invalid shard_id")
    generation = entry.get("generation")
    if not isinstance(generation, int) or isinstance(generation, bool) or generation < 1:
        problems.append("invalid generation")
    rows = entry.get("rows")
    if not isinstance(rows, int) or isinstance(rows, bool) or rows < 0:
        problems.append("invalid rows")
    max_anchor = entry.get("max_anchor")
    if max_anchor is not None:
        if not isinstance(max_anchor, str) or not _ANCHOR_RE.match(max_anchor):
            problems.append("invalid max_anchor")
        elif len(max_anchor) > 200:
            problems.append("invalid max_anchor")
    status = entry.get("status")
    if status not in SHARD_STATUSES:
        problems.append("invalid status")
    root_hash = entry.get("root_hash")
    if not isinstance(root_hash, str) or not _SHA256_RE.match(root_hash):
        problems.append("invalid root_hash")
    watermark = entry.get("input_watermark")
    if not isinstance(watermark, Mapping):
        problems.append("invalid input_watermark")
    else:
        for key in ("q_event", "q_write"):
            value = watermark.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                problems.append("invalid input_watermark.%s" % key)
        extra = set(watermark) - {"q_event", "q_write"}
        if extra:
            problems.append("unexpected input_watermark keys")
    if status == "failed":
        code = entry.get("error_code")
        if not isinstance(code, str) or not _ERROR_RE.match(code):
            problems.append("failed shard requires error_code")
    if status == "pending":
        if rows != 0:
            problems.append("pending shard must have rows=0")
        if max_anchor is not None:
            problems.append("pending shard must have max_anchor=null")
    return problems


def _manifest_problems(data: Any) -> list[str]:
    if not isinstance(data, Mapping):
        return ["manifest is not an object"]
    problems: list[str] = []
    generation = data.get("generation")
    if not isinstance(generation, int) or isinstance(generation, bool) or generation < 1:
        problems.append("invalid generation")
    watermark = data.get("input_watermark")
    if not isinstance(watermark, Mapping):
        problems.append("invalid input_watermark")
    else:
        for key in ("q_event", "q_write"):
            value = watermark.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                problems.append("invalid input_watermark.%s" % key)
    shards = data.get("shards")
    if not isinstance(shards, list):
        problems.append("invalid shards")
        return problems
    seen: set[str] = set()
    for entry in shards:
        problems.extend(_entry_problems(entry))
        if isinstance(entry, Mapping):
            shard_id = entry.get("shard_id")
            if isinstance(shard_id, str):
                if shard_id in seen:
                    problems.append("duplicate shard_id: %s" % shard_id)
                seen.add(shard_id)
    return problems


def _load_manifest_file(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ShardingError(
            MANIFEST_E_CORRUPT,
            "cannot parse manifest: %s" % exc,
            {"problems": ["parse error: %s" % exc], "path": str(path)},
        ) from exc
    problems = _manifest_problems(data)
    if problems:
        raise ShardingError(
            MANIFEST_E_CORRUPT,
            "invalid manifest",
            {"problems": problems, "path": str(path)},
        )
    return dict(data)


def _load_manifest_for_read(root: Path) -> tuple[dict[str, Any] | None, bool, bool]:
    current = root / MANIFEST_NAME
    prev = root / MANIFEST_PREV_NAME
    problems: list[str] = []
    if current.exists():
        try:
            return _load_manifest_file(current), False, False
        except ShardingError as exc:
            problems.extend(exc.details.get("problems") or [str(exc)])
    if prev.exists():
        try:
            return _load_manifest_file(prev), True, False
        except ShardingError as exc:
            problems.extend(exc.details.get("problems") or [str(exc)])
    if problems:
        raise ShardingError(
            MANIFEST_E_CORRUPT,
            "global manifest unreadable",
            {"problems": problems},
        )
    return None, False, True


def _find_entry(manifest: Mapping[str, Any], shard_id: str) -> dict[str, Any] | None:
    target = str(shard_id)
    for entry in manifest.get("shards", []):
        if str(entry.get("shard_id")) == target:
            return dict(entry)
    return None


def _group_rows(
    rows: Iterable[Mapping[str, Any]], shards: int
) -> tuple[dict[str, dict[str, dict[str, Any]]], int, int]:
    grouped: dict[str, dict[str, dict[str, Any]]] = {
        "hs:%02d" % index: {} for index in range(int(shards))
    }
    total = 0
    for raw in rows:
        if not isinstance(raw, Mapping):
            raise ShardingError("CUI-E-100", "row must be an object")
        row = dict(raw)
        anchor_id = row.get("anchor_id")
        if not isinstance(anchor_id, str) or not anchor_id:
            raise ShardingError("CUI-E-100", "row.anchor_id is required")
        if len(anchor_id) > 200 or not _ANCHOR_RE.match(anchor_id):
            raise ShardingError("CUI-E-100", "invalid anchor_id", {"anchor_id": anchor_id})
        grouped[shard_id_for(anchor_id, shards)][anchor_id] = row
        total += 1
    unique = sum(len(bucket) for bucket in grouped.values())
    return grouped, total, unique


def _row_payload(row: Mapping[str, Any]) -> str:
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class ShardedBaseline:
    """Owns shard construction, atomic publication, resume and background build."""

    def __init__(
        self,
        root: str | Path,
        *,
        shards: int = DEFAULT_SHARDS,
        batch: int = DEFAULT_BATCH,
    ) -> None:
        if int(shards) < 1:
            raise ShardingError("CUI-E-100", "shards must be >= 1", {"shards": shards})
        if int(batch) < 1:
            raise ShardingError("CUI-E-100", "batch must be >= 1", {"batch": batch})
        self._root = Path(root)
        self._shards = int(shards)
        self._batch = int(batch)
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._cancel_requested = False
        self._thread: threading.Thread | None = None
        self._busy = False
        self._closed = False
        self._state = "idle"
        self._generation = 0
        self._watermark: dict[str, int] = {"q_event": 0, "q_write": 0}
        self._entries: list[dict[str, Any]] = []
        self._result: dict[str, Any] | None = None
        self._current_shard: str | None = None
        self._prev_done = False
        self._prev_generation: int | None = None

    # ------------------------------------------------------------- paths
    def _db_path(self, shard_id: str) -> Path:
        return self._root / ("shard_%s.db" % _sid_index(shard_id))

    def _prev_db_path(self, shard_id: str) -> Path:
        return self._root / ("shard_%s.prev.db" % _sid_index(shard_id))

    def _shard_manifest_path(self, shard_id: str) -> Path:
        return self._root / ("manifest_%s.json" % _sid_index(shard_id))

    # ------------------------------------------------------------- public
    def build(
        self,
        rows: Iterable[Mapping[str, Any]],
        *,
        generation: int | None = None,
        input_watermark: Mapping[str, int] | None = None,
        resume: bool = False,
    ) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                raise ShardingError("CUI-E-100", "baseline is closed")
            if self._busy:
                raise ShardingError("CUI-E-100", "build already running")
            if self._cancel_requested:
                self._cancel_requested = False
                self._stop_event.clear()
                self._discard(cancelled=True)
                result = self._result or {}
                return result
            self._busy = True
            self._stop_event.clear()
        started = time.perf_counter()
        try:
            result = self._run_build(
                rows,
                generation=generation,
                input_watermark=input_watermark,
                resume=resume,
                started=started,
            )
            return result
        finally:
            with self._lock:
                self._busy = False
                self._current_shard = None

    def start(self, rows: Iterable[Mapping[str, Any]], **kwargs: Any) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                raise ShardingError("CUI-E-100", "baseline is closed")
            if self._busy:
                raise ShardingError("CUI-E-100", "build already running")
            self._cancel_requested = False
            self._stop_event.clear()
            self._state = "building"
            self._result = None
            self._busy = True
            thread = threading.Thread(
                target=self._thread_main,
                args=(rows, kwargs),
                name="cui-sharding-build",
                daemon=True,
            )
            self._thread = thread
        thread.start()
        return self.status()

    def wait(self, timeout: float | None = None) -> dict[str, Any]:
        with self._lock:
            thread = self._thread
        if thread is not None:
            thread.join(timeout)
            if thread.is_alive():
                snapshot = self.status()
                snapshot["status"] = "timeout"
                snapshot["timed_out"] = True
                return snapshot
        return self.status()

    def cancel(self) -> None:
        with self._lock:
            self._cancel_requested = True
            self._stop_event.set()

    def status(self) -> dict[str, Any]:
        with self._lock:
            snapshot = {
                "state": self._state,
                "status": self._state,
                "generation": self._generation,
                "input_watermark": dict(self._watermark),
                "shards": self._shards,
                "shards_total": self._shards,
                "shards_complete": sum(
                    1 for entry in self._entries if entry.get("status") == "complete"
                ),
                "rows": sum(int(entry.get("rows") or 0) for entry in self._entries),
                "busy": self._busy,
                "closed": self._closed,
                "current_shard": self._current_shard,
                "manifest": [dict(entry) for entry in self._entries],
            }
            if self._result is not None:
                snapshot["last_result"] = dict(self._result)
            return snapshot

    def manifest(self) -> list[dict[str, Any]]:
        with self._lock:
            if self._entries:
                return [dict(entry) for entry in self._entries]
        path = self._root / MANIFEST_NAME
        if not path.exists():
            return []
        try:
            manifest = _load_manifest_file(path)
        except ShardingError:
            return []
        return [dict(entry) for entry in manifest.get("shards", [])]

    def close(self) -> None:
        self.cancel()
        with self._lock:
            thread = self._thread
            self._closed = True
        if thread is not None:
            thread.join(5.0)

    # ------------------------------------------------------------ internal
    def _thread_main(self, rows: Iterable[Mapping[str, Any]], kwargs: dict[str, Any]) -> None:
        started = time.perf_counter()
        try:
            unknown = set(kwargs) - {"generation", "input_watermark", "resume"}
            if unknown:
                raise ShardingError(
                    "CUI-E-100", "unknown build options", {"options": sorted(unknown)}
                )
            self._run_build(
                rows,
                generation=kwargs.get("generation"),
                input_watermark=kwargs.get("input_watermark"),
                resume=bool(kwargs.get("resume", False)),
                started=started,
            )
        except ShardingError as exc:
            with self._lock:
                self._state = "failed"
                self._result = {
                    "status": "failed",
                    "state": "failed",
                    "error_code": exc.code,
                    "error": exc.to_dict(),
                    "generation": self._generation,
                    "input_watermark": dict(self._watermark),
                    "shards": self._shards,
                    "rows": sum(int(entry.get("rows") or 0) for entry in self._entries),
                    "unique": 0,
                    "duplicates": 0,
                    "resume_used": False,
                    "manifest": [dict(entry) for entry in self._entries],
                }
        except Exception as exc:  # noqa: BLE001
            with self._lock:
                self._state = "failed"
                self._result = {
                    "status": "failed",
                    "state": "failed",
                    "error_code": MANIFEST_E_FAILED,
                    "error": {"code": MANIFEST_E_FAILED, "message": str(exc)},
                    "generation": self._generation,
                    "input_watermark": dict(self._watermark),
                    "shards": self._shards,
                    "rows": sum(int(entry.get("rows") or 0) for entry in self._entries),
                    "unique": 0,
                    "duplicates": 0,
                    "resume_used": False,
                    "manifest": [dict(entry) for entry in self._entries],
                }
        finally:
            with self._lock:
                self._busy = False
                self._current_shard = None
                if self._state == "building":
                    self._state = "partial"

    def _discard(self, *, cancelled: bool = False) -> None:
        with self._lock:
            self._state = "cancelled" if cancelled else "idle"
            self._result = {
                "status": self._state,
                "state": self._state,
                "generation": self._generation,
                "input_watermark": dict(self._watermark),
                "shards": self._shards,
                "rows": 0,
                "unique": 0,
                "duplicates": 0,
                "resume_used": False,
                "manifest": [dict(entry) for entry in self._entries],
            }

    def _run_build(
        self,
        rows: Iterable[Mapping[str, Any]],
        *,
        generation: int | None,
        input_watermark: Mapping[str, int] | None,
        resume: bool,
        started: float,
    ) -> dict[str, Any]:
        grouped, total_input, unique_input = _group_rows(rows, self._shards)
        existing: dict[str, Any] | None = None
        path = self._root / MANIFEST_NAME
        if path.exists():
            try:
                existing = _load_manifest_file(path)
            except ShardingError:
                existing = None
        gen, watermark, resume_used, reusable = self._plan(
            existing, generation, input_watermark, resume
        )
        with self._lock:
            self._generation = gen
            self._watermark = dict(watermark)
            self._state = "building"
            self._result = None
            self._entries = self._initial_entries(reusable)
            self._prev_done = False
            self._prev_generation = (
                int(existing["generation"])
                if existing is not None and int(existing["generation"]) != gen
                else None
            )
        self._root.mkdir(parents=True, exist_ok=True)
        if self._prev_generation is not None:
            self._preserve_previous_generation(existing)
        self._publish_global()
        cancelled = False
        failed_code: str | None = None
        for shard_id in [entry["shard_id"] for entry in list(self._entries)]:
            with self._lock:
                entry = self._entry(shard_id)
                if entry is None:
                    continue
                if entry.get("status") == "complete":
                    continue
                entry["status"] = "building"
                entry["rows"] = 0
                entry["max_anchor"] = None
                entry["root_hash"] = _EMPTY_SHA256
                entry.pop("error_code", None)
                self._current_shard = shard_id
            self._publish_global()
            try:
                info = self._build_shard_db(shard_id, grouped[shard_id])
            except _Cancelled as exc:
                with self._lock:
                    entry = self._entry(shard_id)
                    if entry is not None:
                        entry["status"] = "partial"
                        entry["rows"] = int(exc.payload.get("rows") or 0)
                        entry["max_anchor"] = exc.payload.get("max_anchor")
                        entry.pop("error_code", None)
                self._write_shard_manifest(shard_id)
                self._publish_global()
                cancelled = True
                break
            except ShardingError as exc:
                with self._lock:
                    entry = self._entry(shard_id)
                    if entry is not None:
                        entry["status"] = "failed"
                        entry["error_code"] = (
                            exc.code if _ERROR_RE.match(exc.code) else MANIFEST_E_FAILED
                        )
                failed_code = failed_code or (exc.code if _ERROR_RE.match(exc.code) else MANIFEST_E_FAILED)
                self._write_shard_manifest(shard_id)
                self._publish_global()
                continue
            except Exception:  # noqa: BLE001
                with self._lock:
                    entry = self._entry(shard_id)
                    if entry is not None:
                        entry["status"] = "failed"
                        entry["error_code"] = MANIFEST_E_FAILED
                failed_code = failed_code or MANIFEST_E_FAILED
                self._write_shard_manifest(shard_id)
                self._publish_global()
                continue
            with self._lock:
                entry = self._entry(shard_id)
                if entry is not None:
                    entry["status"] = "complete"
                    entry["rows"] = int(info["rows"])
                    entry["max_anchor"] = info["max_anchor"]
                    entry["root_hash"] = str(info["root_hash"])
                    entry.pop("error_code", None)
            self._write_shard_manifest(shard_id)
            self._publish_global()
        with self._lock:
            entries = [dict(entry) for entry in self._entries]
            statuses = [str(entry.get("status")) for entry in entries]
            if cancelled:
                status = "cancelled"
            elif any(status_ == "failed" for status_ in statuses):
                status = "failed"
            elif all(status_ == "complete" for status_ in statuses):
                status = "complete"
            else:
                status = "partial"
            rows_total = sum(int(entry.get("rows") or 0) for entry in entries)
            result: dict[str, Any] = {
                "status": status,
                "state": status,
                "generation": gen,
                "input_watermark": dict(watermark),
                "shards": self._shards,
                "shards_complete": sum(1 for value in statuses if value == "complete"),
                "rows": rows_total,
                "unique": unique_input,
                "duplicates": max(0, total_input - unique_input),
                "resume_used": bool(resume_used),
                "elapsed_s": round(time.perf_counter() - started, 6),
                "manifest": entries,
            }
            if failed_code is not None:
                result["error_code"] = failed_code
            self._state = status
            self._result = result
            self._current_shard = None
            return dict(result)

    def _plan(
        self,
        existing: Mapping[str, Any] | None,
        generation: int | None,
        input_watermark: Mapping[str, int] | None,
        resume: bool,
    ) -> tuple[int, dict[str, int], bool, dict[str, dict[str, Any]]]:
        if generation is not None:
            try:
                requested = int(generation)
            except (TypeError, ValueError) as exc:
                raise ShardingError("CUI-E-100", "invalid generation") from exc
            if requested < 1:
                raise ShardingError("CUI-E-100", "generation must be >= 1")
        else:
            requested = None
        watermark = (
            _normalize_watermark(input_watermark)
            if input_watermark is not None
            else None
        )
        if existing is None:
            gen = requested or 1
            return gen, watermark or {"q_event": 0, "q_write": 0}, False, {}
        base_gen = int(existing["generation"])
        base_watermark = _normalize_watermark(existing["input_watermark"])
        candidate_gen = base_gen if requested is None else requested
        candidate_watermark = watermark or base_watermark
        consistent = (
            candidate_gen == base_gen
            and candidate_watermark == base_watermark
            and len(existing.get("shards", [])) == self._shards
        )
        if resume and consistent:
            reusable: dict[str, dict[str, Any]] = {}
            for entry in existing.get("shards", []):
                if entry.get("status") != "complete":
                    continue
                if self._shard_matches(entry, candidate_gen, candidate_watermark):
                    reusable[str(entry["shard_id"])] = dict(entry)
            return candidate_gen, candidate_watermark, True, reusable
        gen = candidate_gen
        if gen <= base_gen:
            gen = base_gen + 1
        return gen, candidate_watermark, False, {}

    def _initial_entries(
        self,
        reusable: Mapping[str, Mapping[str, Any]],
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        reused = {str(key): dict(value) for key, value in reusable.items()}
        for index in range(self._shards):
            shard_id = "hs:%02d" % index
            if shard_id in reused:
                out.append(reused[shard_id])
                continue
            out.append(
                {
                    "shard_id": shard_id,
                    "generation": self._generation,
                    "rows": 0,
                    "max_anchor": None,
                    "status": "pending",
                    "root_hash": _EMPTY_SHA256,
                    "input_watermark": dict(self._watermark),
                }
            )
        return out

    def _entry(self, shard_id: str) -> dict[str, Any] | None:
        for entry in self._entries:
            if entry.get("shard_id") == shard_id:
                return entry
        return None

    def _shard_matches(
        self,
        entry: Mapping[str, Any],
        generation: int,
        watermark: Mapping[str, int],
    ) -> bool:
        if entry.get("generation") != generation:
            return False
        if dict(entry.get("input_watermark") or {}) != dict(watermark):
            return False
        db = self._db_path(str(entry["shard_id"]))
        if not db.exists():
            return False
        try:
            return _file_sha256(db) == entry.get("root_hash")
        except OSError:
            return False

    def _build_shard_db(
        self, shard_id: str, rows: Mapping[str, Mapping[str, Any]]
    ) -> dict[str, Any]:
        db = self._db_path(shard_id)
        tmp = Path(str(db) + ".tmp")
        if tmp.exists():
            tmp.unlink()
        written = 0
        max_written: str | None = None
        connection = sqlite3.connect(str(tmp), timeout=30.0)
        try:
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.execute("PRAGMA temp_store=MEMORY")
            connection.execute(_DDL)
            pending: list[tuple[str, str, str, str]] = []
            for anchor_id in sorted(rows):
                row = rows[anchor_id]
                pending.append(
                    (
                        anchor_id,
                        str(row.get("path") or ""),
                        str(row.get("body_hash") or ""),
                        _row_payload(row),
                    )
                )
                if len(pending) >= self._batch:
                    connection.executemany(_UPSERT, pending)
                    connection.commit()
                    written += len(pending)
                    max_written = pending[-1][0]
                    pending.clear()
                    if self._stop_event.is_set():
                        raise _Cancelled({"rows": written, "max_anchor": max_written})
            if pending:
                connection.executemany(_UPSERT, pending)
                connection.commit()
                written += len(pending)
                max_written = pending[-1][0]
                pending.clear()
            if self._stop_event.is_set():
                raise _Cancelled({"rows": written, "max_anchor": max_written})
        finally:
            connection.close()
        _fsync_file(tmp)
        root_hash = _file_sha256(tmp)
        _replace_with_retry(tmp, db)
        return {
            "rows": written,
            "max_anchor": max_written,
            "root_hash": root_hash,
        }

    def _preserve_previous_generation(self, previous: Mapping[str, Any] | None) -> None:
        if previous is None:
            return
        for entry in previous.get("shards", []):
            if entry.get("status") != "complete":
                continue
            shard_id = str(entry.get("shard_id"))
            current = self._db_path(shard_id)
            prev = self._prev_db_path(shard_id)
            try:
                if prev.exists() and _file_sha256(prev) == entry.get("root_hash"):
                    continue
                if not current.exists():
                    continue
                if _file_sha256(current) != entry.get("root_hash"):
                    continue
                _copy_atomic(current, prev)
            except OSError:
                continue

    def _write_shard_manifest(self, shard_id: str) -> None:
        with self._lock:
            entry = self._entry(shard_id)
            if entry is None:
                return
            payload = dict(entry)
        _atomic_write_json(self._shard_manifest_path(shard_id), payload)

    def _publish_global(self) -> None:
        root = self._root
        current = root / MANIFEST_NAME
        prev = root / MANIFEST_PREV_NAME
        with self._lock:
            payload = {
                "generation": self._generation,
                "input_watermark": dict(self._watermark),
                "shards": [dict(entry) for entry in self._entries],
            }
            copy_prev = (
                not self._prev_done
                and self._prev_generation is not None
                and current.exists()
            )
            if copy_prev:
                self._prev_done = True
        if copy_prev:
            try:
                _copy_atomic(current, prev)
            except OSError:
                pass
        _atomic_write_json(current, payload)


class ShardReader:
    """Read-side gate over a sharded baseline (five explicit values)."""

    def __init__(self, root: str | Path) -> None:
        self._root = Path(root)
        self._last_fallback_used = False

    @property
    def last_fallback_used(self) -> bool:
        return self._last_fallback_used

    def read_shard(
        self,
        shard_id: str,
        *,
        timeout_s: float | None = None,
        with_items: bool = False,
    ) -> dict[str, Any]:
        deadline = _deadline(timeout_s)
        if _expired(deadline):
            self._last_fallback_used = False
            return {"state": "timeout"}
        try:
            manifest, fallback, missing = self._manifest()
        except ShardingError as exc:
            self._last_fallback_used = False
            return {"state": "corrupt", "evidence": self._evidence(exc)}
        self._last_fallback_used = fallback
        if missing:
            return {
                "state": "not_ready",
                "reason": "missing_manifest",
                "shard_id": str(shard_id),
            }
        entry = _find_entry(manifest or {}, shard_id)
        if entry is None:
            return {
                "state": "not_ready",
                "reason": "no_checkpoint",
                "shard_id": str(shard_id),
            }
        return self._read_entry(entry, deadline, fallback, with_items=with_items)

    def read_all(self, *, timeout_s: float | None = None) -> dict[str, Any]:
        deadline = _deadline(timeout_s)
        if _expired(deadline):
            return {
                "items": [],
                "coverage": {
                    "state": "partial",
                    "missing_shards": [],
                    "not_ready_count": 0,
                    "timeout_count": 1,
                    "complete_shard_count": 0,
                },
                "status": "timeout",
                "fallback_used": False,
            }
        try:
            manifest, fallback, missing = self._manifest()
        except ShardingError as exc:
            return {
                "items": [],
                "coverage": {
                    "state": "partial",
                    "missing_shards": ["manifest"],
                    "not_ready_count": 0,
                    "timeout_count": 0,
                    "complete_shard_count": 0,
                },
                "status": "corrupt",
                "fallback_used": False,
                "evidence": self._evidence(exc),
            }
        self._last_fallback_used = fallback
        if missing:
            return {
                "items": [],
                "coverage": {
                    "state": "partial",
                    "missing_shards": ["manifest"],
                    "not_ready_count": 0,
                    "timeout_count": 0,
                    "complete_shard_count": 0,
                },
                "status": "not_ready",
                "fallback_used": False,
            }
        items: list[dict[str, Any]] = []
        missing_shards: list[str] = []
        not_ready_count = 0
        timeout_count = 0
        complete_count = 0
        corrupt: list[str] = []
        failed = False
        for entry in (manifest or {}).get("shards", []):
            shard_id = str(entry.get("shard_id"))
            result = self._read_entry(entry, deadline, fallback, with_items=True)
            state = result.get("state")
            if state == "ok":
                complete_count += 1
                items.extend(result.get("items") or [])
            elif state == "not_ready":
                not_ready_count += 1
            elif state == "timeout":
                timeout_count += 1
            elif state == "failed":
                failed = True
                missing_shards.append(shard_id)
            elif state == "corrupt":
                corrupt.extend(result.get("evidence") or [shard_id])
                missing_shards.append(shard_id)
        total = len((manifest or {}).get("shards", []))
        coverage_state = (
            "complete"
            if complete_count == total and not not_ready_count and not timeout_count and not missing_shards
            else "partial"
        )
        if corrupt:
            status = "corrupt"
        elif failed:
            status = "failed"
        elif timeout_count:
            status = "timeout"
        elif not_ready_count or missing_shards or coverage_state != "complete":
            status = "not_ready"
        else:
            status = "ok"
        out: dict[str, Any] = {
            "items": items,
            "coverage": {
                "state": coverage_state,
                "missing_shards": missing_shards,
                "not_ready_count": not_ready_count,
                "timeout_count": timeout_count,
                "complete_shard_count": complete_count,
            },
            "status": status,
            "fallback_used": fallback,
        }
        if corrupt:
            out["evidence"] = corrupt
        return out

    def coverage(self, *, timeout_s: float | None = None) -> dict[str, Any]:
        deadline = _deadline(timeout_s)
        if _expired(deadline):
            return {
                "state": "partial",
                "missing_shards": [],
                "not_ready_count": 0,
                "timeout_count": 1,
                "complete_shard_count": 0,
                "status": "timeout",
                "fallback_used": False,
            }
        try:
            manifest, fallback, missing = self._manifest()
        except ShardingError as exc:
            return {
                "state": "partial",
                "missing_shards": ["manifest"],
                "not_ready_count": 0,
                "timeout_count": 0,
                "complete_shard_count": 0,
                "status": "corrupt",
                "fallback_used": False,
                "evidence": self._evidence(exc),
            }
        self._last_fallback_used = fallback
        if missing:
            return {
                "state": "partial",
                "missing_shards": ["manifest"],
                "not_ready_count": 0,
                "timeout_count": 0,
                "complete_shard_count": 0,
                "status": "not_ready",
                "fallback_used": False,
            }
        missing_shards: list[str] = []
        not_ready_count = 0
        timeout_count = 0
        complete_count = 0
        corrupt: list[str] = []
        failed = False
        for entry in (manifest or {}).get("shards", []):
            shard_id = str(entry.get("shard_id"))
            result = self._read_entry(entry, deadline, fallback, with_items=False)
            state = result.get("state")
            if state == "ok":
                complete_count += 1
            elif state == "not_ready":
                not_ready_count += 1
            elif state == "timeout":
                timeout_count += 1
            elif state == "failed":
                failed = True
                missing_shards.append(shard_id)
            elif state == "corrupt":
                corrupt.extend(result.get("evidence") or [shard_id])
                missing_shards.append(shard_id)
        total = len((manifest or {}).get("shards", []))
        state = (
            "complete"
            if complete_count == total and not not_ready_count and not timeout_count and not missing_shards
            else "partial"
        )
        if corrupt:
            status = "corrupt"
        elif failed:
            status = "failed"
        elif timeout_count:
            status = "timeout"
        elif not_ready_count or missing_shards or state != "complete":
            status = "not_ready"
        else:
            status = "ok"
        out: dict[str, Any] = {
            "state": state,
            "missing_shards": missing_shards,
            "not_ready_count": not_ready_count,
            "timeout_count": timeout_count,
            "complete_shard_count": complete_count,
            "status": status,
            "fallback_used": fallback,
        }
        if corrupt:
            out["evidence"] = corrupt
        return out

    def is_confirmed_empty(self, result: Mapping[str, Any]) -> bool:
        if not isinstance(result, Mapping):
            return False
        if "coverage" not in result:
            return result.get("state") == "ok" and int(result.get("rows") or 0) == 0
        items = result.get("items")
        if not isinstance(items, list) or items:
            return False
        coverage = result.get("coverage") or {}
        if not isinstance(coverage, Mapping):
            return False
        if coverage.get("state") != "complete" or result.get("status") != "ok":
            return False
        if int(coverage.get("not_ready_count") or 0) or int(coverage.get("timeout_count") or 0):
            return False
        return not list(coverage.get("missing_shards") or [])

    def close(self) -> None:
        self._last_fallback_used = False

    # ------------------------------------------------------------ internal
    def _db_path(self, shard_id: str) -> Path:
        return self._root / ("shard_%s.db" % _sid_index(shard_id))

    def _prev_db_path(self, shard_id: str) -> Path:
        return self._root / ("shard_%s.prev.db" % _sid_index(shard_id))

    def _manifest(self) -> tuple[dict[str, Any] | None, bool, bool]:
        return _load_manifest_for_read(self._root)

    @staticmethod
    def _evidence(exc: ShardingError) -> list[str]:
        problems = list(exc.details.get("problems") or [])
        evidence = [str(exc)] if str(exc) else []
        evidence.extend(str(problem) for problem in problems if problem not in evidence)
        return evidence or [str(exc.code or MANIFEST_E_CORRUPT)]

    def _read_entry(
        self,
        entry: Mapping[str, Any],
        deadline: float | None,
        fallback: bool,
        *,
        with_items: bool,
    ) -> dict[str, Any]:
        shard_id = str(entry.get("shard_id"))
        if _expired(deadline):
            return {"state": "timeout"}
        status = entry.get("status")
        if status == "failed":
            return {"state": "failed", "error_code": str(entry.get("error_code") or MANIFEST_E_FAILED)}
        if status in ("pending", "building", "partial"):
            return {"state": "not_ready", "reason": str(status), "shard_id": shard_id}
        db = self._resolve_db(entry, fallback, deadline)
        if db is None:
            return {"state": "timeout"}
        if not db.exists():
            tmp = Path(str(self._db_path(shard_id)) + ".tmp")
            if tmp.exists():
                return {"state": "not_ready", "reason": "partial", "shard_id": shard_id}
            return {
                "state": "corrupt",
                "evidence": ["complete shard has no final db: %s" % db.name],
            }
        try:
            actual = _file_sha256(db, deadline)
        except TimeoutError:
            return {"state": "timeout"}
        except OSError as exc:
            return {"state": "corrupt", "evidence": ["cannot read shard db: %s" % exc]}
        if actual != entry.get("root_hash"):
            return {
                "state": "corrupt",
                "evidence": [
                    "root_hash mismatch for %s: manifest=%s actual=%s"
                    % (shard_id, entry.get("root_hash"), actual)
                ],
            }
        try:
            connection = sqlite3.connect(
                "file:%s?mode=ro" % db.as_posix(), uri=True, timeout=5.0
            )
            connection.row_factory = sqlite3.Row
            try:
                rows = connection.execute(
                    "SELECT anchor_id, payload FROM rows ORDER BY anchor_id"
                ).fetchall()
            finally:
                connection.close()
        except sqlite3.Error as exc:
            return {"state": "corrupt", "evidence": ["cannot open shard db: %s" % exc]}
        if _expired(deadline):
            return {"state": "timeout"}
        if int(entry.get("rows") or 0) != len(rows):
            return {
                "state": "corrupt",
                "evidence": [
                    "row count mismatch for %s: manifest=%s actual=%s"
                    % (shard_id, entry.get("rows"), len(rows))
                ],
            }
        if not with_items:
            return {"state": "ok", "rows": len(rows)}
        items: list[dict[str, Any]] = []
        for row in rows:
            try:
                payload = json.loads(row["payload"])
            except (TypeError, ValueError) as exc:
                return {
                    "state": "corrupt",
                    "evidence": ["shard %s holds an undecodable row: %s" % (shard_id, exc)],
                }
            if not isinstance(payload, dict):
                return {
                    "state": "corrupt",
                    "evidence": ["shard %s holds a non-object row" % shard_id],
                }
            items.append(payload)
        return {"state": "ok", "rows": len(items), "items": items}

    def _resolve_db(
        self, entry: Mapping[str, Any], fallback: bool, deadline: float | None
    ) -> Path | None:
        db = self._db_path(str(entry.get("shard_id")))
        if not fallback:
            return db
        try:
            if db.exists() and _file_sha256(db, deadline) == entry.get("root_hash"):
                return db
        except TimeoutError:
            return None
        except OSError:
            pass
        prev = self._prev_db_path(str(entry.get("shard_id")))
        if prev.exists():
            return prev
        return db


__all__ = [
    "SHARDING_VERSION",
    "DEFAULT_SHARDS",
    "DEFAULT_BATCH",
    "MANIFEST_E_FAILED",
    "MANIFEST_E_TIMEOUT",
    "MANIFEST_E_CORRUPT",
    "MANIFEST_NAME",
    "MANIFEST_PREV_NAME",
    "SHARD_STATUSES",
    "NOT_READY_REASONS",
    "ShardingError",
    "ShardedBaseline",
    "ShardReader",
    "shard_id_for",
]
