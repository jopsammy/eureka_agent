"""HashService — the concrete ``HashPort`` used by the CUI adapters.

Pure standard library.  ``object_oid`` is the digest of the *full stored
object* (8-byte header || payload); callers that already assembled the stored
bytes pass them in unchanged.  ``content_oid`` is the digest of the raw
(uncompressed) payload and is therefore the logical de-duplication key.
"""

from __future__ import annotations

import hashlib
from typing import Union

from .errors import CuiError

BytesLike = Union[bytes, bytearray, memoryview]

_CRC32C_POLY = 0x82F63B78


def _as_bytes(data: BytesLike) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    raise CuiError("CUI-E-100", f"expected bytes-like, got {type(data).__name__}")


def _make_crc32c_tables() -> tuple[tuple[int, ...], ...]:
    table = []
    for index in range(256):
        crc = index
        for _ in range(8):
            crc = (crc >> 1) ^ (_CRC32C_POLY if crc & 1 else 0)
        table.append(crc)
    tables = [tuple(table)]
    for _ in range(7):
        previous = tables[-1]
        tables.append(
            tuple(((value >> 8) ^ table[value & 0xFF]) & 0xFFFFFFFF for value in previous)
        )
    return tuple(tables)


_CRC32C_TABLES = _make_crc32c_tables()


def crc32c(data: BytesLike) -> int:
    """CRC-32C (Castagnoli) as used by the journal frame trailer.

    Slicing-by-8 over the reflected Castagnoli table; byte-for-byte identical
    to the previous byte-at-a-time implementation (0..4096B parity checked).
    """

    raw = _as_bytes(data)
    tables = _CRC32C_TABLES
    t0 = tables[0]
    crc = 0xFFFFFFFF
    size = len(raw)
    index = 0
    limit = size - 7
    while index < limit:
        crc ^= int.from_bytes(raw[index : index + 4], "little")
        crc = (
            tables[7][crc & 0xFF]
            ^ tables[6][(crc >> 8) & 0xFF]
            ^ tables[5][(crc >> 16) & 0xFF]
            ^ tables[4][(crc >> 24) & 0xFF]
            ^ tables[3][raw[index + 4]]
            ^ tables[2][raw[index + 5]]
            ^ tables[1][raw[index + 6]]
            ^ t0[raw[index + 7]]
        )
        index += 8
    while index < size:
        crc = (crc >> 8) ^ t0[(crc ^ raw[index]) & 0xFF]
        index += 1
    return crc ^ 0xFFFFFFFF


def _normalize_hex(value: str) -> str:
    if not isinstance(value, str):
        raise CuiError("CUI-E-109", "oid must be a string")
    text = value[7:] if value.startswith("sha256:") else value
    if len(text) != 64:
        raise CuiError("CUI-E-109", "oid must be 64 hex characters")
    lowered = text.lower()
    if not (lowered.isascii() and lowered.isalnum()):
        raise CuiError("CUI-E-109", "oid must be hexadecimal")
    try:
        int(lowered, 16)
    except ValueError:
        raise CuiError("CUI-E-109", "oid must be hexadecimal") from None
    return lowered


def normalize_oid(value: str) -> str:
    """Return ``"sha256:<64 lower hex>"`` for a bare or prefixed oid."""

    return "sha256:" + _normalize_hex(value)


def oid_hex(value: str) -> str:
    """Return the 64 lowercase hex characters of an oid."""

    return _normalize_hex(value)


def is_oid(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        _normalize_hex(value)
    except CuiError:
        return False
    return True


class HashService:
    """Concrete ``cui.ports.HashPort`` implementation."""

    def sha256(self, data: BytesLike) -> bytes:
        return hashlib.sha256(_as_bytes(data)).digest()

    def sha256_hex(self, data: BytesLike) -> str:
        return hashlib.sha256(_as_bytes(data)).hexdigest()

    def content_oid(self, data: BytesLike) -> str:
        return "sha256:" + self.sha256_hex(data)

    def object_oid(self, stored: BytesLike) -> str:
        return "sha256:" + self.sha256_hex(stored)

    def md5_hex(self, data: BytesLike) -> str:
        return hashlib.md5(_as_bytes(data)).hexdigest()
