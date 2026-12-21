"""Scripted EventSourcePort: replay a fixed list of HostEvent values."""

from __future__ import annotations

from typing import Any, Iterable, Iterator, Mapping, Optional

from ...errors import CuiError
from ...types import HostEvent


def _coerce(event: HostEvent | Mapping[str, Any]) -> HostEvent:
    if isinstance(event, HostEvent):
        return event
    return HostEvent(**dict(event))


class ScriptedEventSource:
    def __init__(self, events: Iterable[HostEvent | Mapping[str, Any]] = ()) -> None:
        self._events = sorted(
            (_coerce(event) for event in events), key=lambda item: item.source_seq
        )
        self._cursor: Optional[dict[str, Any]] = None
        self._closed = False

    def open(self, *, after: Any | None) -> dict[str, Any]:
        if self._closed:
            raise CuiError("CUI-E-506", "event source is closed")
        last = int(after.get("last_source_seq", 0)) if isinstance(after, Mapping) else 0
        self._cursor = {"source": "scripted", "last_source_seq": last, "last_ts": ""}
        return dict(self._cursor)

    def replay(
        self, *, from_seq: int, to_seq: Optional[int] = None, deadline_ms: int = 30_000
    ) -> Iterator[HostEvent]:
        if deadline_ms <= 0:
            raise CuiError("CUI-E-504", "deadline exceeded before replay")
        for event in self._events:
            if event.source_seq < from_seq:
                continue
            if to_seq is not None and event.source_seq > to_seq:
                continue
            yield event

    def status(self) -> dict[str, Any]:
        last = self._events[-1].source_seq if self._events else 0
        return {
            "state": "stopped" if self._closed else "ready",
            "source": "scripted",
            "last_source_seq": last,
            "count": len(self._events),
        }

    def close(self) -> None:
        self._closed = True
