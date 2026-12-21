# -*- coding: utf-8 -*-
"""URSL 能力映射（12 能力 → kind/scope/mode/幂等类/可逆性）。

唯一真相
    - 能力集合与幂等分类来自 f28 ``capability_keys`` / ``capability_semantics``；
      本模块**不复制**第二套能力清单，只做 URSL 侧投影。
    - 12 能力 → 撤销动作 kind/scope 的映射以 ``spec.md §4.1`` 为准。

fail-closed
    ``validate_capability_matrix`` 逐项核对：
    ① 能力集合 12/12；② 幂等类与 f28 冻结矩阵一致；③ kind/scope/mode/可逆性
    与 URSL 冻结表一致。任一不一致 → ``CapabilityMatrixMismatch``。
"""

from __future__ import annotations

from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from .. import capability_keys, capability_semantics
from .dto import MODES, SCOPE_KINDS, UNDO_KINDS, Coverage, Mode, ScopeKind, UndoKind


class CapabilityMatrixMismatch(ValueError):
    """能力映射与 f28 冻结矩阵 / URSL 冻结表不一致（fail-closed）。"""


@dataclass(frozen=True)
class CapabilityMapping:
    capability: str
    kind: str
    scope_kind: str
    ref_semantic: str
    default_mode: str
    idempotency: str
    reversibility: str
    default_leg: str

    def to_dict(self) -> dict[str, str]:
        return {
            "capability": self.capability,
            "kind": self.kind,
            "scope_kind": self.scope_kind,
            "ref_semantic": self.ref_semantic,
            "default_mode": self.default_mode,
            "idempotency": self.idempotency,
            "reversibility": self.reversibility,
            "default_leg": self.default_leg,
        }


_EXPECTED_IDEMPOTENCY: Mapping[str, str] = MappingProxyType(
    {
        "revert": "convergent",
        "unrevert": "natural",
        "compact": "replay",
        "fork": "creative",
        "title.update": "natural",
        "session.delete": "terminal",
        "message.delete": "terminal",
        "part.delete": "terminal",
        "part.update": "natural",
        "regenerate": "creative",
        "branch": "creative",
        "export": "local",
    }
)

_FROZEN_ROWS: Tuple[Tuple[str, str, str, str, str, str, str], ...] = (
    ("revert", "redo", "action", "previous_revert_receipt_id", "branch", "reversible", "session"),
    ("unrevert", "action", "action", "revert_capability_instance_or_message_set", "in_place", "reversible", "session"),
    ("compact", "action", "action", "compact_action_id", "in_place", "reversible", "session"),
    ("fork", "action", "action", "child_session_id", "branch", "reversible", "session"),
    ("title.update", "action", "action", "title_update_action_id", "in_place", "reversible", "session"),
    ("session.delete", "terminal", "action", "session_id", "in_place", "tombstone_required", "session"),
    ("message.delete", "terminal", "action", "message_id", "in_place", "tombstone_required", "session"),
    ("part.delete", "terminal", "action", "part_id", "in_place", "tombstone_required", "session"),
    ("part.update", "action", "action", "part_update_action_id", "in_place", "reversible", "session"),
    ("regenerate", "action", "action", "regenerate_action_id", "branch", "reversible", "session"),
    ("branch", "action", "action", "branch_id", "branch", "reversible", "session"),
    ("export", "action", "action", "export:<abs_path>", "in_place", "local_reversible", "artifact"),
)

_FROZEN_BY_CAPABILITY: Mapping[str, Tuple[str, str, str, str, str, str, str]] = MappingProxyType(
    {row[0]: row for row in _FROZEN_ROWS}
)

REVERSIBILITY_KINDS: Tuple[str, ...] = ("reversible", "tombstone_required", "local_reversible")


def _build_default_matrix() -> Mapping[str, CapabilityMapping]:
    table: dict[str, CapabilityMapping] = {}
    for cap in capability_keys.CAPABILITIES:
        frozen = _FROZEN_BY_CAPABILITY[cap]
        table[cap] = CapabilityMapping(
            capability=frozen[0],
            kind=frozen[1],
            scope_kind=frozen[2],
            ref_semantic=frozen[3],
            default_mode=frozen[4],
            idempotency=_EXPECTED_IDEMPOTENCY[cap],
            reversibility=frozen[5],
            default_leg=frozen[6],
        )
    return MappingProxyType(table)


CAPABILITY_MATRIX: Mapping[str, CapabilityMapping] = _build_default_matrix()


def build_capability_matrix() -> Mapping[str, CapabilityMapping]:
    """返回 URSL 能力映射（只读投影，不携带第二套能力名）。"""
    return CAPABILITY_MATRIX


def _coerce_entry(capability: str, value: Any) -> CapabilityMapping:
    if isinstance(value, CapabilityMapping):
        return value
    if isinstance(value, str):
        frozen = _FROZEN_BY_CAPABILITY.get(capability)
        if frozen is None:
            raise CapabilityMatrixMismatch(f"未知能力 {capability!r}")
        return CapabilityMapping(
            capability=capability,
            kind=frozen[1],
            scope_kind=frozen[2],
            ref_semantic=frozen[3],
            default_mode=frozen[4],
            idempotency=value,
            reversibility=frozen[5],
            default_leg=frozen[6],
        )
    value = value if isinstance(value, MappingABC) else {}
    frozen = _FROZEN_BY_CAPABILITY.get(capability)
    if frozen is None:
        raise CapabilityMatrixMismatch(f"未知能力 {capability!r}")
    return CapabilityMapping(
        capability=str(value.get("capability", capability)),
        kind=str(value.get("kind", frozen[1])),
        scope_kind=str(value.get("scope_kind", frozen[2])),
        ref_semantic=str(value.get("ref_semantic", frozen[3])),
        default_mode=str(value.get("default_mode", frozen[4])),
        idempotency=str(value.get("idempotency", _EXPECTED_IDEMPOTENCY[capability])),
        reversibility=str(value.get("reversibility", frozen[5])),
        default_leg=str(value.get("default_leg", frozen[6])),
    )


