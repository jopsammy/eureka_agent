# -*- coding: utf-8 -*-
"""E-R5-1 诊断扫描 1：B1 桥/设备日志 vs R4C 工作轮对照抽取。"""
import re
import sys
from pathlib import Path

R5 = Path(r"d:\eureka_agent\test_reports\f17_r5")
R4C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
OUT = R5 / "diag"

def scan(path, patterns, label, cap=200):
    lines = []
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return [f"{label}: READ ERROR {e}"]
    for i, ln in enumerate(text.splitlines(), 1):
        for pat in patterns:
            if re.search(pat, ln):
                lines.append(f"{i}: {ln[:260]}")
                break
    head = [f"=== {label} :: matched={len(lines)} (cap {cap}) ==="]
    return head + lines[:cap]

def counts(path, patterns, label):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return [f"{label}: READ ERROR {e}"]
    res = [f"--- {label} counts ---"]
    for name, pat in patterns:
        res.append(f"{name}: {len(re.findall(pat, text))}")
    return res

out = []
out += counts(R5 / "bridge_f17r5.log", [
    ("startup->kernel", r"-> u0_kernel_adapter -> http"),
    ("upstream GET /event 200", r"GET http://localhost:4096/event \"HTTP/1.1 200 OK\""),
    ("client GET /api/event 200", r"\"GET /api/event HTTP/1.1\" 200"),
    ("break/reconnect", r"断流|重连"),
    ("WARN", r"\[WARN\]"),
    ("ERROR", r"\[ERROR\]"),
    ("traceback", r"Traceback|Exception"),
    ("sse-core-sub-fail", r"SSE 核订阅建立失败"),
], "R5 bridge_f17r5")

out += counts(R4C / "bridge_f17r4c.log", [
    ("startup->kernel", r"-> u0_kernel_adapter -> http"),
    ("upstream GET /event 200", r"GET http://localhost:4096/event \"HTTP/1.1 200 OK\""),
    ("client GET /api/event 200", r"\"GET /api/event HTTP/1.1\" 200"),
    ("break/reconnect", r"断流|重连"),
    ("WARN", r"\[WARN\]"),
    ("ERROR", r"\[ERROR\]"),
    ("sse-core-sub-fail", r"SSE 核订阅建立失败"),
], "R4C bridge_f17r4c")

out += scan(R5 / "bridge_f17r5.log", [
    r"-> u0_kernel_adapter -> http",
    r"\"GET /api/event HTTP/1.1\"",
    r"SSE 核订阅建立失败",
    r"\[WARN\]",
    r"\[ERROR\]",
    r"断流|重连",
], "R5 bridge_f17r5 events", cap=120)

DEV_PATS = [
    r"global event dropped",
    r"Eureka kernel event",
    r"Eureka stream",
    r"EurekaAgent",
    r"8777",
    r"4097",
    r"4096",
    r"kernel", r"Kernel",
]
out += scan(R5 / "dev_XR1.log", DEV_PATS, "R5 dev_XR1", cap=160)
out += scan(R4C / "dev_XG1.log", DEV_PATS, "R4C dev_XG1(work)", cap=80)
out += counts(R5 / "dev_XR1.log", [
    ("global event dropped", r"global event dropped"),
    ("Eureka kernel event", r"Eureka kernel event"),
    ("Eureka stream", r"Eureka stream"),
    ("8777 wildcard", r"8777"),
    ("4097 wildcard", r"4097"),
    ("4096 wildcard", r"4096"),
], "R5 dev_XR1")
out += counts(R4C / "dev_XG1.log", [
    ("global event dropped", r"global event dropped"),
    ("Eureka kernel event", r"Eureka kernel event"),
    ("Eureka stream", r"Eureka stream"),
    ("8776 wildcard", r"8776"),
    ("4097 wildcard", r"4097"),
    ("4096 wildcard", r"4096"),
], "R4C dev_XG1")

(OUT / "scan1_out.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:400]))
print(f"\n[scan1] full -> {OUT / 'scan1_out.txt'} lines={len(out)}")
