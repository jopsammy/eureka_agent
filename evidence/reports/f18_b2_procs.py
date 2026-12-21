# -*- coding: utf-8 -*-
"""进程树勘察：dev 实例（pid 8296）子进程清单——GPU 进程存活判定。"""
import io
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ps = """
Get-CimInstance Win32_Process -Filter 'ParentProcessId=8296' | ForEach-Object {
  $cl = if ($_.CommandLine) { $_.CommandLine.Substring(0, [Math]::Min(150, $_.CommandLine.Length)) } else { '<null>' }
  "$($_.ProcessId)|$($_.Name)|$cl"
}
"""
r = subprocess.run(["powershell", "-Command", ps], capture_output=True, text=True, timeout=30)
for line in r.stdout.strip().splitlines():
    print(line)
if r.stderr.strip():
    print("STDERR:", r.stderr[:300])
