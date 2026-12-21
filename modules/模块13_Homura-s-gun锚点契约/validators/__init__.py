"""H-02 anchor_validate package (f37/homura-s-gun W2).

Exports the stable entry points used by H-03b / Homura / GN-004:

    from validators.anchor_validate import build_context, validate_paths

`validate_paths` is pure local, deterministic and bounded by a hard deadline.
"""

from .anchor_validate import (  # noqa: F401
    AnchorValidateError,
    Deadline,
    UsageError,
    build_context,
    is_archive_path,
    is_archived_legacy_doc,
    validate_paths,
)

__all__ = [
    "AnchorValidateError",
    "Deadline",
    "UsageError",
    "build_context",
    "is_archive_path",
    "is_archived_legacy_doc",
    "validate_paths",
]
