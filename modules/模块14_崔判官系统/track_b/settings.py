"""Settings page bridge (three presets / manual / clamp / only theta / I-G7).

Wraps WP1's :class:`cui_host.SettingsStore` (single implementation of the
clamp / I-G7 / theta semantics) and adds two Track B obligations:

* persistence contains **only** the three theta keys -- ``D_hours`` is derived
  and is never stored as an independent policy field;
* preset table is exactly 1h / 4h / 1d + manual, with clamp ``[0.25h, 168h]``.
"""

from __future__ import annotations

import json
import os
from typing import Any, Mapping

from cui_contract import (
    CONTROL_VERSION,
    D_DEFAULT_HOURS,
    D_MAX_HOURS,
    D_MIN_HOURS,
    FIVE_TIMEPOINTS,
    CuiError,
)
from cui_host import PRESET_D, SettingsStore
from track_b.cas import _atomic_write

THETA_PERSISTED_KEYS = ("density", "explore_budget", "risk_gain")
PRESET_D_HOURS = {"conservative": 1.0, "standard": 4.0, "aggressive": 24.0}
PRESETS = ("conservative", "standard", "aggressive", "manual")


def _theta_only(theta: Mapping[str, Any]) -> dict[str, Any]:
    return {key: theta[key] for key in THETA_PERSISTED_KEYS if key in theta}


class EurekaSettings:
    def __init__(self, store_path: str | None = None) -> None:
        self.store_path = os.path.abspath(store_path) if store_path else None
        self.store = SettingsStore()
        self.events: list[dict[str, Any]] = []
        if self.store_path and os.path.exists(self.store_path):
            with open(self.store_path, "r", encoding="utf-8") as handle:
                saved = json.load(handle)
            theta = dict(saved.get("theta", {}))
            if theta:
                self.store.put_settings(
                    {"schema_version": CONTROL_VERSION, "rpo_preset": "standard", "theta": theta}
                )
            # Preset is a display derivation; it is not persisted (only theta is).
            self.store.rpo_preset = self._infer_preset()

    def _infer_preset(self) -> str:
        d = self.store._derive_D()
        for preset, target in PRESET_D_HOURS.items():
            if abs(d - target) < 1e-6:
                return preset
        return "manual"

    def _persist(self) -> None:
        if not self.store_path:
            return
        # Persistence contains ONLY theta (06 §B.5.1); D and preset are derived.
        payload = {"theta": _theta_only(self.store.get_settings()["theta"])}
        _atomic_write(self.store_path, json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))

    def get_settings(self) -> dict[str, Any]:
        return self.store.get_settings()

    def put_settings(self, request: Mapping[str, Any]) -> dict[str, Any]:
        result = self.store.put_settings(request)
        self.events.extend(result["events"])
        self._persist()
        return {**result, "persisted_keys": list(THETA_PERSISTED_KEYS)}

    def persisted_payload(self) -> dict[str, Any]:
        if not self.store_path or not os.path.exists(self.store_path):
            return {}
        with open(self.store_path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def five_timepoint_count(self) -> int:
        view = self.get_settings()
        return sum(1 for key in FIVE_TIMEPOINTS if view["five_timepoints"].get(key))

    def set_preset(self, preset: str, manual_D_hours: float | None = None) -> dict[str, Any]:
        req: dict[str, Any] = {"schema_version": CONTROL_VERSION, "rpo_preset": preset}
        if preset == "manual":
            req["manual_D_hours"] = manual_D_hours
        return self.put_settings(req)


def preset_table() -> dict[str, Any]:
    return {
        "conservative": {"D_hours": 1.0, "label": "最多丢 1 小时工作"},
        "standard": {"D_hours": 4.0, "label": "最多丢半天工作"},
        "aggressive": {"D_hours": 24.0, "label": "最多丢 1 天工作"},
        "manual": {"D_hours": None, "range_hours": [D_MIN_HOURS, D_MAX_HOURS]},
        "default": D_DEFAULT_HOURS,
        "clamp_hours": [D_MIN_HOURS, D_MAX_HOURS],
    }


def assert_no_reduction(mandatory: Mapping[str, Any] | Any) -> dict[str, Any]:
    from cui_host import reject_mandatory_reduction

    return reject_mandatory_reduction(mandatory)


__all__ = [
    "EurekaSettings",
    "PRESETS",
    "PRESET_D",
    "PRESET_D_HOURS",
    "THETA_PERSISTED_KEYS",
    "assert_no_reduction",
    "preset_table",
]
