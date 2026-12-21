#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SUPPLEMENTARY (component-level) check for f42 7D-4:

The live kernel on 23336 has zero sessions, so the live run only exercises the
empty-list path. This script feeds the *shipped* eureka-tui.exe the EXACT new
bridge envelope -- `{"data":{"sessions":[...], "next_cursor":null, ...}}` --
through a local synthetic server (127.0.0.1:0) and asserts the row renders.

It is NOT the real bridge/kernel chain; it only answers: "does the shipped TUI
parse the new `/api/session` projection (data.sessions + id/title)?".

Discipline: code-level wall (<=90s), bounded loops, TUI killed by PID, server
closed in finally. Writes only under test_reports/f42/wiring/.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
F42 = ROOT / "test_reports" / "f42"
EXE = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
TS = time.strftime("%Y%m%d_%H%M%S")
EV = F42 / "wiring" / "evidence" / ("live_list_nonempty_" + TS)
WHOLE_S = 90.0

sys.path.insert(0, str(F42))
sys.path.insert(0, str(F42 / "mdlt"))
from _harness.deadline import Deadline, run_with_wall, elapsed_ms  # noqa: E402
from harness.pty_driver import PtyDriver, terminate_pid  # noqa: E402

MARK = "F42RAWMARK"
ROW = {
    "id": "ses_f42probe",
    "session_id": "ses_f42probe",
    "title": MARK,
    "parent_id": None,
    "parentID": None,
    "created_at": 1795760000000,
    "updated_at": 1795760001000,
    "state": "idle",
    "agent": "eureka",
}
PAYLOAD = {"data": {"sessions": [ROW], "next_cursor": None,
                    "truncated": False, "source": "kernel:/session"}}

_STATE = {"driver": None, "httpd": None, "stop": threading.Event()}


def _cleanup():
    drv = _STATE.get("driver")
    if drv is not None:
        try:
            drv.close(ctrl_c=True, grace_ms=1200)
        except Exception:  # noqa: BLE001
            pass
        if getattr(drv, "pid", None):
            terminate_pid(drv.pid)
    _STATE["stop"].set()
    h = _STATE.get("httpd")
    if h is not None:
        try:
            h.shutdown()
        except Exception:  # noqa: BLE001
            pass
        try:
            h.server_close()
        except Exception:  # noqa: BLE001
            pass


def _emergency():
    drv = _STATE.get("driver")
    if drv is not None and getattr(drv, "pid", None):
        terminate_pid(drv.pid)
    _STATE["stop"].set()


def start_server():
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            return

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:  # noqa: BLE001
                pass

        def do_GET(self):
            p = self.path.split("?", 1)[0].rstrip("/")
            if p == "/healthz":
                self._json({"ok": True, "data": {"pid": 0, "kernelChannel": "up"}})
                return
            if p in ("/api/session", "/session"):
                self._json(PAYLOAD)
                return
            if p.startswith("/api/event"):
                self._sse()
                return
            self._json({"error": "not_found", "path": p}, 404)

        def _sse(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                self.wfile.write(b"retry: 1000\n\n")
                self.wfile.flush()
            except Exception:  # noqa: BLE001
                return
            while not _STATE["stop"].is_set():
                try:
                    self.wfile.write(b": ka\n\n")
                    self.wfile.flush()
                except Exception:  # noqa: BLE001
                    return
                time.sleep(0.4)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
    httpd.daemon_threads = True
    httpd.handle_error = lambda *a, **k: None  # type: ignore
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    _STATE["httpd"] = httpd
    url = "http://127.0.0.1:%d" % httpd.server_address[1]
    print("[nonempty] synth server pid=%d url=%s" % (__import__("os").getpid(), url), flush=True)
    return url


def main():
    EV.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    res = {"run": TS, "exe": str(EXE), "marker": MARK, "payload": PAYLOAD,
           "verdict": "UNDECIDABLE", "checks": []}
    url = start_server()
    res["server_url"] = url
    if not EXE.is_file():
        res["checks"].append({"check": "exe", "ok": False})
        res["verdict"] = "BLOCKED"
        return _finish(res, t0)
    drv = PtyDriver(str(EXE), args="--bridge " + url, cols=120, rows=40,
                    startup_ms=1600, deadline_s=45)
    _STATE["driver"] = drv
    ok = drv.start()
    res["checks"].append({"check": "tui_spawn", "ok": bool(ok), "pid": drv.pid,
                          "error": drv.error})
    if not ok:
        res["verdict"] = "BLOCKED"
        return _finish(res, t0)

    drv.send_text("/sessions")
    drv.send_key("Enter")

    d = Deadline(8.0, "wait-row", iterations_cap=200)
    found = False
    scr = drv.snapshot()
    try:
        while not d.expired():
            d.tick()
            drv.pump(60)
            scr = drv.snapshot()
            if scr.find(MARK) is not None:
                found = True
                break
            d.sleep(0.05)
    except Exception:  # noqa: BLE001
        pass
    # settle
    drv.pump(300)
    scr = drv.snapshot()
    res["frames"] = {
        "found_marker": found,
        "marker_pos": scr.find(MARK),
        "empty_state": scr.find("尚无会话"),
        "list_title": scr.find("会话列表"),
        "src_label_local": scr.find("本地会话索引"),
        "src_label_bridge": scr.find("桥+本地索引"),
    }
    (EV / "frames").mkdir(parents=True, exist_ok=True)
    (EV / "frames" / "nonempty_after_sessions.txt").write_text(scr.render(), encoding="utf-8")
    ok_row = found
    res["checks"].append({"check": "row_rendered", "ok": ok_row, **res["frames"]})
    res["verdict"] = "PASS" if ok_row else "FAIL"
    return _finish(res, t0)


def _finish(res, t0):
    _cleanup()
    res["deadline_s"] = WHOLE_S
    res["wall_ms"] = elapsed_ms(t0)
    (EV / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    print(json.dumps({"verdict": res["verdict"], "wall_ms": res["wall_ms"],
                      "evidence": str(EV),
                      "checks": res.get("checks")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run_with_wall(main, WHOLE_S, hard_exit=True, exit_code=124,
                                       label="nonempty", on_timeout=_emergency))
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        _emergency()
        print(json.dumps({"verdict": "UNDECIDABLE", "crash": repr(e)}, ensure_ascii=False))
        raise SystemExit(2)
