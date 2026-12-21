"""H-09 · Pull signal: ``anchor_view(kind, scope, depth)``.

* ``kind`` in ``{constellation, task, evidence, time, responsibility}``
* ``depth`` in ``{0, 1, 2}`` (0 summary / 1 expanded / 2 detail)
* input is the **active leaf set** (H-08 ``select_leaves``; P2-7) and/or a
  pre-built H-08 constellation; the anchor root is only ever passed through
  from H-07a ``MerkleDAG`` (P2-6) - this layer never hashes or re-roots.
* every projected node carries ``claim`` / ``evidence`` / ``root`` proof refs
  and a field legend, so no semantic guessing is required.

Illegal kind/depth, an inconsistent supplied constellation or a missing root
fail closed with a precise ``SignalError``.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

try:  # package / flat import
    from ..core import fold as fold_mod
    from ..views.common import (
        FIELD_LEGEND,
        SignalError,
        normalize_budget,
        normalize_depth,
        normalize_kind,
        scope_filter,
    )
    from ..views.model import ViewGraph
    from ..views.registry import build_view
except ImportError:  # pragma: no cover
    from core import fold as fold_mod  # type: ignore
    from views.common import (  # type: ignore
        FIELD_LEGEND,
        SignalError,
        normalize_budget,
        normalize_depth,
        normalize_kind,
        scope_filter,
    )
    from views.model import ViewGraph  # type: ignore
    from views.registry import build_view  # type: ignore


def anchor_view(
    kind: str,
    scope: str | None,
    depth: int,
    *,
    leaves: Iterable[Any],
    constellation: Any | None = None,
    budget: int = 10,
    registry: str | Path | None = None,
    hot_keys: Iterable[str] = (),
    expired_claims: Iterable[str] = (),
    rollback_epochs: Sequence[Any] = (),
) -> ViewGraph:
    kind_key = normalize_kind(kind)
    depth_key = normalize_depth(depth)
    budget_key = normalize_budget(budget)
    if leaves is None or isinstance(leaves, (str, bytes)):
        raise SignalError("leaves must be an iterable of AnchorLeaf")
    selection = fold_mod.select_leaves(leaves)
    order = fold_mod.scope_order(registry)
    filtered, scope_known = scope_filter(selection.leaves, scope, order)
    if constellation is None:
        constellation = fold_mod.fold_constellation(
            filtered, registry=registry, include_root=True
        )
    else:
        if int(getattr(constellation, "leaf_count", -1)) != len(filtered):
            raise SignalError(
                "supplied constellation does not match the filtered active leaf set "
                f"(constellation={getattr(constellation, 'leaf_count', None)}, "
                f"filtered={len(filtered)})"
            )
        if not getattr(constellation, "root", None):
            raise SignalError("supplied constellation has no H-07a anchor root")
    return build_view(
        kind_key,
        filtered,
        constellation,
        scope=scope,
        scope_known=scope_known,
        depth=depth_key,
        budget=budget_key,
        hot_keys=frozenset(hot_keys),
        expired_claims=frozenset(expired_claims),
        rollback_epochs=tuple(rollback_epochs),
        order=order,
    )


def anchor_view_json(kind: str, scope: str | None, depth: int, **kwargs: Any) -> dict[str, Any]:
    return anchor_view(kind, scope, depth, **kwargs).to_dict()


def render_view(graph: ViewGraph) -> tuple[str, ...]:
    return graph.render_lines()


LEGEND = dict(FIELD_LEGEND)


__all__ = ["anchor_view", "anchor_view_json", "render_view", "LEGEND"]
