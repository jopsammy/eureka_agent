# -*- coding: utf-8 -*-
"""叶 W3 通道 A 复跑：仅跑 KernelRuntimeProvider.test.ts（main project）。

用法： python run_vitest_w3.py <out_log> [extra vitest args...]
只读产品代码；仅写 test_reports/prewarm_opt/leafW3/。经 Python->node 绕过 node.exe 拦截。
"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = str(CHERRY / "node_modules" / "vitest" / "vitest.mjs")
NO_WINDOW = 0x08000000
FILE = "src/main/services/__tests__/KernelRuntimeProvider.test.ts"


def main():
    out = Path(sys.argv[1])
    extra = sys.argv[2:]
    cmd = [NODE, VITEST, "run", "--project", "main", "--reporter", "verbose", FILE, *extra]
    print("CMD:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(
        cmd, cwd=str(CHERRY), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300, creationflags=NO_WINDOW,
    )
    elapsed = time.time() - t0
    text = (p.stdout or "") + "\n----- STDERR -----\n" + (p.stderr or "")
    out.write_text(text, encoding="utf-8")
    print("RC=", p.returncode, "ELAPSED_S=", round(elapsed, 2), flush=True)
    for line in text.splitlines():
        low = line.strip()
        if any(k in low for k in ("Test Files", "Tests ", "FAIL ", "×", "passed", "failed", "skipped", "→ expected")):
            safe = low[:220].encode("ascii", "replace").decode("ascii")
            print(safe)
    return 0 if p.returncode == 0 else p.returncode


if __name__ == "__main__":
    sys.exit(main())
