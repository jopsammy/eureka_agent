#!/usr/bin/env python3
"""U8 optimality certificate: refute every larger set instead of tracking a maximum.

Independent of check_independent_set.compute_mis (which enumerates 2^11 masks and
tracks the best size).  This script:
  1. builds the raw 12-node conflict graph and certifies RAW_MIS by refuting all
     independent sets of size raw+1..12;
  2. certifies the unitized 11-unit MIS reported by compute_mis the same way;
  3. reports the unitization effect (a merged unit inherits the union of its
     members' conflicts, so raw MIS can exceed unitized MIS).

Exit codes: 0 = certificates hold, 1 = certificate broken, 2 = input error.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_independent_set as base  # noqa: E402


def conflict_set(edges):
    result = set()
    for edge in edges:
        if edge["type"] == "schedule_parallel":
            continue
        result.add(frozenset((edge["from"], edge["to"])))
    return result


def independent(combo, conflicts):
    return all(frozenset(pair) not in conflicts
               for pair in itertools.combinations(combo, 2))


def max_by_refutation(items, conflicts):
    for size in range(len(items), 0, -1):
        hits = [combo for combo in itertools.combinations(items, size)
                if independent(combo, conflicts)]
        if hits:
            return size, sorted(hits[0])
    return 0, []


def main() -> int:
    model = base.embedded_model()
    nodes = model["nodes"]
    raw_conflicts = conflict_set(model["edges"])
    raw_size, raw_nodes = max_by_refutation(nodes, raw_conflicts)

    unit_ids = list(model["units"])
    unit_groups = [model["units"][uid]["nodes"] for uid in unit_ids]
    lookup = base.unit_lookup(model)
    unit_conflicts = set()
    for edge in model["edges"]:
        if edge["type"] == "schedule_parallel":
            continue
        ua = lookup[edge["from"]]
        ub = lookup[edge["to"]]
        if ua != ub:
            unit_conflicts.add(frozenset((ua, ub)))
    unit_size, unit_groups_hit = max_by_refutation(unit_ids, unit_conflicts)

    reported_size, reported_groups = base.compute_mis(model, float("inf"))
    reported_conflicts, _, _ = base.analyze_groups(reported_groups, model["edges"])

    certificate = {
        "raw_mis": raw_size,
        "unit_mis_by_refutation": unit_size,
        "unit_mis_reported": reported_size,
        "reported_set_conflicts": len(reported_conflicts),
        "raw_at_least_unit": raw_size >= unit_size,
        "unit_matches_report": unit_size == reported_size,
        "raw_optimal": all(not independent(combo, raw_conflicts)
                           for size in range(raw_size + 1, len(nodes) + 1)
                           for combo in itertools.combinations(nodes, size)),
        "unit_optimal": all(not independent(combo, unit_conflicts)
                            for size in range(unit_size + 1, len(unit_ids) + 1)
                            for combo in itertools.combinations(unit_ids, size)),
    }
    ok = (certificate["raw_at_least_unit"] and certificate["unit_matches_report"]
          and certificate["reported_set_conflicts"] == 0
          and certificate["raw_optimal"] and certificate["unit_optimal"])

    print("=== U8 MIS optimality certificate (refutation path) ===")
    print(f"RAW_MIS: {raw_size}")
    print(f"RAW_MIS_NODES: {', '.join(raw_nodes)}")
    print(f"UNITIZED_MIS: {unit_size}")
    print(f"REPORTED_MIS: {reported_size}")
    print(f"REPORTED_SET_CONFLICTS: {len(reported_conflicts)}")
    print(f"UNITIZATION_EFFECT: raw {raw_size} vs unitized {unit_size} "
          f"(merged unit inherits the union of its members' conflict edges)")
    print(f"CERT_RAW_OPTIMAL: {'PASS' if certificate['raw_optimal'] else 'FAIL'}"
          f" (no independent set of size {raw_size + 1}..{len(nodes)} among {len(nodes)} nodes)")
    print(f"CERT_UNIT_OPTIMAL: {'PASS' if certificate['unit_optimal'] else 'FAIL'}"
          f" (no independent set of size {unit_size + 1}..{len(unit_ids)} among {len(unit_ids)} units)")
    print(f"CERT_REPORTED_SET: {'PASS' if len(reported_conflicts) == 0 else 'FAIL'}"
          f" (reported witness is conflict-free)")
    print(f"CERT_MATCH: {'PASS' if unit_size == reported_size else 'FAIL'}"
          f" (refutation path == compute_mis path)")
    print(f"RESULT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
