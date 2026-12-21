# -*- coding: utf-8 -*-
"""Evidence-preserving archive of the oversized R17 dev log (D: disk gate H3).

Target: test_reports/r17/arms/clean/logs/dev70_stdout.log (724,432,893 B at 2026-11-20).
Rule: the original is NEVER deleted without a readable zip + recorded sha256/bytes.

Procedure:
  1. sha256/bytes/mtime of the original
  2. atomic rename -> *.archiving (proves no live writer holds it)
  3. zip entry `dev70_stdout.log` (deflated)
  4. verify: zip.testzip() + stream-decompress sha256/bytes == original
  5. only then delete the .archiving file; write manifest (original + zip hashes)
  6. re-runs: if the log is gone, re-verify the existing zip against the manifest
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
import zipfile

ROOT = pathlib.Path(r"D:\eureka_agent")
LOG = ROOT / "test_reports" / "r17" / "arms" / "clean" / "logs" / "dev70_stdout.log"
ZIP = LOG.with_name(LOG.name + ".zip")
WORK = LOG.with_name(LOG.name + ".archiving")
MANIFEST = ROOT / "test_reports" / "r17" / "instance_env" / "archive_manifest.json"
PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE")
CASE_RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE")


def progress(stage, **extra):
    if not PROGRESS:
        return
    try:
        pathlib.Path(PROGRESS).write_text(
            json.dumps({"stage": stage, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **extra}),
            encoding="utf-8")
    except OSError:
        pass


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def disk_free_mb(path):
    try:
        return round(os.statvfs(str(path)).f_bavail * os.statvfs(str(path)).f_frsize / (1 << 20))
    except AttributeError:
        import shutil
        return round(shutil.disk_usage(str(path)).free / (1 << 20))


def verify_zip(expect_sha, expect_bytes):
    info = {"zip": str(ZIP), "exists": ZIP.is_file(), "ok": False, "checks": {}}
    if not ZIP.is_file():
        info["error"] = "zip_missing"
        return info
    with zipfile.ZipFile(str(ZIP), "r") as zf:
        info["namelist"] = zf.namelist()
        info["testzip"] = zf.testzip()
        info["checks"]["testzip_ok"] = info["testzip"] is None
        try:
            ent = zf.getinfo(LOG.name)
        except KeyError:
            info["error"] = "zip_entry_missing:%s" % LOG.name
            return info
        info["entry_bytes"] = ent.file_size
        info["entry_compress_bytes"] = ent.compress_size
        info["checks"]["entry_bytes_match"] = (expect_bytes is None
                                               or ent.file_size == expect_bytes)
        h = hashlib.sha256()
        n = 0
        with zf.open(LOG.name) as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
                n += len(chunk)
        info["entry_sha256"] = h.hexdigest()
        info["entry_readback_bytes"] = n
        info["checks"]["entry_sha_match"] = (expect_sha is None
                                             or h.hexdigest() == expect_sha)
    info["ok"] = all(info["checks"].values())
    return info


def main():
    t0 = time.monotonic()
    progress("start", log=str(LOG), zip=str(ZIP), free_mb=disk_free_mb(ROOT))
    before_free = disk_free_mb(ROOT)
    if MANIFEST.is_file() and not LOG.exists() and ZIP.is_file():
        man = json.loads(MANIFEST.read_text(encoding="utf-8"))
        ver = verify_zip(man.get("original_sha256"), man.get("original_bytes"))
        out = {"value": "PASS" if ver.get("ok") else "FAIL", "mode": "reverify",
               "manifest": str(MANIFEST), "verify": ver,
               "disk_free_mb": before_free, "wall_s": round(time.monotonic() - t0, 1)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if CASE_RESULT:
            write_json(CASE_RESULT, {"status": out["value"], **out})
        return 0 if ver.get("ok") else 1

    if not LOG.is_file():
        out = {"value": "BLOCKED", "reason": "log_missing_and_no_manifest",
               "log": str(LOG), "zip": str(ZIP), "manifest": str(MANIFEST)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if CASE_RESULT:
            write_json(CASE_RESULT, {"status": "BLOCKED", **out})
        return 2

    stat = LOG.stat()
    original = {"path": str(LOG), "bytes": stat.st_size,
                "mtime": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(stat.st_mtime))}
    progress("hash_original", bytes=original["bytes"])
    original["sha256"] = sha256_file(LOG)
    if WORK.exists():
        out = {"value": "BLOCKED", "reason": "stale_archiving_file", "work": str(WORK)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if CASE_RESULT:
            write_json(CASE_RESULT, {"status": "BLOCKED", **out})
        return 2
    progress("rename_original")
    try:
        os.replace(str(LOG), str(WORK))
    except OSError as exc:
        out = {"value": "BLOCKED", "reason": "rename_failed_live_writer:%s" % type(exc).__name__,
               "log": str(LOG)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if CASE_RESULT:
            write_json(CASE_RESULT, {"status": "BLOCKED", **out})
        return 2

    progress("zip", bytes=original["bytes"])
    try:
        with zipfile.ZipFile(str(ZIP), "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=6, allowZip64=True) as zf:
            zf.write(str(WORK), arcname=LOG.name)
    except Exception as exc:  # noqa: BLE001
        try:
            os.replace(str(WORK), str(LOG))
        except OSError:
            pass
        out = {"value": "FAIL", "reason": "zip_write_failed:%s" % type(exc).__name__,
               "restored_original": LOG.is_file()}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if CASE_RESULT:
            write_json(CASE_RESULT, {"status": "FAIL", **out})
        return 1

    progress("verify_zip")
    verify = verify_zip(original["sha256"], original["bytes"])
    zip_stat = ZIP.stat()
    zip_sha = sha256_file(ZIP)
    if verify.get("ok"):
        WORK.unlink()
        deleted = True
    else:
        deleted = False

    after_free = disk_free_mb(ROOT)
    out = {
        "value": "PASS" if verify.get("ok") else "FAIL",
        "mode": "archive",
        "original": original,
        "zip": {"path": str(ZIP), "bytes": zip_stat.st_size,
                "sha256": zip_sha,
                "mtime": time.strftime("%Y-%m-%dT%H:%M:%S",
                                       time.localtime(zip_stat.st_mtime))},
        "verify": verify,
        "original_deleted_after_verify": deleted,
        "original_restored_if_failed": (LOG.is_file() if not deleted else False),
        "disk_free_before_mb": before_free,
        "disk_free_after_mb": after_free,
        "archived_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wall_s": round(time.monotonic() - t0, 1),
        "case_result": CASE_RESULT,
    }
    write_json(MANIFEST, out)
    progress("done", value=out["value"])
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if CASE_RESULT:
        write_json(CASE_RESULT, {"status": out["value"], **out})
    return 0 if out["value"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
