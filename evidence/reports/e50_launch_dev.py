# -*- coding: utf-8 -*-
"""E50 dev 实测启动器（分离进程 + E34 多开钩子）：
独立 userData（EUREKA_DEV_USER_DATA）绕开残留实例的单例锁；ring/日志/DB 各自隔离。"""
import os
import subprocess

env = dict(os.environ)
env["EUREKA_DEV_USER_DATA"] = r"d:\eureka_agent\test_reports\e50_userdata"

subprocess.run(
    [
        r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe",
        r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js",
        "run",
        "dev",
    ],
    cwd=r"d:\eureka_agent\cherry-studio-v1.9",
    env=env,
)
