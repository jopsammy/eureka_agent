# -*- coding: utf-8 -*-
import json, os, subprocess, sys, time
from pathlib import Path

FV = Path(r"D:\eureka_agent\test_reports\release_1_0_0_d\final_verify")
PTMP = FV / "tmp" / "pytest_tmp"
PTMP.mkdir(parents=True, exist_ok=True)
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["TEMP"] = str(PTMP); env["TMP"] = str(PTMP); env["TMPDIR"] = str(PTMP)
cmd = ["node", "node_modules/vitest/vitest.mjs", "run",
       "src/main/services/__tests__/KernelRuntimeProvider.test.ts",
       "--project", "main", "--no-cache", "--reporter=verbose"]
t0 = time.time()
try:
    cp = subprocess.run(cmd, cwd=CWD, env=env, capture_output=True, timeout=240, creationflags=0x08000000)
    rc = cp.returncode
    out = cp.stdout.decode("utf-8", "replace") + cp.stderr.decode("utf-8", "replace")
except subprocess.TimeoutExpired as e:
    rc = 124
    out = (e.stdout or b"").decode("utf-8", "replace") + (e.stderr or b"").decode("utf-8", "replace") + "\nTIMEOUT"
elapsed = round(time.time() - t0, 2)
(FV / "vitest_kernel_runtime_provider.log").write_text(f"# cmd={' '.join(cmd)}\n# rc={rc} elapsed={elapsed}\n" + out, encoding="utf-8")
meta = {"rc": rc, "elapsed": elapsed, "cmd": cmd}
(FV / "vitest_kernel_runtime_provider.meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
print("RC=", rc, "elapsed=", elapsed)
print(out[-6000:])
