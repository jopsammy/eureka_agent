"""Null TelemetryPort: discard everything and count drops."""

from __future__ import annotations

from typing import Any, Mapping


class NullTelemetry:
    def __init__(self) -> None:
        self.dropped = {"events": 0, "metrics": 0}

    def event(self, name: str, fields: Mapping[str, Any], *, trace_id: str) -> None:
        self.dropped["events"] += 1

    def metric(self, name: str, value: float, labels: Mapping[str, str]) -> None:
        self.dropped["metrics"] += 1

    def healthz(self) -> dict[str, Any]:
        return {
            "state": "ready",
            "telemetry_dropped": self.dropped["events"] + self.dropped["metrics"],
        }
