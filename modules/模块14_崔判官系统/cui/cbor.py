"""Deterministic CBOR + canonical JSON helpers for the unified CUI package.

Only the value subset used by CUI nodes is accepted.  Floats are rejected:
root/node hashes must be reproducible across platforms and runtimes.
"""

from __future__ import annotations

import json
from typing import Any

from .errors import CuiError

_FALSE = 0xF4
_TRUE = 0xF5
_NULL = 0xF6
_NULL_BYTES = bytes([_NULL])
_TRUE_BYTES = bytes([_TRUE])
_FALSE_BYTES = bytes([_FALSE])


def _head(major: int, arg: int) -> bytes:
    if arg < 0:
        raise CuiError("CUI-E-222", "negative CBOR argument")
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
    raise CuiError("CUI-E-222", "integer too large for CBOR")


_HEAD_UINT = tuple(_head(0, value) for value in range(256))
_HEAD_NEG = tuple(_head(1, value) for value in range(256))
_HEAD_BYTES = tuple(_head(2, value) for value in range(256))
_HEAD_TEXT = tuple(_head(3, value) for value in range(256))
_HEAD_LIST = tuple(_head(4, value) for value in range(256))
_HEAD_MAP = tuple(_head(5, value) for value in range(256))


def dumps(value: Any) -> bytes:
    out: list[bytes] = []
    _encode(value, out)
    return b"".join(out)


def _encode(value: Any, out: list[bytes]) -> None:
    vtype = type(value)
    if value is None:
        out.append(_NULL_BYTES)
        return
    if vtype is bool:
        out.append(_TRUE_BYTES if value else _FALSE_BYTES)
        return
    if vtype is int:
        if value >= 0:
            out.append(_HEAD_UINT[value] if value < 256 else _head(0, value))
        else:
            arg = -1 - value
            out.append(_HEAD_NEG[arg] if arg < 256 else _head(1, arg))
        return
    if vtype is bytes:
        length = len(value)
        out.append(_HEAD_BYTES[length] if length < 256 else _head(2, length))
        out.append(value)
        return
    if vtype is str:
        raw = value.encode("utf-8")
        length = len(raw)
        out.append(_HEAD_TEXT[length] if length < 256 else _head(3, length))
        out.append(raw)
        return
    if vtype is list or vtype is tuple:
        length = len(value)
        out.append(_HEAD_LIST[length] if length < 256 else _head(4, length))
        append = out.append
        for item in value:
            item_type = type(item)
            if item_type is bytes:
                size = len(item)
                append(_HEAD_BYTES[size] if size < 256 else _head(2, size))
                append(item)
            elif item_type is int:
                if item >= 0:
                    append(_HEAD_UINT[item] if item < 256 else _head(0, item))
                else:
                    arg = -1 - item
                    append(_HEAD_NEG[arg] if arg < 256 else _head(1, arg))
            elif item_type is str:
                raw = item.encode("utf-8")
                size = len(raw)
                append(_HEAD_TEXT[size] if size < 256 else _head(3, size))
                append(raw)
            elif item is None:
                append(_NULL_BYTES)
            elif item_type is bool:
                append(_TRUE_BYTES if item else _FALSE_BYTES)
            else:
                _encode(item, out)
        return
    if vtype is dict:
        encoded: list[tuple[bytes, Any]] = []
        for key, val in value.items():
            if type(key) is str:
                raw_key = key.encode("utf-8")
                size = len(raw_key)
                header = _HEAD_TEXT[size] if size < 256 else _head(3, size)
                encoded.append((header + raw_key, val))
            else:
                encoded.append((dumps(key), val))
        encoded.sort(key=lambda item: (len(item[0]), item[0]))
        length = len(encoded)
        out.append(_HEAD_MAP[length] if length < 256 else _head(5, length))
        append = out.append
        for key_bytes, val in encoded:
            append(key_bytes)
            val_type = type(val)
            if val_type is bytes:
                size = len(val)
                append(_HEAD_BYTES[size] if size < 256 else _head(2, size))
                append(val)
            elif val_type is int:
                if val >= 0:
                    append(_HEAD_UINT[val] if val < 256 else _head(0, val))
                else:
                    arg = -1 - val
                    append(_HEAD_NEG[arg] if arg < 256 else _head(1, arg))
            elif val_type is str:
                raw = val.encode("utf-8")
                size = len(raw)
                append(_HEAD_TEXT[size] if size < 256 else _head(3, size))
                append(raw)
            elif val is None:
                append(_NULL_BYTES)
            elif val_type is bool:
                append(_TRUE_BYTES if val else _FALSE_BYTES)
            else:
                _encode(val, out)
        return
    if isinstance(value, float):
        raise CuiError("CUI-E-222", "float is forbidden in canonical CBOR")
    if isinstance(value, bool):
        out.append(_TRUE_BYTES if value else _FALSE_BYTES)
        return
    if isinstance(value, int):
        _encode(int(value), out)
        return
    if isinstance(value, (bytes, bytearray, memoryview)):
        _encode(bytes(value), out)
        return
    if isinstance(value, str):
        _encode(str(value), out)
        return
    if isinstance(value, (list, tuple)):
        _encode(list(value), out)
        return
    if isinstance(value, dict):
        _encode(dict(value), out)
        return
    raise CuiError("CUI-E-222", f"unsupported CBOR value: {type(value).__name__}")


def loads(data: bytes) -> Any:
    value, offset = _decode(bytes(data), 0)
    if offset != len(data):
        raise CuiError("CUI-E-220", f"trailing bytes after CBOR value: {offset} != {len(data)}")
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
    raise CuiError("CUI-E-220", f"unsupported CBOR additional info: {info}")


def _decode(data: bytes, offset: int) -> tuple[Any, int]:
    if offset >= len(data):
        raise CuiError("CUI-E-220", "truncated CBOR input")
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
            if key in result:
                raise CuiError("CUI-E-220", "duplicate CBOR map key")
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
    raise CuiError("CUI-E-220", f"unsupported CBOR major/info: {major}/{info}")


def canonical_json(value: Any) -> bytes:
    """RFC 8785-style deterministic JSON (no float, sorted keys)."""

    def _check(v: Any) -> None:
        if isinstance(v, float):
            raise CuiError("CUI-E-222", "float is forbidden in canonical JSON")
        if isinstance(v, dict):
            for k, item in v.items():
                if not isinstance(k, str):
                    raise CuiError("CUI-E-222", "canonical JSON object keys must be strings")
                _check(item)
        elif isinstance(v, (list, tuple)):
            for item in v:
                _check(item)

    _check(value)
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
