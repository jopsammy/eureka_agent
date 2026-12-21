"""Journal frames for ``cui.core/1.0.0``.

Frame layout::

    u32_le(len) || canonical_json(payload)(len bytes) || u32_le(crc32c(payload))

The payload carries a SHA-256 hash chain (``seq`` / ``prev_hash`` / ``hash``).
Core never touches the filesystem: persistence is delegated to
``cui.ports.StoragePort``; this module owns the frame format, the chain rules,
idempotency keys and torn-tail classification.
"""

from __future__ import annotations

import hashlib
import json
import struct
from dataclasses import dataclass
from typing import Any, Iterator, Mapping, Sequence

from ..constants import CORE_VERSION
from ..errors import CuiError
from ..ports import StoragePort

DEFAULT_MAX_FRAME_BYTES = 1_048_576
ZERO_HASH = "0" * 64

#: Frame kinds that are validated on the chain but never retained in memory.
#: Durable reverse segments (WP-02) can be replayed/streamed from storage; the
#: semantic views (``reverse_deltas_for`` / ``iter_reverse_segments``) rebuild
#: them on demand instead of doubling the resident footprint.
NON_RETAINED_KINDS = frozenset({"reverse_delta_segment"})


def _build_crc32c_tables() -> tuple[tuple[int, ...], ...]:
    poly = 0x82F63B78
    table: list[int] = []
    for index in range(256):
        crc = index
        for _ in range(8):
            crc = (crc >> 1) ^ poly if crc & 1 else crc >> 1
        table.append(crc & 0xFFFFFFFF)
    tables = [tuple(table)]
    for _ in range(7):
        previous = tables[-1]
        tables.append(
            tuple(((value >> 8) ^ table[value & 0xFF]) & 0xFFFFFFFF for value in previous)
        )
    return tuple(tables)


_CRC32C_TABLES = _build_crc32c_tables()


def crc32c(data: bytes) -> int:
    """CRC-32C (Castagnoli), reflected, as used by the journal frame footer.

    Slicing-by-8 over the reflected Castagnoli table; byte-for-byte identical
    to the previous byte-at-a-time implementation (0..4096B parity checked).
    """

    tables = _CRC32C_TABLES
    t0 = tables[0]
    crc = 0xFFFFFFFF
    size = len(data)
    index = 0
    limit = size - 7
    while index < limit:
        crc ^= int.from_bytes(data[index : index + 4], "little")
        crc = (
            tables[7][crc & 0xFF]
            ^ tables[6][(crc >> 8) & 0xFF]
            ^ tables[5][(crc >> 16) & 0xFF]
            ^ tables[4][(crc >> 24) & 0xFF]
            ^ tables[3][data[index + 4]]
            ^ tables[2][data[index + 5]]
            ^ tables[1][data[index + 6]]
            ^ t0[data[index + 7]]
        )
        index += 8
    while index < size:
        crc = t0[(crc ^ data[index]) & 0xFF] ^ (crc >> 8)
        index += 1
    return (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF


def canonical_json(value: Any) -> bytes:
    """Deterministic JSON encoding used for frame payloads and hashing."""

    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise CuiError("CUI-E-300", f"canonical JSON failed: {exc}") from exc


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode_frame(payload: bytes) -> bytes:
    if len(payload) > DEFAULT_MAX_FRAME_BYTES:
        raise CuiError("CUI-E-204", "journal frame exceeds max_frame_bytes")
    return struct.pack("<I", len(payload)) + payload + struct.pack("<I", crc32c(payload))


@dataclass(frozen=True)
class FrameScan:
    records: tuple[dict[str, Any], ...]
    offsets: tuple[int, ...]
    valid_offset: int
    torn: bool
    code: str | None
    truncated_bytes: int

    @property
    def count(self) -> int:
        return len(self.records)

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": self.count,
            "valid_offset": self.valid_offset,
            "torn": self.torn,
            "code": self.code,
            "truncated_bytes": self.truncated_bytes,
        }


