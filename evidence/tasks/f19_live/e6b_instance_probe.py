# -*- coding: utf-8 -*-
"""e6b · 实例归属核验——23335 owner / electron 树命令行 / userData 判定。"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, text=True, timeout=25)
    return (r.stdout or "").strip(), (r.stderr or "").strip()[:150]


def cmdline(pid):
    out, _ = ps(f"(Get-CimInstance Win32_Process -Filter \"ProcessId={pid}\").CommandLine")
    return out


owner, _ = ps("(Get-NetTCPConnection -State Listen -LocalPort 23335 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique) -join ','")
print("owner(23335):", owner)
if owner:
    for pid in owner.split(","):
        print(f"cmdline({pid}):", cmdline(pid)[:600])
        print()
print("cmdline(9333 owner 12956):", cmdline("12956")[:700])
