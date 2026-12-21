# -*- coding: utf-8 -*-
"""f35 V4 wiring static check shim (pnpm exec <args>), invoked via F40 only."""

import io
import os
import subprocess
import sys
import threading
import time

PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"


class Heartbeat:
    def __init__(self, interval=5.0):
        self.interval = interval
        self.stop_event = threading.Event()
        self.path = os.environ.get("TEST_WALL_PROGRESS_FILE")
        self.thread = None
        self.t0 = time.monotonic()
        self.n = 0

    def start(self):
        if not self.path:
            return
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while not self.stop_event.wait(self.interval):
            self.beat("alive")

    def beat(self, tag):
        self.n += 1
        line = 'PROGRESS {"src":"f35_wiring_static","n":%d,"t":%.3f,"tag":"%s"}\n' % (
            self.n,
            time.monotonic() - self.t0,
            tag,
        )
        try:
            with io.open(self.path, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
        except Exception:
            pass

    def stop(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=2.0)


def stream_run(cmd, cwd, deadline_s=280):
    hb = Heartbeat()
    hb.start()
    hb.beat("spawn")
    p = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    def kill_on_deadline():
        try:
            p.wait(timeout=deadline_s)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass

    killer = threading.Thread(target=kill_on_deadline, daemon=True)
    killer.start()
    try:
        assert p.stdout is not None
        for line in p.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
        rc = p.wait()
    finally:
        hb.beat("exit")
        hb.stop()
    return rc


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if not os.path.isdir(CHERRY):
        print("[f35_wiring_static] cherry dir not found", file=sys.stderr)
        return 2
    args = sys.argv[1:]
    if not args:
        print("[f35_wiring_static] missing pnpm exec args", file=sys.stderr)
        return 2
    cmd = [PNPM, "exec"] + args
    print("[f35_wiring_static] cmd=%s" % " ".join(cmd[1:]))
    sys.stdout.flush()
    try:
        return stream_run(cmd, CHERRY)
    except Exception as exc:
        print("[f35_wiring_static] runner error: %r" % (exc,), file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
