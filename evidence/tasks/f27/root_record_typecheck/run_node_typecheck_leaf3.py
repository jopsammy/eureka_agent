# -*- coding: utf-8 -*-
"""f27 gate 2 leaf: cherry typecheck:node (tsgo) -> named log (Python subprocess, <=280s)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
HERE = os.path.dirname(os.path.abspath(__file__))
TSGO = os.path.join(CHERRY, "node_modules", "@typescript", "native-preview", "bin", "tsgo.js")

out_name = sys.argv[1] if len(sys.argv) > 1 else "typecheck_node_leaf3.log"
out = os.path.join(HERE, out_name)
cmd = ["node.exe", TSGO, "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"]
print("[cherry-typecheck-node] " + " ".join(cmd), flush=True)
try:
    p = subprocess.run(
        cmd,
        cwd=CHERRY,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=280,
        creationflags=(0x08000000 if os.name == "nt" else 0),
    )
    code = p.returncode
    text = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
except subprocess.TimeoutExpired as e:
    code = "TIMEOUT(280s)"
    text = "[timeout 280s] deadline hit; stopped (AGENTS 4.16)\n" + str(e)

with open(out, "w", encoding="utf-8") as f:
    f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(code) + "\n\n" + text)
print("exit=%s -> %s" % (code, out))
print(text[-5000:])
