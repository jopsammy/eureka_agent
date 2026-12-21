# -*- coding: utf-8 -*-
"""E-R5-1 诊断扫描 3：核 log 中 B1 会话与核实例线索。流式扫描 103MB。"""
import re
from pathlib import Path

LOG = Path.home() / ".local" / "share" / "opencode" / "log" / "opencode.log"
OUT = Path(r"d:\eureka_agent\test_reports\f17_r5\diag")

SES = "ses_eef332891"
OTHER = ["ses_eef33b9c6", "ses_eef33b41a", "ses_eef33ae67", "ses_eef33cfac"]
PATTERNS = [
    (SES, 80),
    (OTHER[0], 25), (OTHER[1], 25), (OTHER[2], 25), (OTHER[3], 25),
]

hits = {p: [] for p, _ in PATTERNS}
caps = dict(PATTERNS)
instance_lines = []
total_lines = 0

with LOG.open("r", encoding="utf-8", errors="replace") as f:
    for ln in f:
        total_lines += 1
        if "2026-10-06" not in ln:
            # 老日志直接跳过（时间戳前缀过滤，容忍格式差异）
            if not ln.startswith("2026-10-06"):
                continue
        ts = ln[:19]
        # 时间窗过滤：只看 18:36-18:45（避免命中更早同名残留）
        if not ("2026-10-06T18:3" in ts or "2026-10-06T18:4" in ts or ts.startswith("2026-10-06 18:3") or ts.startswith("2026-10-06 18:4")):
            continue
        for p, cap in PATTERNS:
            if p in ln and len(hits[p]) < cap:
                hits[p].append(ln.rstrip()[:300])
        low = ln.lower()
        if ("listening" in low or "server" in low and "started" in low) and len(instance_lines) < 60:
            instance_lines.append(ln.rstrip()[:300])

out = [f"# kernel log scan; total_lines={total_lines}"]
for p, cap in PATTERNS:
    out.append(f"\n=== hits for {p} ({len(hits[p])}/{cap}) ===")
    out += hits[p]

out.append(f"\n=== instance/startup-ish lines ({len(instance_lines)}/60) ===")
out += instance_lines

(OUT / "scan3_kernel.txt").write_text("\n".join(out), encoding="utf-8")
print("[scan3] done lines=", len(out))
