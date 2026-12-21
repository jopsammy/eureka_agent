"""CUI closure gate composition (W1-C5).

This module is the *only* place where the CUI checkpoint gate reads Homura
pending candidates.  It deliberately does **not** touch ``.anchors`` and never
calls Homura: it reads the same append-only pending JSONL that module0 D2 writes
(``pending_candidates.jsonl``) and turns it into the host closure decision that
``cui.core`` asks for.

Semantic boundary (must stay explicit):

* ``CuiRuntime.checkpoint()``'s closure gate is **not** the Prokaryon closure
  semantics.  Both consume the *same pending truth source* (D2 pending rows),
  but they are two different closure concepts.  Attaching this provider does not
  merge them and does not make the CUI checkpoint a Prokaryon closure preflight.

Ordering (identical to the historical ``compat.TrackARuntime._closure_policy``):

1. provider raises -> ``REJECTED / pending_unavailable`` (fail closed);
2. any pending row whose ``closure_relevant`` is not ``False`` (``None`` counts)
   -> ``REJECTED / pending_candidates`` (+ ``pending_count``);
3. Homura not fresh -> ``PENDING_ARBITRATION / homura_not_fresh``;
4. otherwise -> ``ALLOWED / ok``.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any

PENDING_ENV = "EUREKA_ANCHOR_PENDING"
PENDING_DIR_ENV = "EUREKA_ANCHOR_PENDING_DIR"
PENDING_FILE = "pending_candidates.jsonl"
_DISABLED_VALUES = frozenset({"0", "false", "off", "no"})

_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[3]
_MODULE0_ROOT = _PROJECT_ROOT / "modules" / "模块0_核适配层"


def _module0() -> Any:
    """Import module0 lazily; any import failure propagates (fail closed)."""

    try:
        import u0_anchor_d2 as module  # type: ignore
    except Exception:
        root = str(_MODULE0_ROOT)
        if root not in sys.path:
            sys.path.insert(0, root)
        import u0_anchor_d2 as module  # type: ignore
    return module


def _disabled_value(raw: Any) -> bool:
    return str(raw or "").strip().lower() in _DISABLED_VALUES


def _module_switch_off(module: Any) -> bool:
    """``module0.pending_disabled()`` when present (W1-C9 master switch)."""

    probe = getattr(module, "pending_disabled", None)
    if not callable(probe):
        return False
    return bool(probe())


def _resolve_default_dir(module: Any) -> tuple[str, str]:
    """Return ``(source, directory)`` for the non-explicit pending path."""

    raw = str(os.environ.get(PENDING_DIR_ENV, "") or "").strip()
    if raw:
        return "env_dir", raw
    resolver = getattr(module, "default_pending_dir", None)
    if not callable(resolver):
        raise RuntimeError("u0_anchor_d2.default_pending_dir is unavailable")
    return "module_default", str(resolver())


def _same_path(left: Any, right: Any) -> bool:
    try:
        return os.path.normcase(os.path.abspath(str(left))) == os.path.normcase(
            os.path.abspath(str(right))
        )
    except Exception:
        return False


def _parse_iso(value: Any) -> datetime:
    text = str(value or "").strip()
    if not text:
        raise ValueError("empty ISO8601 value")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _row_expired(row: Mapping[str, Any], now: datetime) -> bool:
    try:
        return _parse_iso(row.get("hard_ttl_at")) < now
    except (ValueError, TypeError):
        return False


def _fill_counts(status: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    """Populate ``total/blocking/acked/expired`` from raw pending rows."""

    now = datetime.now(timezone.utc)
    total = len(rows)
    blocking = 0
    expired = 0
    for row in rows:
        if isinstance(row, Mapping) and row.get("closure_relevant") is False:
            continue
        blocking += 1
        if isinstance(row, Mapping) and _row_expired(row, now):
            expired += 1
    status["total"] = total
    status["blocking"] = blocking
    status["acked"] = max(0, total - blocking)
    status["expired"] = expired


def _read_pending_rows(directory: str) -> list[dict[str, Any]]:
    """Read the pending JSONL.  Missing file -> ``[]``; any read/parse error raises."""

    target = pathlib.Path(directory)
    if not target.is_file():
        target = target / PENDING_FILE
    try:
        text = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    rows: list[dict[str, Any]] = []
    for index, line in enumerate(text.splitlines(), 1):
        payload = line.strip()
        if not payload:
            continue
        try:
            row = json.loads(payload)
        except ValueError as exc:
            raise ValueError(f"pending row #{index} is not JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(
                f"pending row #{index} is not an object: {type(row).__name__}"
            )
        rows.append(row)
    return rows


def _rows_for_default(module: Any, directory: str) -> list[dict[str, Any]]:
    """Read the default pending truth source, consuming ack/TTL when possible.

    Preference is ``module0.pending_blocking_rows()`` (ack-active rows excluded,
    TTL-expired rows kept with ``expired=True``).  It is only trusted when the
    engine's store points at the resolved directory; otherwise the raw JSONL is
    read so rows on disk are never silently dropped.
    """

    blocking_fn = getattr(module, "pending_blocking_rows", None)
    if not callable(blocking_fn):
        return _read_pending_rows(directory)
    raw = _read_pending_rows(directory)  # validates JSON (fail-closed)
    store_fn = getattr(module, "pending_store_dir", None)
    store_dir = str(store_fn() or "") if callable(store_fn) else ""
    if store_dir and _same_path(store_dir, directory):
        return list(blocking_fn())
    return raw


def d2_pending_provider(
    pending_dir: str | os.PathLike[str] | None = None,
) -> Callable[[], list[dict[str, Any]]]:
    """Return a pending-candidate provider over the D2 pending truth source.

    Explicit ``pending_dir`` -> read that JSONL (test / ops path; unchanged).
    Otherwise ``EUREKA_ANCHOR_PENDING`` (or module0 ``pending_disabled()``) is
    checked first: when off, an empty read-only provider is returned without
    reading the default directory (``reason="master_switch_off"``).  When on,
    ``EUREKA_ANCHOR_PENDING_DIR`` -> module0 ``default_pending_dir()`` and
    ``pending_blocking_rows()`` is preferred so acks/TTL are honoured.
    Read / import failures raise, which the CUI gate turns into
    ``pending_unavailable`` (never a silent allow).
    """

    explicit = pending_dir is not None and bool(str(pending_dir).strip())
    explicit_dir = str(pending_dir) if explicit else None

    def provider() -> list[dict[str, Any]]:
        if explicit_dir is not None:
            return _read_pending_rows(explicit_dir)
        if _disabled_value(os.environ.get(PENDING_ENV, "")):
            return []
        module = _module0()
        if _module_switch_off(module):
            return []
        _source, directory = _resolve_default_dir(module)
        return _rows_for_default(module, directory)

    provider.status = lambda: pending_provider_status(explicit_dir)  # type: ignore[attr-defined]
    provider.pending_dir = explicit_dir  # type: ignore[attr-defined]
    return provider


def pending_provider_status(
    pending_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Read-only observation of the provider resolution (never raises).

    ``source`` is one of ``explicit_dir`` / ``env_dir`` / ``module_default`` /
    ``master_switch``; ``state`` is ``ok`` / ``disabled`` / ``unavailable``.
    When the master switch is off the default directory is **not** read.
    """

    explicit = pending_dir is not None and bool(str(pending_dir).strip())
    status: dict[str, Any] = {
        "disabled": False,
        "source": "explicit_dir" if explicit else "",
        "store_dir": str(pending_dir) if explicit else "",
        "blocking": 0,
        "total": 0,
        "acked": 0,
        "expired": 0,
        "state": "ok",
        "last_error": None,
        "reason": "",
    }
    try:
        if explicit:
            _fill_counts(status, _read_pending_rows(str(pending_dir)))
            return status
        if _disabled_value(os.environ.get(PENDING_ENV, "")):
            status.update(
                disabled=True,
                source="master_switch",
                state="disabled",
                reason="master_switch_off",
            )
            return status
        module = _module0()
        if _module_switch_off(module):
            status.update(
                disabled=True,
                source="master_switch",
                state="disabled",
                reason="master_switch_off",
            )
            return status
        source, directory = _resolve_default_dir(module)
        status["source"] = source
        status["store_dir"] = directory
        store_fn = getattr(module, "pending_store_dir", None)
        store_dir = str(store_fn() or "") if callable(store_fn) else ""
        status_fn = getattr(module, "pending_status", None)
        if callable(status_fn) and store_dir and _same_path(store_dir, directory):
            observed = status_fn() or {}
            for key in ("blocking", "total", "acked", "expired"):
                status[key] = int(observed.get(key, 0) or 0)
            if observed.get("last_error"):
                status["last_error"] = observed.get("last_error")
            return status
        _fill_counts(status, _rows_for_default(module, directory))
        return status
    except Exception as exc:  # noqa: BLE001 - observation must never raise
        status["state"] = "unavailable"
        status["last_error"] = f"{type(exc).__name__}: {exc}"[:400]
        return status


