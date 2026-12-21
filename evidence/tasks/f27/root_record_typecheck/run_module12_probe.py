# -*- coding: utf-8 -*-
"""f27 root record: module12 type projection probe via tsgo (Python subprocess -> node.exe)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
TSGO = os.path.realpath(
    r"D:\eureka_agent\cherry-studio-v1.9\node_modules\@typescript\native-preview\bin\tsgo.js"
)
CONFIG = os.path.join(HERE, sys.argv[1])
OUT = os.path.join(HERE, sys.argv[2])
cmd = ["node.exe", TSGO, "--noEmit", "-p", CONFIG]
print("[module12-probe] " + " ".join(cmd), flush=True)
try:
    p = subprocess.run(
        cmd,
        cwd=HERE,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        creationflags=(0x08000000 if os.name == "nt" else 0),
    )
    code = p.returncode
    text = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
except subprocess.TimeoutExpired as e:
    code = "TIMEOUT(180s)"
    text = "[timeout 180s] deadline hit; stopped (AGENTS 4.16)\n" + str(e)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(code) + "\n\n" + text)
print("exit=%s -> %s" % (code, OUT))
print(text[-4000:])
