"""Deprecated compatibility shims (composition root).

The historical ``TrackARuntime`` / ``TrackBRuntime`` / ``DJCT`` facades stay
available for one MINOR cycle.  They never re-implement core semantics: every
write goes through ``cui.core/1.0.0`` via :class:`cui.api.CuiRuntime`.  This
module is deliberately *not* under ``cui.adapters`` (adapters must not import
core).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, Mapping, Sequence

from .api import FIVE_TIMEPOINTS, CuiRuntime, create_runtime
from .closure_provider import closure_policy
from .core.policy import assert_not_reduced, validate_theta
from .errors import CuiError
from .root.normalize import path_normalize
from .types import HostEvent


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class TrackARuntime:
    """Legacy facade over a unified workspace runtime."""

    def __init__(
        self,
        runtime_or_worktree: Any = None,
        data_dir: str | None = None,
        config: Mapping[str, Any] | None = None,
        instance_id: str | None = None,
        acquire_lock: bool = True,
        **kwargs: Any,
    ) -> None:
        del instance_id
        self._config = dict(config or {})
        self._acquire_lock = bool(acquire_lock)
        self._bundle: CuiRuntime | None = None
        self._source_seq = 0
        if isinstance(runtime_or_worktree, CuiRuntime):
            self._bundle = runtime_or_worktree
            self._runtime = runtime_or_worktree.runtime
        elif runtime_or_worktree is not None and hasattr(runtime_or_worktree, "checkpoint"):
            self._runtime = runtime_or_worktree
            self._bundle = None
        else:
            workspace = os.path.abspath(str(runtime_or_worktree or os.getcwd()))
            chosen_data = os.path.abspath(data_dir or workspace)
            self._bundle = create_runtime(
                workspace=workspace,
                data_dir=chosen_data,
                backend=str(self._config.get("backend", "fs")),
                attach=True,
                enable_write_lock=self._acquire_lock,
                **kwargs,
            )
            self._runtime = self._bundle.runtime
        self.worktree = os.path.abspath(
            str(getattr(self._runtime, "workspace", None) or getattr(self._bundle, "workspace", os.getcwd()))
        )
        self.data_dir = str(getattr(self._bundle, "data_dir", None) or "")
        self.excludes = frozenset(self._config.get("excludes", ()))
        # f37 B-HOM-01: host-side closure policy.  The host (not core) knows the
        # Homura pending/freshness semantics; core only receives the decision.
        self._closure_pending_provider: Any = None
        installer = getattr(self._runtime, "set_closure_policy", None)
        if callable(installer):
            installer(self._closure_policy)

    # ------------------------------------------------------ closure policy
    def set_closure_pending_provider(self, provider) -> None:
        """Register (or clear) the pending-candidate provider (host layer)."""

        self._closure_pending_provider = provider if callable(provider) else None

    def _closure_policy(self) -> dict[str, Any]:
        """Host closure decision wired into ``runtime.checkpoint`` (B-HOM-01).

        Order: a pending candidate relevant to closure (``closure_relevant`` is
        not ``False``) rejects; a provider that raises is fail-closed; a
        Homura-down freshness snapshot defers to arbitration; else allowed.
        Pending records are read-only here and nothing is written to
        ``.anchors``.  The decision itself lives in
        :mod:`cui.closure_provider` (single source; no duplicated branch).
        """

        return closure_policy(self._runtime, self._closure_pending_provider)()

    # ------------------------------------------------------------- lifecycle
    def _ensure_attached(self) -> None:
        if getattr(self._runtime, "state", "init") == "init":
            if self._bundle is not None:
                self._bundle.attach()
            else:
                self._runtime.attach()

    @property
    def state(self) -> str:
        return str(getattr(self._runtime, "state", "unknown"))

    @property
    def read_only(self) -> bool:
        return bool(getattr(self._runtime, "read_only", False)) or self.state in (
            "degraded",
            "stopped",
        )

    @property
    def last_seq(self) -> int:
        publisher = getattr(self._runtime, "publisher", None)
        return int(getattr(publisher, "seq", 0))

    @property
    def parent_root(self) -> str | None:
        publisher = getattr(self._runtime, "publisher", None)
        root = getattr(publisher, "root_ref", None)
        return None if root is None else str(root.root_hash)

    @property
    def last_coverage(self) -> str | None:
        publisher = getattr(self._runtime, "publisher", None)
        return getattr(publisher, "coverage", None)

    @property
    def reasons(self) -> list[Any]:
        return []

    # ------------------------------------------------------------- ingest
    def _next_source_seq(self) -> int:
        self._source_seq += 1
        return self._source_seq

    def ingest(self, signal: Mapping[str, Any], sync: bool = False) -> dict[str, Any]:
        del sync
        self._ensure_attached()
        if not isinstance(signal, Mapping):
            raise CuiError("CUI-E-100", "signal must be an object", field="signal")
        fields = HostEvent.__dataclass_fields__
        payload = {key: value for key, value in signal.items() if key in fields}
        payload.setdefault("event_type", str(signal.get("type", "fs.changed")))
        payload.setdefault("source_seq", self._next_source_seq())
        payload.setdefault("source", "compat")
        payload.setdefault("attribution", "unknown")
        try:
            event = HostEvent(**payload)
        except TypeError as exc:
            raise CuiError("CUI-E-100", f"invalid signal: {exc}", field="signal") from exc
        return self._runtime.ingest(event)

    # ------------------------------------------------------------- checkpoint
    def checkpoint(
        self,
        seq: int | None = None,
        trigger: str = "manual",
        dirty_paths: Sequence[str] | None = None,
        coverage: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        self._ensure_attached()
        paths = list(dirty_paths or ())
        for raw in paths:
            normalized = path_normalize(raw).canonical
            absolute = os.path.join(self.worktree, *normalized.split("/"))
            data = None
            op = "unlink"
            if os.path.isfile(absolute):
                with open(absolute, "rb") as handle:
                    data = handle.read()
                op = "change"
            self.ingest(
                {
                    "event_type": "fs.changed",
                    "source": "compat",
                    "source_seq": self._next_source_seq(),
                    "session_id": session_id,
                    "payload": {"path": normalized, "op": op, "data": data},
                }
            )
        if session_id:
            self._runtime._last_session_id = session_id
        previous_root = self.parent_root
        ref = self._runtime.checkpoint(trigger_id=trigger, coverage=coverage)
        return {
            "seq": int(ref.seq),
            "root": ref.root,
            "parent_root": previous_root,
            "coverage": ref.coverage,
            "delta_id": ref.manifest_oid,
            "paths": paths,
            "trigger": trigger,
            "status": "published",
        }

    def checkpoint_ref(self) -> Any:
        return self._runtime.checkpoint_ref()

    def verify(self, paths: Sequence[str]) -> list[dict[str, Any]]:
        self._ensure_attached()
        target = list(paths)
        report = self._runtime.verify(target)
        mismatch = set(report.get("hash_mismatch", ()))
        missing = set(report.get("missing", ()))
        missing_content = set(report.get("missing_content", ()))
        results: list[dict[str, Any]] = []
        for path in target:
            if path in mismatch:
                reason: str | None = "hash_mismatch"
            elif path in missing:
                reason = "missing"
            elif path in missing_content:
                reason = "missing_content"
            else:
                reason = None
            results.append(
                {
                    "path": path,
                    "expected": None,
                    "actual": None,
                    "ok": reason is None,
                    "reason": reason,
                    # F-2 additive: expose CAS reachability per path so callers
                    # can distinguish a missing workspace file from a deleted
                    # content blob without re-querying the runtime.
                    "missing_content": path in missing_content,
                }
            )
        return results

    def rollback(
        self,
        paths: Sequence[str],
        expected_post_image: Any = None,
        seq: int | None = None,
    ) -> dict[str, Any]:
        del seq
        self._ensure_attached()
        capability = self._runtime.issue_capability({"paths": list(paths), "ttl_ms": 60000})
        return self._runtime.rollback(capability, list(paths), expected_post_image)

    def record_timepoint(
        self,
        timepoint: str,
        agent: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        coverage: str | None = None,
    ) -> dict[str, Any]:
        del agent, seq
        if not timepoint:
            raise CuiError("CUI-E-407", "timepoint is required", field="timepoint")
        if session_id:
            self._runtime._last_session_id = session_id
        ref = self._runtime.checkpoint(trigger_id=timepoint, coverage=coverage)
        result = dict(ref.full())
        result["timepoint"] = timepoint
        result["status"] = "published"
        return result

    @staticmethod
    def request_theta(theta: Mapping[str, Any]) -> Mapping[str, Any]:
        return validate_theta(theta)

    @staticmethod
    def reject_reduction(requested: Mapping[str, Any] | Any) -> dict[str, Any]:
        values = requested.get("mandatory_checkpoints", ()) if isinstance(requested, Mapping) else requested
        assert_not_reduced(values, FIVE_TIMEPOINTS)
        return {"mandatory_checkpoints": list(values)}

    def set_snapshot(self, enabled: bool) -> dict[str, Any]:
        return {"snapshot": bool(enabled), "trackA_independent": True}

    def simulate_g8(
        self,
        reason: str,
        trigger: str = "health",
        behavior: str = "disable_rollback",
    ) -> dict[str, Any]:
        self._ensure_attached()
        for _ in range(3):
            self._runtime.report_health(False, reason)
        health = self._runtime.healthz()
        health["trigger"] = trigger
        health["behavior"] = behavior
        health["reason"] = reason
        return health

    def recover(self) -> dict[str, Any]:
        return self._runtime.recover()

    def scope_filter(self, path: str) -> Any:
        try:
            normalized = path_normalize(path)
        except CuiError as exc:
            return SimpleNamespace(in_scope=False, normalized=None, reason=str(exc), code=exc.code)
        return SimpleNamespace(in_scope=True, normalized=normalized.canonical, reason="", code=None)

    def discover_paths(self) -> list[str]:
        out: list[str] = []
        data_root = os.path.realpath(self.data_dir) if self.data_dir else None
        for dirpath, dirnames, filenames in os.walk(self.worktree):
            relative_dir = os.path.relpath(dirpath, self.worktree).replace("\\", "/")
            kept: list[str] = []
            for name in sorted(dirnames):
                relative = name if relative_dir == "." else f"{relative_dir}/{name}"
                absolute = os.path.realpath(os.path.join(dirpath, name))
                if data_root and (absolute == data_root or absolute.startswith(data_root + os.sep)):
                    continue
                if name in {".git", "node_modules", "dist", "build", "out", "target"}:
                    continue
                kept.append(name)
            dirnames[:] = kept
            for name in sorted(filenames):
                relative = name if relative_dir == "." else f"{relative_dir}/{name}"
                absolute = os.path.realpath(os.path.join(dirpath, name))
                if data_root and (absolute == data_root or absolute.startswith(data_root + os.sep)):
                    continue
                out.append(relative)
        return out

    def status(self) -> dict[str, Any]:
        payload = dict(self._runtime.status())
        payload.setdefault("worktree", self.worktree)
        payload.setdefault("read_only", self.read_only)
        return payload

    def closure_preflight(
        self,
        *,
        pending_candidates: Sequence[Mapping[str, Any]] | None = None,
        homura_state: str | None = None,
    ) -> dict[str, Any]:
        """Closure preflight gate (B-HOM-01).

        Refuses closure while any pending candidate that is relevant to closure
        remains, or while the Homura state is not fresh.  ``closure_relevant``
        is emitted as an explicit boolean so the P0 scanner can observe the
        gate.  Discoverer pending records are *not* modified here: their own
        ``closure_relevant`` stays ``null``.

        With no explicit arguments this delegates to the host closure policy
        (``_closure_policy``), the same decision wired into
        ``runtime.checkpoint``; explicit arguments keep the legacy API shape.
        """
        if pending_candidates is None and homura_state is None:
            return self._closure_policy()
        pending = list(pending_candidates or ())
        blocking = [
            row
            for row in pending
            if not (isinstance(row, Mapping) and row.get("closure_relevant") is False)
        ]
        if blocking:
            return {
                "allowed": False,
                "state": "REJECTED",
                "reason": "pending_candidates",
                "closure_relevant": True,
                "pending_count": len(blocking),
            }
        raw_state = homura_state
        if raw_state is None:
            status = self.status() or {}
            raw_state = status.get("freshness_state")
        if str(raw_state).lower() in {"degraded", "stopped", "unknown"}:
            return {
                "allowed": False,
                "state": "PENDING_ARBITRATION",
                "reason": "homura_not_fresh",
                "closure_relevant": True,
                "homura_state": raw_state,
            }
        return {
            "allowed": True,
            "state": "ALLOWED",
            "reason": "ok",
            "closure_relevant": False,
        }

    def reconcile_manifests(
        self,
        manifests: Sequence[Mapping[str, Any]],
        *,
        cui_seq: int | None = None,
        cui_root: str | None = None,
    ) -> dict[str, Any]:
        """Reconcile WP-06 per-shard manifests against the CUI watermark view.

        Pure and side-effect free.  ``manifests`` is a list of plain dicts (the
        ``ShardedBaseline.manifest()`` shard rows); this method deliberately
        does **not** import the sharding module and reaches the twin projection
        only through the shared ``q_event`` / ``q_write`` vocabulary.

        Boundary: the CUI checkpoint ``last_root`` and the index ``root_hash``
        are **distinct commitments** (checkpoint-record root vs shard-DB byte
        root) and are never compared for equality; only watermarks and
        completeness are reconciled.  ``cui_seq`` / ``cui_root`` override the
        runtime status for probe injection.
        """
        projection_note = (
            "CUI root ≠ index root (distinct commitments); "
            "only watermarks/completeness reconciled"
        )
        status = self.status() or {}
        marks = status.get("watermarks") if isinstance(status, Mapping) else None
        if not isinstance(marks, Mapping):
            marks = {
                "q_event": status.get("q_event", 0),
                "q_write": status.get("q_write", 0),
            }
        try:
            cui_q_event = int(marks.get("q_event", 0) or 0)
            cui_q_write = int(marks.get("q_write", 0) or 0)
        except (TypeError, ValueError):
            cui_q_event = cui_q_write = 0
        try:
            seq = int(cui_seq) if cui_seq is not None else int(status.get("last_seq", 0) or 0)
        except (TypeError, ValueError):
            seq = 0
        root = cui_root if cui_root is not None else status.get("last_root")

        reasons: list[str] = []
        shard_reports: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        rows_total = 0
        q_event_max = 0
        q_write_max = 0
        generation_max = 0
        previous_generation: int | None = None

        entries = list(manifests or [])
        if not entries:
            reasons.append("no shards to reconcile")

        for position, entry in enumerate(entries):
            problems: list[str] = []
            label = "shard[%d]" % position
            shard_id: str | None = None
            generation: int | None = None
            rows = 0
            entry_status: Any = None
            if not isinstance(entry, Mapping):
                problems.append("entry is not an object")
            else:
                entry_status = entry.get("status")
                raw_id = entry.get("shard_id")
                if isinstance(raw_id, str) and raw_id:
                    shard_id = raw_id
                    label = raw_id
                    if raw_id in seen_ids:
                        problems.append("duplicate shard_id")
                    seen_ids.add(raw_id)
                else:
                    problems.append("missing/invalid shard_id")

                raw_gen = entry.get("generation")
                if (
                    isinstance(raw_gen, int)
                    and not isinstance(raw_gen, bool)
                    and raw_gen >= 1
                ):
                    generation = raw_gen
                else:
                    problems.append("invalid generation")

                raw_rows = entry.get("rows", 0)
                if (
                    isinstance(raw_rows, int)
                    and not isinstance(raw_rows, bool)
                    and raw_rows >= 0
                ):
                    rows = raw_rows
                else:
                    problems.append("invalid rows")

                if generation is not None:
                    if previous_generation is not None and generation < previous_generation:
                        problems.append(
                            "generation regression (%d < %d)"
                            % (generation, previous_generation)
                        )
                    previous_generation = (
                        generation
                        if previous_generation is None
                        else max(previous_generation, generation)
                    )
                    generation_max = max(generation_max, generation)

                watermark = entry.get("input_watermark")
                if not isinstance(watermark, Mapping):
                    problems.append("missing/invalid input_watermark")
                else:
                    for key, ceiling in (
                        ("q_event", cui_q_event),
                        ("q_write", cui_q_write),
                    ):
                        value = watermark.get(key)
                        if (
                            not isinstance(value, int)
                            or isinstance(value, bool)
                            or value < 0
                        ):
                            problems.append(
                                "input_watermark.%s must be a non-negative integer" % key
                            )
                            continue
                        if value > ceiling:
                            problems.append(
                                "input_watermark.%s=%d exceeds CUI %s=%d"
                                % (key, value, key, ceiling)
                            )
                        if key == "q_event":
                            q_event_max = max(q_event_max, value)
                        else:
                            q_write_max = max(q_write_max, value)

                if entry_status == "complete":
                    root_hash = entry.get("root_hash")
                    if not isinstance(root_hash, str) or not root_hash.strip():
                        problems.append("complete shard requires non-empty root_hash")
                elif entry_status == "failed":
                    error_code = entry.get("error_code")
                    if not isinstance(error_code, str) or not error_code.strip():
                        problems.append("failed shard requires error_code")
                elif entry_status == "pending":
                    if rows != 0:
                        problems.append("pending shard must have rows=0")

            rows_total += rows
            for problem in problems:
                reasons.append("%s: %s" % (label, problem))
            shard_reports.append(
                {
                    "shard_id": shard_id,
                    "generation": generation,
                    "rows": rows,
                    "status": entry_status,
                    "ok": not problems,
                    "problems": problems,
                }
            )

        return {
            "consistent": not reasons,
            "reasons": reasons,
            "cui": {
                "seq": seq,
                "root": root,
                "watermarks": {"q_event": cui_q_event, "q_write": cui_q_write},
            },
            "shards": shard_reports,
            "aggregates": {
                "rows": rows_total,
                "q_event_max": q_event_max,
                "q_write_max": q_write_max,
                "generation_max": generation_max,
            },
            "projection_note": projection_note,
        }

    def health(self) -> dict[str, Any]:
        return self._runtime.healthz()

    def close(self) -> None:
        if self._bundle is not None:
            self._bundle.close()
        else:
            self._runtime.close()


class TrackBRuntime(TrackARuntime):
    """Legacy ``DJCT``-shaped facade; unsupported analysis calls fail loudly."""

    def capture(self, signal: Mapping[str, Any]) -> dict[str, Any]:
        result = self.ingest(signal)
        return {
            "seq": result.get("seq"),
            "idempotent": bool(result.get("dedup")),
            "checkpoint": None,
            "coverage": str(signal.get("coverage", "partial")),
        }

    def gc(self, policy: Mapping[str, Any] | None = None, *, now_epoch: float | None = None) -> dict[str, Any]:
        del policy, now_epoch
        raise CuiError("CUI-E-506", "gc is not provided by the unified runtime facade", field="gc")

    def retention(self, now_epoch: float | None = None, working_set_bytes: int | None = None) -> dict[str, Any]:
        del now_epoch, working_set_bytes
        raise CuiError("CUI-E-506", "retention is not provided by the unified runtime facade", field="retention")

    def calibrate(self, audit: Mapping[str, Any] | None = None, DE: float = 1.0) -> dict[str, Any]:
        del audit, DE
        raise CuiError("CUI-E-506", "calibration is not provided by the unified runtime facade", field="calibrate")


__all__ = ["TrackARuntime", "TrackBRuntime"]
