#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7G-1 TUI verify: launch eureka-tui against 8770, inject /sessions, assert list.

Uses pywinpty (ConPTY, headless). Time wall Deadline(45s) + hard watchdog -> exit 124.
Closes the TUI process by its own PID in finally.
"""
from __future__ import annotations

import os
import re
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "_harness"))
sys.path.insert(0, HARNESS)
import deadline  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TUI_EXE = r"D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe"
BRIDGE = "http://127.0.0.1:8770"
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\x1b[@-Z\\-_]")


class Reader(threading.Thread):
    def __init__(self, proc):
        super().__init__(daemon=True)
        self.proc = proc
        self.buf = bytearray()
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def run(self):
        while not self._stop.is_set():
            try:
                chunk = self.proc.read(4096)
            except Exception:
                break
            if not chunk:
                break
            if isinstance(chunk, str):
                chunk = chunk.encode("utf-8", "replace")
            with self._lock:
                self.buf.extend(chunk)

    def snapshot(self):
        with self._lock:
            return bytes(self.buf)

    def stop(self):
        self._stop.set()


def screen_text(raw):
    text = raw.decode("utf-8", "replace")
    text = ANSI.sub("", text)
    text = text.replace("\r", "")
    return text


def main(d: "deadline.Deadline"):
    import winpty
    print("pid=%d" % os.getpid())
    if not os.path.isfile(TUI_EXE):
        print("TUI_RESULT=BLOCKED")
        print("reason=tui_exe_missing:%s" % TUI_EXE)
        sys.exit(2)

    proc = winpty.PtyProcess.spawn([TUI_EXE, "--bridge", BRIDGE], dimensions=(45, 150))
    reader = Reader(proc)
    reader.start()
    child_pid = None
    try:
        child_pid = proc.pid if hasattr(proc, "pid") else proc.fileno()
    except Exception:
        pass
    print("tui_spawned_alive=%s tui_pid=%s" % (proc.isalive(), child_pid))
    d.check()

    try:
        # wait for first render / SSE connect
        d.sleep(3.0)
        proc.write("/sessions")
        d.sleep(0.6)
        proc.write("\r")
        d.sleep(3.5)
        d.check()
        raw = reader.snapshot()
        text = screen_text(raw)
        has_list = "会话列表" in text
        has_ok_src = "桥+本地索引" in text
        has_err = ("桥拉取失败" in text or "会话列表解析失败" in text
                   or "桥不可用" in text or "请求超时" in text or "传输错误" in text)
        # a populated list must show numbered rows ("1. ")
        row_ok = bool(re.search(r"\b1\.\s", text))
        print("has_list_header=%s src_ok=%s has_fetch_error=%s has_row1=%s"
              % (has_list, has_ok_src, has_err, row_ok))
        # dump the modal region for the report
        idx = text.find("会话列表")
        print("modal_region=%r" % (text[idx:idx + 400] if idx >= 0 else text[-600:]))
        ok = has_list and has_ok_src and (not has_err) and row_ok
        print("TUI_RESULT=%s" % ("PASS" if ok else "FAIL"))
        if not ok:
            sys.exit(2)
    finally:
        # close by PID (own process only)
        try:
            if proc.isalive():
                proc.terminate()
                d2 = time.time() + 3.0
                while time.time() < d2 and proc.isalive():
                    time.sleep(0.1)
                if proc.isalive():
                    proc.kill()
        except Exception:
            pass
        reader.stop()
        alive_after = False
        try:
            alive_after = proc.isalive()
        except Exception:
            pass
        print("tui_alive_after_close=%s" % alive_after)
    print("SUMMARY=%s" % deadline.json_dumps(d.summary()))


if __name__ == "__main__":
    d = deadline.Deadline(45.0, label="tui-verify", iterations_cap=200)
    try:
        deadline.run_with_wall(lambda: main(d), 60.0, hard_exit=True, exit_code=124,
                               label="tui-verify-hardwall")
    except SystemExit:
        raise
    except Exception:
        print("TUI_RESULT=FAIL")
        traceback.print_exc()
        sys.exit(3)
    finally:
        print("wall_ms=%.1f iterations=%d" % (d.wall_ms(), d.iterations))
