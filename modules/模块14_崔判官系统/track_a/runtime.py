"""Track A runtime: checkpoint publish, guarded rollback, G8 and coexistence."""

from __future__ import annotations

import hashlib
import os
from typing import Any, Mapping, Sequence

from cui_contract import (
    COVERAGE_VALUES,
    FIVE_TIMEPOINTS,
    CuiError,
    CheckpointRef,
)
from cui_contract import TRACK_A_VERSION

from .cas import Cas
from .checkpoints import CheckpointStore, digest_of
from .events import EventIngest, classify_coverage
from .five_tp import FiveTimepointRegistry
from .journal import Journal
from .lock import InstanceLock
from .patches import build_delta, load_delta, rollback as apply_rollback
from .scope import EXCLUDES, ScopeDecision, is_protected, scope_filter
from .tree import load_index
from .util import avail_mb, ensure_dir, md5_file, now_iso, rss_mb, sha256_bytes

ALLOWED_TRIGGERS = ("five_timepoint", "risk", "interval", "manual", "recovery")


def project_hash(worktree: str) -> str:
    return sha256_bytes(os.path.realpath(worktree).encode("utf-8"))[:16]


class TrackARuntime:
    """Minimal, self-contained Track A safety net (non-degraded).

    The checkpoint root is a content-addressed manifest (``path -> content_oid``)
    produced from dirty paths only; reverse deltas carry both before/after
    content and MD5s.  This is the honest minimal cross-section of the git
    plumbing described in 06 §A.4: the observable contract (root, delta,
    guarded rollback, verify) is the same.
    """

    def __init__(
        self,
        worktree: str,
        data_dir: str,
        config: Mapping[str, Any] | None = None,
        instance_id: str | None = None,
        acquire_lock: bool = True,
    ) -> None:
        self.worktree = os.path.abspath(worktree)
        self.data_dir = os.path.abspath(data_dir)
        if not os.path.isdir(self.worktree):
            raise CuiError("CUI-E-100", "worktree does not exist", field="worktree")
        self.config = {
            "excludes": frozenset(EXCLUDES),
            "lease_ttl_ms": 30000,
            "max_frame_bytes": 1024 * 1024,
            "snapshot": False,
        }
        self.config.update(dict(config or {}))
        self.excludes = frozenset(self.config["excludes"])
        self.instance_id = instance_id or f"pid-{os.getpid()}-{os.urandom(4).hex()}"
        self.project_hash = project_hash(self.worktree)
        self.data_root = os.path.join(self.data_dir, "cui", self.project_hash)
        ensure_dir(self.data_root)
        self.cas = Cas(os.path.join(self.data_root, "blobs"))
        self.journal = Journal(os.path.join(self.data_root, "journal.jsonl"), self.config["max_frame_bytes"])
        self.journal.open()
        self.checkpoints = CheckpointStore(self.data_root)
        self.checkpoints.recover()
        self.five_tp = FiveTimepointRegistry()
        self.events = EventIngest(self.journal, self.worktree)
        self.lock = InstanceLock(
            machine_lock_path=os.path.join(self.data_dir, "cui", "sidecar.lock"),
            worktree_lock_path=os.path.join(self.data_root, "lock.json"),
            lease_ttl_ms=int(self.config["lease_ttl_ms"]),
            instance_id=self.instance_id,
        )
        self.lock_result = None
        self.read_only = False
        if acquire_lock:
            self.lock_result = self.lock.acquire()
            self.read_only = self.lock_result.read_only
        self.snapshot_enabled = bool(self.config.get("snapshot", False))
        self.state = "degraded" if self.read_only else "ok"
        self.reasons: list[dict[str, Any]] = []
        self.rollback_allowed = not self.read_only
        self.last_seq = 0
        self.parent_root: str | None = None
        self.index: dict[str, str] = {}
        self.recorded_hash: dict[str, str] = {}
        self.last_coverage = "undecidable"
        self._records_by_seq: dict[int, dict[str, Any]] = {}
        self._restore()

    def _restore(self) -> None:
        for rec in self.checkpoints.records:
            seq = int(rec.get("seq", -1))
            if seq >= 0:
                self._records_by_seq[seq] = dict(rec)
        latest = self.checkpoints.latest()
        if latest:
            self.parent_root = latest.get("root")
            self.last_seq = int(latest.get("seq", 0))
            self.last_coverage = str(latest.get("coverage", "undecidable"))
            try:
                self.index = load_index(self.cas, str(self.parent_root))
            except CuiError as exc:
                self.index = {}
                self.reasons.append({"trigger": "restore", "behavior": "undecidable", "code": exc.code})
        self.recorded_hash = dict(self.index)

    def _data_root_rel(self) -> str | None:
        try:
            common = os.path.commonpath([os.path.realpath(self.data_root), os.path.realpath(self.worktree)])
        except ValueError:
            return None
        if common != os.path.realpath(self.worktree):
            return None
        rel = os.path.relpath(self.data_root, self.worktree).replace("\\", "/")
        return None if rel in (".", "") else rel

    def discover_paths(self) -> list[str]:
        out: list[str] = []
        data_rel = self._data_root_rel()
        for dirpath, dirnames, filenames in os.walk(self.worktree):
            rel_dir = os.path.relpath(dirpath, self.worktree).replace("\\", "/")
            kept: list[str] = []
            for name in sorted(dirnames):
                rel = name if rel_dir == "." else f"{rel_dir}/{name}"
                if data_rel and (rel == data_rel or rel.startswith(data_rel + "/")):
                    continue
                decision = scope_filter(rel, self.worktree, self.excludes)
                if decision.in_scope and not is_protected(rel + "/"):
                    kept.append(name)
            dirnames[:] = kept
            for name in sorted(filenames):
                rel = name if rel_dir == "." else f"{rel_dir}/{name}"
                if data_rel and (rel == data_rel or rel.startswith(data_rel + "/")):
                    continue
                decision = scope_filter(rel, self.worktree, self.excludes)
                if decision.in_scope and not is_protected(rel):
                    out.append(rel)
        return out

    def _collect(self, dirty_paths: Sequence[str]) -> tuple[dict[str, str], list[str], list[dict[str, Any]]]:
        new_index = dict(self.index)
        accepted: list[str] = []
        breaches: list[dict[str, Any]] = []
        for raw in dirty_paths:
            decision = scope_filter(raw, self.worktree, self.excludes)
            if not decision.in_scope:
                breaches.append(
                    {
                        "path": str(raw),
                        "reason": decision.reason,
                        "code": decision.code or "CUI-E-403",
                    }
                )
                continue
            rel = decision.normalized or str(raw)
            if is_protected(rel):
                continue
            accepted.append(rel)
            abs_path = os.path.join(self.worktree, rel)
            if os.path.isfile(abs_path):
                with open(abs_path, "rb") as f:
                    new_index[rel] = self.cas.put_bytes(f.read())
            else:
                new_index.pop(rel, None)
        return new_index, accepted, breaches

    def checkpoint(
        self,
        seq: int | None = None,
        trigger: str = "manual",
        dirty_paths: Sequence[str] | None = None,
        coverage: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        if self.read_only:
            raise CuiError("CUI-E-506", "runtime is read-only (lock held)", field="checkpoint")
        if trigger not in ALLOWED_TRIGGERS:
            raise CuiError("CUI-E-100", "invalid trigger", field="trigger", details={"trigger": trigger})
        target_seq = self.last_seq + 1 if seq is None else int(seq)
        existing = self._records_by_seq.get(target_seq)
        if existing:
            return {
                "seq": target_seq,
                "root": existing.get("root"),
                "parent_root": existing.get("parent_root"),
                "coverage": existing.get("coverage"),
                "delta_id": existing.get("delta_id"),
                "paths": list(existing.get("paths", [])),
                "trigger": existing.get("trigger"),
                "status": "noop",
            }

        dirty = list(dirty_paths) if dirty_paths is not None else self.discover_paths()
        new_index, accepted, breaches = self._collect(dirty)
        new_root = self.cas.put_json(new_index)
        delta, delta_id, changes = build_delta(
            self.cas, self.project_hash, self.parent_root, new_root, self.index, new_index
        )
        changed_paths = [path for path, _ in changes]

        q_event = self.journal.q_event()
        if coverage is None:
            coverage = classify_coverage(
                q_event,
                q_event,
                q_event,
                q_event,
                set(dirty),
                set(changed_paths),
                scope_breach=bool(breaches),
                unsafe_path=bool(breaches),
            )
        if breaches:
            coverage = "undecidable"
        if coverage not in COVERAGE_VALUES:
            raise CuiError("CUI-E-100", "invalid coverage", field="coverage")

        record_core = {
            "v": TRACK_A_VERSION,
            "kind": "checkpoint",
            "worktree_id": self.project_hash,
            "seq": target_seq,
            "session_id": session_id,
            "root": new_root,
            "parent_root": self.parent_root,
            "coverage": coverage,
            "trigger": trigger,
            "ts": now_iso(),
            "paths": changed_paths,
            "delta_id": delta_id,
            "watermarks": {"q_event": q_event, "q_write": q_event, "q_effect": q_event},
            "reason": None,
        }
        offset = self.journal.last_offset
        record_core["journal_offset"] = offset
        record_core["digest"] = digest_of(record_core)
        self.journal.append(record_core, sync=True)
        stored = self.checkpoints.append(record_core)
        self.checkpoints.write_root(stored["digest"])

        self.index = new_index
        self.recorded_hash = dict(new_index)
        self.parent_root = new_root
        self.last_seq = target_seq
        self.last_coverage = coverage
        self._records_by_seq[target_seq] = stored
        if breaches:
            self.reasons.extend({"trigger": "scope_breach", **b} for b in breaches)

        return {
            "seq": target_seq,
            "root": new_root,
            "parent_root": stored.get("parent_root"),
            "coverage": coverage,
            "delta_id": delta_id,
            "paths": changed_paths,
            "trigger": trigger,
            "status": "published",
        }

    def record_timepoint(
        self,
        timepoint: str,
        agent: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        coverage: str | None = None,
    ) -> dict[str, Any]:
        if timepoint not in FIVE_TIMEPOINTS:
            raise CuiError("CUI-E-407", "timepoint is not one of the mandatory five", field="timepoint")
        self.five_tp.record(timepoint, agent=agent, coverage=coverage or "complete", trigger="five_timepoint")
        effective = coverage or self.five_tp.status()["coverage"]
        result = self.checkpoint(
            seq=seq,
            trigger="five_timepoint",
            dirty_paths=[],
            coverage=effective,
            session_id=session_id,
        )
        result["timepoint"] = timepoint
        return result

    def request_theta(self, theta: Mapping[str, Any]) -> dict[str, Any]:
        return self.five_tp.validate_theta(theta)

    def reject_reduction(self, requested: Mapping[str, Any] | Any) -> dict[str, Any]:
        return self.five_tp.assert_not_reduced(requested)

    def verify(self, paths: Sequence[str]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for raw in paths:
            decision = scope_filter(raw, self.worktree, self.excludes)
            if not decision.in_scope:
                out.append({"path": str(raw), "expected": None, "actual": None, "ok": False, "reason": decision.reason})
                continue
            rel = decision.normalized or str(raw)
            expected_oid = self.recorded_hash.get(rel)
            expected = None
            if expected_oid:
                try:
                    expected = hashlib.md5(self.cas.get_bytes(expected_oid)).hexdigest()
                except CuiError:
                    expected = None
            abs_path = os.path.join(self.worktree, rel)
            actual = md5_file(abs_path) if os.path.isfile(abs_path) else None
            out.append({"path": rel, "expected": expected, "actual": actual, "ok": expected == actual})
        return out

    def rollback(
        self,
        paths: Sequence[str],
        expected_post_image: Sequence[str | None],
        seq: int | None = None,
    ) -> dict[str, Any]:
        if self.read_only or not self.rollback_allowed:
            raise CuiError("CUI-E-506", "rollback capability disabled", field="rollback")
        target_seq = self.last_seq if seq is None else int(seq)
        rec = self._records_by_seq.get(target_seq)
        if rec is None or not rec.get("delta_id"):
            raise CuiError("CUI-E-902", "no checkpoint/delta for rollback", field="seq")
        delta = load_delta(self.cas, str(rec["delta_id"]))
        result = apply_rollback(
            self.cas,
            self.worktree,
            delta,
            list(paths),
            list(expected_post_image),
            scope_fn=lambda p: scope_filter(p, self.worktree, self.excludes),
        )
        applied_entries = {e["path"]: e for e in delta.get("paths", []) if isinstance(e, dict)}
        for rel in result["applied"]:
            entry = applied_entries.get(rel)
            before_oid = entry.get("before_oid") if entry else None
            if before_oid:
                self.recorded_hash[rel] = before_oid
            else:
                self.recorded_hash.pop(rel, None)
        self.journal.append(
            {
                "v": TRACK_A_VERSION,
                "kind": "revert",
                "ts": now_iso(),
                "seq": self.last_seq,
                "paths": list(paths),
                "result": result,
                "trigger": "manual",
                "coverage": result["coverage"],
            },
            sync=True,
        )
        return result

    def ingest(self, signal: Mapping[str, Any], sync: bool = False) -> dict[str, Any]:
        if self.read_only:
            raise CuiError("CUI-E-506", "runtime is read-only (lock held)", field="ingest")
        return self.events.ingest(signal, sync=sync)

    def scope_filter(self, path: str) -> ScopeDecision:
        return scope_filter(path, self.worktree, self.excludes)

    def set_snapshot(self, enabled: bool) -> dict[str, Any]:
        self.snapshot_enabled = bool(enabled)
        self.config["snapshot"] = self.snapshot_enabled
        return {"snapshot": self.snapshot_enabled, "trackA_independent": True}

    def simulate_g8(self, reason: str, trigger: str = "health", behavior: str = "disable_rollback") -> dict[str, Any]:
        if self.read_only:
            raise CuiError("CUI-E-506", "runtime is read-only (lock held)", field="g8")
        self.state = "down" if trigger in ("health", "journal_io", "disk_budget") else "degraded"
        self.rollback_allowed = False
        entry = {
            "ts": now_iso(),
            "trigger": trigger,
            "state": self.state,
            "behavior": behavior,
            "reason": reason,
            "last_seq": self.last_seq,
            "last_root": self.parent_root,
            "five_timepoints": self.five_tp.summary(),
            "recovery": "restore health, replay from last verifiable root; do not retro-claim grey zone",
        }
        self.reasons.append(entry)
        self.journal.append(
            {
                "v": TRACK_A_VERSION,
                "kind": "fallback",
                "ts": entry["ts"],
                "trigger": trigger,
                "reason": reason,
                "coverage": "partial",
                "state": self.state,
            },
            sync=True,
        )
        return self.health()

    def recover(self) -> dict[str, Any]:
        if self.state in ("down", "degraded") and not self.read_only:
            self.state = "ok"
            self.rollback_allowed = True
            self.reasons.append({"ts": now_iso(), "trigger": "recovery", "state": "ok"})
        return self.health()

    def checkpoint_ref(self) -> CheckpointRef:
        if self.parent_root is None:
            raise CuiError("CUI-E-304", "no usable root", field="root")
        return CheckpointRef(
            root=self.parent_root,
            seq=self.last_seq,
            manifest_oid=self.parent_root,
            coverage=self.last_coverage,
        )

    def status(self) -> dict[str, Any]:
        return {
            "schema_version": TRACK_A_VERSION,
            "worktree_id": self.project_hash,
            "worktree": self.worktree,
            "state": self.state,
            "read_only": self.read_only,
            "snapshot": self.snapshot_enabled,
            "q_event": self.journal.q_event(),
            "last_seq": self.last_seq,
            "last_root": self.parent_root,
            "last_coverage": self.last_coverage,
            "dirty_paths": sorted(self.index),
            "pending_settle": [],
            "five_timepoints": self.five_tp.summary(),
            "journal_recovery": self.journal.recovery.to_dict(),
            "checkpoint_recovery": self.checkpoints.recovery.to_dict(),
            "lock": self.lock_result.to_dict() if self.lock_result else None,
        }

    def health(self) -> dict[str, Any]:
        return {
            "schema_version": TRACK_A_VERSION,
            "state": self.state,
            "worktrees": [
                {
                    "project_hash": self.project_hash,
                    "state": self.state,
                    "last_seq": self.last_seq,
                    "last_root": self.parent_root,
                    "coverage": self.last_coverage,
                    "last_ts": now_iso(),
                    "reasons": list(self.reasons),
                    "five_timepoints": self.five_tp.status(),
                }
            ],
            "sources": [{"url": "sse", "connected": self.state == "ok", "last_seq": self.journal.q_event()}],
            "resource": {"rss_mb": round(rss_mb(), 3), "disk_used_mb": 0.0, "disk_budget_mb": 2048.0},
            "avail_mb": round(avail_mb(), 3),
            "read_only": self.read_only,
            "rollback_allowed": self.rollback_allowed,
        }

    def close(self) -> None:
        try:
            self.journal.close()
        finally:
            self.lock.release()
