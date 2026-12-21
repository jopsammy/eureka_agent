# -*- coding: utf-8 -*-
"""Generic independent vitest runner (Python->node). Usage: out.txt file1 [file2 ...]"""
import subprocess
import sys
from pathlib import Path

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = str(CHERRY / "node_modules" / "vitest" / "vitest.mjs")
NO_WINDOW = 0x08000000


def main():
    out = Path(sys.argv[1])
    files = sys.argv[2:]
    cmd = [NODE, VITEST, "run", "--project", "main", "--reporter", "verbose", *files]
    print("CMD:", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, cwd=str(CHERRY), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=280,
                       creationflags=NO_WINDOW)
    text = (p.stdout or "") + "\n----- STDERR -----\n" + (p.stderr or "")
    out.write_text(text, encoding="utf-8")
    print("RC=", p.returncode, flush=True)
    for line in text.splitlines():
        s = line.strip()
        if any(k in s for k in ("Test Files", "Tests ", "FAIL ", "passed", "failed", "skipped")):
            print(s.encode("ascii", "replace").decode("ascii")[:180])
    return 0 if p.returncode == 0 else p.returncode


if __name__ == "__main__":
    sys.exit(main())
