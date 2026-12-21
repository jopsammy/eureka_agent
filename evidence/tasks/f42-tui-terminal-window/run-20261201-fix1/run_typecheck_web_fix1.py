"""f42 render-fix typecheck:web gate (tsgo) with internal deadline watchdog,
no-window flag, offset-isolated env. Single bounded invocation.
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
TSGO = os.path.join(CHERRY, "node_modules", "@typescript", "native-preview", "bin", "tsgo.js")
DEADLINE_S = 280
CREATE_NO_WINDOW = 0x08000000


def main():
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "21"
    env["PYTHONIOENCODING"] = "utf-8"

    start = time.time()
    proc = subprocess.Popen(
        [NODE, TSGO, "--noEmit", "-p", "tsconfig.web.json", "--composite", "false"],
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
    print("ELAPSED_S=%.1f" % (time.time() - start))
    if timed_out["v"]:
        print("TIMEOUT_AFTER_%ds" % DEADLINE_S)
        return 124
    print("EXIT_CODE=%d" % proc.returncode)
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
