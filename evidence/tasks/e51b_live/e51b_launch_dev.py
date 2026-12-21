# -*- coding: utf-8 -*-
"""E51-b 活测：dev 启动器（E34 多开钩子版，参考 e50_launch_dev.py）。

- EUREKA_DEV_USER_DATA -> test_reports/e51_userdata（独立 userData：单例锁/ring/disk-cache 隔离）
- agents.db/config.json 已从 e57_userdata 副本就位（与 E50/E57 同源）
- stdout/stderr 落盘 e51b_live/dev_{TAG}.log；node pid 落 e51b_live/dev_{TAG}.pid
- 只启动，不清理任何他人进程（共享核 / 桥 / pid 27024 零触碰）
用法：python e51b_launch_dev.py <TAG>
"""
import os
import subprocess
import sys
from pathlib import Path

TAG = sys.argv[1] if len(sys.argv) > 1 else "run"
OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")
USER_DATA = r"d:\eureka_agent\test_reports\e51_userdata"

OUT_DIR.mkdir(parents=True, exist_ok=True)
logf = open(OUT_DIR / f"dev_{TAG}.log", "wb")

env = dict(os.environ)
env["EUREKA_DEV_USER_DATA"] = USER_DATA

proc = subprocess.Popen(
    [
        r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe",
        r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js",
        "run",
        "dev",
    ],
    cwd=r"d:\eureka_agent\cherry-studio-v1.9",
    env=env,
    stdout=logf,
    stderr=subprocess.STDOUT,
)
(OUT_DIR / f"dev_{TAG}.pid").write_text(str(proc.pid), encoding="utf-8")
print(f"launched tag={TAG} node_pid={proc.pid} log={OUT_DIR / f'dev_{TAG}.log'}")
