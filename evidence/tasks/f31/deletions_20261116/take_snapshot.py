# -*- coding: utf-8 -*-
"""N4a: pre-deletion snapshot for f31 H1-H5 (human-authorized destructive delete).

Copies each listed object to <out>/snapshots/<repo-relative-path>, then writes
<out>/manifest.json with sha256/size/mtime and post-copy verification.
Read-only w.r.t. source; only writes under test_reports/f31/deletions_20261116/.
"""
import hashlib
import json
import os
import shutil
import sys
import datetime

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f31", "deletions_20261116")
SNAP = os.path.join(OUT, "snapshots")

TARGETS = [
    "opencode/dist_backup_20260925/edit.ts.debugstub.bak",
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx",
    "cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx",
    "cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx",
    "cherry-studio-v1.9/src/main/services/CodeToolsService.ts",
    "cherry-studio-v1.9/src/main/services/__tests__/CodeToolsService.test.ts",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not os.path.isdir(OUT):
        print("FATAL: output dir missing", OUT)
        return 2
    entries = []
    for rel in TARGETS:
        src = os.path.join(ROOT, rel.replace("/", os.sep))
        rec = {
            "path": rel,
            "exists": os.path.exists(src),
            "snapshot_path": ("snapshots/" + rel) if os.path.exists(src) else None,
        }
        if not os.path.exists(src):
            rec["status"] = "absent"
            entries.append(rec)
            print("ABSENT", rel)
            continue
        st = os.stat(src)
        rec["sha256"] = sha256(src)
        rec["size"] = st.st_size
        rec["mtime_iso"] = datetime.datetime.fromtimestamp(st.st_mtime).isoformat()
        dst = os.path.join(SNAP, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        dst_hash = sha256(dst)
        rec["copied_sha256"] = dst_hash
        rec["verified"] = (dst_hash == rec["sha256"])
        rec["status"] = "snapshotted" if rec["verified"] else "copy_mismatch"
        entries.append(rec)
        print("OK" if rec["verified"] else "MISMATCH", rel, rec["sha256"][:16], rec["size"])

    manifest = {
        "kind": "f31_deletion_snapshot_manifest",
        "decision_ref": "2026-11-16 H1-H5=切干净",
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "repo_root": ROOT,
        "snapshot_root": SNAP,
        "counts": {
            "listed": len(TARGETS),
            "snapshotted": sum(1 for e in entries if e.get("status") == "snapshotted"),
            "absent": sum(1 for e in entries if e.get("status") == "absent"),
            "mismatch": sum(1 for e in entries if e.get("status") == "copy_mismatch"),
        },
        "entries": entries,
    }
    mpath = os.path.join(OUT, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print("MANIFEST", mpath)
    print("COUNTS", json.dumps(manifest["counts"]))
    bad = manifest["counts"]["mismatch"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
