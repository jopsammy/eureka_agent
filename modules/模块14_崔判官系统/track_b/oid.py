"""256-bit OID helpers (``sha256:`` + 64 lowercase hex).

Single rule (06 §B.2.1 / B.4.6): an OID is SHA-256, 32 bytes, 64 hex chars.
Length/shape violations are ``CUI-E-109``; longer hashes are never accepted
(the 128-bit shortcut is explicitly rejected for cluster / untrusted input).
"""

from __future__ import annotations

import hashlib
from typing import Any

from cui_contract import CuiError

OID_PREFIX = "sha256:"
OID_HEX_LEN = 64
OID_BITS = 256
OID_BYTES = 32


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def content_oid(data: bytes) -> str:
    """Logical dedup key: ``sha256(raw bytes)``."""
    return OID_PREFIX + sha256_hex(bytes(data))


def oid_of_stored(stored: bytes) -> str:
    """Physical object key: ``sha256(stored bytes incl. 8-byte header)``."""
    return OID_PREFIX + sha256_hex(bytes(stored))


def is_oid(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith(OID_PREFIX):
        return False
    hexpart = value[len(OID_PREFIX) :]
    return len(hexpart) == OID_HEX_LEN and all(c in "0123456789abcdef" for c in hexpart)


def validate_oid(value: Any, field: str = "oid") -> str:
    if not is_oid(value):
        raise CuiError(
            "CUI-E-109",
            "OID must be 'sha256:' + 64 lowercase hex (256-bit)",
            field=field,
        )
    return str(value)


def oid_bytes(value: Any) -> bytes:
    oid = validate_oid(value)
    return bytes.fromhex(oid[len(OID_PREFIX) :])


def oid_bits(value: Any) -> int:
    return len(oid_bytes(value)) * 8


def short_oid(value: str, keep: int = 10) -> str:
    oid = validate_oid(value)
    hexpart = oid[len(OID_PREFIX) :]
    return hexpart[:keep]
