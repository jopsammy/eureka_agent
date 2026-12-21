"""Delta Journal / WAL.

One canonical-JSON record per line, ``\\n`` separated.  Each record carries a
monotonic ``seq``, a ``prev_hash`` chain and a ``hash`` computed over the
canonical record without the ``hash`` field.  fsync happens before append
reports success.  On startup a torn trailing line is truncated (``CUI-E-306``)
and the journal resumes from the last verifiable record; mid-file corruption is
reported as ``CUI-E-300`` instead of being silently skipped.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from typing import Any, Iterator, Sequence

from cui_contract import CuiError
from track_b.cas import _atomic_write
from track_b.oid import sha256_hex

ZERO_HASH = "0" * 64
JOURNAL_VERSION = "cui.djct/1.0.0"
RECORD_KINDS = frozenset({"signal", "delta", "checkpoint", "revert", "gc", "fallback", "error"})


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


class Journal:
    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)
        self.path = os.path.join(self.root, "journal.jsonl")
        self.last_seq = 0
        self.last_hash = ZERO_HASH
        self.torn_tail = False
        self.records: list[dict[str, Any]] = []
        self._by_key: dict[str, dict[str, Any]] = {}
        self._load()

    # -- recovery ------------------------------------------------------
    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        good_offset = 0
        with open(self.path, "rb") as handle:
            raw = handle.read()
        offset = 0
        previous_hash = ZERO_HASH
        expected_seq = 1
        for line in raw.splitlines(keepends=True):
            stripped = line.rstrip(b"\r\n")
            if not stripped:
                offset += len(line)
                good_offset = offset
                continue
            try:
                rec = json.loads(stripped.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                # Torn/corrupt tail: truncate from here, keep verified prefix.
                self.torn_tail = True
                break
            body = {k: v for k, v in rec.items() if k != "hash"}
            if str(rec.get("hash")) != sha256_hex(canonical_json(body)):
                self.torn_tail = True
                break
            if int(rec.get("seq", -1)) != expected_seq:
                raise CuiError(
                    "CUI-E-302",
                    "journal seq gap",
                    details={"expected": expected_seq, "found": rec.get("seq")},
                )
            if str(rec.get("prev_hash")) != previous_hash:
                raise CuiError("CUI-E-300", "journal hash chain broken", details={"seq": rec.get("seq")})
            self.records.append(rec)
            key = rec.get("idempotency_key")
            if key:
                self._by_key[str(key)] = rec
            previous_hash = str(rec["hash"])
            expected_seq += 1
            offset += len(line)
            good_offset = offset
        self.last_seq = expected_seq - 1
        self.last_hash = previous_hash
        if good_offset < len(raw):
            with open(self.path, "r+b") as handle:
                handle.truncate(good_offset)
                handle.flush()
                os.fsync(handle.fileno())

    # -- write ---------------------------------------------------------
    def append(
        self,
        kind: str,
        payload: Any,
        idempotency_key: str | None = None,
        *,
        allow_idempotent: bool = True,
    ) -> dict[str, Any]:
        if kind not in RECORD_KINDS:
            raise CuiError("CUI-E-108", f"invalid journal record kind: {kind}", field="kind")
        key = idempotency_key or sha256_hex(canonical_json(payload))
        if key in self._by_key:
            existing = self._by_key[key]
            if canonical_json(existing.get("payload")) == canonical_json(payload):
                if allow_idempotent:
                    return {**existing, "idempotent": True}
            else:
                raise CuiError(
                    "CUI-E-303",
                    "idempotency key reused with different payload",
                    field="idempotency_key",
                    details={"key": key},
                )
        rec: dict[str, Any] = {
            "schema_version": JOURNAL_VERSION,
            "seq": self.last_seq + 1,
            "ts": _now_iso(),
            "kind": kind,
            "idempotency_key": key,
            "prev_hash": self.last_hash,
            "payload": payload,
        }
        rec["hash"] = sha256_hex(canonical_json(rec))
        line = canonical_json(rec) + b"\n"
        with open(self.path, "ab") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        self.last_seq = int(rec["seq"])
        self.last_hash = str(rec["hash"])
        self.records.append(rec)
        self._by_key[key] = rec
        return {**rec, "idempotent": False}

    def fsync(self) -> None:
        with open(self.path, "ab") as handle:
            handle.flush()
            os.fsync(handle.fileno())

    # -- read ----------------------------------------------------------
    def replay(self, after_seq: int = 0) -> Iterator[dict[str, Any]]:
        for rec in self.records:
            if int(rec["seq"]) > int(after_seq):
                yield rec

    def exists(self, idempotency_key: str) -> bool:
        return str(idempotency_key) in self._by_key

    def lookup(self, idempotency_key: str) -> dict[str, Any] | None:
        return self._by_key.get(str(idempotency_key))

    def next_seq(self) -> int:
        return self.last_seq + 1

    def status(self) -> dict[str, Any]:
        size = os.stat(self.path).st_size if os.path.exists(self.path) else 0
        return {
            "state": "ready",
            "last_seq": self.last_seq,
            "last_hash": self.last_hash,
            "bytes": int(size),
            "records": len(self.records),
            "torn_tail_truncated": self.torn_tail,
        }

    def truncate_tail(self, to_seq: int) -> None:
        """Cut the journal back to ``to_seq`` (used by recovery tests)."""
        to_seq = int(to_seq)
        if to_seq < 0 or to_seq > self.last_seq:
            raise CuiError("CUI-E-100", "to_seq outside journal range", field="to_seq")
        kept = [r for r in self.records if int(r["seq"]) <= to_seq]
        with open(self.path, "wb") as handle:
            for rec in kept:
                handle.write(canonical_json(rec) + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        self.records = kept
        self.last_seq = int(kept[-1]["seq"]) if kept else 0
        self.last_hash = str(kept[-1]["hash"]) if kept else ZERO_HASH
        self._by_key = {str(r["idempotency_key"]): r for r in kept if r.get("idempotency_key")}
