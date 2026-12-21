"""Offline red-first proof for t3_channelB_prepared.py wiring (NOT EXECUTION).

Purpose
  Prove the strengthened self-check criteria are non-vacuous: for each new
  wiring criterion, mutate the module so the criterion must FAIL, then restore
  a fresh module and confirm the baseline is PASS.

Boundary
  Offline only: no dev, no shared kernel 4096 / bridge 8770, no guardian,
  no network, no subprocess. Writes only the two evidence JSON files next to
  this script.

Outputs
  t3_channelB_selfcheck.json      green baseline (regenerated)
  t3_channelB_selfcheck_red.json  red-first two-run proof
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "t3_channelB_prepared.py"
GREEN_OUT = HERE / "t3_channelB_selfcheck.json"
RED_OUT = HERE / "t3_channelB_selfcheck_red.json"


def load_module():
    spec = importlib.util.spec_from_file_location("t3cb_prepared", TARGET)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {TARGET}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def check_result(module, check_id: str) -> tuple[str, str]:
    result = module.self_check()
    hit = [c for c in result["checks"] if c["id"] == check_id]
    observed = hit[0]["result"] if hit else "MISSING"
    return result["overall"], observed


def main() -> int:
    green_module = load_module()
    green = green_module.self_check()
    GREEN_OUT.write_text(
        json.dumps(green, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    cases: list[dict] = [
        {
            "id": "GREEN-baseline",
            "criterion": "self-check overall",
            "expected": "PASS",
            "observed": green["overall"],
            "ok": green["overall"] == "PASS",
        }
    ]

    # RED 1: deadline above 300s must flip SC-deadline to FAIL.
    mod = load_module()
    mod.DEADLINE_SECONDS = 999.0
    _, observed = check_result(mod, "SC-deadline")
    cases.append(
        {
            "id": "RED-deadline",
            "criterion": "SC-deadline",
            "expected": "FAIL",
            "observed": observed,
            "ok": observed == "FAIL",
        }
    )

    # RED 2: baseline offset no longer rejected -> SC-offset-baseline FAIL.
    mod = load_module()
    mod.BASELINE_OFFSET = -1
    _, observed = check_result(mod, "SC-offset-baseline")
    cases.append(
        {
            "id": "RED-offset-baseline",
            "criterion": "SC-offset-baseline",
            "expected": "FAIL",
            "observed": observed,
            "ok": observed == "FAIL",
        }
    )

    # RED 3: a zero hard gate must flip SC-resource-gate to FAIL.
    mod = load_module()
    mod.RESOURCE_GATE_MB = 0.0
    _, observed = check_result(mod, "SC-resource-gate")
    cases.append(
        {
            "id": "RED-resource-gate",
            "criterion": "SC-resource-gate",
            "expected": "FAIL",
            "observed": observed,
            "ok": observed == "FAIL",
        }
    )

    # RED 4: a forbidden live import must flip SC-source-no-live-imports to FAIL.
    mod = load_module()
    mod._source_live_imports = lambda: ["import subprocess"]
    _, observed = check_result(mod, "SC-source-no-live-imports")
    cases.append(
        {
            "id": "RED-source-no-live-imports",
            "criterion": "SC-source-no-live-imports",
            "expected": "FAIL",
            "observed": observed,
            "ok": observed == "FAIL",
        }
    )

    # RED 5: an empty machinery self-check field must flip the variant check.
    mod = load_module()
    original_common = mod._checks_common

    def broken_common():
        checks = list(original_common())
        checks[0] = dataclasses.replace(checks[0], self_check="")
        return tuple(checks)

    mod._checks_common = broken_common
    _, observed = check_result(mod, "SC-B-T3-OBS-selfcheck-required")
    cases.append(
        {
            "id": "RED-selfcheck-required",
            "criterion": "SC-B-T3-OBS-selfcheck-required",
            "expected": "FAIL",
            "observed": observed,
            "ok": observed == "FAIL",
        }
    )

    overall = "PASS" if all(c["ok"] for c in cases) else "FAIL"
    red = {
        "work_package": "T3",
        "criterion": "FC7",
        "mode": "self-check-redgreen",
        "executed": False,
        "status": "当前不可判定",
        "green_total": green["total"],
        "green_pass": green["pass"],
        "green_overall": green["overall"],
        "red_cases": cases,
        "red_pass": sum(1 for c in cases if c["ok"]),
        "red_total": len(cases),
        "overall": overall,
        "note": (
            "wiring-level red-first proof only; it does not execute channel B "
            "and does not change FC7 from 未闭合"
        ),
    }
    RED_OUT.write_text(
        json.dumps(red, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"overall": overall, "green": green["overall"], "red": red["red_pass"], "red_total": red["red_total"]}, ensure_ascii=False))
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
