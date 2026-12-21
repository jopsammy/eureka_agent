"""H-09 · Signal service facade (fold + push + pull + permissions).

Keeps the H-08 incremental folder as the single fold state; boundary pushes and
pulls are projections over it.  This is a library facade only - it is not wired
into the product runtime and writes nothing to disk.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

try:  # package / flat import
    from ..core import fold as fold_mod
    from ..core import fold_epoch as fold_epoch_mod
    from .common import SignalError
    from .permissions import SignalPermissions
    from .pull import anchor_view
    from .push import DEFAULT_PUSH_BUDGET, PushCard, PushLog, push
except ImportError:  # pragma: no cover
    from core import fold as fold_mod  # type: ignore
    from core import fold_epoch as fold_epoch_mod  # type: ignore
    from signal_api.common import SignalError  # type: ignore
    from signal_api.permissions import SignalPermissions  # type: ignore
    from signal_api.pull import anchor_view  # type: ignore
    from signal_api.push import DEFAULT_PUSH_BUDGET, PushCard, PushLog, push  # type: ignore


class SignalService:
    """Boundary-scoped signal facade (in-memory; no product runtime wiring)."""

    def __init__(
        self,
        *,
        budget: int = DEFAULT_PUSH_BUDGET,
        include_root: bool = True,
        registry: str | Path | None = None,
        permissions: SignalPermissions | None = None,
        folder: Any | None = None,
    ) -> None:
        self.budget = budget
        self.registry = registry
        self.folder = (
            folder
            if folder is not None
            else fold_epoch_mod.ConstellationFolder(
                budget=budget, include_root=include_root, registry=registry
            )
        )
        self.push_log = PushLog()
        self.permissions = permissions

    # -- fold lifecycle --------------------------------------------------
    def update(self, leaves: Iterable[Any], *, seq: int | None = None) -> Any:
        return self.folder.update(leaves, seq=seq)

    def ack(self) -> dict[str, Any]:
        return self.folder.ack()

    def stats(self) -> Any:
        return self.folder.stats()

    def snapshot(self) -> Any:
        return self.folder.snapshot()

    # -- push ------------------------------------------------------------
    def push_boundary(
        self,
        boundary: str,
        leaves: Iterable[Any] | None = None,
        *,
        seq: int | None = None,
        at: str | None = None,
        budget: int | None = None,
    ) -> PushCard:
        if leaves is not None:
            card = self.folder.update(leaves, seq=seq)
        else:
            card = fold_mod.build_card(
                self.folder.snapshot(),
                self.folder.delta_since_ack(),
                budget=self.budget if budget is None else budget,
            )
        return push(
            boundary,
            constellation=self.folder.snapshot(),
            card=card,
            budget=self.budget if budget is None else budget,
            at=at,
            log=self.push_log,
        )

    # -- pull ------------------------------------------------------------
    def pull(
        self,
        kind: str,
        scope: str | None,
        depth: int,
        *,
        leaves: Iterable[Any] | None = None,
        budget: int = 10,
        **kwargs: Any,
    ) -> Any:
        active = leaves if leaves is not None else self.folder.snapshot().leaves
        return anchor_view(
            kind,
            scope,
            depth,
            leaves=active,
            budget=budget,
            registry=self.registry,
            **kwargs,
        )

    # -- permissions -----------------------------------------------------
    def check(
        self,
        actor: str,
        capability: str,
        scope: str,
        evidence_refs: Iterable[str] | None = None,
        at: str | None = None,
    ) -> bool:
        if self.permissions is None:
            raise SignalError("permissions not configured on this SignalService")
        return self.permissions.check(actor, capability, scope, evidence_refs, at)

    def quorum_ok_for(
        self,
        tokens: Any,
        capability: str,
        scope: str,
        required: int,
    ) -> bool:
        if self.permissions is None:
            raise SignalError("permissions not configured on this SignalService")
        return self.permissions.quorum_ok_for(tokens, capability, scope, required)


__all__ = ["SignalService"]
