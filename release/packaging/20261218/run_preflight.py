import os
import shutil
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
EVID = r"D:\eureka_agent\test_reports\packaging_run_20261218"
out_name = sys.argv[1] if len(sys.argv) > 1 else "preflight_before.txt"
out_path = os.path.join(EVID, out_name)

node = shutil.which("node")
print("node =", node)
if not node:
    # try common paths
    for cand in [r"C:\Program Files\nodejs\node.exe"]:
        if os.path.exists(cand):
            node = cand
            break
if not node:
    raise SystemExit("node.exe not found on PATH")

env = os.environ.copy()
for k in ["EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG"]:
    env.pop(k, None)

t0 = time.time()
try:
    cp = subprocess.run(
        [node, "scripts/packaging-preflight.js"],
        cwd=CHERRY,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        creationflags=0x08000000,
    )
    elapsed = time.time() - t0
    combined = cp.stdout
    if cp.stderr:
        combined += "\n--- STDERR ---\n" + cp.stderr
    header = f"# preflight run: {out_name}\n# command: node scripts/packaging-preflight.js\n# cwd: {CHERRY}\n# rc: {cp.returncode}\n# elapsed: {elapsed:.2f}s\n# node: {node}\n\n"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + combined)
    print(header)
    print(combined[-4000:])
    print("WROTE", out_path)
    sys.exit(0)
except subprocess.TimeoutExpired as e:
    elapsed = time.time() - t0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"# TIMEOUT after {elapsed:.2f}s\n")
        if e.stdout:
            f.write(e.stdout if isinstance(e.stdout, str) else e.stdout.decode("utf-8", "replace"))
        if e.stderr:
            f.write("\n--- STDERR ---\n" + (e.stderr if isinstance(e.stderr, str) else e.stderr.decode("utf-8", "replace")))
    print("TIMEOUT", elapsed)
    sys.exit(2)
