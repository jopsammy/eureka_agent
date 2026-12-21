"""Deterministic test doubles for the CUI ports."""

from .clock import FixedClock
from .event_source import ScriptedEventSource
from .governance import NullGovernance
from .telemetry import NullTelemetry

__all__ = ["FixedClock", "ScriptedEventSource", "NullGovernance", "NullTelemetry"]
