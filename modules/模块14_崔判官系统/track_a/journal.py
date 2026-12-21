"""Append-only journal with ``len + crc32c`` frames and torn-tail recovery.

Frame layout (06 §1.3.2)::

    u32_le(len) || payload(len bytes UTF-8 JSON) || u32_le(crc32c(payload))

Recovery truncates to the last valid frame boundary, keeping the valid prefix
(CUI-E-306 / torn_tail).
"""

from __future__ import annotations

import json
import os
import struct
from dataclasses import dataclass
from typing import Any, Iterable

from .crc32c import crc32c
from .util import ensure_dir

DEFAULT_MAX_FRAME_BYTES = 1024 * 1024


@dataclass(frozen=True)
class RecoverResult:
    records: int
    valid_offset: int
    torn: bool
    truncated_bytes: int
    code: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": self.records,
            "valid_offset": self.valid_offset,
            "torn": self.torn,
            "truncated_bytes": self.truncated_bytes,
            "code": self.code,
        }


def encode_frame(payload: bytes) -> bytes:
    return struct.pack("<I", len(payload)) + payload + struct.pack("<I", crc32c(payload))


def decode_frames(data: bytes, max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES) -> tuple[list[dict[str, Any]], int, bool]:
    """Return ``(records, valid_offset, torn)``."""
    records: list[dict[str, Any]] = []
    offset = 0
    total = len(data)
    while offset < total:
        if total - offset < 4:
            return records, offset, True
        (length,) = struct.unpack_from("<I", data, offset)
        frame_end = offset + 4 + length + 4
        if length > max_frame_bytes or frame_end > total:
            return records, offset, True
        payload = data[offset + 4 : offset + 4 + length]
        (expected,) = struct.unpack_from("<I", data, offset + 4 + length)
        if crc32c(payload) != expected:
            return records, offset, True
        try:
            records.append(json.loads(payload.decode("utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return records, offset, True
        offset = frame_end
    return records, offset, False


class Journal:
    """In-process handle over a per-worktree ``journal.jsonl`` frame file."""

    def __init__(self, path: str, max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES) -> None:
        self.path = os.path.abspath(path)
        self.max_frame_bytes = int(max_frame_bytes)
        self._fh = None
        self._records: list[dict[str, Any]] = []
        self._keys: set[str] = set()
        self._watermarks: dict[str, dict[str, Any]] = {}
        self._buffer = bytearray()
        self._offset = 0
        self.recovery = RecoverResult(0, 0, False, 0, None)

    def open(self) -> RecoverResult:
        ensure_dir(os.path.dirname(self.path))
        data = b""
        if os.path.exists(self.path):
            with open(self.path, "rb") as f:
                data = f.read()
        records, valid_offset, torn = decode_frames(data, self.max_frame_bytes)
        truncated = 0
        if torn:
            truncated = len(data) - valid_offset
            with open(self.path, "r+b") as f:
                f.truncate(valid_offset)
        self._records = list(records)
        self._keys = {str(r.get("signal_id")) for r in records if r.get("signal_id")}
        self._offset = valid_offset
        self._watermarks = {}
        for rec in records:
            self._payload_watermarks(rec)
        self.recovery = RecoverResult(
            records=len(records),
            valid_offset=valid_offset,
            torn=torn,
            truncated_bytes=truncated,
            code="CUI-E-306" if torn else None,
        )
        self._fh = open(self.path, "ab")
        return self.recovery

    def _payload_watermarks(self, rec: dict[str, Any]) -> None:
        source = rec.get("source")
        seq = rec.get("source_seq")
        if source and isinstance(seq, int):
            self.advance_watermark(str(source), int(seq), str(rec.get("ts")))

    def append(self, record: dict[str, Any], sync: bool = False) -> int:
        if self._fh is None:
            self.open()
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True).encode("utf-8")
        if len(payload) > self.max_frame_bytes:
            raise ValueError("journal frame too large")
        frame = encode_frame(payload)
        offset = self._offset
        assert self._fh is not None
        self._fh.write(frame)
        self._buffer.extend(frame)
        self._offset += len(frame)
        self._records.append(record)
        if record.get("signal_id"):
            self._keys.add(str(record["signal_id"]))
        self._payload_watermarks(record)
        if sync:
            self.flush(force=True)
        return offset

    def flush(self, force: bool = False) -> None:
        if self._fh is None:
            return
        self._fh.flush()
        if force:
            os.fsync(self._fh.fileno())
            self._buffer.clear()

    def close(self) -> None:
        if self._fh is None:
            return
        self.flush(force=True)
        self._fh.close()
        self._fh = None

    @property
    def records(self) -> list[dict[str, Any]]:
        return list(self._records)

    @property
    def last_offset(self) -> int:
        return self._offset

    def has_key(self, key: str) -> bool:
        return key in self._keys

    def mark_key(self, key: str) -> None:
        self._keys.add(key)

    @property
    def watermarks(self) -> dict[str, dict[str, Any]]:
        return {k: dict(v) for k, v in self._watermarks.items()}

    def advance_watermark(self, source: str, seq: int, ts: str | None = None) -> bool:
        current = self._watermarks.get(source)
        if current is not None and int(seq) < int(current.get("last_source_seq", -1)):
            return False
        self._watermarks[source] = {"last_source_seq": int(seq), "last_ts": ts}
        return True

    def q_event(self) -> int:
        if not self._watermarks:
            return 0
        return max(int(v.get("last_source_seq", 0)) for v in self._watermarks.values())

    def append_many(self, records: Iterable[dict[str, Any]], sync: bool = False) -> list[int]:
        offsets = [self.append(r) for r in records]
        self.flush(force=sync)
        return offsets