def scan_frames(
    data: bytes,
    max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES,
    *,
    strict_crc: bool = False,
) -> FrameScan:
    """Scan framed bytes, stopping at the first torn frame.

    A short header, an incomplete frame or a CRC mismatch is reported as a torn
    tail (``CUI-E-306``) by default, matching crash recovery semantics.  Set
    ``strict_crc=True`` to surface a CRC mismatch as ``CUI-E-301`` instead.
    """

    records: list[dict[str, Any]] = []
    offsets: list[int] = []
    offset = 0
    total = len(data)
    while offset < total:
        if total - offset < 4:
            return _torn(records, offsets, offset, total)
        (length,) = struct.unpack_from("<I", data, offset)
        if length > max_frame_bytes:
            raise CuiError("CUI-E-204", "journal frame header exceeds max_frame_bytes")
        frame_end = offset + 4 + length + 4
        if frame_end > total:
            return _torn(records, offsets, offset, total)
        payload = data[offset + 4 : offset + 4 + length]
        (expected_crc,) = struct.unpack_from("<I", data, offset + 4 + length)
        if crc32c(payload) != expected_crc:
            if strict_crc:
                raise CuiError(
                    "CUI-E-301",
                    "journal frame CRC mismatch",
                    details={"valid_offset": offset, "frame_offset": offset},
                )
            return _torn(records, offsets, offset, total)
        try:
            record = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            if strict_crc:
                raise CuiError(
                    "CUI-E-300",
                    "journal frame payload is not JSON",
                    details={"valid_offset": offset, "frame_offset": offset},
                )
            return _torn(records, offsets, offset, total)
        if not isinstance(record, dict):
            raise CuiError("CUI-E-300", "journal frame payload must be an object")
        offsets.append(offset)
        records.append(record)
        offset = frame_end
    return FrameScan(tuple(records), tuple(offsets), offset, False, None, 0)


def _torn(
    records: list[dict[str, Any]],
    offsets: list[int],
    valid_offset: int,
    total: int,
) -> FrameScan:
    return FrameScan(
        records=tuple(records),
        offsets=tuple(offsets),
        valid_offset=valid_offset,
        torn=True,
        code="CUI-E-306",
        truncated_bytes=max(0, total - valid_offset),
    )


def decode_frames(
    data: bytes, max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES
) -> tuple[list[dict[str, Any]], int, bool]:
    """Backward-friendly helper: ``(records, valid_offset, torn)``."""

    scan = scan_frames(data, max_frame_bytes)
    return list(scan.records), scan.valid_offset, scan.torn


def _body_without_chain(record: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if key not in ("seq", "prev_hash", "hash")}


def _idempotency_hash(record: Mapping[str, Any]) -> str:
    return sha256_hex(canonical_json(_body_without_chain(record)))


def _record_hash(record: Mapping[str, Any]) -> str:
    return sha256_hex(
        canonical_json({key: value for key, value in record.items() if key != "hash"})
    )


@dataclass(frozen=True)
class JournalRecovery:
    records: int
    valid_offset: int
    torn: bool
    truncated_bytes: int
    code: str | None
    last_seq: int
    last_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": self.records,
            "valid_offset": self.valid_offset,
            "torn": self.torn,
            "truncated_bytes": self.truncated_bytes,
            "code": self.code,
            "last_seq": self.last_seq,
            "last_hash": self.last_hash,
        }


