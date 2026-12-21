# -*- coding: utf-8 -*-
"""f27 root record: run module12 tsc / vitest / build via Python subprocess (no visible windows)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

M12 = os.path.realpath(r"D:\eureka_agent\modules\模块12_集群树可视化")
HERE = os.path.dirname(os.path.abspath(__file__))
NODE = "node.exe"
TSC = os.path.join(M12, "node_modules", "typescript", "bin", "tsc")
VITEST = os.path.join(M12, "node_modules", "vitest", "vitest.mjs")
VITE = os.path.join(M12, "node_modules", "vite", "bin", "vite.js")

TASKS = {
    "tsc": ([NODE, TSC, "--noEmit"], 280, "module12_tsc.log"),
    "vitest": ([NODE, VITEST, "run"], 300, "module12_vitest.log"),
    "build": ([NODE, VITE, "build"], 300, "module12_build.log"),
}


def run(name):
    cmd, timeout, out_name = TASKS[name]
    out = os.path.join(HERE, out_name)
    print("[module12-%s] %s" % (name, " ".join(cmd)), flush=True)
    try:
        p = subprocess.run(
            cmd,
            cwd=M12,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        code = p.returncode
        text = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        code = "TIMEOUT(%ss)" % timeout
        text = "[timeout %ss] deadline hit; stopped (AGENTS 4.16)\n" % timeout + str(e)
    with open(out, "w", encoding="utf-8") as f:
        f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(code) + "\n\n" + text)
    print("exit=%s -> %s" % (code, out))
    print(text[-2500:])


for arg in sys.argv[1:]:
    run(arg)
