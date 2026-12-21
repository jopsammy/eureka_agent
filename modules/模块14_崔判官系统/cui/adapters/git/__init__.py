"""Optional read-only Git export adapter (``cui.adapters.git/1.0.0``).

The adapter is off by default and is not a core port.  ``create_git_adapter``
is the composition-root entry point; it never edits a CUI root or a user
repository.
"""

from __future__ import annotations

from .adapter import GitExportAdapter, GitExportPort, create_git_adapter
from .errors import GIT_ERROR_CODES
from .index import ExportIndex, compute_export_id, gc_export_dirs, meta_path
from .plumbing import (
    Deadline,
    FsckResult,
    GitPlumbing,
    GitResult,
    PLUMBING_VERBS,
    init_isolated_repo,
    parse_git_version,
    probe_git_version,
)
from .scope import (
    DEFAULT_HARD_EXCLUDES,
    EXCLUDE_POLICY_VERSION,
    EXPORT_SCHEMA_VERSION,
    ExportIndexRow,
    ExportOptions,
    ExportResult,
    GitCapabilities,
    GitExportScope,
    GcExportReport,
    LossItem,
    LossMatrix,
    VerifyReport,
    coerce_scope,
    is_hard_excluded,
    normalize_scope_path,
)

__all__ = [
    "DEFAULT_HARD_EXCLUDES",
    "Deadline",
    "EXCLUDE_POLICY_VERSION",
    "EXPORT_SCHEMA_VERSION",
    "ExportIndex",
    "ExportIndexRow",
    "ExportOptions",
    "ExportResult",
    "FsckResult",
    "GIT_ERROR_CODES",
    "GitCapabilities",
    "GitExportAdapter",
    "GitExportPort",
    "GitExportScope",
    "GitPlumbing",
    "GitResult",
    "GcExportReport",
    "LossItem",
    "LossMatrix",
    "PLUMBING_VERBS",
    "VerifyReport",
    "coerce_scope",
    "compute_export_id",
    "create_git_adapter",
    "gc_export_dirs",
    "init_isolated_repo",
    "is_hard_excluded",
    "meta_path",
    "normalize_scope_path",
    "parse_git_version",
    "probe_git_version",
]
