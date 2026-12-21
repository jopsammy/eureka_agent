# -*- coding: utf-8 -*-
"""Independent pytest runner (captures utf-8 log; prints ascii-safe summary)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
PY = sys.executable
NO_WINDOW = 0x08000000


def main():
    out = Path(sys.argv[1])
    targets = sys.argv[2:]
    cmd = [PY, "-m", "pytest", "-q", *targets]
    print("CMD:", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=280,
                       creationflags=NO_WINDOW)
    text = (p.stdout or "") + "\n----- STDERR -----\n" + (p.stderr or "")
    out.write_text(text, encoding="utf-8")
    print("RC=", p.returncode, flush=True)
    # ascii-safe tail of summary lines
    for line in text.splitlines():
        s = line.strip()
        if any(k in s for k in ("passed", "failed", "error", "errors", "===", "FAILED", "ERROR")):
            print(s.encode("ascii", "replace").decode("ascii")[:180])
    return 0 if p.returncode == 0 else p.returncode


if __name__ == "__main__":
    sys.exit(main())
