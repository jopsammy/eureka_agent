# -*- coding: utf-8 -*-
"""W34-A INDEPENDENT self-verification for SPLIT_V9.

INDEPENDENCE: recompute reads ONLY the frozen PREREG rule (salt/holdout_frac) + the
input window list snapshot; it does NOT read split_v9_assignment.jsonl to derive
any split.  Only AFTER recomputing does it load the assignment file to compare.
"""
import json, os, re, math, hashlib
from collections import defaultdict

E3 = r"D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3"
RUN = r"D:\eureka_agent\test_reports\f38\f38b_w34_split_20261126T143106Z"
PREREG = os.path.join(E3, "SPLIT_V9_PREREG.md")
INPUT = os.path.join(RUN, "input_windows.jsonl")
ASSIGN = os.path.join(E3, "split_v9_assignment.jsonl")


def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ---- read rule from PREREG (independent of assignment) ----
txt = open(PREREG, encoding="utf-8").read()
m = re.search(r"```json\s*(\{.*?\})\s*```", txt, re.S)
rule = json.loads(m.group(1))
salt = rule["salt"]
frac = float(rule["holdout_frac"])
# verify PREREG body sha matches stamped value
b0 = txt.index("<!-- SPLIT-V9-BEGIN -->") + len("<!-- SPLIT-V9-BEGIN -->")
b1 = txt.index("<!-- SPLIT-V9-END -->")
body_sha = hashlib.sha256(txt[b0:b1].strip().encode("utf-8")).hexdigest()
stamped = re.search(r"frozen_body_sha256\s*=\s*([0-9a-f]{64})", txt)
stamp_ok = bool(stamped and stamped.group(1) == body_sha)

# ---- read input window list (input, not assignment) ----
wins = [json.loads(l) for l in open(INPUT, encoding="utf-8") if l.strip()]
g = defaultdict(list)
for w in wins:
    g[(w["arm"], w["empty_class"])].append(w["window_key"])


def h(k):
    return int(hashlib.sha256((salt + "|" + k).encode("utf-8")).hexdigest(), 16)


recomputed = {}
for strat, W in g.items():
    R = sorted(W, key=lambda k: (h(k), k))
    n_hold = math.floor(frac * len(W))
    for i, k in enumerate(R):
        recomputed[k] = "holdout" if i < n_hold else "calibration"

# ---- NOW load assignment and compare ----
applied = {}
for l in open(ASSIGN, encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        applied[r["window_key"]] = r

match = 0
mismatch = []
for k, sp in recomputed.items():
    if k in applied and applied[k]["split"] == sp and applied[k].get("regime") == "V9":
        match += 1
    else:
        mismatch.append({"window_key": k, "recomputed": sp, "applied": applied.get(k)})
total = len(recomputed)
extra = set(applied) - set(recomputed)

verify = {
    "prereg_path": PREREG,
    "prereg_sha256": sha256_file(PREREG),
    "prereg_body_sha256": body_sha,
    "prereg_body_sha_stamp_ok": stamp_ok,
    "rule": rule,
    "input_windows": len(wins),
    "assignment_path": ASSIGN,
    "assignment_sha256": sha256_file(ASSIGN),
    "recomputed_total": total,
    "match": match,
    "mismatch": mismatch,
    "extra_in_assignment": sorted(extra),
    "identical_100pct": (match == total and total == len(wins) and not mismatch and not extra),
}
with open(os.path.join(RUN, "verify.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(verify, fh, ensure_ascii=False, indent=2)

print("prereg body sha stamp ok:", stamp_ok)
print("recomputed_total=%d match=%d mismatch=%d extra=%d identical_100pct=%s"
      % (total, match, len(mismatch), len(extra), verify["identical_100pct"]))
if mismatch:
    print("first mismatch:", mismatch[0])
