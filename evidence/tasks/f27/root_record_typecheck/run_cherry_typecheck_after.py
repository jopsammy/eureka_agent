# -*- coding: utf-8 -*-
"""f27 root record: cherry typecheck:web / typecheck:node via tsgo (Python subprocess, <=280s)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
HERE = os.path.dirname(os.path.abspath(__file__))
TSGO = os.path.join(
    CHERRY,
    "node_modules",
    "@typescript",
    "native-preview",
    "bin",
    "tsgo.js",
)

TARGETS = {
    "web": ("tsconfig.web.json", "typecheck_web_after.log"),
    "node": ("tsconfig.node.json", "typecheck_node_after.log"),
}


def run(which):
    config, out_name = TARGETS[which]
    out = os.path.join(HERE, out_name)
    cmd = ["node.exe", TSGO, "--noEmit", "-p", config, "--composite", "false"]
    print("[cherry-typecheck-%s] %s" % (which, " ".join(cmd)), flush=True)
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


for arg in sys.argv[1:]:
    run(arg)
