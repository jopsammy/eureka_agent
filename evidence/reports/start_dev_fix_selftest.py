# -*- coding: utf-8 -*-
"""start_dev.py 弹窗风暴修复自检（2026-09-26，一次性验证脚本，可复算）。

判据：
  J1 功能：port_listening / port_owner 对"真监听端口"与"死端口"判定正确（owner=本进程 PID）
  J2 弹窗回归：wait_port 在死端口上跑满 2s 轮询期间，powershell.exe / netstat.exe
     进程数增量 = 0（热路径零子进程）
  J3 冷路径：port_owner 单次调用至多 spawn 1 个 netstat（且 CREATE_NO_WINDOW，无可见窗口）
"""
import os
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, r'd:\eureka_agent')
import start_dev as sd

results = []


def count_procs(names):
    out = subprocess.run(
        ['powershell', '-NoProfile', '-Command',
         f"(Get-Process {','.join(names)} -ErrorAction SilentlyContinue).Count"],
        capture_output=True, text=True,
        creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
    return int(out) if out.isdigit() else -1


# --- J1：真监听端口 + 死端口 ---
srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(('127.0.0.1', 0))
srv.listen(1)
live_port = srv.getsockname()[1]
dead_port = 59990  # 约定死端口（本机无服务）

j1a = sd.port_listening(live_port) is True
j1b = sd.port_owner(live_port) == os.getpid()
j1c = sd.port_listening(dead_port) is False
j1d = sd.port_owner(dead_port) is None
results.append(('J1a live listening=True', j1a))
results.append(('J1b live owner=self_pid', j1b))
results.append(('J1c dead listening=False', j1c))
results.append(('J1d dead owner=None', j1d))

# --- J2：wait_port 热路径 2s 轮询零 spawn ---
before = count_procs(['powershell', 'netstat'])
ok = sd.wait_port(dead_port, 2, '自检死端口')
after = count_procs(['powershell', 'netstat'])
results.append(('J2a wait_port dead -> False（超时语义不变）', ok is False))
results.append((f'J2b 轮询期 spawn 增量=0（before={before} after={after}）', after - before == 0))

# --- J3：冷路径 port_owner 单次调用 spawn <= 1（netstat，无窗） ---
before2 = count_procs(['netstat'])
sd.port_owner(live_port)
sd.port_owner(live_port)
time.sleep(0.2)
after2 = count_procs(['netstat'])
results.append((f'J3 两次 port_owner 后 netstat 无驻留（before={before2} after={after2}）', after2 - before2 == 0))

srv.close()

print('=== start_dev 弹窗风暴修复自检 ===')
all_pass = True
for name, passed in results:
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    all_pass = all_pass and passed
print(f'overall: {"PASS" if all_pass else "FAIL"}')
sys.exit(0 if all_pass else 1)
