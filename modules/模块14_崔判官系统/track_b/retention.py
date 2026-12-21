"""Sparse retention (keep-set), SA by final root, and two-phase GC.

Design point pinned by 06 §B.3.2/B.3.4/B.3.5:

* keep-set is near-dense / far-sparse (P5: 60s emission, 90d horizon, N=90,
  K=7, zstd-9 / three tiers / EC off);
* five-timepoint checkpoints are mandatory and never dropped inside the horizon;
* **SA = retained bytes of the final kept root's net changes / working set** —
  never emission volume and never intermediate versions;
* GC is mark/sweep with tombstone + grace + lease; it may only defer.
"""

from __future__ import annotations

import datetime as _dt
import time
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from cui_contract import CuiError
from cui_sigma import sa_percent
from track_b.cas import BaseCAS, codec_available, compression_status
from track_b.tree import TreeStore

P5_EMISSION_S = 60
P5_HORIZON_DAYS = 90
P5_N = 90
P5_K = 7
P5_W_NEAR_HOURS = 3.0


def _parse_ts(value: Any) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return _dt.datetime.fromisoformat(text).timestamp()
    except ValueError:
        return 0.0


@dataclass(frozen=True)
class RetentionConfig:
    emission_s: int = P5_EMISSION_S
    horizon_days: float = P5_HORIZON_DAYS
    N: int = P5_N
    K: int = P5_K
    W_near_hours: float = P5_W_NEAR_HOURS
    codec: str = "zstd-9"  # P5 pins zstd-9; effective_codec degrades to raw only if zstandard is absent
    ec: bool = False

    @property
    def effective_codec(self) -> str:
        """P5 asks for zstd-9; fall back to raw only if zstandard is truly absent."""
        return self.codec if codec_available(self.codec) else "raw"

    def as_dict(self) -> dict[str, Any]:
        return {
            "emission_s": self.emission_s,
            "horizon_days": self.horizon_days,
            "N": self.N,
            "K": self.K,
            "W_near_hours": self.W_near_hours,
            "codec": self.codec,
            "effective_codec": self.effective_codec,
            "ec": self.ec,
        }


def p5_codec_status(cfg: RetentionConfig | None = None) -> dict[str, Any]:
    """Machine-checkable P5 codec resolution (zstd-9 honoured when available)."""
    config = cfg or RetentionConfig()
    status = compression_status()
    return {
        "requested": config.codec,
        "available": bool(status["available"]),
        "zstandard_version": status["zstandard_version"],
        "effective": config.effective_codec,
        "degraded": config.effective_codec != config.codec,
        "p5": config.as_dict(),
    }


def _age_hours(cp: Mapping[str, Any], now_epoch: float) -> float:
    ts = _parse_ts(cp.get("created_ts") or cp.get("published_ts") or 0)
    return max(0.0, (float(now_epoch) - ts) / 3600.0)


def compute_keep_set(
    checkpoints: Sequence[Mapping[str, Any]],
    now_epoch: float,
    cfg: RetentionConfig = RetentionConfig(),
) -> dict[str, Any]:
    horizon_h = float(cfg.horizon_days) * 24.0
    keep: list[dict[str, Any]] = []
    drop: list[dict[str, Any]] = []
    for cp in checkpoints:
        age = _age_hours(cp, now_epoch)
        if cp.get("five_timepoint") is not None and age <= horizon_h:
            keep.append(dict(cp))
        elif age <= cfg.W_near_hours:
            keep.append(dict(cp))
        elif age <= horizon_h:
            drop.append(dict(cp))
        else:
            drop.append(dict(cp))

    far = sorted(drop, key=lambda c: _parse_ts(c.get("created_ts") or c.get("published_ts")))
    ages = {id(cp): _age_hours(cp, now_epoch) for cp in far}
    targets = [
        cfg.W_near_hours + (horizon_h - cfg.W_near_hours) * (i / max(1, cfg.N - 1))
        for i in range(max(1, int(cfg.N)))
    ]
    kept_ids = {id(cp) for cp in keep}
    for target in targets:
        if not far:
            break
        pick = min(far, key=lambda c: abs(ages[id(c)] - target))
        if id(pick) not in kept_ids:
            keep.append(dict(pick))
            kept_ids.add(id(pick))

    keep_keys = {_identity(cp) for cp in keep}
    drop = [dict(cp) for cp in checkpoints if _identity(cp) not in keep_keys]
    return {
        "keep": keep,
        "drop": drop,
        "stats": {
            "total": len(checkpoints),
            "keep": len(keep),
            "drop": len(drop),
            "five_timepoints_kept": sum(1 for cp in keep if cp.get("five_timepoint") is not None),
            "config": cfg.as_dict(),
        },
    }


def _identity(cp: Mapping[str, Any]) -> tuple[Any, Any]:
    return (cp.get("seq"), cp.get("checkpoint_id"))


