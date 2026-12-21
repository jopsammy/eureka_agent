# -*- coding: utf-8 -*-
"""Archive failed partial dist after allowed 7za-memory exit-8 failure, verify error-only condition, recreate empty dist."""
import datetime
import hashlib
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")
DIST = os.path.join(CH, "dist")
ATTEMPT = int(sys.argv[1])
LOG = os.path.join(BUILD, "pack_attempt%d.log" % ATTEMPT)
ARCHIVE = os.path.join(REL, "dist_failed_attempt%d_7za_memory" % ATTEMPT)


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


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "attempt": ATTEMPT, "log": LOG}
raw = open(LOG, "rb").read()
text = raw.decode("utf-8", errors="replace")
ll = text.splitlines()
res["log_scan"] = {
    "bytes": len(raw),
    "lines": len(ll),
    "sevenza_alloc_memory": "Can't allocate required memory" in text,
    "sevenza_exit8": ("exit code 8" in text.lower()) or ("exit code: 8" in text.lower()),
    "7za_process_failed_8": bool(re.search(r"7za\.exe process failed 8|7za\.exe.*exit 8", text)),
    "warning_6000_count": sum(1 for l in ll if "warning 6000" in l),
    "warning_6001_count": sum(1 for l in ll if "warning 6001" in l),
    "error_colon_count": sum(1 for l in ll if "Error:" in l),
    "error_word_count": sum(1 for l in ll if "Error" in l),
    "exit_code_1_count": sum(1 for l in ll if "Exit code: 1" in l),
    "error_hits_sample": [l[:240] for l in ll if any(k in l for k in ["Error:", "Error", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])][:20],
}
error_hits = res["log_scan"]["error_hits_sample"]
all_errors_attributable_to_7za = bool(error_hits) and all(
    ("7za.exe process failed 8" in l) or ("ELIFECYCLE" in l) for l in error_hits
)
res["log_scan"]["all_error_hits_attributable_to_7za_memory"] = all_errors_attributable_to_7za
only_allowed = bool(
    res["log_scan"]["sevenza_alloc_memory"]
    and res["log_scan"]["sevenza_exit8"]
    and res["log_scan"]["7za_process_failed_8"]
    and res["log_scan"]["warning_6000_count"] == 0
    and res["log_scan"]["warning_6001_count"] == 0
    and res["log_scan"]["exit_code_1_count"] == 0
    and all_errors_attributable_to_7za
)
res["only_allowed_7za_memory_error"] = only_allowed
if not only_allowed:
    res["error"] = "failure is not the allowed 7za memory exit-8 only; refusing to archive/retry"
    with open(os.path.join(BUILD, "attempt%d_failed_archive.json" % ATTEMPT), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(2)

res["dist_exists_before"] = os.path.isdir(DIST)
res["dist_top_before"] = sorted(os.listdir(DIST)) if os.path.isdir(DIST) else None
if os.path.exists(ARCHIVE):
    res["error"] = "failed-archive target already exists; refusing to overwrite"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(3)
if os.path.isdir(DIST):
    files_before, bytes_before = count_tree(DIST)
    res["dist_before"] = {"files": files_before, "bytes": bytes_before}
    os.makedirs(ARCHIVE, exist_ok=True)
    os.rename(DIST, os.path.join(ARCHIVE, "dist"))
    os.makedirs(DIST, exist_ok=True)
    files_after, bytes_after = count_tree(os.path.join(ARCHIVE, "dist"))
    res["archive"] = {
        "path": os.path.join(ARCHIVE, "dist"),
        "top": sorted(os.listdir(os.path.join(ARCHIVE, "dist"))),
        "files": files_after,
        "bytes": bytes_after,
        "files_equal": files_after == files_before,
        "bytes_equal": bytes_after == bytes_before,
    }
else:
    os.makedirs(DIST, exist_ok=True)
    res["archive"] = None
res["dist_recreated_empty"] = os.path.isdir(DIST) and len(os.listdir(DIST)) == 0
res["ok"] = bool(res["dist_recreated_empty"] and (res["archive"] is None or (res["archive"]["files_equal"] and res["archive"]["bytes_equal"])))
with open(os.path.join(BUILD, "attempt%d_failed_archive.json" % ATTEMPT), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
sys.exit(0 if res["ok"] else 4)
