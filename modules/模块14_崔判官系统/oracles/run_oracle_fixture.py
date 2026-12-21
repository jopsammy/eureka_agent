#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Execute one F38 external oracle fixture and materialise its evidence.

This script is the *oracle producer*; it is meant to be launched through the
F40 unique entry adapter (``test_reports/_harness/test_entry_adapter.py``).
It writes the registry evidence contract to

    <evidence-root>/<case_id>/<assertion_id>.json

for a real PASS / FAIL verdict, and a non-fixture probe to

    <probe-dir>/<case_id>.json

for an UNDECIDABLE verdict (so the registry keeps it UNDECIDABLE and never
mistakes partial measurement for a product failure/pass).

Exit codes (measured by the F40 adapter):
  0  oracle executed and a verdict was recorded (pass / fail / undecidable)
  1  internal error (fixture not written)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE_ROOT = os.path.dirname(HERE)
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import executable  # noqa: E402


def _progress(line: str) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
    except OSError:
        pass


def _write_json(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.flush()
    os.replace(tmp, path)


def _fixture_payload(result: dict) -> dict:
    green = result.get("green") or {}
    red = result.get("red") or {}
    return {
        "case_id": result["case_id"],
        "assertion_id": result["assertion_id"],
        "passed": bool(result.get("passed")),
        "detail": result.get("detail", ""),
        "reason": result.get("reason", ""),
        "red": {"passed": red.get("passed"), "detail": red.get("detail", "")},
        "green": {"passed": green.get("passed"), "detail": green.get("detail", "")},
        "selfcheck": dict(result.get("selfcheck") or {}),
        "evidence": dict(result.get("evidence") or {}),
        "generated_by": "f38_oracles.run_oracle_fixture",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="F38 executable oracle fixture runner")
    parser.add_argument("--case", required=True, help="case_id, e.g. A-CON-01")
    parser.add_argument("--assertion", required=True, help="assertion_id, e.g. A-CON-01-a5")
    parser.add_argument("--evidence-root", default=None,
                        help="fixture evidence root (default modules/.../evidence/oracle)")
    parser.add_argument("--probe-dir", default=None,
                        help="non-fixture probe dir (default <evidence-root>/_probes)")
    parser.add_argument("--list", action="store_true", help="list implemented fixtures")
    args = parser.parse_args(argv)

    if args.list:
        for cid, aid in executable.implemented_ids():
            print("%s/%s" % (cid, aid))
        return 0

    evidence_root = args.evidence_root or os.path.join(
        MODULE_ROOT, "evidence", "oracle")
    probe_dir = args.probe_dir or os.path.join(evidence_root, "_probes")

    _progress("PROGRESS %s" % json.dumps({
        "phase": "start", "case": args.case, "assertion": args.assertion,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }))

    try:
        result = executable.run(args.case, args.assertion)
    except Exception as exc:  # noqa: BLE001 - internal error, not a product verdict
        print(json.dumps({
            "case_id": args.case, "assertion_id": args.assertion,
            "status": "undecidable",
            "reason": "fixture_internal_error:%s:%s" % (exc.__class__.__name__, exc),
        }, ensure_ascii=False))
        return 1

    status = result.get("status")
    if status in ("pass", "fail"):
        path = os.path.join(evidence_root, args.case, args.assertion + ".json")
        _write_json(path, _fixture_payload(result))
        result["fixture_path"] = path
    else:
        path = os.path.join(probe_dir, args.case + ".json")
        _write_json(path, result)
        result["probe_path"] = path

    _progress("PROGRESS %s" % json.dumps({
        "phase": "done", "case": args.case, "assertion": args.assertion,
        "status": status,
    }))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
