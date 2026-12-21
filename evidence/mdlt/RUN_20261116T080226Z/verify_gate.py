# -*- coding: utf-8 -*-
"""Gate red-first + machinery self-check for RUN_20261116T080226Z.

Inputs (captured read-only evidence):
  - evidence/model_picker_recon.json  (enabled providers + picker items + bound model)
GREEN: assert gate condition holds (deepseek-flash NOT selectable via real UI).
RED  : counterfactual assertions must raise AssertionError.
Writes evidence/gate_redfirst.json. Exit 0 only if all pass.
"""
import json
import os
import sys

RUN = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(RUN, "evidence")


def load(name):
    with open(os.path.join(EVID, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    d = load("model_picker_recon.json")
    enabled = d.get("enabled_providers") or []
    any_df = d.get("any_model_named_deepseek_flash") or []
    picker = d.get("picker") or {}
    items = picker.get("items") or []
    bound = ((d.get("agents_v1") or {}).get("eureka") or [{}])[0].get("model")

    out = {"input": "model_picker_recon.json",
           "enabled_providers": enabled,
           "any_model_named_deepseek_flash": any_df,
           "picker_panels": picker.get("panels"),
           "picker_items": items,
           "bound_agent_model": bound,
           "selfcheck": {}, "green": {}, "red": {}}

    # ---- machinery self-check: the observation actually happened ----
    out["selfcheck"] = {
        "prewarm_ok": d.get("prewarm") == "ok",
        "picker_panel_opened": int(picker.get("panels") or 0) >= 1,
        "picker_items_nonempty": len(items) >= 2,
        "model_button_found": any("deepseek" in str(i) for i in items),
        "store_scan_ran": isinstance(enabled, list) and len(enabled) >= 1,
    }
    if not all(out["selfcheck"].values()):
        out["verdict"] = "UNDECIDABLE"
        out["reason"] = "machinery_selfcheck_failed"
        _write(out)
        return 3

    # ---- GREEN: gate conditions ----
    model_ids_flat = [m for p in enabled for m in (p.get("modelIds") or [])]
    out["green"] = {
        "ui_picker_has_deepseek_v4_flash": "deepseek-v4-flash" in items,
        "ui_picker_has_deepseek_v4_pro": "deepseek-v4-pro" in items,
        "ui_picker_lacks_deepseek_flash": not any("deepseek-flash" == str(i).strip() for i in items),
        "store_scan_lacks_deepseek_flash": len(any_df) == 0,
        "store_flatten_lacks_deepseek_flash": "deepseek-flash" not in model_ids_flat,
    }
    green_ok = all(out["green"].values())

    # ---- RED: counterfactual assertions must fail (prove not always-true) ----
    red = {}
    try:
        assert "deepseek-flash" in items, "counterfactual: picker should contain deepseek-flash"
        red["picker_contains_deepseek_flash"] = "UNEXPECTED_PASS"
    except AssertionError as e:
        red["picker_contains_deepseek_flash"] = "AssertionError(expected):%s" % str(e)[:80]
    try:
        assert len(any_df) > 0, "counterfactual: store scan should find deepseek-flash"
        red["store_scan_finds_deepseek_flash"] = "UNEXPECTED_PASS"
    except AssertionError as e:
        red["store_scan_finds_deepseek_flash"] = "AssertionError(expected):%s" % str(e)[:80]
    try:
        assert not any("deepseek-v4-flash" in str(i) for i in items), "counterfactual: picker should lack deepseek-v4-flash"
        red["picker_lacks_v4_flash"] = "UNEXPECTED_PASS"
    except AssertionError as e:
        red["picker_lacks_v4_flash"] = "AssertionError(expected):%s" % str(e)[:80]
    out["red"] = red
    red_ok = all(str(v).startswith("AssertionError(expected)") for v in red.values())

    out["verdict"] = "PASS" if (green_ok and red_ok) else "FAIL"
    out["reason"] = ("gate_condition_and_redfirst_ok" if (green_ok and red_ok)
                     else ("green_failed" if not green_ok else "redfirst_failed"))
    _write(out)
    print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])
    return 0 if out["verdict"] == "PASS" else 1


def _write(out):
    with open(os.path.join(EVID, "gate_redfirst.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.exit(main())
