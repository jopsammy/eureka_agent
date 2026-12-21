#!/usr/bin/env python3
"""R0 G0: snapshot production file hashes (read-only).

Usage: python hash_production.py <out.json>
Excludes test files; includes cherry src, module0 runtime, public contracts.
"""
import hashlib
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TARGETS = [
    os.path.join(ROOT, "cherry-studio-v1.9", "src"),
    os.path.join(ROOT, "modules", "模块0_核适配层"),
    os.path.join(ROOT, "public"),
]


def is_test_file(path: str) -> bool:
    parts = path.replace("\\", "/").split("/")
    if "__tests__" in parts or "test_reports" in parts:
        return True
    name = os.path.basename(path)
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
    )


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "test_reports", "f27", "r0", "production_baseline.json"
    )
    deadline = time.time() + 110
    files = {}
    skipped = 0
    for target in TARGETS:
        for dirpath, dirnames, filenames in os.walk(target):
            if time.time() > deadline:
                print("DEADLINE_HIT", file=sys.stderr)
                return 2
            dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "dist", "out"}]
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, ROOT).replace("\\", "/")
                if is_test_file(rel):
                    skipped += 1
                    continue
                try:
                    with open(full, "rb") as fh:
                        files[rel] = hashlib.sha256(fh.read()).hexdigest()
                except OSError as exc:
                    files[rel] = "ERROR:" + str(exc)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "targets": [os.path.relpath(t, ROOT).replace("\\", "/") for t in TARGETS],
        "excluded": "test files (__tests__, test_*.py, *.test.*, *.spec.*)",
        "skipped_test_files": skipped,
        "count": len(files),
        "files": dict(sorted(files.items())),
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"out": out, "count": len(files), "skipped": skipped}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
