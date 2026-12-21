"""Checkpoint registry (``checkpoints.jsonl``) and the 32-byte ``ROOT`` pointer."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from .util import atomic_write_bytes, canonical_json, ensure_dir, now_iso, read_bytes, sha256_bytes

ROOT_BYTES = 32


@dataclass(frozen=True)
class CheckpointRecovery:
    records: int
    torn: bool
    code: str | None
    root_matches: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": self.records,
            "torn": self.torn,
            "code": self.code,
            "root_matches": self.root_matches,
        }


def digest_of(record: dict[str, Any]) -> str:
    payload = {k: v for k, v in record.items() if k != "digest"}
    return sha256_bytes(canonical_json(payload))


class CheckpointStore:
    def __init__(self, data_dir: str) -> None:
        self.data_dir = os.path.abspath(data_dir)
        ensure_dir(self.data_dir)
        self.path = os.path.join(self.data_dir, "checkpoints.jsonl")
        self.root_path = os.path.join(self.data_dir, "ROOT")
        self._records: list[dict[str, Any]] = []
        self.recovery = CheckpointRecovery(0, False, None, False)

    def append(self, record: dict[str, Any]) -> dict[str, Any]:
        rec = {k: v for k, v in record.items() if k != "digest"}
        rec["digest"] = digest_of(rec)
        line = canonical_json(rec) + b"\n"
        with open(self.path, "ab") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        self._records.append(rec)
        self.recovery = CheckpointRecovery(
            records=len(self._records),
            torn=self.recovery.torn,
            code=self.recovery.code,
            root_matches=self.recovery.root_matches,
        )
        return rec

    def write_root(self, digest_hex: str) -> None:
        raw = bytes.fromhex(digest_hex)
        if len(raw) != ROOT_BYTES:
            raise ValueError("ROOT digest must be 32 bytes")
        atomic_write_bytes(self.root_path, raw)
        matches = bool(self._records and self._records[-1].get("digest") == digest_hex)
        self.recovery = CheckpointRecovery(
            records=len(self._records),
            torn=self.recovery.torn,
            code=self.recovery.code,
            root_matches=matches,
        )

    def read_root_hex(self) -> str | None:
        if not os.path.exists(self.root_path):
            return None
        raw = read_bytes(self.root_path)
        if len(raw) != ROOT_BYTES:
            return None
        return raw.hex()

    def recover(self) -> CheckpointRecovery:
        records: list[dict[str, Any]] = []
        good_bytes = bytearray()
        torn = False
        if os.path.exists(self.path):
            with open(self.path, "rb") as f:
                for raw_line in f.read().splitlines(keepends=True):
                    try:
                        rec = _parse_line(raw_line)
                    except ValueError:
                        torn = True
                        break
                    records.append(rec)
                    good_bytes.extend(raw_line)
            if torn:
                atomic_write_bytes(self.path, bytes(good_bytes))
        self._records = records
        root_exists = os.path.exists(self.root_path)
        root_hex = self.read_root_hex()
        bad_root = bool(root_exists and root_hex is None)
        matches = bool(root_hex and records and records[-1].get("digest") == root_hex)
        code = None
        torn_flag = bool(torn or bad_root or (root_hex is not None and not matches))
        if torn_flag:
            code = "CUI-E-306"
        self.recovery = CheckpointRecovery(
            records=len(records), torn=torn_flag, code=code, root_matches=matches
        )
        return self.recovery

    @property
    def records(self) -> list[dict[str, Any]]:
        return list(self._records)

    def latest(self) -> dict[str, Any] | None:
        return dict(self._records[-1]) if self._records else None

    def by_seq(self, seq: int) -> dict[str, Any] | None:
        for rec in reversed(self._records):
            if int(rec.get("seq", -1)) == int(seq):
                return dict(rec)
        return None

    def audit(self) -> dict[str, Any]:
        return {
            "generated_at": now_iso(),
            "records": len(self._records),
            "last_digest": self._records[-1].get("digest") if self._records else None,
            "root_hex": self.read_root_hex(),
            "root_bytes": ROOT_BYTES,
            "recovery": self.recovery.to_dict(),
        }


def _parse_line(raw_line: bytes) -> dict[str, Any]:
    import json

    text = raw_line.decode("utf-8").strip()
    if not text:
        raise ValueError("empty checkpoint line")
    rec = json.loads(text)
    if not isinstance(rec, dict):
        raise ValueError("checkpoint record must be an object")
    stored = rec.get("digest")
    if stored != digest_of(rec):
        raise ValueError("checkpoint digest mismatch")
    return rec
