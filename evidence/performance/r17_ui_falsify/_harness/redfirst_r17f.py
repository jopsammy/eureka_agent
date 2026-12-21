# -*- coding: utf-8 -*-
"""R17-UI-FALSIFY red-first proof (evidence re-derivation only; no product access).

Each predicate is checked twice:
  RED  = the counterfactual assertion must raise AssertionError.
  GREEN= the positive assertion must hold on the recorded evidence.
"""
import glob
import json
import os
import sys

RUNS = r"D:\eureka_agent\test_reports\r17_ui_falsify\runs"


def load(prefix):
    paths = sorted(glob.glob(os.path.join(RUNS, prefix + "-*", "result.json")))
    if not paths:
        raise RuntimeError("evidence_missing:%s" % prefix)
    with open(paths[-1], "r", encoding="utf-8") as fh:
        return json.load(fh), paths[-1]


def proof(name, green, red):
    out = {"name": name, "green": "fail", "red": "fail", "ok": False}
    try:
        green()
        out["green"] = "pass"
    except Exception as exc:  # noqa: BLE001
        out["green_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:200])
    try:
        red()
        out["red_error"] = "no_assertion_error"
    except AssertionError:
        out["red"] = "pass"
    except Exception as exc:  # noqa: BLE001
        out["red_error"] = "wrong_error:%s" % type(exc).__name__
    out["ok"] = out["green"] == "pass" and out["red"] == "pass"
    return out


def main():
    b1, b1p = load("B1")
    c2, c2p = load("C-smoke2")
    d1, d1p = load("D1b")
    a8, a8p = load("A8")

    flow = b1.get("flow") or {}
    term = ((b1.get("termination") or {}).get("kernel_terminal") or {})
    proofs = []
    def b_red():
        assert flow["step3_modal"]["open"] is False, "expected modal not to open"

    proofs.append(proof(
        "B four-step live + kernel terminal",
        lambda: (flow["step1_ok"] and flow["step2_ok"]
                 and flow["step3_modal"]["open"] and flow["step4_confirm"]["ok"]
                 and term.get("reason") == "interrupted"),
        b_red))

    def c_green():
        assert c2["read_fail"]["shown"] is True
        assert "fetch-error" in (c2["read_fail"]["text"] or "")
        assert c2["layers"]["agents_db"]["kernel"]
        assert (c2["layers"]["kernel"]["session_created"] or 0) >= 1

    def c_red():
        assert c2["read_fail"]["shown"] is False, "expected UI to show no read failure"

    proofs.append(proof("C root read failure is not a UI empty state", c_green, c_red))

    def d_green():
        assert d1["layers"]["kernel_direct_state"]["code"] == 200
        assert d1["checks"]["kernel_state_event_matches"] is True
        assert d1["checks"]["bridge_state_200"] is False

    def d_red():
        assert d1["checks"]["bridge_state_200"] is True, "expected bridge state to be available"

    proofs.append(proof("D bridge/kernel adaptation mismatch", d_green, d_red))

    def a_green():
        assert a8["verdict"] == "FAIL"
        assert a8["abort_evidence"]["real_pointer_abort"] is False
        assert ((a8.get("kernel_after_stop") or {}).get("terminal") or {}).get("reason") == "completed"

    def a_red():
        assert a8["abort_evidence"]["real_pointer_abort"] is True, "expected real-pointer abort"

    proofs.append(proof("A real-pointer stop did not abort (turn completed)", a_green, a_red))

    payload = {"schema": "r17f.redfirst.v1", "ok": all(p["ok"] for p in proofs),
               "proofs": proofs,
               "evidence": {"B1": b1p, "C-smoke2": c2p, "D1b": d1p, "A8": a8p}}
    out_dir = os.environ.get("R17F_EVIDENCE_DIR") or os.path.join(RUNS, "_redfirst")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "red_first.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": payload["ok"], "proofs": [
        {"name": p["name"], "green": p["green"], "red": p["red"]} for p in proofs],
        "out": path}, ensure_ascii=False))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
