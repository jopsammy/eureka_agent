# -*- coding: utf-8 -*-
"""URSL P3.2 DR drill — red-first two-run evidence.

For every new DR criterion:

* RED   = counterfactual assertion (must raise ``AssertionError``)
* GREEN = positive assertion (must pass)

A pair only counts when both sides hold (the criterion is not tautological).
The probe runs the four real drill scenarios once and reuses their evidence.
"""

from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
_MODULES_ROOT = os.path.join(_REPO_ROOT, "modules")
_MODULE14_ROOT = os.path.join(_MODULES_ROOT, "模块14_崔判官系统")
for _path in (_HERE, _MODULE14_ROOT, _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import drill  # noqa: E402

DEFAULT_EVIDENCE_DIR = _HERE
EVIDENCE_DIR = os.environ.get("URSL_P3_2_EVIDENCE_DIR") or DEFAULT_EVIDENCE_DIR


def _red(assertion) -> tuple[bool, str | None]:
    try:
        assertion()
    except AssertionError as exc:
        return True, str(exc) or "AssertionError"
    except Exception as exc:  # noqa: BLE001 - unexpected error is a failed RED
        return False, f"unexpected {type(exc).__name__}: {exc}"
    return False, "no AssertionError"


def _green(assertion) -> tuple[bool, str | None]:
    try:
        assertion()
    except AssertionError as exc:
        return False, str(exc) or "AssertionError"
    except Exception as exc:  # noqa: BLE001
        return False, f"unexpected {type(exc).__name__}: {exc}"
    return True, None


def _pair(
    item_id: str,
    criterion: str,
    actual,
    expected,
    counterfactual,
) -> dict:
    red_ok, red_error = _red(lambda: _assert_eq(actual, counterfactual))
    green_ok, green_error = _green(lambda: _assert_eq(actual, expected))
    return {
        "id": item_id,
        "criterion": criterion,
        "actual": actual,
        "expected": expected,
        "counterfactual": counterfactual,
        "red_ok": red_ok,
        "red_error": red_error,
        "green_ok": green_ok,
        "green_error": green_error,
        "pair_ok": red_ok and green_ok,
    }


def _assert_eq(actual, expected) -> None:
    assert actual == expected, f"actual={actual!r} expected={expected!r}"


def _write_json(name: str, payload) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        handle.write("\n")
    return path


def main() -> int:
    summary = drill.run_all(write=False)
    scenarios = summary["scenarios"]
    a = scenarios["A_bad_model"]
    b = scenarios["B_crash_power_loss"]
    c = scenarios["C_torn_journal_tail"]
    d = scenarios["D_branch_fork_quarantine"]

    a_details = a.get("details") or {}
    b_details = b.get("details") or {}
    d_details = d.get("details") or {}
    d_checks = d.get("checks") or {}

    items = [
        _pair(
            "DR-RF-1",
            "target MD5 restored to safe point",
            a_details.get("target_md5"),
            a_details.get("baseline_good_md5"),
            "0" * 32,
        ),
        _pair(
            "DR-RF-2",
            "safe(tau) is the nearest safe ancestor, not the unsafe head",
            (a_details.get("tau") or {}).get("seq"),
            (a_details.get("cp1") or {}).get("seq"),
            (a_details.get("cp2") or {}).get("seq"),
        ),
        _pair(
            "DR-RF-3",
            "applied == affected (restore scope honest)",
            sorted(a_details.get("applied") or ()),
            sorted(a_details.get("affected") or ()),
            [],
        ),
        _pair(
            "DR-RF-4",
            "coverage honest on re-entry (no false complete)",
            (a_details.get("reentry") or {}).get("coverage"),
            "partial",
            "complete",
        ),
        _pair(
            "DR-RF-5",
            "torn journal tail actually observed (crash case)",
            (b_details.get("journal_recovery") or {}).get("torn"),
            True,
            False,
        ),
        _pair(
            "DR-RF-6",
            "quarantined rogue branch is preserved, not deleted",
            d_checks.get("rogue_branch_node_preserved"),
            True,
            False,
        ),
        _pair(
            "DR-RF-7",
            "RTO/SA are null (not fabricated as 0/1.0)",
            (a_details.get("recovery_receipt") or {}).get("rto_ms"),
            None,
            0,
        ),
        _pair(
            "DR-RF-8",
            "restore capability is single-use (consumed)",
            (a_details.get("capability") or {}).get("consumed"),
            True,
            False,
        ),
        _pair(
            "DR-RF-9",
            "redo material retained after restore",
            a.get("checks", {}).get("redo_material_retained"),
            True,
            False,
        ),
        _pair(
            "DR-RF-10",
            "journal/ROOT consistent after torn-tail recovery",
            c.get("checks", {}).get("journal_root_consistent"),
            True,
            False,
        ),
    ]

    verdicts = summary.get("verdicts") or {}
    payload = {
        "task": "URSL P3.2 DR drill red-first",
        "generated_at": drill._now_iso(),
        "scenario_verdicts": verdicts,
        "scenarios_all_pass": all(value == "PASS" for value in verdicts.values()),
        "pairs": len(items),
        "pairs_ok": sum(1 for item in items if item["pair_ok"]),
        "all_ok": all(item["pair_ok"] for item in items),
        "items": items,
    }
    _write_json("red_first.json", payload)
    print(json.dumps({"pairs": payload["pairs"], "pairs_ok": payload["pairs_ok"], "all_ok": payload["all_ok"]}, ensure_ascii=False))
    for item in items:
        if not item["pair_ok"]:
            print(f"  {item['id']} RED ok={item['red_ok']} ({item['red_error']}) GREEN ok={item['green_ok']} ({item['green_error']})")
    return 0 if payload["all_ok"] and payload["scenarios_all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