def enforce_per_path_versions(
    keep: Sequence[Mapping[str, Any]],
    tree: TreeStore,
    K: int = P5_K,
) -> dict[str, Any]:
    """Report the newest K kept versions per path (older ones become GC candidates)."""
    cap = max(1, int(K))
    versions: dict[str, list[dict[str, Any]]] = {}
    for cp in sorted(keep, key=lambda c: _parse_ts(c.get("created_ts") or c.get("published_ts"))):
        for path, entry in tree.entries(cp.get("root_tree_oid")).items():
            versions.setdefault(path, []).append(
                {
                    "seq": int(cp["seq"]),
                    "checkpoint_id": cp.get("checkpoint_id"),
                    "content_oid": entry.get("content_oid"),
                    "blob_oid": entry.get("blob_oid"),
                }
            )
    kept: dict[str, list[dict[str, Any]]] = {}
    dropped = 0
    for path, items in versions.items():
        kept[path] = items[-cap:]
        dropped += max(0, len(items) - cap)
    return {"K": cap, "kept_versions": kept, "dropped_versions": dropped, "paths": len(versions)}


def sa(
    keep: Sequence[Mapping[str, Any]],
    tree: TreeStore,
    cas: BaseCAS,
    working_set_bytes: int,
) -> dict[str, Any]:
    if not keep:
        raise CuiError("CUI-E-901", "empty keep-set; SA undecidable")
    if int(working_set_bytes) <= 0:
        raise CuiError("CUI-E-100", "working_set_bytes must be > 0", field="working_set_bytes")

    ordered = sorted(keep, key=lambda c: _parse_ts(c.get("created_ts") or c.get("published_ts")))
    final_root = ordered[-1].get("root_tree_oid")
    final_entries = tree.entries(final_root)

    blobs = {entry["blob_oid"] for entry in final_entries.values() if entry.get("blob_oid")}
    retained_bytes = 0
    for blob in blobs:
        try:
            retained_bytes += int(cas.stat(blob)["size_stored"])
        except CuiError:
            continue

    # Counterfactual "emission" accounting: every kept version of every path.
    emitted_blobs: set[str] = set()
    for cp in ordered:
        for entry in tree.entries(cp.get("root_tree_oid")).values():
            if entry.get("blob_oid"):
                emitted_blobs.add(str(entry["blob_oid"]))
    emitted_bytes = 0
    for blob in emitted_blobs:
        try:
            emitted_bytes += int(cas.stat(blob)["size_stored"])
        except CuiError:
            continue

    return {
        "sa_percent": sa_percent(retained_bytes, int(working_set_bytes)),
        "retained_bytes": int(retained_bytes),
        "working_set_bytes": int(working_set_bytes),
        "final_seq": int(ordered[-1]["seq"]),
        "final_root": final_root,
        "paths": len(final_entries),
        "unique_blobs": len(blobs),
        "emitted_bytes": int(emitted_bytes),
        "emitted_sa_percent": sa_percent(emitted_bytes, int(working_set_bytes)),
        "basis": "final_root_net_change",
    }


def gc_plan(
    cas: BaseCAS,
    tree: TreeStore,
    keep_roots: Iterable[str],
    *,
    keep_manifests: Iterable[str] = (),
    active_leases: Iterable[str] = (),
    now_epoch: float | None = None,
    grace_ms: int = 0,
    quorum_ok: bool = True,
) -> dict[str, Any]:
    now = float(now_epoch if now_epoch is not None else time.time())
    if not quorum_ok:
        return {
            "deferred": True,
            "reason": "CUI-E-508 quorum unavailable",
            "marked": 0,
            "tombstoned": 0,
            "swept": [],
        }

    marked: set[str] = set()
    stack = [str(r) for r in keep_roots if r] + [str(m) for m in keep_manifests if m]
    stack += [str(x) for x in active_leases if x]
    while stack:
        oid = stack.pop()
        if oid in marked or not cas.has(oid):
            continue
        marked.add(oid)
        try:
            stack.extend(tree.children(oid))
        except CuiError:
            continue

    tombstoned: list[str] = []
    swept: list[str] = []
    grace_s = max(0, int(grace_ms)) / 1000.0
    for oid in cas.all_oids():
        if oid in marked:
            continue
        if float(cas.lease_until(oid)) > now:
            continue
        if int(cas.ref_hint(oid)) > 0:
            continue
        tombstone = getattr(cas, "tombstone", None)
        if tombstone is None:
            continue
        if not cas.tombstoned(oid):
            tombstone(oid)
            tombstoned.append(oid)

    # Phase 2: only objects whose tombstone has survived >= grace are unlinked.
    for oid in cas.all_oids():
        if oid in marked or not cas.tombstoned(oid):
            continue
        if grace_s > 0.0 and (now - float(cas.tombstone_ts(oid))) < grace_s:
            continue
        sweeper = getattr(cas, "sweep", None)
        if sweeper is not None:
            sweeper(oid)
            swept.append(oid)

    return {
        "deferred": False,
        "marked": len(marked),
        "tombstoned": len(tombstoned),
        "swept": sorted(swept),
        "grace_ms": int(grace_ms),
        "quorum_ok": bool(quorum_ok),
    }
