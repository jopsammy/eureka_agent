# -*- coding: utf-8 -*-
"""f13 B6 案组 β · 环境自检与面板现场（t0）：
四端口存活 + 核 PID（只读确认）+ 面板开启 + roots/五区锚点现场 + sandbox root 保障。
证据 → evidence/B6/t0_env/。
"""
import json
import os
import subprocess
import sys
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import EV_ROOT, ensure_root, expand_tree, open_panel, panel_snap, save  # noqa: E402


def port_alive(url):
    try:
        urllib.request.urlopen(url, timeout=5)
        return True
    except Exception as e:
        # HTTPError = 有监听（404 等）；URLError = 无监听
        return not isinstance(e, urllib.error.URLError)


def main():
    rec = {"ts": __import__("time").strftime("%Y-%m-%d %H:%M:%S")}
    # 1. 四端口
    rec["ports"] = {
        "dev_5173": port_alive("http://127.0.0.1:5173/"),
        "bridge_8770": port_alive("http://127.0.0.1:8770/healthz") or port_alive("http://127.0.0.1:8770/"),
        "core_4096": port_alive("http://127.0.0.1:4096/session"),
        "cdp_9333": port_alive("http://127.0.0.1:9333/json/version"),
    }
    # 2. 核 PID（只读——不杀不重启）
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-NetTCPConnection -LocalPort 4096 -State Listen | Select-Object -First 1 -ExpandProperty OwningProcess"],
            capture_output=True, text=True, timeout=15).stdout.strip()
        rec["core_pid"] = out
    except Exception as e:
        rec["core_pid"] = f"ERR {str(e)[:80]}"
    # 3. 面板开启
    rec["open_panel"] = open_panel(settle_s=5)
    snap0 = panel_snap()
    rec["snap_after_open"] = snap0
    # 4. roots 保障（sandbox root）
    if snap0.get("treeRoots"):
        has_sbx = any("sandbox" in (r or "") for r in snap0["treeRoots"])
        if not has_sbx:
            rec["ensure_root"] = ensure_root("d:/eureka_agent/sandbox")
            rec["expand"] = expand_tree()
    else:
        rec["ensure_root"] = ensure_root("d:/eureka_agent/sandbox")
        rec["expand"] = expand_tree()
    rec["snap_final"] = panel_snap()
    path = save("t0_env/env.json", rec)
    print(json.dumps({"ports": rec["ports"], "core_pid": rec.get("core_pid"),
                      "panelOpen": rec["snap_final"].get("panelOpen"),
                      "treeRoots": rec["snap_final"].get("treeRoots"),
                      "treeNodes": rec["snap_final"].get("treeNodes"),
                      "gateRoot": rec["snap_final"].get("gateRoot"),
                      "gateLocked": rec["snap_final"].get("gateLocked")},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
