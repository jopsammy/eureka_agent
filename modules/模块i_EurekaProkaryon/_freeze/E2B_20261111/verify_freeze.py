# -*- coding: utf-8 -*-
"""Recompute and verify the E2B_20261111 freeze manifest (read-only)."""
import hashlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(os.path.dirname(BASE))
MAN = os.path.join(BASE, "MANIFEST_SHA256.json")
COPY = os.path.join(BASE, "src")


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
    diffs = []
    for m in man["files"]:
        sp = os.path.join(SRC, m["path"])
        cp = os.path.join(COPY, m["path"])
        if not os.path.isfile(sp):
            diffs.append((m["path"], "missing_source"))
            continue
        if not os.path.isfile(cp):
            diffs.append((m["path"], "missing_copy"))
            continue
        sb, ss = os.path.getsize(sp), sha256_file(sp)
        cb, cs = os.path.getsize(cp), sha256_file(cp)
        if (sb, ss) != (m["bytes"], m["sha256"]):
            diffs.append((m["path"], "source_mismatch"))
        if (cb, cs) != (m["bytes"], m["sha256"]):
            diffs.append((m["path"], "copy_mismatch"))
    th = tree_hash(man["files"])
    print("files", len(man["files"]), "bytes", sum(m["bytes"] for m in man["files"]))
    print("tree_hash", th)
    print("expected ", man["tree_hash"])
    print("differences", diffs)
    ok = not diffs and th == man["tree_hash"] and len(man["files"]) == man["file_count"]
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
