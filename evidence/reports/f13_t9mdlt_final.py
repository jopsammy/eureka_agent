# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · 收口：环境终态登记 + 交付物复核。"""
import json
import os
import socket
import subprocess
import time
import urllib.request

out = {"captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "phase": "f13_unified_mdlt_final"}


def http_ok(url):
    try:
        return urllib.request.urlopen(url, timeout=4).status
    except Exception as e:
        return str(e)[:80]


def pid_on_port(port):
    o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    for line in o.splitlines():
        if f"127.0.0.1:{port}" in line and "LISTENING" in line:
            return int(line.split()[-1])
    return None


out["env"] = {
    "dev_5173": http_ok("http://127.0.0.1:5173/"),
    "bridge_8770": http_ok("http://127.0.0.1:8770/healthz"),
    "cdp_9333": http_ok("http://127.0.0.1:9333/json/list"),
    "kernel_4096": http_ok("http://127.0.0.1:4096/api/health"),
}
out["pids"] = {p: pid_on_port(p) for p in (5173, 8770, 9333, 4096)}

# 交付物复核
evidence = [
    r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9J\e21_mdlt_result.md",
    r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9J\j3_mdlt_result.md",
    r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9I\i2_mdlt_result.md",
    r"d:\eureka_agent\test_reports\f13_t9mdlt_dist_verify.txt",
]
out["deliverables"] = {p: os.path.isfile(p) and os.path.getsize(p) for p in evidence}

# 本批探针/证据清单
tr = sorted(f for f in os.listdir(r"d:\eureka_agent\test_reports") if f.startswith("f13_t9mdlt"))
out["test_reports_n"] = len(tr)
out["test_reports"] = tr

with open(r"d:\eureka_agent\test_reports\f13_t9mdlt_final_state.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
