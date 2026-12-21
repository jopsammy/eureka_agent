# -*- coding: utf-8 -*-
"""R17-CLEAN3 red-first selfcheck for the sample judge (_classify).

Proves the judge can go RED (reject) before it is used to judge GREEN:
  RED-1: gate node_count=9 (below representative minimum) -> invalid
  RED-2: missing case json (None) -> invalid with reason
  RED-3: selfcheck not ok -> invalid
  GREEN: representative gate + selfcheck ok + finite D_total -> valid & valid_strict

Writes test_reports/r17_clean3/p0/red_first.json. Read-only otherwise.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import r17_clean3_driver as D  # noqa: E402

OUT = os.path.join(r"D:\eureka_agent", "test_reports", "r17_clean3", "p0", "red_first.json")


def rec(node=12, label=3, busy=True, selfcheck=True, t_root=1000.0, d_total=800.0):
    return {
        "gate": {"reached": True, "node_count": node, "label_count": label,
                 "root_busy": busy},
        "metrics": {"D_total": d_total, "A_main": 150.0, "B_render": 650.0,
                    "identity": {"ok": True, "delta": 0.0}},
        "inner": {"selfcheck": {"ok": selfcheck},
                  "ids_at_stop": ["a", "b", "c", "d", "e"],
                  "runId": "r1", "terminalId": "t1", "dom_flip": {"root": True}},
        "target_terminal": {"count": 1},
        "commit_mark": {"commit_seq": 1},
        "t_click": 900.0, "t_main": 1050.0,
        "t_ui_root": t_root, "t_ui_first_nonroot": 1010.0,
        "verdict": "PASS", "reason": "", "D_commit": 120.0,
        "D_DOM": {"D_DOM": 18.0}, "wall_actual_s": 50.0,
    }


def main() -> int:
    results = []

    def check(name, payload, want_valid, want_strict=None):
        c = D._classify(payload, "c2")
        ok = (c["valid"] is want_valid)
        if want_strict is not None:
            ok = ok and (c["valid_strict"] is want_strict)
        results.append({"case": name, "expect_valid": want_valid,
                        "expect_strict": want_strict, "got_valid": c["valid"],
                        "got_strict": c["valid_strict"], "reason": c["reason"],
                        "ok": bool(ok)})

    check("RED-1_gate_below_min", rec(node=9), False)
    check("RED-2_no_case_json", None, False)
    check("RED-3_selfcheck_false", rec(selfcheck=False), False)
    check("RED-4_root_busy_false", rec(busy=False), False)
    check("RED-5_missing_root_ts", rec(t_root=None), True, False)
    check("GREEN_representative", rec(), True, True)

    reds = [r for r in results if r["case"].startswith("RED")]
    greens = [r for r in results if r["case"].startswith("GREEN")]
    out = {
        "judge": "r17_clean3_driver._classify",
        "red_count": len(reds), "green_count": len(greens),
        "red_all_rejected": all(r["got_valid"] is False for r in reds),
        "green_all_accepted": all(r["got_valid"] is True for r in greens),
        "green_strict_ok": all(r["got_strict"] is True for r in greens),
        "results": results,
        "pair_ok": all(r["ok"] for r in results),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["pair_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
