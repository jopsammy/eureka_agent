# -*- coding: utf-8 -*-
"""f23 E5b-3 通道 B 前置：进程/端口快照 → 落盘（console 仅 ASCII 摘要）。"""
import json
import subprocess
from pathlib import Path

OUT = Path(r"d:\eureka_agent\test_reports\f23\live\e5b3")
OUT.mkdir(parents=True, exist_ok=True)

PS = r"""
$procs = Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'electron|Cherry|opencode|python' } |
  Select-Object ProcessId, Name, CommandLine
$procs | ConvertTo-Json -Depth 3
"""

out = subprocess.run(
    ["powershell", "-NoProfile", "-Command", PS],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
data = out.stdout.strip()
procs = json.loads(data) if data else []
if isinstance(procs, dict):
    procs = [procs]

interesting = []
for p in procs:
    cmd = (p.get("CommandLine") or "")
    if any(k in cmd for k in ("remote-debugging", "electron-vite", "u0_http_bridge", "serve", "opencode")):
        interesting.append({"pid": p.get("ProcessId"), "name": p.get("Name"), "cmd": cmd[:400]})

(OUT / "proc_snapshot.json").write_text(
    json.dumps(interesting, ensure_ascii=False, indent=1), encoding="utf-8"
)

osinfo = subprocess.run(
    ["powershell", "-NoProfile", "-Command",
     "$os=Get-CimInstance Win32_OperatingSystem; Write-Output ($os.FreePhysicalMemory.ToString())"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
free_kb = int((osinfo.stdout or "0").strip() or 0)
print(f"avail_mb={free_kb/1024:.0f}")
print(f"recorded {len(interesting)} interesting procs -> proc_snapshot.json")
