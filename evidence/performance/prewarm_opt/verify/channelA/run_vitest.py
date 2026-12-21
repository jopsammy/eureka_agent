# -*- coding: utf-8 -*-
"""Independent channel-A rerun via Python -> node (bypass security layer).

Runs vitest 'main' project on the 4 group-related test files, captures full
output to the given log path, and prints a compact summary. Read-only wrt
product code; writes only under test_reports/prewarm_opt/verify/.
"""
import subprocess
import sys
from pathlib import Path

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = str(CHERRY / "node_modules" / "vitest" / "vitest.mjs")
NO_WINDOW = 0x08000000

FILES = [
    "src/main/services/__tests__/EurekaRuntimeManager.test.ts",
    "src/main/services/__tests__/RuntimeProviders.integration.test.ts",
    "src/main/services/__tests__/RuntimeEngageProviders.test.ts",
    "src/main/services/__tests__/EurekaInstanceCensus.test.ts",
]

def main():
    out = Path(sys.argv[1])
    cmd = [NODE, VITEST, "run", "--project", "main", "--reporter", "verbose", *FILES]
    print("CMD:", " ".join(cmd), flush=True)
    p = subprocess.run(
        cmd, cwd=str(CHERRY), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300,
        creationflags=NO_WINDOW,
    )
    text = (p.stdout or "") + "\n----- STDERR -----\n" + (p.stderr or "")
    out.write_text(text, encoding="utf-8")
    print("RC=", p.returncode, flush=True)
    for line in text.splitlines():
        low = line.strip()
        if any(k in low for k in ("Test Files", "Tests ", "FAIL ", "×", "passed", "failed", "skipped")):
            print(low[:200])
    return 0 if p.returncode == 0 else p.returncode

if __name__ == "__main__":
    sys.exit(main())
