"""Non-disruptive real Tk splash auto-close check (does NOT touch Cherry/dev).

Launches the real ``startup_ui/run.py`` window against a *real recorded*
runtime event file (explicit ``--events``), captures the "就绪" splash, and
measures process lifetime to prove it auto-closes after ``chatbox_ready``
(READY_CLOSING -> dwell -> 180ms fade -> destroy).  No Cherry instance, no
kernel, no bridge, no network is started or stopped.

Usage::
    python test_reports/f43/ui4/live_splash_check.py
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"D:\eureka_agent")
EVENTS = REPO / "test_reports/instances/dev-default/runtime/main@20261204T042842Z-15868.jsonl"
OUT = REPO / "test_reports/f43/ui4"
GRACE_MS = 2500

user32 = ctypes.windll.user32


def find_windows(pid: int) -> list[tuple[int, int, int, int]]:
    found: list[tuple[int, int, int, int]] = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value != pid:
            return True
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        if r.right > r.left and r.bottom > r.top:
            found.append((r.left, r.top, r.right, r.bottom))
            return False
        return True

    user32.EnumWindows(proc(cb), 0)
    return found


def main() -> int:
    if not EVENTS.exists():
        print("BLOCKED: real event file missing:", EVENTS)
        return 3
    pyw = sys.executable
    cand = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if os.path.exists(cand):
        pyw = cand
    cmd = [
        pyw,
        str(REPO / "modules/模块0_核适配层/startup_ui/run.py"),
        "--events",
        str(EVENTS),
        "--tag",
        "ui4-splash",
        "--grace-ms",
        str(GRACE_MS),
        "--always-on-top",
    ]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    started = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=str(REPO), env=env)
    shot = {"pid": proc.pid, "png": None, "found": False, "exit_code": None}
    try:
        deadline = time.monotonic() + 8.0
        rect = None
        while time.monotonic() < deadline and rect is None and proc.poll() is None:
            rects = find_windows(proc.pid)
            if rects:
                rect = rects[0]
                break
            time.sleep(0.05)
        if rect is not None:
            shot["found"] = True
            time.sleep(0.35)  # let the ready state settle/paint
            try:
                from PIL import ImageGrab

                img = ImageGrab.grab(bbox=rect)
                png = OUT / "live_splash_ready.png"
                img.save(png)
                shot["png"] = str(png)
            except Exception as exc:  # pragma: no cover
                shot["capture_error"] = f"{type(exc).__name__}: {exc}"
        try:
            code = proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.terminate()
            code = "timeout-terminated"
        elapsed_ms = int((time.monotonic() - started) * 1000)
        shot["exit_code"] = code
        shot["elapsed_ms"] = elapsed_ms
        # Expected: started, stayed for ~grace, then auto-closed on its own.
        shot["auto_closed"] = code == 0 and GRACE_MS <= elapsed_ms <= GRACE_MS + 6000
        print(json.dumps(shot, ensure_ascii=False))
        (OUT / "live_splash_check.json").write_text(
            json.dumps(shot, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return 0 if shot["found"] and shot["auto_closed"] else 1
    finally:
        if proc.poll() is None:
            proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
