# -*- coding: utf-8 -*-
"""F20 逐子会话临界路径分段（只读，严格版）。

对每轮 3 个受控子（task1/task2/gov）分别重建：
  dispatch(click->P2) / preflight(P2->短路落盘) / interrupt(短路->核cancel) / confirm(cancel->C2帧)
再取「帧最晚」的子为临界路径，+ render(末帧->t_conv)。
数据：dev stdout 多行 JSON 块（P2/短路/终态帧，含 child/kernel id）+ 逐轮 JSON（cancel_rel）。
用法: python -X utf8 f20_seg_perchild.py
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
PAT = [("ipc", "P2 stopGovernanceChild invoked"),
       ("sc", "F20 C1-3 stop short-circuit"),
       ("frame", "F20 terminal frame emitted")]


def lsec(e):
    d = datetime.datetime.fromtimestamp(e)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def parse_blocks():
    events = []
    lines = open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i, n = 0, len(lines)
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

                events.append((h * 3600 + mi * 60 + s + ms / 1000, kind,
                               g("childSessionId"), g("kernelSessionId") or g("childKernelSessionId")))
            i = j
            continue
        i += 1
    return events


def main():
    events = parse_blocks()
    print("events:", len(events))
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
            lo = lsec(click)
            hi = lo + tc + 8
            wins = [(t, k, c, ck) for (t, k, c, ck) in events if lo - 0.5 <= t <= hi]
            cancel = r["c1_3"].get("kernel_cancel_rel_s") or {}
            gov = r.get("gov_child")
            stop_ids = r.get("stop_ids") or []
            per = []
            for sid in stop_ids:
                p2 = [t for (t, k, c, ck) in wins if k == "ipc" and (ck == sid or c == sid)]
                sc = [t for (t, k, c, ck) in wins if k == "sc" and (ck == sid or c == sid)]
                fr = [t for (t, k, c, ck) in wins if k == "frame" and (ck == sid or c == sid)]
                role = "gov" if sid == gov else "task"
                per.append({
                    "sid": sid, "role": role,
                    "p2": round(min(p2) - lo, 3) if p2 else None,
                    "sc": round(min(sc) - lo, 3) if sc else None,
                    "frame": round(min(fr) - lo, 3) if fr else None,
                    "cancel": cancel.get(sid[-8:]) if cancel else None,
                })
            # 临界路径 = 帧最晚的子
            withfr = [x for x in per if x["frame"] is not None]
            crit = max(withfr, key=lambda x: x["frame"]) if withfr else None
            row = {"file": os.path.basename(path), "round": r.get("round"), "t_conv": tc,
                   "crit_sid": crit["sid"][-8:] if crit else None,
                   "crit_role": crit["role"] if crit else None,
                   "per": per}
            if crit:
                d = crit["p2"]
                p = crit["sc"] if (crit["sc"] is not None and crit["sc"] >= d) else None
                c = crit["cancel"]
                f = crit["frame"]
                row["dispatch"] = d
                row["preflight"] = round((p - d), 3) if (p is not None and d is not None) else None
                base = p if p is not None else d
                row["interrupt"] = round(c - base, 3) if (c is not None and base is not None) else None
                row["confirm"] = round(f - c, 3) if (c is not None) else None
                row["render"] = round(tc - f, 3)
            rows.append(row)

    hdr = ["file", "round", "t_conv", "crit_role", "dispatch", "preflight", "interrupt",
           "confirm", "render"]
    print("\t".join(hdr))
    for x in sorted(rows, key=lambda z: z["t_conv"]):
        print("\t".join(str(x.get(h)) for h in hdr))

    print("\n=== per-round per-child detail (task/gov) ===")
    for x in sorted(rows, key=lambda z: z["t_conv"]):
        print(f"{x['file'][6:20]} r{x['round']} t_conv={x['t_conv']} crit={x['crit_role']}")
        for c in x["per"]:
            print(f"    {c['role']:4} {c['sid'][-8:]} p2={c['p2']} sc={c['sc']} cancel={c['cancel']} frame={c['frame']}")

    keys = ["dispatch", "preflight", "interrupt", "confirm", "render"]
    print("\n=== critical-path aggregate (n=%d) ===" % len([x for x in rows if "confirm" in x]))
    valid = [x for x in rows if x.get("confirm") is not None]
    for k in keys:
        vals = sorted(v for v in (x.get(k) for x in valid) if v is not None)
        if not vals:
            continue
        mean = sum(vals) / len(vals)
        med = vals[len(vals) // 2]
        tmean = sum(x["t_conv"] for x in valid) / len(valid)
        print(f"{k}\tmean={mean:.3f}\tmedian={med:.3f}\tshare={100*mean/tmean:.1f}%")
    json.dump(rows, open(os.path.join(HERE, "f20_seg_perchild_out.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
