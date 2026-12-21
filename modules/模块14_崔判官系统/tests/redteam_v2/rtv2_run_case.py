# -*- coding: utf-8 -*-
"""W78 red-team v2 runner (entry spawned by the F40 test adapter).

Usage::

    python tests/redteam_v2/rtv2_run_case.py --case A1 --out <evidence>/detail_A1.json

The adapter (``test_reports/_harness/test_entry_adapter.py``) owns the time wall,
resource gate and evidence layout.  This runner owns the semantic judgement and
writes the four-value verdict to ``$TEST_WALL_CASE_RESULT_FILE`` (``status`` key).
``rc != verdict``: the adapter reads the verdict file, not this exit code.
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


def _heartbeat(msg):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS %s\n" % json.dumps({"ts": time.time(), "msg": msg}))
    except OSError:
        pass


def _write_case_verdict(verdict, reason):
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"status": verdict, "case_verdict": verdict, "reason": reason}, handle)
    except OSError:
        pass


def main(argv=None):
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--case", choices=sorted(cases.CASES))
    group.add_argument("--group", choices=cases.GROUP_ORDER)
    parser.add_argument("--out", default=None, help="detail JSON path (inside evidence dir)")
    args = parser.parse_args(argv)

    started = time.time()
    _heartbeat("start")
    if args.case:
        detail = cases.run_case(args.case)
        label = args.case
    else:
        detail = cases.run_group(args.group)
        label = "group_" + args.group
    detail = C.summarize(detail)
    detail["elapsed_s"] = round(time.time() - started, 3)

    if args.out:
        try:
            parent = os.path.dirname(os.path.abspath(args.out))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump(detail, handle, ensure_ascii=False, indent=2)
        except OSError as exc:
            print("WARN: could not write detail: %s" % exc)

    counts = detail["counts"]
    print("[w78] %s verdict=%s counts=%s" % (label, detail["verdict"], counts))
    for case in detail["cases"]:
        extra = ""
        if case.get("yang_detected") is not None:
            extra = " yang=%s yin=%s" % (case.get("yang_detected"), case.get("yin_pass"))
        print("  %-5s %-6s %s%s" % (case["id"], case["status"], case["title"], extra))
        if case["status"] != "PASS" and case.get("detail"):
            print("        -> %s" % case["detail"])

    _heartbeat("done:%s" % detail["verdict"])
    reason = "%s=%.1fs counts=%s" % (detail["verdict"], detail["elapsed_s"], counts)
    _write_case_verdict(detail["verdict"], reason)
    return 0 if detail["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
