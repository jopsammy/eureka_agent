"""DJCT service: Delta Journal + CAS + Tree behind the ``cui.djct/1.0.0`` face.

Public surface mirrors 06 §B.7.4:

    capture(trigger) / checkpoint(...) / rollback(...) / verify(...)
    gc(policy) / status() / calibrate(audit) / retention(now)

Design invariants enforced here:

* checkpoint publishes the cached working root and never walks the tree
  (O(1) in F); the journal is the WAL, the registry is the index;
* rollback is guard-style per path (expected post-image mismatch => conflict,
  never forced overwrite);
* coverage is three-valued and bash writes never become ``complete``.
"""

from __future__ import annotations

import base64
import os
import tempfile
from typing import Any, Iterable, Mapping, Sequence

from cui_contract import CheckpointRef, CuiError, FIVE_TIMEPOINTS, p_upper
from track_b import rd, retention as retention_mod
from track_b.cas import BaseCAS, DiskCAS
from track_b.cluster import ClusterCoordinator
from track_b.journal import Journal, canonical_json
from track_b.manifest import Registry, make_manifest
from track_b.oid import sha256_hex, validate_oid
from track_b.settings import EurekaSettings
from track_b.tree import TreeStore, normalize_path

DJCT_VERSION = "cui.djct/1.0.0"
SIGNAL_EVENTS = (
    "action.started",
    "action.settled",
    "action.failed",
    "fs.changed",
    "checkpoint.safe_point",
)


