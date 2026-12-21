# -*- coding: utf-8 -*-
import json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
PTMP = FV / "tmp" / "pytest_tmp"
PTMP.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_") and k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8",
            "TEMP": str(PTMP), "TMP": str(PTMP), "TMPDIR": str(PTMP)})
runs = [
    ("existing_fails_standalone", str(ROOT), [
        "tests/test_f34_eureka_guard_standalone.py::test_stop_terminates_exact_pid",
        "tests/test_f34_eureka_guard_standalone.py::test_launch_detached_live_pidfile_already_running",
        "tests/test_f34_eureka_guard_standalone.py::test_stop_stops_supervisor_before_guard",
    ]),
    ("existing_fail_A10f", str(ROOT / "modules" / "模块0_核适配层"), [
        "test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports",
    ]),
]
out = {}
for name, cwd, tests in runs:
    cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "--tb=short"] + tests
    t0 = time.time()
    cp = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=120)
    txt = cp.stdout.decode("utf-8", "replace") + "\n" + cp.stderr.decode("utf-8", "replace")
    (FV / f"pytest_{name}.log").write_text(txt, encoding="utf-8")
    out[name] = {"rc": cp.returncode, "elapsed": round(time.time() - t0, 2), "tests": tests, "tail": "\n".join(txt.splitlines()[-40:])}
    print("====", name, "rc=", out[name]["rc"], "elapsed=", out[name]["elapsed"])
    print(out[name]["tail"])
(FV / "pytest_existing_fails.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
