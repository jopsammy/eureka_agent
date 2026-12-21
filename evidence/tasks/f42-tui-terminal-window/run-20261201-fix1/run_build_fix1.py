"""f42 render-fix build gate: offset-isolated electron-vite build with internal
deadline watchdog (code-level wall), no-window flag, and pre/post resource log.

Only executes a single bounded build invocation (no unbounded loops).
Kills only its own child PID on deadline.
"""
import ctypes
import os
import subprocess
import sys
import threading
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EVITE = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")
DEADLINE_S = 290
CREATE_NO_WINDOW = 0x08000000


def avail_mb():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def main():
    print("PRE_AVAIL_MB=%d" % avail_mb())
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "21"
    env["PYTHONIOENCODING"] = "utf-8"

    start = time.time()
    proc = subprocess.Popen(
        [NODE, EVITE, "build"],
        cwd=CHERRY,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=CREATE_NO_WINDOW,
    )
    timed_out = {"v": False}

    def _watchdog():
        remain = DEADLINE_S - (time.time() - start)
        if remain > 0:
            time.sleep(remain)
        if proc.poll() is None:
            timed_out["v"] = True
            try:
                proc.kill()
            except Exception:
                pass

    wd = threading.Thread(target=_watchdog, daemon=True)
    wd.start()

    out, _ = proc.communicate()
    wd.join(timeout=5)
    text = out.decode("utf-8", "replace") if out else ""
    print(text)
    elapsed = round(time.time() - start, 1)
    print("POST_AVAIL_MB=%d" % avail_mb())
    print("ELAPSED_S=%.1f" % elapsed)
    if timed_out["v"]:
        print("TIMEOUT_AFTER_%ds" % DEADLINE_S)
        return 124
    print("EXIT_CODE=%d" % proc.returncode)
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
