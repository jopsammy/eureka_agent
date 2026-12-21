# -*- coding: utf-8 -*-
"""e6b · 实例新鲜度三角判别 + F17 序列存活检查（纯观测）。"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, text=True, timeout=25)
    return (r.stdout or "").strip()


# 1) electron 主进程启动时刻
print("=== electron 12956 start ===")
print(ps("(Get-Process -Id 12956 | Select-Object -ExpandProperty StartTime)"))
# 2) out/main/index.js bundle mtime + E2 特征字面量在 bundle
bundle = r"D:\eureka_agent\cherry-studio-v1.9\out\main\index.js"
print("=== bundle mtime ===", )
import datetime
print(bundle, "->", datetime.datetime.fromtimestamp(os.path.getmtime(bundle)))
s = open(bundle, encoding="utf-8", errors="replace").read()
for feat in ["settleTaskChildFromKernelTruth", "KERNEL_UNREACHABLE", "runDelegationBackfillOnce",
             "历史重放", "restored-unknown"]:
    print(f"bundle contains '{feat}':", feat in s)
# 3) F17 序列进程存活（只列不杀）
print("=== f17 python processes ===")
print(ps("Get-CimInstance Win32_Process -Filter \\\"Name='python.exe'\\\" | "
         "Where-Object {$_.CommandLine -match 'f17'} | "
         "ForEach-Object { $_.ProcessId.ToString() + ' :: ' + $_.CommandLine.Substring(0, [Math]::Min(120, $_.CommandLine.Length)) }"))
print("=== all python (count by keyword) ===")
out = ps("Get-CimInstance Win32_Process -Filter \\\"Name='python.exe'\\\" | ForEach-Object { $_.CommandLine }")
for line in (out or "").split("\n"):
    if line.strip():
        print("  py:", line.strip()[:130])
