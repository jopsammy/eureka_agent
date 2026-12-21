"""Pure-Python CRC-32C (Castagnoli) used by the journal frame footer.

Reference vector: crc32c(b"123456789") == 0xE3069283.
"""

from __future__ import annotations

_POLY = 0x82F63B78
_TABLE: list[int] = []


def _build_table() -> None:
    if _TABLE:
        return
    for i in range(256):
        crc = i
        for _ in range(8):
            crc = (crc >> 1) ^ _POLY if crc & 1 else crc >> 1
        _TABLE.append(crc & 0xFFFFFFFF)


def crc32c(data: bytes, crc: int = 0) -> int:
    """Return the CRC-32C of ``data`` as an unsigned 32-bit integer."""
    _build_table()
    value = crc ^ 0xFFFFFFFF
    for byte in data:
        value = _TABLE[(value ^ byte) & 0xFF] ^ (value >> 8)
    return (value ^ 0xFFFFFFFF) & 0xFFFFFFFF
