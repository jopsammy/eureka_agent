# -*- coding: utf-8 -*-
"""T9-H H.3 收尾自证：无压测残余进程/连接 + 环境终态快照。
产物：test_reports/f13_t9h_final_env.json
"""
import datetime
import json
import os
import socket
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
r = {"checked_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

# 1) 8770 连接态
out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                     creationflags=_NO_WINDOW).stdout
est = [l.split() for l in out.splitlines() if ":8770" in l and "ESTABLISHED" in l]
r["bridge_8770_established"] = {
    "count": len(est),
    "detail": [{"laddr": e[1], "raddr": e[2], "pid": e[4]} for e in est[:8]],
    "verdict": "clean" if len(est) <= 2 else "RESIDUE_SUSPECT",
}
# 2) python 进程清单（压测器应已退出；start_dev 宿主 python 属预期）
tl = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True, text=True,
                    creationflags=_NO_WINDOW).stdout
rows = [l for l in tl.splitlines() if "python" in l.lower()]
r["python_processes"] = {"count": len(rows), "rows": [x[:130] for x in rows]}
# 3) 端口全景 + healthz
ports = {}
for p in (5173, 23334, 8770, 4096, 9333):
    try:
        with socket.create_connection(("127.0.0.1", p), timeout=0.4):
            ports[p] = True
    except OSError:
        ports[p] = False
r["ports"] = ports
try:
    h = json.loads(urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=3).read())
    r["bridge_healthz"] = h.get("data", h)
except Exception as e:
    r["bridge_healthz"] = {"err": repr(e)}
try:
    k = urllib.request.urlopen("http://127.0.0.1:4096/api/health", timeout=3)
    r["kernel_health"] = k.read().decode()[:60]
except Exception as e:
    r["kernel_health"] = {"err": repr(e)}
# 4) guardian 事件终值
ev = open(os.path.join(ROOT, "test_reports", "bridge_guardian_events.log"),
          encoding="utf-8").read().splitlines()
r["guardian_events_total"] = len(ev)

out_path = os.path.join(ROOT, "test_reports", "f13_t9h_final_env.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(r, f, ensure_ascii=False, indent=1)
print(json.dumps(r, ensure_ascii=False, indent=1))
print(f"[OK] {out_path}")
