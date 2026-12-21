# -*- coding: utf-8 -*-
"""Build post_manifest.json + diff.patch for the f28-C6 code changes.

pre/ holds byte backups of the three production files taken before editing.
"""
import difflib
import hashlib
import json
import os

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f28", "wp5_idempotency")
PRE = os.path.join(OUT, "pre")
MOD = os.path.join(ROOT, "modules", "模块0_核适配层")

PRODUCTION = [
    "u0_capability_ledger.py",
    "u0_http_bridge.py",
    "u0_session_capability_bridge.py",
]
TESTS = [
    "test_f28_capability_ledger.py",
    "test_f28_cross_layer_idempotency.py",
]
# captured before editing (shell Get-FileHash output); tests were not byte-backed up
PRE_TEST_SHA = {
    "test_f28_capability_ledger.py": "A793B661589A77CAEF9ECD8535FBB85B128BCF38B3440EC1BD895FB0DAF16463",
    "test_f28_cross_layer_idempotency.py": "FD28C4CDE19E28F5C3252B96EE061E00FE0D71BB5B50F04FB71C88648E932398",
}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main():
    manifest = {"files": {}, "tests": {}}
    patch_parts = []
    for name in PRODUCTION:
        pre_path = os.path.join(PRE, name)
        post_path = os.path.join(MOD, name)
        pre_text, post_text = read(pre_path), read(post_path)
        diff = difflib.unified_diff(
            pre_text.splitlines(keepends=True),
            post_text.splitlines(keepends=True),
            fromfile=f"pre/{name}",
            tofile=f"modules/模块0_核适配层/{name}",
        )
        patch_parts.append("".join(diff))
        manifest["files"][name] = {
            "pre_sha256": sha256(pre_path),
            "post_sha256": sha256(post_path),
            "pre_backup": f"pre/{name}",
        }
    for name in TESTS:
        post_path = os.path.join(MOD, name)
        manifest["tests"][name] = {
            "pre_sha256": PRE_TEST_SHA[name],
            "post_sha256": sha256(post_path),
            "pre_backup": None,
            "note": "test file: pre hash captured before edit; no byte backup",
        }
    with open(os.path.join(OUT, "post_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "diff.patch"), "w", encoding="utf-8", newline="") as fh:
        fh.write("".join(patch_parts))
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
