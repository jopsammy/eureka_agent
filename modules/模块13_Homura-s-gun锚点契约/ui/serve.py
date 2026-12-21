"""Local static harness for the Homura-s-gun UI (stdlib only).

Serves the **repository root** so both the product page and its repo-relative
document links resolve:

    python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
    # http://127.0.0.1:8779/  ->  302 to the product page
    # http://127.0.0.1:8779/modules/<module>/ui/index.html  ->  302 to the product page

V2a adds two local endpoints:

    GET  /api/summary   -> counts / timestamp / critical clusters for the trigger
                           (v3: claims/global/unclosed/archive/rings/archive_band)
    POST /api/refresh   -> single-flight run of ui/real_snapshot.py --quiet
    GET  /api/refresh   -> current / last refresh job state

V3.2/W2 adds a read-only live proxy (opt-in via `?source=prokaryon`):

    GET  /api/hsg/snapshot -> transparent proxy of the bridge's
                              GET /api/hsg/snapshot (query incl. session_id
                              is forwarded; 2s timeout; no-store; no cache;
                              upstream 5xx bodies pass through unchanged)

The static `/api/summary` + `./data/real_snapshot.json` behaviour is schema-aware;
the bridge defaults to `http://127.0.0.1:8781` and can be overridden with
`--bridge-url` or `EUREKA_HSG_BRIDGE_URL`.

V3.3 adds three-lens support: `hsg-real-snapshot/v3` (135 claims) is accepted and
`/api/summary` projects `claims / global / unclosed / archive / rings / archive_band`
from `counts` + `lens` + `members` only. v3 output never contains
`active` / `settled` / `conflict`, and never reads `state_counts` or `clusters`.
The v1/v2 legacy projection below is kept byte-for-byte for regression.

Local only (127.0.0.1), no upload, no external dependency, no-store.
"""

from __future__ import annotations

import argparse
import atexit
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Mapping
from urllib import error as urlerror
from urllib import request as urlrequest
from urllib.parse import parse_qs, quote, urlsplit

MODULE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]  # d:\eureka_agent
_MODULES_DIR = REPO_ROOT / "modules"
if str(_MODULES_DIR) not in sys.path:
    sys.path.insert(0, str(_MODULES_DIR))
MODULE_SEGMENT = quote(MODULE_DIR.name)
PRODUCT_PATH = f"/modules/{MODULE_SEGMENT}/ui/constellation.html"
H10_PATH = f"/modules/{MODULE_SEGMENT}/ui/index.html"
REDIRECT_PATHS = frozenset({"/", H10_PATH})

PRODUCER = MODULE_DIR / "ui" / "real_snapshot.py"


def _resolve_hsg_data_dir() -> Path:
    raw = str(os.environ.get("EUREKA_HSG_DATA_DIR") or "").strip()
    return Path(raw).expanduser() if raw else MODULE_DIR / "ui" / "data"


HSG_DATA_DIR = _resolve_hsg_data_dir()
SNAPSHOT_TEMPLATE = MODULE_DIR / "ui" / "data" / "real_snapshot.json"
SNAPSHOT = HSG_DATA_DIR / "real_snapshot.json"
REPO_CACHE_DIR = HSG_DATA_DIR / "repos"
REPO_FP_SCHEMA = "hsg-repo-fingerprint/v1"
REPO_FP_MAX_FILES = 512
REPO_FP_MAX_WALK_ENTRIES = 4096
REPO_FP_FILE_HASH_LIMIT = 512 * 1024
REPO_FP_TOTAL_HASH_LIMIT = 8 * 1024 * 1024
REPO_PRODUCE_TIMEOUT_S = 60
MAX_PREVIEW_BYTES = 4 * 1024 * 1024
REFRESH_TIMEOUT_S = 120
ALLOWED_SNAPSHOT_SCHEMAS = frozenset(
    {"hsg-real-snapshot/v1", "hsg-real-snapshot/v2", "hsg-real-snapshot/v3"}
)
SCHEMA_V3 = "hsg-real-snapshot/v3"
TAIL_BYTES = 4096
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

SERVER_DEFAULT_PORT = 8779
SERVER_PORT = SERVER_DEFAULT_PORT

