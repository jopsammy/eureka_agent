#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ui_snapshot_conpty.py -- real headless-ConPTY screen captures at 80x24 & 140x40.

Saves de-ANSI text to test_reports/f42/evidence/UI_SNAPSHOTS/. Startup at both
sizes; one real conversation at 140x40 then resize to 80x24 + PageUp scroll.
Operational evidence, not closure. Cleans up its own PTY pid.
"""
import ctypes
import json
import os
import re
import sys
import time
from ctypes import wintypes

import winpty

EXE = r"D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe"
BRIDGE = "http://127.0.0.1:8770"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "UI_SNAPSHOTS")
PROCESS_TERMINATE = 0x0001
_RE_OSC = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
_RE_CSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_RE_ESC2 = re.compile(r"\x1b[@-Z\\-_]")


def strip_ansi(s):
    s = _RE_OSC.sub("", s)
    s = _RE_CSI.sub("", s)
    s = _RE_ESC2.sub("", s)
    return s.replace("\r\n", "\n").replace("\r", "\n")


def terminate_pid(pid):
    if not pid:
        return False
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        h = k.OpenProcess(PROCESS_TERMINATE, False, int(pid))
        if not h:
            return False
        ok = bool(k.TerminateProcess(h, 1))
        k.CloseHandle(h)
        return ok
    except Exception:
        return False


class Drv:
    def __init__(self, cols, rows, args, startup_ms=2200):
        self.buf = []
        self.pty = winpty.PTY(cols, rows, backend=winpty.Backend.ConPTY)
        self.pid = None
        if not self.pty.spawn(EXE, args):
            raise RuntimeError("spawn failed")
        self.pid = self.pty.pid
        time.sleep(startup_ms / 1000.0)
        self.pump(1.2, quiet=0.2)

    def pump(self, total_s, quiet=0.2):
        end = time.time() + total_s
        last = time.time()
        while time.time() < end:
            try:
                d = self.pty.read(blocking=False)
            except Exception:
                break
            if d:
                self.buf.append(d)
                last = time.time()
            else:
                if time.time() - last >= quiet:
                    break
                time.sleep(0.03)

    def write(self, s, delay=0.006):
        if not self.alive():
            return
        for ch in s:
            try:
                self.pty.write(ch)
            except Exception:
                return
            if delay:
                time.sleep(delay)

    def seq(self, s):
        if self.alive():
            try:
                self.pty.write(s)
            except Exception:
                pass

    def alive(self):
        try:
            return self.pty.isalive()
        except Exception:
            return False

    def text(self):
        return strip_ansi("".join(self.buf))

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        t = self.text()
        with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8", newline="") as f:
            f.write(t)
        return {"name": name, "len": len(t), "has_repl": "\ufffd" in t}

    def close(self):
        try:
            if self.alive():
                terminate_pid(self.pid)
                for _ in range(60):
                    if not self.alive():
                        break
                    self.pump(0.02)
        except Exception:
            pass
        try:
            self.pty.cancel_io()
        except Exception:
            pass


def startup(cols, rows, name):
    r = {"case": name}
    d = Drv(cols, rows, "--bridge " + BRIDGE)
    try:
        r.update(d.save(name))
        t = d.text()
        r["has_eureka"] = "eureka" in t
        r["has_follow"] = "FOLLOW" in t
    finally:
        d.close()
    return r


def conversation():
    r = {"case": "conversation"}
    d = Drv(140, 40, "--bridge " + BRIDGE)
    try:
        prompt = "Reply with exactly these four digits with no spaces and nothing else: 4 2 4 2"
        d.write(prompt)
        d.pump(0.3)
        d.seq("\r")
        saw = False
        end = time.time() + 50
        while time.time() < end:
            d.pump(0.5, quiet=0.2)
            if "4242" in d.text():
                saw = True
                d.pump(2.0, quiet=0.6)
                break
        r["saw_mark"] = saw
        r["saw_streaming"] = "streaming" in d.text()
        r.update(d.save("04_conversation_140x40_conpty"))
        # resize to 80x24 and capture, then scroll
        try:
            d.pty.set_size(80, 24)
        except Exception as e:
            r["resize_error"] = repr(e)
        d.pump(1.2, quiet=0.3)
        r.update(d.save("05_conversation_80x24_conpty"))
        d.seq("\x1b[5~")  # PageUp -> MANUAL
        d.pump(0.8)
        t = d.text()
        r["scroll_manual"] = "MANUAL" in t
        r.update(d.save("06_scrolled_80x24_conpty"))
        d.seq("\x11")
        for _ in range(80):
            d.pump(0.05)
            if not d.alive():
                break
        r["exited"] = not d.alive()
    finally:
        d.close()
    return r


def main():
    if not os.path.isfile(EXE):
        print(json.dumps({"verdict": "BLOCKED", "error": "exe missing"}))
        return 3
    results = [
        startup(80, 24, "C01_startup_80x24_conpty"),
        startup(140, 40, "C02_startup_140x40_conpty"),
        conversation(),
    ]
    json.dump(results, open(os.path.join(OUT, "conpty_snapshot_result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
