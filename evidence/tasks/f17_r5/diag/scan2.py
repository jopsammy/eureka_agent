# -*- coding: utf-8 -*-
"""E-R5-1 诊断扫描 2：R5 vs R4C 桥日志行为类型化 + dev 事件流行细化。"""
import re
from collections import Counter
from pathlib import Path

R5 = Path(r"d:\eureka_agent\test_reports\f17_r5")
R4C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
OUT = R5 / "diag"

def norm(line):
    ln = re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} ", "", line)
    ln = re.sub(r"ses_[A-Za-z0-9]+", "ses_<ID>", ln)
    ln = re.sub(r"127\.0\.0\.1 - \"[A-Z]+ ([^\"]+)\" \d+", r"SRV \1", ln)
    ln = re.sub(r"/api/session/ses_<ID>/prompt", "/api/session/<ID>/prompt", ln)
    ln = re.sub(r"session/ses_<ID>", "session/<ID>", ln)
    ln = re.sub(r"\d{2}:\d{2}:\d{2}", "", ln)
    ln = re.sub(r"\d+", "#", ln)
    return ln.strip()[:150]

def type_counts(path, label):
    res = [f"=== {label} ==="]
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return [f"READ ERROR {e}"]
    c = Counter()
    for ln in text.splitlines():
        if "[INFO]" not in ln and "[WARN]" not in ln and "[ERROR]" not in ln:
            continue
        c[norm(ln)] += 1
    for k, v in c.most_common(60):
        res.append(f"{v:6d}  {k}")
    return res

out = []
out += type_counts(R5 / "bridge_f17r5.log", "R5 bridge_f17r5 types")
out += type_counts(R4C / "bridge_f17r4c.log", "R4C bridge_f17r4c types")

def dump_window(path, start_marker, end_marker, label, cap=300):
    res = [f"=== {label} [{start_marker} .. {end_marker}] ==="]
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return [f"READ ERROR {e}"]
    n = 0
    inside = False
    for ln in text.splitlines():
        if start_marker in ln:
            inside = True
        if inside:
            res.append(ln[:250])
            n += 1
            if end_marker and end_marker in ln:
                break
            if n >= cap:
                res.append(f"... cap {cap} reached")
                break
    return res

out += dump_window(R5 / "bridge_f17r5.log", "18:40:20", "18:43:00", "R5 bridge B1 window", cap=200)

def extract_context(path, pat, label, before=1, after=3, cap=40):
    res = [f"=== {label} :: {pat} ==="]
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return [f"READ ERROR {e}"]
    lines = text.splitlines()
    hits = 0
    for i, ln in enumerate(lines):
        if re.search(pat, ln):
            hits += 1
            if hits > cap:
                res.append("... cap reached")
                break
            lo = max(0, i - before)
            hi = min(len(lines), i + after + 1)
            res.append(f"--- hit@{i+1}")
            for j in range(lo, hi):
                res.append(f"{j+1}: {lines[j][:230]}")
    res.append(f"total hits: {hits}")
    return res

out += extract_context(R5 / "dev_XR1.log", r"global event dropped", "R5 dev global event dropped", before=0, after=2, cap=14)
out += extract_context(R4C / "dev_XG1.log", r"Eureka kernel event", "R4C dev Eureka kernel event (sample)", before=0, after=0, cap=6)
out += extract_context(R5 / "dev_XR1.log", r"Eureka stream", "R5 dev Eureka stream", before=2, after=6, cap=4)
out += extract_context(R5 / "dev_XR1.log", r"4097|4096", "R5 dev 409x refs", before=1, after=2, cap=10)
out += extract_context(R4C / "dev_XG1.log", r"Eureka stream", "R4C dev Eureka stream", before=2, after=6, cap=6)
out += extract_context(R4C / "dev_XG1.log", r"4097", "R4C dev 4097 refs", before=1, after=2, cap=8)

(OUT / "scan2_out.txt").write_text("\n".join(out), encoding="utf-8")
print(f"[scan2] lines={len(out)}")
