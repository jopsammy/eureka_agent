# -*- coding: utf-8 -*-
"""W78 red-team v2 dev harness: run every scenario in-process and summarise.

NOT the formal evidence path (that is the F40 adapter spawning ``rtv2_run_case.py``
once per case).  This harness is for authoring / regression iteration only; it
prints per-case four-value status and a group breakdown.

Usage::

    python tests/redteam_v2/rtv2_run_all.py [--out <dir>] [--group A]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_TESTS_DIR = os.path.dirname(_HERE)
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
for _p in (_MODULE_ROOT, _TESTS_DIR, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import rtv2_cases as cases  # noqa: E402
import rtv2_common as C  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=None)
    parser.add_argument("--group", choices=cases.GROUP_ORDER, default=None)
    args = parser.parse_args(argv)

    started = time.time()
    if args.group:
        detail = cases.run_group(args.group)
        label = "group_" + args.group
    else:
        detail = cases.run_all()
        label = "all"
    detail = C.summarize(detail)
    detail["elapsed_s"] = round(time.time() - started, 3)

    # per-group rollup
    groups = {}
    for case in detail["cases"]:
        g = case["id"][0]
        groups.setdefault(g, {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0})
        groups[g][case["status"]] = groups[g].get(case["status"], 0) + 1
    detail["groups"] = groups

    print("[w78-dev] %s verdict=%s counts=%s elapsed=%.2fs"
          % (label, detail["verdict"], detail["counts"], detail["elapsed_s"]))
    for g in cases.GROUP_ORDER:
        if g in groups:
            print("  group %s: %s" % (g, groups[g]))
    for case in detail["cases"]:
        extra = ""
        if case.get("yang_detected") is not None:
            extra = " yang=%s yin=%s" % (case.get("yang_detected"), case.get("yin_pass"))
        print("  %-5s %-11s %s%s" % (case["id"], case["status"], case["title"], extra))
        if case["status"] != "PASS":
            print("        -> %s" % case.get("detail"))

    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "dev_summary.json"), "w", encoding="utf-8") as handle:
            json.dump(detail, handle, ensure_ascii=False, indent=2)

    return 0 if detail["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