DEFAULT_BRIDGE_URL = "http://127.0.0.1:8781"
BRIDGE_TIMEOUT_S = 2.0
_BRIDGE_ENV = "EUREKA_HSG_BRIDGE_URL"
BRIDGE_URL = os.environ.get(_BRIDGE_ENV, DEFAULT_BRIDGE_URL)

_job_lock = threading.Lock()
_start_locks: dict[str, threading.Lock] = {}
_jobs: dict[str, dict] = {}
_job_history: dict[str, list[dict]] = {}
_repo_gen_locks: dict[str, threading.Lock] = {}
DEFAULT_JOB_KEY = "default"


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def resolve_hsg_port(env: Mapping[str, str] | None = None) -> int:
    """Port precedence: EUREKA_HSG_PORT > 8779 + EUREKA_SPECTRUM_OFFSET."""
    source = os.environ if env is None else env
    explicit = str(source.get("EUREKA_HSG_PORT", "")).strip()
    if explicit:
        try:
            port = int(explicit)
            if port > 0:
                return port
        except ValueError:
            pass
    offset_raw = str(source.get("EUREKA_SPECTRUM_OFFSET", "")).strip()
    try:
        offset = int(offset_raw) if offset_raw else 0
    except ValueError:
        offset = 0
    port = SERVER_DEFAULT_PORT + offset
    return port if port > 0 else SERVER_DEFAULT_PORT


def _same_repo(left: str | Path, right: str | Path) -> bool:
    return os.path.normcase(str(Path(left).resolve())) == os.path.normcase(
        str(Path(right).resolve())
    )


def repo_key_for(repo_root: str | Path | None) -> str:
    if repo_root is None:
        return DEFAULT_JOB_KEY
    resolved = Path(repo_root).resolve()
    if _same_repo(resolved, REPO_ROOT):
        return DEFAULT_JOB_KEY
    return hashlib.sha256(
        os.path.normcase(str(resolved)).encode("utf-8")
    ).hexdigest()[:16]


def repo_cache_path(repo_root: str | Path) -> Path:
    resolved = Path(repo_root).resolve()
    return REPO_CACHE_DIR / f"{repo_key_for(resolved)}.json"


def repo_fingerprint_path(repo_root: str | Path) -> Path:
    resolved = Path(repo_root).resolve()
    return REPO_CACHE_DIR / f"{repo_key_for(resolved)}.fp.json"


def _collect_repo_anchor_surface(
    repo_root: Path,
) -> tuple[list[tuple[str, Path]], bool, int]:
    """Bounded, deterministic listing of the repo anchor surface the producer scans.

    Mirrors ``real_snapshot.collect_repo_records``:
    - ``.eureka/.anchors/**``: every ``.md`` + ``state/*.json`` (skip drafts/hidden/cache dirs)
    - ``.anchors/**``: ``.md`` + ``.json`` (skip drafts/_history/hidden/cache dirs)
    Bounded by ``REPO_FP_MAX_WALK_ENTRIES`` visited entries and ``REPO_FP_MAX_FILES``
    files (sorted by relative posix path) so fingerprinting can never run unbounded.
    """
    found: list[tuple[str, Path]] = []
    budget = REPO_FP_MAX_WALK_ENTRIES
    truncated = False
    candidates = 0

    def scan(base: Path, *, skip_dirs: frozenset[str], json_in_state_only: bool) -> None:
        nonlocal budget, truncated, candidates
        if not base.is_dir():
            return
        state_dir = (base / "state").resolve() if json_in_state_only else None
        for dirpath, dirnames, filenames in os.walk(base):
            if budget <= 0:
                truncated = True
                return
            dirnames[:] = sorted(
                name
                for name in dirnames
                if name not in skip_dirs
                and name != "__pycache__"
                and not name.startswith(".")
            )
            current = Path(dirpath)
            in_state = False
            if state_dir is not None:
                try:
                    current.resolve().relative_to(state_dir)
                    in_state = True
                except (ValueError, OSError):
                    in_state = False
            for name in sorted(filenames):
                budget -= 1
                if budget < 0:
                    truncated = True
                    return
                lower = name.lower()
                if not (lower.endswith(".md") or lower.endswith(".json")):
                    continue
                if lower.endswith(".json") and json_in_state_only and not in_state:
                    continue
                candidates += 1
                path = current / name
                try:
                    rel = path.resolve().relative_to(repo_root).as_posix()
                except (ValueError, OSError):
                    rel = path.as_posix()
                found.append((rel, path))

    scan(
        repo_root / ".eureka" / ".anchors",
        skip_dirs=frozenset({".anchor-drafts", ".git"}),
        json_in_state_only=True,
    )
    scan(
        repo_root / ".anchors",
        skip_dirs=frozenset({".anchor-drafts", "_history", ".git"}),
        json_in_state_only=False,
    )
    found.sort(key=lambda item: item[0])
    if len(found) > REPO_FP_MAX_FILES:
        truncated = True
        found = found[:REPO_FP_MAX_FILES]
    return found, truncated, candidates


