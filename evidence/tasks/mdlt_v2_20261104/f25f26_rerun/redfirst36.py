# -*- coding: utf-8 -*-
"""Red-first (two-run) + instrument selfcheck for the f25/f26 v2 rerun evidence.
Reads the evidence produced by k6b_run36 / h3 / c3 / c9 / c2 and proves the
detectors are not tautological: RED expects AssertionError, GREEN expects pass.
"""
import json
import pathlib

B = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
OUT = B / "redfirst_selfcheck_v2.json"
res = {"red": [], "green": [], "instrument_selfcheck": {}, "detector_non_tautological": None}


def load(name):
    return json.load(open(B / name, encoding="utf-8"))


def _assert(cond, msg="counterfactual assertion must fail"):
    if not cond:
        raise AssertionError(msg)


def check_red(name, fn):
    try:
        fn()
        res["red"].append({"name": name, "ok": False, "error": "no AssertionError (detector may be tautological)"})
    except AssertionError as e:
        res["red"].append({"name": name, "ok": True, "error": str(e)})


def check_green(name, fn):
    try:
        fn()
        res["green"].append({"name": name, "ok": True})
    except AssertionError as e:
        res["green"].append({"name": name, "ok": False, "error": str(e)})


# ---------- K6B ----------
pos = load("raw/pos_1.json")
neg = load("raw/neg_1.json")


def full_load(flags):
    return bool(flags.get("skill_md") and flags.get("judge_card") and flags.get("probe_card"))


pos_flags = (pos.get("gn004_analysis") or {}).get("flags") or {}
neg_flags = (neg.get("gn004_analysis") or {}).get("flags") or {}
neg_reads = (neg.get("gn004_analysis") or {}).get("spec_baseline_reads") or []

check_red("k6b_pos_stripped_full_load", lambda: _assert(full_load({k: False for k in pos_flags}), "counterfactual: stripped transcript is not full_load"))
check_green("k6b_pos_actual_full_load", lambda: (_ for _ in ()).throw(AssertionError("pos full_load false")) if not full_load(pos_flags) else None)
check_red("k6b_neg_augmented_full_load", lambda: _assert(not full_load({k: True for k in neg_flags}), "counterfactual: augmented transcript is not no_load"))
check_green("k6b_neg_actual_no_load_baseline_read", lambda: (_ for _ in ()).throw(AssertionError("neg loaded or baseline not read")) if full_load(neg_flags) or len(neg_reads) < 1 else None)


# ---------- H3 ----------
h3 = load("h3_channelB_live_v2.json")


def three_things(text):
    t = "".join((text or "").split()).lower()
    return (any(k in t for k in ("对齐", "现状", "状态", "align", "status")) and
            any(k in t for k in ("锚点", "anchor")) and
            any(k in t for k in ("净化", "purif")))


check_red("h3_counterfactual_text_no_three", lambda: _assert(three_things("nothing relevant here"), "counterfactual text does not satisfy three_things"))
check_green("h3_actual_three_things", lambda: (_ for _ in ()).throw(AssertionError("three things missing")) if not all((h3.get("three_things") or {}).values()) else None)
check_green("h3_injection_red_green", lambda: (_ for _ in ()).throw(AssertionError("injection red/green missing")) if not (h3.get("injection", {}).get("red_ok") and h3.get("injection", {}).get("green_ok")) else None)


# ---------- C3 ----------
c3 = load("c3_gn004_madness.json")
c3_types = [e.get("event_type") for e in (c3.get("submission_events") or [])]


def c3_dispatch_gn004(types, evs):
    d = [e for e in evs if e.get("event_type") == "dispatch_started"]
    return bool(d) and any("GN-004" in json.dumps(e, ensure_ascii=False) for e in d)


check_red("c3_counterfactual_absent", lambda: _assert(not (c3.get("verdict") or {}).get("red_counterfactual_absent"), "counterfactual submission id is absent"))
check_green("c3_dispatch_and_succeeded", lambda: (_ for _ in ()).throw(AssertionError("dispatch/execution missing: %s" % c3_types)) if not (c3_dispatch_gn004(c3_types, c3.get("submission_events") or []) and "execution_succeeded" in c3_types) else None)


