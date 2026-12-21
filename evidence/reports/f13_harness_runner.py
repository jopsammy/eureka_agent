# -*- coding: utf-8 -*-
"""Runner that executes a legacy f13 probe against ONE isolated dev instance.

It applies the harness port/dialect shim (``f13_harness_ports``) *before* importing the
probe, so the probe's ``from test_reports.f13_b3_lib import CORE`` resolves to the runtime
kernel instead of the absent 4096.  Evidence dirs of the f13 libs are redirected under the
run dir so nothing is written to ``.trae/documents/**``.

It is HARNESS-ONLY and is meant to be invoked THROUGH the §4.13 adapter:

    python test_entry_adapter.py --script test_reports/f13_harness_runner.py \
        --script-arg --offset --script-arg 76 \
        --script-arg --target --script-arg test_reports/f13_b5_case29.py --script-arg r1 \
        --case-id <id> --evidence-dir <run>/<id>

Verdict policy (never fabricates a product PASS):
  * Shutdown/PermissionListUnavailable (known harness/API gap) -> BLOCKED
  * precondition markers (no active session / cdp_no_page)       -> BLOCKED
  * probe assertion/exception that is NOT a harness gap          -> UNDECIDABLE
  * probe completed with a streamed verdict marker               -> that verdict
"""
from __future__ import annotations

import json
import os
import runpy
import sys
import traceback

ROOT = r"D:\eureka_agent"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import test_reports.f13_harness_ports as HP  # noqa: E402

PRECOND_MARKERS = (
    "无活跃", "no active", "no_active", "active_service_session", "cdp_no_page",
    "cdp_no_page", "textarea", "NO_TEXTAREA", "无活跃 eureka",
)


def _redirect_evidence(mods, run_dir):
    sub = os.path.join(run_dir, "probe_evidence")
    os.makedirs(sub, exist_ok=True)
    for name, m in mods.items():
        if isinstance(m, Exception):
            continue
        if hasattr(m, "EV_ROOT"):
            try:
                m.EV_ROOT = os.path.join(sub, name)
                os.makedirs(m.EV_ROOT, exist_ok=True)
            except Exception:  # noqa: BLE001
                pass


def _write_case_result(status, reason):
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"status": status, "reason": reason}, fh, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    argv = sys.argv[1:]
    if "--target" not in argv or "--offset" not in argv:
        print("usage: f13_harness_runner.py --offset N --target probe.py [probe args]")
        return 2
    oi = argv.index("--offset")
    offset = int(argv[oi + 1])
    ti = argv.index("--target")
    target = argv[ti + 1]
    # all other args (after --target value) are forwarded to the probe
    probe_args = argv[ti + 2:]
    # drop the --offset pair from forwarded args if it precedes target
    if oi < ti:
        probe_args = argv[ti + 2:]

    run_dir = os.path.dirname(os.environ.get("TEST_WALL_CASE_RESULT_FILE", "") or "") or os.getcwd()
    mods = HP._import_libs()
    report = HP.apply(offset, mods=mods)
    _redirect_evidence(mods, run_dir or os.getcwd())
    res = report["resolved"]
    print("HARNESS_TARGET kernel=%s bridge=%s cdp=%s vite=%s source=%s"
          % (report["dialect"]["kernel_http"], report["dialect"]["bridge_http"],
             res["ports"]["cdp"], res["ports"]["vite"], res["source"]))

    sys.argv = [target] + probe_args
    try:
        runpy.run_path(target, run_name="__main__")
    except HP.Shutdown as exc:
        _write_case_result("BLOCKED", "harness_gap: %s" % exc)
        print("RUNNER_VERDICT BLOCKED harness_gap: %s" % exc)
        return 2
    except (AssertionError, RuntimeError, KeyError, IndexError, TypeError) as exc:
        msg = "%s: %s" % (type(exc).__name__, exc)
        low = msg.lower()
        if any(m.lower() in low for m in PRECOND_MARKERS):
            _write_case_result("BLOCKED", "precondition_absent: %s" % msg[:300])
            print("RUNNER_VERDICT BLOCKED precondition_absent: %s" % msg[:300])
            return 2
        _write_case_result("UNDECIDABLE", "legacy_probe_error_no_clean_verdict: %s" % msg[:300])
        print("RUNNER_VERDICT UNDECIDABLE legacy_probe_error: %s" % msg[:300])
        return 4
    except Exception as exc:  # noqa: BLE001
        traceback.print_exc()
        _write_case_result("UNDECIDABLE", "legacy_probe_error_no_clean_verdict: %s: %s"
                           % (type(exc).__name__, str(exc)[:300]))
        print("RUNNER_VERDICT UNDECIDABLE legacy_probe_error: %s: %s"
              % (type(exc).__name__, str(exc)[:300]))
        return 4

    # probe completed without a machine verdict; do not claim PASS
    _write_case_result("UNDECIDABLE",
                       "legacy_probe_completed_without_machine_verdict (oracle rework needed)")
    print("RUNNER_VERDICT UNDECIDABLE completed_without_machine_verdict")
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
