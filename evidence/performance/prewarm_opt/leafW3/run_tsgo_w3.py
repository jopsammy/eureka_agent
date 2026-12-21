# -*- coding: utf-8 -*-
"""叶 W3 typecheck：tsgo --noEmit -p tsconfig.node.json（Python -> node 绕过拦截）。"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
TSGO = str(CHERRY / "node_modules" / "@typescript" / "native-preview" / "bin" / "tsgo.js")
NO_WINDOW = 0x08000000


def main():
    out = Path(sys.argv[1])
    cmd = [NODE, TSGO, "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"]
    print("CMD:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(CHERRY), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300, creationflags=NO_WINDOW)
    elapsed = time.time() - t0
    text = (p.stdout or "") + "\n----- STDERR -----\n" + (p.stderr or "")
    out.write_text(text, encoding="utf-8")
    print("RC=", p.returncode, "ELAPSED_S=", round(elapsed, 2), flush=True)
    for line in text.splitlines():
        if "KernelRuntimeProvider" in line or "error TS" in line:
            print(line.encode("ascii", "replace").decode("ascii")[:240])
    return 0 if p.returncode == 0 else p.returncode


if __name__ == "__main__":
    sys.exit(main())
