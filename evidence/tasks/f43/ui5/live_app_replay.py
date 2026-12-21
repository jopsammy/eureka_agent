"""f43 ui5 — real-app replay check (compact splash against a *real recorded* run).

Spawns the product entry ``startup_ui/run.py`` against a real recorded runtime
event file (``chatbox_ready`` at 2088ms), finds its real window, and pins:
centred, compact (~480x78 physical @1.5 DPI), auto-closes after ``chatbox_ready``.
Captures a live "就绪" frame into ``frames/live_ready.png``.

Never starts/stops dev, kernel, bridge or Cherry.

Usage::

    python test_reports/f43/ui5/live_app_replay.py
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import pathlib
import subprocess
import sys
import threading
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
EVENTS = REPO / "test_reports/instances/dev-default/runtime/main@20261204T042842Z-15868.jsonl"
OUT = REPO / "test_reports/f43/ui5"
FRAMES = OUT / "frames"
GRACE_MS = 500
WATCHDOG_S = 45.0
_done = threading.Event()


def _watchdog() -> None:
    if not _done.wait(WATCHDOG_S):
        os._exit(124)


user32 = ctypes.windll.user32


def _enable_dpi_awareness() -> None:
    # Match the child's per-monitor DPI awareness so EnumWindows/ImageGrab use
    # physical pixels (otherwise the capture bbox is virtualised and misses).
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


_enable_dpi_awareness()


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
            found.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
            return False
        return True

    user32.EnumWindows(proc(cb), 0)
    return found


def main() -> int:
    if not EVENTS.exists():
        print("BLOCKED: real event file missing:", EVENTS)
        return 3
    (OUT).mkdir(parents=True, exist_ok=True)
    FRAMES.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_watchdog, daemon=True).start()

    exe = sys.executable
    cand = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if os.path.exists(cand):
        exe = cand
    cmd = [
        exe, str(REPO / "modules/模块0_核适配层/startup_ui/run.py"),
        "--events", str(EVENTS),
        "--tag", "ui5-splash",
        "--grace-ms", str(GRACE_MS),
        "--no-single-instance",
        "--always-on-top",
        "--observe-out", str(OUT / "_live_obs.json"),
    ]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    started = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=str(REPO), env=env)
    shot: dict = {"pid": proc.pid, "png": None, "found": False}
    try:
        rect = None
        deadline = time.monotonic() + 8.0
        while time.monotonic() < deadline and rect is None and proc.poll() is None:
            rects = find_windows(proc.pid)
            if rects:
                rect = rects[0]
                break
            time.sleep(0.02)
        if rect is not None:
            shot["found"] = True
            shot["rect_xywh"] = list(rect)
            x, y, w, h = rect
            # Wait past the ~220ms fade-in so the opaque splash (not the desktop
            # showing through the translucent entrance) is captured.
            time.sleep(0.3)
            if rect in find_windows(proc.pid):
                try:
                    from PIL import ImageGrab

                    img = ImageGrab.grab(bbox=(x, y, x + w, y + h)).convert("RGB")
                    png = FRAMES / "live_window.png"
                    img.save(png)
                    shot["png"] = str(png)
                except Exception as exc:  # pragma: no cover
                    shot["capture_error"] = f"{type(exc).__name__}: {exc}"
        try:
            code = proc.wait(timeout=12)
        except subprocess.TimeoutExpired:
            proc.terminate()
            code = "timeout-terminated"
        elapsed_ms = int((time.monotonic() - started) * 1000)
        shot["exit_code"] = code
        shot["elapsed_ms"] = elapsed_ms
        shot["auto_closed"] = code == 0 and elapsed_ms <= GRACE_MS + 8000
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        shot["screen"] = [sw, sh]
        if rect is not None:
            x, y, w, h = rect
            shot["centered"] = (
                abs((x + w / 2) - sw / 2) <= 4 and abs((y + h / 2) - sh / 2) <= 4
            )
            shot["compact"] = w <= 520 and h <= 100
        shot["ok"] = bool(
            shot.get("found") and shot.get("auto_closed")
            and shot.get("centered") and shot.get("compact")
        )
        (OUT / "live_replay.json").write_text(
            json.dumps(shot, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(shot, ensure_ascii=False, indent=2))
        return 0 if shot["ok"] else 1
    finally:
        if proc.poll() is None:
            proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
