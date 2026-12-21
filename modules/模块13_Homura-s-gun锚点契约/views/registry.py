"""H-09 · View dispatch table (one projection per kind; no hidden state)."""

from __future__ import annotations

from typing import Any, Callable

try:  # package / flat import
    from . import constellation as constellation_view
    from . import evidence as evidence_view
    from . import responsibility as responsibility_view
    from . import task as task_view
    from . import time as time_view
    from .common import VIEW_KINDS
except ImportError:  # pragma: no cover
    from views import constellation as constellation_view  # type: ignore
    from views import evidence as evidence_view  # type: ignore
    from views import responsibility as responsibility_view  # type: ignore
    from views import task as task_view  # type: ignore
    from views import time as time_view  # type: ignore
    from views.common import VIEW_KINDS  # type: ignore


BUILDERS: dict[str, Callable[..., Any]] = {
    "constellation": constellation_view.build,
    "task": task_view.build,
    "evidence": evidence_view.build,
    "time": time_view.build,
    "responsibility": responsibility_view.build,
}

assert tuple(BUILDERS) == VIEW_KINDS


def build_view(kind: str, leaves: Any, constellation: Any, **kwargs: Any) -> Any:
    try:
        builder = BUILDERS[kind]
    except KeyError as exc:
        raise KeyError(f"unknown view kind '{kind}'; allowed={list(VIEW_KINDS)}") from exc
    return builder(leaves, constellation, **kwargs)


__all__ = ["BUILDERS", "build_view"]
