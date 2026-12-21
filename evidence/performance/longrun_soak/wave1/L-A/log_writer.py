# -*- coding: utf-8 -*-
"""Single-writer high-frequency log writer exercising REAL u0_log_rotation.

Writes `--count` unique lines via u0_log_rotation.append_line to a temp log with a
small max_bytes so rotation must fire; writes a JSON report with lines written and
any errors. Contract under test: rotation threshold effective, size bounded,
no line lost (when archive quota is high enough to retain all generations).

This module is single-writer by contract (u0_log_rotation documents "调用方持锁或
单写者"); we do NOT exercise unsupported multi-process same-path writes as a
pass/fail criterion (reported as a documented caveat separately).
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser(prog="log_writer")
    ap.add_argument("--path", required=True)
    ap.add_argument("--max-bytes", type=int, required=True)
    ap.add_argument("--backup-count", type=int, default=3)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--prefix", default="row")
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    module_dir = os.environ.get("MODULE0_DIR", "")
    if module_dir:
        sys.path.insert(0, module_dir)
    try:
        import u0_log_rotation as rotation
    except Exception as exc:  # noqa: BLE001
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump({"written": 0, "errors": [], "import_error": repr(exc)}, fh)
        return 5

    policy = rotation.RotationPolicy(
        max_bytes=int(args.max_bytes), backup_count=int(args.backup_count))
    written = 0
    errors = []
    max_active_size = 0
    for i in range(int(args.count)):
        line = "%s-%06d-%s" % (args.prefix, i, "x" * 30)
        try:
            res = rotation.append_line(args.path, line, policy)
            written += 1
            max_active_size = max(max_active_size, int(res.get("size", 0)))
        except Exception as exc:  # noqa: BLE001
            errors.append("%d:%r" % (i, exc))
            if len(errors) >= 20:
                break
    report = {
        "written": written,
        "errors": errors,
        "max_active_size": max_active_size,
        "count_requested": int(args.count),
        "max_bytes": int(args.max_bytes),
        "backup_count": int(args.backup_count),
    }
    with open(args.report, "w", encoding="utf-8") as fh:
        json.dump(report, fh)
    return 0 if not errors else 6


if __name__ == "__main__":
    sys.exit(main())
