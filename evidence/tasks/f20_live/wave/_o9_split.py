# -*- coding: utf-8 -*-
"""O9: cherry-side sub-split within confirm via bridge log (single-pass)."""
import datetime
import glob
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from f20_o9_analyze import load_cancels, parse_dev_frames, idle_of  # noqa: E402

BL = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
LINE = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3})")

rounds = []
for path in sorted(glob.glob(os.path.join(D, "f20_o9_r[0-9]*.json"))):
    R = json.load(open(path, encoding="utf-8"))
    cw = R["click_wall"]
    stop = R["stop_ids"]
    frames = parse_dev_frames(cw - 2, cw + 12)
    crit = max(stop, key=lambda s: frames.get(s, [9e9])[0])
    rounds.append({"file": os.path.basename(path), "cw": cw, "crit": crit,
                   "frames": frames})
lo = min(r["cw"] - 1 for r in rounds)
hi = max(r["cw"] + 7 for r in rounds)

# single pass
bucket = []  # (epoch, text)
with io.open(BL, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        m = LINE.match(line)
        if not m:
            continue
        try:
            e = datetime.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S,%f").timestamp()
        except Exception:  # noqa: BLE001
            continue
        if e < lo:
            continue
        if e > hi:
            break
        bucket.append((e, line.strip()))

print("%-14s %7s %7s %7s %7s %7s %7s %7s" % ("round", "t_cf", "t_idle", "a_settle",
      "t_kaCrd", "t_pollL", "t_frame", "S2=loop"))
agg = {"S1": [], "S2": [], "a": []}
for r in rounds:
    cw, crit, frames = r["cw"], r["crit"], r["frames"]
    R = json.load(open(os.path.join(D, r["file"]), encoding="utf-8"))
    t_idle, wb, _ = idle_of(crit, R["poller_samples"], cw)
    cs = sorted(load_cancels(cw - 1, cw + 8).get(crit, []))
    t_cf = cs[0] if cs else None
    t_frame = frames[crit][0] if frames.get(crit) else None
    t_ka = None
    t_poll_last = None
    for e, s in bucket:
        if not (cw - 0.5 <= e <= cw + 6):
            continue
        if ("POST http://127.0.0.1:4096/session/%s/abort" % crit) in s and t_ka is None:
            t_ka = e
        if "/api/session/status" in s and s.startswith('"GET') and t_frame and e <= t_frame:
            t_poll_last = e

    def rel(x):
        return round(x - cw, 3) if x else None
    S2 = round(t_frame - t_ka, 3) if (t_frame and t_ka) else None
    S1 = round(t_ka - t_cf, 3) if (t_ka and t_cf) else None
    a = round(t_idle - t_cf, 3) if (t_idle and t_cf) else None
    for k, v in (("S1", S1), ("S2", S2), ("a", a)):
        if v is not None:
            agg[k].append(v)
    print("%-14s %7s %7s %7s %7s %7s %7s %7s" % (
        r["file"][6:20], rel(t_cf), rel(t_idle), a, rel(t_ka), rel(t_poll_last),
        rel(t_frame), S2))
for k, v in agg.items():
    if v:
        print("%s mean=%.3f n=%d vals=%s" % (k, sum(v) / len(v), len(v), v))
