# f13-infra-sweep 统一 MDLT 批 —— dev 启动器（先例 b1_launch_dev.py 形态）
# DETACHED_PROCESS + CREATE_NEW_PROCESS_GROUP + PYTHONIOENCODING=utf-8
# 起停进程授权在案（B3/B4 前置裁决）
import json
import os
import subprocess
import time
from pathlib import Path

OUT = Path(r"d:/eureka_agent/test_reports/f13_t9mdlt_dev_launch.json")
DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

env = dict(os.environ)
env["PYTHONIOENCODING"] = "utf-8"

log = open(r"d:\eureka_agent\test_reports\start_dev_stdout.log", "a", encoding="utf-8")
proc = subprocess.Popen(
    ["python", r"d:\eureka_agent\start_dev.py"],
    cwd=r"d:\eureka_agent",
    stdout=log,
    stderr=subprocess.STDOUT,
    creationflags=DETACHED,
    close_fds=True,
    env=env,
)
rec = {
    "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "pid": proc.pid,
    "phase": "f13_unified_mdlt_launch",
    "note": "统一 MDLT 窗口批（E18/E19/E21 通道B + 模块8 dist 重建）。"
            "环境四件全 10061 不在位，按授权重启 dev 全套（start_dev.py 含 bridge_guardian）。",
}
OUT.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
print("launched pid=", proc.pid)
