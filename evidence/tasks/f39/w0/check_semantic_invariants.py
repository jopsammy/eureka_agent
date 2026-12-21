# -*- coding: utf-8 -*-
"""f39 W0 semantic invariants that JSON Schema cannot express.

Covers P2-3 (target run cause != cascade), targetRunId membership, affected
projection, cascade coverage, root affected-excludes-root, root target-run
exception. Includes single-rule red-first mutations.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

RULES = {
    "target_cause": True,
    "target_membership": True,
    "projection": True,
    "cascade_coverage": True,

    "root_target_run": True,
}


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def run_keys(runs):
    return {(r["sessionId"], r["runId"]) for r in runs}


def check_cluster(doc, rules):
    v = []
    target = doc.get("targetRunId")
    runs = doc.get("affectedRuns", [])
    affected = set(doc.get("affected", []))
    projected = {r["sessionId"] for r in runs}
    if rules["target_cause"] and target:
        for r in runs:
            if r["runId"] == target and r.get("cause") == "cascade":
                v.append("target run cause=cascade")
    if rules["target_membership"] and target:
        if target not in {r["runId"] for r in runs}:
            v.append("targetRunId not in affectedRuns")
    if rules["projection"] and affected != projected:
        v.append(f"affected projection mismatch: affected={sorted(affected)} projected={sorted(projected)}")
    if rules["cascade_coverage"]:
        expected = run_keys([r for r in runs if r["runId"] != target])
        actual = run_keys(doc.get("cascade", []))
        if expected != actual:
            v.append(f"cascade coverage mismatch: expected={sorted(expected)} actual={sorted(actual)}")
    return v


def check_root(doc, rules):
    v = []
    target = doc.get("targetSessionId")
    runs = doc.get("affectedRuns", [])
    affected = set(doc.get("affected", []))
    projected = {r["sessionId"] for r in runs}
    if rules["projection"] and affected != (projected - {target}):
        v.append(f"root affected projection mismatch: affected={sorted(affected)} expected={sorted(projected - {target})}")
    if rules["root_target_run"] and doc.get("targetRunId"):
        if doc["targetRunId"] in {r["runId"] for r in runs}:
            v.append("root targetRunId must not appear in affectedRuns")
    if rules["cascade_coverage"]:
        expected = run_keys(runs)
        actual = run_keys(doc.get("cascade", []))
        if expected != actual:
            v.append(f"root cascade coverage mismatch: expected={sorted(expected)} actual={sorted(actual)}")
    return v


def main() -> int:
    results = []

    def add(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": detail})

    valid_cluster = [
        "valid_human_with_target_and_cascade.json",
        "valid_activity_idle_target_descendant_running.json",
        "valid_target_only_running.json",
        "valid_all_kernel_only.json",
    ]
    for name in valid_cluster:
        v = check_cluster(load(FIX / "cluster" / name), RULES)
        add(f"valid cluster/{name} semantic invariants", not v, "; ".join(v))

    valid_root = ["valid_guard_root.json", "valid_human_root.json", "valid_guard_all_silent.json"]
    for name in valid_root:
        v = check_root(load(FIX / "root" / name), RULES)
        add(f"valid root/{name} semantic invariants", not v, "; ".join(v))

    invalid_cluster = {
        "semantic_invalid_target_cascade.json": "target run cause=cascade",
        "semantic_invalid_target_not_in_affected.json": "targetRunId not in affectedRuns",
        "semantic_invalid_projection_mismatch.json": "affected projection mismatch",
        "semantic_invalid_cascade_wrong.json": "cascade coverage mismatch",
    }
    for name, needle in invalid_cluster.items():
        v = check_cluster(load(FIX / "cluster" / name), RULES)
        add(f"semantic invalid cluster/{name} detected", any(needle in x for x in v), "; ".join(v))

    invalid_root = {
        "semantic_invalid_affected_includes_root.json": "root affected projection mismatch",
        "semantic_invalid_projection_mismatch.json": "root affected projection mismatch",
        "semantic_invalid_target_run_in_affected.json": "root targetRunId must not appear in affectedRuns",
    }
    for name, needle in invalid_root.items():
        v = check_root(load(FIX / "root" / name), RULES)
        add(f"semantic invalid root/{name} detected", any(needle in x for x in v), "; ".join(v))

    # single-rule red-first mutations (counterfactual: the illegal fixture must pass)
    red = []
    doc = load(FIX / "cluster" / "semantic_invalid_target_cascade.json")
    red.append(("RED disable target_cause rule => invalid target-cascade fixture passes",
                not check_cluster(doc, {**RULES, "target_cause": False})))
    doc = load(FIX / "cluster" / "semantic_invalid_target_not_in_affected.json")
    red.append(("RED disable target_membership rule => invalid target-missing fixture passes",
                not check_cluster(doc, {**RULES, "target_membership": False})))
    doc = load(FIX / "cluster" / "semantic_invalid_projection_mismatch.json")
    red.append(("RED disable projection rule => invalid projection fixture passes",
                not check_cluster(doc, {**RULES, "projection": False})))
    doc = load(FIX / "cluster" / "semantic_invalid_cascade_wrong.json")
    red.append(("RED disable cascade_coverage rule => invalid cascade fixture passes",
                not check_cluster(doc, {**RULES, "cascade_coverage": False})))
    doc = load(FIX / "root" / "semantic_invalid_affected_includes_root.json")
    red.append(("RED disable projection rule => invalid root affected-includes-target fixture passes",
                not check_root(doc, {**RULES, "projection": False})))
    doc = load(FIX / "root" / "semantic_invalid_target_run_in_affected.json")
    red.append(("RED disable root_target_run rule => invalid root-target-run fixture passes",
                not check_root(doc, {**RULES, "root_target_run": False})))

    for name, flipped in red:
        add(name, flipped, f"flipped_to_pass={flipped}")

    ok_all = all(r["ok"] for r in results)
    out = {"generated_at": "2026-11-06", "scope": "f39 W0 semantic invariants", "all_ok": ok_all,
           "checks_total": len(results), "checks_failed": sum(1 for r in results if not r["ok"]),
           "results": results}
    (HERE / "semantic_invariants.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [("OK  " if r["ok"] else "FAIL") + " | " + r["name"] + ((" | " + r["detail"]) if r["detail"] else "")
             for r in results]
    lines.append(f"\nTOTAL {len(results)} | FAILED {out['checks_failed']} | ALL_OK={ok_all}")
    (HERE / "semantic_invariants.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
