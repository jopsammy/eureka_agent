# -*- coding: utf-8 -*-
"""F20: 手动复现桥启动（strict+8770+kernel4096），捕获全输出，观察 40s。
不停 F17；不杀任何现有进程；只起一个桥并观察。健康则留在岗（作为共享桥恢复）。"""
import os
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"d:\eureka_agent"
BRIDGE_CWD = os.path.join(ROOT, "modules", "模块0_核适配层")
LOG = os.path.join(ROOT, "test_reports", "f20_live", "env", "bridge_repro_stderr.log")
OUT = open(LOG, "wb")
env = dict(os.environ)
env["PYTHONPATH"] = os.path.join(ROOT, "modules")
env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:4096"
env["EUREKA_KERNEL_PORT"] = "4096"
env["EUREKA_BRIDGE_HOST"] = "127.0.0.1"
env["EUREKA_BRIDGE_PORT"] = "8770"
env["EUREKA_BRIDGE_BIND_MODE"] = "strict"
NO_WINDOW = 0x08000000
DETACHED = 0x00000008 | 0x00000200 | 0x01000000
p = subprocess.Popen([sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
                     cwd=BRIDGE_CWD, env=env, stdout=OUT, stderr=subprocess.STDOUT,
                     creationflags=DETACHED | NO_WINDOW, close_fds=True)
print("bridge pid", p.pid)
for i in range(40):
    time.sleep(1)
    rc = p.poll()
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=2) as r:
            h = r.status
    except Exception:
        h = None
    if rc is not None:
        print("DIED rc=%s after %ss healthz=%s" % (rc, i + 1, h))
        break
    if i % 5 == 4:
        print("alive %ss healthz=%s" % (i + 1, h))
else:
    print("ALIVE at 40s healthz=%s" % h)
OUT.flush()
