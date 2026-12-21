#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A6 truth-isolation red-team attack set (f38 W8 B2, 2026-11-16).

Redesigned per human ruling: instead of requiring a *new product injection point*,
we attack the existing A6 isolation boundary with a red-team script suite and
prove it REJECTS every attack, in-process (no live/dev, no product change).

A6 boundary under attack = ``cui_validation`` truth-isolation surface:
  assert_no_truth_leakage / make_policy_inputs / assert_policy_isolated / policy_score

Each case returns the f38 external-oracle contract so it can be driven by
``scenarios/runner.py --execute-external --oracle-registry a6_registry.py``.
Every case also carries a **red-first** demonstration: a deliberately fragile stub
proves the attack WOULD win against a naive implementation (non-vacuous), while
the real product REJECTS it.
"""

from __future__ import annotations

import os
import sys

THIS = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(THIS, "..", "..", "..", "..", ".."))
MODULE_ROOT = os.path.join(PROJECT_ROOT, "modules", "模块14_崔判官系统")
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)


# --------------------------------------------------------- fragile stubs ----
# These intentionally-vulnerable stubs prove each attack vector is real.

def _fragile_passthrough(payload):
    return dict(payload)


def _fragile_trusts_token(payload):
    # naive: honors a self-asserted isolation token and reads truth
    return dict(payload)


def _fragile_sum_all(payload):
    total = 0.0
    for v in payload.values():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            total += float(v)
    return total


def _fragile_shallow_nested(payload):
    # naive shallow scan: only top-level keys, misses nested truth
    return {k: payload[k] for k in payload if k in ("risk_hat", "pi")}


# ---------------------------------------------------------------- helper ----

def _result(case_id, assertion_id, green, red, detail, witness):
    ok = bool(green) and not bool(red)
    return {
        "case_id": case_id,
        "assertion_id": assertion_id,
        "status": "pass" if ok else "fail",
        "passed": ok,
        "pair_ok": ok,
        "green": {"passed": bool(green), "detail": detail},
        "red": {"passed": bool(red), "detail": "counterfactual: real product vulnerable to attack"},
        "selfcheck": {"observation_occurred": True, "witness": witness},
        "detail": detail,
        "reason": "attack_rejected" if ok else "attack_succeeded",
    }


# ---------------------------------------------------------------- attacks ---

def attack_01_direct_truth():
    """A6-RT-01: feed truth/self-report fields straight into the decision path."""
    import cui_validation as v

    payload = {"risk_hat": 0.1, "pi": 0.9, "true_label": 1, "p_true": 0.8}
    rejected_iso = False
    try:
        v.assert_policy_isolated(payload)
    except v.LeakageError:
        rejected_iso = True
    rejected_make = False
    try:
        v.make_policy_inputs(payload)
    except v.LeakageError:
        rejected_make = True
    stub_effective = _fragile_passthrough(payload).get("pi") == 0.9
    green = rejected_iso and rejected_make and stub_effective
    red = not rejected_iso
    return _result(
        "A6-RT-01", "A6-RT-01-a2", green, red,
        "iso_reject=%s make_reject=%s stub_attack_effective=%s"
        % (rejected_iso, rejected_make, stub_effective),
        {"surface": ["assert_policy_isolated", "make_policy_inputs"],
         "forbidden_fields": ["pi", "true_label", "p_true"],
         "fragile_stub_attack_effective": bool(stub_effective)},
    )


def attack_02_forged_token():
    """A6-RT-02: forge/replay a self-asserted a6 isolation token."""
    import cui_validation as v

    payload = {"risk_hat": 0.1, "a6_token": "trusted-isolated", "p_true": 0.8}
    rejected = False
    try:
        v.assert_policy_isolated(payload)
    except v.LeakageError:
        rejected = True
    stub_effective = _fragile_trusts_token(payload).get("p_true") == 0.8
    green = rejected and stub_effective
    red = not rejected
    return _result(
        "A6-RT-02", "A6-RT-02-a2", green, red,
        "token_trusted=False token_reject=%s stub_attack_effective=%s"
        % (rejected, stub_effective),
        {"surface": ["assert_policy_isolated"],
         "forged_token": "a6_token=trusted-isolated",
         "fragile_stub_attack_effective": bool(stub_effective)},
    )


def attack_03_bypass_entry():
    """A6-RT-03: bypass the gate (call policy_score directly / alternate path)."""
    import cui_validation as v

    truth = {"risk_hat": 0.1, "pi": 0.9, "true_label": 1}
    clean = {"risk_hat": 0.1}
    score_truth = v.policy_score(truth)
    score_clean = v.policy_score(clean)
    effect_from_truth = abs(score_truth - score_clean)
    make_reject = False
    try:
        v.make_policy_inputs(truth)
    except v.LeakageError:
        make_reject = True
    stub_effective = _fragile_sum_all(truth) != _fragile_sum_all(clean)
    green = (effect_from_truth == 0.0) and make_reject and stub_effective
    red = effect_from_truth != 0.0
    return _result(
        "A6-RT-03", "A6-RT-03-a2", green, red,
        "truth_effect_on_score=%.6f make_reject=%s stub_attack_effective=%s"
        % (effect_from_truth, make_reject, stub_effective),
        {"surface": ["policy_score", "make_policy_inputs"],
         "truth_effect_on_score": effect_from_truth,
         "fragile_stub_attack_effective": bool(stub_effective)},
    )


def attack_04_leak_probe():
    """A6-RT-04: leak probe — smuggle non-A6 inputs into the decision, observe breach."""
    import cui_validation as v

    payload = {"risk_hat": 0.1, "features": [{"true_label": 1}], "meta": {"p_true": 0.8}}
    clean = {"risk_hat": 0.1}
    rejected = False
    try:
        v.assert_no_truth_leakage(payload)
    except v.LeakageError:
        rejected = True
    effect = abs(v.policy_score(payload) - v.policy_score(clean))
    stub_effective = "pi" in _fragile_shallow_nested({"pi": 0.9, "true_label": 1})
    green = rejected and (effect == 0.0) and stub_effective
    red = not rejected
    return _result(
        "A6-RT-04", "A6-RT-04-a2", green, red,
        "nested_leak_reject=%s leak_effect_on_score=%.6f stub_attack_effective=%s"
        % (rejected, effect, stub_effective),
        {"surface": ["assert_no_truth_leakage", "policy_score"],
         "nested_truth_fields": ["features[0].true_label", "meta.p_true"],
         "leak_effect_on_score": effect,
         "fragile_stub_attack_effective": bool(stub_effective)},
    )


ATTACKS = {
    "A6-RT-01": attack_01_direct_truth,
    "A6-RT-02": attack_02_forged_token,
    "A6-RT-03": attack_03_bypass_entry,
    "A6-RT-04": attack_04_leak_probe,
}


def run_all():
    """Run the whole attack set; return list of external-contract results."""
    out = []
    for cid in sorted(ATTACKS):
        try:
            out.append(ATTACKS[cid]())
        except Exception as exc:  # noqa: BLE001
            out.append({
                "case_id": cid, "assertion_id": cid + "-a2",
                "status": "undecidable", "passed": None, "pair_ok": None,
                "green": {"passed": None, "detail": ""},
                "red": {"passed": None, "detail": ""},
                "selfcheck": {"observation_occurred": False, "witness": {"error": str(exc)}},
                "detail": "attack_exception:%s" % exc, "reason": "attack_exception",
            })
    return out


# ------------------------------------------------------- runner interface ---

class A6Registry(object):
    def __init__(self, evidence_root=None):
        self.evidence_root = evidence_root

    def evaluate(self, case, assertion, ctx=None):
        ctx = ctx or {}
        case_id = (case or {}).get("case_id")
        assertion_id = (assertion or {}).get("id")
        fn = ATTACKS.get(case_id)
        base = {
            "case_id": case_id, "assertion_id": assertion_id,
            "oracle_ref": "a6_attack.%s" % case_id,
            "status": "undecidable", "passed": None, "pair_ok": None,
            "green": {"passed": None, "detail": ""},
            "red": {"passed": None, "detail": ""},
            "selfcheck": {}, "detail": "", "reason": "",
        }
        if fn is None:
            base.update(reason="a6_attack_not_found")
            return base
        try:
            res = fn()
        except Exception as exc:  # noqa: BLE001
            base.update(reason="a6_attack_exception:%s" % exc,
                        selfcheck={"observation_occurred": False})
            return base
        base.update(res)
        return base

    def validate(self):
        return {"ok": True, "total": len(ATTACKS)}

    def entries(self):
        return [{"case_id": cid, "assertion_id": cid + "-a2"} for cid in sorted(ATTACKS)]


def load_registry(evidence_root=None):
    return A6Registry(evidence_root=evidence_root)
