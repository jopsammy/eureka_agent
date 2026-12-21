"""Content-addressed tree manifests used as checkpoint roots (06 §A.3/A.4)."""

from __future__ import annotations

from typing import Any

from .cas import Cas


def manifest_oid(cas: Cas, index: dict[str, str]) -> str:
    """Persist a ``path -> content_oid`` map and return its 64-hex root OID."""
    return cas.put_json(index)


def load_index(cas: Cas, root: str) -> dict[str, str]:
    data = cas.get_json(root)
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


def diff_index(old: dict[str, str], new: dict[str, str]) -> list[tuple[str, str]]:
    """Return ``[(path, op)]`` with op in ``add|modify|delete`` (sorted by path)."""
    changes: list[tuple[str, str]] = []
    for path in sorted(set(old) | set(new)):
        before = old.get(path)
        after = new.get(path)
        if before is None and after is not None:
            changes.append((path, "add"))
        elif before is not None and after is None:
            changes.append((path, "delete"))
        elif before is not None and after is not None and before != after:
            changes.append((path, "modify"))
    return changes


def snapshot_index(cas: Cas, root: str | None) -> dict[str, str]:
    if not root:
        return {}
    return load_index(cas, root)
