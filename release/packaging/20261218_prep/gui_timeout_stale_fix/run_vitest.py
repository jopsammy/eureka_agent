import os
import shutil
import subprocess
import sys
import time

node = shutil.which("node") or shutil.which("node.exe")
cwd = r"D:\eureka_agent\cherry-studio-v1.9"
out_dir = r"D:\eureka_agent\test_reports\packaging_prep_20261218\gui_timeout_stale_fix"

run_label = sys.argv[1]
tests = sys.argv[2:]
if not tests:
    tests = [
        "src/main/services/agents/services/__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts"
    ]
for test in tests:
    label = os.path.basename(test).replace(".test.ts", "")
    out_path = os.path.join(out_dir, f"{run_label}__{label}.txt")
    args = [node, "node_modules/vitest/vitest.mjs", "run", test, "--project", "main"]
    t0 = time.time()
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=290,
            creationflags=0x08000000,
        )
        rc = proc.returncode
        text = proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
    except subprocess.TimeoutExpired as exc:
        rc = "TIMEOUT"
        text = f"TIMEOUT after 290s\n{exc.stdout or ''}\n{exc.stderr or ''}"
    elapsed = round(time.time() - t0, 2)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {' '.join(args)}\nCWD: {cwd}\nRC: {rc}\nELAPSED: {elapsed}s\n\n{text}\n")
    print(f"TEST={test} RC={rc} ELAPSED={elapsed}s OUT={out_path}")
    print("\n".join(text.splitlines()[-30:]))
