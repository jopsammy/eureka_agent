# f13 统一 MDLT 批 · 核拉起器（复刻 b1_kernel_launch.py = spawnKernel 生产同款语义）
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

OUT = Path(r"d:/eureka_agent/test_reports/f13_t9mdlt_kernel_launch.json")
BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
DETACHED = 0x00000008 | 0x00000200

env = dict(os.environ)
for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    env.pop(key, None)
env["NO_PROXY"] = "*"
env["OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS"] = "true"

log = open(r"d:\eureka_agent\test_reports\f13_t9mdlt_kernel_stdout.log", "a", encoding="utf-8")
proc = subprocess.Popen(
    [BIN, "serve", "--port", "4096"],
    cwd=r"D:\eureka_agent",
    stdout=log,
    stderr=subprocess.STDOUT,
    creationflags=DETACHED,
    close_fds=True,
    env=env,
)

deadline = time.time() + 60
healthy = False
while time.time() < deadline:
    try:
        with urllib.request.urlopen("http://127.0.0.1:4096/api/health", timeout=3) as resp:
            if resp.status == 200:
                healthy = True
                break
    except Exception:
        pass
    time.sleep(1)

rec = {
    "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "component": "opencode kernel (serve --port 4096)",
    "pid": proc.pid,
    "healthy": healthy,
    "phase": "f13_unified_mdlt_kernel_launch",
}
OUT.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
print("kernel pid=", proc.pid, "healthy=", healthy)
sys.exit(0 if healthy else 1)