class DJCT:
    def __init__(
        self,
        root: str | None = None,
        *,
        cas: BaseCAS | None = None,
        settings: EurekaSettings | None = None,
        retention_config: retention_mod.RetentionConfig | None = None,
    ) -> None:
        self.root = os.path.abspath(root) if root else tempfile.mkdtemp(prefix="wp3-djct-")
        os.makedirs(self.root, exist_ok=True)
        self.cas = cas or DiskCAS(os.path.join(self.root, "cas"))
        self.tree = TreeStore(self.cas)
        self.journal = Journal(os.path.join(self.root, "journal"))
        self.registry = Registry(os.path.join(self.root, "registry"), self.cas)
        self.settings = settings or EurekaSettings(os.path.join(self.root, "settings.json"))
        self.cluster = ClusterCoordinator()
        self.retention_config = retention_config or retention_mod.RetentionConfig()
        self._latest_root: str | None = None
        self._latest_manifest_oid: str | None = None
        self._recover()

    # -- recovery ------------------------------------------------------
    def _recover(self) -> None:
        latest = self.registry.latest()
        root = str(latest["root_tree_oid"]) if latest else None
        manifest_oid = str(latest["manifest_oid"]) if latest else None
        for rec in self.journal.replay(0):
            payload = rec.get("payload") or {}
            kind = rec.get("kind")
            if kind == "delta" and payload.get("root_oid"):
                root = str(payload["root_oid"])
            elif kind == "checkpoint" and payload.get("root_oid"):
                root = str(payload["root_oid"])
                manifest_oid = payload.get("manifest_oid") or manifest_oid
            elif kind == "revert" and payload.get("root_oid"):
                root = str(payload["root_oid"])
        self._latest_root = root
        self._latest_manifest_oid = manifest_oid

    # -- capture / delta ----------------------------------------------
    def capture(self, signal: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(signal, Mapping):
            raise CuiError("CUI-E-100", "signal must be an object", field="signal")
        event = str(signal.get("event_type", signal.get("type", "")))
        if event not in SIGNAL_EVENTS:
            raise CuiError("CUI-E-108", f"unknown signal event: {event}", field="event_type")
        key = signal.get("idempotency_key") or sha256_hex(canonical_json(dict(signal)))
        if self.journal.exists(str(key)):
            rec = self.journal.lookup(str(key))
            return {"seq": rec["seq"], "idempotent": True, "checkpoint": None, "coverage": (rec.get("payload") or {}).get("_coverage")}
        coverage = self.coverage_of(signal)
        record_payload = dict(signal)
        record_payload["_coverage"] = coverage
        rec = self.journal.append("signal", record_payload, str(key))
        checkpoint = None
        if event == "fs.changed":
            payload = signal.get("payload") or {}
            data = payload.get("data")
            if isinstance(data, str):
                data = base64.b64decode(data)
            result = self.put_change(
                payload.get("path"),
                str(payload.get("kind", "change")),
                data=data,
                target=payload.get("target"),
            )
            checkpoint = result
        return {
            "seq": rec["seq"],
            "idempotent": bool(rec.get("idempotent")),
            "checkpoint": checkpoint,
            "coverage": coverage,
        }

    @staticmethod
    def coverage_of(signal: Mapping[str, Any]) -> str:
        """Three-valued coverage (06 §B.3.1); bash true-write is never complete."""
        event = str(signal.get("event_type", signal.get("type", "")))
        payload = signal.get("payload") or {}
        if payload.get("missing") or payload.get("gap") or payload.get("watcher_coverage") == 0:
            return "undecidable"
        if event == "action.failed" and payload.get("partial_effects") is None:
            return "partial"
        if str(signal.get("tool", "")) == "bash" and not payload.get("provably_no_write"):
            return "partial"
        for name in ("q_event", "q_write", "q_effect"):
            current = payload.get(name)
            maximum = payload.get(name + "_max")
            if current is not None and maximum is not None and float(current) < float(maximum):
                return "partial"
        if payload.get("coverage") in ("complete", "partial", "undecidable"):
            return str(payload["coverage"])
        return "complete"

    def put_change(
        self,
        path: str,
        kind: str = "change",
        *,
        data: bytes | None = None,
        target: str | None = None,
        mode: int = 0o644,
    ) -> dict[str, Any]:
        delta = self._make_delta(path, kind, data=data, target=target, mode=mode)
        return self.apply_deltas([delta])

    def apply_deltas(self, deltas: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        if not deltas:
            return {"root_oid": self._latest_root, "changed_paths": [], "seq": self.journal.last_seq}
        result = self.tree.apply(self._latest_root, deltas)
        self._latest_root = str(result["root_oid"])
        rec = self.journal.append(
            "delta",
            {
                "root_oid": self._latest_root,
                "changed_paths": result["changed_paths"],
                "kinds": [d.get("kind") for d in deltas],
            },
        )
        return {
            "root_oid": self._latest_root,
            "changed_paths": list(result["changed_paths"]),
            "seq": int(rec["seq"]),
        }

    @staticmethod
    def _make_delta(
        path: str,
        kind: str,
        *,
        data: bytes | None,
        target: str | None,
        mode: int,
    ) -> dict[str, Any]:
        norm = normalize_path(path)
        if kind == "unlink":
            return {"path": norm, "kind": "unlink"}
        if kind == "symlink":
            return {"path": norm, "kind": "symlink", "target": str(target or "")}
        if kind not in ("add", "change"):
            raise CuiError("CUI-E-100", f"invalid change kind: {kind}", field="kind")
        if data is None:
            raise CuiError("CUI-E-100", "file change requires data", field="data", details={"path": norm})
        return {"path": norm, "kind": kind, "data": bytes(data), "mode": int(mode)}

    # -- checkpoint (O(1) in F) ---------------------------------------
    def checkpoint(
        self,
        trigger: str = "manual",
        *,
        coverage: str = "complete",
        five_timepoint: str | None = None,
        keep_class: str | None = None,
        cap_snapshot: Mapping[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if five_timepoint is not None:
            if five_timepoint not in FIVE_TIMEPOINTS:
                raise CuiError("CUI-E-407", "invalid five_timepoint", field="five_timepoint")
            if trigger not in ("five_timepoint", "manual"):
                raise CuiError("CUI-E-108", "five-timepoint must use five_timepoint trigger", field="trigger")
        root = self._latest_root or self.tree.empty_root()
        self._latest_root = root
        seq = self.registry.next_seq()
        manifest = make_manifest(
            seq,
            root,
            self._latest_manifest_oid,
            trigger=trigger,
            coverage=coverage,
            five_timepoint=five_timepoint,
            keep_class=keep_class or ("five_timepoint" if five_timepoint else "near"),
            cap_snapshot=cap_snapshot,
        )
        cp = self.registry.publish(manifest)
        if cp.get("status") == "published":
            self._latest_manifest_oid = str(cp["manifest_oid"])
        self.journal.append(
            "checkpoint",
            {
                "checkpoint_id": cp["checkpoint_id"],
                "seq": int(cp["seq"]),
                "root_oid": root,
                "manifest_oid": cp["manifest_oid"],
                "trigger": cp["trigger"],
                "coverage": cp["coverage"],
                "five_timepoint": cp.get("five_timepoint"),
                "status": cp.get("status"),
            },
            idempotency_key,
        )
        return cp

    def five_timepoint_checkpoint(self, name: str, coverage: str = "complete") -> dict[str, Any]:
        return self.checkpoint("five_timepoint", coverage=coverage, five_timepoint=name)

    def checkpoint_ref(self) -> CheckpointRef:
        cp = self.registry.latest()
        if cp is None:
            raise CuiError("CUI-E-506", "no checkpoint published; revert disabled")
        return CheckpointRef(
            root=str(cp["root_tree_oid"]),
            seq=int(cp["seq"]),
            manifest_oid=str(cp["manifest_oid"]),
            coverage=str(cp["coverage"]),
        )

    # -- rollback / verify --------------------------------------------
    def rollback(
        self,
        paths: Iterable[str],
        expected_post_image: Mapping[str, Any] | None = None,
        *,
        target_seq: int | None = None,
    ) -> dict[str, Any]:
        target = self.registry.get(target_seq) if target_seq is not None else self.registry.latest()
        if target is None:
            raise CuiError("CUI-E-304", "target checkpoint not found", field="target_seq")
        target_root = str(target["root_tree_oid"])
        expected = dict(expected_post_image or {})

        applied: list[str] = []
        conflict: list[dict[str, Any]] = []
        skipped: list[str] = []
        deltas: list[dict[str, Any]] = []

        for raw_path in paths:
            path = normalize_path(raw_path)
            current = self.tree.get(self._latest_root, path)
            wanted = self.tree.get(target_root, path)
            if path in expected:
                expected_key = str(expected[path])
                current_key = None if current is None else str(current.get("content_oid"))
                if expected_key != "absent" and expected_key != current_key:
                    conflict.append({"path": path, "expected": expected_key, "actual": current_key})
                    continue
                if expected_key == "absent" and current is not None:
                    conflict.append({"path": path, "expected": "absent", "actual": current_key})
                    continue
            if current == wanted:
                skipped.append(path)
                continue
            if wanted is None:
                deltas.append({"path": path, "kind": "unlink"})
            elif wanted.get("kind") == "symlink":
                deltas.append({"path": path, "kind": "symlink", "target": wanted.get("target", "")})
            else:
                payload = self.cas.get(str(wanted["blob_oid"]))
                deltas.append({"path": path, "kind": "change", "data": payload, "mode": int(wanted.get("mode", 0o644))})
            applied.append(path)

        result = {"applied": [], "conflict": conflict, "skipped": skipped, "root_oid": self._latest_root}
        if deltas:
            changed = self.apply_deltas(deltas)
            result["applied"] = applied
            result["root_oid"] = changed["root_oid"]
            self.journal.append(
                "revert",
                {
                    "root_oid": changed["root_oid"],
                    "target_seq": int(target["seq"]),
                    "applied": applied,
                    "conflict": conflict,
                    "skipped": skipped,
                },
            )
        else:
            result["applied"] = []
        return result

    def verify(self, paths: Iterable[str] | None = None, root: str | None = None) -> dict[str, Any]:
        target = root or self._latest_root
        if target is not None:
            validate_oid(target, field="root")
        report = self.tree.verify(target, deep=True)
        missing_paths: list[str] = []
        if paths is not None:
            for raw_path in paths:
                path = normalize_path(raw_path)
                if self.tree.get(target, path) is None:
                    missing_paths.append(path)
        return {
            "ok": bool(report["ok"]) and not missing_paths,
            "hash_mismatch": list(report["bad_oids"]),
            "missing": sorted(set(report["missing"]) | set(missing_paths)),
            "checked": report["checked"],
        }

    # -- gc / retention / calibrate / status --------------------------
    def gc(self, policy: Mapping[str, Any] | None = None, *, now_epoch: float | None = None) -> dict[str, Any]:
        policy = dict(policy or {})
        grace_ms = int(policy.get("grace_ms", 0))
        plan = retention_mod.compute_keep_set(
            self.registry.checkpoints, now_epoch or _now_epoch(), self.retention_config
        )
        keep_roots = [str(cp["root_tree_oid"]) for cp in plan["keep"]]
        keep_manifests = [str(cp["manifest_oid"]) for cp in plan["keep"]]
        active = [lease["resource"] for lease in self.cluster.active_leases()]
        quorum = self.cluster.quorum("gc-sweep")["ok"] and self.cluster.mode == "normal"
        result = retention_mod.gc_plan(
            self.cas,
            self.tree,
            keep_roots,
            keep_manifests=keep_manifests,
            active_leases=active,
            now_epoch=now_epoch or _now_epoch(),
            grace_ms=grace_ms,
            quorum_ok=quorum,
        )
        self.journal.append("gc", {"result": {k: v for k, v in result.items() if k != "swept"}, "swept": len(result.get("swept", []))})
        return result

    def retention(self, now_epoch: float | None = None, working_set_bytes: int | None = None) -> dict[str, Any]:
        plan = retention_mod.compute_keep_set(
            self.registry.checkpoints, now_epoch or _now_epoch(), self.retention_config
        )
        if working_set_bytes is None:
            working_set_bytes = sum(int(self.cas.stat(oid)["size_stored"]) for oid in self.cas.all_oids()) or 1
        sa_result = retention_mod.sa(plan["keep"], self.tree, self.cas, int(working_set_bytes))
        versions = retention_mod.enforce_per_path_versions(plan["keep"], self.tree, self.retention_config.K)
        return {
            "keep": [cp["seq"] for cp in plan["keep"]],
            "drop": [cp["seq"] for cp in plan["drop"]],
            "stats": plan["stats"],
            "sa": sa_result,
            "versions": {"K": versions["K"], "paths": versions["paths"], "dropped_versions": versions["dropped_versions"]},
        }

    def calibrate(self, audit: Mapping[str, Any] | None = None, DE: float = 1.0) -> dict[str, Any]:
        if not audit:
            raise CuiError("CUI-E-907", "no audit evidence; report interval only")
        p_hat = float(audit.get("p_hat", 0.0))
        n = int(audit.get("n", 0))
        if n <= 0:
            raise CuiError("CUI-E-907", "audit sample empty; interval only")
        return {
            "p_hat": p_hat,
            "p_upper": p_upper(p_hat, n, float(audit.get("DE", DE))),
            "n": n,
            "n_eff": n / max(1.0, float(audit.get("DE", DE))),
            "point_estimate_allowed": True,
        }

    def status(self) -> dict[str, Any]:
        latest = self.registry.latest()
        return {
            "state": "ready" if self.cluster.mode == "normal" else "degraded",
            "last_seq": int(latest["seq"]) if latest else 0,
            "journal_seq": self.journal.last_seq,
            "last_root": self._latest_root,
            "coverage": str(latest["coverage"]) if latest else "undecidable",
            "queue_depth": 0,
            "objects": self.cas.count_objects(),
            "cluster_mode": self.cluster.mode,
        }

    def close(self) -> None:
        try:
            self.journal.fsync()
        except OSError:
            pass


def _now_epoch() -> float:
    import time

    return time.time()


__all__ = ["DJCT", "DJCT_VERSION", "SIGNAL_EVENTS"]
