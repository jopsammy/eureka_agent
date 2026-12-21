# -*- coding: utf-8 -*-
"""E2 blind re-derivation for f24 B-07b case20 (read-only).

Facts mode:
  python rederive_case20.py facts
    -> prints one JSON line with round counts, the *original* recalc-script matrix
       keys (replicated from f13_b4_case20_recalc.py:52-56), a corrected per-type
       matrix, criterion checks, and the chain-comparison object mismatch evidence.

Red-first modes (two-run proof for the new judges):
  python rederive_case20.py check-matrix --expect 5   # GREEN -> exit 0
  python rederive_case20.py check-matrix --expect 6   # RED   -> AssertionError, exit 1
  python rederive_case20.py check-valid  --expect 7   # GREEN -> exit 0
  python rederive_case20.py check-valid  --expect 99  # RED   -> AssertionError, exit 1

No writes: every path below is opened read-only.
"""
import argparse
import glob
import json
import os
import sys

ROOT = r"d:\eureka_agent"
EV_DIR = os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case20_threetype")
sys.path.insert(0, ROOT)


def file_kind(name):
    if name.startswith("dc_"):
        return "direct/contract"
    if name.startswith("da_"):
        return "direct/anchor"
    if name.startswith("dg_"):
        return "direct/GN-004"
    if name.startswith("p2_"):
        return "prompt(补跑)"
    if name.startswith("p_"):
        return "prompt(首跑)"
    return None


def load_rounds():
    out = []
    for p in sorted(glob.glob(os.path.join(EV_DIR, "*.json")), key=os.path.getmtime):
        name = os.path.basename(p)
        if name in ("summary.json", "recalc_summary.json"):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            d = json.load(f)
        d["_file"] = name
        d["_kind"] = file_kind(name)
        out.append(d)
    return out


def original_matrix_keys(rounds):
    """Replicate f13_b4_case20_recalc.py:51-56 exactly."""
    matrix = {}
    for d in rounds:
        kind = d["_kind"]
        if kind is None:
            continue
        typ = kind.split("/", 1)[1] if "/" in kind else kind
        form = "direct" if kind.startswith("direct") else "prompt"
        matrix.setdefault("%s:%s" % (form, typ), []).append(d["_file"])
    return sorted(matrix)


def corrected_cells(rounds, valid_only):
    cells = set()
    for d in rounds:
        if valid_only and d.get("verdict") != "通过":
            continue
        kind = d["_kind"]
        if kind is None:
            continue
        form = "direct" if kind.startswith("direct") else "prompt"
        typ = d.get("type")
        if typ:
            cells.add("%s:%s" % (form, typ))
    return sorted(cells)


def ledger_last(sid):
    try:
        from test_reports.f13_b4_lib import ledger_chain
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    chain = ledger_chain(sid)
    types = [e.get("event_type") for e in chain]
    return {"events": len(chain), "last_event_type": types[-1] if types else None, "chain": types}


def build_facts():
    rounds = load_rounds()
    valid = [d for d in rounds if d.get("verdict") == "通过"]
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("valid rounds >= 6", len(valid) >= 6, "valid=%d total=%d" % (len(valid), len(rounds)))
    add("envelope schema aligned (all valid)",
        all((d.get("envelope_check") or {}).get("pass") is True for d in valid),
        "n=%d" % len(valid))
    add("state-machine segment order monotonic (all valid)",
        all((d.get("machine") or {}).get("seq_monotonic") is True
            and (d.get("machine") or {}).get("segment_order_ok") is True for d in valid),
        "n=%d" % len(valid))
    add("awaiting_human exactly 1 + dissolved (all valid)",
        all((d.get("c3_wait12") or {}).get("question_asked_count") == 1
            and (d.get("c3_wait12") or {}).get("awaiting_human_seen") is True
            and (d.get("c3_wait12") or {}).get("dissolved_after_ruling") is True for d in valid),
        "n=%d" % len(valid))
    cells_valid = corrected_cells(rounds, valid_only=True)
    add("3 types x 2 forms covered (valid rounds only)",
        len(cells_valid) >= 6, "cells=%s" % cells_valid)

    # chain-comparison object mismatch evidence (the script's diagnostic field)
    chain_rows = []
    mismatch = 0
    for d in valid:
        sid = d.get("sub_id") or (d.get("envelope") or {}).get("submission_id") or ""
        if not sid:
            continue
        archived_final = (d.get("process") or {}).get("final_status") or d.get("final_status")
        lg = ledger_last(sid)
        last = lg.get("last_event_type")
        consistent = archived_final in (None, last) or archived_final == last
        if not consistent:
            mismatch += 1
        chain_rows.append({
            "file": d["_file"],
            "archived_final_status": archived_final,
            "ledger_last_event_type": last,
            "ledger_events": lg.get("events"),
            "compared_equal": consistent,
        })

    facts = {
        "case": "case20",
        "evidence_dir": os.path.relpath(EV_DIR, ROOT),
        "total_rounds": len(rounds),
        "valid_rounds": len(valid),
        "invalid_rounds": len(rounds) - len(valid),
        "invalid_rounds_with_unknown_final": [
            d["_file"] for d in rounds
            if (d.get("process") or {}).get("final_status", d.get("final_status")) == "unknown"
        ],
        "original_matrix_keys": original_matrix_keys(rounds),
        "original_matrix_key_count": len(original_matrix_keys(rounds)),
        "original_matrix_len_ge_6": len(original_matrix_keys(rounds)) >= 6,
        "corrected_cells_all_rounds": corrected_cells(rounds, valid_only=False),
        "corrected_cells_valid_only": cells_valid,
        "criterion_checks": checks,
        "criterion_level_pass": all(c["ok"] for c in checks),
        "chain_compare_mismatch_count": mismatch,
        "chain_compare_rows": chain_rows,
        "chain_compare_note": (
            "archived 'final_status' (case verdict vocabulary, e.g. rejected/execution_failed) "
            "is compared with the live ledger's last 'event_type' (ledger vocabulary); "
            "different domains -> the False is a comparison-object mismatch, not a product fact."
        ),
        "verdict_cause": (
            "aggregate verdict uses len(valid)>=6 AND len(matrix)>=6; matrix keying collapses "
            "prompt types into run-batch keys ('prompt(首跑)'/'prompt(补跑)'), yielding 5 keys, "
            "so len(matrix)>=6 is structurally unsatisfiable."
        ),
    }
    return facts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["facts", "check-matrix", "check-valid"])
    ap.add_argument("--expect", type=int, default=None)
    args = ap.parse_args()
    facts = build_facts()

    if args.mode == "facts":
        print("FACTS " + json.dumps(facts, ensure_ascii=True, sort_keys=True))
        return 0

    if args.mode == "check-matrix":
        actual = facts["original_matrix_key_count"]
        assert actual == args.expect, "expected original matrix key count %r, actual %r" % (args.expect, actual)
        print("OK matrix keys=%d expect=%d" % (actual, args.expect))
        return 0

    actual = facts["valid_rounds"]
    assert actual == args.expect, "expected valid rounds %r, actual %r" % (args.expect, actual)
    print("OK valid rounds=%d expect=%d" % (actual, args.expect))
    return 0


if __name__ == "__main__":
    sys.exit(main())
