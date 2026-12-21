#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7L-1 TUI smoke: /sessions list + /models static catalogue, then close by PID.

Headless ConPTY (pywinpty). Time wall: inner Deadline(60s) + hard run_with_wall(90s).
Own PID only in finally (no tree kill, no name matching). Read-only against 8770.
"""
from __future__ import annotations

import json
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
TS = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(r"D:\eureka_agent", "test_reports", "f42", "wiring", "evidence",
                   "tui_smoke_7l1_" + TS)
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


def plain(raw):
    text = raw.decode("utf-8", "replace")
    text = ANSI.sub("", text)
    return text.replace("\r", "")


def main(d: "deadline.Deadline"):
    import winpty
    print("pid=%d" % os.getpid())
    os.makedirs(OUT, exist_ok=True)
    if not os.path.isfile(TUI_EXE):
        print("TUI_RESULT=BLOCKED")
        print("reason=tui_exe_missing:%s" % TUI_EXE)
        sys.exit(2)

    proc = winpty.PtyProcess.spawn([TUI_EXE, "--bridge", BRIDGE], dimensions=(50, 160))
    reader = Reader(proc)
    reader.start()
    tui_pid = None
    try:
        tui_pid = proc.pid
    except Exception:
        pass
    result = {"tui_pid": tui_pid, "bridge": BRIDGE, "exe": TUI_EXE, "phases": {}}
    print("tui_pid=%s alive=%s" % (tui_pid, proc.isalive()))
    d.check()

    try:
        d.sleep(4.0)
        base = len(reader.snapshot())

        # ---- /sessions ----
        proc.write("/sessions")
        d.sleep(0.6)
        proc.write("\r")
        d.sleep(3.5)
        d.check()
        raw1 = reader.snapshot()
        seg1 = plain(raw1[base:])
        with open(os.path.join(OUT, "frame_sessions.txt"), "w", encoding="utf-8") as fh:
            fh.write(seg1)
        # Row predicate must tolerate ConPTY box-drawing glyphs prepended to the line
        # (first probe run used ``^\s*1\.`` and false-negatived on "││▸  1. eureka").
        row_nums = sorted({int(n) for n in re.findall(r"(?<![\d.])([1-9]\d*)\.\s*eureka", seg1)})
        p_sessions = {
            "header_ok": "会话列表" in seg1,
            "src_ok": "会话列表[桥+本地索引]" in seg1,
            "fetch_error": ("桥拉取失败" in seg1 or "会话列表解析失败" in seg1
                            or "请求超时" in seg1 or "传输错误" in seg1),
            "row_nums": row_nums,
            "row1_ok": bool(row_nums) and row_nums[0] == 1 and len(row_nums) >= 2,
        }
        idx = seg1.find("会话列表")
        p_sessions["region"] = seg1[idx:idx + 400] if idx >= 0 else seg1[-400:]
        result["phases"]["sessions"] = p_sessions
        print("sessions=%s" % json.dumps(p_sessions, ensure_ascii=False)[:700])
        d.check()

        # ---- close modal, open /models ----
        proc.write("\x1b")
        d.sleep(0.5)
        base2 = len(reader.snapshot())
        proc.write("/models")
        d.sleep(0.6)
        proc.write("\r")
        d.sleep(2.5)
        d.check()
        seg2 = plain(reader.snapshot()[base2:])
        with open(os.path.join(OUT, "frame_models.txt"), "w", encoding="utf-8") as fh:
            fh.write(seg2)
        p_models = {
            "header_ok": "模型目录" in seg2,
            "static_caveat": "试用期静态" in seg2,
            "deepseek_flash": "deepseek-flash" in seg2,
        }
        idx2 = seg2.find("模型目录")
        p_models["region"] = seg2[idx2:idx2 + 400] if idx2 >= 0 else seg2[-400:]
        result["phases"]["models"] = p_models
        print("models=%s" % json.dumps(p_models, ensure_ascii=False)[:700])

        ok = (all(p_sessions[k] for k in ("header_ok", "src_ok", "row1_ok"))
              and not p_sessions["fetch_error"]
              and all(p_models[k] for k in ("header_ok", "static_caveat", "deepseek_flash")))
        result["TUI_RESULT"] = "PASS" if ok else "FAIL"
        print("TUI_RESULT=%s" % result["TUI_RESULT"])
        if not ok:
            sys.exit(2)
    finally:
        alive_before = None
        try:
            alive_before = proc.isalive()
        except Exception:
            pass
        try:
            if proc.isalive():
                proc.terminate()
                t_end = time.time() + 3.0
                while time.time() < t_end and proc.isalive():
                    time.sleep(0.1)
                if proc.isalive():
                    proc.kill()
        except Exception:
            pass
        reader.stop()
        alive_after = None
        try:
            alive_after = proc.isalive()
        except Exception:
            pass
        result["close"] = {"pid": tui_pid, "alive_before": alive_before, "alive_after": alive_after}
        result["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with open(os.path.join(OUT, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        print("tui_closed pid=%s alive_after=%s" % (tui_pid, alive_after))
        print("EVIDENCE_DIR=%s" % OUT)


if __name__ == "__main__":
    d = deadline.Deadline(60.0, label="tui-smoke-7l1", iterations_cap=200)
    try:
        deadline.run_with_wall(lambda: main(d), 90.0, hard_exit=True, exit_code=124,
                               label="tui-smoke-7l1-hardwall")
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        print("TUI_RESULT=FAIL")
        traceback.print_exc()
        sys.exit(3)
    finally:
        print("wall_ms=%.1f iterations=%d" % (d.wall_ms(), d.iterations))
