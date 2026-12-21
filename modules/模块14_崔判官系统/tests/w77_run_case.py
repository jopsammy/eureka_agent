# -*- coding: utf-8 -*-
"""W77 real-path channel-A runner (spawned by the F40 test adapter).

Usage::

    python tests/w77_run_case.py --layer L4 --out <evidence>/detail_L4.json

The adapter owns the time wall, resource gate and evidence layout.  This runner
owns the semantic judgement and writes the four-value verdict to
``$TEST_WALL_CASE_RESULT_FILE`` (``status`` key).  ``rc != verdict``: the adapter
reads the verdict file, not this exit code.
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

import w77_real_path as oracle  # noqa: E402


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
    parser.add_argument("--layer", choices=["L0", "L1", "L2", "L3", "L4", "L5"], required=True)
    parser.add_argument("--out", default=None, help="detail JSON path (inside evidence dir)")
    args = parser.parse_args(argv)

    evidence_dir = os.path.dirname(os.path.abspath(args.out)) if args.out else None
    started = time.time()
    _heartbeat("start")
    detail = oracle.run_layer(args.layer, evidence_dir=evidence_dir)
    detail = oracle.summarize(detail)
    detail["elapsed_s"] = round(time.time() - started, 3)

    if args.out:
        try:
            parent = os.path.dirname(os.path.abspath(args.out))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump(detail, handle, ensure_ascii=False, indent=2)
            if oracle.RED_FIRST:
                with open(os.path.join(parent, "redfirst.json"), "w", encoding="utf-8") as handle:
                    json.dump({"v": "w77.redfirst/1", "cases": oracle.RED_FIRST},
                              handle, ensure_ascii=False, indent=2)
        except OSError as exc:
            print("WARN: could not write detail: %s" % exc)

    counts = detail["counts"]
    print("[w77] %s verdict=%s counts=%s" % (args.layer, detail["verdict"], counts))
    for case in detail["cases"]:
        print("  %-5s %-11s %s" % (case["id"], case["status"], case["title"]))
        if case["status"] != "PASS" and case.get("detail"):
            print("        -> %s" % case["detail"])

    _heartbeat("done:%s" % detail["verdict"])
    reason = "%s=%.1fs counts=%s" % (detail["verdict"], detail["elapsed_s"], counts)
    _write_case_verdict(detail["verdict"], reason)
    return 0 if detail["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
