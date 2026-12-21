import os
import shutil
import subprocess
import sys
import time

node = shutil.which("node") or shutil.which("node.exe")
cwd = r"D:\eureka_agent\cherry-studio-v1.9"
out_dir = r"D:\eureka_agent\test_reports\packaging_prep_20261218\final_prepack_verify"
mode = sys.argv[1]
if mode == "gui_test":
    out_path = os.path.join(out_dir, "gui_wp4_vitest.txt")
    args = [
        node,
        "node_modules/vitest/vitest.mjs",
        "run",
        "src/main/services/agents/services/__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts",
        "--project",
        "main",
    ]
elif mode == "preflight":
    out_path = os.path.join(out_dir, "packaging_preflight.txt")
    args = [node, "scripts/packaging-preflight.js"]
else:
    raise SystemExit("unknown mode")
t0 = time.time()
try:
    proc = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
        creationflags=0x08000000,
    )
    rc = proc.returncode
    text = proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
except subprocess.TimeoutExpired as exc:
    rc = "TIMEOUT"
    text = f"TIMEOUT after 240s\n{exc.stdout or ''}\n{exc.stderr or ''}"
elapsed = round(time.time() - t0, 2)
with open(out_path, "w", encoding="utf-8") as fh:
    fh.write(f"CMD: {' '.join(args)}\nCWD: {cwd}\nRC: {rc}\nELAPSED: {elapsed}s\n\n{text}\n")
print(f"MODE={mode} RC={rc} ELAPSED={elapsed}s OUT={out_path}")
lines = text.splitlines()
print("\n".join(lines[-30:]))
