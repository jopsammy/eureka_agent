# -*- coding: utf-8 -*-
"""8770 桥进程启动命令行取证 + 该进程 python 源加载路径判决。"""
import subprocess

out = subprocess.run(
    ["powershell", "-NoProfile", "-Command",
     "$p = (Get-NetTCPConnection -LocalPort 8770 -State Listen | Select-Object -First 1).OwningProcess; "
     "$p; Get-CimInstance Win32_Process -Filter \"ProcessId=$p\" | "
     "Select-Object -ExpandProperty CommandLine; "
     "Get-CimInstance Win32_Process -Filter \"ProcessId=$p\" | Select-Object -ExpandProperty ExecutablePath"],
    capture_output=True, text=True, timeout=20)
print(out.stdout)
print("ERR:", out.stderr[:300])
