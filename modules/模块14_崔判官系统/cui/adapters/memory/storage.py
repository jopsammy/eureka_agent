"""In-memory ``StoragePort``: journal frames, checkpoints and the 32-byte ROOT.

Frame format (12 §2.3)::

    frame := u32le(len) || canonical_json_payload || u32le(crc32c(payload))

A torn tail (short frame or missing trailer) stops replay at the last complete
frame; :meth:`truncate_journal` removes it.  A CRC mismatch inside the stream is
a hard ``CUI-E-301``.
"""

from __future__ import annotations

import json
import struct
from typing import Any, Iterator, Mapping, Optional, Sequence

from ...cbor import canonical_json
from ...compression import CompressionService
from ...constants import CORE_VERSION
from ...errors import CuiError
from ...hash import HashService, crc32c
from ...types import BlobRef, BlobStat, JournalAppend
from .cas import MemoryCas

MAX_FRAME_BYTES = 1_048_576
_ZERO_HASH = "0" * 64


def encode_frame(payload: bytes) -> bytes:
    if len(payload) > MAX_FRAME_BYTES:
        raise CuiError("CUI-E-204", "journal frame exceeds max_frame_bytes")
    return struct.pack("<I", len(payload)) + payload + struct.pack("<I", crc32c(payload))


def scan_frames(
    buffer: bytes,
) -> tuple[list[tuple[int, bytes]], int, int, Optional[str]]:
    """Return ``(frames, valid_offset, truncated_bytes, code)``.

    ``code`` is ``None`` for a clean buffer, ``CUI-E-306`` for a torn tail and
    ``CUI-E-301`` for a CRC mismatch.  The caller decides whether to raise
    (replay) or ignore it (internal state scans).
    """

    frames: list[tuple[int, bytes]] = []
    offset = 0
    total = len(buffer)
    while offset < total:
        if total - offset < 4:
            return frames, offset, total - offset, "CUI-E-306"
        length = struct.unpack_from("<I", buffer, offset)[0]
        if length > MAX_FRAME_BYTES:
            # Corrupt length in the tail is a torn frame, not a real oversized
            # blob: recovery truncates at this offset (12 §2.4).
            return frames, offset, total - offset, "CUI-E-306"
        body_end = offset + 4 + length
        if body_end + 4 > total:
            return frames, offset, total - offset, "CUI-E-306"
        payload = buffer[offset + 4 : body_end]
        expected = struct.unpack_from("<I", buffer, body_end)[0]
        if expected != crc32c(payload):
            return frames, offset, total - offset, "CUI-E-301"
        frames.append((offset, payload))
        offset = body_end + 4
    return frames, offset, 0, None


def iter_frames(buffer: bytes) -> Iterator[tuple[int, bytes]]:
    """Yield complete frames; raise on a torn tail or a CRC mismatch."""

    frames, valid_offset, truncated, code = scan_frames(buffer)
    if code is not None:
        raise CuiError(
            code,
            "journal tail is not reusable",
            details={"valid_offset": valid_offset, "truncated_bytes": truncated},
        )
    for frame in frames:
        yield frame


def normalize_journal_record(
    record: Mapping[str, Any],
    *,
    seq: int,
    prev_hash: str,
    hash_service: HashService,
) -> tuple[dict[str, Any], str]:
    """Fill the canonical frame fields and return ``(payload, hash_hex)``."""

    payload: dict[str, Any] = dict(record)
    changed = False
    if not payload.get("v"):
        payload["v"] = CORE_VERSION
        changed = True
    if payload.get("seq") is None:
        payload["seq"] = seq
        changed = True
    if not payload.get("prev_hash"):
        payload["prev_hash"] = prev_hash
        changed = True

    # The core owns the hash chain: when it already supplied a complete record,
    # preserve its hash byte-for-byte.  Only auto-filled records are hashed here.
    existing = str(payload.get("hash") or "")
    if existing and not changed:
        return payload, existing
    body = {key: value for key, value in payload.items() if key != "hash"}
    digest = hash_service.sha256_hex(canonical_json(body))
    payload["hash"] = digest
    return payload, digest


