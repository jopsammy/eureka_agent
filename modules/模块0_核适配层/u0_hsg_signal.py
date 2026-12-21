# -*- coding: utf-8 -*-
"""f37 C-HSG-16 S5 · module0 HSG four-boundary observer and wiring.

The module only observes boundaries the bridge already sees and calls the
module13 ``signal_api.push`` library.  It never re-implements fold / meaning /
action, never writes ``.anchors`` and never touches ``public/``.

Boundary approximations are explicit (change doc
``20261104_模块0_HSG四边界信号接线.md``):

* ``session_start``  - session created through the bridge or observed via
  kernel ``session.created`` (root sessions only);
* ``session_resume`` - first prompt sent to a session this process did not
  create (covers bridge restarts / pre-existing sessions);
* ``pre_closure``    - governance submission ``GN-004`` or ``anchor`` whose
  ``handover_status`` is ``已闭合``;
* ``pre_high_risk``  - governance ``contract`` submission or a kernel
  permission request for a destructive tool.

Every call is fail-closed: a missing / broken module13 import records an error
and returns a non-OK card dictionary; it must never block prompt, governance or
SSE hot paths.
"""

from __future__ import annotations

import inspect
import logging
import os
import pathlib
import re
import sys
import threading
import time
from collections import deque
from datetime import datetime
from typing import Any, Callable, Iterable, Optional

logger = logging.getLogger(__name__)

BOUNDARIES = ("session_start", "session_resume", "pre_closure", "pre_high_risk")
HIGH_RISK_ACTIONS = frozenset(
    {"bash", "write", "edit", "apply_patch", "delete", "move", "multi_edit"}
)
GOVERNANCE_AGENTS = frozenset({"homura", "geass", "gn-004", "gn004"})
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
_MODULE13_ROOT = _PROJECT_ROOT / "modules" / "模块13_Homura-s-gun锚点契约"
_SUBAGENT_TITLE = re.compile(r"\(@\S+ subagent\)\s*$")
_LOG_LIMIT = 256
_ERROR_LIMIT = 64
_STATE_LIMIT = 4096
_LATEST_LIMIT = 128
_PENDING_SESSIONS = 256
_HEADER_LOG_LIMIT = 128
_REPO_SESSION_LIMIT = 1024
_REPO_PUSHED_LIMIT = 4096
_REPO_SCAN_BASES = ((".eureka", ".anchors"), (".anchors",))
_REPO_CLAIM_TYPES = ("closure", "evidence", "coverage", "counter", "craft", "custom")
_REPO_STATUS_VALUES = (
    "declared", "active", "closed", "reopened", "superseded",
    "retracted", "archived", "quarantined", "unverified",
)
_UNSET = object()

_LOCK = threading.RLock()
_STATE: dict[str, Any] = {
    "enabled": True,
    "push_fn": None,
    "publisher": None,
    "leaf_provider": None,
    "created": set(),
    "prompted": set(),
    "started_pushed": set(),
    "pending": {},
    "latest": {},
    "log": deque(maxlen=_LOG_LIMIT),
    "errors": deque(maxlen=_ERROR_LIMIT),
    # f37 WP5: header declaration context (capture -> splice -> inject)
    "header_scope": None,
    "header_registry": None,
    "header_seen": {},
    "header_log": deque(maxlen=_HEADER_LOG_LIMIT),
    # 2026-12-15: per-session workspace repo context + repo card dedup
    "session_repo": {},
    "repo_pushed": {},
}


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _as_dict(card: Any) -> dict[str, Any]:
    if hasattr(card, "to_dict"):
        return dict(card.to_dict())
    if isinstance(card, dict):
        return dict(card)
    return {"raw": repr(card)}


def _record_error(kind: str, exc: BaseException) -> None:
    entry = {
        "at": _now(),
        "kind": kind,
        "error_type": type(exc).__name__,
        "message": str(exc)[:400],
    }
    with _LOCK:
        _STATE["errors"].append(entry)
    logger.debug("[DBG] HSG signal %s failed (fail-closed): %s: %s", kind, type(exc).__name__, exc)


def _remember(name: str, value: str) -> None:
    bucket = _STATE[name]
    bucket.add(value)
    if len(bucket) > _STATE_LIMIT:
        bucket.clear()
        bucket.add(value)


