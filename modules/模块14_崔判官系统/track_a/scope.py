"""Track A scope exclusion and path safety.

Implements the frozen exclusion set (06 §A.4.6) and the path-safety rules
(06 §1.6 / §A.8.4): traversal, absolute escape, symlink/junction, UNC, ADS,
case collision, plus the protected-path rejection (CUI-E-404).
"""

from __future__ import annotations

import os
import re
import stat
from dataclasses import dataclass

from cui_contract import CuiError, PROTECTED_PREFIXES, is_protected_path

EXCLUDES = frozenset(
    {
        "node_modules",
        "opencode",
        "cherry-studio-v1.9",
        "vscode",
        "dist",
        "build",
        "out",
        "coverage",
        ".git",
        ".tmp",
        ".cache",
        "target",
    }
)

_DRIVE_RE = re.compile(r"^[A-Za-z]:")


@dataclass(frozen=True)
class ScopeDecision:
    in_scope: bool
    reason: str
    normalized: str | None = None
    code: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "in_scope": self.in_scope,
            "reason": self.reason,
            "normalized": self.normalized,
            "code": self.code,
        }


def _reject(reason: str, code: str | None) -> ScopeDecision:
    return ScopeDecision(False, reason, None, code)


def _looks_unc(path: str) -> bool:
    return path.startswith("//") or path.startswith("\\\\")


def _looks_ads(path: str) -> bool:
    body = path[2:] if _DRIVE_RE.match(path) and len(path) > 1 else path
    if _DRIVE_RE.match(path) and (len(path) == 2 or path[2] in ("/", "\\")):
        body = path[2:]
    return ":" in body


def _lexical_relative(path: str) -> tuple[str | None, str | None]:
    parts: list[str] = []
    for seg in path.replace("\\", "/").split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if not parts:
                return None, "path_traversal"
            parts.pop()
        else:
            parts.append(seg)
    return "/".join(parts), None


def normalize_rel(path: str, worktree: str | None = None) -> tuple[str | None, str | None]:
    """Return ``(relative_path, None)`` or ``(None, reason)``."""
    raw = str(path)
    if not raw:
        return None, "empty_path"
    if _looks_unc(raw):
        return None, "unc"
    if _looks_ads(raw):
        return None, "ads"

    if worktree:
        worktree_abs = os.path.abspath(worktree)
        if os.path.isabs(raw) or _DRIVE_RE.match(raw):
            abs_path = os.path.abspath(raw)
        else:
            rel_lex, lex_problem = _lexical_relative(raw)
            if lex_problem:
                return None, "path_traversal"
            abs_path = os.path.abspath(os.path.join(worktree_abs, rel_lex or ""))
        norm_wt = os.path.normcase(worktree_abs)
        norm_abs = os.path.normcase(abs_path)
        if norm_abs == norm_wt:
            rel = "."
        elif not norm_abs.startswith(norm_wt + os.sep):
            return None, "path_outside_worktree"
        else:
            rel = os.path.relpath(abs_path, worktree_abs).replace("\\", "/")
        if rel.startswith("../") or rel == "..":
            return None, "path_traversal"
        return rel, None

    rel, problem = _lexical_relative(raw)
    if problem:
        return None, problem
    return rel, None


def _is_reparse_point(path: str) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & 0x400)


def is_symlink_or_junction(worktree: str, rel: str) -> bool:
    """Walk existing components and reject any symlink / junction / reparse point."""
    if rel in ("", "."):
        return False
    current = os.path.abspath(worktree)
    for seg in rel.split("/"):
        current = os.path.join(current, seg)
        if not os.path.lexists(current):
            return False
        if _is_reparse_point(current):
            return True
    return False


def case_collision(worktree: str, rel: str) -> bool:
    """Detect two distinct directory entries that collide after casefold."""
    parent_rel, _, name = rel.rpartition("/")
    parent_abs = os.path.join(worktree, parent_rel) if parent_rel else worktree
    try:
        names = os.listdir(parent_abs)
    except OSError:
        return False
    folded = name.casefold()
    matches = [n for n in names if n.casefold() == folded]
    if len(matches) <= 1:
        return False
    distinct = {os.path.normcase(os.path.realpath(os.path.join(parent_abs, n))) for n in matches}
    return len(distinct) > 1


def is_protected(rel: str) -> bool:
    """Protected paths are rejected for write and rollback (CUI-E-404)."""
    candidate = rel.replace("\\", "/")
    while candidate.startswith("./"):
        candidate = candidate[2:]
    return is_protected_path(candidate)


def scope_filter(
    path: str,
    worktree: str | None = None,
    exclusions: frozenset[str] | set[str] | None = None,
) -> ScopeDecision:
    """Classify a path as in/out of the Track A write set."""
    excludes = EXCLUDES if exclusions is None else frozenset(exclusions)
    rel, problem = normalize_rel(path, worktree)
    if problem == "unc":
        return _reject("unc", "CUI-E-104")
    if problem == "ads":
        return _reject("ads", "CUI-E-105")
    if problem == "path_outside_worktree":
        return _reject("path_outside_worktree", "CUI-E-101")
    if problem == "path_traversal":
        return _reject("path_traversal", "CUI-E-102")
    if problem in ("empty_path",):
        return _reject(problem, "CUI-E-100")
    if rel is None or rel == "":
        return _reject("empty_path", "CUI-E-100")
    if rel == ".":
        return _reject("worktree_root", "CUI-E-100")

    for seg in rel.split("/"):
        if seg in excludes:
            return _reject(f"excluded:{seg}", None)

    if worktree and is_symlink_or_junction(worktree, rel):
        return _reject("symlink_or_junction", "CUI-E-103")
    if worktree and case_collision(worktree, rel):
        return _reject("case_collision", "CUI-E-106")

    return ScopeDecision(True, "ok", rel, None)


def assert_in_scope(path: str, worktree: str | None = None) -> str:
    decision = scope_filter(path, worktree)
    if not decision.in_scope:
        raise CuiError(decision.code or "CUI-E-403", decision.reason, field="path")
    assert decision.normalized is not None
    return decision.normalized


def assert_protected_rejected(rel: str) -> None:
    if is_protected(rel):
        raise CuiError("CUI-E-404", "protected_path", field="path")


def protected_prefixes() -> tuple[str, ...]:
    return tuple(PROTECTED_PREFIXES)
