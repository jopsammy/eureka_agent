# -*- coding: utf-8 -*-
"""CUI 孙进程孤儿真实冒烟：ward 重启 / guardian 被杀 / 核死 三路。

隔离端口 + 临时目录；不触碰共享核/桥。判定值 PASS/FAIL/BLOCKED/UNDECIDABLE。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块0_核适配层 import u0_aux_guardian as aux  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_HERE = os.path.dirname(os.path.abspath(__file__))
_GUARDIAN = os.path.join(_HERE, "smoke_guardian_gc.py")


class _State:
    healthy = True


def _start_fake_kernel():
    state = _State()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            code = 200 if state.healthy else 503
            body = b'{"ok":true}' if code == 200 else b'{"ok":false}'
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return state, server, server.server_address[1]


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _read_int(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return int(fh.read().strip())
    except (OSError, ValueError):
        return None


def _wait(pred, timeout_s):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.2)
    return bool(pred())


def _kill(pid):
    if not pid:
        return
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/F"],
                       capture_output=True, creationflags=_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _spawn_guardian(kernel_url, workdir, no_job=False):
    argv = [sys.executable, _GUARDIAN, "--kernel-url", kernel_url,
            "--workdir", workdir]
    if no_job:
        argv.append("--no-job")
    return subprocess.Popen(
        argv,
        cwd=_ROOT, stdin=subprocess.DEVNULL,
        stdout=open(os.path.join(workdir, "proc.out"), "a", encoding="utf-8"),
        stderr=open(os.path.join(workdir, "proc.err"), "a", encoding="utf-8"),
        creationflags=_NO_WINDOW)


def _wait_ready(workdir, timeout_s=25):
    guard = os.path.join(workdir, "guard.json")
    gc_file = os.path.join(workdir, "grandchild.pid")
    ok = _wait(lambda: (_read_json(guard) or {}).get("wardPid")
               and _read_int(gc_file), timeout_s)
    rec = _read_json(guard) or {}
    return ok, rec.get("wardPid"), _read_int(gc_file)


def _case_ward_restart(state_port):
    with tempfile.TemporaryDirectory() as workdir:
        proc = _spawn_guardian("http://127.0.0.1:%d" % state_port, workdir)
        try:
            ok, ward, gc = _wait_ready(workdir)
            if not ok:
                return "UNDECIDABLE", "ward/grandchild never spawned"
            _kill(ward)  # 外部杀 ward（模拟崩溃）
            guard = os.path.join(workdir, "guard.json")
            restarted = _wait(
                lambda: (_read_json(guard) or {}).get("wardPid") not in (None, ward),
                25)
            gc_dead = _wait(lambda: not aux.pid_alive(gc), 10)
            if not restarted:
                return "FAIL", "ward did not restart"
            if not gc_dead:
                return "FAIL", "old grandchild %s survived restart" % gc
            return "PASS", "ward restart -> old grandchild reaped (%s)" % gc
        finally:
            _kill(getattr(proc, "pid", None))
            rec = _read_json(os.path.join(workdir, "guard.json")) or {}
            _kill(rec.get("wardPid"))


def _case_guardian_killed(state_port, no_job=False):
    with tempfile.TemporaryDirectory() as workdir:
        proc = _spawn_guardian("http://127.0.0.1:%d" % state_port, workdir,
                               no_job=no_job)
        try:
            ok, ward, gc = _wait_ready(workdir)
            if not ok:
                return "UNDECIDABLE", "ward/grandchild never spawned"
            orphan = (_read_json(os.path.join(workdir, "guard.json")) or {}
                      ).get("orphanProtection")
            _kill(proc.pid)
            ward_dead = _wait(lambda: not aux.pid_alive(ward), 15)
            gc_dead = _wait(lambda: not aux.pid_alive(gc), 15)
            if not (ward_dead and gc_dead):
                return "FAIL", "orphan after guardian kill ward=%s gc=%s" % (
                    ward_dead, gc_dead)
            return "PASS", "guardian killed -> ward+grandchild dead (%s)" % orphan
        finally:
            _kill(getattr(proc, "pid", None))
            rec = _read_json(os.path.join(workdir, "guard.json")) or {}
            _kill(rec.get("wardPid"))


def _case_kernel_dead(state):
    state.healthy = True
    with tempfile.TemporaryDirectory() as workdir:
        proc = _spawn_guardian("http://127.0.0.1:%d" % state.port, workdir)
        try:
            ok, ward, gc = _wait_ready(workdir)
            if not ok:
                return "UNDECIDABLE", "ward/grandchild never spawned"
            state.healthy = False
            exited = _wait(lambda: proc.poll() is not None, 20)
            ward_dead = _wait(lambda: not aux.pid_alive(ward), 15)
            gc_dead = _wait(lambda: not aux.pid_alive(gc), 15)
            if not (exited and ward_dead and gc_dead):
                return "FAIL", "kernel_dead residual (exit=%s ward=%s gc=%s)" % (
                    exited, ward_dead, gc_dead)
            return "PASS", "kernel_dead -> guard exit + ward/grandchild dead"
        finally:
            _kill(getattr(proc, "pid", None))
            rec = _read_json(os.path.join(workdir, "guard.json")) or {}
            _kill(rec.get("wardPid"))


def main():
    started = time.time()
    state, server, port = _start_fake_kernel()
    state.port = port
    try:
        results = {
            "ward_restart": _case_ward_restart(port),
            "guardian_killed_job": _case_guardian_killed(port, no_job=False),
            "guardian_killed_nojob": _case_guardian_killed(port, no_job=True),
            "kernel_dead": _case_kernel_dead(state),
        }
        print("\n=== grandchild smoke (%.1fs) ===" % (time.time() - started))
        ok = True
        for name, (status, detail) in results.items():
            print("%-16s %s | %s" % (name, status, detail))
            ok = ok and status == "PASS"
        return 0 if ok else 1
    finally:
        try:
            server.shutdown()
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    raise SystemExit(main())
