# -*- coding: utf-8 -*-
"""Re-derive 65/136 counts from the b2_run_20261108 authoritative baseline.

Baseline = b2_run_20261108_brief.md §5.1 explicit lists (NOT the stale
path_status.json six_value). Deltas = this F24-SHARDLIVE leaf's live runs.
Validation: baseline derivation must reproduce b2_run §5.2 (cov 73/19/44/0/0;
strict 53/31/52/0/0). Writes counts_recompute.json (derived view only).
"""
import json
import os
from collections import Counter

BASE = r"D:\eureka_agent\test_reports\f24gb\channelB\live\chains"
OUT = r"D:\eureka_agent\test_reports\f24gb\w6_shardlive\counts_recompute.json"

with open(os.path.join(BASE, "point_chains.json"), "r", encoding="utf-8") as fh:
    pc = json.load(fh)
points = pc.get("points") or []

PASS_B = """B01-G01 B01-G02 B01-G03 B01-G04 B01-G05 B01-G06 B01-G08 B01-G09
B02-V02 B02-V03 B02-V05 B02-V06 B02-V07 B02-V09 B02-V10 B02-V12 B02-V13 B02-V14
B03-D01 B03-D04 B03-D05 B03-D08 B03-D09 B03-D10
B04-F14
B05-E01 B05-E02 B05-E04 B05-E06 B05-E08 B05-E09 B05-E14""".split()
UND_B = "B01-G07 B02-V04 B02-V08 B03-D02 B03-D03 B03-D06 B03-D07".split()
BLK_B = """B02-V01 B03-D11
B04-F01 B04-F02 B04-F03 B04-F04 B04-F05 B04-F06 B04-F07 B04-F08 B04-F10 B04-F11
B04-F12 B04-F13 B04-F15 B04-F16
B05-E03 B05-E05 B05-E07 B05-E10 B05-E11 B05-E12 B05-E13 B05-E15""".split()
DASH_B = "B02-V11 B04-F09".split()

baseline = {}
for x in PASS_B:
    baseline[x] = "PASS"
for x in UND_B:
    baseline[x] = "UNDECIDABLE"
for x in BLK_B:
    baseline[x] = "BLOCKED"
for x in DASH_B:
    baseline[x] = "—"

DELTA = {
    "B04-F12": "PASS",          # BLOCKED -> PASS
    "B03-D10": "FAIL",          # PASS -> FAIL
    "B04-F01": "UNDECIDABLE", "B04-F02": "UNDECIDABLE", "B04-F03": "UNDECIDABLE",
    "B04-F04": "UNDECIDABLE", "B04-F05": "UNDECIDABLE", "B04-F06": "UNDECIDABLE",
    "B05-E12": "UNDECIDABLE", "B05-E13": "UNDECIDABLE", "B05-E15": "UNDECIDABLE",
}
after = dict(baseline)
applied = {}
for k, v in DELTA.items():
    applied[k] = {"before": baseline.get(k), "after": v}
    after[k] = v


def worst(vals):
    for v in ("FAIL", "TIMEOUT", "STALL", "UNDECIDABLE", "BLOCKED", "—"):
        if v in vals:
            return v
    return "PASS"


def derive(mapping):
    cov, strict = Counter(), Counter()
    missing = []
    for p in points:
        raw = p.get("path_ids") or []
        pids = [x.get("id") if isinstance(x, dict) else x for x in raw]
        pids = [x for x in pids if x]
        vals = []
        for pid in pids:
            if pid not in mapping:
                missing.append(pid)
            vals.append(mapping.get(pid, "—"))
        if not vals:
            cov["—"] += 1; strict["—"] += 1; continue
        cov["PASS" if ("PASS" in vals and "FAIL" not in vals) else worst(vals)] += 1
        strict[worst(vals)] += 1
    return cov, strict, sorted(set(missing))


def fill(c):
    for k in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "TIMEOUT", "STALL", "—"):
        c.setdefault(k, 0)
    return dict(c)


cov_b, strict_b, miss = derive(baseline)
cov_a, strict_a, _ = derive(after)
res = {
    "schema": "f24gb.w6_shardlive.counts_recompute.v2",
    "generated_by": "F24-SHARDLIVE leaf 2026-11-08",
    "baseline_source": "ledger/b2_run_20261108_brief.md §5.1 (authoritative re-derivation)",
    "paths_total": len(baseline),
    "paths_before": fill(Counter(baseline.values())),
    "paths_after": fill(Counter(after.values())),
    "path_deltas": applied,
    "points_total": len(points),
    "points_missing_path_ids": miss,
    "points_coverage_before": fill(cov_b),
    "points_coverage_after": fill(cov_a),
    "points_strict_before": fill(strict_b),
    "points_strict_after": fill(strict_a),
    "validation": {
        "b2run_cov_baseline_expected": {"PASS": 73, "UNDECIDABLE": 19, "BLOCKED": 44},
        "b2run_strict_baseline_expected": {"PASS": 53, "UNDECIDABLE": 31, "BLOCKED": 52},
        "derived_matches_expected": (
            fill(cov_b).get("PASS") == 73 and fill(cov_b).get("UNDECIDABLE") == 19
            and fill(cov_b).get("BLOCKED") == 44
            and fill(strict_b).get("PASS") == 53 and fill(strict_b).get("UNDECIDABLE") == 31
            and fill(strict_b).get("BLOCKED") == 52),
    },
    "note": "coverage = any mapped path PASS & no FAIL; strict = worst mapped path. "
            "Authoritative chains untouched; derived view.",
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
