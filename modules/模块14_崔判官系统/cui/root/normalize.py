"""Path normalization for the layered root (11 §4.5, normalization_version=1)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Sequence

from ..constants import MAX_PATH_BYTES, MAX_SEGMENT_BYTES
from ..errors import CuiError

NORMALIZATION_VERSION = 1
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


@dataclass(frozen=True)
class NormalizedPath:
    canonical: str
    parts: tuple[str, ...]
    normalization_version: int = NORMALIZATION_VERSION

    @property
    def canonical_utf8(self) -> bytes:
        return self.canonical.encode("utf-8")

    def __str__(self) -> str:
        return self.canonical


@dataclass(frozen=True)
class PathPolicy:
    case_check_against: tuple[str, ...] = ()
    symlink_segments: frozenset[str] = frozenset()


def _as_text(raw: object) -> str:
    if isinstance(raw, (bytes, bytearray, memoryview)):
        try:
            return bytes(raw).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CuiError(
                "CUI-E-107",
                "path is not valid UTF-8",
                field="path",
                details={"raw": bytes(raw)[:64].hex()},
            ) from exc
    if not isinstance(raw, str):
        raise CuiError("CUI-E-100", "path must be a string", field="path")
    return raw


def _case_key(parts: Sequence[str]) -> tuple[str, ...]:
    return tuple(part.casefold() for part in parts)


def path_normalize(
    raw: object,
    policy: PathPolicy | None = None,
    *,
    case_check_against: Iterable[object] | None = None,
    symlink_segments: Iterable[str] | None = None,
) -> NormalizedPath:
    if policy is not None:
        if case_check_against is None:
            case_check_against = policy.case_check_against
        if symlink_segments is None:
            symlink_segments = policy.symlink_segments

    text = _as_text(raw)

    for ch in text:
        if ch == "\x00" or ord(ch) < 0x20:
            raise CuiError(
                "CUI-E-116",
                "path contains NUL or control characters",
                field="path",
                details={"path": text[:256]},
            )

    value = text.replace("\\", "/")

    if value.startswith("//"):
        raise CuiError("CUI-E-104", "UNC path is not allowed", field="path")
    if _DRIVE_RE.match(value):
        if len(value) >= 3 and value[2] == "/":
            raise CuiError("CUI-E-101", "absolute drive path is not allowed", field="path")
        raise CuiError("CUI-E-115", "drive-relative path is not allowed", field="path")
    if value.startswith("/"):
        raise CuiError("CUI-E-101", "rooted/absolute path is not allowed", field="path")

    for segment in value.split("/"):
        if ":" in segment:
            raise CuiError("CUI-E-105", "NTFS ADS path is not allowed", field="path")

    if value.endswith("/"):
        raise CuiError("CUI-E-114", "trailing slash is not allowed", field="path")

    try:
        value = unicodedata.normalize("NFC", value)
    except (TypeError, ValueError) as exc:
        raise CuiError("CUI-E-107", "path cannot be normalized to NFC", field="path") from exc

    parts: list[str] = []
    for segment in value.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if not parts:
                raise CuiError("CUI-E-102", "path traversal escapes the worktree", field="path")
            parts.pop()
            continue
        try:
            encoded = segment.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise CuiError("CUI-E-107", "path contains invalid unicode", field="path") from exc
        if len(encoded) > MAX_SEGMENT_BYTES:
            raise CuiError(
                "CUI-E-112",
                "path segment exceeds 255 bytes",
                field="path",
                details={"segment_bytes": len(encoded)},
            )
        parts.append(segment)

    if not parts:
        raise CuiError("CUI-E-100", "empty path after normalization", field="path")

    canonical = "/".join(parts)
    if len(canonical.encode("utf-8")) > MAX_PATH_BYTES:
        raise CuiError(
            "CUI-E-111",
            "path exceeds 4096 bytes",
            field="path",
            details={"path_bytes": len(canonical.encode("utf-8"))},
        )

    if symlink_segments:
        blocked = set(symlink_segments)
        for segment in parts[:-1]:
            if segment in blocked:
                raise CuiError(
                    "CUI-E-103",
                    "intermediate path component is a symlink/junction",
                    field="path",
                    details={"segment": segment},
                )

    if case_check_against:
        new_key = _case_key(parts)
        for other in case_check_against:
            if isinstance(other, NormalizedPath):
                other_norm = other
            else:
                try:
                    other_norm = path_normalize(other)
                except CuiError:
                    continue
            if other_norm.canonical == canonical:
                continue
            if _case_key(other_norm.parts) == new_key:
                raise CuiError(
                    "CUI-E-106",
                    "path casefold collision",
                    field="path",
                    details={"path": canonical, "collides_with": other_norm.canonical},
                )

    return NormalizedPath(canonical, tuple(parts), NORMALIZATION_VERSION)


def detect_case_collisions(paths: Iterable[object]) -> list[list[str]]:
    buckets: dict[tuple[str, ...], dict[str, None]] = {}
    for raw in paths:
        normalized = raw if isinstance(raw, NormalizedPath) else path_normalize(raw)
        key = _case_key(normalized.parts)
        buckets.setdefault(key, {})[normalized.canonical] = None
    groups = [sorted(group) for group in buckets.values() if len(group) > 1]
    groups.sort()
    return groups
