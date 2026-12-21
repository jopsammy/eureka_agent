"""Scope, options, results and capability models for the Git export adapter.

The adapter is a read-only projector: it never edits the CUI root and never
writes a user repository.  These models make that boundary explicit.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from ...errors import CuiError
from .plumbing import PLUMBING_VERBS

# Frozen by _contract §15.2/§15.3; kept adapter-local so the git package only
# depends on ports/errors plus the standard library.
EXPORT_SCHEMA_VERSION = "cui.adapters.git/1.0.0"
EXCLUDE_POLICY_VERSION = "1"
DEFAULT_HARD_EXCLUDES = (
    ".git/**",
    "public/**",
    ".eureka/**",
    "**/*.pem",
    "**/id_rsa*",
    "**/.env*",
    "**/credentials*",
    "**/*.key",
)
COVERAGE_VALUES = ("complete", "partial", "undecidable")
OBJECT_FORMATS = ("sha1", "sha256")
LOSS_REASONS = frozenset(
    {
        "lfs_pointer",
        "submodule_gitlink",
        "empty_dir",
        "mode_unsupported",
        "nfd_collision",
        "non_utf8",
        "long_path",
        "junction",
        "deadline",
        "budget",
        "unsupported",
        "alternative_store",
        "shallow_missing",
        "dirty_worktree",
        "other",
    }
)
LOSS_DISPOSITIONS = ("dropped", "degraded", "undecidable")
LOSS_KINDS = ("file", "symlink", "dir", "unknown")
INDEX_STATES = ("temp", "verified", "failed")

_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _as_tuple(value: Iterable[str] | str | None) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(item) for item in value)


def _matches_hard_exclude(path: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        prefix = pattern[:-3]
        return path == prefix or path.startswith(prefix + "/")
    if pattern.startswith("**/"):
        suffix = pattern[3:]
        basename = path.rsplit("/", 1)[-1]
        return (
            fnmatch.fnmatchcase(path, suffix)
            or fnmatch.fnmatchcase(path, "*/" + suffix)
            or fnmatch.fnmatchcase(basename, suffix)
        )
    return fnmatch.fnmatchcase(path, pattern)


def is_hard_excluded(path: str, excludes: Iterable[str]) -> bool:
    """Return True when ``path`` is a mandatory or configured exclusion."""

    text = str(path)
    segments = text.split("/")
    if ".git" in segments:
        return True
    if segments and segments[0] in ("public", ".eureka"):
        return True
    for pattern in excludes:
        if _matches_hard_exclude(text, str(pattern)):
            return True
    return False


def normalize_scope_path(raw: object) -> str:
    """Validate and canonicalize one CUI-relative scope path.

    Syntax problems are reported as ``CUI-E-403`` so callers see a scope
    breach (the contract's 403/404 pair) rather than a generic parse error.
    """

    if not isinstance(raw, str):
        raise CuiError("CUI-E-100", "scope path must be a string", field="paths")
    text = raw.replace("\\", "/")
    if not text:
        raise CuiError("CUI-E-403", "empty scope path", details={"reason": "empty"})
    for ch in text:
        if ch == "\x00" or ord(ch) < 0x20:
            raise CuiError("CUI-E-403", "scope path contains control characters", details={"reason": "control"})
    if text.startswith("//"):
        raise CuiError("CUI-E-403", "UNC scope path is not allowed", details={"reason": "unc"})
    if _DRIVE_RE.match(text):
        raise CuiError("CUI-E-403", "absolute or drive-relative scope path is not allowed", details={"reason": "drive"})
    if text.startswith("/"):
        raise CuiError("CUI-E-403", "absolute scope path is not allowed", details={"reason": "absolute"})
    if "//" in text:
        raise CuiError("CUI-E-403", "scope path is not canonical", details={"reason": "double-slash"})
    for segment in text.split("/"):
        if ":" in segment:
            raise CuiError("CUI-E-403", "ADS scope path is not allowed", details={"reason": "ads"})

    text = text.rstrip("/")
    if not text:
        raise CuiError("CUI-E-403", "empty scope path", details={"reason": "empty"})

    try:
        text = unicodedata.normalize("NFC", text)
    except (TypeError, ValueError) as exc:
        raise CuiError("CUI-E-403", "scope path cannot be normalized to NFC", details={"reason": "nfc"}) from exc

    parts: list[str] = []
    for segment in text.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            raise CuiError("CUI-E-403", "scope path escapes the workspace", details={"reason": "traversal"})
        try:
            encoded = segment.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise CuiError("CUI-E-403", "scope path is not valid UTF-8", details={"reason": "encoding"}) from exc
        if len(encoded) > 255:
            raise CuiError("CUI-E-403", "scope path segment is too long", details={"reason": "segment_length"})
        parts.append(segment)
    if not parts:
        raise CuiError("CUI-E-403", "empty scope path after normalization", details={"reason": "empty"})

    canonical = "/".join(parts)
    if len(canonical.encode("utf-8")) > 4096:
        raise CuiError("CUI-E-403", "scope path is too long", details={"reason": "path_length"})
    return canonical


@dataclass(frozen=True)
class GitExportScope:
    """Explicit file/directory prefixes to project onto a git tree."""

    paths: tuple[str, ...] = ()
    mode: str = "explicit"
    exclude_hard: tuple[str, ...] = DEFAULT_HARD_EXCLUDES

    def __post_init__(self) -> None:
        if self.mode != "explicit":
            raise CuiError("CUI-E-100", "GitExportScope.mode must be 'explicit'", field="mode")
        object.__setattr__(self, "paths", _as_tuple(self.paths))
        object.__setattr__(self, "exclude_hard", _as_tuple(self.exclude_hard))

    @property
    def effective_excludes(self) -> tuple[str, ...]:
        extras = tuple(sorted({str(item) for item in self.exclude_hard} - set(DEFAULT_HARD_EXCLUDES)))
        return tuple(sorted(set(DEFAULT_HARD_EXCLUDES) | set(extras)))

    @property
    def exclude_policy_version(self) -> str:
        effective = self.effective_excludes
        if effective == tuple(sorted(DEFAULT_HARD_EXCLUDES)):
            return EXCLUDE_POLICY_VERSION
        digest = hashlib.sha256("\n".join(effective).encode("utf-8")).hexdigest()[:16]
        return f"{EXCLUDE_POLICY_VERSION}+{digest}"

    def normalized_paths(self) -> tuple[str, ...]:
        normalized = [normalize_scope_path(item) for item in self.paths]
        seen: dict[str, str] = {}
        for path in normalized:
            key = path.casefold()
            other = seen.get(key)
            if other is not None and other != path:
                raise CuiError(
                    "CUI-E-106",
                    "scope path casefold collision",
                    details={"path": path, "collides_with": other},
                )
            seen[key] = path
            if is_hard_excluded(path, self.effective_excludes):
                raise CuiError(
                    "CUI-E-404",
                    "scope path is protected or excluded",
                    details={"path": path},
                )
        return tuple(sorted(set(normalized)))

    def scope_hash(self) -> str:
        payload = json.dumps(
            {
                "paths": list(self.normalized_paths()),
                "exclude_policy_version": self.exclude_policy_version,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def includes(self, path: str, normalized_paths: Iterable[str] | None = None) -> bool:
        prefixes = tuple(normalized_paths) if normalized_paths is not None else self.normalized_paths()
        if not prefixes:
            return True
        return any(path == prefix or path.startswith(prefix + "/") for prefix in prefixes)

    def is_hard_excluded(self, path: str) -> bool:
        return is_hard_excluded(path, self.effective_excludes)


@dataclass(frozen=True)
class ExportOptions:
    allow_linked_worktree: bool = False
    verify_after: bool = True
    max_files: int = 550_000
    max_bytes: int | None = None
    deadline_ms: int = 300_000

    def __post_init__(self) -> None:
        if not isinstance(self.allow_linked_worktree, bool) or not isinstance(self.verify_after, bool):
            raise CuiError("CUI-E-100", "export boolean options must be bool")
        if not isinstance(self.max_files, int) or isinstance(self.max_files, bool) or self.max_files < 0:
            raise CuiError("CUI-E-100", "max_files must be a non-negative integer", field="max_files")
        if self.max_bytes is not None and (
            not isinstance(self.max_bytes, int) or isinstance(self.max_bytes, bool) or self.max_bytes < 0
        ):
            raise CuiError("CUI-E-100", "max_bytes must be null or a non-negative integer", field="max_bytes")
        if (
            not isinstance(self.deadline_ms, int)
            or isinstance(self.deadline_ms, bool)
            or self.deadline_ms < 1
            or self.deadline_ms > 300_000
        ):
            raise CuiError("CUI-E-100", "deadline_ms must be in 1..300000", field="deadline_ms")


@dataclass(frozen=True)
class LossItem:
    path: str
    kind: str = "unknown"
    reason: str = "other"
    disposition: str = "undecidable"

    def __post_init__(self) -> None:
        if self.kind not in LOSS_KINDS:
            raise CuiError("CUI-E-100", f"invalid loss kind: {self.kind!r}", field="kind")
        if self.reason not in LOSS_REASONS:
            raise CuiError("CUI-E-100", f"invalid loss reason: {self.reason!r}", field="reason")
        if self.disposition not in LOSS_DISPOSITIONS:
            raise CuiError("CUI-E-100", f"invalid loss disposition: {self.disposition!r}", field="disposition")

    def to_dict(self) -> dict[str, str]:
        return {
            "path": self.path,
            "kind": self.kind,
            "reason": self.reason,
            "disposition": self.disposition,
        }


@dataclass
class LossMatrix:
    items: list[LossItem] = field(default_factory=list)

    def add(self, path: str, kind: str = "unknown", reason: str = "other", disposition: str = "undecidable") -> None:
        self.items.append(LossItem(path=path, kind=kind, reason=reason, disposition=disposition))

    def extend(self, items: Iterable[LossItem]) -> None:
        self.items.extend(items)

    def to_list(self) -> list[dict[str, str]]:
        return [item.to_dict() for item in self.items]

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for item in self.items:
            out[item.disposition] = out.get(item.disposition, 0) + 1
        return out

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self):
        return iter(self.items)


@dataclass(frozen=True)
class ExportResult:
    git_tree_oid: str | None
    git_object_format: str
    loss_matrix: LossMatrix
    export_schema_version: str = EXPORT_SCHEMA_VERSION
    export_ref: str = ""
    export_index_key: Mapping[str, str] = field(default_factory=dict)
    coverage: str = "undecidable"
    authoritative: bool = False
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.git_object_format not in OBJECT_FORMATS:
            raise CuiError("CUI-E-914", "unsupported object format", details={"object_format": self.git_object_format})
        if self.coverage not in COVERAGE_VALUES:
            raise CuiError("CUI-E-100", f"invalid coverage: {self.coverage!r}", field="coverage")
        if self.authoritative:
            raise CuiError("CUI-E-100", "git export is never authoritative")
        if not isinstance(self.loss_matrix, LossMatrix):
            items: list[LossItem] = []
            for item in self.loss_matrix:
                if isinstance(item, LossItem):
                    items.append(item)
                elif isinstance(item, Mapping):
                    try:
                        items.append(LossItem(**dict(item)))
                    except TypeError as exc:
                        raise CuiError("CUI-E-100", "invalid loss item", field="loss_matrix") from exc
                else:
                    raise CuiError("CUI-E-100", "invalid loss item", field="loss_matrix")
            object.__setattr__(self, "loss_matrix", LossMatrix(items))
        object.__setattr__(self, "warnings", _as_tuple(self.warnings))
        object.__setattr__(self, "export_index_key", dict(self.export_index_key))

    def to_dict(self) -> dict[str, Any]:
        return {
            "git_tree_oid": self.git_tree_oid,
            "git_object_format": self.git_object_format,
            "loss_matrix": self.loss_matrix.to_list(),
            "export_schema_version": self.export_schema_version,
            "export_ref": self.export_ref,
            "export_index_key": dict(self.export_index_key),
            "coverage": self.coverage,
            "authoritative": False,
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True)
class ExportIndexRow:
    export_id: str
    root_hash: str
    scope_hash: str
    object_format: str
    export_schema_version: str
    git_tree_oid: str | None
    exported_at: str
    tool_version: str
    loss_count: int
    coverage: str
    status: str
    temp_dir_hint: str

    def __post_init__(self) -> None:
        if self.status not in INDEX_STATES:
            raise CuiError("CUI-E-100", f"invalid index status: {self.status!r}", field="status")
        if self.coverage not in COVERAGE_VALUES:
            raise CuiError("CUI-E-100", f"invalid coverage: {self.coverage!r}", field="coverage")
        if self.object_format not in OBJECT_FORMATS:
            raise CuiError("CUI-E-914", "unsupported object format", details={"object_format": self.object_format})

    def to_dict(self) -> dict[str, Any]:
        return {
            "export_id": self.export_id,
            "root_hash": self.root_hash,
            "scope_hash": self.scope_hash,
            "object_format": self.object_format,
            "export_schema_version": self.export_schema_version,
            "git_tree_oid": self.git_tree_oid,
            "exported_at": self.exported_at,
            "tool_version": self.tool_version,
            "loss_count": self.loss_count,
            "coverage": self.coverage,
            "status": self.status,
            "temp_dir_hint": self.temp_dir_hint,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ExportIndexRow":
        try:
            return cls(
                export_id=str(data["export_id"]),
                root_hash=str(data["root_hash"]),
                scope_hash=str(data["scope_hash"]),
                object_format=str(data["object_format"]),
                export_schema_version=str(data["export_schema_version"]),
                git_tree_oid=None if data.get("git_tree_oid") is None else str(data["git_tree_oid"]),
                exported_at=str(data["exported_at"]),
                tool_version=str(data.get("tool_version", "")),
                loss_count=int(data.get("loss_count", 0)),
                coverage=str(data["coverage"]),
                status=str(data["status"]),
                temp_dir_hint=str(data.get("temp_dir_hint", "")),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise CuiError("CUI-E-108", "invalid export index row", details={"reason": type(exc).__name__}) from exc


@dataclass(frozen=True)
class VerifyReport:
    ok: bool
    fsck_exit: int | None
    checked_tree_oid: str | None
    git_object_format: str
    missing_objects: list[str] = field(default_factory=list)
    dangling_ignored: int = 0
    readonly: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "missing_objects", list(self.missing_objects))

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "fsck_exit": self.fsck_exit,
            "checked_tree_oid": self.checked_tree_oid,
            "git_object_format": self.git_object_format,
            "missing_objects": list(self.missing_objects),
            "dangling_ignored": self.dangling_ignored,
            "readonly": True,
        }


@dataclass(frozen=True)
class GcExportReport:
    dry_run: bool
    candidates: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        object.__setattr__(self, "candidates", list(self.candidates))
        object.__setattr__(self, "deleted", list(self.deleted))
        object.__setattr__(self, "skipped", list(self.skipped))

    def to_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "candidates": list(self.candidates),
            "deleted": list(self.deleted),
            "skipped": list(self.skipped),
        }


@dataclass(frozen=True)
class GitCapabilities:
    git_binary: str
    git_version: str | None
    object_formats: tuple[str, ...]
    plumbing: tuple[str, ...] = PLUMBING_VERBS
    linked_worktree: bool = False
    lfs: bool = False
    submodule: bool = False

    @property
    def available(self) -> bool:
        return self.git_binary == "present"

    def to_dict(self) -> dict[str, Any]:
        return {
            "git_binary": self.git_binary,
            "git_version": self.git_version,
            "object_formats": list(self.object_formats),
            "plumbing": list(self.plumbing),
            "linked_worktree": self.linked_worktree,
            "lfs": self.lfs,
            "submodule": self.submodule,
        }


def coerce_scope(value: Any) -> GitExportScope:
    if isinstance(value, GitExportScope):
        return value
    if isinstance(value, Mapping):
        return GitExportScope(
            paths=value.get("paths", ()),
            mode=str(value.get("mode", "explicit")),
            exclude_hard=value.get("exclude_hard", DEFAULT_HARD_EXCLUDES),
        )
    raise CuiError("CUI-E-100", "scope must be GitExportScope or a mapping", field="scope")


__all__ = [
    "COVERAGE_VALUES",
    "DEFAULT_HARD_EXCLUDES",
    "EXCLUDE_POLICY_VERSION",
    "EXPORT_SCHEMA_VERSION",
    "ExportIndexRow",
    "ExportOptions",
    "ExportResult",
    "GitCapabilities",
    "GitExportScope",
    "GcExportReport",
    "INDEX_STATES",
    "LOSS_DISPOSITIONS",
    "LOSS_KINDS",
    "LOSS_REASONS",
    "LossItem",
    "LossMatrix",
    "OBJECT_FORMATS",
    "VerifyReport",
    "coerce_scope",
    "is_hard_excluded",
    "normalize_scope_path",
]
