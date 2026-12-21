"""Minimal deterministic CBOR (RFC 8949) codec for DJCT CAS payloads.

Only the subset used by Track B objects is supported: unsigned/negative ints,
byte strings, text strings, arrays, maps, booleans and null.  Map keys are
ordered by the RFC 8949 deterministic rule (shorter encoded key first, then
bytewise) so identical objects hash identically across instances.

The full CBOR ecosystem is intentionally not a dependency; this module is
stdlib-only and round-trippable, which is enough for content addressing.
"""

from __future__ import annotations

from typing import Any

_CBOR_FALSE = 0xF4
_CBOR_TRUE = 0xF5
_CBOR_NULL = 0xF6


def _head(major: int, arg: int) -> bytes:
    if arg < 0:
        raise ValueError("negative CBOR argument")
    if arg < 24:
        return bytes([(major << 5) | arg])
    if arg < 0x100:
        return bytes([(major << 5) | 24, arg])
    if arg < 0x10000:
        return bytes([(major << 5) | 25]) + arg.to_bytes(2, "big")
    if arg < 0x100000000:
        return bytes([(major << 5) | 26]) + arg.to_bytes(4, "big")
    if arg < 0x10000000000000000:
        return bytes([(major << 5) | 27]) + arg.to_bytes(8, "big")
    raise ValueError("integer too large for CBOR")


def dumps(value: Any) -> bytes:
    out: list[bytes] = []
    _encode(value, out)
    return b"".join(out)


def _encode(value: Any, out: list[bytes]) -> None:
    if value is None:
        out.append(bytes([_CBOR_NULL]))
        return
    if value is True:
        out.append(bytes([_CBOR_TRUE]))
        return
    if value is False:
        out.append(bytes([_CBOR_FALSE]))
        return
    if isinstance(value, int):
        if value >= 0:
            out.append(_head(0, value))
        else:
            out.append(_head(1, -1 - value))
        return
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        out.append(_head(2, len(raw)))
        out.append(raw)
        return
    if isinstance(value, str):
        raw = value.encode("utf-8")
        out.append(_head(3, len(raw)))
        out.append(raw)
        return
    if isinstance(value, (list, tuple)):
        out.append(_head(4, len(value)))
        for item in value:
            _encode(item, out)
        return
    if isinstance(value, dict):
        encoded_items = [(dumps(k), k, v) for k, v in value.items()]
        encoded_items.sort(key=lambda item: (len(item[0]), item[0]))
        out.append(_head(5, len(encoded_items)))
        for key_bytes, _key, val in encoded_items:
            out.append(key_bytes)
            _encode(val, out)
        return
    raise TypeError(f"unsupported CBOR value: {type(value).__name__}")


def loads(data: bytes) -> Any:
    value, offset = _decode(bytes(data), 0)
    if offset != len(data):
        raise ValueError(f"trailing bytes after CBOR value: {offset} != {len(data)}")
    return value


def _read_uint(data: bytes, offset: int, info: int) -> tuple[int, int]:
    if info < 24:
        return info, offset
    if info == 24:
        return data[offset], offset + 1
    if info == 25:
        return int.from_bytes(data[offset : offset + 2], "big"), offset + 2
    if info == 26:
        return int.from_bytes(data[offset : offset + 4], "big"), offset + 4
    if info == 27:
        return int.from_bytes(data[offset : offset + 8], "big"), offset + 8
    raise ValueError(f"unsupported CBOR additional info: {info}")


def _decode(data: bytes, offset: int) -> tuple[Any, int]:
    if offset >= len(data):
        raise ValueError("truncated CBOR input")
    initial = data[offset]
    offset += 1
    major = initial >> 5
    info = initial & 0x1F
    if major == 0:
        return _read_uint(data, offset, info)
    if major == 1:
        arg, offset = _read_uint(data, offset, info)
        return -1 - arg, offset
    if major == 2:
        length, offset = _read_uint(data, offset, info)
        return data[offset : offset + length], offset + length
    if major == 3:
        length, offset = _read_uint(data, offset, info)
        return data[offset : offset + length].decode("utf-8"), offset + length
    if major == 4:
        length, offset = _read_uint(data, offset, info)
        items = []
        for _ in range(length):
            item, offset = _decode(data, offset)
            items.append(item)
        return items, offset
    if major == 5:
        length, offset = _read_uint(data, offset, info)
        result: dict[Any, Any] = {}
        for _ in range(length):
            key, offset = _decode(data, offset)
            val, offset = _decode(data, offset)
            result[key] = val
        return result, offset
    if major == 7:
        if info == 20:
            return False, offset
        if info == 21:
            return True, offset
        if info == 22:
            return None, offset
    raise ValueError(f"unsupported CBOR major/info: {major}/{info}")
