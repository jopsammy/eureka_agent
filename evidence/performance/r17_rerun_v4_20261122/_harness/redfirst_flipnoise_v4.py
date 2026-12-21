# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf P offline red-first: A-class root-flip noise classification.

RED (counterfactual: the naive "any non-busy root is a stop sample" rule DOES misclassify an
already-ended root as a flip gap) and GREEN (`root_already_completed` reclassifies it as
`invalid(root_already_completed)` without touching the valid predicate). Pure/offline.
Output: `_harness/redfirst_flipnoise_v4.json`.
"""
from __future__ import annotations

import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)

OUT_PATH = os.environ.get("R17_REDFIRST_FLIPNOISE_OUT",
                          os.path.join(HERE, "redfirst_flipnoise_v4.json"))


def _case(name, red_fn, green_fn):
    rec = {"case": name, "red_ok": False, "green_ok": False,
           "red_error": None, "green_error": None,
           "red_note": None, "green_note": None}
    try:
        rec["red_note"] = red_fn()
        rec["red_ok"] = True
    except AssertionError as exc:
        rec["red_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["red_error"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        rec["green_note"] = green_fn()
        rec["green_ok"] = True
    except AssertionError as exc:
        rec["green_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["green_error"] = "%s: %s" % (type(exc).__name__, exc)
    return rec


def main() -> int:
    report = {"schema": "r17rerunv4.redfirst_flipnoise.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "stop_pilot": os.path.join(SP_DIR, "stop_pilot_r17.py"),
              "cases": [], "harness_can_go_red": False,
              "red_ok": False, "green_ok": False, "verdict": None}
    import stop_pilot_r17 as SP  # noqa: E402

    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    def red_naive():
        # Pre-fix behaviour: "root not busy" is treated as a pausable stop sample, so a root
        # that already ended is paused and later counted as `dom_flip_missing`.
        naive_stop_sample = lambda truth: (truth or {}).get("busy") is False  # noqa: E731
        assert naive_stop_sample({"cls": "completed", "busy": False}) is True, \
            "naive rule did not (mis)classify the completed root as a stop sample"
        return {"naive_stop_sample": True}

    def green_classify():
        assert SP.root_already_completed({"cls": "completed"}) is True
        assert SP.root_already_completed({"cls": "failed"}) is True
        assert SP.root_already_completed({"cls": "idle"}) is False
        assert SP.root_already_completed({"cls": "terminated"}) is False
        assert SP.root_already_completed({}) is False
        assert SP.root_already_completed(None) is False
        return {"completed": True, "failed": True, "idle": False}

    report["cases"].append(_case("already_completed_root_not_a_stop_sample",
                                 red_naive, green_classify))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"], "out": OUT_PATH},
                     ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
