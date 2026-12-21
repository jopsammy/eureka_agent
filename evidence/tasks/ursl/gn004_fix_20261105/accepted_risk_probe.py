# -*- coding: utf-8 -*-
"""P1-6 ACCEPT-RISK current-behaviour probe (read-only).

The transport/DTO leg gate validates *structure* only: legs == R ∪ D(R) and the
two legs are disjoint.  It does not validate path/object semantic identity.  A
raw plan that explicitly names a session object in BOTH ``reversible`` and the
artifact leg is therefore structurally legal.

This is an ACCEPT-RISK, not a new compiler/signature mechanism: plans must come
from the trusted P2a compiler; product paths never build such a raw plan.
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULE14 = os.path.join(ROOT, "modules", "模块14_崔判官系统")
if MODULE14 not in sys.path:
    sys.path.insert(0, MODULE14)

from cui.api import _plan_legs_violation  # noqa: E402

SESSION_OBJECT = "session:msg_1"
raw_plan = {
    "v": "eureka.undo.plan/1",
    "legs": {"session": [], "artifact": [SESSION_OBJECT]},
    "reversible": [SESSION_OBJECT],
    "dependencies": [],
}
violation = _plan_legs_violation(raw_plan)
assert violation is None, f"expected structural pass, got {violation!r}"

# Counter-check: an actually malformed plan (missing object from legs) is still
# rejected, proving the gate has discriminating power beyond this risk.
malformed = {
    "v": "eureka.undo.plan/1",
    "legs": {"session": [], "artifact": []},
    "reversible": [SESSION_OBJECT],
    "dependencies": [],
}
malformed_violation = _plan_legs_violation(malformed)
assert malformed_violation is not None
assert malformed_violation.get("missing") == [SESSION_OBJECT]

result = {
    "accepted_risk": "raw plan may place a session object in artifact+reversible",
    "structural_gate": "passes (violation=None) — structure only, no path semantics",
    "counter_check_missing_object_rejected": True,
    "mitigation": "plan must come from trusted P2a compiler; product path does not build raw plans",
    "new_signing_mechanism_added": False,
}
print(json.dumps(result, ensure_ascii=False, indent=2))
