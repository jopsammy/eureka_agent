# -*- coding: utf-8 -*-
"""V2 blind recompute 鈥?deep structure of the w40 arms canvas (read-only)."""
import json, os, glob
from collections import defaultdict

D = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"

def load():
    rows = []
    for tp in sorted(glob.glob(os.path.join(D, "*", "step_trace.jsonl"))):
        sub = os.path.basename(os.path.dirname(tp))
        for line in open(tp, encoding="utf-8"):
            line = line.strip()
            if not line: continue
            r = json.loads(line)
            r["_sub"] = sub
            rows.append(r)
    return rows

rows = load()
print("total step records:", len(rows))
# fields present
print("fields:", sorted(rows[0].keys()))
print("arm_ids:", sorted({r.get("arm_id") for r in rows}))
print("counted values:", sorted({str(r.get("counted")) for r in rows}))
print("verified values:", sorted({str(r.get("verified")) for r in rows}))
print("coverage values:", sorted({str(r.get("coverage")) for r in rows}))
print("decision_rules:", sorted({str(r.get("decision_rule")) for r in rows}))

by_sess = defaultdict(list)
for r in rows:
    by_sess[r["session_id"]].append(r)

print("\nper-session summary:")
for sid, rs in sorted(by_sess.items()):
    rs_sorted = sorted(rs, key=lambda r: (int(r["window_index"]), r["step.seq"]))
    wins = sorted({int(r["window_index"]) for r in rs})
    print("  %s  n_steps=%d  windows=%s  seqs=%s" % (
        sid[:20], len(rs), wins,
        [(int(w), sorted({int(x["step.seq"]) for x in rs_sorted if int(x["window_index"]) == w})) for w in wins]))
    # check monotonic seq
    seqs = [int(r["step.seq"]) for r in rs_sorted]
    print("      seq globally monotonic:", seqs == sorted(seqs), "min/max:", min(seqs), max(seqs))

# steps per window
print("\nsteps per window:")
spw = defaultdict(int)
for r in rows:
    spw[(r["session_id"], int(r["window_index"]))] += 1
for k, v in sorted(spw.items()):
    print("   %s w=%d -> %d steps" % (k[0][:18], k[1], v))

# window gaps per session
print("\nwindow index gaps (detect empty windows):")
for sid, rs in sorted(by_sess.items()):
    wins = sorted({int(r["window_index"]) for r in rs})
    gaps = [w for w in range(min(wins), max(wins)+1) if w not in wins]
    print("   %s wins=%s empty_in_range=%s" % (sid[:18], wins, gaps))

