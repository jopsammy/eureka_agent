# -*- coding: utf-8 -*-
"""e6b · F17 序列存活 + 实例 PID 现值。"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, timeout=25)
    return r.stdout.decode("gbk", "replace").strip()


print("=== CDP 9333 owner now ===")
print(ps("(Get-NetTCPConnection -State Listen -LocalPort 9333 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique) -join ','"))
print("=== electron start times ===")
print(ps("Get-Process electron -ErrorAction SilentlyContinue | ForEach-Object { $_.Id.ToString() + ' @ ' + $_.StartTime.ToString('HH:mm:ss') }"))
print("=== python processes ===")
print(ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ForEach-Object { $_.ProcessId.ToString() + ' :: ' + $_.CommandLine }")[:3000])
