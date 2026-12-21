#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f29 WP4 通道 B：offset 21 dev 启动器（无窗）。

为何不直接用 `start_dev.py --no-kill`：
- dev-22（他支线，api 23355）在飞；start_dev 的 api 候选 = (23354, 23355)，
  见 23355 被占即退出 --no-kill；不带 --no-kill 会清场 23355 = 误杀他支线，禁止。
- 本脚本复用 `start_dev.build_instance_env(False)` 生成**同源** env（不改 start_dev），
  仅跳过端口占用清场，直接以 electron-vite 拉起 dev（无窗）。
"""

import io
import os
import subprocess
import sys

ROOT = r"d:\eureka_agent"
BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "wp4_dev21_stdout.log")
PID = os.path.join(BASE, "wp4_dev21_launcher.pid")


def main() -> int:
    sys.path.insert(0, ROOT)
    import start_dev  # noqa: E402 —— 只读复用 env 构建

    start_dev.LOG_FILE = LOG
    os.environ["EUREKA_SPECTRUM_OFFSET"] = "21"
    env, ports, tag, offset, rp_path = start_dev.build_instance_env(False)
    env["ELECTRON_NO_ATTACH_CONSOLE"] = "1"

    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0

    electron_vite = os.path.join(
        start_dev.CHERRY_DIR, "node_modules", "electron-vite", "bin", "electron-vite.js")
    fh = io.open(LOG, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [start_dev.NODE, electron_vite, "dev"],
        cwd=start_dev.CHERRY_DIR,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=fh,
        stderr=subprocess.STDOUT,
        creationflags=start_dev._NO_WINDOW,
        startupinfo=startupinfo,
    )
    with io.open(PID, "w", encoding="utf-8") as f:
        f.write(str(proc.pid))
    print(proc.pid)
    print("ports=%r tag=%s offset=%s rp=%s" % (ports, tag, offset, rp_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
