# -*- coding: utf-8 -*-
"""F20 逐轮终态帧明细（只读）：打印每轮窗口内所有 terminal frame 的 (rel_t, child, kernel, terminal)。
用法: python -X utf8 f20_frames_dump.py
"""
from __future__ import annotations
import datetime
import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.join(HERE, "..", "env", "start_dev_f20.log")
TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")


def lsec(e):
    d = datetime.datetime.fromtimestamp(e)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def parse_frames():
    out = []
    lines = open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i, n = 0, len(lines)
    while i < n:
        L = lines[i]
        if "F20 terminal frame emitted" in L and L.rstrip().endswith("{"):
            m = TS.search(L)
            blob = [L]
            j, depth = i + 1, L.count("{") - L.count("}")
            while j < n and depth > 0 and j < i + 40:
                blob.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                b = "\n".join(blob)
                def g(k):
                    mm = re.search(k + r"['\"]?\s*:\s*['\"]([^'\"]+)['\"]", b)
                    return mm.group(1) if mm else None
                out.append((h * 3600 + mi * 60 + s + ms / 1000, g("childSessionId"),
                            g("childKernelSessionId"), g("terminal"), g("reason"), g("cause")))
            i = j
            continue
        i += 1
    return out


def main():
    frames = parse_frames()
    print("total frame events:", len(frames))
    for path in sorted(glob.glob(os.path.join(HERE, "b63k2_*.json"))):
        if re.match(r"b63k2_r\d+_", os.path.basename(path)):
            continue
        rec = json.load(open(path, encoding="utf-8"))
        for r in rec.get("rounds", []):
            if not r.get("click") or not r.get("mb2") or not r["mb2"].get("t_conv"):
                continue
            if r.get("pollution"):
                continue
            click = r["click"]["wall"]
            tc = r["mb2"]["t_conv"]
            lo = lsec(click)
            hi = lo + tc + 6
            gov = r.get("gov_child")
            k2c = r.get("kernel_to_cherry") or {}
            print(f"\n== {os.path.basename(path)} r{r['round']} t_conv={tc} gov={gov}")
            for (t, cs, ck, term, reason, cause) in frames:
                if lo - 0.5 <= t <= hi:
                    role = "gov" if (ck == gov or cs == k2c.get(gov)) else ""
                    print(f"  +{t-lo:.3f} child={cs} kernel={ck} term={term} reason={reason} cause={cause} {role}")


if __name__ == "__main__":
    main()
