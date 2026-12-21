# -*- coding: utf-8 -*-
"""f36 W4-P3｜拉起 offset-45 dev 实例（attach 共享核/桥；无可见窗；有界等待）。

- 只 spawn 本实例 launcher（start_dev.py --no-kill）；不触碰共享核 4096 / 桥 8770 / 人类 23333；
- 独立 userData 由 start_dev 落在 test_reports/instances/dev-45/；
- 代码级墙：整轮 ≤150s；stall 30s 无端口进展即停；有界轮询（无无界循环）；
- 记录 launcher PID 供 C-f36-1 停止阶段使用。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
DIR = os.path.join(ROOT, "test_reports", "f36", "w4p3")
LOG_DIR = os.path.join(DIR, "logs")
RP = os.path.join(ROOT, "test_reports", "runtime_ports_dev-45.json")
PORTS = (5218, 9378, 23378)
CREATE_NO_WINDOW = 0x08000000
WHOLE_S = 150.0
STALL_S = 30.0


def _startupinfo():
    if os.name != "nt":
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return si


def owners(port):
    try:
        raw = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
    except Exception:  # noqa: BLE001
        return []
    out = set()
    for line in raw.splitlines():
        p = line.split()
        if len(p) >= 5 and p[0] == "TCP" and p[3] == "LISTENING":
            try:
                lp = int(p[1].rsplit(":", 1)[1])
            except Exception:  # noqa: BLE001
                continue
            if lp == port:
                out.add(int(p[4]))
    return sorted(out)


def main() -> int:
    os.makedirs(LOG_DIR, exist_ok=True)
    out_path = os.path.join(LOG_DIR, "dev-45.out.log")
    err_path = os.path.join(LOG_DIR, "dev-45.err.log")
    env = os.environ.copy()
    env["EUREKA_SPECTRUM_OFFSET"] = "45"
    env.pop("EUREKA_SELF_ITERATION", None)
    env.pop("EUREKA_INSTANCE_TAG", None)
    env.pop("PYTHONUTF8", None)
    env.pop("PYTHONIOENCODING", None)

    cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"]
    out_f = open(out_path, "a", encoding="utf-8", errors="replace")
    err_f = open(err_path, "a", encoding="utf-8", errors="replace")
    out_f.write("\n===== launch dev-45 %s =====\n" % time.strftime("%Y-%m-%dT%H:%M:%S"))
    out_f.flush()
    t0 = time.monotonic()
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=out_f, stderr=err_f,
                                creationflags=CREATE_NO_WINDOW, startupinfo=_startupinfo(),
                                close_fds=True)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "reason": "spawn_failed", "error": str(exc)[:300]}))
        return 1

    rec = {"ok": False, "offset": 45, "launcher_pid": proc.pid,
           "stdout": out_path, "stderr": err_path, "cmd": cmd,
           "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(os.path.join(DIR, "launcher_pid_45.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)

    last_progress = time.monotonic()
    prev = None
    while True:
        now = time.monotonic()
        if now - t0 > WHOLE_S:
            rec.update({"ok": False, "reason": "whole_deadline_exceeded",
                        "elapsed_s": round(now - t0, 1)})
            break
        live = {p: owners(p) for p in PORTS}
        rp_ok = os.path.isfile(RP)
        ready = bool(live[5218]) and bool(live[9378]) and bool(live[23378]) and rp_ok
        state = (json.dumps({k: bool(v) for k, v in live.items()}), rp_ok)
        if state != prev:
            prev = state
            last_progress = now
        if ready:
            rec.update({"ok": True, "reason": "ready", "elapsed_s": round(now - t0, 1),
                        "ports_live": {str(k): v for k, v in live.items()}, "runtime_ports": rp_ok})
            break
        if proc.poll() is not None and not ready:
            rec.update({"ok": False, "reason": "launcher_exited", "elapsed_s": round(now - t0, 1),
                        "exit_code": proc.returncode, "ports_live": {str(k): v for k, v in live.items()}})
            break
        if now - last_progress > STALL_S:
            rec.update({"ok": False, "reason": "stall_no_port_progress",
                        "elapsed_s": round(now - t0, 1), "ports_live": {str(k): bool(v) for k, v in live.items()}})
            break
        time.sleep(2.0)

    with open(os.path.join(DIR, "launch_45.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if rec.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
