# -*- coding: utf-8 -*-
"""Append phase D/E/static-red records into w4_results.json (W4 evidence)."""
import io
import json
import os

LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(LIVE, "w4_results.json")

data = json.load(io.open(RESULTS, encoding="utf-8"))
data["D_regression"] = {
    "pytest_kernel": {"cmd": "python -m pytest modules/模块0_核适配层/test_u0_kernel_guardian.py modules/模块0_核适配层/test_kernel_guardian_prokaryon.py -q",
                       "result": "67 passed", "exit": 0, "durationS": 3.83},
    "pytest_bridge": {"cmd": "python -m pytest modules/模块0_核适配层/test_u0_bridge_standalone.py modules/模块0_核适配层/test_u0_bridge_standalone_detach.py -q",
                       "result": "30 passed", "exit": 0, "durationS": 49.91},
    "start_dev_helper": {"cmd": "python tests/test_start_dev_guardian_ensure.py",
                          "result": "Ran 9 tests OK", "exit": 0, "durationS": 1.675},
    "py_compile": {"cmd": "python -m py_compile start_dev.py kernel_guardian.py u0_kernel_standalone.py u0_bridge_standalone.py",
                    "result": "ok", "exit": 0},
    "total_passed": 106,
}
data["E_stack"] = {
    "pre": {"pidsAlive": {"21988": True, "30760": True, "31192": True, "20780": True},
            "listening": {"23336": True, "8770": True},
            "availMB": 10699},
    "post": {"pidsAlive": {"21988": True, "30760": True, "31192": True, "20780": True},
             "listening": {"23336": [30760], "8770": [31192]},
             "availMB": 9142},
    "isolatedPortsAfter": {"24336": False, "24337": False, "8870": False, "8871": False, "8872": False},
    "residualPythonOrGuardProcesses": 0,
    "residualFalsePositives": ["msedgewebview2.exe (OS browser, cmdline token hit)", "powershell.exe (this query)"],
}
data["REDGREEN_static"] = {
    "leafOriginalsOnDisk": "not found (searched test_reports/guardian_land/**, .trae/documents 20261119-20, .trae/specs)",
    "W1_preSnapshotAbsence": {"file": "test_reports/guardian_land/pre_snapshot/kernel_guardian.py",
                               "hits_for_backend_prokaryon_buildstrategy": 0,
                               "currentHits": 57},
    "W2_preSnapshotAbsence": {"file": "test_reports/guardian_land/pre_snapshot/u0_bridge_standalone.py",
                               "hits_for_launch_detached_createTimeMs": 0,
                               "currentLaunchDetachedLine": 410, "currentCreateTimeMsLine": 1119},
    "W3_preSnapshotAbsence": {"file": "test_reports/guardian_land/pre_snapshot/start_dev.py",
                               "hits_for_ensure_helpers_legacy_switch": 0,
                               "currentEnsureKernelLine": 849, "currentEnsureBridgeLine": 1310,
                               "currentLegacySwitchLine": 2521},
    "independentRerun": "GREEN re-run independently (phase AB + C + unit/regression); RED not re-run (would require reverting product code, forbidden for this leaf)",
}
tmp = RESULTS + ".tmp"
with io.open(tmp, "w", encoding="utf-8") as fh:
    fh.write(json.dumps(data, ensure_ascii=False, indent=2))
os.replace(tmp, RESULTS)
print("ok")
