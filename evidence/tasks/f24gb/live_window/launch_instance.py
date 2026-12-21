# -*- coding: utf-8 -*-
"""f24/f39 多窗口 live 基建：按 offset 拉起独立 dev 实例（无可见窗）。

用途：GB-A2 / GB-B2 / GB-RT2 / f39 多实例并行时，每个窗口一个 offset。
约束（AGENTS 4.13 v46 / 4.15 / 4.16）：
- 只读 attach 共享核（4096 段）/ 共享桥（8770），不 restart / 不 kill；
- 每实例独立 userData（start_dev 自动落在 test_reports/instances/dev-<N>/）；
- 子进程一律无可见窗（CREATE_NO_WINDOW + STARTF_USESHOWWINDOW/SW_HIDE）；
- 本脚本只 spawn 自己的 launcher，不按名杀进程。

用法：
    python test_reports/f24gb/live_window/launch_instance.py --offset 46
可选：
    --require-kernel   start_dev 核不可用即 fail-loud（默认 WARN 继续，由 preflight 判定）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
LIVE_DIR = os.path.join(ROOT, "test_reports", "f24gb", "live_window")
LOG_DIR = os.path.join(LIVE_DIR, "logs")
CREATE_NO_WINDOW = 0x08000000


def _startupinfo():
    if os.name != "nt":
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return si


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--require-kernel", action="store_true")
    args = ap.parse_args()
    if args.offset <= 0:
        print(json.dumps({"ok": False, "reason": "offset must be > 0"}))
        return 2

    os.makedirs(LOG_DIR, exist_ok=True)
    tag = "dev-%d" % args.offset
    out_path = os.path.join(LOG_DIR, tag + ".out.log")
    err_path = os.path.join(LOG_DIR, tag + ".err.log")

    env = os.environ.copy()
    env["EUREKA_SPECTRUM_OFFSET"] = str(args.offset)
    env.pop("EUREKA_SELF_ITERATION", None)
    env.pop("EUREKA_INSTANCE_TAG", None)
    # 避开 agent 宿主注入的编码陷阱（STARTUP.md §二 已知坑）
    env.pop("PYTHONUTF8", None)
    env.pop("PYTHONIOENCODING", None)

    cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"]
    if args.require_kernel:
        cmd.append("--require-kernel")

    out_f = open(out_path, "a", encoding="utf-8", errors="replace")
    err_f = open(err_path, "a", encoding="utf-8", errors="replace")
    out_f.write("\n===== launch %s %s =====\n" % (tag, time.strftime("%Y-%m-%dT%H:%M:%S")))
    out_f.flush()
    try:
        proc = subprocess.Popen(
            cmd, cwd=ROOT, env=env, stdout=out_f, stderr=err_f,
            creationflags=CREATE_NO_WINDOW, startupinfo=_startupinfo(),
            close_fds=True,
        )
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "reason": "spawn_failed", "error": str(exc)[:300]}))
        return 1

    rec = {
        "ok": True,
        "offset": args.offset,
        "tag": tag,
        "launcher_pid": proc.pid,
        "stdout": out_path,
        "stderr": err_path,
        "cmd": cmd,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    pid_path = os.path.join(LIVE_DIR, "launcher_pid_%d.json" % args.offset)
    with open(pid_path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
