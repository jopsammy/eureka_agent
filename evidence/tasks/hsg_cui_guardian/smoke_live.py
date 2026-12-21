# -*- coding: utf-8 -*-
"""HSG/CUI 守护引擎真实进程冒烟（隔离端口/临时目录；不触共享核/桥）。

判据：
- A（随核退出）：核健康转死 → 守护进程退出 + ward 死亡；
- B（无孤儿）：精确杀守护进程 → ward 随之死亡（Job Object / parent-pid）。

判定值：PASS / FAIL / BLOCKED / UNDECIDABLE（不得压扁）。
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
_GUARDIAN = os.path.join(_HERE, "smoke_guardian.py")
_DEADLINE_S = 100.0


class _State:
    healthy = True


def _start_fake_kernel():
    state = _State()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            if self.path.split("?")[0] not in ("/healthz", "/api/health"):
                self.send_response(404)
                self.end_headers()
                return
            code = 200 if state.healthy else 503
            body = b'{"ok":true}' if code == 200 else b'{"ok":false}'
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return state, server, server.server_address[1]


def _read_guard(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _wait(predicate, timeout_s):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.2)
    return bool(predicate())


def _kill(pid):
    if not pid:
        return
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/F"],
                       capture_output=True, creationflags=_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _spawn_guardian(kernel_url, workdir):
    return subprocess.Popen(
        [sys.executable, _GUARDIAN, "--kernel-url", kernel_url,
         "--workdir", workdir],
        cwd=_ROOT, stdin=subprocess.DEVNULL,
        stdout=open(os.path.join(workdir, "proc.out"), "a", encoding="utf-8"),
        stderr=open(os.path.join(workdir, "proc.err"), "a", encoding="utf-8"),
        creationflags=_NO_WINDOW)


def _run_case_a(state):
    with tempfile.TemporaryDirectory() as workdir:
        proc = _spawn_guardian("http://127.0.0.1:%d" % state[2], workdir)
        guard_path = os.path.join(workdir, "guard.json")
        try:
            if not _wait(lambda: (_read_guard(guard_path) or {}).get("wardPid"),
                         20):
                return "UNDECIDABLE", "case A: ward never spawned"
            record = _read_guard(guard_path) or {}
            ward_pid = int(record["wardPid"])
            state[0].healthy = False  # 核死
            if not _wait(lambda: proc.poll() is not None, 20):
                return "FAIL", "case A: guardian did not exit after kernel death"
            if not _wait(lambda: not aux.pid_alive(ward_pid), 15):
                return "FAIL", "case A: ward %d survived guardian exit" % ward_pid
            return "PASS", "case A: kernel_dead -> guard exit + ward dead (%d)" % ward_pid
        finally:
            _kill(getattr(proc, "pid", None))
            rec = _read_guard(guard_path) or {}
            _kill(rec.get("wardPid"))


def _run_case_b(state):
    state[0].healthy = True
    with tempfile.TemporaryDirectory() as workdir:
        proc = _spawn_guardian("http://127.0.0.1:%d" % state[2], workdir)
        guard_path = os.path.join(workdir, "guard.json")
        try:
            if not _wait(lambda: (_read_guard(guard_path) or {}).get("wardPid"),
                         20):
                return "UNDECIDABLE", "case B: ward never spawned"
            record = _read_guard(guard_path) or {}
            ward_pid = int(record["wardPid"])
            orphan = record.get("orphanProtection")
            _kill(proc.pid)  # 精确杀守护（不树杀）
            if not _wait(lambda: not aux.pid_alive(ward_pid), 15):
                return "FAIL", "case B: ward %d orphaned (orphan=%s)" % (
                    ward_pid, orphan)
            return "PASS", "case B: guardian killed -> ward dead (orphan=%s)" % orphan
        finally:
            _kill(getattr(proc, "pid", None))
            rec = _read_guard(guard_path) or {}
            _kill(rec.get("wardPid"))


def main():
    started = time.time()
    state, server, port = _start_fake_kernel()
    try:
        pairs = [(state, server, port)]
        a = _run_case_a(pairs[0])
        b = _run_case_b(pairs[0])
        elapsed = round(time.time() - started, 1)
        print("\n=== smoke results (%.1fs) ===" % elapsed)
        print("A(follow-kernel): %s | %s" % a)
        print("B(no-orphan):     %s | %s" % b)
        ok = a[0] == "PASS" and b[0] == "PASS"
        return 0 if ok else 1
    finally:
        try:
            server.shutdown()
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    raise SystemExit(main())
