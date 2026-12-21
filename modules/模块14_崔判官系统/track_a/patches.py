"""Reverse deltas (before/after content) and guarded per-path rollback (06 §A.4.3)."""

from __future__ import annotations

import os
from typing import Any, Callable, Mapping, Sequence

from cui_contract import CuiError

from . import scope as scope_mod
from .cas import Cas
from .tree import diff_index
from .util import atomic_write_bytes, ensure_dir, md5_bytes, md5_file, now_iso

ScopeFn = Callable[[str], Any]


def build_delta(
    cas: Cas,
    worktree_id: str,
    from_root: str | None,
    to_root: str,
    from_index: Mapping[str, str],
    to_index: Mapping[str, str],
) -> tuple[dict[str, Any], str, list[tuple[str, str]]]:
    changes = diff_index(dict(from_index), dict(to_index))
    entries: list[dict[str, Any]] = []
    total = 0
    for path, op in changes:
        before_oid = from_index.get(path)
        after_oid = to_index.get(path)
        before_md5 = md5_bytes(cas.get_bytes(before_oid)) if before_oid else None
        after_md5 = md5_bytes(cas.get_bytes(after_oid)) if after_oid else None
        reverse_patch_oid = before_oid if before_oid else None
        if reverse_patch_oid:
            total += cas.size(reverse_patch_oid)
        entries.append(
            {
                "path": path,
                "op": op,
                "before_oid": before_oid,
                "after_oid": after_oid,
                "before_md5": before_md5,
                "after_md5": after_md5,
                "reverse_patch_oid": reverse_patch_oid,
            }
        )
    delta: dict[str, Any] = {
        "v": "cui.trackA/1.0.0",
        "worktree_id": worktree_id,
        "from_root": from_root,
        "to_root": to_root,
        "direction": "reverse",
        "paths": entries,
        "size_bytes": total,
        "created_ts": now_iso(),
    }
    oid = cas.put_json(delta)
    delta_id = f"sha256:{oid}"
    stored = dict(delta)
    stored["delta_id"] = delta_id
    return stored, delta_id, changes


def load_delta(cas: Cas, delta_id: str) -> dict[str, Any]:
    if not delta_id.startswith("sha256:"):
        raise CuiError("CUI-E-100", "delta_id must be sha256:<hex>", field="delta_id")
    oid = delta_id.split(":", 1)[1]
    delta = cas.get_json(oid)
    delta["delta_id"] = delta_id
    return delta


def _entry_map(delta: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for entry in delta.get("paths", []):
        out[str(entry["path"])] = dict(entry)
    return out


def rollback(
    cas: Cas,
    worktree: str,
    delta: Mapping[str, Any],
    paths: Sequence[str],
    expected_post_md5: Sequence[str | None],
    scope_fn: ScopeFn | None = None,
) -> dict[str, Any]:
    """Apply the reverse delta per path with guards; conflicts never block others."""
    entries = _entry_map(delta)
    applied: list[str] = []
    conflict: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for index, raw_path in enumerate(paths):
        raw_rel = str(raw_path).replace("\\", "/")
        if scope_mod.is_protected(raw_rel):
            conflict.append({"path": raw_rel, "reason": "protected_path", "code": "CUI-E-404"})
            continue
        decision = scope_mod.scope_filter(raw_path, worktree) if scope_fn is None else scope_fn(raw_path)
        if not decision.in_scope:
            skipped.append({"path": raw_path, "reason": decision.reason, "code": decision.code})
            continue
        rel = decision.normalized or str(raw_path)
        if scope_mod.is_protected(rel):
            conflict.append({"path": rel, "reason": "protected_path", "code": "CUI-E-404"})
            continue

        expected = expected_post_md5[index] if index < len(expected_post_md5) else None
        if expected is None:
            conflict.append({"path": rel, "reason": "missing_expected_post"})
            continue
        entry = entries.get(rel)
        if entry is None:
            conflict.append({"path": rel, "reason": "no_delta"})
            continue

        abs_path = os.path.join(worktree, rel)
        current = md5_file(abs_path) if os.path.isfile(abs_path) else None
        before = entry.get("before_md5")
        post = entry.get("after_md5")

        if current == expected:
            if entry["op"] == "add":
                try:
                    os.remove(abs_path)
                except FileNotFoundError:
                    pass
                if os.path.exists(abs_path):
                    conflict.append({"path": rel, "reason": "reverse_delete_failed"})
                    continue
                applied.append(rel)
                continue
            before_oid = entry.get("before_oid")
            if not before_oid:
                conflict.append({"path": rel, "reason": "missing_before_blob"})
                continue
            ensure_dir(os.path.dirname(abs_path))
            atomic_write_bytes(abs_path, cas.get_bytes(before_oid))
            if md5_file(abs_path) != before:
                conflict.append({"path": rel, "reason": "verify_failed"})
                continue
            applied.append(rel)
        elif before is not None and current == before:
            skipped.append({"path": rel, "reason": "already_rolled_back"})
        else:
            conflict.append(
                {
                    "path": rel,
                    "reason": "guard_mismatch",
                    "current": current,
                    "expected_post": expected,
                    "expected_pre": before,
                    "recorded_post": post,
                }
            )

    coverage = "partial" if conflict else "complete"
    return {
        "applied": applied,
        "conflict": conflict,
        "skipped": skipped,
        "coverage": coverage,
    }
