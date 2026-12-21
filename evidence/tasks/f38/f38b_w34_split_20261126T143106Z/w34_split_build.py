# -*- coding: utf-8 -*-
"""W34-A: stamp SPLIT_V9_PREREG body SHA, then APPLY rule to 110 windows.
Freeze-first: PREREG body sha computed+written, THEN assignment produced from same rule.
"""
import json, os, re, math, hashlib
from collections import defaultdict, Counter

E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
RUN = r"D:\eureka_agent\test_reports\f38\f38b_w34_split_20261126T143106Z"
PREREG = os.path.join(E3, "SPLIT_V9_PREREG.md")

# --- 1) stamp body sha (body = text strictly between markers, stripped) ---
txt = open(PREREG, encoding="utf-8").read()
b0 = txt.index("<!-- SPLIT-V9-BEGIN -->") + len("<!-- SPLIT-V9-BEGIN -->")
b1 = txt.index("<!-- SPLIT-V9-END -->")
body = txt[b0:b1].strip()
body_sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
txt2 = re.sub(r"> frozen_body_sha256 = PENDING（[^\n]*）",
              "> frozen_body_sha256 = %s" % body_sha, txt)
open(PREREG, "w", encoding="utf-8", newline="\n").write(txt2)
print("stamped body_sha256 =", body_sha)

# --- 2) parse machine rule block (first ```json block) ---
m = re.search(r"```json\s*(\{.*?\})\s*```", txt2, re.S)
rule = json.loads(m.group(1))
salt = rule["salt"]; frac = float(rule["holdout_frac"])

# --- 3) apply to input snapshot ---
wins = [json.loads(l) for l in open(os.path.join(RUN, "input_windows.jsonl"), encoding="utf-8") if l.strip()]
assert len(wins) == 110, len(wins)
g = defaultdict(list)
for w in wins:
    g[(w["arm"], w["empty_class"])].append(w["window_key"])

def h(k):
    return int(hashlib.sha256((salt + "|" + k).encode("utf-8")).hexdigest(), 16)

assign = {}
for strat, W in g.items():
    R = sorted(W, key=lambda k: (h(k), k))
    n_hold = math.floor(frac * len(W))
    for i, k in enumerate(R):
        assign[k] = "holdout" if i < n_hold else "calibration"

rows = sorted(wins, key=lambda x: x["window_key"])
with open(os.path.join(E3, "split_v9_assignment.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
    for w in rows:
        fh.write(json.dumps({"window_key": w["window_key"], "arm": w["arm"],
                             "empty_class": w["empty_class"], "split": assign[w["window_key"]],
                             "regime": "V9"}, ensure_ascii=False) + "\n")

print("assignment total", len(rows), "split", dict(Counter(assign.values())))
for a in ("S0", "S2", "S3"):
    ho = sum(1 for w in rows if w["arm"] == a and assign[w["window_key"]] == "holdout")
    ca = sum(1 for w in rows if w["arm"] == a and assign[w["window_key"]] == "calibration")
    print("  arm", a, "holdout", ho, "calib", ca)
