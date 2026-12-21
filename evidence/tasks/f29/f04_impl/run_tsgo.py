#!/usr/bin/env python3
"""F-04 IMPL · tsgo typecheck wrapper (node via Python subprocess)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "cherry-studio-v1.9"))
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
if not os.path.exists(NODE):
    import shutil
    NODE = shutil.which("node") or "node"
TSGO = os.path.join(CHERRY, "node_modules", "@typescript", "native-preview", "bin", "tsgo.js")

proj = sys.argv[1] if len(sys.argv) > 1 else "tsconfig.node.json"
log = sys.argv[2] if len(sys.argv) > 2 else ""
cmd = [NODE, TSGO, "--noEmit", "-p", proj, "--composite", "false"]
print("PROGRESS", {"phase": "spawn", "proj": proj}, flush=True)
try:
    p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=280, creationflags=0x08000000 if os.name == "nt" else 0)
except subprocess.TimeoutExpired:
    print("TIMEOUT(tsgo) after 280s")
    sys.exit(124)
out = (p.stdout or "") + (p.stderr or "")
if log:
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(out)
print(out[-4000:])
print("PROGRESS", {"phase": "done", "rc": p.returncode}, flush=True)
sys.exit(p.returncode)
