# -*- coding: utf-8 -*-
"""Recompute and verify the E2B_20261111 evidence archive manifest (read-only)."""
import hashlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
MAN = os.path.join(BASE, "EVIDENCE_MANIFEST_SHA256.json")
META = {
    "EVIDENCE_MANIFEST_SHA256.json",
    "EXCLUDED_INVENTORY.json",
    "VERIFY.json",
    "_BUILD_SUMMARY.json",
    "README.md",
    "verify_archive.py",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hash(files):
    lines = [f'{f["path"]}\t{f["bytes"]}\t{f["sha256"]}'
             for f in sorted(files, key=lambda x: x["path"])]
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def main():
    man = json.load(open(MAN, encoding="utf-8"))
    bad = []
    for e in man["files"]:
        ap = os.path.join(BASE, e["path"])
        if not os.path.isfile(ap):
            bad.append((e["path"], "missing"))
        elif os.path.getsize(ap) != e["bytes"] or sha256_file(ap) != e["sha256"]:
            bad.append((e["path"], "hash_mismatch"))
    listed = {e["path"] for e in man["files"]}
    extra = []
    for r, d, fs in os.walk(BASE):
        for n in fs:
            rel = os.path.relpath(os.path.join(r, n), BASE).replace(os.sep, "/")
            if rel not in listed and rel not in META:
                extra.append(rel)
    th = tree_hash(man["files"])
    print("files", len(man["files"]), "bytes", sum(e["bytes"] for e in man["files"]))
    print("tree_hash", th)
    print("expected ", man["tree_hash"])
    print("missing_or_mismatch", bad)
    print("extra_files", extra)
    ok = not bad and not extra and th == man["tree_hash"] and len(man["files"]) == man["file_count"]
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
