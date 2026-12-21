# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 环境核验 r2（网络中断恢复后重启轮）：
核 4096 health + capabilities.backgroundSubagents（旗标在新核进程仍生效的自证）、
核进程身份（PID/启动时间——须晚于 dev 重启时刻）、桥接可达性。
落盘 evidence/T75/d9_fix/env_check_r2.json
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import CORE  # noqa: E402
from test_reports.f13_b4_lib import brg_get  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"


def main():
    out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        out["core_health"] = json.loads(urllib.request.urlopen(f"{CORE}/api/health", timeout=5).read())
    except Exception as e:
        out["core_health"] = f"ERR {e}"
    try:
        out["core_capabilities"] = json.loads(
            urllib.request.urlopen(f"{CORE}/experimental/capabilities", timeout=5).read())
    except Exception as e:
        out["core_capabilities"] = f"ERR {e}"
    try:
        code, body = brg_get("/api/governance/checkpoint?ref=d9_recon_r2", timeout=10)
        out["bridge"] = {"http": code, "ok": isinstance(body, dict) and body.get("ok")}
    except Exception as e:
        out["bridge"] = f"ERR {e}"
    # 核进程身份：4096 监听 PID + 启动时间 + 父进程（须为 cherry 主进程 spawn）
    try:
        ps = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "$c = Get-NetTCPConnection -State Listen -LocalPort 4096 -ErrorAction SilentlyContinue | Select-Object -First 1; "
             "if ($c) { $p = Get-Process -Id $c.OwningProcess; "
             "$par = (Get-CimInstance Win32_Process -Filter \"ProcessId=$($p.Id)\").ParentProcessId; "
             "$pp = Get-Process -Id $par -ErrorAction SilentlyContinue; "
             "@{ pid=$p.Id; name=$p.ProcessName; start=$p.StartTime.ToString('yyyy-MM-dd HH:mm:ss'); "
             "parent_pid=$par; parent_name=($pp.ProcessName) } | ConvertTo-Json -Compress }"],
            capture_output=True, text=True, timeout=30)
        out["kernel_proc"] = json.loads(ps.stdout.strip()) if ps.stdout.strip() else {"err": ps.stderr[:200]}
    except Exception as e:
        out["kernel_proc"] = f"ERR {e}"
    path = os.path.join(EV, "env_check_r2.json")
    os.makedirs(EV, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
