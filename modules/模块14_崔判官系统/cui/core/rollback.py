"""Guarded rollback for ``cui.core/1.0.0``.

A rollback capability is single-use, expiring, and bound to a root plus a path
set.  Each path is guarded by ``expected_post_image``; mismatches become
``conflict`` entries and never block other paths.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from ..constants import CORE_VERSION, PROTECTED_PREFIXES
from ..errors import CuiError
from ..ports import CasPort, ClockPort, FsPort, GovernancePort, TelemetryPort
from ..types import Capability

# Distinct from GC keep_last_n_roots / keep_versions_per_path / g8 threshold.
rto_k = 7

# ``public/`` is the contract carrier: it is protected even when a host injects
# a narrower protected-prefix policy (URSL G2 keeps this safety default).
ALWAYS_PROTECTED_PREFIXES = ("public/",)

_HEX = frozenset("0123456789abcdef")


def normalize_hash(value: Any) -> str | None:
    """Return a canonical ``sha256:<hex>`` / ``md5:<hex>`` representation.

    URSL G5: the same content hash must compare equal whether it arrives bare
    (adapters, ``before_hash``) or prefixed (CAS/content oid, tests).  Values
    that are not a recognised digest are returned unchanged so callers can
    still surface them as evidence.
    """

    if value is None:
        return None
    text = str(value)
    lowered = text.lower()
    if lowered.startswith("sha256:"):
        body = lowered[7:]
        return "sha256:" + body if len(body) == 64 and set(body) <= _HEX else text
    if lowered.startswith("md5:"):
        body = lowered[4:]
        return "md5:" + body if len(body) == 32 and set(body) <= _HEX else text
    if len(text) == 64 and set(lowered) <= _HEX:
        return "sha256:" + lowered
    if len(text) == 32 and set(lowered) <= _HEX:
        return "md5:" + lowered
    return text


def normalize_rel_path(path: str) -> str:
    value = str(path).replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    if not value:
        raise CuiError("CUI-E-100", "empty path", field="path")
    if "\x00" in value:
        raise CuiError("CUI-E-116", "path contains NUL/control", field="path")
    if value.startswith("/"):
        raise CuiError("CUI-E-101", "absolute path is outside the worktree", field="path")
    if len(value) >= 2 and value[1] == ":":
        raise CuiError("CUI-E-101", "drive path is outside the worktree", field="path")
    segments = value.split("/")
    if any(segment == ".." for segment in segments):
        raise CuiError("CUI-E-102", "path traversal is rejected", field="path")
    if any(segment == "" for segment in segments):
        raise CuiError("CUI-E-114", "empty path segment is rejected", field="path")
    return value


def is_protected(
    path: str, protected_prefixes: Iterable[str] | None = None
) -> bool:
    """Return True when ``path`` is protected.

    ``protected_prefixes`` is injectable (URSL G2) so a host can allow its UI
    and i18n paths to roll back.  ``public/`` remains protected regardless
    of injection because it is the contract carrier.
    """

    rel = str(path).replace("\\", "/")
    injected = (
        tuple(PROTECTED_PREFIXES)
        if protected_prefixes is None
        else tuple(str(item) for item in protected_prefixes)
    )
    prefixes = tuple(dict.fromkeys((*ALWAYS_PROTECTED_PREFIXES, *injected)))
    return any(
        rel == prefix.rstrip("/") or rel.startswith(prefix)
        for prefix in prefixes
    )


def _coerce_capability(value: Any) -> Capability:
    if isinstance(value, Capability):
        return value
    if isinstance(value, Mapping):
        try:
            return Capability(
                capability_id=str(value["capability_id"]),
                root=str(value["root"]),
                paths=tuple(str(p) for p in value.get("paths", ())),
                expires_at=float(value.get("expires_at", 0.0)),
                used=bool(value.get("used", False)),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise CuiError("CUI-E-401", f"invalid capability: {exc}", field="capability") from exc
    raise CuiError("CUI-E-401", "invalid capability object", field="capability")


def check_capability(
    capability: Any,
    *,
    now_epoch: float,
    target_root: str | None = None,
    requested_paths: Iterable[str] | None = None,
    used_ids: Iterable[str] = (),
) -> dict[str, Any]:
    cap = _coerce_capability(capability)
    used = {str(item) for item in used_ids}
    if cap.used or cap.capability_id in used:
        return {"valid": False, "code": "CUI-E-401", "reason": "already_used"}
    if float(cap.expires_at) <= float(now_epoch):
        return {"valid": False, "code": "CUI-E-401", "reason": "expired"}
    if target_root is not None and str(target_root) != cap.root:
        return {"valid": False, "code": "CUI-E-406", "reason": "root_binding_mismatch"}
    if requested_paths is not None:
        bound = {normalize_rel_path(path) for path in cap.paths}
        requested = {normalize_rel_path(path) for path in requested_paths}
        if not requested.issubset(bound):
            return {
                "valid": False,
                "code": "CUI-E-406",
                "reason": "paths_binding_mismatch",
                "unbound": sorted(requested - bound),
            }
    return {"valid": True, "code": None, "reason": None}


def _stat_hash(fs: FsPort, path: str) -> str | None:
    stat = fs.stat(path)
    if stat is None:
        return None
    if isinstance(stat, str):
        return normalize_hash(stat)
    if isinstance(stat, Mapping):
        if stat.get("exists") is False:
            return None
        for key in ("content_oid", "sha256", "hash", "md5"):
            value = stat.get(key)
            if value:
                return normalize_hash(value)
    return None


def _expected_map(
    expected_post_image: Any, paths: Sequence[str]
) -> dict[str, Any]:
    if expected_post_image is None:
        return {path: None for path in paths}
    if isinstance(expected_post_image, Mapping):
        return {
            normalize_rel_path(str(key)): normalize_hash(value)
            for key, value in expected_post_image.items()
        }
    values = list(expected_post_image)
    return {
        path: normalize_hash(values[index]) if index < len(values) else None
        for index, path in enumerate(paths)
    }


@dataclass(frozen=True)
class RollbackResult:
    applied: tuple[str, ...]
    conflict: tuple[dict[str, Any], ...]
    skipped: tuple[dict[str, Any], ...]
    coverage: str
    capability_id: str
    root: str
    cancelled: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "applied": list(self.applied),
            "conflict": [dict(item) for item in self.conflict],
            "skipped": [dict(item) for item in self.skipped],
            "coverage": self.coverage,
            "capability_id": self.capability_id,
            "root": self.root,
            "cancelled": bool(self.cancelled),
        }


class RollbackExecutor:
    """Guard-and-apply executor over a reverse delta mapping."""

    def __init__(
        self,
        fs: FsPort,
        cas: CasPort,
        clock: ClockPort,
        *,
        journal: Any | None = None,
        telemetry: TelemetryPort | None = None,
        governance: GovernancePort | None = None,
        protected_prefixes: Iterable[str] | None = None,
    ) -> None:
        self._fs = fs
        self._cas = cas
        self._clock = clock
        self._journal = journal
        self._telemetry = telemetry
        self._governance = governance
        self._protected_prefixes = (
            None if protected_prefixes is None else tuple(str(item) for item in protected_prefixes)
        )
        self._used: set[str] = set()

    @property
    def used_capabilities(self) -> frozenset[str]:
        return frozenset(self._used)

    def verify_capability(
        self,
        capability: Any,
        *,
        target_root: str | None = None,
        paths: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        return check_capability(
            capability,
            now_epoch=self._clock.now_utc().timestamp(),
            target_root=target_root,
            requested_paths=paths,
            used_ids=self._used,
        )

    def execute(
        self,
        capability: Any,
        paths: Sequence[str],
        expected_post_image: Any = None,
        *,
        reverse_deltas: Mapping[str, Mapping[str, Any]] | None = None,
        target_root: str | None = None,
        session_id: str | None = None,
        cancel_check: Any | None = None,
    ) -> dict[str, Any]:
        cap = _coerce_capability(capability)
        requested = [normalize_rel_path(path) for path in paths]
        now_epoch = self._clock.now_utc().timestamp()
        target = target_root if target_root is not None else cap.root
        verdict = check_capability(
            cap,
            now_epoch=now_epoch,
            target_root=target,
            requested_paths=requested,
            used_ids=self._used,
        )
        if not verdict["valid"]:
            raise CuiError(
                verdict["code"] or "CUI-E-401",
                f"capability invalid: {verdict['reason']}",
                field="capability",
                details=verdict,
            )

        # Capability is consumed even when every path ends up skipped/conflict.
        self._used.add(cap.capability_id)

        for path in requested:
            if is_protected(path, self._protected_prefixes):
                raise CuiError(
                    "CUI-E-404",
                    "protected path cannot be rolled back",
                    field="path",
                    details={"path": path},
                )

        reverse = {
            normalize_rel_path(str(key)): dict(value)
            for key, value in (reverse_deltas or {}).items()
        }
        expected_map = _expected_map(expected_post_image, requested)
        applied: list[str] = []
        conflict: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        cancelled = False

        for path in requested:
            # Cancellation fence: only at path boundaries, never inside an
            # atomic write + its verification.
            if cancel_check is not None and bool(cancel_check()):
                cancelled = True
                break
            delta = reverse.get(path)
            if delta is None:
                skipped.append({"path": path, "reason": "no_delta"})
                continue
            expected = expected_map.get(path)
            current = _stat_hash(self._fs, path)
            if expected is not None and current != expected:
                already = normalize_hash(
                    delta.get("result_hash") or delta.get("before_hash")
                )
                if already is not None and current == already:
                    skipped.append({"path": path, "reason": "already_rolled_back"})
                else:
                    conflict.append(
                        {
                            "path": path,
                            "reason": "guard_mismatch",
                            "expected_post": expected,
                            "current": current,
                        }
                    )
                continue

            kind = str(delta.get("kind", "write")).lower()
            try:
                if kind in ("unlink", "delete", "remove"):
                    self._fs.unlink(path, expected_pre_hash=expected or current or "")
                else:
                    data = delta.get("data")
                    if data is None:
                        oid = delta.get("content_oid") or delta.get("before_oid")
                        if oid:
                            data = self._cas.get(str(oid))
                    if data is None:
                        data = b""
                    if isinstance(data, str):
                        data = data.encode("utf-8")
                    elif not isinstance(data, (bytes, bytearray, memoryview)):
                        data = bytes(data)
                    self._fs.write_atomic(
                        path,
                        bytes(data),
                        expected_pre_hash=expected if expected is not None else current,
                    )
            except CuiError as exc:
                conflict.append(
                    {"path": path, "reason": exc.code, "message": str(exc)}
                )
                continue

            desired = normalize_hash(
                delta.get("result_hash") or delta.get("before_hash")
            )
            if desired is not None:
                actual = _stat_hash(self._fs, path)
                if actual != desired:
                    conflict.append(
                        {
                            "path": path,
                            "reason": "verify_failed",
                            "expected_result": desired,
                            "actual": actual,
                        }
                    )
                    continue
            applied.append(path)

        # URSL G4: skipped must degrade coverage.  ``complete`` is only allowed
        # when every requested path was applied (conflict == skipped == 0).
        coverage = (
            "complete"
            if not conflict and not skipped and len(applied) == len(requested)
            else "partial"
        )
        result = RollbackResult(
            applied=tuple(applied),
            conflict=tuple(conflict),
            skipped=tuple(skipped),
            coverage=coverage,
            capability_id=cap.capability_id,
            root=cap.root,
            cancelled=cancelled,
        )
        self._audit(cap, requested, result, session_id=session_id)
        return result.to_dict()

    def _audit(
        self,
        capability: Capability,
        paths: Sequence[str],
        result: RollbackResult,
        *,
        session_id: str | None,
    ) -> None:
        if self._journal is not None:
            self._journal.append(
                {
                    "v": CORE_VERSION,
                    "kind": "rollback",
                    "ts": self._clock.now_utc().isoformat(),
                    "session_id": session_id,
                    "root": capability.root,
                    "coverage": result.coverage,
                    "paths": list(paths),
                    "payload": {
                        "capability_id": capability.capability_id,
                        "applied": list(result.applied),
                        "conflict": [dict(item) for item in result.conflict],
                        "skipped": [dict(item) for item in result.skipped],
                    },
                    "idempotency_key": "",
                },
                sync=True,
            )
        if self._telemetry is not None:
            trace_id = capability.capability_id
            self._telemetry.event(
                "rollback",
                {
                    "applied": len(result.applied),
                    "conflict": len(result.conflict),
                    "skipped": len(result.skipped),
                    "coverage": result.coverage,
                },
                trace_id=trace_id,
            )
