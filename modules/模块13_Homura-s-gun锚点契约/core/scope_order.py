"""H-07a · Scope jurisdiction partial order (DAG / lattice, not a tree).

The hierarchy is read **read-only** from ``core/scopes.yaml`` (H-04 owner); this
module never writes the registry and never hard-codes the scope list.

Semantics (spec §4.5 "管辖" layer, §5.2 scope rules):

* ``is_within(child, parent)`` — reflexive-transitive ancestor check along
  ``parent`` / ``parents`` links, after alias resolution.
* ``join(l, r)`` — least upper bound (lowest common ancestor).  When the
  hierarchy is a DAG and no unique LUB exists, this fails closed instead of
  picking an arbitrary winner.
* ``meet(l, r)`` — greatest lower bound (deepest common descendant).  Absent
  or ambiguous GLB also fails closed.
* Unknown scopes fail closed (`UnknownScopeError`).

Aliases and normalisation follow the registry's ``scope_string_form`` rules:
trim, unify slashes, case-insensitive, strip repo root / trailing slash.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

try:  # package / flat import
    from .api import ScopeOrder as _ScopeOrderProtocol  # noqa: F401
except ImportError:  # pragma: no cover
    _ScopeOrderProtocol = object  # type: ignore

import yaml


DEFAULT_REGISTRY = Path(__file__).with_name("scopes.yaml")
_REPO_ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT_MARKERS = tuple(dict.fromkeys((
    _REPO_ROOT.as_posix().lower() + "/",
    str(_REPO_ROOT).lower() + "\\",
)))


class ScopeOrderError(ValueError):
    """Raised on invalid hierarchy or ambiguous lattice operations."""


class UnknownScopeError(ScopeOrderError):
    """Raised when a scope string is not resolvable through the registry."""


class ScopeRegistryError(ScopeOrderError):
    """Raised when the registry file itself is malformed (fail-closed)."""


def normalize_scope(raw: Any) -> str:
    if not isinstance(raw, str):
        raise UnknownScopeError(f"scope must be a string, got {type(raw).__name__}")
    text = raw.strip()
    if not text:
        raise UnknownScopeError("scope must be non-empty")
    text = text.replace("\\", "/")
    lowered = text.lower()
    for marker in REPO_ROOT_MARKERS:
        if lowered.startswith(marker):
            text = text[len(marker) :]
            break
    while "//" in text:
        text = text.replace("//", "/")
    text = text.strip("/")
    if not text:
        raise UnknownScopeError("scope must be non-empty")
    return text.lower()


class ScopeOrder:
    """Implementation of `core.api.ScopeOrder` (structural protocol)."""

    def __init__(
        self,
        records: Iterable[Mapping[str, Any]],
        *,
        source: str | None = None,
    ) -> None:
        self._source = source or "<inline>"
        self._parents: dict[str, frozenset[str]] = {}
        self._aliases: dict[str, str] = {}
        self._canonical: dict[str, Mapping[str, Any]] = {}
        self._names: set[str] = set()
        self._build(records)

    # -- construction ----------------------------------------------------
    @classmethod
    def from_registry(cls, path: str | Path | None = None) -> "ScopeOrder":
        registry = Path(path) if path is not None else DEFAULT_REGISTRY
        try:
            raw = yaml.safe_load(registry.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise ScopeRegistryError(f"cannot load scope registry {registry}: {exc}") from exc
        if not isinstance(raw, Mapping):
            raise ScopeRegistryError("scope registry root must be a mapping")
        entries = raw.get("scopes")
        if not isinstance(entries, list) or not entries:
            raise ScopeRegistryError("scope registry must declare a non-empty scopes[]")
        return cls(entries, source=str(registry))

    @classmethod
    def empty(cls) -> "ScopeOrder":
        return cls([])

    def _build(self, records: Iterable[Mapping[str, Any]]) -> None:
        entries: list[Mapping[str, Any]] = []
        for record in records:
            if not isinstance(record, Mapping):
                raise ScopeRegistryError("each scope record must be a mapping")
            name = record.get("scope")
            if not isinstance(name, str) or not name.strip():
                raise ScopeRegistryError("every scope record needs a non-empty 'scope'")
            canonical = normalize_scope(name)
            if canonical in self._canonical:
                raise ScopeRegistryError(f"duplicate scope declaration: {canonical}")
            self._canonical[canonical] = record
            self._names.add(canonical)
            entries.append(record)
        for record in entries:
            canonical = normalize_scope(record["scope"])
            aliases = record.get("aliases") or []
            if not isinstance(aliases, list):
                raise ScopeRegistryError(f"aliases for {canonical} must be a list")
            for alias in aliases:
                key = normalize_scope(alias)
                if key in self._aliases and self._aliases[key] != canonical:
                    raise ScopeRegistryError(f"ambiguous alias '{alias}'")
                if key in self._canonical and key != canonical:
                    raise ScopeRegistryError(f"alias '{alias}' shadows a real scope")
                self._aliases[key] = canonical
        for record in entries:
            canonical = normalize_scope(record["scope"])
            parents: list[str] = []
            single = record.get("parent")
            if single is not None:
                parents.append(single)
            many = record.get("parents")
            if many is not None:
                if not isinstance(many, list):
                    raise ScopeRegistryError(f"parents for {canonical} must be a list")
                parents.extend(many)
            resolved = frozenset(self._resolve_strict(item) for item in parents)
            missing = resolved - self._names
            if missing:
                raise ScopeRegistryError(
                    f"scope {canonical} references undeclared parent(s): {sorted(missing)}"
                )
            self._parents[canonical] = resolved

    # -- resolution ------------------------------------------------------
    def _resolve_strict(self, raw: Any) -> str:
        key = normalize_scope(raw)
        if key in self._canonical:
            return key
        if key in self._aliases:
            return self._aliases[key]
        raise UnknownScopeError(f"unknown scope '{raw}' (registry {self._source})")

    def resolve(self, scope: str) -> str:
        """Canonical form of a registered scope (raises when unknown)."""
        return self._resolve_strict(scope)

    def known(self, scope: str) -> bool:
        try:
            self._resolve_strict(scope)
        except UnknownScopeError:
            return False
        return True

    def scopes(self) -> tuple[str, ...]:
        return tuple(sorted(self._names))

    def ancestors(self, scope: str) -> frozenset[str]:
        """Reflexive-transitive ancestor set, cycle-safe (fail-closed)."""
        start = self._resolve_strict(scope)
        seen: set[str] = {start}
        frontier = [start]
        while frontier:
            node = frontier.pop()
            for parent in self._parents.get(node, frozenset()):
                if parent in seen:
                    continue
                seen.add(parent)
                frontier.append(parent)
        if len(seen) > len(self._names) + 1:  # pragma: no cover - defensive
            raise ScopeOrderError("scope hierarchy exceeds registry size (cycle?)")
        return frozenset(seen)

    def is_within(self, child: str, parent: str) -> bool:
        child_key = self._resolve_strict(child)
        parent_key = self._resolve_strict(parent)
        return parent_key in self.ancestors(child_key)

    # -- lattice ---------------------------------------------------------
    def _common_ancestors(self, left: str, right: str) -> frozenset[str]:
        return self.ancestors(left) & self.ancestors(right)

    def join(self, left: str, right: str) -> str:
        left_key = self._resolve_strict(left)
        right_key = self._resolve_strict(right)
        common = self._common_ancestors(left_key, right_key)
        if not common:
            raise ScopeOrderError(f"no join exists for {left_key} and {right_key}")
        minimal = {
            candidate
            for candidate in common
            if not any(
                other != candidate and self.is_within(other, candidate)
                for other in common
            )
        }
        if len(minimal) != 1:
            raise ScopeOrderError(
                f"join is not unique for {left_key} and {right_key}: {sorted(minimal)}"
            )
        return next(iter(minimal))

    def meet(self, left: str, right: str) -> str:
        left_key = self._resolve_strict(left)
        right_key = self._resolve_strict(right)
        candidates = {
            candidate
            for candidate in self._names
            if self.is_within(candidate, left_key) and self.is_within(candidate, right_key)
        }
        if not candidates:
            raise ScopeOrderError(f"no meet exists for {left_key} and {right_key}")
        maximal = {
            candidate
            for candidate in candidates
            if not any(
                other != candidate and self.is_within(candidate, other)
                for other in candidates
            )
        }
        if len(maximal) != 1:
            raise ScopeOrderError(
                f"meet is not unique for {left_key} and {right_key}: {sorted(maximal)}"
            )
        return next(iter(maximal))


__all__ = [
    "DEFAULT_REGISTRY",
    "ScopeOrder",
    "ScopeOrderError",
    "UnknownScopeError",
    "ScopeRegistryError",
    "normalize_scope",
]
