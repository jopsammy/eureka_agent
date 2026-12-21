"""f42 T1-V V4 build gate runner (offset-isolated, 290s subprocess wall)."""
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EVITE = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")

env = dict(os.environ)
env["EUREKA_SPECTRUM_OFFSET"] = "21"
env["PYTHONIOENCODING"] = "utf-8"
# 无窗旗标（§4.15 人类观感红线）
CREATE_NO_WINDOW = 0x08000000

try:
    r = subprocess.run(
        [NODE, EVITE, "build"],
        cwd=CHERRY,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=290,
        creationflags=CREATE_NO_WINDOW,
    )
    out = r.stdout.decode("utf-8", "replace")
    sys.stdout.write(out)
    print("\nEXIT_CODE=%d" % r.returncode)
    sys.exit(0 if r.returncode == 0 else 1)
except subprocess.TimeoutExpired as e:
    if e.stdout:
        sys.stdout.write(e.stdout.decode("utf-8", "replace"))
    print("\nTIMEOUT_AFTER_290s")
    sys.exit(124)
