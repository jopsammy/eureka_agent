# -*- coding: utf-8 -*-
"""Archive cherry-studio-v1.9/dist (1.0.0-f artifacts) to release_1_0_0_g/dist_1.0.0-f_archive/dist (same-drive move)."""
import datetime
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_g")
BUILD = os.path.join(REL, "build")
DIST = os.path.join(CH, "dist")
ARCHIVE = os.path.join(REL, "dist_1.0.0-f_archive")
ARCHIVE_DIST = os.path.join(ARCHIVE, "dist")
OLD_SETUP_NAME = "Eureka-Agent-1.0.0-f-x64-setup.exe"
OLD_SETUP_SHA = "7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def count_tree(root):
    files = 0
    total = 0
    if os.path.isdir(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                files += 1
                total += os.path.getsize(os.path.join(dp, f))
    return files, total


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
res["source_dist"] = DIST
res["source_exists"] = os.path.isdir(DIST)
if not res["source_exists"]:
    res["error"] = "source dist missing"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(1)

top_before = sorted(os.listdir(DIST))
files_before, bytes_before = count_tree(DIST)
old_setup_src = os.path.join(DIST, OLD_SETUP_NAME)
old_sha_before = sha256(old_setup_src) if os.path.isfile(old_setup_src) else None
res["before"] = {
    "top": top_before,
    "files": files_before,
    "bytes": bytes_before,
    "old_setup_present": os.path.isfile(old_setup_src),
    "old_setup_sha256": old_sha_before,
    "old_setup_sha_matches_expected": old_sha_before == OLD_SETUP_SHA,
}
if not res["before"]["old_setup_sha_matches_expected"]:
    res["error"] = "old f setup sha mismatch; refusing to archive/move"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(2)

if os.path.exists(ARCHIVE):
    res["error"] = "archive target already exists; refusing to overwrite"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(3)

os.makedirs(ARCHIVE, exist_ok=True)
os.rename(DIST, ARCHIVE_DIST)  # same-volume rename
os.makedirs(DIST, exist_ok=True)  # recreate empty dist

arch_setup = os.path.join(ARCHIVE_DIST, OLD_SETUP_NAME)
arch_files, arch_bytes = count_tree(ARCHIVE_DIST)
res["after"] = {
    "archive_dist": ARCHIVE_DIST,
    "archive_exists": os.path.isdir(ARCHIVE_DIST),
    "archive_top": sorted(os.listdir(ARCHIVE_DIST)) if os.path.isdir(ARCHIVE_DIST) else [],
    "archive_files": arch_files,
    "archive_bytes": arch_bytes,
    "archived_setup_sha256": sha256(arch_setup) if os.path.isfile(arch_setup) else None,
    "archived_setup_sha_matches_before": (sha256(arch_setup) if os.path.isfile(arch_setup) else None) == old_sha_before,
    "dist_exists": os.path.isdir(DIST),
    "dist_empty": os.path.isdir(DIST) and len(os.listdir(DIST)) == 0,
    "dist_listing": sorted(os.listdir(DIST)) if os.path.isdir(DIST) else None,
}
res["ok"] = bool(
    res["after"]["archive_exists"]
    and res["after"]["archived_setup_sha_matches_before"]
    and res["after"]["dist_empty"]
    and arch_files == files_before
    and arch_bytes == bytes_before
)

out = os.path.join(BUILD, "archive_before.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
sys.exit(0 if res["ok"] else 4)