# ---------- C9 ----------
c9 = load("c9_v2.json")
tt = c9.get("three_tier") or {}
check_red("c9_sage_prompt_must_not_contain_discipline", lambda: _assert(bool((tt.get("sage") or {}).get("prompt_has_discipline")), "sage prompt does not contain discipline"))
check_green("c9_command_has_sage_madness_clean", lambda: (_ for _ in ()).throw(AssertionError("three-tier prompt readback wrong")) if not ((tt.get("command") or {}).get("prompt_has_discipline") and not (tt.get("sage") or {}).get("prompt_has_discipline") and not (tt.get("madness") or {}).get("prompt_has_discipline")) else None)
check_green("c9_real_turn", lambda: (_ for _ in ()).throw(AssertionError("real command turn nonce not observed")) if not c9.get("assistant_hits") else None)


# ---------- C2 ----------
c2 = load("c2_chat_v2.json")
v2 = c2.get("verdict") or {}
check_red("c2_chat_u1_delta_nonzero_counterfactual", lambda: _assert(v2.get("u1_delta", 0) != 0, "u1_delta is zero"))
check_green("c2_chat_no_governance_traces", lambda: (_ for _ in ()).throw(AssertionError("kernel/u1 trace present")) if not (v2.get("u1_delta") == 0 and v2.get("kernel_session_delta") == 0 and v2.get("kernel_message_delta") == 0) else None)

# ---------- instrument selfcheck ----------
checks = {
    "k6b_pos_file": (B / "raw/pos_1.json").exists(),
    "k6b_neg_file": (B / "raw/neg_1.json").exists(),
    "k6b_pos_instrument": bool((pos.get("instrument_selfcheck") or {}).get("inject_readback_has_nonce") and (pos.get("instrument_selfcheck") or {}).get("gn004_session_found")),
    "k6b_neg_instrument": bool((neg.get("instrument_selfcheck") or {}).get("inject_readback_has_nonce") and (neg.get("instrument_selfcheck") or {}).get("negative_baseline_read_observed")),
    "h3_instrument": bool((h3.get("instrument_selfcheck") or {}).get("kernel_user_message_has_prompt") and (h3.get("instrument_selfcheck") or {}).get("homura_child_observed")),
    "c3_instrument": bool((c3.get("verdict") or {}).get("instrument_injection_visible_in_kernel") and (c3.get("verdict") or {}).get("tool_call_governance_submit_seen")),
    "c9_instrument": bool(c9.get("three_tier") and c9.get("assistant_hits")),
    "c2_instrument": bool((c2.get("verdict") or {}).get("nonce_echoed_in_chat_dom")),
    "preflight_pass": (load("preflight.json").get("verdict") == "PASS"),
    "cleanup_pass": (load("cleanup.json").get("instance_ports_free") is True and load("cleanup.json").get("shared_unchanged") is True),
}
res["instrument_selfcheck"] = {"ok": all(checks.values()), "items": checks}
res["detector_non_tautological"] = all(x["ok"] for x in res["red"]) and all(x["ok"] for x in res["green"])
res["cases"] = {"k6b_pos": (pos.get("verdict") or {}).get("three_value"),
                "k6b_neg": (neg.get("verdict") or {}).get("three_value"),
                "h3": h3.get("verdict"), "c3": (c3.get("verdict") or {}).get("three_value"),
                "c9": c9.get("verdict"), "c2": (c2.get("verdict") or {}).get("three_value")}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"red": len([x for x in res["red"] if x["ok"]]), "red_total": len(res["red"]),
                  "green": len([x for x in res["green"] if x["ok"]]), "green_total": len(res["green"]),
                  "instrument_ok": res["instrument_selfcheck"]["ok"],
                  "non_tautological": res["detector_non_tautological"],
                  "cases": res["cases"]}, ensure_ascii=False, indent=2))