def _load_default_push_fn() -> Callable[..., Any]:
    root = str(_MODULE13_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    from signal_api.push import push as push_api

    return push_api


def _get_push_fn() -> Callable[..., Any]:
    fn = _STATE.get("push_fn")
    if callable(fn):
        return fn
    loaded = _load_default_push_fn()
    with _LOCK:
        if not callable(_STATE.get("push_fn")):
            _STATE["push_fn"] = loaded
    return loaded


def _get_leaf_provider() -> Callable[[], Iterable[Any]]:
    provider = _STATE.get("leaf_provider")
    if callable(provider):
        return provider
    return lambda: ()


def _load_leaf_converter() -> Callable[[Iterable[Any]], tuple[Any, ...]]:
    """Load module13 ``signal_api.leaves.from_anchor_records`` (lazy)."""
    root = str(_MODULE13_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    from signal_api.leaves import from_anchor_records

    return from_anchor_records


def make_d2_leaf_provider(
    rows_provider: Optional[Callable[[], Iterable[dict[str, Any]]]] = None,
) -> Callable[[], tuple[Any, ...]]:
    """Build the production HSG leaf provider backed by D2 candidate rows.

    W1-C3: the default ``rows_provider`` lazily resolves
    ``u0_anchor_d2.candidate_rows`` at call time (no import at construction).
    Exceptions propagate to :func:`push_boundary`, which turns them into
    ``ok=False`` + ``error`` — an unavailable provider must never look like an
    empty fold ("no anchors").  No candidates -> ``()``; the "confirmed empty"
    decision stays with D2, not with this provider.
    """
    if rows_provider is not None and not callable(rows_provider):
        raise TypeError("rows_provider must be callable or None")

    def provider() -> tuple[Any, ...]:
        rows_fn = rows_provider
        if rows_fn is None:
            module = _anchor_d2_module()
            if module is None:
                raise RuntimeError(
                    "u0_anchor_d2 unavailable: cannot read D2 candidate rows"
                )
            rows_fn = module.candidate_rows
        rows = rows_fn() or ()
        return tuple(_load_leaf_converter()(rows))

    return provider


def _publish(session_id: str, event: dict[str, Any]) -> None:
    publisher = _STATE.get("publisher")
    if not callable(publisher):
        return
    try:
        publisher(session_id, event)
    except Exception as exc:  # noqa: BLE001 - publisher must not break boundaries
        _record_error("publish", exc)


def _injectable(card: Any) -> bool:
    return (
        isinstance(card, dict)
        and not card.get("ok")
        and bool(card.get("lines"))
        and not card.get("error")
    )


def _queue_for_prompt(session_id: str, card: dict[str, Any]) -> None:
    if not session_id or not _injectable(card):
        return
    with _LOCK:
        pending_by_session = _STATE["pending"]
        pending = pending_by_session.setdefault(session_id, [])
        pending.append(card)
        if len(pending) > 8:
            del pending[:-8]
        while len(pending_by_session) > _PENDING_SESSIONS:
            pending_by_session.pop(next(iter(pending_by_session)))


def push_boundary(
    boundary: str,
    session_id: str = "",
    *,
    leaves: Optional[Iterable[Any]] = None,
    at: Optional[str] = None,
) -> dict[str, Any]:
    """Build one boundary card through module13 and record it.

    Returns the card dictionary.  On any failure the returned dict has
    ``ok=False`` plus ``error`` / ``error_type`` and the bridge keeps running.

    2026-12-15 follow-up: when the session has a repo mapping and ``leaves`` is
    not explicit, the repo's own scope registry
    (``<repo>/.eureka/.anchors/scopes.yaml``) is forwarded to ``push`` (add-only
    ``registry`` keyword), so a repo-registered scope is not misreported as
    ``scope:unregistered``.  Older monkeypatched ``push_fn`` without that
    keyword keeps the legacy call shape (signature-checked, not an exception
    swallow).
    """
    boundary = str(boundary or "")
    if boundary not in BOUNDARIES:
        raise ValueError(f"unknown HSG boundary: {boundary!r}")
    if not _STATE.get("enabled"):
        return {"boundary": boundary, "ok": False, "skipped": "disabled"}

    sid = str(session_id or "")
    try:
        registry_path: Optional[str] = None
        if leaves is not None:
            raw_leaves = tuple(leaves)
        else:
            repo = _session_repo(sid)
            if repo is not None:
                raw_leaves = _repo_leaves(repo)
                registry_path = _repo_registry_path(repo)
            else:
                raw_leaves = tuple(_get_leaf_provider()())
        push_fn = _get_push_fn()
        if _push_accepts_registry(push_fn):
            card = _as_dict(push_fn(
                boundary, raw_leaves, at=at or _now(), registry=registry_path,
            ))
        else:
            card = _as_dict(push_fn(boundary, raw_leaves, at=at or _now()))
    except Exception as exc:  # noqa: BLE001 - fail closed
        _record_error(boundary, exc)
        return {
            "boundary": boundary,
            "ok": False,
            "error_type": type(exc).__name__,
            "error": str(exc)[:400],
        }

    entry = {
        "boundary": boundary,
        "session_id": sid,
        "at": card.get("at") or _now(),
        "ok": bool(card.get("ok")),
        "status": card.get("status"),
        "line_count": card.get("line_count"),
        "total_clusters": card.get("total_clusters"),
        "remaining": card.get("remaining"),
        "root": card.get("root"),
    }
    with _LOCK:
        _STATE["log"].append(entry)
        latest = _STATE["latest"]
        latest[sid] = card
        while len(latest) > _LATEST_LIMIT:
            latest.pop(next(iter(latest)))
        seq = len(_STATE["log"])
    _publish(
        sid,
        {
            "type": "hsg_signal.pushed",
            "id": f"hsg_{boundary}_{int(time.time() * 1000)}_{seq}",
            "data": {"session_id": sid, "boundary": boundary, "card": card},
        },
    )
    return card


def _is_root_session(agent: str, parent_id: str, title: str) -> bool:
    if parent_id:
        return False
    if str(agent or "").strip().lower() in GOVERNANCE_AGENTS:
        return False
    if _SUBAGENT_TITLE.search(str(title or "")):
        return False
    return True


def note_session_created(
    session_id: str,
    *,
    agent: str = "",
    parent_id: str = "",
    title: str = "",
) -> Optional[dict[str, Any]]:
    """Observe ``session_start`` once per root session (idempotent)."""
    sid = str(session_id or "")
    if not sid or not _is_root_session(agent, parent_id, title):
        return None
    with _LOCK:
        if sid in _STATE["started_pushed"]:
            return None
        _remember("started_pushed", sid)
        _remember("created", sid)
    card = push_boundary("session_start", sid)
    _queue_for_prompt(sid, card)
    return card


def session_id_from_result(result: Any) -> str:
    if not isinstance(result, dict):
        return ""
    for key in ("id", "sessionID", "session_id"):
        value = result.get(key)
        if isinstance(value, str) and value:
            return value
    data = result.get("data")
    if isinstance(data, dict):
        for key in ("id", "sessionID", "session_id"):
            value = data.get(key)
            if isinstance(value, str) and value:
                return value
    return ""


HEADER_SEGMENT_MAX_LINES = 20
CARD_SEGMENT_MAX_LINES = 62
INJECTION_MAX_LINES = 82
HEADER_DOC_LIMIT = 3
HEADER_ENTRY_LIMIT = 4096
HEADER_SCAN_MAX_FILES = 64
HEADER_SCAN_MAX_DEPTH = 6
HEADER_STATUS_MAX_CHARS = 120
SCOPE_ENV = "EUREKA_HSG_SCOPE"
ARCHIVE_ENV = "EUREKA_HSG_INJECT_ARCHIVE"
HEADER_OPEN = "[HSG 声明头 · 自动注入]"
HEADER_CLOSE = "[/HSG 声明头]"
REMAINDER_TEMPLATE = "还有 {count} 个声明未展开"
ARCHIVE_EXEMPT_PREFIXES = (".trae/documents/archive/anchors/legacy/",)
ARCHIVE_EXEMPT_FILES = ("modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h05/legacy-86.anchor.draft.md",)
_HEADER_MODULES: dict[str, Any] = {}
_REGISTRY_CACHE: dict[str, Any] = {}
_D2_MODULE: dict[str, Any] = {}
D2_COLD_FALLBACK_ENV = "EUREKA_ANCHOR_D2_COLD_FALLBACK"


def _anchor_d2_module() -> Any:
    """Lazy, failure-tolerant import of the D2 boundary module (None on failure)."""
    if "module" in _D2_MODULE:
        return _D2_MODULE["module"]
    module = None
    try:  # package import (bridge / tests)
        from . import u0_anchor_d2 as module  # type: ignore[no-redef]
    except Exception:  # noqa: BLE001 - fall back to a flat import (direct run)
        try:
            import u0_anchor_d2 as module  # type: ignore[no-redef]
        except Exception:  # noqa: BLE001 - fail-closed at the injection side
            module = None
    _D2_MODULE["module"] = module
    return module


def _cold_fallback_enabled() -> bool:
    raw = str(os.environ.get(D2_COLD_FALLBACK_ENV, "") or "").strip().lower()
    return raw not in ("0", "false", "off", "no")


def _load_header_modules() -> tuple[Any, Any, Any]:
    """Load the module13 capture layer (read-only: ``DeclaredDoc`` + registry)."""
    cached = _HEADER_MODULES.get("loaded")
    if cached is not None:
        return cached
    root = str(_MODULE13_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    from core import retired_carriers as retired_carriers_mod
    from extractors import header_declared as header_declared_mod
    from extractors import scope_hint as scope_hint_mod

    loaded = (header_declared_mod, scope_hint_mod, retired_carriers_mod)
    _HEADER_MODULES["loaded"] = loaded
    return loaded


def _repo_root() -> pathlib.Path:
    return _PROJECT_ROOT


def _rel_path(path: Any, repo_root: pathlib.Path) -> str:
    candidate = pathlib.Path(path)
    try:
        return candidate.resolve().relative_to(repo_root.resolve()).as_posix()
    except (ValueError, OSError):
        return str(path).replace("\\", "/")


def _is_archive_exempt(rel: str) -> bool:
    text = str(rel or "").replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if text in ARCHIVE_EXEMPT_FILES:
        return True
    return any(text.startswith(prefix) for prefix in ARCHIVE_EXEMPT_PREFIXES)


def _archive_injection_enabled(value: Optional[bool] = None) -> bool:
    if value is not None:
        return bool(value)
    raw = str(os.environ.get(ARCHIVE_ENV, "") or "").strip().lower()
    return raw not in ("", "0", "false", "off", "no")


def session_scope(session_id: str = "") -> str:
    """Bound scope for header enumeration: pinned value first, then env."""
    pinned = _STATE.get("header_scope")
    if isinstance(pinned, str) and pinned.strip():
        return pinned.strip()
    return str(os.environ.get(SCOPE_ENV, "") or "").strip()


def _load_registry_cached(registry_path: Any = None) -> Any:
    """Parse ``scopes.yaml`` once per file version (no semantic caching)."""
    key = str(registry_path or "<default>")
    source = (
        pathlib.Path(registry_path)
        if registry_path
        else _MODULE13_ROOT / "core" / "scopes.yaml"
    )
    try:
        stat = source.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        stamp = None
    cached = _REGISTRY_CACHE.get(key)
    if cached is not None and stamp is not None and cached[0] == stamp:
        return cached[1]
    _header_declared, scope_hint, _retired = _load_header_modules()
    registry = scope_hint.load_registry(registry_path)
    if stamp is not None:
        _REGISTRY_CACHE[key] = (stamp, registry)
    return registry


def registry_scope_prefixes(scope: Any, *, registry_path: Any = None) -> list[str]:
    """``allowed_path_prefixes`` for ``scope`` from ``core/scopes.yaml`` only."""
    text = str(scope or "").strip()
    if not text:
        return []
    registry = _load_registry_cached(registry_path)
    _header_declared, scope_hint, _retired = _load_header_modules()
    resolved = scope_hint.resolve_scope(text, registry)
    if not resolved.get("known"):
        return []
    canonical = resolved.get("scope")
    for entry in registry.get("scopes") or []:
        if isinstance(entry, dict) and entry.get("scope") == canonical:
            prefixes = entry.get("allowed_path_prefixes") or []
            return [item for item in prefixes if isinstance(item, str) and item.strip()]
    return []


def enumerate_scope_documents(
    scope: Any,
    *,
    registry_path: Any = None,
    repo_root: Any = None,
    max_files: int = HEADER_SCAN_MAX_FILES,
) -> list[str]:
    """Repo-relative ``.md`` candidates under the scope's prefixes (bounded).

    Never a global scan: the candidate set comes only from the registry path
    mapping (spec 4.1 P1-9).  Unknown/unbound scope yields an empty list.
    """
    prefixes = registry_scope_prefixes(
        scope,
        registry_path=registry_path if registry_path is not None else _STATE.get("header_registry"),
    )
    if not prefixes:
        return []
    root = pathlib.Path(repo_root) if repo_root is not None else _repo_root()
    limit = max(0, int(max_files))
    found: list[str] = []
    seen: set[str] = set()
    for prefix in prefixes:
        base = root / prefix.strip("/")
        if not base.is_dir():
            continue
        for current, dirnames, filenames in os.walk(base):
            relative = pathlib.Path(current).relative_to(base)
            if len(relative.parts) >= HEADER_SCAN_MAX_DEPTH:
                dirnames[:] = []
            dirnames[:] = sorted(
                name for name in dirnames if not name.startswith(".") and name != "__pycache__"
            )
            for name in sorted(filenames):
                if not name.lower().endswith(".md"):
                    continue
                rel = _rel_path(pathlib.Path(current) / name, root)
                if rel in seen:
                    continue
                seen.add(rel)
                found.append(rel)
                if len(found) >= limit:
                    return found
    return found


def capture_declared_docs(
    *,
    scope: Any = None,
    registry_path: Any = None,
    repo_root: Any = None,
    max_files: int = HEADER_SCAN_MAX_FILES,
    inject_archive: Optional[bool] = None,
    documents: Optional[Iterable[Any]] = None,
) -> dict[str, Any]:
    """Capture ``DeclaredDoc`` from files (never from ``leaf_provider``).

    Data source = the document files themselves (spec 4.2 E9): the previous
    wiring depended on an unbound ``leaf_provider``, so ``leaves=()`` always
    produced an OK card and nothing was ever injected.  Exemptions are the
    explicit retired manifest and the archive corpus (default off).
    """
    header_declared, _scope_hint, retired = _load_header_modules()
    root = pathlib.Path(repo_root) if repo_root is not None else _repo_root()
    archive_on = _archive_injection_enabled(inject_archive)
    effective_scope = scope if scope is not None else session_scope()
    if documents is not None:
        paths = [str(item).replace("\\", "/") for item in documents]
    else:
        paths = enumerate_scope_documents(
            effective_scope,
            registry_path=registry_path,
            repo_root=root,
            max_files=max_files,
        )
    stats = {
        "scope": str(effective_scope or ""),
        "candidates": len(paths),
        "scanned": 0,
        "retired_skipped": 0,
        "archive_skipped": 0,
        "capture_errors": 0,
        "no_header_skipped": 0,
        "header_docs": 0,
        "claims": 0,
        "inject_archive": archive_on,
        "max_files": max_files,
    }
    docs: list[Any] = []
    for rel in paths:
        stats["scanned"] += 1
        if retired.by_path(rel) is not None:
            stats["retired_skipped"] += 1
            continue
        if not archive_on and _is_archive_exempt(rel):
            stats["archive_skipped"] += 1
            continue
        try:
            doc = header_declared.extract_declared(root / rel)
        except Exception as exc:  # noqa: BLE001 - one bad document must not stop capture
            stats["capture_errors"] += 1
            _record_error("header_capture", exc)
            continue
        if not doc.has_header or not doc.claims:
            stats["no_header_skipped"] += 1
            continue
        stats["header_docs"] += 1
        stats["claims"] += len(doc.claims)
        docs.append(doc)
    return {"docs": tuple(docs), "stats": stats}


def _claim_text(value: Any, limit: int = HEADER_STATUS_MAX_CHARS) -> str:
    text = " ".join(str("" if value is None else value).split())
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text or "-"


def _hash12(doc: Any) -> str:
    text = str(getattr(doc, "body_hash", "") or "")
    return text.split(":", 1)[-1][:12]


def header_records(
    docs: Iterable[Any], *, base_root: Any = None
) -> tuple[dict[str, Any], ...]:
    """One record per claim: ``scope | claim id | asserted_status | authority |
    body_hash[0:12] | path`` - no ``meaning`` / ``action`` is ever produced.

    The dedup key is ``(path, body_hash, generation)``.
    """
    root = pathlib.Path(base_root) if base_root is not None else _repo_root()
    records: list[dict[str, Any]] = []
    for doc in docs:
        scope = str(getattr(doc, "scope", None) or "-")
        path = _rel_path(getattr(doc, "path", "") or "", root)
        hash12 = _hash12(doc)
        body_hash = str(getattr(doc, "body_hash", "") or "")
        for claim in getattr(doc, "claims", ()) or ():
            if not isinstance(claim, dict):
                continue
            claim_id = str(claim.get("id") or "-")
            raw_generation = claim.get("generation")
            try:
                generation = int(raw_generation)
            except (TypeError, ValueError):
                generation = 0
            authority = claim.get("authority")
            if isinstance(authority, dict):
                kind = str(authority.get("kind") or "none")
            else:
                kind = "none"
            status = _claim_text(claim.get("asserted_status"))
            line = " | ".join((scope, claim_id, status, kind, hash12, path))
            records.append(
                {
                    "key": (path, body_hash, generation),
                    "line": line,
                    "path": path,
                    "scope": scope,
                    "claim_id": claim_id,
                    "generation": generation,
                    "asserted_status": status,
                    "authority": kind,
                    "body_hash": hash12,
                }
            )
    return tuple(records)


def build_header_segment(
    docs: Iterable[Any],
    *,
    max_lines: int = HEADER_SEGMENT_MAX_LINES,
    include_keys: Optional[Iterable[Any]] = None,
) -> dict[str, Any]:
    """Splice the header segment under an explicit line budget.

    Budget: banner + claims + optional remainder + banner <= ``max_lines``
    (default 20).  At most ``HEADER_DOC_LIMIT`` documents are expanded; every
    unexpanded declaration is counted in ``还有 K 个声明未展开`` (I10: never
    silently truncate).
    """
    return _splice_records(
        header_records(docs), max_lines=max_lines, include_keys=include_keys,
    )


def _splice_records(
    all_records: Iterable[dict[str, Any]],
    *,
    max_lines: int = HEADER_SEGMENT_MAX_LINES,
    include_keys: Optional[Iterable[Any]] = None,
) -> dict[str, Any]:
    """Shared splice/budget/remainder logic (FS records and D2 rows)."""
    all_records = tuple(all_records)
    limit = max(2, int(max_lines))
    if include_keys is None:
        records = all_records
    else:
        allowed = {tuple(item) for item in include_keys}
        records = tuple(record for record in all_records if record["key"] in allowed)

    doc_order: list[str] = []
    for record in all_records:
        if record["path"] not in doc_order:
            doc_order.append(record["path"])
    kept_paths = set(doc_order[:HEADER_DOC_LIMIT])
    limited = tuple(record for record in records if record["path"] in kept_paths)

    body_cap = limit - 2
    shown = limited[:body_cap]
    remainder = len(records) - len(shown)
    if remainder > 0:
        shown = limited[: max(0, body_cap - 1)]
        remainder = len(records) - len(shown)
    lines: list[str] = []
    if shown:
        lines = [HEADER_OPEN]
        lines.extend(record["line"] for record in shown)
        if remainder > 0:
            lines.append(REMAINDER_TEMPLATE.format(count=remainder))
        lines.append(HEADER_CLOSE)
    return {
        "segment": "\n".join(lines),
        "lines": tuple(lines),
        "shown": len(shown),
        "shown_keys": tuple(record["key"] for record in shown),
        "remainder": max(0, remainder),
        "total": len(records),
        "truncated": remainder > 0,
    }


def records_from_candidate_rows(rows: Iterable[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    """Map D2 ``candidate_rows()`` to records shaped like ``header_records``.

    Line format (WP-04 wire contract §3.1):
    ``scope | anchor_id | status | authority | body_hash[0:12] | path``.
    ``key = (path, body_hash, generation)`` and ``authority = origin``.
    """
    records: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        path = str(row.get("path") or "")
        body_hash = str(row.get("body_hash") or "")
        try:
            generation = int(row.get("generation") or 0)
        except (TypeError, ValueError):
            generation = 0
        scope = str(row.get("scope") or "-")
        claim_id = str(row.get("anchor_id") or "-")
        authority = str(row.get("origin") or "declared")
        status = _claim_text(row.get("status"))
        hash12 = body_hash.split(":", 1)[-1][:12]
        line = " | ".join((scope, claim_id, status, authority, hash12, path))
        records.append(
            {
                "key": (path, body_hash, generation),
                "line": line,
                "path": path,
                "scope": scope,
                "claim_id": claim_id,
                "generation": generation,
                "asserted_status": status,
                "authority": authority,
                "body_hash": hash12,
            }
        )
    return tuple(records)


def build_header_segment_from_records(
    records: Iterable[dict[str, Any]],
    *,
    max_lines: int = HEADER_SEGMENT_MAX_LINES,
    include_keys: Optional[Iterable[Any]] = None,
) -> dict[str, Any]:
    """Same splice / budget / remainder semantics as ``build_header_segment``."""
    return _splice_records(records, max_lines=max_lines, include_keys=include_keys)


def format_header_context(
    docs: Iterable[Any],
    *,
    max_lines: int = HEADER_SEGMENT_MAX_LINES,
    include_keys: Optional[Iterable[Any]] = None,
) -> str:
    """Plain-text header segment (empty string when nothing is expandable).

    Each line is ``scope | claim id | asserted_status | authority |
    body_hash[0:12] | path``.  Card duty (meaning/action) stays in the card
    segment - this function never emits either field.
    """
    return build_header_segment(docs, max_lines=max_lines, include_keys=include_keys)["segment"]


def _normalize_repo_root(repo_root: Any) -> Optional[pathlib.Path]:
    """Return a valid non-app workspace root, else ``None`` (app = legacy path)."""
    if repo_root is None:
        return None
    try:
        root = pathlib.Path(str(repo_root)).expanduser()
        if not root.is_absolute():
            root = root.resolve()
        root = root.resolve()
    except Exception:  # noqa: BLE001 - invalid path is ignored (fail-closed)
        return None
    try:
        if not root.is_dir():
            return None
    except OSError:
        return None
    try:
        if root == _PROJECT_ROOT.resolve():
            return None
    except OSError:
        pass
    return root


def _remember_session_repo(session_id: str, repo_root: str) -> None:
    sid = str(session_id or "")
    if not sid or not repo_root:
        return
    with _LOCK:
        bucket = _STATE["session_repo"]
        if sid not in bucket and len(bucket) >= _REPO_SESSION_LIMIT:
            bucket.pop(next(iter(bucket)))
        bucket[sid] = repo_root


def _session_repo(session_id: str) -> Optional[str]:
    sid = str(session_id or "")
    if not sid:
        return None
    with _LOCK:
        value = _STATE["session_repo"].get(sid)
    return value if isinstance(value, str) and value else None


def _claim_repo_pushed(session_id: str, boundary: str) -> bool:
    """Reserve ``(session, boundary)`` for the repo card; True when newly reserved."""
    sid = str(session_id or "")
    if not sid:
        return False
    with _LOCK:
        bucket_map = _STATE["repo_pushed"]
        bucket = bucket_map.setdefault(sid, set())
        if boundary in bucket:
            return False
        bucket.add(boundary)
        while len(bucket_map) > _REPO_PUSHED_LIMIT:
            bucket_map.pop(next(iter(bucket_map)))
    return True


def _scan_repo_documents(
    repo_root: pathlib.Path, max_files: int = HEADER_SCAN_MAX_FILES
) -> list[str]:
    """Bounded repo-relative ``.md`` scan under ``.eureka/.anchors`` (+ root ``.anchors``)."""
    limit = max(0, int(max_files))
    root = repo_root
    found: list[str] = []
    seen: set[str] = set()
    for parts in _REPO_SCAN_BASES:
        base = root.joinpath(*parts)
        try:
            if not base.is_dir():
                continue
        except OSError:
            continue
        for current, dirnames, filenames in os.walk(base):
            current_path = pathlib.Path(current)
            try:
                relative = current_path.relative_to(base)
            except ValueError:
                continue
            if len(relative.parts) >= HEADER_SCAN_MAX_DEPTH:
                dirnames[:] = []
            dirnames[:] = sorted(
                name for name in dirnames
                if not name.startswith(".") and name != "__pycache__"
            )
            for name in sorted(filenames):
                if not name.lower().endswith(".md"):
                    continue
                rel = _rel_path(current_path / name, root)
                if rel in seen:
                    continue
                if any(part == ".anchor-drafts" for part in pathlib.Path(rel).parts):
                    continue
                seen.add(rel)
                found.append(rel)
                if len(found) >= limit:
                    return found
    return found


def _capture_repo_docs(
    repo_root: pathlib.Path, *, inject_archive: Optional[bool] = None
) -> dict[str, Any]:
    documents = _scan_repo_documents(repo_root)
    return capture_declared_docs(
        scope="",
        repo_root=repo_root,
        inject_archive=inject_archive,
        documents=documents,
    )


def _looks_sha256(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        return False
    digest = value[len("sha256:"):]
    return len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest)


_LEAF_CLASS_CACHE: dict[str, Any] = {}


def _anchor_leaf_class() -> Any:
    """Lazy import of ``core.api.AnchorLeaf`` (module13 root on sys.path)."""
    cached = _LEAF_CLASS_CACHE.get("cls")
    if cached is not None:
        return cached
    root = str(_MODULE13_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    from core.api import AnchorLeaf

    _LEAF_CLASS_CACHE["cls"] = AnchorLeaf
    return AnchorLeaf


def _mapping_or_empty(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _repo_leaf_from_claim(
    doc: Any, claim: dict[str, Any], repo_root: pathlib.Path, leaf_cls: Any
) -> Any:
    """Build one complete ``AnchorLeaf`` from a repo header claim (no fabrication).

    Unlike ``signal_api.leaves.from_anchor_records`` (D2 row projection, which
    always emits ``authority={}`` / ``evidence=()`` / ``valid_until={}``), this
    preserves the real declared fields so fold sees the true authority /
    evidence / valid_until and does not misreport a healthy repo anchor as
    ``authority_insufficient``.
    """
    anchor_id = claim.get("id")
    if not isinstance(anchor_id, str) or not anchor_id.strip():
        raise ValueError("repo claim is missing a non-empty id")
    doc_scope = getattr(doc, "scope", None)
    doc_hash = getattr(doc, "body_hash", "") or ""
    doc_path = _rel_path(getattr(doc, "path", "") or "", repo_root)

    scope = doc_scope or claim.get("scope") or "unscoped"
    claim_type = claim.get("claim_type")
    if claim_type not in _REPO_CLAIM_TYPES:
        claim_type = "custom"
    status_value = claim.get("status")
    if status_value not in _REPO_STATUS_VALUES:
        status_value = "declared"
    asserted_status = claim.get("asserted_status")
    if not isinstance(asserted_status, str) or not asserted_status.strip():
        asserted_status = status_value
    body_hash = claim.get("body_hash")
    if not _looks_sha256(body_hash):
        body_hash = doc_hash
    try:
        generation = int(claim.get("generation") or 1)
    except (TypeError, ValueError):
        generation = 1
    if generation < 1:
        generation = 1
    subject = _mapping_or_empty(claim.get("subject"))
    subject_kind = subject.get("kind")
    if not isinstance(subject_kind, str) or not subject_kind.strip():
        subject_kind = "document"
    subject_id = subject.get("id")
    if not isinstance(subject_id, str) or not subject_id.strip():
        subject_id = doc_path
    provenance = claim.get("provenance")
    if not isinstance(provenance, str) or not provenance.strip():
        provenance = "declared"
    asserted_at = claim.get("asserted_at")
    if not isinstance(asserted_at, str):
        asserted_at = ""
    evidence_raw = claim.get("evidence")
    if isinstance(evidence_raw, (list, tuple)):
        evidence = tuple(item for item in evidence_raw if isinstance(item, dict))
    else:
        evidence = ()
    return leaf_cls(
        anchor_id=anchor_id.strip(),
        generation=generation,
        scope=str(scope),
        subject_kind=str(subject_kind),
        subject_id=str(subject_id),
        claim_type=str(claim_type),
        asserted_status=str(asserted_status),
        status=str(status_value),
        content_hash=str(body_hash),
        body_hash=str(body_hash),
        provenance=str(provenance),
        asserted_at=asserted_at,
        claim=dict(claim),
        evidence=evidence,
        authority=_mapping_or_empty(claim.get("authority")),
        valid_until=_mapping_or_empty(claim.get("valid_until")),
    )


def _repo_leaves(repo_root: Any) -> tuple[Any, ...]:
    """Build complete ``AnchorLeaf`` values from repo header claims.

    Repo-only path: app-root / D2 leaves remain untouched.  Malformed claim
    values fall back safely ({} / ()) instead of leaking into fold.
    """
    root = _normalize_repo_root(repo_root)
    if root is None:
        return ()
    docs = _capture_repo_docs(root)["docs"]
    leaf_cls = _anchor_leaf_class()
    leaves: list[Any] = []
    for doc in docs:
        for claim in getattr(doc, "claims", ()) or ():
            if not isinstance(claim, dict):
                continue
            try:
                leaves.append(_repo_leaf_from_claim(doc, claim, root, leaf_cls))
            except ValueError:
                continue
    leaves.sort(key=lambda leaf: (
        str(leaf.subject_id), leaf.anchor_id, int(leaf.generation), str(leaf.claim_type),
    ))
    return tuple(leaves)


def _repo_registry_path(repo_root: Any) -> Optional[str]:
    """``<repo>/.eureka/.anchors/scopes.yaml`` when present (else None)."""
    root = _normalize_repo_root(repo_root)
    if root is None:
        return None
    candidate = root / ".eureka" / ".anchors" / "scopes.yaml"
    try:
        return str(candidate) if candidate.is_file() else None
    except OSError:
        return None


def _push_accepts_registry(push_fn: Any) -> bool:
    """True when ``push_fn`` can accept the add-only ``registry`` keyword."""
    try:
        signature = inspect.signature(push_fn)
    except (TypeError, ValueError):
        return False
    for param in signature.parameters.values():
        if param.kind is inspect.Parameter.VAR_KEYWORD:
            return True
        if param.name == "registry" and param.kind in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            return True
    return False


def header_context(
    session_id: str = "",
    *,
    scope: Any = None,
    registry_path: Any = None,
    repo_root: Any = None,
    inject_archive: Optional[bool] = None,
    documents: Optional[Iterable[Any]] = None,
    max_lines: int = HEADER_SEGMENT_MAX_LINES,
    record: bool = True,
    rows_provider: Optional[Callable[[], Iterable[dict[str, Any]]]] = None,
) -> dict[str, Any]:
    """Capture -> splice one turn's header segment, with session-level dedup.

    ``off`` is a code-level rollback: no header segment is produced at all and
    the prompt returns to the card-only shape.  ``warn`` / ``enforce`` both
    allow the header segment to be injected.  ``record=False`` (read-only
    observation) does not consume the dedup key set.

    Source priority (WP-04 wire contract §3.2):

    * D2 wired + rows -> D2 (no disk scan), ``source="d2"``;
    * D2 wired + 0 rows + ``events_seen == 0`` + cold fallback enabled ->
      the legacy filesystem capture, clearly marked ``fs_cold_fallback``;
    * D2 wired + 0 rows after consuming events -> empty, ``reason=d2_empty``;
    * D2 unwired / disabled / import failure -> empty + ``degraded`` +
      ``reason=d2_unavailable`` (**fail-closed; never a silent FS scan**).

    ``blind_count > 0`` always marks the result ``degraded`` (never "no anchors").
    """
    result: dict[str, Any] = {
        "policy": "off",
        "segment": "",
        "shown": 0,
        "shown_keys": (),
        "remainder": 0,
        "claims": 0,
        "docs": 0,
        "scope": str(scope if scope is not None else session_scope()),
        "stats": {},
        "reason": "",
        "source": "",
        "degraded": False,
        "blind_count": 0,
    }
    try:
        _load_header_modules()  # ensure the single registered module13 path is importable
        from core.header_policy import policy as header_policy

        effective = header_policy()
    except Exception as exc:  # noqa: BLE001 - fail closed, never break the prompt
        _record_error("header_policy", exc)
        result["reason"] = "policy_unavailable"
        return result
    result["policy"] = effective
    if effective == "off":
        result["reason"] = "policy_off"
        return result
    if not _STATE.get("enabled"):
        result["reason"] = "hsg_disabled"
        return result

    # ---- source resolution: repo mode -> repo FS; else D2/legacy fallback -----
    repo_path = _normalize_repo_root(repo_root)
    docs: tuple[Any, ...] = ()
    records: tuple[dict[str, Any], ...] = ()
    if repo_path is not None:
        result["source"] = "repo_fs"
        result["reason"] = "repo"
        captured = _capture_repo_docs(repo_path, inject_archive=inject_archive)
        docs = captured["docs"]
        result["stats"] = dict(captured["stats"])
        result["docs"] = len(docs)
        records = header_records(docs, base_root=repo_path)
        result["claims"] = len(records)
        if not records:
            result["reason"] = "repo_empty"
            return result
    else:
        d2_module: Any = None
        d2_status: dict[str, Any] = {}
        rows: Optional[list[dict[str, Any]]] = None
        if rows_provider is not None:
            try:
                rows = [dict(row) for row in (rows_provider() or ())]
            except Exception as exc:  # noqa: BLE001 - provider failure is fail-closed
                _record_error("d2_rows", exc)
                result.update({"source": "d2", "reason": "d2_unavailable", "degraded": True})
                return result
            d2_module = _anchor_d2_module()
            if d2_module is not None:
                try:
                    result["blind_count"] = len(d2_module.blind_spots())
                except Exception:  # noqa: BLE001 - blind count is best-effort
                    result["blind_count"] = 0
                if result["blind_count"] > 0:
                    result["degraded"] = True
        else:
            d2_module = _anchor_d2_module()
            if d2_module is None:
                result.update({
                    "source": "d2", "reason": "d2_unavailable", "degraded": True,
                })
                return result
            try:
                d2_status = dict(d2_module.wire_status())
            except Exception as exc:  # noqa: BLE001 - unavailable is explicit
                _record_error("d2_status", exc)
                result.update({
                    "source": "d2", "reason": "d2_unavailable", "degraded": True,
                })
                return result
            if d2_status.get("disabled") or not d2_status.get("wired"):
                result.update({
                    "source": "d2", "reason": "d2_unavailable", "degraded": True,
                })
                return result
            try:
                rows = [dict(row) for row in d2_module.candidate_rows()]
            except Exception as exc:  # noqa: BLE001 - rows failure is fail-closed
                _record_error("d2_rows", exc)
                result.update({
                    "source": "d2", "reason": "d2_unavailable", "degraded": True,
                })
                return result
            try:
                result["blind_count"] = len(d2_module.blind_spots())
            except Exception:  # noqa: BLE001 - blind count is best-effort
                result["blind_count"] = 0
            if result["blind_count"] > 0:
                result["degraded"] = True

        if not rows:
            if (
                rows_provider is None
                and int(d2_status.get("events_seen") or 0) == 0
                and _cold_fallback_enabled()
            ):
                result["source"] = "fs_cold_fallback"
                result["reason"] = "d2_cold"
                result["degraded"] = True
                captured = capture_declared_docs(
                    scope=scope,
                    registry_path=registry_path if registry_path is not None else _STATE.get("header_registry"),
                    repo_root=repo_root,
                    inject_archive=inject_archive,
                    documents=documents,
                )
                docs = captured["docs"]
                result["stats"] = dict(captured["stats"])
                result["docs"] = len(docs)
                records = header_records(docs)
                result["claims"] = len(records)
                if not records:
                    result["reason"] = "d2_cold_empty"
                    return result
            else:
                result.update({
                    "source": "d2",
                    "reason": "d2_empty",
                    "degraded": True,
                    "claims": 0,
                    "docs": 0,
                })
                return result
        else:
            result["source"] = "d2"
            records = records_from_candidate_rows(rows)
            result["claims"] = len(records)
            result["docs"] = len({record["path"] for record in records})
            if not records:
                result.update({"reason": "d2_empty", "degraded": True})
                return result

    sid = str(session_id or "")
    with _LOCK:
        seen = set(_STATE["header_seen"].get(sid, ())) if sid else set()
    fresh = tuple(record["key"] for record in records if record["key"] not in seen)
    if not fresh:
        result["reason"] = "dedup"
        return result

    if result["source"] == "fs_cold_fallback":
        built = build_header_segment(docs, max_lines=max_lines, include_keys=fresh)
    else:
        built = build_header_segment_from_records(
            records, max_lines=max_lines, include_keys=fresh,
        )
    result.update(
        {
            "segment": built["segment"],
            "shown": built["shown"],
            "shown_keys": built["shown_keys"],
            "remainder": built["remainder"],
            "truncated": built["truncated"],
        }
    )
    if not built["shown_keys"]:
        result["reason"] = "budget"
        return result
    if record and sid:
        with _LOCK:
            bucket = _STATE["header_seen"].setdefault(sid, set())
            bucket.update(built["shown_keys"])
            while len(_STATE["header_seen"]) > HEADER_ENTRY_LIMIT:
                _STATE["header_seen"].pop(next(iter(_STATE["header_seen"])))
            _STATE["header_log"].append(
                {
                    "at": _now(),
                    "session_id": sid,
                    "policy": effective,
                    "scope": result["scope"],
                    "source": result.get("source"),
                    "degraded": bool(result.get("degraded")),
                    "docs": result["docs"],
                    "claims": len(records),
                    "shown": built["shown"],
                    "remainder": built["remainder"],
                    "keys": [list(key) for key in built["shown_keys"]],
                }
            )
    return result


def header_log_entries(limit: int = 50) -> list[dict[str, Any]]:
    try:
        count = int(limit)
    except (TypeError, ValueError):
        count = 50
    count = max(1, min(200, count))
    with _LOCK:
        return list(_STATE["header_log"])[-count:]


def header_state() -> dict[str, Any]:
    with _LOCK:
        return {
            "scope": session_scope(),
            "sessions": len(_STATE["header_seen"]),
            "keys": sum(len(bucket) for bucket in _STATE["header_seen"].values()),
            "log": list(_STATE["header_log"]),
        }


def _format_injection(cards: list[dict[str, Any]]) -> str:
    lines = ["[HSG 信号卡 · 模块0 自动注入]"]
    for card in cards[:4]:
        lines.append(
            f"boundary={card.get('boundary')} status={card.get('status')} "
            f"ok={card.get('ok')}"
        )
        for line in list(card.get("lines") or [])[:12]:
            lines.append(str(line))
        if card.get("meaning"):
            lines.append(f"meaning: {card['meaning']}")
        if card.get("action"):
            lines.append(f"action: {card['action']}")
    lines.append("[/HSG 信号卡]")
    return "\n".join(lines)


def prepare_prompt(
    session_id: str, text: str, *, scope: Any = None, repo_root: Any = None
) -> tuple[str, list[dict[str, Any]]]:
    """Return ``(prompt_text, injected_cards)`` for the current user turn.

    The first prompt of a process-created session uses the already pushed
    ``session_start`` card; the first prompt of a pre-existing session pushes
    ``session_resume``.  Only non-OK cards are injected (an OK card would add
    noise to every turn and carries no action).

    f37 WP5 segment order (spec 4.1): **header segment -> card segment -> user
    text**, total <= 82 lines.  The header segment is captured from the
    document files themselves (never from ``leaf_provider``), so injection is
    live on the production path instead of idling at ``leaves=()``.

    2026-12-15: optional ``repo_root`` pins the session workspace repo.  When
    given (or previously recorded for the session), header capture and leaves
    come from that repo's ``.eureka/.anchors`` documents; the first repo-aware
    prompt pushes one repo card per boundary (session_start / session_resume,
    deduped).  App-root / no-repo sessions keep the exact legacy behaviour.
    """
    if not _STATE.get("enabled") or not isinstance(text, str) or not text:
        return text, []
    sid = str(session_id or "")
    if not sid:
        return text, []

    repo_path = _normalize_repo_root(repo_root)
    effective_repo: Optional[pathlib.Path] = repo_path
    if repo_path is not None:
        _remember_session_repo(sid, str(repo_path))
    else:
        recorded_repo = _session_repo(sid)
        if recorded_repo is not None:
            effective_repo = _normalize_repo_root(recorded_repo)

    resume_needed = False
    pending: list[dict[str, Any]] = []
    with _LOCK:
        is_created = sid in _STATE["created"]
        if sid not in _STATE["prompted"]:
            _remember("prompted", sid)
            if sid not in _STATE["started_pushed"]:
                _remember("started_pushed", sid)
                resume_needed = True
        pending = list(_STATE["pending"].pop(sid, ()))

    injected: list[dict[str, Any]] = []
    if resume_needed:
        card = push_boundary("session_resume", sid)
        if effective_repo is not None:
            _claim_repo_pushed(sid, "session_resume")
        if _injectable(card):
            injected.append(card)
    if effective_repo is not None:
        boundary = "session_start" if is_created else "session_resume"
        if _claim_repo_pushed(sid, boundary):
            card = push_boundary(boundary, sid)
            if _injectable(card):
                injected.append(card)
    else:
        for card in pending:
            if _injectable(card):
                injected.append(card)
    card_segment = _format_injection(injected) if injected else ""
    card_lines = len(card_segment.splitlines()) if card_segment else 0
    header_budget = min(HEADER_SEGMENT_MAX_LINES, INJECTION_MAX_LINES - card_lines)
    header_segment = ""
    if header_budget >= 3:
        try:
            if effective_repo is not None:
                header = header_context(
                    sid, scope=scope, repo_root=effective_repo, max_lines=header_budget
                )
            else:
                header = header_context(sid, scope=scope, max_lines=header_budget)
        except Exception as exc:  # noqa: BLE001 - header splice must not break prompts
            _record_error("header_context", exc)
            header = {}
        header_segment = str(header.get("segment") or "")
    parts = [part for part in (header_segment, card_segment) if part]
    if not parts:
        return text, []
    parts.append(text)
    return "\n\n".join(parts), injected


def on_governance_submit(payload: Any, session_id: str = "") -> Optional[dict[str, Any]]:
    """Map a governance submission to ``pre_closure`` / ``pre_high_risk``."""
    if not isinstance(payload, dict):
        return None
    submission_type = str(payload.get("submission_type") or "")
    boundary = ""
    if submission_type == "GN-004":
        boundary = "pre_closure"
    elif submission_type == "anchor":
        anchor = payload.get("anchor")
        if isinstance(anchor, dict) and str(anchor.get("handover_status") or "") == "已闭合":
            boundary = "pre_closure"
    elif submission_type == "contract":
        boundary = "pre_high_risk"
    if not boundary:
        return None
    return push_boundary(boundary, str(session_id or ""))


def observe_kernel_event(event: Any) -> Optional[dict[str, Any]]:
    """Observe kernel events that approximate the non-prompt boundaries."""
    if not isinstance(event, dict):
        return None
    event_type = str(event.get("type") or "")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}

    if event_type == "session.created":
        info = data.get("info") if isinstance(data.get("info"), dict) else data
        sid = info.get("id") or data.get("sessionID") or ""
        return note_session_created(
            str(sid or ""),
            agent=str(info.get("agent") or ""),
            parent_id=str(info.get("parentID") or ""),
            title=str(info.get("title") or ""),
        )

    if event_type in ("permission.v2.asked", "permission.asked"):
        action = str(data.get("action") or data.get("tool") or "").strip().lower()
        if action not in HIGH_RISK_ACTIONS:
            return None
        sid = str(event.get("sessionID") or data.get("sessionID") or "")
        if not _is_root_session(str(data.get("agent") or ""), "", ""):
            return None
        card = push_boundary("pre_high_risk", sid)
        _queue_for_prompt(sid, card)
        return card

    return None


def latest(session_id: str = "") -> Optional[dict[str, Any]]:
    with _LOCK:
        return _STATE["latest"].get(str(session_id or ""))


def log_entries(limit: int = 50) -> list[dict[str, Any]]:
    try:
        n = int(limit)
    except (TypeError, ValueError):
        n = 50
    n = max(1, min(200, n))
    with _LOCK:
        return list(_STATE["log"])[-n:]


def errors() -> list[dict[str, Any]]:
    with _LOCK:
        return list(_STATE["errors"])


def snapshot() -> dict[str, Any]:
    with _LOCK:
        return {
            "enabled": bool(_STATE.get("enabled")),
            "created": sorted(_STATE["created"]),
            "prompted": sorted(_STATE["prompted"]),
            "latest_sessions": sorted(_STATE["latest"]),
            "log": list(_STATE["log"]),
            "errors": list(_STATE["errors"]),
        }


def configure(
    *,
    enabled: Optional[bool] = None,
    push_fn: Any = _UNSET,
    publisher: Any = _UNSET,
    leaf_provider: Any = _UNSET,
    header_scope: Any = _UNSET,
    header_registry: Any = _UNSET,
    reset: bool = False,
) -> None:
    """Test / bridge composition hook.  ``_UNSET`` means keep current value."""
    with _LOCK:
        if reset:
            _STATE["created"].clear()
            _STATE["prompted"].clear()
            _STATE["started_pushed"].clear()
            _STATE["pending"].clear()
            _STATE["latest"].clear()
            _STATE["log"].clear()
            _STATE["errors"].clear()
            _STATE["header_seen"].clear()
            _STATE["header_log"].clear()
            _STATE["session_repo"].clear()
            _STATE["repo_pushed"].clear()
        if enabled is not None:
            _STATE["enabled"] = bool(enabled)
        if push_fn is not _UNSET:
            _STATE["push_fn"] = push_fn
        if publisher is not _UNSET:
            _STATE["publisher"] = publisher
        if leaf_provider is not _UNSET:
            _STATE["leaf_provider"] = leaf_provider
        if header_scope is not _UNSET:
            _STATE["header_scope"] = header_scope
        if header_registry is not _UNSET:
            _STATE["header_registry"] = header_registry


def reset_state() -> None:
    configure(reset=True)


__all__ = [
    "BOUNDARIES",
    "CARD_SEGMENT_MAX_LINES",
    "HEADER_SEGMENT_MAX_LINES",
    "HEADER_DOC_LIMIT",
    "INJECTION_MAX_LINES",
    "HIGH_RISK_ACTIONS",
    "build_header_segment",
    "build_header_segment_from_records",
    "capture_declared_docs",
    "configure",
    "enumerate_scope_documents",
    "errors",
    "format_header_context",
    "header_context",
    "header_log_entries",
    "header_records",
    "header_state",
    "latest",
    "log_entries",
    "make_d2_leaf_provider",
    "note_session_created",
    "observe_kernel_event",
    "on_governance_submit",
    "prepare_prompt",
    "push_boundary",
    "records_from_candidate_rows",
    "registry_scope_prefixes",
    "reset_state",
    "session_id_from_result",
    "session_scope",
    "snapshot",
]
