"""Filesystem ``StoragePort``: ``journal.log``, ``checkpoints.jsonl`` and ``ROOT``.

The journal uses the same CRC32C frame layout as the memory adapter.  Writes
are flushed on append; ``fsync_journal`` and checkpoint publication fsync
before returning.  ``ROOT`` is exactly 32 bytes and ``ROOT.prev`` keeps the
previous generation for read fallback.
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any, Iterator, Mapping, Optional, Sequence

from ...cbor import canonical_json
from ...compression import CompressionService
from ...errors import CuiError
from ...hash import HashService
from ...types import BlobRef, BlobStat, JournalAppend
from ..memory.storage import (
    encode_frame,
    idempotency_fingerprint,
    normalize_journal_record,
    scan_frames,
)
from .cas import FsCas, _fsync_dir
from .retirement import guard_open, guard_write

_ZERO_HASH = "0" * 64


class FsStorage:
    def __init__(
        self,
        *,
        compression: Optional[CompressionService] = None,
        hash_service: Optional[HashService] = None,
    ) -> None:
        self._compression = compression or CompressionService()
        self._hash = hash_service or HashService()
        self._root: Optional[str] = None
        self._read_only = False
        self._open = False
        self._cas: Optional[FsCas] = None
        self._journal_path: Optional[str] = None
        self._checkpoint_path: Optional[str] = None
        self._root_path: Optional[str] = None
        self._journal_handle = None
        self._jlen = 0
        self._seq = 0
        self._last_hash = _ZERO_HASH
        self._idem: dict[str, tuple[int, int, str, bytes]] = {}
        self._checkpoints: list[dict[str, Any]] = []

    @property
    def read_only(self) -> bool:
        return self._read_only

    # -- lifecycle -----------------------------------------------------
    def open(self, root: str, *, read_only: bool = False) -> None:
        self.close()
        resolved = os.path.realpath(os.path.abspath(root))
        if read_only and not os.path.isdir(resolved):
            raise CuiError("CUI-E-200", f"storage root does not exist: {root}")
        guard_open(bool(read_only), "fs storage")
        if not read_only:
            os.makedirs(resolved, exist_ok=True)
        self._root = resolved
        self._read_only = bool(read_only)
        self._journal_path = os.path.join(resolved, "journal.log")
        self._checkpoint_path = os.path.join(resolved, "checkpoints.jsonl")
        self._root_path = os.path.join(resolved, "ROOT")
        self._cas = FsCas(resolved, read_only=self._read_only, compression=self._compression, hash_service=self._hash)
        self._jlen = os.path.getsize(self._journal_path) if os.path.exists(self._journal_path) else 0
        self._rescan_journal()
        self._load_checkpoints()
        if not self._read_only:
            self._journal_handle = open(self._journal_path, "ab", buffering=0)
        self._open = True

    def close(self) -> None:
        if self._journal_handle is not None:
            try:
                self._journal_handle.flush()
                os.fsync(self._journal_handle.fileno())
            except OSError:
                pass
            try:
                self._journal_handle.close()
            except OSError:
                pass
            self._journal_handle = None
        self._open = False

    def _ensure_open(self) -> None:
        if not self._open:
            raise CuiError("CUI-E-200", "storage is not open")

    def _write_guard(self) -> None:
        self._ensure_open()
        if self._read_only:
            raise CuiError("CUI-E-400", "storage opened read-only")
        guard_write(False, "fs storage")

    # -- journal -------------------------------------------------------
    def _rescan_journal(self) -> None:
        self._seq = 0
        self._last_hash = _ZERO_HASH
        self._idem = {}
        path = self._journal_path
        if path is None or not os.path.exists(path):
            self._jlen = 0
            return
        with open(path, "rb") as handle:
            buffer = handle.read()
        self._jlen = len(buffer)
        frames, _valid_offset, _truncated, _code = scan_frames(buffer)
        for offset, payload in frames:
            record = json.loads(payload.decode("utf-8"))
            seq = int(record.get("seq", 0))
            digest = str(record.get("hash", _ZERO_HASH))
            self._seq = seq
            self._last_hash = digest
            key = str(record.get("idempotency_key") or "")
            if key:
                self._idem[key] = (offset, seq, digest, idempotency_fingerprint(record))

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
        offset = self._jlen
        assert self._journal_handle is not None
        try:
            self._journal_handle.write(frame)
            self._journal_handle.flush()
        except OSError as exc:
            raise CuiError("CUI-E-308", f"journal append failed: {exc}") from exc
        self._jlen += len(frame)
        self._seq = seq
        self._last_hash = digest
        if idem_key:
            self._idem[idem_key] = (offset, seq, digest, fingerprint)
        return JournalAppend(offset=offset, seq=seq, hash=digest, idempotent=False)

    def replay_journal(self, after_seq: int = 0) -> Iterator[Mapping[str, Any]]:
        self._ensure_open()
        path = self._journal_path
        assert path is not None
        if not os.path.exists(path):
            return
        with open(path, "rb") as handle:
            buffer = handle.read()
        frames, valid_offset, truncated, code = scan_frames(buffer)
        if code is not None:
            raise CuiError(
                code,
                "journal tail is not reusable",
                details={"valid_offset": valid_offset, "truncated_bytes": truncated},
            )
        for _offset, payload in frames:
            record = json.loads(payload.decode("utf-8"))
            if int(record.get("seq", 0)) > after_seq:
                yield record

    def fsync_journal(self) -> None:
        self._ensure_open()
        if self._read_only or self._journal_handle is None:
            return
        try:
            self._journal_handle.flush()
            os.fsync(self._journal_handle.fileno())
        except OSError as exc:
            raise CuiError("CUI-E-201", f"journal fsync failed: {exc}") from exc

    def truncate_journal(self, valid_offset: int) -> None:
        self._write_guard()
        if not isinstance(valid_offset, int) or valid_offset < 0 or valid_offset > self._jlen:
            raise CuiError("CUI-E-100", "valid_offset outside journal bounds")
        path = self._journal_path
        assert path is not None
        if self._journal_handle is not None:
            self._journal_handle.close()
            self._journal_handle = None
        try:
            with open(path, "r+b") as handle:
                handle.truncate(valid_offset)
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            raise CuiError("CUI-E-200", f"journal truncate failed: {exc}") from exc
        self._jlen = valid_offset
        self._rescan_journal()
        self._journal_handle = open(path, "ab", buffering=0)

    # -- checkpoints ---------------------------------------------------
    def _load_checkpoints(self) -> None:
        self._checkpoints = []
        path = self._checkpoint_path
        if path is None or not os.path.exists(path):
            return
        with open(path, "rb") as handle:
            lines = handle.read().split(b"\n")
        for index, line in enumerate(lines):
            if not line.strip():
                continue
            try:
                record = json.loads(line.decode("utf-8"))
            except Exception as exc:
                if index == len(lines) - 1 or not any(l.strip() for l in lines[index + 1 :]):
                    break  # torn tail
                raise CuiError("CUI-E-300", f"corrupt checkpoint line: {exc}") from exc
            self._checkpoints.append(record)
        self._checkpoints.sort(key=lambda item: int(item.get("seq", 0)))

    def publish_checkpoint(self, record: Mapping[str, Any]) -> dict[str, Any]:
        self._write_guard()
        payload: dict[str, Any] = dict(record)
        requested = payload.get("seq")
        seq = int(requested) if requested is not None else (
            (int(self._checkpoints[-1]["seq"]) + 1) if self._checkpoints else 1
        )
        payload["seq"] = seq
        digest = self._hash.sha256_hex(
            canonical_json({key: value for key, value in payload.items() if key != "digest"})
        )
        payload["digest"] = digest
        for existing in self._checkpoints:
            if int(existing.get("seq", 0)) == seq:
                if existing.get("digest") == digest:
                    return dict(existing)
                raise CuiError("CUI-E-303", "checkpoint seq diverged")
        line = canonical_json(payload) + b"\n"
        path = self._checkpoint_path
        assert path is not None
        try:
            with open(path, "ab") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            raise CuiError("CUI-E-201", f"checkpoint fsync failed: {exc}") from exc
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

    # -- ROOT ----------------------------------------------------------
    def read_root(self) -> Optional[bytes]:
        self._ensure_open()
        assert self._root_path is not None
        previous = self._root_path + ".prev"
        saw_invalid = False
        for candidate in (self._root_path, previous):
            if not os.path.exists(candidate):
                continue
            with open(candidate, "rb") as handle:
                data = handle.read()
            if len(data) == 32:
                return data
            saw_invalid = True
        if saw_invalid:
            raise CuiError("CUI-E-306", "ROOT and ROOT.prev are invalid")
        return None

    def write_root(self, digest32: bytes) -> None:
        self._write_guard()
        raw = bytes(digest32)
        if len(raw) != 32:
            raise CuiError("CUI-E-108", "ROOT must be exactly 32 bytes")
        assert self._root_path is not None
        root = self._root_path
        if os.path.exists(root):
            with open(root, "rb") as handle:
                old = handle.read()
            if len(old) == 32:
                self._atomic_write(os.path.join(self._root, "ROOT.prev"), old)
        self._atomic_write(root, raw)
        _fsync_dir(self._root or ".")

    def _atomic_write(self, path: str, data: bytes) -> None:
        directory = os.path.dirname(path)
        temp = os.path.join(directory, "ROOT.tmp." + uuid.uuid4().hex)
        try:
            with open(temp, "xb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, path)
        except OSError as exc:
            raise CuiError("CUI-E-205", f"ROOT atomic rename failed: {exc}") from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass

    # -- blob facade ---------------------------------------------------
    def put_blob(self, data: bytes, *, codec: str = "raw") -> BlobRef:
        self._write_guard()
        assert self._cas is not None
        result = self._cas.put(data, codec=codec)
        return BlobRef(result.oid, result.content_oid, result.size_stored)

    def get_blob(self, oid: str) -> bytes:
        self._ensure_open()
        assert self._cas is not None
        return self._cas.get(oid)

    def has_blob(self, oid: str) -> bool:
        self._ensure_open()
        assert self._cas is not None
        try:
            self._cas.stat(oid)
        except CuiError as exc:
            if exc.code == "CUI-E-202":
                return False
            raise
        return True

    def stat_blob(self, oid: str) -> BlobStat:
        self._ensure_open()
        assert self._cas is not None
        stat = self._cas.stat(oid)
        return BlobStat(stat.oid, stat.content_oid, stat.size_stored, stat.codec, stat.tombstoned)

    def iter_oids(self, prefix: str = "") -> Iterator[str]:
        self._ensure_open()
        assert self._cas is not None
        for oid in self._cas.all_oids():
            if oid.startswith(prefix):
                yield oid
