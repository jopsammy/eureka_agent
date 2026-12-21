# -*- coding: utf-8 -*-
"""O9 self-check: busy->nonbusy transition detail (absence vs idle) per critical child."""
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from f20_o9_analyze import load_cancels, parse_dev_frames, idle_of  # noqa: E402

for path in sorted(glob.glob(os.path.join(D, "f20_o9_r[0-9]*.json"))):
    R = json.load(open(path, encoding="utf-8"))
    cw = R["click_wall"]
    stop = R["stop_ids"]
    samples = R["poller_samples"]
    frames = parse_dev_frames(cw - 2, cw + 12)
    crit = max(stop, key=lambda s: (frames.get(s, [9e9])[0]))
    print("==", os.path.basename(path), "crit=", crit[-10:])
    seq = []
    for s in samples:
        t = s[0] - cw
        if -0.2 <= t <= 3.0:
            types = s[4]
            b = types.get(crit)
            seq.append((round(t, 3), b if b else ("ABSENT" if crit not in types else types.get(crit))))
    # compress consecutive identical
    out = []
    for t, v in seq:
        if not out or out[-1][1] != v:
            out.append([t, v])
    for t, v in out:
        print("   +%.3f" % t, v)
    t_idle, wb, fb = idle_of(crit, samples, cw)
    print("   was_busy=", wb, "first_busy_rel=", round(fb - cw, 3) if fb else None,
          "t_idle_rel=", round(t_idle - cw, 3) if t_idle else None)
