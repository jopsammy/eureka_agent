# -*- coding: utf-8 -*-
"""W68 channel-A / red-team runner (entry spawned by the F40 test adapter).

Usage::

    python tests/w68_run_case.py --layer L0 --out <evidence>/detail_L0.json
    python tests/w68_run_case.py --redteam R1 --out <evidence>/detail_R1.json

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
_MODULE_ROOT = os.path.dirname(_HERE)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

import w68_oracle as oracle  # noqa: E402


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
    group.add_argument("--layer", choices=["L0", "L1", "L2", "L3", "L4", "L5"])
    group.add_argument("--redteam", choices=["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"])
    parser.add_argument("--out", default=None, help="detail JSON path (inside evidence dir)")
    args = parser.parse_args(argv)

    started = time.time()
    _heartbeat("start")
    if args.layer:
        detail = oracle.run_layer(args.layer)
        label = args.layer
    else:
        detail = oracle.run_redteam(args.redteam)
        label = args.redteam
    detail = oracle.summarize(detail)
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
    print("[w68] %s verdict=%s counts=%s" % (label, detail["verdict"], counts))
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
