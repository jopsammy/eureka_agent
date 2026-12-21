# -*- coding: utf-8 -*-
"""E51-b 第二轮扩容实验：dev 启动器（系统级 node 版）。

背景：本机用户级 node 安装已损坏（C:\\Users\\jopsa\\AppData\\Local\\Programs\\nodejs\\node.exe
Access denied，2026-10-02 实测）。第一轮 e51b_launch_dev.py 硬编码该路径，本轮改用
系统级 node（C:\\Program Files\\nodejs，v24.11.1 + npm-cli 已验证），并把系统 node
前置进子进程 PATH（npm 脚本孙进程经 PATH 再找 node 时不致落到损坏路径）。

- EUREKA_DEV_USER_DATA -> test_reports/e51_userdata（与第一轮同 userData 谱系）
- stdout/stderr 落盘 e51b_live/dev_{TAG}.log；node pid 落 e51b_live/dev_{TAG}.pid
- 只启动，不清理任何他人进程（共享核 / 桥 / 打包版 Cherry Studio(pid 28264) 零触碰）
用法：python e51b2_launch_dev.py <TAG>
"""
import os
import subprocess
import sys
from pathlib import Path

TAG = sys.argv[1] if len(sys.argv) > 1 else "run"
OUT_DIR = Path(r"d:\eureka_agent\test_reports\e51b_live")
USER_DATA = r"d:\eureka_agent\test_reports\e51_userdata"

SYS_NODE_DIR = r"C:\Program Files\nodejs"
NODE = os.path.join(SYS_NODE_DIR, "node.exe")
NPM_CLI = os.path.join(SYS_NODE_DIR, "node_modules", "npm", "bin", "npm-cli.js")

OUT_DIR.mkdir(parents=True, exist_ok=True)
logf = open(OUT_DIR / f"dev_{TAG}.log", "wb")

env = dict(os.environ)
env["EUREKA_DEV_USER_DATA"] = USER_DATA
env["PATH"] = SYS_NODE_DIR + os.pathsep + env.get("PATH", "")
# C1×3 + DIAG3 红证（2026-10-02）：打包版 Cherry Studio 常驻占 23333，本实例顺延 23334；
# E60 实际口回填链在「disk-cache fallback + 顺延」下回报期望口（产品缺陷已登记），
# 渲染寻址串打包版。处置第一环：启动即以端口谱 env 显式指定期望口=顺延口
# （EUREKA_API_PORT，端口谱「专用 env 优先」语义），使 期望口==实际口 全程一致，
# getStatus/渲染期望口/实际口三层同值，缺陷链无输入。可被 E51B2_API_PORT 覆盖。
env["EUREKA_API_PORT"] = os.environ.get("E51B2_API_PORT", "23334")

proc = subprocess.Popen(
    [NODE, NPM_CLI, "run", "dev"],
    cwd=r"d:\eureka_agent\cherry-studio-v1.9",
    env=env,
    stdout=logf,
    stderr=subprocess.STDOUT,
)
(OUT_DIR / f"dev_{TAG}.pid").write_text(str(proc.pid), encoding="utf-8")
print(f"launched tag={TAG} node_pid={proc.pid} log={OUT_DIR / f'dev_{TAG}.log'}")
