# -*- coding: utf-8 -*-
"""URSL 残留账本（纯逻辑；append-only；无 IO）。

两类残留
    - ``OUT_OF_SCOPE``：原理上不可覆盖，不阻断、不承诺、不伪装；
    - ``IN_SCOPE_UNRESOLVED``：承诺面内未完成，驱动 ``partial``。
    ``AUDIT`` 是设计性保留，只能是 ``OUT_OF_SCOPE``，不得算作失败。

纪律
    账本只追加：``append`` / ``extend`` 返回新账本，原账本不变；无删除/覆盖 API。
"""

from __future__ import annotations

from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Tuple

from .dto import Disposition, Residual, ResidualKind


class ResidueError(ValueError):
    """账本输入矛盾（分列混用 / 非法残留）。"""


def classify_irreversible(change: Any) -> Residual:
    """把不可逆变更编译为 ``OUT_OF_SCOPE`` 残留。"""
    if isinstance(change, MappingABC):
        kind = change.get("residual_kind", change.get("kind", ResidualKind.EXT.value))
        ref = change.get("object_ref") or change.get("path") or change.get("object")
        description = change.get("description", "")
        compensable = bool(change.get("compensable", False))
        compensation = change.get("proposed_compensation")
    else:
        kind = getattr(change, "residual_kind", ResidualKind.EXT.value)
        ref = getattr(change, "object_ref", None)
        description = getattr(change, "description", "")
        compensable = bool(getattr(change, "compensable", False))
        compensation = getattr(change, "proposed_compensation", None)
    if not ref:
        raise ResidueError("不可逆变更缺少 object_ref")
    return Residual(
        kind=kind,
        disposition=Disposition.OUT_OF_SCOPE.value,
        ref=str(ref),
        description=str(description).strip() or f"{kind} 副作用原理上不可覆盖：{ref}",
        compensable=compensable,
        proposed_compensation=compensation,
    )


def unresolved_residual(
    ref: str,
    description: str,
    *,
    kind: str = ResidualKind.EXT.value,
    compensable: bool = False,
    proposed_compensation: Mapping[str, Any] | None = None,
) -> Residual:
    """构造 ``IN_SCOPE_UNRESOLVED`` 残留（承诺面内未完成）。"""
    if kind == ResidualKind.AUDIT.value:
        raise ResidueError("AUDIT 只能是 OUT_OF_SCOPE，不得作为 IN_SCOPE_UNRESOLVED")
    return Residual(
        kind=kind,
        disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
        ref=ref,
        description=description,
        compensable=compensable,
        proposed_compensation=proposed_compensation,
    )


@dataclass(frozen=True)
class ResidueLedger:
    entries: Tuple[Residual, ...] = ()

    def __post_init__(self) -> None:
        for residual in self.entries:
            if not isinstance(residual, Residual):
                raise ResidueError("entries 只能包含 Residual")
            if residual.kind == ResidualKind.AUDIT.value and residual.disposition != Disposition.OUT_OF_SCOPE.value:
                raise ResidueError("AUDIT 只能 disposition=OUT_OF_SCOPE")

    def append(self, *residuals: Residual) -> "ResidueLedger":
        return ResidueLedger(entries=self.entries + tuple(residuals))

    def extend(self, residuals: Iterable[Residual]) -> "ResidueLedger":
        return ResidueLedger(entries=self.entries + tuple(residuals))

    def out_of_scope(self) -> Tuple[Residual, ...]:
        return tuple(
            r for r in self.entries if r.disposition == Disposition.OUT_OF_SCOPE.value
        )

    def in_scope_unresolved(self) -> Tuple[Residual, ...]:
        return tuple(
            r
            for r in self.entries
            if r.disposition == Disposition.IN_SCOPE_UNRESOLVED.value
        )

    def by_kind(self, kind: str) -> Tuple[Residual, ...]:
        return tuple(r for r in self.entries if r.kind == kind)

    def counts(self) -> Mapping[str, int]:
        return {
            "total": len(self.entries),
            "out_of_scope": len(self.out_of_scope()),
            "in_scope_unresolved": len(self.in_scope_unresolved()),
            **{
                kind: len(self.by_kind(kind))
                for kind in (k.value for k in ResidualKind)
            },
        }

    def snapshot(self) -> Tuple[Residual, ...]:
        return self.entries

    def __len__(self) -> int:
        return len(self.entries)

    def receipt_fields(self) -> Mapping[str, Tuple[Residual, ...]]:
        """receipt 双字段：``residuals`` 与 ``out_of_scope`` 永不混用。"""
        return {
            "residuals": self.in_scope_unresolved(),
            "out_of_scope": self.out_of_scope(),
        }


def empty_ledger() -> ResidueLedger:
    return ResidueLedger()
