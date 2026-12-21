# -*- coding: utf-8 -*-
"""W92 Task4 evidence: STALE_MAX calibration sweep.

Model (see process_learner._resolve_stale_max_s docstring):
  A transient crash is re-detected every heartbeat_timeout h and may recover on
  attempt k in [1, r] at wall-clock k*h.  If STALE_MAX s < k*h for the attempt
  that would have recovered, the gate fires f1_stale_q (false downgrade) before
  recovery completes.  false_downgrade_rate(s) = #{k in 1..r : k*h > s} / r.
  Staleness tolerance = s (seconds of frozen-q service before downgrade).
  Derived default = max(60, h*(r+2)).
"""
import os, sys, json, tempfile
MODULES = r"D:\eureka_agent\modules"
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.f1.concurrency.b4.process_learner import (
    _resolve_stale_max_s, DEFAULT_STALE_MAX_S, STALE_MAX_DERIVED_MARGIN,
)

OUT = sys.argv[1] if len(sys.argv) > 1 else "."

def false_downgrade_rate(s, h, r):
    if r <= 0:
        return 0.0
    bad = sum(1 for k in range(1, r + 1) if k * h > s)
    return bad / r

# 1) derived default over the config grid
grid = []
for h in (2, 5, 10, 15, 20, 30, 60):
    for r in (1, 2, 3, 5):
        derived = _resolve_stale_max_s(None, 0.05, h, r)
        grid.append({"heartbeat_timeout_s": h, "max_restarts": r,
                     "derived_stale_max_s": derived,
                     "min_s_for_zero_false_downgrade": h * r,
                     "margin_s": round(derived - h * r, 3)})

# 2) false-downgrade vs staleness curve for the DEFAULT (h=10, r=3)
h0, r0 = 10.0, 3
curve = []
for s in [2, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 80]:
    curve.append({"stale_max_s": s, "false_downgrade_rate": round(false_downgrade_rate(s, h0, r0), 3),
                  "permanent_death_surface_s": s})

# 3) same curve normalized by the derived default of other configs
curve_by_cfg = {}
for h in (5, 10, 20):
    for r in (2, 3, 5):
        pts = []
        dmax = _resolve_stale_max_s(None, 0.05, h, r)
        for frac in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            s = round(dmax * frac, 3)
            pts.append({"s": s, "rate": round(false_downgrade_rate(s, h, r), 3)})
        curve_by_cfg["h=%s,r=%s" % (h, r)] = {"derived": dmax, "min_zero": h * r, "points": pts}

summary = {
    "DEFAULT_STALE_MAX_S": DEFAULT_STALE_MAX_S,
    "STALE_MAX_DERIVED_MARGIN": STALE_MAX_DERIVED_MARGIN,
    "default_config": {"heartbeat_timeout_s": h0, "max_restarts": r0,
                        "derived": _resolve_stale_max_s(None, 0.05, h0, r0),
                        "min_s_for_zero_false_downgrade": h0 * r0},
    "recommendation": "keep max(60, h*(r+2)); for large h*r consider an absolute cap (e.g. 180s) to bound frozen-q staleness",
    "grid": grid,
    "curve_default_h10r3": curve,
    "curve_by_cfg": curve_by_cfg,
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "task4_stale_calibration.json"), "w", encoding="utf-8") as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=2)
print(json.dumps({"default": summary["default_config"], "recommendation": summary["recommendation"]}, ensure_ascii=False, indent=2))
print("--- curve (h=10,r=3): stale_max_s -> false_downgrade_rate ---")
for row in curve:
    print("  %4ss -> %.3f" % (row["stale_max_s"], row["false_downgrade_rate"]))
print("--- derived default grid (h:r -> derived / min_zero / margin) ---")
for row in grid:
    print("  h=%2s r=%s -> %6.1f / %5.0f / +%.1f" % (
        row["heartbeat_timeout_s"], row["max_restarts"], row["derived_stale_max_s"],
        row["min_s_for_zero_false_downgrade"], row["margin_s"]))
print("OUT", OUT)
