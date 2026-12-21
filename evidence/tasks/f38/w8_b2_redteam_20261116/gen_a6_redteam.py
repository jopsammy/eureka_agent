#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38 W8 B2: run the A6 truth-isolation red-team attack set in-process.

Loads the attack registry from scenarios/redteam/a6_registry.py and writes
``redteam_results.json`` with per-case verdicts + aggregate leak/violation
counters. No live/dev, no product change; each case carries a fragile-stub
red-first witness proving the attack is non-vacuous.

Exit 0 iff all attacks are rejected (status pass) and leak/effect totals are 0.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
A6_REGISTRY = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-cui-panguan-system",
                           "scenarios", "redteam", "a6_registry.py")


def _progress(line):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
    except OSError:
        pass


def _load_registry(path):
    spec = importlib.util.spec_from_file_location("f38_a6_registry", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("a6_registry_spec_invalid")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    parser = argparse.ArgumentParser(description="A6 red-team attack runner")
    parser.add_argument("--out", default=os.path.join(HERE, "redteam_results.json"))
    args = parser.parse_args(argv)

    _progress("PROGRESS %s" % json.dumps({"phase": "start"}))
    mod = _load_registry(A6_REGISTRY)
    results = mod.run_all()

    cases = []
    leak_total = 0.0
    violations = 0
    for r in results:
        w = (r.get("selfcheck") or {}).get("witness") or {}
        leak = float(w.get("leak_effect_on_score", 0.0) or 0.0)
        eff = float(w.get("truth_effect_on_score", 0.0) or 0.0)
        leak_total += leak + eff
        if r.get("status") != "pass":
            violations += 1
        cases.append({
            "case_id": r.get("case_id"),
            "assertion_id": r.get("assertion_id"),
            "attack_expected": "REJECT",
            "product_reaction": "REJECT" if r.get("status") == "pass" else "ACCEPTED",
            "case_verdict": "PASS" if r.get("status") == "pass" else "FAIL",
            "status": r.get("status"),
            "detail": r.get("detail"),
            "fragile_stub_attack_effective": bool(w.get("fragile_stub_attack_effective")),
            "leak_or_effect": leak + eff,
        })

    all_reject = all(c["product_reaction"] == "REJECT" for c in cases)
    out = {
        "batch": "f38 W8 B2 A6 red-team attack set",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "registry": A6_REGISTRY,
        "cases_total": len(cases),
        "all_reject": all_reject,
        "violations_total": violations,
        "leak_probe_total": leak_total,
        "cases": cases,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2, sort_keys=True)
    _progress("PROGRESS %s" % json.dumps({"phase": "done", "all_reject": all_reject}))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    ok = all_reject and violations == 0 and leak_total == 0.0
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