def closure_policy(
    runtime: Any,
    provider: Callable[[], Any] | None,
) -> Callable[[], dict[str, Any]]:
    """Build the host closure policy for ``runtime`` (single source of truth)."""

    def policy() -> dict[str, Any]:
        if provider is not None:
            try:
                pending = provider()
            except Exception:
                return {
                    "allowed": False,
                    "state": "REJECTED",
                    "reason": "pending_unavailable",
                    "closure_relevant": True,
                }
            blocking: list[Any] = []
            for row in pending or ():
                if isinstance(row, Mapping):
                    value = row.get("closure_relevant")
                else:
                    value = getattr(row, "closure_relevant", None)
                if value is not False:
                    blocking.append(row)
            if blocking:
                return {
                    "allowed": False,
                    "state": "REJECTED",
                    "reason": "pending_candidates",
                    "closure_relevant": True,
                    "pending_count": len(blocking),
                }
        snap = runtime.freshness.snapshot()
        if snap.get("homura_down"):
            return {
                "allowed": False,
                "state": "PENDING_ARBITRATION",
                "reason": "homura_not_fresh",
                "closure_relevant": True,
                "homura_state": snap.get("state"),
            }
        return {
            "allowed": True,
            "state": "ALLOWED",
            "reason": "ok",
            "closure_relevant": False,
        }

    return policy


def attach_d2_closure_provider(
    runtime: Any,
    pending_dir: str | os.PathLike[str] | None = None,
) -> bool:
    """Attach the D2-backed closure provider to ``runtime``.

    Two runtime shapes are supported:

    * a runtime exposing ``set_closure_pending_provider`` (host facade) -> the
      provider itself is registered (the facade applies its own policy);
    * a runtime exposing only ``set_closure_policy`` (core runtime) -> the built
      ``closure_policy(runtime, provider)`` callable is installed.

    Returns ``True`` when a hook was installed, ``False`` when the runtime has
    neither entry point (caller keeps the previous, unrestricted behaviour).
    """

    provider = d2_pending_provider(pending_dir)
    register = getattr(runtime, "set_closure_pending_provider", None)
    if callable(register):
        register(provider)
        return True
    install = getattr(runtime, "set_closure_policy", None)
    if callable(install):
        install(closure_policy(runtime, provider))
        return True
    return False


__all__ = [
    "PENDING_ENV",
    "PENDING_DIR_ENV",
    "PENDING_FILE",
    "attach_d2_closure_provider",
    "closure_policy",
    "d2_pending_provider",
    "pending_provider_status",
]
