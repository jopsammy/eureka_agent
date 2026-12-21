# -*- coding: utf-8 -*-
"""Archive cherry-studio-v1.9/dist (1.0.0-h artifacts) to release_1_0_0_i/dist_1.0.0-h_archive/dist (same-drive move)."""
import datetime
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")
DIST = os.path.join(CH, "dist")
ARCHIVE = os.path.join(REL, "dist_1.0.0-h_archive")
ARCHIVE_DIST = os.path.join(ARCHIVE, "dist")
OLD_SETUP_NAME = "Eureka-Agent-1.0.0-h-x64-setup.exe"
OLD_SETUP_SHA = "d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2"
EXPECTED_TOP = sorted([OLD_SETUP_NAME, "builder-debug.yml", "win-unpacked"])
OLD_G_ARCHIVE_SETUP = os.path.join(REPO, "test_reports", "release_1_0_0_h", "dist_1.0.0-g_archive", "dist",
                                   "Eureka-Agent-1.0.0-g-x64-setup.exe")
OLD_G_SHA = "e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad"
OLD_F_ARCHIVE_SETUP = os.path.join(REPO, "test_reports", "release_1_0_0_g", "dist_1.0.0-f_archive", "dist",
                                   "Eureka-Agent-1.0.0-f-x64-setup.exe")
OLD_F_SHA = "7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46"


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
    "top_matches_expected": top_before == EXPECTED_TOP,
    "files": files_before,
    "bytes": bytes_before,
    "old_setup_present": os.path.isfile(old_setup_src),
    "old_setup_sha256": old_sha_before,
    "old_setup_sha_matches_expected": old_sha_before == OLD_SETUP_SHA,
}
if top_before != EXPECTED_TOP or old_sha_before != OLD_SETUP_SHA:
    res["error"] = "old h dist unexpected top or setup sha mismatch; refusing to archive/move"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(2)

if os.path.exists(ARCHIVE):
    res["error"] = "archive target already exists; refusing to overwrite"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(3)

os.makedirs(ARCHIVE, exist_ok=True)
os.rename(DIST, ARCHIVE_DIST)  # same-volume rename; old dist moved intact to archive
os.makedirs(DIST, exist_ok=True)  # recreate empty dist

arch_setup = os.path.join(ARCHIVE_DIST, OLD_SETUP_NAME)
arch_files, arch_bytes = count_tree(ARCHIVE_DIST)
arch_sha = sha256(arch_setup) if os.path.isfile(arch_setup) else None
res["after"] = {
    "archive_dist": ARCHIVE_DIST,
    "archive_exists": os.path.isdir(ARCHIVE_DIST),
    "archive_top": sorted(os.listdir(ARCHIVE_DIST)) if os.path.isdir(ARCHIVE_DIST) else [],
    "archive_files": arch_files,
    "archive_bytes": arch_bytes,
    "archived_setup_sha256": arch_sha,
    "archived_setup_sha_matches_before": arch_sha == old_sha_before,
    "archived_setup_sha_matches_d666": arch_sha == OLD_SETUP_SHA,
    "dist_exists": os.path.isdir(DIST),
    "dist_empty": os.path.isdir(DIST) and len(os.listdir(DIST)) == 0,
    "dist_listing": sorted(os.listdir(DIST)) if os.path.isdir(DIST) else None,
    "old_g_archive_exists": os.path.isfile(OLD_G_ARCHIVE_SETUP),
    "old_g_archive_setup_sha256": sha256(OLD_G_ARCHIVE_SETUP) if os.path.isfile(OLD_G_ARCHIVE_SETUP) else None,
    "old_g_archive_untouched_sha_ok": (
        sha256(OLD_G_ARCHIVE_SETUP) == OLD_G_SHA if os.path.isfile(OLD_G_ARCHIVE_SETUP) else False
    ),
    "old_f_archive_exists": os.path.isfile(OLD_F_ARCHIVE_SETUP),
    "old_f_archive_setup_sha256": sha256(OLD_F_ARCHIVE_SETUP) if os.path.isfile(OLD_F_ARCHIVE_SETUP) else None,
    "old_f_archive_untouched_sha_ok": (
        sha256(OLD_F_ARCHIVE_SETUP) == OLD_F_SHA if os.path.isfile(OLD_F_ARCHIVE_SETUP) else False
    ),
}
res["ok"] = bool(
    res["after"]["archive_exists"]
    and res["after"]["archived_setup_sha_matches_before"]
    and res["after"]["archived_setup_sha_matches_d666"]
    and res["after"]["dist_empty"]
    and res["after"]["old_g_archive_untouched_sha_ok"]
    and res["after"]["old_f_archive_untouched_sha_ok"]
    and arch_files == files_before
    and arch_bytes == bytes_before
)

out = os.path.join(BUILD, "archive_before.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
sys.exit(0 if res["ok"] else 4)
