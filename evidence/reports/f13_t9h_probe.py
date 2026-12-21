# -*- coding: utf-8 -*-
"""T9-H 只读取证探针（E17 桥守护设计批，2026-09-28）。

纪律：零起停进程——仅 socket 探测 / 只读 GET /healthz / 读日志文件 / tasklist 快照。
产物：test_reports/f13_t9h_probe_out.json
复算：python test_reports/f13_t9h_probe.py
"""
import datetime
import json
import os
import re
import socket
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "test_reports", "f13_t9h_probe_out.json")
BRIDGE_LOG = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "bridge.log")
START_DEV_LOG = os.path.join(ROOT, "test_reports", "start_dev_latest.log")

r = {"probe_at": datetime.datetime.now().isoformat(timespec="seconds")}

# 1. 四进程端口快照（纯 socket connect，零子进程）
r["ports"] = {}
for port, name in ((5173, "cherry_dev_vite"), (23334, "api_server"), (8770, "bridge"), (4096, "kernel")):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            r["ports"][str(port)] = {"name": name, "listening": True}
    except OSError as e:
        r["ports"][str(port)] = {"name": name, "listening": False, "errno": getattr(e, "errno", None)}

# 2. 桥 /healthz 只读探测（活则取 pid/startedAt/uptimeMs——判定是否被人工重启过）
if r["ports"]["8770"]["listening"]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=2) as resp:
            r["bridge_healthz"] = {"http_status": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except Exception as e:
        r["bridge_healthz"] = {"error": repr(e)}
else:
    r["bridge_healthz"] = {"skipped": "port 8770 not listening"}

# 3. bridge.log 状态：大小/mtime/末行时间戳 + 事故窗口（18:40:00-18:41:14）每秒行数
r["bridge_log"] = {}
if os.path.exists(BRIDGE_LOG):
    st = os.stat(BRIDGE_LOG)
    r["bridge_log"]["size_bytes"] = st.st_size
    r["bridge_log"]["mtime"] = datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")
    ts_re = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):(\d{2})")
    last_ts = None
    per_sec = {}
    n_scanned = 0
    with open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = ts_re.match(line)
            if not m:
                continue
            n_scanned += 1
            last_ts = line[:23]
            d, hh, mm, ss = m.group(1), m.group(2), m.group(3), m.group(4)
            if d == "2026-09-28" and hh == "18" and mm in ("40", "41"):
                key = f"{hh}:{mm}:{ss}"
                per_sec[key] = per_sec.get(key, 0) + 1
    r["bridge_log"]["timestamped_lines_scanned"] = n_scanned
    r["bridge_log"]["last_line_ts"] = last_ts
    r["bridge_log"]["incident_window_lines_per_sec_1840_1841"] = dict(sorted(per_sec.items()))
    if per_sec:
        vals = list(per_sec.values())
        r["bridge_log"]["incident_window_summary"] = {
            "total_lines": sum(vals),
            "peak_lines_per_sec": max(vals),
            "mean_lines_per_sec": round(sum(vals) / len(vals), 1),
        }
else:
    r["bridge_log"] = {"exists": False}

# 4. start_dev_latest.log 尾部（判定 start_dev 宿主是否仍在运行/最后动作）
if os.path.exists(START_DEV_LOG):
    with open(START_DEV_LOG, "r", encoding="utf-8", errors="replace") as f:
        tail = f.readlines()[-12:]
    r["start_dev_log_tail"] = [l.rstrip() for l in tail]
    st = os.stat(START_DEV_LOG)
    r["start_dev_log_mtime"] = datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")
else:
    r["start_dev_log_tail"] = None

# 5. 进程快照（tasklist 只读；CREATE_NO_WINDOW 防 T9-A.8 弹窗风暴复发）
try:
    out = subprocess.run(
        ["tasklist", "/FO", "CSV"], capture_output=True, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    procs = []
    for line in out.splitlines():
        low = line.lower()
        if ('python' in low or 'node' in low or 'electron' in low or 'opencode' in low):
            procs.append(line)
    r["processes_matching"] = procs[:40]
except Exception as e:
    r["processes_matching"] = {"error": repr(e)}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(r, f, ensure_ascii=False, indent=2)
print(f"[OK] probe written -> {OUT}")
print(json.dumps({k: r[k] for k in ("probe_at", "ports", "bridge_healthz") if k in r},
                 ensure_ascii=False, indent=1))
print("bridge_log:", json.dumps(r.get("bridge_log", {}), ensure_ascii=False)[:600])
