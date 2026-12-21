# -*- coding: utf-8 -*-
"""V2 — per-arm breakdown of w40b canvas (read-only)."""
import json, os, glob
from collections import defaultdict

D = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"

rows = []
for tp in sorted(glob.glob(os.path.join(D, "*", "step_trace.jsonl"))):
    sub = os.path.basename(os.path.dirname(tp))
    for line in open(tp, encoding="utf-8"):
        line = line.strip()
        if line: 
            r = json.loads(line); r["_sub"] = sub; rows.append(r)

print("total:", len(rows))
# cross-tab arm x decision_rule
xt = defaultdict(int)
for r in rows:
    xt[(r.get("arm_id"), r.get("decision_rule"))] += 1
for k, v in sorted(xt.items()):
    print("  arm=%s rule=%s -> %d" % (k[0], k[1], v))

for arm in sorted({r['arm_id'] for r in rows}):
    ar = [r for r in rows if r['arm_id'] == arm]
    sess = {r['session_id'] for r in ar}
    wins = {(r['session_id'], int(r['window_index'])) for r in ar}
    print("\n== arm %s ==  steps=%d sessions=%d nonempty_windows=%d" % (arm, len(ar), len(sess), len(wins)))

# For S2: check (session,window,seq) uniqueness and per-session window/seq layout
s2 = [r for r in rows if r['arm_id'] == 'S2']
print("\n== S2 canvas detail ==")
keys = [(r['session_id'], int(r['window_index']), int(r['step.seq'])) for r in s2]
print("S2 records:", len(s2), "unique (sess,win,seq):", len(set(keys)))
by = defaultdict(list)
for r in s2:
    by[r['session_id']].append(r)
for sid, rs in sorted(by.items()):
    rs = sorted(rs, key=lambda r: (int(r['window_index']), int(r['step.seq'])))
    wins = sorted({int(r['window_index']) for r in rs})
    print("  %s n=%d wins=%s" % (sid[:20], len(rs),
          [(w, sorted(int(x['step.seq']) for x in rs if int(x['window_index'])==w)) for w in wins]))

# Check: are there duplicate (sess,win,seq) across arms? (would matter for canvas collision)
allkeys = defaultdict(set)
for r in rows:
    allkeys[(r['session_id'], int(r['window_index']), int(r['step.seq']))].add(r['arm_id'])
collide = {k: v for k, v in allkeys.items() if len(v) > 1}
print("\n(sess,win,seq) appearing in >1 arm:", len(collide))
for k, v in list(collide.items())[:5]:
    print("   ", k, v)