def compute_repo_fingerprint(repo_root: str | Path) -> dict:
    """Deterministic sha256 over the repo anchor surface (metadata + bounded content)."""
    resolved = Path(repo_root).resolve()
    files, truncated, candidates = _collect_repo_anchor_surface(resolved)
    digest = hashlib.sha256()
    digest.update(
        f"schema={REPO_FP_SCHEMA}\ncount={len(files)}\ntruncated={int(truncated)}\n".encode(
            "utf-8"
        )
    )
    remaining_hash_bytes = REPO_FP_TOTAL_HASH_LIMIT
    for rel, path in files:
        try:
            stat = path.stat()
            size = int(stat.st_size)
            mtime_ns = int(stat.st_mtime_ns)
        except OSError:
            digest.update(f"{rel}\0missing\n".encode("utf-8"))
            continue
        content_token = "meta"
        if size <= REPO_FP_FILE_HASH_LIMIT and remaining_hash_bytes > 0:
            limit = min(size, remaining_hash_bytes)
            try:
                with path.open("rb") as handle:
                    raw = handle.read(limit)
            except OSError:
                content_token = "unreadable"
            else:
                if len(raw) == size:
                    content_token = hashlib.sha256(raw).hexdigest()
                    remaining_hash_bytes -= len(raw)
                else:
                    content_token = "prefix:" + hashlib.sha256(raw).hexdigest()
                    remaining_hash_bytes -= len(raw)
        digest.update(f"{rel}\0{size}\0{mtime_ns}\0{content_token}\n".encode("utf-8"))
    return {
        "schema": REPO_FP_SCHEMA,
        "fingerprint": digest.hexdigest(),
        "file_count": len(files),
        "truncated": bool(truncated),
        "candidates": int(candidates),
    }


