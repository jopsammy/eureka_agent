#!/usr/bin/env python3
"""Gate NOT-over-weakened counterfactuals.

Drives the ACTUAL producer gates (this is intentional: item 3 asks whether the
surviving gates can still go red).  Only reads the real corpus and validates
in-memory mutations; writes nothing into the product tree.
"""
from __future__ import annotations
import copy
import importlib.util
import json
import os
import sys

REPO = r"D:\eureka_agent"
PRODUCER = os.path.join(REPO, "modules", "模块13_Homura-s-gun锚点契约", "ui", "real_snapshot.py")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_counterfactual.json")

spec = importlib.util.spec_from_file_location("rs_producer", PRODUCER)
rs = importlib.util.module_from_spec(spec)
sys.modules["rs_producer"] = rs
spec.loader.exec_module(rs)


def run_case(name, mutate, expect_code):
    snapshot = copy.deepcopy(BASELINE)
    mutate(snapshot)
    try:
        rs.validate_snapshot(snapshot, RECORDS, corpora=rs.CORPORA)
        raised = None
    except rs.SnapshotError as exc:
        raised = exc.code
    except AssertionError as exc:
        raised = f"AssertionError:{exc}"
    ok = raised == expect_code
    return {"id": name, "expected": expect_code, "raised": raised, "ok": ok}


def main():
    global BASELINE, RECORDS
    classifications = {}
    for corpus in rs.CORPORA:
        if corpus.classification_rel is not None:
            classifications[corpus.id] = rs.load_classification(rs.REPO_ROOT / corpus.classification_rel)
    RECORDS = rs.collect_records(rs.CORPORA, classifications)
    BASELINE = rs.build_snapshot(RECORDS, corpora=rs.CORPORA, document_root=rs.document_root_label(rs.CORPORA))

    cases = []

    # Case 1: member lens != status -> COUNT_MISMATCH
    def mut_lens(s):
        m = next(m for m in s["members"] if m["lens"] != "closed")
        m["lens"] = "closed"  # status stays; mechanical projection breaks

    cases.append(run_case("member_lens_status_mismatch", mut_lens, rs.COUNT_MISMATCH))

    # Case 2: counts.documents != len(members) -> COUNT_MISMATCH
    def mut_counts(s):
        s["counts"]["documents"] = int(s["counts"]["documents"]) + 1

    cases.append(run_case("counts_documents_mismatch", mut_counts, rs.COUNT_MISMATCH))

    # Case 3: root_leaf_count off by one -> ROOT_LEAF_COUNT
    def mut_root_count(s):
        s["root_leaf_count"] = int(s["root_leaf_count"]) - 1

    cases.append(run_case("root_leaf_count_off_by_one", mut_root_count, rs.ROOT_LEAF_COUNT))

    # Case 4 (extra): by_status sum broken -> COUNT_MISMATCH
    def mut_by_status(s):
        bs = dict(s["counts"]["by_status"])
        k = sorted(bs)[0]
        bs[k] = int(bs[k]) + 2
        s["counts"]["by_status"] = bs

    cases.append(run_case("by_status_sum_broken", mut_by_status, rs.COUNT_MISMATCH))

    # Case 5 (extra): duplicate identity in members -> DUPLICATE_IDENTITY (kept sorted)
    def mut_dup(s):
        s["members"].insert(1, copy.deepcopy(s["members"][0]))

    cases.append(run_case("duplicate_identity", mut_dup, rs.DUPLICATE_IDENTITY))

    # GREEN: untouched baseline validates cleanly
    green = {"raised": None}
    try:
        rs.validate_snapshot(copy.deepcopy(BASELINE), RECORDS, corpora=rs.CORPORA)
    except Exception as exc:  # noqa: BLE001
        green["raised"] = f"{type(exc).__name__}:{exc}"

    # Also prove the producer constant EXPECTED_FULL/EXPECTED_CORPUS_DOCUMENTS are gone
    removed_constants = {
        "EXPECTED_FULL": hasattr(rs, "EXPECTED_FULL"),
        "EXPECTED_CORPUS_DOCUMENTS": hasattr(rs, "EXPECTED_CORPUS_DOCUMENTS"),
    }

    result = {
        "baseline": {"documents": BASELINE["counts"]["documents"],
                     "by_status": BASELINE["counts"]["by_status"],
                     "lens": BASELINE["lens"]},
        "cases": cases,
        "green": green,
        "removed_frozen_constants_still_absent": removed_constants,
        "all_red": all(c["ok"] for c in cases),
        "green_ok": green["raised"] is None,
    }
    result["verdict"] = result["all_red"] and result["green_ok"]
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": result["verdict"], "cases": cases, "green": green,
                      "removed": removed_constants}, ensure_ascii=False))
    return 0 if result["verdict"] else 1


if __name__ == "__main__":
    sys.exit(main())
