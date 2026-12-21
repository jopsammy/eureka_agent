# -*- coding: utf-8 -*-
"""Re-derive 65-path / 136-point counts from chains after this leaf's live runs.

No overwrite of authoritative chains; writes counts_recompute.json only.
"""
import json
import os
from collections import Counter

BASE = r"D:\eureka_agent\test_reports\f24gb\channelB\live\chains"
OUT = r"D:\eureka_agent\test_reports\f24gb\w6_shardlive\counts_recompute.json"

with open(os.path.join(BASE, "path_status.json"), "r", encoding="utf-8") as fh:
    paths = json.load(fh)
with open(os.path.join(BASE, "point_chains.json"), "r", encoding="utf-8") as fh:
    pc = json.load(fh)

# This leaf's live overrides (path_id -> verdict). Observation shard keyed B05-E06
# is a case-id collision vs brief's B04-F06; do NOT touch path B05-E06.
OVER = {
    "B04-F12": "PASS",
    "B03-D10": "FAIL",
    "B04-F01": "UNDECIDABLE",
    "B04-F02": "UNDECIDABLE",
    "B04-F03": "UNDECIDABLE",
    "B04-F04": "UNDECIDABLE",
    "B04-F05": "UNDECIDABLE",
    "B05-E12": "UNDECIDABLE",
    "B05-E13": "UNDECIDABLE",
    "B05-E15": "UNDECIDABLE",
}
if "B04-F06" in paths:
    OVER["B04-F06"] = "UNDECIDABLE"


def norm(v):
    v = (v or "").strip()
    if v.upper() in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "TIMEOUT", "STALL"):
        return v.upper()
    return "—"


def counts_map(m):
    c = Counter(norm(v) for v in m.values())
    for k in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "TIMEOUT", "STALL", "—"):
        c.setdefault(k, 0)
    return dict(c)


before = {k: v.get("six_value") for k, v in paths.items()}
after = dict(before)
applied = {}
for k, v in OVER.items():
    if k in after:
        applied[k] = {"before": norm(before[k]), "after": v}
        after[k] = v

# point derivation
points = pc.get("points") or []
# map path -> verdict for lookup
def pv(path_id, mapping):
    return norm(mapping.get(path_id))

ORDER = ["PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "TIMEOUT", "STALL", "—"]


def worst(vals):
    for v in ("FAIL", "BLOCKED", "TIMEOUT", "STALL", "UNDECIDABLE", "—"):
        if v in vals:
            return v
    return "PASS"


def derive(mapping):
    cov = Counter()
    strict = Counter()
    missing_paths = set()
    for p in points:
        raw = p.get("path_ids") or []
        pids = [x.get("id") if isinstance(x, dict) else x for x in raw]
        pids = [x for x in pids if x]
        vals = []
        for pid in pids:
            if pid not in mapping:
                missing_paths.add(pid)
            vals.append(pv(pid, mapping))
        if not vals:
            cov["—"] += 1
            strict["—"] += 1
            continue
        if "PASS" in vals and "FAIL" not in vals:
            cov["PASS"] += 1
        else:
            cov[worst(vals)] += 1
        strict[worst(vals)] += 1
    return cov, strict, sorted(missing_paths)


cov_b, strict_b, miss = derive(before)
cov_a, strict_a, miss2 = derive(after)
res = {
    "schema": "f24gb.w6_shardlive.counts_recompute.v1",
    "generated_by": "F24-SHARDLIVE leaf 2026-11-08",
    "paths_total": len(paths),
    "paths_before": counts_map(before),
    "paths_after": counts_map(after),
    "path_overrides_applied": applied,
    "points_total": len(points),
    "points_missing_path_ids": miss,
    "points_coverage_before": dict(cov_b),
    "points_coverage_after": dict(cov_a),
    "points_strict_before": dict(strict_b),
    "points_strict_after": dict(strict_a),
    "note": "coverage = any mapped path PASS & no FAIL; strict = worst mapped path. "
            "Authoritative chains not overwritten; this is a derived view.",
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
