# -*- coding: utf-8 -*-
"""f13 B8 / D1 面4 环境医生：重启后进程树/端口/主进程日志尾部勘察（一次性）。"""
import glob
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6a_lib import port_pids, core_health  # noqa: E402

PS = (
    "Get-CimInstance Win32_Process -Filter \"Name='electron.exe' or Name='node.exe' or "
    "Name='python.exe' or Name='opencode.exe'\" | Select-Object ProcessId,ParentProcessId,Name,"
    "CreationDate,@{n='Cmd';e={if($_.CommandLine){$_.CommandLine.Substring(0,[Math]::Min(160,$_.CommandLine.Length))}else{''}}} "
    "| ConvertTo-Json -Compress"
)


def main():
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["ports"] = {str(p): port_pids(p) for p in (5173, 23333, 23334, 4096, 8770, 9333)}
    out["core_health"] = core_health()
    r = subprocess.run(["powershell", "-NoProfile", "-Command", PS],
                       capture_output=True, text=True, timeout=60)
    try:
        procs = json.loads(r.stdout.strip() or "[]")
        if isinstance(procs, dict):
            procs = [procs]
    except Exception as e:
        procs = [{"parse_err": str(e), "stdout": r.stdout[:300], "stderr": r.stderr[:300]}]
    for p in procs:
        cd = p.get("CreationDate") or ""
        p["start"] = cd[4:6] + "-" + cd[6:8] + " " + cd[8:10] + ":" + cd[10:12] if len(cd) >= 12 else cd
        p.pop("CreationDate", None)
    out["procs"] = procs
    # 主进程日志尾部
    log_dir = os.path.join(os.environ.get("APPDATA", ""), "cherrystudioDev", "logs")
    fs = sorted(glob.glob(os.path.join(log_dir, "app.2026-09-26*.log")))
    if fs:
        with open(fs[-1], encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        out["main_log_tail"] = lines[-40:]
        out["main_log"] = fs[-1]
    path = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live\face4_db6g\env_doctor.json"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out["ports"], ensure_ascii=False))
    for p in procs:
        print(p.get("ProcessId"), p.get("ParentProcessId"), p.get("Name"), p.get("start"), (p.get("Cmd") or "")[:110])
    print("--- main log tail ---")
    for l in (out.get("main_log_tail") or [])[-25:]:
        print(l[:200])


if __name__ == "__main__":
    main()
