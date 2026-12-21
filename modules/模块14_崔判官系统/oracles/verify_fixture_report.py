#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only pipeline check: registry -> evidence fixtures -> product verdicts.

Loads the *existing* W2-D3 registry (read-only), evaluates every one of its
entries against the fixture evidence root, and prints a machine-readable
six-value report.  This is the check that the fixtures are actually consumed
by the wired runner path (``--execute-external --oracle-registry ...``), and
that every un-fixtured oracle still stays ``UNDECIDABLE``.

Exit codes:
  0  report produced and fixture-ready count matches --expect-fixture-ready
  1  report produced but the expected count / registry alignment does not hold
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE_ROOT = os.path.dirname(HERE)
PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
REGISTRY_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-cui-panguan-system",
                             "scenarios", "oracles", "registry.py")


def _load_registry_module(path):
    spec = importlib.util.spec_from_file_location("f38_registry_for_report", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("registry_spec_invalid")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="F38 fixture -> registry pipeline report")
    parser.add_argument("--evidence-root", default=None)
    parser.add_argument("--expect-fixture-ready", type=int, default=None)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args(argv)

    evidence_root = args.evidence_root or os.path.join(MODULE_ROOT, "evidence", "oracle")
    mod = _load_registry_module(REGISTRY_PATH)
    reg = mod.load_registry(evidence_root=evidence_root)

    summary = reg.summary()
    counts = {}
    rows = []
    for entry in reg.entries():
        case = {"case_id": entry["case_id"]}
        assertion = {"id": entry["assertion_id"], "check": "external"}
        res = reg.evaluate(case, assertion, {"evidence_dir": evidence_root})
        status = res.get("status")
        counts[status] = counts.get(status, 0) + 1
        rows.append({
            "case_id": entry["case_id"],
            "assertion_id": entry["assertion_id"],
            "phase": entry["phase"],
            "kind": entry["kind"],
            "status": status,
            "reason": res.get("reason", ""),
            "fixture": bool(res.get("evidence", {}).get("path")),
        })

    probes = {}
    probe_dir = os.path.join(evidence_root, "_probes")
    if os.path.isdir(probe_dir):
        for name in sorted(os.listdir(probe_dir)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(probe_dir, name), "r", encoding="utf-8") as fh:
                obj = json.load(fh)
            probes[obj.get("case_id", name[:-5])] = {
                "status": obj.get("status"),
                "reason": obj.get("reason"),
            }

    report = {
        "registry": REGISTRY_PATH,
        "evidence_root": evidence_root,
        "registry_validate": reg.validate(),
        "summary": summary,
        "product_verdicts": counts,
        "probes": probes,
        "rows": rows,
    }

    expected = args.expect_fixture_ready
    ok = bool(reg.validate().get("ok") is True)
    if expected is not None:
        ok = ok and summary.get("fixture_ready") == expected

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2, sort_keys=True)

    print(json.dumps({
        "registry_validate": report["registry_validate"],
        "structural_wired": summary.get("structural_wired"),
        "fixture_ready": summary.get("fixture_ready"),
        "fixture_ready_ids": summary.get("fixture_ready_ids"),
        "product_verdicts": counts,
        "probes": probes,
        "expected_fixture_ready": expected,
        "ok": ok,
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
