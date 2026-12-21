"""Manifest + checkpoint registry (append-only, O(1) publish in F).

``publish`` writes one manifest object, appends one registry row and atomically
replaces the ``latest`` pointer.  It never walks the tree, so cost is
independent of the number of files ``F`` (06 §B.2.8 / B.3.7).
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import random
import time
from typing import Any, Mapping

from cui_contract import CuiError, FIVE_TIMEPOINTS
from track_b import cbor
from track_b.cas import BaseCAS, _atomic_write
from track_b.oid import validate_oid

DJCT_VERSION = "cui.djct/1.0.0"
TRIGGERS = ("five_timepoint", "risk", "interval", "manual", "recovery")
COVERAGE_VALUES = ("complete", "partial", "undecidable")
KEEP_CLASSES = ("near", "log", "five_timepoint", "manual")
STATUSES = ("published", "diverged", "invalidated")

_ULID_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def new_ulid(now_ms: int | None = None) -> str:
    ms = int(now_ms if now_ms is not None else time.time() * 1000)
    chars = []
    for _ in range(16):
        chars.append(_ULID_ALPHABET[ms & 0x1F])
        ms >>= 5
    time_part = "".join(reversed(chars))
    rand_part = "".join(random.choice(_ULID_ALPHABET) for _ in range(10))
    return (time_part + rand_part)[:26]


def make_manifest(
    seq: int,
    root_tree_oid: str,
    parent_manifest_oid: str | None,
    *,
    trigger: str = "manual",
    coverage: str = "complete",
    five_timepoint: str | None = None,
    keep_class: str = "near",
    cap_snapshot: Mapping[str, Any] | None = None,
    manifest_id: str | None = None,
) -> dict[str, Any]:
    validate_oid(root_tree_oid, field="root_tree_oid")
    if parent_manifest_oid is not None:
        validate_oid(parent_manifest_oid, field="parent_manifest_oid")
    if trigger not in TRIGGERS:
        raise CuiError("CUI-E-108", f"invalid trigger: {trigger}", field="trigger")
    if coverage not in COVERAGE_VALUES:
        raise CuiError("CUI-E-108", f"invalid coverage: {coverage}", field="coverage")
    if five_timepoint is not None and five_timepoint not in FIVE_TIMEPOINTS:
        raise CuiError("CUI-E-108", f"invalid five_timepoint: {five_timepoint}", field="five_timepoint")
    if keep_class not in KEEP_CLASSES:
        raise CuiError("CUI-E-108", f"invalid keep_class: {keep_class}", field="keep_class")
    if int(seq) < 1:
        raise CuiError("CUI-E-100", "seq must be >= 1", field="seq")
    return {
        "schema_version": DJCT_VERSION,
        "manifest_id": manifest_id or new_ulid(),
        "seq": int(seq),
        "root_tree_oid": root_tree_oid,
        "parent_manifest_oid": parent_manifest_oid,
        "created_ts": _now_iso(),
        "trigger": trigger,
        "coverage": coverage,
        "five_timepoint": five_timepoint,
        "keep_class": keep_class,
        "cap_snapshot": dict(cap_snapshot) if cap_snapshot else None,
    }


def make_checkpoint(manifest: Mapping[str, Any], manifest_oid: str, status: str = "published") -> dict[str, Any]:
    validate_oid(manifest_oid, field="manifest_oid")
    if status not in STATUSES:
        raise CuiError("CUI-E-108", f"invalid checkpoint status: {status}", field="status")
    return {
        "checkpoint_id": new_ulid(),
        "seq": int(manifest["seq"]),
        "manifest_oid": manifest_oid,
        "root_tree_oid": str(manifest["root_tree_oid"]),
        "trigger": str(manifest["trigger"]),
        "coverage": str(manifest["coverage"]),
        "five_timepoint": manifest.get("five_timepoint"),
        "created_ts": str(manifest["created_ts"]),
        "published_ts": _now_iso(),
        "status": status,
        "capability_digest": None,
    }


class Registry:
    def __init__(self, root: str, cas: BaseCAS) -> None:
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)
        self.cas = cas
        self.path = os.path.join(self.root, "checkpoints.jsonl")
        self.latest_path = os.path.join(self.root, "latest.json")
        self.checkpoints: list[dict[str, Any]] = []
        self._by_seq: dict[int, dict[str, Any]] = {}
        self._latest: dict[str, Any] | None = None
        self._load()

    def _load(self) -> None:
        self.torn_tail = False
        if os.path.exists(self.path):
            with open(self.path, "rb") as handle:
                raw = handle.read()
            good_offset = 0
            offset = 0
            for line in raw.splitlines(keepends=True):
                stripped = line.strip()
                offset += len(line)
                if not stripped:
                    good_offset = offset
                    continue
                try:
                    cp = json.loads(stripped.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    # Torn append (crash between write and fsync): keep prefix.
                    self.torn_tail = True
                    break
                self.checkpoints.append(cp)
                # First published row for a seq is authoritative; diverged rows kept.
                self._by_seq.setdefault(int(cp["seq"]), cp)
                good_offset = offset
            if good_offset < len(raw):
                with open(self.path, "r+b") as handle:
                    handle.truncate(good_offset)
        if os.path.exists(self.latest_path):
            try:
                with open(self.latest_path, "r", encoding="utf-8") as handle:
                    self._latest = json.load(handle)
            except (OSError, json.JSONDecodeError):
                # A half-written latest pointer is ignored; the previous
                # checkpoint remains authoritative and is re-derived from rows.
                self._latest = None
                self.torn_tail = True

    def _append(self, cp: Mapping[str, Any]) -> None:
        line = json.dumps(dict(cp), ensure_ascii=False, sort_keys=True) + "\n"
        with open(self.path, "ab") as handle:
            handle.write(line.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        self.checkpoints.append(dict(cp))

    def _write_latest(self, cp: Mapping[str, Any]) -> None:
        payload = {"seq": int(cp["seq"]), "checkpoint_id": cp["checkpoint_id"]}
        _atomic_write(self.latest_path, json.dumps(payload, sort_keys=True).encode("utf-8"))
        self._latest = payload

    def next_seq(self) -> int:
        if not self.checkpoints:
            return 1
        return max(int(cp["seq"]) for cp in self.checkpoints) + 1

    def has_seq(self, seq: int) -> bool:
        return int(seq) in self._by_seq

    def get(self, seq: int) -> dict[str, Any] | None:
        return self._by_seq.get(int(seq))

    def latest(self) -> dict[str, Any] | None:
        if self._latest is None:
            return None
        seq = int(self._latest["seq"])
        return self._by_seq.get(seq)

    def list(self, from_seq: int = 0, to_seq: int | None = None) -> list[dict[str, Any]]:
        out = [cp for cp in self.checkpoints if int(cp["seq"]) >= int(from_seq)]
        if to_seq is not None:
            out = [cp for cp in out if int(cp["seq"]) <= int(to_seq)]
        return out

    def publish(self, manifest: Mapping[str, Any]) -> dict[str, Any]:
        m_oid = str(self.cas.put(cbor.dumps(dict(manifest)), codec="raw")["oid"])
        seq = int(manifest["seq"])
        if self.has_seq(seq):
            old = self._by_seq[seq]
            if old["manifest_oid"] == m_oid:
                return {**old, "idempotent": True}
            diverged = make_checkpoint(manifest, m_oid, status="diverged")
            self._append(diverged)
            return {**diverged, "idempotent": False}
        cp = make_checkpoint(manifest, m_oid, status="published")
        self._append(cp)
        self._by_seq[seq] = cp
        self._write_latest(cp)
        return {**cp, "idempotent": False}

    def verify_chain(self) -> dict[str, Any]:
        bad: list[int] = []
        prev_seq = 0
        for cp in sorted(self.list(), key=lambda c: (int(c["seq"]), c["published_ts"])):
            if cp["status"] != "published":
                continue
            if int(cp["seq"]) <= prev_seq:
                bad.append(int(cp["seq"]))
                continue
            if not self.cas.has(str(cp["manifest_oid"])):
                bad.append(int(cp["seq"]))
            prev_seq = int(cp["seq"])
        latest = self.latest()
        if latest is not None and not self.cas.has(str(latest["manifest_oid"])):
            bad.append(int(latest["seq"]))
        return {"ok": not bad, "bad_seqs": sorted(set(bad))}

    def load_manifest(self, cp: Mapping[str, Any]) -> dict[str, Any]:
        payload = self.cas.get(str(cp["manifest_oid"]))
        obj = cbor.loads(payload)
        if not isinstance(obj, dict):
            raise CuiError("CUI-E-209", "manifest is not an object", field="manifest_oid")
        return obj
