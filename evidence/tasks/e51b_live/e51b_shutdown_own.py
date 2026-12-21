# -*- coding: utf-8 -*-
"""E51-b 活测：只关自己启动的进程树。

- 读 dev_{TAG}.pid（e51b_launch_dev.py spawn 的 node.exe），taskkill /T /F 整树
- 关后校验「我方顺延口」（Vite+1 / API+1）释放；共享基线口（Vite/CDP/API/桥/核）仅报告不动
- E59（F14d/SB8·L1）：端口经端口谱解析，不再硬编码。
用法：python e51b_shutdown_own.py <TAG>
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

# E59：共享助手（端口谱）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "run"
OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")
pid_file = OUT_DIR / f"dev_{TAG}.pid"

if not pid_file.exists():
    print(f"no pid file for tag={TAG} (nothing of ours to stop)")
    sys.exit(0)

node_pid = pid_file.read_text(encoding="utf-8").strip()
r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)
print((r.stdout or "") + (r.stderr or ""))


def listening(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


time.sleep(8)
for port in (rp.base("vite") + 1, rp.base("api") + 1):
    print(f"port {port}: {'STILL LISTENING (check!)' if listening(port) else 'released'}")
# 共享基线口状态仅报告
for port in (rp.base("vite"), rp.base("cdp"), rp.base("api"), rp.base("bridge"), rp.base("kernel")):
    print(f"[shared, untouched] port {port}: {'LISTENING' if listening(port) else 'free'}")
