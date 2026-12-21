# -*- coding: utf-8 -*-
"""F20 停止链 gov 腿临界路径提取（只读）。解析 dev stdout 的多行 JSON 块，
提取 gov 子会话的 P2(停链发起) / P3(桥应答) / 终态帧 时刻，量化 gov 两停腿时长。
用法: python -X utf8 f20_seg_govpath.py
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


PAT = [("ipc", "P2 stopGovernanceChild invoked"),
       ("sc", "F20 C1-3 stop short-circuit"),
       ("frame", "F20 terminal frame emitted"),
       ("p3", "P3 interruptGovernanceChildConfirmed bridge response")]


def parse_blocks():
    events = []
    lines = open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i = 0
    n = len(lines)
    while i < n:
        L = lines[i]
        kind = None
        for k, p in PAT:
            if p in L:
                kind = k
                break
        if kind and L.rstrip().endswith("{"):
            m = TS.search(L)
            blob = [L]
            j = i + 1
            depth = L.count("{") - L.count("}")
            while j < n and depth > 0 and j < i + 40:
                blob.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                events.append((h * 3600 + mi * 60 + s + ms / 1000, kind, "\n".join(blob)))
            i = j
            continue
        i += 1
    return events


def find_id(blob, key):
    m = re.search(key + r"['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]", blob)
    return m.group(1) if m else None


def main():
    events = parse_blocks()
    print("parsed events:", len(events))
    rows = []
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
            gc = r.get("gov_child")
            govc = (r.get("kernel_to_cherry") or {}).get(gc)
            lo = lsec(click)
            hi = lo + tc + 6
            wins = [(t, k, b) for (t, k, b) in events if lo - 0.5 <= t <= hi]

            def has_gov(b):
                return (gc and gc in b) or (govc and govc in b)

            gp2 = [t for (t, k, b) in wins if k == "ipc" and has_gov(b)]
            gp3 = [t for (t, k, b) in wins if k == "p3" and has_gov(b)]
            gfr = [t for (t, k, b) in wins if k == "frame" and has_gov(b)]
            row = {
                "file": os.path.basename(path), "round": r.get("round"), "t_conv": tc,
                "gov_p2": round(min(gp2) - lo, 3) if gp2 else None,
                "gov_p3": round(min(gp3) - lo, 3) if gp3 else None,
                "gov_frame": round(min(gfr) - lo, 3) if gfr else None,
            }
            row["gov_path"] = (round(row["gov_frame"] - row["gov_p2"], 3)
                               if (row["gov_frame"] is not None and row["gov_p2"] is not None)
                               else None)
            row["p3_lag"] = (round(row["gov_p3"] - row["gov_p2"], 3)
                             if (row["gov_p3"] is not None and row["gov_p2"] is not None)
                             else None)
            rows.append(row)
    hdr = ["file", "round", "t_conv", "gov_p2", "gov_p3", "gov_frame", "gov_path", "p3_lag"]
    print("\t".join(hdr))
    for x in sorted(rows, key=lambda z: z["t_conv"]):
        print("\t".join(str(x.get(h)) for h in hdr))
    gp = [x["gov_path"] for x in rows if x["gov_path"] is not None]
    pl = [x["p3_lag"] for x in rows if x["p3_lag"] is not None]
    if gp:
        print(f"\ngov_path mean={sum(gp)/len(gp):.3f} median={sorted(gp)[len(gp)//2]:.3f} n={len(gp)}")
    if pl:
        print(f"p3_lag(gov P2->bridge resp) mean={sum(pl)/len(pl):.3f} median={sorted(pl)[len(pl)//2]:.3f}")
    json.dump(rows, open(os.path.join(HERE, "f20_seg_govpath_out.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
