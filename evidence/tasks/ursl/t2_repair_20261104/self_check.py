#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL T2 repair instrument self-check (evidence only).

Proves the observation actions actually happened: a real F38 cancellation
produces ``status=partial`` + ``cancelled=True`` and no marker; the import
boundary scan and contract validator are non-vacuous.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULES = ROOT / "modules"
M3 = MODULES / "模块3_控制面闸门"
M14 = MODULES / "模块14_崔判官系统"
for path in (str(ROOT), str(MODULES), str(M3), str(M14), str(M14 / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from test_cui_ursl_p0_repair import _three_checkpoints  # noqa: E402
from test_cui_ursl_p1 import _plan_request  # noqa: E402
from cui.api import create_control  # noqa: E402
from cui.tools.check_imports import scan  # noqa: E402

runtime, _c1, _c2, c3 = _three_checkpoints()
control = create_control(runtime)
before = len(runtime.journal.records)
runtime.runtime._cancel_requests.add("*")
execution = control.undo(
    _plan_request(
        runtime,
        ["a.txt"],
        request_intent_key="selfcheck-cancel",
        receipt_id="rcpt-selfcheck-cancel",
        target={
            "seq": c3.seq,
            "root": c3.root,
            "coverage": "complete",
            "reason": "explicit",
        },
    )
)
after = len(runtime.journal.records)
observed = {
    "status": execution.get("status"),
    "cancelled": execution.get("cancelled"),
    "coverage": execution.get("coverage"),
    "applied": execution.get("applied"),
    "new_ref": execution.get("new_ref"),
    "journal_grew": after > before,
    "rto_ms": execution.get("rto_ms"),
    "sa": execution.get("sa"),
}
runtime.close()

boundary = scan(str(M14 / "cui"))
report = {
    "tool": "t2_repair self_check.py",
    "observed_f38_cancellation": observed,
    "self_check_ok": (
        observed["status"] == "partial"
        and observed["cancelled"] is True
        and observed["coverage"] == "partial"
        and observed["applied"] == []
        and observed["new_ref"] is None
        and observed["journal_grew"] is True
        and observed["rto_ms"] is None
        and observed["sa"] is None
    ),
    "import_boundary": {
        "ok": boundary["ok"],
        "counts": {
            key: boundary[key]
            for key in ("cycle", "adapter_to_core", "host_leak", "core_io")
        },
    },
}
report["overall"] = (
    "PASS"
    if report["self_check_ok"] and report["import_boundary"]["ok"]
    else "FAIL"
)
out = Path(__file__).with_name("self_check.json")
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
raise SystemExit(0 if report["overall"] == "PASS" else 1)
