# -*- coding: utf-8 -*-
import json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
M0 = ROOT / "modules" / "模块0_核适配层"
PTMP = FV / "tmp" / "pytest_tmp"
PTMP.mkdir(parents=True, exist_ok=True)
EV = FV / "tmp" / "f34d_evidence"
EV.mkdir(parents=True, exist_ok=True)

env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith("EUREKA_") and k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONIOENCODING"] = "utf-8"
env["F34D_EVIDENCE_DIR"] = str(EV)
env["TEMP"] = str(PTMP)
env["TMP"] = str(PTMP)
env["TMPDIR"] = str(PTMP)

suites = [
    ("u0_kernel_guardian", M0, ["test_u0_kernel_guardian.py"]),
    ("f36_w5a_gaps_resource_policy_A14", M0, ["test_f36_w5a_gaps.py", "-k", "resource_policy or A14"]),
    ("f34_hang_guard_logic", M0, ["test_f34_hang_guard_logic.py"]),
    ("u0_aux_guardian", M0, ["test_u0_aux_guardian.py"]),
    ("f34_eureka_guard_standalone", ROOT, ["tests/test_f34_eureka_guard_standalone.py", "-k", "resource or forwarded_args or build_guard"]),
]

summary = {}
for name, cwd, args in suites:
    cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "--tb=short"] + args
    t0 = time.time()
    try:
        cp = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, timeout=240)
        rc, out, err, timed_out = cp.returncode, cp.stdout.decode("utf-8", "replace"), cp.stderr.decode("utf-8", "replace"), False
    except subprocess.TimeoutExpired as e:
        rc, out, err, timed_out = "TIMEOUT", (e.stdout or b"").decode("utf-8", "replace"), (e.stderr or b"").decode("utf-8", "replace"), True
    elapsed = round(time.time() - t0, 2)
    (FV / f"pytest_{name}.log").write_text(out + ("\n---STDERR---\n" + err if err else ""), encoding="utf-8")
    tail = "\n".join((out + "\n" + err).splitlines()[-15:])
    passed = re.search(r"(\d+) passed", tail)
    failed = re.search(r"(\d+) failed", tail)
    errors = re.search(r"(\d+) error", tail)
    summary[name] = {"cwd": str(cwd), "args": args, "rc": rc, "timed_out": timed_out, "elapsed": elapsed,
                     "passed": int(passed.group(1)) if passed else None,
                     "failed": int(failed.group(1)) if failed else 0,
                     "errors": int(errors.group(1)) if errors else 0,
                     "tail": tail}
    print("====", name, "rc=", rc, "passed=", summary[name]["passed"], "failed=", summary[name]["failed"], "elapsed=", elapsed)
    print(tail)

(FV / "pytest_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
