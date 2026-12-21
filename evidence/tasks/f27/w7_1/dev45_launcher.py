"""W7-1 offset-45 dev launcher (detached, no visible window).

Launches `python start_dev.py --no-kill` with EUREKA_SPECTRUM_OFFSET=45.
Writes launcher pid + stdout/stderr logs; does not touch shared kernel/bridge.
"""
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f27", "w7_1")
STDOUT = os.path.join(OUT, "dev45_launcher_stdout.log")
STDERR = os.path.join(OUT, "dev45_launcher_stderr.log")
META = os.path.join(OUT, "dev45_launcher.json")
CREATE_NO_WINDOW = 0x08000000


def main():
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "45"
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    fout = open(STDOUT, "ab", buffering=0)
    ferr = open(STDERR, "ab", buffering=0)
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"],
        cwd=ROOT,
        env=env,
        stdout=fout,
        stderr=ferr,
        stdin=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
        close_fds=True,
    )
    meta = {
        "launcher_pid": proc.pid,
        "offset": 45,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "stdout": STDOUT,
        "stderr": STDERR,
        "argv": [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"],
        "env_offset": env.get("EUREKA_SPECTRUM_OFFSET"),
        "no_window": True,
    }
    with open(META, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