def idempotency_fingerprint(record: Mapping[str, Any]) -> bytes:
    """Semantic payload used to decide "same key, same payload".

    Adapter-added frame fields (``v``/``seq``/``ts``/``prev_hash``/``hash``) and
    their normalized defaults are deliberately excluded, otherwise an incoming
    record and its replayed form would never compare equal.
    """

    body = {
        "kind": record.get("kind", ""),
        "payload": record.get("payload", {}),
        "session_id": record.get("session_id"),
        "action_id": record.get("action_id"),
        "source": record.get("source", ""),
        "paths": record.get("paths", []),
    }
    return canonical_json(body)


class MemoryStorage:
    """In-memory implementation of ``cui.ports.StoragePort``."""

    def __init__(
        self,
        *,
        compression: Optional[CompressionService] = None,
        hash_service: Optional[HashService] = None,
    ) -> None:
        self._compression = compression or CompressionService()
        self._hash = hash_service or HashService()
        self._cas = MemoryCas(compression=self._compression, hash_service=self._hash)
        self._open = False
        self._read_only = False
        self._journal = bytearray()
        self._frames: list[tuple[int, int, bytes, str]] = []
        self._seq = 0
        self._last_hash = _ZERO_HASH
        self._idem: dict[str, tuple[int, int, str, bytes]] = {}
        self._checkpoints: list[dict[str, Any]] = []
        self._root: Optional[bytes] = None

    @property
    def read_only(self) -> bool:
        return self._read_only

    # -- lifecycle -----------------------------------------------------
    def open(self, root: str, *, read_only: bool = False) -> None:
        del root  # memory storage is scoped to this instance
        self._open = True
        self._read_only = bool(read_only)
        self._cas.open("memory", read_only=self._read_only)

    def close(self) -> None:
        self._open = False
        self._cas.open("memory", read_only=True)

    def _ensure_open(self) -> None:
        if not self._open:
            raise CuiError("CUI-E-200", "storage is not open")

    def _write_guard(self) -> None:
        self._ensure_open()
        if self._read_only:
            raise CuiError("CUI-E-400", "storage opened read-only")

    # -- blob facade ---------------------------------------------------
    def put_blob(self, data: bytes, *, codec: str = "raw") -> BlobRef:
        self._write_guard()
        result = self._cas.put(data, codec=codec)
        return BlobRef(oid=result.oid, content_oid=result.content_oid, size_stored=result.size_stored)

    def get_blob(self, oid: str) -> bytes:
        self._ensure_open()
        return self._cas.get(oid)

    def has_blob(self, oid: str) -> bool:
        self._ensure_open()
        try:
            self._cas.stat(oid)
        except CuiError as exc:
            if exc.code == "CUI-E-202":
                return False
            raise
        return True

    def stat_blob(self, oid: str) -> BlobStat:
        self._ensure_open()
        stat = self._cas.stat(oid)
        return BlobStat(
            oid=stat.oid,
            content_oid=stat.content_oid,
            size_stored=stat.size_stored,
            codec=stat.codec,
            tombstoned=stat.tombstoned,
        )

    def iter_oids(self, prefix: str = "") -> Iterator[str]:
        self._ensure_open()
        for oid in self._cas.all_oids():
            if oid.startswith(prefix):
                yield oid

    # -- journal -------------------------------------------------------
    def append_journal(self, record: Mapping[str, Any]) -> JournalAppend:
        self._write_guard()
        requested = record.get("seq")
        seq = self._seq + 1 if requested is None else int(requested)
        if seq < 1:
            raise CuiError("CUI-E-100", "journal seq must be >= 1")
        idem_key = str(record.get("idempotency_key") or "")
        fingerprint = idempotency_fingerprint(record)
        seen = self._idem.get(idem_key) if idem_key else None
        if seen is not None:
            if seen[3] == fingerprint:
                return JournalAppend(offset=seen[0], seq=seen[1], hash=seen[2], idempotent=True)
            raise CuiError("CUI-E-303", "idempotency key reused with different payload")
        if seq <= self._seq:
            raise CuiError("CUI-E-303", "journal seq diverged")
        if seq > self._seq + 1:
            raise CuiError("CUI-E-302", "journal seq gap")

        payload, digest = normalize_journal_record(
            record, seq=seq, prev_hash=self._last_hash, hash_service=self._hash
        )
        body = canonical_json(payload)
        frame = encode_frame(body)
        offset = len(self._journal)
        self._journal.extend(frame)
        self._frames.append((offset, seq, body, digest))
        self._seq = seq
        self._last_hash = digest
        if idem_key:
            self._idem[idem_key] = (offset, seq, digest, fingerprint)
        return JournalAppend(offset=offset, seq=seq, hash=digest, idempotent=False)

    def replay_journal(self, after_seq: int = 0) -> Iterator[Mapping[str, Any]]:
        self._ensure_open()
        for _offset, seq, body, _digest in list(self._frames):
            if seq > after_seq:
                yield json.loads(body.decode("utf-8"))

    def fsync_journal(self) -> None:
        self._ensure_open()

    def truncate_journal(self, valid_offset: int) -> None:
        self._write_guard()
        if not isinstance(valid_offset, int) or valid_offset < 0 or valid_offset > len(self._journal):
            raise CuiError("CUI-E-100", "valid_offset outside journal bounds")
        del self._journal[valid_offset:]
        self._frames = []
        self._seq = 0
        self._last_hash = _ZERO_HASH
        self._idem = {}
        for offset, payload in iter_frames(bytes(self._journal)):
            record = json.loads(payload.decode("utf-8"))
            seq = int(record.get("seq", 0))
            digest = str(record.get("hash", _ZERO_HASH))
            self._frames.append((offset, seq, payload, digest))
            self._seq = seq
            self._last_hash = digest
            key = str(record.get("idempotency_key") or "")
            if key:
                self._idem[key] = (offset, seq, digest, idempotency_fingerprint(record))

    # -- checkpoints / ROOT -------------------------------------------
    def publish_checkpoint(self, record: Mapping[str, Any]) -> dict[str, Any]:
        self._write_guard()
        payload: dict[str, Any] = dict(record)
        requested = payload.get("seq")
        seq = (int(self._checkpoints[-1]["seq"]) + 1) if requested is None and self._checkpoints else int(requested or 1)
        payload["seq"] = seq
        digest = self._hash.sha256_hex(canonical_json({k: v for k, v in payload.items() if k != "digest"}))
        payload["digest"] = digest
        for existing in self._checkpoints:
            if int(existing.get("seq")) == seq:
                if existing.get("digest") == digest:
                    return dict(existing)
                raise CuiError("CUI-E-303", "checkpoint seq diverged")
        self._checkpoints.append(payload)
        self._checkpoints.sort(key=lambda item: int(item.get("seq", 0)))
        return dict(payload)

    def read_checkpoints(self, from_seq: int = 1, to_seq: Optional[int] = None) -> Sequence[Mapping[str, Any]]:
        self._ensure_open()
        out = []
        for item in self._checkpoints:
            seq = int(item.get("seq", 0))
            if seq < from_seq:
                continue
            if to_seq is not None and seq > to_seq:
                continue
            out.append(dict(item))
        return out

    def read_root(self) -> Optional[bytes]:
        self._ensure_open()
        return None if self._root is None else bytes(self._root)

    def write_root(self, digest32: bytes) -> None:
        self._write_guard()
        raw = bytes(digest32)
        if len(raw) != 32:
            raise CuiError("CUI-E-108", "ROOT must be exactly 32 bytes")
        self._root = raw
