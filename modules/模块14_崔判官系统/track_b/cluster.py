"""Cluster coordinator (leases / fencing / quorum / safe point).

Track B cluster semantics are design-level (06 §B.4, §B.Z Z-8/Z-9).  This
module provides the local, single-process simulation used by WP3:

* shared CAS namespace => cross-session / cross-instance dedup (content_oid);
* lease + monotonic fencing token; expired writers are rejected;
* quorum gate for GC sweep; partition => mark only, never sweep;
* global safe point = min last published seq over active instances.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from cui_contract import CuiError

MODES = ("normal", "hot_only", "paused")


@dataclass
class Lease:
    lease_id: str
    resource: str
    ttl_ms: int
    expires_monotonic: float
    fencing_token: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "resource": self.resource,
            "ttl_ms": self.ttl_ms,
            "expires_monotonic": self.expires_monotonic,
            "fencing_token": self.fencing_token,
        }


@dataclass
class ClusterCoordinator:
    mode: str = "normal"
    reason: str = "startup"
    _fencing: int = 0
    _leases: dict[str, Lease] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise CuiError("CUI-E-108", f"invalid cluster mode: {self.mode}", field="mode")

    def set_mode(self, mode: str, reason: str = "") -> dict[str, Any]:
        if mode not in MODES:
            raise CuiError("CUI-E-108", f"invalid cluster mode: {mode}", field="mode")
        self.mode = mode
        self.reason = reason or mode
        return self.status()

    def status(self) -> dict[str, Any]:
        active = [l for l in self._leases.values() if l.expires_monotonic > time.monotonic()]
        return {
            "mode": self.mode,
            "reason": self.reason,
            "active_leases": len(active),
            "fencing": self._fencing,
        }

    def _expire(self) -> None:
        now = time.monotonic()
        for lease_id in [k for k, v in self._leases.items() if v.expires_monotonic <= now]:
            self._leases.pop(lease_id, None)

    def lease(self, resource: str, ttl_ms: int) -> dict[str, Any]:
        if self.mode == "paused":
            raise CuiError("CUI-E-506", "cluster paused; lease unavailable", field="resource")
        self._expire()
        existing = next((l for l in self._leases.values() if l.resource == resource), None)
        if existing is not None:
            raise CuiError(
                "CUI-E-303",
                "lease already held",
                field="resource",
                details={"resource": resource, "fencing_token": existing.fencing_token},
            )
        self._fencing += 1
        lease = Lease(
            lease_id=f"lease-{self._fencing}",
            resource=str(resource),
            ttl_ms=int(ttl_ms),
            expires_monotonic=time.monotonic() + max(0, int(ttl_ms)) / 1000.0,
            fencing_token=self._fencing,
        )
        self._leases[lease.lease_id] = lease
        return lease.to_dict()

    def renew(self, lease_id: str, ttl_ms: int | None = None) -> dict[str, Any]:
        lease = self._leases.get(str(lease_id))
        if lease is None:
            raise CuiError("CUI-E-401", "lease unknown or expired", field="lease_id")
        ttl = int(ttl_ms if ttl_ms is not None else lease.ttl_ms)
        lease.ttl_ms = ttl
        lease.expires_monotonic = time.monotonic() + max(0, ttl) / 1000.0
        return lease.to_dict()

    def release(self, lease_id: str) -> bool:
        return self._leases.pop(str(lease_id), None) is not None

    def active_leases(self) -> list[dict[str, Any]]:
        self._expire()
        return [lease.to_dict() for lease in self._leases.values()]

    def quorum(self, op: str) -> dict[str, Any]:
        ok = self.mode == "normal"
        return {
            "op": str(op),
            "ok": ok,
            "voters": 1 if ok else 0,
            "denied": [] if ok else [{"reason": f"mode={self.mode}"}],
        }

    def safe_point(self, instances: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        rows = [dict(item) for item in instances]
        seqs = [int(item["last_seq"]) for item in rows if item.get("last_seq") is not None]
        if not seqs:
            return {"global_seq": None, "per_instance": rows, "status": "undecidable"}
        return {
            "global_seq": min(seqs),
            "per_instance": rows,
            "status": "complete" if self.mode == "normal" else "partial",
        }


def content_dedup_report(cas: Any, contents: Iterable[str]) -> dict[str, Any]:
    """Dedup at the logical-content layer (FC9's 'same content stored once')."""
    wanted = [str(c) for c in contents]
    resolved = [cas.object_for_content(content) for content in wanted]
    distinct = {oid for oid in resolved if oid}
    return {
        "unique_contents": len(set(wanted)),
        "lookups": len(wanted),
        "distinct_objects": len(distinct),
        "all_resolved": all(oid is not None for oid in resolved),
        "content_stored_once": len(set(wanted)) == len(distinct),
    }


def dedup_report(put_calls: int, dedup_hits: int, objects: int) -> dict[str, Any]:
    calls = max(0, int(put_calls))
    unique_writes = calls - int(dedup_hits)
    return {
        "put_calls": calls,
        "dedup_hits": int(dedup_hits),
        "dedup_rate": (float(dedup_hits) / calls) if calls else 0.0,
        "objects": int(objects),
        "unique_writes": unique_writes,
        "stores_once": bool(unique_writes == int(objects)),
    }