def normalize_matrix(matrix: Optional[Mapping[str, Any]] = None) -> Mapping[str, CapabilityMapping]:
    if matrix is None:
        return CAPABILITY_MATRIX
    if not isinstance(matrix, MappingABC):
        raise CapabilityMatrixMismatch("capability_matrix 必须是 Mapping")
    return MappingProxyType(
        {str(cap): _coerce_entry(str(cap), entry) for cap, entry in matrix.items()}
    )


def validate_capability_matrix(matrix: Optional[Mapping[str, Any]] = None) -> None:
    """逐项核对 f28 冻结矩阵与 URSL 冻结表；不一致即 raise。"""
    table = normalize_matrix(matrix)
    expected_caps = set(capability_keys.CAPABILITIES)
    actual_caps = set(table)
    if actual_caps != expected_caps:
        raise CapabilityMatrixMismatch(
            f"能力集合不一致：缺失={sorted(expected_caps - actual_caps)} "
            f"多余={sorted(actual_caps - expected_caps)}"
        )

    for cap in capability_keys.CAPABILITIES:
        row = table[cap]
        frozen = _FROZEN_BY_CAPABILITY[cap]
        if row.capability != cap:
            raise CapabilityMatrixMismatch(f"{cap}: capability 字段漂移 {row.capability!r}")
        if row.idempotency != _EXPECTED_IDEMPOTENCY[cap]:
            raise CapabilityMatrixMismatch(
                f"{cap}: 幂等类 {row.idempotency!r} != 冻结值 {_EXPECTED_IDEMPOTENCY[cap]!r}"
            )
        f28_row = capability_semantics.semantics_for(cap)
        if row.idempotency != f28_row.idempotency:
            raise CapabilityMatrixMismatch(
                f"{cap}: 幂等类 {row.idempotency!r} 与 f28 冻结矩阵 "
                f"{f28_row.idempotency!r} 不一致"
            )
        if (row.kind, row.scope_kind, row.ref_semantic, row.default_mode) != (
            frozen[1],
            frozen[2],
            frozen[3],
            frozen[4],
        ):
            raise CapabilityMatrixMismatch(
                f"{cap}: kind/scope/mode 映射漂移 "
                f"({row.kind},{row.scope_kind},{row.ref_semantic},{row.default_mode})"
            )
        if row.reversibility != frozen[5]:
            raise CapabilityMatrixMismatch(
                f"{cap}: 可逆性 {row.reversibility!r} != 冻结值 {frozen[5]!r}"
            )
        if row.default_leg != frozen[6]:
            raise CapabilityMatrixMismatch(
                f"{cap}: 默认腿 {row.default_leg!r} != 冻结值 {frozen[6]!r}"
            )
        if row.kind not in UNDO_KINDS:
            raise CapabilityMatrixMismatch(f"{cap}: 非法 kind {row.kind!r}")
        if row.scope_kind not in SCOPE_KINDS:
            raise CapabilityMatrixMismatch(f"{cap}: 非法 scope_kind {row.scope_kind!r}")
        if row.default_mode not in MODES:
            raise CapabilityMatrixMismatch(f"{cap}: 非法 default_mode {row.default_mode!r}")
        if row.reversibility not in REVERSIBILITY_KINDS:
            raise CapabilityMatrixMismatch(f"{cap}: 非法 reversibility {row.reversibility!r}")


def mapping_for(capability: str) -> CapabilityMapping:
    cap = capability_keys.normalize_capability(capability)
    return CAPABILITY_MATRIX[cap]


def idempotency_class(capability: str) -> str:
    return mapping_for(capability).idempotency


def kind_for(capability: str) -> str:
    return mapping_for(capability).kind


def scope_kind_for(capability: str) -> str:
    return mapping_for(capability).scope_kind


def default_mode_for(capability: str) -> str:
    return mapping_for(capability).default_mode


def reversibility_for(capability: str) -> str:
    return mapping_for(capability).reversibility


def default_leg_for(capability: str) -> str:
    return mapping_for(capability).default_leg


def effective_mode(kind: str, capability: Optional[str] = None) -> str:
    """kind → 默认 mode；只有 creative 能力（fork/branch/regenerate）提升为 branch。"""
    if kind in (UndoKind.COGNITIVE.value, UndoKind.REDO.value):
        return Mode.BRANCH.value
    if capability is not None and capability in capability_keys.CREATIVE_CAPABILITIES:
        return Mode.BRANCH.value
    return Mode.IN_PLACE.value


def classify_change(change: Any, matrix: Optional[Mapping[str, Any]] = None) -> CapabilityMapping:
    """返回变更所属能力的映射；capability 未登记即 fail-closed。"""
    table = normalize_matrix(matrix)
    capability = getattr(change, "capability", None)
    if capability is None and isinstance(change, MappingABC):
        capability = change.get("capability")
    cap = capability_keys.normalize_capability(str(capability))
    return table[cap]


def coverage_of_reversibility(reversibility: str) -> str:
    if reversibility == "tombstone_required":
        return Coverage.UNDECIDABLE.value
    return Coverage.COMPLETE.value


validate_capability_matrix()
