# -*- coding: utf-8 -*-
"""Capture the pre-V4 SHA-256 baseline of every V1/V2/V3 fact in module 15.

Run this **before** any V4 file is written. The baseline covers all existing
files under the module directory except ``README.md`` (which receives the
authorized V4 append and does not change any V1/V2/V3 fact) and
``requirements.txt`` (build tooling, not an asset/script fact). New V4 paths do
not exist at capture time, so they are naturally excluded.

Output: ``test_reports/f35/v4_design/v123_baseline_sha.json``.
"""

from __future__ import annotations

import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXCLUDE_NAMES = {"README.md", "requirements.txt"}


def find_module_dir() -> str:
    modules_root = os.path.join(REPO_ROOT, "modules")
    for name in sorted(os.listdir(modules_root)):
        if "音景资产" in name:
            return os.path.join(modules_root, name)
    raise SystemExit("cannot locate module 15 under %s" % modules_root)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    module_dir = find_module_dir()
    files = {}
    for root, _dirs, names in os.walk(module_dir):
        for name in sorted(names):
            if name in EXCLUDE_NAMES:
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, module_dir).replace(os.sep, "/")
            files[rel] = {
                "sha256": sha256_file(path),
                "bytes": os.path.getsize(path),
            }
    out = {
        "module": os.path.basename(module_dir),
        "capturedBefore": "V4 files written",
        "excluded": sorted(EXCLUDE_NAMES),
        "excludedReason": "README.md gets the authorized V4 append; requirements.txt is build tooling; neither changes a V1/V2/V3 asset/script fact",
        "count": len(files),
        "files": files,
    }
    path = os.path.join(HERE, "v123_baseline_sha.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"baseline": path, "count": len(files)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
