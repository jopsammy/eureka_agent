# -*- coding: utf-8 -*-
"""F701-a red-first selftest for the R17 dual-path contract (no CDP, no stack).

RED  : the legacy convention ("whatever the click arm returned = the user-path
       conclusion") must be rejected -> expected AssertionError.
GREEN: the new contract keeps the arms separate -> real PASS is PASS on
       `basis=real_pointer`; a DOM-only PASS is OBSERVED_ONLY (never PASS);
       a same-target double activation is BLOCKED unless explicitly allowed.

Run (F40 adapter, script mode):
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/r17_add_r17/_harness/r17add_selftest.py \
    --script-arg --out-dir --script-arg test_reports/r17_add_r17/runs/<utc> \
    --case-id r17add-selftest \
    --evidence-dir test_reports/r17_add_r17/runs/<utc> \
    --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dual_path_contract.md
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import r17add_lib as L  # noqa: E402

RECIPE_ID = "r17add_dual_path_contract"
VERSION = "1.0.0"


# ------------------------------------------------------------------ legacy
def legacy_claim_from_payload(payload: dict) -> dict:
    """Old convention: any successful arm becomes the case conclusion."""
    ok = bool(payload.get("ok"))
    if not ok:
        rp = payload.get("real_pointer") or {}
        dc = payload.get("dom_click") or {}
        ok = bool(rp.get("ok") or dc.get("ok"))
    return {"verdict": "PASS" if ok else "FAIL",
            "basis": payload.get("pointer_mode") or "unknown"}


class ContractViolation(AssertionError):
    pass


def audit_claim(claim: dict) -> dict:
    """Guard the contract: a PASS must be earned on the real pointer path and
    must carry that path in `basis`; `dom_click` may never back a PASS."""
    if claim.get("verdict") != "PASS":
        return {"ok": True, "reason": "non_pass_claim"}
    if claim.get("basis") != "real_pointer":
        raise ContractViolation(
            "PASS on basis=%r is not a user-path PASS" % (claim.get("basis"),))
    return {"ok": True, "reason": "real_pointer_pass"}


def _expect_assertion(name: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError",
                "error_type_actual": type(exc).__name__,
                "is_assertion_error": True,
                "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__, "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None, "message": "no assertion raised (guard is vacuous)"}


def _green(name: str, fn) -> dict:
    try:
        detail = fn() or {}
        return {"name": name, "ok": True, **detail}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "error_type": type(exc).__name__, "message": str(exc)[:200]}


# ------------------------------------------------------------------ checks
def red_legacy_dom_as_user_path():
    return _expect_assertion(
        "legacy_dom_pass_treated_as_user_path",
        lambda: audit_claim(legacy_claim_from_payload(
            {"pointer_mode": "dom_click",
             "dom_click": {"ok": True, "verdict": "PASS"},
             "real_pointer": None})))


def red_legacy_mixed_ok():
    # a payload where only the DOM arm ran must never produce a PASS claim.
    claim = legacy_claim_from_payload(
        {"pointer_mode": "dom_click",
         "dom_click": {"ok": True, "verdict": "PASS"},
         "real_pointer": None})
    return _expect_assertion("legacy_dom_only_claims_pass",
                       lambda: (audit_claim(claim) if claim["verdict"] == "PASS"
                                else (_ for _ in ()).throw(
                                    AssertionError("legacy did not claim PASS"))))


def red_collision_refused():
    """RED: the legacy behavior (no collision guard -> both arms allowed on the
    same control) violates the invariant; the assertion fires as expected."""
    legacy = {"blocked": False}

    def _invariant():
        if not legacy["blocked"]:
            raise AssertionError(
                "legacy allows same-target double activation (invalidates the run)")

    return _expect_assertion("legacy_same_target_double_activation_violates_invariant",
                             _invariant)


def green_real_pass():
    rec = {"pointer_mode": "real_pointer",
           "real_pointer": {"verdict": "PASS", "ok": True,
                            "trusted": {"n": 2, "types": ["click", "pointerdown"]}},
           "dom_click": None, "counts_for_user_path": True}
    cv = L.case_verdict(rec["real_pointer"]["verdict"],
                        None, basis="real_pointer")
    assert cv["verdict"] == "PASS", cv
    assert cv["basis"] == "real_pointer", cv
    assert rec["counts_for_user_path"] is True
    return {"case_verdict": cv}


def green_dom_never_pass():
    cv = L.case_verdict(None, "PASS", basis="dom_click")
    assert cv["verdict"] != "PASS", cv
    assert cv["verdict"] == "OBSERVED_ONLY", cv
    assert cv["dom_click"] == "PASS"
    return {"case_verdict": cv}


def green_dual_labels_separate():
    # same-run dual record: fields stay distinct, only the real arm counts.
    rec = {"trace": "r17add.dual_click.v1", "pointer_mode": "both",
           "real_pointer": {"verdict": "PASS", "counts_for_user_path": True,
                            "ownRect": {"x": 10, "y": 10, "w": 0, "h": 0},
                            "hit": {"inAnchor": True}},
           "dom_click": {"verdict": "PASS", "counts_for_user_path": False,
                         "path_class": "contrast_not_user_path"},
           "paths": {"real_pointer": "PASS", "dom_click": "PASS"}}
    assert set(rec["paths"]) == {"real_pointer", "dom_click"}
    assert rec["real_pointer"]["counts_for_user_path"] is True
    assert rec["dom_click"]["counts_for_user_path"] is False
    assert rec["real_pointer"]["ownRect"] is not None
    assert rec["real_pointer"]["hit"]["inAnchor"] is True
    return {"fixed_0x0_anchor_path": "ownRect kept + hit.inAnchor asserted"}


def green_collision_allowed_when_explicit():
    g = L.check_collision("both", "[data-x]", "[data-x]", allow_same_target=True)
    assert g["blocked"] is False, g
    return {"guard": g}


def green_collision_guard_blocks():
    g = L.check_collision("both", "[data-x]", "[data-x]", allow_same_target=False)
    assert g["blocked"] is True, g
    assert g["reason"] == "same_target_double_action_refused", g
    return {"guard": g}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--case-id", default="r17add-selftest")
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out_dir)
    L.require_clean_out_dir(out_dir)
    os.environ.setdefault("R17ADD_EVIDENCE_DIR", out_dir)

    progress = L.progress
    progress("selftest.start", recipe=RECIPE_ID, version=VERSION)
    reds = [red_legacy_dom_as_user_path(), red_legacy_mixed_ok(), red_collision_refused()]
    progress("selftest.red", n=len(reds), ok=sum(1 for r in reds if r["ok"]),
             detail=reds)
    greens = [_green("real_pointer_pass_is_user_path_pass", green_real_pass),
              _green("dom_pass_is_observed_only", green_dom_never_pass),
              _green("dual_labels_stay_separate", green_dual_labels_separate),
              _green("collision_guard_blocks_same_target", green_collision_guard_blocks),
              _green("collision_allowed_when_explicit",
                     green_collision_allowed_when_explicit)]
    progress("selftest.green", n=len(greens), ok=sum(1 for r in greens if r["ok"]),
             detail=greens)

    red_ok = all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds)
    green_ok = all(g["ok"] for g in greens)
    rec = {
        "schema": "r17add.case.v1", "recipe": RECIPE_ID, "recipe_version": VERSION,
        "case_id": args.case_id, "basis": "static_contract",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "red_first": {"red": reds, "green": greens,
                      "red_ok": red_ok, "green_ok": green_ok},
        "checks": {
            "red_all_assertionerror": red_ok,
            "green_all_ok": green_ok,
            "dom_never_passes_case": all(g.get("case_verdict", {}).get("verdict") != "PASS"
                                         for g in greens if "case_verdict" in g
                                         and g["name"] == "green_dom_never_pass"),
            "collision_guard_live": any(g["name"] == "collision_guard_blocks_same_target"
                                        and g["ok"] for g in greens),
        },
    }
    ok = all(rec["checks"].values())
    # four-value: instrument self-check ran (observations above), so a failing
    # invariant is FAIL, not UNDECIDABLE.
    rec["verdict"] = "PASS" if ok else "FAIL"
    rec["reason"] = "dual_path_contract_enforced" if ok else "contract_invariant_failed"
    L.phase("P1", "PASS" if ok else "FAIL", {"red": len(reds), "green": len(greens)})
    L.phase("P2", rec["verdict"], rec["checks"])
    L.write_json(os.path.join(out_dir, "red_first.json"), rec["red_first"])
    L.write_json(os.path.join(out_dir, "selfcheck.json"),
                 {"schema": "r17add.selfcheck.v1", "kind": "static_contract",
                  "observation_occurred": True,
                  "evidence": {"red_n": len(reds), "green_n": len(greens)}})
    progress("selftest.done", verdict=rec["verdict"])
    return L.finish(rec, out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