class Journal:
    """Semantic journal over a ``StoragePort`` frame file."""

    def __init__(
        self,
        storage: StoragePort,
        *,
        max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES,
        version: str = CORE_VERSION,
    ) -> None:
        self._storage = storage
        self._max_frame_bytes = int(max_frame_bytes)
        self._version = version
        self._records: list[dict[str, Any]] = []
        self._by_key: dict[str, dict[str, Any]] = {}
        self._next_seq = 1
        self._last_hash = ZERO_HASH
        self._opened = False
        self.recovery = JournalRecovery(0, 0, False, 0, None, 0, ZERO_HASH)

    # ------------------------------------------------------------------ open
    def open(self) -> JournalRecovery:
        return self.recover()

    def recover(self) -> JournalRecovery:
        self._reset()
        torn = False
        code: str | None = None
        truncated = 0
        valid_offset = 0
        try:
            raw_records = list(self._storage.replay_journal(0))
        except CuiError as exc:
            if exc.code not in ("CUI-E-300", "CUI-E-301", "CUI-E-306"):
                raise
            valid_offset = int(exc.details.get("valid_offset", 0) or 0)
            truncated = int(exc.details.get("truncated_bytes", 0) or 0)
            if bool(getattr(self._storage, "read_only", False)):
                # A later joiner must never repair (write) the writer's
                # journal; treat a torn tail as no replayed records and stay
                # degraded/read-only.
                raw_records = []
            else:
                self._storage.truncate_journal(valid_offset)
                raw_records = list(self._storage.replay_journal(0))
            torn = True
            code = "CUI-E-306"

        expected_seq = 1
        previous_hash = ZERO_HASH
        for raw in raw_records:
            record = dict(raw)
            seq = int(record.get("seq", expected_seq))
            if seq != expected_seq:
                raise CuiError(
                    "CUI-E-302",
                    "journal seq gap",
                    details={"expected": expected_seq, "actual": seq},
                )
            prev_hash = str(record.get("prev_hash", previous_hash))
            if prev_hash != previous_hash:
                raise CuiError(
                    "CUI-E-303",
                    "journal prev_hash diverged",
                    details={"seq": seq, "expected": previous_hash, "actual": prev_hash},
                )
            record["prev_hash"] = previous_hash
            expected_hash = _record_hash(record)
            actual_hash = str(record.get("hash", expected_hash))
            if actual_hash != expected_hash:
                raise CuiError(
                    "CUI-E-301",
                    "journal record hash mismatch",
                    details={"seq": seq, "expected": expected_hash, "actual": actual_hash},
                )
            record["hash"] = expected_hash
            if str(record.get("kind") or "") not in NON_RETAINED_KINDS:
                self._records.append(record)
                key = str(record.get("idempotency_key") or "")
                if key:
                    self._by_key[key] = record
            previous_hash = expected_hash
            expected_seq = seq + 1

        self._next_seq = expected_seq
        self._last_hash = previous_hash
        self._opened = True
        self.recovery = JournalRecovery(
            records=len(self._records),
            valid_offset=valid_offset,
            torn=torn,
            truncated_bytes=truncated,
            code=code,
            last_seq=self._next_seq - 1,
            last_hash=self._last_hash,
        )
        return self.recovery

    def _reset(self) -> None:
        self._records = []
        self._by_key = {}
        self._next_seq = 1
        self._last_hash = ZERO_HASH
        self._opened = False

    # ---------------------------------------------------------------- append
    def append(
        self,
        record: Mapping[str, Any],
        *,
        sync: bool = False,
        retain: bool = True,
    ) -> Any:
        """Append a frame and advance the hash chain.

        ``retain=False`` (or a non-retained frame kind) still writes the frame
        and advances ``_next_seq``/``_last_hash`` so the chain stays contiguous,
        but keeps no in-memory copy and no idempotency index entry.  Durable
        reverse segments use this to stay out of the journal footprint; the
        storage-level idempotency key still de-duplicates re-appends.
        """

        if not self._opened:
            self.open()
        body = _body_without_chain(record)
        body.setdefault("v", self._version)
        key = str(body.get("idempotency_key") or "")
        keep = bool(retain) and str(body.get("kind") or "") not in NON_RETAINED_KINDS

        if key and key in self._by_key:
            existing = self._by_key[key]
            if _idempotency_hash(existing) != _idempotency_hash(body):
                raise CuiError(
                    "CUI-E-303",
                    "idempotency key reused with a different payload",
                    details={"idempotency_key": key},
                )
            return _append_result(existing, idempotent=True)

        payload = dict(body)
        payload["seq"] = self._next_seq
        payload["prev_hash"] = self._last_hash
        record_hash = _record_hash(payload)
        payload["hash"] = record_hash
        try:
            appended = self._storage.append_journal(payload)
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-308", f"journal append failed: {exc}") from exc

        if bool(getattr(appended, "idempotent", False)):
            return appended

        stored = dict(payload)
        if keep:
            self._records.append(stored)
            if key:
                self._by_key[key] = stored
        self._next_seq += 1
        self._last_hash = record_hash
        if sync:
            self.fsync()
        return appended

    def append_many(
        self,
        records: Sequence[Mapping[str, Any]],
        *,
        sync: bool = False,
        retain: bool = True,
    ) -> list[Any]:
        results = [self.append(record, retain=retain) for record in records]
        if sync:
            self.fsync()
        return results

    def fsync(self) -> None:
        try:
            self._storage.fsync_journal()
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-308", f"journal fsync failed: {exc}") from exc

    # --------------------------------------------------------------- replay
    def replay(self, after_seq: int = 0) -> Iterator[dict[str, Any]]:
        for record in self._records:
            if int(record.get("seq", 0)) > int(after_seq):
                yield dict(record)

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(dict(record) for record in self._records)

    @property
    def last_seq(self) -> int:
        return self._next_seq - 1

    @property
    def last_hash(self) -> str:
        return self._last_hash

    def has_key(self, key: str) -> bool:
        return key in self._by_key

    def q_event(self) -> int:
        return max((int(record.get("source_seq", 0) or 0) for record in self._records), default=0)

    # -------------------------------------------------------------- truncate
    def truncate(self, valid_offset: int) -> JournalRecovery:
        self._storage.truncate_journal(int(valid_offset))
        return self.recover()

    def close(self) -> None:
        try:
            self.fsync()
        finally:
            self._opened = False


def _append_result(record: Mapping[str, Any], *, idempotent: bool) -> Any:
    from ..types import JournalAppend

    return JournalAppend(
        offset=0,
        seq=int(record.get("seq", 0)),
        hash=str(record.get("hash", "")),
        idempotent=idempotent,
    )