def _load_repo_fingerprint(repo_root: str | Path) -> str | None:
    path = repo_fingerprint_path(repo_root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("schema") != REPO_FP_SCHEMA:
        return None
    value = data.get("fingerprint")
    return value if isinstance(value, str) and value else None


def _fingerprint_matches(repo_root: str | Path, meta: Mapping) -> bool:
    expected = meta.get("fingerprint")
    return isinstance(expected, str) and _load_repo_fingerprint(repo_root) == expected


def _write_repo_fingerprint(repo_root: str | Path, meta: Mapping) -> Path:
    path = repo_fingerprint_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(dict(meta), ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
    return path


class RepoQueryError(Exception):
    def __init__(self, status: int, error: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.error = error
        self.message = message


class RepoFileError(Exception):
    def __init__(self, status: int, error: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.error = error
        self.message = message


def resolve_repo_root(raw: str | None) -> Path:
    if raw is None or str(raw).strip() == "":
        return REPO_ROOT
    text = str(raw).strip()
    candidate = Path(text).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, ValueError) as exc:
        raise RepoQueryError(400, "repo_not_found", f"repo root not found: {text}") from exc
    if not resolved.is_dir():
        raise RepoQueryError(400, "repo_not_directory", f"repo root is not a directory: {text}")
    return resolved


def _query_values(split) -> dict[str, list[str]]:
    return parse_qs(split.query, keep_blank_values=True)


def _repo_from_query(query: Mapping[str, list[str]]) -> Path:
    values = query.get("repo")
    raw = values[0] if values else None
    return resolve_repo_root(raw)


def _gen_lock_for(key: str) -> threading.Lock:
    with _job_lock:
        return _repo_gen_locks.setdefault(key, threading.Lock())


def _start_lock_for(key: str) -> threading.Lock:
    with _job_lock:
        return _start_locks.setdefault(key, threading.Lock())


def _parse_generated_at(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _nonneg_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _v3_lens_counts(data: dict) -> dict | None:
    """Validate and return the frozen v3 lens block (fail-closed, no guessing)."""
    lens = data.get("lens")
    counts = data.get("counts")
    members = data.get("members")
    if not isinstance(lens, dict) or not isinstance(counts, dict) or not isinstance(members, list):
        return None
    rings = lens.get("rings")
    if not isinstance(rings, dict):
        return None
    numbers = {key: lens.get(key) for key in ("global", "unclosed", "archive", "archive_band")}
    if not all(_nonneg_int(value) for value in numbers.values()):
        return None
    if not all(_nonneg_int(rings.get(key)) for key in ("closed", "open", "unknown")):
        return None
    claims = counts.get("claims")
    if not _nonneg_int(claims) or claims != len(members):
        return None
    if numbers["global"] != len(members):
        return None
    if numbers["unclosed"] != rings["open"] + rings["unknown"]:
        return None
    if numbers["archive"] != rings["closed"] + numbers["archive_band"]:
        return None
    return {
        "global": numbers["global"],
        "unclosed": numbers["unclosed"],
        "archive": numbers["archive"],
        "archive_band": numbers["archive_band"],
        "rings": {
            "closed": rings["closed"],
            "open": rings["open"],
            "unknown": rings["unknown"],
        },
    }


def _snapshot_payload(path: str | Path | None = None) -> dict | None:
    if path is None:
        candidates = [SNAPSHOT, SNAPSHOT_TEMPLATE]
    else:
        candidates = [Path(path)]
    for source in candidates:
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        if data.get("schema") not in ALLOWED_SNAPSHOT_SCHEMAS:
            continue
        if not _parse_generated_at(data.get("generated_at")):
            continue
        if not isinstance(data.get("counts"), dict):
            continue
        if data.get("schema") == SCHEMA_V3:
            if _v3_lens_counts(data) is not None:
                return data
            continue
        if not isinstance(data.get("state_counts"), dict):
            continue
        return data
    return None


def _build_summary_v3(data: dict) -> dict:
    lens = _v3_lens_counts(data)
    if lens is None:  # defensive: _snapshot_payload already validated
        raise RuntimeError("snapshot unavailable")
    counts = data.get("counts") or {}
    rings = lens["rings"]
    return {
        "schema": "hsg-summary/v1",
        "scope": data.get("scope"),
        "generated_at": data.get("generated_at"),
        "claims": counts.get("claims"),
        "global": lens["global"],
        "unclosed": lens["unclosed"],
        "archive": lens["archive"],
        "rings": {
            "closed": rings["closed"],
            "open": rings["open"],
            "unknown": rings["unknown"],
        },
        "archive_band": lens["archive_band"],
        # consumer-compat aliases for HsgEntry/HsgButton (NOT settled/active/conflict)
        "closed": rings["closed"],
        "open": rings["open"],
        "unknown": rings["unknown"],
        "critical_clusters": [],
        "oracle": {"status": (data.get("oracle") or {}).get("status", "unknown")},
    }


def _build_summary_legacy(data: dict) -> dict:
    """v1/v2 projection — unchanged (regression)."""
    state_counts = data.get("state_counts") or {}
    by_s = state_counts.get("S") or {}
    counts = data.get("counts") or {}
    clusters = data.get("clusters") or []
    critical = []
    for cluster in clusters:
        if not isinstance(cluster, dict) or cluster.get("critical") is not True:
            continue
        critical.append(
            {
                "key": cluster.get("key"),
                "reasons": list(cluster.get("critical_reasons") or []),
            }
        )
    return {
        "schema": "hsg-summary/v1",
        "scope": data.get("scope"),
        "generated_at": data.get("generated_at"),
        "claims": counts.get("claims"),
        "settled": by_s.get("settled", 0),
        "open": by_s.get("open", 0),
        "unknown": by_s.get("unknown", 0),
        "conflict": by_s.get("conflict", 0),
        "critical_clusters": critical,
        "oracle": {"status": (data.get("oracle") or {}).get("status", "unknown")},
    }


def _run_repo_producer(repo_root: Path, out_path: Path) -> tuple[int, str, str]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(PRODUCER),
        "--quiet",
        "--repo-root",
        str(repo_root),
        "--out",
        str(out_path),
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=REPO_PRODUCE_TIMEOUT_S,
            creationflags=CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("repo snapshot producer timeout") from exc
    except OSError as exc:
        raise RuntimeError(f"repo snapshot producer failed to start: {exc}") from exc
    stdout = (proc.stdout or b"").decode("utf-8", errors="replace")
    stderr = (proc.stderr or b"").decode("utf-8", errors="replace")
    return int(proc.returncode), stdout, stderr


def ensure_repo_snapshot(repo_root: str | Path) -> dict:
    resolved = Path(repo_root).resolve()
    if _same_repo(resolved, REPO_ROOT):
        data = _snapshot_payload()
        if data is None:
            raise RuntimeError("real_snapshot.json missing or invalid")
        return data
    cache = repo_cache_path(resolved)
    data = _snapshot_payload(cache)
    if data is not None and _fingerprint_matches(resolved, compute_repo_fingerprint(resolved)):
        return data
    lock = _gen_lock_for(repo_key_for(resolved))
    with lock:
        meta = compute_repo_fingerprint(resolved)
        data = _snapshot_payload(cache)
        if data is not None and _fingerprint_matches(resolved, meta):
            return data
        rc, stdout, stderr = _run_repo_producer(resolved, cache)
        if rc != 0:
            code = _error_code(stdout) or _error_code(stderr) or f"PRODUCER_EXIT_{rc}"
            raise RuntimeError(f"repo snapshot producer refused: {code}")
        data = _snapshot_payload(cache)
        if data is None:
            raise RuntimeError("repo snapshot invalid after produce")
        _write_repo_fingerprint(resolved, meta)
        return data


def snapshot_payload_for(repo_root: str | Path | None = None) -> dict | None:
    if repo_root is None:
        return _snapshot_payload()
    resolved = Path(repo_root).resolve()
    if _same_repo(resolved, REPO_ROOT):
        return _snapshot_payload()
    return ensure_repo_snapshot(resolved)


def build_summary(repo_root: str | Path | None = None) -> dict:
    data = snapshot_payload_for(repo_root)
    if data is None:
        raise RuntimeError("snapshot unavailable")
    if data.get("schema") == SCHEMA_V3:
        return _build_summary_v3(data)
    return _build_summary_legacy(data)


def resolve_repo_file(repo_root: str | Path, raw_path: str) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise RepoFileError(400, "path_required", "path query parameter is required")
    text = raw_path.strip()
    if "\\" in text:
        raise RepoFileError(400, "path_not_allowed", "backslashes are not allowed")
    if text.startswith("/") or re.match(r"^[a-zA-Z]:", text):
        raise RepoFileError(400, "path_not_allowed", "path must be repo-relative")
    segments = text.split("/")
    if any(segment in ("", "..") for segment in segments):
        raise RepoFileError(400, "path_not_allowed", "path traversal is not allowed")
    root = Path(repo_root).resolve()
    candidate = root / text
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError as exc:
        raise RepoFileError(404, "file_not_found", f"file not found: {text}") from exc
    except (OSError, ValueError) as exc:
        raise RepoFileError(400, "path_not_allowed", f"invalid path: {text}") from exc
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise RepoFileError(403, "path_outside_repo", "path is outside repo root") from exc
    if not resolved.is_file():
        raise RepoFileError(404, "file_not_found", f"file not found: {text}")
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        raise RepoFileError(404, "file_not_found", f"file not found: {text}") from exc
    if size > MAX_PREVIEW_BYTES:
        raise RepoFileError(413, "file_too_large", "file exceeds preview size limit")
    return resolved


def _tail(handle) -> str:
    try:
        handle.flush()
        handle.seek(0)
        text = handle.read()
    except (OSError, ValueError):
        return ""
    if len(text) <= TAIL_BYTES:
        return text
    return text[-TAIL_BYTES:]


def _error_code(text: str) -> str | None:
    match = re.search(r'"code"\s*:\s*"([^"]+)"', text or "")
    return match.group(1) if match else None


def _public_from(source: dict | None) -> dict | None:
    if source is None:
        return None
    keys = (
        "id",
        "state",
        "started_at",
        "finished_at",
        "generated_at",
        "error_code",
        "exit_code",
        "stdout_tail",
        "stderr_tail",
    )
    return {key: source.get(key) for key in keys if source.get(key) is not None}


def _finish_job(key: str, job: dict, state: str, **extra) -> None:
    with _job_lock:
        job.update(extra)
        job["state"] = state
        job["finished_at"] = _now()
        job["proc"] = None
        history = _job_history.setdefault(key, [])
        history.append(_public_from(job))
        del history[:-5]


def public_job(job: dict | None = None, key: str = DEFAULT_JOB_KEY) -> dict | None:
    with _job_lock:
        source = job if job is not None else _jobs.get(key)
        return _public_from(source)


def _wait_job(key: str, job: dict, out_handle, err_handle) -> None:
    proc = job.get("proc")
    out_path = job.get("out_path", SNAPSHOT)
    try:
        try:
            proc.wait(timeout=REFRESH_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=5)
            except (subprocess.TimeoutExpired, OSError):
                pass
            _finish_job(
                key,
                job,
                "timeout",
                exit_code=None,
                error_code="TIMEOUT",
                stdout_tail=_tail(out_handle),
                stderr_tail=_tail(err_handle),
            )
            return

        exit_code = proc.returncode
        stdout_tail = _tail(out_handle)
        stderr_tail = _tail(err_handle)
        if exit_code == 0:
            data = _snapshot_payload(out_path)
            if data is None:
                _finish_job(
                    key,
                    job,
                    "failed",
                    exit_code=exit_code,
                    error_code="SNAPSHOT_INVALID",
                    stdout_tail=stdout_tail,
                    stderr_tail=stderr_tail,
                )
                return
            if job.get("repo_root_path") is not None:
                repo_path = job["repo_root_path"]
                try:
                    _write_repo_fingerprint(repo_path, compute_repo_fingerprint(repo_path))
                except OSError:
                    pass
            _finish_job(
                key,
                job,
                "ok",
                exit_code=exit_code,
                generated_at=data.get("generated_at"),
                stdout_tail=stdout_tail,
                stderr_tail=stderr_tail,
            )
            return
        if exit_code == 2:
            _finish_job(
                key,
                job,
                "refused",
                exit_code=exit_code,
                error_code=_error_code(stdout_tail) or _error_code(stderr_tail) or "REFUSED",
                stdout_tail=stdout_tail,
                stderr_tail=stderr_tail,
            )
            return
        if exit_code == 3:
            _finish_job(
                key,
                job,
                "failed",
                exit_code=exit_code,
                error_code="SELFCHECK_FAILED",
                stdout_tail=stdout_tail,
                stderr_tail=stderr_tail,
            )
            return
        _finish_job(
            key,
            job,
            "failed",
            exit_code=exit_code,
            error_code="PRODUCER_FAILED",
            stdout_tail=stdout_tail,
            stderr_tail=stderr_tail,
        )
    finally:
        for handle in (out_handle, err_handle):
            try:
                handle.close()
            except OSError:
                pass


def start_job(repo_root: str | Path | None = None) -> dict:
    resolved: Path | None = None
    if repo_root is not None:
        candidate = Path(repo_root).resolve()
        if not _same_repo(candidate, REPO_ROOT):
            resolved = candidate
    key = repo_key_for(resolved)
    out_path = SNAPSHOT if resolved is None else repo_cache_path(resolved)
    if resolved is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable,
            str(PRODUCER),
            "--quiet",
            "--repo-root",
            str(resolved),
            "--out",
            str(out_path),
        ]
    else:
        cmd = [sys.executable, str(PRODUCER), "--quiet", "--out", str(SNAPSHOT)]
    job_id = uuid.uuid4().hex
    out_handle = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    err_handle = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(REPO_ROOT),
            stdout=out_handle,
            stderr=err_handle,
            stdin=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
    except OSError:
        out_handle.close()
        err_handle.close()
        raise
    job = {
        "id": job_id,
        "state": "running",
        "started_at": _now(),
        "finished_at": None,
        "generated_at": None,
        "error_code": None,
        "exit_code": None,
        "proc": proc,
        "out_path": out_path,
        "repo_root_path": resolved,
        "repo_root": resolved.as_posix() if resolved is not None else REPO_ROOT.as_posix(),
    }
    with _job_lock:
        existing = _jobs.get(key)
        if existing is not None:
            history = _job_history.setdefault(key, [])
            history.append(_public_from(existing))
            del history[:-5]
        _jobs[key] = job
    thread = threading.Thread(
        target=_wait_job, args=(key, job, out_handle, err_handle), daemon=True
    )
    thread.start()
    return public_job(job)


def fetch_hsg_snapshot(
    query: str = "", bridge_url: str | None = None
) -> tuple[int, bytes, str]:
    """Read-only proxy of the bridge's ``GET /api/hsg/snapshot``.

    Returns ``(status, body, content_type)``.  Never fabricates an empty 200:
    upstream errors pass through verbatim (status + body), and network/timeout
    failures become an explicit ``502 bridge_unreachable`` JSON body.
    """
    base = (bridge_url or BRIDGE_URL).rstrip("/")
    url = f"{base}/api/hsg/snapshot"
    raw_query = (query or "").lstrip("?")
    if raw_query:
        url = f"{url}?{raw_query}"
    req = urlrequest.Request(url, method="GET", headers={"Accept": "application/json"})
    try:
        with urlrequest.urlopen(req, timeout=BRIDGE_TIMEOUT_S) as response:
            body = response.read()
            content_type = response.headers.get("Content-Type") or "application/json; charset=utf-8"
            return int(response.status), body, content_type
    except urlerror.HTTPError as exc:  # upstream 4xx/5xx passes through unchanged
        try:
            body = exc.read()
        except OSError:
            body = b""
        content_type = (
            (exc.headers.get("Content-Type") if exc.headers is not None else None)
            or "application/json; charset=utf-8"
        )
        return int(exc.code), body, content_type
    except (urlerror.URLError, TimeoutError, OSError) as exc:
        payload = json.dumps(
            {
                "status": "unavailable",
                "error": "bridge_unreachable",
                "detail": f"{type(exc).__name__}: {str(exc)[:200]}",
                "bridge_url": base,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        return 502, payload, "application/json; charset=utf-8"


def _origin_allowed(origin: str | None) -> bool:
    if not origin:
        return True
    try:
        parts = urlsplit(origin)
    except ValueError:
        return False
    if parts.scheme not in {"http", "https"}:
        return False
    if parts.hostname not in LOCAL_HOSTS:
        return False
    port = parts.port
    return port in (None, 8779, SERVER_PORT)


def _cleanup() -> None:
    with _job_lock:
        jobs = list(_jobs.values())
    for job in jobs:
        proc = job.get("proc")
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    proc.kill()
                except OSError:
                    pass


atexit.register(_cleanup)


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:  # no-store so re-exported JSON is visible on reload
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:  # keep the console quiet
        return

    def _send_json(self, status: int, payload: dict | None, cors: bool = False) -> None:
        body = b"" if payload is None or status == 204 else json.dumps(
            payload, ensure_ascii=False
        ).encode("utf-8")
        self.send_response(status)
        if status != 204:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cors:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _redirect_entry(self) -> bool:
        split = urlsplit(self.path)
        if split.path not in REDIRECT_PATHS:
            return False
        # Keep the query string: `/?source=prokaryon` must reach the product
        # page (otherwise the opt-in live source would be silently lost).
        location = f"{PRODUCT_PATH}?{split.query}" if split.query else PRODUCT_PATH
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def _send_repo_error(self, exc: RepoQueryError) -> None:
        self._send_json(
            exc.status,
            {"status": "error", "error": exc.error, "detail": exc.message},
            cors=True,
        )

    def do_OPTIONS(self) -> None:
        if urlsplit(self.path).path in ("/api/summary", "/api/snapshot"):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._send_json(405, {"status": "method_not_allowed"})

    def do_GET(self) -> None:
        split = urlsplit(self.path)
        path = split.path
        if path == "/api/hsg/snapshot":
            status, body, content_type = fetch_hsg_snapshot(split.query)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)
            return
        if path in (
            "/api/summary",
            "/api/snapshot",
            "/api/hsg/repo-root",
            "/api/repo-file",
            "/api/refresh",
        ):
            query = _query_values(split)
            try:
                repo_root = _repo_from_query(query)
            except RepoQueryError as exc:
                self._send_repo_error(exc)
                return
            if path in ("/api/summary", "/api/snapshot"):
                try:
                    if path == "/api/summary":
                        payload = build_summary(repo_root)
                    else:
                        payload = snapshot_payload_for(repo_root)
                        if payload is None:
                            raise RuntimeError("snapshot invalid")
                except RuntimeError as exc:
                    if repo_key_for(repo_root) == DEFAULT_JOB_KEY:
                        self._send_json(
                            503,
                            {
                                "status": "unavailable",
                                "error": "real_snapshot.json missing or invalid",
                            },
                            cors=True,
                        )
                    else:
                        self._send_json(
                            503,
                            {
                                "status": "unavailable",
                                "error": "repo_snapshot_unavailable",
                                "repo_root": repo_root.as_posix(),
                                "detail": str(exc),
                            },
                            cors=True,
                        )
                    return
                self._send_json(200, payload, cors=True)
                return
            if path == "/api/hsg/repo-root":
                self._send_json(200, {"repo_root": repo_root.as_posix()}, cors=True)
                return
            if path == "/api/repo-file":
                values = query.get("path")
                raw_path = values[0] if values else ""
                try:
                    target = resolve_repo_file(repo_root, raw_path)
                    raw = target.read_bytes()
                except RepoFileError as exc:
                    self._send_json(
                        exc.status,
                        {"status": "error", "error": exc.error, "detail": exc.message},
                        cors=True,
                    )
                    return
                except OSError as exc:
                    self._send_json(
                        404,
                        {"status": "error", "error": "file_not_found", "detail": str(exc)},
                        cors=True,
                    )
                    return
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("utf-8", errors="replace")
                body = text.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return
            job = public_job(key=repo_key_for(repo_root))
            if job is None:
                self._send_json(204, None)
            else:
                self._send_json(200, job)
            return
        if self._redirect_entry():
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if self._redirect_entry():
            return
        super().do_HEAD()

    def do_POST(self) -> None:
        split = urlsplit(self.path)
        if split.path != "/api/refresh":
            self._send_json(405, {"status": "method_not_allowed"})
            return
        if not _origin_allowed(self.headers.get("Origin")):
            self._send_json(403, {"status": "forbidden", "error": "origin_not_allowed"})
            return
        query = _query_values(split)
        try:
            repo_root = _repo_from_query(query)
        except RepoQueryError as exc:
            self._send_repo_error(exc)
            return
        key = repo_key_for(repo_root)
        with _start_lock_for(key):
            current = public_job(key=key)
            if current is not None and current.get("state") == "running":
                self._send_json(409, {"state": "running", "job_id": current.get("id")})
                return
            try:
                job = start_job(None if key == DEFAULT_JOB_KEY else repo_root)
            except OSError as exc:
                self._send_json(500, {"state": "failed", "error": str(exc)})
                return
        self._send_json(202, job or {"state": "running"})


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve the Homura-s-gun UI from the repo root")
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="listen port (default: EUREKA_HSG_PORT, else 8779 + EUREKA_SPECTRUM_OFFSET)",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument(
        "--bridge-url",
        default=os.environ.get(_BRIDGE_ENV, DEFAULT_BRIDGE_URL),
        help=f"bridge base URL for /api/hsg/snapshot (default: {DEFAULT_BRIDGE_URL}; env {_BRIDGE_ENV})",
    )
    parser.add_argument(
        "--parent-pid", type=int, default=0,
        help="parent (guardian) pid; ward exits when it dies (no-orphan; 0=off)",
    )
    args = parser.parse_args()
    # 2026-12-04：无孤儿兜底——父守护消失即硬退出（Job Object 不可用时的 fallback）。
    try:
        from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog
        start_parent_watchdog(getattr(args, "parent_pid", 0),
                              logger=lambda m: print(m, flush=True))
    except Exception:  # noqa: BLE001 —— 看门狗不可用不影响本体
        pass
    global SERVER_PORT, BRIDGE_URL
    port = args.port if args.port is not None else resolve_hsg_port()
    SERVER_PORT = port
    BRIDGE_URL = args.bridge_url
    handler = functools.partial(Handler, directory=str(REPO_ROOT))
    server = ThreadingHTTPServer((args.host, port), handler)
    print(f"真实管线入口: http://{args.host}:{port}{PRODUCT_PATH}", flush=True)
    print(f"旧 index.html 已 302 到真实入口: {H10_PATH} -> {PRODUCT_PATH}", flush=True)
    print(f"刷新端点: POST http://{args.host}:{port}/api/refresh", flush=True)
    print(f"root={REPO_ROOT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        _cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
