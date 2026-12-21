# -*- coding: utf-8 -*-
"""Red-team common helpers (read-only audit; spawns only its own temp children)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MODULES = os.path.join(ROOT, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)

# Import the real engine helpers (read-only use).
from 模块0_核适配层 import u0_aux_guardian as aux  # noqa: E402
from 模块0_核适配层 import kernel_guardian as kg  # noqa: E402


def pid_alive(pid) -> bool:
    return bool(aux.pid_alive(pid))


def kill_pid(pid, tree: bool = False) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or pid == os.getpid():
        return False
    if os.name == "nt":
        cmd = ["taskkill", "/PID", str(pid), "/F"]
        if tree:
            cmd.append("/T")
        r = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW)
        return r.returncode == 0
    try:
        os.kill(pid, 9)
        return True
    except OSError:
        return False


def wait_dead(pid, timeout=5.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if not pid_alive(pid):
            return True
        time.sleep(0.05)
    return not pid_alive(pid)


def spawn_py(code: str, **kwargs):
    """Spawn our own python child, hidden, with a small script body."""
    args = [sys.executable, "-c", code]
    kw = dict(creationflags=NO_WINDOW,
              stdin=subprocess.DEVNULL,
              stdout=subprocess.PIPE,
              stderr=subprocess.PIPE)
    kw.update(kwargs)
    return subprocess.Popen(args, **kw)


def write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def read_lines(path: str):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return [ln.strip() for ln in fh if ln.strip()]
    except OSError:
        return []


def append_line(path: str, line: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def make_paths(tmpdir: str) -> "aux.AuxGuardPaths":
    def p(name):
        return os.path.join(tmpdir, name)
    return aux.AuxGuardPaths(
        guard_record=p("guard.json"), lock=p("guard.lock"),
        launch_lock=p("launch.lock"), events=p("events.log"),
        ward_stdout=p("ward.out"), ward_stderr=p("ward.err"),
        guard_stdout=p("guard.out"), guard_stderr=p("guard.err"))


LEARNER_CODE = (
    "import time,sys\n"
    "while True:\n"
    "    time.sleep(0.2)\n"
)


def spawn_sleeper(pidfile: str = "") -> subprocess.Popen:
    """A stand-in for the B4 learner: an independent long-lived process."""
    code = LEARNER_CODE
    if pidfile:
        code = ("import os,sys\n"
                "open(sys.argv[1],'a',encoding='utf-8').write(str(os.getpid())+'\\n')\n"
                + LEARNER_CODE)
        proc = subprocess.Popen([sys.executable, "-c", code, pidfile],
                                creationflags=NO_WINDOW,
                                stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        return proc
    return subprocess.Popen([sys.executable, "-c", code],
                            creationflags=NO_WINDOW,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def emit(name: str, verdict: str, **detail) -> dict:
    rec = {"case": name, "verdict": verdict, "detail": detail}
    print("RESULT " + json.dumps(rec, ensure_ascii=True))
    return rec
