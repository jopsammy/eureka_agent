# -*- coding: utf-8 -*-
"""Isolated ward stub for L-A soak.

Models a ward process (HSG/CUI-like) under an AuxGuardian:
- serves GET /healthz -> 200, GET /api/summary -> 200 JSON,
  GET /api/hsg/snapshot -> {"bridge_url": <arg>};
- optionally starts the REAL u0_parent_watchdog.start_parent_watchdog(--parent-pid);
- periodically appends heartbeat lines to WARD_LOG (bounded by orchestrator side);
- unhealthy trigger: if WARD_UNHEALTHY_FILE exists -> /api/summary returns 503;
- crash-after trigger: if WARD_CRASH_AFTER_S set -> exit(1) after that many seconds;
- optional child sleeper (WARD_SPAWN_CHILD=1) so tree-kill / orphan checks are real.

No visible window: caller spawns with CREATE_NO_WINDOW; this file also hides its own.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _hide_console() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        u = ctypes.windll.user32
        k.GetConsoleWindow.restype = ctypes.c_void_p
        u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        hwnd = k.GetConsoleWindow()
        if hwnd:
            u.ShowWindow(hwnd, 0)
    except Exception:
        pass


def _log(path: str, line: str) -> None:
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), line))
    except OSError:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(prog="ward_stub")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--bridge-url", default="http://127.0.0.1:1")
    ap.add_argument("--parent-pid", type=int, default=0)
    args = ap.parse_args()
    _hide_console()

    unhealthy_file = os.environ.get("WARD_UNHEALTHY_FILE", "")
    log_path = os.environ.get("WARD_LOG", "")
    crash_after = os.environ.get("WARD_CRASH_AFTER_S", "")
    spawn_child = os.environ.get("WARD_SPAWN_CHILD", "0") == "1"
    child_pid_file = os.environ.get("WARD_CHILD_PID_FILE", "")

    # REAL parent-pid watchdog (orphan protection under test).
    if args.parent_pid > 0:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            from u0_parent_watchdog import start_parent_watchdog  # real module
            start_parent_watchdog(
                args.parent_pid,
                interval_s=1.0,
                logger=lambda m: _log(log_path, "watchdog: " + m),
            )
        except Exception as exc:  # noqa: BLE001
            _log(log_path, "watchdog_start_failed: %r" % (exc,))

    child = None
    if spawn_child:
        try:
            code = "import time;time.sleep(9999)"
            child = subprocess.Popen(
                [sys.executable, "-c", code],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_NO_WINDOW,
            )
            if child_pid_file:
                with open(child_pid_file, "w", encoding="utf-8") as fh:
                    fh.write(str(child.pid))
            _log(log_path, "spawned_child pid=%d" % child.pid)
        except Exception as exc:  # noqa: BLE001
            _log(log_path, "spawn_child_failed: %r" % (exc,))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):  # silence default logging
            return

        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:
                pass

        def do_GET(self):  # noqa: N802
            path = self.path.split("?")[0]
            unhealthy = bool(unhealthy_file) and os.path.exists(unhealthy_file)
            if path == "/healthz":
                self._send(503 if unhealthy else 200, {"ok": not unhealthy})
            elif path == "/api/summary":
                if unhealthy:
                    self._send(503, {"ok": False, "state": "unhealthy"})
                else:
                    self._send(200, {"ok": True, "ts": time.time(),
                                     "pid": os.getpid()})
            elif path == "/api/hsg/snapshot":
                self._send(200, {"bridge_url": args.bridge_url,
                                 "pid": os.getpid()})
            else:
                self._send(404, {"ok": False, "error": "not_found"})

    server = None
    last_exc = None
    for _attempt in range(40):  # bounded bind retry (~4s) absorbs post-kill port-free delay
        try:
            server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
            break
        except OSError as exc:
            last_exc = exc
            time.sleep(0.1)
    if server is None:
        _log(log_path, "bind_failed port=%d err=%r" % (args.port, last_exc))
        return 3

    _log(log_path, "ward_up port=%d pid=%d parent=%d" % (
        args.port, os.getpid(), args.parent_pid))

    stop = threading.Event()

    def _heartbeat():
        i = 0
        while not stop.is_set():
            if log_path:
                _log(log_path, "heartbeat i=%d rss_note=ok" % i)
            i += 1
            # self-check crash-after
            if crash_after:
                try:
                    if float(crash_after) > 0 and i == 1:
                        deadline = time.time() + float(crash_after)
                        stop.wait(max(0.0, deadline - time.time()))
                        _log(log_path, "crash_after_triggered")
                        os._exit(1)
                except ValueError:
                    pass
            stop.wait(2.0)

    t = threading.Thread(target=_heartbeat, daemon=True)
    t.start()
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        try:
            server.server_close()
        except Exception:
            pass
        if child is not None:
            try:
                child.kill()
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
